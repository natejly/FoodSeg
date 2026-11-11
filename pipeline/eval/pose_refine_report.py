"""Tables for the pose-refinement study (NV-3D drifted).

    python -m eval.pose_refine_report ROOT GT_DIR --vol base,r0,... [--pose p0,feat] [--ref base]

ROOT/vol/<cfg>/A/orbit/<key>.json (run_meal results, mf3d_e2e_run A), ROOT/pose/<cfg>/<key>.json (eval.pose_refine_nv3d).
GT_DIR/<key>.json holds vol_gt / truth_src (results/nv3d/e2e/raw/gt). Split: dev if crc32(key) % 2 == 0 (fixed), else test.
Volume: median APE, median signed %, paired bootstrap 95 % CI of the change in median APE vs --ref (10k resamples, seed 0), tails.
"""
from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path

import numpy as np


def split(k):
    return "dev" if zlib.crc32(k.encode()) % 2 == 0 else "test"


def boot(a, b, n=10000):
    rng = np.random.default_rng(0)
    a, b = np.asarray(a), np.asarray(b)
    ix = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return np.median(b) - np.median(a), *np.percentile(d, [2.5, 97.5])


def load_vol(root, cfg, gt):
    out = {}
    for k, g in gt.items():
        p = root / "vol" / cfg / "A/orbit" / f"{k}.json"
        if not p.exists():
            continue
        j = json.loads(p.read_text())
        if "error" in j:
            continue
        r = j["result"]
        out[k] = (100 * (r["totals"]["volume_ml"] - g["vol_gt"]) / g["vol_gt"], r["support"].get("pose_correct", {}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("gt", type=Path)
    ap.add_argument("--vol", default="")
    ap.add_argument("--pose", default="")
    ap.add_argument("--ref", default="base")
    a = ap.parse_args()
    gt = {}
    for f in sorted(a.gt.glob("*.json")):
        g = json.loads(f.read_text())
        if g["truth_src"] != "ref":
            gt[f.stem] = g
    out = []
    for cfg in [c for c in a.pose.split(",") if c]:
        rows = {}
        for f in (a.root / "pose" / cfg).glob("*.json"):
            j = json.loads(f.read_text())
            if j["key"] in gt:
                rows[j["key"]] = j
        out.append(f"\n### pose error: {cfg}\n| split | n | accepted | cam mm med / p90 before -> after | scene-pt mm med / p90 before -> after | rot deg med before -> after | relative scene-pt (RMS about the scan mean, mm) med / p90 before -> after | relative vertical / horizontal med before -> after |\n|---|---|---|---|---|---|---|---|")
        for sp in ("dev", "test", "all"):
            R = [j for k, j in rows.items() if sp == "all" or j["split"] == sp]
            if not R:
                continue
            acc = np.mean([j["info"].get("mode") in ("refine", "feature") for j in R])
            f = lambda key: np.concatenate([j[key] for j in R])    # noqa: E731
            q = lambda x: f"{np.median(x):.1f} / {np.percentile(x, 90):.1f}"    # noqa: E731
            def rel(key, ax=slice(None)):
                return np.array([np.sqrt(((np.array(j[key])[:, ax] - np.array(j[key])[:, ax].mean(0)) ** 2).sum(1).mean()) for j in R if key in j])
            has = "ev0" in R[0]
            r0_, r1_ = (rel("ev0"), rel("ev1")) if has else (np.zeros(1), np.zeros(1))
            v0_, v1_ = (rel("ev0", [1]), rel("ev1", [1])) if has else (np.zeros(1), np.zeros(1))
            h0_, h1_ = (rel("ev0", [0, 2]), rel("ev1", [0, 2])) if has else (np.zeros(1), np.zeros(1))
            out.append(f"| {sp} | {len(R)} | {100 * acc:.0f}% | {q(f('e0'))} -> {q(f('e1'))} | {q(f('p0'))} -> {q(f('p1'))} | {np.median(f('r0')):.2f} -> {np.median(f('r1')):.2f} | {q(r0_)} -> {q(r1_)} | {np.median(v0_):.1f} / {np.median(h0_):.1f} -> {np.median(v1_):.1f} / {np.median(h1_):.1f} |")
    vols = {c: load_vol(a.root, c, gt) for c in a.vol.split(",") if c}
    if vols:
        ref = vols[a.ref]
        for sp in ("dev", "test", "all"):
            keys0 = [k for k in ref if sp == "all" or split(k) == sp]
            out.append(f"\n### volume, split {sp}\n| cfg | n | accepted | median APE | median signed | mean APE | <5% | >20% | >50% | d median APE vs {a.ref} [95% CI] |\n|---|---|---|---|---|---|---|---|---|---|")
            for c, v in vols.items():
                ks = [k for k in keys0 if k in v]
                if not ks:
                    continue
                e = np.array([v[k][0] for k in ks]); ape = abs(e)
                acc = np.mean([(v[k][1].get("refine", {}).get("mode") == "refine") or v[k][1].get("mode") == "feature" for k in ks])
                d = "-" if c == a.ref else "%+.2f [%+.2f, %+.2f]" % boot([abs(ref[k][0]) for k in ks], ape)
                out.append(f"| {c} | {len(ks)} | {100 * acc:.0f}% | {np.median(ape):.2f} | {np.median(e):+.2f} | {ape.mean():.2f} | {100 * np.mean(ape < 5):.0f}% | {100 * np.mean(ape > 20):.0f}% | {100 * np.mean(ape > 50):.0f}% | {d} |")
    print("\n".join(out))


if __name__ == "__main__":
    main()
