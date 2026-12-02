"""Where does the GT-vs-lift offset come from?  Per scene:
 * per frame: back-project noise-free depth (gt/depth_clean) and LiDAR depth (conf>=2) with the EXPORTED (drift-injected) pose, rigid-ICP to the GT
   cloud (all labels) -> frame transform (translation, rotation angle), residual.  If GT is right and the sensor/pose sim is the cause, the clean-depth
   frame cloud is a rigid copy of GT up to the pose drift (residual ~ 1 mm) and the transforms drift smoothly with frame index.
 * scene: fused LiDAR cloud (all frames) vs GT: translation / rigid / similarity (Umeyama on trimmed NN pairs) with residuals;
   per-GT-class translation (items, container 254, table 252) -> is the shift shared by dish and food?
 * also the lifted cloud (runs dir) translation, to compare with the fused cloud.
Run from pipeline/ with PYTHONPATH=.:  python ../scripts/bouchet/segb_anatomy_offset.py --scenes LIST --manifest M --runs RUNS --out PREFIX"""
import argparse
import csv
import json

import numpy as np
from scipy.spatial import cKDTree

from eval import segbench_score as SB
from foodscan.loader import Scan


def unproject(fr, depth, valid):
    w, h = fr.depth_size
    v, u = np.nonzero(valid)
    z = depth[v, u].astype(np.float64)
    K = fr.K_depth
    x = (u - K[0, 2]) / K[0, 0] * z
    y = (v - K[1, 2]) / K[1, 1] * z
    pc = np.c_[x, y, z]
    Tcw = fr.T_cw
    return pc @ Tcw[:3, :3].T + Tcw[:3, 3]


def kabsch(A, B, scale=False, w=None):
    """x' = s R x + t mapping A->B."""
    w = np.ones(len(A)) if w is None else w
    mu_a, mu_b = (A * w[:, None]).sum(0) / w.sum(), (B * w[:, None]).sum(0) / w.sum()
    Ac, Bc = A - mu_a, B - mu_b
    H = (Ac * w[:, None]).T @ Bc
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T
    s = (S * np.diag(D)).sum() / (w[:, None] * Ac ** 2).sum() if scale else 1.0
    t = mu_b - s * R @ mu_a
    return s, R, t


def icp(P, tree_g, gxyz, mode="rigid", iters=25, gate=0.02, trim=0.8):
    """Map cloud P onto GT.  mode: translation | rigid | similarity.  -> s, R, t, median residual after, n"""
    s, R, t = 1.0, np.eye(3), np.zeros(3)
    for _ in range(iters):
        Q = s * P @ R.T + t
        d, nn = tree_g.query(Q)
        m = d < gate
        if m.sum() < 100:
            break
        cut = np.quantile(d[m], trim)
        m &= d <= cut
        if mode == "translation":
            t = t + (gxyz[nn[m]] - Q[m]).mean(0)
        else:
            s, R, t = kabsch(P[m], gxyz[nn[m]], scale=(mode == "similarity"))
    Q = s * P @ R.T + t
    d, _ = tree_g.query(Q)
    return s, R, t, float(np.median(d[d < gate])) if (d < gate).any() else np.nan, int((d < gate).sum())


def angle(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


ap = argparse.ArgumentParser()
ap.add_argument("--scenes"); ap.add_argument("--manifest"); ap.add_argument("--runs"); ap.add_argument("--out")
ap.add_argument("--stride", type=int, default=1)
a = ap.parse_args()
man = SB.load_manifest(a.manifest)
frows, srows = [], []
rng = np.random.default_rng(0)
for s in SB.parse_scenes(a.scenes):
    sd = man[s]["scan_dir"]
    gt = SB.load_gt(sd, False)
    gx = gt["xyz"].astype(np.float64)
    gl = gt["label"]
    tg = cKDTree(gx)
    up = gt["xyz"][gl == 252]
    n_tab = np.linalg.svd(up - up.mean(0), full_matrices=False)[2][-1]
    if n_tab[2] < 0:
        n_tab = -n_tab
    scan = Scan(sd, poses="arkit")
    fused = {"lidar": [], "clean": []}
    for k, fr in enumerate(scan.frames[::a.stride]):
        dn = fr.masked_depth(min_conf=2)
        dc = np.fromfile(sd + "/gt/depth_clean/%06d.f32" % fr.index, dtype="<f4").reshape(fr.depth_size[1], fr.depth_size[0])
        for tag, dep in (("lidar", dn), ("clean", dc)):
            valid = np.isfinite(dep) & (dep > 0.15) & (dep < 3)
            P = unproject(fr, dep, valid)
            fused[tag].append(P)
            if len(P) > 6000:
                P = P[rng.choice(len(P), 6000, replace=False)]
            s_, R, t, res, n = icp(P, tg, gx, "rigid", trim=0.8)
            frows.append(dict(scene=s, frame=fr.index, depth=tag, tx=t[0] * 1000, ty=t[1] * 1000, tz=t[2] * 1000, t_norm_mm=np.linalg.norm(t) * 1000,
                              t_normal_mm=float(t @ n_tab) * 1000, rot_deg=angle(R), res_med_mm=res * 1000, n=n))
    for tag in ("lidar", "clean"):
        P = np.vstack(fused[tag])
        P = P[rng.choice(len(P), min(len(P), 150000), replace=False)]
        r = dict(scene=s, cloud="fused_" + tag)
        for mode in ("translation", "rigid", "similarity"):
            s_, R, t, res, n = icp(P, tg, gx, mode)
            r.update({mode + "_res_mm": res * 1000, mode + "_t_norm_mm": np.linalg.norm(t) * 1000, mode + "_rot_deg": angle(R), mode + "_scale": s_,
                      mode + "_t_normal_mm": float(t @ n_tab) * 1000})
            if mode == "translation":
                r.update(tx=t[0] * 1000, ty=t[1] * 1000, tz=t[2] * 1000)
        r0 = icp(P, tg, gx, "translation", iters=1, trim=1.0)
        d0 = tg.query(P)[0]
        r["res_unaligned_mm"] = float(np.median(d0[d0 < 0.02]) * 1000) if (d0 < 0.02).any() else np.nan
        srows.append(r)
        # per-GT-class translation (GT class -> fused cloud), shared by dish and food?
        if tag == "lidar":
            tp = cKDTree(P)
            cls = {}
            for name, m in (("items", (gl > 0) & (gl < 252)), ("container254", gl == 254), ("table252", gl == 252)):
                G = gx[m]
                if len(G) < 100:
                    continue
                G = G[rng.choice(len(G), min(len(G), 6000), replace=False)]
                sh = np.zeros(3)
                for _ in range(15):
                    dd, nn = tp.query(G + sh)
                    mm = dd < 0.02
                    if mm.sum() < 50:
                        break
                    sh = sh + (P[nn[mm]] - (G[mm] + sh)).mean(0)
                cls[name] = sh
            for name, sh in cls.items():
                srows.append(dict(scene=s, cloud="class_" + name, tx=-sh[0] * 1000, ty=-sh[1] * 1000, tz=-sh[2] * 1000,
                                  translation_t_normal_mm=-float(sh @ n_tab) * 1000, translation_t_norm_mm=np.linalg.norm(sh) * 1000))
    print(s, "done", flush=True)


def wcsv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)


wcsv(a.out + "_frames.csv", frows)
wcsv(a.out + "_scenes.csv", srows)
for tag in ("clean", "lidar"):
    f = [r for r in frows if r["depth"] == tag]
    print(tag, "per-frame rigid ICP: median |t| %.2f mm, median rot %.3f deg, median residual %.2f mm" % (
        np.median([r["t_norm_mm"] for r in f]), np.median([r["rot_deg"] for r in f]), np.median([r["res_med_mm"] for r in f])))
