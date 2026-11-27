"""Per-item features for a LEARNED volume estimator, computed from the intermediates of the full-geometric-stack harness.

The harness is eval.synthstack_run (-> carvefix_synth -> posecorr_split_run.run_scene -> sam3d_synth_prep.gt_run): pose refinement, GT dish
support, GT instance masks, 24 views stride 1 conf >= 1, derived shell model, frozen amodal fill, sauce thin layer (see
results/error_budget/synth_learn/HARNESS.md).  `extract_scene` is meant to be called from P.shipped (after synthstack_run's own hook has put
ship_*, amodal_add_ml, a_obs_cm2, kind on every result item) and re-derives the per-item carve ONCE MORE (same calls, same inputs) so the voxel
grid is available.  foodscan is imported read-only.

Column groups (see COLUMN_GROUPS); everything is per item, key = (scene_id, item_id).  Oracle inputs of the harness stay in (GT dish
support heights `sup_*gt*`, `lbl_*` labels); columns that use a class (kind / name) are in CLASS_COLS, `feature_columns(use_class=False)` drops them.
Grid tensor (GRID_CHANNELS, 64 x 64, 3 mm cells, centred on the item's observed centroid, float16, heights / HS).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

SAUCE_T_M = 8.189281643514171 / 10.0 / 100.0       # synthstack_report.T_CM = 0.8189 cm: median over the 40 v3-TRAIN topping-kind items
SKIP_KINDS = ("leaf", "topping")                  # foodscan.amodal_fill.SKIP_KINDS (class gate of the amodal add)
CONTACT_KINDS = ("single", "pieces", "pile", "leaf", "topping", "puree", "liquid", "solid")
CELL, W, HS = 0.003, 64, 0.05                       # grid cell (m), window cells, height scale (m)
FORCED_MARGIN_M = 0.004                             # margin / sigma of the forced carve when the harness gate declines
VOX = 0.002                                         # carve voxel (volume.carve_item_volume default)
GRID_CHANNELS = ("item_obs", "item_top", "carved_top", "carved_thick", "carved_free", "unknown", "nbr_obs", "nbr_top", "support_gt", "bg_obs_top")

CLASS_COLS = ["kind", "name", "v_stack_ml", "v_r3_ml", "amodal_add_gated_ml", "sauce_layer_ml", "gate_skip"] + [f"contact_cm2_{k}" for k in CONTACT_KINDS] + ["topping_cover_frac", "topping_nbr_cm2"]
KEY_COLS = ["scene_id", "item_id", "split"]


# ---------------------------------------------------------------- stack composition (== eval.synthstack_report.build, refine rung R4)
def compose_stack(model_ml: float, auto_ml: float, add_ml: float, kind: str, a_obs_cm2) -> dict:
    """R2 = shell-model volume (the shipped auto volume when the carve gate declined), R3 = R2 + gated amodal add, R4 = topping items -> a_obs x t."""
    r2 = float(model_ml if model_ml is not None else auto_ml)
    skip = kind in SKIP_KINDS
    add_g = 0.0 if skip else float(add_ml)
    r3 = r2 + add_g
    layer = float("nan") if a_obs_cm2 is None else float(a_obs_cm2) * 1e-4 * SAUCE_T_M * 1e6        # cm2 -> m2, x t (m), -> mL
    r4 = layer if (kind == "topping" and np.isfinite(layer)) else r3
    return {"v_r2_ml": r2, "amodal_add_gated_ml": add_g, "v_r3_ml": r3, "sauce_layer_ml": layer, "v_stack_ml": float(r4),
            "v_stack_noclass_ml": r2 + float(add_ml), "gate_skip": int(skip)}


# ---------------------------------------------------------------- visible-surface shape descriptors
def topmap(ip: np.ndarray, pi, vox: float = VOX):
    """(top (nu,nv) m with NaN outside the footprint, occ bool, observed bool, uv0): the carve's own plan occupancy + per-cell max height, holes filled."""
    from foodscan.volume import _fill_nan_inside_footprint, _plan_occupancy
    occ, uv0 = _plan_occupancy(ip, pi, vox)
    h = pi.height(ip)
    c = np.floor((pi.project_2d(ip) - uv0) / vox).astype(int)
    c = np.clip(c, 0, np.array(occ.shape) - 1)
    top = np.full(occ.shape, np.nan)
    np.fmax.at(top, (c[:, 0], c[:, 1]), h)
    obs = np.isfinite(top) & occ
    top = _fill_nan_inside_footprint(top)
    top = np.where(occ & np.isnan(top), np.nanmedian(top) if np.isfinite(top).any() else 0.0, top)
    return np.where(occ, top, np.nan), occ, obs, uv0


def shape_descriptors(top: np.ndarray, occ: np.ndarray, obs: np.ndarray, vox: float = VOX) -> dict:
    """Footprint / height / surface / roughness descriptors of the visible surface (mm, cm2, mL)."""
    n = int(occ.sum())
    if n < 4:
        return {"fp_area_cm2": n * (vox * 100) ** 2}
    area = n * (vox * 100) ** 2
    hv = top[occ] * 1e3
    edge = occ & ~ndimage.binary_erosion(occ)
    per = float(edge.sum()) * vox * 100
    f = {"fp_area_cm2": area, "fp_perim_cm": per, "fp_circularity": 4 * math.pi * area / max(per ** 2, 1e-9),
         "fp_eqdiam_cm": 2 * math.sqrt(area / math.pi),
         "h_max_mm": float(hv.max()), "h_mean_mm": float(hv.mean()), "h_med_mm": float(np.median(hv)), "h_p90_mm": float(np.percentile(hv, 90)),
         "h_std_mm": float(hv.std()), "plane_closed_ml": float(np.nansum(top[occ]) * vox ** 3 / vox * 1e6)}
    f["h_over_eqdiam"] = f["h_max_mm"] / (10 * f["fp_eqdiam_cm"])
    f["h_over_sqrt_area"] = f["h_max_mm"] / (10 * math.sqrt(area))
    f["thin"] = int(f["h_max_mm"] < 5.0)
    ii, jj = np.nonzero(occ)
    cov = np.cov(np.c_[ii, jj].T) if n > 2 else np.eye(2)
    ev = np.sort(np.linalg.eigvalsh(cov))
    f["fp_elongation"] = float(math.sqrt(ev[1] / max(ev[0], 1e-9)))
    idx = ndimage.distance_transform_edt(~occ, return_distances=False, return_indices=True)
    tf = top[idx[0], idx[1]]
    gx, gy = np.gradient(tf, vox)
    f["surf_top_cm2"] = float((np.sqrt(1 + gx ** 2 + gy ** 2)[occ]).sum() * (vox * 100) ** 2)
    f["surf_total_cm2"] = f["surf_top_cm2"] + per * f["h_mean_mm"] / 10
    f["surf_over_vol_cm"] = f["surf_total_cm2"] / max(f["plane_closed_ml"], 1e-9)
    sm = ndimage.gaussian_filter(np.where(occ, tf, 0), 2.0)
    f["rough_mm"] = float(np.abs(tf - sm)[occ & ~ndimage.binary_dilation(edge, iterations=2)].mean() * 1e3) if (occ & ~ndimage.binary_dilation(edge, iterations=2)).any() else 0.0
    f["porosity"] = float(1 - obs.sum() / max(n, 1))             # footprint cells with no observed point (holes filled / closed by the carve)
    return f


def view_coverage(top: np.ndarray, occ: np.ndarray, uv0, pi, views, vox: float = VOX) -> dict:
    """Occlusion-free view statistics of the top surface: share of footprint cells whose surface normal faces >= k of the cameras (cos > 0.15),
    camera elevations about the footprint centre (all views), azimuth gap (deg) like volume.auto_carve."""
    if not views or occ.sum() < 4:
        return {}
    ii, jj = np.nonzero(occ)
    u, v = pi.basis()
    tf = np.where(occ, top, np.nan)
    idx = ndimage.distance_transform_edt(~occ, return_distances=False, return_indices=True)
    tz = tf[idx[0], idx[1]]
    gx, gy = np.gradient(tz, vox)
    nl = np.stack([-gx, -gy, np.ones_like(gx)], -1)[ii, jj]
    nl /= np.linalg.norm(nl, axis=1, keepdims=True)
    a, b, h = uv0[0] + (ii + 0.5) * vox, uv0[1] + (jj + 0.5) * vox, top[ii, jj]
    X = a[:, None] * u + b[:, None] * v + (h[:, None] - pi.d) * pi.normal
    nw = nl[:, 0:1] * u + nl[:, 1:2] * v + nl[:, 2:3] * pi.normal
    cams = np.array([T[:3, 3] for _, T, _ in views])
    d = cams[None] - X[:, None]
    d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
    cnt = ((d * nw[:, None]).sum(2) > 0.15).sum(1)
    f = {f"top_seen_ge{k}": float((cnt >= k).mean()) for k in (1, 3, 6, 12)}
    f["top_seen_mean_views"] = float(cnt.mean())
    cen = X.mean(0)
    rel = cams - cen
    el = np.degrees(np.arcsin(np.clip(pi.height(cams) - pi.height(cen[None])[0], -9, 9) / np.linalg.norm(rel, axis=1)))
    f.update(view_elev_min=float(el.min()), view_elev_mean=float(el.mean()), view_elev_max=float(el.max()), n_views=len(views))
    az = np.sort(np.arctan2(rel @ v, rel @ u))
    f["view_az_gap_deg"] = float(np.degrees(np.max(np.diff(np.r_[az, az[0] + 2 * np.pi]))))
    return f


# ---------------------------------------------------------------- scene maps: context + grid tensor (3 mm cells in the table-plane frame)
class SceneMaps:
    """Dense 3 mm top-height maps per food label and non-food ("bg": label 0 or >= 252, 2 mm above the table) points of one scene, in the scene plane's basis."""

    def __init__(self, xyz, lab, plane):
        self.plane = plane
        h = plane.height(xyz)
        uv = plane.project_2d(xyz)
        ok = (h > -0.03) & (h < 0.25)
        self.o = np.floor(uv[ok].min(0) / CELL).astype(int) - W
        ij = np.floor(uv[ok] / CELL).astype(int) - self.o
        self.shape = tuple(ij.max(0) + 1 + W)
        self.h, self.lab = h[ok].astype(np.float32), lab[ok]
        self.ij = ij
        self.top = {}
        for l in np.unique(self.lab[(self.lab > 0) & (self.lab < 252)]):
            m = (self.lab == l) & (self.h > 0.002)
            self.top[int(l)] = self._max(m)
        self.bg = self._max(((self.lab == 0) | (self.lab >= 252)) & (self.h > 0.002))      # non-food above the table = dish (the lift has no container class)

    def _max(self, m):
        g = np.full(self.shape, -np.inf, np.float32)
        if m.any():
            np.maximum.at(g, (self.ij[m, 0], self.ij[m, 1]), self.h[m])
        return g

    def centroid_cell(self, i):
        g = np.isfinite(self.top[i])
        c = np.argwhere(g)
        return np.floor(c.mean(0)).astype(int) if len(c) else None


def context_features(sm: SceneMaps, i: int, kinds: dict) -> dict:
    """Contact / under / over / sauce / dish descriptors from the observed 3 mm maps. `kinds` = {label: kind}."""
    A = np.isfinite(sm.top[i])
    f = {"n_food_items": len(sm.top), "n_neighbours": 0}
    if A.sum() < 4:
        return f
    F = ndimage.binary_fill_holes(ndimage.binary_closing(A, iterations=2))
    ring = ndimage.binary_dilation(A, iterations=1)
    others = [l for l in sm.top if l != i]
    nb_top = np.full(sm.shape, -np.inf, np.float32)
    cm = {k: 0.0 for k in CONTACT_KINDS}
    n_touch, top_nbr_cells = 0, np.zeros(sm.shape, bool)
    for j in others:
        B = np.isfinite(sm.top[j])
        nb_top = np.maximum(nb_top, sm.top[j])
        c = float((ring & B).sum()) * (CELL * 100) ** 2
        if c > 0:
            n_touch += 1
            k = kinds.get(j, "pile")
            cm[k if k in cm else "pile"] += c
        if kinds.get(j) == "topping":
            top_nbr_cells |= B
    area = float(F.sum()) * (CELL * 100) ** 2
    nbo = np.isfinite(nb_top)
    under = F & nbo & (~A | (nb_top > sm.top[i] + 0.001))
    over = F & A & nbo & (sm.top[i] > nb_top + 0.001)
    f.update(n_neighbours=n_touch, contact_total_cm2=sum(cm.values()), contact_frac=sum(cm.values()) / max(area, 1e-9),
             frac_under_nbr=float(under.sum() / F.sum()), frac_over_nbr=float(over.sum() / F.sum()), obs_fp_cm2_3mm=area,
             topping_cover_frac=float((F & top_nbr_cells).sum() / F.sum()), topping_nbr_cm2=float((F & top_nbr_cells).sum()) * (CELL * 100) ** 2)
    f.update({f"contact_cm2_{k}": v for k, v in cm.items()})
    # observable dish proxies (background-labelled points around the item): flat plate vs bowl well
    bb = ndimage.binary_dilation(F, iterations=int(0.06 / CELL))
    bg = np.where(np.isfinite(sm.bg), sm.bg, np.nan)
    v = bg[bb]
    v = v[np.isfinite(v)]
    if len(v) > 10:
        f.update(dish_obs_h_p5_mm=float(np.percentile(v, 5) * 1e3), dish_obs_h_p95_mm=float(np.percentile(v, 95) * 1e3),
                 dish_obs_h_std_mm=float(v.std() * 1e3), dish_obs_cover=float(len(v) / bb.sum()))
    return f


def item_grid(sm: SceneMaps, i: int, kinds_unused, carve=None, sup_gt=None, med_sup: float = 0.0) -> np.ndarray:
    """(len(GRID_CHANNELS), W, W) float16 window around the item's observed centroid. Heights / HS (m).
    carve = (S dense bool survivor grid, Cd dense bool candidate grid, uv0, vox) from the harness carve (support-relative heights); sup_gt = Support."""
    x = np.zeros((len(GRID_CHANNELS), W, W), np.float32)
    c0 = sm.centroid_cell(i)
    if c0 is None:
        return x.astype(np.float16)
    org = c0 - W // 2
    sl = (slice(max(org[0], 0), min(org[0] + W, sm.shape[0])), slice(max(org[1], 0), min(org[1] + W, sm.shape[1])))
    dst = (slice(sl[0].start - org[0], sl[0].stop - org[0]), slice(sl[1].start - org[1], sl[1].stop - org[1]))

    def put(ch, g, scale=1.0):
        s = g[sl]
        ok = np.isfinite(s)
        x[ch][dst][ok] = s[ok] / scale
    A = np.isfinite(sm.top[i])
    put(0, np.where(A, 1.0, -np.inf))
    put(1, sm.top[i], HS)
    nb = np.full(sm.shape, -np.inf, np.float32)
    for j, g in sm.top.items():
        if j != i:
            nb = np.maximum(nb, g)
    put(6, np.where(np.isfinite(nb), 1.0, -np.inf))
    put(7, nb, HS)
    put(9, sm.bg, HS)
    # window cell centres (scene plane basis) for the resampled channels
    ii, jj = np.meshgrid(np.arange(W), np.arange(W), indexing="ij")
    uv = (np.stack([ii, jj], -1) + org + sm.o + 0.5).reshape(-1, 2) * CELL
    u, v = sm.plane.basis()
    P = uv[:, 0:1] * u + uv[:, 1:2] * v - sm.plane.d * sm.plane.normal           # points on the plane
    if sup_gt is not None:
        x[8] = (sup_gt.height_at(P).reshape(W, W) / HS)
    if carve is not None:
        S, Cd, uv0, vox = carve
        k = np.floor((uv - uv0) / vox).astype(int)
        ins = (k >= 0).all(1) & (k[:, 0] < S.shape[0]) & (k[:, 1] < S.shape[1])
        kk = k[ins]
        nh = S.shape[2]
        zs = (np.arange(nh) + 1) * vox
        thick = np.zeros(len(uv)); topv = np.zeros(len(uv)); free = np.zeros(len(uv))
        thick[ins] = S[kk[:, 0], kk[:, 1]].sum(1) * vox
        topv[ins] = (S[kk[:, 0], kk[:, 1]] * zs).max(1)
        free[ins] = (Cd[kk[:, 0], kk[:, 1]].sum(1) - S[kk[:, 0], kk[:, 1]].sum(1)) * vox
        x[2] = ((topv + med_sup) / HS).reshape(W, W)
        x[2][topv.reshape(W, W) == 0] = 0
        x[3] = (thick / HS).reshape(W, W)
        x[4] = (free / HS).reshape(W, W)
        foot = np.zeros(len(uv), bool); foot[ins] = Cd[kk[:, 0], kk[:, 1]].any(1)
        x[5] = (foot.reshape(W, W) & (x[0] == 0)).astype(np.float32)           # closed footprint without an observed item point: unknown
    return np.clip(x, -8, 8).astype(np.float16)


def dense_carve(grid):
    """(S survivors, Cd candidates, uv0, vox) dense bool grids from carve_item_volume(..., interface=True)[1]['grid']."""
    keep, cand, occ, ii, jj, nh, uv0, vox = grid
    S = np.zeros(tuple(occ.shape) + (nh,), bool)
    C = np.zeros_like(S)
    sub = np.zeros((len(ii), nh), bool); sub[cand] = keep; S[ii, jj] = sub
    C[ii, jj] = cand
    return S, C, np.asarray(uv0), vox


# ---------------------------------------------------------------- the per-scene hook
def extract_scene(cl: Path, sd: Path, res: dict, split: str = "") -> tuple[list[dict], np.ndarray]:
    """Rows (one dict per GT item; harness items carry features, dropped ones only labels) + grids (n_harness_items, C, W, W) float16.
    Call after the synthstack hook so res['items'] carry ship_*/amodal_add_ml/a_obs_cm2/kind; (cl, sd, res) as in posecorr_split_run.shipped."""
    from eval import sam3d_synth_prep as prep
    from foodscan import hull_excess
    from foodscan.loader import Scan
    from foodscan.volume import (Plane, carve_item_volume, carve_plan, carve_shell_model_ml, convex_hull_volume, depth_views, make_owner)

    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = prep.gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    views = depth_views(Scan(cl, poses="arkit"), stride=1, min_conf=1)
    owner = make_owner(pts, food)
    gt = json.loads((sd / "gt.json").read_text())
    gti = {int(g["id"]): g for g in gt["items"]}
    cont = gt.get("container", {})
    sm = SceneMaps(pts, lab.astype(int), plane)
    kinds = {int(it["id"]): it.get("kind", "pile") for it in res["items"]}
    scene_env = float(sum(it["volume_envelope_ml"] for it in res["items"]))
    rows, grids, done = [], [], set()
    for it in res["items"]:
        i = int(it["id"])
        done.add(i)
        g = gti.get(i, {})
        r = {"scene_id": cl.name, "item_id": i, "split": split, "harness_ok": 1, "name": it["name"], "kind": it["kind"], "n_points": it["n_points"],
             "v_r0_ml": it["ship_auto_ml"], "v_model_ml": it.get("ship_model_ml"), "v_raw_ml": it.get("ship_raw_ml"), "v_plane_ml": it["ship_plane_ml"],
             "v_env_ml": it["volume_envelope_ml"], "amodal_add_ml": it["amodal_add_ml"], "a_obs_cm2": it["a_obs_cm2"], "carve_used": int(it["ship_auto_used"]),
             "carve_sigma_mm": it["ship_sigma_mm"], "carve_margin_mm": it["ship_margin_mm"], "scene_env_ml": scene_env,
             "container_kind_gt": cont.get("kind"), "sup_gt_dish_h_mm": None}
        r.update(compose_stack(it.get("ship_model_ml"), it["ship_auto_ml"], it["amodal_add_ml"], it["kind"], it["a_obs_cm2"]))
        ip = sup.points_above(pts[food == i], min_height=0.001)
        med = float(np.median(sup.height_at(ip)))
        pi = Plane(plane.normal, plane.d - med)
        ipi = pi.height(ip) > 0.001
        r["sup_gt_dish_h_mm"] = med * 1e3
        r["sup_gt_dish_h_std_mm"] = float(sup.height_at(ip).std() * 1e3)
        top, occ, obs, uv0 = topmap(ip[ipi], pi)
        r.update(shape_descriptors(top, occ, obs))
        r.update(view_coverage(top, occ, uv0, pi, views))
        try:
            r["hull_convex_ml"] = convex_hull_volume(ip[ipi], pi)
            r["hull_over_plane"] = r["hull_convex_ml"] / max(r.get("plane_closed_ml", np.nan), 1e-9)
        except Exception:                                                                 # noqa: BLE001
            pass
        carve = None
        use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
        sig = info["sigma_mm"] / 1000 if info["sigma_mm"] is not None else None
        if not use:       # the harness gate declined (few/uneven views or noise outside 0.3-12 mm): features from a FORCED carve with margin = sigma = 4 mm, flagged carve_forced
            margin, sig = FORCED_MARGIN_M, FORCED_MARGIN_M
        r["carve_forced"] = int(not use)
        raw, ci = carve_item_volume(ip[ipi], pi, views, owner, i, margin=margin, interface=True)
        model = carve_shell_model_ml(raw, ci.get("interface"), views, sig, margin, ci["min_votes"])
        r["carve_raw_ml"], r["carve_model_ml"] = float(raw), float(model)
        if use:
            r["chk_raw_ml"], r["chk_model_ml"] = float(raw), float(model)                  # must equal the harness ship_raw_ml / ship_model_ml
        r["carve_iface_cm2"] = ci.get("interface", {}).get("area_m2", 0.0) * 1e4
        r["carve_shell_t_mm"] = (raw - model) / max(r["carve_iface_cm2"], 1e-9) * 10 if r["carve_iface_cm2"] else 0.0
        r["carve_over_plane"] = raw / max(r.get("plane_closed_ml", np.nan), 1e-9)
        r["carve_removed_frac"] = 1 - raw / max(r.get("plane_closed_ml", np.nan), 1e-9)
        if "grid" in ci:
            try:
                hf = hull_excess.hull_features(ci["grid"], pi, views, ci["min_votes"])
                r.update({f"hf_{k}": v for k, v in hf.items() if isinstance(v, (int, float))})
                r["unobs_zone_ml"] = hf.get("fU_tot", np.nan) * hf["V_ml"] if hf.get("ok") else np.nan
                if hf.get("ok"):
                    for k in ("geom", "frac", "reg"):
                        r[f"hidden_{k}_excess_ml"] = hull_excess.excess_ml(k, hf, model, all_views=True)
            except Exception as e:                                                        # noqa: BLE001
                r["hf_error"] = repr(e)[:80]
            carve = dense_carve(ci["grid"])
        r.update(context_features(sm, i, kinds))
        grids.append(item_grid(sm, i, None, carve, sup, med))
        r.update(_labels(g))
        rows.append(r)
    for i, g in gti.items():                       # GT items the harness dropped (< 50 points above the support): labels only
        if i not in done:
            rows.append({"scene_id": cl.name, "item_id": i, "split": split, "harness_ok": 0, "name": g.get("name"), **_labels(g)})
    return rows, (np.stack(grids) if grids else np.zeros((0, len(GRID_CHANNELS), W, W), np.float16))


def _labels(g: dict) -> dict:
    return {"lbl_gt_ml": g.get("volume_ml"), "lbl_env_ml": g.get("volume_envelope_ml"), "lbl_hull_ml": g.get("hull_volume_ml"),
            "lbl_kind": (g.get("shape") or {}).get("kind"), "lbl_asset_id": g.get("asset_id"), "lbl_source": g.get("source"),
            "lbl_category": g.get("category"), "lbl_name": g.get("name"), "lbl_off_container": int(bool(g.get("off_container"))),
            "lbl_visible_frac": g.get("visible_surface_frac"), "lbl_contact_frac": g.get("contact_surface_frac"),
            "lbl_vol_above_container_ml": g.get("volume_above_container_ml")}


def feature_columns(df_cols, use_class: bool = True) -> list[str]:
    """Numeric model inputs: everything except keys, lbl_* labels, string columns, chk_* checks and (use_class=False) CLASS_COLS."""
    skip = set(KEY_COLS) | {"harness_ok", "name", "kind", "container_kind_gt", "hf_error", "hf_ok", "hf_mv"} | (set() if use_class else set(CLASS_COLS))
    return [c for c in df_cols if c not in skip and not c.startswith(("lbl_", "chk_"))]
