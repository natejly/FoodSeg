"""Pre-registered tables of the real capture session (docs/REAL_SESSION_PREREG.md): sheets + per-scan runner results -> tables.

    python -m eval.realsession_score score --items I.csv --scans S.csv [--plates P.csv] [--scans-root DIR] --results R --out DIR
                                           [--compare-realcheck results/realcheck/tables.json] [--boot 10000] [--seed 20261203]
    python -m eval.realsession_score power --out results/realsession/power_sim.json      (the simulation behind the minimum item count)
    python -m eval.realsession_score power --grid --out results/realsession/power_grid.json   (design options: plates x items, bands +-3 / +-5 %)

Inputs
* the sheets (eval.realsession_sheet): truth = displacement volume (mL), weighed mass (g), kcal from kcal_per_100g;
* the per-scan results of the runner, read by ONE function, `read_runner_results` (the format adapter).  It returns, per scan folder,
  the pipeline's items with the learned correction OFF (the frozen configuration) and, where the runner reports it, ON.
  TODO(frozen runner): docs/FROZEN_CONFIG.md and pipeline/eval/frozen_run.py (track MAIN/frozen) did not exist when this was written.
  When they do, replace the body of `read_runner_results` by a reader of the FROZEN-1 per-scan output and change nothing else: the
  rest of this file only sees the normalised dict documented there.  Until then it reads the format of eval.realcheck_run (a folder of
  per-run JSON files) or the flat table results/realcheck/tables_runs.csv that eval.realcheck_agg derives from them.

Definitions (fixed in the pre-registration, section 4; `PRIMARY_MARGIN_PCT` etc. below)
* signed relative error of one scan: s = 100 (V_pipeline - V_truth) / V_truth; same for mass and kcal.
* item-level error e_i = mean of s over the item's VALID, MATCHED guided scans (the repeats are averaged first, so an item counts once).
* confidence intervals: (a) DECISION interval of the mean signed item-level error: cluster-robust (CR1) with t on G - 1 degrees of freedom,
  G = number of plates; (b) everything else, and the repo-standard companion of (a): percentile bootstrap that resamples PLATES
  (clusters) with replacement, every item of a drawn plate comes along, B = 10000, seed 20261203.  Fewer than 2 plates: no interval;
  fewer than 8: printed as unreliable.  (a) because the bootstrap under-covers with about a dozen plates (power_sim.json).
* "within +-3 %": confirmed iff the whole 95 % decision interval lies inside (-3, +3); refuted iff the whole interval lies on one side of
  the band (lower bound >= +3 or upper bound <= -3); otherwise not decided.
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from eval import realsession_sheet as sheet

PRIMARY_MARGIN_PCT = 3.0            # the claim "within +-3 %"
BOOT_B = 10000
BOOT_SEED = 20261203
MIN_VALID_ITEMS = 20                # pre-registered minimum for the PRIMARY claim (docs/REAL_SESSION_PREREG.md section 6; results/realsession/power_sim.json)
MIN_PLATES = 10
UNRELIABLE_BELOW_PLATES = 8


# ----------------------------------------------------------------------------------------------------------------------------
# The format adapter (the ONE place that knows what a runner writes)
# ----------------------------------------------------------------------------------------------------------------------------

def read_runner_results(path: str | Path, tag: str = "base", n: str = "all", arm: str | None = None) -> dict[str, dict]:
    """Per-scan results of the runner, normalised.

    Returns {scan_folder: {"items": [item, ...], "error": str | None, "n_frames": int | None, "names_given": bool, "source": str}} with
    item = {"name": str, "volume_ml": float (learned correction OFF), "mass_g": float | None, "kcal": float | None,
            "volume_on_ml": float | None, "mass_on_g": float | None, "kcal_on": float | None}.
    A scan the runner failed on has "items": [] and "error": the message; a scan missing from the result is absent from the dict
    (the scorer counts it as a failure, never as an exclusion).

    TODO(frozen runner): docs/FROZEN_CONFIG.md did not exist when this was written.  The FROZEN-1 branch below (`arm` given, `path` = the runner's
    ROOT with `runs/<arm>/<set>/<scan folder>.json`) is coded from pipeline/eval/frozen_run.py (`_save_run`, commit fb43438f) and tested on a
    synthetic file in that layout, never on a real FROZEN-1 output: check it against docs/FROZEN_CONFIG.md and a real result file, and change
    ONLY this function if the layout differs.  Arms: FROZEN1 = low-ring (T2) capture + the frozen stack, SEG = the same stack on a stock (steep
    orbit) capture; the session scores guided scans from FROZEN1 and free scans from SEG (`--arm-guided`, `--arm-free`).  The learned
    correction is OFF in FROZEN-1 (volume_ml == volume_pipeline_ml), so the ON fields are None there.
    Other formats: eval.realcheck_run (per-run JSON files, one per scan x frame subset; `n == "all"` = every frame, phase 0) or the flat CSV
    results/realcheck/tables_runs.csv (columns tag, scan, n, name, raw, corr, mass_raw, mass_corr, kcal_corr, n_frames).  In those the pipeline
    ran with oracle item names (`names_given` True) and the learned correction is reported both ways: `raw` / volume_pipeline_ml is OFF, `corr` /
    volume_ml is ON; kcal is only stored for ON and is linear in mass for a fixed food, so OFF = ON x mass_off / mass_on.
    """
    path = Path(path)
    out: dict[str, dict] = {}

    def num(x):
        try:
            v = float(x)
            return v if math.isfinite(v) else None
        except (TypeError, ValueError):
            return None

    if arm is not None:                                          # FROZEN-1 runner layout
        oracle = arm.upper().startswith(("ORN", "GTM"))          # diagnostic arms use the oracle names / masks of a synthetic scene
        for f in sorted(path.glob(f"runs/{arm}/*/*.json")):
            if ".lift" in f.name:
                continue
            r = json.loads(f.read_text())
            scan = f.stem
            items = r.get("items") or []
            status = str(r.get("status", "ok"))
            if status in ("failed", "naming_failed") and not items:
                out[scan] = {"items": [], "error": f"status {status}: {'; '.join(map(str, r.get('warnings', [])))[:120]}", "n_frames": None,
                             "names_given": oracle, "source": f"frozen:{arm}"}
                continue
            rec = out.setdefault(scan, {"items": [], "error": None, "n_frames": None, "names_given": oracle, "source": f"frozen:{arm}"})
            for it in items:
                vol = num(it.get("volume_pipeline_ml", it.get("volume_ml")))
                rec["items"].append({"name": str(it.get("name", "")), "volume_ml": vol, "mass_g": num(it.get("mass_g")), "kcal": num(it.get("kcal")),
                                     "volume_on_ml": None, "mass_on_g": None, "kcal_on": None})
        return out

    def add(scan, name, off, on, mass_off, mass_on, kcal_on, n_frames):
        rec = out.setdefault(scan, {"items": [], "error": None, "n_frames": n_frames, "names_given": True, "source": "realcheck"})
        ratio = (mass_off / mass_on) if (mass_off is not None and mass_on) else None
        rec["items"].append({"name": name, "volume_ml": off, "mass_g": mass_off,
                             "kcal": (kcal_on * ratio) if (kcal_on is not None and ratio is not None) else None,
                             "volume_on_ml": on, "mass_on_g": mass_on, "kcal_on": kcal_on})

    if path.is_file():
        for r in csv.DictReader(path.open()):
            if r.get("tag") != tag or str(r.get("n")) != str(n):
                continue
            if r.get("phase", "0") not in ("0", "0.0", ""):
                continue
            add(r["scan"], r["name"], num(r["raw"]), num(r["corr"]), num(r.get("mass_raw")), num(r.get("mass_corr")),
                num(r.get("kcal_corr")), int(float(r["n_frames"])) if r.get("n_frames") else None)
        return out
    files = sorted(path.glob(f"{tag}/*__n{n}_p0.json")) or sorted(path.glob(f"*__n{n}_p0.json"))
    for f in files:
        r = json.loads(f.read_text())
        if "error" in r:
            out[r["scan"]] = {"items": [], "error": str(r["error"]), "n_frames": None, "names_given": True, "source": "realcheck"}
            continue
        for it in r["items"]:
            on = num(it.get("volume_ml"))
            off = num(it.get("volume_pipeline_ml", it.get("volume_ml")))
            mass_on = num(it.get("mass_g"))
            mass_off = mass_on * off / on if (mass_on is not None and on) else None
            add(r["scan"], it["name"], off, on, mass_off, mass_on, num(it.get("kcal")), r.get("n_frames"))
    return out


def read_session_results(path: str | Path, session: dict, tag: str = "base", arm_guided: str | None = None, arm_free: str | None = None) -> dict[str, dict]:
    """Results for every scan of the session: guided scans from `arm_guided`, free scans from `arm_free` (default the same arm); without arms
    the realcheck formats are read as they are."""
    if arm_guided is None and arm_free is None:
        return read_runner_results(path, tag=tag)
    g = read_runner_results(path, arm=arm_guided or arm_free)
    f = read_runner_results(path, arm=arm_free or arm_guided)
    out: dict[str, dict] = {}
    for sc in session["scans"]:
        src = g if sc["mode"] == "guided" else f
        if sc["scan_folder"] in src:
            out[sc["scan_folder"]] = src[sc["scan_folder"]]
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Matching pipeline items to truth items of a plate
# ----------------------------------------------------------------------------------------------------------------------------

def _assign(truth: list[dict], pred: list[dict]) -> dict[str, dict | None]:
    """One-to-one assignment minimising the summed |log(V_pred / V_truth)| (all subsets of the larger side tried: plates hold 2-4 items)."""
    res: dict[str, dict | None] = {t["item_id"]: None for t in truth}
    pairs_p = [p for p in pred if p.get("volume_ml")]
    pairs_t = [t for t in truth if t.get("vol_truth_ml")]
    k = min(len(pairs_t), len(pairs_p))
    if k == 0:
        return res
    best, best_cost = None, math.inf
    for ts in itertools.combinations(range(len(pairs_t)), k):
        for ps in itertools.permutations(range(len(pairs_p)), k):
            cost = sum(abs(math.log(pairs_p[p]["volume_ml"] / pairs_t[t]["vol_truth_ml"])) for t, p in zip(ts, ps))
            if cost < best_cost:
                best, best_cost = list(zip(ts, ps)), cost
    for t, p in best or []:
        res[pairs_t[t]["item_id"]] = pairs_p[p]
    return res


def match_items(truth: list[dict], pred: list[dict], how: str) -> dict[str, dict | None]:
    """{truth item_id: matched pipeline item or None}.
    "name": normalised name equality, aliases accepted (the runner was given the true names).
    "assign": the one-to-one assignment on volume only.
    "hybrid": names first (a predicted name equal to the true name or an alias is a match), the items left over (name wrong or missing)
    by the volume assignment among the leftovers; used for an end-to-end run, where naming errors must not make an item disappear.  A pair
    matched only by the assignment is not a naming success (S3)."""
    if how == "assign":
        return _assign(truth, pred)
    if how not in ("name", "hybrid"):
        raise ValueError(how)
    res: dict[str, dict | None] = {t["item_id"]: None for t in truth}
    free = list(pred)
    for t in truth:
        names = {sheet.norm_name(t["food_name"])} | {sheet.norm_name(a) for a in t.get("name_aliases", [])}
        for p in free:
            if sheet.norm_name(p["name"]) in names:
                res[t["item_id"]] = p
                free.remove(p)
                break
    if how == "hybrid":
        left_t = [t for t in truth if res[t["item_id"]] is None]
        if left_t and free:
            res.update(_assign(left_t, free))
    return res


def pct(v: float | None, truth: float | None) -> float | None:
    return None if (v is None or not truth) else 100.0 * (v - truth) / truth


def build_rows(session: dict, results: dict[str, dict], how: str = "name") -> list[dict]:
    """One row per (scan, truth item): truth, matched prediction, signed errors.  Scans without a result: `status` = "no result"."""
    pair_by_scan: dict[str, list[dict]] = defaultdict(list)
    for p in session["pairs"]:
        pair_by_scan[p["scan_folder"]].append(p)
    rows: list[dict] = []
    for sc in session["scans"]:
        folder = sc["scan_folder"]
        truths = [dict(p, vol_truth_ml=p["vol_truth_ml"]) for p in pair_by_scan.get(folder, [])]
        res = results.get(folder)
        if res is None or res.get("error"):
            status = "no result" if res is None else f"runner error: {res['error'][:80]}"
            for t in truths:
                rows.append(_row(sc, t, None, status))
            if not truths:
                rows.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "repeat": sc["repeat"], "scan_valid": sc["valid"],
                             "item_id": None, "kind": "control", "status": status, "false_items": None, "false_volume_ml": None})
            continue
        m = match_items(truths, res["items"], how)
        for t in truths:
            rows.append(_row(sc, t, m[t["item_id"]], "ok" if m[t["item_id"]] else "item not found"))
        if not truths:                                           # control plate: the pipeline should report nothing
            rows.append({"scan_folder": folder, "plate_id": sc["plate_id"], "mode": sc["mode"], "repeat": sc["repeat"], "scan_valid": sc["valid"],
                         "item_id": None, "kind": "control", "status": "ok", "false_items": len(res["items"]),
                         "false_volume_ml": sum(i["volume_ml"] or 0 for i in res["items"])})
    return rows


def _row(sc: dict, t: dict, p: dict | None, status: str) -> dict:
    r = {"scan_folder": sc["scan_folder"], "plate_id": sc["plate_id"], "mode": sc["mode"], "repeat": sc["repeat"], "scan_valid": sc["valid"],
         "stop_reason": sc.get("stop_reason"), "item_id": t["item_id"], "kind": t["kind"], "food_name": t["food_name"], "shape_class": t["shape_class"],
         "vol_truth_ml": t["vol_truth_ml"], "valid_volume": t["valid_volume"], "mass_truth_g": t["mass_truth_g"], "valid_mass": t["valid_mass"],
         "kcal_truth": t["kcal_truth"], "known_volume_ml": t["known_volume_ml"], "status": status, "pred_name": None,
         "vol_ml": None, "mass_g": None, "kcal": None, "vol_on_ml": None, "mass_on_g": None}
    if p is not None:
        r.update(pred_name=p["name"], vol_ml=p["volume_ml"], mass_g=p["mass_g"], kcal=p["kcal"], vol_on_ml=p.get("volume_on_ml"),
                 mass_on_g=p.get("mass_on_g"))
    r["err_vol_pct"] = pct(r["vol_ml"], r["vol_truth_ml"]) if r["valid_volume"] else None
    r["err_mass_pct"] = pct(r["mass_g"], r["mass_truth_g"]) if r["valid_mass"] else None
    r["err_kcal_pct"] = pct(r["kcal"], r["kcal_truth"]) if r["valid_mass"] else None
    r["err_vol_on_pct"] = pct(r["vol_on_ml"], r["vol_truth_ml"]) if r["valid_volume"] else None
    r["err_mass_on_pct"] = pct(r["mass_on_g"], r["mass_truth_g"]) if r["valid_mass"] else None
    return r


# ----------------------------------------------------------------------------------------------------------------------------
# Statistics: plate-clustered bootstrap
# ----------------------------------------------------------------------------------------------------------------------------

def cluster_bootstrap(values: list[float], clusters: list[str], stat=np.mean, B: int = BOOT_B, seed: int = BOOT_SEED) -> dict:
    """Percentile bootstrap resampling clusters (plates).  `stat` maps a 1-D array to a number (np.mean / np.median).
    Returns {n, n_clusters, est, lo, hi, reliable} (lo / hi None below 2 clusters)."""
    v = np.asarray(values, float)
    if len(v) == 0:
        return {"n": 0, "n_clusters": 0, "est": None, "lo": None, "hi": None, "reliable": False}
    ids = sorted(set(clusters))
    est = float(stat(v))
    out = {"n": int(len(v)), "n_clusters": len(ids), "est": est, "lo": None, "hi": None, "reliable": len(ids) >= UNRELIABLE_BELOW_PLATES}
    if len(ids) < 2:
        return out
    idx = {c: np.flatnonzero(np.array(clusters) == c) for c in ids}
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(ids), size=(B, len(ids)))
    stats = np.empty(B)
    for b in range(B):
        take = np.concatenate([idx[ids[j]] for j in draws[b]])
        stats[b] = stat(v[take])
    out["lo"], out["hi"] = float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))
    return out


def cluster_t(values: list[float], clusters: list[str], level: float = 0.95) -> dict:
    """Cluster-robust (CR1) interval of a mean, with t critical values on G - 1 degrees of freedom (G = number of plates).  Used for the
    DECISION about the +-3 % claim: with about a dozen plates the percentile bootstrap covers the true value only about 91 % of the
    time (results/realsession/power_sim.json, field coverage_of_true_bias), the t interval is close to nominal."""
    from scipy import stats
    v = np.asarray(values, float)
    ids = sorted(set(clusters))
    G, N = len(ids), len(v)
    out = {"n": int(N), "n_clusters": G, "est": float(v.mean()) if N else None, "lo": None, "hi": None, "reliable": G >= UNRELIABLE_BELOW_PLATES,
           "method": "cluster-robust t (CR1), G-1 df"}
    if G < 2 or N == 0:
        return out
    m = v.mean()
    cl = np.array(clusters)
    ss = sum((v[cl == c] - m).sum() ** 2 for c in ids)
    se = math.sqrt(G / (G - 1) * ss) / N
    q = float(stats.t.ppf(0.5 + level / 2, G - 1))
    out["lo"], out["hi"] = float(m - q * se), float(m + q * se)
    return out


def verdict_within(ci: dict, margin: float = PRIMARY_MARGIN_PCT) -> str:
    lo, hi = ci.get("lo"), ci.get("hi")
    if lo is None or hi is None:
        return "NOT ESTIMABLE (fewer than 2 plates)"
    if lo > -margin and hi < margin:
        return f"CONFIRMED: the 95 % CI lies inside +-{margin:g} %"
    if lo >= margin or hi <= -margin:
        return f"REFUTED: the 95 % CI lies outside the +-{margin:g} % band"
    return f"NOT DECIDED: the 95 % CI [{lo:+.1f}, {hi:+.1f}] crosses a bound of +-{margin:g} %"


def fmt_ci(ci: dict, d: int = 1) -> str:
    if ci["est"] is None:
        return "n/a"
    if ci["lo"] is None:
        return f"{ci['est']:+.{d}f} [CI withheld: {ci['n_clusters']} plate]"
    flag = "" if ci["reliable"] else " (unreliable: < 8 plates)"
    return f"{ci['est']:+.{d}f} [{ci['lo']:+.{d}f}, {ci['hi']:+.{d}f}]{flag}"


# ----------------------------------------------------------------------------------------------------------------------------
# Item-level aggregation and the pre-registered tables
# ----------------------------------------------------------------------------------------------------------------------------

def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def item_level(rows: list[dict], mode: str, key: str, valid_key: str = "valid_volume", kinds=("food",)) -> dict[str, dict]:
    """{item_id: {"plate", "e": mean signed error over the item's valid matched scans of `mode`, "n": #scans, "abs": mean |s|}}."""
    by: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["kind"] in kinds and r["mode"] == mode and r["scan_valid"] and r[valid_key] and r.get(key) is not None:
            by[r["item_id"]].append(r)
    return {i: {"plate": rs[0]["plate_id"], "e": _mean([x[key] for x in rs]), "n": len(rs), "abs": _mean([abs(x[key]) for x in rs]),
                "shape": rs[0]["shape_class"], "name": rs[0]["food_name"]} for i, rs in by.items()}


def tables(session: dict, rows: list[dict], B: int = BOOT_B, seed: int = BOOT_SEED, results_meta: dict | None = None) -> dict:
    """All pre-registered tables as one JSON-able dict (see the markdown writer for the layout)."""
    T: dict = {}
    food = [r for r in rows if r["kind"] == "food"]
    n_valid_items = session["summary"]["valid_volume_food_items"]
    plates_valid = {i["plate_id"] for i in session["items"] if i["kind"] == "food" and i["valid_volume"]}
    T["status"] = {"valid_volume_food_items": n_valid_items, "plates_with_valid_items": len(plates_valid), "min_items": MIN_VALID_ITEMS,
                   "min_plates": MIN_PLATES, "primary_claim_allowed": n_valid_items >= MIN_VALID_ITEMS and len(plates_valid) >= MIN_PLATES,
                   "rows": len(rows), "scans_without_result": sorted({r["scan_folder"] for r in rows if r["status"] == "no result"}),
                   "runner_errors": sorted({r["scan_folder"] for r in rows if r["status"].startswith("runner error")}),
                   "items_not_found": sum(1 for r in food if r["status"] == "item not found")}
    # S0: per scan x item (the T2 layout of docs/REAL_CHECK.md)
    T["S0"] = [{k: r[k] for k in ("scan_folder", "plate_id", "mode", "repeat", "item_id", "food_name", "status", "vol_truth_ml", "vol_ml", "err_vol_pct",
                                  "vol_on_ml", "err_vol_on_pct", "mass_truth_g", "mass_g", "err_mass_pct", "mass_on_g", "err_mass_on_pct",
                                  "kcal_truth", "kcal", "err_kcal_pct", "scan_valid")} for r in food]
    # P1 / P2: primary, guided scans, FROZEN-1 (learned correction OFF)
    g = item_level(rows, "guided", "err_vol_pct")
    ids = sorted(g)
    plates = [g[i]["plate"] for i in ids]
    e = [g[i]["e"] for i in ids]
    ci_mean = cluster_t(e, plates)
    T["P1"] = {"definition": "mean over valid items of the item-level signed volume error (mean over the item's valid guided scans), %",
               "ci": ci_mean, "ci_bootstrap": cluster_bootstrap(e, plates, np.mean, B, seed), "verdict": verdict_within(ci_mean),
               "n_items": len(ids), "n_plates": len(set(plates)), "margin_pct": PRIMARY_MARGIN_PCT,
               "primary_claim_allowed": T["status"]["primary_claim_allowed"]}
    # procedure gate: the calibration object's displacement volume must agree with its geometry (LIMITS["calibration_check_pct"])
    checks = [i["calibration_check_pct"] for i in session["items"] if i["kind"] == "calibration" and i["calibration_check_pct"] is not None]
    gate = "NOT RUN" if not checks else ("PASS" if all(abs(c) <= sheet.LIMITS["calibration_check_pct"] for c in checks) else "FAIL")
    T["P1"]["procedure_gate"] = gate
    if gate == "FAIL" and T["P1"]["verdict"].startswith("CONFIRMED"):
        T["P1"]["verdict"] = "NOT CONFIRMABLE: the interval is inside the band but the displacement procedure check on the calibration object failed (" + T["P1"]["verdict"] + ")"
    scan_abs = [abs(r["err_vol_pct"]) for r in food if r["mode"] == "guided" and r["scan_valid"] and r["err_vol_pct"] is not None]
    scan_abs_pl = [r["plate_id"] for r in food if r["mode"] == "guided" and r["scan_valid"] and r["err_vol_pct"] is not None]
    item_abs = [abs(x) for x in e]
    T["P2"] = {"scan_level_abs_median": cluster_bootstrap(scan_abs, scan_abs_pl, np.median, B, seed),
               "scan_level_abs_mean": cluster_bootstrap(scan_abs, scan_abs_pl, np.mean, B, seed),
               "item_level_abs_median": cluster_bootstrap(item_abs, plates, np.median, B, seed),
               "share_within_pct": {str(m): (sum(1 for x in scan_abs if x <= m) / len(scan_abs) if scan_abs else None) for m in (3, 5, 10)},
               "n_scans": len(scan_abs)}
    # sensitivity: an item the pipeline did not find (or a scan without a result) counts as -100 %
    miss: dict[str, list[float]] = defaultdict(list)
    plate_of: dict[str, str] = {}
    for r in food:
        if r["mode"] == "guided" and r["scan_valid"] and r["valid_volume"]:
            plate_of[r["item_id"]] = r["plate_id"]
            lost = r["status"] in ("item not found", "no result") or r["status"].startswith("runner error")
            if r["err_vol_pct"] is not None:
                miss[r["item_id"]].append(r["err_vol_pct"])
            elif lost:
                miss[r["item_id"]].append(-100.0)
    ids_m = sorted(miss)
    T["P1_missing_as_minus100"] = cluster_bootstrap([_mean(miss[i]) for i in ids_m], [plate_of[i] for i in ids_m], np.mean, B, seed)
    shp = defaultdict(list)
    for i in ids:
        shp[g[i]["shape"] or "?"].append(i)
    T["P1_without_piles"] = cluster_bootstrap([g[i]["e"] for i in ids if g[i]["shape"] != "pile"], [g[i]["plate"] for i in ids if g[i]["shape"] != "pile"], np.mean, B, seed)
    T["strata_shape"] = {s: {"n_items": len(v), "mean_signed": _mean([g[i]["e"] for i in v]), "mean_abs": _mean([abs(g[i]["e"]) for i in v])}
                         for s, v in sorted(shp.items())}
    # S1: guided vs free (paired, same items)
    f = item_level(rows, "free", "err_vol_pct")
    both = sorted(set(g) & set(f))
    if both:
        d_abs = [f[i]["abs"] - g[i]["abs"] for i in both]           # free minus guided, positive = free is worse
        d_sgn = [f[i]["e"] - g[i]["e"] for i in both]
        pl = [g[i]["plate"] for i in both]
        T["S1"] = {"n_items": len(both), "n_plates": len(set(pl)),
                   "abs_error_free_minus_guided": cluster_bootstrap(d_abs, pl, np.mean, B, seed),
                   "signed_free_minus_guided": cluster_bootstrap(d_sgn, pl, np.mean, B, seed),
                   "guided_mean_abs": _mean([g[i]["abs"] for i in both]), "free_mean_abs": _mean([f[i]["abs"] for i in both]),
                   "note": "free = steep orbit only, guide hidden; guided = steep orbit + low ring with the guide: the contrast is the whole capture package"}
    else:
        T["S1"] = {"n_items": 0, "note": "no item has both a valid guided and a valid free scan"}
    # S2: mass and kcal (guided, learned correction OFF)
    gm = item_level(rows, "guided", "err_mass_pct", "valid_mass")
    gk = item_level(rows, "guided", "err_kcal_pct", "valid_mass")
    T["S2"] = {"mass": _summary_err(gm, B, seed), "kcal": _summary_err(gk, B, seed),
               "note": "mass error is against the weighed mass (mean of before and after); kcal error against weighed mass x kcal_per_100g of the sheet"}
    # S3: naming accuracy (needs a run WITHOUT oracle names)
    T["S3"] = _naming(session, rows, results_meta)
    # S4: repeatability between the guided scans
    by = defaultdict(list)
    for r in food:
        if r["mode"] == "guided" and r["scan_valid"] and r["valid_volume"] and r["vol_ml"]:
            by[r["item_id"]].append(r)
    cvs, pls, ranges = [], [], []
    for i, rs in by.items():
        if len(rs) >= 2:
            v = np.array([x["vol_ml"] for x in rs])
            cvs.append(100 * float(v.std(ddof=1) / v.mean()))
            ranges.append(100 * float((v.max() - v.min()) / v.mean()))
            pls.append(rs[0]["plate_id"])
    T["S4"] = {"n_items": len(cvs), "cv_median": cluster_bootstrap(cvs, pls, np.median, B, seed), "cv_mean": cluster_bootstrap(cvs, pls, np.mean, B, seed),
               "range_pct_max": max(ranges) if ranges else None,
               "reference": "frame-subset CV about 1 % and between-scan SD about 5 %: results/realcheck/sizing.json (2 scans, 4 items)"}
    # S5: learned correction ON vs OFF (labelled aside)
    on = item_level(rows, "guided", "err_vol_on_pct")
    both_on = sorted(set(g) & set(on))
    if both_on:
        d = [on[i]["abs"] - g[i]["abs"] for i in both_on]
        T["S5"] = {"label": "ASIDE (not part of FROZEN-1): learned correction ON vs OFF", "n_items": len(both_on),
                   "abs_error_on_minus_off": cluster_bootstrap(d, [g[i]["plate"] for i in both_on], np.mean, B, seed),
                   "signed_on": cluster_bootstrap([on[i]["e"] for i in both_on], [g[i]["plate"] for i in both_on], np.mean, B, seed)}
    else:
        T["S5"] = {"label": "ASIDE: learned correction ON vs OFF", "n_items": 0, "note": "the runner did not report the ON value"}
    # controls and calibration
    ctrl = [r for r in rows if r["kind"] == "control" and r["scan_valid"]]
    done = [r for r in ctrl if r["false_items"] is not None]
    T["controls"] = {"scans": len(ctrl), "scans_without_result": len(ctrl) - len(done), "scans_with_false_items": sum(1 for r in done if r["false_items"] > 0),
                     "false_items": sum(r["false_items"] for r in done), "false_volume_ml": [round(r["false_volume_ml"], 1) for r in done]}
    cal = [r for r in rows if r["kind"] == "calibration" and r["scan_valid"] and r["err_vol_pct"] is not None]
    T["calibration"] = {"n_scans": len(cal), "signed_err_pct": [round(r["err_vol_pct"], 2) for r in cal],
                        "procedure_check_pct": [i["calibration_check_pct"] for i in session["items"] if i["kind"] == "calibration"]}
    return T


def _summary_err(d: dict[str, dict], B: int, seed: int) -> dict:
    ids = sorted(d)
    pl = [d[i]["plate"] for i in ids]
    return {"n_items": len(ids), "signed": cluster_bootstrap([d[i]["e"] for i in ids], pl, np.mean, B, seed),
            "abs_median": cluster_bootstrap([abs(d[i]["e"]) for i in ids], pl, np.median, B, seed)}


def _naming(session: dict, rows: list[dict], results_meta: dict | None) -> dict:
    meta = results_meta or {}
    if meta.get("names_given", True):
        return {"status": "NOT AVAILABLE: the runner was given the true item names (oracle names); naming accuracy needs an end-to-end run without them",
                "n_items": 0}
    # end-to-end run: every item of every valid guided scan is a trial; a missed item or a failed scan is a miss; a hit is a predicted name equal to
    # the true name or an alias after normalisation (matching by name first, so an item matched only by the volume assignment is a miss)
    hits, n = 0, 0
    alias = {i["item_id"]: i.get("name_aliases", []) for i in session["items"]}
    for r in rows:
        if r["kind"] == "food" and r["mode"] == "guided" and r["scan_valid"]:
            n += 1
            if r["pred_name"]:
                names = {sheet.norm_name(r["food_name"])} | {sheet.norm_name(a) for a in alias.get(r["item_id"], [])}
                hits += sheet.norm_name(r["pred_name"]) in names
    return {"status": "ok", "n_items": n, "accuracy": hits / n if n else None}


# ----------------------------------------------------------------------------------------------------------------------------
# T2 comparison and markdown
# ----------------------------------------------------------------------------------------------------------------------------

def compare_with_realcheck_t2(rows: list[dict], tables_json: str | Path, tol: float = 1e-6) -> dict:
    """The per-scan volumes / masses of S0 against T2 of docs/REAL_CHECK.md (results/realcheck/tables.json["T2"])."""
    t2 = json.loads(Path(tables_json).read_text())["T2"]
    diffs, n = [], 0
    for key, v in t2.items():
        scan, item = key.split("|")
        r = next((x for x in rows if x["scan_folder"] == scan and x["food_name"] == item and x["kind"] == "food"), None)
        if r is None:
            diffs.append((key, "no row"))
            continue
        n += 1
        for a, b, label in ((r["vol_ml"], v["raw"], "raw"), (r["vol_on_ml"], v["corr"], "corr"), (r["mass_g"], v["mass_raw"], "mass_raw"),
                            (r["mass_on_g"], v["mass_corr"], "mass_corr")):
            if a is None or abs(a - b) > tol * max(1.0, abs(b)):
                diffs.append((key, f"{label}: score {a} vs T2 {b}"))
    return {"n_compared": n, "n_in_t2": len(t2), "mismatches": diffs, "match": not diffs and n == len(t2)}


def write_markdown(T: dict, session: dict, label: str) -> str:
    L: list[str] = []
    st = T["status"]
    L += [f"# Real-session tables ({label})", "",
          f"Valid food items (volume truth usable): {st['valid_volume_food_items']} on {st['plates_with_valid_items']} plates; "
          f"pre-registered minimum for the primary claim: {st['min_items']} items on {st['min_plates']} plates -> "
          f"**{'primary claim allowed' if st['primary_claim_allowed'] else 'BELOW THE MINIMUM: every number below is exploratory'}**.",
          f"Scans without a runner result: {len(st['scans_without_result'])}; runner errors: {len(st['runner_errors'])}; items the pipeline did not find: {st['items_not_found']}.", ""]
    L += ["## S0. Per scan and item (layout of docs/REAL_CHECK.md T2; learned correction OFF = FROZEN-1, ON shown for the aside)", "",
          "| scan | plate | mode | item | status | truth mL | volume mL | err % | volume ON mL | err ON % | truth g | mass g | err % | mass ON g | err ON % | kcal err % |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    f1 = lambda x, d=1: "n/a" if x is None else f"{x:.{d}f}"           # noqa: E731
    f1s = lambda x, d=1: "n/a" if x is None else f"{x:+.{d}f}"         # noqa: E731
    for r in T["S0"]:
        L.append(f"| {r['scan_folder']} | {r['plate_id']} | {r['mode']}{r['repeat']} | {r['food_name']} | {r['status']} | {f1(r['vol_truth_ml'])} | {f1(r['vol_ml'])} | "
                 f"{f1s(r['err_vol_pct'])} | {f1(r['vol_on_ml'])} | {f1s(r['err_vol_on_pct'])} | {f1(r['mass_truth_g'])} | {f1(r['mass_g'])} | "
                 f"{f1s(r['err_mass_pct'])} | {f1(r['mass_on_g'])} | {f1s(r['err_mass_on_pct'])} | {f1s(r['err_kcal_pct'])} |")
    p1, p2 = T["P1"], T["P2"]
    L += ["", "## P1. PRIMARY: signed volume error of FROZEN-1 against the displacement volume (guided scans)", "",
          f"Mean signed error over {p1['n_items']} items on {p1['n_plates']} plates (item-level = mean of the item's valid guided scans), plate-clustered 95 % CI "
          f"(cluster-robust t, the decision interval): **{fmt_ci(p1['ci'])} %**; plate bootstrap CI (repo standard, under-covers with few plates): {fmt_ci(p1['ci_bootstrap'])} %.  "
          f"Displacement procedure check (calibration object): {p1['procedure_gate']}.  "
          f"Claim 'within +-{PRIMARY_MARGIN_PCT:g} %': **{p1['verdict']}**."
          + ("" if p1["primary_claim_allowed"] else "  (Below the minimum number of valid items: this is not the pre-registered claim.)"),
          f"Sensitivity: items the pipeline did not find counted as -100 %: {fmt_ci(T['P1_missing_as_minus100'])}; piles excluded: {fmt_ci(T['P1_without_piles'])}.", ""]
    L += ["## P2. PRIMARY: absolute volume error", "",
          f"Scan level (guided, n = {p2['n_scans']}): median {fmt_ci(p2['scan_level_abs_median']).replace('+', '')} %, mean {fmt_ci(p2['scan_level_abs_mean']).replace('+', '')} %; "
          f"item level median {fmt_ci(p2['item_level_abs_median']).replace('+', '')} %; share within 3 / 5 / 10 %: "
          + " / ".join("n/a" if v is None else f"{100 * v:.0f} %" for v in p2["share_within_pct"].values()) + ".", ""]
    L += ["### Strata by shape class (descriptive, no CI)", "", "| shape | items | mean signed % | mean abs % |", "|---|---|---|---|"]
    for s, v in T["strata_shape"].items():
        L.append(f"| {s} | {v['n_items']} | {f1s(v['mean_signed'])} | {f1(v['mean_abs'])} |")
    s1 = T["S1"]
    L += ["", "## S1. Guided vs free (paired, same items)", ""]
    if s1["n_items"]:
        L += [f"{s1['n_items']} items on {s1['n_plates']} plates.  Mean absolute error free minus guided (positive = free is worse): {fmt_ci(s1['abs_error_free_minus_guided'])} points; "
              f"signed free minus guided: {fmt_ci(s1['signed_free_minus_guided'])} points.  Guided mean |err| {f1(s1['guided_mean_abs'])} %, free {f1(s1['free_mean_abs'])} %.  {s1['note']}."]
    else:
        L += [s1["note"] + "."]
    s2 = T["S2"]
    L += ["", "## S2. Mass and kcal against the weighed mass (guided, learned correction OFF)", "",
          f"Mass: n = {s2['mass']['n_items']} items, mean signed {fmt_ci(s2['mass']['signed'])} %, median |err| {fmt_ci(s2['mass']['abs_median']).replace('+', '')} %.  "
          f"kcal: n = {s2['kcal']['n_items']}, mean signed {fmt_ci(s2['kcal']['signed'])} %, median |err| {fmt_ci(s2['kcal']['abs_median']).replace('+', '')} %.  {s2['note']}.", ""]
    s3 = T["S3"]
    L += ["## S3. Naming accuracy", "", s3["status"] if s3["n_items"] == 0 else f"{s3['n_items']} items, exact normalised name or alias: {100 * s3['accuracy']:.0f} %.", ""]
    s4 = T["S4"]
    L += ["## S4. Repeatability between the guided scans", "",
          f"{s4['n_items']} items with at least 2 valid guided scans; median CV {fmt_ci(s4['cv_median']).replace('+', '')} %, mean CV {fmt_ci(s4['cv_mean']).replace('+', '')} %, "
          f"largest range / mean {f1(s4['range_pct_max'])} %.  Reference: {s4['reference']}.", ""]
    s5 = T["S5"]
    L += [f"## S5. {s5['label']}", ""]
    L += [(f"{s5['n_items']} items: mean absolute error ON minus OFF {fmt_ci(s5['abs_error_on_minus_off'])} points; mean signed error ON {fmt_ci(s5['signed_on'])} %.")
          if s5["n_items"] else s5.get("note", "")]
    c, k = T["controls"], T["calibration"]
    L += ["", "## Controls and calibration", "",
          f"Empty-plate controls: {c['scans']} valid scans ({c['scans_without_result']} without a runner result), {c['scans_with_false_items']} with a false item "
          f"({c['false_items']} false items, volumes {c['false_volume_ml']} mL).  "
          f"Calibration object: {k['n_scans']} valid scans, signed error {k['signed_err_pct']} %; displacement vs geometry {[None if x is None else round(x, 2) for x in k['procedure_check_pct']]} %.", ""]
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# Power simulation (the number behind MIN_VALID_ITEMS)
# ----------------------------------------------------------------------------------------------------------------------------

def simulate_power(n_plates: int, items_per_plate: int, sd_pct: float, bias_pct: float, rho: float, sims: int = 1000, B: int = 1000,
                   seed: int = 1, margin: float = PRIMARY_MARGIN_PCT) -> dict:
    """Chance of CONFIRMING (whole 95 % interval inside +-margin) and of REFUTING the claim, and the coverage of the true bias, for the
    decision interval (cluster-robust t) and for the plate bootstrap, with true bias `bias_pct`, total item SD `sd_pct`, intra-plate
    correlation `rho` (variance share of a plate effect).  Normal errors; an assumption, not a measurement."""
    from scipy import stats
    rng = np.random.default_rng(seed)
    var_p, var_i = rho * sd_pct ** 2, (1 - rho) * sd_pct ** 2
    q = float(stats.t.ppf(0.975, n_plates - 1))
    c = {"t": [0, 0, 0], "boot": [0, 0, 0]}                    # inside, outside, covers
    N = n_plates * items_per_plate
    for _ in range(sims):
        pe = rng.normal(0, math.sqrt(var_p), n_plates)
        x = bias_pct + pe[:, None] + rng.normal(0, math.sqrt(var_i), (n_plates, items_per_plate))
        m = x.mean()
        se = math.sqrt(n_plates / (n_plates - 1) * float(((x - m).sum(1) ** 2).sum())) / N
        for key, (lo, hi) in (("t", (m - q * se, m + q * se)),):
            c[key][0] += (lo > -margin) and (hi < margin)
            c[key][1] += (lo >= margin) or (hi <= -margin)
            c[key][2] += lo <= bias_pct <= hi
        plate_sum = x.sum(1)
        draws = rng.integers(0, n_plates, size=(B, n_plates))
        means = plate_sum[draws].sum(1) / (n_plates * items_per_plate)
        lo, hi = np.percentile(means, 2.5), np.percentile(means, 97.5)
        c["boot"][0] += (lo > -margin) and (hi < margin)
        c["boot"][1] += (lo >= margin) or (hi <= -margin)
        c["boot"][2] += lo <= bias_pct <= hi
    plate_mean_sd = math.sqrt(var_p + var_i / items_per_plate)
    return {"n_plates": n_plates, "items_per_plate": items_per_plate, "sd_pct": sd_pct, "bias_pct": bias_pct, "rho": rho, "sims": sims, "boot": B,
            "expected_halfwidth_pct": q * plate_mean_sd / math.sqrt(n_plates),
            "p_confirm": c["t"][0] / sims, "p_refute": c["t"][1] / sims, "coverage_of_true_bias": c["t"][2] / sims,
            "p_confirm_bootstrap": c["boot"][0] / sims, "p_refute_bootstrap": c["boot"][1] / sims, "coverage_bootstrap": c["boot"][2] / sims}


def power_table(sizing_json: str | Path | None = None) -> dict:
    """Simulated chance of CONFIRMING (whole 95 % CI inside +-3 %) and of REFUTING the claim, by design size, true bias, plate
    correlation and error SD.  The SDs come from results/realcheck/sizing.json (N = 4 scan-item pairs, 2 scans: a rough guide):
    the item-level error is a mean over 3 guided scans, so the best case is the between-scan SD / sqrt(3); the measured single-scan
    spread `signed_err_sd`; and that x 1.5 as in docs/REAL_CHECK.md section 6."""
    sz = {"signed_err_sd": 4.757618150577204, "between_scan_sd_pct": 4.982079098958021}
    if sizing_json and Path(sizing_json).exists():
        sz = json.loads(Path(sizing_json).read_text())
    scen = [("best case: between-scan SD / sqrt(3)", sz["between_scan_sd_pct"] / math.sqrt(3)),
            ("signed_err_sd", sz["signed_err_sd"]), ("signed_err_sd x 1.5", 1.5 * sz["signed_err_sd"])]
    out = {"sd_source": "results/realcheck/sizing.json", "scenarios": [{"name": n, "sd": v} for n, v in scen], "cells": []}
    for plates in (12, 11, 10, 9, 6):
        for name, sd in scen:
            for bias in (0.0, 1.0, 2.0, 3.0, 4.0):
                for rho in (0.0, 0.3):
                    c = simulate_power(plates, 2, sd, bias, rho, seed=1000 * plates + int(round(sd * 100)) + 7 * int(bias * 10) + int(rho * 10))
                    c["scenario"] = name
                    out["cells"].append(c)
    return out


GRID_DESIGNS = ((12, 2), (18, 2), (24, 2), (36, 2), (12, 3))     # (plates G, items per plate); the registered design is (12, 2)
GRID_MARGINS = (3.0, 5.0)                                            # claim bands: the registered +-3 % and the option +-5 %
GRID_BIASES = (0.0, 1.0, 2.0, 3.0, 4.0)
GRID_RHO = 0.3                                                       # as section 7 of the pre-registration


def power_grid(sizing_json: str | Path | None = None, sims: int = 4000, B: int = 1000, designs=GRID_DESIGNS, margins=GRID_MARGINS,
               biases=GRID_BIASES, rho: float = GRID_RHO) -> dict:
    """Design options for the owner: the section 7 simulation (same model, same three SDs, plate correlation `rho`, normal errors, the t
    decision interval) on a grid of designs (plates x items per plate) and claim bands.  Per cell: chance of confirming, of refuting, and
    the expected CI half-width (it does not depend on the bias or the band; the value at bias 0 is the one reported).  The seed of a cell
    does not depend on the band, so both bands see the same simulated sessions (confirm at +-5 % >= confirm at +-3 % by construction),
    and for items_per_plate = 2 it is the seed of `power_table`: with sims = 1000, B = 1000 the (12, 2) cells at +-3 % equal those of
    results/realsession/power_sim.json (a larger `sims` extends the same random stream)."""
    sz = {"signed_err_sd": 4.757618150577204, "between_scan_sd_pct": 4.982079098958021}
    if sizing_json and Path(sizing_json).exists():
        sz = json.loads(Path(sizing_json).read_text())
    scen = [("best case: between-scan SD / sqrt(3)", sz["between_scan_sd_pct"] / math.sqrt(3)),
            ("signed_err_sd", sz["signed_err_sd"]), ("signed_err_sd x 1.5", 1.5 * sz["signed_err_sd"])]
    out = {"sd_source": "results/realcheck/sizing.json", "scenarios": [{"name": n, "sd": v} for n, v in scen], "rho": rho, "sims": sims, "boot": B,
           "designs": [list(d) for d in designs], "margins": list(margins), "biases": list(biases), "cells": []}
    for plates, ipp in designs:
        for name, sd in scen:
            for bias in biases:
                seed = 1000 * plates + int(round(sd * 100)) + 7 * int(bias * 10) + int(rho * 10) + 100000 * (ipp - 2)
                for margin in margins:
                    c = simulate_power(plates, ipp, sd, bias, rho, sims=sims, B=B, seed=seed, margin=margin)
                    c["scenario"], c["margin_pct"], c["seed"] = name, margin, seed
                    out["cells"].append(c)
    return out


def power_grid_markdown(res: dict) -> str:
    """Tables of `power_grid`: one per claim band; rows = design x error SD; columns = true bias (confirm / refute) and the half-width."""
    cells = res["cells"]
    sims = res["sims"]
    lines = [f"# Design options: simulated chance of deciding the claim (confirm / refute)\n",
             f"`python3 -m eval.realsession_score power --grid` (from `pipeline/`).  Model of section 7 of `docs/REAL_SESSION_PREREG.md`: plate correlation "
             f"{res['rho']:g}, normal errors, the cluster-robust t decision interval, {sims} simulated sessions per cell (Monte Carlo SE of a chance "
             f"at most {100 * 0.5 / math.sqrt(sims):.1f} points), fixed seeds.  Error SD of the item mean (three scans averaged), from "
             f"`{res['sd_source']}`: " + ", ".join(f"{s['sd']:.1f} % ({s['name']})" for s in res["scenarios"]) + ".  Design = plates x food items per plate "
             "(items on one plate share its plate effect; the number of scans per plate does not change).  Half-width = expected half-width of the "
             "95 % interval (t quantile x SD of the plate mean / sqrt(plates)); it does not depend on the true bias or the band.\n"]
    for margin in res["margins"]:
        lines.append(f"\n## Claim band +-{margin:g} %\n")
        lines.append("| design (plates x items) | error SD | " + " | ".join(f"bias {b:g} %" for b in res["biases"]) + " | half-width |")
        lines.append("|---|---|" + "---|" * (len(res["biases"]) + 1))
        for plates, ipp in res["designs"]:
            for sc in res["scenarios"]:
                row = {c["bias_pct"]: c for c in cells if c["n_plates"] == plates and c["items_per_plate"] == ipp and c["margin_pct"] == margin
                       and c["scenario"] == sc["name"]}
                hw = row[res["biases"][0]]["expected_halfwidth_pct"]
                lines.append(f"| {plates} x {ipp} | {sc['sd']:.1f} % | " + " | ".join(f"{row[b]['p_confirm']:.2f} / {row[b]['p_refute']:.2f}" for b in res["biases"])
                             + f" | {hw:.1f} % |")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score")
    s.add_argument("--items", type=Path, required=True)
    s.add_argument("--scans", type=Path, required=True)
    s.add_argument("--plates", type=Path)
    s.add_argument("--scans-root", type=Path)
    s.add_argument("--results", type=Path, required=True, help="runner results (see read_runner_results)")
    s.add_argument("--tag", default="base")
    s.add_argument("--arm-guided", help="FROZEN-1 runner ROOT layout: arm read for the guided scans (e.g. FROZEN1)")
    s.add_argument("--arm-free", help="arm read for the free scans (e.g. SEG: the same stack on a stock steep-orbit capture); default = --arm-guided")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--label", default="")
    s.add_argument("--match", default="auto", choices=["auto", "name", "hybrid", "assign"],
                   help="auto: by name when the runner was given the true names (oracle), else hybrid (name first, leftovers by volume assignment)")
    s.add_argument("--boot", type=int, default=BOOT_B)
    s.add_argument("--seed", type=int, default=BOOT_SEED)
    s.add_argument("--compare-realcheck", type=Path, help="results/realcheck/tables.json: check S0 against T2")
    p = sub.add_parser("power")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--sizing", type=Path, default=Path("results/realcheck/sizing.json"))
    p.add_argument("--grid", action="store_true",
                   help="design options instead of the section 7 table: plates 12/18/24/36 x 2 items and 12 x 3, bands +-3 and +-5 %%; writes --out and its .md")
    p.add_argument("--sims", type=int, default=4000, help="simulated sessions per cell, with --grid")
    a = ap.parse_args(argv)
    if a.cmd == "power" and a.grid:
        res = power_grid(a.sizing, sims=a.sims)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        a.out.with_suffix(".md").write_text(power_grid_markdown(res))
        print(f"wrote {a.out} and {a.out.with_suffix('.md')} ({len(res['cells'])} cells)")
        return 0
    if a.cmd == "power":
        res = power_table(a.sizing)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(res, indent=1))
        print(f"wrote {a.out} ({len(res['cells'])} cells)")
        return 0
    session = sheet.validate_session(a.items, a.scans, a.plates, a.scans_root)
    if session["errors"]:
        print(f"{len(session['errors'])} sheet errors: run `python -m eval.realsession_sheet validate` and fix them first", file=sys.stderr)
        for i in session["errors"][:10]:
            print(f"  {i['where']} / {i['field']}: {i['msg']}", file=sys.stderr)
        return 2
    results = read_session_results(a.results, session, tag=a.tag, arm_guided=a.arm_guided, arm_free=a.arm_free)
    names_given = all(v.get("names_given", True) for v in results.values()) if results else True
    how = a.match if a.match != "auto" else ("name" if names_given else "hybrid")
    rows = build_rows(session, results, how)
    meta = {"names_given": names_given, "match": how}
    T = tables(session, rows, a.boot, a.seed, meta)
    if a.compare_realcheck:
        T["compare_realcheck_T2"] = compare_with_realcheck_t2(rows, a.compare_realcheck)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "tables.json").write_text(json.dumps(T, indent=1, default=str))
    md = write_markdown(T, session, a.label or str(a.results))
    if a.compare_realcheck:
        c = T["compare_realcheck_T2"]
        md += (f"\n## Check against docs/REAL_CHECK.md table T2\n\n{c['n_compared']} of {c['n_in_t2']} scan-item rows compared (volume and mass, learned correction OFF and ON): "
               f"**{'MATCH' if c['match'] else 'MISMATCH ' + str(c['mismatches'])}**.\n")
    (a.out / "tables.md").write_text(md)
    print(md[:1800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
