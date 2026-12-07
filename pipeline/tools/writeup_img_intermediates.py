"""Recompute the intermediates of one run of the pipeline on one simulated scan, for the process images P3 (refined poses), P4 (fused surface), P5 (labels on 3-D points),
P6 / P7 (item points, plane support, carve survivors) and P8 (the run record): the repository's own code is called unchanged and only its results are copied out
(module-level functions of `foodscan.run_meal` / `foodscan.volume` / `foodscan.pose_refine` are wrapped for the duration of the run; nothing under pipeline/foodscan is edited).

    PYTHONPATH=pipeline:. python3 pipeline/tools/writeup_img_intermediates.py --scan SCAN_DIR --out OUT_DIR --masks gt|MASKS_DIR [--poses shipped|true] [--names "a,b,c"]

--masks gt : the true instance masks and true names of the scan (the diagnostic arm that the scorer calls GTM: the ceiling of the segmentation); gt/ is read only for them.
--masks DIR: the per-view masks of a stored run (`<run>/<arm>/<set>/<scene>.masks`) and --names the run's prompt names (optional).
--poses shipped: the exported (drifting) poses, refined by the pipeline's own pose refinement as the shipped path does. --poses exported: the exported (drifting)
poses as they are, refinement switched off (the reconstruction the refinement removes the smear from; P4). --poses true: the TRUE render poses
(regenerated, writeup_img_common.poses_true) with the refinement switched off; the reconstruction then lies in the frame of the ground truth (no registration needed to overlay the true shape).
Needs open3d (the repository's fusion), so run it in the environment that has it. Output: OUT_DIR/result.json (the run's result), OUT_DIR/intermediates.npz, OUT_DIR/summary.json.
Heavy: one run takes about 2 to 5 minutes of CPU and about 2 GB; run it as `systemd-run --user --unit=NAME --collect --wait ...` (docs: COMMON_RULES) and, in parallel, under `flock /tmp/main_heavy.lock`.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")                      # the volume stage is bit-reproducible under one thread (docs/SURFACE_BIAS.md section 8)

import numpy as np

ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])


def build_work(sd: Path, work: Path, masks: str, poses: str, names: str | None):
    """Scan inputs only (rgb, depth, conf, smooth_depth, frames.jsonl, meta.json without the generator's bookkeeping) + the masks; no gt.json, no gt/."""
    from PIL import Image
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if (sd / sub).exists():
            (work / sub).symlink_to((sd / sub).resolve())
    (work / "frames.jsonl").write_bytes((sd / "frames.jsonl").read_bytes())
    meta = json.loads((sd / "meta.json").read_text())
    (work / "meta.json").write_text(json.dumps({k: v for k, v in meta.items() if not str(k).startswith("settle")}))
    if masks == "gt":
        (work / "masks").mkdir()
        for p in (sd / "gt/masks").glob("*.png"):
            Image.open(p).resize((960, 720), Image.NEAREST).save(work / "masks" / p.name)
        shutil.copy(sd / "gt/masks/instances.json", work / "masks/instances.json")
        inst = json.loads((work / "masks/instances.json").read_text())
        prompt_names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    else:
        shutil.copytree(masks, work / "masks", ignore=shutil.ignore_patterns("raw"))
        prompt_names = [n.strip() for n in names.split(",")] if names else None
    if poses == "true":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import writeup_img_common as C
        rows = C.read_frames(sd)
        G = C.poses_true(sd, rows)
        (work / "poses_refined.json").write_text(json.dumps({str(r["index"]): G[i].tolist() for i, r in enumerate(rows)}))
    return prompt_names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--masks", required=True)
    ap.add_argument("--poses", default="shipped", choices=["shipped", "true", "exported"])
    ap.add_argument("--names", default=None)
    ap.add_argument("--volume", default="auto", choices=["auto", "carve"],
                    help="auto: the shipped gate (carving when the scan's own noise estimate allows it, else plane closing); carve: carving forced (the 'forced carve' of the dual-estimator rows, `dual_v_carve`)")
    ap.add_argument("--refine-masks", default="supplied", choices=["supplied", "none"],
                    help="none: the pose refinement runs WITHOUT masks (depth only), as in the chain's own runs of the validation set (their run records say 'no masks: refined without the silhouette term'); supplied: it sees the masks")
    a = ap.parse_args()
    sd, out = Path(a.scan), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    names = build_work(sd, work, a.masks, a.poses, a.names)

    from eval.frozen_run import patched_shipped
    from foodscan import main as M
    from foodscan import pose_refine as PR
    from foodscan import run_meal as RM
    from foodscan import volume as V

    cap: dict = {"items": [], "carve": [], "refined": None}
    o_fuse, o_fit, o_ivr, o_cs, o_civ, o_pr = RM.fuse, RM.fit_support_plane_info, RM.item_volume_result, V.carve_survivors, RM.carve_item_volume, PR.pose_refine

    def fuse_h(scan, **kw):
        mesh, pcd = o_fuse(scan, **kw)
        cap["mesh"] = (np.asarray(mesh.vertices), np.asarray(mesh.triangles), np.asarray(mesh.vertex_colors) if mesh.has_vertex_colors() else None)
        cap["pcd"] = (np.asarray(pcd.points), np.asarray(pcd.colors) if pcd.has_colors() else None, np.asarray(pcd.normals) if pcd.has_normals() else None)
        cap["fuse_kw"] = {k: (v if isinstance(v, (int, float, str)) else str(v)) for k, v in kw.items()}
        return mesh, pcd

    def fit_h(pts, **kw):
        plane, info = o_fit(pts, **kw)
        cap["plane"] = (np.array(plane.normal, float), float(plane.d))
        return plane, info

    def ivr_h(vol, ipts, ref, name, kind, **kw):
        res = o_ivr(vol, ipts, ref, name, kind, **kw)
        cap["items"].append(dict(name=name, kind=kind, pts=np.asarray(ipts, np.float32).copy(), ref_n=np.array(getattr(ref, "normal", [np.nan] * 3), float),
                                 ref_d=float(getattr(ref, "d", np.nan)), prism_ml=float(vol), carved_ml=kw.get("carved_ml"), result=json.loads(json.dumps(res, default=float))))
        return res

    def cs_h(X, views, **kw):
        keep = o_cs(X, views, **kw)
        cap["_carve"] = (np.asarray(X, np.float32).copy(), keep.copy(), {k: kw.get(k) for k in ("margin", "min_votes")})
        return keep

    def civ_h(item_pts, plane, views, owner=None, item_id=None, **kw):
        v, info = o_civ(item_pts, plane, views, owner, item_id, **kw)
        X, keep, p = cap.pop("_carve")
        keep_final = keep.copy()
        if owner is not None and item_id is not None and keep.any():            # the same owner filter as volume.carve_item_volume
            _, nn = owner[0].query(X[keep].astype(float))
            keep_final[np.nonzero(keep)[0][owner[1][nn] != item_id]] = False
        cap["carve"].append(dict(item_id=item_id, X=X, keep=keep, keep_final=keep_final, margin=p["margin"], min_votes=p["min_votes"], vox=kw.get("vox", 0.002),
                                 plane_n=np.array(plane.normal, float), plane_d=float(plane.d), ml=float(v), n_views=len(views)))
        return v, info

    def pr_h(scan, **kw):
        if a.poses in ("true", "exported"):
            P, info = {f.index: np.array(f.T_cw, float) for f in scan.frames}, {"mode": "off", "note": ("true poses" if a.poses == "true" else "exported (drifting) poses") + ", refinement switched off"}
        else:
            P, info = o_pr(scan, **kw)
        cap["refined"] = {int(k): np.array(v, float) for k, v in P.items()}
        return P, info

    o_fm, o_settings = PR.food_masks, M.SETTINGS
    M.SETTINGS = {**M.SETTINGS, "volume": a.volume}
    if a.refine_masks == "none":
        PR.food_masks = lambda *args, **kw: {}              # run_meal then takes its maskless branch (w_sil 0, depth rule)
    RM.fuse, RM.fit_support_plane_info, RM.item_volume_result, V.carve_survivors, RM.carve_item_volume, PR.pose_refine = fuse_h, fit_h, ivr_h, cs_h, civ_h, pr_h
    t0 = time.time()
    try:
        with patched_shipped(None, None) as cap_:
            res = M.run(work, out / "main_out", names=names, masks_dir=work / "masks", poses="refined" if a.poses == "true" else "arkit", plated_stack=True)
    finally:
        RM.fuse, RM.fit_support_plane_info, RM.item_volume_result, V.carve_survivors, RM.carve_item_volume, PR.pose_refine, PR.food_masks = o_fuse, o_fit, o_ivr, o_cs, o_civ, o_pr, o_fm
        M.SETTINGS = o_settings
    res = json.loads(json.dumps(res, default=str))
    raw = cap_.get("raw") or {}
    (out / "result.json").write_text(json.dumps({**res, "support": json.loads(json.dumps(raw.get("support"), default=str))}, indent=1))

    arrs: dict = {}
    mv, mf, mc = cap["mesh"]
    arrs.update(mesh_v=mv.astype(np.float32), mesh_f=mf.astype(np.int32))
    if mc is not None:
        arrs["mesh_rgb"] = (np.clip(mc, 0, 1) * 255).astype(np.uint8)
    pp, pc, pn = cap["pcd"]
    arrs.update(pcd_xyz=pp.astype(np.float32))
    if pc is not None:
        arrs["pcd_rgb"] = (np.clip(pc, 0, 1) * 255).astype(np.uint8)
    if pn is not None:
        arrs["pcd_nrm"] = pn.astype(np.float32)
    lift = work / "lift.npz"
    if lift.exists():
        z = np.load(lift, allow_pickle=True)
        arrs.update(lift_label=z["lift_label"], lift_share=z["lift_share"], lift_xyz_equal_pcd=np.array(bool(len(z["xyz"]) == len(pp) and np.abs(z["xyz"] - pp).max() < 1e-5)))
    arrs.update(plane_n=cap["plane"][0], plane_d=np.array(cap["plane"][1]))
    if cap["refined"] is not None:
        idx = sorted(cap["refined"])
        arrs.update(refined_index=np.array(idx), refined_T_arkit=np.array([cap["refined"][i] @ ARKIT_TO_CV for i in idx]))      # OpenCV camera-to-world -> ARKit camera-to-world
    for k, it in enumerate(cap["items"]):
        arrs[f"item{k}_pts"] = it["pts"]
    for c in cap["carve"]:
        k = int(c["item_id"])
        arrs[f"carve{k}_X"], arrs[f"carve{k}_keep"], arrs[f"carve{k}_keep_final"] = c["X"], c["keep"], c["keep_final"]
    np.savez_compressed(out / "intermediates.npz", **arrs)
    summary = dict(scan=str(sd), masks=a.masks, poses=a.poses, volume=a.volume, refine_masks=a.refine_masks, pose_refine_info=(json.loads(json.dumps(raw.get("support") or {}, default=str)).get("pose_correct")), seconds=round(time.time() - t0, 1), n_mesh_vertices=int(len(mv)), n_mesh_faces=int(len(mf)), n_cloud_points=int(len(pp)),
                   fuse_kw=cap.get("fuse_kw"), plane={"normal": cap["plane"][0].tolist(), "d": cap["plane"][1]},
                   items=[dict(k=k, name=it["name"], kind=it["kind"], n_points=int(len(it["pts"])), prism_ml=it["prism_ml"], carved_ml=it["carved_ml"],
                               ref_n=it["ref_n"].tolist(), ref_d=it["ref_d"], result={q: it["result"].get(q) for q in ("volume_ml", "volume_envelope_ml", "volume_carved_ml", "mass_volume_ml", "footprint_cm2", "height_mm")})
                          for k, it in enumerate(cap["items"])],
                   carve=[dict(item_id=c["item_id"], margin_mm=None if c["margin"] is None else 1e3 * c["margin"], min_votes=c["min_votes"], vox_mm=1e3 * c["vox"], n_candidates=int(len(c["X"])),
                               n_survivors=int(c["keep"].sum()), n_survivors_final=int(c["keep_final"].sum()), ml=c["ml"], n_views=c["n_views"]) for c in cap["carve"]],
                   run_items=[{q: i.get(q) for q in ("id", "name", "volume_ml", "volume_envelope_ml", "mass_g", "kcal")} for i in res.get("items", [])],
                   carve_info=(json.loads(json.dumps(raw.get("support") or {}, default=str)).get("carve")))
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    shutil.rmtree(out / "main_out", ignore_errors=True)
    print(json.dumps({k: summary[k] for k in ("seconds", "n_mesh_vertices", "n_cloud_points", "carve_info")}, default=str)[:600])
    for it in summary["items"]:
        print("  item", it["k"], it["name"], "pts", it["n_points"], "prism %.1f mL" % it["prism_ml"], "carved", it["carved_ml"], it["result"])


if __name__ == "__main__":
    main()
