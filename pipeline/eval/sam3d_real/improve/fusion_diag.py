"""Pose-drift / view-coverage diagnostics for fusion.py. python fusion_diag.py -> results/.../fusion/pose_diag.png + printed table"""
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import load_items
import fusion as F
items = load_items("base")
fig, ax = plt.subplots(2, len(items), figsize=(5 * len(items), 7))
for c, it in enumerate(items):
    iid = int(it.frames[0].d["item_id"]); fr = F.scan_frames(it.scan); pose = F.pose_check(it, fr, iid)
    idx = np.array([i for i, *_ in fr]); inm = np.array([pose[i]["inmask"] for i in idx]); T = [t for _, t, *_ in fr]
    cen = np.median(it.P, 0); el, az = [], []
    u2 = np.cross(it.n, [1, 0, 0]); u2 /= np.linalg.norm(u2); v2 = np.cross(it.n, u2)
    for t in T:
        v = t[:3, 3] - cen; h = v @ it.n; w = v - h * it.n
        el.append(np.degrees(np.arctan2(h, np.linalg.norm(w)))); az.append(np.degrees(np.arctan2(w @ v2, w @ u2)))
    el, az = np.array(el), np.array(az)
    ok = np.isfinite(inm); rho = np.corrcoef(idx[ok], inm[ok])[0, 1]
    print(f"{it.key}: frames {len(idx)} inmask mean {np.nanmean(inm):.3f} min {np.nanmin(inm):.3f} <.85: {(inm<.85).sum()} corr(idx,inmask) {rho:+.2f} "
          f"elev deg [{el.min():.0f},{np.median(el):.0f},{el.max():.0f}] azimuth hist(8 bins) {np.histogram(az, 8, (-180, 180))[0].tolist()}")
    ax[0, c].plot(idx, inm, ".", ms=3); ax[0, c].axhline(.85, c="r"); ax[0, c].set_title(it.key + " in-mask frac vs frame", fontsize=8)
    ax[1, c].scatter(az, el, c=idx, s=5); ax[1, c].set_title("camera azimuth/elevation (deg), colour=frame", fontsize=8)
F.OUT_FIG.mkdir(parents=True, exist_ok=True); fig.tight_layout(); fig.savefig(F.OUT_FIG / "pose_diag.png", dpi=70)
