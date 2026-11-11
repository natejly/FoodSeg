"""SAM 3D x carve fusion on MF3D / NV-3D single-item orbit scans (one JSON row per scan, restartable, shardable).

    cd pipeline; python -m eval.s3dfuse_run --scans E2E/orbit --sam-root DATA/sam3d_mf3d --keys-file keys.txt --out OUT \
        [--gtmesh GT_DIR --gtsurf DATA/sam3d_mf3d/gt] [--shard K --nshards N]

Runs foodscan.run_meal.run with the PINNED flags of sam3d_fuse.hook (carve stack defaults, no pose refine / support-local / dish surface, fuse stride 2
conf 2: reproduces the recorded MF3D / NV-3D default bit for bit), captures the carve grid, then sam3d_fuse.analyze.analyze with the saved SAM 3D views
(<sam-root>/views/<key>__i1__f*.npz + sam3d_out). Read-only on foodscan / eval.sam3d_real.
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


def oracle_name(gt: dict) -> str:
    return gt["category"].lower().replace("(bowl)", "").replace("_", " ").strip()


def load_gt(key: str, gt: dict, gtmesh: Path | None, gtsurf: Path | None):
    if gtmesh is None or not (gtmesh / f"{key}.npz").exists():
        return None
    import trimesh
    z = np.load(gtmesh / f"{key}.npz")
    m = trimesh.Trimesh(z["verts"].astype(float), z["faces"], process=False)
    mv = gt.get("mesh_vol")
    out = {"mesh": m, "vol_m3": float(m.volume) if m.is_watertight and m.volume > 0 else None,
           "vol_ref": float(mv) * 1e-6 if mv is not None and np.isfinite(mv) else None}      # exact mesh volume of the GT object when the sheet says watertight
    if gtsurf is not None and (gtsurf / f"{key}.npz").exists():
        s = np.load(gtsurf / f"{key}.npz")
        out.update(surf=s["surf"].astype(float), hidden=s["hidden"])
    else:
        out.update(surf=np.asarray(trimesh.sample.sample_surface(m, 20000, seed=0)[0]), hidden=None)
    return out


def one(key: str, a) -> dict:
    from foodscan.hull_excess import excess_ml, hull_features
    from sam3d_fuse import analyze as AN
    from sam3d_fuse.hook import run_with_capture
    from common import Frame
    t0 = time.time()
    scan = a.scans / key
    gj = json.loads((scan / "gt.json").read_text())
    row = dict(key=key, category=gj.get("category"), watertight=bool(gj.get("watertight")), sheet_vol=gj.get("vol_gt"), mesh_vol=gj.get("mesh_vol"),
               truth_src=gj.get("truth_src"), extent_cm=gj.get("extent_cm"))
    caps, res = run_with_capture(scan, masks_dir=scan / "gt/masks", names=[oracle_name(gj)])
    carve = res["support"].get("carve", {})
    row.update(kind=(res["items"][0].get("kind") if res.get("items") else None), n_items=len(res.get("items", [])),
               default_ml=res["totals"]["volume_ml"], carve_used=bool(carve.get("used")), sigma_mm=carve.get("sigma_mm"), n_caps=len(caps),
               t_run=round(time.time() - t0, 1))
    if not caps or caps[-1]["grid"] is None:
        row["note"] = "no carve capture (auto gate off or no item)"
        return row
    cap = caps[-1]
    sg = None if carve.get("sigma_mm") is None else carve["sigma_mm"] / 1000
    from sam3d_fuse import fuse as F
    ctx = F.make_ctx(cap, sg)
    shell = F.shell_volume_ml(ctx, ctx.S)
    hf = hull_features(cap["grid"], cap["plane"], cap["views"], cap["min_votes"])
    row["check_default_ml"] = float(shell - excess_ml("frac", hf, shell, True))     # must equal default_ml (frac default stack)
    mv = gj.get("mesh_vol")
    use_gt = (bool(gj.get("watertight")) and mv is not None and np.isfinite(mv)) or gj.get("truth_src") not in (None, "ref")
    gt = load_gt(key, gj, a.gtmesh, a.gtsurf) if use_gt else None
    vfs = sorted((a.sam_root / "views").glob(f"{key}__i1__f*.npz"))
    frames = [Frame(v.stem.split("__f")[-1], v, a.sam_root / "sam3d_out") for v in vfs if (a.sam_root / "sam3d_out" / f"{v.stem}__pm.npz").exists()]
    row["n_sam"] = len(frames)
    row.update(AN.analyze(cap, sg, frames, gt, log=lambda s: print(key, s, flush=True)))
    row["seconds_total"] = round(time.time() - t0, 1)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--sam-root", type=Path, required=True)
    ap.add_argument("--keys-file", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gtmesh", type=Path, default=None)
    ap.add_argument("--gtsurf", type=Path, default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    keys = [k.strip() for k in a.keys_file.read_text().splitlines() if k.strip()]
    for i, key in enumerate(keys):
        dst = a.out / f"{key}.json"
        if i % a.nshards != a.shard or dst.exists():
            continue
        try:
            row = one(key, a)
        except Exception:                                                # noqa: BLE001
            row = dict(key=key, error=traceback.format_exc()[-1500:])
            print("FAIL", key, row["error"], flush=True)
        dst.write_text(json.dumps(row, default=float))
        print("done", key, {k: row.get(k) for k in ("default_ml", "check_default_ml", "shell_only_ml", "seconds_total")}, flush=True)


if __name__ == "__main__":
    main()
