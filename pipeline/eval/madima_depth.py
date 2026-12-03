"""madima track step C: what the Madima23 'LiDAR depth' looks like against ground-truth geometry.

Given a registered view (eval.madima_register: pose + focal length from silhouettes only) this module
  1. renders the ground-truth depth of the whole scene (whole-meal mesh = plate + food + table patch; the table beyond the mesh and where the mesh is unreliable is the plane z = 0),
  2. fits the encoding of real_depth.npy against it (the dataset does not say what the numbers are: they are NOT millimetres of range, they DEcrease with range),
  3. converts real_depth to metric range through that per-view affine fit and reports the residual structure: flat-region noise, low-frequency bias after a rigid (plane) alignment,
     error at food edges, error vs incidence angle, using the definitions of eval.lidarsim_labelfree / docs/LIDAR_SIM_V3.md wherever they apply.

HONESTY RULES (docs/MADIMA23.md section 4):
  * the affine fit absorbs a global offset and gain, and the (optional) depth-guided pose refinement absorbs a global tilt and a lateral shift: only the residual BEYOND a plane per region
    is a sensor statement; the absolute offset / gain of the sensor cannot be separated from the unknown encoding and the registration;
  * the data are 8-bit quantised (level = round(real / s), s = 3.24 at 40 cm, 4.05 at 60 cm real units): the quantisation floor is computed from the GT itself and reported next to every
    noise statistic; statistics below the floor are not measured;
  * the GT mesh has its own error (photogrammetry, card-based scaling): every number is an UPPER bound on the sensor's error.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

from eval import madima_register as RG

H0, W0 = 768, 576
S_QUANT = {"40": 3.2409, "60": 4.0526}              # real units per PNG gray level (inventory: modal real/png ratio); real = round(gray * s)


def ray_dirs_world(W, H, f, R):
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    d = np.stack([(u - (W - 1) / 2) / f, (v - (H - 1) / 2) / f, np.ones((H, W))], -1)
    return d @ R.T


def render_gt(p, ctr, scaled_scene, item_scene, W=W0, H=H0, item_gid_to_name=None, plate_mask_full=None):
    """GT depth (mm, z along the optical axis) on the (H, W) grid plus per-pixel labels.

    p = registered parameters [dx, dy, h, yaw, tx, ty, f_rel] (eval.madima_register.PARAM_NAMES), ctr the mesh centre used in the fit.  Returns dict:
      z_mm      GT range: mesh hit where the whole-meal mesh is above 0.8 cm (plate / food) else the table plane z = 0
      src       0 none, 1 table plane, 2 mesh (plate or food)
      height_cm world height of the GT point above the table plane
      cos_inc   |cos| of the angle between the GT surface normal and the view ray (mesh hits; 1 for the table plane at nadir)
      item      index into names (+1) of the item mesh hit first (0 = no item), names list
    """
    R, C, f = RG.camera_from_params(p, ctr, W)
    dirs = ray_dirs_world(W, H, f, R)                                   # z_cam = 1 normalisation: t is the z-depth
    out = {}
    t_pl = np.where(dirs[..., 2] < -1e-9, C[2] / -dirs[..., 2], np.nan)        # ray meets z = 0
    z = t_pl.copy()
    src = np.where(np.isfinite(z), 1, 0)
    height = np.zeros((H, W))
    cos_inc = np.abs(dirs[..., 2]) / np.linalg.norm(dirs, axis=-1)
    if scaled_scene is not None:
        t, gid, prim, nrm = scaled_scene.render(W, H, f, R, C)
        zh = C[2] + t * dirs[..., 2]
        hit = np.isfinite(t) & (zh > 0.8)
        hit = RG.render_plate_region(np.where(np.isfinite(t), zh, np.nan), 0.8) if hit.any() else hit
        hit = ndimage.binary_dilation(hit, iterations=1) & np.isfinite(t) & (zh > 0.3)
        z = np.where(hit, t, z)
        src = np.where(hit, 2, src)
        height = np.where(hit, zh, 0.0)
        nn = np.linalg.norm(nrm, axis=-1) + 1e-12
        ray = dirs / np.linalg.norm(dirs, axis=-1, keepdims=True)
        cos_inc = np.where(hit, np.abs((nrm * ray).sum(-1)) / nn, cos_inc)
    names = []
    item = np.zeros((H, W), int)
    if item_scene is not None:
        t, gid, prim, nrm = item_scene.render(W, H, f, R, C)
        names = [item_scene.names[g] for g in sorted(item_scene.names)]
        gmap = {g: i + 1 for i, g in enumerate(sorted(item_scene.names))}
        for g, i in gmap.items():
            item[(gid == g) & np.isfinite(t)] = i
        if scaled_scene is None:                                         # no whole-meal mesh (Meal15): the item meshes are the only GT surface above the table
            zh = C[2] + t * dirs[..., 2]
            hit = np.isfinite(t)
            z = np.where(hit, t, z)
            src = np.where(hit, 2, src)
            height = np.where(hit, zh, 0.0)
    out.update(z_mm=z * 10.0, src=src, height_cm=height, cos_inc=cos_inc, item=item, names=names, R=R, C=C, f=f)
    return out


def table_from_rgb(rgb: np.ndarray, vmax: int = 75, erode: int = 14) -> np.ndarray:
    """The black table surface from the RGB: dark pixels (HSV value < vmax), opened / closed, the largest component, holes filled, eroded by `erode` px.  The 60 cm views also see the grey floor and
    the table legs, where the table-plane GT (z = 0) is wrong: regions and fits that use the table plane must be restricted to this mask."""
    import cv2
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    dark = hsv[..., 2] < vmax
    dark = ndimage.binary_opening(dark, iterations=3)
    dark = ndimage.binary_closing(dark, iterations=6)
    lab, n = ndimage.label(dark)
    if n == 0:
        return dark
    sizes = ndimage.sum(dark, lab, index=np.arange(1, n + 1))
    comp = ndimage.binary_fill_holes(lab == (int(np.argmax(sizes)) + 1))
    return ndimage.binary_erosion(comp, iterations=erode)


def region_masks(view_mask_items: dict, gt: dict, real: np.ndarray, plate_sil: np.ndarray | None, card_mask: np.ndarray | None, px_mm: float, table_surface: np.ndarray | None = None):
    """Boolean region maps on the depth grid (all require real > 0 and a finite GT):
      food      dataset item masks eroded by 3 px
      plate     rendered plate+food region eroded by 6 px minus dilated items (plate floor and rim)
      table     outside the dilated plate region (12 px) and the dilated card (10 px) and every dilated item, within 380 mm radius of the plate centroid
      edge_food 4-px band around the dataset item masks (both sides), for the edge statistics
    """
    valid = (real > 0) & np.isfinite(gt["z_mm"])
    items_u = np.any(list(view_mask_items.values()), 0) if view_mask_items else np.zeros(real.shape, bool)
    food = ndimage.binary_erosion(items_u, iterations=3) & valid
    mesh = gt["src"] == 2
    plate_reg = ndimage.binary_closing(mesh, iterations=3)
    plate = ndimage.binary_erosion(plate_reg, iterations=6) & ~ndimage.binary_dilation(items_u, iterations=6) & valid
    far = ndimage.binary_dilation(plate_reg if plate_sil is None else (plate_reg | plate_sil), iterations=12)
    if card_mask is not None:
        far |= ndimage.binary_dilation(card_mask, iterations=10)
    cy, cx = ndimage.center_of_mass(plate_reg) if plate_reg.any() else (real.shape[0] / 2, real.shape[1] / 2)
    yy, xx = np.mgrid[0:real.shape[0], 0:real.shape[1]]
    near = np.hypot(yy - cy, xx - cx) * px_mm < 380
    table = valid & ~far & ~ndimage.binary_dilation(items_u, iterations=12) & near
    if table_surface is not None:
        table &= table_surface
    edge = ndimage.binary_dilation(items_u, iterations=4) & ~ndimage.binary_erosion(items_u, iterations=4) & valid
    return {"food": food, "plate": plate, "table": table, "edge_food": edge, "valid": valid}


def robust_affine(real: np.ndarray, z: np.ndarray, sel: np.ndarray, iters: int = 6, trim: float = 3.0):
    """real ~ a + b z by iteratively trimmed least squares on `sel` pixels.  Returns (a, b, rms_real_units, n)."""
    x, y = z[sel], real[sel]
    keep = np.ones(len(x), bool)
    a = b = 0.0
    for _ in range(iters):
        A = np.stack([np.ones(keep.sum()), x[keep]], 1)
        (a, b), *_ = np.linalg.lstsq(A, y[keep], rcond=None)
        r = y - (a + b * x)
        s = 1.4826 * np.median(np.abs(r[keep] - np.median(r[keep])))
        keep = np.abs(r) < trim * max(s, 1e-6)
    r = (y - (a + b * x))[keep]
    return float(a), float(b), float(np.sqrt((r ** 2).mean())), int(keep.sum())


def to_range_mm(real: np.ndarray, a: float, b: float) -> np.ndarray:
    """Metric range implied by the per-view affine fit real = a + b z  (b < 0)."""
    return (real - a) / b


def quantisation_floor(z_gt_mm: np.ndarray, a: float, b: float, s: float, sel: np.ndarray) -> dict:
    """What a PERFECT sensor would show after this file format: GT range mapped through the fitted affine and rounded to the PNG level grid (round(gray) * s).  Returns the rms (mm) of
    (quantised - exact) on `sel` and the rms of its 9x9-patch plane-fit residual statistic is computed by the caller with the same function as for the real depth."""
    real_exact = a + b * z_gt_mm
    q = np.round(real_exact / s) * s
    e = (q - real_exact) / abs(b)
    return {"quant_rms_mm": float(np.sqrt(np.nanmean(e[sel] ** 2))), "real_q": q}


def patch_rms_flat(range_mm: np.ndarray, region: np.ndarray, n: int = 9, stride: int = 4):
    """Flat 9x9-patch RMS (mm) of eval.lidarsim_labelfree.flat_patches on the pixels of `region`: plane fit in inverse depth, residual back in mm.  `range_mm` here is in mm (the
    tool wants metres): returns the median and the array of patch RMS values (mm)."""
    from eval.lidarsim_labelfree import flat_patches
    d = np.where(region, range_mm / 1000.0, np.nan)
    rms, zc = flat_patches(d, region, None, n=n, stride=stride)
    return (float(np.median(rms)) if len(rms) else float("nan")), rms


# ----------------------------------------------------------------------------------------------- depth-guided pose refinement
def fit_region(gt: dict, real: np.ndarray, items_u: np.ndarray, card: np.ndarray | None, scale: float, table_surface: np.ndarray | None = None):
    """Pixels used to fit (a, b) and the pose against the depth: away from every GT depth discontinuity and from the plate / card edges, because the sensor's smoothing of those edges is what
    is MEASURED later, not something to absorb in the alignment.  `scale` = grid downscale vs the 576-px grid (2 for the half-resolution search)."""
    z = gt["z_mm"]
    valid = (real > 0) & np.isfinite(z)
    gy, gx = np.gradient(np.where(np.isfinite(z), z, 0.0))
    disc = ndimage.binary_dilation(np.hypot(gx, gy) * scale > 4.0, iterations=max(2, int(round(6 / scale))))
    mesh = gt["src"] == 2
    items_d = ndimage.binary_dilation(items_u, iterations=max(2, int(round(8 / scale))))
    far = ndimage.binary_dilation(mesh, iterations=int(round(40 / scale)))
    if card is not None:
        far |= ndimage.binary_dilation(card, iterations=int(round(24 / scale)))
    table = valid & ~far
    if table_surface is not None:
        table &= table_surface
    plate = valid & ndimage.binary_erosion(mesh, iterations=max(2, int(round(8 / scale)))) & ~items_d
    food = valid & ndimage.binary_erosion(items_u, iterations=max(1, int(round(5 / scale))))
    return (table | plate | food) & ~disc, {"table": table, "plate": plate, "food": food}


def depth_cost(real, gt, sel, trim=3.0, cap_mm=12.0):
    """Robust cost (mean of capped |residual| in mm) of real ~ a + b z on `sel`; returns (cost, a, b)."""
    if sel.sum() < 500:
        return 1e3, 0.0, -1.0
    a, b, rms, n = robust_affine(real, gt["z_mm"], sel, iters=3, trim=trim)
    if b > -0.2:                                    # real must decrease with range; the fit may not flip or collapse
        return 1e3, a, b
    r = np.abs(real[sel] - (a + b * gt["z_mm"][sel])) / abs(b)
    return float(np.minimum(r, cap_mm).mean()), a, b


def refine_pose_depth(real, p0, ctr, psc, isc, items_u_full, card_full, sil_masks_ds=None, W=288, H=384, sil_weight=6.0, n_max=900, verbose=False, table_full=None):
    """Pattern search over (dx, dy, yaw, tilt_x, tilt_y) (h, f stay at the silhouette fit) minimising depth_cost + sil_weight x (1 - mean item IoU).
    Returns (p, info) with the cost before / after and the pose displacement (the amount of rigid motion the depth absorbed)."""
    s = W0 / W
    real_ds = real[::int(s), ::int(s)][:H, :W]
    items_ds = items_u_full[::int(s), ::int(s)][:H, :W]
    card_ds = None if card_full is None else card_full[::int(s), ::int(s)][:H, :W]
    tbl_ds = None if table_full is None else table_full[::int(s), ::int(s)][:H, :W]

    def cost(p):
        gt = render_gt(p, ctr, psc, isc, W=W, H=H)
        sel, _ = fit_region(gt, real_ds, items_ds, card_ds, s, tbl_ds)
        c, a, b = depth_cost(real_ds, gt, sel)
        sil = 0.0
        if sil_masks_ds is not None and gt["names"]:
            ious = []
            for i, n in enumerate(gt["names"]):
                m = gt["item"] == i + 1
                ious.append(RG.iou(m, sil_masks_ds[n]))
            sil = 1.0 - float(np.mean(ious))
        return c + sil_weight * sil, c, sil

    free = [0, 1, 3, 4, 5]
    steps = np.array([1.0, 1.0, 0.0, 0.03, 0.01, 0.01, 0.0])
    smin = np.array([0.05, 0.05, 0.0, 0.001, 0.0003, 0.0003, 0.0])
    p = np.array(p0, float).copy()
    best, c_d, c_s = cost(p)
    start = (best, c_d, c_s)
    n = 0
    st = steps.copy()
    while n < n_max:
        imp = False
        for i in free:
            for sgn in (1.0, -1.0):
                q = p.copy()
                q[i] += sgn * st[i]
                t, cd, cs = cost(q)
                n += 1
                if t < best - 1e-6:
                    p, best, c_d, c_s, imp = q, t, cd, cs, True
                    break
        if not imp:
            st = st * 0.5
            if all(st[i] < smin[i] for i in free):
                break
    d = p - np.array(p0)
    return p, {"cost_before": start[0], "cost_after": best, "depth_cost_before_mm": start[1], "depth_cost_after_mm": c_d, "sil_cost_before": start[2], "sil_cost_after": c_s,
               "shift": {k: float(x) for k, x in zip(RG.PARAM_NAMES, d)}, "n_eval": n}


# ----------------------------------------------------------------------------------------------- statistics (identical code for the real depth and for the simulated twins)
def mad_sigma(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    return float(1.4826 * np.median(np.abs(x - np.median(x)))) if x.size else float("nan")


def stats(e: np.ndarray) -> dict:
    e = e[np.isfinite(e)]
    if e.size == 0:
        return {"n": 0}
    return {"n": int(e.size), "mean": float(e.mean()), "median": float(np.median(e)), "rms": float(np.sqrt((e ** 2).mean())), "mad_sigma": mad_sigma(e),
            "p5": float(np.percentile(e, 5)), "p95": float(np.percentile(e, 95))}


def remove_plane(err: np.ndarray, m: np.ndarray, iters: int = 3) -> np.ndarray:
    """err with the best (trimmed least-squares) plane in pixel coordinates over mask m removed, on m; NaN elsewhere."""
    yy, xx = np.nonzero(m)
    e = err[m]
    A = np.stack([np.ones_like(xx, float), xx / 100.0, yy / 100.0], 1)
    keep = np.ones(len(e), bool)
    c = np.zeros(3)
    for _ in range(iters):
        c, *_ = np.linalg.lstsq(A[keep], e[keep], rcond=None)
        r = e - A @ c
        keep = np.abs(r) < 3 * max(1.4826 * np.median(np.abs(r[keep])), 1e-6)
    out = np.full(err.shape, np.nan)
    out[m] = e - A @ c
    return out


def smooth_masked(img: np.ndarray, m: np.ndarray, sigma_px: float):
    """Normalised Gaussian smoothing of img over mask m: (smoothed, support)."""
    num = ndimage.gaussian_filter(np.where(m, img, 0.0), sigma_px)
    den = ndimage.gaussian_filter(m.astype(float), sigma_px)
    return num / np.maximum(den, 1e-9), den


def bias_lowfreq(err: np.ndarray, regions: dict, px_mm: float, sigma_mm: float = 20.0) -> dict:
    """Low-frequency residual after a rigid (plane-per-region) alignment: remove the best plane of the error inside each flat region (table far field, plate), smooth with a Gaussian of
    sigma_mm (normalised convolution), report the rms of the smoothed residual over pixels with >= half support.  This is the quantity the simulated 'persistent bias' (bias_amp_m: unit-rms
    field on a 30 mm grid, smoothed once, ~45 mm correlation length) corresponds to; the estimator is applied identically to every simulated twin (and calibrated on the simulator's own
    field in madima_twin)."""
    out = {}
    sp = sigma_mm / px_mm
    for k in ("table", "plate"):
        m = regions[k]
        if m.sum() < 5000:
            out[k] = {"rms_mm": float("nan"), "n": int(m.sum())}
            continue
        r = remove_plane(err, m)
        sm, den = smooth_masked(np.nan_to_num(r), m, sp)
        ok = m & (den > 0.5)
        out[k] = {"rms_mm": float(np.sqrt(np.mean(sm[ok] ** 2))) if ok.any() else float("nan"), "n": int(ok.sum()), "raw_rms_after_plane_mm": float(np.sqrt(np.nanmean(r[m] ** 2))),
                  "p95_abs_mm": float(np.percentile(np.abs(sm[ok]), 95)) if ok.any() else float("nan")}
    return out


def incidence_stats(err: np.ndarray, cos_inc: np.ndarray, m: np.ndarray, edges=(0, 15, 30, 45, 60, 70, 90)) -> dict:
    """MAD-sigma of the error by incidence angle (degrees from the surface normal) over mask m (GT normals of the mesh hits)."""
    ang = np.degrees(np.arccos(np.clip(cos_inc, 0, 1)))
    out = {}
    for lo, hi in zip(edges[:-1], edges[1:]):
        s = m & (ang >= lo) & (ang < hi) & np.isfinite(err)
        out[f"{lo}-{hi}"] = {"n": int(s.sum()), "mad_sigma_mm": mad_sigma(err[s]) if s.sum() > 200 else None, "median_mm": float(np.median(err[s])) if s.sum() > 200 else None}
    return out


def top_height_bias(err: np.ndarray, gt: dict, items_named: dict, names: list, frac: float = 0.25) -> dict:
    """Per item: mean error on the highest `frac` of the item's pixels by GT height above the table (negative = the sensor reads the top nearer than the GT = too tall, positive = flattened), and the
    mean error on the item's lowest-height rim ring (edge pixels)."""
    out = {}
    for i, n in enumerate(names):
        m = (gt["item"] == i + 1) & np.isfinite(err)
        if m.sum() < 300:
            continue
        h = gt["height_cm"][m]
        thr = np.quantile(h, 1 - frac)
        sel = m & (gt["height_cm"] >= thr)
        out[n] = {"top_err_mm": float(np.mean(err[sel])), "item_err_mm": float(np.mean(err[m])), "height_range_cm": [float(np.min(h)), float(np.max(h))], "n_px": int(m.sum())}
    return out


def gray_from_rgb(rgb: np.ndarray, size_wh: tuple[int, int]) -> np.ndarray:
    """RGB uint8 -> luminance [0,1] box-reduced to size_wh (the depth grid used by the label-free tool)."""
    from PIL import Image
    im = Image.fromarray(rgb).convert("L").resize(size_wh, Image.BOX)
    return np.asarray(im, np.float64) / 255.0


def box_down(a: np.ndarray, k: int = 3) -> np.ndarray:
    h, w = (a.shape[0] // k) * k, (a.shape[1] // k) * k
    return a[:h, :w].reshape(h // k, k, w // k, k).mean((1, 3))


def edge_stats(z_mm_native: np.ndarray, rgb: np.ndarray, valid: np.ndarray, k: int = 3, step_min_m: float = 0.02) -> dict:
    """Edge statistics with the label-free tool's definitions (eval.lidarsim_labelfree.edge_events, RGB-gradient rank) on the k-times box-reduced depth (the native LiDAR grid is 256 x 192; this
    file's is 768 x 576 = 3x): width of monotone steps >= step_min_m, share <= 1.5 px, rank of the RGB gradient at the edge among all pixels.  z in mm, NaN where invalid."""
    from eval.lidarsim_labelfree import edge_events, image_gradient
    from scipy.ndimage import maximum_filter
    z = np.where(valid, z_mm_native, np.nan)
    zd = box_down(np.nan_to_num(z, nan=0.0), k) / 1000.0
    vd = box_down(valid.astype(float), k) > 0.99
    zd = np.where(vd, zd, 0.0)
    w, er, ec = edge_events(zd, step_min=step_min_m)
    gi = image_gradient(gray_from_rgb(rgb, (zd.shape[1], zd.shape[0])))
    out = {"n_edges": int(len(w))}
    if len(w):
        gmax = maximum_filter(np.nan_to_num(gi), size=3)
        ref = np.sort(gmax[np.isfinite(gi)])
        rk = np.searchsorted(ref, gmax[er, ec]) / len(ref)
        out.update(width_med_px=float(np.median(w)), width_p25_px=float(np.percentile(w, 25)), width_p75_px=float(np.percentile(w, 75)), frac_le_1p5=float((w <= 1.5).mean()), rgb_rank_med=float(np.median(rk)))
    return out


def quantise_like_file(z_mm: np.ndarray, a: float, b: float, s: float) -> np.ndarray:
    """GT (or simulated) range -> real_depth units of the file: affine a + b z, then the PNG level grid (round(level) * s)."""
    return np.round((a + b * z_mm) / s) * s
