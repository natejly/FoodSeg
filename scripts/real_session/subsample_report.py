"""Tables of the frame-subsampling measurement (track MAIN/realsub; docs/REAL_SUBSAMPLE.md).  Reads the files the measurement chain left (scripts/real_session/subsample_measure.sh --stage fetch) and writes
tables only.  Opens no truth file: every deviation is against the all-frame run of the SAME chain, pipeline and stage order.

    python3 scripts/real_session/subsample_report.py measure --work DIR --out results/realsub [--real-check docs/REAL_CHECK.md] [--cost-model results/realsession/cost_model.json]
    python3 scripts/real_session/subsample_report.py check --main FETCH --full FETCH --plate P01 --out DIR        the all-frame check of the first plate against the main run (the registered clause)
    python3 scripts/real_session/subsample_report.py upload --logs up_n48.txt up_n96.txt ... --out FILE           the real-link upload of the derived folders (run_session.sh --stage early-upload logs)

`measure` writes, into --out: items.csv (one row per scan, N, phase, pipeline, order, item: volume, the all-frame volume of the same order, deviation %, name, refinement decision, estimator and its noise
estimate, cell seconds), deviation.md (the table of docs/REAL_SUBSAMPLE.md section 2: worst deviation per N x order x pipeline, per scan-item mean and spread over phases, the T3 comparison, the
refinement / estimator / name summary), recommendation.json and .md (the rule of section 0 applied as written), cost.md and cost_rows.csv (CPU and GPU seconds and the upload size per scan, per N, the fitted
cost model), scaling.md (a 1000-frame scan in full and subsampled, the 56-scan session turnaround for each N) and stage_times.csv (copied).

The rule (fixed before the measurement, docs/REAL_SUBSAMPLE.md section 0): the recommended N is the smallest N in {48, 96, 128} whose worst absolute deviation from the all-frame run, over items, stage orders,
the two pipelines, the two scans and the phases, is below 1.5 %; otherwise "all frames".  An item missing in a variant counts as a deviation of 100 %.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "pipeline"))

from eval import realsession_driver as D  # noqa: E402

THRESHOLD_PCT = 1.5                              # the rule's limit, strict
CANDIDATES = (48, 96, 128)
ORDERS = (("automatic", "root"), ("masks-first", "root_m"))
ARM_PIPELINE = {"FROZEN1": "frozen", "SEG": "frozen", "CAP": "shipped", "BASE": "shipped"}
PIPELINES = ("frozen", "shipped")
UPLOAD_MB_S = 0.75                               # measured by track MAIN/realready (docs/REAL_SESSION_RUN.md section 8): rsync -az --skip-compress=jpg, one stream
DAY_H = 6.6
STRATEGIES = (("early upload from the first plate, never idle", 6.1 / 6.6), ("early upload only after each pull (about a third of the day)", 1 / 3), ("no early upload", 0.0))
VARIANT = re.compile(r"^(?P<scan>.+)__n(?P<n>\d+)_p(?P<p>\d+)$")


# ----------------------------------------------------------------------------------------------------------------------------
# Reading
# ----------------------------------------------------------------------------------------------------------------------------

def parse_folder(name: str) -> tuple[str, int | None, int]:
    """(scan, N or None for the all-frame scan, phase index)."""
    m = VARIANT.match(name)
    return (m.group("scan"), int(m.group("n")), int(m.group("p"))) if m else (name, None, 0)


def load_runs(fetch: Path) -> dict[tuple[str, str, str], dict]:
    """{(order, arm, folder): result json} of both stage orders in a fetched chain."""
    out: dict[tuple[str, str, str], dict] = {}
    for order, root in ORDERS:
        for f in sorted((Path(fetch) / root).glob("runs/*/*/*.json")):
            if f.name.endswith(".lift.json"):
                continue
            try:
                out[(order, f.parent.parent.name, f.stem)] = json.loads(f.read_text())
            except ValueError:
                out[(order, f.parent.parent.name, f.stem)] = {"error": "unreadable result file"}
    return out


def items_of(res: dict | None) -> list[dict]:
    """The items of a result, largest volume first (the matching key of the measurement)."""
    its = [] if not res or "error" in res and not res.get("items") else list(res.get("items") or [])
    return sorted(its, key=lambda i: -(i.get("volume_pipeline_ml", i.get("volume_ml")) or 0.0))


def volume(it: dict) -> float | None:
    v = it.get("volume_pipeline_ml", it.get("volume_ml"))
    return None if v is None else float(v)


def cell_info(res: dict | None) -> dict:
    """Refinement decision, estimator and its noise estimate, wall seconds, status of one result file."""
    if res is None:
        return {"status": "missing", "refine": None, "gain": None, "estimator": None, "sigma_mm": None, "carve_why": None, "seconds": None}
    if "error" in res and not res.get("items"):
        return {"status": "error: " + str(res["error"])[:80], "refine": None, "gain": None, "estimator": None, "sigma_mm": None, "carve_why": None, "seconds": res.get("seconds")}
    ri = D.refine_info(res)
    car = (res.get("support") or {}).get("carve") or {}
    return {"status": res.get("status"), "refine": ri["refine"], "gain": ri["gain_all"], "estimator": ri["estimator"], "sigma_mm": car.get("sigma_mm"), "carve_why": ri["carve_why"], "seconds": res.get("seconds")}


def deviation_rows(runs: dict, scans_modes: dict[str, str]) -> list[dict]:
    """One row per (variant folder, pipeline, order, reference item rank).  The reference is the all-frame folder (the plain scan name) of the same order and arm."""
    rows = []
    for (order, arm, folder), res in sorted(runs.items()):
        scan, n, p = parse_folder(folder)
        if n is None:
            continue
        ref = runs.get((order, arm, scan))
        ref_items = items_of(ref)
        its = items_of(res)
        ci = cell_info(res)
        rc = cell_info(ref)
        if not ref_items:                                  # no all-frame reference for this scan, pipeline and order: nothing to compare with, which the rule must not read as agreement
            rows.append({"scan": scan, "n": n, "phase_index": p, "folder": folder, "arm": arm, "pipeline": ARM_PIPELINE[arm], "order": order, "rank": 1, "name": None, "name_all": "(no all-frame reference)",
                         "name_same": None, "volume_ml": None, "volume_all_ml": None, "dev_pct": None, "abs_dev_pct": 100.0, "missing": True, "n_items": len(its), "n_items_all": 0, "refine": ci["refine"],
                         "refine_all": rc["refine"], "gain": ci["gain"], "gain_all": rc["gain"], "estimator": ci["estimator"], "estimator_all": rc["estimator"], "sigma_mm": ci["sigma_mm"], "sigma_all_mm": rc["sigma_mm"],
                         "status": "no all-frame reference: " + str(rc["status"]), "cell_s": ci["seconds"]})
            continue
        for rank, rit in enumerate(ref_items, 1):
            it = its[rank - 1] if rank - 1 < len(its) else None
            v, rv = (volume(it) if it else None), volume(rit)
            dev = None if v is None or not rv else 100.0 * (v - rv) / rv
            rows.append({"scan": scan, "n": n, "phase_index": p, "folder": folder, "arm": arm, "pipeline": ARM_PIPELINE[arm], "order": order, "rank": rank,
                         "name": None if it is None else it.get("name"), "name_all": rit.get("name"), "name_same": None if it is None else it.get("name") == rit.get("name"),
                         "volume_ml": v, "volume_all_ml": rv, "dev_pct": dev, "abs_dev_pct": 100.0 if dev is None else abs(dev), "missing": it is None,
                         "n_items": len(its), "n_items_all": len(ref_items), "refine": ci["refine"], "refine_all": rc["refine"], "gain": ci["gain"], "gain_all": rc["gain"], "estimator": ci["estimator"],
                         "estimator_all": rc["estimator"], "sigma_mm": ci["sigma_mm"], "sigma_all_mm": rc["sigma_mm"], "status": ci["status"], "cell_s": ci["seconds"]})
    return rows


# ----------------------------------------------------------------------------------------------------------------------------
# The recommendation rule
# ----------------------------------------------------------------------------------------------------------------------------

def apply_rule(rows: list[dict], candidates=CANDIDATES, threshold: float = THRESHOLD_PCT) -> dict:
    """The smallest candidate N whose worst absolute deviation (missing item = 100) over every row of that N is below the threshold; else all frames."""
    per_n = {}
    for n in candidates:
        rs = [r for r in rows if r["n"] == n]
        worst = max(rs, key=lambda r: r["abs_dev_pct"]) if rs else None
        per_n[n] = {"cells": len(rs), "worst_abs_dev_pct": None if worst is None else worst["abs_dev_pct"],
                    "worst_at": None if worst is None else {k: worst[k] for k in ("scan", "folder", "pipeline", "order", "rank", "name", "dev_pct")},
                    "qualifies": bool(rs) and worst["abs_dev_pct"] < threshold, "missing_items": sum(1 for r in rs if r["missing"])}
    chosen = next((n for n in candidates if per_n[n]["qualifies"]), None)
    return {"rule": f"smallest N in {list(candidates)} whose worst |deviation| from the all-frame run (items x orders x pipelines x scans x phases) is below {threshold} %, else all frames",
            "threshold_pct": threshold, "per_n": per_n, "recommended": "all" if chosen is None else chosen}


# ----------------------------------------------------------------------------------------------------------------------------
# Costs
# ----------------------------------------------------------------------------------------------------------------------------

def read_csv(p: Path) -> list[dict]:
    return list(csv.DictReader(p.open())) if p.is_file() else []


def scan_costs(fetch: Path, plan: dict) -> list[dict]:
    """Per scan of the plan: frames, upload bytes, CPU seconds (prep, lift-a, bundle, run and run-M cells of both pipelines), GPU seconds (8B namer, SAM 3 pass A, SAM 3 pass B).

    Pass B (`frozen_gpu.stage_dumpb`) only runs when the A5 names hold a prompt that pass A did not already dump; otherwise it writes no file and prints no timing line.  `pass_b` says which it was:
    "timed" (a timing row), "not needed" (stage_status.json says the A5 stage is done and no pass-B dump exists: nothing was left for pass B; a crash would print a FAIL line in the stage-b log, which
    the chain's reader checks separately) or "-" (not known: no stage status for the scan, so a missing pass-B row keeps the scan incomplete).  The first version of this function required the row and so
    flagged 8 of 20 scans of the measurement as incomplete for a stage that had nothing to do."""
    times = read_csv(Path(fetch) / "stage_times.csv")
    sp = Path(fetch) / "stage_status.json"
    status = json.loads(sp.read_text()) if sp.is_file() else {}
    out = []
    for u in plan["units"]:
        sec: dict[str, float] = {}
        for r in times:
            if r["scan"] == u["folder"]:
                key = r["stage"] + (f" {r['arm']}" if r.get("arm") else "")
                sec[key] = sec.get(key, 0.0) + float(r["seconds"])
        cpu_stages = {k: v for k, v in sec.items() if k.split()[0] in ("prep", "lift-a", "bundle", "run", "run-M")}
        gpu_stages = {k: v for k, v in sec.items() if k.split()[0] in ("names8b", "dump", "dumpb")}
        scan, n, p = parse_folder(u["folder"])
        st = status.get(u["folder"])
        pass_b = "timed" if "dumpb" in sec else ("not needed" if isinstance(st, dict) and st.get("a5") and not st.get("dumpb") else "-")
        out.append({"folder": u["folder"], "scan": scan, "n": n if n is not None else "all", "phase_index": p, "mode": u["mode"], "frames": u["frames"], "upload_bytes": u["bytes"],
                    "cpu_s": round(sum(cpu_stages.values()), 1), "gpu_s": round(sum(gpu_stages.values()), 1), "stages": {k: round(v, 1) for k, v in sorted(sec.items())}, "pass_b": pass_b,
                    "complete": all(k in sec for k in ("prep", "lift-a", "dump")) and pass_b != "-" and sum(1 for k in sec if k.startswith("run ")) >= 2 and sum(1 for k in sec if k.startswith("run-M ")) >= 2})
    return out


def affine(points: list[tuple[float, float]]) -> tuple[float, float]:
    """(intercept, slope) of the least-squares line through (frames, seconds)."""
    n = len(points)
    if n == 0:
        return 0.0, 0.0
    mx, my = sum(x for x, _ in points) / n, sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    if sxx == 0:
        return my, 0.0
    b = sum((x - mx) * (y - my) for x, y in points) / sxx
    return my - b * mx, b


def fit_model(costs: list[dict], fetch: Path, plan: dict, base: dict) -> dict:
    """The cost model of docs/REAL_SESSION_RUN.md section 8 (keys of `DEFAULT_COST`) re-fitted on the subsampled and all-frame scans of this chain: CPU stages as fixed + per-frame seconds (affine fit over
    the scans), SAM 3 passes as seconds per frame, the GPU job fixed parts from the accounting (`fit_cost`)."""
    m = dict(D.fit_cost(Path(fetch), plan))
    stage_key = {"prep": "prep", "lift-a": "lift_a", "bundle": "bundle"}
    fits = {}
    for st, key in stage_key.items():
        pts = [(c["frames"], c["stages"][st]) for c in costs if st in c["stages"]]
        a, b = affine(pts)
        m[key], m[f"{key}_fixed_s"] = round(b, 5), round(a, 1)
        fits[key] = {"fixed_s": round(a, 1), "per_frame_s": round(b, 5), "points": len(pts)}
    for st, arms, key in (("run", ("FROZEN1", "SEG"), "run"), ("run", ("CAP", "BASE"), "run_shipped"), ("run-M", ("FROZEN1", "SEG"), "run_m"), ("run-M", ("CAP", "BASE"), "run_shipped_m")):
        pts = [(c["frames"], sum(v for k, v in c["stages"].items() if k.split()[0] == st and k.split()[-1] in arms)) for c in costs if any(k.split()[0] == st and k.split()[-1] in arms for k in c["stages"])]
        a, b = affine(pts)
        m[key], m[f"{key}_fixed_s"] = round(b, 5), round(a, 1)
        fits[key] = {"fixed_s": round(a, 1), "per_frame_s": round(b, 5), "points": len(pts)}
    m["fits"] = fits
    return m


def project_for_n(model: dict, n: int | None, bytes_per_frame: float, n_guided: int = 41, n_free: int = 15, frames_guided: float = 1125.0, frames_free: float = 450.0, gpu_jobs: int = 12,
                  rate_mb_s: float = UPLOAD_MB_S, queue_wait_s: float | None = None) -> dict:
    """The session of docs/REAL_SESSION_RUN.md section 8 with N frames per scan (None = all): cluster hours (chain only), GPU hours, upload size, hours until the tables under the three upload strategies."""
    fg = frames_guided if n is None else min(frames_guided, n)
    ff = frames_free if n is None else min(frames_free, n)
    pr = D.project(model, n_guided=n_guided, n_free=n_free, frames_guided=fg, frames_free=ff, gpu_jobs=gpu_jobs, queue_wait_s=queue_wait_s)
    total_gb = (n_guided * fg + n_free * ff) * bytes_per_frame / 1e9
    last_plate_gb = (3 * fg + 1 * ff) * bytes_per_frame / 1e9                                  # the four scans of the last plate cannot be uploaded before they exist
    strat = []
    for name, frac in STRATEGIES:
        during = min(total_gb, rate_mb_s * 3600 * DAY_H * frac / 1000.0)
        left = total_gb - during
        if frac > 0:
            left = max(left, last_plate_gb)
        hrs = left * 1000.0 / rate_mb_s / 3600.0
        strat.append({"strategy": name, "uploaded_during_day_gb": round(during, 2), "left_gb": round(left, 2), "upload_hours": round(hrs, 2), "hours_to_tables": round(hrs + pr["total_hours"], 2)})
    return {"n": "all" if n is None else n, "frames_guided": fg, "frames_free": ff, "total_gb": round(total_gb, 2), "cluster_hours": pr["total_hours"], "gpu_hours": pr["gpu_hours"], "stage_seconds": pr["seconds"], "strategies": strat}


def phase_overlap(work: Path) -> list[dict]:
    """How much the grid phases of one (scan, N) share: from the `subsample.json` of each derived folder (`kept_source_index`).  Pairwise Jaccard overlap of the kept source frames (mean over the pairs),
    the frames kept by every phase, and the distinct frames the phases cover together."""
    sets: dict[tuple[str, int], dict[int, set[int]]] = {}
    for sp in sorted((Path(work) / "variants").glob("*/subsample.json")):
        scan, n, p = parse_folder(sp.parent.name)
        if n is None:
            continue
        sets.setdefault((scan, n), {})[p] = {int(i) for i in json.loads(sp.read_text())["kept_source_index"]}
    out = []
    for (scan, n), ph in sorted(sets.items()):
        ks = sorted(ph)
        pairs = [(a, b) for i, a in enumerate(ks) for b in ks[i + 1:]]
        jac = [len(ph[a] & ph[b]) / len(ph[a] | ph[b]) for a, b in pairs]
        out.append({"scan": scan, "n": n, "phases": len(ks), "kept": len(ph[ks[0]]), "jaccard_mean": sum(jac) / len(jac) if jac else None, "in_every_phase": len(set.intersection(*ph.values())),
                    "distinct_frames": len(set.union(*ph.values()))})
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------------------------------------------------------

def short(scan: str) -> str:
    """20261017_212836_scan -> 212836 (a scan name in a table cell)."""
    parts = scan.split("_")
    return parts[1] if len(parts) >= 3 and parts[0].isdigit() else scan


def md_table(head: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join("" if c is None else str(c) for c in r) + " |" for r in rows]


def f(x, d=1, sign=False):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def phase_overlap_md(rows: list[dict]) -> str:
    L = ["# Frame subsampling: how much the three grid phases of one (scan, N) share (from the subsample.json of the derived folders)", "",
         "Jaccard = frames kept by both phases / frames kept by either, mean over the pairs of phases; 'in every phase' = frames kept by all phases; 'distinct' = frames kept by at least one phase. "
         "A low overlap means the phases are close to independent draws of N frames from the scan.", ""]
    L += md_table(["scan", "N", "phases", "kept per phase", "Jaccard (mean over pairs)", "in every phase", "distinct frames over the phases"],
                  [[short(r["scan"]), r["n"], r["phases"], r["kept"], f(r["jaccard_mean"], 2), r["in_every_phase"], r["distinct_frames"]] for r in rows]) + [""]
    return "\n".join(L)


def parse_t3(path: Path) -> dict[tuple[str, str, int], float]:
    """The column 'dev of mean from full-frame run %' of table T3 of docs/REAL_CHECK.md: {(scan prefix, item, n): dev}."""
    out = {}
    if not path.is_file():
        return out
    in_t3 = False
    for ln in path.read_text().splitlines():
        if ln.startswith("### T3"):
            in_t3 = True
            continue
        if in_t3 and ln.startswith("###"):
            break
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if in_t3 and len(c) >= 9 and c[0].isdigit() and c[2].isdigit():
            try:
                out[(c[0], c[1], int(c[2]))] = float(c[8])
            except ValueError:
                pass
    return out


def deviation_md(rows: list[dict], rule: dict, t3: dict, scans_items: dict) -> str:
    L = ["# Frame subsampling: deviation from the all-frame run (generated by scripts/real_session/subsample_report.py; the all-frame run of the same chain, pipeline and stage order is the reference)", ""]
    L += ["## 1. Worst deviation per N, stage order and pipeline (the rule's quantity)", "",
          "Absolute deviation of an item volume from the all-frame volume, %: the worst over the items (2 per scan), the 2 scans and the phases; cells = items x scans x phases.", ""]
    head = ["N"] + [f"{o}, {p}" for o, _ in ORDERS for p in PIPELINES] + ["worst over all", "cells", "missing items", "qualifies (< 1.5 %)"]
    body = []
    for n in CANDIDATES:
        rs = [r for r in rows if r["n"] == n]
        cols = []
        for o, _ in ORDERS:
            for p in PIPELINES:
                sub = [r for r in rs if r["order"] == o and r["pipeline"] == p]
                cols.append(f(max((r["abs_dev_pct"] for r in sub), default=None), 2))
        pn = rule["per_n"][n]
        body.append([n] + cols + [f(pn["worst_abs_dev_pct"], 2), pn["cells"], pn["missing_items"], "yes" if pn["qualifies"] else "no"])
    L += md_table(head, body) + [""]
    L += ["**Recommended N by the rule: " + ("all frames (no N qualifies)" if rule["recommended"] == "all" else f"{rule['recommended']}") + "**. Largest deviation at each N: "
          + "; ".join(f"N = {n}: {f(rule['per_n'][n]['worst_abs_dev_pct'], 2)} % ({short(rule['per_n'][n]['worst_at']['scan'])}, {rule['per_n'][n]['worst_at']['folder'].split('__')[-1]}, {rule['per_n'][n]['worst_at']['pipeline']}, "
                      f"{rule['per_n'][n]['worst_at']['order']}, item {rule['per_n'][n]['worst_at']['rank']} = {rule['per_n'][n]['worst_at']['name']}, {f(rule['per_n'][n]['worst_at']['dev_pct'], 2, True)} %)"
                      for n in CANDIDATES if rule["per_n"][n]["worst_at"]) + ".", ""]
    L += ["## 1b. Spread over the grid phases (descriptive; the rule reads only the single worst cell of section 1)", "",
          f"Per N and stage order: the worst absolute deviation within each grid phase (over items, scans and pipelines), the spread of those numbers over the phases, and the distinct cells "
          f"(scan x item x phase; the two pipelines counted once, the larger of the two) at or above the rule's {THRESHOLD_PCT} % with the median absolute deviation of all of them.", ""]
    phases = sorted({r["phase_index"] for r in rows})
    head = ["N", "stage order"] + [f"worst, phase {p}" for p in phases] + ["spread over the phases (max - min)", "distinct cells", f"cells >= {THRESHOLD_PCT} %", "median abs dev %"]
    body = []
    for n in CANDIDATES:
        for o, _ in ORDERS:
            rs = [r for r in rows if r["n"] == n and r["order"] == o]
            if not rs:
                continue
            wp = [max((r["abs_dev_pct"] for r in rs if r["phase_index"] == p), default=None) for p in phases]
            cells: dict[tuple, float] = {}
            for r in rs:
                k = (r["scan"], r["phase_index"], r["rank"])
                cells[k] = max(cells.get(k, 0.0), r["abs_dev_pct"])
            vals = sorted(cells.values())
            have = [x for x in wp if x is not None]
            body.append([n, o] + [f(x, 2) for x in wp] + [f(max(have) - min(have), 2) if have else "-", len(vals), sum(1 for x in vals if x >= THRESHOLD_PCT), f(statistics.median(vals), 2)])
    L += md_table(head, body) + [""]
    vols: dict[tuple, dict] = {}
    for r in rows:
        vols.setdefault((r["scan"], r["n"], r["phase_index"], r["order"], r["rank"]), {})[r["pipeline"]] = r["volume_ml"]
    pairs = [v for v in vols.values() if v.get("frozen") is not None and v.get("shipped") is not None]
    if pairs:
        dd = [abs(v["frozen"] - v["shipped"]) for v in pairs]
        L += [f"The frozen and the shipped pipeline give the same item volume in {sum(1 for x in dd if x < 1e-9)} of {len(pairs)} matched cells (largest difference {max(dd):.6f} mL); "
              f"the cells of section 1 therefore hold {len(pairs)} distinct deviations, each counted once per pipeline when the two are equal.", ""]
    L += ["## 2. Per scan and item: deviation from the all-frame run, mean [min, max] over the phases, %", ""]
    head = ["scan", "item (all-frame name)", "N", "phases"] + [f"{o}, {p}" for o, _ in ORDERS for p in PIPELINES]
    body = []
    for scan in sorted({r["scan"] for r in rows}):
        for rank in sorted({r["rank"] for r in rows if r["scan"] == scan}):
            for n in CANDIDATES:
                sub = [r for r in rows if r["scan"] == scan and r["rank"] == rank and r["n"] == n]
                if not sub:
                    continue
                cols = []
                for o, _ in ORDERS:
                    for p in PIPELINES:
                        ds = [r["dev_pct"] for r in sub if r["order"] == o and r["pipeline"] == p and r["dev_pct"] is not None]
                        cols.append("missing" if not ds else f"{f(sum(ds) / len(ds), 2, True)} [{f(min(ds), 2, True)}, {f(max(ds), 2, True)}]")
                body.append([short(scan), f"{rank}: {sub[0]['name_all']}", n, len({r['phase_index'] for r in sub})] + cols)
    L += md_table(head, body) + [""]
    means: dict[int, tuple[float, str]] = {}                                               # the statistic of table T3: the deviation of the MEAN over the phases, largest per N
    for n in CANDIDATES:
        groups: dict[tuple, list[float]] = {}
        for r in rows:
            if r["n"] == n and r["dev_pct"] is not None:
                groups.setdefault((short(r["scan"]), r["rank"], r["name_all"], r["order"], r["pipeline"]), []).append(r["dev_pct"])
        if groups:
            k = max(groups, key=lambda g: abs(sum(groups[g]) / len(groups[g])))
            means[n] = (sum(groups[k]) / len(groups[k]), f"{k[0]}, item {k[1]} = {k[2]}, {k[3]}, {k[4]}")
    if means:
        L += ["Largest deviation of the MEAN over the phases (the statistic of table T3, section 3 below; the rule of section 1 reads single phases, which is stricter): "
              + "; ".join(f"N = {n}: {f(v, 2, True)} % ({w})" for n, (v, w) in means.items()) + ".", ""]
    L += ["## 3. Comparison with table T3 of docs/REAL_CHECK.md (stored masks, oracle names, the adopted base pipeline; mean over 4 grid phases of the deviation from the all-frame run)", "",
          "Here: mean over the phases of this measurement (3 grid phases, fully automatic chain). T3 has no stage orders or pipelines; the frozen pipeline in the automatic order is the nearest counterpart.", ""]
    head = ["scan", "item", "N", "T3 mean dev %", "frozen, automatic (mean over phases) %", "shipped, automatic %", "frozen, masks-first %", "shipped, masks-first %"]
    body = []
    for scan in sorted({r["scan"] for r in rows}):
        pref = short(scan)
        for rank in sorted({r["rank"] for r in rows if r["scan"] == scan}):
            nm = next(r["name_all"] for r in rows if r["scan"] == scan and r["rank"] == rank)
            for n in (48, 96):
                sub = [r for r in rows if r["scan"] == scan and r["rank"] == rank and r["n"] == n]
                if not sub:
                    continue
                cols = []
                for o, p in (("automatic", "frozen"), ("automatic", "shipped"), ("masks-first", "frozen"), ("masks-first", "shipped")):
                    ds = [r["dev_pct"] for r in sub if r["order"] == o and r["pipeline"] == p and r["dev_pct"] is not None]
                    cols.append(f(sum(ds) / len(ds), 2, True) if ds else "-")
                t3v = next((v for (sc, it, nn), v in t3.items() if sc == pref[:6] and nn == n and (it == nm or (it, nm) in (("kiwi", "mango"), ("kiwi", "kiwi")))), None)
                body.append([short(scan), nm, n, f(t3v, 1, True), *cols])
    L += md_table(head, body) + [""]
    L += ["## 4. Pose refinement, estimator and names (per variant; the all-frame run is the first row of each scan)", ""]
    head = ["scan", "N", "phase", "order", "pipeline", "refinement", "gain", "estimator (noise estimate, mm)", "names (largest first)", "items"]
    body = []
    for scan in sorted({r["scan"] for r in rows}):
        srows = [r for r in rows if r["scan"] == scan]
        done = set()
        for q in sorted(srows, key=lambda q: (q["order"], q["pipeline"], q["rank"])):          # the all-frame run first: its columns are carried in every variant row (`*_all`)
            if (q["order"], q["pipeline"]) in done:
                continue
            done.add((q["order"], q["pipeline"]))
            same = [x for x in srows if (x["order"], x["pipeline"], x["n"], x["phase_index"]) == (q["order"], q["pipeline"], q["n"], q["phase_index"])]
            body.append([short(scan), "all", "-", q["order"], q["pipeline"], q["refine_all"] or "-", f(q.get("gain_all"), 2), f"{q['estimator_all'] or '-'} ({f(q['sigma_all_mm'], 2)})",
                         ", ".join(str(x["name_all"]) for x in sorted(same, key=lambda x: x["rank"])), q["n_items_all"]])
        seen = set()
        for r in sorted(srows, key=lambda r: (r["n"], r["phase_index"], r["order"], r["pipeline"], r["rank"])):
            key = (r["n"], r["phase_index"], r["order"], r["pipeline"])
            if key in seen:
                continue
            seen.add(key)
            names = [x["name"] for x in sorted((q for q in srows if (q["n"], q["phase_index"], q["order"], q["pipeline"]) == key), key=lambda q: q["rank"])]
            body.append([short(scan), r["n"], r["phase_index"], r["order"], r["pipeline"], r["refine"] or "-", f(r["gain"], 2), f"{r['estimator'] or '-'} ({f(r['sigma_mm'], 2)})", ", ".join(map(str, names)), r["n_items"]])
    L += md_table(head, body) + [""]
    nsame = sum(1 for r in rows if r["name_same"]) if rows else 0
    L += [f"Names equal to the all-frame run: {nsame} of {len(rows)} item rows. Refinement refused or estimator changed against the all-frame run: "
          f"{sum(1 for r in rows if r['refine'] != r['refine_all'])} and {sum(1 for r in rows if r['estimator'] != r['estimator_all'])} of {len(rows)} item rows (one cell holds up to two items).", ""]
    return "\n".join(L)


def cost_md(costs: list[dict], model: dict, plan: dict, fetch: Path, variants: list[dict]) -> str:
    L = ["# Frame subsampling: cost per scan (CPU and GPU seconds, upload size), measured on the chain's own logs", "",
         "CPU seconds = prep + lift-a + bundle + the run cells (2 pipelines, automatic order) + the run-M cells (2 pipelines, masks-first order) of the scan, as the runner printed them (one thread, one day-partition node; "
         "the same code on another node, another time, varies by 1.2-1.9 x, so the replicates over phases are shown). GPU seconds = the 8B namer + SAM 3 pass A + SAM 3 pass B of the scan (pass B runs only for a scan whose A5 names hold a prompt that pass A did not dump: column 'pass B'); the fixed seconds of a GPU job "
         "(server and model start-up) are not in them. Upload = bytes of the folder the upload sends (rgb, depth, conf, frames.jsonl, meta.json, subsample.json).", ""]
    traj = {v["folder"]: v.get("trajectory") or {} for v in variants}
    head = ["scan", "N", "phase", "frames", "upload MB", "CPU s", "GPU s", "pass B", "complete", "deg per kept frame", "median step deg"]
    body = []
    for c in sorted(costs, key=lambda c: (c["scan"], 10 ** 6 if c["n"] == "all" else c["n"], c["phase_index"])):
        tr = traj.get(c["folder"], {})
        body.append([short(c["scan"]), c["n"], c["phase_index"], c["frames"], f(c["upload_bytes"] / 1e6, 1), f(c["cpu_s"], 0), f(c["gpu_s"], 0), c["pass_b"], "yes" if c["complete"] else "NO",
                     f(tr.get("azimuth_deg_per_kept_frame"), 2), f(tr.get("median_step_deg_kept"), 2)])
    L += md_table(head, body) + [""]
    L += ["## Per scan and N: mean over the phases (min - max)", ""]
    head = ["scan", "N", "runs", "frames", "upload MB", "CPU s mean (min - max)", "GPU s mean (min - max)", "upload at 0.75 MB/s, s"]
    body = []
    for scan in sorted({c["scan"] for c in costs}):
        for n in list(CANDIDATES) + ["all"]:
            cs = [c for c in costs if c["scan"] == scan and c["n"] == n and c["complete"]]
            if not cs:
                continue
            cpu, gpu = [c["cpu_s"] for c in cs], [c["gpu_s"] for c in cs]
            body.append([short(scan), n, len(cs), cs[0]["frames"], f(sum(c["upload_bytes"] for c in cs) / len(cs) / 1e6, 1), f"{sum(cpu) / len(cpu):.0f} ({min(cpu):.0f} - {max(cpu):.0f})",
                         f"{sum(gpu) / len(gpu):.0f} ({min(gpu):.0f} - {max(gpu):.0f})", f(sum(c["upload_bytes"] for c in cs) / len(cs) / 1e6 / UPLOAD_MB_S, 0)])
    L += md_table(head, body) + [""]
    acc = D.cost_report(Path(fetch), plan)
    L += [f"GPU jobs of the chain: {len(acc['gpu_jobs'])}, {acc['gpu_seconds']} s = {acc['gpu_seconds'] / 3600:.2f} GPU-h. Types: "
          + ", ".join(sorted({(j['partition'] or '?') for j in acc['gpu_jobs']})) + ".", ""]
    L += md_table(["job", "name", "partition (GPU type)", "elapsed s", "node"], [[j["job"], j["name"], j["partition"] or "?", j["elapsed_s"], j["node"]] for j in acc["gpu_jobs"]]) + [""]
    L += ["## Fitted cost model (fixed + per-frame seconds, affine fit over the scans of this chain)", ""]
    L += md_table(["stage", "fixed s", "s per frame", "scans"], [[k, v["fixed_s"], v["per_frame_s"], v["points"]] for k, v in model["fits"].items()]) + [""]
    L += [f"GPU: SAM 3 pass A {model['dump_a']} s/frame, pass B {model['dump_b']} s/frame, 8B namer {model['namer_per_scan_s']} s/scan, fixed seconds of a GPU job: stage a {model['gpu_a_fixed_s']}, stage b {model['gpu_b_fixed_s']}.", ""]
    return "\n".join(L)


def scaling_md(model: dict, base: dict, bytes_per_frame: float, variants: list[dict], costs: list[dict]) -> tuple[str, dict]:
    L = ["# Frame subsampling: what a session scan of about 1000 frames costs, in full and subsampled, and the 56-scan session turnaround", "",
         "**Nothing here was measured on a scan of 900-1350 frames**: a real long scan remains untested until the app is built and a guided scan is recorded. The costs below are the measured costs of N-frame scans "
         f"(N = 48, 96, 128, and the 292- and 207-frame scans in full) and, for the 1000-frame scan in full, an extrapolation: this chain's affine fit and, next to it, the cost model of the realready scale test "
         f"(pseudo-scans of up to 1168 frames, `results/realsession/cost_model.json`). Upload: {bytes_per_frame / 1e6:.3f} MB per frame measured on the derived folders, {UPLOAD_MB_S} MB/s measured by track MAIN/realready.", ""]
    stages = [("prep", "prep"), ("lift_a", "lift-a"), ("bundle", "bundle"), ("run", "run frozen (automatic)"), ("run_shipped", "run shipped (automatic)"), ("run_m", "run-M frozen (masks-first)"), ("run_shipped_m", "run-M shipped (masks-first)")]

    def cpu_s(mdl, frames):
        return sum(D.stage_s(mdl, k, frames) for k, _ in stages)

    def gpu_s(mdl, frames):
        return (mdl["dump_a"] + mdl["dump_b"]) * frames + mdl["namer_per_scan_s"] + mdl["a5_per_scan_s"]

    L += ["## 1. One scan of 1000 frames: CPU seconds (sum of the stages above, one thread) and marginal GPU seconds (SAM 3 passes + namer; a GPU job also has about "
          f"{model['gpu_a_fixed_s'] + model['gpu_b_fixed_s']:.0f} s of fixed start-up)", ""]
    body = []
    for label, frames, mdl in (("full, this chain's fit", 1000, model), ("full, realready scale-test model", 1000, base)):
        body.append([label, frames, f(cpu_s(mdl, frames) / 60.0, 1), f(gpu_s(mdl, frames), 0), f(frames * bytes_per_frame / 1e6, 0), f(frames * bytes_per_frame / 1e6 / UPLOAD_MB_S / 60.0, 0)])
    for n in CANDIDATES:
        body.append([f"subsampled to N = {n} (this chain's fit)", n, f(cpu_s(model, n) / 60.0, 1), f(gpu_s(model, n), 0), f(n * bytes_per_frame / 1e6, 0), f(n * bytes_per_frame / 1e6 / UPLOAD_MB_S / 60.0, 0)])
    L += md_table(["case", "frames processed", "CPU min", "GPU s", "upload MB", "upload min"], body) + [""]
    L += ["## 2. The 56-scan session (41 guided scans of 1125 frames, 15 free scans of 450 frames, the nominal case of docs/REAL_SESSION_RUN.md section 8), 12 concurrent GPU jobs", "",
          "Hours from 'the last scan is on this machine' to 'the tables exist' under the three upload strategies of that document (a scan with fewer than N frames is kept whole; the upload during the day cannot "
          "go below the four scans of the last plate, which exist only after the last scan; the phone is pulled about once an hour, so the real leftover can be larger: `docs/REAL_SESSION_DAY.md` section B). "
          f"Bytes per frame: {bytes_per_frame / 1e6:.3f} MB (pooled over the scans of this chain), so the 'all' row is {41 * 1125 + 15 * 450:d} frames x that.", ""]
    proj = {}
    head = ["N", "session upload GB", "cluster hours (chain only)", "GPU hours"] + [f"tables after the last scan, h: {name}" for name, _ in STRATEGIES]
    body = []
    for n in list(CANDIDATES) + [None]:
        mdl = model if n is not None else base
        pr = project_for_n(mdl, n, bytes_per_frame)
        proj["all" if n is None else n] = pr
        body.append([pr["n"], pr["total_gb"], pr["cluster_hours"], pr["gpu_hours"]] + [s["hours_to_tables"] for s in pr["strategies"]])
    L += md_table(head, body) + [""]
    L += ["The row 'all' uses the realready cost model (scale test, up to 1168 frames; docs/REAL_SESSION_RUN.md section 8 has 46 GB, 2.4 h, 13.6 / 17.5 / 19.7 h at 0.8777 MB per frame). The rows of N use this chain's fit.", ""]
    L += ["### Fewer GPU jobs: the plan's own choice (about 45 min of SAM 3 per job, at least one per mode) against the 12 concurrent jobs the account allows", ""]
    head = ["N", "GPU jobs (plan rule)", "cluster hours", "GPU hours", "12 GPU jobs: cluster hours", "GPU hours"]
    body = []
    for n in list(CANDIDATES) + [None]:
        mdl = model if n is not None else base
        fg = 1125.0 if n is None else min(1125.0, n)
        ff = 450.0 if n is None else min(450.0, n)
        k = max(2, min(D.GPU_SHARD_MAX, math.ceil((41 * fg + 15 * ff) * (mdl["dump_a"] + mdl["dump_b"]) / 2700.0)))
        a, b = project_for_n(mdl, n, bytes_per_frame, gpu_jobs=k), proj["all" if n is None else n]
        body.append([b["n"], k, a["cluster_hours"], a["gpu_hours"], b["cluster_hours"], b["gpu_hours"]])
        proj["all" if n is None else n]["plan_rule"] = {"gpu_jobs": k, "cluster_hours": a["cluster_hours"], "gpu_hours": a["gpu_hours"]}
    L += md_table(head, body) + [""]
    L += ["Upload hours behind each strategy:", ""]
    L += md_table(["N"] + [name for name, _ in STRATEGIES], [[pr["n"]] + [f"{s['left_gb']} GB left, {s['upload_hours']} h" for s in pr["strategies"]] for pr in proj.values()]) + [""]
    # N as degrees of azimuth per kept frame: what the two real scans covered, and what a session scan at the same N would be
    spac = {(v["scan"], v["n"]): (v.get("trajectory") or {}).get("azimuth_deg_per_kept_frame") for v in variants if v.get("phase_index") == 0}
    spac = {k: x for k, x in spac.items() if x is not None}
    if spac:
        scans = sorted({k[0] for k in spac})
        lo, hi = min(spac.values()), max(spac.values())
        arcs = {sc: next(spac[(sc, n)] * (n - 1) for n in CANDIDATES if (sc, n) in spac) for sc in scans}
        L += ["## 3. N as degrees of azimuth per kept frame: what the real scans covered, and what a session scan at the same N would be", "",
              "A scan of F frames kept down to N has about (azimuth swept) / (N - 1) degrees between kept frames, whatever F is; what the measurement covers is a range of that spacing, not of N. "
              f"Measured here: {lo:.1f} to {hi:.1f} deg per kept frame ({', '.join(f'scan {short(sc)} sweeps {arcs[sc]:.0f} deg' for sc in scans)}). The projection for a session scan follows the guided protocol "
              "(one steep orbit and one low ring = 720 deg of azimuth; a free scan one orbit = 360 deg, `docs/REAL_SESSION.md` section 2) and is NOT a measurement: nobody has recorded a guided scan yet.", ""]
        head = ["N"] + [f"scan {short(sc)} measured, deg per kept frame" for sc in scans] + ["session guided scan (720 deg), deg", "session free scan (360 deg), deg", "guided spacing against the measured range"] + [f"same spacing on scan {short(sc)} = N" for sc in scans]
        body = []
        for n in CANDIDATES:
            g = 720.0 / (n - 1)
            verdict = "inside" if lo <= g <= hi else ("COARSER than any measured" if g > hi else "finer than any measured")
            body.append([n] + [f(spac.get((sc, n)), 2) for sc in scans] + [f(g, 2), f(360.0 / (n - 1), 2), verdict] + [f"{1 + arcs[sc] / g:.0f}" for sc in scans])
        L += md_table(head, body) + [""]
    return "\n".join(L), proj


# ----------------------------------------------------------------------------------------------------------------------------
# Commands
# ----------------------------------------------------------------------------------------------------------------------------

def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    fields = fields or (list(rows[0].keys()) if rows else [])
    with path.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def cmd_measure(a) -> int:
    work, out = Path(a.work), Path(a.out)
    fetch = work / "fetch"
    plan = json.loads((work / "plan" / "plan.json").read_text())
    variants = json.loads((work / "variants_index.json").read_text())
    runs = load_runs(fetch)
    modes = {u["folder"]: u["mode"] for u in plan["units"]}
    rows = deviation_rows(runs, modes)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "items.csv", rows)
    rule = apply_rule(rows)
    (out / "recommendation.json").write_text(json.dumps(rule, indent=1))
    t3 = parse_t3(Path(a.real_check))
    (out / "deviation.md").write_text(deviation_md(rows, rule, t3, {}))
    ov = phase_overlap(work)
    if ov:
        (out / "phase_overlap.md").write_text(phase_overlap_md(ov))
    costs = scan_costs(fetch, plan)
    write_csv(out / "cost_rows.csv", [{k: v for k, v in c.items() if k != "stages"} for c in costs])
    base = D.load_cost(Path(a.cost_model))
    model = fit_model([c for c in costs if c["complete"]], fetch, plan, base)
    tot_b = sum(c["upload_bytes"] for c in costs)
    tot_f = sum(c["frames"] for c in costs)
    bpf = tot_b / tot_f if tot_f else 0.88e6                                       # bytes per frame pooled over every scan of the chain (derived and all-frame folders)
    (out / "cost.md").write_text(cost_md(costs, model, plan, fetch, variants))
    sc_text, proj = scaling_md(model, base, bpf, variants, costs)
    (out / "scaling.md").write_text(sc_text)
    (out / "cost_model_fitted.json").write_text(json.dumps({k: v for k, v in model.items()}, indent=1))
    (out / "scaling.json").write_text(json.dumps(proj, indent=1))
    if (fetch / "stage_times.csv").is_file():
        (out / "stage_times.csv").write_text((fetch / "stage_times.csv").read_text())
    rec = ["# Recommendation by the rule fixed before the measurement (docs/REAL_SUBSAMPLE.md section 0)", "", rule["rule"] + ".", ""]
    rec += md_table(["N", "cells", "worst abs deviation %", "missing items", "qualifies"], [[n, v["cells"], f(v["worst_abs_dev_pct"], 3), v["missing_items"], "yes" if v["qualifies"] else "no"] for n, v in rule["per_n"].items()]) + [""]
    rec += [f"**Recommended: {'all frames' if rule['recommended'] == 'all' else 'N = ' + str(rule['recommended'])}.**", ""]
    (out / "recommendation.md").write_text("\n".join(rec))
    print("\n".join(rec))
    print(f"written: {out}")
    return 0


def cmd_check(a) -> int:
    """The all-frame check of the first plate: the scans of PLATE in the main (subsampled) run against the all-frame run of the same scans, per pipeline, order and item."""
    main, full = load_runs(Path(a.main)), load_runs(Path(a.full))
    plate = a.plate.lower()
    rows = []
    for (order, arm, folder), res in sorted(main.items()):
        if not re.search(rf"_{plate}_[gf]\d$", folder):
            continue
        ref = full.get((order, arm, folder))
        ref_items, its = items_of(ref), items_of(res)
        ci, rc = cell_info(res), cell_info(ref)
        for rank, rit in enumerate(ref_items, 1):
            it = its[rank - 1] if rank - 1 < len(its) else None
            v, rv = (volume(it) if it else None), volume(rit)
            dev = None if v is None or not rv else 100.0 * (v - rv) / rv
            rows.append({"scan": folder, "pipeline": ARM_PIPELINE[arm], "arm": arm, "order": order, "rank": rank, "name": None if it is None else it.get("name"), "name_all": rit.get("name"),
                         "volume_ml": v, "volume_all_ml": rv, "dev_pct": dev, "abs_dev_pct": 100.0 if dev is None else abs(dev), "refine": ci["refine"], "refine_all": rc["refine"],
                         "estimator": ci["estimator"], "estimator_all": rc["estimator"], "sigma_mm": ci["sigma_mm"], "sigma_all_mm": rc["sigma_mm"]})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / f"check_{plate}.csv", rows)
    worst = max(rows, key=lambda r: r["abs_dev_pct"]) if rows else None
    L = [f"# All-frame check of plate {a.plate} against the subsampled run (registered check)", "",
         "Deviation of each item volume of the subsampled run from the all-frame run of the same scan, pipeline and stage order, %. Items matched by rank of volume in the all-frame run.", ""]
    L += md_table(["scan", "pipeline", "order", "item", "subsampled mL", "all-frame mL", "dev %", "refinement (sub / all)", "estimator (sub / all)", "noise mm (sub / all)"],
                  [[r["scan"], r["pipeline"], r["order"], f"{r['rank']}: {r['name_all']}" + ("" if r["name"] == r["name_all"] else f" (subsampled run: {r['name']})"), f(r["volume_ml"], 1), f(r["volume_all_ml"], 1), f(r["dev_pct"], 2, True),
                    f"{r['refine'] or '-'} / {r['refine_all'] or '-'}", f"{r['estimator'] or '-'} / {r['estimator_all'] or '-'}", f"{f(r['sigma_mm'], 1)} / {f(r['sigma_all_mm'], 1)}"] for r in rows]) + [""]
    L += [("No scan of this plate in the main run." if worst is None else f"Largest absolute deviation: {worst['abs_dev_pct']:.2f} % ({worst['scan']}, {worst['pipeline']}, {worst['order']}, item {worst['rank']}).")]
    (out / f"check_{plate}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[-1:]))
    return 0


def cmd_upload(a) -> int:
    """The 'uploaded <folder>: X MB in T s (R MB/s)' lines of run_session.sh --stage early-upload runs (one log per N, named up_n<N>.txt), as a table.  The script prints MiB."""
    rows = []
    for lp in a.logs:
        m = re.search(r"up_n(\d+)", str(lp))
        for ln in Path(lp).read_text().splitlines():
            u = re.search(r"uploaded (\S+): (\d+) MB in (\d+) s", ln)
            if u:
                rows.append({"n": int(m.group(1)) if m else None, "folder": u.group(1), "mib": int(u.group(2)), "s": int(u.group(3))})
    L = ["# Upload of the derived folders over the real link (run_session.sh --stage early-upload --subsample N on the two real scans, one stream, rsync -az --skip-compress=jpg)", "",
         "Seconds are as the script logged them (wall clock of the rsync, one folder at a time); MiB are bytes / 1048576; the shared ssh connection also carried this track's own short queue checks during the transfers (other tracks' use of it is not known).", ""]
    L += md_table(["N", "scan", "MiB", "s", "MiB/s"], [[r["n"], r["folder"], r["mib"], r["s"], f(r["mib"] / max(r["s"], 1), 2)] for r in rows]) + [""]
    if rows:
        tot_mib, tot_s = sum(r["mib"] for r in rows), sum(r["s"] for r in rows)
        L += [f"All {len(rows)} transfers: {tot_mib} MiB in {tot_s} s = {tot_mib / max(tot_s, 1):.2f} MiB/s = {tot_mib * 1.048576 / max(tot_s, 1):.2f} MB/s (track MAIN/realready measured 0.70-0.73 MiB/s = 0.75 MB/s for the full scans).", ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L[-2:]))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("--work", type=Path, required=True)
    m.add_argument("--out", type=Path, required=True)
    m.add_argument("--real-check", default=str(REPO / "docs" / "REAL_CHECK.md"))
    m.add_argument("--cost-model", default=str(REPO / "results" / "realsession" / "cost_model.json"))
    c = sub.add_parser("check")
    c.add_argument("--main", type=Path, required=True)
    c.add_argument("--full", type=Path, required=True)
    c.add_argument("--plate", required=True)
    c.add_argument("--out", type=Path, required=True)
    u = sub.add_parser("upload")
    u.add_argument("--logs", type=Path, nargs="+", required=True)
    u.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    return {"measure": cmd_measure, "check": cmd_check, "upload": cmd_upload}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
