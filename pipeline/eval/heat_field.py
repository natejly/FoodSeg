"""H1 heatmap field + the adopted volume stage's region carves (input of H2), per scene.  Cluster CPU job (needs foodscan / open3d).

    python -m eval.heat_field --dump DUMP --list LIST --manifest MANIFEST --lift-root RUNS --out OUT [--cache DIR] [--validate] [--gtlab]
        [--shard i --nshards n] [--cfg JSON]

LIST lines `<set>\t<scan dir>`; DUMP/<set>/<scene>.npz = SAM 3 dump (binary masks + scores, no logits); RUNS = baseline volume-ladder outputs of the same
dump (`<scene>.lift.npz`: xyz of the fused cloud + lift labels; `<scene>.json`), used for (a) the point-for-point check of the cloud, (b) the baseline
foreground (arm "H0-fg") and labels (H2-hard).  Oracle names / counts from the manifest only.

Writes OUT/<scene>.heat.npz (GT-free, see docs/HEATMAP_CONSENSUS.md "Files"), OUT/<scene>.vol.npz (region carves per foreground variant),
OUT/<scene>.heat.json (diagnostics: cloud check, carve gate, validation vs the baseline items) and, with --gtlab, OUT/<scene>.gtlab.npz
(GT label per ROI point, diagnostics / training labels only).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np

from eval import heat_core as H

CFG = dict(depth_tol=0.01, dist_ref=0.35, floor=0.05, beta=1.0, eps=0.02, c_t=0.3, tau=(0.3, 0.5, 0.7), roi_r=0.18, h_lo=-0.01, h_hi=0.15, pose_refine=True,
           min_item_points=50)
ARKIT_UP = np.array([0.0, 1.0, 0.0])


def norm(s) -> str:
    return str(s).lower().strip()


# ----------------------------------------------------------------------------- cloud + dump
def load_cloud(sd: Path, cache: Path, use_refine: bool = True):
    """(scan with refined poses, pts, normals, rgb, view policy): the cloud run_meal fuses under its defaults for a maskless scan
    (depth-only pose refinement), identical to eval.segmethods.mview_lift.load_cloud plus colours."""
    from foodscan import run_meal as RM
    from foodscan.loader import Scan
    scan = Scan(sd, poses="arkit")
    if cache.exists():
        z = np.load(cache)
        for f, T in zip(scan.frames, z["T"]):
            f.T_cw = T
        return scan, z["pts"].astype(np.float64), z["normals"].astype(np.float64), z["rgb"], RM.view_policy(scan)
    from foodscan.fuse import fuse
    from foodscan.labels import estimate_normals
    if use_refine and len(scan.frames) >= 8:
        from foodscan.pose_refine import pose_refine
        rkw = dict(RM.POSE_REFINE_DEFAULT_KW)
        rkw.pop("use_masks", None)
        rkw.update(w_sil=0.0, rule="depth")
        rkw.pop("w_obj", None)
        P, _ = pose_refine(scan, up_hint=RM.ARKIT_UP, **rkw)
        for f in scan.frames:
            f.T_cw = P[f.index]
    vp = RM.view_policy(scan)
    _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
    pts = np.asarray(pcd.points)
    nrm = np.asarray(pcd.normals) if pcd.has_normals() else estimate_normals(pts)
    rgb = (np.clip(np.asarray(pcd.colors), 0, 1) * 255).astype(np.uint8) if pcd.has_colors() else np.full((len(pts), 3), 128, np.uint8)
    cache.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_name(cache.name + ".tmp.npz")
    np.savez_compressed(tmp, pts=pts.astype(np.float32), normals=nrm.astype(np.float32), rgb=rgb, T=np.array([f.T_cw for f in scan.frames]))
    tmp.replace(cache)
    return scan, pts, np.asarray(nrm, np.float64), rgb, vp


class Dump:
    """Random access to a samlift_dump npz (binary masks bit-packed + scores per frame and prompt)."""

    def __init__(self, path: Path):
        self.z = np.load(path, allow_pickle=False)
        self.idx = json.loads(str(self.z["index"]))
        self.prompts = list(self.idx["prompts"])
        self.pi = {p: i for i, p in enumerate(self.prompts)}

    def get(self, fi: int, prompt: str):
        f = self.idx["frames"][str(fi)]
        n = f["dets"][prompt]
        h, w = f["hw"]
        k = self.pi[prompt]
        s = self.z[f"s_{fi}_{k}"].astype(np.float32)
        if n == 0:
            return np.zeros((0, h, w), bool), s
        m = np.unpackbits(self.z[f"m_{fi}_{k}"], count=n * h * w).reshape(n, h, w).astype(bool)
        return m, s


def evidence(scan, pts, nrm, dump: Dump, sd: Path, cfg: dict):
    """Per ROI point and dump prompt: view-quality weighted mean over visible views of max-over-masks score x membership (all masks >= floor)."""
    from foodscan.labels import visible_indices
    files = sorted((sd / "rgb").glob("*.jpg"), key=lambda p: int(p.stem))
    by_index = {f.index: f for f in scan.frames}
    acc = H.EvidenceAcc(len(pts), len(dump.prompts))
    for k, fpath in enumerate(files):
        fr = by_index.get(int(fpath.stem))
        if fr is None or str(k) not in dump.idx["frames"]:
            continue
        hw = tuple(dump.idx["frames"][str(k)]["hw"])
        idx, mu, mv, wt = visible_indices(fr, pts, hw, depth_tol=cfg["depth_tol"], min_conf=1, normals=nrm)
        if len(idx) == 0:
            continue
        z = np.linalg.norm(pts[idx] - fr.T_cw[:3, 3], axis=1)
        w = np.asarray(wt, np.float64) * np.clip(cfg["dist_ref"] / np.maximum(z, 1e-3), 0.0, 1.0)
        e = np.zeros((len(idx), len(dump.prompts)), np.float32)
        for q, p in enumerate(dump.prompts):
            ms, ss = dump.get(k, p)
            keep = ss >= cfg["floor"]
            if keep.any():
                e[:, q] = H.score_map(ms[keep], ss[keep])[mv, mu]
        acc.add(idx, w, e)
    return acc


# ----------------------------------------------------------------------------- the adopted volume stage, region version
class VolCtx:
    """run_meal's per-scene volume context for plane support, volume='auto', carve stack defaults (stride 1, shell model, hidden 'frac'), dish_surface 'flat'."""

    def __init__(self, scan, pts, vp):
        from foodscan.volume import carve_plan, depth_views, fit_support_plane_info, points_above_plane
        self.scan, self.pts, self.vp = scan, pts, vp
        self.plane, self.plane_info = fit_support_plane_info(pts, up_hint=ARKIT_UP)
        self.f_conf = vp["min_conf"]
        views = depth_views(scan, stride=1, min_conf=self.f_conf)
        above = points_above_plane(pts, self.plane, min_height=0.003)
        use, self.margin, self.carve_info = carve_plan("auto", views, self.plane, above.mean(0) if len(above) else pts.mean(0), None, None, None, None)
        self.carve_all = views

    def gate(self, food_pts):
        """regate(): the azimuth gate centred on the food points -> carve views or None (plane closing: no carve)."""
        from foodscan.volume import auto_carve
        if not len(food_pts):
            return None
        sig = self.carve_info["sigma_mm"]
        use, why = auto_carve(self.carve_all, None if sig is None else sig / 1000, food_pts.mean(0), self.plane)
        self.gate_info = {"used": bool(use), "why": why}
        return self.carve_all if use else None

    def mesh(self):
        """The fused TSDF mesh (plane-closing path); poses are already refined on the scan."""
        if getattr(self, "_mesh", None) is None:
            from foodscan.fuse import fuse
            self._mesh, pcd = fuse(self.scan, voxel=0.0015, stride=self.vp["stride"], min_conf=self.vp["min_conf"])
            assert len(np.asarray(pcd.points)) == len(self.pts), "re-fused cloud differs from the cached cloud"
        return self._mesh

    def plane_triangles(self, vertex_labels, item_id, ipts, iplane, isup):
        """run_meal's plane-closing item volume split into triangles: (envelope mL, corrected mL, tri centroid (uv, height above the support), tri mL, tri vertex labels).
        Triangles = faces with >= 2 vertices labelled item_id (crop_mesh_by_label), prism contribution = signed projected area x mean vertex height."""
        from foodscan.volume import M3_TO_CM3, crop_mesh_by_label, underside_corrected_ml
        mesh = self.mesh()
        sub, crop = crop_mesh_by_label(mesh, vertex_labels, item_id, ipts, min_faces=CFG["min_item_points"])
        v = np.asarray(sub.vertices)
        t = np.asarray(sub.triangles)
        if len(t) == 0:
            return 0.0, 0.0, np.zeros((0, 3)), np.zeros(0), np.zeros((0, 3), int)
        sup = isup
        h = sup.relative_height(v) if sup is not None else iplane.height(v)
        nrm = (sup.plane if sup is not None else iplane).normal
        tri_h = h[t]
        keep = tri_h.mean(1) > 0.001
        a, b, c = v[t[keep, 0]], v[t[keep, 1]], v[t[keep, 2]]
        n = np.cross(b - a, c - a)
        tv = 0.5 * (n @ nrm) * tri_h[keep].mean(1) * M3_TO_CM3
        cen = (a + b + c) / 3.0
        uvc = self.plane.project_2d(cen)
        env = float(tv.sum())
        corr = underside_corrected_ml(env, ipts, sup if sup is not None else iplane) if env > 0 else env
        return env, float(corr), np.c_[uvc, tri_h[keep].mean(1)], tv, t[keep]

    def support(self, labels):
        """dish surface fitted from the non-food points around the food (labels > 0)."""
        from foodscan.dish_surface import dish_surface, surface_support
        dsf, dinfo = dish_surface(self.pts, labels, self.plane, "auto")
        dcurved = dsf is not None and bool(dinfo.get("curved"))
        dsup = surface_support(dsf, self.pts, labels, self.plane) if (dsf is not None and dcurved) else None
        return dsf, dsup, dcurved, dinfo

    def item_frame(self, ipts, dsf, dsup, dcurved):
        """(ipts above the item's support, iplane, isup, ifloor) exactly as run_meal's item loop."""
        from foodscan.volume import Plane, points_above_plane
        plane = self.plane
        ipts = points_above_plane(ipts, plane, min_height=0.001)
        iplane, isup, ifloor = plane, None, None
        if dsf is not None and len(ipts) >= CFG["min_item_points"]:
            dzs = float(np.median(dsf(plane.project_2d(ipts))))
            if dzs > 0.001 and dcurved:
                isup, ifloor = dsup, dsf
                ipts = isup.points_above(ipts, min_height=0.001)
            elif dzs > 0.001:
                iplane = Plane(plane.normal, plane.d - dzs)
                ipts = points_above_plane(ipts, iplane, min_height=0.001)
        return ipts, iplane, isup, ifloor

    def carved(self, views, ipts, iplane, ifloor, owner=None, item_id=None):
        """run_meal's `carved()`: carve + derived shell correction + hidden-volume 'frac' -> (mL, raw carve mL, info incl. grid)."""
        from foodscan.hull_excess import excess_ml, hull_features
        from foodscan.volume import carve_item_volume, carve_shell_model_ml
        v, cinfo = carve_item_volume(ipts, iplane, views, owner, item_id, margin=self.margin, interface=True, outside=None, floor=ifloor)
        sg = self.carve_info["sigma_mm"]
        out = carve_shell_model_ml(v, cinfo.get("interface", {}), views, None if sg is None else sg / 1000, self.margin, cinfo["min_votes"], 1.0)
        hf = hull_features(cinfo["grid"], iplane, views, cinfo["min_votes"]) if "grid" in cinfo else {"ok": 0}
        out -= excess_ml("frac", hf, out, True)
        return float(out), float(v), cinfo


def survivors(cinfo: dict):
    """(ij (m, 2) int32 column index on the carve grid, h (m,) float32 centre height, uv0 (2,), vox, shape) of the surviving voxels of a carve."""
    keep, cand, occ, ii, jj, nh, uv0, vox = cinfo["grid"]
    sub = np.zeros((len(ii), nh), bool)
    sub[cand] = keep
    r, hh = np.nonzero(sub)
    return np.stack([ii[r], jj[r]], 1).astype(np.int32), ((hh + 0.5) * vox).astype(np.float32), np.asarray(uv0, np.float64), float(vox), tuple(int(s) for s in occ.shape)


def region_variant(ctx: VolCtx, fg: np.ndarray, roi_idx: np.ndarray, uv_roi: np.ndarray, lab0: np.ndarray):
    """Carve the whole foreground region as one body.  fg: bool over the FULL cloud.  -> dict of arrays (see survivors) or {'used': False, 'why': ...}."""
    pts = ctx.pts
    if fg.sum() < CFG["min_item_points"]:
        return {"used": np.array(0), "why": np.array("fg < min points")}
    labels = fg.astype(np.int32)
    from foodscan.volume import points_above_plane
    views = ctx.gate(points_above_plane(pts[fg], ctx.plane, 0.001))
    dsf, dsup, dcurved, dinfo = ctx.support(labels)
    ipts, iplane, isup, ifloor = ctx.item_frame(pts[fg], dsf, dsup, dcurved)
    if len(ipts) < CFG["min_item_points"]:
        return {"used": np.array(0), "why": np.array("region below min points above the support")}
    if views is None:        # the adopted stage falls back to plane closing (mesh prism + underside correction): same region, per-triangle contributions
        from foodscan.volume import label_mesh_vertices
        vl = label_mesh_vertices(ctx.mesh(), pts, labels, radius=0.003)
        env, corr, tri_uvh, tri_ml, tri_v = ctx.plane_triangles(vl, 1, ipts, iplane, isup)
        pr = pts[roi_idx]
        hp = (isup.relative_height(pr) if isup is not None else iplane.height(pr))
        out = {"used": np.array(1), "mode": np.array("plane"), "corr_ml": np.array(corr), "carved_ml": np.array(env), "n_vox": np.array(len(tri_ml)), "h_rel": hp.astype(np.float32),
               "tri_uvh": tri_uvh.astype(np.float32), "tri_ml": tri_ml.astype(np.float32), "dish_curved": np.array(int(dcurved)),
               "dish_info": np.array(json.dumps(dinfo, default=float)), "gate": np.array(json.dumps(getattr(ctx, "gate_info", {}), default=float))}
        vl0 = label_mesh_vertices(ctx.mesh(), pts, np.where((lab0 > 0) & (lab0 < 252), lab0, 0).astype(np.int32), radius=0.003)
        out["tri_vlab"] = vl0[tri_v].astype(np.int32)                        # BASELINE vertex labels of each triangle (H2-hard: the owner rule of the adopted stage)
        return out
    corr, raw, cinfo = ctx.carved(views, ipts, iplane, ifloor)
    ij, h, uv0, vox, shape = survivors(cinfo)
    # per ROI point: plan coordinates are the plane's; height in the carve's frame (above iplane / the curved floor)
    pr = pts[roi_idx]
    hp = iplane.height(pr)
    if ifloor is not None:
        hp = hp - ifloor(ctx.plane.project_2d(pr))
    return {"used": np.array(1), "mode": np.array("carve"), "ij": ij, "h": h, "uv0": uv0, "vox": np.array(vox), "shape": np.array(shape), "carved_ml": np.array(raw), "corr_ml": np.array(corr),
            "n_vox": np.array(len(h)), "h_rel": hp.astype(np.float32), "dish_curved": np.array(int(dcurved)), "dish_info": np.array(json.dumps(dinfo, default=float)),
            "gate": np.array(json.dumps(getattr(ctx, "gate_info", {}), default=float))}


def baseline_items_check(ctx: VolCtx, lab0: np.ndarray, base_json: dict) -> dict:
    """Validation: reproduce the baseline's per-item carved volumes (run_meal's own item loop on the baseline labels) and compare with its JSON."""
    from foodscan.labels import split_by_label
    from foodscan.volume import make_owner, points_above_plane
    pts = ctx.pts
    labels = np.where((lab0 > 0) & (lab0 < 252), lab0, 0).astype(np.int32)
    split = split_by_label(pts, labels)
    fp = [points_above_plane(p, ctx.plane, 0.001) for p in split.values()]
    fp = [p for p in fp if len(p) >= CFG["min_item_points"]]
    views = ctx.gate(np.concatenate(fp) if fp else np.zeros((0, 3)))
    dsf, dsup, dcurved, dinfo = ctx.support(labels)
    if views is None:        # plane closing: the adopted per-item mesh-prism volume with the underside correction
        from foodscan.volume import label_mesh_vertices
        vl = label_mesh_vertices(ctx.mesh(), pts, labels, radius=0.003)
        mine = {}
        for lid, ipts in split.items():
            ip, iplane, isup, ifloor = ctx.item_frame(ipts, dsf, dsup, dcurved)
            if len(ip) < CFG["min_item_points"]:
                continue
            env, corr, _, _, _ = ctx.plane_triangles(vl, lid, ip, iplane, isup)
            mine[int(lid)] = corr
        ref = {int(i["id"]): float(i.get("volume_pipeline_ml") if i.get("volume_pipeline_ml") is not None else i["volume_ml"]) for i in base_json["items"]}
        return {"used": True, "mode": "plane", "mine": mine, "ref": ref}
    owner = make_owner(pts, labels)
    mine = {}
    for lid, ipts in split.items():
        ip, iplane, isup, ifloor = ctx.item_frame(ipts, dsf, dsup, dcurved)
        if len(ip) < CFG["min_item_points"]:
            continue
        corr, raw, _ = ctx.carved(views, ip, iplane, ifloor, owner, lid)
        mine[int(lid)] = corr
    ref = {int(i["id"]): float(i.get("volume_pipeline_ml") if i.get("volume_pipeline_ml") is not None else i["volume_ml"]) for i in base_json["items"]}
    return {"used": True, "mine": mine, "ref": ref}


# ----------------------------------------------------------------------------- GT diagnostics file
def gt_labels(sd: Path, pts: np.ndarray, tol: float = 0.005):
    from scipy.spatial import cKDTree
    z = np.load(sd / "gt/points.npz")
    d, j = cKDTree(z["xyz"].astype(np.float64)).query(pts)
    lab = np.where(d <= tol, z["label"][j].astype(np.int32), -1).astype(np.int32)
    g = json.loads((sd / "gt.json").read_text())
    names = {int(i["id"]): norm(i["name"]) for i in g["items"]}
    vols = {int(i["id"]): float(i["volume_ml"]) for i in g["items"]}
    return lab, names, vols


# ----------------------------------------------------------------------------- scene
def run_scene(sset: str, sd: Path, dump_path: Path, items: list[dict], lift_root: Path, out: Path, cache_dir: Path, cfg: dict, validate: bool, gtlab: bool) -> dict:
    t0 = time.time()
    scene = sd.name
    names_all = [norm(i["name"]) for i in items]
    names = sorted(set(names_all))
    counts = [names_all.count(n) for n in names]
    scan, pts, nrm, rgb, vp = load_cloud(sd, cache_dir / f"{scene}.npz", bool(cfg["pose_refine"]))
    lz = np.load(lift_root / f"{scene}.lift.npz", allow_pickle=True)
    lj = json.loads((lift_root / f"{scene}.json").read_text())
    if len(lz["xyz"]) == len(pts):
        dev = float(np.abs(lz["xyz"].astype(np.float64) - pts).max())
    else:
        dev = float("inf")
    info = {"scene": scene, "set": sset, "n_pts": int(len(pts)), "cloud_lift_len": int(len(lz["xyz"])), "cloud_max_dev_m": dev, "names": names, "counts": counts}
    lab0 = lz["lift_label"].astype(np.int32) if np.isfinite(dev) and dev < 1e-3 else None
    if lab0 is None:                                                            # cloud differs: carry the baseline labels over by nearest neighbour
        from scipy.spatial import cKDTree
        d, j = cKDTree(lz["xyz"].astype(np.float64)).query(pts)
        lab0 = np.where(d < 0.003, lz["lift_label"][j], 0).astype(np.int32)
        info["lab0_map"] = "nn"
    from foodscan.volume import fit_support_plane_info
    plane, _ = fit_support_plane_info(pts, up_hint=ARKIT_UP)
    fg0 = (lab0 > 0) & (lab0 < 252)
    uv_all = plane.project_2d(pts)
    centre = np.median(uv_all[fg0], 0) if fg0.any() else np.median(uv_all, 0)
    hh = plane.height(pts)
    roi = (np.linalg.norm(uv_all - centre, axis=1) < cfg["roi_r"]) & (hh > cfg["h_lo"]) & (hh < cfg["h_hi"])
    roi_idx = np.nonzero(roi)[0]
    dump = Dump(dump_path)
    acc = evidence(scan, pts[roi_idx], nrm[roi_idx], dump, sd, cfg)
    ev = acc.mean()
    r = H.class_scores(ev, dump.prompts, names, cfg["c_t"])
    p, ent = H.posterior(r, cfg["beta"], cfg["eps"])
    info.update(n_roi=int(len(roi_idx)), prompts=dump.prompts, seconds_evidence=round(time.time() - t0, 1))
    # ---- frames of reference for H6: dish-centred gravity-aligned local coordinates
    u, v = plane.basis()
    origin = np.append(centre, 0.0)
    local = np.stack([uv_all[roi_idx, 0] - centre[0], uv_all[roi_idx, 1] - centre[1], hh[roi_idx]], 1).astype(np.float32)
    # ---- region carves
    ctx = VolCtx(scan, pts, vp)
    pfg = 1.0 - p[:, -1]
    vol = {}
    variants = {"h0": fg0}
    for tau in cfg["tau"]:
        m = np.zeros(len(pts), bool)
        m[roi_idx] = pfg >= tau
        variants[f"t{tau}"] = m
    for key, fg in variants.items():
        try:
            res = region_variant(ctx, fg, roi_idx, uv_all[roi_idx], lab0)
        except Exception:                                                        # noqa: BLE001
            res = {"used": np.array(0), "why": np.array("error: " + traceback.format_exc()[-400:])}
        res["fg_roi"] = fg[roi_idx]
        for k2, v2 in res.items():
            vol[f"{key}__{k2}"] = v2
        info[f"vol_{key}"] = {"used": int(res["used"]), "corr_ml": float(res["corr_ml"]) if "corr_ml" in res else None,
                              "carved_ml": float(res["carved_ml"]) if "carved_ml" in res else None, "n_fg": int(fg.sum()),
                              "why": str(res.get("why", ""))}
    info["carve"] = ctx.carve_info
    info["plane_normal"] = plane.normal.tolist()
    info["plane_vs_baseline_deg"] = float(np.degrees(np.arccos(np.clip(abs(np.dot(plane.normal, np.array(lj["plane_normal"]))), -1, 1))))
    # default-variant columns for H6
    dv = "t0.5"
    col_id = np.full(len(roi_idx), -1, np.int64)
    if f"{dv}__ij" in vol:
        uvr = uv_all[roi_idx]
        col_id = H.column_ids(uvr, vol[f"{dv}__uv0"], float(vol[f"{dv}__vox"]), tuple(vol[f"{dv}__shape"]))
        ncol = int(np.prod(vol[f"{dv}__shape"]))
        flat = vol[f"{dv}__ij"][:, 0].astype(np.int64) * int(vol[f"{dv}__shape"][1]) + vol[f"{dv}__ij"][:, 1]
        col_vol = np.bincount(flat, minlength=ncol).astype(np.float32) * float(vol[f"{dv}__corr_ml"]) / max(int(vol[f"{dv}__n_vox"]), 1)
    else:
        col_vol = np.zeros(0, np.float32)
    if validate:
        try:
            info["baseline_check"] = baseline_items_check(ctx, lab0, lj)
        except Exception:                                                        # noqa: BLE001
            info["baseline_check"] = {"error": traceback.format_exc()[-600:]}
    h0names = {k: v["name"] for k, v in json.loads(str(lz["instances"])).items()} if lz["instances"].shape == () else {}
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / f"{scene}.heat.tmp.npz", xyz=pts[roi_idx].astype(np.float32), roi_idx=roi_idx.astype(np.int64), full_n=np.array(len(pts)),
                        local=local, plane=np.concatenate([plane.normal, [plane.d]]), plane_u=u, plane_v=v, centre_uv=centre, uv=uv_all[roi_idx].astype(np.float32),
                        h_plane=hh[roi_idx].astype(np.float32), normals=nrm[roi_idx].astype(np.float32), rgb=rgb[roi_idx], nviews=acc.nv,
                        wsum=acc.den.astype(np.float32), ev=ev.astype(np.float16), prompts=np.array(dump.prompts), names=np.array(names), counts=np.array(counts),
                        p=p, entropy=ent, cfg=np.array(json.dumps(cfg, default=list)), h0_label=lab0[roi_idx], h0_names=np.array(json.dumps(h0names)),
                        col_id=col_id, col_vol_ml=col_vol, h_dish=vol.get(f"{dv}__h_rel", np.zeros(len(roi_idx), np.float32)),
                        col_uv0=vol.get(f"{dv}__uv0", np.zeros(2)), col_vox=vol.get(f"{dv}__vox", np.array(0.002)), col_shape=vol.get(f"{dv}__shape", np.zeros(2, int)))
    os.replace(out / f"{scene}.heat.tmp.npz", out / f"{scene}.heat.npz")
    np.savez_compressed(out / f"{scene}.vol.tmp.npz", **vol)
    os.replace(out / f"{scene}.vol.tmp.npz", out / f"{scene}.vol.npz")
    if gtlab:
        lab, gnames, gvols = gt_labels(sd, pts[roi_idx])
        np.savez_compressed(out / f"{scene}.gtlab.npz", label=lab, names=np.array(json.dumps(gnames)), vols=np.array(json.dumps(gvols)))
    info["seconds"] = round(time.time() - t0, 1)
    (out / f"{scene}.heat.json").write_text(json.dumps(info, default=float))
    return info


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--lift-root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--gtlab", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    cfg = {**CFG, **json.loads(a.cfg)}
    man = json.loads(a.manifest.read_text())["scenes"]
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        scene = sd.name
        if (a.out / f"{scene}.heat.json").exists():
            continue
        try:
            info = run_scene(sset, sd, a.dump / sset / f"{scene}.npz", man[scene]["items"], a.lift_root, a.out, a.cache, cfg, a.validate, a.gtlab)
            print("ok", scene, {k: info[k] for k in ("n_pts", "n_roi", "cloud_max_dev_m", "seconds")}, flush=True)
        except Exception:                                                            # noqa: BLE001
            print("FAIL", scene, flush=True)
            traceback.print_exc()
            a.out.mkdir(parents=True, exist_ok=True)
            (a.out / f"{scene}.heat.fail").write_text(traceback.format_exc())


if __name__ == "__main__":
    main()
