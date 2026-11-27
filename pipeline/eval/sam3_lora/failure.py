"""Where a LoRA arm helps and hurts vs the stock arm, per scored GT item (dev analysis, Task 4; reads the run / overlap files of eval.sam3_lora.score).

    python -m eval.sam3_lora.failure --runs ROOT --ov OVROOT --list SPLIT.txt --sets s1,s2 --arm stock --vs lora [--out FILE.md]

Strata (by the STOCK arm's refined status of the GT item, eval.samlift_report.gt_rows): merged (its kept item owns >= 2 GT items), missed (dropped / no lifted points /
unmatched), clean (owns only this item); plus scene container (bowl / plate) and the per-arm kept items that own no GT item (orphans: container pieces, fragments)
and GT items flagged split. Per stratum: n, median strict APE of both arms, the median gap (median APE of vs minus median APE of arm; eval.synthstack_report.boot, the same statistic as score.py's paired_strict) with its scene-clustered paired bootstrap CI
(10,000 resamples, seed 0), the median of the per-item paired differences, and the share of items whose APE got worse by > 10 points.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from eval.samlift_report import gt_rows
from eval.samprompt_strict_paired import per_item
from eval.sam3_lora.score import expected_scenes, load_strict
from eval.synthstack_report import N_BOOT, boot


def analyse(runs: Path, ov: Path, lst: Path, sets: list[str], arm: str, vs: str) -> dict:
    exp = expected_scenes(lst, sets)
    L = {v: load_strict(runs, v, sets, exp)[0] for v in (arm, vs)}
    P = {v: per_item(L[v], ov, v, require_source=True, require_ov=True) for v in (arm, vs)}
    keys = sorted(set(P[arm]) & set(P[vs]))
    G = {v: {(g["scene"], g["gid"]): g for scn, j in L[v].items() for g in gt_rows(j, scn)} for v in (arm, vs)}
    strat = {}
    for k in keys:
        a, b = G[arm][k], G[vs][k]
        s = "merged" if a["status"] == "merged" else ("clean" if a["status"] == "matched" else "missed")
        strat.setdefault(f"stock status: {s}", []).append(k)
        strat.setdefault(f"container: {a['container']}", []).append(k)
        strat.setdefault(f"{arm} status {a['status']} -> {vs} status {b['status']}", []).append(k)
        if a["stacked"]:
            strat.setdefault("stacked on another item", []).append(k)
    strat["all"] = keys
    rows = {}
    for name, ks in sorted(strat.items()):
        sc = np.array([k[0] for k in ks], object)
        x = np.array([P[arm][k][0] for k in ks], float)
        y = np.array([P[vs][k][0] for k in ks], float)
        d, ci = boot(sc, y, x, N_BOOT, 0)
        rows[name] = {"n": len(ks), f"{arm}_median": float(np.median(x)), f"{vs}_median": float(np.median(y)), "median_gap": float(d), "ci": [float(ci[0]), float(ci[1])],
                      "median_diff": float(np.median(y - x)), "worse_gt10_pct": 100.0 * float(np.mean(y - x > 10)), "better_gt10_pct": 100.0 * float(np.mean(x - y > 10))}
    extra = {}
    for v in (arm, vs):
        orph = sum(1 for j in L[v].values() for i, it in j["gt_match"]["items"].items() if not it.get("gt_ids"))
        kept = sum(len(j["items"]) for j in L[v].values())
        extra[v] = {"kept_items": kept, "orphan_items": orph, "gt_split_flag": sum(g["split"] for g in G[v].values()),
                    "statuses": dict(Counter(g["status"] for g in G[v].values()))}
    return {"strata": rows, "per_arm": extra, "n_items": len(keys)}


def to_md(r: dict, arm: str, vs: str) -> str:
    out = [f"| stratum | n | {arm} median APE | {vs} median APE | median gap ({vs}-{arm}) [95% CI] | median of per-item diffs | worse by >10 pts | better by >10 pts |", "|---|---|---|---|---|---|---|---|"]
    for k, v in r["strata"].items():
        out.append(f"| {k} | {v['n']} | {v[arm + '_median']:.1f} | {v[vs + '_median']:.1f} | {v['median_gap']:+.1f} [{v['ci'][0]:+.1f}, {v['ci'][1]:+.1f}] | {v['median_diff']:+.1f} | {v['worse_gt10_pct']:.0f} % | {v['better_gt10_pct']:.0f} % |")
    out += ["", "| arm | kept items | kept items owning no GT item (orphans) | GT items flagged split | GT status counts |", "|---|---|---|---|---|"]
    out += [f"| {a} | {e['kept_items']} | {e['orphan_items']} | {e['gt_split_flag']} | {e['statuses']} |" for a, e in r["per_arm"].items()]
    return "\n".join(out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--arm", default="stock")
    ap.add_argument("--vs", default="lora")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    r = analyse(a.runs, a.ov, a.list, a.sets.split(","), a.arm, a.vs)
    md = to_md(r, a.arm, a.vs)
    print(md)
    if a.out:
        a.out.write_text(md + "\n")
        a.out.with_suffix(".json").write_text(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
