"""Re-render already generated scenes with LOW-ELEVATION cameras (capture-change experiment).

    python -m synth_learn.lowelev --src MAIN/train --out LOW/train --sids s002000,s002001 [--el 12 28] [--spp 64]

For each scene the settled spec (specs/<sid>/spec.json + meshes; MPM physics is NOT re-run, items are
byte-identical, so GT volumes / masks / asset ids equal the source scene) is copied, every camera keeps its azimuth,
distance, roll and the dish focus point but gets a new elevation U(el0, el1) degrees (default 12-28; the main set
uses a 36-62 deg ring plus 15 % near-overhead frames), then rendered with synth/render.py and finalized exactly as in
synth.batch (same lidar / drift simulation, seed = src seed + 1000 so the sensor noise draw differs from the source).
Same file layout as the main set: LOW/<fold>/scans/<sid>/. Restartable (skips scans/<sid>/gt.json).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np

from synth.batch import RENDER, _run_render_cmd
from synth.finalize import finalize
from synth.spec import look_at


def low_poses(spec: dict, rng: np.random.Generator, el_deg: tuple[float, float]) -> list[list[list[float]]]:
    focus = np.array(spec["camera"]["dof"]["focus"], float)
    out = []
    for T in spec["camera"]["c2w"]:
        T = np.array(T)
        rel = T[:3, 3] - focus
        d, az = float(np.linalg.norm(rel)), float(np.arctan2(rel[1], rel[0]))
        el = np.deg2rad(rng.uniform(*el_deg))
        eye = focus + d * np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])
        out.append(look_at(eye, focus + rng.normal(0, 0.006, 3) * [1, 1, 0.3], roll=np.deg2rad(rng.normal(0, 3))).tolist())
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="main fold root (has specs/ and scans/)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sids", required=True, help="comma list of scene ids, or @file")
    ap.add_argument("--el", type=float, nargs=2, default=[12, 28])
    ap.add_argument("--spp", type=int, default=64)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--blender", required=True)
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    sids = Path(a.sids[1:]).read_text().split() if a.sids.startswith("@") else a.sids.split(",")
    bproc = Path(sys.executable).with_name("blenderproc")
    for sid in sids:
        odir, sdir, rdir = out / "scans" / sid, out / "specs" / sid, out / "raw" / sid
        if (odir / "gt.json").exists():
            continue
        t0 = time.time()
        shutil.rmtree(sdir, ignore_errors=True)
        shutil.copytree(src / "specs" / sid, sdir)
        spec = json.loads((sdir / "spec.json").read_text())
        rng = np.random.default_rng([a.seed, int(sid[1:]), 77])
        spec["camera"]["c2w"] = low_poses(spec, rng, tuple(a.el))
        (sdir / "spec.json").write_text(json.dumps(spec, indent=1))
        shutil.rmtree(rdir, ignore_errors=True)
        cmd = [str(bproc), "run", "--custom-blender-path", a.blender, str(RENDER), str(sdir / "spec.json"),
               str(rdir), "--spp", str(a.spp), "--amodal", "--amodal-every", "3"]
        rc, log, to = _run_render_cmd(cmd, 1800.0)
        if rc != 0 or not (rdir / "render_meta.json").exists():
            print(f"{sid}: render failed rc={rc} timeout={to}\n{log[-1500:]}", flush=True)
            continue
        prov = {"seed": a.seed + 1000, "scene_index": int(sid[1:]), "variant": "low_elevation", "el_deg": a.el,
                "source_root": str(src)}
        gt = finalize(sdir, rdir, odir, seed=a.seed + 1000, provenance=prov)
        shutil.rmtree(rdir, ignore_errors=True)
        print(f"{sid}: low-elev {len(gt['items'])} items, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
