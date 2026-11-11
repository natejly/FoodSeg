"""SAM 3D x carve fusion on the two real phone scans (4 item-scans). Refined poses + support-local (the real-scan default of REAL_AND_DEFAULTS.md).

    cd pipeline; python -m eval.s3dfuse_real --views VIEWDIR_ROOT --sam-root DATA/sam3d_real_more30 --out OUT [--max-views 16] [--no-refine]

VIEWDIR_ROOT/<scan>/ = symlinked scan (rgb depth conf frames.jsonl meta.json smooth_depth) + masks/ (saved SAM 3 masks); names from --names.
Truth = eval/sam3d_real/improve/scans.json (mass / handbook density, not a measured volume). One JSON row per scan x item.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
RKW = {"use_masks": True, "raw": True, "stride": 2, "win": 5, "w_sil": 1, "w_obj": 1.0, "rule": "object"}
TRUTH = {"kiwi": 90.5, "sweet potato": 252.0}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--views", type=Path, required=True)
    ap.add_argument("--sam-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scans", default="20261017_212836_scan,20261017_213105_scan")
    ap.add_argument("--names", default="sweet potato,kiwi")
    ap.add_argument("--max-views", type=int, default=16)
    ap.add_argument("--no-refine", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    from sam3d_fuse import analyze as AN
    from sam3d_fuse.place import Frame
    from sam3d_fuse import fuse as F
    from sam3d_fuse.hook import run_with_capture
    from foodscan.hull_excess import excess_ml, hull_features
    kw = dict(pose_refine=not a.no_refine, pose_refine_kw=dict(RKW) if not a.no_refine else None, support_local=not a.no_refine,
              fuse_stride=2, fuse_min_conf=2)
    for scan in a.scans.split(","):
        t0 = time.time()
        try:
            caps, res = run_with_capture(a.views / scan, masks_dir=a.views / scan / "masks", names=a.names.split(","), **kw)
        except Exception:                                                # noqa: BLE001
            print("FAIL run", scan, traceback.format_exc()[-1500:], flush=True)
            continue
        names = {i["id"]: i["name"] for i in res["items"]}
        carve = res["support"].get("carve", {})
        sg = None if carve.get("sigma_mm") is None else carve["sigma_mm"] / 1000
        for cap in caps:
            iid, nm = cap["item_id"], names.get(cap["item_id"])
            dst = a.out / f"{scan}__{(nm or str(iid)).replace(' ', '_')}.json"
            if dst.exists():
                continue
            try:
                ctx = F.make_ctx(cap, sg)
                shell = F.shell_volume_ml(ctx, ctx.S)
                hf = hull_features(cap["grid"], cap["plane"], cap["views"], cap["min_votes"])
                default = [i for i in res["items"] if i["id"] == iid][0]["volume_ml"]
                vfs = sorted((a.sam_root / "views").glob(f"{scan}__{nm.replace(' ', '_')}__f*.npz"))
                vfs = [vfs[i] for i in np.unique(np.linspace(0, len(vfs) - 1, min(a.max_views, len(vfs))).round().astype(int))]
                frames = [Frame(v.stem.split("__f")[-1], v, a.sam_root / "sam3d_out") for v in vfs if (a.sam_root / "sam3d_out" / f"{v.stem}__pm.npz").exists()]
                row = dict(key=f"{scan}__{nm}", category=nm, scan=scan, item=nm, watertight=False, mesh_vol=None, sheet_vol=TRUTH[nm], truth_src="mass/density",
                           default_ml=default, check_default_ml=float(shell - excess_ml("frac", hf, shell, True)), n_sam=len(frames), sigma_mm=carve.get("sigma_mm"),
                           refine=not a.no_refine)
                row.update(AN.analyze(cap, sg, frames, None, log=lambda s: print(scan, nm, s, flush=True)))
            except Exception:                                            # noqa: BLE001
                row = dict(key=f"{scan}__{nm}", error=traceback.format_exc()[-1500:])
                print("FAIL", scan, nm, row["error"], flush=True)
            dst.write_text(json.dumps(row, default=float))
            print("done", row.get("key"), {k: row.get(k) for k in ("default_ml", "check_default_ml", "shell_only_ml")}, flush=True)
        print("scan", scan, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
