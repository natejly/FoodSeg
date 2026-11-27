"""The REAL foodscan.run_meal (not gt_run) on the synth scans with GT masks, to measure what the oracle harness hides.

    python -m eval.errbudget_synth_runmeal SCENE_DIR [...] --out ROOT --mode RM0|RM1

RM0  run_meal(scan, masks_dir=GT masks, volume='auto', poses='arkit'): no container template -> support = FITTED TABLE PLANE (lowest band),
     fuse stride 2 / default confidence, stock lift, auto carve against the table plane. This is `run_meal scan --volume auto` on a plated meal.
RM1  the same with --container: a template built from the GT dish points (gt/points.npz label 254, GT table plane) and registered to the fused
     cloud by run_meal (ICP + gate). With a container run_meal keeps plane closing (no carve) and uses the template support.
Per item the result.json 'items' hold volume_ml (the reported estimate, as run_meal prints it), volume_envelope_ml, id (lift label = GT instance id).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image


def setup(sd: Path, cl: Path) -> None:
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())


def run_scene(sd: Path, root: Path, mode: str) -> None:
    from foodscan.container import ContainerTemplate
    from foodscan.run_meal import run
    from foodscan.volume import Plane
    cl = root / "scans" / sd.name
    setup(sd, cl)
    tmpl = None
    if mode == "RM1":
        g = json.loads((sd / "gt.json").read_text())
        n = np.array(g["table_plane_arkit"]["normal"], float)
        n /= np.linalg.norm(n)
        plane = Plane(n, -float(n @ np.array(g["table_plane_arkit"]["point"], float)))
        z = np.load(sd / "gt/points.npz")
        c = z["xyz"][z["label"] == 254].astype(float)
        t = ContainerTemplate.from_points(c, plane, name=g["container"]["kind"])
        tmpl = cl / "container_template.npz"
        t.save(tmpl)
    res = run(cl, container=tmpl, masks_dir=cl / "masks", nutrition=False, poses="arkit", volume="auto", carve_legacy=True)
    (cl / "result.json").write_text(json.dumps(res, indent=1, default=float))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--mode", required=True, choices=["RM0", "RM1"])
    a = ap.parse_args()
    for sd in a.scenes:
        t = time.time()
        if (a.out / "scans" / sd.name / "result.json").exists():
            continue
        try:
            run_scene(sd, a.out, a.mode)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
