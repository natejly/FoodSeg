"""P6 (the two volume estimators on one item: points and support, plane-closing height map, carved volume, one vertical section against the true shape) and P7 (the thin sheet: sections
through a tortilla chip and an ordinary item of the same plate). Works on the `intermediates.npz` / `summary.json` of `writeup_img_intermediates.py` (no data in this file).

    python3 pipeline/tools/writeup_img_volume.py p6 --run DIR --scan SCAN --item 5 --rows rows_slim3.csv.gz --celltag C_T2_ip --scene s992220 --out STEM
    python3 pipeline/tools/writeup_img_volume.py p7 --run DIR --scan SCAN --section 3=chip.obj --section 1=shrimp.obj --rows rows_slim3.csv.gz --celltag A_T0_ip --scene s990448 --out STEM

The reconstruction (the shipped poses, refined by the pipeline) lies in the frame of frame 0 of the exported poses; the true shape is brought into it by the best rigid motion of the camera path onto the
true path (cameras only; residual printed). All sections are cut along a lattice axis of the support plane through the item's centroid, in one 2 mm slab (the carve's voxel layer / the height map's cell row).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writeup_img_common as C
import writeup_img_recon as RC
import writeup_img_render as RD

CELL = 0.002                                   # the pipeline's 2 mm cell / voxel
COL_CARVE, COL_ENV, COL_AIR = "#1F4E79", "#7A4B00", "#8F8F8F"
LS_CARVE, LS_ENV = (0, (5, 2)), (0, (1.2, 1.6))   # dashed, dotted: the second code besides colour


# ------------------------------------------------------------------------------------------------------------ inputs
def load_obj(path):
    V, F = [], []
    with open(path) as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("f "):
                idx = [int(tok.split("/")[0]) for tok in line.split()[1:]]
                idx = [i - 1 if i > 0 else len(V) + i for i in idx]
                F += [[idx[0], idx[k], idx[k + 1]] for k in range(1, len(idx) - 1)]
    return np.array(V, float), np.array(F, int)


def mesh_in_true_frame(V, pose, samples):
    """Object coordinates -> the ARKit frame of the true poses with the item's `pose_arkit` (it includes the scale). The asset's axis convention (as stored, or Y-up converted to Z-up as Blender's OBJ importer does)
    is decided by the distance to the item's true surface samples (the smaller median wins; both are printed)."""
    from scipy.spatial import cKDTree
    M = np.asarray(pose, float)
    cands = {"as stored": V, "y-up to z-up": np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)}
    tree = cKDTree(samples)
    best = None
    for name, Vc in cands.items():
        Vg = Vc @ M[:3, :3].T + M[:3, 3]
        d = float(np.median(tree.query(Vg[:: max(1, len(Vg) // 4000)])[0]) * 1e3)
        print(f"   mesh axes '{name}': median distance of mesh vertices to the true surface samples {d:.3f} mm")
        if best is None or d < best[0]:
            best = (d, name, Vg)
    return best[2], best[1], best[0]


def mesh_volume_ml(V, F):
    return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6 * 1e6)


def true_samples(scan, item_id, knn=(6, 0.004)):
    """(visible samples, underside samples (hidden + contact), plate samples) of the ground truth in the frame of the true poses. A few stray labelled pixels (occlusion boundaries) are dropped:
    a sample whose 6th nearest neighbour is farther than 4 mm."""
    from scipy.spatial import cKDTree
    g, u = np.load(Path(scan) / "gt/points.npz"), np.load(Path(scan) / "gt/underside.npz")
    W2A = np.array(C.read_json(Path(scan) / "gt.json")["world_to_arkit"], float)           # gt/underside.npz is in the generator's world frame (z up), gt/points.npz already in the ARKit frame
    vis = g["xyz"][g["label"] == item_id]
    und = np.concatenate([u[f"{q}_{item_id}"] for q in ("hidden", "contact") if f"{q}_{item_id}" in u.files]) @ W2A[:3, :3].T + W2A[:3, 3]
    allS = np.concatenate([vis, und])
    ok = cKDTree(allS).query(allS, k=knn[0])[0][:, -1] <= knn[1]
    return vis[ok[:len(vis)]], und[ok[len(vis):]], g["xyz"][g["label"] == 254]


def committed_row(rows_csv, celltag, scene, item_id):
    import pandas as pd
    d = pd.read_csv(rows_csv)
    r = d[(d.celltag == celltag) & (d.scene == scene) & (d.item_id == item_id)]
    assert len(r) == 1, (celltag, scene, item_id, len(r))
    r = r.iloc[0]
    try:
        from eval.voldial_r2a import log_blend
        blend = float(log_blend(np.array([r.dual_v_plane]), np.array([r.dual_v_carve]), 0.75)[0])
    except Exception:
        blend = float(np.exp(0.75 * np.log(max(r.dual_v_plane, 1.0)) + 0.25 * np.log(max(r.dual_v_carve, 1.0))))
    return dict(true=float(r.true_vol_ml), carve=float(r.dual_v_carve), plane=float(r.dual_v_plane), stock=float(r.dual_v_stock), path_plane=int(r.dual_path_plane), sigma=float(r.dual_sigma_mm), blend=blend, name=str(r["name"]))


# --------------------------------------------------------------------------------------------------------- the section
def sample_section_mask(S_vis, S_under, u, v, n, d, ax_i, ac_i, across_val, s_c, sg, hg, cell=0.8e-3):
    """Raster mask of the true solid along the section line, from the ground-truth surface samples of the item (visible, hidden and contact). In each 0.8 mm plan-view cell the highest visible sample is
    the top and the lowest of the underside samples (hidden + contact) or of the visible samples (an overhanging flank) the bottom; each is interpolated linearly along the line (Delaunay), and
    where the underside samples do not reach (outside their hull) the nearest underside cell within 8 mm is used. The samples lie on the lines of the renderer's pixel grids, so a thin slab catches them
    unevenly (and closing the outline of a slab does not work: the outline has gaps of several mm); the plan-view cells use every sample of the item."""
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    allS = np.concatenate([S_vis, S_under])
    xy_all = np.stack([allS @ u, allS @ v], 1)
    org = xy_all.min(0)
    shape = np.floor((xy_all.max(0) - org) / cell).astype(int) + 1

    def cells(S, fun, fill):
        p, h = np.stack([S @ u, S @ v], 1), S @ n + d
        ij = np.floor((p - org) / cell).astype(int)
        g = np.full(shape, fill)
        fun.at(g, (ij[:, 0], ij[:, 1]), h)
        ii, jj = np.nonzero(np.isfinite(g) & (g != fill))
        return org + (np.stack([ii, jj], 1) + 0.5) * cell, g[ii, jj]

    q = np.zeros((len(sg), 2))
    q[:, ax_i], q[:, ac_i] = sg + s_c, across_val
    (pt, vt), (pu, vu), (pv, vv) = cells(S_vis, np.maximum, -np.inf), cells(S_under, np.minimum, np.inf), cells(S_vis, np.minimum, np.inf)
    # the low cameras also see the underside of an item that is raised by a millimetre or two: a cell whose highest visible sample is within 3 mm of the nearest underside cell holds the bottom
    # surface only (the top surface was not sampled there); it must not enter the top field (it would cut a notch into the top surface)
    floor = vu[cKDTree(pu).query(pt)[1]]
    keep_t = vt > floor + 3e-3
    tq, uq, vq = (LinearNDInterpolator(p_, v_)(q) for p_, v_ in ((pt[keep_t], vt[keep_t]), (pu, vu), (pv, vv)))
    miss = ~np.isfinite(uq)
    if miss.any():
        dd, ii = cKDTree(pu).query(q[miss], distance_upper_bound=8e-3)
        uq[np.nonzero(miss)[0][np.isfinite(dd)]] = vu[ii[np.isfinite(dd)]]
    bq = np.fmin(uq, vq)
    mask = np.zeros((len(sg), len(hg)), bool)
    for j in np.nonzero(np.isfinite(tq) & np.isfinite(bq) & (tq >= bq))[0]:
        mask[j, np.searchsorted(hg, bq[j]):np.searchsorted(hg, tq[j], side="right")] = True
    return mask


def mask_diag(sec):
    """Check of the true section drawn from samples: connected pieces, area, and the share of the samples of the slab that lie within 0.6 mm of the drawn outline."""
    from scipy import ndimage
    m = sec["tru"]
    edge = m & ~ndimage.binary_erosion(m)
    dist = ndimage.distance_transform_edt(~edge) * 2e-4 * 1e3
    ii = np.clip(np.searchsorted(sec["sg"], sec["true_s"]), 0, len(sec["sg"]) - 1)
    jj = np.clip(np.searchsorted(sec["hg"], sec["true_h"]), 0, len(sec["hg"]) - 1)
    return dict(pieces=int(ndimage.label(m)[1]), area_mm2=float(m.sum() * 4e-8 * 1e6), near=float(np.mean(dist[ii, jj] <= 0.6)) if len(ii) else float("nan"))


def build_section(z, summary, k, item_id, scan, R, t, truth="samples", mesh_gt=None):
    """Everything the section panel and the height-map / carve panels need, in the reconstruction's frame. Lattice: the pipeline's own (foodscan.volume._plan_occupancy of the item points, 2 mm)."""
    from foodscan import volume as V
    Pi = z[f"item{k}_pts"].astype(float)
    it = summary["items"][k]
    plane = V.Plane(np.array(it["ref_n"], float), float(it["ref_d"]))
    u, v = plane.basis()
    n = plane.normal
    occ, uv0 = V._plan_occupancy(Pi, plane, CELL)
    uv = plane.project_2d(Pi)
    ij = np.clip(np.floor((uv - uv0) / CELL).astype(int), 0, np.array(occ.shape) - 1)
    flat = ij[:, 0] * occ.shape[1] + ij[:, 1]
    h = plane.height(Pi)
    with np.errstate(invalid="ignore", divide="ignore"):
        G = (np.bincount(flat, weights=h, minlength=occ.size) / np.bincount(flat, minlength=occ.size)).reshape(occ.shape)
    G = V._fill_nan_inside_footprint(G)
    ci, cj = np.nonzero(occ)
    cen = np.array([ci.mean(), cj.mean()])
    ev = np.linalg.eigh(np.cov(np.stack([ci - cen[0], cj - cen[1]])))[1][:, -1]
    ax_i = 0 if abs(ev[0]) >= abs(ev[1]) else 1          # section along the u axis (0) or the v axis (1)
    ac_i = 1 - ax_i
    row = int(round(cen[ac_i]))
    ax_dir, ac_dir = (u, v) if ax_i == 0 else (v, u)
    lo = uv0[ac_i] + row * CELL                          # slab: [lo, lo + CELL)
    inrow = occ[row, :] if ac_i == 0 else occ[:, row]
    idx_row = np.nonzero(inrow)[0]
    s_c = uv0[ax_i] + (idx_row.mean() + 0.5) * CELL      # section origin: centre of the item's extent in this row
    Grow = G[row, :] if ac_i == 0 else G[:, row]
    s_cells = uv0[ax_i] + (np.arange(len(Grow)) + 0.5) * CELL - s_c
    fin = np.isfinite(Grow)
    out = dict(plane=plane, u=u, v=v, n=n, occ=occ, G=G, uv0=uv0, ax_i=ax_i, ac_i=ac_i, row=row, lo=lo, s_c=s_c, Pi=Pi, s_cells=s_cells[fin], top=Grow[fin], idx_row=idx_row,
               footprint_cm2=float(occ.sum() * CELL * CELL * 1e4), hm_integral_ml=float(np.nansum(G) * CELL * CELL * 1e6), hmax=float(h.max()))
    # carve voxels (survivors after the owner filter) and all candidates (the plane-closed solid) in the slab
    X, kp = z[f"carve{item_id}_X"].astype(float), z[f"carve{item_id}_keep_final"]
    xa = np.stack([X @ u, X @ v], 1)
    sl = (xa[:, ac_i] >= lo) & (xa[:, ac_i] < lo + CELL)
    out.update(carve_s=xa[sl & kp, ax_i] - s_c, carve_h=X[sl & kp] @ n + plane.d, cand_s=xa[sl, ax_i] - s_c, cand_h=X[sl] @ n + plane.d,
               carve_hmin=float((X[kp] @ n + plane.d).min()), carve_vol_ml=float(kp.sum() * CELL ** 3 * 1e6), n_surv=int(kp.sum()), n_cand=len(X))
    # truth
    true_vis, true_under, plate_gt = true_samples(scan, item_id)
    S = (np.concatenate([true_vis, true_under]) - t) @ R
    pl = (plate_gt - t) @ R
    sa = np.stack([S @ u, S @ v], 1)
    sel = np.abs(sa[:, ac_i] - (lo + CELL / 2)) <= CELL / 2
    out.update(true_s=sa[sel, ax_i] - s_c, true_h=S[sel] @ n + plane.d, n_true_slab=int(sel.sum()))
    pa = np.stack([pl @ u, pl @ v], 1)
    selp = (np.abs(pa[:, ac_i] - (lo + CELL / 2)) <= CELL / 2) & (np.abs(pa[:, ax_i] - s_c) < 0.09)
    ph_ = pl[selp] @ n + plane.d
    keep_p = ph_ > -0.0025                                   # the plate's upper surface only (the samples also hold its underside)
    out.update(plate_s=pa[selp, ax_i][keep_p] - s_c, plate_h=ph_[keep_p])
    if truth == "mesh":
        Vr = (mesh_gt[0] - t) @ R
        p0 = (lo + CELL / 2) * ac_dir
        seg = RD.mesh_plane_segments(Vr, mesh_gt[1], p0, ac_dir)
        out["seg_sh"] = np.stack([(seg @ ax_dir) - s_c, seg @ n + plane.d], 2)
    # rasters
    smin = min(out["s_cells"].min(), out["true_s"].min() if len(out["true_s"]) else 0) - 7e-3
    smax = max(out["s_cells"].max(), out["true_s"].max() if len(out["true_s"]) else 0) + 7e-3
    hmax = max(out["hmax"], out["true_h"].max() if len(out["true_h"]) else 0) + 6e-3
    # raster nodes at 0.2 mm, shifted so that they never sit exactly on a voxel boundary (an exact tie would leave one-node cracks between two voxels)
    sg, hg = np.arange(smin, smax, 2e-4) + 0.37e-4, np.arange(-9e-3, hmax, 2e-4) + 1.0e-4
    env = np.zeros((len(sg), len(hg)), bool)
    for s_i, top in zip(out["s_cells"], out["top"]):
        env[(sg >= s_i - CELL / 2) & (sg < s_i + CELL / 2), :np.searchsorted(hg, top, side="right")] |= (hg[:np.searchsorted(hg, top, side="right")] >= 0)
    car = np.zeros_like(env)
    for s_i, h_i in zip(out["carve_s"], out["carve_h"]):
        car[np.ix_((sg >= s_i - CELL / 2) & (sg < s_i + CELL / 2), (hg >= h_i - CELL / 2) & (hg < h_i + CELL / 2))] = True
    if truth == "mesh":
        tru = RD.fill_even_odd(out["seg_sh"], sg, hg)
    else:
        tru = sample_section_mask((true_vis - t) @ R, (true_under - t) @ R, u, v, n, plane.d, ax_i, ac_i, lo + CELL / 2, s_c, sg, hg)
    out.update(sg=sg, hg=hg, env=env, car=car, tru=tru, truth=truth)
    return out


def draw_section(ax, sec, colour, legend=True, label_size=6.5, xlabel=True, title=None):
    ax.contourf(sec["sg"] * 1e3, sec["hg"] * 1e3, (sec["env"] & ~sec["tru"]).T.astype(float), levels=[0.5, 1.5], colors="none", hatches=["//////"])
    ax.contourf(sec["sg"] * 1e3, sec["hg"] * 1e3, sec["tru"].T.astype(float), levels=[0.5, 1.5], colors=[colour], alpha=0.55)
    ax.contour(sec["sg"] * 1e3, sec["hg"] * 1e3, sec["tru"].T.astype(float), levels=[0.5], colors=["#111111"], linewidths=1.0, linestyles="solid")
    ax.contour(sec["sg"] * 1e3, sec["hg"] * 1e3, sec["car"].T.astype(float), levels=[0.5], colors=[COL_CARVE], linewidths=1.35, linestyles=[LS_CARVE])
    ax.contour(sec["sg"] * 1e3, sec["hg"] * 1e3, sec["env"].T.astype(float), levels=[0.5], colors=[COL_ENV], linewidths=1.35, linestyles=[LS_ENV])
    ax.axhline(0, color="#555555", lw=0.9, zorder=0)
    if len(sec["plate_s"]):
        ax.plot(sec["plate_s"] * 1e3, sec["plate_h"] * 1e3, ".", ms=1.4, color="#7A7A7A", alpha=0.8, zorder=1)
    if sec["truth"] == "samples" and len(sec["true_s"]):
        ax.plot(sec["true_s"] * 1e3, sec["true_h"] * 1e3, ".", ms=1.1, color="#222222", alpha=0.75, zorder=3)
    x0_, x1_, y0_, y1_ = sec["sg"][0] * 1e3, sec["sg"][-1] * 1e3, sec["hg"][0] * 1e3, sec["hg"][-1] * 1e3
    ax.set_yticks(np.arange(0, y1_, 10))
    ax.set_xticks(np.arange(np.ceil(x0_ / 10) * 10, x1_, 10))
    ax.set_xlim(x0_, x1_)
    ax.set_ylim(y0_, y1_)
    ax.set_aspect("equal")
    ax.tick_params(labelsize=6.3)
    ax.spines["left"].set_visible(True)
    ax.spines["bottom"].set_visible(True)
    ax.set_ylabel("height above\nthe support (mm)", fontsize=6.8)
    if xlabel:
        ax.set_xlabel("position along the section line (mm)", fontsize=6.8)
    if title:
        ax.set_title(title, loc="left", fontsize=7.3, pad=3)
    if legend:
        from matplotlib.lines import Line2D
        from matplotlib.patches import Patch
        hs = [Patch(fc=colour, ec="#111111", alpha=0.7, lw=0.8, label="true shape (section)"),
              Line2D([], [], color=COL_CARVE, lw=1.35, ls=LS_CARVE, label="space carving: boundary of the surviving voxels"),
              Line2D([], [], color=COL_ENV, lw=1.35, ls=LS_ENV, label="plane closing: visible top surface closed down to the support"),
              Patch(fc="white", ec=COL_AIR, hatch="//////", lw=0.0, label="air under the top surface that plane closing counts"),
              Line2D([], [], color="#555555", lw=0.9, label="support plane used for this item"),
              Line2D([], [], color="#7A7A7A", marker=".", ls="", ms=3, label="true plate surface (samples)")]
        ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=6.2, frameon=False, handlelength=2.6, borderaxespad=0.0)


def table(ax, rows, header, widths, fs=6.9, y0=0.92, dy=0.19):
    """A booktabs-style text table on an empty axes of width sum(widths) inches: rows = list of lists of strings (first column left, others right-aligned)."""
    ax.axis("off")
    xs = np.cumsum([0.0] + list(widths)) / float(sum(widths))
    ax.plot([0, 1], [y0 + 0.07, y0 + 0.07], color="#222222", lw=0.9, transform=ax.transAxes)
    for j, hd in enumerate(header):
        ax.text(xs[0] if j == 0 else xs[j + 1], y0, hd, ha="left" if j == 0 else "right", va="center", fontsize=fs, fontweight="bold", transform=ax.transAxes)
    ax.plot([0, 1], [y0 - 0.08, y0 - 0.08], color="#222222", lw=0.5, transform=ax.transAxes)
    y = y0 - 0.08 - dy * 0.55
    for r in rows:
        for j, tx in enumerate(r):
            ax.text(xs[0] if j == 0 else xs[j + 1], y, tx, ha="left" if j == 0 else "right", va="center", fontsize=fs, transform=ax.transAxes)
        y -= dy
    ax.plot([0, 1], [y + dy * 0.55, y + dy * 0.55], color="#222222", lw=0.9, transform=ax.transAxes)
    return y


def pct(a, b):
    return f"{100 * (a - b) / b:+.0f} %"


# ------------------------------------------------------------------------------------------------- 3-D views of P6 (a), (c)
def plane_patch(plane, centre, half, step=0.8e-3):
    u, v = plane.basis()
    g = np.arange(-half, half + 1e-9, step)
    A, B = np.meshgrid(g, g, indexing="ij")
    c0 = centre - (centre @ plane.normal + plane.d) * plane.normal
    P = c0 + A.reshape(-1, 1) * u + B.reshape(-1, 1) * v
    line = (np.abs(((A + half) / 0.010 + 0.025) % 1.0 - 0.025) < 0.035) | (np.abs(((B + half) / 0.010 + 0.025) % 1.0 - 0.025) < 0.035)     # a 0.7 mm line every 10 mm
    keep = line.reshape(-1)
    col = np.where(line.reshape(-1, 1), 0.52, 0.88) * np.ones((1, 3))
    return P, col


def voxel_surface(X, mask, plane, vox):
    """Surface voxels (centres, outward normals) of the voxel set X[mask]: the boundary of the set, with normals from the gradient of its smoothed occupancy."""
    from scipy import ndimage
    u, v = plane.basis()
    a, b, h = X @ u, X @ v, X @ plane.normal
    ia, ib, ih = (np.rint((q - q.min()) / vox).astype(int) + 2 for q in (a, b, h))
    occ = np.zeros((ia.max() + 3, ib.max() + 3, ih.max() + 3), bool)
    occ[ia[mask], ib[mask], ih[mask]] = True
    surf = occ & ~ndimage.binary_erosion(occ)
    sm = ndimage.gaussian_filter(occ.astype(float), 1.0)
    g = [ndimage.sobel(sm, axis=i) for i in range(3)]
    sel = surf[ia, ib, ih] & mask
    nrm = -(np.stack([g[0][ia, ib, ih], g[1][ia, ib, ih], g[2][ia, ib, ih]], 1))
    nw = nrm[:, 0:1] * u + nrm[:, 1:2] * v + nrm[:, 2:3] * plane.normal
    nw /= np.maximum(np.linalg.norm(nw, axis=1, keepdims=True), 1e-9)
    return X[sel], nw[sel]


def item_view(z, sec, item_id, mode, az0, w=620, h=480, px_per_m=7000.0, elev=30.0):
    plane = sec["plane"]
    Pi = sec["Pi"]
    centre = Pi.mean(0)
    view = RD.View(centre + 0.001 * plane.normal, plane.normal, elev, az0, px_per_m, w, h)
    P0, C0 = plane_patch(plane, centre, 0.044)
    Ps, Cs, Ns, Rs = [P0], [C0], [np.tile(plane.normal, (len(P0), 1))], [np.full(len(P0), 0.55)]
    colour = C.hex_rgb(C.item_colour(item_id))
    if mode == "points":
        from scipy.spatial import cKDTree
        idx = cKDTree(z["pcd_xyz"].astype(float)).query(Pi)[1]
        Ps.append(Pi); Cs.append(np.tile(colour, (len(Pi), 1))); Ns.append(z["pcd_nrm"][idx].astype(float)); Rs.append(np.full(len(Pi), 1.2))
    else:
        X, kp = z[f"carve{item_id}_X"].astype(float), z[f"carve{item_id}_keep_final"]
        Xs, Nsu = voxel_surface(X, kp, plane, CELL)
        Ps += [Xs]; Cs += [np.tile(colour, (len(Xs), 1))]; Ns += [Nsu]
        Rs += [np.full(len(Xs), 1.5)]
    img, _ = RD.splat(view, np.concatenate(Ps), np.concatenate(Cs), np.concatenate(Ns), radius_mm=np.concatenate(Rs), ambient=0.52)
    return img, view


def note(fig, x, y, H, lines, fs=6.0):
    fig.text(x / C.PAGE_W, 1 - y / H, "\n".join(lines), fontsize=fs, va="top", color=C.MUTED, linespacing=1.25)


# ------------------------------------------------------------------------------------------------------------------- P6
def p6(a):
    plt = C.mpl()
    plt.rcParams["hatch.color"], plt.rcParams["hatch.linewidth"] = COL_AIR, 0.45
    scan = Path(a.scan)
    z, summary = RC.load_run(a.run)
    gt = C.read_json(scan / "gt.json")
    items = {it["id"]: it for it in C.item_table(gt)}
    iid = int(a.item)
    k = [i for i, c in enumerate(summary["carve"]) if int(c["item_id"]) == iid][0]
    rows = C.read_frames(scan)
    Tt = C.poses_true(scan, rows)
    idx = [int(i) for i in z["refined_index"]]
    R, t, ce, re_ = RD.register_cameras(z["refined_T_arkit"], Tt[idx])
    print(f"registration of the reconstruction onto the true camera path: centre residual median {np.median(ce):.2f} mm (max {ce.max():.2f}), rotation residual median {np.median(re_):.2f} deg (max {re_.max():.2f})")
    sec = build_section(z, summary, k, iid, scan, R, t)
    row = committed_row(a.rows, a.celltag, a.scene, iid)
    res = summary["items"][k]["result"]
    car = summary["carve"][k]
    from foodscan import volume as V
    from scipy.spatial import cKDTree
    S_gt = np.concatenate(true_samples(scan, iid)[:2])
    dist = cKDTree((S_gt - t) @ R).query(sec["Pi"])[0] * 1e3
    plane_corr = V.underside_corrected_ml(res["volume_envelope_ml"], sec["Pi"], sec["plane"])
    print(f"item {iid} {items[iid]['name']}: envelope {res['volume_envelope_ml']:.3f} mL, plane closing (underside-corrected) {plane_corr:.3f} (committed {row['plane']:.3f}), carve volume_ml {res['volume_ml']:.3f} (committed {row['carve']:.3f}), raw survivors {sec['carve_vol_ml']:.3f} mL, height-map integral {sec['hm_integral_ml']:.3f} mL")
    print(f"  lowest voxel centre {sec['carve_hmin'] * 1e3:.2f} mm above the item's support (expected 1.00); reconstruction-to-truth distance of the item points: median {np.median(dist):.2f} mm, p90 {np.percentile(dist, 90):.2f} mm")
    print(f"  section: along lattice axis {'u' if sec['ax_i'] == 0 else 'v'}, {len(sec['true_s'])} true samples, {len(sec['carve_s'])} carve voxels, {len(sec['cand_s'])} candidate voxels in the slab; footprint {sec['footprint_cm2']:.2f} cm2; s range {sec['sg'][0] * 1e3:.0f}..{sec['sg'][-1] * 1e3:.0f} mm")
    print("  true section from samples:", mask_diag(sec))
    colour = C.item_colour(iid)
    sw, sh = (sec["sg"][-1] - sec["sg"][0]) * 1e3, (sec["hg"][-1] - sec["hg"][0]) * 1e3
    scale_in = min(3.95 / sw, 3.0 / sh)                       # inches per mm, the same on both axes
    sec_w, sec_h = sw * scale_in, sh * scale_in
    pw, ph = 2.05, 1.65
    y_note = 0.30 + ph + 0.46
    y_dt = y_note + 0.66
    y_ax = y_dt + 0.24
    y_tab = y_ax + sec_h + 0.58
    H = y_tab + 1.02 + 0.50
    fig = plt.figure(figsize=(C.PAGE_W, H))

    def axin(x, ytop, w, h):
        return fig.add_axes([x / C.PAGE_W, 1 - (ytop + h) / H, w / C.PAGE_W, h / H])

    az0 = RC.frame_of(z, summary, sec["Pi"])[2]
    xs = [0.08, 0.08 + pw + 0.12, 0.08 + 2 * (pw + 0.12)]
    for i, (mode, ttl) in enumerate([("points", "(a) item points and support"), (None, "(b) plane closing"), ("voxels", "(c) space carving")]):
        if mode is None:
            continue
        img, view = item_view(z, sec, iid, mode, az0)
        ax = axin(xs[i], 0.30, pw, ph)
        ax.imshow(img); ax.axis("off")
        fig.text(xs[i] / C.PAGE_W, 1 - 0.20 / H, ttl, fontsize=7.3, va="top")
        RD.scale_bar(ax, view, 0.02, "2 cm", x0=0.04, y0=0.05)
    # (b) height map as a proper (not mirrored) top view with the section axis horizontal
    ax_b = axin(xs[1], 0.30, pw, ph * 0.80)
    from scipy import ndimage
    lab_, _ = ndimage.label(sec["occ"])
    big = lab_ == (np.argmax(np.bincount(lab_.ravel())[1:]) + 1)                           # the item's footprint without stray cells
    G = np.where(ndimage.binary_dilation(big, iterations=2), sec["G"], np.nan)
    padc = 12                                                                             # blank margin around the footprint for the labels and the scale bar
    G, big = np.pad(G, padc, constant_values=np.nan), np.pad(big, padc)
    row_p = sec["row"] + padc
    img = G.T if sec["ax_i"] == 0 else G[::-1, :]
    occ_img = big.T if sec["ax_i"] == 0 else big[::-1, :]
    ys_, xs_ = np.nonzero(np.isfinite(img))
    pad = 9
    x0, x1, y0, y1 = max(xs_.min() - pad, 0), min(xs_.max() + pad + 1, img.shape[1]), max(ys_.min() - pad, 0), min(ys_.max() + pad + 1, img.shape[0])
    im = ax_b.imshow(img[y0:y1, x0:x1] * 1e3, origin="lower", cmap=C.DEPTH_CMAP, vmin=0, interpolation="nearest")
    ax_b.contour(occ_img[y0:y1, x0:x1].astype(float), levels=[0.5], colors=["#111111"], linewidths=0.6)
    rowpos = (row_p - y0) if sec["ax_i"] == 0 else (img.shape[0] - 1 - row_p - y0)
    ax_b.axhline(rowpos, color="white", lw=0.9, ls=(0, (3, 2)))
    ax_b.text(0.2, rowpos, "A", color=C.INK, fontsize=7, fontweight="bold", va="center", ha="left")
    ax_b.text(x1 - x0 - 1.2, rowpos, "A′", color=C.INK, fontsize=7, fontweight="bold", va="center", ha="right")
    ax_b.axis("off")
    fig.text(xs[1] / C.PAGE_W, 1 - 0.20 / H, "(b) plane closing", fontsize=7.3, va="top")
    bar_px = 0.02 / CELL
    ax_b.plot([1, 1 + bar_px], [0.8, 0.8], color=C.INK, lw=1.6, solid_capstyle="butt")
    ax_b.text(1 + bar_px / 2, 1.8, "2 cm", color=C.INK, ha="center", va="bottom", fontsize=6.3)
    cax = axin(xs[1] + 0.15, 0.30 + ph * 0.80 + 0.14, pw - 0.30, 0.08)
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_label("height above the support (mm)", fontsize=6.3, labelpad=1.5)
    cb.ax.tick_params(labelsize=6)
    # notes under the three panels
    note(fig, xs[0], y_note, H, [f"{len(sec['Pi']):,} points of the item", f"footprint {sec['footprint_cm2']:.1f} cm²; grey grid = the support", "plane this item used (lines 1 cm apart)"])
    note(fig, xs[1], y_note, H, [f"height map: mean height per 2 mm cell", f"envelope (mesh prism) {res['volume_envelope_ml']:.1f} mL", f"− underside correction {res['volume_envelope_ml'] - plane_corr:.1f} mL", f"= plane closing {plane_corr:.1f} mL"])
    note(fig, xs[2], y_note, H, ["voxels that no camera sees past:", f"margin {car['margin_mm']:.1f} mm, at least {car['min_votes']} of {car['n_views']} views,", f"2 mm voxels; kept {sec['carve_vol_ml']:.1f} mL,", f"after the shell model {res['volume_ml']:.1f} mL"])
    # (d) section
    fig.text(0.08 / C.PAGE_W, 1 - y_dt / H, "(d) vertical section A\u2013A\u2032 through the centre of the item (2 mm slab along the dashed line of b)", fontsize=7.0, va="top")
    ax_d = axin(0.62, y_ax, sec_w, sec_h)
    draw_section(ax_d, sec, colour, legend=False)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    hs = [Patch(fc=colour, ec="#111111", alpha=0.7, lw=0.8, label="true shape"),
          Line2D([], [], color="#222222", marker=".", ls="", ms=3, label="true surface samples\nin the slab"),
          Line2D([], [], color=COL_CARVE, lw=1.35, ls=LS_CARVE, label=f"space carving\n(margin {car['margin_mm']:.1f} mm)"),
          Line2D([], [], color=COL_ENV, lw=1.35, ls=LS_ENV, label="plane-closing envelope"),
          Patch(fc="white", ec=COL_AIR, hatch="//////", lw=0.0, label="under the top surface,\nnot food (air, or plate\nabove the support)"),
          Line2D([], [], color="#555555", lw=0.9, label="support plane"),
          Line2D([], [], color="#7A7A7A", marker=".", ls="", ms=3, label="true plate surface")]
    ax_d.legend(handles=hs, loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=6.0, frameon=False, handlelength=2.0, borderaxespad=0.0, labelspacing=0.55)
    axt = axin(0.08, y_tab, 5.2, 1.0)
    cells = [["true volume (ground truth)", f"{row['true']:.2f}", ""],
             ["space carving", f"{row['carve']:.2f}", pct(row["carve"], row["true"])],
             ["plane closing (envelope minus the underside correction)", f"{row['plane']:.2f}", pct(row["plane"], row["true"])],
             ["blend (0.75 plane closing + 0.25 carving, in log volume)", f"{row['blend']:.2f}", pct(row["blend"], row["true"])]]
    table(axt, cells, ["estimator", "volume (mL)", "vs true"], [3.5, 0.95, 0.75], fs=6.5, y0=0.88, dy=0.17)
    note(fig, 0.08, y_tab + 1.02, H, [f"Numbers: results/fullplates/stage3/rows_slim3.csv.gz, cell {a.celltag} (true masks, low-ring capture, iPhone sensor model),",
                                    f"scene {a.scene}, item {iid}; the shipped gate chose {'plane closing' if row['path_plane'] else 'space carving'} here (noise estimate {row['sigma']:.1f} mm).",
                                    f"Recomputed for this image: carve {res['volume_ml']:.3f} mL, plane closing {plane_corr:.3f} mL."], fs=5.7)
    print("written", C.save(fig, a.out, vector=True))


# ------------------------------------------------------------------------------------------------------------------- P7
def p7(a):
    plt = C.mpl()
    plt.rcParams["hatch.color"], plt.rcParams["hatch.linewidth"] = COL_AIR, 0.45
    scan = Path(a.scan)
    z, summary = RC.load_run(a.run)
    gt = C.read_json(scan / "gt.json")
    gti = {int(it["id"]): it for it in gt["items"]}
    rows = C.read_frames(scan)
    Tt = C.poses_true(scan, rows)
    idx = [int(i) for i in z["refined_index"]]
    R, t, ce, re_ = RD.register_cameras(z["refined_T_arkit"], Tt[idx])
    print(f"registration: centre residual median {np.median(ce):.2f} mm (max {ce.max():.2f}), rotation median {np.median(re_):.2f} deg")
    from foodscan import volume as V
    secs = []
    for spec in a.section:
        sid, objp = spec.split("=", 1)
        iid = int(sid)
        k = [i for i, c in enumerate(summary["carve"]) if int(c["item_id"]) == iid][0]
        S_gt = np.concatenate(true_samples(scan, iid)[:2])
        Vo, Fo = load_obj(objp)
        Vg, axes_used, dmed = mesh_in_true_frame(Vo, gti[iid]["pose_arkit"], S_gt)
        vol = mesh_volume_ml(Vg, Fo)
        print(f"item {iid} {gti[iid]['name']}: mesh {len(Vo)} vertices, {len(Fo)} triangles, axes '{axes_used}', volume of the placed mesh {vol:.3f} mL (ground truth {gti[iid]['volume_ml']:.3f} mL)")
        sec = build_section(z, summary, k, iid, scan, R, t, truth="mesh", mesh_gt=(Vg, Fo))
        res = summary["items"][k]["result"]
        sec["plane_corr"] = V.underside_corrected_ml(res["volume_envelope_ml"], sec["Pi"], sec["plane"])
        sec["res"], sec["row"], sec["name"], sec["iid"] = res, committed_row(a.rows, a.celltag, a.scene, iid), gti[iid]["name"], iid
        sec["mesh_vol"], sec["mesh_axes"] = vol, axes_used
        sec["height_true_mm"] = float(sec["tru"].any(0).nonzero()[0].max() * 2e-4 * 1e3) if sec["tru"].any() else float("nan")
        # thickness of the true section: columns -> (top - bottom) of the mesh section
        thick = []
        for j in range(sec["tru"].shape[0]):
            q = np.nonzero(sec["tru"][j])[0]
            if len(q):
                thick.append((q.max() - q.min() + 1) * 2e-4 * 1e3)
        sec["thick_med_mm"] = float(np.median(thick)) if thick else float("nan")
        r = sec["row"]
        print(f"   committed {a.celltag}: true {r['true']:.2f}, plane closing {r['plane']:.2f}, carve {r['carve']:.2f}, blend {r['blend']:.2f} mL; recomputed plane closing {sec['plane_corr']:.3f}, carve {res['volume_ml']:.3f}; envelope {res['volume_envelope_ml']:.2f}; section thickness median {sec['thick_med_mm']:.1f} mm; carve margin {summary['carve'][k]['margin_mm']:.1f} mm")
        secs.append(sec)
    # ---- figure: sections stacked at one scale, then the table
    sw = max((q["sg"][-1] - q["sg"][0]) * 1e3 for q in secs)
    scale_in = 5.6 / sw
    heights = [(q["hg"][-1] - q["hg"][0]) * 1e3 * scale_in for q in secs]
    y_tab = 0.25 + sum(h + 0.22 + 0.42 for h in heights) + 0.05
    H = y_tab + 0.95 + 0.72
    fig = plt.figure(figsize=(C.PAGE_W, H))

    def axin(x, ytop, w, h):
        return fig.add_axes([x / C.PAGE_W, 1 - (ytop + h) / H, w / C.PAGE_W, h / H])

    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    km = {q["iid"]: [i for i, c in enumerate(summary["carve"]) if int(c["item_id"]) == q["iid"]][0] for q in secs}
    y = 0.25
    for i, q in enumerate(secs):
        w_in = (q["sg"][-1] - q["sg"][0]) * 1e3 * scale_in
        fig.text(0.08 / C.PAGE_W, 1 - y / H, f"({'ab'[i]}) {q['name']} (item {q['iid']}): vertical section through the centre of the item", fontsize=7.2, va="top")
        ax = axin(0.62, y + 0.22, w_in, heights[i])
        draw_section(ax, q, C.item_colour(q["iid"]), legend=False, xlabel=(i == len(secs) - 1))
        if i < len(secs) - 1:
            ax.set_xlabel("position along the section line (mm)", fontsize=6.8)
        if i == 0:
            hs = [Patch(fc=C.item_colour(q["iid"]), ec="#111111", alpha=0.7, lw=0.8, label="true shape (section of the asset mesh)"),
                  Line2D([], [], color=COL_CARVE, lw=1.35, ls=LS_CARVE, label=f"space carving boundary (margin {summary['carve'][km[q['iid']]]['margin_mm']:.1f} mm)"),
                  Line2D([], [], color=COL_ENV, lw=1.35, ls=LS_ENV, label="plane-closing envelope"),
                  Patch(fc="white", ec=COL_AIR, hatch="//////", lw=0.0, label="not food: space under the top surface\n(air, or plate rising above the support)"),
                  Line2D([], [], color="#555555", lw=0.9, label="support plane of the item"),
                  Line2D([], [], color="#7A7A7A", marker=".", ls="", ms=3, label="true plate surface samples")]
            ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=6.0, frameon=False, handlelength=2.0, borderaxespad=0.2, labelspacing=0.5)
        y += heights[i] + 0.22 + 0.42
    axt = axin(0.08, y_tab, 6.3, 0.95)
    cells = []
    for q in secs:
        r = q["row"]
        cells.append([f"{q['name']}", f"{r['true']:.2f}", f"{r['plane']:.2f} ({pct(r['plane'], r['true'])})", f"{r['carve']:.2f} ({pct(r['carve'], r['true'])})", f"{r['blend']:.2f} ({pct(r['blend'], r['true'])})"])
    table(axt, cells, ["item", "true (mL)", "plane closing (mL)", "space carving (mL)", "blend (mL)"], [1.35, 0.95, 1.45, 1.45, 1.1], fs=6.5, y0=0.80, dy=0.22)
    r0 = secs[0]["row"]
    k0 = km[secs[0]["iid"]]
    note(fig, 0.08, y_tab + 0.80, H, ["One millimetre has the same length on both axes and in both panels.",
                                    f"Numbers: results/fullplates/stage3/rows_slim3.csv.gz, cell {a.celltag} (true masks, standard capture, iPhone sensor model), scene {a.scene};",
                                    "the percentages are against the true volume.",
                                    f"The noise estimate of this scan is {r0['sigma']:.1f} mm, so the shipped gate chose {'plane closing' if r0['path_plane'] else 'space carving'}; the carve shown is the forced carve of the same rows (margin {summary['carve'][k0]['margin_mm']:.1f} mm).",
                                    f"True shape: section of the asset mesh placed with the scene's pose (placed volume {secs[0]['mesh_vol']:.2f} mL against {gti[secs[0]['iid']]['volume_ml']:.2f} mL for the chip).",
                                    f"Median thickness of the chip's section {secs[0]['thick_med_mm']:.1f} mm. Recomputed for this image: chip plane closing {secs[0]['plane_corr']:.3f} mL, carve {secs[0]['res']['volume_ml']:.3f} mL;",
                                    f"the envelope drawn is the one before the underside correction ({secs[0]['res']['volume_envelope_ml']:.1f} mL for the chip)."], fs=5.6)
    print("written", C.save(fig, a.out, vector=True))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("p6")
    p.add_argument("--item", required=True)
    p = sub.add_parser("p7")
    p.add_argument("--section", action="append", required=True, help="ITEM_ID=path of the asset .obj (object coordinates), repeated; the first is the thin item")
    for q in sub.choices.values():
        for k in ("run", "scan", "rows", "celltag", "scene", "out"):
            q.add_argument("--" + k, required=True)
    a = ap.parse_args()
    {"p6": p6, "p7": p7}[a.cmd](a)


if __name__ == "__main__":
    main()
