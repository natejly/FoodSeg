"""Geometry gate for the main path: foodscan.main.run in oracle mode (GT masks + category name) on the e2e orbit scans.

    python -m eval.main_oracle_gate SCANS OUT [--keys a,b] [--shard i --nshards n]

Same scans, names, masks and view handling as `eval.mf3d_e2e_run ... A --volume auto` (the harness VERIFY_FINAL.md was measured with),
but through foodscan.main.run, so SETTINGS and the result conversion are what is tested. Writes OUT/A/orbit/<key>.json with
{"key", "result": {"items": ...}} (the shape demo_app_verify/cmp.py reads) plus OUT/main/<key>/{result.json,overlay.png}."""
import argparse
import json
import sys
import time
import traceback
from pathlib import Path

from eval.mf3d_e2e_run import make_view, oracle_name
from foodscan import main as fm

ap = argparse.ArgumentParser()
ap.add_argument("scans", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--keys", default="")
ap.add_argument("--poses", default="arkit", help="Scan poses. The simulated orbit scans have 12-17 deg steps at synthetic timestamps, which "
                "poses=auto (the main path's setting) reads as an ARKit runaway and re-estimates by depth odometry; the verified harness "
                "forces 'arkit'. 'auto' reproduces the main path's own behaviour on these scans (first gate run: 4.6 % / 4.1 %).")
ap.add_argument("--shard", type=int, default=0)
ap.add_argument("--nshards", type=int, default=1)
a = ap.parse_args()
if a.poses != "auto":     # foodscan.main.run has no poses option (real scans always use auto); force it for the simulated scans only
    import functools
    from foodscan import run_meal
    run_meal.run = functools.partial(run_meal.run, poses=a.poses)
keys = sorted(p.parent.name for p in (a.scans / "orbit").glob("*/gt.json"))
if a.keys:
    keys = [k for k in keys if k in a.keys.split(",")]
for i, key in enumerate(keys):
    dst = a.out / "A" / "orbit" / f"{key}.json"
    if i % a.nshards != a.shard or dst.exists():
        continue
    dst.parent.mkdir(parents=True, exist_ok=True)
    src = a.scans / "orbit" / key
    t = time.time()
    try:
        gt = json.loads((src / "gt.json").read_text())
        view = make_view(src, a.out / "views" / key)
        r = fm.run(view, a.out / "main" / key, names=[oracle_name(gt)], masks_dir=src / "gt/masks")
        row = {"key": key, "result": {"items": r["items"], "status": r["status"]}}
    except Exception as e:  # noqa: BLE001
        row = {"key": key, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
    dst.write_text(json.dumps(row, default=float))
    print(f"{key}: {'ERR ' + row['error'] if 'error' in row else 'ok %.1fs' % (time.time() - t)}", flush=True)
