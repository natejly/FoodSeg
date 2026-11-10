"""Multi-view fusion in the scan world frame (Experiment C): visual hull from ALL scan frames, fused SAM 3D meshes,
hull-carved meshes, LiDAR height-map. Whole-item estimates through common.evaluate.
    python fusion.py [base|more]            # -> results/sam3d_real_improve/fusion_<ds>/{results.*,sensitivity.md,pose_per_frame.json}
Grid: plane frame (u,v in plane, h = x@n + d above the table), voxel pitch PITCH (1.5 mm), h >= 0 (table-bounded).
Hull rule: a voxel is carved in a view if it projects into the image and further than `dil` px from this item's SAM 3
mask; removed when carved in >= k views (or >= FRAC of the views that see it). Pixels of the OTHER food item are
"unknown" (the voxel may be hidden behind it) UNLESS the voxel is in front of that pixel's observed depth by more than
OTHER_TOL (then it is free space and is carved too). OTHER_TOL=None restores the old rule (other-food pixels skipped). Voxels under another item's observed LiDAR
top (other_items_occ) are also excluded from the hull.
"""
import json, os, sys
from functools import lru_cache
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from common import evaluate, scans_dir, root, MODES
from baseline import baseline_row

PITCH = 0.0015
DILS = (0, 1, 2, 3, 5)
KS = (1, 2, 3, 5)
FRAC = 0.10
DEF_D, DEF_K = 2, 2
OTHER_TOL = None if os.environ.get("S3D_OLD_CARVE") else 0.01         # m; None (or env S3D_OLD_CARVE=1) = old rule
ARKIT_TO_CV = np.diag([1.0, -1.0, -1.0, 1.0])
OUT_FIG = root() / "results" / "sam3d_real_improve" / "fusion"


# ---------------------------------------------------------------- scan frames
@lru_cache(maxsize=4)
def scan_frames(scan):
    """[(index, T_cw 4x4 OpenCV, K 960x720, label map uint8 720x960, depth m (h,w) or None)] for tracking=normal frames that have a mask."""
    sd = scans_dir() / scan
    out = []
    for line in open(sd / "frames.jsonl"):
        r = json.loads(line)
        mp = sd / "masks" / f"{r['index']:06d}.png"
        if r.get("trackingState") != "normal" or not mp.exists():
            continue
        K = np.array(r["intrinsics"], float) * (960 / r["imageWidth"]); K[2, 2] = 1
        dp = sd / "depth" / f"{r['index']:06d}.f32"
        D = np.fromfile(dp, np.float32).reshape(r["depthHeight"], r["depthWidth"]) if dp.exists() else None
        out.append((r["index"], np.array(r["transform"], float) @ ARKIT_TO_CV, K, np.array(Image.open(mp)), D))
    return out


class Grid:
    """Plane-frame voxel grid. Axes u2,v2 in plane, n = up; voxel centre (i,j,k) -> o + (idx+.5)*p in (u,v,h)."""
    def __init__(self, item, margin=0.03, p=PITCH):
        n = item.n
        u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0]); u2 /= np.linalg.norm(u2)
        v2 = np.cross(n, u2)
        self.n, self.d, self.u2, self.v2, self.p = n, item.d, u2, v2, p
        uvh = self.to_uvh(item.P)
        lo, hi = uvh.min(0) - margin, uvh.max(0) + margin
        lo[2] = 0.0; hi[2] = uvh[:, 2].max() + 0.02
        self.o = lo
        self.shape = tuple(np.ceil((hi - lo) / p).astype(int))
        ii = np.stack(np.meshgrid(*[np.arange(s) for s in self.shape], indexing="ij"), -1).reshape(-1, 3)
        self.uvh = lo + (ii + .5) * p
        self.world = self.from_uvh(self.uvh)
        self.item_xy = uvh[:, :2].mean(0)

    def to_uvh(self, X):
        return np.stack([X @ self.u2, X @ self.v2, X @ self.n + self.d], 1)

    def from_uvh(self, Y):
        return Y[:, :1] * self.u2 + Y[:, 1:2] * self.v2 + (Y[:, 2:] - self.d) * self.n

    def vol_ml(self, occ):
        return float(occ.sum()) * self.p ** 3 * 1e6


def project(Xw, T, K):
    Xc = (Xw - T[:3, 3]) @ T[:3, :3]
    z = Xc[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = K[0, 0] * Xc[:, 0] / z + K[0, 2] - .5
        v = K[1, 1] * Xc[:, 1] / z + K[1, 2] - .5
    return u, v, z


def pose_check(item, frames, iid):
    """Per frame: fraction of item LiDAR pts inside the (2px-dilated) mask, median px distance of pts to the mask,
    mask area. Poor in-mask fractions mean ARKit drift / mask failure."""
    rows = {}
    P = item.P[:: max(1, len(item.P) // 4000)]
    for idx, T, K, lab, _ in frames:
        m = lab == iid; area = int(m.sum())
        u, v, z = project(P, T, K)
        ok = (z > 0.05) & (u >= 0) & (u < 960) & (v >= 0) & (v < 720)
        if area == 0 or ok.mean() < 0.5:
            rows[idx] = dict(area=area, inmask=float("nan"), dist_px=float("nan")); continue
        dist = ndi.distance_transform_edt(~m)
        dd = dist[np.round(v[ok]).astype(int).clip(0, 719), np.round(u[ok]).astype(int).clip(0, 959)]
        rows[idx] = dict(area=area, inmask=float((dd <= 2).mean()), dist_px=float(np.median(dd)))
    return rows


def view_carve(Xw, T, K, lab, iid, others, depth=None):
    """One view of the hull rule. Returns (ok, dist, oth): ok = voxel gives evidence (in image, and not on another item
    unless it lies in front of that item's observed depth by > OTHER_TOL), dist = px distance to this item's mask,
    oth = projects onto another item's pixel (diagnostics)."""
    u, v, z = project(Xw, T, K)
    ui, vi = np.round(u).astype(int), np.round(v).astype(int)
    ok = (z > 0.05) & (ui >= 0) & (ui < 960) & (vi >= 0) & (vi < 720)
    ui, vi = ui.clip(0, 959), vi.clip(0, 719)
    oth = ok & np.isin(lab[vi, ui], others)
    ok &= ~oth
    if OTHER_TOL is not None and depth is not None:
        dh, dw = depth.shape
        dobs = depth[(vi * dh // 720).clip(0, dh - 1), (ui * dw // 960).clip(0, dw - 1)]
        ok |= oth & (dobs > 0) & (z < dobs - OTHER_TOL)
    return ok, ndi.distance_transform_edt(lab != iid)[vi, ui], oth


def carve_counts(grid, frames, iid, valid):
    """viol[d] (uint16 per voxel) = #views carving it at dilation d, seen = #views that see it (see view_carve)."""
    others = [i for i in (1, 2) if i != iid]
    N = len(grid.world)
    viol = {d: np.zeros(N, np.uint16) for d in DILS}; seen = np.zeros(N, np.uint16)
    for idx, T, K, lab, depth in frames:
        if idx not in valid:
            continue
        ok, dist, _ = view_carve(grid.world, T, K, lab, iid, others, depth)
        seen += ok
        for d in DILS:
            viol[d] += ok & (dist > d)
    return viol, seen


def hull_occ(grid, viol, seen, d=DEF_D, k=DEF_K, frac=None):
    bad = (viol[d] >= k) if frac is None else ((viol[d] >= 2) & (viol[d] > frac * np.maximum(seen, 1)))
    return (~bad).reshape(grid.shape)


def other_items_occ(grid, P_others, r_fill=0.004):
    """Voxels under the observed LiDAR top of the OTHER items (h <= their height-map top): occupied by them, so not this item.
    Only cells with other-item points (+r_fill nearest fill), no footprint closing; stacked items are safe because the
    item underneath has no points where it is covered."""
    from types import SimpleNamespace
    if P_others is None or len(P_others) == 0:
        return np.zeros(grid.shape, bool)
    top, _ = heightmap(grid, SimpleNamespace(P=P_others), r_fill)
    H = (np.arange(grid.shape[2]) + .5) * grid.p + grid.o[2]
    return np.isfinite(top)[:, :, None] & (H[None, None, :] <= (top[:, :, None] + grid.p / 2))


def largest_cc(occ):
    lab, n = ndi.label(occ)
    return occ if n <= 1 else lab == (np.argmax(np.bincount(lab.ravel())[1:]) + 1)


# ---------------------------------------------------------------- LiDAR height map
def heightmap(grid, item, r_fill=0.01):
    """Top surface h(u,v) of the fused LiDAR pts on the grid (u,v) lattice: max height per cell, nearest-filled within
    r_fill of an occupied cell (else +inf). Returns (top, has_pts)."""
    uvh = grid.to_uvh(item.P); ij = np.floor((uvh[:, :2] - grid.o[:2]) / grid.p).astype(int)
    ok = (ij[:, 0] >= 0) & (ij[:, 0] < grid.shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < grid.shape[1])
    top = np.full(grid.shape[:2], -np.inf)
    np.maximum.at(top, (ij[ok, 0], ij[ok, 1]), uvh[ok, 2])
    has = np.isfinite(top)
    dist, (ni, nj) = ndi.distance_transform_edt(~has, return_indices=True)
    return np.where(dist * grid.p <= r_fill, top[ni, nj], np.inf), has


def hm_volume(grid, item):
    """Pure LiDAR height-map: footprint = closed/filled occupied cells, height = nearest top, volume = sum(area*h)."""
    top, has = heightmap(grid, item)
    foot = ndi.binary_fill_holes(ndi.binary_closing(has, iterations=4))
    t = np.where(foot & np.isfinite(top), top, 0).clip(0)
    return float(t.sum()) * grid.p ** 2 * 1e6


def extrude_occ(grid, item):
    """voxels with h <= top(u,v) where a LiDAR top exists nearby (no constraint elsewhere)."""
    top, _ = heightmap(grid, item)
    H = (np.arange(grid.shape[2]) + .5) * grid.p + grid.o[2]
    return H[None, None, :] <= (top[:, :, None] + grid.p / 2)


# ---------------------------------------------------------------- SAM 3D meshes in the world
def place_mesh(f, item, mode, scale_kind):
    """World vertices (cleaned mesh) of frame f: raw SAM 3D scale or extent-matched (scale about centroid by ext_scale_rel).
    mono is centred on the LiDAR points first (as in baseline). Returns (V_world, F) or None."""
    s = f.sam(mode)
    if s is None:
        return None
    r = baseline_row(f, item, mode)
    m = s.mesh
    V = f.sam_to_world(np.asarray(m.vertices, float), s, r["conv"])
    if mode == "mono":
        V = V - np.median(V, 0) + np.median(item.P, 0)
    if scale_kind == "ext":
        c = V.mean(0); V = c + r["ext_scale_rel"] * (V - c)
    return V, np.asarray(m.faces)


def voxelise_mesh(grid, V, F):
    """Filled occupancy on the shared grid; mesh re-seated: xy-centroid on LiDAR xy-centroid, bottom on the table (h=0)."""
    import trimesh
    Y = grid.to_uvh(V)
    Y[:, :2] += grid.item_xy - Y[:, :2].mean(0)
    Y[:, 2] -= Y[:, 2].min()
    # trimesh voxel lattice is anchored at the mesh bounds; shift the lattice to ours via a sub-voxel offset on the mesh
    vox = trimesh.Trimesh(Y - grid.o, F, process=False).voxelized(grid.p).fill()
    ij = np.floor(vox.points / grid.p + 1e-6).astype(int)
    ok = np.all((ij >= 0) & (ij < np.array(grid.shape)), 1)
    occ = np.zeros(grid.shape, bool); occ[tuple(ij[ok].T)] = True
    return occ


def sdf(occ):
    return ndi.distance_transform_edt(occ) - ndi.distance_transform_edt(~occ)


def fuse(occs, rule):
    A = np.stack(occs)
    if rule == "vote50": return A.mean(0) >= 0.5
    if rule == "inter": return A.all(0)
    if rule == "union": return A.any(0)
    if rule == "sdf": return np.mean([sdf(o) for o in occs], 0) > 0
    raise ValueError(rule)


# ---------------------------------------------------------------- method
_SENS = {}


def method(item, use_meshes=True):
    iid = int(item.frames[0].d["item_id"])
    frames = scan_frames(item.scan)
    pose = pose_check(item, frames, iid)
    area_med = np.median([r["area"] for r in pose.values() if r["area"] > 0])
    valid = {i for i, r in pose.items() if r["area"] >= max(1500, 0.2 * area_med)}
    good = {i for i in valid if pose[i]["inmask"] >= 0.85}
    grid = Grid(item)
    lz = np.load(scans_dir() / item.scan / "lift.npz")
    excl = other_items_occ(grid, lz["xyz"][(lz["lift_label"] > 0) & (lz["lift_label"] != iid)].astype(float)) if OTHER_TOL is not None else np.zeros(grid.shape, bool)
    viol, seen = carve_counts(grid, frames, iid, valid)
    violg, seeng = carve_counts(grid, frames, iid, good)
    out, sens = {}, {}
    for d in DILS:
        for k in KS:
            sens[f"k{k}_d{d}"] = grid.vol_ml(largest_cc(hull_occ(grid, viol, seen, d, k) & ~excl))
        sens[f"f10_d{d}"] = grid.vol_ml(largest_cc(hull_occ(grid, viol, seen, d, frac=FRAC) & ~excl))
        sens[f"filtered_k2_d{d}"] = grid.vol_ml(largest_cc(hull_occ(grid, violg, seeng, d, 2) & ~excl))
    vals = lambda key: [pose[i][key] for i in valid]
    _SENS[item.key] = dict(sens=sens, n_valid=len(valid), n_good=len(good), n_frames=len(frames),
                          pose_inmask_mean=float(np.nanmean(vals("inmask"))), pose_inmask_p10=float(np.nanpercentile(vals("inmask"), 10)),
                          pose_dist_med_px=float(np.nanmedian(vals("dist_px"))), pose=pose)
    for key in (f"k2_d{DEF_D}", f"k1_d{DEF_D}", f"k3_d{DEF_D}", f"f10_d{DEF_D}", "k2_d0", "k2_d1", "k2_d3", f"filtered_k2_d{DEF_D}"):
        out[f"hull/{key}"] = sens[key]
    hull = largest_cc(hull_occ(grid, viol, seen, DEF_D, DEF_K) & ~excl)
    ext = extrude_occ(grid, item)
    out["heightmap/lidar"] = hm_volume(grid, item)
    out["hull_x_heightmap"] = grid.vol_ml(hull & ext)
    out["hull_f10_x_heightmap"] = grid.vol_ml(largest_cc(hull_occ(grid, viol, seen, DEF_D, frac=FRAC) & ~excl) & ext)
    occs = {}
    if use_meshes:
        for mode in MODES:
            for sk in ("raw", "ext"):
                if mode == "mono" and sk == "raw":
                    continue                                     # arbitrary scale, meaningless
                per = {}
                for f in item.frames:
                    pm = place_mesh(f, item, mode, sk)
                    if pm is not None:
                        per[f.id] = voxelise_mesh(grid, *pm)
                if not per:
                    continue
                occs[(mode, sk)] = per
                tag = f"{mode}/{sk}"
                out[f"{tag}/per_frame_placed"] = {i: grid.vol_ml(o) for i, o in per.items()}
                out[f"{tag}/per_frame_carved"] = {i: grid.vol_ml(o & hull) for i, o in per.items()}
                out[f"{tag}/per_frame_carved_hm"] = {i: grid.vol_ml(o & hull & ext) for i, o in per.items()}
                L = list(per.values())
                if len(L) >= 2:
                    for rule in ("vote50", "sdf", "inter", "union"):
                        fo = fuse(L, rule)
                        out[f"{tag}/fused_{rule}"] = grid.vol_ml(fo)
                        if rule in ("vote50", "sdf", "union"):
                            out[f"{tag}/fused_{rule}_carved"] = grid.vol_ml(fo & hull)
    item._fusion = dict(grid=grid, hull=hull, occs=occs)
    return out


def sensitivity_md(stats, truth):
    keys = list(next(iter(stats.values()))["sens"])
    L = ["# Hull sensitivity (mL, err % in brackets)", "", "| rule | " + " | ".join(stats) + " | MAPE % |", "|---|" + "---|" * (len(stats) + 1)]
    for k in keys:
        errs = [(stats[i]["sens"][k] - truth[i]) / truth[i] * 100 for i in stats]
        L.append(f"| {k} | " + " | ".join(f"{stats[i]['sens'][k]:.1f} ({e:+.0f})" for i, e in zip(stats, errs)) + f" | {np.mean(np.abs(errs)):.1f} |")
    L += ["", "# Pose consistency (LiDAR item pts reprojected into each valid mask)", "",
          "| item | frames (tracked+mask) | valid (area) | good (inmask>=0.85) | mean in-mask frac | p10 in-mask | median px dist |", "|---|---|---|---|---|---|---|"]
    for i, s in stats.items():
        L.append(f"| {i} | {s['n_frames']} | {s['n_valid']} | {s['n_good']} | {s['pose_inmask_mean']:.3f} | {s['pose_inmask_p10']:.3f} | {s['pose_dist_med_px']:.2f} |")
    return "\n".join(L) + "\n"


def figures(item, name):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    F = item._fusion; g = F["grid"]; hull = F["hull"]
    fused = None
    for key in (("pm", "ext"), ("mono", "ext")):
        L = list(F["occs"].get(key, {}).values())
        if L:
            fused = fuse(L, "vote50") if len(L) >= 2 else L[0]; break
    uvh = g.to_uvh(item.P)
    fig, ax = plt.subplots(1, 4, figsize=(20, 5))
    for a, (t, red, ci, cj) in zip(ax[:3], [("top (u,v)", 2, 0, 1), ("side (u,h)", 1, 0, 2), ("side (v,h)", 0, 1, 2)]):
        e = [g.o[ci] * 100, (g.o[ci] + g.shape[ci] * g.p) * 100, g.o[cj] * 100, (g.o[cj] + g.shape[cj] * g.p) * 100]
        proj = lambda o: o.any(red).T if ci < cj else o.any(red)
        a.imshow(proj(hull), origin="lower", extent=e, cmap="Greys", alpha=.4)
        if fused is not None:
            a.contour(np.linspace(e[0], e[1], g.shape[ci]), np.linspace(e[2], e[3], g.shape[cj]), proj(fused).astype(float), [.5], colors="r")
        a.plot(uvh[::10, ci] * 100, uvh[::10, cj] * 100, ".", ms=1, c="b"); a.set_title(f"{t}: hull gray, fused SAM3D red, LiDAR blue", fontsize=8)
        a.set_aspect("equal")
    f = item.frames[0]
    ax[3].imshow(f.rgb)
    for occ, col in ((hull, "lime"), (fused, "r")):
        if occ is None: continue
        ij = np.argwhere(occ); X = g.from_uvh(g.o + (ij + .5) * g.p)
        u, v, z = project(X, f.T_cw, f.K)
        s = np.zeros((720, 960), bool); s[np.round(v).astype(int).clip(0, 719), np.round(u).astype(int).clip(0, 959)] = True
        s = ndi.binary_fill_holes(ndi.binary_closing(s, iterations=2))
        ax[3].contour(s.astype(float), [.5], colors=col, linewidths=1)
    ax[3].contour(f.mask.astype(float), [.5], colors="yellow", linewidths=1); ax[3].set_title(f"frame {f.id}: SAM3 mask yellow, hull green, fused red", fontsize=8)
    fig.tight_layout()
    OUT_FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT_FIG / f"{name}_{item.scan[9:15]}_{item.name.replace(' ', '_')}.png", dpi=80); plt.close(fig)


if __name__ == "__main__":
    ds = sys.argv[1] if len(sys.argv) > 1 else "base"
    kept = []
    def run(it):
        r = method(it); kept.append(it); return r
    res = evaluate(run, f"fusion_{ds}", dataset=ds)
    out = root() / "results" / "sam3d_real_improve" / f"fusion_{ds}"
    (out / "sensitivity.md").write_text(sensitivity_md({i.key: _SENS[i.key] for i in kept}, res["truth"]))
    json.dump({k: {a: b for a, b in v.items() if a != "pose"} for k, v in _SENS.items()}, open(out / "sensitivity.json", "w"), indent=1)
    json.dump({k: v["pose"] for k, v in _SENS.items()}, open(out / "pose_per_frame.json", "w"))
    for it in kept:
        figures(it, ds)
    print((out / "sensitivity.md").read_text())
