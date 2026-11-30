"""Dish study driver: run_meal on synth plated scenes with GT instance masks + the GT plate/bowl mask (seg_ids 254) and oracle names, one JSON per (arm, scene).

    python -m eval.dish_study SCENE_DIR [...] --out ROOT --arms default,subtract,gtdish,informed [--code-tag TAG]

Arms (all: merge=none so items == GT instances, poses=arkit, volume=auto, no nutrition, everything else the shipped defaults):
  default   stock run_meal (dish_surface=flat, revolution bowl model, band fit for plates)
  subtract  dish_subtract=True: foodscan.dish_subtract.fit_dish (SAM plate/bowl points -> full dish model -> curved floor)
  gtdish    oracle: GT dish top envelope (ICP-registered to the fused cloud) as the curved floor        [ceiling; analysis only]
  informed  subtract + dish_hint = {"kind", "diameter_m"} simulated from GT (what a user would say: plate vs bowl, rim diameter)
  surface   diagnostic: stock dish_surface with dish_surface="surface" (curved floor for plates too), to separate model from floor use
  dump      development only: writes scans/<scene>/dish_cache.npz (fused cloud, labels, SAM-dish points, plane, GT dish points registered to the cloud) and uses subtract
Every arm records the dish error of whatever dish model it used against the GT envelope (support error under the food, by radius), the dish type, food cover,
and per item volume / support. Scoring: eval.dish_study_report.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

ARMS = ("default", "subtract", "gtdish", "informed", "dump", "surface")


def setup(sd: Path, cl: Path) -> None:
    """Scan copy with masks = GT food instances + 253 clutter / 254 container (seg_ids), resized to the 960x720 mask size."""
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/seg_ids").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())


def support_f(sup):
    """f(uv) -> height (m) of a container.Support at plan coordinates (0 outside the grid)."""
    def f(uv):
        ij = np.floor((np.asarray(uv) - sup.origin_uv) / sup.cell).astype(int)
        out = np.zeros(len(ij))
        ok = (ij[:, 0] >= 0) & (ij[:, 0] < sup.grid.shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < sup.grid.shape[1])
        g = sup.grid[ij[ok, 0], ij[ok, 1]]
        out[ok] = np.where(np.isnan(g), 0.0, g)
        return out
    return f


class Ctx:
    sd: Path
    gt = None          # (support f, centre uv, R_in_est) cached per scene
    rec: dict | None = None


def gt_dish(sd: Path, pts, plane):
    """(f, info): GT envelope in the pipeline frame, plus the dish centre (uv) and the GT container block."""
    from eval.sam3d_synth_prep import gt_support, reg_icp
    z = np.load(sd / "gt/points.npz")
    g = z["xyz"].astype(float)
    reg = reg_icp(pts[plane.height(pts) > 0.002][::3], g[::3])
    sup = gt_support(sd, plane, reg)
    c = (g[z["label"] == 254] - reg[1]) @ reg[0]
    uvc = plane.project_2d(c)
    top = c[plane.height(c) > plane.height(c).max() - 0.004]            # rim ring -> centre
    centre = plane.project_2d(top).mean(0)
    return support_f(sup), {"centre_uv": centre.tolist(), "rim_h_mm": 1e3 * float(plane.height(c).max()), "dish_r_mm": 1e3 * float(np.percentile(np.linalg.norm(uvc - centre, axis=1), 99))}


def dish_error(f, pts, labels, plane, ctx: Ctx) -> dict:
    """Support error of the model f under the food footprint against the GT envelope: mm, signed (est - gt), overall and by radius from the GT dish centre."""
    if "gt" not in ctx.__dict__ or ctx.__dict__["gt"] is None:
        ctx.gt = gt_dish(ctx.sd, pts, plane)
    gf, gi = ctx.gt
    food = (labels > 0) & (labels < 252)
    uv = plane.project_2d(pts[food])
    e = 1e3 * (f(uv) - gf(uv))
    r = np.linalg.norm(uv - np.array(gi["centre_uv"]), axis=1) / (1e-3 * gi["dish_r_mm"])
    out = {"n": int(food.sum()), "med_mm": float(np.median(e)), "mean_mm": float(e.mean()), "mae_mm": float(np.abs(e).mean()), "p90abs_mm": float(np.percentile(np.abs(e), 90)),
           "gt_med_mm": float(np.median(1e3 * gf(uv))), "est_med_mm": float(np.median(1e3 * f(uv))),
           "gt_rim_mm": gi["rim_h_mm"], "gt_r_mm": gi["dish_r_mm"]}
    for lo, hi in ((0, 0.4), (0.4, 0.7), (0.7, 1.5)):
        m = (r >= lo) & (r < hi)
        out[f"mae_r{lo}-{hi}"] = float(np.abs(e[m]).mean()) if m.sum() >= 20 else None
        out[f"n_r{lo}-{hi}"] = int(m.sum())
    return out


def run_arm(sd: Path, cl: Path, arm: str) -> dict:
    import foodscan.dish_subtract as DS
    import foodscan.dish_surface as DSU
    from foodscan.run_meal import run
    ctx = Ctx()
    ctx.sd, ctx.gt, ctx.rec = sd, None, {}
    gtj = json.loads((sd / "gt.json").read_text())
    kw: dict = {}
    orig_surface, orig_fit = DSU.dish_surface, DS.fit_dish

    def wrap(fn):
        def w(pts, labels, plane, *a, **k):
            if arm == "dump":
                from eval.sam3d_synth_prep import reg_icp
                z = np.load(sd / "gt/points.npz")
                g = z["xyz"].astype(float)
                reg = reg_icp(pts[plane.height(pts) > 0.002][::3], g[::3])
                np.savez_compressed(cl / "dish_cache.npz", pts=pts.astype(np.float32), labels=labels, dish_pts=np.asarray(k.get("dish_pts", np.zeros((0, 3)))).astype(np.float32),
                                    n=plane.normal, d=plane.d, gt_container=((g[z["label"] == 254] - reg[1]) @ reg[0]).astype(np.float32))
                raise RuntimeError("dump done")                                   # development dump only: no result needed
            f, info = fn(pts, labels, plane, *a, **k)
            ctx.rec["dish_info"] = {k_: v for k_, v in info.items() if k_ != "f"}
            if f is not None:
                try:
                    ctx.rec["dish_err"] = dish_error(f, pts, labels, plane, ctx)
                except Exception as e:                                                       # noqa: BLE001
                    ctx.rec["dish_err_error"] = repr(e)
            return f, info
        return w

    DSU.dish_surface, DS.fit_dish = wrap(orig_surface), wrap(orig_fit)
    try:
        if arm in ("subtract", "informed", "dump"):
            kw["dish_subtract"] = True
        if arm == "surface":                       # diagnostic: stock dish model, but used as the curved floor also for plates
            kw["dish_surface"] = "surface"
        if arm == "informed":
            c = gtj["container"]
            kw["dish_hint"] = {"kind": c["kind"], "diameter_m": 2 * float(c["R"])}
        if arm == "gtdish":
            def oracle(pts, labels, plane):
                f, gi = gt_dish(sd, pts, plane)
                ctx.gt = (f, gi)
                ctx.rec["dish_err"] = dish_error(f, pts, labels, plane, ctx)
                return f, {"status": "ok", "curved": True, "model": "gt-envelope"}
            kw["dish_fn"] = oracle
        t = time.time()
        r = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", volume="auto", merge="none", **kw)
    finally:
        DSU.dish_surface, DS.fit_dish = orig_surface, orig_fit
    sup = r.get("support") or {}
    items = [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_envelope_ml", "n_points", "kind", "height_mm", "footprint_cm2", "support_local")} for it in r.get("items", [])]
    gt_items = [{k: it.get(k) for k in ("id", "name", "source", "volume_ml", "volume_envelope_ml", "mass_g", "stack")} for it in gtj["items"]]
    c = gtj["container"]
    return {"scene": sd.name, "arm": arm, "seconds": round(time.time() - t, 1), "items": items, "dropped": r.get("dropped_items"), "gt_items": gt_items,
            "container": {k: c.get(k) for k in ("kind", "R", "H", "floor", "q", "well_r", "wall", "square", "capacity_ml")},
            "dish_surface": sup.get("dish_surface"), "views": sup.get("views"), **ctx.rec}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default=",".join(ARMS))
    a = ap.parse_args(argv)
    for sd in a.scenes:
        cl = a.out / "scans" / sd.name
        setup(sd, cl)
        for arm in a.arms.split(","):
            f = a.out / arm / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = run_arm(sd, cl, arm)
            except Exception as e:                                                           # noqa: BLE001
                res = {"scene": sd.name, "arm": arm, "error": repr(e), "tb": traceback.format_exc()[-1200:]}
            f.write_text(json.dumps(res, default=float))
            print(sd.name, arm, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s", flush=True)
        shutil.rmtree(cl / "masks" / "raw", ignore_errors=True)


if __name__ == "__main__":
    main()
