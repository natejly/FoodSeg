"""LIVE run_meal with generic_prompt="single food item" (merge none, oracle names, poses arkit) vs the stored replay result of the same scene (eval.samlift_run, arm C1): the two must agree.

    python -m eval.stack_smoke --list LIST --dump DUMP_ROOT --replay RUNS/sam --out smoke.json [--n 3]
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from eval.errbudget_synth_runmeal import setup


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--dump", type=Path, required=True)
    ap.add_argument("--replay", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--n", type=int, default=3)
    a = ap.parse_args(argv)
    from foodscan.run_meal import run
    rows = []
    for ln in a.list.read_text().splitlines():
        sset, d = ln.split("\t")
        sd = Path(d)
        f = a.replay / sset / f"{sd.name}.json"
        if not f.exists() or len(rows) >= a.n:
            continue
        rep = json.loads(f.read_text())
        cl = a.out.parent / "smoke_work" / sd.name
        shutil.rmtree(cl, ignore_errors=True)
        setup(sd, cl)
        names = sorted({v["name"] for k, v in json.loads((sd / "gt/masks/instances.json").read_text()).items() if int(k) < 252})
        live = run(cl, masks_dir=cl / "masks_sam", names=names, nutrition=False, poses="arkit", volume="auto", segment=True, merge="none", generic_prompt="single food item")
        rows.append({"scene": sd.name, "live": sorted(round(i["volume_ml"], 1) for i in live["items"]), "replay": sorted(round(i["volume_ml"], 1) for i in rep["items"])})
        shutil.rmtree(cl, ignore_errors=True)
        print(rows[-1], flush=True)
    a.out.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
