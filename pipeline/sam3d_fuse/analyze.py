"""Per-item analysis: registration of every SAM 3D view mesh, fused volumes (all variants / selection rules), oracle fusion with the GT mesh,
and the bias decomposition (scale, pose, visible shape, hidden shape). One call per item; returns a JSON-able row.

Tunable knobs of the fusion, all scanned here and chosen offline on the dev split only (results/sam3d_fuse/README.md):
  tol_mm   a U voxel is occupied iff its signed distance to the registered mesh is <= tol_mm (dilates / erodes the prior)
  deep_mm  U voxels deeper than this below the hull boundary keep the carve verdict (None: the prior decides all of U)
"""
from __future__ import annotations

import time

import numpy as np

from . import fuse as F
from .place import place_view
from .register import register
from .sdf import MeshSDF

TOLS = (-1.0, 0.0, 1.0, 2.0, 3.0, 4.0)
DEEPS = (None, 12.0, 20.0)


def _key(tol, deep):
    return f"t{tol:g}_d{'inf' if deep is None else format(deep, 'g')}"


def _rot_deg(Ra, Rb):
    c = (np.trace(Ra @ Rb.T) - 1) / 2
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def _decomp(ctx, sdf_fn, gt_sdf, vgt_m3):
    """Volume difference (mesh - GT) / V_GT, split over the carve zones, on the carve grid: outside the hull, exposed hull, unobservable hull."""
    idx = np.argwhere(np.ones(ctx.S.shape, bool))
    X = ctx.centres(idx)
    m = (sdf_fn(X) <= 0).reshape(ctx.S.shape)
    g = (gt_sdf(X) <= 0).reshape(ctx.S.shape)
    dv = ctx.vox ** 3 / vgt_m3
    zones = {"outside_hull": ~ctx.S, "exposed": ctx.S & ~ctx.U, "unobs": ctx.U}
    out = {z: float((m & mk).sum() - (g & mk).sum()) * dv for z, mk in zones.items()}
    out["gt_in_grid"] = float(g.sum()) * dv
    out["mesh_in_grid"] = float(m.sum()) * dv
    out["gt_unobs"] = float((g & ctx.U).sum()) * dv
    out["mesh_unobs"] = float((m & ctx.U).sum()) * dv
    return out


def analyze(cap: dict, sigma: float | None, frames: list, gt: dict | None = None, n_obs: int = 4000, log=print) -> dict:
    t0 = time.time()
    ctx = F.make_ctx(cap, sigma)
    free = F.SurvivorDist(ctx)
    plane = ctx.plane
    n, d = plane.normal, plane.d
    P = cap["item_pts"]
    P = P[(P @ n + d) > 0.003]
    rng = np.random.default_rng(0)
    obs = P[rng.choice(len(P), min(n_obs, len(P)), replace=False)] if len(P) else P
    row = dict(vox_mm=ctx.vox * 1e3, n_surv=int(ctx.S.sum()), unobs_frac=float(ctx.U.sum() / max(ctx.S.sum(), 1)),
               carve_raw_ml=float(ctx.S.sum() * ctx.vox_ml), shell_only_ml=F.shell_volume_ml(ctx, ctx.S))
    row["harmonic_ml"] = F.shell_volume_ml(ctx, F.fused_set(ctx, F.harmonic_completion(ctx)))
    gsdf = None
    if gt is not None:
        gsdf = MeshSDF(gt["mesh"], exact=True, vol_ref=gt.get("vol_ref") or gt.get("vol_m3"))
        gt["vol_m3"] = gt.get("vol_ref") or gt.get("vol_m3") or gsdf.vol_m3        # the exact mesh volume when known
        row["gt_fill_ml"] = gsdf.vol_m3 * 1e6
        row["oracle"] = {_key(t, dp): F.shell_volume_ml(ctx, F.fused_set(ctx, gsdf(ctx.posU) <= t / 1e3, dp)) for t in TOLS for dp in DEEPS}
        vg = (gt["vol_m3"] if gt.get("vol_m3") else gsdf.vol_m3)
        row["gt_ml"] = vg * 1e6
        X = gt["surf"]                                   # shape descriptors for the type split (flat / irregular / pile / rounded)
        u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
        u2 /= np.linalg.norm(u2)
        v2 = np.cross(n, u2)
        xy = np.stack([X @ u2, X @ v2], 1)
        ax = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
        a_, b_, h_ = np.ptp(xy @ ax[0]), np.ptp(xy @ ax[1]), np.ptp(X @ n)
        row["gt_boxfill"] = float(vg / max(a_ * b_ * h_, 1e-12))
        row["gt_h_over_L"] = float(h_ / max(a_, b_))
    row["t_ctx"] = round(time.time() - t0, 1)
    views, inU = [], {}
    for f in frames:
        t1 = time.time()
        pl = place_view(f, P, n, d)
        if pl is None:
            continue
        t_a = time.time()
        sd = MeshSDF(pl.mesh_w)
        t_sdf = time.time() - t_a
        regs = {}
        for name, s_start in (("raw", 1.0), ("ext", pl.s_ext)):
            regs[name] = register(sd, pl.Q, obs, n, d, free, log_s_start=float(np.log(s_start)), s0=1.0)
        best = min(regs, key=lambda k: regs[k].cost)
        reg = regs[best]
        vis = register(sd, pl.Q, obs, n, d, None, log_s_start=float(np.log(pl.s_ext if best == "ext" else 1.0)))
        v = dict(fid=pl.fid, elev=pl.elev_deg, sam_sec=pl.sec, t_sdf=round(t_sdf, 2), t_reg=round(time.time() - t_a - t_sdf, 2), s_pose=pl.s_pose, s_ext=pl.s_ext, init=best, s_full=reg.s, s_vis=vis.s, cost=reg.cost,
                 resid_full_mm=reg.resid_obs_med * 1e3, resid_vis_mm=vis.resid_obs_med * 1e3, free_viol=reg.free_viol,
                 raw_ml=sd.vol_m3 * 1e6, ext_nofit_ml=sd.vol_m3 * pl.s_ext ** 3 * 1e6,
                 sam_full_ml=sd.vol_registered(reg, n, d) * 1e6, sam_vis_ml=sd.vol_registered(vis, n, d) * 1e6)
        sdU = reg.sdf(sd, ctx.posU)
        v["fused"] = {}
        for t in TOLS:
            inU.setdefault(_key(t, None).split("_")[0], []).append(sdU <= t / 1e3)
            for dp in DEEPS:
                v["fused"][_key(t, dp)] = F.shell_volume_ml(ctx, F.fused_set(ctx, sdU <= t / 1e3, dp))
        if gsdf is not None:
            v["diag"] = _diagnose(ctx, sd, reg, vis, pl, obs, n, d, free, gsdf, gt)
        v["sec"] = round(time.time() - t1, 1)
        views.append(v)
        log(f"  view {pl.fid} elev {pl.elev_deg:.0f} s_full {reg.s:.3f} resid {reg.resid_obs_med*1e3:.2f}mm fused {v['fused'][_key(0.0, None)]:.1f} ({v['sec']}s)")
    row["views"] = views
    row["vote"] = {}
    if views:
        for t in TOLS:
            votes = np.mean(inU[f"t{t:g}"], 0) >= 0.5
            for dp in DEEPS:
                row["vote"][_key(t, dp)] = F.shell_volume_ml(ctx, F.fused_set(ctx, votes, dp))
    row["seconds"] = round(time.time() - t0, 1)
    return row


def _diagnose(ctx, sd, reg, vis, pl, obs, n, d, free, gsdf, gt) -> dict:
    """Bias decomposition of one view against the GT mesh (all lengths mm, volumes as fractions of V_GT)."""
    vg = gt["vol_m3"] if gt.get("vol_m3") else gsdf.vol_m3
    # oracle similarity registration of the SAM mesh to the GT surface (symmetric: GT samples -> mesh, mesh samples -> GT)
    gs = gt["surf"]
    gs = gs[np.random.default_rng(1).choice(len(gs), min(4000, len(gs)), replace=False)]
    orc = register(sd, pl.Q, gs, n, d, lambda q: np.abs(gsdf(q)), log_s_start=float(np.log(reg.s)), free_tol=0.0, w_free=1.0, w_plane=5.0)
    out = {"s_orac": orc.s, "vol_orac": sd.vol_registered(orc, n, d) / vg - 1, "vol_vis": sd.vol_registered(vis, n, d) / vg - 1,
           "vol_full": sd.vol_registered(reg, n, d) / vg - 1, "vol_raw": sd.vol_m3 / vg - 1,
           "vol_ext_nofit": sd.vol_m3 * pl.s_ext ** 3 / vg - 1, "chamfer_orac_mm": float(np.mean(np.abs(sd_world(orc, sd, gs))) * 1e3)}
    out["pose_vis_vs_orac"] = {"rot_deg": _rot_deg(vis.R, orc.R), "shift_mm": float(np.linalg.norm(vis.apply(pl.Q).mean(0) - orc.apply(pl.Q).mean(0)) * 1e3),
                               "scale_ratio": vis.s / orc.s}
    out["pose_full_vs_orac"] = {"rot_deg": _rot_deg(reg.R, orc.R), "shift_mm": float(np.linalg.norm(reg.apply(pl.Q).mean(0) - orc.apply(pl.Q).mean(0)) * 1e3),
                                "scale_ratio": reg.s / orc.s}
    for name, rg in (("vis", vis), ("full", reg), ("orac", orc)):
        out[f"zones_{name}"] = _decomp(ctx, lambda X, rg=rg: rg.sdf(sd, X), gsdf, vg)
    sv = vis.sdf(sd, obs) * 1e3
    out["vis_shape_mm"] = {"mean": float(sv.mean()), "median": float(np.median(sv)), "mad": float(np.median(np.abs(sv - np.median(sv))))}
    if gt.get("hidden") is not None and gt["hidden"].any():
        H = gt["surf"][gt["hidden"]]
        H = H[np.random.default_rng(2).choice(len(H), min(3000, len(H)), replace=False)]
        for name, rg in (("vis", vis), ("orac", orc)):
            h = rg.sdf(sd, H) * 1e3
            out[f"hidden_mm_{name}"] = {"mean": float(h.mean()), "median": float(np.median(h)), "abs_med": float(np.median(np.abs(h)))}
    return out


def sd_world(reg, sd, X):
    return reg.sdf(sd, X)
