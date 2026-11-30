"""The REAL foodscan.run_meal (current defaults, no flags) on synthetic plated scenes, one full result JSON per (condition, set, scene), with the GT match for
training targets / evaluation.  Used for the training pool, v4 test / novel, and the fresh held-out set.

    python -m eval.runmeal_learned_run --cond gt|sam --out ROOT --list LISTFILE [--limit N] [--deadline-min M]

LISTFILE lines: `<set>\t<scene dir>` (scene dir holds gt.json, rgb/, depth/ ... as written by synth.batch).  Output ROOT/<cond>/<set>/<scene>.json:
the run_meal result dict (items with every field, support block) plus
  pipeline_version   sha256 of the foodscan sources in use (synth_learn.rm_features.pipeline_fingerprint)
  cond, set, scene_dir, seconds
  extras             synth_learn.rm_features.contact_extras (neighbour contact / view coverage from lift.npz)
  gt_match           synth_learn.rm_match.match_scene (GT items, owner of every item, target volume, unmatched GT items)   [evaluation / targets only]
cond gt : masks = the GT instance masks (as the earlier plated evaluations), names = masks/instances.json.
cond sam: SAM 3 (GPU) segments the scan (run_meal segment=True, image mode, co-vote linker) with the scene's ORACLE item names as prompts (as eval.synthstack_sam);
          names of the items are those prompts.  Everything else identical.
Work stealing: a task claims a scene with mkdir ROOT/.claim/<cond>/<set>_<scene>; claims older than 45 min without a result are stolen.  Scenes with a result are skipped.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

from eval.errbudget_synth_runmeal import setup


def claim(root: Path, cond: str, key: str, stale_s: float = 2700) -> bool:
    d = root / ".claim" / cond / key
    d.parent.mkdir(parents=True, exist_ok=True)
    try:
        d.mkdir()
        return True
    except FileExistsError:
        try:
            if time.time() - d.stat().st_mtime > stale_s:
                d.touch()
                return True
        except OSError:
            pass
        return False


def run_one(sd: Path, root: Path, cond: str, sset: str, pose_refine_kw: dict | None = None, kw: dict | None = None) -> dict:
    from foodscan.run_meal import run
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl = root / "work" / cond / f"{sset}_{sd.name}"
    shutil.rmtree(cl, ignore_errors=True)
    setup(sd, cl)
    t = time.time()
    xkw = {**({"pose_refine_kw": pose_refine_kw} if pose_refine_kw else {}), **(kw or {})}      # kw: --kw JSON (e.g. {"merge": "none"}); pose_refine_kw: e.g. {"noise_adapt": true}; default = run_meal's built-in (None)
    try:
        if cond == "sam":
            inst = json.loads((sd / "gt/masks/instances.json").read_text())
            names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
            res = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", volume="auto", segment=True, **xkw)
        else:
            res = run(cl, masks_dir=cl / "masks", nutrition=False, poses="arkit", volume="auto", **xkw)
        res["pipeline_version"] = pipeline_fingerprint()
        res.update(cond=cond, set=sset, scene_dir=str(sd), seconds=round(time.time() - t, 1), scene=sd.name)
        lp = cl / "lift.npz"
        if lp.exists():
            res["extras"] = {str(k): v for k, v in contact_extras(res, lp).items()}
            res["gt_match"] = match_scene(res, lp, sd, identity=(cond == "gt"))
            res["gt_match"]["items"] = {str(k): v for k, v in res["gt_match"]["items"].items()}
        else:
            res["extras"], res["gt_match"] = {}, None
    except Exception as e:                                                                       # noqa: BLE001
        res = {"scene": sd.name, "set": sset, "cond": cond, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        try:
            (cl / sub).unlink()
        except OSError:
            pass
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cond", required=True, choices=["gt", "sam"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None, help="stop claiming new scenes after this many minutes")
    ap.add_argument("--seed", type=int, default=None, help="shuffle the scene order (work stealing across tasks)")
    ap.add_argument("--pose-refine-kw", default=None, help='JSON dict replacing run_meal\'s built-in pose-refine kwargs, e.g. \'{"noise_adapt": true}\'; MERGED over run_meal\'s built-in kwargs (default: none = built-in)')
    ap.add_argument("--kw", default="{}", help='JSON of extra run_meal.run kwargs, e.g. \'{"merge": "none"}\' (GT-mask arm of the plated ladder / stack); default {}')
    a = ap.parse_args(argv)
    prkw = None
    if a.pose_refine_kw:       # run_meal REPLACES its built-in kwargs by a given dict; merge instead so {"noise_adapt": true} means default + noise_adapt
        from foodscan.run_meal import POSE_REFINE_DEFAULT_KW
        prkw = {**POSE_REFINE_DEFAULT_KW, **json.loads(a.pose_refine_kw)}
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(lines)
    t0 = time.time()
    n = 0
    for sset, d in lines:
        sd = Path(d)
        f = a.out / a.cond / sset / f"{sd.name}.json"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if a.limit is not None and n >= a.limit:
            break
        if not claim(a.out, a.cond, f"{sset}_{sd.name}"):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        res = run_one(sd, a.out, a.cond, sset, prkw, json.loads(a.kw))
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        n += 1
        print(sset, sd.name, a.cond, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)
        shutil.rmtree(a.out / ".claim" / a.cond / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
