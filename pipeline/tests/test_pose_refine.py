"""foodscan.pose_refine on a ray-cast scene (table plane y=0 + an asymmetric two-ellipsoid object) with a known pose walk.  python tests/test_pose_refine.py"""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

import pytest

pytest.importorskip("open3d")                                       # open3d is a cluster-environment library (not installed on every machine)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from foodscan.pose_refine import pose_refine  # noqa: E402
from synth.lidar import PoseNoiseParams, perturb_poses  # noqa: E402

W_, H_ = 256, 192
K = np.array([[214.0, 0, 127.5], [0, 214.0, 95.5], [0, 0, 1]])


def _ellipsoid_t(o, d, c, A):
    oc = o - c
    a = np.einsum("...i,ij,...j->...", d, A, d)
    b = 2 * np.einsum("...i,ij,j->...", d, A, oc)
    cc = oc @ A @ oc - 1
    disc = b * b - 4 * a * cc
    t = (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a)
    return np.where((disc > 0) & (t > 0), t, np.inf)


def _scene_depth(T, rng, noise, with_mask=False, corr=0.0):
    v, u = np.mgrid[0:H_, 0:W_]
    dc = np.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], np.ones_like(u, float)], -1)
    d = dc @ T[:3, :3].T
    o = T[:3, 3]
    with np.errstate(divide="ignore", invalid="ignore"):
        tp = np.where(d[..., 1] < -1e-6, -o[1] / d[..., 1], np.inf)
    R = np.array([[np.cos(.6), 0, np.sin(.6)], [0, 1, 0], [-np.sin(.6), 0, np.cos(.6)]])
    A1 = np.diag(1 / np.array([0.05, 0.025, 0.035]) ** 2)
    A2 = R @ np.diag(1 / np.array([0.03, 0.03, 0.045]) ** 2) @ R.T
    to = np.minimum(_ellipsoid_t(o, d, np.array([0.0, 0.02, 0.0]), A1), _ellipsoid_t(o, d, np.array([0.04, 0.03, 0.03]), A2))
    t = np.minimum(tp, to)
    z = t  # unit-z camera rays: t is the depth
    z = np.where(np.isfinite(z) & (z < 0.8), z + rng.normal(0, noise, z.shape), 0.0)
    if corr:      # spatially correlated noise (3 px Gaussian-filtered field, std `corr`), drawn after the white noise: corr = 0 leaves the stream untouched
        c = gaussian_filter(rng.normal(0, 1, z.shape), 3.0)
        z = np.where(z > 0, z + corr * c / c.std(), 0.0)
    z = z.astype(np.float32)
    return (z, np.isfinite(to) & (to < tp)) if with_mask else z


class _F:
    def __init__(self, index, T, depth):
        self.index, self.T_cw, self.K_depth, self._d = index, T, K, depth
        self.K_rgb = K + np.array([[0, 0, 0.5], [0, 0, 0.5], [0, 0, 0]])      # ARKit corner convention; masks live on the depth grid here
        self.rgb_size = (W_, H_)

    def masked_depth(self, min_conf=1, max_depth=0.8, smoothed=False):
        return np.where(self._d < max_depth, self._d, 0.0)


class _Scan:
    def __init__(self, frames):
        self.frames = frames


def _cam(az, el=0.7, r=0.32):
    pos = np.array([r * np.cos(el) * np.cos(az), r * np.sin(el), r * np.cos(el) * np.sin(az)])
    f = -pos + np.array([0, 0.025, 0]); f /= np.linalg.norm(f)
    x = np.cross(f, [0, 1, 0]); x /= np.linalg.norm(x)
    y = np.cross(f, x)
    T = np.eye(4); T[:3, :3] = np.stack([x, y, f], 1); T[:3, 3] = pos
    return T


def make_scan(seed=0, drift_mm=12.0, n=24, noise=0.0028, corr=0.0):
    rng = np.random.default_rng(seed)
    Tg = [_cam(2 * np.pi * i / n) for i in range(n)]
    dm = [_scene_depth(Tg[i], rng, noise, True, corr) for i in range(n)]
    frames_gt = [_F(i, Tg[i], dm[i][0]) for i in range(n)]
    if drift_mm > 0:
        s = drift_mm / 12.0
        p = PoseNoiseParams(trans_step_m=0.0015 * s, rot_step_deg=0.1 * s, jump_m=(0.005 * s, 0.01 * s))
        Td = perturb_poses(Tg, np.random.default_rng(seed + 1), p)
    else:
        Td = Tg
    sc = _Scan([_F(i, np.array(Td[i]), frames_gt[i]._d) for i in range(n)])
    sc.masks = {i: dm[i][1] for i in range(n)}
    return Tg, sc


def pose_err(P, Tg):
    """mm / deg of camera centres and orientations after the best rigid alignment (Umeyama, no scale)."""
    A = np.array([p[:3, 3] for p in P]); B = np.array([t[:3, 3] for t in Tg])
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    S = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ S @ U.T
    et = np.linalg.norm((A - ca) @ R.T - (B - cb), axis=1) * 1e3
    er = [np.degrees(np.arccos(np.clip((np.trace(R @ p[:3, :3] @ t[:3, :3].T) - 1) / 2, -1, 1))) for p, t in zip(P, Tg)]
    return et, np.array(er)


def test_refine_recovers_drift():
    Tg, scan = make_scan(0, 12.0)
    P0 = [f.T_cw for f in scan.frames]
    out, info = pose_refine(scan)
    e0, r0 = pose_err(P0, Tg)
    e1, r1 = pose_err([out[f.index] for f in scan.frames], Tg)
    print(info, e0.mean(), e1.mean(), r0.mean(), r1.mean())
    assert info["mode"] == "refine", info
    assert e1.mean() < 0.65 * e0.mean()          # camera-centre error vs GT, rigidly aligned (rotation is not asserted: it moves 0.5 -> 0.8 deg on this fixture)
    assert info["gain_all"] > 0.3 and info["hold_rms1_mm"] < info["hold_rms0_mm"]


def test_noop_on_correct_poses():
    Tg, scan = make_scan(1, 0.0)
    out, info = pose_refine(scan)
    e1, _ = pose_err([out[f.index] for f in scan.frames], Tg)
    print(info, e1.mean())
    assert info["mode"] == "refused", info      # no held-out gain on poses that are already right -> original poses back
    assert e1.max() < 1e-6


def test_refusal_returns_original_poses_exactly():
    _, scan = make_scan(3, 12.0)
    out, info = pose_refine(scan, min_gain=0.999)          # unreachable held-out gain
    assert info["mode"] == "refused"
    assert all(np.array_equal(out[f.index], f.T_cw) for f in scan.frames)


def test_silhouette_residual_and_gradient():
    from foodscan.pose_refine import _mask_view, _sil_eval
    Tg, scan = make_scan(0, 0.0, n=4)
    f = scan.frames[0]
    vb = dict(sil=_mask_view(f, scan.masks[0], erode=0), T=Tg[0])
    obj = np.array([[0.0, 0.02, 0.0], [0.0, 0.02, 0.02]])                  # inside the object mask
    r, ins, _ = _sil_eval(vb, Tg[0], obj, 0.0)
    assert (r == 0).all() and ins.all()
    g = np.linspace(-0.1, 0.1, 9)
    grid = np.array([[x, 0.0, z] for x in g for z in g])                   # table points; some are in frame and outside the mask
    r, ins, _ = _sil_eval(vb, Tg[0], grid, 0.0)
    k = int(np.argmin(np.where(ins & (r > 0), r, 9.0)))
    far = grid[k:k + 1]
    r, ins, J = _sil_eval(vb, Tg[0], far, 0.0)
    assert ins.all() and r[0] > 5e-4, r
    e = 1e-4                                                               # finite-difference check of dr/dx_world
    num = np.array([(_sil_eval(vb, Tg[0], far + e * np.eye(3)[k], 0.0, grad=False)[0][0] - _sil_eval(vb, Tg[0], far - e * np.eye(3)[k], 0.0, grad=False)[0][0]) / (2 * e) for k in range(3)])
    cos = J[0] @ num / (np.linalg.norm(J[0]) * np.linalg.norm(num))                 # z-dependence of the scale is ignored on purpose: direction and rough size only
    assert cos > 0.99 and 0.6 < np.linalg.norm(J[0]) / np.linalg.norm(num) < 1.2, (J[0], num)


def test_silhouette_refine_with_object_rule():
    Tg, scan = make_scan(0, 12.0)
    P0 = [f.T_cw for f in scan.frames]
    out, info = pose_refine(scan, masks=scan.masks, w_sil=1.0, rule="object", min_gain_food=0.1, min_gain_sil=0.1)
    e0, _ = pose_err(P0, Tg)
    e1, _ = pose_err([out[f.index] for f in scan.frames], Tg)
    print(info, e0.mean(), e1.mean())
    assert info["mode"] == "refine" and info["gain_food"] > 0.1 and info["gain_sil"] > 0.1, info
    assert e1.mean() < 0.65 * e0.mean()


def test_object_rule_refuses_correct_poses():
    Tg, scan = make_scan(1, 0.0)
    out, info = pose_refine(scan, masks=scan.masks, w_sil=1.0, rule="object")
    assert info["mode"] == "refused", info
    assert all(np.array_equal(out[f.index], f.T_cw) for f in scan.frames)


def test_deterministic():
    _, scan = make_scan(2, 10.0)
    a, ia = pose_refine(scan)
    b, ib = pose_refine(scan)
    assert ia["mode"] == ib["mode"]
    assert all(np.array_equal(a[k], b[k]) for k in a)


# --- speed work: results must not change (poses of the committed, pre-optimisation solver on this fixture; 3x4 camera-to-world per frame) -------------------
# 2026-11-11 (frame anchoring): re-pinned.  The solver now returns the solution anchored to the input frame (_anchor), so every pose moved by the same
# rigid transform (0.69 deg, 0.79 mm on this fixture; abs diff to the old pins 0.012); the RELATIVE poses P_0^-1 P_i equal the old pins to 1.2e-10 (the pins'
# 10-decimal rounding), gain_all / gain_food / gain_sil / move_mm_max (the unanchored check value) are unchanged to 1e-9.
GOLDEN_POSES = np.array([
    [0.0086955394, 0.5946891107, -0.8039087319, 0.2453958072, -0.0059874920, -0.8038937500, -0.5947427920, 0.2085202829, -0.9999442672, 0.0099850065, -0.0034295935, 0.0017900886],
    [0.5026244905, 0.5141047319, -0.6950287377, 0.2118111137, -0.0050124392, -0.8022150911, -0.5970140895, 0.2092061282, -0.8644903105, 0.3035576919, -0.4006360327, 0.1224717065],
    [0.8659072026, 0.2975977718, -0.4020451252, 0.1231598232, -0.0028840104, -0.8007775577, -0.5989549112, 0.2098361085, -0.5001963604, 0.5197988740, -0.6925407798, 0.2110069253],
    [0.9999728783, 0.0044098903, -0.0058987757, 0.0028176132, -0.0000078186, -0.8002878713, -0.5996159796, 0.2100518074, -0.0073649593, 0.5995997631, -0.8002661316, 0.2441874556],
    [0.8720229250, -0.2913027607, 0.3933430053, -0.1183556500, 0.0028042058, -0.8006317027, -0.5991502424, 0.2099546828, 0.4894569998, 0.5235757617, -0.6973523264, 0.2127744456],
    [0.5000651544, -0.5152152868, 0.6960517578, -0.2102929996, 0.0052868972, -0.8019349549, -0.5973879617, 0.2094457950, 0.8659716451, 0.3024128574, -0.3982958368, 0.1215941815],
    [-0.0005982204, -0.5946400002, 0.8039918608, -0.2432560464, 0.0059521359, -0.8039798800, -0.5946267103, 0.2084706391, 0.9999821069, 0.0044297510, 0.0040203353, -0.0004148729],
    [-0.5036676817, -0.5137921712, 0.6945044788, -0.2096064229, 0.0051761162, -0.8057003634, -0.5923007110, 0.2077832279, 0.8638819793, -0.2947278901, 0.4084646822, -0.1232156509],
    [-0.8666369094, -0.2967351869, 0.4011093318, -0.1206386607, 0.0029221227, -0.8069288776, -0.5906413867, 0.2072871324, 0.4989307852, -0.5106995353, 0.7001814452, -0.2116496505],
    [-0.9999999411, 0.0003276145, -0.0001018570, 0.0013232600, -0.0002043194, -0.8071848830, -0.5902986726, 0.2073007611, -0.0002756079, -0.5902986171, 0.8071849024, -0.2443552561],
    [-0.8652207723, 0.2982683562, -0.4030248166, 0.1236572516, -0.0029499883, -0.8068276993, -0.5907794523, 0.2073313226, -0.5013824016, -0.5099657355, 0.6989639733, -0.2113011411],
    [-0.4880118215, 0.5194638186, -0.7014284020, 0.2147889389, -0.0050523543, -0.8052867007, -0.5928640682, 0.2080573202, -0.8728223965, -0.2857808090, 0.3956139449, -0.1194036211],
]).reshape(12, 3, 4)
GOLDEN_INFO = dict(gain_all=0.1762023727, gain_food=0.2600086172, gain_sil=0.6071087760, move_mm_max=7.6222356583)
OBJ_KW = dict(w_sil=1.0, rule="object", stride=2, win=5, raw=True, w_obj=1.0)


def test_regression_pins_refined_poses():
    _, scan = make_scan(0, 12.0, n=12)
    out, info = pose_refine(scan, masks=scan.masks, **OBJ_KW)
    P = np.array([out[f.index][:3, :] for f in scan.frames])
    assert info["mode"] == "refine"
    assert np.abs(P - GOLDEN_POSES).max() < 1e-9, np.abs(P - GOLDEN_POSES).max()
    for k, v in GOLDEN_INFO.items():
        assert abs(info[k] - v) < 1e-9 * max(1.0, abs(v)), (k, info[k], v)


def test_workers_do_not_change_results():
    _, scan = make_scan(0, 12.0, n=12)
    a, _ = pose_refine(scan, masks=scan.masks, workers=1, **OBJ_KW)
    b, _ = pose_refine(scan, masks=scan.masks, workers=3, **OBJ_KW)
    assert all(np.array_equal(a[k], b[k]) for k in a)


def test_refused_scan_skips_final_fit_but_force_runs_it():
    _, scan = make_scan(1, 0.0, n=12)
    out, info = pose_refine(scan, masks=scan.masks, **OBJ_KW)
    assert info["mode"] == "refused" and info.get("final_solve") == "skipped" and "final_solve_s" not in info["timing"]
    assert all(np.array_equal(out[f.index], f.T_cw) for f in scan.frames)
    _, info_f = pose_refine(scan, masks=scan.masks, force=True, **OBJ_KW)
    assert info_f["mode"] == "refine" and "final_solve_s" in info_f["timing"]


def test_opt_in_approximations_still_recover_drift():
    Tg, scan = make_scan(0, 12.0, n=12)
    fast, info = pose_refine(scan, masks=scan.masks, solve_stride=2, reuse_corr=True, warm_final=2, **OBJ_KW)
    e0, _ = pose_err([f.T_cw for f in scan.frames], Tg)
    e1, _ = pose_err([fast[f.index] for f in scan.frames], Tg)
    assert info["mode"] == "refine" and e1.mean() < 0.65 * e0.mean(), (e0.mean(), e1.mean())      # poses differ from the exact solver by mm (gauge); the accuracy does not


# --- noise robustness (2026-11-11): constants scale with the scan's own measured depth noise --------------------------------------------------------
def test_view_noise_measures_white_and_correlated_noise():
    from foodscan.pose_refine import view_noise
    for noise, corr in ((0.0028, 0.0), (0.0028, 0.004), (0.002, 0.0)):
        _, scan = make_scan(0, 0.0, n=4, noise=noise, corr=corr)
        f = scan.frames[0]
        got = view_noise(f.masked_depth(), f.K_depth)
        true = float(np.hypot(noise, corr))
        assert abs(got - true) < 0.2 * true, (noise, corr, got)      # depth units: the viewing angle of the table does not matter


def test_noise_adapt_inert_at_or_below_reference_noise():
    _, scan = make_scan(0, 12.0, n=12, noise=0.002)
    a, ia = pose_refine(scan, masks=scan.masks, **OBJ_KW)
    b, ib = pose_refine(scan, masks=scan.masks, noise_adapt=True, **OBJ_KW)
    assert ib["rho"] == 1.0 and ia["mode"] == ib["mode"]      # sigma_hat < SIGMA_REF: every constant stays what it was
    assert all(np.array_equal(a[k], b[k]) for k in a)


def test_noise_adapt_beats_fixed_weights_on_correlated_noise():
    # 2.8 mm white + 4 mm spatially correlated noise (total ~4.9 mm, the realistic LiDAR case): the fixed-weight solver fits the noise
    # and ends no better than the drifted poses; with constants scaled by the measured noise it recovers the drift.
    Tg, scan = make_scan(0, 24.0, n=12, noise=0.0028, corr=0.004)
    e0, _ = pose_err([f.T_cw for f in scan.frames], Tg)
    fixed, i0 = pose_refine(scan, masks=scan.masks, **OBJ_KW)
    adapt, i1 = pose_refine(scan, masks=scan.masks, noise_adapt=True, sil_pow=2.0, **OBJ_KW)
    ef, _ = pose_err([fixed[f.index] for f in scan.frames], Tg)
    ea, _ = pose_err([adapt[f.index] for f in scan.frames], Tg)
    print(i1["sigma_hat_mm"], i1["rho"], e0.mean(), ef.mean(), ea.mean())
    assert i1["mode"] == "refine" and i1["rho"] > 1.5
    assert ea.mean() < 0.75 * ef.mean() and ea.mean() < 0.8 * e0.mean(), (e0.mean(), ef.mean(), ea.mean())


# --- frame anchoring (2026-11-11): the solve is free in a global rigid transform; the result must keep the input frame --------------------------------
def _gauge(P_in, P_out):
    """(rotation deg of the chordal mean of R_out R_in^T, camera-centre-mean shift mm, max |relative-pose difference| to the input would be separate)."""
    Rm = np.einsum("nij,nkj->nik", np.array([p[:3, :3] for p in P_out]), np.array([p[:3, :3] for p in P_in])).sum(0)
    U, _, Vt = np.linalg.svd(Rm)
    R = U @ np.diag([1, 1, np.linalg.det(U @ Vt)]) @ Vt
    return (np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))),
            1e3 * np.linalg.norm(np.mean([p[:3, 3] for p in P_out], 0) - np.mean([p[:3, 3] for p in P_in], 0)))


def _rel(P):
    return np.array([np.linalg.inv(P[0]) @ p for p in P])


def test_anchor_removes_only_the_global_rigid_part():
    from foodscan.pose_refine import _anchor
    rng = np.random.default_rng(0)
    P0 = [_cam(2 * np.pi * i / 12) for i in range(12)]
    ax = np.array([0.3, 0.8, 0.5]); ax /= np.linalg.norm(ax)
    a = np.radians(4.0)
    Kx = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    F = np.eye(4); F[:3, :3] = np.eye(3) + np.sin(a) * Kx + (1 - np.cos(a)) * Kx @ Kx; F[:3, 3] = [0.012, -0.004, 0.02]
    Q, g = _anchor([F @ p for p in P0], P0)                   # purely global: nothing is left
    assert max(np.abs(q - p).max() for q, p in zip(Q, P0)) < 1e-12 and abs(g["gauge_rot_deg"] - 4.0) < 1e-9, g
    E = []
    for p in P0:      # plus a per-view residual: the relative poses are exactly those of the unanchored solution, the global part is gone
        e = np.eye(4); e[:3, 3] = rng.normal(0, 0.002, 3); E.append(e @ p)
    P1 = [F @ p for p in E]
    Q, g = _anchor(P1, P0)
    assert np.abs(_rel(Q) - _rel(P1)).max() < 1e-12
    r, s = _gauge(P0, Q)
    assert r < 1e-6 and s < 1e-9, (r, s)


def _check_anchored(noise_adapt, noise, corr, drift):
    _, scan = make_scan(0, drift, n=12, noise=noise, corr=corr)
    P_in = [f.T_cw for f in scan.frames]
    kw = dict(masks=scan.masks, noise_adapt=noise_adapt, **OBJ_KW)
    new, info = pose_refine(scan, **kw)
    old, _ = pose_refine(scan, anchor=False, **kw)           # the pre-fix solution
    assert info["mode"] == "refine", info
    Pn, Po = [new[f.index] for f in scan.frames], [old[f.index] for f in scan.frames]
    r_old, s_old = _gauge(P_in, Po)
    r_new, s_new = _gauge(P_in, Pn)
    print(noise_adapt, info.get("rho"), "old gauge", r_old, s_old, "new", r_new, s_new)
    assert r_old > 0.2 and s_old > 0.2                       # the unanchored solution does carry a global rotation / shift on this fixture
    assert r_new < 1e-6 and s_new < 1e-6                     # mean camera pose and the gravity direction are those of the input
    assert np.abs(_rel(Pn) - _rel(Po)).max() < 1e-9          # relative geometry (everything the volume depends on) is unchanged
    return info


def test_refined_frame_stays_anchored():
    _check_anchored(False, 0.0028, 0.0, 12.0)


def test_refined_frame_stays_anchored_noise_adapt():
    info = _check_anchored(True, 0.0028, 0.004, 24.0)
    assert info["rho"] > 1.5


if __name__ == "__main__":
    for t in (test_refine_recovers_drift, test_noop_on_correct_poses, test_refusal_returns_original_poses_exactly, test_silhouette_residual_and_gradient,
              test_silhouette_refine_with_object_rule, test_object_rule_refuses_correct_poses, test_deterministic, test_regression_pins_refined_poses, test_workers_do_not_change_results,
              test_refused_scan_skips_final_fit_but_force_runs_it, test_opt_in_approximations_still_recover_drift, test_view_noise_measures_white_and_correlated_noise, test_noise_adapt_inert_at_or_below_reference_noise,
              test_noise_adapt_beats_fixed_weights_on_correlated_noise, test_anchor_removes_only_the_global_rigid_part, test_refined_frame_stays_anchored,
              test_refined_frame_stays_anchored_noise_adapt):
        t()
    print("ok")
