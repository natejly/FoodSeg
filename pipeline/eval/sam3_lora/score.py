"""Strict benchmark scoring of one or two arms (spec "Evaluation (pre-registered)"), from eval.samlift_run outputs + eval.samlift_freed overlap files.

    python -m eval.sam3_lora.score --runs ROOT --ov OVROOT --sets dev... --arm stock [--vs lora] --out FILE.json

Every row must carry mask_source in {sam3, sam3_lora} (eval.honest_metric.check_mask_source, require_source=True): a row without it, or with gt/oracle, aborts the scoring.
Per arm: strict median APE with scene-clustered bootstrap CI (10,000 resamples, seed 0), group-sum, old proportional metric, % GT missed, merge share (scored GT items inside a kept item that owns >= 2),
dish-total median APE.  With --vs: paired per-GT-item difference (--vs minus --arm) with the same bootstrap (eval.synthstack_report.boot).  Also records commits / numerics found in the rows.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from eval.honest_metric import ape, boot_median, metrics, scene_rows
from eval.samlift_report import check_sets, gt_rows, load
from eval.samprompt_strict_paired import per_item
from eval.synthstack_report import boot


def arm_summary(runs: dict, ovroot: Path, v: str) -> dict:
    rows, grows, tot, merged_n, n_gt = [], [], [], 0, 0
    meta = Counter()
    for scn, j in runs.items():
        s_, f_ = scn.split(":", 1)
        p = ovroot / v / s_ / f"{f_}.json"
        ov = {tuple(map(int, k.split(","))): n for k, n in json.loads(p.read_text())["cnt"].items()} if p.exists() else None
        r_, g_ = scene_rows(j, scn, ov=ov, require_source=True)
        rows += r_
        grows += g_
        meta[json.dumps({k: j.get(k) for k in ("mask_source", "git_commit", "arm", "pipeline_version")} | {"tf32": (j.get("numerics") or {}).get("tf32_matmul")}, sort_keys=True)] += 1
        gr = gt_rows(j, scn)
        n_gt += len(gr)
        merged_n += sum(g["status"] == "merged" for g in gr)
        st = j["gt_match"].get("scored_total_ml")
        if st:
            tot.append((scn, float(ape(sum(float(i.get("volume_ml") or 0) for i in j["items"]), st))))
    m = metrics(rows, grows)
    out = {"scenes": len(runs), "n_gt": len(rows), "meta": dict(meta),
           "missed_pct": 100.0 * sum(r["missed"] for r in rows) / len(rows), "merged_share_pct": 100.0 * merged_n / n_gt,
           "dish_total_median_ape": [float(np.median([t for _, t in tot])), *boot_median(np.array([t for _, t in tot]), np.array([s for s, _ in tot], object))[1:]]}
    for k in ("strict", "strict_pred", "prop", "group"):
        out[k] = list(boot_median(*m[k]))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--arm", required=True)
    ap.add_argument("--vs", default=None, help="second arm, reported as (vs - arm)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--look", action="store_true", help="allow reserved held-out sets (v5 final run only)")
    a = ap.parse_args(argv)
    sets = a.sets.split(",")
    check_sets(sets, a.look)
    res = {}
    arms = [a.arm] + ([a.vs] if a.vs else [])
    loaded = {v: load(a.runs, v, sets) for v in arms}
    for v in arms:
        res[v] = arm_summary(loaded[v], a.ov, v)
    if a.vs:
        d = {v: per_item(loaded[v], a.ov, v, require_source=True) for v in arms}
        keys = sorted(set(d[arms[0]]) & set(d[arms[1]]))
        sc = np.array([k[0] for k in keys], object)
        for c, name in ((0, "strict"), (1, "group")):
            x = np.array([d[a.vs][k][c] for k in keys], float)
            y = np.array([d[a.arm][k][c] for k in keys], float)
            dd, ci = boot(sc, x, y)
            res[f"paired_{name}_{a.vs}_minus_{a.arm}"] = [dd, float(ci[0]), float(ci[1])]
        res["paired_items"] = len(keys)
        res["merged_share_delta_pp"] = res[a.vs]["merged_share_pct"] - res[a.arm]["merged_share_pct"]
    a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
