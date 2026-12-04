"""Dual-estimator job of the posereal study (docs/POSE_REALISTIC.md amendment A2 item 3): aggregation.  numpy / scipy (+ pandas through `eval.corrfit_dual_collect`) only, runs locally on copied JSONs.

    python -m eval.par_dual_agg agg  --dual-root ROOT [--arms T0,T2,T6s,T6] [--t0 CSV] [--published CSV] [--scenes FILE|ids] [--out results/par_posereal] [--boot 2000] [--show-on-stop]
    python -m eval.par_dual_agg gate --dual-root ROOT --arms T2 --scenes SID [--published CSV] [--strict] [--out FILE]        (G5 of one task: exit 0 PASS / PASS_ENV_DRIFT / NA, 3 STOP on the grade, 4 --strict: a requested scene has no dual result)

The job.  `eval.corrfit_dual_run --paths --list L --out $S/par/dual/<arm> --poses pipeline --depth pipeline --masks gt` (unchanged) on the ORIGINAL scans of T2, T6s and T6
(`$S/lowring/arms/<arm>/scans/<scene>`, 21 plates): per item the shipped volume (`volume=auto`), the forced-carve volume and the plane-closing volume.  ROOT/<arm>/<TAG>/<scene>.json are its outputs; they
are collected with `eval.corrfit_dual_collect.collect` (library, unchanged), which makes one row per item with the columns of the committed DEV-40 file `results/corrfit_dual/dual_dev_items.csv`
(dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane, true_vol_ml, ...): T0 is that file (the stock scans ARE the T0 scans: `results/par_posereal/gate_fixed_offline.md` section 1.4), so T0 and the
other arms go through the same code.

What it reports (rung B, plates, GT masks, oracle names, correction off; strict per-item APE = 100 |V - V_gt| / V_gt, signed bias = 100 (V - V_gt) / V_gt):
  * per arm and policy (shipped gate | always carve | always plane): the median APE and the median signed bias with scene-clustered 95 % intervals (`eval.lowring_agg.boot_stat` / `paired_delta`
    by import: 2000 scene resamples, seed 0), and the shipped gate's path counts;
  * the paired differences always carve - shipped and always plane - shipped per arm (same items);
  * T2 - T0 and T6 - T2 under each policy (paired on the items both arms share).
Gate G5, graded like G2 (A1.7 and A3.1, `eval.par_posereal_agg.grade`) on the PUBLISHED ITEM SET (A4 item 1): the dual job's stock volume equals the published total of results/lowring/dev/items.csv per
published item (carve / plane path, `total_ml` within 1e-6 mL; ENV-DRIFT within 0.1 % of the item's volume V_final).  A job item the published rows do not list (the dual runner reports every kept item,
`eval.surfbias_run` skips an item without a plane capture: T6s s902016 item 3) is LISTED in the gate record and left out of every table; a published item the job lacks is a STOP for that arm.  A STOP of an
arm withholds that arm's rows and every contrast with it (no number of it is read; the others are covered by their own arms' gates).  `--g5-extra-items stop` grades the item set as G2 does (the extra
item is then a STOP; diagnosis only).  `--show-on-stop` prints the withheld rows for diagnosis, flagged.  The tables use the published items (V_gt of the published row).  Descriptive only: no label, no
threshold (A2: sections 4 and 5 and the labels are unchanged).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

from eval import lowring_agg as LA
from eval import par_posereal_agg as AG

REPO = Path(__file__).resolve().parents[2]
T0_CSV = REPO / "results" / "corrfit_dual" / "dual_dev_items.csv"
DEFAULT_OUT = REPO / "results" / "par_posereal"
TAG = "dual_ppipeline_dpipeline_adopted"          # eval.corrfit_dual_run.tag_of("pipeline", "pipeline", "adopted", "gt"): the directory of the per-scene jsons under <out>/<arm>/
ARMS = ("T0", "T2", "T6s", "T6")
DUAL_ARMS = ("T2", "T6s", "T6")                    # the arms the job runs (T0 is the committed file)
POLICIES = ("shipped", "carve", "plane")
POLICY_NAME = {"shipped": "shipped gate", "carve": "always carve", "plane": "always plane"}
CONTRASTS = (("T2", "T0"), ("T6", "T2"))
BOOT = 2000
RUNG = "B"
G5_EXTRA_ITEMS = "report"      # A4 item 1: G5 is graded on the published item set: a job item the published rows do not list is listed and left out of every table (the one known case: the dual runner reports
#                                every kept item, `eval.surfbias_run` skips s902016 item 3 of T6s at rung B with "no capture"); a published item the job lacks is a STOP.  "stop" (`--g5-extra-items stop` of agg / gate,
#                                diagnosis only) grades the item set as G2 does: the extra item is then a STOP.


# ------------------------------------------------------------------------------------------------------------- rows
def _num(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _flag(v) -> bool:
    return str(v).strip().lower() in ("1", "1.0", "true")


def canon(r: dict) -> dict:
    """One row of the collector's items table (a csv row of the committed file or a record of `corrfit_dual_collect.collect`) in the form used here."""
    return {"scene": str(r["scene"]), "id": int(float(r["item_id"])), "name": str(r.get("name", "")), "dish": str(r.get("dish", "")), "gt": _num(r.get("true_vol_ml")), "n_gt": _num(r.get("n_gt")),
            "scored": _flag(r.get("scored")), "stock": _num(r.get("dual_v_stock")), "carve": _num(r.get("dual_v_carve")), "plane": _num(r.get("dual_v_plane")), "path_plane": _flag(r.get("dual_path_plane")),
            "sigma_mm": _num(r.get("dual_sigma_mm")), "why": str(r.get("dual_gate_why", ""))}


def eligible(r: dict) -> bool:
    """Items the published rows can contain: exactly one scored GT owner (`eval.surfbias_run.score_scene`: `len(own) == 1`)."""
    return bool(r["scored"]) and r["n_gt"] == 1 and math.isfinite(r["gt"])


def load_t0(path=T0_CSV, scenes=None) -> list:
    """The T0 rows: the committed dual-estimator run of the DEV-40 scenes (the stock scans = the T0 scans), restricted to `scenes`."""
    want = None if scenes is None else set(scenes)
    with open(path, newline="") as f:
        rows = [canon(r) for r in csv.DictReader(f)]
    return [r for r in rows if want is None or r["scene"] in want]


def load_arm(root, arm: str, scenes=None) -> tuple:
    """The rows of one arm of the dual job: ROOT/<arm>/<TAG>/<scene>.json through `eval.corrfit_dual_collect.collect` (library, unchanged).  -> (rows, info); info = {errors, missing, n_files}."""
    from eval import corrfit_dual_collect as C
    d = Path(root) / arm
    if not (d / TAG).is_dir():
        return [], {"errors": {}, "missing": sorted(scenes or []), "n_files": 0, "dir": str(d / TAG), "found": False}
    it, _, _, rep = C.collect(d, TAG, scenes)
    rows = [canon(r) for r in it.to_dict("records")]
    return rows, {"errors": rep.get("errors", {}), "missing": rep.get("missing", []), "n_files": rep.get("n_files", 0), "dir": str(d / TAG), "found": True}


def new_rows(rows: list, pub_B: dict) -> dict:
    """{(scene, id): row} of the dual stock volumes in the form of the published rows, for the gate: total_ml = V_stock - V_gt (V_gt of the published row when there is one, else the job's own truth),
    path = plane when the stock gate chose plane closing."""
    out = {}
    for r in rows:
        if not eligible(r):
            continue
        k = (r["scene"], r["id"])
        gt = float(pub_B[k]["gt_ml"]) if k in pub_B else r["gt"]
        out[k] = {"scene": r["scene"], "id": r["id"], "total_ml": r["stock"] - gt, "gt_ml": gt, "path": "plane" if r["path_plane"] else "carve", "name": r["name"], "gt_job": r["gt"]}
    return out


def policy_tables(rows: list, pub_B: dict) -> tuple:
    """X[policy][RUNG][(scene, id)] = {total_ml, gt_ml, scene, id, path}: the three estimator policies on the items of `rows` that have a published counterpart (V_gt of the published row, so that the shipped
    policy IS the published rows when the gate holds) and finite volumes under all three policies.  -> (X, info) with the counts of what was left out."""
    X = {p: {RUNG: {}} for p in POLICIES}
    info = {"n_rows": len(rows), "not_eligible": 0, "no_published_row": 0, "nan_volume": 0}
    for r in rows:
        if not eligible(r):
            info["not_eligible"] += 1
            continue
        k = (r["scene"], r["id"])
        if k not in pub_B:
            info["no_published_row"] += 1
            continue
        if not all(math.isfinite(r[c]) for c in ("stock", "carve", "plane")):
            info["nan_volume"] += 1
            continue
        gt = float(pub_B[k]["gt_ml"])
        for p, col, path in (("shipped", "stock", "plane" if r["path_plane"] else "carve"), ("carve", "carve", "carve"), ("plane", "plane", "plane")):
            X[p][RUNG][k] = {"total_ml": r[col] - gt, "gt_ml": gt, "scene": r["scene"], "id": r["id"], "path": path}
    return X, info


# ------------------------------------------------------------------------------------------------------------- gate G5
def grade_arm(rows: list, pub_B: dict, scenes, extra_items: str | None = None) -> dict:
    """G5 of one arm: `eval.par_posereal_agg.grade` of the dual stock volumes against the published rung-B rows on the scenes that have a dual result, plus the checks of the truth and the item names.
    extra_items (default G5_EXTRA_ITEMS = "report", A4 item 1): "report" = graded on the published item set: job items the published rows do not list are listed (`extra_items`, `extra_items_tolerated`),
    never graded and never tabulated, while a published item the job lacks is a STOP; "stop" = the item set is graded as in G2 (an extra job item is then a STOP; diagnosis only)."""
    mode = extra_items or G5_EXTRA_ITEMS
    if mode not in ("stop", "report"):
        raise ValueError(f"unknown G5 extra-items mode {mode!r} (stop | report)")
    have = {r["scene"] for r in rows} & set(scenes)
    new = new_rows(rows, pub_B)
    g = AG.grade(pub_B, new, have)
    both = [k for k in new if k in pub_B and k[0] in have]
    g["max_abs_diff_gt_ml"] = max((abs(float(pub_B[k]["gt_ml"]) - new[k]["gt_job"]) for k in both), default=None)
    g["name_mismatches"] = sum(1 for k in both if str(pub_B[k].get("name")) != new[k]["name"])
    g["scenes_missing"] = sorted(set(scenes) - have)
    # A4 item 1: the grade is that of the published item set.  The items the job reports that the published rows do not list (e.g. an item `eval.surfbias_run` skips with "no capture": the dual runner
    # reports every kept item) are listed with their stock volume and never enter a grade or a table; a published item the job lacks is a STOP (`AG.grade`: item set).
    extra = sorted(k for k in new if k not in pub_B and k[0] in have)
    g["extra_items"] = [{"scene": k[0], "id": k[1], "stock_ml": new[k]["total_ml"] + new[k]["gt_ml"], "path": new[k]["path"]} for k in extra]
    sub = AG.grade(pub_B, {k: v for k, v in new.items() if k in pub_B}, have)
    g["status_on_published_items"] = sub["status"]
    g["max_abs_diff_ml_published_items"] = sub.get("max_abs_diff_ml")
    g["extra_items_mode"], g["extra_items_tolerated"] = mode, False
    if mode == "report" and extra and g["status"] == "STOP" and sub["status"] in ("PASS", "PASS_ENV_DRIFT"):
        g["status"], g["extra_items_tolerated"] = sub["status"], True
    if g["status"] == "NA" and any(k[0] in have for k in pub_B):          # published items on the scenes the job reports and not one of them in the job output: missing, not "nothing to compare"
        g["status"], g["why"] = "STOP", "none of the published items of the scenes with a dual result is in the job output"
    keys = [(r["scene"], r["id"]) for r in rows if eligible(r) and r["scene"] in have]
    g["duplicate_items"] = [list(k) for k in sorted({k for k in keys if keys.count(k) > 1})]
    if g["duplicate_items"]:                                  # the dict of items would keep the last row silently: never graded as if it were one item
        g["status"] = "STOP"
    return g


def run_g5(per_arm_rows: dict, R_pub: dict, arms, scenes, infos: dict | None = None, strict: bool = False, extra_items: str | None = None) -> dict:
    """G5, graded like G2: PASS / PASS_ENV_DRIFT / STOP per arm (NA when an arm has nothing to compare), the worst over the arms overall.  `strict` (the task gate): a requested scene without a valid
    result is a STOP."""
    per = {}
    for a in arms:
        r = grade_arm(per_arm_rows.get(a, []), R_pub.get(a, {}).get(RUNG, {}), scenes, extra_items)
        err = (infos or {}).get(a, {}).get("errors") or {}
        if err:
            r["errors"] = {s: str(m)[:200] for s, m in err.items()}
        if strict and r["scenes_missing"]:
            r["status"] = "STOP"
            r["why"] = "requested scenes without a valid dual result: " + ",".join(r["scenes_missing"])
        per[a] = r
    status = AG._worst([v["status"] for v in per.values()])
    return {"status": status, "env_drift": any(v["status"] == "PASS_ENV_DRIFT" for v in per.values()), "stop": any(v["status"] == "STOP" for v in per.values()), "per_arm": per}


# ------------------------------------------------------------------------------------------------------------- statistics
def _trip(t) -> list:
    return [float(x) for x in t]


def stats_one(X: dict, name: str, scenes, boot: int) -> dict:
    """Median strict APE and median signed bias of one policy of one arm with scene-clustered intervals (the form of gate_fixed_offline.policy_stats)."""
    ks = sorted(k for k in X[name][RUNG] if k[0] in scenes)
    if not ks:
        return {"n": 0}
    a = np.array([LA.ape(X[name][RUNG][k]) for k in ks])
    s = np.array([LA.signed(X[name][RUNG][k]) for k in ks])
    return {"n": len(ks), "n_scenes": len({k[0] for k in ks}), "ape": _trip(LA.boot_stat(LA.by_scene(ks, a), lambda x: float(np.median(x[0])), boot)),
            "signed": _trip(LA.boot_stat(LA.by_scene(ks, s), lambda x: float(np.median(x[0])), boot)), "mean_ape": float(a.mean())}


def paired(X: dict, a: str, b: str, scenes, boot: int) -> dict:
    """a - b on the items both have (`eval.lowring_agg.paired_delta`, 2000 resamples, seed 0): Delta APE, Delta signed, items better / worse."""
    pa = LA.paired_delta(X, a, RUNG, b, set(scenes), LA.ape, n=boot)
    if not pa.get("n"):
        return {"n": 0}
    ps = LA.paired_delta(X, a, RUNG, b, set(scenes), LA.signed, n=boot)
    return {"n": pa["n"], "n_scenes": pa["n_scenes"], "ape_a": _trip(pa["arm"]), "ape_b": _trip(pa["base"]), "delta_ape": _trip(pa["delta"]), "signed_a": _trip(ps["arm"]), "signed_b": _trip(ps["base"]),
            "delta_signed": _trip(ps["delta"]), "item_median_delta": _trip(pa["item_median_delta"]), "share_better": float(pa["share_improved"]), "share_worse": float(pa["share_worse"])}


def path_counts(X: dict, scenes) -> dict:
    """The shipped gate's decisions at rung B: items and scenes on the carve / plane path (the gate decides once per scan, so a scene is one or the other)."""
    ks = [k for k in X["shipped"][RUNG] if k[0] in scenes]
    sc: dict = {}
    for k in ks:
        sc.setdefault(k[0], set()).add(X["shipped"][RUNG][k]["path"])
    return {"items_carve": sum(X["shipped"][RUNG][k]["path"] == "carve" for k in ks), "items_plane": sum(X["shipped"][RUNG][k]["path"] == "plane" for k in ks),
            "scenes_carve": sum(v == {"carve"} for v in sc.values()), "scenes_plane": sum(v == {"plane"} for v in sc.values()), "scenes_mixed": sum(len(v) > 1 for v in sc.values())}


def all_tables(per_arm_rows: dict, R_pub: dict, arms, scenes, boot: int = BOOT) -> dict:
    """Everything A2 item 3 asks for, from the dual rows of each arm (no gate applied here)."""
    scenes = set(scenes)
    XA: dict = {}                                           # flat table {"<arm>/<policy>": {RUNG: rows}} so that paired_delta can pair any two of them
    left_out: dict = {}
    for a in arms:
        X, info = policy_tables(per_arm_rows.get(a, []), R_pub.get(a, {}).get(RUNG, {}))
        left_out[a] = info
        for p in POLICIES:
            XA[f"{a}/{p}"] = X[p]
    out: dict = {"policies": {}, "paths": {}, "vs_shipped": {}, "contrasts": {}, "left_out": left_out, "coverage": {}}
    for a in arms:
        pub_n = sum(1 for k in R_pub.get(a, {}).get(RUNG, {}) if k[0] in scenes)
        tab_n = sum(1 for k in XA[f"{a}/shipped"][RUNG] if k[0] in scenes)
        out["coverage"][a] = {"published_items": pub_n, "tabulated_items": tab_n, "complete": pub_n == tab_n}
        out["policies"][a] = {p: stats_one(XA, f"{a}/{p}", scenes, boot) for p in POLICIES}
        out["paths"][a] = path_counts({p: XA[f"{a}/{p}"] for p in POLICIES}, scenes)
        out["vs_shipped"][a] = {p: paired(XA, f"{a}/{p}", f"{a}/shipped", scenes, boot) for p in ("carve", "plane")}
    for x, y in CONTRASTS:
        if x in arms and y in arms:
            out["contrasts"][f"{x}-{y}"] = {p: paired(XA, f"{x}/{p}", f"{y}/{p}", scenes, boot) for p in POLICIES}
    return out


# ------------------------------------------------------------------------------------------------------------- report
def _f(t, d: int = 1) -> str:
    return "n/a" if not t else LA.fmt(t, d)


def _cell(s: dict) -> str:
    return "n/a" if not s.get("n") else _f(s["ape"]) + " / " + _f(s["signed"])


def _e(x) -> str:
    return "n/a" if x is None else "%.2e" % x


def _gate_note(v: dict) -> str:
    bits = []
    if v.get("why"):
        bits.append(v["why"])
    extra = v.get("extra_items") or []
    if v.get("extra_items_tolerated"):
        bits.append("job items the published rows do not list, listed and left out of every table (A4 item 1): " + ", ".join("%s #%d (stock %.3f mL, %s path)" % (e["scene"], e["id"], e["stock_ml"], e["path"]) for e in extra[:4]))
    elif not v.get("item_set_equal", True):
        miss = v.get("missing_in_new", [])
        if miss:
            bits.append("published items missing in the job: %s" % miss[:3])
        if extra:
            bits.append("job items the published rows do not list: " + ", ".join("%s #%d (stock %.3f mL, %s path)" % (e["scene"], e["id"], e["stock_ml"], e["path"]) for e in extra[:4])
                        + ("; on the published items alone: %s, max abs diff %s mL" % (v.get("status_on_published_items"), _e(v.get("max_abs_diff_ml_published_items")))))
    if v.get("path_changed"):
        bits.append("path differs on %s" % v["path_changed"][:3])
    if v.get("duplicate_items"):
        bits.append("duplicate (scene, id) rows in the job output: %s" % v["duplicate_items"][:3])
    if v.get("errors"):
        bits.append("errors in %s" % sorted(v["errors"]))
    return "; ".join(bits) or "-"


def render_md(res: dict) -> str:
    g5 = res["g5"]
    withheld = list(res.get("withheld_arms") or [])
    shown_anyway = bool(res.get("show_on_stop"))
    L = ["# posereal: the dual-estimator job (amendment A2 item 3)", "",
         "Scope: plates only (21 scenes), DEV, rung B (the simulator's exported poses with the shipped in-run refinement), GT masks, oracle names, learned correction off, `iphone_v2` depth.  Descriptive only: no label, no threshold "
         "(sections 4 and 5 and the labels are unchanged).  Per item three volumes of the SAME run configuration: the shipped estimator (`volume=auto`: the gate decides once per scan), the forced-carve volume and the "
         "plane-closing volume (`eval.corrfit_dual_run`, unchanged).  T0 is the committed file `results/corrfit_dual/dual_dev_items.csv` (the stock scans are the T0 scans); T2, T6s, T6 are the job's outputs on the original scans.  "
         "Statistics: strict per-item APE = 100 |V - V_gt| / V_gt, median over matched items, signed bias = median of 100 (V - V_gt) / V_gt, scene-clustered percentile bootstrap (%d resamples, seed 0, "
         "`eval.lowring_agg` by import), paired differences on the same items." % res["boot"], "",
         "## Gate G5 (graded like G2: A1.7, A3.1)", "",
         "The dual job's stock volume against the published total of `results/lowring/dev/items.csv` per PUBLISHED item (A4 item 1): PASS = every published item present, same carve / plane path, every `total_ml` "
         "within 1e-6 mL; PASS_ENV_DRIFT = within 0.1 % of the item's volume V_final; STOP otherwise (a published item the job lacks is a STOP for that arm).  A job item the published rows do not list is listed in the "
         "note and left out of every table.  The tables use the published items only (the V_gt of the published row).", "",
         "| arm | status | items | scenes | max abs diff mL | max rel diff | scenes missing | names differing | job V_gt against published, max abs mL (not graded) | note |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a, v in g5["per_arm"].items():
        L.append("| %s | **%s** | %d | %d | %s | %s | %d | %s | %s | %s |" % (a, v["status"], v["n_items"], v["n_scenes"], _e(v.get("max_abs_diff_ml")), _e(v.get("max_rel_diff")), len(v["scenes_missing"]),
                                                                           v.get("name_mismatches", "n/a"), _e(v.get("max_abs_diff_gt_ml")), _gate_note(v)))
    line = "G5: **%s**" % g5["status"]
    if g5.get("env_drift"):
        line += "; ENV-DRIFT flag raised: the stock volumes agree with the published ones within 0.1 % only (every number below carries this flag)"
    incomplete = [a for a in res["arms"] if a not in withheld and not (res.get("coverage") or {}).get(a, {"complete": True})["complete"]]
    if incomplete:
        line += "; coverage incomplete for %s (see below)" % ", ".join(incomplete)
    stopped = [a for a, v in g5["per_arm"].items() if v["status"] == "STOP"]
    if stopped and not shown_anyway:
        line += "; **STOP for %s: their rows and every contrast with them are withheld, no number of them is read**" % ", ".join(withheld)
    elif stopped:
        line += "; **STOP for %s: their rows are shown for diagnosis only, no number of them is to be read**" % ", ".join(stopped)
    L += ["", line + "."]
    P = res["policies"]
    fl = " [ENV-DRIFT]" if g5.get("env_drift") else ""
    L += ["", "## 1. Median strict APE % / median signed bias % at rung B under the three estimator policies (scene-clustered 95 % intervals)" + fl, "",
          "| arm | items / scenes | shipped gate: carve / plane items (scenes) | shipped gate | always carve | always plane |", "|---|---|---|---|---|---|"]
    for a in res["arms"]:
        if a in withheld:
            L.append("| %s | withheld (G5 STOP) | | | | |" % a)
            continue
        s, pc = P[a]["shipped"], res["paths"][a]
        L.append("| %s | %d / %d | %d / %d (%d / %d) | %s |" % (a, s.get("n", 0), s.get("n_scenes", 0), pc["items_carve"], pc["items_plane"], pc["scenes_carve"], pc["scenes_plane"], " | ".join(_cell(P[a][p]) for p in POLICIES)))
    inc = [a for a in res["arms"] if a not in withheld and not res["coverage"][a]["complete"]]
    if inc:
        L += ["", "**Incomplete coverage** (the shipped-gate column is NOT the published row set there; a job row left out under a policy, e.g. a NaN volume, or a scene without a result): " +
              "; ".join("%s %d of %d published items tabulated" % (a, res["coverage"][a]["tabulated_items"], res["coverage"][a]["published_items"]) for a in inc) + "."]
    L += ["", "## 2. Paired differences against the shipped gate on the same items (points; negative = better than the shipped gate)" + fl, "",
          "| arm | policy | n | Delta APE [CI] | Delta signed [CI] | median of the paired item differences [CI] | items better / worse |", "|---|---|---|---|---|---|---|"]
    for a in res["arms"]:
        for p in ("carve", "plane"):
            x = res["vs_shipped"].get(a, {}).get(p) or {}
            if x.get("n"):
                L.append("| %s | %s - shipped | %d | **%s** | %s | %s | %.2f / %.2f |" % (a, POLICY_NAME[p], x["n"], _f(x["delta_ape"]), _f(x["delta_signed"]), _f(x["item_median_delta"]), x["share_better"], x["share_worse"]))
    L += ["", "## 3. Contrasts between arms under each policy (paired on the items both arms share; points; Delta APE [CI] / Delta signed [CI])" + fl, "",
          "| contrast | n items | shipped gate | always carve | always plane |", "|---|---|---|---|---|"]
    for x, y in CONTRASTS:
        c = "%s-%s" % (x, y)
        if c in res["contrasts"]:
            d = res["contrasts"][c]
            n = "/".join(str(d[p].get("n", 0)) for p in POLICIES)
            L.append("| %s | %s | %s |" % (c.replace("-", " - "), n, " | ".join(("n/a" if not d[p].get("n") else "**%s** / %s" % (_f(d[p]["delta_ape"]), _f(d[p]["delta_signed"]))) for p in POLICIES)))
        elif x in withheld or y in withheld:
            L.append("| %s | withheld (G5 STOP of %s) | | | |" % (c.replace("-", " - "), ", ".join(a for a in (x, y) if a in withheld)))
    L += ["", "The shipped-gate column is the published contrast (T2 - T0 and T6 - T2 of docs/LOW_RING.md, +8.4 [0.7, 19.4] for T6 - T2) for the arms whose coverage is complete, whenever G5 holds.", "",
          "## Reading (A2 item 6, in words and not as a rule) and limits (A2 item 7)", "",
          "If T6 - T2 under always carve keeps the shipped +8.4 points, the switch does not carry the loss; if it shrinks toward 0, the gate does.  Forcing carve is not a repair" +
          (" (on T0 plates it is worse than the shipped gate, section 1 above)" if "T0" in P else "") + ", and a forced carve on a scan the gate refuses is an output no user gets.  Simulated poses and `iphone_v2` depth only; "
          "the groups defined by the gate's outcome (path counts) are selected and small."]
    lo = {a: v for a, v in res["left_out"].items() if v["not_eligible"] or v["no_published_row"] or v["nan_volume"]}
    if lo:
        L += ["", "Rows of the job left out of the tables (not a single scored GT owner / no published counterpart / a volume is NaN): " + "; ".join("%s: %d / %d / %d" % (a, v["not_eligible"], v["no_published_row"], v["nan_volume"]) for a, v in lo.items()) + "."]
    return "\n".join(L) + "\n"


def build(per_arm_rows: dict, R_pub: dict, arms, scenes, infos: dict | None = None, boot: int = BOOT, strict: bool = False, show_on_stop: bool = False, extra_items: str | None = None) -> dict:
    """Gate G5 and the tables.  An arm whose G5 is a STOP is withheld (its rows and every contrast with it: no number of it is read; the numbers stay in the json under `withheld` for diagnosis), the other arms are
    not: each number is covered by the gate of the arms it rests on.  `show_on_stop` prints everything anyway (flagged)."""
    scenes = sorted(scenes)
    g5 = run_g5(per_arm_rows, R_pub, arms, scenes, infos, strict, extra_items)
    res: dict = {"schema": 1, "amendment": "A2 item 3", "boot": boot, "seed": 0, "rung": RUNG, "scenes": scenes, "arms": list(arms), "g5": g5, "show_on_stop": bool(show_on_stop)}
    tabs = all_tables(per_arm_rows, R_pub, arms, scenes, boot)
    stopped = [a for a in arms if g5["per_arm"][a]["status"] == "STOP"]
    withheld = [] if show_on_stop else stopped
    ok = [a for a in arms if a not in withheld]
    res["withheld_arms"] = withheld
    res["readable"] = bool(ok)
    res["policies"] = {a: tabs["policies"][a] for a in ok}
    res["paths"] = {a: tabs["paths"][a] for a in ok}
    res["coverage"] = {a: tabs["coverage"][a] for a in ok}
    res["vs_shipped"] = {a: tabs["vs_shipped"][a] for a in ok}
    res["contrasts"] = {c: v for c, v in tabs["contrasts"].items() if all(x in ok for x in c.split("-"))}
    res["left_out"] = tabs["left_out"]
    if withheld:
        res["withheld"] = {"policies": {a: tabs["policies"][a] for a in withheld}, "vs_shipped": {a: tabs["vs_shipped"][a] for a in withheld}, "contrasts": {c: v for c, v in tabs["contrasts"].items() if c not in res["contrasts"]}}
    res["sources"] = {a: ("results/corrfit_dual/dual_dev_items.csv" if a == "T0" else "<dual root>/%s/%s/<scene>.json" % (a, TAG)) for a in arms}
    return res


# ------------------------------------------------------------------------------------------------------------- CLI
def _load_all(t0, dual_root, arms, scenes) -> tuple:
    per_arm_rows, infos = {}, {}
    for arm in arms:
        if arm == "T0":
            per_arm_rows[arm] = load_t0(t0, scenes)
            infos[arm] = {"errors": {}, "missing": sorted(set(scenes) - {r["scene"] for r in per_arm_rows[arm]}), "n_files": None, "dir": str(t0), "found": Path(t0).exists()}
        else:
            per_arm_rows[arm], infos[arm] = load_arm(dual_root, arm, scenes)
    return per_arm_rows, infos


def cmd_agg(a) -> int:
    arms = a.arms.split(",")
    R_pub = AG.load_published(a.published)
    scenes = AG._scenes_arg(a.scenes, R_pub, arms)
    per_arm_rows, infos = _load_all(a.t0, a.dual_root, arms, scenes)
    res = build(per_arm_rows, R_pub, arms, scenes, infos, a.boot, show_on_stop=a.show_on_stop, extra_items=a.g5_extra_items)
    res["inputs"] = {arm: {**{k: v for k, v in infos[arm].items() if k != "errors"}, "n_rows": len(per_arm_rows[arm])} for arm in arms}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "dual.json").write_text(json.dumps(res, indent=1, default=lambda o: sorted(o) if isinstance(o, set) else float(o)))
    md = render_md(res)
    (out / "dual.md").write_text(md)
    print(md[:3500])
    return 3 if res["g5"]["stop"] else 0


def cmd_gate(a) -> int:
    arms = a.arms.split(",")
    R_pub = AG.load_published(a.published)
    scenes = AG._scenes_arg(a.scenes, R_pub, arms)
    per_arm_rows, infos = {}, {}
    for arm in arms:
        per_arm_rows[arm], infos[arm] = load_arm(a.dual_root, arm, scenes)
    g = run_g5(per_arm_rows, R_pub, arms, scenes, infos, strict=a.strict, extra_items=a.g5_extra_items)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(g, indent=1, default=float))
    print("G5", g["status"], {x: (v["status"], v.get("max_abs_diff_ml"), v["n_items"]) for x, v in g["per_arm"].items()}, "env_drift", g["env_drift"], "stop", g["stop"])
    if a.strict and any(v["scenes_missing"] for v in g["per_arm"].values()):
        return 4                                           # a requested scene has no valid dual result at all (par_dual.sbatch: a failed task); 3 = STOP on the grade
    return 3 if g["stop"] else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("agg")
    g.add_argument("--dual-root", type=Path, required=True, help="ROOT/<arm>/%s/<scene>.json (the job's $S/par/dual)" % TAG)
    g.add_argument("--arms", default=",".join(ARMS))
    g.add_argument("--t0", type=Path, default=T0_CSV)
    g.add_argument("--published", type=Path, default=AG.PUBLISHED)
    g.add_argument("--scenes", default=None)
    g.add_argument("--out", type=Path, default=DEFAULT_OUT)
    g.add_argument("--boot", type=int, default=BOOT)
    g.add_argument("--show-on-stop", action="store_true", help="print the tables although G5 stopped (diagnosis; the report says so)")
    g.add_argument("--g5-extra-items", choices=["stop", "report"], default=None, help="job items the published rows do not list: report (default, A4 item 1: grade the published items alone, list the extras, leave them out of every table) | stop (diagnosis: graded like G2, item set included)")
    s = sp.add_parser("gate")
    s.add_argument("--dual-root", type=Path, required=True)
    s.add_argument("--arms", required=True)
    s.add_argument("--published", type=Path, default=AG.PUBLISHED)
    s.add_argument("--scenes", default=None)
    s.add_argument("--strict", action="store_true")
    s.add_argument("--g5-extra-items", choices=["stop", "report"], default=None)
    s.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    return {"agg": cmd_agg, "gate": cmd_gate}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
