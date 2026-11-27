"""Smoke report for v5 scenes: sensor statistics vs real / v4, preview montages, run_meal sanity.

    python -m eval.synthv5_smoke_report OUT_DIR --scans SCAN_DIR [...] [--v4-stats v4_stats.json] [--real real_stats.json]
                                        [--runs RUNS_ROOT --set-name NAME] [--previews 2]
Writes OUT_DIR/sensor_table.md, sensor_v5_smoke.json, preview_<scene>.png, runmeal_sanity.md (when --runs is given).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from eval.lidar_fit_real import food_mask
from eval.lidar_validate import pooled_real, table
from foodscan.loader import Scan
from synth.lidar_stats import Acc


def scan_stats(p: Path, stride: int = 4) -> dict:
    sc = Scan(p, poses="arkit")
    acc = Acc()
    md = p / "gt/masks"
    for f in sc.good_frames(stride):
        acc.add(f.depth(), f.confidence(), f.K_depth, food_mask(md, f.index, f.depth_size))
    s = acc.summary()
    s["scan"] = p.name
    return s


def preview(p: Path, out: Path, frames=(0, 12)) -> None:
    sc = Scan(p, poses="arkit")
    cmap = np.array([[68, 1, 84], [59, 82, 139], [33, 145, 140], [94, 201, 98], [253, 231, 37]], float)

    def color(d, lo, hi):
        t = np.clip((d - lo) / (hi - lo), 0, 1) * 4
        i = np.minimum(t.astype(int), 3)
        return (cmap[i] * (1 - (t - i))[..., None] + cmap[i + 1] * (t - i)[..., None]).astype(np.uint8)

    rows = []
    for k in frames:
        f = sc.frames[min(k, len(sc.frames) - 1)]
        rgb = np.asarray(Image.fromarray(f.rgb()).resize((384, 288)))
        d = f.depth(); c = f.confidence()
        lo, hi = np.percentile(d[d > 0], [2, 98])
        dc = np.asarray(Image.fromarray(color(d, lo, hi)).resize((384, 288), Image.NEAREST))
        cc = np.asarray(Image.fromarray(np.array([[200, 40, 40], [230, 200, 60], [40, 60, 60]], np.uint8)[c]).resize((384, 288), Image.NEAREST))
        gx, gy = np.gradient(d.astype(np.float64))
        sh = np.clip(128 + 4000 * gx, 0, 255).astype(np.uint8)       # shaded relief: shows the smooth field and the edge ramp
        sh = np.asarray(Image.fromarray(sh).resize((384, 288), Image.NEAREST).convert("RGB"))
        rows.append(np.concatenate([rgb, dc, cc, sh], 1))
    Image.fromarray(np.concatenate(rows, 0)).save(out)


def runmeal_sanity(runs: Path, name: str, scenes: list[str]) -> str:
    """Per scene: run_meal items, GT items (scored), matched ones (status 'matched'), per-item APE of the owner's volume vs the GT item's, dish-total error."""
    L = ["| cond | scene | run items | GT items scored | matched | per-item APE % (median / list) | dish total APE % | seconds |", "|---|---|---|---|---|---|---|---|"]
    for cond in ("gt", "sam"):
        for s in scenes:
            f = runs / cond / name / f"{s}.json"
            if not f.exists():
                L.append(f"| {cond} | {s} | (no result) | | | | | |")
                continue
            r = json.loads(f.read_text())
            if "error" in r:
                L.append(f"| {cond} | {s} | ERROR {r['error'][:60]} | | | | | |")
                continue
            vol = {it["id"]: it.get("volume_ml") for it in r["items"]}
            gi = [g for g in (r.get("gt_match") or {}).get("gt_items", []) if g.get("scored")]
            ape = [abs(vol[g["owner"]] - g["volume_ml"]) / g["volume_ml"] * 100 for g in gi
                   if g.get("status") == "matched" and g.get("owner") in vol and vol[g["owner"]] is not None]
            tot_gt = sum(g["volume_ml"] for g in gi)
            tot_run = sum(v for v in vol.values() if v is not None)
            L.append(f"| {cond} | {s} | {len(r['items'])} | {len(gi)} | {len(ape)} | "
                     + (f"{np.median(ape):.1f} / " + ", ".join(f"{x:.0f}" for x in ape) if ape else "-")
                     + f" | {abs(tot_run - tot_gt) / tot_gt * 100 if tot_gt else float('nan'):.1f} | {r.get('seconds')} |")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--scans", nargs="+", type=Path, required=True)
    ap.add_argument("--real", type=Path, default=None)
    ap.add_argument("--v4-stats", type=Path, default=None)
    ap.add_argument("--analytic", type=Path, default=None, help="validate_analytic.json (adds the analytic-scene columns)")
    ap.add_argument("--runs", type=Path, default=None)
    ap.add_argument("--set-name", default="v5smoke")
    ap.add_argument("--previews", type=int, default=2)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = [scan_stats(p) for p in a.scans]
    (a.out / "sensor_v5_smoke.json").write_text(json.dumps(rows, indent=1, default=float))
    if a.real:
        res = {"real": pooled_real(json.loads(a.real.read_text())), "sim": {}}
        extra = {}
        if a.v4_stats:
            extra["legacy, Blender v4 (n=%d)" % len(json.loads(a.v4_stats.read_text()))] = json.loads(a.v4_stats.read_text())
        extra["iphone_v1, Blender v5 (n=%d)" % len(rows)] = json.loads(json.dumps(rows, default=float))
        (a.out / "sensor_table.md").write_text(table(res, extra))
        print((a.out / "sensor_table.md").read_text())
    for p in a.scans[: a.previews]:
        preview(p, a.out / f"preview_{p.name}.png")
    if a.runs:
        t = runmeal_sanity(a.runs, a.set_name, [p.name for p in a.scans])
        (a.out / "runmeal_sanity.md").write_text(t)
        print(t)


if __name__ == "__main__":
    main()
