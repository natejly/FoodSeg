"""s3f_dwdiag: the truth-free diagnosis of SAM 3D's double-wall meshes against the fit library and the check of the single-wall candidate input (track MAIN/s3dfit, stage 2c, steps A and C).

    python -u -m eval.s3f_dwdiag meshes --root ROOT --work DIR [--workers 12] [--nice 10] [--limit N] [--files a.npz,b.npz]      # one JSON line per mesh in DIR/dw_meshes.jsonl (resumable)
    python -u -m eval.s3f_dwdiag tables --work DIR --split results/voldial/easy_split_v2.tsv --csv results/s3dfit/stage2/dw_meshes.csv --md results/s3dfit/stage2/dw_meshes_tables.md

Reads, per SAM 3D mesh of the DEV scenes (`<root>/s3deasy/sam3d_out/*__pm.npz`), the mesh and its CACHED fill-based solid (`<root>/s3dfit/solidcache/<md5>.npz`).  No truth file of any kind is opened and no scan, view or
capture either: only meshes and solids.  Per mesh (one row, numbers only, no geometry):

  the solid          pitch, volume (local units^3), the deep interior (voxels deeper than the wall gap + 2.5 library pitches below the solid's surface),
  the raw mesh       watertight (as given, and as the library sees it after `process=True` + merge), winding, signed volume over the solid's volume, connected components,
  the library        `Shape` of the cleaned mesh as the runner builds it: its volume over the solid's volume (`ratio_lib`: the quantity of the gate), its pitch, the sign of its field at the deep interior
                     (`frac_in_deep`: 1 = the flood fill reaches the interior as INSIDE, 0 = as OUTSIDE) and at the solid's centroid, the field just inside and just outside the inner wall,
  the double wall    the faces are split by the sign of (face normal . gradient of the solid's depth): outward = outer wall, inward = inner wall; the wall gap = the distance from inner-wall samples to the outer
                     wall (area-uniform samples, exact point-triangle distance to the nearest sample's triangle); the area share of the inner wall; the closed-form prediction of the library's under-read for a closed
                     double wall, 1 - 0.75 p A_inner / V (the sign layer of Shape: nodes within 0.75 pitch of a wall take their sign from the nearest face normal),
  the candidate      `eval.s3f_shapein.solid_mesh` of the cached solid: the library's volume of it over the solid's volume, the rescale factor, the build times, and the distance (unsigned and signed, outside = +)
                     from the candidate's surface to the raw mesh's OUTER wall.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

DEFAULT_ROOT = "/home/nate/data/foodseg_main/mirror"
N_OUT, N_IN, N_CAND = 600_000, 20_000, 20_000     # area-uniform samples: outer wall, inner wall, candidate surface (the exact point-triangle distances are the slow part)
LIB_LAYER = 0.75                                  # eval.s3dfit_fit.SDF_BAND: the library's sign layer in pitches (imported below for the prediction, this is only the fallback)
CLOSED_MIN, OPEN_MAX, INNER_MIN = 0.9, 0.1, 0.05  # class rules (see `classify`)


def parse_name(p: Path) -> dict:
    a = p.stem.split("__")                        # gt__s998000__i1__f000000__pm
    return {"masks": a[0], "scene": a[1], "iid": int(a[2][1:]), "frame": int(a[3][1:])}


def load_solid(root, key: str):
    """The cached solid of a mesh, read only (the same arrays as `s3dfit_data.SolidCache.load_key`, no directory is created)."""
    from eval import s3dfit_data as D
    z = np.load(Path(root) / "s3dfit" / "solidcache" / f"{key}.npz")
    return D.MeshSolid(z["F2"].astype(np.float32) / 2.0, z["c0"], float(z["pitch"]), float(z["vol"]), z["centroid"])


def sample_faces(V, Fc, weights, n: int, rng) -> tuple[np.ndarray, np.ndarray]:
    """n area-uniform points on the faces with positive `weights` (face area x indicator): (points, face index)."""
    w = np.asarray(weights, float)
    if w.sum() <= 0 or n <= 0:
        return np.zeros((0, 3)), np.zeros(0, int)
    cdf = np.cumsum(w)
    fi = np.searchsorted(cdf, rng.uniform(0.0, cdf[-1], n), side="right").clip(0, len(w) - 1)
    r1, r2 = np.sqrt(rng.uniform(size=n)), rng.uniform(size=n)
    A, B, C = V[Fc[fi, 0]], V[Fc[fi, 1]], V[Fc[fi, 2]]
    P = (1 - r1)[:, None] * A + (r1 * (1 - r2))[:, None] * B + (r1 * r2)[:, None] * C
    return P, fi


def dist_to_surface(tree, tri_of_sample, V, Fc, face_normals, X):
    """(unsigned distance, signed distance with the normal of the nearest triangle, + = along the normal) from points X to the surface carried by the samples of `tree`: the exact distance to the triangle of the
    nearest sample (an upper bound of the distance to the surface, tight when the nearest sample's triangle is the nearest one)."""
    import trimesh
    _, j = tree.query(X)
    f = tri_of_sample[j]
    tris = V[Fc[f]]
    cp = trimesh.triangles.closest_point(tris, X)
    d = X - cp
    dist = np.linalg.norm(d, axis=1)
    sgn = np.einsum("ij,ij->i", d, face_normals[f])
    return dist, np.where(sgn >= 0, dist, -dist)


def mesh_row(path: str, root: str, candidate: bool = True, match: str = "rescale") -> dict:
    import trimesh

    from eval import s3dfit_fit as FIT
    from eval import s3dfit_data as D
    from eval import s3f_shapein as SI
    t_all = time.time()
    path = Path(path)
    row: dict = {"file": path.name, **parse_name(path)}
    z = np.load(path)
    V = z["verts"].astype(float)
    Fc = np.asarray(z["faces"])
    row["pose_scale"] = float(np.mean(z["scale"]))
    key = D.SolidCache.key(V, Fc)
    row["key"] = key
    try:
        ms = load_solid(root, key)
    except Exception as e:                                                                        # noqa: BLE001
        return {**row, "error": f"no cached solid: {e!r}"[:200]}
    row.update(n_verts_raw=int(len(V)), n_faces_raw=int(len(Fc)), pitch_s=float(ms.pitch), vol_solid=float(ms.vol_local_m3))
    # ---- the raw mesh as the runner hands it to the library (Sam.mesh: process=True, merge, remove unreferenced)
    row["watertight_unmerged"] = bool(trimesh.Trimesh(V, Fc, process=False).is_watertight)
    m = trimesh.Trimesh(V, Fc, process=True)
    m.merge_vertices()
    m.remove_unreferenced_vertices()
    Vm, Fm = np.asarray(m.vertices), np.asarray(m.faces)
    ext = Vm.max(0) - Vm.min(0)
    row.update(n_verts=int(len(Vm)), n_faces=int(len(Fm)), ext_max=float(ext.max()), ext_min=float(ext.min()), watertight_merged=bool(m.is_watertight), winding_consistent=bool(m.is_winding_consistent))
    sv = float(m.volume)
    row.update(signed_volume=sv, signed_over_solid=sv / float(ms.vol_local_m3), area_total=float(m.area))
    try:
        from scipy.spatial import ConvexHull
        row["solid_over_hull"] = float(ms.vol_local_m3 / ConvexHull(Vm).volume)                    # a leaked (hollow) fill shows as a small value
    except Exception:                                                                              # noqa: BLE001
        row["solid_over_hull"] = float("nan")
    comps = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(Fm)), min_len=1)
    sizes = np.sort(np.array([len(c) for c in comps]))[::-1]
    row.update(n_components=int(len(sizes)), share_largest_component=float(sizes[0] / len(Fm)), n_components_ge_1pct=int((sizes >= 0.01 * len(Fm)).sum()))
    # ---- the library's Shape of the raw mesh
    t0 = time.time()
    sh = FIT.Shape(Vm, Fm)
    row["t_shape_raw_s"] = time.time() - t0
    u, p_lib = float(sh.u), float(sh.p * sh.u)
    vol_lib = float(sh.vol_c * u ** 3)
    row.update(u=u, p_lib=p_lib, p_lib_over_ext=p_lib / u, vol_lib=vol_lib, ratio_lib=vol_lib / float(ms.vol_local_m3))
    # ---- the solid: depth below its surface (distance to the filled mask's boundary, voxel-centre based), gradient
    filled = np.asarray(ms.F) >= 0.5
    depth = ((ndi.distance_transform_edt(filled) - 0.5).clip(min=0.0) * ms.pitch).astype(np.float32)
    grad = np.gradient(depth, float(ms.pitch))
    # ---- split of the faces into outer wall and inner wall
    tc = np.asarray(m.triangles_center)
    nrm = np.asarray(m.face_normals).copy()
    if sv < 0:
        nrm = -nrm                                                                                 # outward from the solid material whatever the global winding
    area = np.asarray(m.area_faces)
    ix = ((tc - ms.c0) / ms.pitch).T
    g = np.stack([ndi.map_coordinates(gk, ix, order=1, mode="nearest") for gk in grad], 1)
    gn = np.maximum(np.linalg.norm(g, axis=1), 1e-9)
    s = np.einsum("ij,ij->i", g, nrm) / gn
    outer, inner = s < -0.5, s > 0.5
    a_out, a_in, a_tot = float(area[outer].sum()), float(area[inner].sum()), float(area.sum())
    row.update(area_outer=a_out, area_inner=a_in, share_outer=a_out / a_tot, share_inner=a_in / a_tot, share_ambiguous=1.0 - (a_out + a_in) / a_tot)
    rng = np.random.RandomState(0)
    Po, fo = sample_faces(Vm, Fm, area * outer, N_OUT, rng)
    Pi, fi = sample_faces(Vm, Fm, area * inner, N_IN, rng)
    tree_o = cKDTree(Po) if len(Po) else None
    gap = np.full(0, np.nan)
    if tree_o is not None and len(Pi) >= 200:
        gap, _ = dist_to_surface(tree_o, fo, Vm, Fm, nrm, Pi)
        dep_in = ndi.map_coordinates(depth, ((Pi - ms.c0) / ms.pitch).T, order=1, mode="nearest")
        row.update(gap_median=float(np.median(gap)), gap_p10=float(np.percentile(gap, 10)), gap_p90=float(np.percentile(gap, 90)), gap_over_ext=float(np.median(gap) / ext.max()),
                   gap_over_plib=float(np.median(gap) / p_lib), depth_inner_median=float(np.median(dep_in)), gap_mm_sam=float(np.median(gap) * row["pose_scale"] * 1e3),
                   p_lib_mm_sam=float(p_lib * row["pose_scale"] * 1e3), ext_max_mm_sam=float(ext.max() * row["pose_scale"] * 1e3))
    else:
        row.update(gap_median=float("nan"), gap_p10=float("nan"), gap_p90=float("nan"), gap_over_ext=float("nan"), gap_over_plib=float("nan"), depth_inner_median=float("nan"),
                   gap_mm_sam=float("nan"), p_lib_mm_sam=float(p_lib * row["pose_scale"] * 1e3), ext_max_mm_sam=float(ext.max() * row["pose_scale"] * 1e3))
    band = float(getattr(FIT, "SDF_BAND", LIB_LAYER))
    row["pred_ratio_closed"] = float(1.0 - band * p_lib * a_in / float(ms.vol_local_m3))
    # ---- what the library's field says: the deep interior, the centroid, the layer next to the inner wall
    gp = row["gap_median"] if np.isfinite(row["gap_median"]) else 0.0
    ci = lambda X: (np.asarray(X) - sh.c) / u                                                         # noqa: E731  (local -> the library's canonical frame)
    sel = None
    for rule, thr in ((1, gp + 2.5 * p_lib), (2, gp + 1.0 * p_lib), (3, None)):
        if thr is None:
            thr = float(np.percentile(depth[filled], 95)) if filled.any() else 0.0
        sel = np.argwhere(depth >= max(thr, 3.0 * ms.pitch if rule < 3 else 0.0))
        if len(sel) >= 50:
            break
    row["deep_rule"] = int(rule)
    row["deep_share"] = float(len(sel) / max(int(filled.sum()), 1))
    if len(sel):
        if len(sel) > 20000:
            sel = sel[np.random.RandomState(1).choice(len(sel), 20000, replace=False)]
        Xd = ms.c0 + sel * ms.pitch
        phid = sh.lookup(ci(Xd))
        row.update(frac_in_deep=float((phid < 0).mean()), n_deep=int(len(sel)))
    else:
        row.update(frac_in_deep=float("nan"), n_deep=0)
    row["phi_centroid_sign"] = float(np.sign(sh.lookup(ci(np.asarray(ms.centroid)[None]))[0]))
    cen_idx = np.rint((np.asarray(ms.centroid) - ms.c0) / ms.pitch).astype(int)
    row["centroid_in_solid"] = bool(filled[tuple(np.clip(cen_idx, 0, np.array(filled.shape) - 1))])
    if len(Pi) >= 200:
        k = np.random.RandomState(2).choice(len(Pi), min(len(Pi), 20000), replace=False)
        nin = nrm[fi[k]]
        row["inner_cavity_side_pos"] = float((sh.lookup(ci(Pi[k] + 0.4 * p_lib * nin)) > 0).mean())      # the normal of an inner-wall face points into the cavity: the library's layer is positive there
        row["inner_material_side_neg"] = float((sh.lookup(ci(Pi[k] - 0.4 * p_lib * nin)) < 0).mean())
    else:
        row.update(inner_cavity_side_pos=float("nan"), inner_material_side_neg=float("nan"))
    # ---- the candidate (step C)
    if candidate:
        t0 = time.time()
        Vc, Fcd, info = SI.solid_mesh(ms, match=match)
        row["t_candidate_mc_s"] = time.time() - t0
        t0 = time.time()
        shc = FIT.Shape(Vc, Fcd)
        row["t_candidate_shape_s"] = time.time() - t0
        row.update(cand_branch=info["branch"], cand_level=info["level"], cand_rescale=info["rescale"], cand_watertight=info["watertight"], cand_n_faces=info["n_faces"], cand_mesh_over_solid=info["mesh_volume"] / float(ms.vol_local_m3),
                   cand_p_lib=float(shc.p * shc.u), cand_ratio_lib=float(shc.vol_c * shc.u ** 3 / float(ms.vol_local_m3)))
        if tree_o is not None:
            Pc, _ = sample_faces(Vc, Fcd, trimesh.Trimesh(Vc, Fcd, process=False).area_faces, N_CAND, rng)
            dist, sdist = dist_to_surface(tree_o, fo, Vm, Fm, nrm, Pc)
            row.update(cand_off_median=float(np.median(dist)), cand_off_p95=float(np.percentile(dist, 95)), cand_off_signed_median=float(np.median(sdist)),
                       cand_off_median_mm_sam=float(np.median(dist) * row["pose_scale"] * 1e3), cand_off_p95_mm_sam=float(np.percentile(dist, 95) * row["pose_scale"] * 1e3),
                       cand_off_signed_median_mm_sam=float(np.median(sdist) * row["pose_scale"] * 1e3), cand_off_median_over_pitch_s=float(np.median(dist) / ms.pitch),
                       cand_off_p95_over_pitch_s=float(np.percentile(dist, 95) / ms.pitch), cand_off_median_over_plib=float(np.median(dist) / p_lib))
    row["seconds"] = time.time() - t_all
    row["rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    return row


def classify(r: dict) -> str:
    """single_wall: the inner wall is below 5 % of the skin area.  closed_double: an inner wall (5 % and more) and the deep interior is read as INSIDE by the library (90 % and more of the deep voxels have a negative field).
    open_cavity: an inner wall and the deep interior is read as OUTSIDE (10 % and less).  other: everything else (mixed reading, no deep interior, an error)."""
    if r.get("error"):
        return "error"
    if not np.isfinite(r.get("share_inner", float("nan"))):
        return "other"
    if r["share_inner"] < INNER_MIN:
        return "single_wall"
    f = r.get("frac_in_deep", float("nan"))
    if not np.isfinite(f):
        return "other"
    return "closed_double" if f >= CLOSED_MIN else ("open_cavity" if f <= OPEN_MAX else "other")


def _init(nice: int):
    try:
        os.nice(nice)
    except OSError:
        pass


def _work(a):
    path, root, cand, match = a
    try:
        return mesh_row(path, root, cand, match)
    except Exception as e:                                                                        # noqa: BLE001
        import traceback
        return {"file": Path(path).name, "error": repr(e)[:300], "tb": traceback.format_exc()[-600:]}


def cmd_meshes(a) -> int:
    import multiprocessing as mp
    root = Path(a.root)
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    out = work / "dw_meshes.jsonl"
    files = sorted((root / "s3deasy" / "sam3d_out").glob("*__pm.npz"))
    if a.files:
        want = set(a.files.split(","))
        files = [f for f in files if f.name in want]
    done = set()
    if out.exists():
        for ln in out.read_text().splitlines():
            if ln.strip():
                try:
                    r = json.loads(ln)
                    if not r.get("error"):
                        done.add(r["file"])
                except Exception:                                                                 # noqa: BLE001
                    pass
    todo = [f for f in files if f.name not in done]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(files)} meshes, {len(done)} done, {len(todo)} to do, {a.workers} workers", flush=True)
    t0 = time.time()
    n = 0
    ctx = mp.get_context("fork")
    with ctx.Pool(a.workers, initializer=_init, initargs=(a.nice,), maxtasksperchild=6) as pool, out.open("a") as fh:
        for r in pool.imap_unordered(_work, [(str(f), str(root), not a.no_candidate, a.match) for f in todo], chunksize=1):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            n += 1
            if n % 20 == 0 or n == len(todo):
                print(f"{n}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    return 0


def _q(v, q):
    v = np.asarray([x for x in v if np.isfinite(x)], float)
    return float(np.percentile(v, q)) if len(v) else float("nan")


def add_solid_columns(df, root) -> None:
    """Two numbers of the cached solid read straight from the solid cache: the share of the filled voxels that are in the eroded core (F = 1; a leaked, hollow or very thin solid has little core) and the greatest depth
    in voxels (EDT of the filled mask)."""
    core, depth = [], []
    for k in df["key"]:
        F2 = np.load(Path(root) / "s3dfit" / "solidcache" / f"{k}.npz")["F2"]
        filled = F2 >= 1
        core.append(float((F2 == 2).sum() / max(int(filled.sum()), 1)))
        depth.append(float(ndi.distance_transform_edt(filled).max()))
    df["solid_core_fraction"], df["solid_max_depth_vox"] = core, depth


def cmd_tables(a) -> int:
    import pandas as pd
    rows = {}
    for ln in (Path(a.work) / "dw_meshes.jsonl").read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if not r.get("error") or r["file"] not in rows:
                rows[r["file"]] = r
    df = pd.DataFrame([rows[k] for k in sorted(rows)])
    sp = pd.read_csv(a.split, sep="\t")[["category", "scene_id"]].rename(columns={"scene_id": "scene"})
    df = df.merge(sp, on="scene", how="left")
    df["class"] = [classify(r) for r in df.to_dict("records")]
    drop = [c for c in ("tb",) if c in df.columns]
    df = df.drop(columns=drop)
    if "solid_core_fraction" not in df.columns and getattr(a, "root", None):
        add_solid_columns(df, a.root)
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.csv, index=False, float_format="%.6g")
    lines = ["# SAM 3D meshes of the 46 DEV scenes against the fit library (stage 2c, step A; truth-free: meshes and cached solids only)", "",
             f"{len(df)} meshes (`results/s3dfit/stage2/dw_meshes.csv`; `python -m eval.s3f_dwdiag tables`).  Classes: single_wall = inner wall below {INNER_MIN:.0%} of the skin area; closed_double = an inner wall and "
             f">= {CLOSED_MIN:.0%} of the deep interior read as inside by the library; open_cavity = an inner wall and <= {OPEN_MAX:.0%} read as inside; other = the rest.", ""]
    ok = df[df["class"] != "error"]
    lines += ["## by class", "", "| class | meshes | share | ratio_lib median | p5 | p95 | share ratio_lib < 0.5 | not watertight (merged) | signed/solid median | inner share of skin median | gap/ext median | gap/p_lib median |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in ["single_wall", "closed_double", "open_cavity", "other", "error"]:
        g = df[df["class"] == c]
        if not len(g):
            continue
        lines.append(f"| {c} | {len(g)} | {len(g) / len(df):.3f} | {g['ratio_lib'].median():.4f} | {_q(g['ratio_lib'], 5):.4f} | {_q(g['ratio_lib'], 95):.4f} | {(g['ratio_lib'] < 0.5).mean():.3f} | "
                     f"{int((~g['watertight_merged'].astype(bool)).sum()) if 'watertight_merged' in g else 0} | {g['signed_over_solid'].median():.3f} | {g['share_inner'].median():.3f} | {g['gap_over_ext'].median():.4f} | {g['gap_over_plib'].median():.3f} |")
    lines += ["", "## by food category and class (counts)", "", "| category | meshes | " + " | ".join(["single_wall", "closed_double", "open_cavity", "other"]) + " | ratio_lib median |", "|---|---|---|---|---|---|---|"]
    for cat, g in ok.groupby("category"):
        cnt = [int((g["class"] == c).sum()) for c in ("single_wall", "closed_double", "open_cavity", "other")]
        lines.append(f"| {cat} | {len(g)} | " + " | ".join(map(str, cnt)) + f" | {g['ratio_lib'].median():.3f} |")
    lines += extra_sections(ok)
    lines += validity_section(ok)
    if getattr(a, "auto_work", None) and (Path(a.auto_work) / "dw_meshes.jsonl").exists():
        lines += auto_section(ok, Path(a.auto_work) / "dw_meshes.jsonl", a.auto_csv if getattr(a, "auto_csv", None) else None)
    Path(a.md).write_text("\n".join(lines) + "\n")
    print(f"wrote {a.csv} ({len(df)} rows), {a.md}")
    return 0


def validity_section(ok) -> list[str]:
    """Which meshes the candidate (the plain construction) is not valid for: the uniform rescale factor above SI.K_MAX (a thin or hollow solid: the rescale would inflate the shape against the solid that the scored
    volumes use), or the library's volume of it outside [0.9, 1.03] of the solid's."""
    from eval import s3f_shapein as SI
    if "cand_rescale" not in ok or "solid_core_fraction" not in ok:
        return []
    c = ok[ok["cand_rescale"].notna()].copy()
    c["k_big"] = c["cand_rescale"] > SI.K_MAX
    c["ratio_bad"] = (c["cand_ratio_lib"] < 0.9) | (c["cand_ratio_lib"] > 1.03)
    c["invalid"] = c["k_big"] | c["ratio_bad"]
    out = ["", "## step C: for which meshes is the candidate (plain construction) not valid?", "",
           f"Rule: uniform rescale factor k <= {SI.K_MAX} and library volume / solid volume in [0.9, 1.03].  Invalid: {int(c['invalid'].sum())} of {len(c)} meshes ({c['invalid'].mean():.3f}); k > {SI.K_MAX}: {int(c['k_big'].sum())} "
           f"(median k {c[c['k_big']]['cand_rescale'].median():.2f}, max {c['cand_rescale'].max():.1f}); ratio outside the band: {int(c['ratio_bad'].sum())}.  Solid core fraction (F = 1 over filled): {int((c['solid_core_fraction'] < 0.41).sum())} meshes below 0.41, "
           f"and all {int(c['k_big'].sum())} meshes with k > {SI.K_MAX} are among them, the other {int((~c['k_big']).sum())} meshes have at least {c[~c['k_big']]['solid_core_fraction'].min():.2f}.", "",
           "| category | meshes | invalid | k > K_MAX | ratio outside | core fraction median of the invalid |", "|---|---|---|---|---|---|"]
    for cat, g in c.groupby("category"):
        if g["invalid"].any():
            out.append(f"| {cat} | {len(g)} | {int(g['invalid'].sum())} | {int(g['k_big'].sum())} | {int(g['ratio_bad'].sum())} | {g[g['invalid']]['solid_core_fraction'].median():.2f} |")
    gg = c.groupby(["masks", "scene"]).agg(n=("invalid", "size"), bad=("invalid", "sum"))
    out += ["", f"Groups (scene, mask source) with at least one invalid mesh: {int((gg['bad'] > 0).sum())} of {len(gg)}; scenes: {c[c['invalid']]['scene'].nunique()} of {c['scene'].nunique()}; groups left with fewer than 3 valid meshes: "
            f"{int(((gg['n'] - gg['bad']) < 3).sum())} (with none: {int(((gg['n'] - gg['bad']) == 0).sum())}): " + ", ".join(f"{m}/{sc} {int(r['n'] - r['bad'])} of {int(r['n'])}" for (m, sc), r in gg[(gg['n'] - gg['bad']) < 3].iterrows()), ""]
    return out


def auto_section(ok, jsonl: Path, csv_out) -> list[str]:
    """The candidate of `solid_mesh(match="auto")` (the uniform rescale up to K_MAX, a volume-matching iso-level beyond) on the meshes run again with it, against the plain construction on the same meshes."""
    import pandas as pd
    rows = {}
    for ln in Path(jsonl).read_text().splitlines():
        if ln.strip():
            r = json.loads(ln)
            if not r.get("error"):
                rows[r["file"]] = r
    if not rows:
        return []
    au = pd.DataFrame(list(rows.values()))
    keep = ["file", "cand_branch", "cand_level", "cand_rescale", "cand_ratio_lib", "cand_off_median_mm_sam", "cand_off_p95_mm_sam", "cand_off_signed_median_mm_sam", "cand_mesh_over_solid", "cand_watertight"]
    m = ok[["file", "category", "class", "cand_rescale", "cand_ratio_lib", "cand_off_median_mm_sam", "cand_off_p95_mm_sam", "cand_off_signed_median_mm_sam", "solid_core_fraction"]].rename(columns=lambda c: c if c in ("file", "category", "class", "solid_core_fraction") else "plain_" + c)
    m = m.merge(au[keep].rename(columns=lambda c: c if c == "file" else "auto_" + c), on="file")
    if csv_out:
        m.to_csv(csv_out, index=False, float_format="%.6g")
    from eval import s3f_shapein as SI
    inv = m[(m["plain_cand_rescale"] > SI.K_MAX) | (m["plain_cand_ratio_lib"] < 0.9) | (m["plain_cand_ratio_lib"] > 1.03)]
    hl = m.drop(inv.index)
    f3 = lambda v: f"{v:.3f}"                                                                           # noqa: E731
    out = ["", f"## step C: the candidate with `match=\"auto\"` (uniform rescale while k <= {SI.K_MAX}, else the iso-level that gives the solid's volume) on the meshes run again with it", "",
           f"* the {len(inv)} meshes that are invalid under the plain construction: auto uses the level branch on {int((inv['auto_cand_branch'] == 'level').sum())}; library volume / solid volume: median {f3(inv['auto_cand_ratio_lib'].median())}, min {f3(inv['auto_cand_ratio_lib'].min())}, "
           f"within [0.97, 1.03]: {int(((inv['auto_cand_ratio_lib'] >= 0.97) & (inv['auto_cand_ratio_lib'] <= 1.03)).sum())}, outside [0.9, 1.03]: {int(((inv['auto_cand_ratio_lib'] < 0.9) | (inv['auto_cand_ratio_lib'] > 1.03)).sum())}; the volume of the surface over the solid's: "
           f"min {f3(inv['auto_cand_mesh_over_solid'].min())}, max {f3(inv['auto_cand_mesh_over_solid'].max())}; distance to the raw mesh's outer wall (per-mesh median, mm at SAM scale): median {inv['auto_cand_off_median_mm_sam'].median():.2f}, max {inv['auto_cand_off_median_mm_sam'].max():.2f} "
           f"(plain: median {inv['plain_cand_off_median_mm_sam'].median():.2f}, max {inv['plain_cand_off_median_mm_sam'].max():.1f}); signed median (outside +) {inv['auto_cand_off_signed_median_mm_sam'].median():+.2f} mm",
           f"* {len(hl)} meshes that are valid under the plain construction (a sample): auto uses the rescale branch on {int((hl['auto_cand_branch'] == 'rescale').sum())}; the ratio and the distance equal the plain construction's: max |ratio difference| "
           f"{(hl['auto_cand_ratio_lib'] - hl['plain_cand_ratio_lib']).abs().max():.1e}, max |offset difference| {(hl['auto_cand_off_median_mm_sam'] - hl['plain_cand_off_median_mm_sam']).abs().max():.1e} mm",
           "* meshes that stay outside [0.9, 1.03] under auto: " + (", ".join(f"{r['file']} ({r['category']}, ratio {r['auto_cand_ratio_lib']:.2f}, core fraction {r['solid_core_fraction']:.2f})" for _, r in m[(m['auto_cand_ratio_lib'] < 0.9) | (m['auto_cand_ratio_lib'] > 1.03)].iterrows()) or "none"), ""]
    return out


def extra_sections(ok) -> list[str]:
    import pandas as pd
    """The mechanism of the under-read, the wall gap, the solids, and the checks of the candidate (step C), from the rows without an error."""
    f4 = lambda v: "n/a" if not np.isfinite(v) else f"{v:.4f}"                                       # noqa: E731
    out = ["", "## the mechanism (closed double walls: the sign layer of `Shape` leaves a positive layer at the inner wall; open cavities: the flood fill enters the cavity)", ""]
    g = ok[ok["class"] == "closed_double"]
    if len(g):
        d = (g["ratio_lib"] - g["pred_ratio_closed"]).abs()
        out += [f"* closed_double ({len(g)} meshes): ratio_lib median {f4(g['ratio_lib'].median())}; closed-form prediction 1 - 0.75 p A_inner / V median {f4(g['pred_ratio_closed'].median())}; |ratio_lib - prediction| median {f4(d.median())}, "
                f"p95 {f4(_q(d, 95))}, share below 0.02 {(d < 0.02).mean():.3f}; share of probe points 0.4 pitch inside the cavity at the inner wall with a positive field {f4(g['inner_cavity_side_pos'].median())} (median over meshes), "
                f"share of probes 0.4 pitch on the material side with a negative field {f4(g['inner_material_side_neg'].median())}"]
    g = ok[ok["class"] == "open_cavity"]
    if len(g):
        d = (g["ratio_lib"] - g["signed_over_solid"]).abs()
        out += [f"* open_cavity ({len(g)} meshes): ratio_lib median {f4(g['ratio_lib'].median())}; trimesh's signed volume over the solid's median {f4(g['signed_over_solid'].median())}; |ratio_lib - signed/solid| median {f4(d.median())}, p95 {f4(_q(d, 95))}; "
                f"share of the deep interior read as inside median {f4(g['frac_in_deep'].median())}"]
    out += ["", "## the wall gap and the library's pitch (meshes with an inner wall; local units are the mesh's own; mm = at SAM 3D's own pose scale, before the midterm's extent scale)", "",
            "| class | meshes | gap / longest extent median [p10, p90 over meshes] | gap mm median [p10, p90] | library pitch mm median | gap / library pitch median [p10, p90] | longest extent mm median |", "|---|---|---|---|---|---|---|"]
    for c in ("closed_double", "open_cavity", "other"):
        g = ok[(ok["class"] == c) & ok["gap_median"].notna()]
        if len(g):
            out.append(f"| {c} | {len(g)} | {f4(g['gap_over_ext'].median())} [{f4(_q(g['gap_over_ext'], 10))}, {f4(_q(g['gap_over_ext'], 90))}] | {g['gap_mm_sam'].median():.2f} [{_q(g['gap_mm_sam'], 10):.2f}, {_q(g['gap_mm_sam'], 90):.2f}] | "
                       f"{g['p_lib_mm_sam'].median():.2f} | {g['gap_over_plib'].median():.2f} [{_q(g['gap_over_plib'], 10):.2f}, {_q(g['gap_over_plib'], 90):.2f}] | {g['ext_max_mm_sam'].median():.0f} |")
    out += ["", "## watertight, winding and the quality of the fill-based solid", "", "| class | meshes | not watertight as given | not watertight after the cleaning | winding inconsistent | solid / convex hull median | share solid / hull < 0.5 | share < 0.7 |", "|---|---|---|---|---|---|---|---|"]
    for c in ("single_wall", "closed_double", "open_cavity", "other"):
        g = ok[ok["class"] == c]
        if len(g):
            out.append(f"| {c} | {len(g)} | {int((~g['watertight_unmerged'].astype(bool)).sum())} | {int((~g['watertight_merged'].astype(bool)).sum())} | {int((~g['winding_consistent'].astype(bool)).sum())} | {f4(g['solid_over_hull'].median())} | "
                       f"{(g['solid_over_hull'] < 0.5).mean():.3f} | {(g['solid_over_hull'] < 0.7).mean():.3f} |")
    if "cand_ratio_lib" in ok:
        c = ok[ok["cand_ratio_lib"].notna()]
        r = c["cand_ratio_lib"]
        out += ["", "## step C: the candidate input (single-wall surface of the fill-based solid, `eval.s3f_shapein`)", "",
                f"* library volume of the candidate / solid volume (the gate of run 2), {len(c)} meshes: median {f4(r.median())}, min {f4(r.min())}, max {f4(r.max())}; share within 1 % of 1: {((r - 1).abs() < 0.01).mean():.3f}; within 3 %: {((r - 1).abs() < 0.03).mean():.3f}; "
                f"below 0.9: {int((r < 0.9).sum())} meshes; by class (median): " + ", ".join(f"{k} {f4(v['cand_ratio_lib'].median())}" for k, v in c.groupby("class")),
                f"* the raw mesh for comparison: ratio_lib median {f4(c['ratio_lib'].median())}, p5 {f4(_q(c['ratio_lib'], 5))}",
                f"* the rescale factor of the construction (solid volume / marching-cubes volume, cube root): median {f4(c['cand_rescale'].median())}, min {f4(c['cand_rescale'].min())}, max {f4(c['cand_rescale'].max())}; all candidate meshes watertight: {bool(c['cand_watertight'].astype(bool).all())}"]
        if "cand_off_median" in c:
            o = c[c["cand_off_median"].notna()]
            big = o[o["cand_off_median_mm_sam"] > 0.3]
            out += [f"* distance from the candidate surface to the raw mesh's OUTER wall ({len(o)} meshes; exact point-triangle distance, 20 000 area-uniform points): per-mesh median: median over meshes {o['cand_off_median_mm_sam'].median():.3f} mm "
                    f"(p95 over meshes {_q(o['cand_off_median_mm_sam'], 95):.3f} mm, max {o['cand_off_median_mm_sam'].max():.3f}), in solid pitches {f4(o['cand_off_median_over_pitch_s'].median())}, in library pitches {f4(o['cand_off_median_over_plib'].median())}; "
                    f"per-mesh 95th percentile of the distance: median {o['cand_off_p95_mm_sam'].median():.3f} mm, p95 over meshes {_q(o['cand_off_p95_mm_sam'], 95):.3f} mm; SIGNED median (outside = +) over meshes {o['cand_off_signed_median_mm_sam'].median():+.3f} mm "
                    f"[p10 {_q(o['cand_off_signed_median_mm_sam'], 10):+.3f}, p90 {_q(o['cand_off_signed_median_mm_sam'], 90):+.3f}]; meshes with a per-mesh median above 0.3 mm: {len(big)} of {len(o)}",
                    "* offset against the solid's pitch (the construction that sets the resolution of the cached solid; `fill_voxels` fine pitch = extent / 160, coarse = extent / 48 to 64): " +
                    ", ".join(f"solid pitch / extent quartile {int(i) + 1} ({sub['pitch_s'].median() * sub['pose_scale'].median() * 1e3:.2f} mm): offset median {sub['cand_off_median_mm_sam'].median():.3f} mm, share above 0.3 mm {(sub['cand_off_median_mm_sam'] > 0.3).mean():.2f}"
                              for i, sub in o.groupby(pd.qcut(o['pitch_s'] / o['ext_max'], 4, labels=False, duplicates='drop')))]
        out += [f"* cost of building it: marching cubes {c['t_candidate_mc_s'].median():.2f} s (median), the library's `Shape` of the candidate {c['t_candidate_shape_s'].median():.2f} s, against {c['t_shape_raw_s'].median():.2f} s for the library's `Shape` of the raw mesh "
                f"(measured with 8 to 12 processes on a loaded machine; the fill-based solid is cached already)"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("meshes")
    m.add_argument("--root", default=DEFAULT_ROOT)
    m.add_argument("--work", required=True)
    m.add_argument("--workers", type=int, default=8)
    m.add_argument("--nice", type=int, default=10)
    m.add_argument("--limit", type=int, default=0)
    m.add_argument("--files", default="")
    m.add_argument("--no-candidate", action="store_true")
    m.add_argument("--match", default="rescale", choices=("rescale", "auto"), help="the candidate's construction (eval.s3f_shapein.solid_mesh match=)")
    t = sub.add_parser("tables")
    t.add_argument("--work", required=True)
    t.add_argument("--split", default="results/voldial/easy_split_v2.tsv")
    t.add_argument("--csv", required=True)
    t.add_argument("--md", required=True)
    t.add_argument("--root", default=DEFAULT_ROOT, help="the mirror (only the solid cache is read, for the core fraction of the solids)")
    t.add_argument("--auto-work", default="", help="work dir of a run with --match auto on a subset of meshes (adds the comparison section)")
    t.add_argument("--auto-csv", default="", help="rows of that comparison (numbers only)")
    a = ap.parse_args(argv)
    return cmd_meshes(a) if a.cmd == "meshes" else cmd_tables(a)


if __name__ == "__main__":
    sys.exit(main())
