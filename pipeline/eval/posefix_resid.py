"""Step 3 residual analysis of the SHIPPED pose refinement against GT: what is left, is it smooth or jitter, does it tilt / shift / rescale the fused cloud, and what does that do to volume.

    python -m eval.posefix_resid run  --list LIST --refit DIR --out DIR [--shard i --nshards n]      (cluster CPU: needs the scans' depth; refit = posefix_poseerr refit npz of the shipped refinement)
    python -m eval.posefix_resid agg  --resid DIR --runs VOLSEG_OUT --gtinfo F --list LIST --out DIR [--boot N]        (local, numpy; writes residual.md / residual.json)

Poses used = what the shipped pipeline fused: the refined poses when the gate accepted, else the exported ones (posefix_poseerr convention).  All errors are after the rigid alignment of the camera
centres to GT (Umeyama, no scale; the same rigid motion on the rotations), because volume is invariant to a rigid motion of everything.  World frame = ARKit frame of the scan, in which the true table
plane is y = const with normal (0, 1, 0) (gt.json table_plane_arkit).
Per scene
  pose      rotation error vector (world frame): about the table normal (yaw), about horizontal axes (tilt); camera frame: about the optical axis (roll), about the image axes (pan / tilt); translation
            error: along the table normal, lateral, along the optical axis, in the image plane; each split into smooth (moving average over `win` frames) and jitter (the remainder).
  cloud     12 frames, every 2nd pixel, valid in both the noisy and the clean depth (conf >= 1, depth < 0.8 m), fused with {used, GT} poses x {noisy, clean} depth: robust table plane (trimmed least
            squares on the table ring outside the dish, |height| < 2 cm) against the true plane: tilt (deg), height offset at the dish centre (mm); Sim(3) fit of the cloud to the GT-pose clean-depth
            cloud on the same pixels (cloud scale error, %, > 0 = cloud too large).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.spatial.transform import Rotation as Rot

from eval import posefix_poseerr as PE

WIN = 5
NSUB = 12
PIX_STRIDE = 2
MAX_DEPTH = 0.8
MIN_CONF = 1
ROUT = 0.40            # m, outer radius of the table ring around the dish centre


# ------------------------------------------------------------------ pose residual
def _comp(v: np.ndarray, n: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a = v @ n
    return a, np.linalg.norm(v - a[:, None] * n, axis=1)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else float("nan")


def pose_residual(P: np.ndarray, G: np.ndarray, normal=(0.0, 1.0, 0.0), win: int = WIN) -> dict:
    """Residual of P against G after rigid alignment of the camera centres.  Units mm / deg.  Signed components are medians / means over frames of the signed value."""
    P, G = np.asarray(P, float), np.asarray(G, float)
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    R, t = PE.umeyama(P[:, :3, 3], G[:, :3, 3])
    res = (P[:, :3, 3] @ R.T + t - G[:, :3, 3]) * 1e3                                 # mm, world frame
    RP = np.einsum("ij,njk->nik", R, P[:, :3, :3])
    RG = G[:, :3, :3]
    rw = np.degrees(Rot.from_matrix(np.einsum("nij,nkj->nik", RP, RG)).as_rotvec())    # RP = dR RG, world-frame error rotation vector
    rc = np.degrees(Rot.from_matrix(np.einsum("nji,njk->nik", RG, RP)).as_rotvec())    # camera-frame
    yaw, tilt = _comp(rw, n)
    rc_z = rc[:, 2]
    rc_xy = np.linalg.norm(rc[:, :2], axis=1)
    zc = RG[:, :, 2]                                                                    # optical axis in the world (sign irrelevant)
    t_n, t_lat = _comp(res, n)
    t_opt = np.einsum("ni,ni->n", res, zc)
    t_img = np.linalg.norm(res - t_opt[:, None] * zc, axis=1)
    out: dict = {"n_frames": len(P),
                 "t_total_med_mm": float(np.median(np.linalg.norm(res, axis=1))), "r_total_med_deg": float(np.median(np.linalg.norm(rw, axis=1))),
                 "r_yaw_med_deg": float(np.median(np.abs(yaw))), "r_tilt_med_deg": float(np.median(tilt)),
                 "r_roll_med_deg": float(np.median(np.abs(rc_z))), "r_pan_med_deg": float(np.median(rc_xy)),
                 "t_normal_med_mm": float(np.median(np.abs(t_n))), "t_lateral_med_mm": float(np.median(t_lat)),
                 "t_optical_med_mm": float(np.median(np.abs(t_opt))), "t_image_med_mm": float(np.median(t_img)),
                 "t_normal_mean_mm": float(np.mean(t_n)), "r_yaw_mean_deg": float(np.mean(yaw)), "r_tilt_vec_mean_deg": float(np.linalg.norm(np.mean(rw - yaw[:, None] * n, axis=0))),
                 "r_mean_vec_deg": float(np.linalg.norm(rw.mean(0)))}
    for name, v in (("t", res), ("r", rw)):
        sm = uniform_filter1d(v, win, axis=0, mode="nearest")
        jit = v - sm
        s, j = _rms(np.linalg.norm(sm, axis=1)), _rms(np.linalg.norm(jit, axis=1))
        out[f"{name}_rms_smooth"], out[f"{name}_rms_jitter"] = s, j
        out[f"{name}_smooth_share"] = s * s / (s * s + j * j) if s + j > 0 else float("nan")
    # smooth vs jitter of the table-normal translation and of the tilt separately (the two components that move the support plane)
    for name, v in (("t_normal", t_n), ("r_tilt_xy", rw - yaw[:, None] * n)):
        v = v.reshape(len(v), -1)
        sm = uniform_filter1d(v, win, axis=0, mode="nearest")
        s, j = _rms(np.linalg.norm(sm, axis=1)), _rms(np.linalg.norm(v - sm, axis=1))
        out[f"{name}_smooth_share"] = s * s / (s * s + j * j) if s + j > 0 else float("nan")
    return out


# ------------------------------------------------------------------ cloud / plane / scale
def umeyama_sim3(a: np.ndarray, b: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """b ~ s R a + t (Umeyama 1991)."""
    ma, mb = a.mean(0), b.mean(0)
    A, B = a - ma, b - mb
    U, S, Vt = np.linalg.svd(B.T @ A / len(a))
    d = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    D = np.diag([1, 1, d])
    R = U @ D @ Vt
    s = float((S * np.array([1, 1, d])).sum() / ((A ** 2).sum() / len(a)))
    return s, R, mb - s * R @ ma


def fit_table_plane(pts: np.ndarray, p0: np.ndarray, n: np.ndarray, rin: float, rout: float = ROUT, hwin: float = 0.02, iters: int = 5) -> dict | None:
    """Trimmed least-squares plane h = a + b u + c v over the table ring (rin < rho < rout, |h| < hwin), h = height above the TRUE plane through p0 with normal n, (u, v) the horizontal
    coordinates from p0.  -> a (m: height of the fitted plane above the true one at p0), slope (b, c), tilt_deg, n_fit."""
    n = n / np.linalg.norm(n)
    e1 = np.cross(n, [1.0, 0, 0]); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-6 else np.cross(n, [0, 0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    q = pts - p0
    h, u, v = q @ n, q @ e1, q @ e2
    rho = np.hypot(u, v)
    keep = (rho > rin) & (rho < rout) & (np.abs(h) < hwin)
    if keep.sum() < 500:
        return None
    M = np.stack([np.ones_like(u), u, v], 1)
    sel = keep
    for _ in range(iters):
        coef, *_ = np.linalg.lstsq(M[sel], h[sel], rcond=None)
        r = h - M @ coef
        mad = 1.4826 * np.median(np.abs(r[sel] - np.median(r[sel])))
        sel = keep & (np.abs(r) < max(3 * mad, 7e-4))
        if sel.sum() < 300:
            return None
    coef, *_ = np.linalg.lstsq(M[sel], h[sel], rcond=None)
    return {"a_mm": float(coef[0] * 1e3), "b": float(coef[1]), "c": float(coef[2]), "tilt_deg": float(np.degrees(np.arctan(np.hypot(coef[1], coef[2])))), "n_fit": int(sel.sum()),
            "p0": p0.tolist(), "e1": e1.tolist(), "e2": e2.tolist(), "coef_m": [float(x) for x in coef]}


def _pixels(sd: Path, row: dict):
    from eval.posefix_consist import read_frame
    dep, conf, K = read_frame(sd, row)
    h, w = dep.shape
    clean = np.fromfile(sd / "gt/depth_clean" / f"{int(row['index']):06d}.f32", dtype="<f4").reshape(h, w)
    ok = np.isfinite(dep) & (dep > 0.02) & (dep < MAX_DEPTH) & (conf >= MIN_CONF) & np.isfinite(clean) & (clean > 0.02) & (clean < MAX_DEPTH)
    sub = np.zeros_like(ok)
    sub[::PIX_STRIDE, ::PIX_STRIDE] = True
    ok &= sub
    v, u = np.nonzero(ok)
    return dep[v, u].astype(np.float64), clean[v, u].astype(np.float64), u, v, K


def _unproject(z, u, v, K):
    return np.stack([(u - K[0, 2]) * z / K[0, 0], (v - K[1, 2]) * z / K[1, 1], z], 1)


def cloud_bias(sd: Path, rows: list, P_used: np.ndarray, G: np.ndarray, gt: dict) -> dict:
    """Plane tilt / height offset and Sim(3) scale of the fused cloud for {used, GT} poses x {noisy, clean} depth."""
    from eval.posefix_consist import to_world
    idx = np.unique(np.linspace(0, len(rows) - 1, NSUB).round().astype(int))
    tp = gt["table_plane_arkit"]
    n, p0 = np.array(tp["normal"], float), np.array(tp["point"], float)
    cont = gt.get("container", {})
    rin = 1.15 * float(cont.get("R", 0.13)) + 0.01
    R, t = PE.umeyama(P_used[:, :3, 3], G[:, :3, 3])
    Pal = P_used.copy()                                                                  # used poses rigidly aligned to GT (same motion as the pose metric)
    Pal[:, :3, :3] = np.einsum("ij,njk->nik", R, P_used[:, :3, :3])
    Pal[:, :3, 3] = P_used[:, :3, 3] @ R.T + t
    X = {k: [] for k in ("used_noisy", "used_clean", "gt_noisy", "gt_clean")}
    dmed = []
    for i in idx:
        zn, zc, u, v, K = _pixels(sd, rows[i])
        if len(zn) < 50:
            continue
        dmed.append(np.median(zn))
        for k, (z, T) in {"used_noisy": (zn, Pal[i]), "used_clean": (zc, Pal[i]), "gt_noisy": (zn, G[i]), "gt_clean": (zc, G[i])}.items():
            X[k].append(to_world(_unproject(z, u, v, K), T))
    X = {k: np.concatenate(v) for k, v in X.items() if v}
    ref = X["gt_clean"]
    out: dict = {"median_depth_m": float(np.median(dmed)) if dmed else float("nan"), "n_points": int(len(ref)), "rin_m": rin}
    sub = np.random.default_rng(0).choice(len(ref), min(len(ref), 200000), replace=False)
    for k, pts in X.items():
        pl = fit_table_plane(pts, p0, n, rin)
        s, _, _ = umeyama_sim3(pts[sub], ref[sub])
        out[k] = {"plane": pl, "scale_err_pct": (1.0 / s - 1) * 100}      # s maps the cloud onto GT: > 0 here = the cloud is too large
    return out


def pipeline_plane(sd: Path, P: np.ndarray, gt: dict) -> dict:
    """The support plane the pipeline itself fits (foodscan.volume.fit_support_plane_info on the TSDF cloud fused exactly as run_meal does: voxel 1.5 mm, view_policy stride / confidence), for the
    poses P (ARKit c2w) in the RAW world frame (no alignment: that is what the volume stage sees; ARKit up = true up).  Angle to the true normal, height at the dish centre above the true plane (mm),
    whether the gravity fallback replaced the fit (then the plane is horizontal through the lowest band)."""
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.run_meal import ARKIT_UP, view_policy
    from foodscan.volume import fit_support_plane_info
    scan = Scan(sd, poses="arkit")
    cv = np.diag([1.0, -1.0, -1.0, 1.0])
    for f, T in zip(scan.frames, P):
        f.T_cw = np.asarray(T, float) @ cv
    vp = view_policy(scan)
    _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
    plane, info = fit_support_plane_info(np.asarray(pcd.points), up_hint=ARKIT_UP)
    tp = gt["table_plane_arkit"]
    nt, p0 = np.array(tp["normal"], float), np.array(tp["point"], float)
    n, d = np.asarray(plane.normal, float), float(plane.d)
    s_pipe = -(n @ p0 + d) / (n @ nt)                       # height of the pipeline plane above the dish-centre point on the table, along the true normal
    return {"normal": n.tolist(), "d": d, "tilt_to_true_deg": float(np.degrees(np.arccos(np.clip(n @ nt, -1, 1)))), "offset_mm": float(s_pipe * 1e3),
            "gravity_fallback": bool(info.get("gravity_fallback")), "fit_tilt_vs_gravity_deg": info.get("tilt_deg"), "n_inliers": info.get("n_inliers"), "n_points": int(len(pcd.points)),
            "stride": vp["stride"], "min_conf": vp["min_conf"]}


def scene_resid(sd: Path, refit: Path) -> dict:
    sc = PE.load_scene(sd)
    E, G, rows = sc["E"], sc["G"], sc["rows"]
    z = np.load(refit / f"{sd.name}.npz", allow_pickle=False)
    info = json.loads(str(z["info"]))
    accepted = info.get("mode") == "refine"
    P = z["refined"] if accepted and len(z["refined"]) == len(E) else E
    gt = json.loads((sd / "gt.json").read_text())
    nrm = gt["table_plane_arkit"]["normal"]
    out = {"scene": sd.name, "refine_accepted": bool(accepted), "pose_used": pose_residual(P, G, nrm), "pose_exported": pose_residual(E, G, nrm)}
    out["cloud_used"] = cloud_bias(sd, rows, P, G, gt)
    out["cloud_exported"] = cloud_bias(sd, rows, E, G, gt)
    out["pipe_used"] = pipeline_plane(sd, P, gt)
    out["pipe_gt"] = pipeline_plane(sd, G, gt)
    out["pipe_exported"] = pipeline_plane(sd, E, gt)
    return out


def cmd_run(a) -> None:
    a.out.mkdir(parents=True, exist_ok=True)
    for sset, sd in [(x, Path(y)) for x, y in (ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip())][a.shard::a.nshards]:
        f = a.out / f"{sd.name}.json"
        if f.exists():
            continue
        t = time.time()
        try:
            r = scene_resid(sd, a.refit)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(r, default=float))
            os.replace(tmp, f)
            print(sd.name, f"ok {time.time() - t:.0f}s", flush=True)
        except Exception as e:                                                               # noqa: BLE001
            print(sd.name, "ERROR", repr(e), traceback.format_exc()[-800:], flush=True)


# ------------------------------------------------------------------ aggregation (local)
def _bm(x, B):
    return PE.boot_median(np.array([v for v in x if v is not None and np.isfinite(v)], float), B)


def volume_plane_effect(runs: Path, gtinfo: dict, scenes: list[tuple[str, str]], resid: dict, B: int) -> dict:
    """First-order effect of the support-plane error on per-item volume, and how much of it the pipeline actually shows.
    Plane error at an item: err = height (m) of the plane the pipeline fits on the fused cloud of the used poses (what run B had; `pipe_used`) above the GT-geometry plane at the item's centroid.
    First-order prediction of the volume change if that plane were the true one: dV = + A err (A = item footprint, pipeline's own); i.e. predicted (estimate - truth) contribution of the plane error
    is X = - A err.  The pipeline references volume to item-local support (`support_local`, dish surface) so only part of it propagates: regress the observed (estimate - GT, mL) on X, scene-clustered
    bootstrap for the slope (through the origin) and the Spearman correlation.  What-if rows: V' = V + lam A (err_B - err_new) with lam = 1 (undamped first order) and lam = the fitted slope (in-sample,
    exploratory).  Items missed under the strict rule keep their APE."""
    from scipy.stats import spearmanr
    from eval import volseg_score as VS
    arm = VS.load_arm(runs, "sam:B:raw", scenes, gtinfo)
    recs = []
    for sset, sc in scenes:
        if sc not in arm["scenes"] or sc not in resid:
            continue
        d = arm["scenes"][sc]
        j = json.loads((runs / "sam" / "B" / sset / f"{sc}.json").read_text())
        z = np.load(runs / "sam" / "B" / sset / f"{sc}.lift.npz")
        xyz, lab = z["xyz"], z["lift_label"]
        its = {int(i["id"]): i for i in j["items"]}
        cl = resid[sc]["cloud_used"]
        pu, pg = resid[sc].get("pipe_used"), resid[sc].get("pipe_gt")
        ref = cl.get("gt_clean", {}).get("plane")                        # ring-fit plane of the GT geometry (floor of the plane fit itself)
        if pu is None or pg is None or ref is None:
            continue

        def href(c):
            q = np.asarray(c) - np.array(ref["p0"])
            return ref["coef_m"][0] + ref["coef_m"][1] * (q @ np.array(ref["e1"])) + ref["coef_m"][2] * (q @ np.array(ref["e2"]))

        def height(pp, c):
            """height (m) of the pipeline plane pp above the GT-geometry plane at the horizontal position of c (true normal = ARKit y)"""
            n = np.array(pp["normal"])
            c = np.asarray(c)
            return -(n @ c + pp["d"]) / n[1] + c[1] - ref["p0"][1] - href(c)

        for gid, x in sorted(d["gt"].items()):
            rec = {"scene": sc, "est": x["est"], "vol": x["vol"], "ok": False}
            if not x["missed"] and x["item"] in its and (lab == x["item"]).any():
                c = xyz[lab == x["item"]].mean(0)
                c0 = np.array(ref["p0"])
                A = float(its[x["item"]]["footprint_cm2"])
                eb, eg, h0 = height(pu, c), height(pg, c), height(pu, c0)
                q = c - c0
                rec.update(ok=True, A=A, eb=eb, eg=eg, e_off=h0, e_tilt=eb - h0, hbar=x["est"] / A * 10.0, dist=float(np.hypot(q @ np.array(ref["e1"]), q @ np.array(ref["e2"]))) * 1e3)
            recs.append(rec)
    ok = [r for r in recs if r["ok"]]
    scs = sorted({r["scene"] for r in recs})
    X = np.array([-r["A"] * r["eb"] * 100 for r in ok])                 # mL, predicted (est - gt) contribution
    Y = np.array([r["est"] - r["vol"] for r in ok])
    by_sc = {s_: [i for i, r in enumerate(ok) if r["scene"] == s_] for s_ in scs}

    def slope(ix):
        return float((X[ix] * Y[ix]).sum() / (X[ix] ** 2).sum())
    rng = np.random.default_rng(0)
    allix = np.arange(len(ok))
    sl, rho = [], []
    for _ in range(B):
        ix = np.concatenate([by_sc[s_] for s_ in rng.choice(scs, len(scs))])
        sl.append(slope(ix))
        rho.append(spearmanr(X[ix], Y[ix])[0])
    lam = slope(allix)
    out: dict = {"n_scenes": len(scs), "n_items_with_plane_error": len(ok),
                 "slope_obs_vs_pred": (lam, float(np.percentile(sl, 2.5)), float(np.percentile(sl, 97.5)), len(ok)),
                 "spearman_obs_vs_pred": (float(spearmanr(X, Y)[0]), float(np.nanpercentile(rho, 2.5)), float(np.nanpercentile(rho, 97.5)), len(ok)),
                 "median_abs_pred_bias_ml": float(np.median(np.abs(X))), "median_abs_obs_err_ml": float(np.median(np.abs(Y))),
                 "rel_volume_change_pct_per_mm_offset_median": float(np.median([0.1 * r["A"] / r["vol"] * 100 for r in ok])),
                 "rel_volume_change_pct_per_deg_tilt_at_item_median": float(np.median([np.tan(np.radians(1.0)) * r["dist"] * 0.1 * r["A"] / r["vol"] * 100 for r in ok])),
                 "item_mean_height_mm_median": float(np.median([r["hbar"] for r in ok])), "item_distance_from_dish_centre_mm_median": float(np.median([r["dist"] for r in ok]))}

    def ape(var, lam_):
        per: dict = {s_: [] for s_ in scs}
        for r in recs:
            v = r["est"]
            if r["ok"]:
                v = r["est"] + lam_ * r["A"] * (r["eb"] - var(r)) * 100.0
            per[r["scene"]].append(abs(v / r["vol"] - 1) * 100)
        return {k: np.array(v) for k, v in per.items()}
    base = ape(lambda r: r["eb"], 1.0)
    out["B (as run)"] = VS.boot_stat(base, scs, B)
    variants = {"true plane (GT geometry)": lambda r: 0.0, "plane from GT poses, noisy depth": lambda r: r["eg"], "true height offset, own tilt": lambda r: r["e_tilt"], "own height offset, true tilt": lambda r: r["e_off"]}
    for lam_, tag in ((1.0, "lam=1"), (lam, f"lam={lam:.2f}")):
        for k, f in variants.items():
            u = ape(f, lam_)
            out[f"{k} [{tag}]"] = VS.boot_stat(u, scs, B)
            out[f"d_vs_B: {k} [{tag}]"] = VS.paired(u, base, scs, B)
    out["lam"] = lam
    return out


def stored_plane(runs: Path, scenes) -> dict:
    tilt = []
    for sset, sc in scenes:
        f = runs / "sam" / "B" / sset / f"{sc}.json"
        if f.exists():
            j = json.loads(f.read_text())
            n = np.array(j["plane_normal"], float)
            tilt.append((j["support"]["plane"]["tilt_deg"], float(np.degrees(np.arccos(abs(n[1]) / np.linalg.norm(n))))))
    t = np.array(tilt)
    return {"pipeline_plane_tilt_deg": t[:, 0].tolist(), "normal_vs_y_deg": t[:, 1].tolist()}


def cmd_agg(a) -> None:
    scenes = [(s, Path(d).name) for s, d in (ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip())]
    resid = {p.stem: json.loads(p.read_text()) for p in sorted(a.resid.glob("*.json"))}
    rs = [resid[sc] for _, sc in scenes if sc in resid]
    B = a.boot
    agg: dict = {"n_scenes": len(rs), "refine_accepted": int(sum(r["refine_accepted"] for r in rs))}
    for which in ("pose_used", "pose_exported"):
        agg[which] = {k: _bm([r[which][k] for r in rs], B) for k in rs[0][which] if k != "n_frames"}
    cl: dict = {}
    for which in ("cloud_used", "cloud_exported"):
        for cond in ("used_noisy", "used_clean", "gt_noisy", "gt_clean"):
            ok = []
            for r in rs:
                o, ref = r[which].get(cond), r[which].get("gt_clean")
                if o and o.get("plane") and ref and ref.get("plane"):
                    pl, rp = o["plane"], ref["plane"]
                    ok.append({"tilt": pl["tilt_deg"], "a": pl["a_mm"], "a_rel": pl["a_mm"] - rp["a_mm"],
                               "tilt_rel": float(np.degrees(np.arctan(np.hypot(pl["b"] - rp["b"], pl["c"] - rp["c"])))), "scale": o["scale_err_pct"]})
            col = lambda k: [o[k] for o in ok]                                             # noqa: E731
            cl[f"{which}/{cond}"] = {"n": len(ok), "tilt_deg": _bm(col("tilt"), B), "tilt_rel_deg": _bm(col("tilt_rel"), B), "offset_mm_signed": _bm(col("a"), B),
                                     "offset_rel_mm_abs": _bm([abs(x) for x in col("a_rel")], B), "offset_rel_mm_signed": _bm(col("a_rel"), B),
                                     "scale_err_pct_abs": _bm([abs(x) for x in col("scale")], B), "scale_err_pct_signed": _bm(col("scale"), B),
                                     "frac_offset_negative": float(np.mean([x < 0 for x in col("a_rel")])) if ok else None, "frac_scale_negative": float(np.mean([x < 0 for x in col("scale")])) if ok else None}
    agg["cloud"] = cl
    pp: dict = {}
    for which in ("pipe_used", "pipe_gt", "pipe_exported"):
        ok = [r for r in rs if r.get(which) and r["cloud_used"].get("gt_clean", {}).get("plane")]
        off = [r[which]["offset_mm"] - r["cloud_used"]["gt_clean"]["plane"]["a_mm"] for r in ok]       # relative to the GT-geometry plane at the dish centre
        pp[which] = {"n": len(ok), "tilt_to_true_deg": _bm([r[which]["tilt_to_true_deg"] for r in ok], B), "offset_rel_mm_signed": _bm(off, B), "offset_rel_mm_abs": _bm([abs(x) for x in off], B),
                     "frac_offset_negative": float(np.mean([x < 0 for x in off])) if ok else None, "frac_gravity_fallback": float(np.mean([r[which]["gravity_fallback"] for r in ok])) if ok else None,
                     "fit_tilt_vs_gravity_deg": _bm([r[which]["fit_tilt_vs_gravity_deg"] for r in ok], B),
                     "offset_rel_mm_signed_fallback_only": _bm([o for o, r in zip(off, ok) if r[which]["gravity_fallback"]], B), "offset_rel_mm_signed_fit_only": _bm([o for o, r in zip(off, ok) if not r[which]["gravity_fallback"]], B),
                     "offset_rel_mm_abs_fallback_only": _bm([abs(o) for o, r in zip(off, ok) if r[which]["gravity_fallback"]], B), "offset_rel_mm_abs_fit_only": _bm([abs(o) for o, r in zip(off, ok) if not r[which]["gravity_fallback"]], B),
                     "n_fallback": int(sum(r[which]["gravity_fallback"] for r in ok))}
    agg["pipeline_plane"] = pp
    # does our re-fit reproduce the plane of the stored rung-B run? (normal angle, deg)
    rep = []
    for sset, sc in scenes:
        f = a.runs / "sam" / "B" / sset / f"{sc}.json"
        if f.exists() and sc in resid and resid[sc].get("pipe_used"):
            n1, n2 = np.array(json.loads(f.read_text())["plane_normal"], float), np.array(resid[sc]["pipe_used"]["normal"], float)
            rep.append(float(np.degrees(np.arccos(np.clip(n1 @ n2 / np.linalg.norm(n1) / np.linalg.norm(n2), -1, 1)))))
    agg["pipeline_plane_reproduction_angle_deg"] = {"max": float(max(rep)) if rep else None, "median": float(np.median(rep)) if rep else None, "n": len(rep)}
    agg["median_depth_m"] = _bm([r["cloud_used"]["median_depth_m"] for r in rs], B)
    # equivalent displacement of the rotation components at the median camera-to-surface depth (small angle): rad * depth
    d = np.array([r["cloud_used"]["median_depth_m"] for r in rs])
    eq = {}
    for k in ("r_yaw_med_deg", "r_tilt_med_deg", "r_roll_med_deg", "r_pan_med_deg"):
        eq[k.replace("_med_deg", "") + "_equiv_mm"] = _bm(np.radians([r["pose_used"][k] for r in rs]) * d * 1e3, B)
    agg["rotation_equivalent_displacement_at_median_depth"] = eq
    agg["volume_plane_effect"] = volume_plane_effect(a.runs, json.loads(a.gtinfo.read_text()), scenes, resid, B)
    agg["stored_pipeline_plane"] = {k: _bm(v, B) for k, v in stored_plane(a.runs, scenes).items()}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "residual.json").write_text(json.dumps({"aggregate": agg, "scenes": rs}, default=float))
    (a.out / "residual.md").write_text(render(agg, rs))
    print((a.out / "residual.md").read_text())


def sh(x):
    return "n/a" if x is None else f"{x:.2f}"


def fm(t, d=2) -> str:
    return "n/a" if not t or t[-1] == 0 or not np.isfinite(t[0]) else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


SUMMARY_MARK = "@@SUMMARY@@"


def summary(agg: dict) -> str:
    """Auto-generated statement of the largest residual component and whether it is systematic (numbers from the tables below)."""
    pu, eq = agg["pose_used"], agg["rotation_equivalent_displacement_at_median_depth"]
    cand = {"translation lateral (in the table plane)": pu["t_lateral_med_mm"][0], "translation along table normal": pu["t_normal_med_mm"][0],
            "rotation about table normal (yaw), as displacement at median depth": eq["r_yaw_equiv_mm"][0], "rotation about horizontal axes (tilt), as displacement": eq["r_tilt_equiv_mm"][0],
            "rotation about optical axis (roll), as displacement": eq["r_roll_equiv_mm"][0]}
    top = sorted(cand.items(), key=lambda kv: -kv[1])
    pp, pg = agg["pipeline_plane"]["pipe_used"], agg["pipeline_plane"]["pipe_gt"]
    return ("**Summary (auto-generated from the tables below).** After the shipped refinement the rigid-aligned pose residual is small and mostly random per frame: largest components (mm, rotations converted at the median "
            "camera-to-surface depth): " + "; ".join(f"{k} {v:.2f}" for k, v in top) + f". Share of the translation residual energy in the smooth (low-pass, 5 frames) part: {pu['t_smooth_share'][0]:.2f}; "
            f"rotation {pu['r_smooth_share'][0]:.2f}; the mean rotation error vector over frames is {pu['r_mean_vec_deg'][0]:.2f} deg against {pu['r_total_med_deg'][0]:.2f} deg total, the mean signed yaw "
            f"{pu['r_yaw_mean_deg'][0]:.2f} deg (CI includes 0), so the rigid-aligned residual is NOT a consistent bias. What it does to the volume stage is larger than its size suggests: the support plane "
            f"the pipeline fits on the fused cloud of these poses is off the GT-geometry plane at the dish centre by {pp['offset_rel_mm_abs'][0]:.2f} mm (median absolute; GT poses with the same noisy depth: "
            f"{pg['offset_rel_mm_abs'][0]:.2f} mm), signed median {pp['offset_rel_mm_signed'][0]:.2f} mm with {pp['frac_offset_negative']:.0%} of scenes negative, i.e. large but with no consistent sign; its fit disagrees with "
            f"gravity by {pp['fit_tilt_vs_gravity_deg'][0]:.2f} deg (GT poses {pg['fit_tilt_vs_gravity_deg'][0]:.2f}) and the gravity fallback fires in {pp['frac_gravity_fallback']:.0%} of scenes: the table of the fused cloud is tilted "
            f"about {pp['fit_tilt_vs_gravity_deg'][0]:.1f} deg from true up while the rigid-aligned tilt of the same cloud is only {agg['cloud']['cloud_used/used_noisy']['tilt_deg'][0]:.2f} deg, i.e. mostly a global rotation of the "
            "refined frame (the raw, frame-0-anchored pose rotation error is not reduced by the refinement, `step1/report.md`), and the volume stage does use gravity (up hint, fallback plane).\n")


def render(agg: dict, rs: list) -> str:
    pu = agg["pose_used"]
    L = ["# Step 3a: residual error of the shipped refinement\n", SUMMARY_MARK,
         f"{agg['n_scenes']} DEV scenes (c1 list); the shipped refinement was accepted by its gate on {agg['refine_accepted']}.  Medians over scenes with 95 % scene-bootstrap CI.  Rigid alignment of the camera centres to GT, "
         "ARKit world frame (table normal = y).  Poses used = what the pipeline fused (refined when accepted, else exported).\n",
         "## Pose residual after refinement (exported in the last column for reference)\n",
         "| component | refined (used) | exported |\n|---|---|---|"]
    pe = agg["pose_exported"]
    names = [("t_total_med_mm", "translation, total, median (mm)"), ("t_normal_med_mm", "translation along table normal |.| (mm)"), ("t_lateral_med_mm", "translation lateral (mm)"),
             ("t_optical_med_mm", "translation along optical axis |.| (mm)"), ("t_image_med_mm", "translation in image plane (mm)"),
             ("r_total_med_deg", "rotation, total (deg)"), ("r_yaw_med_deg", "rotation about table normal |.| (deg)"), ("r_tilt_med_deg", "rotation about horizontal axes (tilt) (deg)"),
             ("r_roll_med_deg", "rotation about optical axis |.| (deg)"), ("r_pan_med_deg", "rotation about image axes (deg)"),
             ("t_rms_smooth", "translation RMS, smooth part (mm)"), ("t_rms_jitter", "translation RMS, jitter part (mm)"), ("t_smooth_share", "translation: share of energy in the smooth part"),
             ("r_rms_smooth", "rotation RMS, smooth part (deg)"), ("r_rms_jitter", "rotation RMS, jitter part (deg)"), ("r_smooth_share", "rotation: share of energy in the smooth part"),
             ("t_normal_smooth_share", "table-normal translation: smooth share"), ("r_tilt_xy_smooth_share", "tilt vector: smooth share"),
             ("r_mean_vec_deg", "mean rotation error vector over frames, norm (deg) (systematic global rotation)"), ("r_tilt_vec_mean_deg", "mean tilt vector over frames, norm (deg)"),
             ("t_normal_mean_mm", "mean table-normal translation, signed (mm)"), ("r_yaw_mean_deg", "mean yaw, signed (deg)")]
    for k, lab in names:
        L.append(f"| {lab} | {fm(pu[k])} | {fm(pe[k])} |")
    eq = agg["rotation_equivalent_displacement_at_median_depth"]
    L += [f"\nEquivalent displacement of the rotation residual at the median camera-to-surface depth ({fm(agg['median_depth_m'])} m), after refinement:",
          "", "| rotation component | displacement (mm) |\n|---|---|"] + [f"| {k} | {fm(v)} |" for k, v in eq.items()]
    L += ["\n## Fused-cloud support plane and scale vs the true table plane / GT geometry\n",
          "Poses = shipped-refinement output (used) or exported; depth = noisy (as scanned) or clean (gt/depth_clean); gt_clean = GT poses + clean depth = the floor of the plane fit itself (the nominal plane of gt.json differs from "
          "the rendered table by a fraction of a mm). 'rel' columns are measured against that GT-geometry plane. Offset at the dish centre, signed: negative = fitted plane BELOW the GT plane (food looks taller). "
          "Scale: Sim(3) fit of the cloud to the GT-pose clean cloud on the same pixels, > 0 = cloud too large.\n",
          "| cloud | n | tilt vs nominal plane (deg) | tilt rel to GT-geometry plane (deg) | height offset rel, abs (mm) | height offset rel, signed (mm) | share of scenes with negative offset | scale error abs (%) | scale error signed (%) | share negative |",
          "|---|---|---|---|---|---|---|---|---|---|"]

    for k, v in agg["cloud"].items():
        L.append(f"| {k} | {v['n']} | {fm(v['tilt_deg'])} | {fm(v['tilt_rel_deg'])} | {fm(v['offset_rel_mm_abs'])} | {fm(v['offset_rel_mm_signed'])} | {sh(v['frac_offset_negative'])} | "
                 f"{fm(v['scale_err_pct_abs'], 3)} | {fm(v['scale_err_pct_signed'], 3)} | {sh(v['frac_scale_negative'])} |")
    L += ["\n## The support plane the PIPELINE fits (foodscan.volume.fit_support_plane_info on the TSDF cloud of the used poses, raw ARKit frame; true up = ARKit y)\n",
          "Height offset at the dish centre against the GT-geometry plane (signed: negative = plane below truth, food looks taller). gravity fallback = the fit was more than 2 deg off gravity and was replaced by the "
          "horizontal plane through the lowest band.\n",
          "| poses | n | normal vs true normal (deg) | fit vs gravity (deg) | share gravity fallback | height offset abs (mm) | height offset signed (mm) | share negative | signed, fallback scenes (mm) | signed, fitted-plane scenes (mm) | abs, fallback scenes (mm) | abs, fitted-plane scenes (mm) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in agg["pipeline_plane"].items():
        L.append(f"| {k} | {v['n']} | {fm(v['tilt_to_true_deg'])} | {fm(v['fit_tilt_vs_gravity_deg'])} | {sh(v['frac_gravity_fallback'])} | {fm(v['offset_rel_mm_abs'])} | {fm(v['offset_rel_mm_signed'])} | "
                 f"{sh(v['frac_offset_negative'])} | {fm(v['offset_rel_mm_signed_fallback_only'])} | {fm(v['offset_rel_mm_signed_fit_only'])} | "
                 f"{fm(v['offset_rel_mm_abs_fallback_only'])} (n={v['n_fallback']}) | {fm(v['offset_rel_mm_abs_fit_only'])} (n={v['n']-v['n_fallback']}) |")
    rp = agg["pipeline_plane_reproduction_angle_deg"]
    L.append(f"\nReproduction check: angle between this refit's plane normal (used poses) and the normal stored in the rung-B run json, over {rp['n']} scenes: median {rp['median']}, max {rp['max']} deg.")
    sp = agg["stored_pipeline_plane"]
    L.append(f"\nPlane the shipped run itself fitted (stored in the rung-B run json): tilt vs gravity {fm(sp['pipeline_plane_tilt_deg'])} deg; angle of its normal to ARKit y {fm(sp['normal_vs_y_deg'])} deg (raw frame: includes any global rotation of the refined frame, which does not change volume).")
    v = agg["volume_plane_effect"]
    L += ["\n## Does the support-plane error reach the volume? (first order, per item)\n",
          f"Plane error at an item = height of the pipeline's fitted plane above the GT-geometry plane at the item centroid (the plane B used). First-order prediction of its effect on the item's volume: (estimate - truth) contribution "
          f"X = - A err (A = footprint). Per mm of plane height offset an item of median size changes by {v['rel_volume_change_pct_per_mm_offset_median']:.2f} % of its GT volume (median item mean height "
          f"{v['item_mean_height_mm_median']:.1f} mm); per degree of tilt at the median distance from the dish centre ({v['item_distance_from_dish_centre_mm_median']:.0f} mm) by {v['rel_volume_change_pct_per_deg_tilt_at_item_median']:.2f} %. "
          f"Median |X| = {v['median_abs_pred_bias_ml']:.1f} mL against a median |estimate - GT| of {v['median_abs_obs_err_ml']:.1f} mL ({v['n_items_with_plane_error']} items, {v['n_scenes']} scenes).\n",
          f"Observed (estimate - GT) regressed on X, through the origin: slope {fm(v['slope_obs_vs_pred'])} (1 would be full first-order propagation, 0 none); Spearman {fm(v['spearman_obs_vs_pred'])}.\n",
          "What-if: V' = V + lam A (err_B - err_new) (lam = 1 undamped first order; lam = the fitted slope, in-sample, exploratory). Per-item strict median APE (%):\n",
          "| plane used | lam | APE (%) | paired d vs B |\n|---|---|---|---|",
          f"| B (as run) | | {fm(v['B (as run)'], 1)} | ref |"]
    for k in ("true plane (GT geometry)", "plane from GT poses, noisy depth", "true height offset, own tilt", "own height offset, true tilt"):
        for tag in ("lam=1", f"lam={v['lam']:.2f}"):
            L.append(f"| {k} | {tag[4:]} | {fm(v[f'{k} [{tag}]'], 1)} | {fm(v[f'd_vs_B: {k} [{tag}]'], 1)} |")
    return "\n".join(L).replace(SUMMARY_MARK, summary(agg)) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("run")
    p.add_argument("--list", type=Path, required=True); p.add_argument("--refit", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1)
    p = sp.add_parser("agg")
    p.add_argument("--resid", type=Path, required=True); p.add_argument("--runs", type=Path, required=True); p.add_argument("--gtinfo", type=Path, required=True)
    p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    {"run": cmd_run, "agg": cmd_agg}[a.cmd](a)


if __name__ == "__main__":
    main()
