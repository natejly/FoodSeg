"""Re-finalize stored raw renders under noise variants and measure the sensor statistics (no Blender): the iphone_v2 tuning loop.

    python -m eval.lidar_tune_v2 OUT_DIR --specs SPECS_ROOT --raw RAW_ROOT --variants variants.json [--seed 5] [--stride 4]
    python -m eval.lidar_tune_v2 OUT_DIR --scans SCANS_ROOT        # stats of finished scans

variants.json: {"name": {"profile": "iphone_v2", "lidar": {LidarParams field: value}, "pose": {PoseNoiseParams field: value}}, ...}
Writes OUT_DIR/<name>/scans/<scene>/ and OUT_DIR/<name>.json = {"sensor": [Acc.summary per scene], "plane": [errbudget scan_stats per scene]}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval.errbudget_floor_depthstats import scan_stats as plane_stats
from eval.synthv5_smoke_report import scan_stats as sensor_stats
from synth.finalize import finalize


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--specs", type=Path)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--variants", type=Path)
    ap.add_argument("--scans", type=Path, help="stats only: measure the finished scans ROOT/s*/ (writes OUT/scans_stats.json in the same format), no re-finalize")
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--stride", type=int, default=4)
    ap.add_argument("--names", default="", help="comma list: only these variants (array tasks)")
    a = ap.parse_args()
    if a.scans:
        res = {"sensor": [], "plane": []}
        for o in sorted(p for p in a.scans.iterdir() if p.name.startswith("s") and (p / "gt.json").exists()):
            res["sensor"].append(sensor_stats(o, a.stride))
            res["plane"].append(plane_stats(o, 6))
            print(o.name, flush=True)
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out / "scans_stats.json").write_text(json.dumps(res, indent=1, default=float))
        return
    variants = json.loads(a.variants.read_text())
    scenes = sorted(p.name for p in a.raw.iterdir() if (p / "render_meta.json").exists())
    for name, v in variants.items():
        if a.names and name not in a.names.split(","):
            continue
        res = {"sensor": [], "plane": [], "variant": v}
        for sid in scenes:
            o = a.out / name / "scans" / sid
            finalize(a.specs / sid, a.raw / sid, o, seed=v.get("seed", a.seed), noise_profile=v.get("profile", "iphone_v2"),
                     overrides={"lidar": v.get("lidar", {}), "pose": v.get("pose", {})})
            res["sensor"].append(sensor_stats(o, a.stride))
            res["plane"].append(plane_stats(o, 6))
            print(name, sid, flush=True)
        (a.out / f"{name}.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
