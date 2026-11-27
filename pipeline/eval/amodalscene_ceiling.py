"""Ladder A: scene composition with GROUND-TRUTH shapes, placement from the visible surface only.

    python -u eval/amodalscene_ceiling.py --ds v3val|v3test|v4 --out DIR [--scenes ...] [--shard K --nshards N] [--levels 0 1 2]

Variants per scene: `gtpose` (GT shape at GT pose: composition only, no registration), `L0` (start at GT pose, visible-surface registration polish), `L1` / `L2`
(start displaced by 15 deg / 10 mm / +-15 % scale, resp. 30 deg / 20 mm / +-30 %, then registered to the item's VISIBLE points + scene constraints).
Partition rules a / b / c at skins (0, 4, 10 mm) for every variant (compose.partition).  One JSON per scene (restartable).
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

SKINS = (0.0, 0.004, 0.010)


def one_scene(ds, scene, a):
    from amodal_scene import shapes as SH
    from amodal_scene.compose import partition
    from amodal_scene.register import perturb
    t0 = time.time()
    sc = __import__("amodal_scene.scene", fromlist=["Scene"]).Scene(ds, scene, vox=a.vox)
    rows = dict(scene=scene, ds=ds, carve_used=sc.carve_used, margin_mm=sc.margin * 1e3, S_ml=float(sc.S.sum() * sc.vox ** 3 * 1e6), setup_s=time.time() - t0, items={})
    gt_claims, meshes = {}, {}
    for it in sc.items:
        iid = int(it["id"])
        it_row = {k: it.get(k) for k in ("name", "kind", "gt_ml", "source", "ship_model_ml", "ship_auto_ml", "amodal_add_ml", "a_obs_cm2", "volume_envelope_ml",
                                           "stack_frac_any", "off_container", "n_points")}
        it_row["n_obs"] = int((sc.L_all == iid).sum())
        try:
            mesh, info = SH.gt_mesh(sc, iid, it.get("gt_ml"))
        except Exception:                                                    # noqa: BLE001
            mesh, info = None, {"error": traceback.format_exc()[-300:]}
        it_row["mesh_info"] = info
        if mesh is not None:
            wt = bool(info.get("watertight"))
            sdf = SH.make_sdf(mesh, wt)
            gt_claims[iid] = SH.claim_from(sdf, mesh)
            meshes[iid] = (mesh, wt)
            it_row["mesh_fill_ml"] = float(sdf.vol_m3 * 1e6)
            obs0 = sc.item_points(iid)
            if len(obs0) > 30:
                import trimesh
                from scipy.spatial import cKDTree
                Sg = np.asarray(trimesh.sample.sample_surface(mesh, 20000, seed=0)[0])
                it_row["place_nn_med_mm"] = float(np.median(cKDTree(Sg).query(obs0)[0]) * 1e3)
        rows["items"][str(iid)] = it_row
    variants = {} if a.no_gtpose else {"gtpose": gt_claims}
    extra = {}
    if a.sep or a.nomesh:
        if a.sep:
            import pickle
            from amodal_scene.separator import predict_owner
            extra = {"s": predict_owner(pickle.load(open(a.sep, "rb")), sc)}
        variants["nomesh"] = {}                                            # no shape model: rules a / c and the learned separator s only
    rng = np.random.default_rng(int(scene[1:]))
    regs = {}
    for lv in a.levels:
        claims = {}
        for iid, (mesh, wt) in meshes.items():
            obs = sc.item_points(iid)
            if len(obs) < 30:
                continue
            oth = sc.P_all[sc.L_all != iid]
            m0 = perturb(mesh, lv, rng, sc.plane.normal)
            t1 = time.time()
            try:
                reg, claim, _ = SH.register_item(sc, m0, wt, obs, oth)
            except Exception:                                                # noqa: BLE001
                rows["items"][str(iid)][f"reg_L{lv}_error"] = traceback.format_exc()[-300:]
                continue
            claims[iid] = claim
            rows["items"][str(iid)][f"reg_L{lv}"] = dict(s=reg.s, cost=reg.cost, resid_mm=reg.resid_obs_med * 1e3, free_viol=reg.free_viol,
                                                         cen_err_mm=float(np.linalg.norm(reg.apply(m0.vertices.mean(0)[None])[0] - mesh.vertices.mean(0)) * 1e3),
                                                         sec=time.time() - t1)
        variants[f"L{lv}"] = claims
    rows["variants"] = {}
    for name, cl in variants.items():
        rows["variants"][name] = {}
        for sk in SKINS:
            rows["variants"][name][f"skin{int(sk * 1000)}"] = partition(sc, cl, gt_claims, skin=sk, fallback="c", extra=extra if name == "nomesh" else None)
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
    ap.add_argument("--levels", nargs="*", type=int, default=[0, 1, 2])
    ap.add_argument("--vox", type=float, default=0.003)
    ap.add_argument("--sep", default=None, help="pickled (owner, void) separator models: adds variant 'nomesh' with rules a / c / s")
    ap.add_argument("--no-gtpose", action="store_true")
    ap.add_argument("--nomesh", action="store_true", help="variant 'nomesh' with rules a / c only")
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
