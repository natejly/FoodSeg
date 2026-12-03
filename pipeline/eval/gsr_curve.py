"""gsrecon: frame-count curve on the dense tdsim scenes (nested 12 / 24 / 48 / 96 frame subsets, rescaled-drift poses, GT masks): per-item strict volume APE of the adopted pipeline (B) vs a gsr arm.

    python -m eval.gsr_curve --base-fmt 'RUNS/lidar_n{n}_resc_gt/tdsim' --arm-fmt 'RUNS2/curve_n{n}_ARM/B/tdsim' --arm-label ARM --ns 12,24,48,96 --out DIR [--boot N]

Both formats name directories of eval.volseg_run-style result jsons (`<scene>.json`).  Rows: one per scored GT item (a missed item = 100 %), raw pipeline volume (`volume_pipeline_ml`).
Medians with scene-clustered bootstrap CI, paired difference of medians (arm - B) on the same (scene, item) rows.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def rows(d: Path, field: str = "volume_pipeline_ml") -> dict[str, np.ndarray]:
    from eval import honest_metric as HM
    out = {}
    for f in sorted(Path(d).glob("s*.json")):
        j = json.loads(f.read_text())
        if "error" in j or not j.get("gt_match"):
            continue
        g, _ = HM.scene_rows(j, f"tdsim:{f.stem}", field=field, pick="largest")
        out[f.stem] = {int(r["gid"]): (100.0 if r["missed"] else 100.0 * abs(r["est"] / r["vol"] - 1)) for r in g}
    return out


def boot(b: dict, a: dict, B: int, seed: int = 0):
    sc = sorted(set(a) & set(b))
    keys = {s: sorted(set(a[s]) & set(b[s])) for s in sc}
    sc = [s for s in sc if keys[s]]
    A = [np.array([a[s][k] for k in keys[s]]) for s in sc]
    Bv = [np.array([b[s][k] for k in keys[s]]) for s in sc]
    rng = np.random.default_rng(seed)
    med_a, med_b, dd = [], [], []
    for _ in range(B):
        ix = rng.integers(0, len(sc), len(sc))
        xa, xb = np.concatenate([A[i] for i in ix]), np.concatenate([Bv[i] for i in ix])
        med_a.append(np.median(xa)), med_b.append(np.median(xb)), dd.append(np.median(xa) - np.median(xb))
    ci = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
    xa, xb = np.concatenate(A), np.concatenate(Bv)
    return {"n_scenes": len(sc), "n_items": int(len(xa)), "arm": [float(np.median(xa)), *ci(med_a)], "base": [float(np.median(xb)), *ci(med_b)], "delta": [float(np.median(xa) - np.median(xb)), *ci(dd)]}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-fmt", required=True)
    ap.add_argument("--arm-fmt", action="append", required=True, help="LABEL=format with {n}")
    ap.add_argument("--ns", default="12,24,48,96")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=4000)
    a = ap.parse_args(argv)
    res = {}
    L = ["| frames | arm | items / scenes | B (adopted) | arm | d vs B |", "|---|---|---|---|---|---|"]
    f = lambda t: f"{t[0]:.1f} [{t[1]:.1f}, {t[2]:.1f}]"
    for n in [int(x) for x in a.ns.split(",")]:
        b = rows(Path(a.base_fmt.format(n=n)))
        for spec in a.arm_fmt:
            lab, fmt = spec.split("=", 1)
            d = Path(fmt.format(n=n))
            if not d.exists():
                continue
            r = boot(b, rows(d), a.boot)
            res[f"{lab}_n{n}"] = r
            L.append(f"| {n} | {lab} | {r['n_items']} / {r['n_scenes']} | {f(r['base'])} | {f(r['arm'])} | {f(r['delta'])} |")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "curve.json").write_text(json.dumps(res, indent=1))
    (a.out / "curve.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
