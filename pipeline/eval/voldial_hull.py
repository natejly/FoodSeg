"""voldial_hull: family F7 of the volume-dial study (docs/VOL_DIAL.md 0.6 and section 3): SILHOUETTE-VOTE CARVING of an item's candidate voxels from the item's RGB masks.

A candidate voxel is removed if it projects OUTSIDE the item's mask, dilated by d pixels, in at least m of the views in which it lies inside the image.  New code only (nothing under pipeline/foodscan/ is edited);
it is reached from eval.voldial_run by the option `--hull` and adds columns to a cell, never changes one.

What is computed (all three variants are evaluated on the carve grid the pipeline itself builds for the item: 2 mm voxels in the plan basis of the support surface the pipeline used, the columns under the item's plan
footprint up to the visible top surface (`carve_item_volume`, `cap_to_surface`); the voxel centres are rebuilt here with the same code path and checked against the pipeline's own candidate count / grid):

    H_on_carve   the pipeline's depth-carve survivors (after its owner filter), then the silhouette test: it can only remove volume (far and bleed voxels).
    H_only       the silhouette test on the candidate set BEFORE any depth carve (plane-closed solid cut by the silhouette hull), then the owner filter; no depth carve, no shell model, no hidden-volume subtraction.
    H_deep       H_only, then the pipeline's depth carve with its margin DOUBLED (same views, same minimum number of votes); no shell model, no hidden-volume subtraction.
    H_free       (optional, `free` in the config) the silhouette test on the UNCAPPED candidate set (columns up to the item's highest point + the carve margin: a pure visual hull closed at the support surface).
For each variant and each of the nine (d, m) settings: the surviving voxels x the voxel volume (the "raw voxel volume"), plus the number of views, the views that had a usable mask, and reference volumes.

Projection.  A voxel is represented by its CENTRE (the carve's own convention: `carve_survivors` tests voxel centres; counting the centres inside an exact body is an unbiased estimate of its volume, testing corners
would add or remove half a voxel of skin).  The centre is projected with the view's depth intrinsics K_depth (256 x 192, pixel centres on integer indices) and the pose the run fused with (the in-run refined pose at
rung B, the ground-truth pose at P and NP; `views[k] = (K_depth, T_cw, depth)` of `foodscan.volume.depth_views`), exactly as `carve_survivors` and `labels.visible_indices` do; the continuous position in the mask is
x_m = (u + 0.5) mw / dw, y_m = (v + 0.5) mh / dh (u, v: depth-grid coordinates with centres at integers; (x_m, y_m): mask coordinates with the pixel (i, j) covering [i, i + 1) x [j, j + 1)); this is the position of
the point in the 1920-wide RGB image (ARKit convention) scaled to the mask width.  A voxel is "in the image" iff z > 0 and 0 <= u + 0.5 < dw and 0 <= v + 0.5 < dh (the carve's own test).
Dilation.  The mask of a view is the set of pixels whose label belongs to the item; "dilated by d pixels" is the offset of the boundary of that digital mask by d_eff = d x mw / 1920 mask pixels (d is defined at the full
RGB width of 1920 pixels and scaled to the mask's resolution).  The offset is evaluated on a signed distance: sdf = EDT(outside) - 1/2 at an outside pixel centre, -1/2 at an inside one, so that the zero level set lies on the
pixel edges, bilinearly interpolated at the continuous position of the voxel; a voxel is inside the dilated mask iff sdf <= d_eff.  For a straight pixel edge this is exact (the boundary moves by exactly d_eff pixels), and
any d_eff, also below one pixel, is meaningful.
Views.  A view votes only if the item has a non-empty mask in it (a frame in which the segmenter found nothing of the item, or whose mask file is missing, carries no silhouette: counting it would remove every voxel);
`n_views_used` counts these views.  A voxel that lies behind the item's own front surface is inside the mask by construction (it projects onto the item's own pixels), so such a view never votes against it; a voxel
that lies behind ANOTHER object (a neighbour, the plate rim) projects onto a pixel that is not the item's and does vote against it (single foods on a plate: there is no such object; with several items the vote count m
is the protection).  A voxel outside the image in a view gets no vote from it.

Pure functions (numpy / scipy only, unit-tested on analytic shapes without the pipeline: pipeline/tests/test_voldial_hull*.py); `HullRun` installs the capture wrappers around `foodscan.run_meal` (lazy imports).
"""
from __future__ import annotations

import contextlib
import hashlib
import time
import traceback

import numpy as np
from scipy import ndimage

FULL_RGB_W = 1920.0                          # d is in pixels of an image 1920 pixels wide
D_SET = (2.0, 4.0, 8.0)
M_SET = (1, 2, 3)
VARIANTS = ("on_carve", "only", "deep")
EXTRA_VARIANTS = ("free",)
DEFAULT_CFG = {"d": list(D_SET), "m": list(M_SET), "variants": list(VARIANTS), "free": False, "budget": True, "rgb_w": FULL_RGB_W}


def key_of(d: float, m: int) -> str:
    """Column key of a setting: d2m1 (d in pixels at full RGB width, m votes)."""
    return f"d{d:g}m{int(m)}"


def d_eff(d: float, mask_w: float, rgb_w: float = FULL_RGB_W) -> float:
    """Dilation in pixels of a mask `mask_w` pixels wide for a dilation of d pixels at full RGB width."""
    return float(d) * float(mask_w) / float(rgb_w)


# ------------------------------------------------------------------------------------------------------------------------------ the mask as a signed distance
class MaskSDF:
    """Signed distance (pixels) to the boundary of a digital mask, in a window around the mask: -1/2 inside, EDT - 1/2 outside, evaluated at continuous positions by bilinear interpolation.  `reach` is the largest
    dilation that will be asked for: the window extends beyond the mask's bounding box by reach + 2 pixels, a position outside the window is farther than `reach` from the mask and reads +inf."""

    def __init__(self, mask: np.ndarray, reach: float):
        mh, mw = mask.shape
        rows = np.flatnonzero(mask.any(1))
        cols = np.flatnonzero(mask.any(0))
        self.empty = len(rows) == 0
        if self.empty:
            return
        p = int(np.ceil(max(reach, 0.0))) + 2
        self.y0, self.y1 = max(int(rows[0]) - p, 0), min(int(rows[-1]) + 1 + p, mh)
        self.x0, self.x1 = max(int(cols[0]) - p, 0), min(int(cols[-1]) + 1 + p, mw)
        sub = mask[self.y0:self.y1, self.x0:self.x1]
        e = ndimage.distance_transform_edt(~sub)
        self.sdf = np.where(sub, -0.5, e - 0.5).astype(np.float32)

    def at(self, xm: np.ndarray, ym: np.ndarray) -> np.ndarray:
        """sdf at the continuous mask positions (xm, ym) (pixel (i, j) covers [i, i + 1) x [j, j + 1)); +inf outside the window."""
        out = np.full(len(xm), np.inf, np.float32)
        if self.empty or not len(xm):
            return out
        fx, fy = xm - 0.5 - self.x0, ym - 0.5 - self.y0                          # index coordinates of the window (pixel centres at integers)
        h, w = self.sdf.shape
        ok = (fx >= -0.5) & (fx <= w - 0.5) & (fy >= -0.5) & (fy <= h - 0.5)
        if not ok.any():
            return out
        fx, fy = fx[ok], fy[ok]
        i0 = np.clip(np.floor(fx).astype(np.int64), 0, w - 2)
        j0 = np.clip(np.floor(fy).astype(np.int64), 0, h - 2)
        tx, ty = np.clip(fx - i0, 0.0, 1.0), np.clip(fy - j0, 0.0, 1.0)
        s = self.sdf
        v = (s[j0, i0] * (1 - tx) * (1 - ty) + s[j0, i0 + 1] * tx * (1 - ty) + s[j0 + 1, i0] * (1 - tx) * ty + s[j0 + 1, i0 + 1] * tx * ty)
        out[ok] = v
        return out


# ------------------------------------------------------------------------------------------------------------------------------ projection and votes
def mask_coords(X: np.ndarray, K: np.ndarray, T: np.ndarray, dw: int, dh: int, mw: int, mh: int):
    """(index of the voxels in the image, x_m, y_m) of the voxel centres X (N, 3, world) for a view: depth intrinsics K (centres on integers), camera-to-world T (OpenCV axes), depth grid dw x dh, mask mw x mh."""
    c = (X - T[:3, 3]) @ T[:3, :3]                                              # world -> camera
    z = c[:, 2]
    front = z > 1e-6
    zs = np.where(front, z, 1.0)
    xe = K[0, 0] * c[:, 0] / zs + K[0, 2] + 0.5                                   # depth-grid position, pixel (i, j) covering [i, i + 1)
    ye = K[1, 1] * c[:, 1] / zs + K[1, 2] + 0.5
    ins = front & (xe >= 0) & (xe < dw) & (ye >= 0) & (ye < dh)
    idx = np.flatnonzero(ins)
    return idx, xe[idx] * (mw / dw), ye[idx] * (mh / dh)


def silhouette_votes(X: np.ndarray, views, mask_of, d_list=D_SET, rgb_w: float = FULL_RGB_W):
    """Votes against each voxel centre: votes[i, n] = number of views in which voxel n lies inside the image and OUTSIDE the item's mask dilated by d_list[i] pixels (at full RGB width).
    views: [(K, T, depth)] as foodscan.volume.depth_views (only depth.shape is read); mask_of(k): bool (mh, mw) item mask of view k, or None (no mask of the item in that frame: the view is skipped).
    -> (votes int16 (len(d_list), N), info {n_views, n_used, in_image_mean})."""
    d_list = [float(d) for d in d_list]
    votes = np.zeros((len(d_list), len(X)), np.int16)
    n_used, n_in = 0, 0.0
    for k, (K, T, depth) in enumerate(views):
        mask = mask_of(k)
        if mask is None:
            continue
        mh, mw = mask.shape
        des = [d_eff(d, mw, rgb_w) for d in d_list]
        sdf = MaskSDF(mask, max(des))
        if sdf.empty:
            continue
        n_used += 1
        dh, dw = depth.shape
        idx, xm, ym = mask_coords(X, K, T, dw, dh, mw, mh)
        n_in += len(idx) / max(len(X), 1)
        if not len(idx):
            continue
        s = sdf.at(xm, ym)
        for i, de in enumerate(des):
            votes[i, idx[s > de]] += 1
    return votes, {"n_views": len(views), "n_used": n_used, "in_image_mean": n_in / max(n_used, 1)}


# ------------------------------------------------------------------------------------------------------------------------------ the candidate set of the pipeline's carve
def candidates(item_pts: np.ndarray, plane, vox: float = 0.002, margin: float = 0.002, cap_to_surface: bool = True, floor=None, volume=None):
    """Voxel centres (N, 3, world) of the candidate set `foodscan.volume.carve_item_volume` builds for an item (the same lines, the same helpers `_plan_occupancy` and `_fill_nan_inside_footprint`), and the grid:
    {ii, jj, nh, uv0, occ, cand, vox}.  `volume`: the module providing the two helpers (default foodscan.volume)."""
    if volume is None:
        import foodscan.volume as volume
    occ, uv0 = volume._plan_occupancy(item_pts, plane, vox)
    ii, jj = np.nonzero(occ)
    h = plane.height(item_pts)
    if floor is not None:
        h = h - floor(plane.project_2d(item_pts))
    hmax = float(h.max())
    hs = (np.arange(int(np.ceil((hmax + (0.0 if cap_to_surface else margin)) / vox))) + 0.5) * vox
    u, v = plane.basis()
    a, b = uv0[0] + (ii + 0.5) * vox, uv0[1] + (jj + 0.5) * vox
    X = a[:, None, None] * u + b[:, None, None] * v + (hs[None, :, None] - plane.d) * plane.normal
    if floor is not None:
        X = X + floor(np.stack([a, b], 1))[:, None, None] * plane.normal
    if cap_to_surface:
        c = np.floor((plane.project_2d(item_pts) - uv0) / vox).astype(int)
        top = np.full(occ.shape, np.nan)
        np.fmax.at(top, (c[:, 0], c[:, 1]), h)
        top = volume._fill_nan_inside_footprint(top)
        top = np.where(np.isnan(top), np.nanmedian(top), top)
        cand = hs[None, :] <= top[ii, jj][:, None]
        X = X[cand]
    else:
        cand = np.ones((len(ii), len(hs)), bool)
    return X.reshape(-1, 3), {"ii": ii, "jj": jj, "nh": len(hs), "uv0": uv0, "occ": occ, "cand": cand, "vox": vox}


# ------------------------------------------------------------------------------------------------------------------------------ the variants
def variant_keeps(votes: np.ndarray, d_list, m_list, keep_carve, own_fn, keep2_fn, free_only: bool = False) -> dict:
    """{(variant, i_d, i_m): bool (N,)} survivors.  keep_carve: the pipeline's survivors (after its owner filter) or None; own_fn(idx) -> bool of the voxels `idx` that belong to the item (owner filter); keep2_fn(idx) -> bool of the voxels
    `idx` that survive the depth carve with the doubled margin.  Both are evaluated only on the voxels that survive the loosest silhouette setting (votes are non-increasing in d)."""
    N = votes.shape[1]
    i_loose = int(np.argmax(d_list))
    loose = votes[i_loose] < max(m_list)
    idx = np.flatnonzero(loose)
    own = np.zeros(N, bool)
    own[idx] = own_fn(idx) if len(idx) else np.zeros(0, bool)
    if free_only:
        return {("free", i, j): own & (votes[i] < m) for i in range(len(d_list)) for j, m in enumerate(m_list)}
    k2 = np.zeros(N, bool)
    k2[idx] = keep2_fn(idx) if len(idx) else np.zeros(0, bool)
    out = {}
    for i in range(len(d_list)):
        for j, m in enumerate(m_list):
            sil = votes[i] < m
            if keep_carve is not None:
                out[("on_carve", i, j)] = keep_carve & sil
            out[("only", i, j)] = own & sil
            out[("deep", i, j)] = own & sil & k2
    return out


def label_ids(item_id: int, res: dict) -> list[int]:
    """The raw label values of the mask maps that make up the pipeline item `item_id`: the item's own label, the raw ids merged into it by the lift's id repair (`support.lift.merged_ids`: raw -> representative) and by the
    contiguous-item merge (`support.merge.merged`: label -> representative); GT masks and `merge = none` have no merges, so the list is [item_id]."""
    sup = res.get("support") or {}
    m1 = {int(k): int(v) for k, v in (((sup.get("lift") or {}).get("merged_ids")) or {}).items()}
    m2 = {int(k): int(v) for k, v in (((sup.get("merge") or {}).get("merged")) or {}).items()}

    def final(r):
        r = m1.get(r, r)
        return m2.get(r, r)
    cand = {int(item_id)} | set(m1) | set(m1.values()) | set(m2) | set(m2.values())
    return sorted(r for r in cand if r > 0 and final(r) == int(item_id))


def item_f7(call: dict, frame_idx: list[int], masks: dict, ids: list[int], cfg: dict, survivors=None, volume=None) -> tuple[dict, dict]:
    """The F7 columns of one item from the captured call of `carve_item_volume`: ({json-able summary}, {(variant, i_d, i_m): bool keep over the candidate set}).
    call: item_pts, plane, views, owner, item_id, kw (the keywords of the call), v (the raw carved volume, mL), info.  frame_idx: the frame index of each view.  masks: {frame index: label map} as `segment.load_masks`.
    survivors: the carve's own `carve_survivors` (default foodscan.volume.carve_survivors)."""
    if volume is None:
        import foodscan.volume as volume
    if survivors is None:
        survivors = volume.carve_survivors
    d_list, m_list = [float(d) for d in cfg["d"]], [int(m) for m in cfg["m"]]
    kw, info = call["kw"], call["info"]
    vox, margin = float(kw.get("vox", 0.002)), float(kw.get("margin", 0.002))
    views, plane, owner, item_id = call["views"], call["plane"], call["owner"], call["item_id"]
    out: dict = {"n_views": len(views), "cell_ml": vox ** 3 * 1e6, "margin_mm": margin * 1e3, "min_votes": info.get("min_votes"), "d": d_list, "m": m_list}
    ids_arr = np.array(ids, dtype=np.int64)

    def mask_of(k):
        lm = masks.get(frame_idx[k]) if masks is not None else None
        return None if lm is None else np.isin(lm, ids_arr)

    X, geo = candidates(call["item_pts"], plane, vox, margin, bool(kw.get("cap_to_surface", True)), kw.get("floor"), volume)
    N = len(X)
    out["n_cand"] = N
    out["cand_ml"] = N * out["cell_ml"]
    out["cand_count_matches_pipeline"] = bool(N == info.get("carve_candidates"))
    grid = info.get("grid")
    if grid is not None:
        out["cand_grid_matches_pipeline"] = bool(np.array_equal(np.asarray(grid[1]), geo["cand"]))
    if not out["cand_count_matches_pipeline"] or out.get("cand_grid_matches_pipeline") is False:
        raise RuntimeError(f"the rebuilt candidate set ({N} voxels) is not the pipeline's ({info.get('carve_candidates')})")
    keep_carve = np.asarray(grid[0], bool) if grid is not None else None
    if keep_carve is None:                                                    # no grid (interface off, or no survivor): the survivors by the carve's own function and owner filter
        keep_carve = survivors(X, views, margin=margin, min_votes=int(info["min_votes"]), outside=kw.get("outside"))
        if owner is not None and item_id is not None and keep_carve.any():
            _, nn = owner[0].query(X[keep_carve])
            keep_carve[np.flatnonzero(keep_carve)[owner[1][nn] != item_id]] = False
    out["carve_ml"] = float(keep_carve.sum()) * out["cell_ml"]
    out["carve_count_matches_pipeline"] = bool(int(keep_carve.sum()) == info.get("carve_voxels"))
    votes, vinfo = silhouette_votes(X, views, mask_of, d_list, float(cfg.get("rgb_w", FULL_RGB_W)))
    out.update(n_views_used=vinfo["n_used"], in_image_mean=vinfo["in_image_mean"])
    # alignment diagnostic (poses, intrinsics, frame order and masks agree): the share of the item's own cloud points, in the images where they lie, that fall OUTSIDE the mask dilated by the largest d
    pv, pinfo = silhouette_votes(np.asarray(call["item_pts"], float), views, mask_of, [max(d_list)], float(cfg.get("rgb_w", FULL_RGB_W)))
    out["pts_outside_frac"] = float(pv.sum()) / max(len(call["item_pts"]) * pinfo["in_image_mean"] * max(pinfo["n_used"], 1), 1.0)

    def own_fn(idx):
        if owner is None or item_id is None:
            return np.ones(len(idx), bool)
        _, nn = owner[0].query(X[idx])
        return owner[1][nn] == item_id

    def keep2_fn(idx):
        return survivors(X[idx], views, margin=2.0 * margin, min_votes=int(info["min_votes"]), outside=kw.get("outside"))

    keeps = variant_keeps(votes, d_list, m_list, keep_carve, own_fn, keep2_fn)
    cell = out["cell_ml"]
    vol: dict = {}
    for (var, i, j), kp in keeps.items():
        vol.setdefault(var, {})[key_of(d_list[i], m_list[j])] = float(kp.sum()) * cell
    out["vol"] = {v: vol[v] for v in cfg["variants"] if v in vol}
    keeps = {k: v for k, v in keeps.items() if k[0] in cfg["variants"]}
    if cfg.get("free"):
        Xf, geof = candidates(call["item_pts"], plane, vox, margin, False, kw.get("floor"), volume)
        vf, _ = silhouette_votes(Xf, views, mask_of, d_list, float(cfg.get("rgb_w", FULL_RGB_W)))

        def own_f(idx):
            if owner is None or item_id is None:
                return np.ones(len(idx), bool)
            _, nn = owner[0].query(Xf[idx])
            return owner[1][nn] == item_id
        kf = variant_keeps(vf, d_list, m_list, None, own_f, None, free_only=True)
        out["free_n_cand"] = len(Xf)
        out["vol"]["free"] = {key_of(d_list[i], m_list[j]): float(kp.sum()) * cell for (_, i, j), kp in kf.items()}
        # the free grid has a different layer count: not part of the budget keeps
    return out, keeps


# ------------------------------------------------------------------------------------------------------------------------------ capture of one carve run
class HullRun:
    """The F7 state of ONE run of run_meal: install() wraps `foodscan.run_meal.depth_views` (frame index of every view), `foodscan.segment.load_masks` (the masks the run reads) and
    `foodscan.run_meal.carve_item_volume` (the arguments and result of every call); compute(res) then evaluates every item that went through a carve call.  The wrappers return exactly what the wrapped
    functions return; compute() never raises (an error is recorded per item and for the run), so no existing column can change."""

    def __init__(self, cfg: dict | None = None, volume=None):
        self.cfg = {**DEFAULT_CFG, **(cfg or {})}
        self.volume = volume                  # the module with the carve helpers (default: foodscan.volume, imported when first needed); tests pass a privately loaded copy
        self.calls: list[dict] = []
        self.masks = None
        self.view_frames: dict = {}
        self.items: dict = {}                 # pipeline item id -> summary
        self.keeps: dict = {}                 # pipeline item id -> {(variant, i_d, i_m): bool keep}
        self.budget: dict = {}                # filled by budget_patch: pipeline item id -> {(variant, 'dXmY'): component budget}; 'error' / 'tb' when the extra part failed
        self.error: str | None = None
        self.seconds = 0.0                    # compute(): the silhouette part
        self.budget_seconds = 0.0             # budget_patch: the extra budget rows of the H volumes

    def install(self):
        import foodscan.run_meal as RM
        import foodscan.segment as SEG
        orig_c, orig_v, orig_m = RM.carve_item_volume, RM.depth_views, SEG.load_masks
        run = self

        def dviews(scan, *a, **k):
            views = orig_v(scan, *a, **k)
            try:
                stride = k.get("stride", a[0] if a else 2)
                run.view_frames[id(views)] = (views, [f.index for f in scan.good_frames(stride)])
            except Exception:                                                                 # noqa: BLE001
                pass
            return views

        def lmasks(*a, **k):
            out = orig_m(*a, **k)
            run.masks = out[0]
            return out

        def carve(item_pts, plane, views, owner=None, item_id=None, **kw):
            v, info = orig_c(item_pts, plane, views, owner, item_id, **kw)
            run.calls.append({"item_pts": item_pts, "plane": plane, "views": views, "owner": owner, "item_id": item_id, "kw": dict(kw), "v": float(v), "info": info})
            return v, info

        RM.carve_item_volume, RM.depth_views, SEG.load_masks = carve, dviews, lmasks

        def restore():
            RM.carve_item_volume, RM.depth_views, SEG.load_masks = orig_c, orig_v, orig_m
        return restore

    def match(self, item: dict) -> dict | None:
        """The carve call that produced this item's `carve_raw_ml` (the last call with its id and volume)."""
        raw = item.get("carve_raw_ml")
        if raw is None:
            return None
        cands = [c for c in self.calls if c["item_id"] == int(item["id"]) and abs(c["v"] - float(raw)) <= 1e-9 * max(1.0, abs(float(raw)))]
        return cands[-1] if cands else None

    def compute(self, res: dict) -> None:
        t0 = time.time()
        try:
            for it in res.get("items", []):
                call = self.match(it)
                if call is None:
                    continue
                iid = int(it["id"])
                try:
                    vf = self.view_frames.get(id(call["views"]))
                    if vf is None:
                        raise RuntimeError("no frame indices recorded for the views of this call")
                    if self.masks is None:
                        raise RuntimeError("no masks were read by this run")
                    ids = label_ids(iid, res)
                    self.items[iid], self.keeps[iid] = item_f7(call, vf[1], self.masks, ids, self.cfg, volume=self.volume)
                    self.items[iid]["label_ids"] = ids
                except Exception as e:                                                         # noqa: BLE001
                    self.items[iid] = {"error": repr(e), "tb": traceback.format_exc()[-800:]}
        except Exception as e:                                                                 # noqa: BLE001
            self.error = repr(e)
        self.seconds = round(time.time() - t0, 1)


# ------------------------------------------------------------------------------------------------------------------------------ the component budget of the H volumes
@contextlib.contextmanager
def budget_patch(run: HullRun, store: dict):
    """While active, `eval.surfbias_budget.item_budget` is wrapped: the original is called FIRST and its row is returned unchanged; then, for the item whose carve capture is `cap`, the same budget is computed for the survivors of every
    H variant (the cap with `keep` replaced; no shell model, no hidden model: v_final = the raw voxel volume).  The budget's truth occupancy of a voxel does not depend on the survivors, so it is computed once per item
    (`eval.surfbias_truth.fractions` memoised while the context is active).  Rows go to store[item id][(variant, i_d, i_m)]; an error in the extra part is recorded in store['error'] and never reaches the caller."""
    from eval import surfbias_budget as B
    from eval import surfbias_truth as T
    orig_ib, orig_fr = B.item_budget, T.fractions
    cache: dict = {}
    keep_fields = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual", "total_ml", "survivors_ml", "true_grid_ml", "gt_ml", "v_final_ml", "area_cm2")

    def fractions(truth, centres, offsets, to_gt):
        key = (id(truth), id(to_gt), centres.shape, hashlib.blake2b(np.ascontiguousarray(centres).tobytes(), digest_size=8).digest(), offsets.shape)
        if key not in cache:
            cache[key] = orig_fr(truth, centres, offsets, to_gt)
        return cache[key]

    def item_budget(cap, truth, others, own_id, to_gt, from_gt, dish_rel, scalars, *a, **k):
        T.fractions = fractions                                                                   # the stock call fills the cache, the H calls reuse it (same arrays, so the stock row is unchanged)
        try:
            row = orig_ib(cap, truth, others, own_id, to_gt, from_gt, dish_rel, scalars, *a, **k)
        finally:
            T.fractions = orig_fr
        t_h = time.time()
        try:
            cid = int(cap.get("id", -1))
            keeps = run.keeps.get(cid)
            if keeps and cap["keep"].shape[0] == next(iter(keeps.values())).shape[0]:
                d_list, m_list = run.cfg["d"], run.cfg["m"]
                T.fractions = fractions
                rows = {}
                for (var, i, j), kp in keeps.items():
                    raw = float(kp.sum()) * cap["vox"] ** 3 * 1e6
                    sc = {**scalars, "carve_raw_ml": raw, "carve_model_ml": None, "hidden_ml": None, "v_final_ml": raw, "mesh_minus_cap_ml": 0.0}
                    r = orig_ib({**cap, "keep": kp}, truth, others, own_id, to_gt, from_gt, dish_rel, sc, *a, **k)
                    rows[(var, key_of(d_list[i], m_list[j]))] = {f: (float(r[f]) if r.get(f) is not None else None) for f in keep_fields}
                    rows[(var, key_of(d_list[i], m_list[j]))]["check_sum"] = float(r.get("check_sum", float("nan")))
                store[cid] = rows
        except Exception as e:                                                                  # noqa: BLE001
            store["error"] = repr(e)
            store["tb"] = traceback.format_exc()[-800:]
        finally:
            T.fractions = orig_fr
            run.budget_seconds += time.time() - t_h
        return row

    B.item_budget = item_budget
    try:
        yield
    finally:
        B.item_budget, T.fractions = orig_ib, orig_fr


# ------------------------------------------------------------------------------------------------------------------------------ flat columns for the collector
def flat_columns(f7: dict | None, prefix: str = "h_") -> dict:
    """Flat items-CSV columns of an item's F7 summary (floats; the setting keys d2m1 ... in the names)."""
    if not f7:
        return {}
    out: dict = {}
    for k in ("n_views", "n_views_used", "n_cand", "cell_ml", "cand_ml", "carve_ml", "margin_mm", "min_votes", "in_image_mean", "pts_outside_frac"):
        if k in f7 and f7[k] is not None:
            out[f"{prefix}{k}"] = float(f7[k])
    for var, d in (f7.get("vol") or {}).items():
        for key, v in d.items():
            out[f"{prefix}{var}_{key}_ml"] = float(v)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the cell JSON and the collector
def load_cfg(spec: str | None = None) -> dict:
    """The F7 configuration of a runner (`--hull [SPEC]`): the defaults (d 2 / 4 / 8, m 1 / 2 / 3, the three variants, the budget on) overridden by SPEC, a JSON object or the path of a JSON file with any of
    d, m, variants, free, budget.  Validated."""
    import json
    from pathlib import Path
    cfg = {**DEFAULT_CFG, "d": list(D_SET), "m": list(M_SET), "variants": list(VARIANTS)}
    if spec and spec != "default":
        j = json.loads(Path(spec).read_text()) if Path(spec).exists() else json.loads(spec)
        unknown = set(j) - set(DEFAULT_CFG)
        if unknown:
            raise ValueError(f"unknown F7 options {sorted(unknown)}; known {sorted(DEFAULT_CFG)}")
        cfg.update(j)
    cfg["d"] = [float(x) for x in cfg["d"]]
    cfg["m"] = [int(x) for x in cfg["m"]]
    if not cfg["d"] or not cfg["m"] or min(cfg["d"]) < 0 or min(cfg["m"]) < 1:
        raise ValueError(f"F7: d must be a non-empty list of pixel counts >= 0 and m of vote counts >= 1, got {cfg['d']} / {cfg['m']}")
    if not set(cfg["variants"]) <= set(VARIANTS) or not cfg["variants"]:
        raise ValueError(f"F7 variants must be a non-empty subset of {VARIANTS}, got {cfg['variants']}")
    cfg["free"], cfg["budget"] = bool(cfg["free"]), bool(cfg["budget"])
    return cfg


def f7_row(run: HullRun | None, item_id: int) -> dict | None:
    """The `f7` entry of an item row of the cell JSON: the item's summary and, when the budget was computed, `budget` {"variant|dXmY": components}; None when the item had no carve call."""
    if run is None or int(item_id) not in run.items:
        return None
    out = dict(run.items[int(item_id)])
    b = run.budget.get(int(item_id))
    if b:
        out["budget"] = {f"{var}|{key}": row for (var, key), row in b.items()}
    return out


def budget_table(root, celltags=None):
    """Long table of the component budgets of the H volumes from the cell JSONs under `root`: one row per cell x item x variant x setting (pandas; empty when no cell carries one)."""
    import json
    from pathlib import Path

    import pandas as pd
    root = Path(root)
    rows = []
    tags = list(celltags) if celltags else sorted(d.name for d in root.iterdir() if d.is_dir() and any(d.glob("s*.json")))
    for tag in tags:
        for f in sorted((root / tag).glob("s*.json")):
            j = json.loads(f.read_text())
            if "error" in j:
                continue
            for r in j.get("rows", []):
                b = (r.get("f7") or {}).get("budget") or {}
                for vk, row in b.items():
                    var, key = vk.split("|")
                    rows.append({"celltag": j["celltag"], "scene": j["scene"], "item_id": r["item_id"], "variant": var, "setting": key, **row})
    return pd.DataFrame(rows)
