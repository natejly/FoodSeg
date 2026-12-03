"""Re-finalize the depth / confidence channels of a kept-raw synthetic scan under the opt-in `lidar_v3` sensor (synth.lidar_v3), leaving RGB and GT untouched.

    python -m eval.lidarsim_refinalize SCAN_DIR RAW_DIR OUT_DIR [--seed 0] [--stride 1] [--params-json FILE] [--set key=jsonvalue ...] [--spec SPEC.json]

Modelled on synth.truedepth_scan: SCAN_DIR is a finished scan (e.g. the iphone_v2 one written by synth.batch), RAW_DIR its raw render (frame_*.npz with the render-resolution
depth: `--keep-raw`), the spec (true camera poses, intrinsics, translucent items) is read from SCAN_DIR/../../specs/<sid>/spec.json unless --spec is given.
Layouts with kept raw renders on the cluster (read-only; P / S as in scripts/bouchet/*.sbatch):
    $S/tdsim/{gen,gen96,gen96s}/{raw,scans,specs}/s903xxx        (tdsim: 60 + 6 + 14 scenes)
    $S/nightgen/gen/{raw,scans,specs}/s910xxx                    (nightgen: ~170 scenes)

Output scan dir: depth/, smooth_depth/, conf/ (256x192, from lidar_v3) and gt/depth_clean are new; rgb/ and every other gt/ entry are symlinks into SCAN_DIR; frames.jsonl is the
original (same exported poses); meta.json gets depthSource "lidar_v3"; gt.json is the original with "lidar_params" replaced by the lidar_v3 parameters and "depth_sensor" added.
The dropout / albedo proxy sees the same developed RGB the original LiDAR saw (synth.truedepth_scan._dropout_rgb_source).
Parameters: LidarV3Params.for_scan(rng) with rng = default_rng([seed, scene number, 3434]), then env LIDAR_V3_PARAMS, then --params-json, then --set. Deterministic.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from dataclasses import fields
from pathlib import Path

import numpy as np
from PIL import Image

from synth.lidar import D_H, D_W, translucent_ids
from synth.lidar_v3 import LidarV3Params, simulate_v3
from synth.truedepth_scan import _dropout_rgb_source

KIND = "lidar_v3"


def _parse_sets(sets: list[str] | None) -> dict:
    names = {f.name for f in fields(LidarV3Params)}
    kw = {}
    for s in sets or []:
        k, v = s.split("=", 1)
        if k not in names:
            raise KeyError(k)
        kw[k] = json.loads(v)
    return kw


def build(scan_dir: Path, raw_dir: Path, out: Path, seed: int = 0, stride: int = 1, params: LidarV3Params | None = None,
          params_json: str | None = None, sets: list[str] | None = None, spec_path: Path | None = None) -> dict:
    scan_dir, out = Path(scan_dir), Path(out)
    tmp = out.with_name(out.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    gt = json.loads((scan_dir / "gt.json").read_text())
    sid = gt["scene_id"]
    sidn = int(sid.lstrip("s") or 0)
    rows = [json.loads(l) for l in (scan_dir / "frames.jsonl").read_text().splitlines() if l.strip()]
    meta = json.loads((scan_dir / "meta.json").read_text())
    spec = json.loads(Path(spec_path or scan_dir.parent.parent / "specs" / sid / "spec.json").read_text())
    true_c2w = [np.array(c) for c in spec["camera"]["c2w"]]
    K_hr = np.array(spec["camera"]["K"])
    transl = translucent_ids(spec["items"])
    frames = sorted(Path(raw_dir).glob("frame_*.npz"))
    if len(frames) != len(rows):
        raise RuntimeError(f"{raw_dir}: {len(frames)} frames, scan has {len(rows)}")
    idx = list(range(0, len(rows), max(1, stride)))

    rng = np.random.default_rng([seed, sidn, 3434])
    p = params if params is not None else LidarV3Params.for_scan(rng)
    if params is None:
        if params_json:
            p = LidarV3Params.from_json(params_json, base=p)
        if sets:
            p = p.with_overrides(_parse_sets(sets))

    for sub in ("depth", "smooth_depth", "conf", "rgb", "gt", "gt/depth_clean"):
        (tmp / sub).mkdir(parents=True, exist_ok=True)
    for e in (scan_dir / "gt").iterdir():
        if e.name != "depth_clean":
            (tmp / "gt" / e.name).symlink_to(e.resolve())
    rgb_src = _dropout_rgb_source(gt, frames, sidn)
    n_anchor = []
    for k, i in enumerate(idx):
        z = np.load(frames[i])
        depth, seg = z["depth"], z["seg"]
        rgb = rgb_src(z) if rgb_src is not None else np.asarray(Image.open(scan_dir / "rgb" / f"{i:06d}.jpg").convert("RGB"))
        sim = simulate_v3(depth, rgb, K_hr, rng, p, c2w=true_c2w[i], seg=seg, translucent=transl)
        n = f"{k:06d}"
        sim["depth"].astype("<f4").tofile(tmp / "depth" / f"{n}.f32")
        sim["smooth_depth"].astype("<f4").tofile(tmp / "smooth_depth" / f"{n}.f32")
        sim["conf"].tofile(tmp / "conf" / f"{n}.u8")
        sim["clean"].astype("<f4").tofile(tmp / "gt" / "depth_clean" / f"{n}.f32")
        (tmp / "rgb" / f"{n}.jpg").symlink_to((scan_dir / "rgb" / f"{i:06d}.jpg").resolve())
        n_anchor.append(len(sim["anchors"]))
    out_rows = []
    for k, i in enumerate(idx):
        r = dict(rows[i])
        r["index"] = k
        r["depthWidth"], r["depthHeight"] = D_W, D_H
        out_rows.append(r)
    (tmp / "frames.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out_rows))
    meta = dict(meta, savedFrames=len(idx), depthSource=KIND, device="synthetic")
    (tmp / "meta.json").write_text(json.dumps(meta, indent=2))
    gt = dict(gt, lidar_params=p.record(), gt_frame_map=idx,
              depth_sensor={"kind": KIND, "width": D_W, "height": D_H, "seed": seed, "mean_anchors": float(np.mean(n_anchor)) if n_anchor else 0.0,
                            "provenance": LidarV3Params.provenance(), "source_scan": str(scan_dir)})
    (tmp / "gt.json").write_text(json.dumps(gt, indent=1))       # last: marks a complete scan
    if out.exists():
        shutil.rmtree(out)
    os.replace(tmp, out)
    return gt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir")
    ap.add_argument("raw_dir")
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--stride", type=int, default=1, help="keep every n-th frame (quick checks)")
    ap.add_argument("--params-json", default=None, help="JSON file of LidarV3Params overrides (e.g. a sensor fit)")
    ap.add_argument("--spec", default=None, help="spec.json (default: SCAN_DIR/../../specs/<sid>/spec.json)")
    ap.add_argument("--set", action="append", default=[], help="LidarV3Params override key=jsonvalue (repeatable)")
    a = ap.parse_args()
    build(Path(a.scan_dir), Path(a.raw_dir), Path(a.out), a.seed, a.stride, params_json=a.params_json, sets=a.set,
          spec_path=Path(a.spec) if a.spec else None)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
