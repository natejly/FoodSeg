"""Error-attribution ladder on the REAL `foodscan.run_meal` for plated synth scenes: one oracle input swapped in per rung.

    python -m eval.plated_ladder_run --list dev.txt --out ROOT --rungs B,D,... [--masks gt|sam] [--dump DUMP_ROOT] [--shard T --nshards N]

--list lines `<set>\t<scene dir>` (results/sam3_lora/splits/dev.txt). Output ROOT/<masks>/<rung>/<set>/<scene>.json (items, dropped, support subset, gt_match).
Masks: gt = GT instance masks (merge none: item id = GT id, oracle names), sam = SAM 3 replay of DUMP_ROOT/<set>/<scene>.npz (eval.seg_upgrade.arms C1: "single food item"
stock masks, merge none, image mode, covote linker, oracle names). Everything else = shipped run_meal defaults, poses arkit, volume auto.

Oracle letters (rung name = letters, B = baseline, no oracle):
  D  GT dish top envelope (ICP-registered) as the curved floor (dish_fn, same as eval.dish_study arm gtdish)
  P  GT camera poses (eval.sam3d_synth_drift.gt_poses written to frames.jsonl), pose_refine off
  N  noise-free depth (gt/depth_clean, conf 2 where the clean render hits), carve FORCED (volume="carve"; the auto gate rejects sigma < 0.3 mm)
  S  carve shell 0: the derived hull-offset correction and the hidden-volume model off (carve_shell_model=False, carve_shell_mm=0): raw carved volume
Non-oracle opt-ins (on top of B): Mn partition=nearest; H0 no hidden-volume 'frac' model; E fuse+carve confidence >= 1; Bc B with carve forced (control for N).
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

ORACLE = {"D", "P", "N", "S"}
OTHER = {"Bc": {"volume": "carve"}, "Mn": {"partition": "nearest"}, "H0": {"carve_hidden_model": "none"}, "E": {"fuse_min_conf": 1}}
SEG_KW = {"seg_mode": "image", "linker": "covote", "merge": "none", "partition": "columns"}      # eval.seg_upgrade.arms C1


def rung_spec(name: str) -> tuple[set, dict]:
    if name in OTHER:
        return set(), dict(OTHER[name])
    if name == "B":
        return set(), {}
    assert set(name) <= ORACLE, name
    o = set(name)
    kw: dict = {}
    if "P" in o:
        kw["pose_refine"] = False
    if "N" in o:
        kw["volume"] = "carve"
    if "S" in o:
        kw.update(carve_shell_model=False, carve_shell_mm=0.0)
    return o, kw


def setup(sd: Path, cl: Path, o: set) -> None:
    from eval.sam3d_synth_drift import gt_poses, load_rows, write_frames
    shutil.rmtree(cl, ignore_errors=True)
    (cl / "masks").mkdir(parents=True)
    for sub in ("rgb", "gt") + (() if "N" in o else ("depth", "conf", "smooth_depth")):
        (cl / sub).symlink_to(sd / sub)
    if "N" in o:
        for sub in ("depth", "conf", "smooth_depth"):
            (cl / sub).mkdir()
        for p in sorted((sd / "gt/depth_clean").glob("*.f32")):
            for sub in ("depth", "smooth_depth"):
                (cl / sub / p.name).symlink_to(p)
            ((np.fromfile(p, dtype="<f4") > 0).astype(np.uint8) * 2).tofile(cl / "conf" / (p.stem + ".u8"))
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    if "P" in o:
        rows = load_rows(cl)
        write_frames(cl, rows, gt_poses(sd, rows))


def run_one(sd: Path, sset: str, rung: str, masks: str, dump: Path | None, root: Path) -> dict:
    from eval.dish_study import gt_dish
    from foodscan.run_meal import run
    from synth_learn.rm_match import match_scene
    o, kw = rung_spec(rung)
    cl = root / "work" / masks / rung / f"{sset}_{sd.name}"
    setup(sd, cl, o)
    t = time.time()
    if "D" in o:
        kw["dish_fn"] = lambda pts, labels, plane: (lambda f_gi: (f_gi[0], {"status": "ok", "curved": True, "model": "gt-envelope"}))(gt_dish(sd, pts, plane))
    if masks == "sam":
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        r = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", segment=True, sam_replay=dump / sset / f"{sd.name}.npz",
                **{"volume": "auto", **SEG_KW, **kw})
    else:
        r = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", merge="none", **{"volume": "auto", **kw})
    sup = r.get("support") or {}
    res = {"scene": sd.name, "set": sset, "rung": rung, "masks": masks, "seconds": round(time.time() - t, 1),
           "items": [{k: it.get(k) for k in ("id", "name", "volume_ml", "volume_envelope_ml", "n_points", "kind", "height_mm", "footprint_cm2", "label_margin")} for it in r.get("items", [])],
           "dropped_items": r.get("dropped_items"),
           "support": {k: sup.get(k) for k in ("carve", "dish_surface", "views", "partition", "merge")} | {"refine": (sup.get("pose_correct") or {}).get("refine")}}
    lp = cl / "lift.npz"
    res["gt_match"] = match_scene(res, lp, sd, identity=masks == "gt") if lp.exists() else None
    if masks == "sam" and lp.exists():
        z = np.load(lp)
        out = root / masks / rung / sset / f"{sd.name}.lift.npz"
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, lift_label=z["lift_label"], xyz=z["xyz"])
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", required=True)
    ap.add_argument("--masks", default="gt", choices=["gt", "sam"])
    ap.add_argument("--dump", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards][:a.limit]
    for sset, d in lines:
        sd = Path(d)
        for rung in a.rungs.split(","):
            f = a.out / a.masks / rung / sset / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res = run_one(sd, sset, rung, a.masks, a.dump, a.out)
            except Exception as e:                                                         # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "rung": rung, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
            f.write_text(json.dumps(res, default=float))
            print(sset, sd.name, a.masks, rung, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)


if __name__ == "__main__":
    main()
