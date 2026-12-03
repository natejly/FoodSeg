"""Exact-mesh scene metrics for plated scenes (tidy MPM scenes and natural bullet scenes alike).

Everything is measured on the scans' own meshes at their final pose (spec items: mesh + matrix_world), never on the
collision hulls the physics used, so the numbers are independent of the solver. Meshes of 0.15-1.6 M faces are
decimated once (quadric, `max_faces`, cached per asset; the decimation moves a surface by well under a sampling
spacing). Surfaces are sampled area-uniformly with their face normals; a sample of item i is INSIDE item j when it lies
behind the outward normal of its nearest j sample (exact for the near-surface points a penetration consists of).

Per item: tilt (scan-up axis vs vertical, and flat-axis vs vertical), visible surface fraction (any frame / mean over
frames) and what blocks the rest (other items / the dish), dish contact, support (dish / item / mixed / floating,
from the contact patches whose normal points up), contacts with other items (signed gap, penetration depth, contact
patch area). Per scene: worst penetration, contact graph, stack / lean counts, floating gap.

    scene_metrics(spec, scene_dir, mesh_cache)   -> dict (json-able)
    python -m synth.plating_metrics --scenes SPEC_DIR [SPEC_DIR ...] --out metrics.jsonl --mesh-cache DIR
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

SPACING_M = 1.0e-3
CONTACT_MM = 1.5            # surfaces closer than this are "in contact": the 1 mm sample spacing (+-0.5) plus a collision margin
SUPPORT_CELL_M = 0.003      # support is measured per 3 mm column: item i rests on X where i's underside is within SUPPORT_TOL_M above X's top surface
SUPPORT_TOL_M = 0.0025
SUPPORT_MIN_MM2 = 30.0      # less than this much item-supported area (a rim of a neighbour touched) does not make a stack
FLOAT_MM = 3.0              # no surface within this of the item: floating
MAX_FACES = 40000
VIS_TOL_M = 0.003           # a sample is visible when within 3 mm of the nearest surface in its pixel
INSIDE_K = 8                # nearest samples that must all lie behind the surface for a point to count as inside
VIS_W = 320                 # z-buffer width (px)


def euler_xyz(e) -> np.ndarray:
    cx, cy, cz = np.cos(e)
    sx, sy, sz = np.sin(e)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def _signed_volume(V: np.ndarray, F: np.ndarray) -> float:
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def load_item_local(it: dict, scene_dir: Path, mesh_cache: Path | None, max_faces: int = MAX_FACES) -> tuple[np.ndarray, np.ndarray]:
    """The item's mesh in Blender-import local coordinates (unscaled, outward winding), decimated and cached."""
    key = None
    if mesh_cache is not None and it.get("asset_id"):
        key = Path(mesh_cache) / f"{it['asset_id']}.{max_faces}.npz"
        if key.exists():
            z = np.load(key)
            return z["V"].astype(np.float64), z["F"].astype(np.int64)
    p = str(it["mesh"]) if str(it["mesh"]).startswith("/") else str(Path(scene_dir) / it["mesh"])
    if it["fmt"] == "npz":
        z = np.load(p)
        V, F = z["V"].astype(np.float64), z["F"].astype(np.int64)
    else:
        import trimesh
        from .collision import to_blender
        m = trimesh.load(p, force="mesh")
        if len(m.faces) > max_faces:
            m = m.simplify_quadric_decimation(face_count=max_faces)
        V = to_blender(np.asarray(m.vertices, np.float64), it["fmt"], it.get("up_axis", "Z"))
        F = np.asarray(m.faces, np.int64)
    if _signed_volume(V, F) < 0:
        F = F[:, ::-1]
    if key is not None:
        key.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(key, V=V.astype(np.float32), F=F.astype(np.int32))
    return V, F


def world_mesh(it: dict, scene_dir: Path, mesh_cache: Path | None) -> tuple[np.ndarray, np.ndarray]:
    V, F = load_item_local(it, scene_dir, mesh_cache)
    M = np.asarray(it["matrix_world"], float)
    Vw = V @ M[:3, :3].T + M[:3, 3]
    if np.linalg.det(M[:3, :3]) < 0:
        F = F[:, ::-1]
    return Vw, F


def samples_normals(V: np.ndarray, F: np.ndarray, rng: np.random.Generator, spacing: float) -> tuple[np.ndarray, np.ndarray]:
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    cr = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(cr, axis=1)
    nrm = cr / np.maximum(2 * area, 1e-30)[:, None]
    n = np.maximum(1, np.round(area / spacing ** 2)).astype(int)
    tri = np.repeat(np.arange(len(F)), n)
    u, v = rng.random((2, len(tri)))
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[tri] + u[:, None] * (b - a)[tri] + v[:, None] * (c - a)[tri]
    return P, nrm[tri]


class Surf:
    """Sampled surface: points, outward normals, a KD tree."""

    def __init__(self, P: np.ndarray, N: np.ndarray, spacing: float):
        self.P, self.N, self.spacing = P, N, spacing
        self.tree = cKDTree(P)

    def query(self, X: np.ndarray):
        d, i = self.tree.query(X, k=1)
        return d, i

    def signed(self, X: np.ndarray) -> np.ndarray:
        """Signed distance of points X to the sampled surface (negative inside, by the nearest sample's normal)."""
        d, i = self.tree.query(X, k=1)
        s = np.einsum("ij,ij->i", X - self.P[i], self.N[i])
        return np.where(s < 0, -d, d)


def pair_metrics(A: Surf, B: Surf) -> dict:
    """A and B are world surfaces. gap_mm < 0 means interpenetration (depth = -gap)."""
    lo = np.maximum(A.P.min(0), B.P.min(0)) - 0.01
    hi = np.minimum(A.P.max(0), B.P.max(0)) + 0.01
    if (hi < lo).any():
        d = float(A.tree.query(B.P[: min(len(B.P), 3000)], k=1)[0].min()) if len(B.P) else np.inf
        return {"gap_mm": d * 1e3, "depth_mm": 0.0, "area_mm2": 0.0, "n_contact_a": 0}
    pa = A.P[((A.P >= lo) & (A.P <= hi)).all(1)]
    pb = B.P[((B.P >= lo) & (B.P <= hi)).all(1)]
    out = {"gap_mm": float("inf"), "depth_mm": 0.0, "area_mm2": 0.0, "n_contact_a": 0}
    if not len(pa) or not len(pb):
        return out
    dab, iab = B.tree.query(pa, k=INSIDE_K)
    dba, iba = A.tree.query(pb, k=INSIDE_K)
    # inside = behind the surface for ALL of the k nearest samples: an outside point past an edge / vertex has a positive
    # dot on at least one adjacent face; (the nearest sample alone mislabels such points as 10+ mm deep)
    ina = (np.einsum("nkj,nkj->nk", pa[:, None, :] - B.P[iab], B.N[iab]) < 0).all(1)
    inb = (np.einsum("nkj,nkj->nk", pb[:, None, :] - A.P[iba], A.N[iba]) < 0).all(1)
    dab, dba = dab[:, 0], dba[:, 0]
    depth = max(float(dab[ina].max()) if ina.any() else 0.0, float(dba[inb].max()) if inb.any() else 0.0)
    gap = min(float(dab.min()), float(dba.min()))
    tol = CONTACT_MM * 1e-3
    area_a = float((dab <= tol).sum()) * A.spacing ** 2
    area_b = float((dba <= tol).sum()) * B.spacing ** 2
    out.update(gap_mm=(-depth * 1e3 if depth > 0 else gap * 1e3), depth_mm=depth * 1e3, area_mm2=0.5 * (area_a + area_b) * 1e6,
               n_contact_a=int((dab <= tol).sum()))
    return out


def _tilts(P: np.ndarray, R: np.ndarray) -> dict:
    """tilt_scan_deg: angle of the scan's own up axis from vertical (0 = capture pose, 180 = upside down);
    tilt_axis_deg: the same axis folded to 0-90 (0 = upright or upside down, 90 = lying on its side);
    tilt_flat_deg: angle of the item's thinnest principal axis from vertical, folded to 0-90 (0 = lying flat; only meaningful for flat items)."""
    up = R[:, 2]
    scan = math.degrees(math.acos(float(np.clip(up[2], -1, 1))))
    C = np.cov((P - P.mean(0)).T)
    w, E = np.linalg.eigh(C)
    ax = E[:, 0]
    flat = math.degrees(math.acos(float(np.clip(abs(ax[2]), 0, 1))))
    return {"tilt_scan_deg": scan, "tilt_axis_deg": min(scan, 180.0 - scan), "tilt_flat_deg": flat, "aspect": float(math.sqrt(w[0] / max(w[2], 1e-18)))}


def visibility(samples: list[tuple[np.ndarray, np.ndarray]], occluders: list[np.ndarray], cam: dict, w_px: int = VIS_W) -> list[dict]:
    """Per item (list of (points, labels-free)) visible fraction over the camera frames. samples[k] = (points (n,3), None);
    occluders = extra point sets (the dish). Splat z-buffer of all points; returns per item
    {vis_any, vis_mean, occ_items, occ_dish} fractions."""
    K = np.asarray(cam["K"], float)
    s = w_px / cam["width"]
    w, h = w_px, int(round(cam["height"] * s))
    fx, fy, cx, cy = K[0, 0] * s, K[1, 1] * s, (K[0, 2] - 0.5) * s, (K[1, 2] - 0.5) * s
    n_items = len(samples)
    allP = np.concatenate([p for p, _ in samples] + list(occluders))
    lab = np.concatenate([np.full(len(p), k) for k, (p, _) in enumerate(samples)] + [np.full(len(o), -1) for o in occluders])
    seen = [np.zeros(len(p), bool) for p, _ in samples]
    mean_vis = np.zeros(n_items)
    occ_items = np.zeros(n_items)
    occ_dish = np.zeros(n_items)
    cnt = np.zeros(n_items)
    off = np.cumsum([0] + [len(p) for p, _ in samples])
    for T in cam["c2w"]:
        T = np.asarray(T, float)
        q = (allP - T[:3, 3]) @ T[:3, :3]
        z = -q[:, 2]
        ok = z > 0.05
        zz = np.where(ok, z, 1.0)
        u = np.round(fx * q[:, 0] / zz + cx).astype(int)
        v = np.round(fy * -q[:, 1] / zz + cy).astype(int)
        ok &= (u >= 1) & (u < w - 1) & (v >= 1) & (v < h - 1)
        idx = np.flatnonzero(ok)
        pix = v[idx] * w + u[idx]
        zb = np.full(w * h, np.inf)
        np.minimum.at(zb, pix, z[idx])
        zb = zb.reshape(h, w)
        zmin = zb.copy()                                       # 3x3 min: a sample may sit between two occluder samples
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                zmin = np.minimum(zmin, np.roll(np.roll(zb, dy, 0), dx, 1))
        zm = zmin.ravel()[pix]
        vis = z[idx] <= zm + VIS_TOL_M
        # blocker label: label of the sample that wins the pixel
        order = np.argsort(-z[idx])
        wl = np.full(w * h, -2)
        wl[pix[order]] = lab[idx][order]
        for k in range(n_items):
            sel = (idx >= off[k]) & (idx < off[k + 1])
            if not sel.any():
                continue
            vk = vis[sel]
            seen[k][idx[sel] - off[k]] |= vk
            mean_vis[k] += float(vk.mean())
            cnt[k] += 1
            blk = wl[pix[sel]][~vk]
            if len(blk):
                occ_items[k] += float(((blk >= 0) & (blk != k)).sum()) / len(vk)
                occ_dish[k] += float((blk == -1).sum()) / len(vk)
    return [{"vis_any": float(seen[k].mean()), "vis_mean": float(mean_vis[k] / max(cnt[k], 1)),
             "occ_items": float(occ_items[k] / max(cnt[k], 1)), "occ_dish": float(occ_dish[k] / max(cnt[k], 1))} for k in range(n_items)]


def scene_metrics(spec: dict, scene_dir: Path, mesh_cache: Path | None = None, spacing: float = SPACING_M, visible: bool = True) -> dict:
    scene_dir = Path(scene_dir)
    rng = np.random.default_rng(0)
    its = [it for it in spec["items"] if it.get("matrix_world") is not None]
    surf, meshes = {}, {}
    for it in its:
        V, F = world_mesh(it, scene_dir, mesh_cache)
        P, N = samples_normals(V, F, rng, spacing)
        surf[it["id"]] = Surf(P, N, spacing)
        meshes[it["id"]] = (V, F)
    c = spec["container"]
    z = np.load(scene_dir / c["mesh"])
    CV, CF = z["V"].astype(np.float64), z["F"].astype(np.int64)
    if _signed_volume(CV, CF) < 0:
        CF = CF[:, ::-1]
    CP, CN = samples_normals(CV, CF, rng, 2.0e-3)
    dish = Surf(CP, CN, 2.0e-3)
    # dish contact / support
    out_items = {}
    tol = CONTACT_MM * 1e-3
    for it in its:
        i = it["id"]
        S = surf[i]
        M = np.asarray(it["matrix_world"], float)
        sc = float(np.cbrt(abs(np.linalg.det(M[:3, :3]))))
        R = M[:3, :3] / sc
        d, j = dish.query(S.P)
        near = d <= tol
        row = {"id": i, "name": it.get("name"), "category": it.get("category"), "volume_ml": it.get("volume_ml"),
               "dish_gap_mm": float(d.min() * 1e3), "dish_contact_mm2": float(near.sum()) * spacing ** 2 * 1e6,
               "low_z_mm": float(S.P[:, 2].min() * 1e3), "top_z_mm": float(S.P[:, 2].max() * 1e3),
               **_tilts(S.P, R)}
        out_items[i] = row
    pairs = []
    ids = [it["id"] for it in its]
    for a in range(len(ids)):
        for b in range(a + 1, len(ids)):
            pm = pair_metrics(surf[ids[a]], surf[ids[b]])
            pm.update(a=ids[a], b=ids[b])
            pairs.append(pm)
    # support per column: cells (3 mm) of item i whose underside lies within 2.5 mm above the top surface of the dish / of item j (i is resting ON it; side-by-side contact is not support)
    allp = np.concatenate([surf[i].P for i in ids] + [dish.P]) if ids else np.zeros((0, 3))
    lo_xy = allp[:, :2].min(0) - SUPPORT_CELL_M if len(allp) else np.zeros(2)
    shp = (np.ceil((allp[:, :2].max(0) - lo_xy) / SUPPORT_CELL_M).astype(int) + 2) if len(allp) else (1, 1)

    def cells(P, fn):
        g = np.floor((P[:, :2] - lo_xy) / SUPPORT_CELL_M).astype(int)
        M = np.full(tuple(shp), np.nan)
        flat = g[:, 0] * shp[1] + g[:, 1]
        order = np.argsort(flat)
        fz, zz = flat[order], P[order, 2]
        u, st = np.unique(fz, return_index=True)
        red = fn.reduceat(zz, st)
        M.ravel()[u] = red
        return M
    top = {i: cells(surf[i].P, np.maximum) for i in ids}
    bot = {i: cells(surf[i].P, np.minimum) for i in ids}
    dtop = cells(dish.P, np.maximum)
    cell_mm2 = SUPPORT_CELL_M ** 2 * 1e6
    for i in ids:
        on_dish = np.isfinite(bot[i]) & np.isfinite(dtop) & (bot[i] - dtop <= SUPPORT_TOL_M) & (bot[i] - dtop >= -0.004)
        out_items[i]["dish_support_mm2"] = float(on_dish.sum()) * cell_mm2
    for i in ids:
        up_items = 0.0
        contacts = []
        floating = out_items[i]["dish_gap_mm"] > FLOAT_MM
        for j in ids:
            if j == i:
                continue
            both = np.isfinite(bot[i]) & np.isfinite(top[j])
            on = both & (bot[i] - top[j] <= SUPPORT_TOL_M) & (bot[i] - top[j] >= -0.004)
            up_items += float(on.sum()) * cell_mm2
            pr = next(p for p in pairs if {p["a"], p["b"]} == {i, j})
            if pr["gap_mm"] <= CONTACT_MM:
                contacts.append({"item": j, "gap_mm": pr["gap_mm"], "depth_mm": pr["depth_mm"], "area_mm2": pr["area_mm2"]})
            floating = floating and pr["gap_mm"] > FLOAT_MM
        if up_items < SUPPORT_MIN_MM2:
            up_items = 0.0
        up_dish = out_items[i]["dish_support_mm2"]
        tot = up_items + up_dish
        frac = up_items / tot if tot > 0 else 0.0
        sup = "floating" if floating else ("item" if frac >= 0.6 else ("mixed" if frac >= 0.1 else "dish"))
        out_items[i].update(contacts=contacts, n_contacts=len(contacts), touching=bool(contacts), support=sup,
                            support_item_frac=frac, item_support_mm2=up_items,
                            contact_area_mm2=float(sum(c_["area_mm2"] for c_ in contacts)),
                            max_depth_mm=float(max([c_["depth_mm"] for c_ in contacts] + [0.0])),
                            min_gap_to_items_mm=float(min([p["gap_mm"] for p in pairs if i in (p["a"], p["b"])] + [1e9])))
        row = out_items[i]
        row["leaning"] = bool(row["touching"] and row["tilt_axis_deg"] > 20.0 and row["tilt_flat_deg"] > 20.0)
    vis = []
    if visible and "camera" in spec and ids:
        pts = [(surf[i].P, None) for i in ids]
        vis = visibility(pts, [dish.P], spec["camera"])
        for i, v in zip(ids, vis):
            out_items[i].update(v)
            out_items[i]["hidden_frac"] = 1.0 - v["vis_any"]
    worst = max(pairs, key=lambda p: p["depth_mm"]) if pairs else None
    return {"scene_id": spec.get("scene_id"), "container": c["kind"], "n_items": len(ids),
            "items": [out_items[i] for i in ids], "pairs": pairs,
            "max_penetration_mm": float(worst["depth_mm"]) if worst else 0.0,
            "worst_pair": [worst["a"], worst["b"]] if worst else None,
            "n_touching_pairs": int(sum(p["gap_mm"] <= CONTACT_MM for p in pairs)),
            "n_stacked": int(sum(out_items[i]["support"] in ("item", "mixed") for i in ids)),
            "n_leaning": int(sum(out_items[i]["leaning"] for i in ids)),
            "n_floating": int(sum(out_items[i]["support"] == "floating" for i in ids)),
            "max_floating_mm": float(max(min(out_items[i]["dish_gap_mm"], out_items[i]["min_gap_to_items_mm"]) for i in ids)) if ids else 0.0,
            "spacing_mm": spacing * 1e3}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenes", nargs="+", required=True, help="spec directories (contain spec.json)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--mesh-cache", default=None)
    ap.add_argument("--no-visible", action="store_true")
    a = ap.parse_args(argv)
    with open(a.out, "a") as f:
        for d in a.scenes:
            d = Path(d)
            if not (d / "spec.json").exists():
                print(d.name, "no spec.json, skipped", flush=True)
                continue
            spec = json.loads((d / "spec.json").read_text())
            try:
                r = scene_metrics(spec, d, Path(a.mesh_cache) if a.mesh_cache else None, visible=not a.no_visible)
            except Exception as e:  # noqa: BLE001  one broken scene must not stop the set
                print(d.name, "FAILED", repr(e), flush=True)
                continue
            f.write(json.dumps(r) + "\n")
            f.flush()
            print(d.name, "pen", round(r["max_penetration_mm"], 2), "touch", r["n_touching_pairs"], "stack", r["n_stacked"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
