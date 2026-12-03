"""Re-finalize the depth channel of an existing synthetic scan under another sensor, from the SAME render (identical RGB, identical exported poses).

    python -m synth.truedepth_scan SCAN_DIR RAW_DIR OUT_DIR --kind td [--nopose] [--seed 0] [--set key=value ...]

SCAN_DIR: a finished scan (e.g. the iphone_v2 LiDAR one written by synth.batch); RAW_DIR: its raw render (frame_*.npz with the render-resolution depth,
batch --keep-raw). The spec (for the true camera poses and translucent items) is read from SCAN_DIR/../../specs/<sid>/spec.json.

kinds
  td          truedepth_v1 (synth.truedepth): 640x480 depth/ + smooth_depth/, no conf/, meta depthSource "truedepth"
  td_clean    noise-free 640x480 (area-downsampled render depth, no noise / holes except where nothing was rendered)
  lidar_clean noise-free 256x192 (SCAN_DIR/gt/depth_clean; no raw needed), conf/ = 2 everywhere
--nopose: poseSource "none" (what a real front-camera scan carries): identity transforms in frames.jsonl, so Scan(poses="auto") runs depth odometry.
--stride N keeps every Nth frame (pose study).

rgb/ and every gt/ entry except depth_clean are symlinks into SCAN_DIR; gt.json is copied with the sensor recorded under "depth_sensor".
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

from .lidar import downsample_depth, translucent_ids
from .truedepth import TruedepthParams, simulate_truedepth


def _set_fields(p: TruedepthParams, sets: list[str]) -> TruedepthParams:
    from dataclasses import fields, replace
    ty = {f.name: f.type for f in fields(p)}
    kw = {}
    for s in sets or []:
        k, v = s.split("=", 1)
        if k not in ty:
            raise KeyError(k)
        kw[k] = json.loads(v)
    return replace(p, **kw)


def build(scan_dir: Path, raw_dir: Path | None, out: Path, kind: str = "td", seed: int = 0, nopose: bool = False, stride: int = 1,
          params: TruedepthParams | None = None, sets: list[str] | None = None, filtered_as_depth: bool = False) -> dict:
    scan_dir, out = Path(scan_dir), Path(out)
    tmp = out.with_name(out.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    gt = json.loads((scan_dir / "gt.json").read_text())
    sid = gt["scene_id"]
    rows = [json.loads(l) for l in (scan_dir / "frames.jsonl").read_text().splitlines() if l.strip()]
    meta = json.loads((scan_dir / "meta.json").read_text())
    idx = list(range(0, len(rows), max(1, stride)))
    (tmp / "depth").mkdir()
    (tmp / "smooth_depth").mkdir()
    (tmp / "rgb").mkdir()
    (tmp / "gt").mkdir()
    for e in (scan_dir / "gt").iterdir():
        if e.name != "depth_clean":
            (tmp / "gt" / e.name).symlink_to(e.resolve())
    (tmp / "gt" / "depth_clean").mkdir()
    out_rows = []
    if kind == "lidar_clean":
        W, H = 256, 192
        (tmp / "conf").mkdir()
        for k, i in enumerate(idx):
            n = f"{i:06d}"
            d = np.fromfile(scan_dir / "gt" / "depth_clean" / f"{n}.f32", "<f4")
            d.tofile(tmp / "depth" / f"{k:06d}.f32")
            d.tofile(tmp / "smooth_depth" / f"{k:06d}.f32")
            d.tofile(tmp / "gt" / "depth_clean" / f"{k:06d}.f32")
            np.full(W * H, 2, np.uint8).tofile(tmp / "conf" / f"{k:06d}.u8")
        sensor = {"kind": kind, "width": W, "height": H}
        params_rec = None
    else:
        spec_p = scan_dir.parent.parent / "specs" / sid / "spec.json"
        spec = json.loads(spec_p.read_text())
        true_c2w = [np.array(c) for c in spec["camera"]["c2w"]]
        transl = translucent_ids(spec["items"])
        K_hr = np.array(spec["camera"]["K"])
        sidn = int(sid.lstrip("s") or 0)
        rng = np.random.default_rng([seed, sidn, 4242])
        p = params or TruedepthParams.for_profile("truedepth_v1", rng)
        p = _set_fields(p, sets or [])
        frames = sorted(Path(raw_dir).glob("frame_*.npz"))
        if len(frames) != len(rows):
            raise RuntimeError(f"{raw_dir}: {len(frames)} frames, scan has {len(rows)}")
        W, H = p.width, p.height
        for k, i in enumerate(idx):
            z = np.load(frames[i])
            depth, seg = z["depth"], z["seg"]
            rgb = np.asarray(Image.open(scan_dir / "rgb" / f"{i:06d}.jpg").convert("RGB"))
            if kind == "td_clean":
                clean = downsample_depth(depth, W, H)
                d = sm = clean
            else:
                sim = simulate_truedepth(depth, rgb, K_hr, rng, p, c2w=true_c2w[i], seg=seg, translucent=transl)
                clean, d, sm = sim["clean"], sim["depth"], sim["smooth_depth"]
                if filtered_as_depth:
                    d = sm
            d.astype("<f4").tofile(tmp / "depth" / f"{k:06d}.f32")
            sm.astype("<f4").tofile(tmp / "smooth_depth" / f"{k:06d}.f32")
            clean.astype("<f4").tofile(tmp / "gt" / "depth_clean" / f"{k:06d}.f32")
        sensor = {"kind": kind, "width": W, "height": H}
        params_rec = p.record() if kind == "td" else None
    for k, i in enumerate(idx):
        (tmp / "rgb" / f"{k:06d}.jpg").symlink_to((scan_dir / "rgb" / f"{i:06d}.jpg").resolve())
        r = dict(rows[i])
        r["index"] = k
        r["depthWidth"], r["depthHeight"] = W, H
        if nopose:
            r["transform"] = np.eye(4).tolist()
        out_rows.append(r)
    (tmp / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out_rows))
    meta = dict(meta, savedFrames=len(idx), depthSource="truedepth" if kind != "lidar_clean" else "lidar_clean", device="synthetic")
    if nopose:
        meta["poseSource"] = "none"
    (tmp / "meta.json").write_text(json.dumps(meta, indent=2))
    gt = dict(gt, depth_sensor=dict(sensor, nopose=nopose, stride=stride, params=params_rec, source_scan=str(scan_dir)))
    gt["gt_frame_map"] = idx            # output frame k = source frame idx[k] (GT poses for the pose study)
    (tmp / "gt.json").write_text(json.dumps(gt, indent=1))
    if out.exists():
        shutil.rmtree(out)
    os.replace(tmp, out)
    return gt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir")
    ap.add_argument("raw_dir")
    ap.add_argument("out")
    ap.add_argument("--kind", choices=["td", "td_clean", "lidar_clean"], default="td")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--nopose", action="store_true")
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--filtered-as-depth", action="store_true")
    ap.add_argument("--set", action="append", default=[], help="TruedepthParams override key=jsonvalue (repeatable)")
    a = ap.parse_args()
    build(Path(a.scan_dir), Path(a.raw_dir), Path(a.out), a.kind, a.seed, a.nopose, a.stride, sets=a.set, filtered_as_depth=a.filtered_as_depth)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
