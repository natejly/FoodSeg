"""SMOKE TEST ONLY (not a result): build a toy paired set from tests/make_synthetic_scan.py's box scene and push it through tdsim_make + tdsim_run.

    python -m eval.tdsim_toy OUT_DIR [--frames 24] [--variants lidar,td,tdclean,lidclean,td_nopose] [--no-run]

Renders the 6x4x3 cm box + table at 1920x1440 (stand-in for the Blender render), writes a GEN-like root (scans/, specs/, raw/) with an iphone_v2 LiDAR scan (256x192)
and GT masks / points, builds the sensor variants with eval.tdsim_make, runs eval.tdsim_run (GT masks, oracle name) on each and prints est vs 72 mL.
The toy world is converted to a Y-up ARKit frame (world_to_arkit). Exported poses = true poses (no ARKit drift in the toy); one item, so the plated learned stack is not involved.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
import make_synthetic_scan as ms  # noqa: E402

from synth.lidar import LidarParams, simulate  # noqa: E402

W, H = 1920, 1440
K_RGB = np.array([[1450.0, 0, 960.0], [0, 1450.0, 720.0], [0, 0, 1]])
SID = "s999000"
W2A = np.array([[1.0, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]])      # toy world is Z-up; run_meal wants ARKit (Y-up gravity)


def render(T):
    ms.D_W, ms.D_H = W, H
    d_cv, d_w, o = ms._rays(T, K_RGB)
    tp = ms._t_plane(o, d_w, 0.0)
    lo, hi = np.array([-ms.BOX[0] / 2, -ms.BOX[1] / 2, 0.0]), np.array([ms.BOX[0] / 2, ms.BOX[1] / 2, ms.BOX[2]])
    with np.errstate(divide="ignore", invalid="ignore"):
        t0, t1 = (lo - o) / d_w, (hi - o) / d_w
    tmin, tmax = np.max(np.minimum(t0, t1), -1), np.min(np.maximum(t0, t1), -1)
    hit = (tmax >= tmin) & (tmax > 0)
    tb = np.where(hit, np.maximum(tmin, 0), np.inf)
    return ms._finish(np.minimum(tp, tb), d_cv), (hit & (tb < tp)).astype(np.uint8)


def make_gen(root: Path, frames: int) -> Path:
    scan, raw, spec = root / "scans" / SID, root / "raw" / SID, root / "specs" / SID
    for d in ("rgb", "depth", "smooth_depth", "conf", "gt/masks", "gt/depth_clean"):
        (scan / d).mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True); spec.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng([0, 999000])
    p = LidarParams.for_profile("iphone_v2", rng)
    c2ws, rows = [], []
    for i in range(frames):
        ang = 2 * np.pi * i / frames
        T = ms.look_at_arkit(np.array([0.30 * np.cos(ang), 0.30 * np.sin(ang), 0.30]), np.zeros(3))
        depth, seg = render(T)
        rgb = np.full((H, W, 3), 180, np.uint8)
        np.savez_compressed(raw / f"frame_{i:06d}.npz", depth=depth, seg=seg)
        Image.fromarray(rgb).save(scan / "rgb" / f"{i:06d}.jpg", quality=95)
        s = simulate(depth, rgb, K_RGB, rng, p, c2w=T, seg=seg)
        for k, sub in (("depth", "depth"), ("smooth_depth", "smooth_depth"), ("clean", "gt/depth_clean")):
            s[k].astype("<f4").tofile(scan / sub / f"{i:06d}.f32")
        s["conf"].tofile(scan / "conf" / f"{i:06d}.u8")
        Image.fromarray(seg).save(scan / "gt/masks" / f"{i:06d}.png")
        c2ws.append(T.tolist())
        rows.append({"index": i, "timestamp": i / 15.0, "trackingState": "normal", "intrinsics": K_RGB.tolist(), "transform": (W2A @ T).tolist(), "imageWidth": W,
                     "imageHeight": H, "depthWidth": 256, "depthHeight": 192, "exposureDuration": 0.01, "exposureOffset": 0.0})
    (scan / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (scan / "meta.json").write_text(json.dumps({"formatVersion": 1, "app": "toy", "device": "synthetic", "savedFrames": frames, "scene": SID}))
    (scan / "gt/masks/instances.json").write_text(json.dumps({"1": {"name": "box", "concept_index": 0, "mean_score": 1.0, "gt": True}}))
    vol = float(np.prod(ms.BOX) * 1e6)
    b = np.random.default_rng(0).uniform(-0.5, 0.5, (4000, 3)) * ms.BOX * np.array([1, 1, 0]) + np.array([0, 0, ms.BOX[2]])   # box top samples
    side = np.random.default_rng(1).uniform(-0.5, 0.5, (4000, 3)) * ms.BOX + np.array([0, 0, ms.BOX[2] / 2])
    side[:2000, 0] = np.sign(side[:2000, 0]) * ms.BOX[0] / 2; side[2000:, 1] = np.sign(side[2000:, 1]) * ms.BOX[1] / 2
    tab = np.random.default_rng(2).uniform(-0.15, 0.15, (3000, 3)) * np.array([1, 1, 0])
    np.savez_compressed(scan / "gt/points.npz", xyz=(np.concatenate([b, side, tab]) @ W2A[:3, :3].T).astype(np.float32),
                        label=np.array([1] * 8000 + [252] * 3000))
    gt = {"scene_id": SID, "synthetic": True, "container": {"kind": "plate"}, "world_to_arkit": W2A.tolist(),
          "items": [{"id": 1, "name": "box", "volume_ml": vol, "off_container": False, "source": "toy", "asset_id": "box"}], "total_volume_ml": vol}
    (scan / "gt.json").write_text(json.dumps(gt))
    (spec / "spec.json").write_text(json.dumps({"scene_id": SID, "items": [], "camera": {"K": K_RGB.tolist(), "c2w": c2ws, "width": W, "height": H}}))
    return scan


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, default=24)
    ap.add_argument("--variants", default="lidar,td,tdclean,lidclean,td_nopose")
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    root = Path(a.out)
    gen = root / "gen"
    if not (gen / "scans" / SID / "gt.json").exists():
        make_gen(gen, a.frames)
    (root / "scenes.txt").write_text(SID + "\n")
    vs = [v for v in a.variants.split(",") if v != "lidar"]
    from eval import tdsim_make
    sys.argv = ["x", "--gen", str(gen), "--scenes", str(root / "scenes.txt"), "--out", str(root / "var"), "--variants", ",".join(vs)]
    tdsim_make.main()
    if a.no_run:
        return
    from eval import tdsim_run
    for v in a.variants.split(","):
        d = gen / "scans" / SID if v == "lidar" else root / "var" / v / SID
        lst = root / f"list_{v}.txt"
        lst.write_text(f"toy\t{d}\n")
        tdsim_run.main(["--list", str(lst), "--out", str(root / "runs"), "--variant", v, "--cond", "gt", "--kw", '{"merge":"none"}',
                        "--poses", "auto" if v.endswith("nopose") else "arkit"])
        j = json.loads((root / "runs" / v / "toy" / f"{SID}.json").read_text())
        if "error" in j:
            print(v, "ERROR", j["error"], j["tb"])
            continue
        est = [(i["id"], i["volume_ml"]) for i in j["items"]]
        print(f"SMOKE {v}: est {est} true {np.prod(ms.BOX) * 1e6:.1f} mL pose_eval {j.get('pose_eval')}")


if __name__ == "__main__":
    main()
