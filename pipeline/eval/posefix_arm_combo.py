"""Combinations f1-f4 of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.3): pose arm first, then bias, then denoise, each on the output of the previous one, with the hyper-parameters
chosen for the component arms (no new tuning).
  f1 = a_icp + e_dn          f2 = b_pg + e_dn          f3 = (best pose arm among a, b, c by the selection rule on its own; posefix_arm_chosen.json "f3": {"pose_arm": ...}) + e_bias + e_dn
  f4 = a_icp + e_bias + e_dn
The pose-arm step is read from the arm cache (POSEFIX_ARMCACHE, filled by the stand-alone run of the component, same key) when present; the recorded component seconds are kept in info['components'] so the
runtime of a combination = sum of the component seconds + its own.
"""
from __future__ import annotations

import time

import numpy as np

from eval import posefix_arm_icp as C
from eval import posefix_arm_dn as DN
from eval import posefix_arm_bias as BI
from eval import posefix_arm_pg as PG
from eval import posefix_arm_col as CL


def pose_stage(name, scan_dir, ctx):
    """(poses, info) of the stand-alone pose arm `name` (a_icp | b_pg | c_col) from R0, cached like the arm itself."""
    cfg = C.chosen(name)
    if name == "a_icp":
        return C.cached_poses(name, cfg, ctx, scan_dir, lambda: C.compute_icp(scan_dir, "R0", int(cfg["passes"]), float(cfg["frac"]))[1:3])
    if name == "b_pg":
        return C.cached_poses(name, cfg, ctx, scan_dir, lambda: PG.compute_pg(scan_dir, float(cfg["angle"]))[1:])
    if name == "c_col":
        frac = float(C.chosen("a_icp")["frac"])
        return C.cached_poses(name, dict(cfg, frac=frac), ctx, scan_dir, lambda: CL.compute_col(scan_dir, float(cfg["lam"]), 3, frac)[1:])
    raise ValueError(name)


def combo(name, pose_arm, use_bias):
    def arm(scan_dir, work, ctx):
        h = C.H()
        t0 = time.time()
        P, pinfo = pose_stage(pose_arm, scan_dir, ctx)
        scn = C.load_scn(scan_dir)
        D = None
        binfo = None
        if use_bias:
            cfg = C.chosen("e_bias")
            gw, gh = cfg["grid"]
            frac = float(C.chosen("a_icp")["frac"])
            key = dict(cfg, frac=frac, after=pose_arm, pose_cfg=C.chosen(pose_arm))
            cp = C.cache_path(f"e_bias_after_{pose_arm}", key, ctx)
            import json
            if cp is not None and cp.exists():
                z = np.load(cp, allow_pickle=False)
                P2, D, binfo = np.asarray(z["poses"], float), np.asarray(z["depth"], np.float32), json.loads(str(z["info"]))
            else:
                t1 = time.time()
                P2, D, binfo, _ = BI.compute_bias(scan_dir, gw, gh, float(cfg["smooth"]), frac, P0=P)
                binfo["seconds"] = round(time.time() - t1, 1)
                if cp is not None:
                    cp.parent.mkdir(parents=True, exist_ok=True)
                    np.savez(cp, poses=P2, depth=D, info=json.dumps(binfo, default=float))
            if not binfo.get("refused"):
                P = P2
            else:
                D = None
        cfg_dn = C.chosen("e_dn")
        t2 = time.time()
        d2 = DN.denoise(scn, P, cfg_dn, D)
        dd = C.write_depth_dir(scn, d2, work.parent / "dd_combo")
        info = {"combo": name, "components": {"pose": pinfo, "bias": binfo, "dn_seconds": round(time.time() - t2, 1)}, "pose_arm": pose_arm, "bias": use_bias,
                "seconds_own": round(time.time() - t0, 1)}
        return h.ArmOut(h.make_variant(scan_dir, work, poses=P, depth_dir=dd), pose_refine=False, info=info)
    arm.__doc__ = f"{name}: {pose_arm}{' + e_bias' if use_bias else ''} + e_dn"
    return arm


C.register("f1")(combo("f1", "a_icp", False))
C.register("f2")(combo("f2", "b_pg", False))
C.register("f4")(combo("f4", "a_icp", True))


@C.register("f3")
def arm_f3(scan_dir, work, ctx):
    """f3: best stand-alone pose arm (posefix_arm_chosen.json f3.pose_arm, default a_icp) + e_bias + e_dn."""
    return combo("f3", C.chosen("f3").get("pose_arm", "a_icp"), True)(scan_dir, work, ctx)


@C.register("b_aligned")
def arm_b_aligned(scan_dir, work, ctx):
    """POST HOC diagnostic (not one of the pre-registered arms; section 8): the shipped-refinement poses R0 rigidly aligned (Umeyama on the camera centres, rotations transformed by the same rigid motion) to
    the GT frame, in-run refinement off.  Relative poses are unchanged (rigid residual of R0), only the global frame error (translation / tilt / yaw) is removed: it isolates the frame error from the
    per-frame residual.  Uses the GT of the scan (simulation only)."""
    from eval import posefix_poseerr as PE
    h = C.H()
    P0 = C.start_poses(scan_dir, "R0")
    G = np.asarray(h.scene_poses(scan_dir)["G"], float)
    R, t = PE.umeyama(P0[:, :3, 3], G[:, :3, 3])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, t
    P = np.array([M @ T for T in P0])
    return C.pose_out(scan_dir, work, P, {"posthoc": "R0 rigidly aligned to GT", "frame_rot_deg": float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))), "frame_t_mm": float(np.linalg.norm(t) * 1e3)})
