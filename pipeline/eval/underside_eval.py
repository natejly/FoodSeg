"""Compare hidden-underside volume completions (pipeline/foodscan/underside.py) on analytic synthetic items with
known volume and on the two real meals. Writes results/underside/{metrics.md,metrics.json,fig_*.png}.

    pipeline/.venv/bin/python -m pipeline.eval.underside_eval

Synthetic: no Blender scans are on disk, so items are analytic (clipped ellipsoids / height-field piles) with exact
volumes; the visible surface is what an orbit at 30-70 deg elevation sees (front-facing, > 6 mm above the table, as in
the real scans), thickened by TSDF-style outward inflation + 1 mm noise. Real: lift.npz labels + a re-fused mesh.
A "sam3d" row is read from results/underside/sam3d.json ({"synth": {...}, "<scan>/<item>": ml}) if it exists.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import open3d as o3d

from pipeline.foodscan import underside as U
from pipeline.foodscan.volume import (Plane, crop_mesh_by_label, fit_support_plane_info, label_mesh_vertices,
                                      mesh_prism_volume, _fill_nan_inside_footprint)

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "underside"
PLANE = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
METHODS = ["envelope", "env/1.18", "env/1.28", "adaptive", "mirror", "slice", "ellipsoid_rest", "ellipsoid_clip",
           "ellipsoid_clip-0.75", "ellipsoid_clip-1.5",
           "hull_proj"]

# ----------------------------------------------------------------------------- synthetic


def _cap(a, b, c, z0):
    t = np.clip(-z0 / c, -1, 1)
    return a * b * c * np.pi * (2 / 3 - t + t ** 3 / 3) * 1e6


def _observe_ellipsoid(a, b, c, z0, yaw, infl, rng, hmin=0.006):
    n = 120000
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    p = d * [a, b, c]
    nrm = d / [a, b, c]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    p[:, 2] += z0
    R = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    p, nrm = p @ R.T, nrm @ R.T
    return p, nrm


def _observe_pile(rng, infl):
    ax, ay = rng.uniform(0.04, 0.07), rng.uniform(0.03, 0.06)
    H, pw = rng.uniform(0.02, 0.04), rng.uniform(0.4, 0.9)
    ph = rng.uniform(0, 6.28, 3)

    def z(x, y):
        rho2 = (x / ax) ** 2 + (y / ay) ** 2
        base = H * np.clip(1 - rho2, 0, None) ** pw
        return base * (1 + 0.18 * np.sin(x * 190 + ph[0]) * np.sin(y * 170 + ph[1])) * (rho2 < 1)

    g = np.arange(-0.08, 0.08, 0.0004)
    X, Y = np.meshgrid(g, g, indexing="ij")
    Z = z(X, Y)
    truth = Z.sum() * 0.0004 ** 2 * 1e6
    m = Z > 0.0005
    gx, gy = np.gradient(Z, 0.0004)
    nrm = np.stack([-gx, -gy, np.ones_like(Z)], -1)[m]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    p = np.stack([X, Y, Z], -1)[m]
    return p, nrm, truth


def make_scene(cls: str, rng, infl=0.0015, noise=0.001) -> tuple[np.ndarray, float, dict]:
    """(visible points inflated + noisy, true volume mL, params)."""
    if cls == "round":
        if rng.random() < 0.5:
            a = b = c = rng.uniform(0.015, 0.030)
        else:
            a = b = rng.uniform(0.022, 0.035); c = a * rng.uniform(0.6, 0.9)
        z0 = c
    elif cls == "elongated":
        a, b = rng.uniform(0.045, 0.07), rng.uniform(0.018, 0.028); c = b * rng.uniform(0.9, 1.1)
        z0 = c if rng.random() < 0.5 else c * rng.uniform(0.0, 0.4)       # lying ellipsoid or flat-bottomed half
    elif cls == "flat":
        a = b = rng.uniform(0.035, 0.05); c = rng.uniform(0.012, 0.022); z0 = c * rng.uniform(0.5, 0.8)
        b *= rng.uniform(0.8, 1.0)
    elif cls == "pile":
        p, nrm, truth = _observe_pile(rng, infl)
        return _finish(p, nrm, truth, infl, noise, rng, {"cls": cls})
    p, nrm = _observe_ellipsoid(a, b, c, z0, rng.uniform(0, 3.14), infl, rng)
    keep = p[:, 2] >= 0
    return _finish(p[keep], nrm[keep], _cap(a, b, c, z0), infl, noise, rng,
                   {"cls": cls, "abc_mm": [round(1e3 * x, 1) for x in (a, b, c)], "z0_over_c": round(z0 / c, 2)})


def _finish(p, nrm, truth, infl, noise, rng, info, hmin=0.006):
    az = np.deg2rad(np.arange(0, 360, 30))
    el = np.deg2rad([30, 50, 70])
    cams = np.array([[np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)] for a in az for e in el])
    vis = ((nrm @ cams.T) > 0.05).any(1) & (p[:, 2] > hmin)
    p, nrm = p[vis], nrm[vis]
    p = p + nrm * (infl + rng.normal(0, noise, (len(p), 1)))
    k = np.floor(p / 0.0015).astype(np.int64)                      # TSDF-like point spacing
    _, i = np.unique(k, axis=0, return_index=True)
    return p[i], truth, info


def envelope_hm(pts: np.ndarray, cell: float = 0.001) -> float:
    """Max-height-per-cell envelope (synthetic stand-in for the mesh prism)."""
    ij = np.floor((pts[:, :2] - pts[:, :2].min(0)) / cell).astype(int)
    g = np.full(ij.max(0) + 1, np.nan)
    flat = ij[:, 0] * g.shape[1] + ij[:, 1]
    order = np.argsort(pts[:, 2])
    gf = g.ravel()
    gf[flat[order]] = pts[order, 2]
    g = _fill_nan_inside_footprint(gf.reshape(g.shape))
    return float(np.nansum(g) * cell * cell * 1e6)


def run_synth(n_per=8, infls=(0.0, 0.0015, 0.003), seed=0):
    rows = []
    for cls in ("round", "elongated", "flat", "pile"):
        for k in range(n_per):
            for infl in infls:
                rng = np.random.default_rng(seed + 1000 * hash(cls) % 9973 + k)   # same shape across inflations
                rng = np.random.default_rng([seed, k, ["round", "elongated", "flat", "pile"].index(cls)])
                pts, truth, info = make_scene(cls, rng, infl=infl)
                res = U.all_methods(envelope_hm(pts), pts, PLANE)
                rows.append({"cls": cls, "k": k, "infl_mm": infl * 1e3, "truth": truth, **info,
                             **{m: res[m] for m in METHODS}})
    return rows


# ----------------------------------------------------------------------------- real

REAL = {"20261017_213105_scan": {1: "sweet potato", 2: "kiwi"}, "20261017_212836_scan": {1: "kiwi", 2: "sweet potato"}}
# truth: kiwi 95 g at 1.00-1.05 g/mL; sweet potato 270 g (confirmed) at 1.04-1.10 g/mL
TRUTH = {"kiwi": (95 / 1.05, 95 / 1.0), "sweet potato": (270 / 1.10, 270 / 1.04)}
ERODE_MM = (0.0, 1.5, 3.0)
CACHE = Path("/tmp/underside_cache")


def _mesh(scan: str):
    f = CACHE / f"{scan}.ply"
    if not f.exists():
        from pipeline.foodscan.fuse import fuse
        from pipeline.foodscan.loader import Scan
        CACHE.mkdir(exist_ok=True, parents=True)
        mesh, _ = fuse(Scan(ROOT / "data" / "scans" / scan), voxel=0.0015, stride=2)
        o3d.io.write_triangle_mesh(str(f), mesh)
    return o3d.io.read_triangle_mesh(str(f))


def load_real():
    items = []
    for scan, ids in REAL.items():
        z = np.load(ROOT / "results" / "real_meals" / scan / "lift.npz")
        xyz, nrm, lab = z["xyz"].astype(float), z["normals"].astype(float), z["lift_label"]
        plane, _ = fit_support_plane_info(xyz, up_hint=np.array([0, 1.0, 0]))
        mesh = _mesh(scan)
        vl = label_mesh_vertices(mesh, xyz, lab, radius=0.003)
        for iid, name in ids.items():
            m = (lab == iid) & (plane.height(xyz) > 0.001)
            pts, nr = xyz[m], nrm[m]
            if np.mean(np.sum(nr * (pts - pts.mean(0)), 1)) < 0:
                nr = -nr                                              # make normals point outward
            sub, _ = crop_mesh_by_label(mesh, vl, iid, pts)
            sub.compute_vertex_normals()
            v, vn = np.asarray(sub.vertices), np.asarray(sub.vertex_normals)
            if np.mean(np.sum(vn * (v - v.mean(0)), 1)) < 0:
                vn = -vn
            items.append({"scan": scan, "name": name, "pts": pts, "nrm": nr, "mesh": sub, "v": v, "vn": vn, "plane": plane})
    return items


def eroded(it, d):
    pts = it["pts"] - it["nrm"] * d
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(it["v"] - it["vn"] * d), it["mesh"].triangles)
    keep = it["plane"].height(pts) > 0.001
    return pts[keep], mesh_prism_volume(m, it["plane"])


def run_real(items):
    out = []
    for it in items:
        r = {"scan": it["scan"], "name": it["name"], "n_points": len(it["pts"])}
        for d in ERODE_MM:
            pts, env = eroded(it, d * 1e-3)
            r[f"erode_{d}"] = U.all_methods(env, pts, it["plane"])
        out.append(r)
    return out


def figure(it, res, path):
    pts, plane = it["pts"], it["plane"]
    h = plane.height(pts)
    uv = plane.project_2d(pts)
    c0 = uv.mean(0)
    w, V = np.linalg.eigh(np.cov((uv - c0).T))
    ax_major = (uv - c0) @ V[:, 1]
    prof = U.height_profile(pts, plane)
    b, s, Amax = U._key(prof)
    hs = prof["h"][s]
    e_rest, e_clip = U.ellipsoid_fit(pts, plane, "rest"), U.ellipsoid_fit(pts, plane, "clip")
    fig, axs = plt.subplots(1, 3, figsize=(17, 5))
    a = axs[0]
    a.scatter(ax_major * 1e3, h * 1e3, s=2, c="0.5", label="visible points")
    a.scatter(ax_major * 1e3, (2 * hs - h) * 1e3, s=1, c="tab:green", alpha=0.25, label="mirror about max-width")
    a.axhline(0, c="k", lw=2, label="table")
    a.axhline(hs * 1e3, c="tab:green", ls=":", lw=1)
    from scipy.spatial import ConvexHull
    q = np.c_[np.r_[ax_major, ax_major], np.r_[h, np.zeros_like(h)]]
    hv = ConvexHull(q).vertices
    hv = np.r_[hv, hv[0]]
    a.plot(q[hv, 0] * 1e3, q[hv, 1] * 1e3, c="tab:purple", lw=1.5, label=f"hull+projection {res['hull_proj']:.0f} mL")
    tt = np.linspace(0, 2 * np.pi, 200)
    for e, col, nm in ((e_rest, "tab:red", "ellipsoid_rest"), (e_clip, "tab:orange", "ellipsoid_clip")):
        th = e["theta"]
        # section through the centre along the principal axis of the fit (a is the x_r semi-axis)
        cc = (np.array(e["c_xy"]) - c0) @ V[:, 1]
        sx = max(e["a"], e["b"]) if abs(np.dot([np.cos(th), np.sin(th)], V[:, 1])) < 0.7 else e["a"]
        sx = e["a"] if abs(np.dot([np.cos(th), np.sin(th)], V[:, 1])) >= 0.7 else e["b"]
        X, Z = cc + sx * np.cos(tt), e["z0"] + e["c"] * np.sin(tt)
        okz = Z >= 0
        a.plot(X[okz] * 1e3, Z[okz] * 1e3, c=col, lw=1.5, label=f"{nm} {res[nm]:.0f} mL")
    a.set_aspect("equal"); a.set_xlabel("major axis (mm)"); a.set_ylabel("height (mm)")
    a.set_title(f"{it['name']} ({it['scan'][-13:-5]}) side view"); a.legend(fontsize=7)
    a = axs[1]
    sc = a.scatter((uv[:, 0] - c0[0]) * 1e3, (uv[:, 1] - c0[1]) * 1e3, c=h * 1e3, s=2, cmap="viridis")
    a.set_aspect("equal"); a.set_title("top view (colour = height, mm)"); plt.colorbar(sc, ax=a, shrink=0.7)
    a = axs[2]
    a.plot(prof["h"] * 1e3, prof["A_env"] * 1e6 / 100, c="0.4", label=f"envelope A_env  ({res['envelope']:.0f} mL)")
    a.plot(prof["h"][prof["valid"]] * 1e3, prof["A_slab"][prof["valid"]] * 1e6 / 100, "k.", label="observed ring area")
    for mode, col, nm in (("slice", "tab:blue", "slice"), ("mirror", "tab:green", "mirror")):
        hh, A = U._area_fn(prof, b, s, mode)
        a.plot(hh * 1e3, A * 1e6 / 100, c=col, label=f"{nm} {res[nm]:.0f} mL")
    a.axhline(0, c="k", lw=0); a.set_xlabel("height (mm)"); a.set_ylabel("cross-section (cm^2)")
    a.set_title(f"area profile; adaptive {res['adaptive']:.0f} mL"); a.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


# ----------------------------------------------------------------------------- report


def fmt_pct(v, t):
    return f"{100 * (v / t - 1):+.0f}%"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = run_synth()
    real_items = load_real()
    real = run_real(real_items)
    for it, r in zip(real_items, real):
        figure(it, r["erode_0.0"], OUT / f"fig_{it['name'].replace(' ', '_')}_{it['scan'][:15]}.png")
    sam = {}
    if (OUT / "sam3d.json").exists():
        sam = json.loads((OUT / "sam3d.json").read_text())

    L = ["# Underside completion: metrics", "",
         "Generated by `pipeline/eval/underside_eval.py`. Volumes in mL. Methods: `pipeline/foodscan/underside.py`.", ""]
    L += ["## Synthetic (analytic items, known volume; 1 mm noise, 8 items per class and inflation level)", "",
          "Mean absolute % volume error (signed mean bias in brackets), at two TSDF outward-inflation levels "
          "(truth is the un-inflated shape).", ""]
    for infl in (1.5, 0.0):
        nom = [r for r in rows if r["infl_mm"] == infl]
        L += [f"**Inflation {infl} mm**", "", "| method | " + " | ".join(["round", "elongated", "flat", "pile", "all"]) + " |",
              "|---|---|---|---|---|---|"]
        for m in METHODS:
            cells = []
            for cls in ("round", "elongated", "flat", "pile", None):
                rr = [r for r in nom if cls is None or r["cls"] == cls]
                e = np.array([100 * (r[m] / r["truth"] - 1) for r in rr])
                cells.append(f"{np.abs(e).mean():.1f} ({e.mean():+.1f})")
            L.append(f"| {m} | " + " | ".join(cells) + " |")
        L += ["| sam3d | pending | | | | |", ""]
    L += ["", "### Sensitivity to TSDF inflation (mean abs % error over all classes)", "",
          "| method | 0 mm | 1.5 mm | 3 mm |", "|---|---|---|---|"]
    for m in METHODS:
        c = []
        for infl in (0.0, 1.5, 3.0):
            rr = [r for r in rows if r["infl_mm"] == infl]
            c.append(f"{np.mean([abs(100 * (r[m] / r['truth'] - 1)) for r in rr]):.1f}")
        L.append(f"| {m} | " + " | ".join(c) + " |")
    L += ["", "## Real scans", "",
          "Truth: kiwi 95 g at 1.00-1.05 g/mL = 90.5-95.0 mL (mid 92.7); sweet potato 270 g (confirmed) at "
          "1.04-1.10 g/mL = 245.5-259.6 mL (mid 252.5). % errors are against the midpoint; `*` = inside the range. "
          "Erosion moves points and mesh inward along the surface normal (undoes TSDF fattening / label margin).", ""]
    names = [f"{r['name']} {r['scan'][9:15]}" for r in real]
    L += ["| method | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for m in METHODS:
        cells = []
        for r in real:
            lo, hi = TRUTH[r["name"]]
            mid = (lo + hi) / 2
            v = r["erode_0.0"][m]
            cells.append(f"{v:.0f} ({fmt_pct(v, mid)}){'*' if lo <= v <= hi else ''}")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    row = []
    for r in real:
        v = sam.get(f"{r['scan']}/{r['name']}")
        row.append("pending" if v is None else f"{v:.0f}")
    L.append("| sam3d | " + " | ".join(row) + " |")
    L += ["", "### Real-scan sensitivity to inward erosion (volume at 0 / 1.5 / 3 mm; % vs midpoint at 3 mm)", "",
          "| method | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for m in METHODS:
        cells = []
        for r in real:
            mid = sum(TRUTH[r["name"]]) / 2
            vs = [r[f"erode_{d}"][m] for d in ERODE_MM]
            cells.append(" / ".join(f"{v:.0f}" for v in vs) + f" ({fmt_pct(vs[2], mid)})")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L += ["", "Points of the item within 5 / 10 mm of the table (grazing-view coverage): " + "; ".join(
        f"{n}: {int((it['plane'].height(it['pts']) < 0.005).sum())} / {int((it['plane'].height(it['pts']) < 0.01).sum())}"
        for n, it in zip(names, real_items)) + ".", ""]
    (OUT / "metrics.md").write_text("\n".join(L))
    (OUT / "metrics.json").write_text(json.dumps({"synthetic": rows, "real": real}, indent=1, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
