"""madima track step D: tables of the single-view volume evaluation (docs/MADIMA23.md section 7).  Metric and statistics as pre-declared in section 6.4.

    python -I -m eval.madima_volume_report --items-private CSV --out ../results/madima/volume/report_<tag>.md [--gate GATE.csv] [--twin-private CSV]

Meal-clustered bootstrap (resample meals with replacement, 2000 draws, seed 0, percentile 95 % interval) for every median / mean; paired PC - ENV differences resampled on the same meals.  Items whose
estimate is NaN (ring too small / fewer than 50 points above the plane) are counted as failures in every table, never dropped silently.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

N_BOOT, SEED = 2000, 0


def boot_ci(df: pd.DataFrame, fn, n_boot: int = N_BOOT, seed: int = SEED):
    """(point estimate, lo, hi) of fn(df) with meal-clustered resampling."""
    meals = df["meal"].unique()
    if len(meals) < 2:
        return fn(df), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    groups = {m: df[df["meal"] == m] for m in meals}
    vals = []
    for _ in range(n_boot):
        pick = rng.choice(meals, len(meals), replace=True)
        vals.append(fn(pd.concat([groups[m] for m in pick])))
    v = np.array(vals, float)
    return fn(df), float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))


def fmt_ci(t, nd=1):
    p, lo, hi = t
    return f"{p:+.{nd}f} [{lo:+.{nd}f}, {hi:+.{nd}f}]" if np.isfinite(lo) else f"{p:+.{nd}f}"


def fmt_pos(t, nd=1):
    p, lo, hi = t
    return f"{p:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]" if np.isfinite(lo) else f"{p:.{nd}f}"


def strata(df: pd.DataFrame) -> list[tuple[str, pd.DataFrame]]:
    return [("all 20 meals", df), ("plastic", df[df.group == "plastic"]), ("real food", df[df.group == "real"]),
            ("confirmation half (Meal05-09, 15-19)", df[df.half == "confirm"]), ("debug half (Meal00-04, 10-14)", df[df.half == "debug"]),
            ("confirmation half, plastic", df[(df.half == "confirm") & (df.group == "plastic")]), ("confirmation half, real food", df[(df.half == "confirm") & (df.group == "real")]),
            ("capture 40 cm", df[df.dist == 40]), ("capture 60 cm", df[df.dist == 60]), ("without the 2 ambiguous-truth items", df[df.ambiguous_truth == 0])]


def table_estimators(df: pd.DataFrame, cols: dict[str, str]) -> str:
    L = ["| stratum | estimator | n items (failed) / meals | median signed % [95 % CI] | mean signed % | median APE % [95 % CI] | mean APE % |", "|---|---|---|---|---|---|---|"]
    for name, sub in strata(df):
        for lab, col in cols.items():
            s = sub.copy()
            s["err"] = 100 * (s[col] / s["truth_ml"] - 1)
            s["ape"] = s["err"].abs()
            ok = s[np.isfinite(s["err"])]
            if not len(ok):
                continue
            L.append(f"| {name} | {lab} | {len(ok)} ({len(s) - len(ok)}) / {ok['meal'].nunique()} | {fmt_ci(boot_ci(ok, lambda d: d['err'].median()))} | {ok['err'].mean():+.1f} | "
                     f"{fmt_pos(boot_ci(ok, lambda d: d['ape'].median()))} | {ok['ape'].mean():.1f} |")
    return "\n".join(L)


def table_paired(df: pd.DataFrame, a: str = "pc_ml", b: str = "env_ml") -> str:
    L = [f"| stratum | n pairs / meals | median APE({a[:-3].upper()}) - APE({b[:-3].upper()}) [95 % CI] | mean | difference of medians of APE [CI] | median signed(PC) - signed(ENV) | share where PC is closer |", "|---|---|---|---|---|---|---|"]
    for name, sub in strata(df):
        s = sub.copy()
        s["ea"] = 100 * (s[a] / s["truth_ml"] - 1)
        s["eb"] = 100 * (s[b] / s["truth_ml"] - 1)
        s = s[np.isfinite(s["ea"]) & np.isfinite(s["eb"])]
        if len(s) < 3:
            continue
        s["dape"] = s["ea"].abs() - s["eb"].abs()
        s["dsig"] = s["ea"] - s["eb"]
        L.append(f"| {name} | {len(s)} / {s['meal'].nunique()} | {fmt_ci(boot_ci(s, lambda d: d['dape'].median()))} | {s['dape'].mean():+.1f} | "
                 f"{fmt_ci(boot_ci(s, lambda d: d['ea'].abs().median() - d['eb'].abs().median()))} | {s['dsig'].median():+.1f} | {(s['dape'] < 0).mean():.2f} |")
    return "\n".join(L)


def table_kind(df: pd.DataFrame) -> str:
    L = ["| kind (foodscan.density_table.infer_kind of the truth name) | n items | median signed % ENV / PC | median APE % ENV / PC |", "|---|---|---|---|"]
    for k, sub in df.groupby("kind"):
        ee, pe = 100 * (sub["env_ml"] / sub["truth_ml"] - 1), 100 * (sub["pc_ml"] / sub["truth_ml"] - 1)
        L.append(f"| {k} | {int(np.isfinite(ee).sum())} | {np.nanmedian(ee):+.1f} / {np.nanmedian(pe):+.1f} | {np.nanmedian(ee.abs()):.1f} / {np.nanmedian(pe.abs()):.1f} |")
    return "\n".join(L)


def table_gate(g: pd.DataFrame, ref_note: str = "") -> str:
    s = g["sigma_mm"].astype(float)
    L = ["| views | n | sigma p10 / p50 / p90 (mm) | share > 12 mm | share <= 4.6 mm | stock gate opens carve | reasons |", "|---|---|---|---|---|---|---|"]
    for lab, sub in (("all", g), ("plastic", g[g.group == "plastic"]), ("real food", g[g.group == "real"]), ("40 cm", g[g.dist == 40]), ("60 cm", g[g.dist == 60])):
        x = sub["sigma_mm"].astype(float).dropna()
        L.append(f"| {lab} | {len(x)} | {np.percentile(x, 10):.1f} / {np.percentile(x, 50):.1f} / {np.percentile(x, 90):.1f} | {(x > 12).mean():.2f} | {(x <= 4.6).mean():.2f} | {int(sub['carve_gate_open'].astype(str).eq('True').sum())} of {len(sub)} | {', '.join(sorted(set(sub['gate_why'].astype(str).str.slice(0, 22))))} |")
    return "\n".join(L) + ("\n\n" + ref_note if ref_note else "")


def twin_tables(real: pd.DataFrame, twin: pd.DataFrame) -> str:
    """Estimators on the clean GT range and on the simulated sensors vs the real sensor, per item (seeds averaged), same items, same adapter."""
    keys = ["meal", "dist", "item"]
    tw = twin.groupby(keys + ["preset"], as_index=False).agg(env_ml=("env_ml", "mean"), pc_ml=("pc_ml", "mean"), truth_ml=("truth_ml", "first"), group=("group", "first"), half=("half", "first"), ambiguous_truth=("ambiguous_truth", "first"))
    base = real[keys + ["env_ml", "pc_ml", "truth_ml", "group", "half", "ambiguous_truth"]].rename(columns={"env_ml": "env_real", "pc_ml": "pc_real"})
    L = ["| stratum | source | estimator | n items / meals | median signed % [95 % CI] | median APE % [95 % CI] | median real-minus-source signed difference (points) [CI] |", "|---|---|---|---|---|---|---|"]
    strata_sel = [("all 20 meals", lambda d: d), ("plastic", lambda d: d[d.group == "plastic"]), ("real food", lambda d: d[d.group == "real"]), ("confirmation half", lambda d: d[d.half == "confirm"])]
    for sname, fsel in strata_sel:
        for preset in ["real sensor"] + sorted(tw["preset"].unique(), key=lambda x: ["clean", "iphone_v2", "v3b_low", "v3b_nom", "v3b_high"].index(x)):
            if preset == "real sensor":
                sub = fsel(base)
                for lab, col in (("ENV", "env_real"), ("PC", "pc_real")):
                    x = sub.copy()
                    x["err"] = 100 * (x[col] / x["truth_ml"] - 1)
                    x["ape"] = x["err"].abs()
                    x = x[np.isfinite(x["err"])]
                    L.append(f"| {sname} | real sensor (fixed gain) | {lab} | {len(x)} / {x['meal'].nunique()} | {fmt_ci(boot_ci(x, lambda d: d['err'].median()))} | {fmt_pos(boot_ci(x, lambda d: d['ape'].median()))} | - |")
                continue
            sub = fsel(tw[tw.preset == preset]).merge(base[keys + ["env_real", "pc_real"]], on=keys)
            for lab, col, rc in (("ENV", "env_ml", "env_real"), ("PC", "pc_ml", "pc_real")):
                x = sub.copy()
                x["err"] = 100 * (x[col] / x["truth_ml"] - 1)
                x["ape"] = x["err"].abs()
                x["dreal"] = 100 * (x[rc] / x["truth_ml"] - 1) - x["err"]
                x = x[np.isfinite(x["err"]) & np.isfinite(x["dreal"])]
                if not len(x):
                    continue
                L.append(f"| {sname} | {preset} | {lab} | {len(x)} / {x['meal'].nunique()} | {fmt_ci(boot_ci(x, lambda d: d['err'].median()))} | {fmt_pos(boot_ci(x, lambda d: d['ape'].median()))} | {fmt_ci(boot_ci(x, lambda d: d['dreal'].median()))} |")
    return "\n".join(L)


def load(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in ("env_ml", "pc_ml", "env_og_ml", "pc_og_ml", "truth_ml"):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--items-private", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--gate", type=Path, default=None)
    ap.add_argument("--title", default="Madima23 single-view volume (GT masks)")
    ap.add_argument("--twin-private", type=Path, default=None)
    a = ap.parse_args(argv)
    df = load(a.items_private)
    out = [f"# {a.title}", "", f"{len(df)} items, {df['meal'].nunique()} meals; ENV = visible-surface envelope above the ring support, PC = plane closing with the shipped underside correction (STOCK == PC on one view). "
          "Error = (estimate - xlsx volume) / xlsx volume. Meal-clustered bootstrap (2000, seed 0).", "", "## Estimators vs the xlsx volume", "", table_estimators(df, {"ENV": "env_ml", "PC (= stock)": "pc_ml"}), "",
          "## Paired: plane closing minus envelope", "", table_paired(df), "", "## By item kind", "", table_kind(df), ""]
    og = df[np.isfinite(df["env_og_ml"])]
    if len(og):
        out += ["## Oracle gain (each view's own GT-fitted gain; views passing the quality rule only; NOT deployable)", "", table_estimators(og, {"ENV, oracle gain": "env_og_ml", "PC, oracle gain": "pc_og_ml", "ENV, fixed gain (same items)": "env_ml", "PC, fixed gain (same items)": "pc_ml"}), ""]
    if a.gate and a.gate.exists():
        g = pd.read_csv(a.gate)
        out += ["## Gate statistic (shipped depth_noise_sigma on one view)", "", table_gate(g), ""]
    if a.twin_private and a.twin_private.exists():
        tw = pd.read_csv(a.twin_private)
        for c in ("env_ml", "pc_ml", "truth_ml"):
            tw[c] = pd.to_numeric(tw[c], errors="coerce")
        out += ["## Twins: the same estimators on the clean GT range and on the simulated sensors (amendment A1)", "", twin_tables(df, tw), ""]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
