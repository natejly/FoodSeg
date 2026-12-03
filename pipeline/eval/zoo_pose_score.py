"""Aggregate eval.zoo_pose metrics: per method mean over scenes (95 % scene bootstrap) of camera-centre RMS error (mm) and rotation error (deg) vs the true poses.

    python -m eval.zoo_pose_score --root ROOT --methods vggt [--out OUT.md]
Rows: arkit (the exported drifting poses), model (Sim3-aligned to the ARKit centres; the usable output), model_gtfit (Sim3-aligned to the TRUE centres; oracle bound),
and the paired difference model - arkit.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def boot(v, B=5000):
    v = np.asarray(v, float)
    m = v[np.random.default_rng(0).integers(0, len(v), (B, len(v)))].mean(1)
    return f"{v.mean():.2f} [{np.quantile(m, .025):.2f}, {np.quantile(m, .975):.2f}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--methods", required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    L = ["| method | scenes | ARKit t_rms mm | model t_rms mm | model - ARKit (t) | ARKit rot deg | model rot deg | model - ARKit (rot) | oracle-fit t_rms mm | oracle-fit rot | s/scene | GPU GB |", "|" + "---|" * 12]
    for m in a.methods.split(","):
        js = [json.loads(f.read_text()) for f in sorted((a.root / m).glob("*/*/metrics.json"))]
        if not js:
            L.append(f"| {m} | 0 | not measured | | | | | | | | | |")
            continue
        g = lambda k, f: [j[k][f] for j in js]    # noqa: E731
        d = lambda f: [j["model"][f] - j["arkit"][f] for j in js]    # noqa: E731
        L.append(f"| {m} | {len(js)} | {boot(g('arkit','t_rms_mm'))} | {boot(g('model','t_rms_mm'))} | {boot(d('t_rms_mm'))} | {boot(g('arkit','rot_deg'))} | {boot(g('model','rot_deg'))} | {boot(d('rot_deg'))} | {boot(g('model_gtfit','t_rms_mm'))} | {boot(g('model_gtfit','rot_deg'))} | {np.mean([j['seconds'] for j in js]):.1f} | {max(j['gpu_mem_gb'] for j in js):.1f} |")
    t = "\n".join(L)
    print(t)
    if a.out:
        a.out.write_text(t + "\n")


if __name__ == "__main__":
    main()
