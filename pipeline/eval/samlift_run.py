"""run_meal (cond sam, as eval.runmeal_learned_run) replayed from cached SAM 3 detections: CPU only.

    python -m eval.samlift_run --dump ROOT_DUMP --out ROOT_RUNS --list LISTFILE --variant NAME [--kw JSON] [--seed N] [--deadline-min M] [--limit N]

LISTFILE lines `<set>\t<scene dir>`; dump = eval.samlift_dump output (ROOT_DUMP/<set>/<scene>.npz).  Per scene
ROOT_RUNS/<variant>/<set>/<scene>.json  (same result JSON as runmeal_learned_run: items, support, extras, gt_match)
ROOT_RUNS/<variant>/<set>/<scene>.lift.npz  lift_label, xyz, instances (json str), concepts (json str)  [for the taxonomy; mask pngs are not kept]
Variant kwargs: VARIANTS[name] merged with --kw, passed to run_meal.run.  Work stealing as runmeal_learned_run.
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

from eval.errbudget_synth_runmeal import setup
from eval.runmeal_learned_run import claim

VARIANTS: dict[str, dict] = {"default": {}}
for _m, _t in (("none", "mn"), ("instance", "mi"), ("instance+generic", "mig"), ("samename", "msn"), ("name", "mname")):    # 2D pre-lift split (foodscan.mask_split) x merge setting
    VARIANTS[f"sp_{_t}"] = {"merge": _m, "mask_split": {}}
    VARIANTS[f"spd_{_t}"] = {"merge": _m, "mask_split": {"seeds": "depth"}}
    VARIANTS[f"spc_{_t}"] = {"merge": _m, "mask_split": {"seeds": "colour"}}


def replay_commit() -> str | None:
    """Commit of the tree doing the replay: SAM3_LORA_COMMIT (set by the sbatch from the deployed COMMIT file), else a COMMIT file at the tree root, else git HEAD; None if unknown
    (the benchmark scorer then refuses the row)."""
    import subprocess
    c = os.environ.get("SAM3_LORA_COMMIT")
    if c:
        return c
    f = Path(__file__).resolve().parents[2] / "COMMIT"
    if f.is_file():
        return f.read_text().strip() or None
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:                                                                     # noqa: BLE001
        return None


def dump_meta(dump: Path) -> dict:
    """Provenance fields the SAM 3 / LoRA benchmark dump (eval.sam3_lora.dump) writes into its index: mask_source, git_commit, numerics, arm. {} for legacy dumps."""
    idx = json.loads(str(np.load(dump, allow_pickle=False)["index"]))
    return {k: idx[k] for k in ("mask_source", "git_commit", "arm", "numerics", "adapter", "adapter_sha256", "lora_modules", "weights_sha256", "generic_prompt", "split_params", "combine_commit") if k in idx}


def run_one(sd: Path, dump: Path, root: Path, variant: str, sset: str, kw: dict, lift_out: Path) -> dict:
    from foodscan.run_meal import run
    from synth_learn.rm_features import contact_extras, pipeline_fingerprint
    from synth_learn.rm_match import match_scene
    cl = root / "work" / variant / f"{sset}_{sd.name}"
    shutil.rmtree(cl, ignore_errors=True)
    setup(sd, cl)
    t = time.time()
    try:
        inst = json.loads((sd / "gt/masks/instances.json").read_text())
        names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
        res = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", volume="auto", segment=True,
                  sam_replay=dump, **kw)
        res["pipeline_version"] = pipeline_fingerprint()
        res.update(dump_meta(dump))
        res["replay_commit"] = replay_commit()
        res.update(cond="sam", variant=variant, kw=kw, set=sset, scene_dir=str(sd), seconds=round(time.time() - t, 1), scene=sd.name)
        lp = cl / "lift.npz"
        if lp.exists():
            res["extras"] = {str(k): v for k, v in contact_extras(res, lp).items()}
            res["gt_match"] = match_scene(res, lp, sd, identity=False)
            res["gt_match"]["items"] = {str(k): v for k, v in res["gt_match"]["items"].items()}
            z = np.load(lp)
            tmp = lift_out.with_name(lift_out.name + ".tmp.npz")
            np.savez_compressed(tmp, lift_label=z["lift_label"], xyz=z["xyz"],
                                instances=np.array((cl / "masks_sam/instances.json").read_text()),
                                concepts=np.array((cl / "masks_sam/concepts.json").read_text()))
            os.replace(tmp, lift_out)
        else:
            res["extras"], res["gt_match"] = {}, None
    except Exception as e:                                                                       # noqa: BLE001
        res = {"scene": sd.name, "set": sset, "cond": "sam", "variant": variant, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        try:
            (cl / sub).unlink()
        except OSError:
            pass
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--variant", required=True)
    ap.add_argument("--kw", default="{}", help="JSON merged over VARIANTS[variant]")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--deadline-min", type=float, default=None)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    kw = {**VARIANTS.get(a.variant, {}), **json.loads(a.kw)}
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.seed is not None:
        import random
        random.Random(a.seed).shuffle(lines)
    t0, n = time.time(), 0
    for sset, d in lines:
        sd = Path(d)
        f = a.out / a.variant / sset / f"{sd.name}.json"
        if f.exists():
            continue
        if a.deadline_min and (time.time() - t0) / 60 > a.deadline_min:
            print("deadline reached", flush=True)
            break
        if a.limit is not None and n >= a.limit:
            break
        dump = a.dump / sset / f"{sd.name}.npz"
        if not dump.exists():
            print("no dump yet", sset, sd.name, flush=True)
            continue
        if not claim(a.out, a.variant, f"{sset}_{sd.name}"):
            continue
        f.parent.mkdir(parents=True, exist_ok=True)
        res = run_one(sd, dump, a.out, a.variant, sset, kw, f.with_suffix(".lift.npz"))
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, default=float))
        os.replace(tmp, f)
        n += 1
        print(sset, sd.name, a.variant, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)
        shutil.rmtree(a.out / ".claim" / a.variant / f"{sset}_{sd.name}", ignore_errors=True)


if __name__ == "__main__":
    main()
