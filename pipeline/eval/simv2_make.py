"""Re-finalize variants of EXISTING synthetic scenes under recipe-v2 effects (CPU only, from the kept raw render; the original scans are never touched).

    python -m eval.simv2_make --gen GEN_ROOT --scenes SCENES.txt --out VAR_ROOT --variants lidar_rot05,lidar_col,... [--shard I/N]
    python -m eval.simv2_make --list-variants
    python -m eval.simv2_make --gen GEN_ROOT --scenes SCENES.txt --out VAR_ROOT --variants lidar_v1 --check-identity    # v1 re-finalize must equal the original scan byte for byte

GEN_ROOT = the synth.batch root (scans/, specs/, raw/); VAR_ROOT/<variant>/<scene> are full scans (RGB, LiDAR depth, conf, poses, gt/) written by synth.finalize with the SAME seed,
noise profile and per-scan draws as the original, so the variant differs from the original ONLY in the flagged effects:

  lidar_v1       no flag: must reproduce the original scan (identity test)
  lidar_rot05    pose rotation step x 0.5 (translation unchanged)                     -> exported poses (frames.jsonl) differ, depth / RGB identical
  lidar_conf     low-confidence share moved toward the real scans                    -> conf, noisy depth of the low-confidence pixels differ
  lidar_col      per-item conservative colour correction of the linear frames          -> rgb jpgs differ (depth identical)
  lidar_meta     exposureDuration 1/60 s, slowly varying offset                         -> frames.jsonl only
  lidar_v2post   rot + conf + colour + meta (everything of recipe v2 that can be applied after the render; fx / traj / clutter / colour_tex need a new render)

The TrueDepth variants of a scene (eval.tdsim_make) keep reading the ORIGINAL LiDAR scan's RGB and poses; to pair a re-finalized scan with a TrueDepth one use the variant dir as the
source scan of synth.truedepth_scan (its spec is looked up at <source>/../../specs, so symlink specs/ and raw/ next to var/ if needed).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from synth.finalize import finalize

VARIANTS: dict[str, list[str]] = {
    "lidar_v1": [],
    "lidar_rot05": ["rot"],
    "lidar_conf": ["conf"],
    "lidar_col": ["colour"],
    "lidar_meta": ["meta"],
    "lidar_v2post": ["rot", "conf", "colour", "meta"],
    "lidar_nodrift_scale": ["traj"],              # only the per-unit-time drift rescaling (a no-op at 24 frames up to the capture duration)
    "lidar_v2_norot": ["traj", "conf", "meta"],   # the bundle's finalize-time effects without the rotation scaling (attribution of the pose statistics)
}


def refinalize(gen: Path, sid: str, out: Path, flags: list[str], tag: str = "") -> dict:
    gen, out = Path(gen), Path(out)
    gt0 = json.loads((gen / "scans" / sid / "gt.json").read_text())
    prov = {k: v for k, v in (gt0.get("provenance") or {}).items() if k != "recipe"}
    prov["refinalize"] = {"variant": tag, "flags": flags, "source": str(gen / "scans" / sid)}
    out.parent.mkdir(parents=True, exist_ok=True)
    return finalize(gen / "specs" / sid, gen / "raw" / sid, out, seed=int(prov["seed"]), provenance=prov, pose_noise=gt0.get("pose_noise") is not None,
                    noise_profile=prov.get("noise_profile", "legacy"), recipe=flags)


def tree_hashes(d: Path, skip=("gt.json",)) -> dict[str, str]:
    out = {}
    for p in sorted(Path(d).rglob("*")):
        if p.is_file() and p.name not in skip:
            if p.suffix == ".npz":                    # zip headers carry timestamps: hash the arrays
                import numpy as np
                z = np.load(p, allow_pickle=True)
                h = hashlib.sha256()
                for key in sorted(z.files):
                    h.update(key.encode())
                    h.update(np.ascontiguousarray(z[key]).tobytes())
                out[str(p.relative_to(d))] = h.hexdigest()
            else:
                out[str(p.relative_to(d))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen")
    ap.add_argument("--scenes")
    ap.add_argument("--out")
    ap.add_argument("--variants", default="lidar_rot05")
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--check-identity", action="store_true", help="compare every output file (except gt.json) with the original scan")
    ap.add_argument("--list-variants", action="store_true")
    a = ap.parse_args()
    if a.list_variants:
        print("\n".join(f"{k}: {v}" for k, v in VARIANTS.items()))
        return
    gen, out = Path(a.gen), Path(a.out)
    ids = [s.strip() for s in open(a.scenes) if s.strip()]
    i, n = map(int, a.shard.split("/"))
    for k, sid in enumerate(ids):
        if k % n != i:
            continue
        for v in a.variants.split(","):
            if (out / v / sid / "gt.json").exists() and not a.check_identity:
                continue
            t = time.time()
            refinalize(gen, sid, out / v / sid, VARIANTS[v], v)
            msg = f"{sid} {v} {time.time() - t:.0f}s"
            if a.check_identity:
                h0, h1 = tree_hashes(gen / "scans" / sid), tree_hashes(out / v / sid)
                diff = sorted(f for f in set(h0) | set(h1) if h0.get(f) != h1.get(f))
                msg += f" files {len(h1)} differing {len(diff)} {diff[:5]}"
            print(msg, flush=True)


if __name__ == "__main__":
    main()
