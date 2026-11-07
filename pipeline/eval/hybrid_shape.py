"""Hybrid shape completion: measured LiDAR top + SAM 3D underside, on a 1 mm XY raster in the table frame (z = height).

    PYTHONPATH=. pipeline/.venv/bin/python pipeline/eval/hybrid_shape.py      # real scans -> results/underside/hybrid*
    PYTHONPATH=. pipeline/.venv/bin/python pipeline/eval/hybrid_shape.py test  # synthetic sphere assert

Per cell: top = LiDAR top where observed (else SAM top), bottom = max(SAM bottom, 0), thickness = max(top-bottom, 0).
Footprint = LiDAR footprint (hole-filled) U SAM footprint. Cells with only LiDAR have no underside info -> bottom 0
(fill-down); cells with only SAM use SAM top and bottom. Variant (c) = LiDAR envelope minus sum max(SAM bottom, 0)
under the LiDAR footprint (SAM never adds area).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d
from scipy import ndimage

from pipeline.foodscan.volume import _fill_nan_inside_footprint

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "underside" / "hybrid"
CELL = 0.001
ML = 1e6


def raster(mesh, lo, shape, cell=CELL):
    """(top, bottom) height grids from first hit of vertical rays from above / below; NaN where no hit."""
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    xs = lo[0] + (np.arange(shape[0]) + .5) * cell
    ys = lo[1] + (np.arange(shape[1]) + .5) * cell
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    o = np.stack([X, Y, np.full_like(X, 5.0)], -1).astype(np.float32)
    top = 5.0 - sc.cast_rays(o3d.core.Tensor(np.concatenate([o, np.tile([0, 0, -1], (*X.shape, 1))], -1).astype(np.float32)))["t_hit"].numpy()
    o[..., 2] = -5.0
    bot = -5.0 + sc.cast_rays(o3d.core.Tensor(np.concatenate([o, np.tile([0, 0, 1], (*X.shape, 1))], -1).astype(np.float32)))["t_hit"].numpy()
    return np.where(np.isfinite(top), top, np.nan), np.where(np.isfinite(bot), bot, np.nan)


def grids(lidar, sam, cell=CELL, pad=0.01):
    vs = np.vstack([np.asarray(lidar.vertices), np.asarray(sam.vertices)])
    lo = vs[:, :2].min(0) - pad
    shape = tuple(np.ceil((vs[:, :2].max(0) + pad - lo) / cell).astype(int))
    lt, _ = raster(lidar, lo, shape, cell)
    st, sb = raster(sam, lo, shape, cell)
    return lt, st, sb


def volumes(lt, st, sb, dz=0.0, cell=CELL):
    """All volumes (mL) from rasters; SAM surfaces shifted by dz (m)."""
    st, sb = st + dz, sb + dz
    A = cell * cell
    lobs = ~np.isnan(lt)
    lfill = ndimage.binary_fill_holes(lobs)                        # LiDAR footprint incl. interior dropouts
    lt_f = _fill_nan_inside_footprint(lt, iters=50)
    lt_f = np.where(lfill & np.isnan(lt_f), np.nanmean(lt), lt_f)
    sam = ~np.isnan(st) & ~np.isnan(sb)
    top = np.where(lobs, lt, np.where(sam, st, np.where(lfill, lt_f, np.nan)))
    foot = lfill | sam
    bot = np.where(sam, np.maximum(sb, 0.0), 0.0)                  # LiDAR-only cells: no underside info -> table
    hyb = np.where(foot, np.maximum(top - bot, 0.0), 0.0)
    env = np.where(lfill, np.where(lobs, lt, lt_f), 0.0)
    under = np.where(lfill, np.minimum(np.where(sam, np.maximum(sb, 0.0), 0.0), env), 0.0)
    whole = np.where(sam, np.maximum(st - np.maximum(sb, 0.0), 0.0), 0.0)   # SAM alone, above the table
    return {"envelope": env.sum() * A * ML, "hybrid": hyb.sum() * A * ML, "underside_only": (env - under).sum() * A * ML,
            "sam_whole": whole.sum() * A * ML, "sam_only_cells_pct": float((sam & ~lfill).sum() / max(foot.sum(), 1) * 100),
            "lidar_only_cells_pct": float((lfill & ~sam).sum() / max(foot.sum(), 1) * 100)}, top, bot, env


def synthetic_sphere_check(r=0.025):
    """Sphere on a plane; LiDAR sees only the upper hemisphere, SAM is the full sphere."""
    s = o3d.geometry.TriangleMesh.create_sphere(r, 120)
    s.translate((0, 0, r))
    v, t = np.asarray(s.vertices), np.asarray(s.triangles)
    up = v[t][:, :, 2].mean(1) > r
    up_mesh = o3d.geometry.TriangleMesh(s.vertices, o3d.utility.Vector3iVector(t[up]))
    lt, st, sb = grids(up_mesh, s)
    res, *_ = volumes(lt, st, sb)
    truth = 4 / 3 * np.pi * r ** 3 * ML
    assert abs(res["hybrid"] / truth - 1) < 0.03, (res, truth)
    assert res["envelope"] > 1.15 * truth, (res, truth)           # fill-down overestimates (theory +25 %)
    return res, truth


def test_sphere():
    synthetic_sphere_check()


# ---------------------------------------------------------------- real scans
def load_sam(path, scale=1.0):
    m = o3d.io.read_triangle_mesh(str(path))
    v = np.asarray(m.vertices)
    return v, np.asarray(m.triangles), scale


def run():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from pipeline.eval.underside_eval import load_real
    OUT.mkdir(parents=True, exist_ok=True)
    rows, figdata = [], {}
    for it in load_real():
        scan, name, plane = it["scan"], it["name"], it["plane"]
        u, v = plane.basis()
        n = plane.normal
        to_t = lambda X: np.stack([X @ u, X @ v, plane.height(X)], 1)
        sub = it["mesh"]
        lidar = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(to_t(np.asarray(sub.vertices))), sub.triangles)
        sdir = ROOT / "results" / "sam3d_real" / scan
        ext = {r["frame"]: r["ext_scale_rel"] for r in json.load(open(sdir / "rows.json"))
               if r["item"] == name and r["mode"] == "pm" and r.get("status") == "ok"}
        for ply in sorted(sdir.glob(f"{scan}__{name.replace(' ', '_')}__f*__aligned_pm.ply")):
            fr = ply.stem.split("__f")[1].split("__")[0]
            m0 = o3d.io.read_triangle_mesh(str(ply))
            V = to_t(np.asarray(m0.vertices))
            r = {"scan": scan, "item": name, "frame": fr}
            for var, s in (("a", 1.0), ("b", ext[fr])):
                Vs = (V - V.mean(0)) * s + V.mean(0)
                Vs[:, 2] -= Vs[:, 2].min()                              # rest on the table
                sam = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(Vs), m0.triangles)
                lt, st, sb = grids(lidar, sam)
                res, top, bot, env = volumes(lt, st, sb)
                r[f"hybrid_{var}"] = res["hybrid"]; r[f"sam_whole_{var}"] = res["sam_whole"]
                r[f"sam_only_pct_{var}"] = res["sam_only_cells_pct"]
                r["envelope"] = res["envelope"]
                if var == "b":
                    r["underside_only_b"] = res["underside_only"]
                else:
                    r["underside_only_a"] = res["underside_only"]
                for d in (-0.002, 0.002):
                    rs, *_ = volumes(lt, st, sb, dz=d)
                    r[f"hybrid_{var}_dz{d * 1e3:+.0f}"] = rs["hybrid"]
                    r[f"underside_only_{var}_dz{d * 1e3:+.0f}"] = rs["underside_only"]
                figdata[(scan, name, fr, var)] = (top, bot, env, st, sb, lt)
            rows.append(r); print(r, flush=True)
    json.dump(rows, open(OUT / "rows.json", "w"), indent=1, default=float)
    # figures: per item, one panel per scan, long-axis section of the frame whose hybrid_a is the median
    for name in ("kiwi", "sweet potato"):
        scans = sorted({r["scan"] for r in rows if r["item"] == name})
        fig, axs = plt.subplots(len(scans), 2, figsize=(13, 3.6 * len(scans)), squeeze=False)
        for i, scan in enumerate(scans):
            rr = sorted([r for r in rows if r["scan"] == scan and r["item"] == name], key=lambda r: r["hybrid_a"])
            r = rr[len(rr) // 2]
            for j, var in enumerate("ab"):
                top, bot, env, st, sb, lt = figdata[(scan, name, r["frame"], var)]
                foot = env > 0
                ij = np.argwhere(foot)
                c = ij.mean(0); ev, evec = np.linalg.eigh(np.cov((ij - c).T)); ax_ = evec[:, -1]
                s = np.arange(-120, 121)
                P = c[None] + s[:, None] * ax_[None]
                samp = lambda G: ndimage.map_coordinates(np.nan_to_num(G, nan=-9), P.T, order=0, cval=-9)
                x = s * CELL * 100
                E, T, B, ST, SB = [samp(g) * 100 for g in (env, top, bot, st, sb)]   # cm
                ok = E > 0
                a = axs[i, j]
                a.fill_between(x, 0, np.where(ok, E, np.nan), color="#cccccc", label="fill-down (envelope)")
                a.fill_between(x, np.where(ok, B, np.nan), np.where(ok, np.maximum(T, B), np.nan), color="#3b9", alpha=.8, label="hybrid")
                a.plot(x, np.where(samp(lt) > -9, samp(lt) * 100, np.nan), "b-", lw=2, label="LiDAR top")
                a.plot(x, np.where(ST > -900, ST, np.nan), "r--", lw=1, label="SAM 3D top/bottom")
                a.plot(x, np.where(SB > -900, SB, np.nan), "r--", lw=1)
                a.axhline(0, color="k", lw=2, label="table")
                a.set_aspect("equal"); a.set_xlabel("along long axis (cm)"); a.set_ylabel("height (cm)")
                a.set_title(f"{scan[:15]} f{r['frame']} {'pointmap scale' if var == 'a' else 'extent-scaled'}: hybrid {r['hybrid_' + var]:.0f} mL, envelope {r['envelope']:.0f}", fontsize=9)
                if i == 0 and j == 0:
                    a.legend(fontsize=7)
        fig.suptitle(f"{name}: long-axis cross-section", fontsize=11); fig.tight_layout()
        fig.savefig(OUT / f"section_{name.replace(' ', '_')}.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        res, truth = synthetic_sphere_check()
        print(f"sphere truth {truth:.2f} mL  hybrid {res['hybrid']:.2f}  fill-down {res['envelope']:.2f}  ok")
    else:
        run()
