"""s3f_dwsynth: how much a double wall moves the fits R1 / R2, on the synthetic bench only (track MAIN/s3dfit, stage 2c, step B; truth = the analytic volume of the bench's exact shapes).

SAM 3D's meshes are double walls: one closed surface made of the solid's outer surface and a second surface about 1.4 mm inside it, wound inward.  The constructor below builds that from the bench's exact shapes
(`eval.s3dfit_synth.SynthShape`): the material is the shell {-gap <= signed distance <= 0} (exact signed distance of every family; the ellipsoid by a root finder), its surface is extracted by marching cubes at a
pitch of 0.35 mm (the gap is 4 voxels) as ONE watertight mesh with two walls:
    (a) closed double wall:  outer wall (outward) + inner wall (inward), the cavity sealed;
    (b) open cavity:         the same with a vertical channel of diameter 6 mm cut through both walls at the top of the shape (the walls are joined at the channel), the cavity open to the outside.

Arms (per scene, per cell, per fit R1 / R2; the start is E0's placement of the arm's own raw mesh, the start kind of the DEV run `e0`):
    S    single wall (the bench's own mesh; reproduces the rows of the sweep for the same scenes)         A / B   the double walls (a) / (b), E0 of their own raw mesh
    A@S / B@S   the same shapes started from S's E0 placement (the shape effect alone)
    CA / CB     the CANDIDATE input (`eval.s3f_shapein`: the single-wall surface of the double wall's own fill-based solid, `s3d_common.fill_voxels` as the pipeline fills a mesh), started from the E0 of the raw double wall
Outcome of a fit: the volume of the true solid at the fitted placement = V_true x |det A_fit| / |det A_true| (A = the affine of the placement), in per cent of the analytic volume.

    python -u -m eval.s3f_dwsynth rows --work DIR [--block A] [--workers 12] [--nice 10] [--families a,b] [--seeds 0,1]       # one CSV per scene in DIR/parts (resumable)
    python -u -m eval.s3f_dwsynth tables --work DIR --rows results/s3dfit/stage2/dw_synth_rows.csv --md results/s3dfit/stage2/dw_synth_tables.md
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

GAP_M = 0.0014               # the wall gap found on SAM 3D's meshes (the parallel session's note A3.5; measured again on the DEV meshes in dw_meshes.csv)
HOLE_M = 0.006               # diameter of the channel of variant (b)
P_MC = 0.00035               # marching-cubes pitch of the double wall: the gap is 4 voxels
CELLS = [("A", 80, 1.0, 2), ("A", 80, 3.0, 4)]        # the main cell and the noisier cell of the sweep's tilt cells (eval.s3dfit_synth.TILT_CELLS[:2]; both also run the start kind e0 in the sweep)
ARMS = ("S", "A", "B", "CA", "CB")                  # the default of a run; "A@S" / "B@S" (the double walls started from S's E0 placement: the shape effect alone) are optional read-outs (`--arms`)
EXTRA_ARMS = ("A@S", "B@S")
ARMS_RUN = ARMS
GAP_REL_DECILES = (0.00436, 0.00578, 0.00681, 0.00738, 0.00795, 0.0085, 0.00957, 0.01116, 0.0141, 0.01674)     # the 5th, 15th, ..., 95th percentile of the wall gap over the longest extent of the 1101 DEV meshes (results/s3dfit/stage2/dw_meshes.csv, gap_over_ext)
GAP_MODE_RUN = "matched"      # "matched": the gap of a scene is one of GAP_REL_DECILES x the longest extent of its shape (a family sees each decile once over its 10 block-A scenes); "literal": 1.4 mm for every shape
PRIORITY_RANKS = (2, 8, 12, 18)   # size ranks (of 20) of the balanced subset that is run first: about 22, 64, 118 and 270 mL
FITS = ("R1", "R2")
LEVEL_EPS = 1e-7             # m
BAND_M = 0.0025              # the ellipsoid's exact distance is computed where its bound is within this band (the bound never exceeds the distance, so beyond it the node is farther than 2.5 mm from both walls: the clamp is the answer)
LEVELS = (0.0, 1e-6, -1e-6, 2.7e-6, -3.1e-6)      # marching-cubes levels (m) tried in turn until the CLEANED mesh (process=True, merge, as the runner cleans it) is watertight
SNAP = 2e-7                  # m: node values closer than this to the level are moved to this distance from it (a vertex within the merge tolerance of 10 nm of another one makes slivers that the cleaning turns into holes)


# ----------------------------------------------------------------------------------------------------------------------------------------------------- exact signed distances
def _ellipsoid_dist(q: np.ndarray, ax: np.ndarray, iters: int = 60) -> np.ndarray:
    """Distance from points q (n, 3; the ellipsoid's own frame, semi-axes ax) to the ellipsoid's surface: the root of F(t) = sum (a_i q_i / (a_i^2 + t))^2 - 1 (decreasing for t > -min a_i^2) by Newton steps kept inside a
    bisection bracket, the closest point a_i^2 q_i / (a_i^2 + t)."""
    a2 = np.asarray(ax, float) ** 2
    w = np.asarray(ax, float) * np.abs(q)
    amin2 = float(a2.min())
    lo = np.full(len(q), -amin2) + 1e-12 * amin2
    hi = np.maximum(np.sqrt((w * w).sum(1)) - amin2, lo + 1e-12 * amin2)
    t = 0.5 * (lo + hi)
    for _ in range(iters):
        den = a2 + t[:, None]
        r = (w / den) ** 2
        F = r.sum(1) - 1.0
        pos = F > 0.0
        lo = np.where(pos, t, lo)
        hi = np.where(pos, hi, t)
        if (np.abs(F) < 1e-11).mean() > 0.9995:                                                   # the few nodes that never converge are on the focal axis, deep inside (clamped)
            break
        with np.errstate(divide="ignore", invalid="ignore"):
            tn = t + F / (2.0 * (r / den).sum(1))
        t = np.where((tn > lo) & (tn < hi), tn, 0.5 * (lo + hi))
    x = a2 * np.abs(q) / (a2 + t[:, None])
    return np.linalg.norm(np.abs(q) - x, axis=1)


def exact_sdf(shape, X: np.ndarray) -> np.ndarray:
    """Signed distance (m; negative inside) of a `SynthShape`: its own `sdf` is the exact distance for every family but the ellipsoids (and, outside, the dome's rim); for the ellipsoids the exact distance is computed
    within BAND_M of the surface and the clamp +-BAND_M is returned beyond (the shell needs the field only within 1.4 mm of the surface)."""
    b = shape.sdf(X)
    if shape.kind != "ell" or np.allclose(shape.ax, shape.ax[0]):                                  # the sphere's bound is exact
        return b
    out = np.clip(b, -BAND_M, BAND_M)
    band = np.abs(b) < BAND_M
    if band.any():
        d = _ellipsoid_dist(X[band] - shape.c0, shape.ax)
        out[band] = np.where(b[band] < 0, -d, d)
    return out


# ----------------------------------------------------------------------------------------------------------------------------------------------------- the double wall
def hole_site(outer_verts: np.ndarray, centre_xz: np.ndarray) -> tuple[float, float, float]:
    """(x, z, y_top) of the channel: among the vertices of the single-wall mesh in the top 15 % of its height, the one closest (horizontally) to the bounding centre."""
    y = outer_verts[:, 1]
    top = outer_verts[y >= y.max() - 0.15 * (y.max() - y.min())]
    k = int(np.argmin(np.hypot(top[:, 0] - centre_xz[0], top[:, 2] - centre_xz[1])))
    return float(top[k, 0]), float(top[k, 2]), float(top[k, 1])


def _watertight_after_cleaning(V, F) -> bool:
    import trimesh
    m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F), process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    return bool(m.is_watertight)


def double_wall_mesh(shape, gap: float = GAP_M, hole_d: float | None = None, p: float = P_MC, outer_verts: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, dict]:
    """The shell mesh of `shape` (natural frame, metres): the surface of the material {-gap <= sdf <= 0} (outer wall outward, inner wall inward, signed volume positive).  hole_d: also cut a vertical channel of that
    diameter through both walls at the top (variant (b)).  Returns (verts, faces, info)."""
    from skimage.measure import marching_cubes
    lo = shape.lo - 3 * p
    hi = shape.hi + 3 * p
    n = np.ceil((hi - lo) / p).astype(int) + 1
    gx, gy, gz = (lo[k] + p * np.arange(n[k]) for k in range(3))
    site = None
    if hole_d is not None:
        ov = outer_verts if outer_verts is not None else shape.mesh()[0]
        site = hole_site(ov, np.array([shape.bound_c[0], shape.bound_c[2]]))
    vol = np.empty(tuple(n), np.float32)
    step = max(1, int(2_000_000 // (n[1] * n[2])))
    for i0 in range(0, n[0], step):
        i1 = min(i0 + step, n[0])
        X = np.stack(np.meshgrid(gx[i0:i1], gy, gz, indexing="ij"), -1).reshape(-1, 3)
        g = exact_sdf(shape, X)
        f = np.abs(g + 0.5 * gap) - 0.5 * gap                                                    # negative in the shell, zero on both walls
        if site is not None:
            c = np.maximum(np.hypot(X[:, 0] - site[0], X[:, 2] - site[1]) - 0.5 * hole_d, -(X[:, 1] - (site[2] - 2.0 * gap)))     # inside the channel: negative
            f = np.maximum(f, -c)
        vol[i0:i1] = f.reshape(i1 - i0, n[1], n[2]).astype(np.float32)
    for level in LEVELS:                                                                          # a node exactly on the level (a flat face on the grid) or within the merge tolerance of it makes slivers that the cleaning turns into holes
        near = np.abs(vol - level) < SNAP
        v, F, _, _ = marching_cubes(np.where(near, np.where(vol >= level, level + SNAP, level - SNAP), vol).astype(np.float32) if near.any() else vol, level=level, spacing=(p, p, p))
        V = v + lo
        if _watertight_after_cleaning(V, F):
            break
    sv = float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)
    if sv < 0:
        F = F[:, ::-1]
        sv = -sv
    return V, np.ascontiguousarray(F), {"signed_volume": sv, "gap": gap, "hole_d": hole_d, "site": site, "n_faces": int(len(F)), "pitch": p, "level": level}


def inner_vertices(shape, V0: np.ndarray, gap: float, iters: int = 3, h: float = 2e-5) -> np.ndarray:
    """The vertices of the offset surface `gap` inside the shape's surface: each vertex of the outer mesh moved against the gradient of the exact signed distance, then projected on the level set sdf = -gap
    by Newton steps (exact for every family where the signed distance is exact inside, see `exact_sdf`)."""
    def grad(X):
        return np.stack([(exact_sdf(shape, X + h * e) - exact_sdf(shape, X - h * e)) / (2.0 * h) for e in np.eye(3)], 1)
    n = grad(V0)
    V1 = V0 - gap * n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    for _ in range(iters):
        G = grad(V1)
        V1 = V1 - ((exact_sdf(shape, V1) + gap) / np.maximum((G * G).sum(1), 1e-12))[:, None] * G
    return V1


def double_wall_offset(shape, outer: tuple, gap: float, hole_d: float | None = None) -> tuple[np.ndarray, np.ndarray, dict]:
    """The double wall made of the shape's own single-wall mesh `outer` = (V0, F0) (outward) and its offset surface `gap` inside (the same triangles, flipped, vertices moved by `inner_vertices`): one closed
    mesh of two closed walls, the outer wall exactly the bench's mesh of the shape.  hole_d: a vertical channel of that diameter through both walls at the top: the same faces of both walls are removed
    (decided on the outer wall's centroids) and the two boundary loops, which correspond vertex to vertex, are joined by a strip.  Returns (verts, faces, info)."""
    V0, F0 = np.asarray(outer[0], float), np.asarray(outer[1], np.int64)
    n0 = len(V0)
    V1 = inner_vertices(shape, V0, gap)
    site = None
    if hole_d is None:
        Fk, strip = F0, np.zeros((0, 3), np.int64)
    else:
        site = hole_site(V0, np.array([shape.bound_c[0], shape.bound_c[2]]))
        c = V0[F0].mean(1)
        cut = (np.hypot(c[:, 0] - site[0], c[:, 2] - site[1]) < 0.5 * hole_d) & (c[:, 1] > site[2] - (gap + 1.5e-3))
        Fk = F0[~cut]
        E = np.concatenate([Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]])
        bnd = E[~np.isin(E[:, 0] * n0 + E[:, 1], E[:, 1] * n0 + E[:, 0])]                         # directed boundary edges of the outer wall (a -> b in the wall's own winding)
        a, b = bnd[:, 0], bnd[:, 1]
        strip = np.concatenate([np.stack([b, a, a + n0], 1), np.stack([b, a + n0, b + n0], 1)])    # the quad (b, a, a', b'): its edge b -> a is the reverse of the wall's a -> b, a' -> b' the reverse of the inner wall's
    V = np.vstack([V0, V1])
    F = np.vstack([Fk, Fk[:, ::-1] + n0, strip])
    sv = float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)
    if sv < 0:
        F = F[:, ::-1]
        sv = -sv
    return V, np.ascontiguousarray(F), {"signed_volume": sv, "gap": gap, "hole_d": hole_d, "site": site, "n_faces": int(len(F)), "constructor": "offset"}


def gap_of_scene(shape, family: str, seed: int, mode: str = "matched") -> tuple[float, float]:
    """(gap in m, gap over the longest extent) of a scene.  'literal': 1.4 mm.  'matched': one of the deciles of the real gap over the extent (GAP_REL_DECILES) times the shape's longest extent; over the
    ten block-A scenes (the size ranks 0, 2, ..., 18) of a family each decile occurs once, in a seeded order that is independent of the size."""
    from eval import s3dfit_synth as SY
    ext = float((shape.hi - shape.lo).max())
    if mode == "literal":
        return GAP_M, GAP_M / ext
    perm = np.random.RandomState(9100 + SY.family_index(family)).permutation(len(GAP_REL_DECILES))
    rel = GAP_REL_DECILES[int(perm[SY.volume_rank(family, seed) // 2])]
    return rel * ext, rel


def shell_volume_exact(shape, gap: float = GAP_M) -> float | None:
    """The analytic volume of the shell {-gap <= sdf <= 0} where the family has a closed form: sphere, the rounded box and the torus (erosion by `gap` of the family's own parameters); None otherwise."""
    PI = np.pi
    f = shape.family
    if f == "sphere":
        R = float(shape.ax[0])
        return 4 / 3 * PI * (R ** 3 - (R - gap) ** 3)
    if f == "box":
        def vol(dims, rho):
            cl, cw, ch = dims - 2 * rho
            return cl * cw * ch + rho * 2 * (cl * cw + cl * ch + cw * ch) + rho * rho * PI * (cl + cw + ch) + 4 / 3 * PI * rho ** 3
        d, rho = np.asarray(shape.p["dims"], float), float(shape.p["rho"])
        return float(vol(d, rho) - vol(d - 2 * gap, rho - gap))
    if f == "torus":
        R, r = shape.p["R"], shape.p["r"]
        return float(2 * PI ** 2 * R * (r ** 2 - (r - gap) ** 2))
    return None


# ----------------------------------------------------------------------------------------------------------------------------------------------------- one scene
def to_local(Vnat: np.ndarray, scene, T_true) -> np.ndarray:
    """Natural-frame vertices -> the local frame of `s3dfit_synth.shape_input(scene, 'true', seed)`: x_world = R_nw x_nat + t_nw = A_true x_local + t_true."""
    Xw = Vnat @ scene.R_nw.T + scene.t_nw
    return (Xw - T_true.t) @ np.linalg.inv(T_true.A).T


def asmesh(V, F):
    """The synthetic mesh as built (no processing): the bench's own meshes contain vertices that coincide exactly (marching cubes on nodes that lie on the level), which the runner's cleaning (`clean`: merge within
    1e-8) would tear into thousands of pieces; the bench hands its meshes to the library as built, so do the double walls."""
    import trimesh
    return trimesh.Trimesh(np.asarray(V, float), np.asarray(F), process=False)


def clean(V, F):
    """The cleaning of the runner for a real SAM 3D mesh (`Sam.mesh`): process=True, merge vertices, remove unreferenced ones."""
    import trimesh
    m = trimesh.Trimesh(np.asarray(V, float), np.asarray(F), process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    return m


def fill_solid(m):
    """The fill-based solid of a (cleaned) mesh exactly as `s3dfit_data.SolidCache.solid` builds it."""
    from eval import s3dfit_data as D
    from eval.splat_s3d import s3d_common as SC
    return D.solid_from_fill(*SC.fill_voxels(m))


def det_ratio(pl, T_true) -> float:
    return abs(float(np.linalg.det(pl.A)) / float(np.linalg.det(T_true.A)))


def run_scene(family: str, seed: int, cells=CELLS, arms=ARMS, fits=FITS, gap_mode: str = "matched") -> list[dict]:
    from eval import s3dfit_fit as FIT
    from eval import s3dfit_synth as SY
    from eval import s3f_core as K
    from eval import s3f_shapein as SI
    t_task = time.time()
    scene = SY.build_scene(family, seed)
    Vl, Fl, T_true = SY.shape_input(scene, "true", seed)
    chk = np.abs(to_local(scene.mesh[0], scene, T_true) - Vl).max()
    assert chk < 1e-9 * max(1.0, float(np.abs(Vl).max())), f"local frame of the double wall differs from the bench's by {chk}"
    sseed = (scene.key + sum(map(ord, "true")) * 17) % (2 ** 31 - 1)
    start_main = SY.perturb_start(T_true, scene.centre_world, sseed, SY.MAIN_START)
    size_rank = SY.volume_rank(family, seed)
    gap_m, gap_rel = gap_of_scene(scene.shape, family, seed, gap_mode)
    base0 = {"family": family, "seed": seed, "volume_ml": scene.volume_ml, "size_rank": size_rank, "block": SY.block_of(family, seed), "gap_m": gap_m, "gap_rel_ext": gap_rel, "gap_mode": gap_mode}
    rows: list[dict] = []
    # ---- the shapes of the arms
    shapes: dict = {"S": FIT.Shape(Vl, Fl)}
    info: dict = {}
    for tag, hole in (("A", None), ("B", HOLE_M)):
        t0 = time.time()
        Vn, Fn, inf = double_wall_offset(scene.shape, scene.mesh, gap_m, hole_d=hole)
        t_build = time.time() - t0
        Vd = to_local(Vn, scene, T_true)
        m = asmesh(Vd, Fn)
        t0 = time.time()
        shapes[tag] = FIT.Shape(np.asarray(m.vertices), np.asarray(m.faces))
        t_shape = time.time() - t0
        t0 = time.time()
        ms = fill_solid(m)
        t_fill = time.time() - t0
        t0 = time.time()
        Vc, Fc, cinf = SI.solid_mesh(ms)
        shapes["C" + tag] = FIT.Shape(Vc, Fc)
        t_cand = time.time() - t0
        info[tag] = {"n_faces": int(len(m.faces)), "signed_over_true": float(inf["signed_volume"] * 1e6 / scene.volume_ml), "t_build": t_build, "t_shape": t_shape, "t_fill": t_fill, "t_cand": t_cand,
                     "solid_over_true": float(ms.vol_local_m3 * np.linalg.det(T_true.A).__abs__() * 1e6 / scene.volume_ml), "cand_rescale": cinf["rescale"], "watertight": bool(m.is_watertight)}
    v_loc = scene.volume_ml * 1e-6 / abs(float(np.linalg.det(T_true.A)))                          # the true solid's volume in the local units^3
    for arm, sh in shapes.items():
        src = arm if arm in info else (arm[1:] if arm in ("CA", "CB") else None)
        extra = {} if src is None else {"signed_over_true": info[src]["signed_over_true"], "solid_over_true": info[src]["solid_over_true"], "n_faces_raw": info[src]["n_faces"], "t_build_s": info[src]["t_build"],
                                         "t_shape_raw_s": info[src]["t_shape"], "t_fill_s": info[src]["t_fill"], "t_candidate_s": info[src]["t_cand"], "watertight": int(info[src]["watertight"])}
        if arm in ("CA", "CB"):
            extra["cand_rescale"] = info[src]["cand_rescale"]
        p_nat = float(sh.p * sh.u * abs(float(np.linalg.det(T_true.A))) ** (1.0 / 3.0))              # the library's grid pitch in metres at the true size
        rows.append({**base0, "arm": arm, "fit": "shape", "ratio_lib": float(sh.vol_c * sh.u ** 3 / v_loc), "p_lib_over_ext": float(sh.p), "p_lib_mm": 1e3 * p_nat, "gap_over_plib": gap_m / p_nat, **extra})
    # ---- the scans
    lo, hi = scene.domain()
    frames_cache: dict = {}
    for cell in cells:
        cam, gap, noise, band = cell
        ckey = (cam, gap)
        if ckey not in frames_cache:
            fr = SY.render((scene.shape, scene.R_nw, scene.t_nw), SY.make_cameras(cam, gap, scene.centre_world, np.random.RandomState(scene.key % 99991 + 13)))
            frames_cache[ckey] = (fr, SY.silhouette_of(fr))
        frames, sil = frames_cache[ckey]
        obs = SY.observe(frames, lo, hi, noise, band, seed=(scene.key + int(noise * 10) * 101 + band * 7 + gap) % (2 ** 31 - 1))
        scan = FIT.Scan(obs.P, np.array([0.0, 1.0, 0.0]), 0.0, obs.C, obs.C_affine, sigma=obs.sigma_m, sil=sil, outline_px=obs.outline_px)
        cellrec = {"cam": cam, "gap": gap, "noise_mm": noise, "band_px": band}
        e0: dict = {}
        for arm in ("S", "A", "B"):
            t0 = time.time()
            r0 = FIT.fit_e0(shapes[arm], start_main, scan, with_midterm_volume=False)
            e0[arm] = r0.placement
            rows.append({**base0, **cellrec, "arm": arm, "fit": "E0", "outcome_pct": 100.0 * (det_ratio(e0[arm], T_true) - 1.0), "scale_ratio": det_ratio(e0[arm], T_true) ** (1 / 3), "time_s": time.time() - t0,
                         **{k: r0.info[k] for k in ("s_ext", "hP", "LP", "hM", "LM")}})
        start_of = {"S": e0["S"], "A": e0["A"], "B": e0["B"], "A@S": e0["S"], "B@S": e0["S"], "CA": e0["A"], "CB": e0["B"]}
        for arm in arms:
            sh = shapes[arm.split("@")[0]]
            r1 = None
            for fit in fits:
                t0 = time.time()
                rec = {**base0, **cellrec, "arm": arm, "fit": fit}
                try:
                    if fit == "R1":
                        res = r1 = FIT.fit_r(sh, start_of[arm], scan, mode="r1", sigma=obs.sigma_m)
                    else:
                        res = FIT.fit_r(sh, start_of[arm], scan, mode="r2", sigma=obs.sigma_m, extra_starts=[r1.placement] if r1 is not None else (), scale_starts=(1.0,), turn_starts_deg=(0,))
                    pl = res.placement
                    dr = det_ratio(pl, T_true)
                    s_h, kap = K.scale_kappa(pl.A, np.array([0.0, 1.0, 0.0]))
                    sh_true, _ = K.scale_kappa(T_true.A, np.array([0.0, 1.0, 0.0]))
                    A_c, _ = sh.canonical(pl)
                    rec.update(outcome_pct=100.0 * (dr - 1.0), scale_ratio=dr ** (1 / 3), scale_h_ratio=s_h / sh_true, kappa=kap, res_med_mm=res.res_med_mm, frac_out=res.frac_out, s_sil=res.s_sil,
                               objective=res.objective, j_seen=res.j_seen, j_free=res.j_free, start=res.start, nfev=res.nfev, failed=int(res.failed), v_shape_ml=float(abs(np.linalg.det(A_c)) * sh.vol_c * 1e6),
                               e0_scale_ratio=det_ratio(start_of[arm], T_true) ** (1 / 3))
                except Exception as e:                                                               # noqa: BLE001
                    rec.update(failed=1, error=repr(e)[:160])
                rec["time_s"] = time.time() - t0
                rows.append(rec)
    for r in rows:
        r["task_s"] = time.time() - t_task
    return rows


# ----------------------------------------------------------------------------------------------------------------------------------------------------- driver
def _init(nice: int):
    try:
        os.nice(nice)
    except OSError:
        pass


def _task(a):
    import pandas as pd
    fam, seed, part = a
    try:
        rows = run_scene(fam, seed, arms=ARMS_RUN, gap_mode=GAP_MODE_RUN)
    except Exception as e:                                                                          # noqa: BLE001
        import traceback
        rows = [{"family": fam, "seed": seed, "fit": "task", "failed": 1, "error": repr(e)[:200], "tb": traceback.format_exc()[-500:]}]
    tmp = Path(str(part) + ".tmp")
    pd.DataFrame(rows).to_csv(tmp, index=False)
    os.replace(tmp, part)
    return fam, seed, len(rows)


def cmd_rows(a) -> int:
    import multiprocessing as mp

    from eval import s3dfit_synth as SY
    work = Path(a.work)
    (work / "parts").mkdir(parents=True, exist_ok=True)
    fams = a.families.split(",") if a.families else list(SY.FAMILIES)
    scenes = [(f, s) for f in fams for s in (range(SY.N_SEEDS) if not a.seeds else [int(x) for x in a.seeds.split(",")]) if a.block == "AB" or SY.block_of(f, s) == a.block]
    if a.priority_only:
        scenes = [fs for fs in scenes if SY.volume_rank(*fs) in PRIORITY_RANKS]
    scenes.sort(key=lambda fs: (0 if SY.volume_rank(*fs) in PRIORITY_RANKS else 1, -SY.volume_of_seed(*fs)))      # the balanced subset first (4 sizes per family), the costly (large) scenes first within a group
    todo = [(f, s, work / "parts" / f"{f}_{s}.csv") for f, s in scenes if not (work / "parts" / f"{f}_{s}.csv").exists()]
    print(f"{len(scenes)} scenes, {len(todo)} to do, {a.workers} workers", flush=True)
    t0 = time.time()
    with mp.get_context("fork").Pool(a.workers, initializer=_init, initargs=(a.nice,), maxtasksperchild=4) as pool:
        for k, (fam, seed, n) in enumerate(pool.imap_unordered(_task, todo, chunksize=1)):
            print(f"{k + 1}/{len(todo)} {fam}_{seed} {n} rows {time.time() - t0:.0f}s", flush=True)
    return 0


def assemble(work: Path, out: Path) -> "pd.DataFrame":
    import pandas as pd
    parts = sorted((work / "parts").glob("*.csv"))
    df = pd.concat([pd.read_csv(p) for p in parts], ignore_index=True)
    if "tb" in df.columns:
        df = df.drop(columns=["tb"])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, float_format="%.8g")
    return df


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rows")
    r.add_argument("--work", required=True)
    r.add_argument("--block", default="A")
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--nice", type=int, default=10)
    r.add_argument("--families", default="")
    r.add_argument("--seeds", default="")
    r.add_argument("--gap-mode", default="matched", choices=("matched", "literal"), help="matched: the wall gap of a scene is a decile of the real gap over the extent (DEV meshes); literal: 1.4 mm")
    r.add_argument("--priority-only", action="store_true", help="only the balanced subset (4 size ranks per family)")
    r.add_argument("--arms", default="", help="comma list of arms (default S,A,B,CA,CB; the read-outs A@S, B@S may be added)")
    t = sub.add_parser("tables")
    t.add_argument("--work", required=True)
    t.add_argument("--rows", required=True)
    t.add_argument("--md", required=True)
    t.add_argument("--sweep", default="results/s3dfit/synth/rows_A.csv", help="the rows of the sweep (block A) that arm S must reproduce")
    a = ap.parse_args(argv)
    if a.cmd == "rows":
        global ARMS_RUN, GAP_MODE_RUN
        GAP_MODE_RUN = a.gap_mode
        if a.arms:
            ARMS_RUN = tuple(a.arms.split(","))
            assert all(x in ARMS + EXTRA_ARMS for x in ARMS_RUN), ARMS_RUN
        return cmd_rows(a)
    from eval import s3f_dwsynth_tables as TB
    return TB.main(a)


if __name__ == "__main__":
    sys.exit(main())
