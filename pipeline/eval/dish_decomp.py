"""Per-item decomposition of the support-surface (dish) error in the real run_meal on synth plated scenes (analysis only; GT dish is used ONLY as an oracle).

    python -m eval.dish_decomp SCENE_DIR [...] --out ROOT [--variants R2,GTSURF,GTFLAT,TABLE,RING]

Runs foodscan.run_meal.run (GT masks, poses=arkit, volume=auto, like eval.final_synth_run rung R2) once per (scene, variant) and hooks it by wrapping module
attributes only (no edit of foodscan/): works with any code copy whose run_meal keeps the names fit_support_plane_info, label_mesh_vertices, item_volume_result
and the lazily imported foodscan.dish_surface.dish_surface.
Variants (run kwargs / oracle):
  R2      shipped default (no flags)
  GTSURF  oracle: dish_surface = GT dish top envelope as a curved surface (prism, footprint, carve floor)          [analysis only]
  GTFLAT  oracle: same GT envelope, but its median under each item as a flat plane (the 'flat' path of run_meal)     [analysis only]
  TABLE   dish_surface off + support_local off: the table plane is the support
  RING    dish_surface off (per-item ring support, mask_evidence.item_support, everywhere)
Output ROOT/<variant>/<scene>.json = {scene, variant, seconds, dish, plane, dish_surface, items: [...], dropped, merge, lift_counts}; see results/error_budget/DISH_SUPPORT.md
(section A) for the fields. Per item: id/gt_id (= GT instance id with GT masks), volume_ml, footprint_cm2, path (revolution|band|ring|table|oracle_surf|oracle_flat|...),
est_sup_mm {med,mean,p10,p90} support height under the item's footprint points (above the FITTED table plane), gt_sup_mm same for the GT dish (ICP-registered top
envelope, as eval.sam3d_synth_prep.gt_support, above the fitted plane), gt_true_mm GT dish above the TRUE table plane, an_true_mm analytic z_in(r) of the procedural dish
(null for scanned dishes), r_mm {med,p95} plan radius from the dish axis, gt_volume_ml.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval.errbudget_synth_runmeal import setup

KW = {"R2": {}, "GTSURF": {}, "GTFLAT": {}, "TABLE": {"dish_surface": "off", "support_local": False}, "RING": {"dish_surface": "off"}}
ORACLE = {"GTSURF": "surf", "GTFLAT": "flat"}


class Ctx:                                    # per-run state shared with the wrappers
    sd: Path | None = None
    variant = "R2"
    plane = pts = None
    gt: dict | None = None
    calls: list = []
    ds_info: dict | None = None


def _q(a, ps=(10, 50, 90)):
    a = np.asarray(a, float)
    return {"med": float(np.median(a)), "mean": float(a.mean()), "p10": float(np.percentile(a, 10)), "p90": float(np.percentile(a, 90))} if len(a) else None


def gt_context():
    """Lazily: ICP registration pipeline cloud -> GT, GT dish envelope Support in the pipeline frame (above the fitted plane) and in the GT frame (above the true table)."""
    C = Ctx
    if C.gt is not None:
        return C.gt
    from eval.sam3d_synth_prep import gt_support, reg_icp
    from foodscan.container import Support
    from foodscan.volume import Plane
    z = np.load(C.sd / "gt/points.npz")
    g = z["xyz"].astype(float)
    reg = reg_icp(C.pts[C.plane.height(C.pts) > 0.002][::3], g[::3])
    gsup = gt_support(C.sd, C.plane, reg)
    gj = json.loads((C.sd / "gt.json").read_text())
    tp = gj["table_plane_arkit"]
    n = np.array(tp["normal"], float)
    n /= np.linalg.norm(n)
    P = np.array(tp["point"], float)
    pl_gt = Plane(n, -float(n @ P))
    c = g[z["label"] == 254]
    uv, h = pl_gt.project_2d(c), pl_gt.height(c)
    ij = np.floor((uv - uv.min(0)) / 0.002).astype(np.int64)
    _, inv = np.unique(ij, axis=0, return_inverse=True)
    inv = inv.ravel()
    hm = np.full(inv.max() + 1, -np.inf)
    np.maximum.at(hm, inv, h)
    gsup_true = Support.from_points(c[h >= hm[inv] - 0.0015], pl_gt)
    # fitted plane vs true table over the dish area (pipeline frame): mean height of the true table above the fitted plane, tilt between the normals
    ang = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    u, v = pl_gt.basis()
    tab = np.concatenate([P + r * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v) for r in (0.0, 0.05, 0.1)])
    tab_pipe = (tab - reg[1]) @ reg[0]
    n_pipe = n @ reg[0]
    tilt = float(np.degrees(np.arccos(np.clip(abs(n_pipe @ C.plane.normal), -1, 1))))
    from synth.geometry import container_from_json
    cj = gj["container"]
    cont = None if cj.get("asset") else container_from_json(cj)
    W = np.array(gj["world_to_arkit"], float)
    C.gt = dict(reg=reg, gsup=gsup, gsup_true=gsup_true, plane_off_mm=float(1e3 * C.plane.height(tab_pipe).mean()), tilt_deg=tilt, cont=cont, cj=cj,
                Winv=np.linalg.inv(W), gj=gj)
    return C.gt


def _gt_f(sup):
    def f(uv):
        ij = np.floor((uv - sup.origin_uv) / sup.cell).astype(int)
        out = np.zeros(len(uv))
        ok = (ij[:, 0] >= 0) & (ij[:, 0] < sup.grid.shape[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < sup.grid.shape[1])
        g = sup.grid[ij[ok, 0], ij[ok, 1]]
        out[ok] = np.where(np.isnan(g), 0.0, g)
        return out
    return f


def install(RM):
    import foodscan.dish_surface as DS
    o_fsp, o_lmv, o_ivr, o_ds = RM.fit_support_plane_info, RM.label_mesh_vertices, RM.item_volume_result, DS.dish_surface

    def fsp(pts, *a, **k):
        out = o_fsp(pts, *a, **k)
        Ctx.plane, Ctx.pts = out[0], pts
        return out

    def lmv(mesh, pts, labels, *a, **k):
        Ctx.pts = pts
        return o_lmv(mesh, pts, labels, *a, **k)

    def ds(pts, labels, plane, *a, **k):
        orc = ORACLE.get(Ctx.variant)
        if orc:
            gt = gt_context()
            Ctx.ds_info = {"status": "ok", "oracle": orc}
            return _gt_f(gt["gsup"]), {**Ctx.ds_info, "curved": orc == "surf"}
        return o_ds(pts, labels, plane, *a, **k)

    def ivr(vol, ipts, ref, *a, **k):
        gt = gt_context()
        plane = Ctx.plane
        if hasattr(ref, "relative_height"):                      # container.Support = curved support (bowl revolution / oracle surface)
            est = ref.height_at(ipts)
            refk = "support"
        else:                                                      # flat Plane: constant raise over the table plane
            est = plane.height(ipts) - ref.height(ipts)
            refk = "plane"
        gs = gt["gsup"].height_at(ipts)
        q = ipts @ gt["reg"][0].T + gt["reg"][1]
        gtrue = gt["gsup_true"].height_at(q)
        w = (gt["Winv"] @ np.c_[q, np.ones(len(q))].T).T[:, :3]
        r = np.hypot(w[:, 0], w[:, 1])
        an = None
        if gt["cont"] is not None:
            an = gt["cont"].z_in(r)
        Ctx.calls.append(dict(ref=refk, est_sup_mm=_q(1e3 * est), gt_sup_mm=_q(1e3 * gs), gt_true_mm=_q(1e3 * gtrue), an_true_mm=_q(1e3 * an) if an is not None else None,
                              r_mm={"med": float(1e3 * np.median(r)), "p95": float(1e3 * np.percentile(r, 95))}))
        return o_ivr(vol, ipts, ref, *a, **k)

    RM.fit_support_plane_info, RM.label_mesh_vertices, RM.item_volume_result, DS.dish_surface = fsp, lmv, ivr, ds


def path_of(call, it, dsi, variant):
    if variant in ORACLE:
        return "oracle_surf" if call["ref"] == "support" else ("oracle_flat" if call["est_sup_mm"]["med"] > 1.0 else "table")
    if call["ref"] == "support":
        return "revolution"
    dz = call["est_sup_mm"]["med"]
    if dsi and dsi.get("status") == "ok":
        return "band" if dz > 1.0 else "table_dish<1mm"
    sl = it.get("support_local")
    if sl is None:
        return "table"                                           # ring not computed (variant TABLE) or too few points
    if dz > 0:
        return "ring"
    st = str(sl.get("status", ""))
    return "ring_fallback_table" if st.startswith("fallback") else "ring_zero_table"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variants", default="R2,GTSURF,GTFLAT,TABLE,RING")
    a = ap.parse_args(argv)
    import foodscan.run_meal as RM
    install(RM)
    for sd in a.scenes:
        cl = a.out / "scans" / sd.name
        setup(sd, cl)
        gj = json.loads((sd / "gt.json").read_text())
        gvol = {int(i["id"]): float(i["volume_ml"]) for i in gj["items"]}
        for v in a.variants.split(","):
            f = a.out / v / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            Ctx.sd, Ctx.variant, Ctx.plane, Ctx.pts, Ctx.gt, Ctx.calls, Ctx.ds_info = sd, v, None, None, None, [], None
            t = time.time()
            try:
                r = RM.run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", volume="auto", **KW[v])
                sup = r.get("support") or {}
                dsi = sup.get("dish_surface")
                its = r.get("items", [])
                assert len(its) == len(Ctx.calls), (len(its), len(Ctx.calls))
                gt = gt_context()
                items = []
                for it, c in zip(its, Ctx.calls):
                    items.append({"id": it["id"], "gt_id": it["id"], "name": it["name"], "volume_ml": it.get("volume_ml"), "volume_envelope_ml": it.get("volume_envelope_ml"),
                                  "gt_volume_ml": gvol.get(int(it["id"])), "n_points": it.get("n_points"), "kind": it.get("kind"), "height_mm": it.get("height_mm"),
                                  "footprint_cm2": it.get("footprint_cm2"), "support_local": it.get("support_local"), "path": path_of(c, it, dsi, v), **c})
                cj = gt["cj"]
                dish = {"kind": cj["kind"], "asset": (cj.get("asset") or {}).get("name"), "square": cj.get("square", 0.0), **{k: cj.get(k) for k in ("R", "H", "floor", "q", "well_r", "rim_w", "wall")},
                        "plane_off_mm": gt["plane_off_mm"], "tilt_deg": gt["tilt_deg"], "n_gt_items": len(gvol)}
                res = {"scene": sd.name, "variant": v, "seconds": round(time.time() - t, 1), "dish": dish, "plane": sup.get("plane"), "dish_surface": dsi, "items": items,
                       "dropped": r.get("dropped_items"), "merge": sup.get("merge") or {}}
            except Exception as e:                                                         # noqa: BLE001
                res = {"scene": sd.name, "variant": v, "error": repr(e), "tb": traceback.format_exc()[-1200:]}
            f.write_text(json.dumps(res, default=float))
            print(sd.name, v, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s", flush=True)


if __name__ == "__main__":
    main()
