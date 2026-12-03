"""Opt-in pools of openly licensed assets (Poly Haven, Google Scanned Objects, ambientCG).

Nothing here is read unless a pool is asked for (`synth.batch --open-index INDEX --asset-pool polyhaven_food
--dish-pool gso,polyhaven --hdri-pool polyhaven --table-pool polyhaven,ambientcg`), so the default generator is
unchanged. The index (`assets_open.jsonl`, one record per downloaded item, written by `eval.openassets_ingest`) holds:

  food       role "food", pool_kind "asset", pool "polyhaven_food". Same fields as `assets.index_online` plus
             `mass_source: "density_table"` (NO measured weight: mass = volume x the project's density table by name, so
             these are valid for volume / segmentation work and NOT for density or calorie truth), `density_g_ml`,
             `size_check`, `closure`, `open_ok` (False = rejected, `open_reason` says why).
  dish       role "container", pool_kind "dish", pool "gso" | "polyhaven". Adds the measured dish (rim diameter, depth,
             radial wall profile, symmetry class, interior closed) and `container_fit`, a `geometry.Container` fitted to
             the measured profile, which the placement code (mesh_place, spec_hard) uses as the dish's stand-in.
  hdri       role "hdri", pool_kind "hdri": path of the 2k .hdr.
  table      role "surface", pool_kind "table": dir with diffuse.jpg / rough.jpg / normal_gl.jpg + tile_m.

Metric scale is checked, never repaired: a food outside its plausible size range is flagged (`size_check`) and left
at the published scale. Downloaded files are untrusted: only trimesh / PIL parse them, nothing is executed.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

POOLS: dict[str, dict[str, str]] = {          # pool_kind -> pool name -> raw source directory name
    "asset": {"polyhaven_food": "polyhaven"},
    "dish": {"gso": "gso", "polyhaven": "polyhaven"},
    "hdri": {"polyhaven": "polyhaven_hdri"},
    "table": {"polyhaven": "polyhaven_surface", "ambientcg": "ambientcg"},
}
SIZE_TOL = (0.85, 1.15)                         # a size is plausible within [lo x 0.85, hi x 1.15] of asset_qa's range


# ---------------------------------------------------------------------------------------------------- pools
def parse_pools(s: str | list[str] | None) -> list[str]:
    if not s:
        return []
    items = s if isinstance(s, (list, tuple)) else str(s).split(",")
    return [x.strip() for x in items if x.strip()]


def load_open_index(path: str | Path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]


def select_pool(recs: list[dict], kind: str, names: str | list[str] | None) -> list[dict]:
    """Accepted (`open_ok`) records of the named pools of one kind; unknown pool names raise."""
    names = parse_pools(names)
    bad = [n for n in names if n not in POOLS[kind]]
    if bad:
        raise ValueError(f"unknown {kind} pool(s) {bad}; known: {sorted(POOLS[kind])}")
    return [r for r in recs if r.get("pool_kind") == kind and r.get("pool") in names and r.get("open_ok", False)]


def hdri_paths(recs: list[dict], names) -> list[str]:
    return sorted(r["path"] for r in select_pool(recs, "hdri", names) if Path(r["path"]).is_file())


def table_entries(recs: list[dict], names) -> list[dict]:
    """Entries in the shape `synth.batch` gives `sample_scene_hard(surfaces=...)`: {dir, kind, tile_m}."""
    return [{"dir": r["path"], "kind": r["kind"], "tile_m": float(r["tile_m"])}
            for r in select_pool(recs, "table", names) if (Path(r["path"]) / "diffuse.jpg").is_file()]


# ---------------------------------------------------------------------------------------------------- meshes
def load_zup(path: str | Path, fmt: str):
    """(trimesh.Trimesh in metres, Z up, merged; list of (geometry, transform) pieces for texture stats).
    glTF is Y up (Blender's importer maps (x, y, z) -> (x, -z, y)); OBJ is read as it is (Z up, as in `assets.index_online`)."""
    import trimesh
    s = trimesh.load(str(path))
    if isinstance(s, trimesh.Scene):
        pieces = [(g, s.graph.get(n)[0]) for n in s.graph.nodes_geometry for g in [s.geometry[s.graph[n][1]]]]
        m = s.to_mesh() if hasattr(s, "to_mesh") else trimesh.util.concatenate(s.dump())
    else:
        pieces, m = [(s, np.eye(4))], s
    V = np.asarray(m.vertices, float)
    if fmt in ("gltf", "glb"):
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
    z = trimesh.Trimesh(V, np.asarray(m.faces), process=False)
    return z, pieces


def weld_close(m) -> tuple[object, str]:
    """Weld coincident vertices (1 um), drop degenerate / duplicate faces and tiny stray pieces (< 0.5 % of the faces, e.g.
    a lone triangle left by the scan), fill holes. -> (mesh, closure) where closure is closed | closed_after_weld |
    closed_after_sliver_removal | closed_after_fill | open. Only the measurement copy is repaired; the asset file is untouched."""
    import trimesh
    if m.is_watertight:
        return m, "closed"
    w = trimesh.Trimesh(m.vertices.copy(), m.faces.copy(), process=False)
    w.merge_vertices(digits_vertex=6)
    w.update_faces(w.nondegenerate_faces())
    w.update_faces(w.unique_faces())
    w.remove_unreferenced_vertices()
    if w.is_watertight:
        return w, "closed_after_weld"
    parts = trimesh.graph.connected_components(w.face_adjacency, nodes=np.arange(len(w.faces)), min_len=1)
    keep = np.concatenate([p for p in parts if len(p) >= 0.005 * len(w.faces)]) if len(parts) > 1 else None
    if keep is not None and len(keep) < len(w.faces):
        w.update_faces(np.isin(np.arange(len(w.faces)), keep))
        w.remove_unreferenced_vertices()
        if w.is_watertight:
            return w, "closed_after_sliver_removal"
    trimesh.repair.fill_holes(w)
    return (w, "closed_after_fill") if w.is_watertight else (w, "open")


def bodies(m, min_frac: float = 0.03) -> int:
    """Connected bodies holding at least min_frac of the faces (a bunch / a tray of items is not one asset)."""
    import trimesh
    parts = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(m.faces)), min_len=1)
    return int(sum(len(p) >= min_frac * len(m.faces) for p in parts))


def texture_lab(pieces) -> dict | None:
    """Mean CIELAB of the base colour over the texels the UVs use (project's qa_colour code), weighted by used texels;
    plus flags for a missing-texture magenta, near-black and near-white. Meshes with only a base colour factor use it."""
    from . import qa_colour
    labs, ws, how = [], [], "texture"
    for g, _ in pieces:
        mat = getattr(getattr(g, "visual", None), "material", None)
        img = getattr(mat, "baseColorTexture", None) if mat is not None else None
        if img is None and mat is not None:
            img = getattr(mat, "image", None)
        uv = getattr(getattr(g, "visual", None), "uv", None)
        if img is not None and uv is not None and len(g.faces):
            size = 256
            a = np.asarray(img.convert("RGB").resize((size, size)))
            uvt = np.asarray(uv)[np.asarray(g.faces)]            # (F, 3, 2), v up
            m = qa_colour.used_texel_mask(uvt.astype(np.float32), size)
            if m.sum() >= 16:
                labs.append(qa_colour.rgb_to_lab(a[m]).mean(0))
                ws.append(float(m.sum()))
                continue
        col = getattr(mat, "main_color", None) if mat is not None else None
        if col is not None:
            labs.append(qa_colour.rgb_to_lab(np.asarray(col[:3], np.uint8)))
            ws.append(1.0)
            how = "factor"
    if not labs:
        return None
    lab = np.average(np.asarray(labs), axis=0, weights=ws)
    rgb = (qa_colour.lab_to_rgb(lab) * 255).round()
    return {"lab": lab.round(2).tolist(), "srgb": rgb.astype(int).tolist(), "source": how,
            "chroma": float(np.hypot(lab[1], lab[2])), "hue_deg": float(np.degrees(np.arctan2(lab[2], lab[1]))),
            "magenta": bool(rgb[0] > 200 and rgb[2] > 200 and rgb[1] < 70), "near_black": bool(lab[0] < 12),
            "near_white": bool(lab[0] > 97)}


def size_check(category: str, ext_m) -> dict:
    """Largest dimension against asset_qa's plausible range for the category (cm). Flag, never rescale."""
    from .asset_qa import _parse_expected
    exp = _parse_expected().get(category.lower())
    d = float(max(ext_m)) * 100.0
    if not exp:
        return {"max_dim_cm": round(d, 1), "range_cm": None, "verdict": "no_reference"}
    lo, hi = exp["lo"], exp["hi"]
    v = "plausible" if lo * SIZE_TOL[0] <= d <= hi * SIZE_TOL[1] else ("too_large" if d > hi * SIZE_TOL[1] else "too_small")
    return {"max_dim_cm": round(d, 1), "range_cm": [lo, hi], "verdict": v, "ratio_to_hi": round(d / hi, 2)}


def density_info(name: str) -> dict:
    """The density the project's tables give by name: the generator's table (`synth.density`, used for mass) and, when
    importable, the real-meal table (`foodscan.density_table.lookup`)."""
    from .density import DENSITY, density_for, _norm
    c = _norm(name)
    hit = [k for k in DENSITY if k in c or c in k]
    out = {"density_g_ml": float(density_for(name)), "density_hit": max(hit, key=len) if hit else None}
    try:
        from foodscan.density_table import lookup
        d, src, conf = lookup(name)
        out.update(foodscan_density_g_ml=float(d), foodscan_conf=float(conf), foodscan_source=str(src)[:80])
    except Exception:       # noqa: BLE001  (foodscan not on the path, or the CSV is not deployed)
        pass
    return out


# ---------------------------------------------------------------------------------------------------- dishes
def _heightfield(m, cell: float, spacing: float, seed: int = 0):
    """Top surface height (max z of surface samples) on a square grid centred on the bbox centre; NaN where no sample."""
    import trimesh
    lo, hi = m.bounds
    c = (lo[:2] + hi[:2]) / 2
    n = int(np.ceil(max(hi[0] - lo[0], hi[1] - lo[1]) / cell)) + 4
    n += n % 2
    pts, _ = trimesh.sample.sample_surface(m, int(min(1_500_000, max(20_000, m.area / spacing ** 2))), seed=seed)
    ij = np.floor((pts[:, :2] - c) / cell + n / 2).astype(int)
    ok = (ij >= 0).all(1) & (ij < n).all(1)
    H = np.full(n * n, -np.inf)
    np.maximum.at(H, ij[ok, 0] * n + ij[ok, 1], pts[ok, 2])
    H = H.reshape(n, n)
    H[~np.isfinite(H)] = np.nan
    xs = (np.arange(n) - n / 2 + 0.5) * cell
    R = np.hypot(xs[:, None], xs[None, :])
    return H, R, c


def fit_container(profile_r: np.ndarray, profile_z: np.ndarray, kind: str, r_in: float, r_fit: float, r_out: float,
                  rim_z: float, floor_z: float) -> dict:
    """geometry.Container parameters fitted to the measured inner profile (z above the table, r from the axis, metres).
    bowl: floor + (H - floor)(r/R)^q (q by 1-D search); plate: flat well to well_r then a smoothstep to the rim."""
    from .geometry import Container
    ok = np.isfinite(profile_z) & (profile_r <= r_fit)
    r, z = profile_r[ok], profile_z[ok]
    best = None
    for k in np.linspace(0.92, 1.08, 9):
        Rk = r_in * k
        if kind == "bowl":
            cands = [Container("bowl", R=Rk, H=rim_z, floor=floor_z, q=float(q), rim_w=max(r_out - Rk, 0.0))
                     for q in np.linspace(1.0, 12.0, 56)]
        else:
            cands = [Container("plate", R=Rk, H=rim_z, floor=floor_z, well_r=float(wf * Rk), rim_w=max(r_out - Rk, 0.0))
                     for wf in np.linspace(0.0, 0.9, 46)]
        for c in cands:
            e = c.z_in(r) - z
            sc_ = float(np.sqrt(np.mean(e ** 2)))
            if best is None or sc_ < best[0]:
                best = (sc_, c, float(np.abs(e).max()))
    s, c, mx = best
    c.foot_r = 0.6 * r_in
    return {**c.to_json(), "fit_rms_mm": round(s * 1e3, 2), "fit_max_mm": round(mx * 1e3, 2)}


def _chamfer_to(tree, P: np.ndarray) -> np.ndarray:
    return tree.query(P, k=1)[0]


def symmetry_scan(w, n: int = 200000, seed: int = 0) -> dict:
    """Rotational symmetry of the surface about the vertical axis through the bbox centre (refined by a small search of
    the axis position): distance from the surface samples rotated by an angle to the original samples (mm, p95). A
    solid of revolution gives about the sample spacing; continuous symmetry is tested at 5 odd angles, C4 / C2 at 90 / 180."""
    import trimesh
    from scipy.spatial import cKDTree
    P, _ = trimesh.sample.sample_surface(w, n, seed=seed)
    tree = cKDTree(P)

    def rot(Q, ang, c):
        ca, sa = np.cos(ang), np.sin(ang)
        d = Q[:, :2] - c
        return np.column_stack([c[0] + ca * d[:, 0] - sa * d[:, 1], c[1] + sa * d[:, 0] + ca * d[:, 1], Q[:, 2]])

    def cost(c):
        return float(np.mean(_chamfer_to(tree, rot(P[::25], np.pi, np.asarray(c)))))

    c0 = np.zeros(2)
    best = (cost(c0), c0)
    for step in (0.002, 0.0007):
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                c = best[1] + step * np.array([dx, dy])
                v = cost(c)
                if v < best[0]:
                    best = (v, c)
    c = best[1]
    p95 = lambda ang: float(np.percentile(_chamfer_to(tree, rot(P[::4], ang, c)), 95))     # noqa: E731
    cont = max(p95(np.radians(a)) for a in (37.0, 71.0, 113.0, 151.0, 222.0))
    c4, c2 = p95(np.pi / 2), p95(np.pi)
    ref = float(np.percentile(tree.query(P[::20], k=2)[0][:, 1], 95))          # sample spacing floor
    return {"axis_offset_mm": [round(float(x) * 1e3, 1) for x in c], "cont_p95_mm": round(cont * 1e3, 2),
            "c4_p95_mm": round(c4 * 1e3, 2), "c2_p95_mm": round(c2 * 1e3, 2), "spacing_p95_mm": round(ref * 1e3, 2)}


SYM_STRICT_M = 0.0015   # p95 distance of the rotated surface to the original: a solid of revolution to the sampling floor (~0.7 mm)
SYM_TOL_M = 0.0040      # scan / seam imperfections of a nominally symmetric dish stay below this; hand-carved dishes are 6-20 mm


def dish_measure(m, cell: float = 0.002, spacing: float = 0.0006, seed: int = 0) -> dict:
    """Rim diameter, depth, wall profile, symmetry and interior closure of a dish mesh (trimesh, metres, Z up, any
    placement: it is moved to rest on z = 0 with its axis, found by a symmetry search, on the origin, as render.py
    places it by bbox centre). The rim is found per azimuth ray on a top-surface height field (2 mm cells): the first
    radius within 1.5 mm of that ray's crest."""
    import trimesh
    m = trimesh.Trimesh(m.vertices - np.array([*((m.bounds[0][:2] + m.bounds[1][:2]) / 2), m.bounds[0][2]]),
                        m.faces, process=False)
    w, closure = weld_close(m)
    sym_s = symmetry_scan(w, seed=seed)
    off = np.asarray(sym_s["axis_offset_mm"]) * 1e-3
    w = trimesh.Trimesh(w.vertices - np.array([off[0], off[1], 0.0]), w.faces, process=False)
    ext = m.extents
    H, R, _ = _heightfield(w, cell, spacing, seed)
    n = H.shape[0]
    valid = np.isfinite(H)
    r_max = float(np.hypot(w.vertices[:, 0], w.vertices[:, 1]).max())
    # rim contour: per azimuth ray
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
    rs = np.arange(0.0, r_max + cell, cell / 2)
    r_in, z_crest = np.zeros(len(th)), np.zeros(len(th))
    for k, t in enumerate(th):
        ii = np.clip(np.floor(rs * np.cos(t) / cell + n / 2).astype(int), 0, n - 1)
        jj = np.clip(np.floor(rs * np.sin(t) / cell + n / 2).astype(int), 0, n - 1)
        h = H[ii, jj]
        if not np.isfinite(h).any():
            continue
        z_crest[k] = np.nanmax(h)
        r_in[k] = rs[np.nanargmax(np.where(np.isfinite(h), h >= z_crest[k] - 0.0015, False))]
    rim_z = float(np.median(z_crest))
    r_eq = float(np.sqrt(np.mean(r_in ** 2)))                                 # equal-area radius of the rim contour
    r_lo = float(r_in.min())
    r_out_eq = float(np.sqrt(valid.sum() * cell ** 2 / np.pi))                # equal-area radius of the outline
    # radial median profile of the top surface (inside the rim contour: the fit and the wall angle)
    edges = np.arange(0.0, r_max + 0.0025, 0.0025)
    bi = np.digitize(R[valid], edges) - 1
    hv = H[valid]
    prof_z = np.array([np.median(hv[bi == k]) if (bi == k).sum() >= 3 else np.nan for k in range(len(edges) - 1)])
    prof_r = 0.5 * (edges[:-1] + edges[1:])
    inner = valid & (R <= 0.6 * r_lo)
    floor_z = float(np.percentile(H[inner], 5)) if inner.any() else float(np.nanmin(prof_z))
    # interior closure: coverage of the well by surface samples, open edges lying on the inner surface, top-surface normals
    well = R <= r_lo
    cov = float(valid[well].mean()) if well.any() else 0.0
    open_len = 0.0
    if closure != "closed":
        be = trimesh.grouping.group_rows(w.edges_sorted, require_count=1)
        if len(be):
            e = w.vertices[w.edges[be]]
            mid, ln = e.mean(1), np.linalg.norm(e[:, 0] - e[:, 1], axis=1)
            rr = np.hypot(mid[:, 0], mid[:, 1])
            ok = np.isfinite(prof_z)
            zz = np.interp(rr, prof_r[ok], prof_z[ok])
            open_len = float(ln[(rr <= r_lo) & (mid[:, 2] >= zz - 0.0015)].sum())
    import trimesh as _t
    Ps, fi = _t.sample.sample_surface(w, 60000, seed=seed)
    cellz = H[np.clip(np.floor(Ps[:, 0] / cell + n / 2).astype(int), 0, n - 1),
              np.clip(np.floor(Ps[:, 1] / cell + n / 2).astype(int), 0, n - 1)]
    top = (np.hypot(Ps[:, 0], Ps[:, 1]) <= r_lo) & (Ps[:, 2] >= cellz - 0.0003)
    up = float((w.face_normals[fi][top][:, 2] > 0).mean()) if top.any() else 0.0
    height = float(ext[2])
    kind = "bowl" if height > 0.25 * float(min(ext[:2])) else "plate"
    # symmetry class (geometry only; printed patterns can still break it in appearance)
    strict, tol = SYM_STRICT_M * 1e3, SYM_TOL_M * 1e3
    sym = ("continuous" if sym_s["cont_p95_mm"] <= strict else "approx_continuous" if sym_s["cont_p95_mm"] <= tol else
           "C4" if sym_s["c4_p95_mm"] <= tol else "C2" if sym_s["c2_p95_mm"] <= tol else "none")
    keep = np.isfinite(prof_z)
    sel = keep & (prof_r <= r_lo)
    capacity = float(np.clip(rim_z - H[valid & well], 0, None).sum() * cell ** 2 * 1e6)
    fit = fit_container(prof_r, prof_z, kind, r_eq, r_lo, r_out_eq, rim_z, floor_z)
    pr = np.linspace(0, r_eq, 12)
    wall_angle = (round(float(np.degrees(np.arctan(np.max(np.abs(np.diff(prof_z[sel]))) / 0.0025))), 1)
                  if sel.sum() > 2 else 0.0)
    return {
        "kind": kind, "closure": closure, "volume_ml": float(abs(w.volume) * 1e6) if closure != "open" else None,
        "extent_mm": (ext * 1e3).round(1).tolist(), "height_mm": round(height * 1e3, 1),
        "outer_diameter_mm": round(float(np.mean(ext[:2])) * 1e3, 1),
        "rim_inner_diameter_mm": round(2 * r_eq * 1e3, 1),
        "rim_diameter_range_mm": [round(2 * float(r_in.min()) * 1e3, 1), round(2 * float(r_in.max()) * 1e3, 1)],
        "rim_width_min_mm": round(float((r_in + np.roll(r_in, 36)).min()) * 1e3, 1),
        "depth_mm": round((rim_z - floor_z) * 1e3, 1), "depth_ratio": round(height / float(min(ext[:2])), 3),
        "capacity_ml": round(capacity, 0), "roundness": round(float(r_out_eq / r_max), 3),
        "profile_mm": [[round(float(a) * 1e3, 1), round(float(b) * 1e3, 1)]
                       for a, b in zip(pr, np.interp(pr, prof_r[keep], prof_z[keep]))],
        "wall_angle_deg": wall_angle, "symmetry": sym, "rot_symmetric": sym in ("continuous", "approx_continuous"), **sym_s,
        "interior_coverage": round(cov, 4), "interior_open_edge_mm": round(open_len * 1e3, 1),
        "top_up_normal_frac": round(up, 3),
        "interior_clean": bool(cov >= 0.995 and open_len < 1e-3 and up >= 0.9),
        "container_fit": fit,
    }


# ---------------------------------------------------------------------------------------------------- batch hook
def add_cli_args(ap) -> None:
    """The four opt-in pool flags of synth.batch (all default off: nothing changes unless one is given)."""
    ap.add_argument("--open-index", default=None, metavar="PATH",
                    help="assets_open.jsonl from eval.openassets_ingest (needed by the pool flags below; docs/OPEN_ASSETS.md)")
    ap.add_argument("--asset-pool", default=None, metavar="NAMES",
                    help=f"comma list, adds open foods to the pool: {', '.join(POOLS['asset'])} (mass_source density_table: no weighed mass)")
    ap.add_argument("--dish-pool", default=None, metavar="NAMES",
                    help=f"comma list, adds open scanned dishes (role container): {', '.join(POOLS['dish'])}")
    ap.add_argument("--hdri-pool", default=None, metavar="NAMES",
                    help=f"comma list, REPLACES the HDRI list with the open index's accepted HDRIs: {', '.join(POOLS['hdri'])}")
    ap.add_argument("--table-pool", default=None, metavar="NAMES",
                    help=f"comma list, REPLACES the tabletop list with the open index's accepted textures: {', '.join(POOLS['table'])}")


def apply_cli(args, assets: list[dict], hdris, surfaces):
    """-> (assets, hdris, surfaces) with the requested pools applied; unchanged when no pool flag is given."""
    wanted = {k: parse_pools(getattr(args, f"{k}_pool", None)) for k in ("asset", "dish", "hdri", "table")}
    if not any(wanted.values()):
        return assets, hdris, surfaces
    if not args.open_index:
        raise SystemExit("--asset-pool / --dish-pool / --hdri-pool / --table-pool need --open-index")
    recs = load_open_index(args.open_index)
    add = select_pool(recs, "asset", wanted["asset"]) + select_pool(recs, "dish", wanted["dish"])
    if add:
        ids = {r["id"] for r in add}
        assets = [a for a in assets if a.get("id") not in ids] + add
    if wanted["hdri"]:
        hdris = hdri_paths(recs, wanted["hdri"])
    if wanted["table"]:
        surfaces = table_entries(recs, wanted["table"])
    print(f"open pools: +{len(add)} assets ({sum(r['pool_kind'] == 'asset' for r in add)} food, "
          f"{sum(r['pool_kind'] == 'dish' for r in add)} dish), hdris {None if hdris is None else len(hdris)}, "
          f"surfaces {len(surfaces)}", flush=True)
    return assets, hdris, surfaces
