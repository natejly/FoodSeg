"""Plated-scene VLM naming, naming only, no SAM (results/user_hints/PLATED_NAMING_PREREG.md).

    python -m eval.user_hints.plated_naming crops   LIST OUT [--shard i --nshards n]   # CPU: fuse, plane fit, 3D-footprint crops (the run_meal --vlm-names path), GT names
    python -m eval.user_hints.plated_naming signals OUT [--workers 48]                  # GPU + $OPENAI_BASE_URL (vLLM): naming_signals.collect per scene

LIST lines: `<set>\t<scene dir>`. Per scene OUT/crops/<set>_<scene>.npz (jpeg bytes of the 3 crops + json meta) and OUT/signals/<set>_<scene>.json (resumable).
Fuse/plane/crop recipe = run_meal._run before the naming call (poses=arkit, view_policy stride/conf, voxel 0.0015, up_hint ARKIT_UP, points_above_plane min_height 0.01, pick_frames(scan,3)); no pose refinement.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image


def gt_names(sd: Path) -> dict:
    inst = json.loads((sd / "gt/masks/instances.json").read_text())
    return {"oracle": sorted({v["name"] for k, v in inst.items() if int(k) < 252}),
            "items": [{"id": int(k), "name": v["name"]} for k, v in sorted(inst.items(), key=lambda x: int(x[0])) if int(k) < 252]}


def crops_one(sset: str, sd: Path, out: Path):
    dst = out / "crops" / f"{sset}_{sd.name}.npz"
    if dst.exists():
        return
    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.naming import food_crops, pick_frames
    from foodscan.run_meal import ARKIT_UP, view_policy
    from foodscan.volume import fit_support_plane_info, points_above_plane
    scan = Scan(sd, poses="arkit", depth="depth")
    vp = view_policy(scan)
    _, pcd = fuse(scan, voxel=0.0015, stride=vp["stride"], min_conf=vp["min_conf"])
    pts = np.asarray(pcd.points)
    plane, _ = fit_support_plane_info(pts, up_hint=ARKIT_UP)
    above = points_above_plane(pts, plane, min_height=0.01)
    crops = food_crops(pick_frames(scan, 3), above)
    jp = []
    for c in crops:
        b = io.BytesIO(); Image.fromarray(c).save(b, "JPEG", quality=95); jp.append(np.frombuffer(b.getvalue(), np.uint8))
    meta = {"scene": sd.name, "set": sset, "n_above": int(len(above)), "view_policy": {k: (None if v is None else float(v)) for k, v in vp.items()}, **gt_names(sd)}
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp.npz")
    np.savez(tmp, meta=np.array(json.dumps(meta)), **{f"c{i}": j for i, j in enumerate(jp)})
    tmp.replace(dst)


def signals_one(f: Path, out: Path):
    dst = out / "signals" / (f.stem + ".json")
    prev = json.loads(dst.read_text()) if dst.exists() else None
    if prev and all(s in prev and "err" not in prev[s] for s in ("h0", "logprobs", "samples", "forced", "verify")):
        return
    from foodscan import naming_signals
    z = np.load(f)
    crops = [np.asarray(Image.open(io.BytesIO(z[f"c{i}"].tobytes())).convert("RGB")) for i in range(3)]
    res = naming_signals.collect(crops, prev)
    res["meta"] = json.loads(str(z["meta"]))
    dst.parent.mkdir(parents=True, exist_ok=True); dst.write_text(json.dumps(res))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["crops", "signals"])
    ap.add_argument("a"); ap.add_argument("b", nargs="?")
    ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1); ap.add_argument("--workers", type=int, default=48)
    a = ap.parse_args()
    if a.stage == "crops":
        sc = [(ln.split("\t")[0], Path(ln.split("\t")[1])) for ln in Path(a.a).read_text().splitlines() if ln.strip()][a.shard::a.nshards]
        for s, sd in sc:
            try:
                crops_one(s, sd, Path(a.b)); print("ok", sd.name, flush=True)
            except Exception:      # noqa: BLE001
                print("ERR", sd.name, traceback.format_exc()[-500:], file=sys.stderr, flush=True)
    else:
        out = Path(a.a); fs = sorted((out / "crops").glob("*.npz"))

        def w(f):
            try:
                signals_one(f, out)
            except Exception:      # noqa: BLE001
                print("ERR", f.name, traceback.format_exc()[-500:], file=sys.stderr, flush=True)
        with ThreadPoolExecutor(a.workers) as ex:
            for i, _ in enumerate(ex.map(w, fs)):
                if i % 25 == 0:
                    print("signals", i, len(fs), flush=True)


if __name__ == "__main__":
    main()
