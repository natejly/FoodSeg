"""Feature extraction for the learned volume estimator: runs the SAME harness as the 23.9 % full-stack numbers
(eval.synthstack_run: refined poses, GT dish support + masks, 24 views, shell model, frozen amodal add, sauce layer) on a scene dir and writes
per-scene features (synth_learn.features.extract_scene).

    python -m eval.synthlearn_extract --split train --scenes SCANS_DIR --out FEATS/train --work WORK --ckpt model.pt [--shard T --nshards N]
    python -m eval.synthlearn_extract --merge FEATS/train          # features.csv + grids.npz from the per-scene files

Per scene: <out>/<scene>.csv (one row per GT item), <out>/<scene>_grids.npz (keys, grids float16 [n, C, 64, 64]), <out>/<scene>.time; a scene whose
.csv exists is skipped (restartable).  The harness work dir of a scene is deleted afterwards (its result.json is kept as <out>/harness/<scene>.json).
Default pose refinement = the final setting of the stack run (synthstack_run.sbatch KW).
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

KW = '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
_HOLD: dict = {}


def _install_hook() -> None:
    from eval import posecorr_split_run as P
    from eval import synthstack_run as S                     # noqa: F401  (patches P.shipped: carvefix fields + amodal add / a_obs / kind)
    from synth_learn.features import extract_scene
    prev = P.shipped

    def shipped(cl: Path, sd: Path, res: dict) -> None:
        prev(cl, sd, res)
        _HOLD["rows"], _HOLD["grids"] = extract_scene(cl, sd, res, _HOLD.get("split", ""))

    P.shipped = shipped


def write_scene(out: Path, scene: str, rows: list, grids: np.ndarray) -> None:
    cols = list(dict.fromkeys(k for r in rows for k in r))
    tmp = out / f"{scene}.csv.tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    keys = np.array([[r["item_id"]] for r in rows if r.get("harness_ok")], int).ravel()
    np.savez_compressed(out / f"{scene}_grids.npz", item_id=keys, grids=grids)
    tmp.rename(out / f"{scene}.csv")                         # last: its existence marks the scene done


def merge(d: Path) -> None:
    import pandas as pd
    fs = sorted(d.glob("s*.csv"))
    df = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    df.to_csv(d / "features.csv", index=False)
    ks, gs = [], []
    for f in fs:
        z = np.load(f.with_name(f.stem + "_grids.npz"))
        ks += [(f.stem, int(i)) for i in z["item_id"]]
        gs.append(z["grids"])
    np.savez_compressed(d / "grids.npz", scene_id=np.array([k[0] for k in ks]), item_id=np.array([k[1] for k in ks]), grids=np.concatenate(gs))
    print(len(fs), "scenes", len(df), "rows", sum(len(g) for g in gs), "grids ->", d)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--merge", type=Path)
    ap.add_argument("--split", default="")
    ap.add_argument("--scenes", type=Path, help="a .../<split>/scans directory")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--work", type=Path)
    ap.add_argument("--ckpt", type=Path)
    ap.add_argument("--refine", default=KW, help="JSON kwargs for foodscan.pose_refine ('' = drifted exported poses)")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--only", nargs="*", help="scene names (default: all s* of --scenes)")
    ap.add_argument("--keep-work", action="store_true")
    a = ap.parse_args()
    if a.merge:
        return merge(a.merge)
    from eval import posecorr_split_run as P
    from eval import synthstack_run as S
    _install_hook()
    S._MODEL["ckpt"] = a.ckpt
    _HOLD["split"] = a.split
    rk = json.loads(a.refine) if a.refine else None
    names = a.only or sorted(p.name for p in a.scenes.glob("s*") if p.is_dir() and not p.name.endswith(".tmp"))
    names = [n for k, n in enumerate(names) if k % a.nshards == a.shard]
    (a.out / "harness").mkdir(parents=True, exist_ok=True)
    a.work.mkdir(parents=True, exist_ok=True)
    for n in names:
        if (a.out / f"{n}.csv").exists():
            continue
        t = time.time()
        try:
            shutil.rmtree(a.work / "scans" / n, ignore_errors=True)
            P.run_scene(a.scenes / n, a.work, False, dict(rk) if rk is not None else None)
            write_scene(a.out, n, _HOLD["rows"], _HOLD["grids"])
            shutil.copy(a.work / "scans" / n / "result.json", a.out / "harness" / f"{n}.json")
            if not a.keep_work:
                shutil.rmtree(a.work / "scans" / n, ignore_errors=True)
            dt = time.time() - t
            (a.out / f"{n}.time").write_text(f"{dt:.1f}\n")
            print("ok", n, f"{dt:.0f}s", len(_HOLD["rows"]), "items", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", n, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
