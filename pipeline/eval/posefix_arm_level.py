"""g_level arm of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 6, post-registration): fix the GLOBAL frame after the shipped refinement.

    python -m eval.posefix_arm_level eval --list LIST --out DIR [--shard i --nshards n]     (cluster CPU: up-direction and plane-height metrics of R0 and of every variant, no volume run)
    python -m eval.posefix_arm_level agg  --eval DIR --out DIR [--boot N]                    (local: medians + scene-bootstrap CIs, selection by up error and dish-centre height error, md / json)

Arms (registered in the harness, volume run by `posefix_harness run --arm ...`): g_level_g1 (table ring plane), g_level_g2 (dish rim plane), g_level_g3 (mean implied gravity, simulated IMU, ORACLE reference),
g_level_g4 (g1, g3 as fallback), g_level (= the variant selected by the estimator stage, constant SELECTED below).

All variants rotate the poses R0 (the shipped refinement output) by ONE global rotation about a pivot on the table plane at the dish centre (minimal rotation taking the estimated up u_hat to +Y, the
direction the volume stage treats as gravity), no translation.  Why: foodscan.volume._level_plane replaces the fitted table by the horizontal plane through the lowest band when the fit is > 2 deg off +Y,
and the refined frame is rotated by ~2 deg (a rigid motion of all poses, invisible to every rigid-aligned pose metric, but not to that gate).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
import zlib
from pathlib import Path

import numpy as np

import sys

from eval import posefix_harness as _H

# `python -m eval.posefix_harness run` executes the harness as __main__: the registry the CLI reads is THAT module's ARMS, not the one `import eval.posefix_harness` creates.
_main = sys.modules.get("__main__")
H = _main if (_main is not None and hasattr(_main, "ARMS") and hasattr(_main, "register")) else _H
from eval import posefix_poseerr as PE
from eval.posefix_resid import fit_table_plane

Y = np.array([0.0, 1.0, 0.0])
CV = np.diag([1.0, -1.0, -1.0, 1.0])
ELEV = (0.006, 0.080)       # m, heights above the coarse plane that count as "dish / food" for the dish estimate
ELEV_R = 0.25               # m, radius around the in-plane median that keeps the dish points (iterated once)
MIN_RD = 0.04               # m, floor of the dish radius estimate
RHO_K, RHO_C = 1.15, 0.01   # exclusion radius rho_ex = RHO_K Rd + RHO_C (same form as posefix_resid)
RIM_BAND = (0.8, 1.05)      # g2: radial band of the rim points in units of Rd
RIM_SECTORS, RIM_MIN_SECT, RIM_MIN_PTS = 12, 6, 30
RIM_WIN = (-0.003, 0.001)   # g2: heights relative to the sector's 97th percentile
G3_NOISE_DEG = 0.2          # simulated IMU noise per frame
G4_MAX_DEG = 5.0            # g1 is trusted if within this of +Y
MAX_MOVE_MM, MAX_MOVE_DEG = 15.0, 3.0   # section 3.0 refusal rule
CAP8 = (float("inf"), 8.0)  # post hoc variant g1_cap8 (docs section 6.3): refusal only if the rotation exceeds 8 deg, no centre-displacement cap
SELECTED = "g1"             # variant behind the arm id `g_level`; fixed after the estimator stage (docs section 6.2)
VARIANTS = ("g1", "g2", "g3", "g4")


# ------------------------------------------------------------------ geometry (numpy only)
def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def angle_deg(a, b) -> float:
    return float(np.degrees(np.arccos(np.clip(_unit(a) @ _unit(b), -1, 1))))


def plane_basis(n):
    n = _unit(n)
    e1 = np.cross(n, [1.0, 0.0, 0.0])
    e1 = np.cross(n, [0.0, 0.0, 1.0]) if np.linalg.norm(e1) < 1e-6 else e1
    e1 = _unit(e1)
    return e1, np.cross(n, e1)


def rotation_between(a, b) -> np.ndarray:
    """Minimal rotation taking unit vector a to b (Rodrigues)."""
    a, b = _unit(a), _unit(b)
    v = np.cross(a, b)
    s, c = np.linalg.norm(v), float(a @ b)
    if s < 1e-12:
        return np.eye(3) if c > 0 else -np.eye(3) + 2 * np.outer(a, a)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K * ((1 - c) / s ** 2)


def level_motion(u_hat, pivot) -> np.ndarray:
    """4x4 rigid motion: rotation taking u_hat to +Y about `pivot` (the pivot stays fixed, so the plane height at the pivot is unchanged)."""
    R = rotation_between(u_hat, Y)
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float)
    return M


def apply_motion(P, M) -> np.ndarray:
    return np.einsum("ij,njk->nik", M, np.asarray(P, float))


def apply_motion_pts(pts, M) -> np.ndarray:
    return pts @ M[:3, :3].T + M[:3, 3]


def motion_size(P0, P1) -> tuple[float, float]:
    """Largest per-frame centre displacement (mm) and rotation (deg) between two pose sets."""
    dt = np.linalg.norm(P1[:, :3, 3] - P0[:, :3, 3], axis=1).max() * 1e3
    dr = float(PE.rot_angle_deg(P1[:, :3, :3], P0[:, :3, :3]).max())
    return float(dt), dr


def dish_estimate(pts, n0, d0) -> dict | None:
    """Dish centre (point on the coarse plane), radius and exclusion radius from the points ELEV above the coarse plane (n0.x + d0 = 0, n0 up)."""
    n0 = _unit(n0)
    e1, e2 = plane_basis(n0)
    h = pts @ n0 + d0
    u, v = pts @ e1, pts @ e2
    el = (h > ELEV[0]) & (h < ELEV[1])
    if el.sum() < 200:
        return None
    cu, cv = np.median(u[el]), np.median(v[el])
    near = el
    for _ in range(2):
        near = el & (np.hypot(u - cu, v - cv) < ELEV_R)
        if near.sum() < 200:
            return None
        cu, cv = np.median(u[near]), np.median(v[near])
    r = np.hypot(u[near] - cu, v[near] - cv)
    Rd = max(float(np.percentile(r, 97)), MIN_RD)
    p0 = cu * e1 + cv * e2 - d0 * n0
    return {"p0": p0, "Rd": Rd, "rho_ex": RHO_K * Rd + RHO_C, "n_dish": int(near.sum())}


def _trimmed(u, v, h, iters=5):
    """h = a + b u + c v, trimmed least squares (3 MAD, 0.7 mm floor), as fit_table_plane. -> coef or None."""
    M = np.stack([np.ones_like(u), u, v], 1)
    sel = np.ones(len(u), bool)
    for _ in range(iters):
        coef, *_ = np.linalg.lstsq(M[sel], h[sel], rcond=None)
        r = h - M @ coef
        mad = 1.4826 * np.median(np.abs(r[sel] - np.median(r[sel])))
        sel = np.abs(r) < max(3 * mad, 7e-4)
        if sel.sum() < 30:
            return None
    coef, *_ = np.linalg.lstsq(M[sel], h[sel], rcond=None)
    return coef


def up_g1(pts, n0, d0, dish) -> tuple[np.ndarray, np.ndarray] | None:
    """Table ring plane (trimmed LS outside the dish), two passes in the updated frame. -> (u_hat, pivot on the fitted plane) or None."""
    n, p = _unit(n0), dish["p0"]
    for _ in range(2):
        res = fit_table_plane(pts, p, n, dish["rho_ex"])
        if res is None:
            return None
        e1, e2 = np.array(res["e1"]), np.array(res["e2"])
        p = p + res["coef_m"][0] * n                                                # pivot moved onto the fitted plane (height offset a along the old normal)
        n = _unit(n - res["b"] * e1 - res["c"] * e2)
    return n, p


def up_g2(pts, n0, d0, dish) -> tuple[np.ndarray, np.ndarray] | None:
    """Dish rim plane: per azimuth sector the points within RIM_WIN of the sector's 97th height percentile, in the radial band RIM_BAND x Rd; trimmed LS plane. -> (u_hat, pivot) or None."""
    n0 = _unit(n0)
    e1, e2 = plane_basis(n0)
    p0, Rd = dish["p0"], dish["Rd"]
    q = pts - p0
    h, u, v = q @ n0, q @ e1, q @ e2
    rho = np.hypot(u, v)
    band = (rho > RIM_BAND[0] * Rd) & (rho < RIM_BAND[1] * Rd) & (h > ELEV[0]) & (h < ELEV[1])
    sect = ((np.arctan2(v, u) + np.pi) / (2 * np.pi) * RIM_SECTORS).astype(int) % RIM_SECTORS
    keep = np.zeros(len(pts), bool)
    ns = 0
    for s in range(RIM_SECTORS):
        m = band & (sect == s)
        if m.sum() < RIM_MIN_PTS:
            continue
        qs = np.percentile(h[m], 97)
        keep |= m & (h >= qs + RIM_WIN[0]) & (h <= qs + RIM_WIN[1])
        ns += 1
    if ns < RIM_MIN_SECT or keep.sum() < 100:
        return None
    coef = _trimmed(u[keep], v[keep], h[keep])
    if coef is None:
        return None
    n = _unit(n0 - coef[1] * e1 - coef[2] * e2)
    return n, p0 + coef[0] * n0


def up_g3(P_used, P_gt, seed, noise_deg=G3_NOISE_DEG) -> np.ndarray:
    """Mean over frames of the pose-implied up R_i R_G,i^T Y (a gravity sensor measures R_G,i^T Y in the camera frame), simulated per-frame sensor noise.  ORACLE: needs the GT rotations."""
    rng = np.random.default_rng(seed)
    ups = np.einsum("nij,nkj,k->ni", P_used[:, :3, :3], P_gt[:, :3, :3], Y)       # R_i R_G,i^T Y
    ups = ups + np.radians(noise_deg) * rng.standard_normal(ups.shape)
    ups /= np.linalg.norm(ups, axis=1, keepdims=True)
    return _unit(ups.mean(0))


def estimate_up(pts, variant, P_used=None, P_gt=None, seed=0) -> dict:
    """-> {u_hat, pivot, valid, reason, source} for a variant on the fused cloud (pts, pose frame).  Failure -> valid False (the caller keeps R0)."""
    from foodscan.volume import fit_support_plane_info
    plane, _ = fit_support_plane_info(pts, up_hint=Y, gate_mode="fit")
    n0, d0 = np.asarray(plane.normal, float), float(plane.d)
    dish = dish_estimate(pts, n0, d0)
    out = {"valid": False, "reason": None, "coarse_tilt_deg": angle_deg(n0, Y), "dish": None if dish is None else {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in dish.items()}}
    if dish is None:
        out["reason"] = "no dish estimate"
        pivot = -d0 * n0
        dish = {"p0": pivot, "Rd": MIN_RD, "rho_ex": RHO_K * MIN_RD + RHO_C}
        if variant in ("g1", "g2"):
            return out
    res, src = None, variant
    if variant in ("g1", "g4"):
        res = up_g1(pts, n0, d0, dish) if out["dish"] is not None else None
        src = "g1"
        if variant == "g4" and (res is None or angle_deg(res[0], Y) > G4_MAX_DEG):
            res, src = None, "g3"
    elif variant == "g2":
        res = up_g2(pts, n0, d0, dish)
    if variant == "g3" or (variant == "g4" and res is None):
        if P_used is None or P_gt is None:
            out["reason"] = "g3 needs GT rotations (simulated IMU)"
            return out
        res = (up_g3(P_used, P_gt, seed), dish["p0"])
    if res is None:
        out["reason"] = f"{variant} estimator failed"
        return out
    out.update(valid=True, u_hat=_unit(res[0]), pivot=np.asarray(res[1], float), source=src)
    return out


def level_poses(P0, est, max_mm=MAX_MOVE_MM, max_deg=MAX_MOVE_DEG) -> tuple[np.ndarray, np.ndarray, dict]:
    """(poses, M, info): R0 leveled by the estimate, or R0 with M = I when the estimate is invalid or the section 3.0 refusal rule trips."""
    P0 = np.asarray(P0, float)
    if not est["valid"]:
        return P0, np.eye(4), {"refused": True, "why": est["reason"], "rot_deg": 0.0}
    M = level_motion(est["u_hat"], est["pivot"])
    P1 = apply_motion(P0, M)
    mt, mr = motion_size(P0, P1)
    info = {"refused": False, "why": None, "max_move_mm": mt, "max_move_deg": mr, "rot_deg": angle_deg(est["u_hat"], Y), "source": est.get("source")}
    if not (np.all(np.isfinite(P1)) and mt <= max_mm and mr <= max_deg):
        return P0, np.eye(4), dict(info, refused=True, why=f"moves {mt:.1f} mm / {mr:.2f} deg (> {max_mm} mm / {max_deg} deg)")
    return P1, M, info


# ------------------------------------------------------------------ cloud (cluster side: needs foodscan + scan data)
def fused_cloud(sd, P) -> np.ndarray:
    """The cloud run_meal fuses for poses P (ARKit c2w): voxel 1.5 mm, view_policy stride / confidence."""
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.run_meal import view_policy
    scan = Scan(Path(sd), poses="arkit")
    for f, T in zip(scan.frames, P):
        f.T_cw = np.asarray(T, float) @ CV
    vp = view_policy(scan)
    _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
    return np.asarray(pcd.points)


def _seed(scene: str) -> int:
    return zlib.crc32(scene.encode()) & 0x7FFFFFFF


def arm_variant(variant: str, cap=(MAX_MOVE_MM, MAX_MOVE_DEG)):
    def arm(scan_dir, work, ctx):
        t0 = time.time()
        sd = Path(scan_dir)
        P0 = H.shipped_refined_poses(sd)
        G = H.scene_poses(sd)["G"]
        pts = fused_cloud(sd, P0)
        est = estimate_up(pts, variant, P0, G, _seed(ctx["scene"]))
        P1, M, info = level_poses(P0, est, *cap)
        info.update(variant=variant, estimator_s=round(time.time() - t0, 1), coarse_tilt_deg=est["coarse_tilt_deg"], dish=est["dish"])
        return H.ArmOut(H.make_variant(sd, work, poses=P1, sync_frames=False, meta={"g_level": variant}), pose_refine=False, info=info)
    return arm


for _v in VARIANTS:
    H.register(f"g_level_{_v}")(arm_variant(_v))
H.register("g_level")(arm_variant(SELECTED))
H.register("g_level_g1_cap8")(arm_variant("g1", CAP8))        # post hoc, not eligible for selection


# ------------------------------------------------------------------ estimator stage (cluster CPU)
def gt_frame(P, G, gt) -> dict:
    """True table normal / dish-centre point expressed in the frame of the poses P (rigid alignment of the camera centres to GT, no scale: the one posefix_resid uses)."""
    R, t = PE.umeyama(P[:, :3, 3], G[:, :3, 3])               # used -> GT
    tp = gt["table_plane_arkit"]
    n_t, p_t = np.array(tp["normal"], float), np.array(tp["point"], float)
    return {"n": R.T @ n_t, "p": R.T @ (p_t - t)}


def plane_vs_truth(pts, tf, gate_mode) -> dict:
    """The support plane the pipeline fits on cloud pts in a frame whose gravity is +Y (default hard gate or other gate), against the true table at the dish centre."""
    from foodscan.volume import fit_support_plane_info
    plane, info = fit_support_plane_info(pts, up_hint=Y, gate_mode=gate_mode)
    n, d = np.asarray(plane.normal, float), float(plane.d)
    s = -(n @ tf["p"] + d) / (n @ tf["n"])
    return {"gate": gate_mode, "fallback": bool(info.get("gravity_fallback")), "fit_tilt_vs_gravity_deg": info.get("tilt_deg"), "normal_vs_true_deg": angle_deg(n, tf["n"]),
            "height_mm": float(s * 1e3), "level_w": info.get("level_w")}


def implied_up_stats(P, G) -> dict:
    """GT-based diagnostic: per-frame implied up R_i R_G,i^T Y; angle of the mean to +Y, RMS per-frame angle, mean-vector share (1 = fully coherent)."""
    ups = np.einsum("nij,nkj,k->ni", P[:, :3, :3], G[:, :3, :3], Y)
    ang = np.degrees(np.arccos(np.clip(ups @ Y, -1, 1)))
    m = ups.mean(0)
    return {"mean_up_deg": angle_deg(m, Y), "rms_frame_deg": float(np.sqrt(np.mean(ang ** 2))), "median_frame_deg": float(np.median(ang)), "max_frame_deg": float(ang.max())}


def scene_eval(sd: Path) -> dict:
    sd = Path(sd)
    sc = PE.load_scene(sd)
    E, G = sc["E"], sc["G"]
    P0 = H.shipped_refined_poses(sd)
    gt = json.loads((sd / "gt.json").read_text())
    out: dict = {"scene": sd.name, "diag": {"E": implied_up_stats(E, G), "R0": implied_up_stats(P0, G), "G": implied_up_stats(G, G)}}
    pts0 = fused_cloud(sd, P0)
    tf0 = gt_frame(P0, G, gt)
    out["R0"] = {"up_err_deg": angle_deg(Y, tf0["n"]), "plane": {g: plane_vs_truth(pts0, tf0, g) for g in ("hard", "fit", "shrink")}}
    for v in VARIANTS:
        est = estimate_up(pts0, v, P0, G, _seed(sd.name))
        P1, M, info = level_poses(P0, est)
        tf1 = gt_frame(P1, G, gt)
        pts1 = apply_motion_pts(pts0, M)
        r = {"info": info, "valid": bool(est["valid"]), "up_err_deg": angle_deg(Y, tf1["n"]), "plane": {g: plane_vs_truth(pts1, tf1, g) for g in ("hard", "fit")}}
        if est["valid"]:
            r["estimator_err_deg"] = angle_deg(est["u_hat"], tf0["n"])           # u_hat is in the R0 frame
            r["est_vs_y_deg"] = angle_deg(est["u_hat"], Y)
        out[v] = r
    est = estimate_up(pts0, "g1", P0, G, _seed(sd.name))                       # post hoc g1_cap8: same estimate, wider refusal rule
    P1, M, info = level_poses(P0, est, *CAP8)
    tf1 = gt_frame(P1, G, gt)
    pts1 = apply_motion_pts(pts0, M)
    out["g1_cap8"] = {"info": info, "valid": bool(est["valid"]), "up_err_deg": angle_deg(Y, tf1["n"]), "plane": {g: plane_vs_truth(pts1, tf1, g) for g in ("hard", "fit")},
                      "estimator_err_deg": angle_deg(est["u_hat"], tf0["n"]) if est["valid"] else None, "est_vs_y_deg": angle_deg(est["u_hat"], Y) if est["valid"] else None}
    return out


def cmd_eval(a) -> None:
    a.out.mkdir(parents=True, exist_ok=True)
    for sset, sd in H.read_list(a.list, a.shard, a.nshards):
        f = a.out / f"{sd.name}.json"
        if f.exists():
            continue
        t = time.time()
        try:
            r = scene_eval(sd)
            r["seconds"] = time.time() - t
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(r, default=float))
            os.replace(tmp, f)
            print(sd.name, f"ok {time.time() - t:.0f}s", flush=True)
        except Exception as e:                                                      # noqa: BLE001
            print(sd.name, "ERROR", repr(e), traceback.format_exc()[-800:], flush=True)


# ------------------------------------------------------------------ real scans (cluster CPU): table normal vs the ARKit +Y axis, no GT
def real_scan(sd: Path) -> dict:
    """Angle between the table-plane normal and +Y (the frame's gravity) per frame (largest RANSAC plane of each frame's cloud, 3-D world points from the exported poses) and for the fused cloud
    (g1 ring estimate and the coarse plane).  Real scans have no GT: the table is assumed horizontal, so the angle is the frame's up error plus the table's own tilt / fit error."""
    from eval import posefix_consist as C
    sd = Path(sd)
    rows = C.load_rows(sd)
    P = np.array([r["transform"] for r in rows], float)
    per = []
    for r, T in zip(rows, P):
        dep, conf, K = C.read_frame(sd, r)
        pw = C.to_world(C.cam_points(dep, conf, K), T)
        if len(pw) < 1000:
            continue
        pc = C.frame_cloud(pw, T[:3, 3])
        if len(np.asarray(pc.points)) < 500:
            continue
        n, d, inl = C.fit_plane(pc)
        if len(inl) < 300:
            continue
        n = n if n @ Y >= 0 else -n
        per.append(angle_deg(n, Y))
    pts = fused_cloud(sd, P)
    est = estimate_up(pts, "g1")
    return {"scan": sd.name, "n_frames": len(rows), "per_frame_deg": per, "per_frame_median": float(np.median(per)) if per else None,
            "per_frame_p90": float(np.percentile(per, 90)) if per else None, "fused_coarse_deg": est["coarse_tilt_deg"], "fused_g1_deg": angle_deg(est["u_hat"], Y) if est["valid"] else None}


def cmd_real(a) -> None:
    a.out.mkdir(parents=True, exist_ok=True)
    out = [real_scan(Path(d)) for d in a.scans]
    (a.out / "real_up.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


# ------------------------------------------------------------------ aggregation (local)
def _ci(x, B):
    return PE.boot_median(np.array([v for v in x if v is not None and np.isfinite(v)], float), B)


def _f(t, d=2):
    return "n/a" if t is None or t[-1] == 0 else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def aggregate(rs: list[dict], B: int = 5000) -> dict:
    n = len(rs)
    agg: dict = {"n_scenes": n}
    agg["diag"] = {k: {m: _ci([r["diag"][k][m] for r in rs], B) for m in ("mean_up_deg", "rms_frame_deg", "median_frame_deg", "max_frame_deg")} for k in ("E", "R0", "G")}
    agg["diag"]["mean_over_rms"] = {k: _ci([r["diag"][k]["mean_up_deg"] / max(r["diag"][k]["rms_frame_deg"], 1e-9) for r in rs], B) for k in ("E", "R0")}

    def plane_rows(get, label):
        rows = {}
        for g in ("hard", "fit", "shrink"):
            ps = [get(r, g) for r in rs]
            ps = [p for p in ps if p is not None]
            if not ps:
                continue
            rows[g] = {"n": len(ps), "fallback_n": int(sum(p["fallback"] for p in ps)), "normal_vs_true": _ci([p["normal_vs_true_deg"] for p in ps], B),
                       "height_abs": _ci([abs(p["height_mm"]) for p in ps], B), "height_signed": _ci([p["height_mm"] for p in ps], B),
                       "fit_tilt_vs_gravity": _ci([p["fit_tilt_vs_gravity_deg"] for p in ps], B)}
        return rows

    agg["R0"] = {"up_err": _ci([r["R0"]["up_err_deg"] for r in rs], B), "plane": plane_rows(lambda r, g: r["R0"]["plane"].get(g), "R0")}
    sel = {}
    for v in VARIANTS + (("g1_cap8",) if all("g1_cap8" in r for r in rs) else ()):
        refused = sum(1 for r in rs if r[v]["info"]["refused"])
        agg[v] = {"refused": refused, "up_err": _ci([r[v]["up_err_deg"] for r in rs], B), "estimator_err": _ci([r[v].get("estimator_err_deg") for r in rs], B),
                  "est_vs_y": _ci([r[v].get("est_vs_y_deg") for r in rs], B), "rot_applied": _ci([r[v]["info"].get("rot_deg") for r in rs], B),
                  "plane": plane_rows(lambda r, g, v=v: r[v]["plane"].get(g), v),
                  "paired_up_vs_R0": PE.paired_median_diff({r["scene"]: np.array([r[v]["up_err_deg"]]) for r in rs}, {r["scene"]: np.array([r["R0"]["up_err_deg"]]) for r in rs}, B)}
        agg[v]["paired_h_vs_R0"] = PE.paired_median_diff({r["scene"]: np.array([abs(r[v]["plane"]["hard"]["height_mm"])]) for r in rs},
                                                         {r["scene"]: np.array([abs(r["R0"]["plane"]["hard"]["height_mm"])]) for r in rs}, B)
        sel[v] = (agg[v]["up_err"][0], agg[v]["plane"]["hard"]["height_abs"][0])
    sel = {v: sel[v] for v in VARIANTS}
    elig = [v for v in VARIANTS if v != "g3"]
    r_up = {v: sorted(sel[x][0] for x in elig).index(sel[v][0]) for v in elig}
    r_h = {v: sorted(sel[x][1] for x in elig).index(sel[v][1]) for v in elig}
    rank = {v: r_up[v] + r_h[v] for v in elig}
    best = min(elig, key=lambda v: (rank[v], VARIANTS.index(v)))
    agg["selection"] = {"eligible": elig, "rank_sum": rank, "selected": best}
    return agg


def render(agg: dict) -> str:
    n = agg["n_scenes"]
    L = [f"# g_level estimator stage (docs/POSE_DEPTH_REFINE.md section 6)\n", f"{n} DEV scenes, medians with 95 % scene-bootstrap CI. Frame up error = angle between +Y and the true table normal in the (leveled) frame; "
         "plane = the support plane the pipeline fits (gate named in the row), height = above the true table at the dish centre (signed: positive = plane above truth).\n",
         "## GT diagnostic: does averaging the pose-implied gravity over frames give an unbiased up? (implied up = R_i R_G,i^T Y)\n", "| poses | angle of the mean to +Y (deg) | RMS per-frame angle (deg) | median per-frame (deg) | max per-frame (deg) |", "|---|---|---|---|---|"]
    names = {"E": "exported", "R0": "shipped refined (R0)", "G": "GT"}
    for k in ("E", "R0", "G"):
        d = agg["diag"][k]
        L.append(f"| {names[k]} | {_f(d['mean_up_deg'])} | {_f(d['rms_frame_deg'])} | {_f(d['median_frame_deg'])} | {_f(d['max_frame_deg'])} |")
    L.append(f"\nShare of the per-frame RMS that is a coherent (mean) offset, median: exported {_f(agg['diag']['mean_over_rms']['E'])}, R0 {_f(agg['diag']['mean_over_rms']['R0'])} (1 = the per-frame errors are all the same rotation, so averaging does not remove them).\n")
    L += ["## R0: what the pipeline's plane does with the gate (should the fallback fire?)\n", f"Frame up error of R0: {_f(agg['R0']['up_err'])} deg.\n", "| gate | n | fallback fires | fit vs +Y (deg) | normal vs true (deg) | height abs (mm) | height signed (mm) |", "|---|---|---|---|---|---|---|"]
    for g, p in agg["R0"]["plane"].items():
        L.append(f"| {g} | {p['n']} | {p['fallback_n']} | {_f(p['fit_tilt_vs_gravity'])} | {_f(p['normal_vs_true'])} | {_f(p['height_abs'])} | {_f(p['height_signed'])} |")
    L += ["\n## Variants (R0 leveled by one global rotation)\n", "| variant | refused | rotation applied (deg) | estimator error vs true up, R0 frame (deg) | frame up error after (deg) | paired up vs R0 | plane (hard gate): fallback fires | normal vs true (deg) | height abs (mm) | height signed (mm) | paired height abs vs R0 (mm) | height abs, gate off (mm) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L.append(f"| R0 (none) | 0 | 0 | | {_f(agg['R0']['up_err'])} | | {agg['R0']['plane']['hard']['fallback_n']} / {n} | {_f(agg['R0']['plane']['hard']['normal_vs_true'])} | {_f(agg['R0']['plane']['hard']['height_abs'])} | {_f(agg['R0']['plane']['hard']['height_signed'])} | | {_f(agg['R0']['plane']['fit']['height_abs'])} |")
    for v in [v for v in VARIANTS + ("g1_cap8",) if v in agg]:
        a = agg[v]
        ph, pf = a["plane"]["hard"], a["plane"]["fit"]
        L.append(f"| {v}{' (oracle IMU)' if v == 'g3' else ' (post hoc: rotation cap 8 deg, no centre cap)' if v == 'g1_cap8' else ''} | {a['refused']} | {_f(a['rot_applied'])} | {_f(a['estimator_err'])} | {_f(a['up_err'])} | {_f(a['paired_up_vs_R0'])} | {ph['fallback_n']} / {n} | {_f(ph['normal_vs_true'])} | "
                 f"{_f(ph['height_abs'])} | {_f(ph['height_signed'])} | {_f(a['paired_h_vs_R0'])} | {_f(pf['height_abs'])} |")
    s = agg["selection"]
    L.append(f"\nSelection (lowest rank sum of median up error and median absolute dish-centre height error among {', '.join(s['eligible'])}; g3 is an oracle reference, not eligible): rank sums {s['rank_sum']} -> **{s['selected']}**.\n")
    return "\n".join(L)


def cmd_agg(a) -> None:
    rs = [json.loads(p.read_text()) for p in sorted(a.eval.glob("*.json"))]
    agg = aggregate(rs, a.boot)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "estimator.json").write_text(json.dumps(agg, default=float, indent=1))
    (a.out / "estimator.md").write_text(render(agg))
    print((a.out / "estimator.md").read_text())


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("eval")
    p.add_argument("--list", type=Path, required=True); p.add_argument("--out", type=Path, required=True)
    p.add_argument("--shard", type=int, default=0); p.add_argument("--nshards", type=int, default=1)
    p = sp.add_parser("real")
    p.add_argument("--scans", type=Path, nargs="+", required=True); p.add_argument("--out", type=Path, required=True)
    p = sp.add_parser("agg")
    p.add_argument("--eval", type=Path, required=True); p.add_argument("--out", type=Path, required=True); p.add_argument("--boot", type=int, default=5000)
    a = ap.parse_args(argv)
    {"eval": cmd_eval, "agg": cmd_agg, "real": cmd_real}[a.cmd](a)


if __name__ == "__main__":
    main()
