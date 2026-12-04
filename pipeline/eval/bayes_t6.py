"""bayesfuse: summary of the completeness chains and the stock volume stage on the T6 pool (64 frames over the whole upper hemisphere), for whatever T6 scenes have been captured.

    python -m eval.bayes_t6 --chains DIR_WITH_T6_CHAINS --sel results/bayes/c3/selection_U.json --oracle DIR --t0 ROOT0 --tag0 bay --t2 ROOT2 --tag2 lr_T2 --t6 ROOT6 --tag6 lr_T6 --out DIR

chains: `eval.bayes_complete chain` outputs on the T6 captures (`<scene>.chain.json`, start 24).  Writes t6_summary.json (true unseen-empty volume by number of frames along the recorded and greedy orders, the rules selected on the T2 even scenes
applied to T6), t6_items.json (per item: unseen-empty at 24 stock frames / 32 T2 frames / 64 T6 frames, oracle residual, C, R_floor) and t6_stock_accuracy.json (stock volume stage at T0, T2, T6 on the scenes present in all three).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import bayes_complete_score as CS
from eval import bayes_stats as S


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chains", type=Path, required=True)
    ap.add_argument("--chains-t2", type=Path, required=True)
    ap.add_argument("--sel", type=Path, required=True)
    ap.add_argument("--oracle", type=Path, required=True)
    ap.add_argument("--t0", type=Path, required=True)
    ap.add_argument("--tag0", default="bay")
    ap.add_argument("--t2", type=Path, required=True)
    ap.add_argument("--tag2", default="lr_T2")
    ap.add_argument("--t6", type=Path, required=True)
    ap.add_argument("--tag6", default="lr_T6")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c6, c2 = CS.load_chains(a.chains), CS.load_chains(a.chains_t2)
    sel = json.loads(a.sel.read_text())
    orc = {}
    for f in a.oracle.glob("s90*.json"):
        j = json.loads(f.read_text())
        for it in j["items"]:
            orc[(j["scene"], int(it["id"]))] = it
    out = {"n_scenes": len(c6), "n_items": sum(len(c["items"]) for c in c6.values())}

    def med_u(chain, k):
        v = []
        for sc, ch in c6.items():
            st = next((x for x in ch["chains"][chain]["steps"] if x["k"] == k), None)
            if st:
                v += [100 * it["U_empty_unobs_ml"] / ch["items"][g]["gt_ml"] for g, it in st["items"].items()]
        return float(np.median(v)), float(np.percentile(v, 90)), len(v)
    out["U_by_k"] = {ch: {k: med_u(ch, k) for k in (8, 16, 24, 32, 48, 64)} for ch in ("U", "G")}
    out["rules"] = {}
    for fam, rule in sel["selected"].items():
        for chain in ("U", "G"):
            fr, gaps, fired = [], [], []
            for sc, ch in c6.items():
                steps = ch["chains"][chain]["steps"]
                i = CS.stop_index(rule, steps)
                fired.append(all(CS.item_ok(rule, it) for it in steps[i]["items"].values()))
                fr.append(steps[i]["k"])
                gaps += list(CS.gaps_at(ch, chain, i, ch["items"]).values())
            out["rules"][f"{fam}|{chain}"] = {"frames": fr, "fired": fired, "gap_median": float(np.median(gaps)), "gap_max": float(np.max(gaps)), "n_items": len(gaps)}
    rows = []
    for sc, ch in c6.items():
        for g, it in ch["chains"]["U"]["steps"][-1]["items"].items():
            gt = ch["items"][g]["gt_ml"]
            o = orc.get((sc, int(g)))
            t0 = t2 = None
            if sc in c2:
                t2 = 100 * c2[sc]["chains"]["U"]["steps"][-1]["items"][g]["U_empty_unobs_ml"] / c2[sc]["items"][g]["gt_ml"]
                t0 = 100 * next(x for x in c2[sc]["chains"]["U"]["steps"] if x["k"] == 24)["items"][g]["U_empty_unobs_ml"] / c2[sc]["items"][g]["gt_ml"]
            rows.append([sc, g, ch["items"][g]["kind"], ch["items"][g].get("name"), t0, t2, 100 * it["U_empty_unobs_ml"] / gt, o["residual_el15_pct"] if o else None, o["cls"] if o else None,
                         100 * it["C"], 100 * it["R_floor_ml"] / it["v_exp_fit"]])
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "t6_summary.json").write_text(json.dumps(out, indent=1))
    (a.out / "t6_items.json").write_text(json.dumps(rows))
    t0r = {r: CS.rows_of(a.t0, a.tag0, r) for r in ("B", "P", "NP")}
    t2r = {r: CS.rows_of(a.t2, a.tag2, r) for r in ("B", "P", "NP")}
    t6r = {r: CS.rows_of(a.t6, a.tag6, r) for r in ("B", "P", "NP")}
    acc = {}
    for rung in ("B", "P", "NP"):
        keys = sorted(set(t0r[rung]) & set(t2r[rung]) & set(t6r[rung]))
        if not keys:
            continue
        sc = np.array([k[0] for k in keys])
        gt = np.array([t0r[rung][k]["gt_ml"] for k in keys])
        est = {n: np.array([d[rung][k]["v_final_ml"] for k in keys]) for n, d in (("T0", t0r), ("T2", t2r), ("T6", t6r))}
        U = {n: np.array([(d[rung][k]["hidden"] + d[rung][k]["far"]) / d[rung][k]["gt_ml"] * 100 for k in keys]) for n, d in (("T0", t0r), ("T2", t2r), ("T6", t6r))}
        ap_ = {n: S.ape(v, gt) for n, v in est.items()}
        sg = {n: S.signed(v, gt) for n, v in est.items()}
        row = {"n": len(keys), "scenes": int(len(set(sc)))}
        for n in ap_:
            row[f"ape_{n}"] = S.boot(sc, {"x": ap_[n]}, lambda x: np.median(x), 2000)
            row[f"signed_{n}"] = S.boot(sc, {"x": sg[n]}, lambda x: np.median(x), 2000)
            row[f"U_{n}"] = float(np.median(U[n]))
        row["d_ape_T6_T0"] = S.boot(sc, {"a": ap_["T6"], "b": ap_["T0"]}, lambda a, b: np.median(a) - np.median(b), 2000)
        row["d_ape_T2_T0"] = S.boot(sc, {"a": ap_["T2"], "b": ap_["T0"]}, lambda a, b: np.median(a) - np.median(b), 2000)
        acc[rung] = row
    (a.out / "t6_stock_accuracy.json").write_text(json.dumps(acc, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rules"})[:800])


if __name__ == "__main__":
    main()
