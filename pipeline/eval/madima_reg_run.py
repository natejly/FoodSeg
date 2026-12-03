"""madima track: batch silhouette registration of the GT meshes to every LiDAR view (see eval.madima_register).

    python -I -m eval.madima_reg_run --root DATA_ROOT --out OUT_DIR [--views Meal00:40 Meal10:60 ...] [--shard i --nshards n] [--fit-f 1]

One JSON per view (OUT_DIR/<Meal>_<dist>.json, existing files are skipped): fitted pose (mesh frame, cm; f in units of the image width), item / plate IoU, the label -> mesh assignment
that was used.  If the mean item IoU of the details.txt assignment is < 0.8 every permutation of the mesh groups over the labels is tried and the best one is kept (the label order of
details.txt is wrong for some views: inventory); the assignment actually used is recorded.
"""
from __future__ import annotations

import argparse
import itertools
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import madima_io as IO
from eval import madima_register as RG

H, W = 256, 192


def prepare(meal: dict, dist: str):
    v = IO.load_lidar(meal["dir"], dist)
    mm = IO.meal_meshes(meal["dir"])
    masks_full = IO.item_masks(v)
    groups, masks, ok = {}, {}, True
    for name, mk in masks_full.items():
        folders = RG.match_label_to_folders(name, list(mm["items"]))
        if not folders:
            ok = False
        groups[name] = folders
        masks[name] = RG.downscale_mask(mk, (H, W))
    return v, mm, masks_full, groups, masks, ok


def mesh_of(mm, folders):
    vs, fs, off = [], [], 0
    for fo in folders:
        o = IO.parse_obj(mm["items"][fo])
        vs.append(o["v"])
        fs.append(o["f"] + off)
        off += len(o["v"])
    return np.concatenate(vs), np.concatenate(fs)


def register_view(meal: dict, dist: str, fit_f: bool = True, f0_rel: float = 533 / 576, plate_weight: float = 1.0) -> dict:
    v, mm, masks_full, groups, masks, ok = prepare(meal, dist)
    if not ok:
        return {"error": f"unmatched labels {groups}"}
    names = list(masks)
    group_list = [groups[n] for n in names]
    psc = pm = None
    if mm["scaled"]:
        o = IO.parse_obj(mm["scaled"])
        vv, ff = RG.filter_scaled_mesh(o["v"], o["f"])
        psc = RG.Scene({"scaled": (vv, ff)})
        pm = RG.downscale_mask(RG.plate_silhouette(v["rgb"], np.any(list(masks_full.values()), 0)), (H, W))
    h0 = float(dist)
    best = None
    perms = [tuple(range(len(names)))]
    tried = []
    for attempt in range(2):
        for perm in perms:
            meshes = {n: mesh_of(mm, group_list[perm[i]]) for i, n in enumerate(names)}
            ctr = np.concatenate([x[0] for x in meshes.values()]).mean(0)
            reg = RG.Registration(masks, RG.Scene(meshes), pm, psc, W=W, H=H, plate_weight=plate_weight)
            outs = reg.fit(ctr, h0, f0_rel, fit_f=fit_f, yaw_step=30, n_start=2)
            s, p = outs[0]
            sc, ious, pl = reg.score(p, ctr, detail=True)
            tried.append({"perm": list(perm), "score": s, "mean_item_iou": float(np.mean(list(ious.values())))})
            if best is None or s > best["score"]:
                best = {"score": s, "perm": perm, "p": p, "ctr": ctr, "ious": ious, "plate_iou": pl, "second": outs[1][0] if len(outs) > 1 else None}
        if best["score"] >= 0.8 or attempt == 1 or len(names) < 2 or len(names) > 3:
            break
        perms = [q for q in itertools.permutations(range(len(names))) if q != tuple(range(len(names)))]
    p = best["p"]
    return {"meal": meal["meal"], "dist": dist, "names": names, "mesh_folders": {n: group_list[best["perm"][i]] for i, n in enumerate(names)},
            "label_assignment_changed": best["perm"] != tuple(range(len(names))), "tried": tried,
            "params": dict(zip(RG.PARAM_NAMES, [float(x) for x in p])), "ctr": [float(x) for x in best["ctr"]], "f_px_576": float(p[6] * 576), "h_cm": float(p[2]),
            "score": float(best["score"]), "item_iou": {k: float(x) for k, x in best["ious"].items()}, "plate_iou": None if best["plate_iou"] is None else float(best["plate_iou"]),
            "score_second_start": None if best["second"] is None else float(best["second"]), "has_scaled_mesh": bool(mm["scaled"]), "fit_f": fit_f, "search_hw": [H, W]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", nargs="*", default=None, help="Meal10:40 ...; default all 40")
    ap.add_argument("--fit-f", type=int, default=1)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
    for mid, d in views[a.shard::a.nshards]:
        f = a.out / f"{mid}_{d}.json"
        if f.exists():
            continue
        t0 = time.time()
        try:
            r = register_view(meals[mid], d, fit_f=bool(a.fit_f))
        except Exception as e:                                                             # noqa: BLE001
            r = {"meal": mid, "dist": d, "error": repr(e), "trace": traceback.format_exc()[-1500:]}
        r["seconds"] = round(time.time() - t0, 1)
        f.write_text(json.dumps(r, indent=1))
        print(mid, d, r.get("score"), r.get("f_px_576"), r.get("h_cm"), r.get("item_iou"), r.get("plate_iou"), r.get("label_assignment_changed"), r.get("error"), flush=True)


if __name__ == "__main__":
    main()
