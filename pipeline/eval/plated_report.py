"""Tables for the plated run_meal work (numpy only; runs anywhere).

    python -m eval.plated_report ROOT DS --variants B,A,... [--ref B] [--items results/error_budget/synth/items.csv] [--status B]

ROOT/<variant>/<scene>.json as written by eval.plated_attr_run or eval.final_synth_run (items[].gt_id or id, volume_ml; optional dropped / merge / lift_counts).
Prints: per variant (items matched in EVERY listed variant, paired) median APE / signed / change vs --ref with scene-cluster paired bootstrap CI; the same by subset;
scene TOTAL volume error (sum of all pipeline items vs sum of all GT items of the scene, scenes where the variant produced a result); with --status VARIANT the
cause of every unmatched GT item (merged / dropped / not lifted / other).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval.synthstack_report import boot

SUBS = {"all": lambda r, g, t: True, "isolated": lambda r, g, t: r["stacked"] != "True", "stacked": lambda r, g, t: r["stacked"] == "True",
        "rigid": lambda r, g, t: r["source"] == "nv3d", "soft/pile": lambda r, g, t: r["source"] == "procedural_piece",
        "leaf": lambda r, g, t: r["source"] == "procedural_leaves", "topping/sauce": lambda r, g, t: r["source"] == "procedural_topping",
        "bowl": lambda r, g, t: r["container"] == "bowl", "plate": lambda r, g, t: r["container"] != "bowl",
        "size small": lambda r, g, t: g <= t[0], "size mid": lambda r, g, t: t[0] < g <= t[1], "size large": lambda r, g, t: g > t[1],
        "non-leaf": lambda r, g, t: r["source"] != "procedural_leaves"}


def load(root: Path, v: str) -> dict:
    out = {}
    for f in sorted((root / v).glob("*.json")):
        j = json.loads(f.read_text())
        if "error" not in j:
            out[j["scene"]] = j
    return out


def est_of(res: dict) -> dict:
    e = {}
    for sc, j in res.items():
        for it in j["items"]:
            g = it.get("gt_id", it["id"])
            if g and g > 0 and it.get("volume_ml") is not None:
                e[(sc, int(g))] = e.get((sc, int(g)), 0.0) + float(it["volume_ml"])
    return e


def status(j: dict, gid: int) -> str:
    if any(int(it.get("gt_id", it["id"])) == gid for it in j["items"]):
        return "matched"
    mg = {int(k): int(v) for k, v in ((j.get("merge") or {}).get("merged") or {}).items()}
    if gid in mg:
        return "merged into neighbour"
    if any(int(d["id"]) == gid for d in (j.get("dropped") or [])):
        return "dropped (< min points above support)"
    lc = (j.get("lift_counts") or {})
    n = lc.get(str(gid), lc.get(gid, 0))
    if n == 0:
        return "no lifted points"
    return f"other (lifted {n} pts)"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("ds")
    ap.add_argument("--variants", required=True)
    ap.add_argument("--ref", default=None)
    ap.add_argument("--items", type=Path, default=Path(__file__).resolve().parents[2] / "results/error_budget/synth/items.csv")
    ap.add_argument("--status", default=None)
    ap.add_argument("--subsets", action="store_true")
    ap.add_argument("--unmatched100", action="store_true", help="count GT items without a pipeline item as 100 %% error (estimate 0) instead of dropping them")
    a = ap.parse_args(argv)
    I = {(r["scene"], int(r["id"])): r for r in csv.DictReader(open(a.items)) if r["ds"] == a.ds}
    gt = {k: float(r["gt"]) for k, r in I.items()}
    terc = np.percentile(list(gt.values()), [100 / 3, 200 / 3])
    vs = a.variants.split(",")
    ref = a.ref or vs[0]
    R = {v: load(a.root, v) for v in vs}
    E = {v: est_of(R[v]) for v in vs}
    if a.unmatched100:
        for v in vs:
            E[v] = {k: E[v].get(k, 0.0) for k in gt if any(k[0] == sc for sc in R[v])}
    common = sorted(k for k in gt if all(k in E[v] for v in vs))
    scenes_all = sorted({k[0] for k in gt})
    print(f"## {a.ds}: {len(common)} of {len(gt)} GT items matched in all of {vs} (scenes with results: " + ", ".join(f"{v} {len(R[v])}" for v in vs) + ")\n")
    sets = {"all": common}
    if a.subsets:
        for sn, f in SUBS.items():
            sets[sn] = [k for k in common if f(I[k], gt[k], terc)]
    for sn, ks in sets.items():
        if len(ks) < 3:
            continue
        g = np.array([gt[k] for k in ks])
        sc = np.array([k[0] for k in ks])
        err = {v: 100 * (np.array([E[v][k] for k in ks]) / g - 1) for v in vs}
        print(f"### {sn} (n = {len(ks)})\n\n| variant | median APE | median signed | mean APE | <5 % | <10 % | <20 % | change vs {ref} [95 % CI, scene-clustered] | worse / better (>0.5 pp) |\n|---|---|---|---|---|---|---|---|---|")
        for v in vs:
            ap_ = np.abs(err[v])
            d = ""
            wb = ""
            if v != ref:
                dd, ci = boot(sc, ap_, np.abs(err[ref]))
                d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
                wb = f"{int((ap_ - np.abs(err[ref]) > 0.5).sum())} / {int((ap_ - np.abs(err[ref]) < -0.5).sum())}"
            print(f"| {v} | {np.median(ap_):.1f} | {np.median(err[v]):+.1f} | {ap_.mean():.1f} | {int((ap_ < 5).sum())} | {int((ap_ < 10).sum())} | {int((ap_ < 20).sum())} | {d} | {wb} |")
        print()
    # scene totals: every pipeline item of the scene vs every GT item of the scene
    gts = {s: sum(g for k, g in gt.items() if k[0] == s) for s in scenes_all}
    ok = [s for s in scenes_all if all(s in R[v] for v in vs)]
    print(f"### Scene TOTAL volume error ({len(ok)} scenes; sum of all pipeline items vs sum of all GT items)\n\n| variant | median APE | median signed | mean signed | mean APE | p90 APE | <5 % | <10 % | change vs {ref} [CI] |\n|---|---|---|---|---|---|---|---|---|")
    tot = {}
    for v in vs:
        tot[v] = 100 * (np.array([sum(float(it.get("volume_ml") or 0.0) for it in R[v][s]["items"]) for s in ok]) / np.array([gts[s] for s in ok]) - 1)
    for v in vs:
        t = tot[v]
        ap_ = np.abs(t)
        d = ""
        if v != ref:
            dd, ci = boot(np.array(ok), ap_, np.abs(tot[ref]))
            d = f"{dd:+.1f} [{ci[0]:+.1f}, {ci[1]:+.1f}]"
        print(f"| {v} | {np.median(ap_):.1f} | {np.median(t):+.1f} | {t.mean():+.1f} | {ap_.mean():.1f} | {np.percentile(ap_, 90):.1f} | {int((ap_ < 5).sum())} | {int((ap_ < 10).sum())} | {d} |")
    print()
    if a.status:
        from collections import Counter
        c, vols = Counter(), {}
        for k in gt:
            j = R[a.status].get(k[0])
            if j is None:
                s = "scene run failed"
            else:
                s = status(j, k[1])
            c[s] += 1
            vols.setdefault(s, []).append(gt[k])
        print(f"### GT items by status in {a.status} ({len(gt)} items)\n\n| status | n | median GT volume (mL) |\n|---|---|---|")
        for s, n in c.most_common():
            print(f"| {s} | {n} | {np.median(vols[s]):.1f} |")
        print()


if __name__ == "__main__":
    main()
