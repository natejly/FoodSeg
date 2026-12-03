"""Paired per-item volume scoring of lidar_v3 variants vs iphone_v2 (same scenes, same RGB, same poses, same SAM masks / GT masks).

    python -m eval.lidarsim_score --runs RUNS --set tdsim --arms lidar_sam,v3p_sam,... --base lidar_sam --gen GEN --split dev|test|all --out OUT [--boot 10000]

Reuses eval.tdsim_score (rows, strict APE, scene-clustered bootstrap, paired deltas); adds (a) the DEV (scene number % 4 in 0,1) / TEST (2,3) filter, (b) item splits by
GT volume tertile AND by thin vs thick (GT item vertical extent from gt.json bbox_arkit: thin < THIN_MM), (c) the three conclusion checks as paired quantities
per sensor: GT masks vs SAM masks (cond gt - cond sam), clean-depth arm vs sensor arm, and v3 vs iphone_v2 (sensor effect) — each with scene-clustered CIs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import tdsim_score as T

THIN_MM = 15.0


def dev_test(n: int) -> str:
    return "dev" if n % 4 in (0, 1) else "test"


def heights(gen: Path, scenes) -> dict:
    """(scene, gid) -> vertical extent in mm (ARKit y axis) from the LiDAR scan's gt.json."""
    h = {}
    for sc in scenes:
        sid = sc.split(":")[-1]
        g = json.loads((gen / "scans" / sid / "gt.json").read_text())
        for it in g["items"]:
            b = it.get("bbox_arkit")
            if b:
                h[(sc, int(it["id"]))] = 1e3 * (b[1][1] - b[0][1])
    return h


def load(runs, arms, sset, split):
    R = {}
    for v in arms:
        rr, dd = T.rows_from_runs(Path(runs), v, sset, None, "raw")
        keep = lambda sc: split == "all" or dev_test(int("".join(c for c in sc.split(":")[1] if c.isdigit()) or 0)) == split   # noqa: E731
        R[v] = ([r for r in rr if keep(r["scene"])], [d for d in dd if keep(d["scene"])])
    common = set.intersection(*[{r["scene"] for r in rr} for rr, _ in R.values()])
    return {v: ([r for r in rr if r["scene"] in common], [d for d in dd if d["scene"] in common]) for v, (rr, dd) in R.items()}, common


def splits(rows, H, tert, htert=None):
    s = {"all": rows}
    for k in ("plate", "bowl"):
        s[k] = [r for r in rows if r.get("container") == k]
    s["small (GT vol tertile 1)"] = [r for r in rows if r["vol"] <= tert[0]]
    s["medium (tertile 2)"] = [r for r in rows if tert[0] < r["vol"] <= tert[1]]
    s["large (tertile 3)"] = [r for r in rows if r["vol"] > tert[1]]
    s[f"thin (< {THIN_MM:g} mm tall)"] = [r for r in rows if H.get((r["scene"], r["gid"]), 1e9) < THIN_MM]
    s[f"thick (>= {THIN_MM:g} mm)"] = [r for r in rows if H.get((r["scene"], r["gid"]), -1) >= THIN_MM]
    if htert:       # POST-HOC (the 15 mm threshold selected no item on DEV): height tertiles over the pooled scored items
        hh = lambda r: H.get((r["scene"], r["gid"]), np.nan)      # noqa: E731
        s[f"flat (height tertile 1, <= {htert[0]:.0f} mm)"] = [r for r in rows if hh(r) <= htert[0]]
        s[f"mid height (tertile 2)"] = [r for r in rows if htert[0] < hh(r) <= htert[1]]
        s[f"tall (height tertile 3, > {htert[1]:.0f} mm)"] = [r for r in rows if hh(r) > htert[1]]
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--set", default="tdsim")
    ap.add_argument("--arms", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--gen", type=Path, required=True)
    ap.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--pairs", default="", help="extra paired contrasts 'armA:armB,...' (A - B), e.g. v3p_gt:v3p_sam (GT masks vs SAM masks under v3)")
    a = ap.parse_args(argv)
    arms = a.arms.split(",")
    R, common = load(a.runs, arms, a.set, a.split)
    H = heights(a.gen, common)
    pooled = [r["vol"] for v in arms for r in R[v][0]]
    tert = tuple(np.percentile(pooled, [100 / 3, 200 / 3])) if pooled else (0.0, 0.0)
    hv = [H[(r["scene"], r["gid"])] for v in arms for r in R[v][0] if (r["scene"], r["gid"]) in H]
    htert = tuple(np.percentile(hv, [100 / 3, 200 / 3])) if hv else None
    md = [f"split={a.split} (DEV = scene number % 4 in 0,1), {len(common)} scenes common to all arms; GT-volume tertile cuts {tert[0]:.1f} / {tert[1]:.1f} mL; thin = vertical extent < {THIN_MM:g} mm. APE %, median [95 % scene-clustered bootstrap CI].", "",
          "| arm | n items / scenes | strict item median APE | per-name median APE | signed bias median % | dish median APE | dish signed median % | missed % |", "|---|---|---|---|---|---|---|---|"]
    res = {"split": a.split, "scenes": sorted(common), "tertiles_ml": tert, "height_tertiles_mm": htert, "arms": {}, "paired": {}}
    for v in arms:
        s = T.arm_stats(*R[v], B=a.boot)
        res["arms"][v] = s
        md.append(f"| {v} | {s['n_items']} / {s['n_scenes']} | {T.fmt(s['strict_median_ape'])} | {T.fmt(s['name_median_ape'])} | {T.fmt(s['signed_bias_median'])} | {T.fmt(s['dish_median_ape'])} | {T.fmt(s['dish_signed_median'])} | {s['missed_pct']:.1f} |")
    contrasts = [(v, a.base) for v in arms if v != a.base] + [tuple(p.split(":")) for p in a.pairs.split(",") if p]
    md += ["", "Paired differences (A - B; negative = A better), strict item APE, same (scene, GT item) rows:", "",
           "| A | B | split | n items / scenes | median B -> A | delta of medians | mean per-item delta |", "|---|---|---|---|---|---|---|"]
    for A_, B_ in contrasts:
        sa, sb = splits(R[A_][0], H, tert, htert), splits(R[B_][0], H, tert, htert)
        for k in sb:
            pr = T.paired(sa[k], sb[k], B=a.boot)
            res["paired"].setdefault(f"{A_} - {B_}", {})[k] = pr
            if pr["n"]:
                md.append(f"| {A_} | {B_} | {k} | {pr['n']} / {pr['n_scenes']} | {pr['median_b']:.1f} -> {pr['median_a']:.1f} | {T.fmt(pr['delta_median'])} | {T.fmt(pr['delta_mean'])} |")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "summary.json").write_text(json.dumps(res, indent=1, default=float))
    (a.out / "summary.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
