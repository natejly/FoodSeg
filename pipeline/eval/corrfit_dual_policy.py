"""corrfit follow-up 2 (docs/CORRECTION_REFIT.md section F): policy x sensor table.

    python corrfit_dual_policy.py --fit-items dual_gt_items.csv --sensor iphone_v2=items.csv [--sensor ...] --dev-scenes scenes_dev.txt --out DIR [--real-runs DIR --real-truth demo_truth.json] [--tau 2.0] [--B 2000]

Policies (fitted, if at all, on the nightgen iphone_v2 TRAIN+VAL GT-mask table --fit-items; nothing is fitted on the sensor scenes):
  stock (the stock gate), carve (forced carve for every item), plane (plane closing with the underside correction for every item), bias (global bias of the stock volume),
  small_gbm_nolabel (the 18 physical features, no kind / dish), gate_tau (carve iff the stock gate is on and the scene's depth-noise estimate sigma <= tau, else plane closing).
Per sensor and split (DEV = --dev-scenes, TEST = the rest, report-only): mean / median per-item APE, signed mean / median, paired delta vs stock, scene-clustered bootstrap.
Decision rule (pre-declared): minimax = smallest worst-case DEV median APE across sensors, policies within 0.3 pp ranked by fewer fitted parameters; plus the best policy under the sensor whose
median per-scene sigma is closest (log ratio) to the real scans' geometric-mean sigma.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_dual_fit as D  # noqa: E402
import corrfit_dual_study as S  # noqa: E402

POLICIES = ["stock", "carve", "plane", "bias", "small_gbm_nolabel", "gate_tau"]
N_PARAMS = {"stock": 0, "carve": 0, "plane": 0, "gate_tau": 1, "bias": 1, "small_gbm_nolabel": 99}
TIE = 0.3


def policy_yhats(fit: pd.DataFrame, df: pd.DataFrame, tau: float) -> dict:
    stock = np.log(np.maximum(df["geom_vol_ml"].to_numpy(float), 1.0))
    lc = df["f_dual_log_vc"].to_numpy(float)
    lp = df["f_dual_log_vp"].to_numpy(float)
    lc = np.where(np.isfinite(lc), lc, stock)
    lp = np.where(np.isfinite(lp), lp, stock)
    use_carve = (df["dual_path_plane"].to_numpy(float) < 0.5) & (df["dual_sigma_mm"].to_numpy(float) <= tau)
    y = {"stock": np.zeros(len(df)), "carve": lc - stock, "plane": lp - stock,
         "gate_tau": np.where(use_carve, lc, lp) - stock}
    y["bias"] = D.fit_predict("bias_global", fit, df)
    y["small_gbm_nolabel"] = D.fit_predict("small_gbm:none", fit, df)
    return y


def minimax(cells: dict, sensors: list[str]) -> dict:
    worst = {p: max(cells[(p, s)]["median"] for s in sensors) for p in POLICIES}
    best = min(worst.values())
    cand = [p for p in POLICIES if worst[p] <= best + TIE]
    pick = min(cand, key=lambda p: (N_PARAMS[p], worst[p]))
    return {"worst_case_median": worst, "within_tie": cand, "recommended": pick}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fit-items", required=True)
    ap.add_argument("--sensor", action="append", required=True, help="NAME=items.csv (corrfit_dual_collect output of a tdsim sensor arm)")
    ap.add_argument("--dev-scenes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--real-sigma", type=float, default=None, help="geometric-mean sigma (mm) of the real scans (all frames)")
    ap.add_argument("--tau", type=float, default=2.0)
    ap.add_argument("--B", type=int, default=2000)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fit = S.trval(S.load(a.fit_items))
    dev = set(Path(a.dev_scenes).read_text().split())
    res: dict = {"tau": a.tau, "fit_items": int(len(fit)), "sensors": {}}
    cells: dict = {}
    sig = {}
    md = ["# corrfit follow-up: policy x sensor table (GT masks, oracle names; policies fitted on nightgen iphone_v2 TRAIN+VAL only)", ""]
    sensors = []
    for spec in a.sensor:
        name, path = spec.split("=", 1)
        sensors.append(name)
        df = S.load(path)
        sc = df.drop_duplicates("scene")
        sig[name] = {"all": sc["dual_sigma_mm"].to_numpy(float), "dev": sc[sc["scene"].isin(dev)]["dual_sigma_mm"].to_numpy(float)}
        yh = policy_yhats(fit, df, a.tau)
        res["sensors"][name] = {}
        for split, m in (("dev", df["scene"].isin(dev).to_numpy()), ("test", ~df["scene"].isin(dev).to_numpy())):
            sub = df[m].reset_index(drop=True)
            if not len(sub):
                continue
            st = D.cluster_stats(sub, {p: yh[p][m] for p in POLICIES}, cluster="scene", refs=(), pairs=[(p, "stock") for p in POLICIES if p != "stock"], B=a.B)
            res["sensors"][name][split] = st
            for p in POLICIES:
                e = st["models"][p]
                cells[(split, p, name)] = {"mean": e["mean"], "median": e["median"], "signed_mean": e["signed_mean"], "signed_median": e["signed_median"]}
        res["sensors"][name]["n_dev"] = int(df["scene"].isin(dev).sum())
    # tables
    for split in ("dev", "test"):
        for stat, title in (("median", "median per-item APE %"), ("mean", "mean per-item APE %"), ("signed_median", "signed median %"), ("signed_mean", "signed mean %")):
            L = [f"### {split.upper()}{' (report-only)' if split == 'test' else ''}: {title}", "", "| policy | " + " | ".join(sensors) + " |", "|---|" + "---|" * len(sensors)]
            for p in POLICIES:
                row = []
                for s in sensors:
                    st = res["sensors"][s].get(split)
                    if st is None:
                        row.append("")
                        continue
                    e = st["models"][p]
                    if stat in ("median", "mean"):
                        lo, hi = e[f"{stat}_ci"]
                        row.append(f"{e[stat]:.1f} [{lo:.1f}, {hi:.1f}]")
                    else:
                        row.append(f"{e[stat]:+.1f}")
                L.append(f"| {p} | " + " | ".join(row) + " |")
            md.append("\n".join(L))
        L = [f"### {split.upper()}: paired delta vs stock (mean per-item difference pp [scene CI]; difference of medians in brackets after |)", "", "| policy | " + " | ".join(sensors) + " |", "|---|" + "---|" * len(sensors)]
        for p in POLICIES[1:]:
            row = []
            for s in sensors:
                st = res["sensors"][s].get(split)
                pr = st["pairs"].get(f"{p} - stock") if st else None
                row.append("" if pr is None else f"{pr['mean']:+.2f} [{pr['mean_ci'][0]:+.2f}, {pr['mean_ci'][1]:+.2f}] | med {pr['median']:+.2f} [{pr['median_ci'][0]:+.2f}, {pr['median_ci'][1]:+.2f}]")
            L.append(f"| {p} | " + " | ".join(row) + " |")
        md.append("\n".join(L))
    dev_cells = {(p, s): cells[("dev", p, s)] for p in POLICIES for s in sensors if ("dev", p, s) in cells}
    res["minimax_dev"] = minimax(dev_cells, sensors)
    md.append("### Decision rule (DEV, pre-declared)\n\nWorst-case DEV median APE across sensors: " + json.dumps({k: round(v, 2) for k, v in res["minimax_dev"]["worst_case_median"].items()}) + f"\n\nWithin {TIE} pp of the best: {res['minimax_dev']['within_tie']}; **minimax recommendation: {res['minimax_dev']['recommended']}**")
    # gate statistic distribution + sensor match
    L = ["### Gate statistic: per-scene depth-noise estimate sigma (mm) of the stock gate (limit 12 mm)", "", "| sensor | scenes (DEV / all) | sigma p10 / p50 / p90 (DEV) | share sigma > 12 mm (DEV) | share sigma <= 2 mm (DEV) |", "|---|---|---|---|---|"]
    for s in sensors:
        d = sig[s]["dev"]
        L.append(f"| {s} | {len(d)} / {len(sig[s]['all'])} | {np.nanpercentile(d, 10):.2f} / {np.nanmedian(d):.2f} / {np.nanpercentile(d, 90):.2f} | {np.mean(d > 12):.2f} | {np.mean(d <= a.tau):.2f} |")
    md.append("\n".join(L))
    if a.real_sigma:
        dist = {s: abs(np.log(np.nanmedian(sig[s]["dev"]) / a.real_sigma)) for s in sensors}
        best = min(dist, key=dist.get)
        res["sensor_match"] = {"real_sigma_mm": a.real_sigma, "abs_log_ratio": dist, "best": best}
        pol = {p: cells[("dev", p, best)]["median"] for p in POLICIES}
        res["best_policy_under_match"] = {"sensor": best, "median_by_policy": pol, "best": min(pol, key=pol.get)}
        md.append(f"Real sigma (geometric mean of the two real scans, all frames) = {a.real_sigma:.2f} mm; |log(sigma_sim / sigma_real)| per sensor: {json.dumps({k: round(v, 2) for k, v in dist.items()})}; best-matching sensor **{best}**; "
                  f"DEV median APE by policy there: {json.dumps({k: round(v, 1) for k, v in pol.items()})}; best policy {res['best_policy_under_match']['best']}.")
    (out / "policy.json").write_text(json.dumps(res, indent=1, default=float))
    (out / "policy.md").write_text("\n\n".join(md))
    print("\n\n".join(md[-4:]))


if __name__ == "__main__":
    main()
