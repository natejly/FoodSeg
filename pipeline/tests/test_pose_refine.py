"""foodscan.pose_refine on a ray-cast scene (table plane y=0 + an asymmetric two-ellipsoid object) with a known pose walk.  python tests/test_pose_refine.py"""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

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
GOLDEN_POSES = np.array([
    [0.0188398061, 0.5893978504, -0.8076232015, 0.2469737297, -0.0064093970, -0.8076787740, -0.5895879219, 0.2074767961, -0.9998019711, 0.0162840998, -0.0114388267, 0.0047343048],
    [0.5113598281, 0.5058403646, -0.6947205566, 0.2121668600, -0.0085451996, -0.8053769526, -0.5927013951, 0.2084217419, -0.8593242146, 0.3090202093, -0.4075149132, 0.1250673586],
    [0.8709199877, 0.2871561160, -0.3987978686, 0.1226243920, -0.0086078443, -0.8024748689, -0.5966238261, 0.2096513958, -0.4913494480, 0.5230444052, -0.6964196078, 0.2126947945],
    [0.9999754830, -0.0068200941, -0.0015873597, 0.0019543659, -0.0064089699, -0.8000799531, -0.5998591449, 0.2106492728, 0.0028210812, 0.5998546115, -0.8001040473, 0.2446477395],
    [0.8669932565, -0.3017393385, 0.3965804646, -0.1188908484, -0.0025962593, -0.7985594786, -0.6019103078, 0.2113159827, 0.4983131071, 0.5208225521, -0.6931290764, 0.2120021271],
    [0.4912439432, -0.5233917302, 0.6962330680, -0.2098962430, 0.0024043582, -0.7985110074, -0.6019754066, 0.2113619688, 0.8710187181, 0.2973907662, -0.3910052748, 0.1198902832],
    [-0.0107436846, -0.5997891898, 0.8000859335, -0.2416206326, 0.0063222438, -0.8001568651, -0.5997574680, 0.2105530460, 0.9999222982, -0.0013852667, 0.0123886465, -0.0024479017],
    [-0.5123957009, -0.5159116646, 0.6865025856, -0.2067272666, 0.0087153253, -0.8025042422, -0.5965827556, 0.2096053422, 0.8587052398, -0.2997033459, 0.4156960616, -0.1248993437],
    [-0.8716365094, -0.2966788384, 0.3901685050, -0.1168685235, 0.0086501611, -0.8052007317, -0.5929392519, 0.2085075825, 0.4900764942, -0.5134524793, 0.7044086749, -0.2124223825],
    [-0.9999260920, 0.0011714523, -0.0121011632, 0.0054177277, 0.0061942098, -0.8073866916, -0.5899901373, 0.2077288385, -0.0104614634, -0.5900214894, 0.8073197630, -0.2438839982],
    [-0.8600710833, 0.2982748309, -0.4138959493, 0.1274064477, 0.0024025858, -0.8089064920, -0.5879324067, 0.2069887411, -0.5101685596, -0.5066580825, 0.6950004520, -0.2095855229],
    [-0.4791202142, 0.5171811018, -0.7092020363, 0.2176003238, -0.0022494551, -0.8086987288, -0.5882187569, 0.2071652783, -0.8777464100, -0.2802321787, 0.3886272839, -0.1167647321],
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


if __name__ == "__main__":
    for t in (test_refine_recovers_drift, test_noop_on_correct_poses, test_refusal_returns_original_poses_exactly, test_silhouette_residual_and_gradient,
              test_silhouette_refine_with_object_rule, test_object_rule_refuses_correct_poses, test_deterministic, test_regression_pins_refined_poses, test_workers_do_not_change_results,
              test_refused_scan_skips_final_fit_but_force_runs_it, test_opt_in_approximations_still_recover_drift, test_view_noise_measures_white_and_correlated_noise, test_noise_adapt_inert_at_or_below_reference_noise,
              test_noise_adapt_beats_fixed_weights_on_correlated_noise):
        t()
    print("ok")
