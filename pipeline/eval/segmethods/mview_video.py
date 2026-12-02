"""run_meal with SAM 3 VIDEO tracking (seg_mode="video", oracle names as concepts, no replay) on a scene list; GPU.

    python -m eval.segmethods.mview_video --list LIST --out OUT --variant NAME [--kw JSON] [--manifest M]

Mirrors eval.samlift_run.run_one (same setup, oracle names from gt/masks/instances.json = the oracle VLM, same run_meal defaults) except that the
masks come from the SAM 3 video predictor instead of the replayed image dump.  Writes OUT/<variant>/<scene>.json + <scene>.lift.npz (scorer
accepts lift npz).  The scan has only the 24 orbit frames (no denser raw frames exist for the synthetic scans).
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np


def run_scene(sd: Path, out: Path, work: Path, kw: dict) -> dict:
    from eval.errbudget_synth_runmeal import setup
    from foodscan.run_meal import run
    cl = work / sd.name
    shutil.rmtree(cl, ignore_errors=True)
    setup(sd, cl)
    t = time.time()
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    names = sorted({v["name"] for k, v in inst.items() if int(k) < 252})
    try:
        res = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", volume="auto", segment=True, **kw)
        res.update(scene=sd.name, kw=kw, seconds=round(time.time() - t, 1))
        lp = cl / "lift.npz"
        z = np.load(lp)
        np.savez_compressed(out / f"{sd.name}.lift.npz", lift_label=z["lift_label"], xyz=z["xyz"],
                            instances=np.array((cl / "masks_sam/instances.json").read_text()),
                            concepts=np.array((cl / "masks_sam/concepts.json").read_text()))
    except Exception as e:                                                                   # noqa: BLE001
        res = {"scene": sd.name, "error": repr(e), "tb": traceback.format_exc()[-1500:]}
    shutil.rmtree(cl, ignore_errors=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--variant", required=True)
    ap.add_argument("--kw", default="{}")
    ap.add_argument("--work", type=Path, default=Path("/tmp/mview_video_work"))
    a = ap.parse_args(argv)
    kw = {"seg_mode": "video", **json.loads(a.kw)}
    out = a.out / a.variant
    out.mkdir(parents=True, exist_ok=True)
    for ln in a.list.read_text().splitlines():
        if not ln.strip():
            continue
        sd = Path(ln.split("\t")[1])
        if (out / f"{sd.name}.json").exists():
            continue
        res = run_scene(sd, out, a.work, kw)
        (out / f"{sd.name}.json").write_text(json.dumps(res, default=float))
        print(sd.name, "ERROR " + res["error"] if "error" in res else f"ok {res['seconds']}s items={len(res['items'])}", flush=True)


if __name__ == "__main__":
    main()
