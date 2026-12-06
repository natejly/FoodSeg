"""s3dfit_dev_runs: the DEVELOPMENT runs of the fit library on synthetic scenes with separate seeds (9001 to 9003; never the seeds of the sweep), the evidence behind the constants of docs/S3D_FIT_METHODS.md 2.3.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_dev_runs {guard,constants,pilot} [--workers N]

guard      R3f (R1's parametrisation with the silhouette term, guard and prior) with five guard intervals, from a random-scale start (true shape x 0.7 to 1.35) and from the extent step's own placement
constants  R1 with the free-space weight x 0.3 / x 3, the Huber threshold 1 / 4 sigma and the trim 0 / 0.3 against the defaults
pilot      the whole sweep design on one development seed per family (timing and rows check); written to results/s3dfit/synth/dev/pilot/
sdf        accuracy of the mesh SDF (Shape) against the exact distance of the bench shapes near the surface, and of a coarse voxel-EDT SDF of the same pitch for comparison; results/s3dfit/synth/dev/sdf_accuracy.csv
Outputs: results/s3dfit/synth/dev/{guard,constants}_rows.csv.  Synthetic data only.
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3dfit_fit as FIT
from eval import s3dfit_synth as SY

OUT = Path("results/s3dfit/synth/dev")
GUARDS = {"none": None, "0.9-1.3": (0.9, 1.3), "0.8-1.4": (0.8, 1.4), "0.65-1.6": (0.65, 1.6), "0.5-2.0": (0.5, 2.0)}
CONSTS = {"default": {}, "lam x0.3": dict(lam=0.3), "lam x3": dict(lam=3.0), "huber 1 sigma": dict(huber_k=1.0), "huber 4 sigma": dict(huber_k=4.0), "trim 0": dict(trim=0.0), "trim 0.3": dict(trim=0.3)}


def _setup(fam, seed, cell):
    sc = SY.build_scene(fam, seed)
    lo, hi = sc.domain()
    cam, gap, noise, band = cell
    fr = SY.render((sc.shape, sc.R_nw, sc.t_nw), SY.make_cameras(cam, gap, sc.centre_world, np.random.RandomState(sc.key % 99991 + 13)))
    obs = SY.observe(fr, lo, hi, noise, band, seed=5)
    scan = FIT.Scan(obs.P, [0, 1, 0], 0.0, obs.C, obs.C_affine, sigma=obs.sigma_m, sil=SY.silhouette_of(fr, obs.poses), outline_px=obs.outline_px)
    V, F, T_true = SY.shape_input(sc, "true", seed)
    sh = FIT.Shape(V, F)
    T5 = SY.perturb_start(T_true, sc.centre_world, (sc.key + 17) % (2 ** 31 - 1), "t5")
    return sc, obs, scan, sh, T_true, T5, float(obs.C.sum() * scan.vox ** 3 * 1e6)


def _err(sc, sh, pl, scan, vb):
    v = FIT.volumes(sh, pl, scan, vb)
    return {f"e_{k}": (v[f"v_{k}_ml"] / sc.volume_ml - 1) * 100 for k in ("mesh", "close", "tight")}


def job_guard(a):
    fam, seed, cell = a
    sc, obs, scan, sh, T_true, T5, vb = _setup(fam, seed, cell)
    e0 = FIT.fit_e0(sh, T5, scan, with_midterm_volume=False).placement
    out = []
    s_true = FIT._decompose(sh.canonical(T_true)[0], np.array([0, 1.0, 0]))[0]
    for stn, st in (("random-scale start", T5), ("extent-step start", e0)):
        ratio = s_true / FIT._decompose(sh.canonical(st)[0], np.array([0, 1.0, 0]))[0]
        for gn, g in GUARDS.items():
            r = FIT.fit_r(sh, st, scan, mode="r1", sil=True, prior=True, guard=g, sigma=obs.sigma_m)
            out.append(dict(family=fam, seed=seed, cell=str(cell), start=stn, guard=gn, true_over_start=ratio, **_err(sc, sh, r.placement, scan, vb)))
    return out


def job_const(a):
    fam, seed, cell = a
    sc, obs, scan, sh, T_true, T5, vb = _setup(fam, seed, cell)
    out = []
    for name, kw in CONSTS.items():
        r = FIT.fit_r(sh, T5, scan, mode="r1", sigma=obs.sigma_m, **kw)
        out.append(dict(family=fam, seed=seed, cell=str(cell), var=name, **_err(sc, sh, r.placement, scan, vb)))
    return out


def sdf_accuracy():
    import trimesh
    from scipy import ndimage as ndi
    from scipy.interpolate import RegularGridInterpolator
    rows = []
    rs = np.random.RandomState(0)
    for fam, vol in [("sphere", 100.0), ("disc", 16.0), ("disc", 100.0), ("disc", 380.0), ("box", 100.0), ("banana", 100.0), ("torus", 100.0)]:
        sh = SY.SynthShape(fam, vol, rest=1)
        V, Fc = sh.mesh()
        S = FIT.Shape(V, Fc)
        X = rs.uniform(sh.lo - 0.01, sh.hi + 0.01, (60000, 3))
        d_an = sh.sdf(X)
        near = np.abs(d_an) < 0.004
        d_sh = S.lookup((X - S.c) / S.u) * S.u
        e = np.abs(d_sh - d_an)[near] * 1e3
        pitch = S.p * S.u                                                   # the Shape's grid pitch in metres
        m = trimesh.Trimesh(V, Fc, process=False)
        vox = m.voxelized(pitch)
        occ = ndi.binary_fill_holes(np.pad(vox.matrix, 4))
        sdf_c = np.where(occ, -(ndi.distance_transform_edt(occ) - 0.5), ndi.distance_transform_edt(~occ) - 0.5) * pitch
        lo = vox.indices_to_points(np.array([[-4, -4, -4]]))[0]
        itp = RegularGridInterpolator([lo[k] + pitch * np.arange(occ.shape[k]) for k in range(3)], sdf_c, bounds_error=False, fill_value=None)
        ec = np.abs(itp(X[near]) - d_an[near]) * 1e3
        rows.append(dict(family=fam, volume_ml=vol, pitch_mm=pitch * 1e3, near_points=int(near.sum()), shape_median_mm=float(np.median(e)), shape_p95_mm=float(np.percentile(e, 95)),
                         coarse_median_mm=float(np.median(ec)), coarse_p95_mm=float(np.percentile(ec, 95)), coarse_filled_volume_vs_true_pct=float((occ.sum() * pitch ** 3 * 1e6 / vol - 1) * 100),
                         shape_volume_vs_true_pct=float((S.vol_c * S.u ** 3 * 1e6 / vol - 1) * 100)))
    pd.DataFrame(rows).to_csv(OUT / "sdf_accuracy.csv", index=False)
    print(pd.DataFrame(rows).round(3).to_string())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["guard", "constants", "pilot", "sdf"])
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if a.what == "sdf":
        sdf_accuracy()
    elif a.what == "pilot":
        print(SY.sweep(OUT / "pilot", a.workers, SY.FAMILIES, [9001], True))
    else:
        cells = [("A", 80, 1.0, 2), ("A", 150, 3.0, 4)] if a.what == "guard" else [("A", 80, 1.0, 2), ("A", 150, 3.0, 4), ("B", 0, 3.0, 0)]
        tasks = [(f, s, c) for f in SY.FAMILIES for s in (9001, 9002, 9003) for c in cells]
        with mp.get_context("fork").Pool(a.workers) as pool:
            rows = [r for x in pool.map(job_guard if a.what == "guard" else job_const, tasks, chunksize=1) for r in x]
        pd.DataFrame(rows).to_csv(OUT / f"{a.what}_rows.csv", index=False)
    print(a.what, "done %.0fs" % (time.time() - t0))


if __name__ == "__main__":
    main()
