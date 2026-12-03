"""Tables of the synthetic transfer study (docs/VOLE_MVS.md section 4): pose, depth and volume by frame count, scene-clustered bootstrap CIs.

    python -m eval.mvsgeo_report --runs RUNS_A --eval EVAL_A --sfm SFM_A --out OUT_DIR [--boot 10000]

Reads RUNS/<arm>_lidar_n<N>_resc/tdsim/<scene>.json (eval.mvsgeo_run), EVAL/{pose,depth}_lidar_n<N>_resc_<scene>.json (eval.mvsgeo_eval) and SFM/lidar_n<N>_resc/<scene>/result.json
(feature / match counts, registration, runtimes).  Medians over scenes of per-scene values; CI = bootstrap over scenes.  Volume rows: strict per-item median APE over all items,
paired difference against `base` on identical (scene, item) rows (eval.tdsim_score).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

NS = (12, 24, 48, 96)


def boot(vals, B, seed=0):
    v = np.array([x for x in vals if x is not None and np.isfinite(x)], float)
    if len(v) == 0:
        return None
    rng = np.random.default_rng(seed)
    m = [np.median(v[rng.integers(0, len(v), len(v))]) for _ in range(B)]
    return float(np.median(v)), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), len(v)


def f(t, d=2):
    return "n/a" if t is None else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}] (n={t[3]})"


def load(p: Path):
    return json.loads(p.read_text()) if p.exists() else None


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--eval", type=Path, required=True)
    ap.add_argument("--sfm", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    from eval import tdsim_score as TS
    L: list[str] = []
    res: dict = {}
    for N in NS:
        var = f"lidar_n{N}_resc"
        poses = [json.loads(p.read_text()) for p in sorted(a.eval.glob(f"pose_{var}_*.json"))]
        depths = [json.loads(p.read_text()) for p in sorted(a.eval.glob(f"depth_{var}_*.json"))]
        sfm = [load(p / "result.json") for p in sorted((a.sfm / var).glob("s*")) if (p / "result.json").exists()]
        arms = sorted({d.name[: -len(var) - 1] for d in a.runs.glob(f"*_{var}") if d.is_dir()})
        if not (poses or depths or arms or sfm):
            continue
        L += [f"## N = {N} views", ""]
        if sfm:
            db = [s["db"] for s in sfm]
            L += [f"SfM facts ({len(sfm)} scenes): keypoints per image median {np.median([d['kp_mean'] for d in db]):.0f}; verified pairs {np.median([d['pairs_verified'] / max(d['pairs_possible'], 1) for d in db]):.2f} of possible; "
                  f"inlier matches per verified pair median {np.median([d['inliers_median'] for d in db]):.0f}; registered (free) {np.median([s['models'].get('free', {}).get('n_registered', np.nan) for s in sfm]):.0f} of {N}; "
                  f"MVS valid fraction of the RGB grid {np.nanmedian([s.get('mvs', {}).get('free', {}).get('valid_frac_mean', np.nan) for s in sfm]):.2f}; "
                  f"PatchMatch seconds {np.nanmedian([s['times'].get('mvs_free_patchmatch', np.nan) for s in sfm]):.0f}, whole SfM+MVS {np.nanmedian([sum(v for v in s['times'].values()) for s in sfm]):.0f} s per scan", ""]
        if poses:
            names = sorted({k for p in poses for k, v in p.items() if isinstance(v, dict) and "n_registered" in v})
            L += ["| pose set | rigid t mm | rigid rot deg | up error deg | scale vs GT | plane offset mm (abs) | gravity fallback fired |", "|---|---|---|---|---|---|---|"]
            for nm in names:
                g = lambda k: [p[nm].get(k) for p in poses if nm in p]                                  # noqa: E731
                off = [abs(p[nm]["plane"]["offset_mm"]) for p in poses if nm in p and "plane" in p[nm]]
                fb = [p[nm]["plane"]["gravity_fallback"] for p in poses if nm in p and "plane" in p[nm]]
                L.append(f"| {nm} | {f(boot(g('rigid_t_med'), a.boot))} | {f(boot(g('rigid_r_med'), a.boot), 3)} | {f(boot(g('up_err_pose_deg'), a.boot))} | {f(boot(g('scale_vs_gt'), a.boot), 4)} | "
                         f"{f(boot(off, a.boot))} | {sum(fb)}/{len(fb)} |")
            L.append("")
        if depths:
            kinds = [k for k in depths[0] if isinstance(depths[0][k], dict) and "all" in depths[0][k]]
            L += ["| depth source | completeness all | median abs err mm: all | item | container | table | depth edge | completeness item |", "|---|---|---|---|---|---|---|---|"]
            for k in kinds:
                gg = lambda reg, fld: boot([d[k][reg][fld] for d in depths if k in d and reg in d[k]], a.boot)          # noqa: E731
                L.append(f"| {k} | {f(gg('all', 'completeness'))} | {f(gg('all', 'med_abs_mm'))} | {f(gg('item', 'med_abs_mm'))} | {f(gg('container', 'med_abs_mm'))} | {f(gg('table', 'med_abs_mm'))} | "
                         f"{f(gg('edge', 'med_abs_mm'))} | {f(gg('item', 'completeness'))} |")
            L.append("")
        if arms:
            L += ["| volume arm | scenes / items | strict per-item median APE % | missed % | paired delta vs base (median of differences) | paired delta mean |", "|---|---|---|---|---|---|"]
            base = TS.rows_from_runs(a.runs, f"base_{var}", "tdsim")[0] if "base" in arms else None
            for arm in arms:
                rows, dish = TS.rows_from_runs(a.runs, f"{arm}_{var}", "tdsim")
                if not rows:
                    continue
                st = TS.arm_stats(rows, dish, a.boot)
                pd = TS.paired(rows, base, a.boot) if base and arm != "base" else None
                L.append(f"| {arm} | {st['n_scenes']} / {st['n_items']} | {TS.fmt(st['strict_median_ape'])} | {st['missed_pct']:.1f} | "
                         f"{('%+.1f [%+.1f, %+.1f]' % pd['delta_median']) if pd and pd.get('n') else '-'} | {('%+.1f [%+.1f, %+.1f]' % pd['delta_mean']) if pd and pd.get('n') else '-'} |")
                res.setdefault(str(N), {})[arm] = {"stats": st, "paired_vs_base": pd}
            L.append("")
    (a.out / "report.md").write_text("\n".join(L) + "\n")
    (a.out / "report.json").write_text(json.dumps(res, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
