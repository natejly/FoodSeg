#!/usr/bin/env python3
"""Audit of docs/LIDAR_SIM_V3.md, volume sections (5, 10): recomputation from ROW-LEVEL data.

Row-level data committed for the 57 tdsim s903xxx scenes / 172 GT items: results/corrfit_policy/sensor_<sensor>_items.csv
(stock pipeline, GT masks, correction off, rung B; one row per scored GT item with true_vol_ml, geom_vol_ml = pipeline volume,
dish = plate | bowl).  Sensors: lidar = iphone_v2, v3p = lidar_v3 plate preset, v3b_low / v3b_nom / v3b_high, lidclean = noise-free grid.
No row-level file of the SAM-mask arms of the s903xxx scenes is committed (they live on cluster scratch $S/lidarsim/runs), so the SAM
columns of the document are checked against results/lidarsim/volume/*/summary.json only, never recomputed.

What this script does
  1. Re-derives the GT-mask arm medians (strict item APE, signed bias) for ALL / DEV / TEST with the SAME scene-clustered bootstrap as
     eval.honest_metric.boot_median (10000 draws, seed 0) and compares them with the committed summary.json files (self-check of the
     row data against the document's own numbers).
  2. Re-derives the paired differences (same estimator as eval.tdsim_score.paired) and compares them with the committed ones.
  3. Adds what the document does not have: PLATE-ONLY (N = 98 items / 30 scenes; owner scope rule 2026-12-03) medians and paired
     differences, and paired CIs of the SIGNED bias between sensors.

    python3 -I results/par_claims/scripts/lidarsim_volume_recompute.py [--out OUT.json] [--boot 10000]

Runs at nice 10, one process, about 2-4 minutes.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

try:
    os.nice(10)
except OSError:
    pass

ROOT = Path(__file__).resolve().parents[3]
POLICY = ROOT / "results" / "corrfit_policy"
VOL = ROOT / "results" / "lidarsim" / "volume"

SENSORS = {"iphone_v2": "lidar", "v3p": "v3p", "v3b_low": "v3b_low", "v3b_nom": "v3b_nom", "v3b_high": "v3b_high", "noise_free": "lidclean"}
# summary.json arm names (GT masks) for the self-check
SUMMARY_ARM = {"iphone_v2": "lidar_gt", "v3p": "v3p_gt", "v3b_low": "v3b_low_gt", "v3b_nom": "v3b_nom_gt", "v3b_high": "v3b_high_gt", "noise_free": "lidclean_gt"}


def load_rows():
    data = {}
    for name, tag in SENSORS.items():
        rows = list(csv.DictReader(open(POLICY / f"sensor_{tag}_items.csv")))
        rows.sort(key=lambda r: (r["scene"], int(r["gt_ids"])))
        data[name] = {
            "scene": np.array([r["scene"] for r in rows], dtype=object),
            "gid": np.array([int(r["gt_ids"]) for r in rows]),
            "dish": np.array([r["dish"] for r in rows], dtype=object),
            "vol": np.array([float(r["true_vol_ml"]) for r in rows]),
            "est": np.array([float(r["geom_vol_ml"]) for r in rows]),
        }
    ref = data["iphone_v2"]
    for name, d in data.items():
        assert (d["scene"] == ref["scene"]).all() and (d["gid"] == ref["gid"]).all(), f"row keys differ for {name}"
    return data


class Boot:
    """Scene-clustered bootstrap with the pipeline's random stream (default_rng(0), one rng.integers(0, n, n) call per draw)."""

    def __init__(self, B: int):
        self.B = B
        self._draws = {}

    def draws(self, n: int):
        if n not in self._draws:
            rng = np.random.default_rng(0)
            self._draws[n] = np.array([rng.integers(0, n, n) for _ in range(self.B)])
        return self._draws[n]

    def groups(self, scenes):
        u, inv = np.unique(np.asarray(scenes, dtype=object), return_inverse=True)
        return [np.flatnonzero(inv == k) for k in range(len(u))]

    def median_ci(self, vals, scenes):
        vals = np.asarray(vals, float)
        g = self.groups(scenes)
        d = self.draws(len(g))
        meds = np.empty(len(d))
        for j, dr in enumerate(d):
            meds[j] = np.median(vals[np.concatenate([g[i] for i in dr])])
        return float(np.median(vals)), float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5))

    def paired(self, a, b, scenes):
        """a - b: difference of medians, mean difference, MEDIAN of per-item differences; each (point, lo, hi)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        g = self.groups(scenes)
        d = self.draws(len(g))
        dm = np.empty(len(d))
        dmean = np.empty(len(d))
        dmed = np.empty(len(d))
        diff = a - b
        for j, dr in enumerate(d):
            idx = np.concatenate([g[i] for i in dr])
            dm[j] = np.median(a[idx]) - np.median(b[idx])
            dmean[j] = diff[idx].mean()
            dmed[j] = np.median(diff[idx])
        ci = lambda x, p: (float(p), float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5)))  # noqa: E731
        return {"delta_of_medians": ci(dm, np.median(a) - np.median(b)), "mean_delta": ci(dmean, diff.mean()), "median_of_deltas": ci(dmed, np.median(diff))}


def masks(ref):
    n = np.array([int(s[1:]) for s in ref["scene"]])
    dev = (n % 4 == 0) | (n % 4 == 1)
    plate = ref["dish"] == "plate"
    return {"all": np.ones(len(n), bool), "dev": dev, "test": ~dev, "plate": plate, "bowl": ~plate, "plate_dev": plate & dev, "plate_test": plate & ~dev}


def fmt(t):
    return "%.1f [%.1f, %.1f]" % tuple(t)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args(argv)
    data = load_rows()
    ref = data["iphone_v2"]
    M = masks(ref)
    B = Boot(a.boot)
    res = {"n_rows": int(len(ref["vol"])), "splits": {k: {"n_items": int(m.sum()), "n_scenes": int(len(set(ref["scene"][m])))} for k, m in M.items()}, "arms": {}, "paired": {}}
    ape = {s: 100 * np.abs(d["est"] / d["vol"] - 1) for s, d in data.items()}
    sgn = {s: 100 * (d["est"] / d["vol"] - 1) for s, d in data.items()}

    # ---- 1. arm medians
    for s in SENSORS:
        res["arms"][s] = {}
        for k, m in M.items():
            sc = ref["scene"][m]
            res["arms"][s][k] = {"strict_ape": B.median_ci(ape[s][m], sc), "signed": B.median_ci(sgn[s][m], sc)}
        print("%-10s" % s, " | ".join("%s APE %s sgn %s" % (k, fmt(res["arms"][s][k]["strict_ape"]), fmt(res["arms"][s][k]["signed"])) for k in ("all", "plate", "bowl")))

    # ---- self-check against committed summary.json (GT arms)
    check = []

    def load(name):
        return json.load(open(VOL / name / "summary.json"))

    sums = {"all": [load("v3b_all"), load("main_all")], "dev": [load("v3b_dev"), load("main_dev")], "test": [load("v3b_test"), load("main_test")]}
    for split, js in sums.items():
        for s, arm in SUMMARY_ARM.items():
            got = None
            for j in js:
                if arm in j["arms"]:
                    got = j["arms"][arm]
                    break
            if got is None:
                continue
            for key, mine in (("strict_median_ape", res["arms"][s][split]["strict_ape"]), ("signed_bias_median", res["arms"][s][split]["signed"])):
                d = [abs(x - y) for x, y in zip(got[key], mine)]
                check.append({"split": split, "arm": arm, "stat": key, "committed": got[key], "recomputed": mine, "max_abs_diff": max(d)})
    res["self_check_arms"] = check
    worst = max(c["max_abs_diff"] for c in check)
    print("self-check arms: %d stats, max |committed - recomputed| over point / lo / hi = %.4f" % (len(check), worst))
    for c in check:
        if c["max_abs_diff"] > 0.051:
            print("   DIFF", c["split"], c["arm"], c["stat"], c["committed"], c["recomputed"])

    # ---- 2./3. paired
    pairs = [("v3p", "iphone_v2"), ("v3b_low", "iphone_v2"), ("v3b_nom", "iphone_v2"), ("v3b_high", "iphone_v2"), ("noise_free", "iphone_v2"),
             ("v3b_low", "noise_free"), ("v3b_nom", "noise_free"), ("v3b_high", "noise_free"), ("v3b_high", "v3b_nom"), ("v3b_low", "v3b_nom"), ("v3b_nom", "v3p"), ("v3p", "noise_free")]
    pcheck = []
    for A, Bn in pairs:
        key = f"{A} - {Bn}"
        res["paired"][key] = {}
        for split in ("all", "plate", "bowl", "dev", "test", "plate_dev", "plate_test"):
            m = M[split]
            sc = ref["scene"][m]
            pa = B.paired(ape[A][m], ape[Bn][m], sc)
            ps = B.paired(sgn[A][m], sgn[Bn][m], sc)
            res["paired"][key][split] = {"n": int(m.sum()), "n_scenes": int(len(set(sc))), "ape": pa, "signed": ps}
        r = res["paired"][key]
        print("%-22s ALL ape dMed %s mean %s | PLATE ape dMed %s mean %s | PLATE signed dOfMed %s medOfD %s" % (
            key, fmt(r["all"]["ape"]["delta_of_medians"]), fmt(r["all"]["ape"]["mean_delta"]), fmt(r["plate"]["ape"]["delta_of_medians"]), fmt(r["plate"]["ape"]["mean_delta"]),
            fmt(r["plate"]["signed"]["delta_of_medians"]), fmt(r["plate"]["signed"]["median_of_deltas"])))
        # compare with committed paired GT-GT contrasts where they exist
        for fname in ("v3b_all", "main_all", "gt4_all"):
            j = json.load(open(VOL / fname / "summary.json"))
            k2 = f"{SUMMARY_ARM[A]} - {SUMMARY_ARM[Bn]}"
            if k2 in j["paired"]:
                for sp in ("all", "plate", "bowl"):
                    c = j["paired"][k2].get(sp)
                    if not c or not c.get("n"):
                        continue
                    for est, mine in (("delta_median", r[sp]["ape"]["delta_of_medians"]), ("delta_mean", r[sp]["ape"]["mean_delta"])):
                        d = max(abs(x - y) for x, y in zip(c[est], mine))
                        pcheck.append({"file": fname, "pair": k2, "split": sp, "stat": est, "committed": c[est], "recomputed": mine, "max_abs_diff": d})
                break
    res["self_check_paired"] = pcheck
    if pcheck:
        print("self-check paired: %d stats, max abs diff %.4f" % (len(pcheck), max(c["max_abs_diff"] for c in pcheck)))
        for c in pcheck:
            if c["max_abs_diff"] > 0.051:
                print("   DIFF", c["file"], c["pair"], c["split"], c["stat"], c["committed"], c["recomputed"])
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print("wrote", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
