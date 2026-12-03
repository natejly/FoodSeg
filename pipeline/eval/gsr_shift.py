"""gsrecon: scoring of the pre-declared sensor-shift check (docs/GS_RECON.md sec 10): arms B / G_phot / G_depth / P per sensor on the tdsim DEV scans, GT masks, raw pipeline volume.

    python -m eval.gsr_shift --runs $S/gsr/runs --geom $S/gsr/geom --sensors lidar,v3b_nom,v3b_low,v3b_high --out DIR [--boot N]

Runs: RUNS/shift_<sensor>_{ident,oracle_pose,phot_gsrc_p,depth_gsrc_p}/B/tdsim/<scene>.json; poses: GEOM/shift_<sensor>_{phot,depth}/<scene>.json (pose_init = the shipped poses = B, pose_final = the fit).
Per sensor and arm: median strict per-item APE [CI], median SIGNED error (items with a prediction) [CI], paired difference of medians vs B [CI], fraction of the B -> P gap closed [CI]
(median APE based, same scene resample for B, P and the arm); pose error (rigid mm / deg, median over scenes [CI]).  Scene-clustered bootstrap, seed 0.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ARMS = {"B": "ident", "G_phot": "phot_gsrc_p", "G_depth": "depth_gsrc_p", "P": "oracle_pose"}


def rows(d: Path, field: str = "volume_pipeline_ml") -> dict[str, dict[int, tuple[float, float]]]:
    from eval import honest_metric as HM
    out = {}
    for f in sorted(Path(d).glob("s*.json")):
        j = json.loads(f.read_text())
        if "error" in j or not j.get("gt_match"):
            continue
        g, _ = HM.scene_rows(j, f"tdsim:{f.stem}", field=field, pick="largest")
        out[f.stem] = {int(r["gid"]): (100.0 if r["missed"] else 100.0 * abs(r["est"] / r["vol"] - 1), float("nan") if r["missed"] else 100.0 * (r["est"] / r["vol"] - 1)) for r in g}
    return out


def _stack(d: dict, scenes: list[str], keys: dict[str, list[int]], which: int) -> list[np.ndarray]:
    return [np.array([d[s][k][which] for k in keys[s]], float) for s in scenes]


def score_sensor(runs: Path, sensor: str, B: int, arms=ARMS) -> dict:
    data = {a: rows(runs / f"shift_{sensor}_{d}" / "B" / "tdsim") for a, d in arms.items()}
    data = {a: v for a, v in data.items() if v}
    if "B" not in data or "P" not in data:
        return {"error": "B or P missing", "have": {a: len(v) for a, v in data.items()}}
    scenes = sorted(set.intersection(*[set(v) for v in data.values()]))
    keys = {s: sorted(set.intersection(*[set(v[s]) for v in data.values()])) for s in scenes}
    scenes = [s for s in scenes if keys[s]]
    ape = {a: _stack(v, scenes, keys, 0) for a, v in data.items()}
    sig = {a: _stack(v, scenes, keys, 1) for a, v in data.items()}
    rng = np.random.default_rng(0)
    draws = [rng.integers(0, len(scenes), len(scenes)) for _ in range(B)]
    med = lambda L, ix: float(np.median(np.concatenate([L[i] for i in ix])))
    meds = lambda L, ix: float(np.nanmedian(np.concatenate([L[i] for i in ix])))
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
    full = np.arange(len(scenes))
    out = {"n_scenes": len(scenes), "n_items": int(sum(len(x) for x in ape["B"])), "arms": {}}
    for a in data:
        r = {"ape": [med(ape[a], full)] + ci([med(ape[a], ix) for ix in draws]), "signed": [meds(sig[a], full)] + ci([meds(sig[a], ix) for ix in draws])}
        if a != "B":
            r["d_vs_B"] = [med(ape[a], full) - med(ape["B"], full)] + ci([med(ape[a], ix) - med(ape["B"], ix) for ix in draws])
            r["d_signed_vs_B"] = [meds(sig[a], full) - meds(sig["B"], full)] + ci([meds(sig[a], ix) - meds(sig["B"], ix) for ix in draws])
        if a in ("G_phot", "G_depth"):
            gap = lambda ix: (med(ape["B"], ix) - med(ape[a], ix)) / (med(ape["B"], ix) - med(ape["P"], ix)) if abs(med(ape["B"], ix) - med(ape["P"], ix)) > 1e-9 else np.nan
            g = [gap(ix) for ix in draws]
            r["gap_closed"] = [gap(full)] + ci([x for x in g if np.isfinite(x)])
        out["arms"][a] = r
    return out


def pose_summary(geom: Path, sensor: str, B: int) -> dict:
    out = {}
    for tag in ("phot", "depth"):
        fs = sorted((geom / f"shift_{sensor}_{tag}").glob("s*.json"))
        rs = [json.loads(f.read_text()) for f in fs if f.name != "opts.json"]
        if not rs:
            continue
        def bm(x):
            x = np.array(x, float)
            rng = np.random.default_rng(0)
            d = [np.median(x[rng.integers(0, len(x), len(x))]) for _ in range(B)]
            return [float(np.median(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]
        out[tag] = {"n": len(rs), "B_t_mm": bm([r["pose_init"]["rigid_t_med"] for r in rs]), "B_r_deg": bm([r["pose_init"]["rigid_r_med"] for r in rs]),
                    "fit_t_mm": bm([r["pose_final"]["rigid_t_med"] for r in rs]), "fit_r_deg": bm([r["pose_final"]["rigid_r_med"] for r in rs]),
                    "scale_vs_gt_abs_pct": bm([abs(r["drift_vs_gt_final"]["scale_pct"]) for r in rs]), "up_err_deg_init_final": [float(np.median([r["up_err_init_deg"] for r in rs])), float(np.median([r["up_err_final_deg"] for r in rs]))]}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--geom", type=Path, required=True)
    ap.add_argument("--sensors", default="lidar,v3b_nom,v3b_low,v3b_high")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=4000)
    a = ap.parse_args(argv)
    f = lambda t: f"{t[0]:.1f} [{t[1]:.1f}, {t[2]:.1f}]"
    res, L = {}, []
    names = {"lidar": "iphone_v2", "v3b_nom": "v3b nominal", "v3b_low": "v3b low", "v3b_high": "v3b high"}
    for s in a.sensors.split(","):
        r = score_sensor(a.runs, s, a.boot)
        pz = pose_summary(a.geom, s, a.boot)
        res[s] = {"volume": r, "pose": pz}
        L.append(f"### {names.get(s, s)}")
        if "error" in r:
            L.append(f"not scored: {r['error']} {r.get('have')}\n")
            continue
        L.append(f"{r['n_items']} items in {r['n_scenes']} scenes (common to all arms).\n")
        L.append("| arm | per-item APE | signed bias | paired vs B (APE) | paired vs B (signed) | share of B -> P gap closed |")
        L.append("|---|---|---|---|---|---|")
        for arm, v in r["arms"].items():
            L.append(f"| {arm} | {f(v['ape'])} | {f(v['signed'])} | {f(v['d_vs_B']) if 'd_vs_B' in v else ''} | {f(v['d_signed_vs_B']) if 'd_signed_vs_B' in v else ''} | "
                     f"{'' if 'gap_closed' not in v else '%.2f [%.2f, %.2f]' % tuple(v['gap_closed'])} |")
        for tag, p in pz.items():
            L.append(f"\npose ({'photometric + depth fit' if tag == 'phot' else 'depth-only fit'}, {p['n']} scenes, rigid vs GT, median [CI]): shipped (B) {f(p['B_t_mm'])} mm / {p['B_r_deg'][0]:.2f} deg -> fit {f(p['fit_t_mm'])} mm / {p['fit_r_deg'][0]:.2f} deg; "
                     f"|scale error vs GT| {p['scale_vs_gt_abs_pct'][0]:.2f} %; up error {p['up_err_deg_init_final'][0]:.2f} -> {p['up_err_deg_init_final'][1]:.2f} deg")
        L.append("")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "shift.json").write_text(json.dumps(res, indent=1))
    (a.out / "shift.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
