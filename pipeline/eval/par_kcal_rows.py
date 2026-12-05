"""par_kcal_rows: track PAR/kcal, stage K0b.  The stage AFTER the volume stage, measured on MAIN's item rows.

MAIN's track voldial produced item rows of single easy foods alone on a plate (EASY-single, DEV scenes only): the volume of
each item on three paths (v_stock = the shipped gate's volume, v_carve = forced carve, v_plane = plane closing, underside
corrected, v_env = the RAW plane-closing envelope) and the true volume.  This module turns them into grams and kilocalories
with the FROZEN rule and scores them against the sheet weight / sheet kcal.  Nothing is chosen or tuned here.

Mass and nutrition are computed by calling the frozen code itself: `foodscan.main._price` on an item dict (the call
`frozen_run._reprice` makes), the kind from the row's name by `foodscan.density_table.infer_kind`, the carve convention by
`foodscan.volume.carved_mass_volume`.  Nothing of the rule is re-implemented here.

Lines per item (docs/KCAL_STAGE.md section 0.5, K0b; amendment A1 of the planner):
  volume        reported volume of a path (stock = shipped gate, carve, plane, blend)       vs the true volume
  mass shipped  carve: rule on carved_mass_volume(v_carve, kind); plane: rule on the raw envelope v_env; gate: the path the gate took
  mass re-fed   the same rule fed with the REPORTED volume of the path through the carve convention (stock, carve, plane, blend)
  budget        volume alone (reported volume x TRUE density: its error is the volume error), density alone (TRUE volume
                through the carve convention), both together (= re-fed)
  kcal          each mass line x the shipped kcal per 100 g of the name; and the lookup alone (TRUE mass x that kcal per 100 g)
The path "blend" is MAIN's primary volume arm exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)); the frozen chain has no
such path, so it has re-fed lines only (no shipped line).

Test discipline.  `load_truth` removes every object of a TEST category (easy_split_v2.tsv) before anything is kept, prints only
how many, and `load_rows` asserts that no row belongs to a TEST category.  Amendment A1: objects whose pool split is "test"
(results/poolwide/v2/SPLIT_v2.json, key "meshes") are held-out pool meshes: their weight, kcal and truth-mass columns are blanked
at load, exactly as for open-licence objects without a weight; they keep volume lines and have no mass, density or kcal line.

Intervals: percentile bootstrap over whole FAMILIES (the project's merge map, SPLIT_v2.json key "families"), 10 000 resamples,
numpy.random.default_rng(20261205), one generator for the whole run consumed in a fixed order.

    python -m eval.par_kcal_rows run [--out results/par_kcal/k0b] [--n-boot 10000]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import time
from collections import Counter, namedtuple
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SCRATCH = Path("/home/nate/data/foodseg_par/kcal")
MAIN_DOCS = SCRATCH / "main_docs"

SEED = 20261205
N_BOOT = 10_000
RUNG, KNOB = "B", "stock"                      # shipped sensing, stock constants (the other rungs / knobs are not used here)
MASKS = ("gt", "sam")
CAPTURES = ("T0", "T2", "T6")
SENSORS = ("ip", "v3b")
GENERIC_NAME = "food"                          # the name of an item the chain could not name; it prices as a generic pile
HELDOUT = "test"                               # pool split of a held-out mesh (amendment A1)
EXPECTED_TEST_CATEGORIES = frozenset({"avocado", "bagel", "baked potato", "bell pepper", "cabbage", "cauliflower",
                                      "chicken wings", "egg", "lychee", "shrimp", "tomato"})
TRUTH_COLS = ("mass_g_sheet", "kcal_sheet", "mass_g_truth")      # blanked for held-out pool meshes

# commits of MAIN's branch worktree-state-of-work-and-fixes that last touched each input (git log -1 --format=%H -- <path>, 2026-12-05)
SOURCE_COMMITS = {
    "main_branch_head": "bc69502497e15af3d95146845366aef82b22775c",
    "r1_items.csv": "3f84d230cb0979cece26701551f786a3254f457c",
    "round1_baseline.csv": "3f84d230cb0979cece26701551f786a3254f457c",
    "round1_estimators.csv": "3f84d230cb0979cece26701551f786a3254f457c",
    "easy_objects.tsv": "6c1360791f7969ff6f8fe8d48882ff2e96d3cff3",
    "easy_split_v2.tsv": "7fa7f1a1e96dd67952592710b7f4ea666ad0a394",
}

PATHS = ("stock", "carve", "plane", "blend")   # reported volume of a path; stock = the volume the shipped gate reports
SHIP_PATHS = ("gate", "carve", "plane")        # shipped mass lines (the frozen chain has no blend path)

Line = namedtuple("Line", "id group path quantity truth")
LINES: list[Line] = []
for _p in PATHS:
    LINES.append(Line(f"vol_{_p}", "volume", _p, "volume", "true_vol_ml"))
for _p in SHIP_PATHS:
    LINES.append(Line(f"mass_ship_{_p}", "mass shipped", _p, "mass", "mass_true_g"))
for _p in PATHS:
    LINES.append(Line(f"mass_refed_{_p}", "mass re-fed", _p, "mass", "mass_true_g"))
LINES.append(Line("mass_dens_alone", "mass density alone", "true volume", "mass", "mass_true_g"))
for _p in SHIP_PATHS:
    LINES.append(Line(f"kcal_ship_{_p}", "kcal shipped", _p, "kcal", "kcal_true"))
for _p in PATHS:
    LINES.append(Line(f"kcal_refed_{_p}", "kcal re-fed", _p, "kcal", "kcal_true"))
LINES.append(Line("kcal_dens_alone", "kcal density alone", "true volume", "kcal", "kcal_true"))
LINES.append(Line("kcal_lookup", "kcal lookup alone", "true mass", "kcal", "kcal_true"))
# diagnostic: the volume the SHIPPED mass rule effectively takes, in the units of the true volume = true volume x shipped mass / density-alone
# mass (the rule is linear in volume, so this is exact); on the carve path it is the carved volume, on the plane path the raw envelope
# (divided by 1.28 for kind single), which is what the interface changes
LINES.append(Line("veff_ship_gate", "volume seen by the shipped rule", "gate", "volume", "true_vol_ml"))
LINES.append(Line("veff_ship_plane", "volume seen by the shipped rule", "plane", "volume", "true_vol_ml"))
LINE_BY_ID = {ln.id: ln for ln in LINES}

Pair = namedtuple("Pair", "path quantity refed ship truth")
PAIRS: list[Pair] = []
for _q, _t in (("mass", "mass_true_g"), ("kcal", "kcal_true")):
    PAIRS.append(Pair("carve", _q, f"{_q}_refed_carve", f"{_q}_ship_carve", _t))
    PAIRS.append(Pair("plane", _q, f"{_q}_refed_plane", f"{_q}_ship_plane", _t))
    PAIRS.append(Pair("gate", _q, f"{_q}_refed_stock", f"{_q}_ship_gate", _t))
    PAIRS.append(Pair("blend_vs_gate", _q, f"{_q}_refed_blend", f"{_q}_ship_gate", _t))

POPULATIONS = ("all_scored", "mass_prim", "mass_incl_suspect")
POP_FLAG = {"all_scored": "in_all", "mass_prim": "in_mass_prim", "mass_incl_suspect": "in_mass_incl_suspect"}


# ---------------------------------------------------------------------------------------------------------------- small helpers
def norm_cat(c) -> str:
    return re.sub(r"[\s_]+", " ", str(c).strip().lower())


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _truthy(x) -> bool:
    return str(x).strip().lower() in ("1", "1.0", "true", "t", "yes", "y")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def ape(v, vt):
    v, vt = np.asarray(v, float), np.asarray(vt, float)
    return 100.0 * np.abs(v - vt) / vt


def signed(v, vt):
    v, vt = np.asarray(v, float), np.asarray(vt, float)
    return 100.0 * (v - vt) / vt


def blend_volume(v_plane: float, v_carve: float) -> float:
    """MAIN's primary volume arm: exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1))."""
    return math.exp(0.75 * math.log(max(v_plane, 1.0)) + 0.25 * math.log(max(v_carve, 1.0)))


# ---------------------------------------------------------------------------------------------------------------- truth loader
def family_labels(raw_cats, groups) -> dict:
    """raw category -> family label.  A group of the merge map is one family; its label is the group's categories PRESENT in
    `raw_cats` joined with '+'; a category outside the map is its own family."""
    to_group = {}
    for gi, g in enumerate(groups):
        for c in g:
            to_group[norm_cat(c)] = gi
    present = sorted(set(raw_cats))
    out = {}
    for rc in present:
        gi = to_group.get(norm_cat(rc))
        if gi is None:
            out[rc] = rc
        else:
            out[rc] = "+".join(sorted(c for c in present if to_group.get(norm_cat(c)) == gi))
    return out


def load_truth(objects_tsv, split_tsv, split_json, expected_test=EXPECTED_TEST_CATEGORIES) -> dict:
    """The objects table with the two guards.  (1) Every object of a TEST category (easy_split_v2.tsv, the governing split by
    whole category) is dropped while the file is read: nothing of the row is kept, only a count.  (2) Objects whose pool split is
    "test" (SPLIT_v2.json "meshes") are held-out pool meshes: their weight, kcal and truth-mass columns are blanked at load
    (amendment A1); they keep their volume.  Returns {"objs", "test_cats", "groups", "counts"}."""
    with open(split_tsv, newline="", encoding="utf-8") as f:
        srows = list(csv.DictReader(f, delimiter="\t"))
    test_flag = [str(r["split"]).strip().upper() == "TEST" for r in srows]
    test_cats = {norm_cat(r["category"]) for r, t in zip(srows, test_flag) if t}
    test_objs = {r["object"] for r, t in zip(srows, test_flag) if t}
    if expected_test is not None and test_cats != {norm_cat(c) for c in expected_test}:
        raise ValueError(f"the TEST categories of the split file are not the 11 declared ones ({len(test_cats)} found)")
    with open(split_json, encoding="utf-8") as f:
        sj = json.load(f)
    pool = {m["id"]: m["split"] for m in sj["meshes"]}
    groups = [[str(c) for c in g] for g in sj["families"]]
    objs: dict = {}
    n_total = n_removed = n_blank = 0
    raw_values = {"mass_suspect": Counter(), "truth_mass_source": Counter(), "source": Counter()}
    mass_cols_diff = 0.0
    with open(objects_tsv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            n_total += 1
            if norm_cat(row["category"]) in test_cats or row["object"] in test_objs:
                n_removed += 1
                continue                                              # nothing of this row is kept
            ps = pool.get(row["object"], "not_in_pool")
            if ps == HELDOUT:
                for c in TRUTH_COLS:
                    row[c] = ""
                row["mass_suspect"] = ""
                row["truth_mass_source"] = "held out (amendment A1)"
                n_blank += 1
            for k in raw_values:
                raw_values[k][str(row.get(k, "")).strip()] += 1
            mass = _num(row.get("mass_g_sheet")) if str(row.get("truth_mass_source", "")).strip().lower() == "sheet weight" else None
            if mass is not None and mass <= 0:
                mass = None
            kcal = _num(row.get("kcal_sheet")) if mass is not None else None
            if kcal is not None and kcal <= 0:
                kcal = None
            mt = _num(row.get("mass_g_truth"))
            if mass is not None and mt is not None:
                mass_cols_diff = max(mass_cols_diff, abs(mass - mt))
            objs[row["object"]] = {
                "object": row["object"], "category": row["category"], "raw_category": row["raw_category"], "source": row.get("source", ""),
                "volume_ml": _num(row.get("volume_ml")), "mass_g": mass, "kcal": kcal, "mass_suspect": _truthy(row.get("mass_suspect", "")),
                "pool_split": ps}
    counts = {"objects_file_rows": n_total, "n_removed_test_category": n_removed, "n_dev_objects": len(objs),
              "n_heldout_blanked": n_blank, "pool_split_counts": dict(Counter(o["pool_split"] for o in objs.values())),
              "n_with_mass_truth": sum(o["mass_g"] is not None for o in objs.values()),
              "n_with_mass_truth_suspect": sum(o["mass_g"] is not None and o["mass_suspect"] for o in objs.values()),
              "n_with_mass_truth_no_kcal": sum(o["mass_g"] is not None and o["kcal"] is None for o in objs.values()),
              "raw_value_counts": {k: dict(v) for k, v in raw_values.items()}, "mass_g_sheet_vs_truth_max_abs_diff_g": mass_cols_diff}
    return {"objs": objs, "test_cats": test_cats, "groups": groups, "counts": counts}


# ---------------------------------------------------------------------------------------------------------------- rows loader
ROW_COLS = ["celltag", "scene", "capture", "sensor", "rung", "masks", "knob", "split", "item_id", "name", "true_vol_ml", "n_gt",
            "scored", "v_stock", "v_carve", "v_plane", "v_env", "v_final", "gate_used", "x_detection_failed", "object", "category"]


def load_rows(rows_csv, truth: dict) -> tuple[pd.DataFrame, dict]:
    """MAIN's population: rung B, stock knob, scored (one ground-truth owner), n_gt = 1, finite stock volume, true volume > 0.
    Everything left out is counted.  Asserts that the rows hold DEV scenes only and no TEST category."""
    d = pd.read_csv(rows_csv, low_memory=False, usecols=lambda c: c in ROW_COLS)
    cnt = {"rows_file": int(len(d))}
    if "split" in d.columns and not (d["split"].astype(str) == "DEV").all():
        raise PermissionError("the rows file holds rows that are not DEV")
    if norm_cat_series(d["category"]).isin(truth["test_cats"]).any():
        raise PermissionError("the rows file holds rows of a TEST category")
    sel = d[(d["rung"] == RUNG) & (d["knob"] == KNOB)].copy()
    cnt["rows_rung_B_stock"] = int(len(sel))
    ok = (sel["scored"].astype(bool) & (sel["n_gt"] == 1) & np.isfinite(sel["v_stock"].astype(float))
          & (sel["true_vol_ml"].astype(float) > 0))
    cnt["rows_left_out_unscored_or_dropped"] = int((~ok).sum())
    envok = sel["v_env"].astype(float) > 0
    cnt["rows_left_out_detection_failure"] = int((~ok & ~envok).sum())          # no envelope: a detection failure, never a 0 g answer
    cnt["rows_x_detection_failed_flag"] = int((sel["x_detection_failed"] == 1).sum()) if "x_detection_failed" in sel else 0
    pop = sel[ok].copy()
    cnt["rows_population"] = int(len(pop))
    cnt["population_rows_without_positive_envelope"] = int((~(pop["v_env"].astype(float) > 0)).sum())
    cnt["population_v_carve_imputed_with_stock"] = int((~np.isfinite(pop["v_carve"].astype(float))).sum())
    cnt["population_v_plane_imputed_with_stock"] = int((~np.isfinite(pop["v_plane"].astype(float))).sum())
    cnt["population_by_masks"] = {str(k): int(v) for k, v in pop["masks"].value_counts().items()}
    if (~pop["object"].isin(list(truth["objs"]))).any():
        raise PermissionError("a population row belongs to an object that is not a DEV object of the truth table")
    return pop, cnt


def norm_cat_series(s: pd.Series) -> pd.Series:
    return s.astype(str).map(norm_cat)


# ---------------------------------------------------------------------------------------------------------------- frozen code
def hermetic(cache_path=None) -> dict:
    """No LLM endpoint and no cached LLM answer can reach the kcal fallback: an unpriced name gets the flagged generic median."""
    os.environ.pop("OPENAI_BASE_URL", None)
    p = Path(cache_path) if cache_path else SCRATCH / "k0b" / "no_kcal_fallback_cache.json"
    if p.exists():
        raise RuntimeError("the kcal fallback cache path must not exist (nothing cached, nothing written)")
    os.environ["KCAL_FALLBACK_CACHE"] = str(p)
    return {"OPENAI_BASE_URL_set": False, "KCAL_FALLBACK_CACHE": str(p)}


class Frozen:
    """Handles on the frozen mass / nutrition code (imported once).  `price` is `foodscan.main._price` on an item dict."""

    def __init__(self):
        if os.environ.get("OPENAI_BASE_URL"):
            raise RuntimeError("OPENAI_BASE_URL is set: call hermetic() first")
        from foodscan import kcal_fallback
        from foodscan import main as M
        from foodscan.density_table import RULE_BY_KIND, THIN_THICKNESS_MM, estimate_mass, infer_kind
        from foodscan.volume import carved_mass_volume
        self.M, self.estimate_mass, self.infer_kind, self.carved_mass_volume = M, estimate_mass, infer_kind, carved_mass_volume
        self.settings = {"matching": M.SETTINGS["matching"], "kcal_fallback": M.SETTINGS["kcal_fallback"], "gpt_assist": M.SETTINGS["gpt_assist"]}
        self.shipped_cache_exists = bool(Path(kcal_fallback.SHIPPED_CACHE).exists())
        self._thin = {k for k, r in RULE_BY_KIND.items() if r == "solid" and k in THIN_THICKNESS_MM}
        self._nutri: dict = {}

    def price(self, name: str, mass_volume_ml: float, volume_envelope_ml: float) -> dict:
        it = {"name": name, "volume_envelope_ml": float(volume_envelope_ml), "mass_volume_ml": float(mass_volume_ml),
              "footprint_cm2": None, "height_mm": None}
        self.M._price(it)
        return it

    def thin_layer_possible(self, kind: str) -> bool:
        return kind in self._thin

    def nutri(self, name: str) -> dict:
        """kcal per 100 g the shipped chain gives the name, and where it comes from (read off `_price` itself at a unit item)."""
        if name not in self._nutri:
            it = self.price(name, 100.0, 100.0)
            m, k = it.get("mass_g"), it.get("kcal")
            prov = (it.get("nutrition_provenance") or {}).get("kind", "none")
            self._nutri[name] = {"kcal_per100": (k * 100.0 / m) if (m and k is not None) else math.nan, "kind": prov,
                                 "source": str(it.get("nutrition_source"))}
        return self._nutri[name]


def _mk(it: dict) -> tuple[float, float]:
    m, k = it.get("mass_g"), it.get("kcal")
    return (math.nan if m is None else float(m)), (math.nan if k is None else float(k))


def price_lines(fz: Frozen, name: str, kind: str, v_env: float, v_true: float, vols: dict, gate_carve: bool) -> dict:
    """Every mass and kcal line of one item, each by a call of `_price`.  `vols` holds the reported volumes of the paths."""
    cm = fz.carved_mass_volume
    res = {}
    carve = _mk(fz.price(name, cm(vols["carve"], kind), v_env))                 # shipped carve path: the carved mass volume
    plane = _mk(fz.price(name, v_env, v_env))                                   # shipped plane path: the RAW envelope
    ship = {"carve": carve, "plane": plane, "gate": carve if gate_carve else plane}
    for p, (m, k) in ship.items():
        res[f"mass_ship_{p}"], res[f"kcal_ship_{p}"] = m, k
    for p in PATHS:                                                             # re-fed: the reported volume through the carve convention
        res[f"mass_refed_{p}"], res[f"kcal_refed_{p}"] = _mk(fz.price(name, cm(vols[p], kind), v_env))
    res["mass_dens_alone"], res["kcal_dens_alone"] = _mk(fz.price(name, cm(v_true, kind), v_env))
    return res


# ---------------------------------------------------------------------------------------------------------------- item table
def build_items(pop: pd.DataFrame, truth: dict, fz: Frozen) -> tuple[pd.DataFrame, dict]:
    objs = truth["objs"]
    fam = family_labels({o["raw_category"] for o in objs.values()}, truth["groups"])
    nan = math.nan
    recs = []
    info = {"n_rows_priced": 0, "n_price_calls": 0, "max_abs_ship_carve_vs_direct_g": 0.0, "n_envelope_not_positive_with_truth": 0,
            "n_thin_layer_kind_rows": 0, "max_abs_refed_minus_ship_carve_g": 0.0, "max_abs_volalone_ape_minus_vol_ape": 0.0,
            "max_rel_refed_over_densalone_vs_volume_ratio": 0.0,
            "nutrition_kind_by_name": {}, "nutrition_kind_rows": Counter()}
    for r in pop.to_dict("records"):
        o = objs[r["object"]]
        name = str(r["name"])
        kind, kind_src = fz.infer_kind(name, None)
        v_stock = float(r["v_stock"])
        c0, p0 = _num(r["v_carve"]), _num(r["v_plane"])
        v_carve = v_stock if c0 is None else c0
        v_plane = v_stock if p0 is None else p0
        v_env = _num(r["v_env"])
        v_true = float(r["true_vol_ml"])
        vols = {"stock": v_stock, "carve": v_carve, "plane": v_plane, "blend": blend_volume(v_plane, v_carve)}
        has_mass = o["mass_g"] is not None
        env_ok = v_env is not None and v_env > 0
        rec = {"celltag": r["celltag"], "scene": r["scene"], "capture": r["capture"], "sensor": r["sensor"], "masks": r["masks"],
               "item_id": int(r["item_id"]), "object": r["object"], "category": o["category"], "raw_category": o["raw_category"],
               "family": fam[o["raw_category"]], "name": name, "name_generic": name == GENERIC_NAME, "name_is_category": name == o["category"],
               "kind": kind, "kind_source": kind_src, "pool_split": o["pool_split"], "source": o["source"],
               "mass_suspect": bool(o["mass_suspect"]) if has_mass else False, "gate_path": "carve" if bool(r["gate_used"]) else "plane",
               "carve_imputed": c0 is None, "plane_imputed": p0 is None, "true_vol_ml": v_true, "v_env": v_env if v_env is not None else nan,
               "vol_stock": vols["stock"], "vol_carve": vols["carve"], "vol_plane": vols["plane"], "vol_blend": vols["blend"],
               "in_all": True, "in_mass_prim": bool(has_mass and env_ok and not o["mass_suspect"]),
               "in_mass_incl_suspect": bool(has_mass and env_ok),
               "mass_true_g": o["mass_g"] if has_mass else nan, "kcal_true": o["kcal"] if (has_mass and o["kcal"] is not None) else nan,
               "density_true_g_ml": (o["mass_g"] / v_true) if has_mass else nan,
               "kcal_per100_shipped": nan, "nutrition_kind": "", "nutrition_source": ""}
        for ln in LINES[len(PATHS):]:
            rec[ln.id] = nan
        for p in PATHS:
            rec[f"mass_vol_alone_{p}"] = nan
        if has_mass and not env_ok:
            info["n_envelope_not_positive_with_truth"] += 1
        if has_mass and env_ok:
            if fz.thin_layer_possible(kind):
                info["n_thin_layer_kind_rows"] += 1
            res = price_lines(fz, name, kind, v_env, v_true, vols, bool(r["gate_used"]))
            rec.update(res)
            nu = fz.nutri(name)
            rec["kcal_per100_shipped"], rec["nutrition_kind"], rec["nutrition_source"] = nu["kcal_per100"], nu["kind"], nu["source"]
            da = res["mass_dens_alone"]
            if math.isfinite(da) and da > 0:
                for p in ("gate", "plane"):
                    rec[f"veff_ship_{p}"] = v_true * res[f"mass_ship_{p}"] / da
                for p in PATHS:                         # exact: re-fed mass = density-alone mass x (reported volume / true volume)
                    if vols[p] > 0:
                        info["max_rel_refed_over_densalone_vs_volume_ratio"] = max(
                            info["max_rel_refed_over_densalone_vs_volume_ratio"], abs(res[f"mass_refed_{p}"] / da / (vols[p] / v_true) - 1.0))
            if o["kcal"] is not None:
                rec["kcal_lookup"] = nu["kcal_per100"] * o["mass_g"] / 100.0
            for p in PATHS:
                rec[f"mass_vol_alone_{p}"] = vols[p] * rec["density_true_g_ml"]
            info["n_rows_priced"] += 1
            info["n_price_calls"] += 2 + len(PATHS) + 1
            direct = fz.estimate_mass(name, None, fz.carved_mass_volume(vols["carve"], kind), None, None)["mass_g"]
            info["max_abs_ship_carve_vs_direct_g"] = max(info["max_abs_ship_carve_vs_direct_g"], abs(direct - res["mass_ship_carve"]))
            info["max_abs_refed_minus_ship_carve_g"] = max(info["max_abs_refed_minus_ship_carve_g"], abs(res["mass_refed_carve"] - res["mass_ship_carve"]))
            for p in PATHS:
                info["max_abs_volalone_ape_minus_vol_ape"] = max(
                    info["max_abs_volalone_ape_minus_vol_ape"],
                    abs(float(ape(rec[f"mass_vol_alone_{p}"], o["mass_g"])) - float(ape(vols[p], v_true))))
            info["nutrition_kind_by_name"][name] = nu["kind"]
            info["nutrition_kind_rows"][nu["kind"]] += 1
        recs.append(rec)
    items = pd.DataFrame(recs)
    info["nutrition_kind_rows"] = dict(info["nutrition_kind_rows"])
    return items, info


# ---------------------------------------------------------------------------------------------------------------- bootstrap
def multiplicity(draws: np.ndarray, fam_codes: np.ndarray, n_fam: int) -> np.ndarray:
    """(B, n_items) number of times each item is drawn when whole families are drawn with replacement (`draws`: (B, n_fam))."""
    B = draws.shape[0]
    counts = np.zeros((B, n_fam), dtype=np.int64)
    np.add.at(counts, (np.repeat(np.arange(B), draws.shape[1]), draws.ravel()), 1)
    return counts[:, fam_codes]


def _rank_values(xs: np.ndarray, cum: np.ndarray, rank: np.ndarray) -> np.ndarray:
    j = (cum <= rank[:, None]).sum(axis=1)                                      # first sorted position whose cumulative weight exceeds the rank
    return xs[np.minimum(j, xs.size - 1)]


def boot_stats(W: np.ndarray, x: np.ndarray) -> dict:
    """median, mean and 90th percentile (linear interpolation, as numpy) of x over every resample: W = multiplicity matrix."""
    order = np.argsort(x, kind="stable")
    xs, Ws = np.asarray(x, float)[order], W[:, order]
    N = Ws.sum(axis=1)
    ok = N > 0
    Nm = np.where(ok, N, 1)
    cum = np.cumsum(Ws, axis=1)
    med = 0.5 * (_rank_values(xs, cum, (Nm - 1) // 2) + _rank_values(xs, cum, Nm // 2))
    mean = (Ws @ xs) / Nm
    pos = 0.9 * (Nm - 1)
    lo, hi = np.floor(pos).astype(np.int64), np.ceil(pos).astype(np.int64)
    a, b = _rank_values(xs, cum, lo), _rank_values(xs, cum, hi)
    p90 = a + (b - a) * (pos - lo)
    return {"median": np.where(ok, med, np.nan), "mean": np.where(ok, mean, np.nan), "p90": np.where(ok, p90, np.nan)}


def boot_median(W: np.ndarray, x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="stable")
    xs, Ws = np.asarray(x, float)[order], W[:, order]
    N = Ws.sum(axis=1)
    ok = N > 0
    Nm = np.where(ok, N, 1)
    cum = np.cumsum(Ws, axis=1)
    med = 0.5 * (_rank_values(xs, cum, (Nm - 1) // 2) + _rank_values(xs, cum, Nm // 2))
    return np.where(ok, med, np.nan)


def _ci(v: np.ndarray) -> tuple[float, float]:
    v = v[np.isfinite(v)]
    if v.size == 0:
        return math.nan, math.nan
    lo, hi = np.percentile(v, [2.5, 97.5])
    return float(lo), float(hi)


def cell_stats(pred, truth, fam_codes, W) -> dict | None:
    """The statistics of one line in one cell.  pred / truth / fam_codes: items of the cell; W: their multiplicity matrix."""
    pred, truth = np.asarray(pred, float), np.asarray(truth, float)
    ok = np.isfinite(pred) & np.isfinite(truth) & (truth > 0)
    if not ok.any():
        return None
    a, s = ape(pred[ok], truth[ok]), signed(pred[ok], truth[ok])
    Wk = W[:, ok]
    bs, bm = boot_stats(Wk, a), boot_median(Wk, s)
    out = {"n_items": int(ok.sum()), "n_families": int(np.unique(fam_codes[ok]).size)}
    for key, val, boot in (("median_ape", np.median(a), bs["median"]), ("mean_ape", np.mean(a), bs["mean"]),
                           ("p90_ape", np.percentile(a, 90), bs["p90"]), ("median_signed", np.median(s), bm)):
        lo, hi = _ci(boot)
        out[key], out[key + "_lo"], out[key + "_hi"] = float(val), lo, hi
    return out


def paired_stats(refed, ship, truth, fam_codes, W) -> dict | None:
    """Re-fed minus shipped on the same items: the difference of the medians of APE and the median of the per-item APE differences."""
    refed, ship, truth = (np.asarray(x, float) for x in (refed, ship, truth))
    ok = np.isfinite(refed) & np.isfinite(ship) & np.isfinite(truth) & (truth > 0)
    if not ok.any():
        return None
    ar, as_ = ape(refed[ok], truth[ok]), ape(ship[ok], truth[ok])
    Wk = W[:, ok]
    dm = float(np.median(ar) - np.median(as_))
    md = float(np.median(ar - as_))
    dm_lo, dm_hi = _ci(boot_median(Wk, ar) - boot_median(Wk, as_))
    md_lo, md_hi = _ci(boot_median(Wk, ar - as_))
    return {"n_items": int(ok.sum()), "n_families": int(np.unique(fam_codes[ok]).size), "median_ape_refed": float(np.median(ar)),
            "median_ape_ship": float(np.median(as_)), "diff_of_medians": dm, "diff_of_medians_lo": dm_lo, "diff_of_medians_hi": dm_hi,
            "median_of_diffs": md, "median_of_diffs_lo": md_lo, "median_of_diffs_hi": md_hi,
            "flag": "DISAGREE" if dm * md < 0 else ""}


def kind_group(kind: str) -> str:
    return "single" if kind == "single" else "other"


def build_cells(items: pd.DataFrame, rng, n_boot: int = N_BOOT) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All cells = population x mask source x capture x sensor (x kind group) with the family bootstrap; one generator, fixed order."""
    crow, prow = [], []
    for pop in POPULATIONS:
        sub0 = items[items[POP_FLAG[pop]]]
        lines = LINES[:len(PATHS)] if pop == "all_scored" else LINES
        kgs = ("all", "single", "other") if pop == "mass_prim" else ("all",)
        for masks in MASKS:
            for cap in CAPTURES:
                for sens in SENSORS:
                    cell = sub0[(sub0["masks"] == masks) & (sub0["capture"] == cap) & (sub0["sensor"] == sens)]
                    for kg in kgs:
                        sub = cell if kg == "all" else cell[cell["kind"].map(kind_group) == kg]
                        if len(sub) == 0:
                            continue
                        labels = sorted(sub["family"].unique())
                        codes = np.searchsorted(np.asarray(labels), sub["family"].to_numpy())
                        F = len(labels)
                        W = multiplicity(rng.integers(0, F, size=(n_boot, F)), codes, F)
                        key = {"population": pop, "masks": masks, "capture": cap, "sensor": sens, "kind_group": kg}
                        for ln in lines:
                            st = cell_stats(sub[ln.id].to_numpy(), sub[ln.truth].to_numpy(), codes, W)
                            if st is not None:
                                crow.append({**key, "line": ln.id, "group": ln.group, "path": ln.path, "quantity": ln.quantity,
                                             "pred_col": ln.id, "truth_col": ln.truth, **st})
                        if pop != "all_scored":
                            for pr in PAIRS:
                                st = paired_stats(sub[pr.refed].to_numpy(), sub[pr.ship].to_numpy(), sub[pr.truth].to_numpy(), codes, W)
                                if st is not None:
                                    prow.append({**key, "pair": pr.path, "quantity": pr.quantity, "refed_col": pr.refed,
                                                 "ship_col": pr.ship, "truth_col": pr.truth, **st})
    return pd.DataFrame(crow), pd.DataFrame(prow)


# ---------------------------------------------------------------------------------------------------------------- gate GK2
def gate_gk2(cells: pd.DataFrame, baseline_csv, estimators_csv) -> dict:
    """The volume cells of the three paths computed from the rows against MAIN's published cells (point values)."""
    base = pd.read_csv(baseline_csv)
    base = base[(base["rung"] == RUNG) & (base["knob"] == KNOB)]
    mine = cells[(cells["population"] == "all_scored") & (cells["kind_group"] == "all")]
    out = {"baseline_cells_compared": 0, "missing_cells": [], "max_abs_diff_median_ape": 0.0, "max_abs_diff_signed_median": 0.0,
           "n_mismatch_items": 0, "per_cell": []}
    for r in base.itertuples(index=False):
        m = mine[(mine["masks"] == r.masks) & (mine["capture"] == r.capture) & (mine["sensor"] == r.sensor) & (mine["line"] == f"vol_{r.estimator}")]
        if len(m) != 1:
            out["missing_cells"].append(f"{r.masks}/{r.capture}/{r.sensor}/{r.estimator}")
            continue
        m = m.iloc[0]
        da, ds, dn = abs(m["median_ape"] - r.median_ape), abs(m["median_signed"] - r.signed_median), int(m["n_items"]) - int(r.n)
        out["baseline_cells_compared"] += 1
        out["max_abs_diff_median_ape"] = max(out["max_abs_diff_median_ape"], float(da))
        out["max_abs_diff_signed_median"] = max(out["max_abs_diff_signed_median"], float(ds))
        out["n_mismatch_items"] += int(dn != 0)
        out["per_cell"].append({"cell": f"{r.masks}/{r.capture}/{r.sensor}/{r.estimator}", "n_mine": int(m["n_items"]), "n_main": int(r.n),
                                "median_ape_mine": float(m["median_ape"]), "median_ape_main": float(r.median_ape),
                                "signed_median_mine": float(m["median_signed"]), "signed_median_main": float(r.signed_median)})
    est = pd.read_csv(estimators_csv)
    est = est[(est["rung"] == RUNG)]
    out["estimators_cells_compared"] = 0
    out["estimators_max_abs_diff_median_ape"] = 0.0
    out["estimators_max_abs_diff_minus_stock_as_diff_of_medians"] = 0.0
    for r in est.itertuples(index=False):
        m = mine[(mine["masks"] == r.masks) & (mine["capture"] == r.capture) & (mine["sensor"] == r.sensor)]
        a, s = m[m["line"] == f"vol_{r.estimator}"], m[m["line"] == "vol_stock"]
        if len(a) != 1 or len(s) != 1:
            out["missing_cells"].append(f"estimators:{r.masks}/{r.capture}/{r.sensor}/{r.estimator}")
            continue
        out["estimators_cells_compared"] += 1
        out["estimators_max_abs_diff_median_ape"] = max(out["estimators_max_abs_diff_median_ape"], float(abs(a.iloc[0]["median_ape"] - r.median_ape)))
        out["estimators_max_abs_diff_minus_stock_as_diff_of_medians"] = max(
            out["estimators_max_abs_diff_minus_stock_as_diff_of_medians"],
            float(abs((a.iloc[0]["median_ape"] - s.iloc[0]["median_ape"]) - r.minus_stock)))
    return out


# ---------------------------------------------------------------------------------------------------------------- markdown
COMPACT_ORDER = [ln.id for ln in LINES]


def _fmt(v, nd=1) -> str:
    return "n/a" if v is None or not np.isfinite(v) else f"{v:.{nd}f}"


def _cell_text(r) -> str:
    if r is None:
        return "-"
    return (f"{_fmt(r['median_ape'])} [{_fmt(r['median_ape_lo'])}, {_fmt(r['median_ape_hi'])}] "
            f"(signed {_fmt(r['median_signed'])})")


def _line_table(c: pd.DataFrame, kg: str, cap: str, cols, title: str | None = None) -> list[str]:
    """One compact table (lines x mask source / sensor) of the primary mass population for a kind group and a capture."""
    L = [f"### {title or cap}", "", "| line | " + " | ".join(f"{m} {s}" for m, s in cols) + " |", "|---|" + "---|" * len(cols)]
    for lid in COMPACT_ORDER:
        ln = LINE_BY_ID[lid]
        row = []
        for m, s in cols:
            k = ("mass_prim", kg, m, cap, s, lid)
            row.append(_cell_text(c.loc[k]) if k in c.index else "-")
        L.append(f"| {ln.group}: {ln.path} | " + " | ".join(row) + " |")
    ns = []
    for m, s in cols:
        k = ("mass_prim", kg, m, cap, s, "mass_dens_alone")
        ns.append(f"{int(c.loc[k]['n_items'])} items / {int(c.loc[k]['n_families'])} families" if k in c.index else "-")
    return L + ["| N (mass lines) | " + " | ".join(ns) + " |", ""]


def render_md(cells: pd.DataFrame, paired: pd.DataFrame, gates: dict) -> str:
    c = cells.set_index(["population", "kind_group", "masks", "capture", "sensor", "line"])
    cols = [(m, s) for m in MASKS for s in SENSORS]
    L = ["# K0b tables: mass and kcal of the frozen rule on MAIN's DEV item rows (EASY-single, plates only)", "",
         "Cells: median APE in % with the 95 % interval of the family bootstrap (10 000 resamples, rng 20261205), then the median signed error in %. "
         "Mass and kcal lines use the primary mass population (`mass_prim`: DEV objects whose pool split is train or val, with a sheet weight, not mass_suspect); held-out pool meshes (amendment A1) and open-licence objects have volume lines only, in section A; "
         "the volume lines of the same table are on the same items. Volume lines on all scored DEV items (MAIN's population, gate GK2) are in section A. "
         "The path `blend` has re-fed lines only: the frozen chain has no such path, so there is no shipped line for it. "
         "On the carve path shipped and re-fed are the same number by construction (the reported volume is the carved volume).", ""]
    cnt = gates["counts"]
    L += [f"Primary mass population: {cnt['n_objects_mass_prim']} objects in {cnt['n_families_mass_prim']} families; "
          f"with suspect weights included: {cnt['n_objects_mass_incl_suspect']} objects. Rows with the generic name `food` (SAM masks only): "
          f"{cnt['rows_generic_name_mass_prim']} of {cnt['rows_mass_prim']} primary rows.", ""]
    L += ["## A. Volume of the four paths on all scored DEV items (MAIN's population)", ""]
    for cap in CAPTURES:
        L += [f"### {cap}", "", "| line | " + " | ".join(f"{m} {s} (n)" for m, s in cols) + " |", "|---|" + "---|" * len(cols)]
        for lid in ("vol_stock", "vol_carve", "vol_plane", "vol_blend"):
            row = []
            for m, s in cols:
                k = ("all_scored", "all", m, cap, s, lid)
                row.append(_cell_text(c.loc[k]) + f" n={int(c.loc[k]['n_items'])}" if k in c.index else "-")
            L.append(f"| {lid} | " + " | ".join(row) + " |")
        L.append("")
    L += ["## B. Mass and kcal lines, primary mass population (one table per capture)", ""]
    for cap in CAPTURES:
        L += _line_table(c, "all", cap, cols)
    L += ["## C. Paired differences, re-fed minus shipped (primary mass population)", "",
          "dM = difference of the medians of APE (re-fed minus shipped), dD = median of the per-item APE differences, both with the family-bootstrap interval; "
          "DISAGREE when their signs differ (no better / worse word is printed then). `kind` = shipped kind of the name: `single` against all others. "
          "Path `carve` is identical by construction (see gates.json); `blend_vs_gate` compares the blend re-fed with the shipped gate path (the blend has no shipped line).", ""]
    for q in ("mass", "kcal"):
        L += [f"### {q}", "", "| masks | cap | sensor | kind | path | n/fam | shipped | re-fed | dM [95 %] | dD [95 %] | flag |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        sub = paired[(paired["population"] == "mass_prim") & (paired["quantity"] == q) & (paired["pair"] != "carve")]
        for r in sub.sort_values(["masks", "capture", "sensor", "kind_group", "pair"]).to_dict("records"):
            L.append(f"| {r['masks']} | {r['capture']} | {r['sensor']} | {r['kind_group']} | {r['pair']} | {r['n_items']}/{r['n_families']} | "
                     f"{_fmt(r['median_ape_ship'])} | {_fmt(r['median_ape_refed'])} | "
                     f"{_fmt(r['diff_of_medians'])} [{_fmt(r['diff_of_medians_lo'])}, {_fmt(r['diff_of_medians_hi'])}] | "
                     f"{_fmt(r['median_of_diffs'])} [{_fmt(r['median_of_diffs_lo'])}, {_fmt(r['median_of_diffs_hi'])}] | {r['flag']} |")
        L.append("")
    L += ["## D. The same lines split by the shipped kind of the name: `single` and all other kinds (primary mass population)", "",
          "The row `volume seen by the shipped rule` is the volume the shipped mass rule effectively takes (true volume x shipped mass / density-alone mass); "
          "on the plane path it is the raw envelope (divided by 1.28 for `single`). Intervals over 3 families (`single`) or 6 (other) are crude.", ""]
    cols = [(m, s) for m in MASKS for s in SENSORS]
    for kg in ("single", "other"):
        for cap in CAPTURES:
            L += _line_table(c, kg, cap, cols, f"{kg}, {cap}")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------------------------------------------- run
def run(args) -> int:
    t0 = time.time()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    env = hermetic(args.fallback_cache)
    truth = load_truth(args.objects, args.split, args.split_json)
    print(f"loader: removed {truth['counts']['n_removed_test_category']} objects of TEST categories; blanked the truth of "
          f"{truth['counts']['n_heldout_blanked']} held-out pool meshes (volume kept)")
    pop, rcnt = load_rows(args.rows, truth)
    fz = Frozen()
    items, icnt = build_items(pop, truth, fz)
    print(f"priced {icnt['n_rows_priced']} rows with {icnt['n_price_calls']} calls of the frozen price function in {time.time() - t0:.0f} s", flush=True)
    rng = np.random.default_rng(SEED)
    cells, paired = build_cells(items, rng, args.n_boot)
    print(f"cells {len(cells)} paired {len(paired)} in {time.time() - t0:.0f} s", flush=True)
    gk2 = gate_gk2(cells, args.baseline, args.estimators)
    mp = items[items["in_mass_prim"]]
    mi = items[items["in_mass_incl_suspect"]]
    leaked = int(items[items["pool_split"] == HELDOUT][["mass_true_g", "kcal_true", "density_true_g_ml"] + [ln.id for ln in LINES[len(PATHS):]]].notna().sum().sum())
    counts = {**rcnt, "truth": truth["counts"], "items_rows": int(len(items)), "objects_in_rows": int(items["object"].nunique()),
              "pool_split_objects_in_rows": {k: int(v) for k, v in items.groupby("pool_split")["object"].nunique().items()},
              "pool_split_rows": {k: int(v) for k, v in items["pool_split"].value_counts().items()},
              "rows_mass_prim": int(len(mp)), "n_objects_mass_prim": int(mp["object"].nunique()), "n_families_mass_prim": int(mp["family"].nunique()),
              "categories_mass_prim": sorted(mp["category"].unique()), "n_objects_mass_incl_suspect": int(mi["object"].nunique()),
              "rows_mass_incl_suspect": int(len(mi)), "rows_generic_name_mass_prim": int(mp["name_generic"].sum()),
              "objects_without_mass_truth_in_rows": int(items[~items["in_mass_incl_suspect"]]["object"].nunique()),
              "objects_mass_prim_without_kcal": int(mp[mp["kcal_true"].isna()]["object"].nunique()),
              "names": {m: {"rows": int((items["masks"] == m).sum()), "name_is_category": int(items[items["masks"] == m]["name_is_category"].sum()),
                            "generic_name_food": int(items[items["masks"] == m]["name_generic"].sum())} for m in MASKS},
              "kind_by_category": {cat: f"{fz.infer_kind(cat, None)[0]} ({fz.infer_kind(cat, None)[1]})"
                                   for cat in sorted({o["category"] for o in truth["objs"].values()})},
              "kind_of_generic_name": f"{fz.infer_kind(GENERIC_NAME, None)[0]} ({fz.infer_kind(GENERIC_NAME, None)[1]})",
              "kind_rows_mass_prim": {k: int(v) for k, v in mp["kind"].value_counts().items()},
              "max_rel_diff_true_vol_rows_vs_objects": float(max(abs(r.true_vol_ml - truth["objs"][r.object]["volume_ml"]) / r.true_vol_ml
                                                                  for r in items.itertuples() if truth["objs"][r.object]["volume_ml"])),
              "heldout_rows_with_any_truth_or_mass_value": leaked}
    in_rows = set(items["object"])
    absent = [o for o in truth["objs"].values() if o["mass_g"] is not None and o["object"] not in in_rows]
    counts["objects_with_mass_truth_not_in_rows"] = len(absent)
    counts["categories_of_objects_with_mass_truth_not_in_rows"] = dict(Counter(o["category"] for o in absent))
    counts["objects_by_category_mass_prim"] = {k: int(v) for k, v in mp.groupby("category")["object"].nunique().items()}
    sus = mi[~mi["object"].isin(set(mp["object"]))]
    counts["objects_mass_suspect_in_rows_by_category"] = {k: int(v) for k, v in sus.groupby("category")["object"].nunique().items()}
    counts["gate_plane_path_rows_all_scored"] = {f"{m}/{c}/{s}": int(((items["masks"] == m) & (items["capture"] == c) & (items["sensor"] == s) & (items["gate_path"] == "plane")).sum())
                                                 for m in MASKS for c in CAPTURES for s in SENSORS}
    counts["gate_plane_path_rows_mass_prim"] = {f"{m}/{c}/{s}": int(((mp["masks"] == m) & (mp["capture"] == c) & (mp["sensor"] == s) & (mp["gate_path"] == "plane")).sum())
                                                for m in MASKS for c in CAPTURES for s in SENSORS}
    counts["objects_single_kind_mass_prim_gt_rows"] = int(mp[(mp["masks"] == "gt") & (mp["kind"] == "single")]["object"].nunique())
    counts["families_single_kind_mass_prim_gt_rows"] = int(mp[(mp["masks"] == "gt") & (mp["kind"] == "single")]["family"].nunique())
    counts["families_other_kind_mass_prim_gt_rows"] = int(mp[(mp["masks"] == "gt") & (mp["kind"] != "single")]["family"].nunique())
    gates = {"gk1": {"statement": "mass and kcal come from foodscan.main._price on an item dict (the call frozen_run._reprice makes), the kind from "
                                  "foodscan.density_table.infer_kind(name), the carve convention from foodscan.volume.carved_mass_volume; the settings are the shipped "
                                  "SETTINGS (matching L1b, kcal fallback auto with no LLM endpoint and an empty cache, gpt_assist off)",
                     "frozen_settings": fz.settings, "environment": {**env, "shipped_fallback_cache_exists": fz.shipped_cache_exists},
                     "stored_frozen_mass_available_to_reproduce": 0,
                     "stored_mass_note": "the rows file holds volumes only; no stored mass of the frozen chain exists to reproduce item by item",
                     **{k: v for k, v in icnt.items() if k != "nutrition_kind_by_name"},
                     "nutrition_kind_by_name": icnt["nutrition_kind_by_name"]},
             "gk2": gk2, "counts": counts,
             "sources": {name: {"file": str(p), "sha256": sha256(p), "commit": SOURCE_COMMITS.get(Path(p).name.replace("main_", ""), "")}
                         for name, p in (("r1_items.csv", args.rows), ("easy_objects.tsv", args.objects), ("easy_split_v2.tsv", args.split),
                                         ("SPLIT_v2.json", args.split_json), ("round1_baseline.csv", args.baseline),
                                         ("round1_estimators.csv", args.estimators))},
             "source_commits": SOURCE_COMMITS,
             "code": {"module_sha256": sha256(__file__), "numpy": np.__version__, "pandas": pd.__version__, "python": sys.version.split()[0],
                      "seed": SEED, "n_boot": args.n_boot, "seconds": round(time.time() - t0, 1)}}
    items.to_csv(out / "items.csv", index=False)
    cells.to_csv(out / "cells.csv", index=False)
    paired.to_csv(out / "paired.csv", index=False)
    (out / "tables.json").write_text(json.dumps({"cells": cells.to_dict("records"), "paired": paired.to_dict("records")}, indent=0, default=float))
    (out / "gates.json").write_text(json.dumps(gates, indent=1, default=float))
    (out / "tables.md").write_text(render_md(cells, paired, gates))
    print(f"GK2: {gk2['baseline_cells_compared']} cells, max |d median APE| {gk2['max_abs_diff_median_ape']:.3g}, "
          f"max |d signed median| {gk2['max_abs_diff_signed_median']:.3g}, n mismatches {gk2['n_mismatch_items']}, missing {len(gk2['missing_cells'])}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--rows", default=str(MAIN_DOCS / "r1_items.csv"))
    r.add_argument("--objects", default=str(MAIN_DOCS / "easy_objects.tsv"))
    r.add_argument("--split", default=str(MAIN_DOCS / "easy_split_v2.tsv"))
    r.add_argument("--split-json", default=str(ROOT / "results" / "poolwide" / "v2" / "SPLIT_v2.json"))
    r.add_argument("--baseline", default=str(SCRATCH / "k0b" / "main_round1_baseline.csv"))
    r.add_argument("--estimators", default=str(SCRATCH / "k0b" / "main_round1_estimators.csv"))
    r.add_argument("--fallback-cache", default=None)
    r.add_argument("--out", default=str(ROOT / "results" / "par_kcal" / "k0b"))
    r.add_argument("--n-boot", type=int, default=N_BOOT)
    a = ap.parse_args(argv)
    return run(a)


if __name__ == "__main__":
    raise SystemExit(main())
