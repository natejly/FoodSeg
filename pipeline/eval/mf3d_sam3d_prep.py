"""MF3D oracle-mask (A) orbit scans -> SAM 3D input views (thesis env, CPU).

    cd pipeline; python -m eval.mf3d_sam3d_prep --scans DATA/e2e_scans/orbit --lift DATA/e2e_scans_integrated/Aauto/orbit \
        --out ROOT --keys-file keys.txt [--shard K --nshards N] [--views 8] [--variant orbit]

Per scan key it writes ROOT/scans/<key>/ (symlinks to rgb/depth/conf/frames/meta/gt.json + the Aauto lift.npz that
run_meal --volume auto used; GT masks upscaled 480x360 -> 960x720 as masks/) and result.json, then runs
eval/sam3d_real/build_views.py -> ROOT/views/<key>__i1__f<frame>.npz (the SAM 3D inputs of the real-scan eval).
Bowl objects are skipped (their GT mask includes the bowl).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def prep(src: Path, lift_root: Path, root: Path, n_views: int, key: str, elev_max: float = 85) -> str:
    gt = json.loads((src / "gt.json").read_text())
    if gt["bowl"]:
        return "skip-bowl"
    cl = root / "scans" / key
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for n in ("rgb", "depth", "conf", "frames.jsonl", "meta.json", "gt.json"):
        if not (cl / n).exists():
            os.symlink((src / n).resolve(), cl / n)
    if not (cl / "lift.npz").exists():
        os.symlink((lift_root / key / "lift.npz").resolve(), cl / "lift.npz")
    for p in (src / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((src / "gt/masks/instances.json").read_bytes())
    name = gt["category"].lower().replace("(bowl)", "").replace("_", " ").strip()
    (cl / "result.json").write_text(json.dumps({"items": [{"id": 1, "name": name}]}))
    (root / "views").mkdir(exist_ok=True)
    subprocess.run([sys.executable, str(HERE / "sam3d_real/build_views.py"), str(cl), str(cl / "result.json"), str(root / "views"),
                    "--n", str(n_views), "--even", "--elev", "15", str(elev_max), "--min-area", "2500", "--nbr-px", "150", "--key-by-id"],
                   check=True, stdout=subprocess.DEVNULL)
    return "ok"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scans", type=Path, required=True)
    ap.add_argument("--lift", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--keys-file", type=Path, required=True)
    ap.add_argument("--views", type=int, default=8)
    ap.add_argument("--elev-max", type=float, default=85, help="camera elevation limit (deg); top1 (overhead) needs 90")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    keys = [k.strip() for k in a.keys_file.read_text().splitlines() if k.strip()]
    for i, key in enumerate(keys):
        if i % a.nshards != a.shard or (a.out / "views" / f"{key}.done").exists():
            continue
        try:
            r = prep(a.scans / key, a.lift, a.out, a.views, key, a.elev_max)
            (a.out / "views").mkdir(exist_ok=True)
            (a.out / "views" / f"{key}.done").write_text(r)
            print(r, key, flush=True)
        except Exception:                                                # noqa: BLE001
            print("FAIL", key, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
