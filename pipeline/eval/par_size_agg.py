"""Aggregation of the size supplement of the posereal study (docs/POSE_REALISTIC.md amendments A6 and A7, items 7, 8 and 10, gates G6 and G7).  numpy / scipy, plus pandas through `eval.corrfit_dual_collect`
(library, unchanged); runs locally on copied jsons.

    python -m eval.par_size_agg agg    --root OUT --out results/par_posereal/size [--sets S285,V95,D21] [--pre PREDIR] [--d21-scenes FILE] [--sealed-rows CSV] [--szp-rows CSV] [--ref REF] [--boot 2000]
    python -m eval.par_size_agg items  --root OUT --out DIR [--sets ...]                         the item table of A6 item 10 (items_<set>.csv) and the per-scan table (scans_<set>.csv)
    python -m eval.par_size_agg tables --root OUT --out DIR [--sets ...] [--boot 2000]           tables.json / tables.md: A6 item 7 and the words of item 8, by recipe (A7)
    python -m eval.par_size_agg g6     --root OUT --scenes FILE|ids [--ref REF] [--caps T0,T2] [--strict] [--out FILE]      (exit 0 PASS / PASS_ENV_DRIFT / NA, 3 STOP, 4 --strict: a requested scan has no valid result)
    python -m eval.par_size_agg g7     --root OUT --sealed-rows CSV [--szp-rows CSV] [--out FILE]   (reported, blocks nothing; exit 0)
    python -m eval.par_size_agg make-g6-ref --items results/par_posereal/items.csv --out pipeline/eval/par_size_g6_ref.csv

ROOT/<set>/<capture>__<cond>/<scene>.json are the run jsons of `eval.par_size run` (= `eval.corrfit_dual_run` outputs, collected with `eval.corrfit_dual_collect.collect`), ROOT/<set>/<capture>__<cond>/side/<scene>.json its
sidecars.  One row per item: the true volume, the stock (gate) volume, the forced-carve volume, the plane-closing volume (with the underside correction), the path the gate chose (carve | plane), and per scan sigma (mm),
the refinement mode and the number of views, the recipe stratum of the scene (v1 | v2, from the sidecar) and the mark g_scope (g1 | fallback | as_is).  Strict per-item APE = 100 |V - V_gt| / V_gt, signed error =
100 (V - V_gt) / V_gt (percent, as `eval.lowring_agg`); medians over items, scene-clustered percentile bootstrap (2000 resamples, seed 0: `eval.lowring_agg.boot_stat` / `paired_delta`, imported), plates only.

Amendment A7 (by recipe).  RF exists on the recipe-v1 scenes only; G and C0 on both strata.  Every table of A6 item 7 is printed for the v1 scenes, for the v2 scenes and, where the cell holds both, for all scenes
(a cell with one stratum only has that view); C0 is labelled "C0 (stock law)" on v1 and "C0 (recipe-v2 law)" on v2.  The words of A6 item 8 are read for RF on the v1 scenes of S285 and printed for G on v1, v2 and all
scenes; the premise sentence is RF on v1, the bound is G on the same v1 scenes.  D is the median of the per-item differences APE(plane) - APE(carve); the difference of the two medians is printed beside it with its
own word; where the two words differ the cell is flagged DISAGREE and the premise is not called supported.  A contrast between v1 and v2 is descriptive and decides no word.

A6 item 7 (descriptive tables).  Per set, capture, condition and size bin of the TRUE volume (below 10 mL, 10 to 20, 20 to 80, 80 mL and above; the edges (10, 20, 40, 80) of MAIN's anatomy tool
`pipeline/tools/confirm_anatomy.py` SIZE_EDGES with 20-40 and 40-80 merged; a bin is closed on the left and open on the right, `np.searchsorted(edges, v, side="right")`, so exactly 10 is in "10 to 20" and exactly 80 in
"80 mL and above"): the number of items; the median signed error and the median strict APE of forced carve, of plane closing and of the stock gate; the paired per-item difference of APE, plane closing minus forced
carve (READING: the median of the per-item differences APE_plane - APE_carve with its interval, which is also the D of item 8; the difference of the two medians, the "paired difference" of section 4 of the study, is
printed next to it with its own word, flagged when the two words differ: the planner confirms the reading before rows exist); the share of items the gate sends to carve;
sigma and the refusal share per condition (refusal = any refinement mode other than `refine`, A3 item 5); the slope of log |error in mL| on log true volume for forced carve (items with a zero error left out, counted);
where C0 rows of the same items exist, the paired differences RF minus C0 and G minus C0 of the signed error of forced carve, by bin (median of the per-item differences; difference of medians next to it).

A6 item 8 (words, S285, per capture, for each of the two small bins, T2 read first).  With S the median signed error of forced carve under RF and [lo, hi] its 95 % interval: PERSISTS if lo > +10 %; WITHIN 10 % if
lo > -10 % and hi < +10 %; REVERSED if hi < -10 %; otherwise UNCLEAR.  With D the paired difference of APE (plane closing minus forced carve) under RF: PLANE BETTER if its interval lies below 0 (hi < 0), CARVE BETTER
if it lies above 0 (lo > 0), otherwise NO RESOLVABLE DIFFERENCE.  The premise of a size rule (plane closing for small items) is "supported under matched poses" for a capture only if D is PLANE BETTER in the bin below
10 mL.  The same words are printed for G as a bound.  Every threshold is a named constant below; none is changed after rows exist.

Gate G6 (D21, graded as G2: `eval.par_posereal_agg.grade`): under G and RF the stock column equals the tier-1 item rows (`results/par_posereal/items.csv`, tags T0 / T2 x G / RF) and the forced-carve column equals
the twin rows (tags Gc / RFc), item by item (PASS within 1e-6 mL, PASS_ENV_DRIFT within 0.1 % of the item's volume, STOP otherwise).  The reference is the committed subset `par_size_g6_ref.csv` next to this file
(the 528 rows of those eight tags, a test pins it to the rows of items.csv).  Gate G7 (reported, blocks nothing): the stock column of the C0 subset against the published sealed rows of the same configuration, arms
GTM_T0 / GTM_T2 of results/confirm/main/rows_items.csv (column V_hat at (scene, gid = item id)); those rows carry no carve / plane path, so the path is not compared.  A7 item 5 extends G7: with --szp-rows (MAIN/sizepolicy's
items csv of `eval.szp_collect`, docs/SIZE_POLICY.md 0.2: columns set, capture, sensor, scene, item_id, scored, n_gt, true_vol_ml, dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane; rows of set A and sensor ip)
the stock, forced-carve and plane-closing columns of the 16 C0 scenes are compared by (scene, item id, capture) on raw volumes (their file holds no floor at 1 mL and no imputation; those are applied by their policies),
graded as G2 and only reported.  The format is the documented one: at the time of writing MAIN had committed no items table, so the code is tested on a synthetic file.

Planner's correction of 2026-12-04 (stage SZ-3): MAIN's items csv is a local file (never committed, never copied; 177 columns; celltags A_T0_ip / A_T2_ip = S285, D_T0_ip / D_T2_ip = D21, C_T2_ip = V95).  With
--szp-rows `agg` also builds, in `eval.par_size_c0`, the C0 cells of those rows (raw volume columns, our recipe strata) and the paired tables RF minus C0 and G minus C0 of the signed error and the APE of forced carve
on the items both hold; they go to tables.json (`c0_main`) and tables.md, never to the item tables.  MAIN's rule of the same day: no breakdown by family or by food name anywhere, so the item tables carry no name.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

from eval import lowring_agg as LA
from eval import par_dual_agg as PD
from eval import par_posereal_agg as AG

HERE = Path(__file__).resolve().parent
G6_REF = HERE / "par_size_g6_ref.csv"
RUNG = PD.RUNG                                                       # "B": the key of the one rung the policy tables of par_dual_agg are built on

# ------------------------------------------------------------------------------------------------------------- the declared constants (A6), in one place
BOOT, SEED = 2000, 0                                                 # A6 item 7: scene-clustered bootstrap, 2000 resamples, seed 0 (the boot_stat default)
SIZE_EDGES = (10.0, 20.0, 80.0)                                      # mL; MAIN's SIZE_EDGES = (10, 20, 40, 80) with 20-40 and 40-80 merged (A6 item 7); a bin is [lo, hi)
SIZE_LABELS = ("below 10 mL", "10 to 20 mL", "20 to 80 mL", "80 mL and above")
SMALL_BINS = ("below 10 mL", "10 to 20 mL")                          # A6 item 8: the two small bins
PREMISE_BIN = "below 10 mL"                                          # A6 item 8: the premise is read in this bin
PERSIST_LO_PCT = 10.0                                                # PERSISTS if lo > +10 %
WITHIN_PCT = 10.0                                                    # WITHIN 10 % if lo > -10 % and hi < +10 %
REVERSED_HI_PCT = -10.0                                              # REVERSED if hi < -10 %
W_PERSISTS, W_WITHIN, W_REVERSED, W_UNCLEAR = "PERSISTS", "WITHIN 10 %", "REVERSED", "UNCLEAR"
W_PLANE, W_CARVE, W_NODIFF = "PLANE BETTER", "CARVE BETTER", "NO RESOLVABLE DIFFERENCE"
W_NODATA = "NO DATA"
PREMISE_TEXT = "supported under matched poses"
G_BOUND_TEXT = "a premise that also holds under G does not come from pose error"          # the sentence of A6 item 8
WORDS_SET = "S285"                                                   # A6 item 8 is declared for S285
WORDS_CAPS = ("T2", "T0")                                            # T2 is the capture that ships and is read first
POLICIES = ("stock", "carve", "plane")
POLICY_NAME = {"stock": "stock gate", "carve": "forced carve", "plane": "plane closing"}
CAPTURES = ("T0", "T2")
G6_CAPS, G6_CONDS = CAPTURES, ("G", "RF")
G6_COLUMNS = (("stock", ""), ("carve", "c"))                         # (column of the dual rows, suffix of the reference tag): the stock column against T0__G, the forced carve against the twin T0__Gc
GT_TOL_ML = AG.GATE_ABS_ML                                           # the true volume of a job item must equal the reference's (1e-6 mL, the gate tolerance)
G6_TAGS = tuple(f"{cap}__{cond}{suf}" for cap in G6_CAPS for cond in G6_CONDS for _, suf in G6_COLUMNS)
GTM_ARM = {"T0": "GTM_T0", "T2": "GTM_T2"}                           # the sealed arms of the dual runner's stock configuration (GT masks and names, shipped volume stage, correction off)
ITEM_COLS = ("set", "capture", "condition", "scene", "item_id", "true_vol_ml", "v_stock_ml", "v_carve_ml", "v_plane_ml", "gate_path", "sigma_mm", "refinement", "views",
             "n_gt", "scored", "eligible", "views_source", "recipe", "g_scope")             # no food name: MAIN's rule of 2026-12-04 (no breakdown by family or by name anywhere), A6 item 10 does not list one
VIEWS = ("v1", "v2", "all")                                          # A7 item 3: the recipe strata of a cell and, where it holds both, all scenes
VIEW_NAME = {"v1": "recipe-v1 scenes", "v2": "recipe-v2 scenes", "all": "all scenes"}
WORDS_VIEWS = {"RF": ("v1",), "G": ("v1", "v2", "all")}              # A7 item 4: RF is read on the v1 scenes; G is printed for v1 (the scenes RF has), v2 and all scenes
SZP_SET, SZP_SENSOR = "A", "ip"                                      # MAIN/sizepolicy's rows (szp_collect items csv): set A = the 285 spent sealed plates, sensor ip = iphone_v2 (celltags A_T0_ip, A_T2_ip)
SZP_COLUMNS = (("stock", "dual_v_stock"), ("carve", "dual_v_carve"), ("plane", "dual_v_plane"))   # compared on raw volumes: the rows file holds no floor and no imputation (their policies apply those later)


# ------------------------------------------------------------------------------------------------------------- bins and words
def bin_index(v: float) -> int:
    """Index of the size bin of a TRUE volume (mL): [lo, hi) bins, `np.searchsorted(SIZE_EDGES, v, side="right")` (the rule of MAIN's size_index); a non-finite volume is not binned (-1)."""
    if v is None or not math.isfinite(v):
        return -1
    return int(np.searchsorted(np.array(SIZE_EDGES), float(v), side="right"))


def bin_label(v: float) -> str | None:
    i = bin_index(v)
    return None if i < 0 else SIZE_LABELS[i]


def _finite(*xs) -> bool:
    return all(x is not None and math.isfinite(x) for x in xs)


def word_overestimate(lo: float, hi: float) -> str:
    """A6 item 8 on the interval [lo, hi] (percent) of S, the median signed error of forced carve under RF: PERSISTS if lo > +10 %; WITHIN 10 % if lo > -10 % and hi < +10 %; REVERSED if hi < -10 %; else UNCLEAR."""
    if not _finite(lo, hi):
        return W_NODATA
    if lo > PERSIST_LO_PCT:
        return W_PERSISTS
    if lo > -WITHIN_PCT and hi < WITHIN_PCT:
        return W_WITHIN
    if hi < REVERSED_HI_PCT:
        return W_REVERSED
    return W_UNCLEAR


def word_difference(lo: float, hi: float) -> str:
    """A6 item 8 on the interval [lo, hi] of D, the paired difference of APE (plane closing minus forced carve): PLANE BETTER if it lies below 0, CARVE BETTER if above 0, else NO RESOLVABLE DIFFERENCE."""
    if not _finite(lo, hi):
        return W_NODATA
    if hi < 0:
        return W_PLANE
    if lo > 0:
        return W_CARVE
    return W_NODIFF


def premise_supported(d_word: str) -> bool:
    """The premise of a size rule is supported under matched poses for a capture only if D is PLANE BETTER in the bin below 10 mL."""
    return d_word == W_PLANE


# ------------------------------------------------------------------------------------------------------------- loading
def load_cell(root, set_: str, cap: str, cond: str, scenes=None) -> tuple:
    """(item rows, scan rows, info) of one cell ROOT/<set>/<cap>__<cond>: the items through `eval.corrfit_dual_collect.collect` and `par_dual_agg.canon`, the scans from the sidecars.  An item row carries the
    sidecar's refinement mode, views and gate flag of its scan."""
    from eval import corrfit_dual_collect as C
    d = Path(root) / set_ / f"{cap}__{cond}"
    info = {"dir": str(d), "found": d.is_dir(), "errors": {}, "missing": sorted(scenes or []), "n_files": 0}
    if not d.is_dir():
        return [], [], info
    it, _, _, rep = C.collect(Path(root) / set_, f"{cap}__{cond}", scenes)
    info.update(errors=rep.get("errors", {}), missing=rep.get("missing", []), n_files=rep.get("n_files", 0))
    scans: dict = {}
    for f in sorted((d / "side").glob("s*.json")) if (d / "side").is_dir() else []:
        if scenes is not None and f.stem not in set(scenes):
            continue
        try:
            scans[f.stem] = json.loads(f.read_text())
        except Exception:                                                                   # noqa: BLE001
            continue
    rows = []
    for r in it.to_dict("records"):
        c = PD.canon(r)
        sd = scans.get(c["scene"], {})
        c.update(set=set_, capture=cap, cond=cond, refine=sd.get("refine_mode"), views=sd.get("views"), views_source=sd.get("views_source"), gate_on=sd.get("gate_on"), recipe=sd.get("recipe"),
                 g_scope=sd.get("g_scope"))
        rows.append(c)
    return rows, [{**s, "set": set_, "capture": cap, "cond": cond} for s in scans.values()], info


def item_rows_table(rows: list) -> list:
    """The item table of A6 item 10 as dicts in ITEM_COLS order: set, capture, condition, scene, item id, true volume, the three volumes, gate path, sigma, refinement, views (+ n_gt, scored, eligible, views_source,
    recipe, g_scope).  The food name is not part of it (MAIN's rule of 2026-12-04: no breakdown by family or by name anywhere)."""
    out = []
    for r in rows:
        out.append({"set": r["set"], "capture": r["capture"], "condition": r["cond"], "scene": r["scene"], "item_id": r["id"], "true_vol_ml": r["gt"], "v_stock_ml": r["stock"], "v_carve_ml": r["carve"],
                    "v_plane_ml": r["plane"], "gate_path": "plane" if r["path_plane"] else "carve", "sigma_mm": r["sigma_mm"], "refinement": r.get("refine"), "views": r.get("views"),
                    "n_gt": int(r["n_gt"]) if _finite(r["n_gt"]) else "", "scored": int(bool(r["scored"])), "eligible": int(PD.eligible(r)), "views_source": r.get("views_source"), "recipe": r.get("recipe"),
                    "g_scope": r.get("g_scope")})
    return out


def write_csv(path, rows: list, cols) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cols), extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if (isinstance(r.get(k), float) and not math.isfinite(r[k])) or r.get(k) is None else r.get(k)) for k in cols})


def cells_of(root, sets) -> dict:
    """{(set, cap, cond): dir} of the cells present under ROOT."""
    out = {}
    for s in sets:
        for d in sorted((Path(root) / s).glob("T[02]__*")) if (Path(root) / s).is_dir() else []:
            cap, cond = d.name.split("__", 1)
            out[(s, cap, cond)] = d
    return out


def split_views(rows: list, scans: list) -> dict:
    """{view: (rows, scans)} of one cell (A7 item 3): "v1" and "v2" by the recipe stratum the sidecars record, "all" where the cell holds both strata or a row without a recorded stratum.  A cell with one stratum
    has that view only (its "all" would repeat it)."""
    out: dict = {}
    for v in ("v1", "v2"):
        r, s = [x for x in rows if x.get("recipe") == v], [x for x in scans if x.get("recipe") == v]
        if r or s:
            out[v] = (r, s)
    if len(out) == 2 or any(x.get("recipe") not in ("v1", "v2") for x in list(rows) + list(scans)):
        out["all"] = (rows, scans)
    return out


def cond_label(cond: str, view: str) -> str:
    """The name of a condition in a table (A7 item 3): C0 is the stock drift law on v1 scenes and the recipe-v2 law (rotation x 0.5, steps per unit time, no gravity anchor) on v2 scenes."""
    if cond != "C0":
        return cond
    return {"v1": "C0 (stock law)", "v2": "C0 (recipe-v2 law)"}.get(view, "C0 (stock law on v1, recipe-v2 law on v2)")


# ------------------------------------------------------------------------------------------------------------- statistics of one cell
def policy_X(rows: list) -> tuple:
    """X[policy][RUNG][(scene, id)] = {total_ml, gt_ml, scene, id, path} for the policies stock / carve / plane on the eligible items (exactly one scored GT owner, finite truth) whose three volumes are finite; the form
    `par_dual_agg.stats_one` / `paired` and `eval.lowring_agg` read.  -> (X, info) with the counts of what was left out."""
    X = {p: {RUNG: {}} for p in POLICIES}
    info = {"n_rows": len(rows), "not_eligible": 0, "nan_volume": 0, "no_bin": 0}
    for r in rows:
        if not PD.eligible(r):
            info["not_eligible"] += 1
            continue
        if not _finite(r["stock"], r["carve"], r["plane"]):
            info["nan_volume"] += 1
            continue
        if bin_index(r["gt"]) < 0:
            info["no_bin"] += 1
            continue
        k, gt = (r["scene"], r["id"]), r["gt"]
        for p, col, path in (("stock", "stock", "plane" if r["path_plane"] else "carve"), ("carve", "carve", "carve"), ("plane", "plane", "plane")):
            X[p][RUNG][k] = {"total_ml": r[col] - gt, "gt_ml": gt, "scene": r["scene"], "id": r["id"], "path": path}
    return X, info


def restrict(X: dict, label: str | None) -> dict:
    """The items of one size bin (None: every item)."""
    if label is None:
        return X
    return {p: {RUNG: {k: v for k, v in X[p][RUNG].items() if bin_label(v["gt_ml"]) == label}} for p in X}


def _trip(t) -> list:
    return [float(x) for x in t]


def share_carve(X: dict, scenes, boot: int) -> dict:
    """Share of the items the stock gate sends to carve, with a scene-clustered interval."""
    ks = sorted(k for k in X["stock"][RUNG] if k[0] in scenes)
    if not ks:
        return {"n": 0}
    carve = np.array([float(X["stock"][RUNG][k]["path"] == "carve") for k in ks])
    return {"n": len(ks), "share": _trip(LA.boot_stat(LA.by_scene(ks, carve), lambda s: float(np.mean(s[0])), boot))}


def bin_stats(X: dict, boot: int) -> dict:
    """The statistics of A6 item 7 on one set of items (a bin): the number of items, the median signed error and the median strict APE of the three policies, the paired difference of APE (plane closing minus
    forced carve: the median of the per-item differences is D, `item_median`; the difference of the medians is `delta_ape`), and the share of items the gate sends to carve."""
    scenes = {k[0] for k in X["stock"][RUNG]}
    n = len(X["stock"][RUNG])
    out: dict = {"n": n, "n_scenes": len(scenes)}
    if not n:
        return out
    for p in POLICIES:
        out[p] = PD.stats_one(X, p, scenes, boot)
    pd_ = PD.paired(X, "plane", "carve", scenes, boot)
    out["plane_minus_carve"] = pd_ if pd_.get("n") else {"n": 0}
    out["share_carve"] = share_carve(X, scenes, boot)
    return out


def slope_carve(X: dict, boot: int) -> dict:
    """The slope of log |error in mL| on log true volume for forced carve (all bins of the cell), scene-clustered interval; items with a zero error are left out and counted."""
    ks = sorted(X["carve"][RUNG])
    use = [k for k in ks if abs(X["carve"][RUNG][k]["total_ml"]) > 0.0 and X["carve"][RUNG][k]["gt_ml"] > 0.0]
    if len(use) < 3:
        return {"n": len(use), "n_zero_error": len(ks) - len(use)}
    x = np.log([X["carve"][RUNG][k]["gt_ml"] for k in use])
    y = np.log([abs(X["carve"][RUNG][k]["total_ml"]) for k in use])

    def stat(s):
        xs, ys = s[0], s[1]
        if len(xs) < 3 or float(np.ptp(xs)) == 0.0:
            return float("nan")
        return float(np.polyfit(xs, ys, 1)[0])
    return {"n": len(use), "n_zero_error": len(ks) - len(use), "slope": _trip(LA.boot_stat(LA.by_scene(use, x, y), stat, boot))}


def scan_stats(scans: list, boot: int) -> dict:
    """Per condition: the number of scans, median sigma (mm) and the refusal share (any refinement mode other than `refine`), the share of scans with the gate on, each with a scene-clustered interval."""
    if not scans:
        return {"n": 0}
    out: dict = {"n": len(scans)}
    sig = [s for s in scans if _finite(s.get("sigma_mm"))]
    out["n_sigma"] = len(sig)
    if sig:
        out["sigma_mm"] = _trip(LA.boot_stat([(np.array([float(s["sigma_mm"])]),) for s in sig], lambda t: float(np.median(t[0])), boot))
    mode = [s for s in scans if s.get("refine_mode") is not None]
    out["n_refine_mode"] = len(mode)
    if mode:
        out["refusal_share"] = _trip(LA.boot_stat([(np.array([float(s["refine_mode"] != "refine")]),) for s in mode], lambda t: float(np.mean(t[0])), boot))
    gate = [s for s in scans if s.get("gate_on") is not None]
    if gate:
        out["gate_on_share"] = _trip(LA.boot_stat([(np.array([float(bool(s["gate_on"]))]),) for s in gate], lambda t: float(np.mean(t[0])), boot))
    return out


def cell_tables(rows: list, scans: list, boot: int) -> dict:
    """Everything A6 item 7 asks for about one (set, capture, condition) cell: the bins and the whole cell, the slope, the scan statistics."""
    X, info = policy_X(rows)
    bins = {lab: bin_stats(restrict(X, lab), boot) for lab in SIZE_LABELS}
    return {"items": info, "bins": bins, "all": bin_stats(X, boot), "slope": slope_carve(X, boot), "scans": scan_stats(scans, boot)}


def vs_c0(rows_by_cond: dict, conds=("RF", "G"), boot: int = BOOT) -> dict:
    """RF minus C0 and G minus C0 of the signed error of forced carve on the items both conditions hold (the C0 subset), by bin: the median of the per-item differences with its interval (`item_median`), the
    difference of the medians (`delta`) and the two medians."""
    Xc = {c: policy_X(rows_by_cond[c])[0]["carve"] for c in list(conds) + ["C0"] if c in rows_by_cond}
    out: dict = {}
    if "C0" not in Xc:
        return out
    for c in conds:
        if c not in Xc:
            continue
        keys_all = sorted(k for k in Xc[c][RUNG] if k in Xc["C0"][RUNG])
        out[c] = {}
        for lab in SIZE_LABELS + ("all",):
            ks = [k for k in keys_all if lab == "all" or bin_label(Xc[c][RUNG][k]["gt_ml"]) == lab]
            if not ks:
                out[c][lab] = {"n": 0}
                continue
            sc = {k[0] for k in ks}
            pdl = LA.paired_delta(Xc, c, RUNG, "C0", sc, LA.signed, keys=ks, n=boot)
            out[c][lab] = {"n": pdl["n"], "n_scenes": pdl["n_scenes"], "arm": _trip(pdl["arm"]), "base": _trip(pdl["base"]), "delta": _trip(pdl["delta"]), "item_median": _trip(pdl["item_median_delta"])}
    return out


# ------------------------------------------------------------------------------------------------------------- the words of A6 item 8
def cell_words(ct: dict | None, lab: str) -> dict:
    """The words of A6 item 8 for one size bin of one cell table: S (median signed error of forced carve) with its interval and the over-estimate word; D (median of the per-item differences APE(plane) -
    APE(carve), the declared statistic) with its interval and its word; for information the difference of the two medians with its own word.  `disagree` is True where the two words differ (A7 item 4)."""
    b = ((ct or {}).get("bins") or {}).get(lab) or {}
    s_t = (b.get("carve") or {}).get("signed")
    d_t = (b.get("plane_minus_carve") or {}).get("item_median_delta")
    dm_t = (b.get("plane_minus_carve") or {}).get("delta_ape")
    r = {"n": b.get("n", 0), "S": s_t, "overestimate": word_overestimate(s_t[1], s_t[2]) if s_t else W_NODATA,
         "D": d_t, "difference": word_difference(d_t[1], d_t[2]) if d_t else W_NODATA,
         "delta_of_medians": dm_t, "difference_of_medians_word": word_difference(dm_t[1], dm_t[2]) if dm_t else W_NODATA}
    r["readings_agree"] = r["difference"] == r["difference_of_medians_word"]
    r["disagree"] = not r["readings_agree"]
    return r


def premise_of(cell: dict) -> bool:
    """The premise holds in a cell (the bin below 10 mL) when D is PLANE BETTER and the two readings of D agree: a cell flagged DISAGREE never supports the premise (A7 item 4)."""
    return premise_supported(cell["difference"]) and cell["readings_agree"]


def words_for(cells: dict, caps=WORDS_CAPS, bins=SMALL_BINS) -> dict:
    """The words of A6 item 8 as A7 item 4 makes them precise, from the cell tables of S285 `cells[(capture, condition, view)]`: per capture RF on the v1 scenes (the reading) and G on the v1 scenes, the v2 scenes
    and all scenes (a bound and its neighbours), per small bin `cell_words`; the premise (RF on v1: D in the bin below 10 mL is PLANE BETTER and the readings agree) and the bound sentence (G on the same v1 scenes
    holds the premise too).  The v2 and all-scene words of G are printed beside them and change neither sentence."""
    out: dict = {"set": WORDS_SET, "views": WORDS_VIEWS, "caps": {}}
    for cap in caps:
        rec: dict = {c: {v: {lab: cell_words(cells.get((cap, c, v)), lab) for lab in bins} for v in views} for c, views in WORDS_VIEWS.items()}
        rf, g = rec["RF"]["v1"][PREMISE_BIN], rec["G"]["v1"][PREMISE_BIN]
        rec["premise_supported"] = premise_of(rf)
        why = " (no data in that bin)" if rf["difference"] == W_NODATA else (" (DISAGREE: the two readings of D give different words)" if rf["disagree"] else "")
        rec["premise_text"] = PREMISE_TEXT if rec["premise_supported"] else ("not " + PREMISE_TEXT + why)
        rec["g_premise_supported"] = premise_of(g)
        rec["g_bound"] = G_BOUND_TEXT if (rec["premise_supported"] and rec["g_premise_supported"]) else None
        rec["disagree_cells"] = [f"{c} {v} {lab}" for c, vs in rec.items() if c in WORDS_VIEWS for v, labs in vs.items() for lab, w in labs.items() if w["disagree"]]
        out["caps"][cap] = rec
    return out


# ------------------------------------------------------------------------------------------------------------- gates G6 and G7
def load_ref(path=G6_REF) -> dict:
    """{tag: {(scene, id): row}} of the tier-1 item rows (columns tag, rung, scene, id, name, kind, path, gt_ml, total_ml, ape, signed)."""
    out: dict = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            row = {"scene": r["scene"], "id": int(r["id"]), "name": r["name"], "path": r["path"], "gt_ml": float(r["gt_ml"]), "total_ml": float(r["total_ml"]), "kind": r.get("kind")}
            out.setdefault(r["tag"], {})[(r["scene"], row["id"])] = row
    return out


def file_sha256(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def new_rows(rows: list, ref: dict, column: str, path_of) -> dict:
    """{(scene, id): row} of one column of the dual rows in the form of the reference rows (total_ml = V - V_gt, V_gt of the reference row when there is one, else the job's own truth), for `AG.grade`."""
    out = {}
    for r in rows:
        if not PD.eligible(r) or not math.isfinite(r[column]):
            continue
        k = (r["scene"], r["id"])
        gt = float(ref[k]["gt_ml"]) if k in ref else r["gt"]
        out[k] = {"scene": r["scene"], "id": r["id"], "total_ml": r[column] - gt, "gt_ml": gt, "path": path_of(r), "name": r["name"], "gt_job": r["gt"]}
    return out


def grade_g6(root, scenes, ref: dict | None = None, caps=G6_CAPS, strict: bool = False, set_: str = "D21") -> dict:
    """Gate G6 on `scenes` of D21 (module doc).  Per cell (capture x condition) and column (stock, forced carve) `AG.grade` of the dual column against the reference rows; with `strict` a requested scan without a
    valid result is a STOP (`scenes_missing`).  -> {"status", "stop", "env_drift", "max_abs_diff_ml", "cells": {...}}."""
    ref = ref if ref is not None else load_ref()
    scenes = sorted(set(scenes))
    cells: dict = {}
    missing_any = False
    for cap in caps:
        for cond in G6_CONDS:
            rows, _, info = load_cell(root, set_, cap, cond, scenes)
            have = {r["scene"] for r in rows}
            cell = {"scenes_missing": sorted(set(scenes) - have), "errors": {s: str(m)[:200] for s, m in info["errors"].items()}}
            for column, suf in G6_COLUMNS:
                tag = f"{cap}__{cond}{suf}"
                refrows = ref.get(tag, {})
                nr = new_rows(rows, refrows, column, (lambda r: "plane" if r["path_plane"] else "carve") if column == "stock" else (lambda r: "carve"))
                g = AG.grade(refrows, nr, have)
                g["max_abs_diff_gt_ml"] = max((abs(float(refrows[k]["gt_ml"]) - nr[k]["gt_job"]) for k in nr if k in refrows), default=None)
                g["name_mismatches"] = sum(1 for k in nr if k in refrows and str(refrows[k].get("name")) != nr[k]["name"])
                with_ref = {k[0] for k in refrows}
                if g["status"] == "NA" and set(scenes) & with_ref:                                # nothing was graded although a requested scene has reference rows: never a pass
                    g["status"], g["why"] = "STOP", "no item of the requested scenes is in the job output"
                if strict and set(scenes) - with_ref:
                    g["status"], g["why"] = "STOP", "no reference rows for the requested scenes: " + ",".join(sorted(set(scenes) - with_ref))
                if g.get("max_abs_diff_gt_ml") is not None and g["max_abs_diff_gt_ml"] > GT_TOL_ML:       # the job's true volume must be the reference's (the tables use the job's own)
                    g["status"], g["why"] = "STOP", f"the job's true volume differs from the reference by {g['max_abs_diff_gt_ml']:.3g} mL"
                cell[column] = g
            if cell["scenes_missing"]:
                missing_any = True
                if strict:
                    for column, _ in G6_COLUMNS:
                        cell[column]["status"] = "STOP"
                        cell[column]["why"] = (cell[column]["why"] + "; " if cell[column].get("why") else "") + "requested scenes without a valid result: " + ",".join(cell["scenes_missing"])
            cells[f"{cap}__{cond}"] = cell
    statuses = [cell[col]["status"] for cell in cells.values() for col, _ in G6_COLUMNS]
    worst = AG._worst(statuses)
    diffs = [cell[col]["max_abs_diff_ml"] for cell in cells.values() for col, _ in G6_COLUMNS if cell[col].get("max_abs_diff_ml") is not None]
    return {"gate": "G6", "amendment": "A6 item 6", "status": worst, "stop": worst == "STOP", "env_drift": worst == "PASS_ENV_DRIFT" or "PASS_ENV_DRIFT" in statuses, "max_abs_diff_ml": max(diffs) if diffs else None,
            "scenes": scenes, "caps": list(caps), "strict": strict, "missing": missing_any, "cells": cells}


def load_sealed_gtm(path, caps=("T0", "T2")) -> dict:
    """{cap: {(scene, gid): row}} of the found items of the sealed GT-mask arms GTM_T0 / GTM_T2 (columns arm, scene, gid, V_g, found, V_hat) in the form `AG.grade` reads (total_ml = V_hat - V_g)."""
    want = {GTM_ARM[c]: c for c in caps}
    out: dict = {c: {} for c in caps}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r["arm"] in want and str(r.get("found")).strip() in ("1", "1.0", "True", "true"):
                vg, vh = float(r["V_g"]), float(r["V_hat"])
                out[want[r["arm"]]][(r["scene"], int(r["gid"]))] = {"scene": r["scene"], "id": int(r["gid"]), "gt_ml": vg, "total_ml": vh - vg, "path": "n/a", "name": r.get("true_name", "")}
    return out


def load_szp_rows(path, caps=("T0", "T2")) -> tuple:
    """({capture: {(scene, item id): canonical row}}, number of duplicate keys skipped) of the eligible rows (one scored GT owner, finite truth: `par_dual_agg.eligible`) of MAIN/sizepolicy's items csv
    (`eval.szp_collect`, docs/SIZE_POLICY.md 0.2: columns set, capture, sensor, scene, item_id, scored, n_gt, true_vol_ml, dual_v_stock, dual_v_carve, dual_v_plane, dual_path_plane, ...) for the spent sealed plates
    (set A, celltags A_T0_ip and A_T2_ip: sensor ip).  The volumes of the file are raw (their policies floor at 1 mL and impute later)."""
    out: dict = {c: {} for c in caps}
    dup = 0
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r.get("set") != SZP_SET or r.get("sensor") != SZP_SENSOR or r.get("capture") not in out:
                continue
            try:
                c = PD.canon(r)
            except (KeyError, ValueError, TypeError):                                                # an orphan row without an item id is not a row of the comparison
                continue
            if not PD.eligible(c):
                continue
            k = (c["scene"], c["id"])
            if k in out[r["capture"]]:
                dup += 1
                continue
            out[r["capture"]][k] = c
    return out, dup


def compare_szp(root, szp_rows, set_: str = "S285", caps=("T0", "T2")) -> dict:
    """Gate G7 extension (A7 item 5, reported, blocks nothing): on the scenes that have a C0 result, the stock, forced-carve and plane-closing columns of the C0 cells against MAIN/sizepolicy's rows of the same
    scenes, joined by (scene, item id) and capture, on RAW volumes (no floor, no imputation: the rows file holds none), items that are not finite on both sides left out and counted, the stock path (gate chose
    plane) compared as well.  Graded as G2 (`AG.grade`): PASS within 1e-6 mL, PASS_ENV_DRIFT within 0.1 %, STOP otherwise or when the item sets differ."""
    pub, dup = load_szp_rows(szp_rows, caps)
    res: dict = {"rows": str(szp_rows), "rows_sha256": file_sha256(szp_rows), "set": SZP_SET, "sensor": SZP_SENSOR, "volumes": "raw volumes of the rows file (no floor at 1 mL, no imputation); columns " +
                 ", ".join(c for _, c in SZP_COLUMNS), "duplicates_skipped": dup, "per_cap": {}}
    statuses: list = []
    diffs: list = []
    for cap in caps:
        rows, _, _ = load_cell(root, set_, cap, "C0")
        ours = {(r["scene"], r["id"]): r for r in rows if PD.eligible(r)}
        have = {r["scene"] for r in rows}
        theirs = {k: v for k, v in pub[cap].items() if k[0] in have}
        both = sorted(set(ours) & set(theirs))
        rec: dict = {"n_scenes": len(have), "n_items_ours": len(ours), "n_items_theirs": len(theirs), "n_items_both": len(both), "only_in_ours": [list(k) for k in sorted(set(ours) - set(theirs))[:10]],
                     "n_only_in_ours": len(set(ours) - set(theirs)), "n_only_in_theirs": len(set(theirs) - set(ours)), "only_in_theirs": [list(k) for k in sorted(set(theirs) - set(ours))[:10]], "columns": {}}
        rec["item_sets_equal"] = rec["n_only_in_ours"] == 0 and rec["n_only_in_theirs"] == 0 and bool(both)
        for col, _ in SZP_COLUMNS:
            path_of = (lambda r: "plane" if r["path_plane"] else "carve") if col == "stock" else (lambda r, c=col: c)
            fin = [k for k in both if _finite(ours[k][col], theirs[k][col])]
            P = new_rows([theirs[k] for k in fin], {}, col, path_of)
            N = new_rows([ours[k] for k in fin], P, col, path_of)
            g = AG.grade(P, N, have)
            g["n_nonfinite_dropped"] = len(both) - len(fin)
            g["max_abs_diff_gt_ml"] = max((abs(P[k]["gt_ml"] - N[k]["gt_job"]) for k in N if k in P), default=None)
            if not rec["item_sets_equal"] and g["status"] != "NA":
                g["status"], g["why"] = "STOP", "the item sets of the two row files differ"
            rec["columns"][col] = g
            statuses.append(g["status"])
            if g.get("max_abs_diff_ml") is not None:
                diffs.append(g["max_abs_diff_ml"])
        res["per_cap"][cap] = rec
    res["status"] = AG._worst(statuses)
    res["env_drift"] = "PASS_ENV_DRIFT" in statuses
    res["max_abs_diff_ml"] = max(diffs) if diffs else None
    return res


def grade_g7(root, sealed_rows, set_: str = "S285", caps=("T0", "T2"), szp_rows=None) -> dict:
    """Gate G7 (reported, blocks nothing): the stock column of the C0 cells against the sealed GT-mask arms on the scenes that have a C0 result.  The sealed rows carry no carve / plane path, so the path is set
    equal on both sides.  Not available (status NA) when there is no C0 result.  With `szp_rows` (A7 item 5) the stock, forced-carve and plane-closing columns are also compared with MAIN/sizepolicy's rows
    (`compare_szp`, under the key "sizepolicy"; the status of the gate stays that of the sealed arms)."""
    pub = load_sealed_gtm(sealed_rows, caps)
    res: dict = {"gate": "G7", "amendment": "A6 item 6, A7 item 5", "blocks": False, "sealed_rows": str(sealed_rows), "sealed_rows_sha256": file_sha256(sealed_rows), "arms": {c: GTM_ARM[c] for c in caps},
                 "sizepolicy": ("not compared: no MAIN/sizepolicy items table was given (--szp-rows)" if szp_rows is None else compare_szp(root, szp_rows, set_, caps)), "per_cap": {}}
    statuses = []
    for cap in caps:
        rows, _, info = load_cell(root, set_, cap, "C0")
        have = {r["scene"] for r in rows}
        nr = new_rows(rows, pub[cap], "stock", lambda r: "n/a")
        g = AG.grade(pub[cap], nr, have)
        g["scenes_with_result"] = sorted(have)
        g["max_abs_diff_gt_ml"] = max((abs(float(pub[cap][k]["gt_ml"]) - nr[k]["gt_job"]) for k in nr if k in pub[cap]), default=None)
        res["per_cap"][cap] = g
        statuses.append(g["status"])
    res["status"] = AG._worst(statuses)
    res["env_drift"] = "PASS_ENV_DRIFT" in statuses
    return res


def make_g6_ref(items_csv, out_csv) -> int:
    """The committed reference of gate G6: the rows of `results/par_posereal/items.csv` whose tag is one of G6_TAGS, same columns and order."""
    with open(items_csv, newline="") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        rows = [r for r in rd if r["tag"] in G6_TAGS and r["rung"] == "B"]
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


# ------------------------------------------------------------------------------------------------------------- report
def _f(t, d: int = 1) -> str:
    return "n/a" if not t else LA.fmt(t, d)


def _pct(t, d: int = 1) -> str:
    return "n/a" if not t else LA.fmt([100 * x for x in t], d)


def _cell_line(b: dict, p: str) -> str:
    s = b.get(p) or {}
    return "n/a" if not s.get("n") else f"{_f(s['signed'])} / {_f(s['ape'])}"


def g1_lines(g1: dict) -> list:
    """The G1 record of the pre-flight (A7 item 2) as report lines: per set the strata, the regime of the v2 stratum and per condition and stratum the 5 % rule."""
    out = ["* G1 (par_sz_pre, every scan of S285 and V95; A7 item 2: per set, condition and recipe stratum):"]
    for n, s in g1["sets"].items():
        rg = s["regime"]
        parts = [f"{cond} {st}: {c['n_fail']} of {c['n']} fail ({100 * c['share_fail']:.1f} %), {'run' if c['run'] else 'NOT RUN'}"
                 for cond, by in s["cond"].items() for st, c in by.items() if c["defined"] and c["n"] and not (n == "V95" and cond == "C0")]
        out.append(f"  * {n}: {s['strata']['v1']} v1 and {s['strata']['v2']} v2 scenes; the stock leg fails on {rg['n_stock_leg_fail']} of {rg['n_v2']} v2 scenes ({100 * rg['share']:.1f} %): "
                   f"{'FALLBACK regime for G on v2 (criteria (i) to (iii), scans marked)' if rg['fallback'] else 'no fallback'}; " + "; ".join(parts) + ".")
    return out


def render_md(res: dict) -> str:
    L = ["# posereal size supplement (amendments A6 and A7): the dual-estimator item rows under RF and G, by recipe", "",
         "Plates only; GT masks, oracle names, learned correction off, shipped sensing and refinement (`eval.corrfit_dual_run --paths --poses pipeline --depth pipeline --masks gt`).  Strict per-item APE = 100 |V - V_gt| / V_gt, "
         "signed error = 100 (V - V_gt) / V_gt (percent); medians over items; scene-clustered percentile bootstrap (%d resamples, seed %d); bins of the TRUE volume, closed on the left: %s.  Descriptive tables for the "
         "recipe-v1 scenes, the recipe-v2 scenes and, where a cell holds both, all scenes (RF exists on the v1 scenes only, A7 item 2; a contrast between v1 and v2 scenes is descriptive and decides no word, A7 item 3); "
         "the words of A6 item 8 are for %s only (RF read on its v1 scenes, G printed for v1, v2 and all scenes, A7 item 4).  D21 is the rehearsal set and the gate of G6, not a result." % (res["boot"], SEED, ", ".join(SIZE_LABELS), WORDS_SET), ""]
    g = res.get("gates") or {}
    L += ["## Gates", ""]
    g1 = g.get("G1")
    if g1:
        L += g1_lines(g1)
    g6 = g.get("G6")
    if g6:
        L.append(f"* G6 (D21, graded as G2): **{g6['status']}**; largest |difference| {('%.3g' % g6['max_abs_diff_ml']) if g6.get('max_abs_diff_ml') is not None else 'n/a'} mL over the stock and forced-carve columns of "
                 f"{len(g6['scenes'])} scenes x {len(g6['caps'])} captures x G, RF.")
    g7 = g.get("G7")
    if g7:
        sz = g7["sizepolicy"]
        szt = sz if isinstance(sz, str) else (f"MAIN/sizepolicy rows ({sz['volumes']}): {sz['status']}, largest |diff| {('%.3g' % sz['max_abs_diff_ml']) if sz.get('max_abs_diff_ml') is not None else 'n/a'} mL; " +
                                              "; ".join(f"{c} {v['n_items_both']} items in both, {v['n_only_in_ours']} only ours, {v['n_only_in_theirs']} only theirs, " + ", ".join(f"{k} {x['status']}" for k, x in v["columns"].items()) for c, v in sz["per_cap"].items()))
        L.append("* G7 (reported, blocks nothing): " + "; ".join(f"{GTM_ARM[c]}: {v['status']} ({v['n_items']} items, max |diff| {('%.3g' % v['max_abs_diff_ml']) if v.get('max_abs_diff_ml') is not None else 'n/a'} mL)" for c, v in g7["per_cap"].items()) +
                 f"; {szt}.")
    for set_, st in res["sets"].items():
        L += ["", f"## {set_}" + (" (rehearsal)" if set_ == "D21" else ""), ""]
        for key, views in st["cells"].items():
            cond = key.split("__")[1]
            for view, ct in views.items():
                it = ct["items"]
                L += [f"### {set_} {key.split('__')[0]} {cond_label(cond, view)}, {VIEW_NAME[view]}: {ct['all'].get('n', 0)} items in {ct['all'].get('n_scenes', 0)} scenes" +
                      (f" (left out: {it['not_eligible']} not scored / not a single owner, {it['nan_volume']} with a non-finite volume)" if it["not_eligible"] or it["nan_volume"] else ""), "",
                      "| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |",
                      "|---|---|---|---|---|---|---|---|"]
                for lab in SIZE_LABELS + ("all",):
                    b = ct["all"] if lab == "all" else ct["bins"][lab]
                    if not b.get("n"):
                        L.append(f"| {lab} | 0 | | | | | | |")
                        continue
                    pc = b.get("plane_minus_carve") or {}
                    L.append(f"| {lab} | {b['n']} / {b['n_scenes']} | {_cell_line(b, 'stock')} | {_cell_line(b, 'carve')} | {_cell_line(b, 'plane')} | {_f(pc.get('item_median_delta')) if pc.get('n') else 'n/a'} | "
                             f"{_f(pc.get('delta_ape')) if pc.get('n') else 'n/a'} | {_pct((b.get('share_carve') or {}).get('share'))} |")
                sl, sc = ct["slope"], ct["scans"]
                fb = [s for s in (st.get("fallback_scans", {}).get(key, {}).get(view, 0),) if s]
                L += ["", f"Slope of log |error in mL| on log true volume, forced carve: {_f(sl.get('slope'), 2)} ({sl.get('n', 0)} items, {sl.get('n_zero_error', 0)} with a zero error left out).  "
                          f"Scans: {sc.get('n', 0)}; sigma (median, mm) {_f(sc.get('sigma_mm'))}; refusal share (refinement mode other than `refine`) {_pct(sc.get('refusal_share'))}; gate on {_pct(sc.get('gate_on_share'))}." +
                          (f"  {fb[0]} of these scans were admitted through the fallback of A7 item 2 (g_scope = fallback)." if fb else ""), ""]
    if res.get("vs_c0"):
        L += ["## RF minus C0 and G minus C0, signed error of forced carve (items both conditions hold: the C0 subset), median of the per-item differences [CI], points", "",
              "| set | capture | scenes | condition | " + " | ".join(SIZE_LABELS + ("all",)) + " |", "|---|---|---|---|" + "---|" * (len(SIZE_LABELS) + 1)]
        for set_, by_cap in res["vs_c0"].items():
            for cap, by_view in by_cap.items():
                for view, by_cond in by_view.items():
                    for cond, by_bin in by_cond.items():
                        L.append(f"| {set_} | {cap} | {VIEW_NAME[view]} | {cond} - {cond_label('C0', view)} | " +
                                 " | ".join((f"{_f(by_bin[lab].get('item_median'))} (n {by_bin[lab]['n']})" if by_bin.get(lab, {}).get("n") else "n/a") for lab in SIZE_LABELS + ("all",)) + " |")
        L.append("")
    if res.get("c0_main"):                                                                       # MAIN's C0 rows (--szp-rows): their cells and the paired tables against our RF and G (module par_size_c0)
        from eval import par_size_c0 as C0M
        L += C0M.render(res["c0_main"])
    w = res.get("words")
    if w:
        L += [f"## Words of A6 item 8 ({w['set']}, per capture, T2 first; A7 item 4: RF read on the recipe-v1 scenes, G printed for v1, v2 and all scenes)", "",
              f"S = median signed error of forced carve [95 % interval]: {W_PERSISTS} if lo > +{PERSIST_LO_PCT:g} %; {W_WITHIN} if lo > -{WITHIN_PCT:g} % and hi < +{WITHIN_PCT:g} %; {W_REVERSED} if hi < {REVERSED_HI_PCT:g} %; otherwise {W_UNCLEAR}.  "
              f"D = median over items of the per-item difference APE(plane closing) - APE(forced carve) with its scene-clustered interval: {W_PLANE} if its interval lies below 0, {W_CARVE} if above 0, otherwise {W_NODIFF}; "
              "the difference of the two medians on the same items is printed beside it with its own word, and a cell where the two words differ is flagged DISAGREE (the premise is then not called supported).  "
              "G on the v2 and on all scenes is printed next to the v1 rows and decides no word; a contrast between v1 and v2 scenes is descriptive.", ""]
        for cap in WORDS_CAPS:
            rec = w["caps"].get(cap)
            if not rec:
                continue
            L += [f"### {w['set']} {cap}", "", "| condition | scenes | size bin | items | S [CI] % | over-estimate of carving | D = median of per-item differences [CI] points | plane closing against carving | for information: difference of the two medians [CI] | its word | flag |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
            for cond, views in WORDS_VIEWS.items():
                for view in views:
                    for lab in SMALL_BINS:
                        r = rec[cond][view][lab]
                        L.append(f"| {cond}{' (bound)' if cond == 'G' and view == 'v1' else ''} | {VIEW_NAME[view]} | {lab} | {r['n']} | {_f(r['S'])} | **{r['overestimate']}** | {_f(r['D'])} | **{r['difference']}** | "
                                 f"{_f(r['delta_of_medians'])} | {r['difference_of_medians_word']} | {'**DISAGREE**' if r['disagree'] else ''} |")
            L += ["", f"Premise of a size rule (plane closing for small items), {cap}: **{rec['premise_text']}** (RF on the v1 scenes, D in the bin {PREMISE_BIN}: {rec['RF']['v1'][PREMISE_BIN]['difference']}).  "
                      f"Under G on the same v1 scenes the same words give: {rec['G']['v1'][PREMISE_BIN]['difference']} in that bin" + (f"; {rec['g_bound']}." if rec["g_bound"] else ".") +
                      f"  G on the v2 scenes: {rec['G']['v2'][PREMISE_BIN]['difference']}; on all scenes: {rec['G']['all'][PREMISE_BIN]['difference']} (printed beside it, they change neither sentence)." +
                      (f"  Cells flagged DISAGREE: {', '.join(rec['disagree_cells'])}." if rec["disagree_cells"] else ""), ""]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------------------- drivers
def build_tables(root, sets, boot: int = BOOT) -> tuple:
    """(result dict, {(set, capture, condition): item rows}): the tables of A6 item 7 of every cell under ROOT, the words for S285 and the RF / G minus C0 differences."""
    res: dict = {"schema": 2, "amendment": "A6, A7", "boot": boot, "seed": SEED, "edges": SIZE_EDGES, "labels": SIZE_LABELS, "views": VIEWS, "sets": {}, "vs_c0": {}}
    rows_all: dict = {}
    for (s, cap, cond), _ in cells_of(root, sets).items():
        rows, scans, info = load_cell(root, s, cap, cond)
        rows_all[(s, cap, cond)] = rows
        key = f"{cap}__{cond}"
        st = res["sets"].setdefault(s, {"cells": {}, "inputs": {}, "fallback_scans": {}})
        views = split_views(rows, scans)
        st["cells"][key] = {v: cell_tables(r, sc, boot) for v, (r, sc) in views.items()}
        st["fallback_scans"][key] = {v: sum(1 for x in sc if x.get("g_scope") == "fallback") for v, (_, sc) in views.items()}
        st["inputs"][key] = {"n_files": info["n_files"], "errors": {k: str(v)[:200] for k, v in info["errors"].items()}, "n_rows": len(rows), "n_scans": len(scans),
                             "n_scans_by_recipe": {v: sum(1 for x in scans if x.get("recipe") == v) for v in ("v1", "v2")}, "n_scans_recipe_unknown": sum(1 for x in scans if x.get("recipe") not in ("v1", "v2"))}
    for s in sets:
        for cap in CAPTURES:
            by_cond = {c: rows_all[(s, cap, c)] for c in ("RF", "G", "C0") if (s, cap, c) in rows_all}
            if "C0" in by_cond and ("RF" in by_cond or "G" in by_cond):
                by_view: dict = {}
                c0_strata = {x.get("recipe") for x in by_cond["C0"]}
                for view in VIEWS:
                    if view == "all" and not {"v1", "v2"} <= c0_strata:
                        continue                                                              # all scenes: only where the C0 subset holds both strata
                    sub = {c: [x for x in rows if view == "all" or x.get("recipe") == view] for c, rows in by_cond.items()}
                    if view == "all":                                                         # all scenes only for a condition that exists on both strata (RF has v1 rows only)
                        sub = {c: r for c, r in sub.items() if {"v1", "v2"} <= {x.get("recipe") for x in r}}
                    if sub.get("C0") and (sub.get("RF") or sub.get("G")):
                        by_view[view] = vs_c0({c: v for c, v in sub.items() if v}, boot=boot)
                if by_view:
                    res["vs_c0"].setdefault(s, {})[cap] = by_view
    if WORDS_SET in res["sets"]:
        cells = {}
        for cap in WORDS_CAPS:
            for cond, views in WORDS_VIEWS.items():
                for view in views:
                    ct = res["sets"][WORDS_SET]["cells"].get(f"{cap}__{cond}", {}).get(view)
                    if ct:
                        cells[(cap, cond, view)] = ct
        res["words"] = words_for(cells)
    return res, rows_all


def _scene_args(s: str) -> list:
    p = Path(s)
    return [ln.split()[0] for ln in p.read_text().splitlines() if ln.strip()] if p.is_file() else [x for x in s.split(",") if x]


def cmd_items(a) -> int:
    sets = a.sets.split(",")
    for s in sets:
        rows_s, scans_s = [], []
        for (s_, cap, cond), _ in cells_of(a.root, [s]).items():
            r, sc, _ = load_cell(a.root, s_, cap, cond)
            rows_s += r
            scans_s += sc
        if rows_s:
            write_csv(Path(a.out) / f"items_{s}.csv", item_rows_table(rows_s), ITEM_COLS)
            write_csv(Path(a.out) / f"scans_{s}.csv", [{k: v for k, v in x.items() if k in SCAN_COLS or k == "scene"} for x in scans_s], SCAN_COLS)
    return 0


SCAN_COLS = ("set", "capture", "cond", "scene", "gate_on", "gate_why", "sigma_mm", "margin_mm", "views", "views_source", "frames", "refine_mode", "refine_accepted", "second_run", "n_items", "seconds",
             "recipe", "g_scope")


def cmd_agg(a) -> int:
    sets = a.sets.split(",")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res, rows_all = build_tables(a.root, sets, a.boot)
    gates: dict = {}
    if a.pre and (Path(a.pre) / "g1_sz.json").is_file():
        z = json.loads((Path(a.pre) / "g1_sz.json").read_text())
        gates["G1"] = {"amendment": z.get("amendment"), "sets": z["sets"]}                       # pre_sz's g1_sz.json already holds the short per-set records (strata, regime, 5 % rule per condition and stratum)
    if "D21" in sets and (Path(a.root) / "D21").is_dir():
        scenes = _scene_args(a.d21_scenes) if a.d21_scenes else sorted({r["scene"] for k, rows in rows_all.items() if k[0] == "D21" for r in rows})
        gates["G6"] = grade_g6(a.root, scenes, load_ref(a.ref) if a.ref else None, caps=tuple(a.caps.split(",")), strict=bool(a.d21_scenes))   # an explicit D21 list: a missing scan is a STOP
        gates["G6"]["reference"] = {"path": str(a.ref or G6_REF), "sha256": file_sha256(a.ref or G6_REF)}
    if a.sealed_rows and "S285" in sets:
        gates["G7"] = grade_g7(a.root, a.sealed_rows, szp_rows=a.szp_rows)
    if a.szp_rows:                                                                                # MAIN's C0 rows as a condition of their own: aggregates only, never written to the item tables
        from eval import par_size_c0 as C0M
        strata, sinfo = C0M.load_strata(a.pre, rows_all)
        res["c0_main"] = C0M.build(a.szp_rows, rows_all, strata, a.boot, sets=sets)
        res["c0_main"]["strata_info"] = sinfo
    res["gates"] = gates
    for s in sets:
        rows_s = [x for k, rows in rows_all.items() if k[0] == s for x in rows]
        if rows_s:
            write_csv(out / f"items_{s}.csv", item_rows_table(rows_s), ITEM_COLS)
            scans = []
            for (s_, cap, cond), _ in cells_of(a.root, [s]).items():
                scans += load_cell(a.root, s_, cap, cond)[1]
            write_csv(out / f"scans_{s}.csv", scans, SCAN_COLS)
    (out / "tables.json").write_text(json.dumps(res, indent=1, default=lambda o: float(o) if hasattr(o, "__float__") else sorted(o)))
    (out / "gates.json").write_text(json.dumps(gates, indent=1, default=float))
    md = render_md(res)
    (out / "tables.md").write_text(md)
    print(md[:4000])
    return 3 if (gates.get("G6") or {}).get("stop") else 0


def cmd_tables(a) -> int:
    res, _ = build_tables(a.root, a.sets.split(","), a.boot)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "tables.json").write_text(json.dumps(res, indent=1, default=float))
    (out / "tables.md").write_text(render_md(res))
    return 0


def cmd_g6(a) -> int:
    scenes = _scene_args(a.scenes)
    g = grade_g6(a.root, scenes, load_ref(a.ref) if a.ref else None, caps=tuple(a.caps.split(",")), strict=a.strict)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(g, indent=1, default=float))
    print("G6", g["status"], "max_abs_diff_ml", g["max_abs_diff_ml"], {k: {c: (v[c]["status"], v[c].get("max_abs_diff_ml")) for c, _ in G6_COLUMNS} for k, v in g["cells"].items()}, "env_drift", g["env_drift"], "stop", g["stop"], flush=True)
    if a.strict and g["missing"]:
        return 4
    return 3 if g["stop"] else 0


def cmd_g7(a) -> int:
    g = grade_g7(a.root, a.sealed_rows, szp_rows=a.szp_rows)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(g, indent=1, default=float))
    print("G7", g["status"], {c: (v["status"], v.get("max_abs_diff_ml"), v["n_items"]) for c, v in g["per_cap"].items()}, flush=True)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("agg", "items", "tables"):
        p = sp.add_parser(name)
        p.add_argument("--root", required=True, type=Path)
        p.add_argument("--out", required=True, type=Path)
        p.add_argument("--sets", default="S285,V95,D21")
        p.add_argument("--boot", type=int, default=BOOT)
        if name == "agg":
            p.add_argument("--pre", default=None, help="a copy of $S/par/sz/pre (g1_sz.json: the G1 record of par_sz_pre)")
            p.add_argument("--caps", default="T0,T2", help="captures graded by G6")
            p.add_argument("--sealed-rows", default=None, help="results/confirm/main/rows_items.csv of MAIN (gate G7)")
            p.add_argument("--szp-rows", default=None, help="MAIN/sizepolicy's items csv (eval.szp_collect, docs/SIZE_POLICY.md 0.2): gate G7 compares the stock, forced-carve and plane-closing columns of the C0 subset (A7 item 5)")
            p.add_argument("--ref", default=None, help="gate G6 reference (default: the committed par_size_g6_ref.csv)")
            p.add_argument("--d21-scenes", default=None)
    g6 = sp.add_parser("g6")
    g6.add_argument("--root", required=True, type=Path)
    g6.add_argument("--scenes", required=True)
    g6.add_argument("--ref", default=None)
    g6.add_argument("--caps", default="T0,T2")
    g6.add_argument("--strict", action="store_true")
    g6.add_argument("--out", default=None)
    g7 = sp.add_parser("g7")
    g7.add_argument("--root", required=True, type=Path)
    g7.add_argument("--sealed-rows", required=True)
    g7.add_argument("--szp-rows", default=None)
    g7.add_argument("--out", default=None)
    mk = sp.add_parser("make-g6-ref")
    mk.add_argument("--items", required=True)
    mk.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "make-g6-ref":
        print(make_g6_ref(a.items, a.out), "rows")
        return 0
    return {"agg": cmd_agg, "items": cmd_items, "tables": cmd_tables, "g6": cmd_g6, "g7": cmd_g7}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
