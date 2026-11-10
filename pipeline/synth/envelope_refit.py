"""Refit the envelope / true-volume ratio on synthetic scans (per shape kind and global) against the fixed 1.28.

    python -m synth.envelope_refit ../data/synth/hard/scans [--split splits.json --on train]

Reads gt.json `envelope_ratio` (= volume_envelope_ml / volume_ml, GT surface samples). `weighted` = sum envelope /
sum volume (what a total-volume correction needs); `median` is per item. Compare with CURRENT = 1.28.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

CURRENT = 1.28


def refit(scans: list[Path]) -> dict:
    g = defaultdict(list)
    for s in scans:
        gt = json.loads((s / "gt.json").read_text())
        for it in gt["items"]:
            if it.get("volume_envelope_ml") and it.get("volume_ml") and not it["off_container"]:
                for k in ("all", (it.get("shape") or {}).get("kind", "v0"), "on_" + gt["container"]["kind"]):
                    g[k].append((it["volume_envelope_ml"], it["volume_ml"]))
    out = {}
    for k, v in sorted(g.items()):
        e, t = np.array(v).T
        out[k] = {"n": len(v), "weighted": float(e.sum() / t.sum()), "median": float(np.median(e / t)),
                  "vs_current_pct": float(100 * (e.sum() / t.sum() / CURRENT - 1))}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans")
    ap.add_argument("--split", default=None, help="splits.json: fit only on the scans of --on")
    ap.add_argument("--on", default="train")
    args = ap.parse_args()
    scans = sorted(p for p in Path(args.scans).iterdir() if (p / "gt.json").exists())
    if args.split:
        keep = set(json.loads(Path(args.split).read_text())[args.on])
        scans = [p for p in scans if p.name in keep]
    for k, r in refit(scans).items():
        print(f"{k:<12} n={r['n']:<5} weighted {r['weighted']:.3f}  median {r['median']:.3f}  "
              f"({r['vs_current_pct']:+.1f} % vs {CURRENT})")


if __name__ == "__main__":
    main()
