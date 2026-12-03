"""madima track step C: per-view real-depth-vs-GT analysis (pose refinement, encoding fit, error statistics).

    python -I -m eval.madima_depth_run --root DATA --reg REG_DIR --out OUT_DIR [--views Meal03:40 ...] [--shard i --nshards n] [--no-refine]

For every view with a silhouette registration (eval.madima_reg_run) and OUT_DIR/<Meal>_<dist>.json is absent:
  1. depth-guided pose refinement (dx, dy, yaw, tilt; h and f stay at the silhouette fit) -> OUT_DIR/pose/<view>.json (also written for --no-refine: the silhouette-only pose),
  2. full-resolution GT render, regions, per-view affine fit real = a + b z,
  3. `analyse()` statistics -> OUT_DIR/<view>.json, error map -> OUT_DIR/maps/<view>.npz (float16, not committed).
`analyse` takes the depth in file units, so madima_twin runs the identical code on simulated sensors.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from eval import madima_depth as D
from eval import madima_io as IO
from eval import madima_reg_run as RR
from eval import madima_register as RG


class ViewContext:
    """Everything about one view that does not depend on the depth map being analysed (real or simulated)."""

    def __init__(self, root: Path, meal: dict, dist: str, reg: dict, pose: dict | None = None):
        self.meal, self.dist = meal, dist
        self.v = IO.load_lidar(meal["dir"], dist)
        self.mm = IO.meal_meshes(meal["dir"])
        self.reg = reg
        self.names = reg["names"]
        self.masks = {n: self.v["mask"] == lab for n, lab in self._label_of(self.v, self.names).items()}
        meshes = {n: RR.mesh_of(self.mm, reg["mesh_folders"][n]) for n in self.names}
        if reg.get("label_assignment_changed"):
            pass                                                          # mesh_folders already holds the assignment that fitted (name -> folders)
        self.isc = RG.Scene(meshes)
        self.psc = None
        if self.mm["scaled"]:
            o = IO.parse_obj(self.mm["scaled"])
            vv, ff = RG.filter_scaled_mesh(o["v"], o["f"])
            self.psc = RG.Scene({"scaled": (vv, ff)})
        self.p_sil = np.array([reg["params"][k] for k in RG.PARAM_NAMES])
        self.ctr = np.array(reg["ctr"])
        self.p = np.array(pose["p"]) if pose else self.p_sil.copy()
        zc = IO._find_ci(IO.zoe_dir(meal["dir"], dist), "mask.png")
        zm = np.asarray(Image.open(zc)) if zc else None
        self.card = None if zm is None else IO._resize_label((zm[..., 0] if zm.ndim == 3 else zm).astype(np.uint8), self.v["depth"].shape) == 255
        self.items_u = np.any([self.masks[n] for n in self.names], 0)
        self.table_surface = D.table_from_rgb(self.v["rgb"])

    @staticmethod
    def _label_of(v, names):
        inv = {n: lab for lab, n in v["labels"].items()}
        return {n: inv[n] for n in names}

    def render(self):
        self.gt = D.render_gt(self.p, self.ctr, self.psc, self.isc)
        self.px_mm = float(self.gt["C"][2] * 10.0 / self.gt["f"])
        self.regions = D.region_masks(self.masks, self.gt, self.v["depth"], None, self.card, self.px_mm, self.table_surface)
        self.fit_sel, self.fit_parts = D.fit_region(self.gt, self.v["depth"], self.items_u, self.card, 1.0, self.table_surface)
        return self


def refine(ctx: ViewContext, n_max: int = 600) -> dict:
    sil = {n: ndimage.zoom(ctx.masks[n].astype(float), (384 / D.H0, 288 / D.W0), order=1) > 0.5 for n in ctx.names}
    t0 = time.time()
    p, info = D.refine_pose_depth(ctx.v["depth"], ctx.p_sil, ctx.ctr, ctx.psc, ctx.isc, ctx.items_u, ctx.card, sil_masks_ds=sil, n_max=n_max, table_full=ctx.table_surface)
    info["seconds"] = round(time.time() - t0, 1)
    return {"p": [float(x) for x in p], "p_sil": [float(x) for x in ctx.p_sil], "info": info}


def analyse(ctx: ViewContext, real_units: np.ndarray, s_quant: float, fit_affine: tuple | None = None) -> dict:
    """All statistics of one depth map (file units, 0 = invalid) against the context's GT.  If fit_affine is None (a, b) is fitted on the fit region, else it is used as given."""
    gt, R = ctx.gt, ctx.regions
    if fit_affine is None:
        a, b, rms_units, n_fit = D.robust_affine(real_units, gt["z_mm"], ctx.fit_sel)
    else:
        (a, b), rms_units, n_fit = fit_affine, float("nan"), 0
    z_est = D.to_range_mm(real_units, a, b)
    valid = (real_units > 0) & np.isfinite(gt["z_mm"])
    err = np.where(valid, z_est - gt["z_mm"], np.nan)
    out = {"affine": {"a": a, "b_units_per_mm": b, "fit_rms_units": rms_units, "fit_rms_mm": rms_units / abs(b) if b else None, "n_fit": n_fit,
                      "s_quant_units": s_quant, "quant_step_mm": s_quant / abs(b)},
           "regions": {}}
    for k in ("food", "plate", "table", "edge_food"):
        out["regions"][k] = D.stats(err[R[k]])
    # plane-removed (rigid-alignment-proof) spread per flat region
    for k in ("table", "plate", "food"):
        m = R[k]
        if m.sum() > 2000:
            r = D.remove_plane(err, m)
            out["regions"][k]["after_plane_rms"] = float(np.sqrt(np.nanmean(r[m] ** 2)))
            out["regions"][k]["after_plane_mad_sigma"] = D.mad_sigma(r[m])
    out["bias_lowfreq"] = D.bias_lowfreq(err, R, ctx.px_mm)
    # second encoding fit on plate + food only (the black table is a poor reflector; its range error is view dependent): gain, offset, and the errors under THAT fit
    pf_sel = (ctx.fit_parts["plate"] | ctx.fit_parts["food"]) & ctx.fit_sel
    if pf_sel.sum() > 2000:
        a2, b2, rms2, n2 = D.robust_affine(real_units, gt["z_mm"], pf_sel)
        err2 = np.where(valid, D.to_range_mm(real_units, a2, b2) - gt["z_mm"], np.nan)
        out["affine_pf"] = {"a": a2, "b_units_per_mm": b2, "fit_rms_units": rms2, "fit_rms_mm": rms2 / abs(b2) if b2 else None, "n_fit": n2}
        out["regions_pf"] = {k: D.stats(err2[R[k]]) for k in ("food", "plate", "table", "edge_food")}
        out["table_offset_vs_plate_pf_mm"] = float(np.median(err2[R["table"]]) - np.median(err2[R["plate"]])) if R["table"].any() and R["plate"].any() else None
    out["table_minus_plate_allfit_mm"] = float(np.median(err[R["table"]]) - np.median(err[R["plate"]])) if R["table"].any() and R["plate"].any() else None
    zt = gt["z_mm"]
    out["levels"] = {"real_table_med": float(np.median(real_units[R["table"]])) if R["table"].any() else None, "real_plate_med": float(np.median(real_units[R["plate"]])) if R["plate"].any() else None,
                     "real_food_p95": float(np.percentile(real_units[R["food"]], 95)) if R["food"].any() else None, "real_max": float(real_units.max()), "real_min_pos": float(real_units[real_units > 0].min()),
                     "gt_z_table_mm": float(np.median(zt[R["table"]])) if R["table"].any() else None, "gt_z_plate_mm": float(np.median(zt[R["plate"]])) if R["plate"].any() else None,
                     "gt_z_min_mm": float(np.nanmin(zt[valid])) if valid.any() else None}
    # label-free flat-patch RMS (9x9, inverse-depth plane fit) on table / plate flats, native grid and 3x box-reduced grid, and the quantisation floor of the format (GT through the same quantiser)
    flat = R["table"] | R["plate"]
    real_q = D.quantise_like_file(gt["z_mm"], a, b, s_quant)
    z_q = D.to_range_mm(real_q, a, b)
    for tag, zz in (("real", z_est), ("quant_floor", z_q), ("gt_exact", gt["z_mm"])):
        out[f"patch_rms_{tag}_mm"] = D.patch_rms_flat(zz, flat)[0]
        zd = D.box_down(np.nan_to_num(zz), 3)
        fd = D.box_down(flat.astype(float), 3) > 0.99
        out[f"patch_rms_{tag}_3x_mm"] = D.patch_rms_flat(zd, fd)[0]
    out["quant_floor_rms_mm"] = float(np.sqrt(np.nanmean((z_q - gt["z_mm"])[flat] ** 2)))
    out["incidence"] = D.incidence_stats(err, gt["cos_inc"], R["food"] | R["plate"])
    out["top_height"] = D.top_height_bias(err, gt, ctx.masks, ctx.names)
    out["edges_est"] = D.edge_stats(z_est, ctx.v["rgb"], valid)
    out["edges_gt"] = D.edge_stats(np.where(np.isfinite(gt["z_mm"]), gt["z_mm"], np.nan), ctx.v["rgb"], valid)
    out["edges_est_10mm"] = D.edge_stats(z_est, ctx.v["rgb"], valid, step_min_m=0.01)
    near = ndimage.binary_dilation(ctx.regions["table"] | ctx.regions["plate"] | ctx.regions["food"], iterations=3)
    out["dropout_share_in_scene"] = float(((real_units == 0) & near).sum() / max(near.sum(), 1))
    out["n_px"] = {k: int(R[k].sum()) for k in ("food", "plate", "table", "edge_food")}
    return out, err


def run_view(root, meal, dist, reg, out_dir: Path, refine_pose: bool = True) -> dict:
    pose_f = out_dir / "pose" / f"{meal['meal']}_{dist}.json"
    pose_f.parent.mkdir(parents=True, exist_ok=True)
    ctx0 = ViewContext(root, meal, dist, reg)
    if pose_f.exists():
        pose = json.loads(pose_f.read_text())
    else:
        pose = refine(ctx0) if refine_pose else {"p": [float(x) for x in ctx0.p_sil], "p_sil": [float(x) for x in ctx0.p_sil], "info": {"refined": False}}
        pose_f.write_text(json.dumps(pose, indent=1))
    ctx = ViewContext(root, meal, dist, reg, pose).render()
    res = {"meal": meal["meal"], "group": meal["group"], "dist": dist, "pose": pose, "px_mm_at_table": ctx.px_mm, "labels_source": ctx.v["labels_source"], "names": ctx.names}
    s = D.S_QUANT[dist]
    gray = ctx.v["gray"]
    if gray is not None:
        sel = ctx.v["depth"] > 0
        s = float(np.median(ctx.v["depth"][sel] / np.maximum(gray[sel], 1)))               # this view's png -> units scale
    res["real"], err = analyse(ctx, ctx.v["depth"], s)
    (out_dir / "maps").mkdir(exist_ok=True)
    np.savez_compressed(out_dir / "maps" / f"{meal['meal']}_{dist}.npz", err=np.nan_to_num(err, nan=-999).astype(np.float16), src=ctx.gt["src"].astype(np.uint8),
                        regions=sum(((ctx.regions[k]).astype(np.uint8) << i) for i, k in enumerate(("food", "plate", "table", "edge_food"))).astype(np.uint8))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", nargs="*", default=None)
    ap.add_argument("--no-refine", action="store_true")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
    for mid, d in views[a.shard::a.nshards]:
        f = a.out / f"{mid}_{d}.json"
        rf = a.reg / f"{mid}_{d}.json"
        if f.exists() or not rf.exists():
            continue
        reg = json.loads(rf.read_text())
        if "error" in reg:
            continue
        t0 = time.time()
        try:
            r = run_view(a.root, meals[mid], d, reg, a.out, refine_pose=not a.no_refine)
        except Exception as e:                                                             # noqa: BLE001
            r = {"meal": mid, "dist": d, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        r["seconds"] = round(time.time() - t0, 1)
        f.write_text(json.dumps(r, indent=1))
        print(mid, d, r.get("error") or {"b": r["real"]["affine"]["b_units_per_mm"], "fit_rms_mm": r["real"]["affine"]["fit_rms_mm"], "table_mad": r["real"]["regions"]["table"].get("mad_sigma")}, r["seconds"], flush=True)


if __name__ == "__main__":
    main()
