"""Multi-view consistency statistics of a scan's depth + poses (no pose ground truth needed), identical for real and synthetic scans.

    python -m eval.posefix_consist run  SCAN_DIR [SCAN_DIR ...] --cond R|D|G|Dc|Gc --out DIR [--nsub 24] [--shard i --nshards n]
    python -m eval.posefix_consist agg  --real DIR --synth DIR [--out FILE]      # tables + clustered bootstrap ratios

cond  R   real scan: poses and depth as exported (conf >= 1)
      D   synthetic, exported (drifted) poses, noisy depth          G   GT poses (eval.sam3d_synth_drift.gt_poses), noisy depth (= depth-noise-only)
      Dc  exported poses, gt/depth_clean                            Gc  GT poses, clean depth (floor of the method itself)

Per scan (nsub evenly spaced frames, depth < MAX_DEPTH, conf >= MIN_CONF; one fixed setting for every scan):
  icp      frame-to-model point-to-plane ICP (Tukey robust kernel, truncated to the constrained directions) of each frame cloud against the leave-one-out cloud of the other frames, in the
           scan's world frame, identity seed.  Correction = the rigid motion needed to agree with the consensus of the other views: translation mm
           (displacement of the frame's cloud centroid: total / along the table normal / lateral), rotation deg.  Growth along the orbit: OLS slope of the translation vs orbit fraction and
           Spearman rho; first-vs-last gap = |t_last - t_first| and the angle between the two corrections.
  resid    per-frame median |point-to-plane distance| to the LOO model, before and after ICP (mm).
  plane    RANSAC table plane per frame in world coordinates: RMS angle of the normals to their mean (deg), spread (std) of the plane height at a
           common point (mm).
  steps    pose steps over ALL frames: |translation step| mm, rotation step deg, second differences (curvature/jerk) and the share of frames whose
           translation second difference exceeds JUMP_MM.  These mix true camera motion with drift: only comparable at equal frame rate.
The statistic cannot see a drift common to all frames (the consensus absorbs it) and its floor is set by depth noise and scene geometry (Gc/G rows).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

MAX_DEPTH = 0.8        # m, depth beyond this is ignored
MIN_CONF = 1           # LiDAR confidence >= this
VOXEL = 0.004          # m
ICP_DIST = (0.03, 0.015, 0.008)  # coarse-to-fine max correspondence distance, m
TUKEY_FRAC = 0.4                 # Tukey kernel scale = TUKEY_FRAC * stage distance
ICP_ITERS = 20
SUPPORT_REL = 0.01               # constrained-direction threshold, relative to the sum of ICP weights (J in metres)
JUMP_MM = 4.0
ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0])


# ------------------------------------------------------------------ io
def load_rows(d: Path):
    return [json.loads(l) for l in (d / "frames.jsonl").read_text().splitlines() if l.strip()]


def read_frame(d: Path, row: dict, depth_dir: str = "depth", conf_dir: str = "conf"):
    """-> depth (H, W) float32 m, conf (H, W) uint8, K (3, 3) at depth resolution."""
    h, w = int(row["depthHeight"]), int(row["depthWidth"])
    i = int(row["index"])
    dep = np.fromfile(d / depth_dir / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
    cp = d / conf_dir / f"{i:06d}.u8"
    conf = np.fromfile(cp, dtype=np.uint8).reshape(h, w) if cp.exists() and conf_dir else (dep > 0).astype(np.uint8) * 2
    K = np.array(row["intrinsics"], float).copy()
    sx, sy = w / float(row["imageWidth"]), h / float(row["imageHeight"])
    K[0] *= sx
    K[1] *= sy
    return dep, conf, K


def cam_points(dep, conf, K, max_depth=MAX_DEPTH, min_conf=MIN_CONF):
    """Camera-frame (OpenCV) points of the valid pixels, shape (n, 3)."""
    ok = np.isfinite(dep) & (dep > 0.02) & (dep < max_depth) & (conf >= min_conf)
    v, u = np.nonzero(ok)
    z = dep[v, u].astype(np.float64)
    return np.stack([(u - K[0, 2]) * z / K[0, 0], (v - K[1, 2]) * z / K[1, 1], z], 1)


def to_world(p_cv, c2w):
    """OpenCV-camera points -> world; c2w is the ARKit (camera-to-world, +Y up, -Z forward) transform of frames.jsonl."""
    return (c2w[:3, :3] @ (p_cv @ ARKIT_TO_CV.T).T).T + c2w[:3, 3]


# ------------------------------------------------------------------ geometry helpers
def angle_deg(R) -> float:
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def rot_vec(R) -> np.ndarray:
    th = np.radians(angle_deg(R))
    if th < 1e-9:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(th))
    return w * th


def _o3d():
    import open3d as o3d
    return o3d


def frame_cloud(pts_world, cam_center, voxel=VOXEL):
    """Voxel-downsampled Open3D cloud with normals oriented toward the camera."""
    o3d = _o3d()
    pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts_world))
    pc = pc.voxel_down_sample(voxel)
    pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=0.015, max_nn=30))
    pc.orient_normals_towards_camera_location(np.asarray(cam_center, float))
    return pc


def fit_plane(pc, thr=0.004, iters=500):
    o3d = _o3d()
    o3d.utility.random.seed(0)
    model, inl = pc.segment_plane(distance_threshold=thr, ransac_n=3, num_iterations=iters)
    n = np.array(model[:3]); s = np.linalg.norm(n)
    return n / s, model[3] / s, np.asarray(inl)


def plane_stats(clouds, cams):
    """Per-frame table plane (largest RANSAC plane, normal toward the camera), consistency across frames."""
    P = []
    for pc, c in zip(clouds, cams):
        pts = np.asarray(pc.points)
        if len(pts) < 500:
            P.append(None)
            continue
        n, d, inl = fit_plane(pc)
        if len(inl) < 300:
            P.append(None)
            continue
        if n @ c + d < 0:
            n, d = -n, -d
        P.append((n, d, pts[inl]))
    good = [p for p in P if p is not None]
    if len(good) < 3:
        return dict(n_planes=len(good), normal_rms_deg=None, normal_p90_deg=None, height_std_mm=None, height_mad_mm=None, normals=None), None
    ref = np.median([p[0] for p in good], 0)
    ref /= np.linalg.norm(ref)
    keep = [p for p in good if np.degrees(np.arccos(np.clip(p[0] @ ref, -1, 1))) < 20.0]
    if len(keep) < 3:
        return dict(n_planes=len(keep), normal_rms_deg=None, normal_p90_deg=None, height_std_mm=None, height_mad_mm=None, normals=None), None
    nm = np.mean([p[0] for p in keep], 0)
    nm /= np.linalg.norm(nm)
    ang = np.array([np.degrees(np.arccos(np.clip(p[0] @ nm, -1, 1))) for p in keep])
    c0 = np.mean(np.concatenate([p[2] for p in keep]), 0)
    h = np.array([p[0] @ c0 + p[1] for p in keep]) * 1e3
    mad = float(np.median(np.abs(h - np.median(h))) * 1.4826)
    return dict(n_planes=len(keep), n_frames=len(P), normal_rms_deg=float(np.sqrt(np.mean(ang ** 2))), normal_p90_deg=float(np.percentile(ang, 90)),
                height_std_mm=float(h.std()), height_mad_mm=mad), nm


def icp_correct(src, model_pts, model_nrm, tree, dist=ICP_DIST, frac=TUKEY_FRAC, iters=ICP_ITERS):
    """Robust point-to-plane ICP (Gauss-Newton, Tukey weights, coarse-to-fine) of src (n, 3 world points) onto the model (points + normals + cKDTree),
    identity seed.  The 6-dof update is expressed about the cloud centroid (metres for both parts) and truncated to the directions the scene constrains
    (eigenvalue of J^T W J above SUPPORT_REL * sum(w)): on a flat table the rotation about / sliding along the table normal is unconstrained and the
    plain solution wanders by degrees on noise alone, so those directions are left at zero (the statistic does not measure them).
    Returns (4x4 correction applied to world points, inlier fraction, number of constrained directions of the last iteration)."""
    T = np.eye(4)
    c0 = src.mean(0)
    frac_in, nk = 0.0, 0
    for md in dist:
        c = frac * md
        for _ in range(iters):
            p = src @ T[:3, :3].T + T[:3, 3]
            d, j = tree.query(p, k=1, distance_upper_bound=md)
            ok = np.isfinite(d)
            if ok.sum() < 100:
                break
            q, n, pp = model_pts[j[ok]], model_nrm[j[ok]], p[ok]
            r = np.einsum("ij,ij->i", n, pp - q)
            w = np.where(np.abs(r) < c, (1 - (r / c) ** 2) ** 2, 0.0)
            cc = T[:3, :3] @ c0 + T[:3, 3]                      # current centroid
            J = np.concatenate([np.cross(pp - cc, n), n], 1)
            Jw = J * w[:, None]
            H, g = Jw.T @ J, -Jw.T @ r
            ev, V = np.linalg.eigh(H)
            keep = ev > SUPPORT_REL * max(w.sum(), 1.0)
            nk = int(keep.sum())
            if nk == 0:
                break
            x = V[:, keep] @ ((V[:, keep].T @ g) / ev[keep])
            R = _rotvec_to_R(x[:3])
            D = np.eye(4)
            D[:3, :3] = R
            D[:3, 3] = cc - R @ cc + x[3:]
            T = D @ T
            frac_in = float((w > 0).sum() / len(src))
            if np.linalg.norm(x[3:]) < 1e-5 and np.linalg.norm(x[:3]) < 1e-4:
                break
    return T, frac_in, nk


def resid_mm(pts, mpts, mnrm, tree, max_d=0.015):
    """Median |point-to-plane distance| (mm) of pts to the model, over points with a model neighbour within max_d."""
    d, j = tree.query(pts, k=1)
    ok = d < max_d
    if ok.sum() < 50:
        return float("nan")
    return float(np.median(np.abs(np.einsum("ij,ij->i", mnrm[j[ok]], pts[ok] - mpts[j[ok]]))) * 1e3)


def pose_step_stats(poses):
    P = np.array(poses)
    t = P[:, :3, 3]
    st = np.linalg.norm(np.diff(t, axis=0), axis=1) * 1e3
    sr = np.array([angle_deg(P[i, :3, :3].T @ P[i + 1, :3, :3]) for i in range(len(P) - 1)])
    out = dict(n=len(P), step_t_mm_median=float(np.median(st)), step_t_mm_p90=float(np.percentile(st, 90)),
               step_r_deg_median=float(np.median(sr)), step_r_deg_p90=float(np.percentile(sr, 90)))
    if len(P) >= 3:
        a = np.linalg.norm(t[2:] - 2 * t[1:-1] + t[:-2], axis=1) * 1e3
        dR = [P[i, :3, :3].T @ P[i + 1, :3, :3] for i in range(len(P) - 1)]
        ar = np.array([angle_deg(dR[i].T @ dR[i + 1]) for i in range(len(dR) - 1)])
        out.update(acc_t_mm_median=float(np.median(a)), acc_t_mm_p90=float(np.percentile(a, 90)), acc_r_deg_median=float(np.median(ar)),
                   acc_r_deg_p90=float(np.percentile(ar, 90)), jump_share=float(np.mean(a > JUMP_MM)), jump_mm=JUMP_MM)
    return out


# ------------------------------------------------------------------ core
def consistency(frames, poses_all=None, nsub=24, depth_fn=None, voxel=VOXEL):
    """frames: list of (depth, conf, K); poses: list of 4x4 ARKit c2w (same length).  Returns the per-scan record."""
    poses = np.array(poses_all if poses_all is not None else [f[3] for f in frames], float)
    n = len(frames)
    idx = np.unique(np.round(np.linspace(0, n - 1, min(nsub, n))).astype(int))
    clouds, cams = [], []
    for i in idx:
        dep, conf, K = frames[i][:3]
        c2w = poses[i]
        pc = frame_cloud(to_world(cam_points(dep, conf, K), c2w), c2w[:3, 3], voxel)
        clouds.append(pc)
        cams.append(c2w[:3, 3])
    pl, nrm_up = plane_stats(clouds, cams)
    from scipy.spatial import cKDTree
    pts_l = [np.asarray(c.points) for c in clouds]
    nrm_l = [np.asarray(c.normals) for c in clouds]
    rows = []
    for k, i in enumerate(idx):
        others = [j for j in range(len(idx)) if j != k]
        mp = np.concatenate([pts_l[j] for j in others])
        mn = np.concatenate([nrm_l[j] for j in others])
        tree = cKDTree(mp)
        T, fit, nk = icp_correct(pts_l[k], mp, mn, tree)
        r0 = resid_mm(pts_l[k], mp, mn, tree)
        r1 = resid_mm(pts_l[k] @ T[:3, :3].T + T[:3, 3], mp, mn, tree)
        c0 = pts_l[k].mean(0)
        t = (T[:3, :3] @ c0 + T[:3, 3] - c0) * 1e3                # displacement of the frame's cloud centroid (mm)
        vert = abs(float(t @ nrm_up)) if nrm_up is not None else None
        rows.append(dict(frame=int(i), t_mm=float(np.linalg.norm(t)), r_deg=angle_deg(T[:3, :3]), t_vert_mm=vert,
                         t_lat_mm=(float(np.sqrt(max(t @ t - vert ** 2, 0))) if vert is not None else None), fitness=fit, n_constrained=nk,
                         resid_before_mm=r0, resid_after_mm=r1, t=t.tolist(), rv=rot_vec(T[:3, :3]).tolist()))
    tm = np.array([r["t_mm"] for r in rows])
    s = np.linspace(0, 1, len(rows))
    slope = float(np.polyfit(s, tm, 1)[0]) if len(rows) > 2 else float("nan")
    rk = lambda a: np.argsort(np.argsort(a)).astype(float)       # noqa: E731
    rho = float(np.corrcoef(rk(s), rk(tm))[0, 1]) if len(rows) > 2 and tm.std() > 0 else float("nan")
    t0, t1 = np.array(rows[0]["t"]), np.array(rows[-1]["t"])
    R0, R1 = [_rotvec_to_R(np.array(rows[i]["rv"])) for i in (0, -1)]
    summ = dict(n_sub=len(rows), icp_t_mm_median=float(np.median(tm)), icp_t_mm_p90=float(np.percentile(tm, 90)),
                icp_r_deg_median=float(np.median([r["r_deg"] for r in rows])), icp_r_deg_p90=float(np.percentile([r["r_deg"] for r in rows], 90)),
                icp_t_vert_mm_median=_med([r["t_vert_mm"] for r in rows]), icp_t_lat_mm_median=_med([r["t_lat_mm"] for r in rows]),
                growth_slope_mm_per_orbit=slope, growth_spearman=rho, gap_first_last_t_mm=float(np.linalg.norm(t1 - t0)),
                gap_first_last_r_deg=angle_deg(R1 @ R0.T), resid_before_mm_median=_med([r["resid_before_mm"] for r in rows]),
                resid_after_mm_median=_med([r["resid_after_mm"] for r in rows]), fitness_median=float(np.median([r["fitness"] for r in rows])))
    return dict(summary=summ, plane=pl, steps=pose_step_stats(poses), frames=rows)


def _med(a):
    a = [x for x in a if x is not None and np.isfinite(x)]
    return float(np.median(a)) if a else None


def _rotvec_to_R(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


# ------------------------------------------------------------------ scans
def load_scan(d: Path, cond: str):
    """-> frames [(depth, conf, K)], poses (list of 4x4)."""
    rows = load_rows(d)
    clean = cond.endswith("c")
    depth_dir, conf_dir = ("gt/depth_clean", "") if clean else ("depth", "conf")
    if cond in ("G", "Gc"):
        from eval.sam3d_synth_drift import gt_poses
        poses = [np.array(p) for p in gt_poses(d, rows)]
    else:
        poses = [np.array(r["transform"], float) for r in rows]
    frames = [read_frame(d, r, depth_dir, conf_dir) for r in rows]
    return frames, poses


def run_scan(d: Path, cond: str, nsub: int):
    t0 = time.time()
    frames, poses = load_scan(d, cond)
    rec = consistency(frames, poses, nsub)
    rec.update(scan=d.name, cond=cond, nsub=nsub, n_frames=len(frames), wall_s=round(time.time() - t0, 1))
    return rec


def cmd_run(a):
    dirs = [Path(x) for x in a.scans]
    if a.list:
        dirs += [Path(l.split("\t")[-1].strip()) for l in Path(a.list).read_text().splitlines() if l.strip()]
    dirs = dirs[a.shard::a.nshards]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    for d in dirs:
        f = out / f"{d.name}.{a.cond}.n{a.nsub}.json"
        if f.exists() and not a.force:
            continue
        try:
            rec = run_scan(d, a.cond, a.nsub)
        except Exception as e:                       # noqa: BLE001
            import traceback
            traceback.print_exc()
            rec = dict(scan=d.name, cond=a.cond, error=repr(e))
        f.write_text(json.dumps(rec))
        print(d.name, a.cond, rec.get("summary", {}).get("icp_t_mm_median"), rec.get("wall_s"), flush=True)


# ------------------------------------------------------------------ aggregation
def boot_ratio(A, B, reps=4000, seed=0):
    """A, B: lists of per-scan 1-D arrays of per-frame values.  Median(A pooled)/median(B pooled) with a two-stage (scans, then frames) bootstrap."""
    rng = np.random.default_rng(seed)
    A = [np.asarray(x, float)[np.isfinite(x)] for x in A]
    B = [np.asarray(x, float)[np.isfinite(x)] for x in B]

    def draw(G):
        sc = rng.integers(0, len(G), len(G))
        return np.concatenate([rng.choice(G[i], len(G[i])) for i in sc])
    r = np.array([np.median(draw(A)) / max(np.median(draw(B)), 1e-9) for _ in range(reps)])
    pa, pb = np.median(np.concatenate(A)), np.median(np.concatenate(B))
    return dict(median_A=float(pa), median_B=float(pb), ratio=float(pa / pb), ci95=[float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))],
                nA=len(A), nB=len(B))


def boot_ratio_scans(a, b, reps=4000, seed=0):
    """Scan-level scalars a, b (one per scan); bootstrap over scans."""
    rng = np.random.default_rng(seed)
    a = np.array([x for x in a if x is not None], float); b = np.array([x for x in b if x is not None], float)
    r = np.array([np.median(rng.choice(a, len(a))) / max(np.median(rng.choice(b, len(b))), 1e-9) for _ in range(reps)])
    return dict(median_A=float(np.median(a)), median_B=float(np.median(b)), ratio=float(np.median(a) / np.median(b)),
                ci95=[float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))], nA=len(a), nB=len(b))


def load_group(dirpath, cond, nsub):
    recs = []
    for f in sorted(Path(dirpath).glob(f"*.{cond}.n{nsub}.json")):
        r = json.loads(f.read_text())
        if "summary" in r:
            recs.append(r)
    return recs


FRAME_KEYS = [("t_mm", "ICP translation correction (mm)"), ("r_deg", "ICP rotation correction (deg)"), ("resid_before_mm", "residual to LOO model before ICP (mm)"),
              ("resid_after_mm", "residual after ICP (mm)"), ("t_vert_mm", "correction along table normal (mm)"), ("t_lat_mm", "lateral correction (mm)")]
SCAN_KEYS = [("plane.normal_rms_deg", "table-normal spread RMS (deg)"), ("plane.height_std_mm", "table-height spread std (mm)"),
             ("plane.height_mad_mm", "table-height spread MAD (mm)"), ("summary.gap_first_last_t_mm", "first-vs-last gap t (mm)"),
             ("summary.gap_first_last_r_deg", "first-vs-last gap r (deg)"), ("summary.growth_slope_mm_per_orbit", "growth slope (mm / orbit)"),
             ("steps.step_t_mm_median", "pose step t median (mm)"), ("steps.step_r_deg_median", "pose step r median (deg)"),
             ("steps.acc_t_mm_median", "pose 2nd diff t median (mm)"), ("steps.acc_r_deg_median", "pose 2nd diff r median (deg)"), ("steps.jump_share", "share of 2nd diff t > 4 mm")]


def _get(r, path):
    for p in path.split("."):
        r = (r or {}).get(p)
    return r


def cmd_agg(a):
    groups = {"real": load_group(a.real, "R", a.nsub)}
    for c in ("D", "G", "Dc", "Gc"):
        groups[c] = load_group(a.synth, c, a.nsub)
    out = dict(N={k: len(v) for k, v in groups.items()}, scans={k: [r["scan"] for r in v] for k, v in groups.items()}, nsub=a.nsub)
    med = {}
    for k, recs in groups.items():
        med[k] = {}
        for key, _ in FRAME_KEYS:
            v = np.concatenate([[x[key] for x in r["frames"] if x.get(key) is not None] for r in recs]) if recs else np.array([])
            med[k][key] = None if len(v) == 0 else dict(median=float(np.nanmedian(v)), p90=float(np.nanpercentile(v, 90)), n_frames=int(len(v)))
        for key, _ in SCAN_KEYS:
            v = [_get(r, key) for r in recs]
            v = [x for x in v if x is not None]
            med[k][key] = None if not v else dict(median=float(np.median(v)), min=float(np.min(v)), max=float(np.max(v)), n=len(v))
    out["medians"] = med
    out["per_real_scan"] = {r["scan"]: dict(summary=r["summary"], plane=r["plane"], steps=r["steps"]) for r in groups["real"]}
    ratios = {}
    pairs = [("real", "D"), ("real", "G"), ("real", "Gc"), ("D", "G"), ("Dc", "Gc"), ("D", "Dc")]
    for x, y in pairs:
        if not groups[x] or not groups[y]:
            continue
        ratios[f"{x}/{y}"] = {}
        for key, _ in FRAME_KEYS:
            A = [[f[key] for f in r["frames"] if f.get(key) is not None] for r in groups[x]]
            B = [[f[key] for f in r["frames"] if f.get(key) is not None] for r in groups[y]]
            if all(len(g) for g in A) and all(len(g) for g in B):
                ratios[f"{x}/{y}"][key] = boot_ratio(A, B)
        for key, _ in SCAN_KEYS:
            if key.startswith("steps.") or "growth_slope" in key:       # frame-rate dependent / signed: medians only, no ratio
                continue
            ratios[f"{x}/{y}"][key] = boot_ratio_scans([_get(r, key) for r in groups[x]], [_get(r, key) for r in groups[y]]) \
                if all(_get(r, key) is not None for r in groups[x] + groups[y]) else None
    out["ratios"] = ratios
    out["excess_over_G_quadrature"] = {k: {key: (None if med[k].get(key) is None or med["G"].get(key) is None else
                                                float(np.sqrt(max(med[k][key]["median"] ** 2 - med["G"][key]["median"] ** 2, 0))))
                                           for key in ("t_mm", "r_deg", "t_lat_mm", "t_vert_mm")} for k in ("real", "D", "Dc")}
    Path(a.out).write_text(json.dumps(out, indent=1))
    lines = [f"N scans: {out['N']}  (nsub={a.nsub})", "", "| statistic | real | synth D (drift, noisy) | synth G (GT poses, noisy) | synth Dc | synth Gc | real/D [95% CI] | real/G [95% CI] | D/G |", "|---|---|---|---|---|---|---|---|---|"]
    for key, name in FRAME_KEYS + SCAN_KEYS:
        def m(g):
            v = med[g].get(key)
            return "n/a" if v is None else f"{v['median']:.3g}"
        def rr(p):
            v = ratios.get(p, {}).get(key)
            return "n/a" if not v else f"{v['ratio']:.2f} [{v['ci95'][0]:.2f}, {v['ci95'][1]:.2f}]"
        dg = ratios.get("D/G", {}).get(key)
        lines.append(f"| {name} | {m('real')} | {m('D')} | {m('G')} | {m('Dc')} | {m('Gc')} | {rr('real/D')} | {rr('real/G')} | {'n/a' if not dg else format(dg['ratio'], '.2f')} |")
    Path(a.out).with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("scans", nargs="*")
    r.add_argument("--list", default=None, help="c1-style list: <set>\\t<scan dir>")
    r.add_argument("--cond", required=True, choices=["R", "D", "G", "Dc", "Gc"])
    r.add_argument("--out", required=True)
    r.add_argument("--nsub", type=int, default=24)
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--nshards", type=int, default=1)
    r.add_argument("--force", action="store_true")
    g = sp.add_parser("agg")
    g.add_argument("--real", required=True)
    g.add_argument("--synth", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--nsub", type=int, default=24)
    a = ap.parse_args(argv)
    {"run": cmd_run, "agg": cmd_agg}[a.cmd](a)


if __name__ == "__main__":
    main()
