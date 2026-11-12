"""Why do GT shapes at GT pose still give ~9 % ? One switch at a time (v3 val), error decomposition per item (amodal_scene.ablate).

    python -u eval/amodalscene_budget.py --cfg base|vox2|vox15|envgt|nocarve|envgt_nocarve|dishest|dishplane|drift|G|N|GN|all --out DIR [--shard K --nshards N]

Configs: base = refined poses, noisy depth, 3 mm, fused envelope, carve, GT dish (the ladder-A configuration); each other config changes one thing.
drift/G/N/GN = harness roots with exported drifted poses / GT poses / noise-free depth / both (no pose refinement in these roots); all = GN + 1.5 mm + GT envelope.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:] = [str(HERE.parent)] + [p for p in sys.path if p not in ("", str(HERE))]
import numpy as np  # noqa: E402

SCR = Path("/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/amodal2")
CFG = {  # name: (root, vox, envelope, carve, dish)
    "base": ("refine", 0.003, "fused", True, "gt"), "vox2": ("refine", 0.002, "fused", True, "gt"), "vox15": ("refine", 0.0015, "fused", True, "gt"),
    "envgt": ("refine", 0.003, "gt", True, "gt"), "nocarve": ("refine", 0.003, "fused", False, "gt"), "envgt_nocarve": ("refine", 0.003, "gt", False, "gt"),
    "dishest": ("refine", 0.003, "fused", True, "est"), "dishplane": ("refine", 0.003, "fused", True, "plane"),
    "drift": ("drift", 0.003, "fused", True, "gt"), "G": ("G", 0.003, "fused", True, "gt"), "N": ("N", 0.003, "fused", True, "gt"),
    "GN": ("GN", 0.003, "fused", True, "gt"), "all": ("GN", 0.0015, "gt", True, "gt"), "allfused": ("GN", 0.0015, "fused", True, "gt"),
}


def one(scene, cfg):
    from amodal_scene import ablate as AB
    from amodal_scene import shapes as SH
    from amodal_scene.scene import Scene, paths
    root, vox, env, carve, dish = CFG[cfg]
    P = paths("v3val", scene)
    if root == "drift":
        P["cl"] = P["cl"].parents[2] / "drift_v3/scans" / scene
    elif root in ("G", "N", "GN"):
        P["cl"] = SCR / f"ladder_{root}/scans" / scene
    t0 = time.time()
    sc = Scene("v3val", scene, vox=vox, dirs=P, dish=dish)
    gt_claims = {}
    info = {}
    for it in sc.items:
        iid = int(it["id"])
        try:
            mesh, mi = SH.gt_mesh(sc, iid, it.get("gt_ml"))
        except Exception:                                                    # noqa: BLE001
            mesh, mi = None, {}
        if mesh is None:
            continue
        sdf = SH.make_sdf(mesh, bool(mi.get("watertight")))
        gt_claims[iid] = SH.claim_from(sdf, mesh)
        info[iid] = dict(gt_ml=it.get("gt_ml"), fill=float(sdf.vol_m3 * 1e6), name=it.get("name"), wt=bool(mi.get("watertight")), n_obs=int((sc.L_all == iid).sum()))
    og3 = AB.gt_grid_owner(sc, gt_claims)
    if env == "gt":
        AB.set_gt_envelope(sc, og3)
    if env == "gt" or not carve:
        sc.rebuild_S(carve=carve)
    rows, out = AB.terms(sc, gt_claims, og3, sorted(gt_claims))
    for i, r in rows.items():
        r.update(info[i])
    return dict(scene=scene, cfg=cfg, carve_used=sc.carve_used, margin_mm=sc.margin * 1e3, S_ml=float(sc.S.sum() * sc.vox ** 3 * 1e6), items={str(i): r for i, r in rows.items()},
                seconds=time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", required=True, nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    from amodal_scene.scene import scenes_of
    for cfg in a.cfg:
        (a.out / cfg).mkdir(parents=True, exist_ok=True)
        for k, s in enumerate(scenes_of("v3val")):
            f = a.out / cfg / f"{s}.json"
            if k % a.nshards != a.shard or f.exists():
                continue
            try:
                r = one(s, cfg)
                f.write_text(json.dumps(r, default=float))
                print("done", cfg, s, f"{r['seconds']:.0f}s", flush=True)
            except Exception:                                                # noqa: BLE001
                print("FAIL", cfg, s, traceback.format_exc()[-1200:], flush=True)


if __name__ == "__main__":
    main()
