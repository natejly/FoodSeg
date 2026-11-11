"""Ladder B: the same scene composition with SAM 3D shapes (stored per-view meshes of v3 val+test / v4), registered to the item's VISIBLE surface only.

    python -u eval/amodalscene_sam.py --ds v3val|v3test|v4 --out DIR [--scenes ...] [--shard K --nshards N] [--topk 4]

Per item: the `topk` views with the largest visible mask (least occluded proxy; the stored SAM 3D inputs are the visible masks, no amodal mask) are placed
(sam3d_fuse.place.place_view, refined harness pose of the same frame), registered (amodal_scene.register, free scale) and kept as claims.
Variants: `best` (lowest robust cost per visible point), `cons` (median signed distance of the 3 best = median occupancy), `gt_ref` = none here.
Rules a / b / c at skins (0, 4, 10 mm) as in ladder A.  GT meshes are built for the confusion matrix / decomposition only (never an input).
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

from amodal_scene.compose import Claim  # noqa: E402

SKINS = (0.0, 0.004, 0.010)


class MedianClaim(Claim):
    def __init__(self, claims):
        self.cl = claims
        self.c = np.mean([c.c for c in claims], 0)
        self.r = max(float(np.linalg.norm(c.c - self.c) + c.r) for c in claims)

    def sd(self, X):
        return np.median(np.stack([c.sd(X) for c in self.cl], 0), 0)


def sam_roots(ds):
    from amodal_scene.scene import PROJ
    if ds.startswith("v3"):
        return [PROJ / "data/sam3d_synth_v3", PROJ / "resume_s3dfuse/sam3d_extra_v3"]
    return [PROJ / "resume_synth/sam3d_v4", PROJ / "resume_s3dfuse/sam3d_extra_v4"]


def views_of(roots, scene, iid, Tcw):
    from common import Frame
    for root in roots:
        fr = []
        for v in sorted((root / "views").glob(f"{scene}__i{iid}__f*.npz")):
            fi = int(v.stem.split("__f")[-1])
            if not (root / "sam3d_out" / f"{v.stem}__pm.npz").exists() or fi not in Tcw:
                continue
            f = Frame(v.stem.split("__f")[-1], v, root / "sam3d_out")
            f.d["T_cw"] = Tcw[fi]
            fr.append((int(np.asarray(f.d["mask"]).sum()), f))
        if fr:
            return [f for _, f in sorted(fr, key=lambda t: -t[0])]
    return []


def one_scene(ds, scene, a):
    from foodscan.loader import Scan
    from amodal_scene import shapes as SH
    from amodal_scene.compose import partition
    from amodal_scene.register import register_scene
    from amodal_scene.scene import Scene
    from sam3d_fuse.place import place_view
    import trimesh
    t0 = time.time()
    sc = Scene(ds, scene, vox=a.vox)
    Tcw = {f.index: f.T_cw for f in Scan(sc.P["cl"], poses="arkit").frames}
    roots = sam_roots(ds)
    rows = dict(scene=scene, ds=ds, carve_used=sc.carve_used, margin_mm=sc.margin * 1e3, S_ml=float(sc.S.sum() * sc.vox ** 3 * 1e6), items={})
    gt_claims = {}
    best, cons = {}, {}
    n, d = sc.plane.normal, sc.plane.d
    for it in sc.items:
        iid = int(it["id"])
        row = {k: it.get(k) for k in ("name", "kind", "gt_ml", "source", "ship_model_ml", "ship_auto_ml", "amodal_add_ml", "a_obs_cm2", "volume_envelope_ml",
                                       "stack_frac_any", "off_container", "n_points")}
        rows["items"][str(iid)] = row
        try:
            mesh, info = SH.gt_mesh(sc, iid, it.get("gt_ml"))
        except Exception:                                                    # noqa: BLE001
            mesh, info = None, {}
        row["mesh_info"] = info
        if mesh is not None:
            sdfg = SH.make_sdf(mesh, bool(info.get("watertight")))
            gt_claims[iid] = SH.claim_from(sdfg, mesh)
            row["mesh_fill_ml"] = float(sdfg.vol_m3 * 1e6)
            obs0 = sc.item_points(iid)
            if len(obs0) > 30:
                from scipy.spatial import cKDTree
                Sg = np.asarray(trimesh.sample.sample_surface(mesh, 20000, seed=0)[0])
                row["place_nn_med_mm"] = float(np.median(cKDTree(Sg).query(obs0)[0]) * 1e3)
        obs = sc.item_points(iid)
        row["n_obs"] = int(len(obs))
        if len(obs) < 30:
            continue
        oth = sc.P_all[sc.L_all != iid]
        fr = views_of(roots, scene, iid, Tcw)
        row["n_views_avail"] = len(fr)
        regs = []
        for f in fr[:a.topk]:
            t1 = time.time()
            try:
                pl = place_view(f, obs, n, d)
                if pl is None:
                    continue
                reg, claim, sdf = SH.register_item(sc, pl.mesh_w, False, obs, oth, s0=1.0)
                cost = reg.cost / len(obs)
                vol_ml = float(sdf.vol_m3 * reg.s ** 3 * 1e6)
                regs.append((cost, claim, dict(view=f.id, s=reg.s, resid_mm=reg.resid_obs_med * 1e3, free_viol=reg.free_viol, cost=cost, vol_ml=vol_ml,
                                               mask_px=int(np.asarray(f.d['mask']).sum()), sec=time.time() - t1)))
            except Exception:                                                # noqa: BLE001
                row.setdefault("errors", []).append(traceback.format_exc()[-300:])
        regs.sort(key=lambda t: t[0])
        row["regs"] = [r[2] for r in regs]
        if regs:
            best[iid] = regs[0][1]
            cons[iid] = MedianClaim([r[1] for r in regs[:3]]) if len(regs) > 1 else regs[0][1]
    rows["variants"] = {}
    for name, cl in (("best", best), ("cons", cons)):
        rows["variants"][name] = {f"skin{int(sk * 1000)}": partition(sc, cl, gt_claims, skin=sk, fallback="c") for sk in SKINS}
    rows["gt_ids"] = sorted(gt_claims)
    rows["seconds"] = time.time() - t0
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ds", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--scenes", nargs="*")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--topk", type=int, default=4)
    ap.add_argument("--vox", type=float, default=0.003)
    a = ap.parse_args()
    from amodal_scene.scene import scenes_of
    a.out.mkdir(parents=True, exist_ok=True)
    for i, s in enumerate(a.scenes or scenes_of(a.ds)):
        if i % a.nshards != a.shard or (a.out / f"{s}.json").exists():
            continue
        try:
            r = one_scene(a.ds, s, a)
            (a.out / f"{s}.json").write_text(json.dumps(r, default=float))
            print("done", s, f"{r['seconds']:.0f}s", flush=True)
        except Exception:                                                    # noqa: BLE001
            print("FAIL", s, traceback.format_exc()[-1500:], flush=True)


if __name__ == "__main__":
    main()
