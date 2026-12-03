"""End-to-end calorie baseline driver: runs the shipped main path (foodscan.main.run) on synthetic plated scans, in three arms, and writes samlift-layout run files.

    python -m eval.kcal_e2e_run --list LIST --out ROOT [--arms vlm,gtnames,gtmasks] [--limit N] [--seed S]

LIST lines `<set>\t<scan dir>`.  Per scene and arm, ROOT/runs/<arm>/<set>/<scene>.json  (+ .lift.npz  lift_label, xyz, instances)  holds the main result.json plus
`support`, `dropped_items`, `gt_match` (synth_learn.rm_match, evaluation only), `vlm_names`, `gate_would_be`; ROOT/main/<arm>/<scene>/ is main.run's own out dir (result.json, overlay.png, masks).

Arms (the adopted PLATED stack in all: SAM 3 "single food item", merge none, frozen stack_sam_v2.pkl, forced on with plated_stack=True; L1b matching, density table, kcal fallback):
  vlm      Qwen3-VL-8B names (vLLM, OPENAI_BASE_URL) + live SAM 3.  The headline.  The work dir holds NO ground truth (symlinks to rgb/depth/conf/smooth_depth + frames.jsonl + meta.json only).
  gtnames  as vlm but the VLM's answer is replaced by the scene's ground-truth item names (foodscan.naming.name_scan patched in this process; no foodscan file is edited).
           The names then act exactly like VLM names: SAM 3 prompts, density row, nutrition row.
  gtmasks  ground-truth instance masks (gt/masks, resized 960x720 as eval.errbudget_synth_runmeal.setup) + ground-truth names; main.run's own oracle path (no SAM 3, no VLM).
The SAM 3 model is built once per process and shared (a proxy whose shutdown is a no-op); same weights and numerics, only the per-scene reload is skipped.
Nothing here edits pipeline/foodscan (a sha256 fingerprint over it guards the frozen learned correction); the pipeline fingerprint is stored in every run.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

ARMS = ("vlm", "gtnames", "gtmasks")


def gt_names(sd: Path) -> list[str]:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    return sorted({v["name"] for k, v in inst.items() if int(k) < 252})


def blind_workdir(sd: Path, cl: Path) -> None:
    """Scan inputs only: no gt.json, no gt/, no masks."""
    cl.mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json"):
        (cl / f).write_bytes((sd / f).read_bytes())


from foodscan.segment import Sam3ImageBackend as _REAL_SAM   # captured before run_arm patches the module attribute


class _SharedSam:
    """Proxy over one Sam3ImageBackend reused for every scene of the process (shutdown is a no-op)."""
    _cache: dict = {}

    def __init__(self, min_thresh: float = 0.15, **kw):
        k = (round(float(min_thresh), 6), json.dumps(kw, sort_keys=True, default=str))
        if k not in self._cache:
            self._cache[k] = _REAL_SAM(min_thresh=min_thresh, **kw)
        self.inner = self._cache[k]

    def set_image(self, img):
        return self.inner.set_image(img)

    def detect(self, state, prompt):
        return self.inner.detect(state, prompt)

    def shutdown(self):
        pass


def run_arm(arm: str, sd: Path, root: Path, sset: str, ckpt_ok: bool = True) -> dict:
    from foodscan import main as M
    from foodscan import naming, run_meal, segment
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl = root / "work" / arm / sd.name
    out = root / "main" / arm / sd.name
    for d in (cl, out):
        shutil.rmtree(d, ignore_errors=True)
    t = time.time()
    cap: dict = {}
    orig_run, orig_ns, orig_sam = run_meal.run, naming.name_scan, segment.Sam3ImageBackend

    def spy(*a, **kw):
        r = orig_run(*a, **kw)
        cap["raw"] = r
        return r

    def ns(*a, **kw):
        if arm == "gtnames":
            return [{"name": n} for n in gt_names(sd)]
        r = orig_ns(*a, **kw)
        cap["vlm_names"] = [i["name"] for i in r]
        return r

    try:
        run_meal.run, naming.name_scan, segment.Sam3ImageBackend = spy, ns, _SharedSam
        if arm == "gtmasks":
            from eval.errbudget_synth_runmeal import setup
            setup(sd, cl)
            res = M.run(cl, out, names=gt_names(sd), masks_dir=cl / "masks", poses="arkit", plated_stack=True)
        else:
            blind_workdir(sd, cl)
            res = M.run(cl, out, poses="arkit", plated_stack=True)
    finally:
        run_meal.run, naming.name_scan, segment.Sam3ImageBackend = orig_run, orig_ns, orig_sam
    raw = cap.get("raw") or {}
    res = json.loads(json.dumps(res, default=str))
    res.update(arm=arm, set=sset, scene=sd.name, scene_dir=str(sd), seconds=round(time.time() - t, 1), pipeline_version=pipeline_fingerprint(),
               support=raw.get("support"), dropped_items=raw.get("dropped_items"), prompt_names=raw.get("prompt_names"),
               vlm_names=cap.get("vlm_names"), masks="gt" if arm == "gtmasks" else "sam3")
    if cap.get("vlm_names") is not None:
        res["gate_would_be"] = M.names_decision(cap["vlm_names"], "vlm_names")
    lp = cl / "lift.npz"
    if lp.exists() and raw:
        res["extras"] = {str(k): v for k, v in contact_extras(raw, lp).items()}
        res["gt_match"] = match_scene(raw, lp, sd, identity=(arm == "gtmasks"))
        res["gt_match"]["items"] = {str(k): v for k, v in res["gt_match"]["items"].items()}
    else:
        res["extras"], res["gt_match"] = {}, None
    return res, lp, cl


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    a = ap.parse_args(argv)
    from eval.runmeal_learned_run import claim
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(lines)
    t0, n = time.time(), 0
    for sset, d in lines:
        for arm in a.arms.split(","):
            sd = Path(d)
            f = a.out / "runs" / arm / sset / f"{sd.name}.json"
            if f.exists():
                continue
            if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
                print("deadline reached", flush=True)
                return
            if a.limit is not None and n >= a.limit:
                return
            if not claim(a.out, arm, f"{sset}_{sd.name}"):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            try:
                res, lp, cl = run_arm(arm, sd, a.out, sset)
                if lp.exists():
                    z = np.load(lp)
                    tmp = f.with_suffix(".lift.tmp.npz")
                    np.savez_compressed(tmp, lift_label=z["lift_label"], xyz=z["xyz"])
                    os.replace(tmp, f.with_suffix(".lift.npz"))
            except Exception as e:                                                       # noqa: BLE001
                res = {"scene": sd.name, "set": sset, "arm": arm, "error": repr(e), "tb": traceback.format_exc()[-2000:]}
                cl = a.out / "work" / arm / sd.name
            for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
                try:
                    (cl / sub).unlink()
                except OSError:
                    pass
            shutil.rmtree(cl, ignore_errors=True)
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(res, default=float))
            os.replace(tmp, f)
            n += 1
            print(sset, sd.name, arm, "ERROR " + res["error"] if "error" in res else f"{res['status']} {res['seconds']}s items={len(res['items'])} "
                  f"totals={res['totals']}", flush=True)
            shutil.rmtree(a.out / ".claim" / arm / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
