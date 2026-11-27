"""Thesis figure: SAM 3D extent matching, long-axis cross-section of the kiwi (scan 212836), raw vs extent-matched.

    PYTHONPATH=. pipeline/.venv/bin/python pipeline/eval/sam3d_cross_section_fig.py [out.png]
"""
from __future__ import annotations

import json
import sys

import numpy as np
import open3d as o3d
from scipy import ndimage

from pipeline.eval.hybrid_shape import CELL, ML, ROOT, grids, volumes
from pipeline.eval.underside_eval import load_real

SCAN, ITEM, FRAME = "20261017_213105_scan", "kiwi", "000000"   # median-volume frame
BAND = 0.004                                                   # m: LiDAR points within this of the section plane are drawn


def build(it):
    plane = it["plane"]
    u, v = plane.basis()
    to_t = lambda X: np.stack([X @ u, X @ v, plane.height(X)], 1)
    sub = it["mesh"]
    lidar = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(to_t(np.asarray(sub.vertices))), sub.triangles)
    sdir = ROOT / "results" / "sam3d_real" / SCAN
    ext = {r["frame"]: r["ext_scale_rel"] for r in json.load(open(sdir / "rows.json"))
           if r["item"] == ITEM and r["mode"] == "pm" and r.get("status") == "ok"}[FRAME]
    m0 = o3d.io.read_triangle_mesh(str(sdir / f"{SCAN}__{ITEM}__f{FRAME}__aligned_pm.ply"))
    V = to_t(np.asarray(m0.vertices))
    out = {}
    for var, s in (("raw", 1.0), ("matched", ext)):
        Vs = (V - V.mean(0)) * s + V.mean(0)
        Vs[:, 2] -= Vs[:, 2].min()                              # rest on the table
        sam = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(Vs), m0.triangles)
        lt, st, sb = grids(lidar, sam)
        res, top, bot, env = volumes(lt, st, sb)
        out[var] = dict(lt=lt, st=st, sb=sb, env=env, vol=res["hybrid"], envv=res["envelope"], whole=res["sam_whole"])
    # LiDAR points in the same raster frame (grids() origin = min of lidar+sam vertices - pad, recomputed per variant)
    return out, to_t(it["pts"]), lidar, m0, V, ext


def main(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    it = next(i for i in load_real() if i["scan"] == SCAN and i["name"] == ITEM)
    data, P, lidar, m0, V, ext = build(it)

    # long axis of the footprint (PCA of the raw-variant envelope footprint), fixed for both panels
    ij = np.argwhere(data["raw"]["env"] > 0)
    c = ij.mean(0)
    ev, evec = np.linalg.eigh(np.cov((ij - c).T))
    ax_ = evec[:, -1]
    # raster origin per variant differs; recover world xy of the axis via the lidar-mesh footprint instead
    sam_vs = {"raw": 1.0, "matched": ext}
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11, 4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.1, 1.5])
    a3 = fig.add_subplot(gs[0], projection="3d")
    a_raw = fig.add_subplot(gs[1])
    # panel a: extent-matched SAM 3D mesh over LiDAR points, table-frame cm, centred on the mesh footprint
    Vs = _sam_v(V, ext); Vs[:, 2] -= Vs[:, 2].min()
    c0 = Vs[:, :2].mean(0)
    Vc = Vs * 100; Vc[:, :2] -= c0 * 100
    Pc = P * 100; Pc[:, :2] -= c0 * 100
    Pc = Pc[np.random.default_rng(0).permutation(len(Pc))[:4000]]
    tri = np.asarray(m0.triangles)
    a3.add_collection3d(Poly3DCollection(Vc[tri], facecolor="#e76f51", edgecolor="none", alpha=.35))
    a3.scatter(*Pc.T, s=.6, c="#1f4fd8", alpha=.6, depthshade=False)
    r = max(np.ptp(Vc[:, :2], 0).max(), np.ptp(Pc[:, :2], 0).max()) / 2 * 1.3
    a3.add_collection3d(Poly3DCollection([[(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)]], facecolor="gray", alpha=.25))
    a3.set_xlim(-r, r); a3.set_ylim(-r, r); a3.set_zlim(0, 1.2 * r)
    a3.set_box_aspect((1, 1, .6)); a3.view_init(elev=25, azim=-60)
    a3.text2D(.02, .95, "a)", transform=a3.transAxes, fontsize=11, weight="bold")
    for a, var in ((a_raw, "matched"),):
        d = data[var]
        foot = np.argwhere(d["env"] > 0)
        cc = foot.mean(0)
        s = np.arange(-120, 121)
        Pq = cc[None] + s[:, None] * ax_[None]
        samp = lambda G: ndimage.map_coordinates(np.nan_to_num(G, nan=-9), Pq.T, order=0, cval=-9)
        x = s * CELL * 100
        E, ST, SB = samp(d["env"]) * 100, samp(d["st"]) * 100, samp(d["sb"]) * 100
        ok = E > 0
        okm = (ST > -900) & (SB > -900)
        ST, SB = np.where(okm, ST, np.nan), np.where(okm, np.maximum(SB, 0), np.nan)
        a.fill_between(x, 0, np.where(ok, E, np.nan), color="#d9d9d9", label="TSDF envelope (fill-down)")
        a.fill_between(x, SB, ST, color="#2a9d8f", alpha=.75, label="Solid volume (SAM 3D)")
        a.plot(x, ST, color="#e76f51", lw=1.8, label="SAM 3D contour")
        a.plot(x, SB, color="#e76f51", lw=1.8)
        # LiDAR points: project onto section plane, keep those within BAND of it. World xy of raster cell (i,j) = lo + (i+.5)*CELL
        vs = np.vstack([np.asarray(lidar.vertices), _sam_v(V, sam_vs[var])])
        lo = vs[:, :2].min(0) - 0.01
        xy0 = lo + (cc + .5) * CELL
        t = (P[:, :2] - xy0) @ ax_
        perp = np.abs((P[:, :2] - xy0) @ np.array([-ax_[1], ax_[0]]))
        k = perp < BAND
        a.plot(t[k] * 100, P[k, 2] * 100, "k.", ms=3, label="LiDAR points")
        a.axhline(0, color="k", lw=1.5, label="Table plane")
        a.set_aspect("equal"); a.set_xlabel("Position along long axis (cm)")
        a.text(.02, .93, "b)", transform=a.transAxes, fontsize=11, weight="bold")
    a_raw.set_ylabel("Height above table (cm)")
    h, l = a_raw.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, dpi=200)
    print("saved", path, {v: round(data[v]["whole"], 1) for v in data})


def _sam_v(V, s):
    Vs = (V - V.mean(0)) * s + V.mean(0)
    return Vs


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "results" / "underside" / "fig_sam3d_cross_section.png"))
