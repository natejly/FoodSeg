"""Stock analytic shapes (eval.hull_analytic S18, GT masks) under the NEW default (D) vs the mask-evidence flags (S, HS, ALL), run_meal called directly.

    python -m eval.real_defaults_analytic OUT --sets S18 --sigma 2|5c [--shard K --nshards N]
One JSON per (shape, sigma) in OUT/res with {D,S,HS,ALL: {vol, support_local, ...}}; truth_ml = tessellation volume.  Flat table, no plate: the support-local
estimate should be ~0 here.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np

from eval.hull_analytic import shape_sets

VARIANTS = {"D": {}, "S": {"support_local": True}, "HS": {"support_local": True, "halo_fix": True},
            "ALL": {"support_local": True, "halo_fix": True, "mask_carve": True}}


def main() -> None:
    from eval.mf3d_to_scan import render_scan
    from foodscan.run_meal import run
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--sets", default="S18")
    ap.add_argument("--sigma", default="2")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    sigma = float(a.sigma.rstrip("c")) / 1000
    if a.sigma.endswith("c"):
        from eval import hull_noise
        hull_noise.install()
    (a.out / "res").mkdir(parents=True, exist_ok=True)
    (a.out / "tmp").mkdir(parents=True, exist_ok=True)
    for i, (st, key, mesh, truth) in enumerate(shape_sets(a.sets.split(","))):
        if i % a.nshards != a.shard:
            continue
        f = a.out / "res" / f"{key}_s{a.sigma}.json"
        res = json.loads(f.read_text()) if f.exists() else {"key": key, "set": st, "sigma": a.sigma, "truth_ml": truth}
        todo = [v for v in VARIANTS if v not in res or "error" in res[v]]
        if not todo:
            continue
        t0 = time.time()
        tmp = Path(tempfile.mkdtemp(dir=a.out / "tmp"))
        try:
            render_scan(mesh, tmp, key, {"source": key}, "apple", np.random.default_rng(5000 + i), 960, sigma)
            sc = tmp / "orbit" / key
            for v in todo:
                try:
                    r = run(sc, masks_dir=sc / "gt/masks", names=["apple"], nutrition=False, poses="arkit", volume="auto", **{"pose_refine": False, "support_local": False, "dish_surface": "off", "fuse_stride": 2, "fuse_min_conf": 2, **VARIANTS[v]})
                    it = r["items"][0] if r.get("items") else {}
                    res[v] = {"vol": it.get("volume_ml"), "support_local": it.get("support_local"), "carve": (r.get("support") or {}).get("carve")}
                except Exception as e:                        # noqa: BLE001
                    res[v] = {"error": repr(e), "tb": traceback.format_exc()[-800:]}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        f.write_text(json.dumps(res, default=float))
        print(key, a.sigma, [v for v in todo if "error" in res[v]] or "ok", round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
