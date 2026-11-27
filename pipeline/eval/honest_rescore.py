"""Re-score existing run outputs with the strict, oracle-free per-item metric (eval.honest_metric).  numpy only; no pipeline runs.

    python -m eval.honest_rescore samlift --runs ROOT --ov OVROOT --variants default,mn,... [--sets gtrain,gval,v3train,v3val] [--out FILE.md]
    python -m eval.honest_rescore rmlearn --runs RMROOT --scores results/error_budget/runmeal_learned/score [--out FILE.md]
    python -m eval.honest_rescore plated  --root PLATED_OUT --items results/error_budget/synth/items.csv --runs fin3_v3/R2:v3,fin3_v4/R2:v4 [--out FILE.md]

samlift  ROOT/<variant>/<set>/<scene>.json (eval.samlift_run); OVROOT/<variant>/<set>/<scene>.json = {"cnt": {"gid,label": n}} from eval.samlift_freed overlap (strict match by point IoU).
rmlearn  RMROOT/<cond>/<set>/<scene>.json (eval.runmeal_learned_run); no lift.npz is kept for these runs, so the strict match is the largest-GT-volume proxy (pick='best' gives the same rows).  `learned` rows replace item volumes by v_learned of SCORES/<set>/model_sam__runmeal_sam/preds_items.csv.
plated   GT-mask plated runs (eval.plated_attr_run): item id = GT id; a same-name merge leaves the absorbed GT ids without an item (already 'missed' in the old numbers).
Reserved sets (v4test / v4novel / fresh_* SAM replay) are only read for `rmlearn`, whose v4 numbers are already published; samlift refuses them.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval.honest_metric import MD_HEAD, md_rows, metrics, scene_rows, summary
from eval.samlift_report import check_sets
from eval.synthstack_report import boot


def read_ov(f: Path):
    if not f.exists():
        return None
    return {tuple(map(int, k.split(","))): n for k, n in json.loads(f.read_text())["cnt"].items()}


def load_runs(root: Path, sets: list[str]) -> dict:
    out = {}
    for s in sets:
        for f in sorted((root / s).glob("*.json")):
            j = json.loads(f.read_text())
            if "error" not in j and j.get("gt_match"):
                out[f"{s}:{f.stem}"] = j
    return out


def samlift(a) -> list[str]:
    sets, vs = a.sets.split(","), a.variants.split(",")
    check_sets(sets)
    L = [f"SAM replay dev variants, sets {sets}; strict match = point IoU (lift.npz re-matched; scenes without overlap use the largest-GT proxy: counted below).\n", MD_HEAD]
    allrows, strict = {}, {}
    for v in vs:
        R = load_runs(Path(a.runs) / v, sets)
        rows, grows, noov = [], [], 0
        for sc, j in R.items():
            s, f = sc.split(":")
            ov = read_ov(Path(a.ov) / v / s / f"{f}.json")
            noov += ov is None
            r, g = scene_rows(j, sc, ov=ov)
            rows += r
            grows += g
        allrows[v] = rows
        L.append(md_rows(f"{v} ({len(R)} scenes{', %d without overlap' % noov if noov else ''})", summary(rows, grows, a.boot)))
        strict[v] = {(r["scene"], r["gid"]): (100.0 if r["missed"] else abs(r["est"] / r["vol"] - 1) * 100) for r in rows}
    base = vs[0]
    L += [f"\nPaired change of strict median APE (missed = 100 %) vs `{base}`, scene-clustered bootstrap (negative = better):\n", "| variant | change [95 % CI] |\n|---|---|"]
    for v in vs[1:]:
        ks = sorted(set(strict[base]) & set(strict[v]))
        sc = np.array([k[0] for k in ks], object)
        d, ci = boot(sc, np.array([strict[v][k] for k in ks]), np.array([strict[base][k] for k in ks]), n=a.boot)
        L.append(f"| {v} | {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] |")
    L += ["\nMissed GT items by reason (pooled over scenes), % of scored GT items:\n", "| variant | blob (owned by a prediction assigned to another GT item) | dropped | no lifted points | other |\n|---|---|---|---|---|"]
    for v in vs:
        r = allrows[v]
        L.append(f"| {v} | " + " | ".join(f"{100 * sum(x['why'] == w for x in r) / len(r):.1f}" for w in ("blob", "dropped", "no lifted points", "other")) + " |")
    return L


def rmlearn(a) -> list[str]:
    sc_root = Path(a.scores)
    L = []
    specs = [("fresh (89 scenes)", "sam", ["fresh_test", "fresh_novel"], "fresh"), ("fresh, unseen categories", "sam", ["fresh_novel"], "fresh"),
             ("v4 test (not pristine)", "sam", ["v4test"], "v4test"), ("v4 novel (not pristine)", "sam", ["v4novel"], "v4novel"),
             ("fresh (89), GT masks", "gt", ["fresh_test", "fresh_novel"], "fresh")]
    for pick in ("largest",):      # pick='best' (member the blob fits best) gives identical rows here: the blob volume ~ the sum, so the largest member always fits best
        L += ["strict match = largest-GT-volume member (proxy; no lift.npz kept for these runs)\n", MD_HEAD]
        for nm, cond, sets, sp in specs:
            R = {}
            for s in sets:
                R.update(load_runs(Path(a.runs) / cond, [s]))
            lv = {}
            pc = sc_root / sp / f"model_{'sam' if cond == 'sam' else 'gt'}__runmeal_{cond}" / "preds_items.csv"
            for r in csv.DictReader(open(pc)):
                lv[(r["scene"], int(r["item_id"]))] = float(r["v_learned"])
            sv = {}
            for lab, use in (("run_meal", False), ("+ learned", True)):
                rows, grows = [], []
                for sc, j in R.items():
                    ov = {i: lv[(sc, i)] for i in [int(i["id"]) for i in j["items"]] if (sc, i) in lv} if use else None
                    r, g = scene_rows(j, sc, pick=pick, override=ov)
                    rows += r
                    grows += g
                L.append(md_rows(f"{nm}: {lab} ({len(R)} scenes)", summary(rows, grows, a.boot)))
                sv[lab] = {(r["scene"], r["gid"]): (100.0 if r["missed"] else 100 * abs(r["est"] / r["vol"] - 1)) for r in rows}
            ks = sorted(sv["run_meal"])
            d, ci = boot(np.array([k[0] for k in ks], object), np.array([sv["+ learned"][k] for k in ks]), np.array([sv["run_meal"][k] for k in ks]), n=a.boot)
            L.append(f"| *paired change, strict missed = 100 %, learned - run_meal: {nm}* | | | {d:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}] | | | | |")
    return L


def plated(a) -> list[str]:
    I = {}
    for r in csv.DictReader(open(a.items)):
        I[(r["ds"], r["scene"], int(r["id"]))] = float(r["gt"])
    L = ["| run | GT items | old (= predicted items only; unmatched dropped) | strict, missed = 100 % | group-sum (survivor + absorbed GT vs survivor volume) | group-sum, unmatched = 100 % | % GT missed |", "|---|---|---|---|---|---|---|"]
    for spec in a.runs.split(","):
        rel, ds = spec.split(":")
        rows, grows = [], []
        for f in sorted((Path(a.root) / rel).glob("*.json")):
            j = json.loads(f.read_text())
            if "error" in j:
                continue
            sc = j["scene"]
            mg = {int(k): int(v) for k, v in ((j.get("merge") or {}).get("merged") or {}).items()}
            vol = {int(i.get("gt_id", i["id"])): i.get("volume_ml") for i in j["items"] if i.get("volume_ml") is not None}
            dropped = {int(d["id"]) for d in (j.get("dropped") or [])}
            gts = {g: v for (d, s, g), v in I.items() if d == ds and s == sc}
            for g, v in gts.items():
                why = "" if g in vol else "blob" if g in mg else "dropped" if g in dropped else "other"
                rows.append({"scene": f"{ds}:{sc}", "gid": g, "vol": v, "est": vol.get(g), "est_prop": None, "item": g, "n_group": 1, "missed": g not in vol, "why": why})
            for i, e in vol.items():
                mem = [i] + [s for s, d in mg.items() if d == i]
                if i in gts:
                    grows.append({"scene": f"{ds}:{sc}", "item": i, "n_gt": len(mem), "est": float(e), "gt": float(sum(gts.get(m, 0.0) for m in mem))})
        s = summary(rows, [g for g in grows if g["gt"] > 0], a.boot)
        L.append(f"| {rel} ({ds}) | {s['n_gt']} | {s['strict_pred'][0]:.1f} [{s['strict_pred'][1]:.1f}, {s['strict_pred'][2]:.1f}] | {s['strict'][0]:.1f} [{s['strict'][1]:.1f}, {s['strict'][2]:.1f}] | "
                 f"{s['group'][0]:.1f} [{s['group'][1]:.1f}, {s['group'][2]:.1f}] | {s['group_u100'][0]:.1f} | {s['missed_pct']:.1f} |")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["samlift", "rmlearn", "plated"])
    ap.add_argument("--runs")
    ap.add_argument("--ov")
    ap.add_argument("--variants", default="default,mn,msn,mi,mig,ln,sp_mn,sp_msn,sp_mi,sp_mig")
    ap.add_argument("--sets", default="gtrain,gval,v3train,v3val")
    ap.add_argument("--scores")
    ap.add_argument("--root")
    ap.add_argument("--items", default="results/error_budget/synth/items.csv")
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    t = "\n".join({"samlift": samlift, "rmlearn": rmlearn, "plated": plated}[a.cmd](a)) + "\n"
    if a.out:
        a.out.write_text(t)
    print(t)


if __name__ == "__main__":
    main()
