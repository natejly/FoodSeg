"""Arm e_bias of the pose + depth refinement study (docs/POSE_DEPTH_REFINE.md section 3.2): joint pose + smooth sensor-fixed depth-bias-field estimation.

Model z' = z - b(u, v), b a smooth field fixed in the sensor frame, parametrised on a coarse grid (bilinear), regularised by a second-difference smoothness penalty, zero-mean gauge.
Three rounds of
  (1) poses fixed: estimate b from the multi-view point-to-plane residuals of every frame against the leave-one-out TSDF of the others (the same model as a_icp), robust Huber 1.5 mm (IRLS);
      a frame point p moves along its own ray by -b, so r_k(b) = r_k0 - (n_k . d_k) (b(u_k, v_k) - b_prev(u_k, v_k))  (n the model normal, d the world direction of the ray with unit z-component) is
      linear in the grid values; the model is built from depth already corrected by the previous b and, since b is fixed in the sensor frame and the other frames see a surface point in other
      pixels, it carries the field only as an average over pixels (the p-side derivative is the one kept);
  (2) apply b, refine the poses with the a_icp procedure (2 passes, a_icp's Tukey fraction).
Smoothness weight: penalty lam * kappa / delta^2 * |D2 theta|^2 against the data term sum_k w_k r_k^2 / delta^2 (kappa = correspondences per grid value, delta = 1.5 mm; D2 = second differences along u and v, theta in mm),
so lam is relative to the data weight per grid value.  Output: poses (re-gauged to R0's mean pose, refusal rule of the study) and corrected depth written like e_dn.  A refused scene keeps R0 and the original depth.
Grid (DEV, by bias-removed depth error vs gt/depth_clean): grid {16 x 12, 32 x 24} x smoothness lam {1, 10}.
"""
from __future__ import annotations

import time

import numpy as np

from eval import posefix_arm_icp as C

DELTA = 1.5            # mm, Huber
ROUNDS = 3
POSE_PASSES = 2
STRIDE = 2             # pixel stride of the residual samples
GATE = 0.008           # m, correspondence distance


def grid_basis(u, v, w, h, gw, gh):
    """Sparse (n, gw*gh) bilinear weights of pixels (u, v) on a gw x gh node grid spanning the image."""
    import scipy.sparse as sp
    gx = np.clip(u / max(w - 1, 1) * (gw - 1), 0, gw - 1 - 1e-9)
    gy = np.clip(v / max(h - 1, 1) * (gh - 1), 0, gh - 1 - 1e-9)
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    fx, fy = gx - x0, gy - y0
    rows = np.repeat(np.arange(len(u)), 4)
    cols = np.stack([y0 * gw + x0, y0 * gw + x0 + 1, (y0 + 1) * gw + x0, (y0 + 1) * gw + x0 + 1], 1).ravel()
    vals = np.stack([(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy], 1).ravel()
    return sp.csr_matrix((vals, (rows, cols)), shape=(len(u), gw * gh))


def second_diff(gw, gh):
    """Sparse second-difference operator (along u and v) on the gw x gh node grid."""
    import scipy.sparse as sp
    rows, cols, vals, r = [], [], [], 0
    for y in range(gh):
        for x in range(gw):
            i = y * gw + x
            if 0 < x < gw - 1:
                rows += [r] * 3; cols += [i - 1, i, i + 1]; vals += [1, -2, 1]; r += 1
            if 0 < y < gh - 1:
                rows += [r] * 3; cols += [i - gw, i, i + gw]; vals += [1, -2, 1]; r += 1
    return sp.csr_matrix((vals, (rows, cols)), shape=(r, gw * gh), dtype=float)


def field_at(theta, gw, gh, w, h):
    """The field (h, w) in mm for node values theta."""
    v, u = np.mgrid[0:h, 0:w]
    return (grid_basis(u.ravel().astype(float), v.ravel().astype(float), w, h, gw, gh) @ theta).reshape(h, w)


def collect(scn: C.Scn, P, depth, i, model, stride=STRIDE):
    """Residual samples of frame i against its model: pixel coords u, v, a = n . d_w (ray direction of unit z), r in mm."""
    mpts, mnrm, _, tree = model
    ok = C.valid_mask(depth[i], scn.conf[i])
    sub = np.zeros_like(ok)
    sub[::stride, ::stride] = True
    p, v, u = C.cam_points(scn, i, depth[i], mask=ok & sub)
    pw = C.to_world(p, P[i])
    d, j = tree.query(pw, k=1, distance_upper_bound=GATE)
    k = np.isfinite(d)
    n = mnrm[j[k]]
    r = np.einsum("ij,ij->i", n, pw[k] - mpts[j[k]]) * 1e3
    R = P[i][:3, :3] @ np.diag([1.0, -1.0, -1.0])
    dw = (p[k] / p[k][:, 2:3]) @ R.T
    return u[k].astype(float), v[k].astype(float), np.einsum("ij,ij->i", n, dw), r


def solve_field(U, V, A, R, theta_prev, w, h, gw, gh, lam, irls=6):
    """Huber-IRLS estimate of the node values (mm) from pooled samples (zero-mean gauge, second-difference smoothness)."""
    B = grid_basis(U, V, w, h, gw, gh)
    import scipy.sparse as sp
    M = sp.diags(A) @ B
    y = R + M @ theta_prev
    N, nth = M.shape
    kappa = N / nth
    D2 = second_diff(gw, gh)
    Lam = lam * kappa * (D2.T @ D2).toarray()
    gam = 1e3 * N / nth ** 2
    wt = np.ones(N)
    theta = theta_prev.copy()
    for _ in range(irls):
        MtW = M.T.multiply(wt).tocsr()
        Amat = (MtW @ M).toarray() + Lam + gam * np.ones((nth, nth))
        theta = np.linalg.solve(Amat + 1e-9 * np.eye(nth), MtW @ y)
        e = y - M @ theta
        wt = np.where(np.abs(e) <= DELTA, 1.0, DELTA / np.maximum(np.abs(e), 1e-9))
    e = y - M @ theta
    return theta - theta.mean(), {"n_samples": int(N), "rms_before": float(np.sqrt(np.mean(R ** 2))), "rms_after": float(np.sqrt(np.mean(np.minimum(np.abs(e), 10 * DELTA) ** 2)))}


def apply_field(scn: C.Scn, depth, theta, gw, gh):
    w, h = scn.hw[1], scn.hw[0]
    b = field_at(theta, gw, gh, w, h) / 1e3
    out = np.array(depth, np.float32)
    ok = np.isfinite(out) & (out > 0)
    out[ok] = (out[ok] - np.broadcast_to(b, out.shape)[ok]).astype(np.float32)
    return out


def estimate_field(scn: C.Scn, P, depth, theta_prev, gw, gh, lam):
    h, w = scn.hw
    Us, Vs, As, Rs = [], [], [], []
    for i in range(len(scn)):
        model = C.loo_model(scn, P, i, depth)
        u, v, a, r = collect(scn, P, depth, i, model)
        Us.append(u); Vs.append(v); As.append(a); Rs.append(r)
    U, V, A, R = map(np.concatenate, (Us, Vs, As, Rs))
    keep = np.abs(A) > 0.2                                     # grazing rays carry no information on b
    return solve_field(U[keep], V[keep], A[keep], R[keep], theta_prev, w, h, gw, gh, lam)


def compute_bias(scan_dir, gw: int, gh: int, lam: float, frac: float, start: str = "R0", rounds: int = ROUNDS, P0=None, depth0=None, log=None):
    """Joint estimation.  Returns (P final (refusal rule applied), depth corrected (n, h, w), info, theta)."""
    scn = C.load_scn(scan_dir)
    P_in = C.start_poses(scan_dir, start) if P0 is None else np.asarray(P0, float)
    D0 = scn.depth if depth0 is None else np.asarray(depth0, np.float32)
    P = P_in.copy()
    theta = np.zeros(gw * gh)
    D = D0
    hist = []
    for r in range(rounds):
        theta, st = estimate_field(scn, P, D, theta, gw, gh, lam)
        D = apply_field(scn, D0, theta, gw, gh)
        P, _, pinfo = C.icp_passes(scn, P, POSE_PASSES, frac, depth=D)
        hist.append(dict(st, round=r + 1, theta_rms_mm=float(np.sqrt(np.mean(theta ** 2))), **{k: pinfo[k] for k in ("updates_kept",)}))
        if log:
            log(f"round {r + 1} {hist[-1]}")
    Pf, fin = C.finalize(P, P_in)
    if fin["refused"]:
        D = D0
    return Pf, D, {**fin, "rounds": hist, "grid": [gw, gh], "lam": lam, "frac": frac}, theta


@C.register("e_bias")
def arm_e_bias(scan_dir, work, ctx):
    """e_bias: joint pose + depth-bias-field estimation on top of R0."""
    cfg = C.chosen("e_bias")
    gw, gh = cfg["grid"]
    frac = float(C.chosen("a_icp")["frac"])
    key = dict(cfg, frac=frac)

    def compute():
        P, D, info, _ = compute_bias(scan_dir, gw, gh, float(cfg["smooth"]), frac)
        return P, D, info
    return bias_variant(scan_dir, work, ctx, "e_bias", key, compute)


def bias_variant(scan_dir, work, ctx, name, key, compute):
    """Variant with the poses and corrected depth of compute() -> (P, depth, info); cached (POSEFIX_ARMCACHE) so that combinations reuse it."""
    import json
    h = C.H()
    cp = C.cache_path(name, key, ctx)
    scn = C.load_scn(scan_dir)
    if cp is not None and cp.exists():
        z = np.load(cp, allow_pickle=False)
        P, D, info = np.asarray(z["poses"], float), np.asarray(z["depth"], np.float32), json.loads(str(z["info"]))
        info["cached"] = True
    else:
        t0 = time.time()
        P, D, info = compute()
        info["seconds"] = round(time.time() - t0, 1)
        if cp is not None:
            cp.parent.mkdir(parents=True, exist_ok=True)
            np.savez(cp, poses=P, depth=D, info=json.dumps(info, default=float))
    dd = C.write_depth_dir(scn, D, work.parent / "dd_bias")
    return h.ArmOut(h.make_variant(scan_dir, work, poses=P, depth_dir=dd), pose_refine=False, info=info)


def grid_bias(scan_dir, ctx):
    scn = C.load_scn(scan_dir)
    clean = C.load_clean(scan_dir, scn)
    P_in = C.start_poses(scan_dir, "R0")
    frac = float(C.chosen("a_icp")["frac"])
    out = {"none": {"depth_m": C.depth_error(scn, scn.depth, clean), "poses": P_in, "refused": False, "seconds": 0.0}}
    for gw, gh in ((16, 12), (32, 24)):
        for lam in (1.0, 10.0):
            t0 = time.time()
            P, D, info, _ = compute_bias(scan_dir, gw, gh, lam, frac)
            out[f"grid{gw}x{gh}_smooth{lam:g}"] = {"depth_m": C.depth_error(scn, D, clean), "poses": P, "refused": bool(info["refused"]), "seconds": time.time() - t0, "info": {"rounds": info["rounds"]}}
    return out


C.GRIDS["e_bias"] = grid_bias
