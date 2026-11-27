"""Procedural shapes with exactly known volume for the hull-excess estimator (fit set F, held-out set H) plus the 18 stock analytic shapes.

    python -m eval.hull_analytic OUT --sets F,H,S18 --variants default,dAC,dC [--sigma 2 | --sigma 5c] [--shard K --nshards N]

Families (cm; lathe or superellipsoid meshes resting on z = 0; volume = tessellation volume): ellipsoid, loaf (superellipsoid), dome (spherical cap),
frustum, mushroom (cap overhanging a narrow stem), rounded cylinder (filleted bottom edge), bun (narrow base, wide shoulder). F uses seeds 0..N-1,
H seeds 1000..; both scaled into 15-1200 mL. S18 = eval.errbudget_floor_render.analytic_shapes (never used for fitting).
Variants: default | AC / C (shell model only) | dAC / dC (+ feature dump) | gAC.. fAC.. rAC.. (hull-excess estimators), as scripts/bouchet/hull_run.sbatch.
One JSON per (shape, sigma): variants add to it, finished variants are skipped.
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import time
import traceback
from pathlib import Path

import numpy as np
import open3d as o3d

from eval.errbudget_floor_render import analytic_shapes, place, tess_volume_ml

FAMILIES = ["ellipsoid", "loaf", "dome", "frustum", "mushroom", "roundcyl", "bun"]
VARIANTS = {"default": {"carve_legacy": True}}   # pinned: predates the carve-stack default change
_B = {"A": {"carve_view_stride": 1}, "C": {"carve_shell_model": True}}
for tag in ("AC", "C"):
    base = {"carve_legacy": True, **{k: v for ch in tag for k, v in _B[ch].items()}}
    VARIANTS[tag] = base
    VARIANTS["d" + tag] = {**base, "carve_hidden_model": "dump"}
    for p, kind in (("g", "geom"), ("f", "frac"), ("r", "reg")):
        VARIANTS[p + tag] = {**base, "carve_hidden_model": kind}


def lathe(z, r, nang=96):
    """Closed surface of revolution through (r_i, z_i), z ascending; r at the ends may be 0 (pole) or > 0 (flat cap)."""
    z, r = np.asarray(z, float), np.asarray(r, float)
    ang = np.linspace(0, 2 * np.pi, nang, endpoint=False)
    V = [np.c_[r[i] * np.cos(ang), r[i] * np.sin(ang), np.full(nang, z[i])] for i in range(len(z))]
    V = np.concatenate(V + [[[0, 0, z[0]]], [[0, 0, z[-1]]]])
    F = []
    for i in range(len(z) - 1):
        for j in range(nang):
            a, b = i * nang + j, i * nang + (j + 1) % nang
            c, d = (i + 1) * nang + j, (i + 1) * nang + (j + 1) % nang
            F += [[a, b, c], [b, d, c]]
    bot, top = len(z) * nang, len(z) * nang + 1
    for j in range(nang):
        F.append([bot, (j + 1) % nang, j])
        o = (len(z) - 1) * nang
        F.append([top, o + j, o + (j + 1) % nang])
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(np.array(F)))
    m.remove_degenerate_triangles()
    m.remove_unreferenced_vertices()
    return m


def superellipsoid(a, b, c, e1, e2, n=80):
    th = np.linspace(-np.pi / 2, np.pi / 2, n)
    ph = np.linspace(-np.pi, np.pi, 2 * n, endpoint=False)
    sp = lambda x, p: np.sign(x) * np.abs(x) ** p
    T, P = np.meshgrid(th, ph, indexing="ij")
    X = a * sp(np.cos(T), e1) * sp(np.cos(P), e2)
    Y = b * sp(np.cos(T), e1) * sp(np.sin(P), e2)
    Z = c * sp(np.sin(T), e1)
    V = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    F = []
    for i in range(n - 1):
        for j in range(2 * n):
            k = (j + 1) % (2 * n)
            p0, p1, p2, p3 = i * 2 * n + j, i * 2 * n + k, (i + 1) * 2 * n + j, (i + 1) * 2 * n + k
            F += [[p0, p1, p2], [p1, p3, p2]]
    m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(V), o3d.utility.Vector3iVector(np.array(F)))
    m.remove_degenerate_triangles()
    m.remove_unreferenced_vertices()
    return m


def make_shape(family: str, rng: np.random.Generator):
    """Mesh (metres, unplaced, outward orientation not required: volume uses |.|) for one random draw of `family`."""
    u = lambda lo, hi: float(rng.uniform(lo, hi))
    t = np.linspace(0, 1, 61)
    if family == "ellipsoid":
        a, b, c = u(2, 7), u(2, 7), u(1.2, 5)
        m = superellipsoid(a, b, c, 1.0, 1.0)
    elif family == "loaf":
        a, b, c = u(2.5, 7), u(2, 6), u(1.0, 4)
        m = superellipsoid(a, b, c, u(0.3, 0.75), u(0.35, 0.9))
    elif family == "dome":
        R, f = u(3, 8), u(0.25, 0.85)
        h = 2 * R * f
        zz = h * t
        m = lathe(zz, np.sqrt(np.maximum(R * R - (R - zz) ** 2, 0)) + 1e-4)
        m = m if True else m
    elif family == "frustum":
        r0, k, h = u(2, 6), u(0.5, 1.5), u(1.5, 7)
        m = lathe(h * t, r0 * (1 + (k - 1) * t))
    elif family == "mushroom":
        rs, rc, hs, hc = u(0.8, 2.2), u(3, 6), u(0.8, 3), u(1.2, 3.5)
        z1 = np.linspace(0, hs, 20)
        z2 = hs + hc * np.linspace(0, 1, 41)[1:]
        rr = np.r_[np.full(20, rs), rs + (rc - rs) * np.sin(np.linspace(0, 1, 41)[1:] * np.pi / 2) * np.sqrt(1 - np.linspace(0, 1, 41)[1:] ** 2 * 0.98)]
        m = lathe(np.r_[z1, z2], np.maximum(rr, 1e-4))
    elif family == "roundcyl":
        r, h = u(2.5, 7), u(1.5, 6)
        f = u(0.3, 0.95) * min(r, h)
        zz = np.r_[np.linspace(0, f, 25), np.linspace(f, h, 10)[1:]]
        rr = np.where(zz < f, r - f + np.sqrt(np.maximum(f * f - (f - zz) ** 2, 0)), r)
        m = lathe(zz, np.maximum(rr, 1e-3))
    else:                                                   # bun: wide shoulder, narrow base
        r, h, k = u(3, 6.5), u(2, 5), u(0.3, 0.7)
        zz = h * t
        rr = r * (k + (1 - k) * np.sin(np.minimum(zz / (0.55 * h), 1) * np.pi / 2)) * np.sqrt(np.maximum(1 - np.maximum((zz - 0.55 * h) / (0.45 * h), 0) ** 2, 0))
        m = lathe(zz, np.maximum(rr, 1e-3))
    m.scale(0.01, center=(0, 0, 0))
    return m


def shape_sets(sets: list[str]):
    """(set, key, mesh, volume_ml)."""
    out = []
    for s in sets:
        if s == "S18":
            out += [("S18", k, m, v) for k, m, v in analytic_shapes()]
            continue
        base, n = (0, 35) if s == "F" else (1000, 35)
        for i in range(n):
            rng = np.random.default_rng(base + i)
            fam = FAMILIES[i % len(FAMILIES)]
            m = make_shape(fam, rng)
            vol = tess_volume_ml(m)
            lo, hi = (15, 1200)
            tgt = float(np.clip(vol, lo, hi))
            if tgt != vol:
                m.scale((tgt / vol) ** (1 / 3), center=(0, 0, 0))
            m = place(m)
            m.compute_vertex_normals()
            out.append((s, f"{s}{i:02d}_{fam}", m, tess_volume_ml(m)))
    return out


def main() -> None:
    from eval.mf3d_to_scan import render_scan
    from foodscan.run_meal import run
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--sets", default="F,H,S18")
    ap.add_argument("--variants", default="default,dAC,dC")
    ap.add_argument("--sigma", default="2", help="depth noise mm; suffix c = spatially correlated (eval.hull_noise)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--extra", default="{}", help="JSON run_meal kwargs added to every variant (e.g. pose refine)")
    a = ap.parse_args()
    corr = a.sigma.endswith("c")
    sigma = float(a.sigma.rstrip("c")) / 1000
    if corr:
        from eval import hull_noise
        hull_noise.install()
    extra = json.loads(a.extra)
    (a.out / "res").mkdir(parents=True, exist_ok=True)
    (a.out / "tmp").mkdir(parents=True, exist_ok=True)
    for i, (st, key, mesh, truth) in enumerate(shape_sets(a.sets.split(","))):
        if i % a.nshards != a.shard:
            continue
        f = a.out / "res" / f"{key}_s{a.sigma}.json"
        res = json.loads(f.read_text()) if f.exists() else {"key": key, "set": st, "sigma": a.sigma, "truth_ml": truth}
        todo = [v for v in a.variants.split(",") if v not in res or "error" in res[v]]
        if not todo:
            continue
        t0 = time.time()
        tmp = Path(tempfile.mkdtemp(dir=a.out / "tmp"))
        try:
            render_scan(mesh, tmp, key, {"source": key}, "apple", np.random.default_rng(5000 + i), 960, sigma)
            sc = tmp / "orbit" / key
            for v in todo:
                try:
                    r = run(sc, masks_dir=sc / "gt/masks", names=["apple"], nutrition=False, poses="arkit", volume="auto", **VARIANTS[v], **extra)
                    it = r["items"][0] if r.get("items") else {}
                    res[v] = {"vol": it.get("volume_ml"), "raw": it.get("carve_raw_ml"), "model": it.get("carve_model_ml"), "hidden": it.get("hidden_ml"),
                              "feat": it.get("hull_feat"), "carve": (r.get("support") or {}).get("carve")}
                except Exception as e:                        # noqa: BLE001
                    res[v] = {"error": repr(e), "tb": traceback.format_exc()[-800:]}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        f.write_text(json.dumps(res, default=float))
        print(key, a.sigma, [v for v in todo if "error" in res[v]] or "ok", round(time.time() - t0, 1), flush=True)


if __name__ == "__main__":
    main()
