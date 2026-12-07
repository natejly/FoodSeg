"""s3dfit_height_counts: the counts of the height read-out and an independent recomputation of its tables (track MAIN/s3dfit, stage 1f part B; docs/S3D_FIT_METHODS.md 4.4).  Synthetic data only.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_height_counts counts [--height results/s3dfit/synth/height]
    PYTHONPATH=pipeline python3 -m tools.s3dfit_height_counts verify [--height ...] [--tables results/s3dfit/synth/tables_A_height] [--out results/s3dfit/checks/height_verify.json]

`counts` writes `height/height_counts.csv`, one row of integers: the tasks and their states (`sacct_*.psv`), the parts and the wall times (`markers_done.txt`), the scenes, cells and rows of
`height_rows_A.csv.gz`.  The integer claims of section 4.4 are computed from this file (the number check reads csv with a comma only, not a psv or a text file).

`verify` recomputes the height tables from the rows by code that shares nothing with `eval/s3dfit_synth_tables.py` (plain loops and dictionaries, numpy medians and percentiles, its own bootstrap with
another seed and 10 times the draws).  The statistics that are exact (cell medians and quartiles, the shares below 0.95, the oracle check, the family medians, the pooled medians, the paired medians and
every `n_scenes`) must agree with the tables to 1e-12, and a table cell must be blank exactly where the rows have no (cell, fit); the interval ends of `h_ratio_noise_band` and `h_paired` (2000 draws, one
seed) must each be the 2.5th / 97.5th percentile of the independent bootstrap distribution (20000 draws, another seed) to within the sampling error of a percentile of 2000 draws (4 binomial standard
errors sqrt(p (1 - p) / 2000) in probability, the mass of a tied value counted on both sides: the median of the scenes is a discrete statistic and its bootstrap distribution is skewed, so a distance in the
value of the ends would not be a fair test), and lo <= median <= hi.  It also compares the 72 tables of `tables_A_height` with the committed `tables_A` byte for byte.  Exit 0 only if nothing differs.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

FITS = ("orc", "R1", "R1s", "R3f", "R2", "R2s")
HARD = ("A80/1.0/2", "A80/3.0/4")
DT = {"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}
TOL = 1e-12


def _rows(h: Path) -> pd.DataFrame:
    r = pd.read_csv(h / "height_rows_A.csv.gz", dtype=DT)
    r["scene"] = r.family + "_" + r.seed.astype(int).astype(str)
    r["cell"] = [f"{c}{int(g) if c == 'A' else ''}/{nz}/{int(b)}" for c, g, nz, b in zip(r.cam, r.gap, r.noise_mm, r.band_px)]
    return r


def counts(h: Path) -> dict:
    r = _rows(h)
    main = r[r.fit.isin(FITS)]
    sub = r[~r.fit.isin(FITS)]
    per, perm, pers = r.groupby("scene").size(), main.groupby("scene").size(), sub.groupby("scene").size()
    marks = []
    for line in (h / "markers_done.txt").read_text().splitlines():
        if line.strip():
            t = line.split()
            marks.append(dict(x.split("=", 1) for x in t[1:] if "=" in x))
    wall = [int(m["wall_s"]) for m in marks]
    sac = pd.read_csv(next(h.glob("sacct_*.psv")), sep="|", header=None, names=["job", "state", "exit", "elapsed", "start", "end"])
    return {
        "tasks": int(len(sac)), "tasks_completed": int(((sac.state == "COMPLETED") & (sac.exit == "0:0")).sum()),
        "parts": len(marks), "parts_rc0": sum(m.get("rc") == "0" for m in marks),
        "scenes": int(r.scene.nunique()), "cells": int(r.cell.nunique()), "cells_R2": int(r[r.fit == "R2"].cell.nunique()),
        "rows": int(len(r)), "rows_per_scene_min": int(per.min()), "rows_per_scene_max": int(per.max()),
        "main_rows": int(len(main)), "main_rows_per_scene_min": int(perm.min()), "main_rows_per_scene_max": int(perm.max()),
        "sub_rows": int(len(sub)), "sub_rows_per_scene_min": int(pers.min()), "sub_rows_per_scene_max": int(pers.max()),
        "failed_main_rows": int(main.failed.fillna(0).sum()),
        "wall_s_min": min(wall), "wall_s_max": max(wall), "wall_s_sum": sum(wall),
    }


def _boot(v, rng, B: int):
    """The B bootstrap medians of the scenes `v` (resampled with replacement)."""
    v = np.asarray(v, float)
    return np.median(v[rng.integers(0, len(v), size=(B, len(v)))], axis=1)


def _end_ok(meds, t: float, p: float, n_table: int = 2000, k: float = 4.0) -> tuple[bool, float]:
    """Is the table's interval end `t` the p-quantile of the bootstrap distribution `meds` (B draws), to within the sampling error of a quantile of `n_table` draws?  The probability mass at or
    below `t` is an interval [P(m < t), P(m <= t)] (the median of an even number of scenes takes discrete values); the end passes if p, widened by k binomial standard errors sqrt(p (1 - p) / n_table),
    lies in it.  Returns (passes, distance of p from that interval in units of the standard error)."""
    lo, hi = float(np.mean(meds < t - 1e-12)), float(np.mean(meds <= t + 1e-12))
    se = math.sqrt(p * (1 - p) / n_table)
    dist = 0.0 if lo <= p <= hi else (lo - p if p < lo else p - hi) / se
    return dist <= k, dist


def verify(h: Path, tables: Path, B: int = 20000, seed: int = 7) -> dict:
    r = _rows(h)
    d = r[(r.input == "true") & (r.start_kind == "t5") & (r.pose_px == 0) & r.fit.isin(FITS) & (r.failed.fillna(0) == 0)].copy()
    d["r_h"], d["r_L"] = d.h_m / d.h_true_m, d.L_m / d.L_true_m
    exact: list[tuple[str, str, float, float]] = []            # (table, key, table value, recomputed value)

    # --- the tables by cell and fit
    rh, rl = defaultdict(list), defaultdict(list)
    for c, f, a, b in zip(d.cell, d.fit, d.r_h, d.r_L):
        rh[(c, f)].append(a)
        rl[(c, f)].append(b)
    spec = {"h_ratio_cell": (rh, lambda v: float(np.median(v))), "h_ratio_cell_p25": (rh, lambda v: float(np.percentile(v, 25))),
            "h_ratio_cell_p75": (rh, lambda v: float(np.percentile(v, 75))), "L_ratio_cell": (rl, lambda v: float(np.median(v))),
            "h_loss_share": (rh, lambda v: 100.0 * float(np.mean(np.asarray(v) < 0.95)))}
    for name, (src, fn) in spec.items():
        T = pd.read_csv(tables / f"{name}.csv", index_col="cell")
        for cell in T.index:
            for fit in T.columns:
                v = src.get((cell, fit))
                exact.append((name, f"{cell}/{fit}", float(T.loc[cell, fit]), float("nan") if v is None else fn(v)))
        for (cell, fit), v in src.items():                                 # a (cell, fit) of the rows that the table does not show
            if cell not in T.index or fit not in T.columns:
                exact.append((name, f"{cell}/{fit} (missing in the table)", float("nan"), fn(v)))
    # --- the oracle check
    O = pd.read_csv(tables / "h_orc_check.csv", index_col=0)
    o = d[d.fit == "orc"]
    for col, x in (("r_h", o.r_h.to_numpy()), ("r_L", o.r_L.to_numpy())):
        for stat, val in (("count", float(len(x))), ("min", float(x.min())), ("max", float(x.max()))):
            exact.append(("h_orc_check", f"{stat}/{col}", float(O.loc[stat, col]), val))
    # --- the families of the two hard cells
    fam = defaultdict(list)
    for c, fy, f, x in zip(d.cell, d.family, d.fit, d.r_h):
        if c in HARD:
            fam[(c, fy, f)].append(x)
    F = pd.read_csv(tables / "h_ratio_family.csv")
    seen = set()
    for _, row in F.iterrows():
        for fit in F.columns[2:]:
            v = fam.get((row.cell, row.family, fit))
            seen.add((row.cell, row.family, fit))
            exact.append(("h_ratio_family", f"{row.cell}/{row.family}/{fit}", float(row[fit]), float("nan") if v is None else float(np.median(v))))
    for k, v in fam.items():
        if k not in seen:
            exact.append(("h_ratio_family", "/".join(k) + " (missing in the table)", float("nan"), float(np.median(v))))
    # --- the pooled medians by noise level and band (cameras A, gaps 0 and 80: per scene the median over the cells, then the median over the scenes)
    p = d[(d.cam == "A") & d.gap.isin([0, 80])]
    acc = defaultdict(list)
    for nz, bd, f, sc, x in zip(p.noise_mm, p.band_px, p.fit, p.scene, p.r_h):
        acc[(float(nz), int(bd), f, sc)].append(x)
    bysc = defaultdict(list)
    for (nz, bd, f, sc), v in acc.items():
        bysc[(nz, bd, f)].append(float(np.median(v)))
    rng = np.random.default_rng(seed)
    ints: list = []                                                        # (table, key, table lo, table hi, my bootstrap medians, table median)
    NB = pd.read_csv(tables / "h_ratio_noise_band.csv")
    keys = set()
    for _, row in NB.iterrows():
        key = (float(row.noise_mm), int(row.band_px), row.fit)
        keys.add(key)
        v = bysc.get(key, [])
        exact.append(("h_ratio_noise_band", f"{key}/n_scenes", float(row.n_scenes), float(len(v))))
        exact.append(("h_ratio_noise_band", f"{key}/median", float(row["median"]), float(np.median(v)) if v else float("nan")))
        ints.append(("h_ratio_noise_band", str(key), float(row.lo), float(row.hi), _boot(v, rng, B) if v else None, float(row["median"])))
    for key in bysc:
        if key not in keys:
            exact.append(("h_ratio_noise_band", f"{key} (missing in the table)", float("nan"), float(np.median(bysc[key]))))
    W = pd.read_csv(tables / "h_ratio_noise_band_wide.csv")
    for _, row in W.iterrows():
        for fit in W.columns[2:]:
            v = bysc.get((float(row.noise_mm), int(row.band_px), fit))
            exact.append(("h_ratio_noise_band_wide", f"{row.noise_mm}/{row.band_px}/{fit}", float(row[fit]), float(np.median(v)) if v else float("nan")))
    # --- the paired differences (same pooling: per scene the median over the cells of the difference of the two fits in the same cell, then the median over the scenes)
    val = {(f, sc, c): x for f, sc, c, x in zip(p.fit, p.scene, p.cell, p.r_h)}
    nbof = {c: (float(nz), int(bd)) for c, nz, bd in zip(p.cell, p.noise_mm, p.band_px)}
    P = pd.read_csv(tables / "h_paired.csv")
    pkeys = set()
    for pair in P.pair.unique():
        a, b = [s.strip() for s in pair.split(" - ")]
        per = defaultdict(lambda: defaultdict(list))
        for (f, sc, c), x in val.items():
            if f == a and (b, sc, c) in val:
                per[nbof[c]][sc].append(x - val[(b, sc, c)])
        for nbkey, scs in per.items():
            v = [float(np.median(ds)) for ds in scs.values()]
            sel = P[(P.pair == pair) & (P.noise_mm == nbkey[0]) & (P.band_px == nbkey[1])]
            pkeys.add((pair, nbkey))
            if len(sel) != 1:
                exact.append(("h_paired", f"{pair}/{nbkey} (missing in the table)", float("nan"), float(np.median(v))))
                continue
            row = sel.iloc[0]
            exact.append(("h_paired", f"{pair}/{nbkey}/n_scenes", float(row.n_scenes), float(len(v))))
            exact.append(("h_paired", f"{pair}/{nbkey}/median_diff", float(row.median_diff), float(np.median(v))))
            ints.append(("h_paired", f"{pair}/{nbkey}", float(row.lo), float(row.hi), _boot(v, rng, B), float(row.median_diff)))
    for _, row in P.iterrows():
        if (row.pair, (float(row.noise_mm), int(row.band_px))) not in pkeys:
            exact.append(("h_paired", f"{row.pair}/{row.noise_mm}/{row.band_px} (not in the rows)", float(row.median_diff), float("nan")))
    # --- the 72 tables of the old run against the committed tables_A
    old, new = tables.parent / "tables_A", tables
    same = [(f.name, (new / f.name).exists() and (new / f.name).read_bytes() == f.read_bytes()) for f in sorted(old.glob("*.csv"))]

    def diff(a, b):
        if math.isnan(a) and math.isnan(b):
            return 0.0
        if math.isnan(a) or math.isnan(b):
            return float("inf")
        return abs(a - b)
    by: dict = defaultdict(lambda: {"compared": 0, "failed": 0})
    worst = 0.0
    for name, key, tv, mv in exact:
        dd = diff(tv, mv)
        by[name]["compared"] += 1
        by[name]["failed"] += int(dd > TOL)
        worst = max(worst, dd if math.isfinite(dd) else 0.0)
    iv_failed, worst_pos, worst_end, worst_row = [], 0.0, 0.0, ""
    for name, key, tlo, thi, meds, med in ints:
        if meds is None:
            iv_failed.append(f"{name} {key} (no scenes)")
            continue
        (ok_lo, d_lo), (ok_hi, d_hi) = _end_ok(meds, tlo, 0.025), _end_ok(meds, thi, 0.975)
        if max(d_lo, d_hi) > worst_pos:
            worst_pos, worst_row = max(d_lo, d_hi), f"{name} {key}"
        mlo, mhi = np.percentile(meds, [2.5, 97.5])
        worst_end = max(worst_end, abs(tlo - mlo), abs(thi - mhi))
        if not (ok_lo and ok_hi and tlo <= med + 1e-12 and med <= thi + 1e-12):
            iv_failed.append(f"{name} {key}")
    return {
        "exact": {"compared": len(exact), "failed": int(sum(v["failed"] for v in by.values())), "tolerance": TOL, "max_abs_diff": worst, "by_table": dict(by)},
        "intervals": {"compared": len(ints), "failed": len(iv_failed), "failed_rows": iv_failed[:20], "largest_distance_in_standard_errors": worst_pos, "largest_distance_row": worst_row, "largest_abs_difference_of_the_ends": worst_end,
                      "rule": "each table end is the 2.5th / 97.5th percentile of the independent bootstrap within 4 binomial standard errors of a 2000-draw percentile; lo <= median <= hi", "draws_check": B, "seed_check": seed},
        "tables_A_copy": {"files": len(same), "identical": int(sum(ok for _, ok in same)), "different": [n for n, ok in same if not ok]},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["counts", "verify"])
    ap.add_argument("--height", type=Path, default=Path("results/s3dfit/synth/height"))
    ap.add_argument("--tables", type=Path, default=Path("results/s3dfit/synth/tables_A_height"))
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/checks/height_verify.json"))
    a = ap.parse_args(argv)
    if a.what == "counts":
        c = counts(a.height)
        pd.DataFrame([c]).to_csv(a.height / "height_counts.csv", index=False)
        print(json.dumps(c))
        return 0
    res = verify(a.height, a.tables)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "by_table"} for k, v in res.items()}))
    ok = res["exact"]["failed"] == 0 and res["intervals"]["failed"] == 0 and res["tables_A_copy"]["identical"] == res["tables_A_copy"]["files"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
