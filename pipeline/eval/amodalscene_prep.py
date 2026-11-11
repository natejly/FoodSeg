"""Training rows for the learned separator: per scene, run the frozen harness (refined poses, GT dish support, GT masks, 24 views) in a work dir, build the
scene budget / candidates (amodal_scene.separator) and the GT per-voxel owner from the scene's own meshes, write rows to OUT/<scene>.npz, delete the work dir.

    python -m eval.amodalscene_prep --scans DIR/scans --out OUT --work WORK [--shard K --nshards N] [--only s... ]

Known items = GT mesh present, volume > 1 mL, observed points within 4 mm (median) of the GT mesh at GT pose (placement check), mesh volume within 8 % of gt_ml.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:] = [str(HERE.parent)] + [p for p in sys.path if p not in ("", str(HERE))]
import numpy as np  # noqa: E402

KW = '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--ckpt", type=Path, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--nmax", type=int, default=4000)
    a = ap.parse_args()
    from eval import posecorr_split_run as P
    from eval import synthstack_run as S
    from amodal_scene import separator as SEP
    from amodal_scene import shapes as SH
    from amodal_scene.scene import Scene
    import trimesh
    from scipy.spatial import cKDTree
    S._MODEL["ckpt"] = a.ckpt
    a.out.mkdir(parents=True, exist_ok=True)
    a.work.mkdir(parents=True, exist_ok=True)
    names = a.only or sorted(p.name for p in a.scans.glob("s*") if p.is_dir() and not p.name.endswith(".tmp"))
    for k, n in enumerate(names):
        if k % a.nshards != a.shard or (a.out / f"{n}.npz").exists():
            continue
        t0 = time.time()
        try:
            shutil.rmtree(a.work / "scans" / n, ignore_errors=True)
            P.run_scene(a.scans / n, a.work, False, json.loads(KW))
            cl = a.work / "scans" / n
            sc = Scene("train", n, dirs=dict(raw=a.scans / n, spec=a.scans.parent / "specs" / n, cl=cl))
            gt_claims, known = {}, set()
            for it in sc.items:
                iid = int(it["id"])
                mesh, info = SH.gt_mesh(sc, iid, it.get("gt_ml"))
                if mesh is None:
                    continue
                sdf = SH.make_sdf(mesh, bool(info.get("watertight")))
                gt_claims[iid] = SH.claim_from(sdf, mesh)
                obs = sc.item_points(iid)
                if len(obs) < 30 or not it.get("gt_ml") or it["gt_ml"] < 1:
                    continue
                Sg = np.asarray(trimesh.sample.sample_surface(mesh, 20000, seed=0)[0])
                nn = float(np.median(cKDTree(Sg).query(obs)[0]) * 1e3)
                if nn < 4.0 and abs(sdf.vol_m3 * 1e6 / it["gt_ml"] - 1) < 0.08:
                    known.add(iid)
            Xo, yo, Xv, yv = SEP.build_training(sc, gt_claims, known, a.nmax)
            np.savez_compressed(a.out / f"{n}.npz", Xo=Xo, yo=yo, Xv=Xv, yv=yv, known=np.array(sorted(known)))
            shutil.rmtree(cl, ignore_errors=True)
            print("ok", n, f"{time.time() - t0:.0f}s", "known", len(known), "of", len(sc.items), "rows", len(Xo), len(Xv), flush=True)
        except Exception:                                                    # noqa: BLE001
            print("FAIL", n, traceback.format_exc()[-1200:], flush=True)


if __name__ == "__main__":
    main()
