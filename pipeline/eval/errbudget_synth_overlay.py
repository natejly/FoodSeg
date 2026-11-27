"""Overlay PNGs for worst synth items (cluster): top-down GT height map (all food, item outlined) vs fused-cloud height map of the item,
plus a vertical slab through the item centroid (GT surface samples by label vs fused points).

    python -m eval.errbudget_synth_overlay ROOT SYNTH_SCENES_GLOB OUT scene:id [scene:id ...]

ROOT = a result root (scans/<scene>/{result.json,lift.npz}); SCENES_GLOB = dir holding the scene dirs of the dataset (gt/points.npz). The GT is moved into the
pipeline frame with the root's reg_R/reg_t, heights are above the GT container-top support (prep.gt_support).
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from eval.sam3d_synth_prep import gt_support  # noqa: E402
from foodscan.volume import Plane  # noqa: E402

C = 0.002


def hm(U, V, H, u0, v0, shape, reduce=np.maximum):
    g = np.full(shape, np.nan)
    i, j = np.floor((U - u0) / C).astype(int), np.floor((V - v0) / C).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < shape[0]) & (j < shape[1])
    t = np.full(shape, -np.inf)
    np.maximum.at(t, (i[ok], j[ok]), H[ok])
    g[np.isfinite(t)] = t[np.isfinite(t)]
    return g


def one(root: Path, sdroot: Path, scene: str, iid: int, out: Path) -> None:
    res = json.loads((root / "scans" / scene / "result.json").read_text())
    lz = np.load(root / "scans" / scene / "lift.npz")
    sd = next(sdroot.glob(f"*/scans/{scene}")) if not (sdroot / scene).exists() else sdroot / scene
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"])
    R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    sup = gt_support(sd, pl, (R, t))
    z = np.load(sd / "gt/points.npz")
    X, L = (z["xyz"].astype(float) - t) @ R, z["label"].astype(int)
    f = (L > 0) & (L < 252)
    X, L = X[f], L[f]
    HG = pl.height(X) - sup.height_at(X)
    P, lab = lz["xyz"], lz["lift_label"].astype(int)
    HP = pl.height(P) - sup.height_at(P)
    ub, vb = pl.basis()
    own = L == iid
    c = np.c_[X[own] @ ub, X[own] @ vb]
    ctr = c.mean(0)
    half = max(0.06, 0.6 * np.ptp(c, 0).max())
    u0, v0 = ctr - half
    n = int(2 * half / C)
    sh = (n, n)
    gu, gv = X @ ub, X @ vb
    pu, pv = P @ ub, P @ vb
    gall = hm(gu, gv, HG, u0, v0, sh)
    gown = hm(gu[own], gv[own], HG[own], u0, v0, sh)
    fown = hm(pu[lab == iid], pv[lab == iid], HP[lab == iid], u0, v0, sh)
    fall = hm(pu[(lab > 0) & (lab < 252)], pv[(lab > 0) & (lab < 252)], HP[(lab > 0) & (lab < 252)], u0, v0, sh)
    vmax = np.nanmax(gall) * 1e3 if np.isfinite(gall).any() else 40
    fig, ax = plt.subplots(1, 4, figsize=(17, 4.4))
    for a, g, ttl in ((ax[0], gall, "GT top, all food (mm)"), (ax[1], gown, f"GT top, item {iid} only"), (ax[2], fown, "fused cloud labelled item (mm)")):
        im = a.imshow((g * 1e3).T, origin="lower", vmin=0, vmax=vmax, cmap="viridis")
        a.set_title(ttl, fontsize=9)
        a.axis("off")
    d = (fown - gown) * 1e3
    im2 = ax[3].imshow(d.T, origin="lower", vmin=-15, vmax=15, cmap="coolwarm")
    ax[3].set_title("fused item top - GT item top (mm); NaN where one is missing", fontsize=8)
    ax[3].axis("off")
    # slab through centroid along u
    s = np.abs(gv - ctr[1]) < 0.003
    sp = np.abs(pv - ctr[1]) < 0.003
    ins = fig.add_axes([0.0, -0.32, 1.0, 0.3])
    ins.scatter(gu[s & ~own] - ctr[0], HG[s & ~own] * 1e3, s=1, c="0.6", label="GT other food")
    ins.scatter(gu[s & own] - ctr[0], HG[s & own] * 1e3, s=1, c="tab:blue", label="GT item")
    ins.scatter(pu[sp & (lab == iid)] - ctr[0], HP[sp & (lab == iid)] * 1e3, s=1, c="tab:red", label="fused, labelled item")
    ins.scatter(pu[sp & (lab != iid) & (lab > 0) & (lab < 252)] - ctr[0], HP[sp & (lab != iid) & (lab > 0) & (lab < 252)] * 1e3, s=1, c="tab:orange", label="fused, other food")
    ins.set_xlim(-half, half)
    ins.set_ylim(-3, vmax + 5)
    ins.set_xlabel("u (m) through centroid, 6 mm slab; z = height above container support (mm)", fontsize=8)
    ins.legend(markerscale=6, fontsize=7, loc="upper right")
    it = next(q for q in res["items"] if q["id"] == iid)
    fig.suptitle(f"{scene} item {iid} {it['name']}   default est {it.get('ship_auto_ml', float('nan')):.1f} mL", fontsize=10)
    fig.savefig(out / f"{scene}_i{iid}.png", dpi=70, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    root, sdroot, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for s in sys.argv[4:]:
        sc, i = s.split(":")
        try:
            one(root, sdroot, sc, int(i), out)
            print("ok", s, flush=True)
        except Exception as e:                                                       # noqa: BLE001
            print("FAIL", s, e, flush=True)
