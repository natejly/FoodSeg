"""SAM 3D on plated dev scenes, stage 1 (CPU): run_meal B (ladder baseline, GT or SAM masks) + SAM 3D input views per kept item.

    python -m eval.sam3d_plated_prep --list dev.txt --out ROOT --masks gt|sam [--dump DUMP_ROOT] [--shard T --nshards N] [--nviews 3] [--limit N]

Writes ROOT/<masks>/s0/<set>/<scene>.json (= eval.plated_ladder_run result of rung B + per-item `support_local` + plane) and .lift.npz (xyz, lift_label),
ROOT/<masks>/views/<set>_<scene>__i<id>__f<frame>.npz (eval/sam3d_real/build_views.py input of SAM 3D, key by item id; neighbours may touch).
Pre-registration: results/sam3d_plated/PREREG.md.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def run_scene(sd: Path, sset: str, masks: str, dump: Path | None, root: Path, nviews: int) -> dict:
    from eval.plated_ladder_run import SEG_KW, setup
    from foodscan.run_meal import run
    from synth_learn.rm_match import match_scene
    cl = root / "work" / masks / f"{sset}_{sd.name}"
    setup(sd, cl, set())
    t = time.time()
    if masks == "sam":
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        r = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", segment=True, sam_replay=dump / sset / f"{sd.name}.npz",
                **{"volume": "auto", **SEG_KW})
    else:
        r = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", merge="none", volume="auto")
    sup = r.get("support") or {}
    res = {"scene": sd.name, "set": sset, "rung": "B", "masks": masks, "seconds": round(time.time() - t, 1),
           "items": [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_envelope_ml", "n_points", "kind", "height_mm", "footprint_cm2", "label_margin", "support_local")}
                     for it in r.get("items", [])],
           "dropped_items": r.get("dropped_items"),
           "support": {k: sup.get(k) for k in ("carve", "dish_surface", "views", "partition", "merge")} | {"refine": (sup.get("pose_correct") or {}).get("refine")}}
    lp = cl / "lift.npz"
    res["gt_match"] = match_scene(res, lp, sd, identity=masks == "gt") if lp.exists() else None
    out = root / masks / "s0" / sset
    out.mkdir(parents=True, exist_ok=True)
    if lp.exists():
        z = np.load(lp)
        np.savez_compressed(out / f"{sd.name}.lift.npz", lift_label=z["lift_label"], xyz=z["xyz"])
    # SAM 3D views per kept item (build_views reads <scan>/masks/*.png and result json + lift.npz)
    vroot = root / masks / "views"
    vroot.mkdir(parents=True, exist_ok=True)
    if lp.exists() and res["items"]:
        if masks == "sam":
            (cl / "masks").rename(cl / "masks_gt")
            (cl / "masks_sam").rename(cl / "masks")
        tmp = root / "work" / masks / f"views_{sset}_{sd.name}"
        shutil.rmtree(tmp, ignore_errors=True)
        rj = cl / "result_for_views.json"
        rj.write_text(json.dumps({"items": [{"id": i["id"], "name": i["name"]} for i in res["items"]]}))
        sys.path.insert(0, str(HERE / "sam3d_real"))
        import build_views
        old = sys.argv
        sys.argv = ["build_views", str(cl), str(rj), str(tmp), "--n", str(nviews), "--elev", "15", "85", "--min-area", "2500", "--nbr-px", "1000000000", "--key-by-id"]
        try:
            build_views.main()
        finally:
            sys.argv = old
        for p in tmp.glob("*.npz"):
            shutil.move(str(p), vroot / p.name)
        res["views"] = {k: [x["idx"] for x in v] for k, v in json.loads((tmp / "picks.json").read_text()).items()}
        shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--masks", default="gt", choices=["gt", "sam"])
    ap.add_argument("--dump", type=Path)
    ap.add_argument("--nviews", type=int, default=3)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        f = a.out / a.masks / "s0" / sset / f"{sd.name}.json"
        if f.exists() and "error" not in json.loads(f.read_text()):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        try:
            res = run_scene(sd, sset, a.masks, a.dump, a.out, a.nviews)
        except Exception as e:                                                         # noqa: BLE001
            res = {"scene": sd.name, "set": sset, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
        f.write_text(json.dumps(res, default=float))
        print(sset, sd.name, a.masks, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)


if __name__ == "__main__":
    main()
