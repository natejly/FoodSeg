"""VAL capture: WHAT did the low camera come close to?  (docs/VAL_CAPTURE.md section 5; the validation set is NOT sealed, which is what makes this possible.)

`synth.qa_gate` E2_near_plane fails a capture when some frame's smallest noise-free depth (gt/depth_clean, z-depth in m) is below 0.06 m.  The QA record stores only the numbers, not the object.  Here, for every frame of
the T2 scan whose smallest depth is below the warn threshold (0.10 m; fail < 0.06 m), the pixel(s) at the minimum are back-projected with the SPEC's own camera pose (the ground-truth pose; the exported poses carry
simulated drift) and the labelled ground-truth surface samples of the scene (gt/points.npz, labels: food item id, 252 table, 253 clutter / distractor, 254 dish) say which object the point lies on; a point that is far
from every labelled sample is a table / mat point by its height above the table plane.  Back-projection check (s992200, three frames): the median distance of a depth pixel to the nearest GT sample is 0.7 mm.

Causes (a closed list): food_item | dish_rim (outer flange of the plate) | dish_well | table_object (a distractor on the table: bottle, mug, ...) | table | mat | unlabelled.
Per frame: the cause at the argmin pixel, the share of the sub-threshold pixels per cause, the camera (height above the table, radius and azimuth about the dish axis, elevation), the point (height above the table, radius),
the object (food name / category / distractor name / its height), the radial gap between camera and object, and the nearest labelled GT sample to the camera centre (an independent check from the camera path alone).
Numbers and an optional overlay of the offending frame (`overlay`, only for scenes of the NON-sealed validation set; the caller is eval.valcap, which never sees a CONFIRM row).
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np

FAIL_M = 0.06            # synth.qa_geom GEOM_THRESH["E2_near_m"]["fail"] (eval.confirmcap.E2_FAIL_M)
WARN_M = 0.10            # ... ["warn"]
NN_TOL_M = 0.008         # a depth point within 8 mm of a labelled GT sample takes its label (median distance of a depth point to the nearest sample: 0.7 mm; sample spacing about 2.5 mm)
MAX_CLASSIFIED = 600     # sub-threshold pixels classified per frame (stride)
TABLE_Z_M = 0.004        # a point this close to the table plane (z = 0) that is not near a labelled sample is a table point
N_STOCK = 24
LABEL_TABLE, LABEL_CLUTTER, LABEL_DISH = 252, 253, 254
CAUSES = ("food_item", "dish_rim", "dish_well", "table_object", "table", "mat", "unlabelled")


# ------------------------------------------------------------------------------------------------------------------------ geometry
def backproject(depth: np.ndarray, K: np.ndarray, c2w: np.ndarray, img_wh: tuple[int, int], mask=None):
    """World points of the pixels of a (dh, dw) z-depth map.  K is the RGB image's intrinsics (frames.jsonl); the depth map has the same field of view at a lower resolution (pixel centres at +0.5).
    Returns (P (n, 3), (v, u) pixel indices of those points)."""
    dh, dw = depth.shape
    W, H = img_wh
    v, u = np.mgrid[0:dh, 0:dw]
    ok = np.isfinite(depth) & (depth > 0)
    if mask is not None:
        ok &= mask
    ui, vi, z = (u[ok] + 0.5) * W / dw, (v[ok] + 0.5) * H / dh, depth[ok].astype(np.float64)
    x, y = (ui - K[0, 2]) / K[0, 0], -(vi - K[1, 2]) / K[1, 1]
    c = np.stack([x * z, y * z, -z], 1)             # camera axes +X right, +Y up, -Z forward (synth.qa_common)
    return c @ np.asarray(c2w, float)[:3, :3].T + np.asarray(c2w, float)[:3, 3], (v[ok], u[ok])


class SceneGeo:
    """Labelled ground-truth geometry of one scan in the spec's world frame (table z = 0, dish axis = z axis) and the classifier of world points."""

    def __init__(self, scan_dir, spec: dict):
        from scipy.spatial import cKDTree
        from synth.qa_common import SceneData
        self.sc = SceneData(scan_dir)
        pts = self.sc.points()
        if pts is None:
            raise ValueError(f"{scan_dir}: gt/points.npz missing")
        self.X, self.lab = pts
        self.tree = cKDTree(self.X)
        self.spec = spec
        self.cont = spec["container"]
        self.items = {int(it["id"]): it for it in (self.sc.gt or {}).get("items", [])}
        self.item_stats = {}
        for i in self.items:
            p = self.X[self.lab == i]
            self.item_stats[i] = {"top_m": float(p[:, 2].max()) if len(p) else None, "r_max_m": float(np.hypot(p[:, 0], p[:, 1]).max()) if len(p) else None}
        self.dis = list(spec.get("distractors") or [])
        cl = self.X[self.lab == LABEL_CLUTTER]
        self.cl_group = np.zeros(len(cl), int)
        self.cl = cl
        self.cl_tree = cKDTree(cl) if len(cl) else None
        self.dis_top: list[float | None] = []
        if self.dis and len(cl):
            loc = np.array([d["location"][:2] for d in self.dis], float)
            self.cl_group = np.argmin(((cl[:, None, :2] - loc[None]) ** 2).sum(-1), axis=1)
        for k in range(len(self.dis)):
            g = cl[self.cl_group == k]
            self.dis_top.append(float(g[:, 2].max()) if len(g) else None)
        self.mat = spec.get("mat")

    def classify(self, P: np.ndarray) -> list[dict]:
        """One record per world point: cause, label, nearest-sample distance (m), height above the table (m), radius about the dish axis (m), object info."""
        P = np.atleast_2d(np.asarray(P, float))
        d, idx = self.tree.query(P)
        out = []
        R, rim_w, well_r = float(self.cont["R"]), float(self.cont.get("rim_w", 0.0)), float(self.cont.get("well_r", 0.0))
        for p, di, ix in zip(P, d, idx):
            z, r = float(p[2]), float(np.hypot(p[0], p[1]))
            lab = int(self.lab[ix]) if di <= NN_TOL_M else None
            rec = {"label": lab, "nn_dist_m": float(di), "height_m": z, "radius_m": r, "object": None}
            if lab in self.items:
                it = self.items[lab]
                rec.update(cause="food_item", object={"id": lab, "name": it.get("name"), "category": it.get("category"), "top_m": self.item_stats[lab]["top_m"], "r_max_m": self.item_stats[lab]["r_max_m"]})
            elif lab == LABEL_DISH:
                rec.update(cause="dish_rim" if r >= max(well_r, R - 3 * rim_w) else "dish_well", object={"kind": self.cont.get("kind"), "R_m": R, "H_m": float(self.cont["H"]), "well_r_m": well_r})
            elif lab == LABEL_CLUTTER:
                k = int(self.cl_group[self.cl_tree.query(p)[1]]) if self.cl_tree is not None and self.dis else None
                dd = self.dis[k] if k is not None else {}
                rec.update(cause="table_object", object={"index": k, "name": dd.get("name"), "top_m": self.dis_top[k] if k is not None else None,
                                                         "radius_m": float(np.hypot(*dd["location"][:2])) if dd.get("location") else None, "glass": bool(dd.get("glass")), "fmt": dd.get("fmt")})
            elif lab == LABEL_TABLE or (lab is None and z < TABLE_Z_M):
                rec.update(cause="table")
            elif lab is None and self.mat and z < float(self.mat.get("thickness", 0.0)) + TABLE_Z_M:
                rec.update(cause="mat", object={"thickness_m": float(self.mat.get("thickness", 0.0))})
            else:
                rec.update(cause="unlabelled", object={"nearest_label": int(self.lab[ix])})
            out.append(rec)
        return out


def cam_summary(c2w: np.ndarray) -> dict:
    p = np.asarray(c2w, float)[:3, 3]
    r = float(np.hypot(p[0], p[1]))
    return {"x_m": float(p[0]), "y_m": float(p[1]), "height_m": float(p[2]), "radius_m": r, "azimuth_deg": float(np.degrees(np.arctan2(p[1], p[0])) % 360.0),
            "elevation_deg_about_dish_centre": float(np.degrees(np.arctan2(p[2], r)))}


def frame_record(geo: SceneGeo, frame: int, depth: np.ndarray, K: np.ndarray, c2w: np.ndarray, img_wh, n_stock: int = N_STOCK, thr: float = WARN_M) -> dict | None:
    """The cause of the frame's smallest depth (None when the frame's minimum is not below `thr`)."""
    ok = np.isfinite(depth) & (depth > 0)
    if not ok.any():
        return None
    dmin = float(depth[ok].min())
    if dmin >= thr:
        return None
    P, (vv, uu) = backproject(depth, K, c2w, img_wh)
    z = depth[np.isfinite(depth) & (depth > 0)]
    below = z < (FAIL_M if dmin < FAIL_M else thr)               # the pixels that make the frame fail (fail-level frames), else the near-miss pixels
    sel = np.flatnonzero(below)
    sel = sel[:: max(1, len(sel) // MAX_CLASSIFIED)]              # deterministic stride: at most MAX_CLASSIFIED pixels are classified for the share statistics
    recs = geo.classify(P[sel])
    am = int(np.argmin(z))
    ra = geo.classify(P[am])[0]
    cnt = Counter(r["cause"] for r in recs)
    cam = cam_summary(c2w)
    obj = ra.get("object") or {}
    rad_obj = ra["radius_m"] if ra["cause"] in ("food_item", "dish_rim", "dish_well", "unlabelled", "mat", "table") else None
    cs = geo.tree.query(np.asarray(c2w, float)[:3, 3])
    az_p = float(np.degrees(np.arctan2(P[am][1], P[am][0])) % 360.0)
    return {"frame": frame, "kind": "stock_frame" if frame < n_stock else "low_frame", "level": "fail" if dmin < FAIL_M else "warn", "min_depth_m": dmin, "n_px_below": int(below.sum()), "px_uv_depth_grid": [int(uu[am]), int(vv[am])],
            "cause": ra["cause"], "cause_px_share": {k: v / max(len(recs), 1) for k, v in sorted(cnt.items())}, "majority_cause": cnt.most_common(1)[0][0] if cnt else ra["cause"],
            "object": obj, "point": {"x_m": float(P[am][0]), "y_m": float(P[am][1]), "height_m": ra["height_m"], "radius_m": ra["radius_m"], "azimuth_deg": az_p, "nn_dist_m": ra["nn_dist_m"], "label": ra["label"]},
            "camera": cam, "radial_gap_camera_minus_point_m": cam["radius_m"] - ra["radius_m"], "azimuth_offset_deg": float((cam["azimuth_deg"] - az_p + 180.0) % 360.0 - 180.0),
            "nearest_gt_sample_to_camera": {"dist_m": float(cs[0]), "label": int(geo.lab[cs[1]]), "name": geo.items[int(geo.lab[cs[1]])].get("name") if int(geo.lab[cs[1]]) in geo.items else
                                            {LABEL_TABLE: "table", LABEL_CLUTTER: "distractor", LABEL_DISH: "dish"}.get(int(geo.lab[cs[1]]))}}


def scene_record(sid: str, scan_dir, spec: dict, thr: float = WARN_M) -> dict:
    """All frames of a T2 scan with a smallest depth below `thr`, classified, plus the per-frame minimum of every frame."""
    geo = SceneGeo(scan_dir, spec)
    c2w = np.array(spec["camera"]["c2w"], float)
    frames, mins = [], []
    for i, fr in enumerate(geo.sc.frames):
        dw, dh = int(fr["depthWidth"]), int(fr["depthHeight"])
        d = np.fromfile(Path(scan_dir) / "gt" / "depth_clean" / f"{i:06d}.f32", "<f4").reshape(dh, dw)
        ok = np.isfinite(d) & (d > 0)
        mins.append(float(d[ok].min()) if ok.any() else None)
        rec = frame_record(geo, i, d, geo.sc.K(i), c2w[i], geo.sc.image_size(i), thr=thr)
        if rec:
            frames.append(rec)
    low_cam = []
    if len(c2w) > N_STOCK:
        dd, ix = geo.tree.query(c2w[N_STOCK:, :3, 3])
        for k, (dist, j) in enumerate(zip(dd, ix)):
            lab = int(geo.lab[j])
            low_cam.append({"frame": N_STOCK + k, "dist_m": float(dist), "label": lab, "what": geo.items[lab].get("name") if lab in geo.items else {LABEL_TABLE: "table", LABEL_CLUTTER: "distractor", LABEL_DISH: "dish"}.get(lab, str(lab)),
                            "height_m": float(c2w[N_STOCK + k, 2, 3])})
    dist_items = [{"name": d.get("name"), "radius_m": float(np.hypot(*d["location"][:2])), "top_m": geo.dis_top[k], "glass": bool(d.get("glass")), "fmt": d.get("fmt")} for k, d in enumerate(geo.dis)]
    low = [mins[i] for i in range(N_STOCK, len(mins)) if mins[i] is not None]
    return {"sid": sid, "n_frames": len(mins), "min_depth_low_frames_m": min(low) if low else None, "min_depth_stock_frames_m": min([m for m in mins[:N_STOCK] if m is not None], default=None),
            "frames": frames, "low_camera_nearest_gt": low_cam, "n_distractors": len(geo.dis), "distractors": dist_items,
            "items": [{"id": i, "name": it.get("name"), "category": it.get("category"), "top_m": geo.item_stats[i]["top_m"], "r_max_m": geo.item_stats[i]["r_max_m"]} for i, it in geo.items.items()],
            "dish": {"kind": geo.cont.get("kind"), "R_m": float(geo.cont["R"]), "H_m": float(geo.cont["H"])}, "mat": bool(geo.mat), "table_kind": ((spec.get("table") or {}).get("pbr") or {}).get("kind")}


# ------------------------------------------------------------------------------------------------------------------------ over the scenes
def primary(rec: dict) -> dict | None:
    """The fail-level frame with the smallest depth (the one that decides the verdict), else None."""
    fl = [f for f in rec["frames"] if f["level"] == "fail"]
    return min(fl, key=lambda f: f["min_depth_m"]) if fl else None


def run(acc: list[dict], qa_dir, out_root, arm: str = "T2", identity_tol=None, thr: float = WARN_M) -> dict:
    """E2 causes of the accepted scenes (manifest rows `acc`): the scenes whose T2 capture fails synth.qa_gate E2_near_plane (QA records) get the full record; every scene with a T2 scan is also scanned for
    near misses (frames below `thr`, which includes the fail frames) so that the clearance of the passing scenes is on record."""
    from eval import confirmcap as cc
    qa_dir = Path(qa_dir)
    scenes: dict = {}
    for r in acc:
        sid = r["scene"]
        f = qa_dir / f"{sid}.json"
        scan = Path(out_root) / arm / "scans" / sid
        spec_f = Path(out_root) / arm / "specs" / sid / "spec.json"
        if not f.exists() or not (scan / "gt.json").exists() or not spec_f.exists():
            continue
        q = json.loads(f.read_text())
        cc.check_qa_tolerance(q, identity_tol)
        rec = scene_record(sid, scan, json.loads(spec_f.read_text()), thr)
        rec.update(e2_failed=cc.E2_GATE in cc.failed_gates(q), failure_class=cc.failure_class(q), recipe=r.get("recipe_requested") or r.get("recipe") or "v1", layout=r.get("layout"), stratum=r.get("stratum"),
                   n_items=r.get("n_items", len(r.get("items") or [])), qa_ok=bool(q.get("ok")))
        pf = primary(rec)
        rec["primary_cause"] = pf["cause"] if pf else None
        scenes[sid] = rec
    failed = {s: v for s, v in scenes.items() if v["e2_failed"]}
    fr_fail = [f for v in failed.values() for f in v["frames"] if f["level"] == "fail"]
    warn_only = [f for v in scenes.values() for f in v["frames"] if f["level"] == "warn" and f["kind"] == "low_frame"]
    summ = {"threshold_m": FAIL_M, "warn_threshold_m": thr, "n_scenes_with_t2_scan": len(scenes), "n_scenes": len(failed),
            "scene_cause_counts": dict(sorted(Counter(v["primary_cause"] for v in failed.values()).items(), key=lambda kv: (-kv[1], str(kv[0])))),
            "frame_cause_counts": dict(sorted(Counter(f["cause"] for f in fr_fail).items(), key=lambda kv: (-kv[1], kv[0]))),
            "frame_kind_counts": dict(sorted(Counter(f["kind"] for f in fr_fail).items())),
            "primary_cause_by_scene": {s: failed[s]["primary_cause"] for s in sorted(failed)},
            "e2_only_scene_cause_counts": dict(sorted(Counter(v["primary_cause"] for v in failed.values() if v["failure_class"] == "e2_only").items(), key=lambda kv: (-kv[1], str(kv[0])))),
            "near_miss_low_frames_warn_level": {"n_frames": len(warn_only), "n_scenes": sum(1 for v in scenes.values() if any(x["level"] == "warn" and x["kind"] == "low_frame" for x in v["frames"])),
                                               "cause_counts": dict(sorted(Counter(f["cause"] for f in warn_only).items(), key=lambda kv: (-kv[1], kv[0])))},
            "low_camera_nearest_gt_kind": {grp: dict(sorted(Counter(("food_item" if x["label"] in range(1, 200) else x["what"]) for v in scenes.values() if v["e2_failed"] == (grp == "e2_failed") for x in v["low_camera_nearest_gt"]
                                                                       if x["dist_m"] == min(y["dist_m"] for y in v["low_camera_nearest_gt"])).items())) for grp in ("e2_failed", "e2_passed")},
            "low_camera_min_clearance_m": {grp: [round(min(y["dist_m"] for y in v["low_camera_nearest_gt"]), 4) for v in scenes.values() if v["e2_failed"] == (grp == "e2_failed") and v["low_camera_nearest_gt"]] for grp in ("e2_failed", "e2_passed")},
            "e2_failed_scenes_with_distractor": sum(1 for v in failed.values() if v["n_distractors"]), "n_scenes_with_distractor": sum(1 for v in scenes.values() if v["n_distractors"]),
            "failed_without_distractor": sorted(s for s, v in failed.items() if not v["n_distractors"]),
            "scenes": {s: scenes[s] for s in sorted(scenes)}}
    return summ


def _by(scenes: dict, keyfn) -> dict:
    g: dict = {}
    for v in scenes.values():
        d = g.setdefault(str(keyfn(v)), {"n": 0, "e2_fail": 0})
        d["n"] += 1
        d["e2_fail"] += bool(v["e2_failed"])
    return {k: dict(v, rate=round(v["e2_fail"] / v["n"], 3)) for k, v in sorted(g.items())}


def markdown(res: dict) -> str:
    sc = res["scenes"]
    L = ["# E2_near_plane: what did the low camera come close to? (validation set, T2 captures)", "",
         f"* scenes with a T2 scan: {res['n_scenes_with_t2_scan']}; T2 capture fails E2_near_plane (a frame with smallest noise-free depth < {res['threshold_m']} m): **{res['n_scenes']}**",
         f"* cause of the deciding frame, per scene: {res['scene_cause_counts']} (of those failing E2 ONLY: {res['e2_only_scene_cause_counts']})",
         f"* cause per offending frame: {res['frame_cause_counts']}; kinds {res['frame_kind_counts']}",
         f"* near misses, low frames with smallest depth in [{res['threshold_m']}, {res['warn_threshold_m']}) m (scenes that pass or fail): {res['near_miss_low_frames_warn_level']}",
         f"* E2 failures in scenes with at least one distractor: {res['e2_failed_scenes_with_distractor']} of {res['n_scenes']} (scenes with a distractor: {res['n_scenes_with_distractor']} of {res['n_scenes_with_t2_scan']}); failures without any distractor: {res['failed_without_distractor']}", ""]
    L += ["## Failure rate by scene property (all scenes with a T2 scan)", ""]
    for name, fn in (("distractors", lambda v: v["n_distractors"]), ("recipe", lambda v: v["recipe"]), ("layout", lambda v: v["layout"]), ("stratum", lambda v: v["stratum"])):
        L.append(f"* by {name}: " + "; ".join(f"{k}: {x['e2_fail']} of {x['n']} ({100 * x['rate']:.0f} %)" for k, x in _by(sc, fn).items()))
    L += ["", "## Failing scenes", "", "| scene | class | frame | min depth (m) | cause | object | object top (m) | camera height (m) | camera radius (m) | radial gap (m) | az offset (deg) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s, v in sc.items():
        if not v["e2_failed"]:
            continue
        for f in v["frames"]:
            if f["level"] != "fail":
                continue
            o = f["object"] or {}
            nm = o.get("name") or o.get("kind") or ""
            L.append(f"| {s} | {v['failure_class']} | {f['frame']} ({f['kind'].replace('_frame', '')}) | {f['min_depth_m']:.4f} | {f['cause']} | {nm} | {('%.3f' % o['top_m']) if o.get('top_m') is not None else ''} | "
                     f"{f['camera']['height_m']:.3f} | {f['camera']['radius_m']:.3f} | {f['radial_gap_camera_minus_point_m']:.3f} | {f['azimuth_offset_deg']:.0f} |")
    return "\n".join(L) + "\n"


def overlay(scan_dir, frame: int, point_px: tuple[int, int] | None, out_path, size=(640, 480)) -> None:
    """RGB of one frame with a ring at the minimum-depth pixel (a few frames of the NON-sealed validation set, for a human look)."""
    from PIL import Image, ImageDraw
    with Image.open(Path(scan_dir) / "rgb" / f"{frame:06d}.jpg") as im:
        im = im.convert("RGB")
        W, H = im.size
        dr = ImageDraw.Draw(im)
        if point_px:
            u, v = point_px[0] * W / 256.0, point_px[1] * H / 192.0
            for rad in (40, 44, 48):
                dr.ellipse([u - rad, v - rad, u + rad, v + rad], outline=(255, 0, 0))
        im.resize(size).save(out_path, quality=85)
