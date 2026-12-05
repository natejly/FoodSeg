"""s3deasy_smoke_volume: the end-to-end check of the smoke test (docs/S3D_EASY.md 0.9.13): do the SAM 3D meshes of the smoke scenes give a finite extent-scaled volume?  CPU (thesis environment).

    python -m tools.s3deasy_smoke_volume --views DIR --sam3d DIR --stock DIR --scenes s998001,s998043 --out FILE.json [--sensor ip]

Per scene and mask source (gt, sam): the item points, plane and poses of the iphone_v2 rung-B run of that source (`eval.s3deasy_stock` captures), the 12 views and their meshes -> `eval.s3deasy_fit.s_ext_item` (S_raw, S_ext in mL and the per-view numbers).
It reads NO truth: no true volume, no GT mask, no budget row is loaded; the numbers are NOT compared with anything and must not be used to tune (the smoke test only checks that the chain produces finite volumes).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from eval import s3deasy_fit as F


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--sam3d", type=Path, required=True)
    ap.add_argument("--stock", type=Path, required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--sensor", default="ip")
    a = ap.parse_args(argv)
    res, ok = {}, True
    for scene in a.scenes.split(","):
        for masks in ("gt", "sam"):
            files = sorted(a.views.glob(f"{masks}__{scene}__i*__f*.npz"))
            key = f"{scene}/{masks}"
            if not files:
                res[key] = {"error": "no views"}
                ok = False
                continue
            iids = sorted({int(re.search(r"__i(\d+)__f", f.name).group(1)) for f in files})
            run = F.load_run(a.stock / "captures" / f"EASY_T0_{a.sensor}_B_{masks}_stock" / scene / "run1")
            for iid in iids:
                fs = [f for f in files if f"__i{iid}__f" in f.name]
                item = F.make_item(run, iid, scene)
                r = F.s_ext_item(F.make_frames(fs, a.sam3d, run), item)
                r.update(n_item_points=int(len(item.P)), plane_d_item=float(item.d))
                res[f"{key}/i{iid}"] = r
                ok &= bool(r["S_ext"] is not None and np.isfinite(r["S_ext"]) and r["S_ext"] > 0 and r["S_raw"] is not None and np.isfinite(r["S_raw"]) and r["S_raw"] > 0)
    res["_ok"] = bool(ok)
    a.out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({k: (v if not isinstance(v, dict) else {x: v.get(x) for x in ("n_views", "n_meshes", "S_raw", "S_ext", "error")}) for k, v in res.items()}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
