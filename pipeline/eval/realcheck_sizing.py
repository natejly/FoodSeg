"""realcheck step 4: sample sizes of the real validation capture from the run-to-run precision the two real scans show (local; numpy + scipy).

    python -m eval.realcheck_sizing --tables results/realcheck/tables.json --out results/realcheck/sizing.json

Inputs (all from tables.json, which eval.realcheck_report builds from the run JSONs): the per-scan-item signed volume errors of the adopted pipeline at all frames (T2), the volume difference between
the two repeat scans (T4), the paired deltas of the ablation / arm runs against base (T5 via the runs csv), and the phase-to-phase CV (T3).  Normal-approximation sample size with the t correction:
n smallest with  t_{1-a/2, n-1} * s / sqrt(n) <= half-width  (CI of a mean) and  (t_{1-a/2,n-1} + t_{power,n-1}) * s_d / sqrt(n) <= delta  (paired difference).  s is itself an estimate from N = 4 or fewer
numbers: the table below also gives the answer for s x 1.5.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats


def n_ci(s, hw, alpha=0.05):
    for n in range(2, 500):
        if stats.t.ppf(1 - alpha / 2, n - 1) * s / np.sqrt(n) <= hw:
            return n
    return None


def n_paired(sd, delta, alpha=0.05, power=0.8):
    for n in range(2, 500):
        if (stats.t.ppf(1 - alpha / 2, n - 1) + stats.t.ppf(power, n - 1)) * sd / np.sqrt(n) <= delta:
            return n
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", type=Path, required=True)
    ap.add_argument("--runs-csv", type=Path, required=True)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    T = json.loads(a.tables.read_text())
    truth = json.loads(a.truth.read_text())
    rows = list(csv.DictReader(a.runs_csv.open()))
    # signed raw volume error at all frames (N = 4 scan-item pairs)
    e = []
    for r in rows:
        if r["tag"] == "base" and r["n"] == "all":
            t = truth[r["scan"]][r["name"]]["volume_ml"]
            e.append(100 * (float(r["raw"]) - t) / t)
    out = {"signed_err_pct": e, "signed_err_sd": float(np.std(e, ddof=1)), "signed_err_mean": float(np.mean(e))}
    # between-scan difference of the same item (T4, all frames): per-scan SD = |d| / sqrt(2)
    d = [T["T4"][f"{nm}|all"] for nm in ("kiwi", "sweet potato")]
    out["between_scan_diff_pct"] = d
    out["between_scan_sd_pct"] = float(np.sqrt(np.mean([x ** 2 / 2 for x in d])))
    # phase CV (T3, n = 48 and 96)
    cv = T["T3"]
    out["phase_cv_pct_n48"] = cv["48"]["cv"]
    out["phase_cv_pct_n96"] = cv["96"]["cv"]
    # paired deltas of arms vs base at all frames and n=48 (per scan-item pair)
    base = {(r["scan"], r["name"], r["n"], r["phase"]): float(r["raw"]) for r in rows if r["tag"] == "base"}
    deltas = {}
    for r in rows:
        if r["tag"] in ("base", "smoke2") or r["n"] not in ("48", "all"):
            continue
        b = base.get((r["scan"], r["name"], r["n"], r["phase"]))
        if b:
            deltas.setdefault(r["tag"], []).append(100 * (float(r["raw"]) - b) / b)
    out["paired_delta_pct"] = {k: {"n": len(v), "mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else None} for k, v in deltas.items()}
    s = out["signed_err_sd"]
    out["n_for_mean_bias_ci"] = {f"halfwidth_{hw}pct": {"s": n_ci(s, hw), "s_x1.5": n_ci(1.5 * s, hw)} for hw in (1.0, 2.0, 3.0, 5.0)}
    sdp = [v["sd"] for k, v in out["paired_delta_pct"].items() if k in ("maskev", "dish_a_p70") and v["sd"]]
    sd_pair = float(np.mean(sdp)) if sdp else None
    out["paired_sd_used_pct"] = sd_pair
    if sd_pair:
        out["n_for_paired_effect"] = {f"delta_{dl}pct": {"s": n_paired(sd_pair, dl), "s_x1.5": n_paired(1.5 * sd_pair, dl)} for dl in (1.0, 2.0, 3.0, 5.0)}
    out["n_for_between_scan_precision"] = {f"halfwidth_{hw}pct": n_ci(out["between_scan_sd_pct"], hw) for hw in (1.0, 2.0, 3.0)}
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
