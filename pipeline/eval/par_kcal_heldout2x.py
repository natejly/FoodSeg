"""PAR/kcal stage K9a3: the path test of the held-out scorer on the 243 objects this track may read, and the leave-one-object-out endpoint Q2x of amendment A5.2.
Written and proved on development objects; the real mode (`loo-score`) has NOT been run when this file is committed.

The scorer of commit 026e8da4 (pipeline/eval/par_kcal_heldout2.py), its runner and the id list are NOT edited; this module imports the scorer's functions (Ctx, load_ids, assemble_objects,
score_objects, compute_all, write_outputs, csv_text, read_csv_rows, check_commit, ...) and the cell, pairing, bootstrap and coverage functions of par_kcal_heldout instead of copying them.

(a) `dry243` (amendment A5.1 item 4).  The scorer's own code path on the 243 objects of version 2's universe in the place of the 102: the ids and origins are the columns `id` and `origin` of the
    frozen results/par_kcal/v2/resid_true_volume.csv (checked with par_kcal_v2.ids_sha256 against par_kcal_v2.ALLOWED_SHA256 and the expected counts per origin); the 102 ids of
    results/par_kcal/heldout2/ids_102.json are a FORBIDDEN list (a request that holds one is refused before the pool is opened); the pool is read only through par_kcal_v2.read_pool_v2 with an
    allow-list equal to the 243 ids, and the reader's ledger must equal them afterwards.  Every file of the output directory results/par_kcal/heldout2/dryrun243/ says
    "path test on development objects, not a result: both versions were fitted on these objects".  Gates (`gates --mode dry243`, written to gates.json with the evidence in evidence/):
    (a) mass and kcal of S, version 1 and version 2 of every object equal the batch commands of the two versions on the same names and volumes; (b) the standard-library recomputation
    results/par_kcal/scripts/k9_indep.py finds 0 mismatches and finds some in a copy with one value changed; (c) a second run is byte-identical; (d) the ledger holds exactly the 243 ids and none
    of the 102; (e) objects and families per row status, and every status that occurs has its cells (R0 has no rows in paired.csv by design: every function is S there).

(b) The leave-one-object-out endpoint Q2x of amendment A5.2.  For a scored object o the table is par_kcal_v2.build_table_v2(training objects, exclude_ids=(o,)) with its default population rule
    (flag mass_ok), o is priced with it by par_kcal_v2.price_v2 (mode dsh, steps a and b, no alias map) at its mesh volume and its pool name; the shipped rule S, version 1 (F1) and version 2 as
    frozen (F2) are priced on the same object by the scorer's own functions.  Cells, pairs, bootstrap and coverage are the scorer's functions (par_kcal_heldout, par_kcal_heldout2) applied to the
    objects whose leave-one-out table has a row for their name (loo_row = 1); the objects without one are listed (no_loo_row.csv) and priced by S.
    `loo-dry`: scored = training = the 243 objects; it must reproduce the leave-one-out columns of the frozen results/par_kcal/v2/resid_true_volume.csv (tolerance 1e-9, scaled) and
    build_table_v2 on the 243 with nothing excluded must reproduce the rows of results/par_kcal/v2/table.json (tolerance 1e-12, scaled); a larger difference is a FAILED gate (exit status 1).
    `loo-score` (REAL, runs once, needs GO.txt, never run by the worker that wrote it): scored = the 102, training = the 243 and the 102 except o (one pool read of exactly the 345 ids).
    Outputs: objects.csv left_out.csv cells.csv paired.csv coverage.csv categories.csv no_loo_row.csv train.csv endpoints.json tables.md run.json SHA256SUMS.txt (no clock, 12 digits);
    results/par_kcal/scripts/k9x_indep.py (standard library only) recomputes every leave-one-out prediction from train.csv and every cell, pair and coverage row from objects.csv.

Command line (from the checkout root, PYTHONPATH = root and root/pipeline; scripts/par_kcal_heldout2x.sh does all of this):
  python -m eval.par_kcal_heldout2x dry243 [--out DIR] [--boot B]
  python -m eval.par_kcal_heldout2x loo-dry [--out DIR] [--boot B]
  python -m eval.par_kcal_heldout2x loo-score --commit HASH [--out DIR] [--a5-dir DIR] [--preflight]        (REAL; needs GO.txt)
  python -m eval.par_kcal_heldout2x gates --mode dry243|loo-dry [--dir DIR] [--second-dir DIR2] [--scratch DIR3]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from eval import par_kcal_heldout as H
from eval import par_kcal_heldout2 as S2
from eval import par_kcal_price as P
from eval import par_kcal_v2 as V

ROOT = S2.ROOT
RES = S2.RES
OUT_DIR = S2.OUT_DIR
OUT_DRY243 = OUT_DIR / "dryrun243"
OUT_LOO_DRY = OUT_DIR / "loo_dry243"
OUT_LOO = OUT_DIR / "loo"
MODULE_REL = "pipeline/eval/par_kcal_heldout2x.py"
RUNNER_REL = "scripts/par_kcal_heldout2x.sh"
INDEP_REL = "results/par_kcal/scripts/k9_indep.py"
INDEPX_REL = "results/par_kcal/scripts/k9x_indep.py"
COMMIT_PATHS_X = S2.COMMIT_PATHS + (MODULE_REL, RUNNER_REL, INDEPX_REL)           # the real run's commit check: the scorer's three paths, this module, its runner and its independent check
NOTICE_243 = "path test on development objects, not a result: both versions were fitted on these objects"
TOL = 1e-9                                                                          # tolerance of the batch and byte-level gates, scaled by max(1, |a|, |b|)
SUMS = S2.SUMS


# ============================================================================ helpers =============================================================================
def scaled_diff(a, b) -> float:
    """|a - b| / max(1, |a|, |b|): the scale of the tolerances of the path tests."""
    a, b = float(a), float(b)
    return abs(a - b) / max(1.0, abs(a), abs(b))


def parse_sums(path) -> dict:
    """{file name: sha256} of a SHA256SUMS.txt."""
    return {ln.split()[1]: ln.split()[0] for ln in Path(path).read_text().splitlines() if ln.strip()}


def ledger_gate(ledger, allowed, forbidden, reader: str) -> dict:
    """The reader's ledger (`par_kcal_v2.requested_ids()`) must hold exactly the allowed ids and none of the forbidden (the 102)."""
    ledger, allowed, forbidden = frozenset(ledger), frozenset(allowed), frozenset(forbidden)
    return {"pass": bool(ledger == allowed and not (ledger & forbidden)), "ids_allowed": len(allowed), "ids_requested_from_the_pool_reader": len(ledger),
            "ids_requested_that_are_not_allowed": len(ledger - allowed), "ids_allowed_but_not_requested": len(allowed - ledger),
            "ids_requested_that_are_among_the_102": len(ledger & forbidden), "ids_of_the_102_in_the_list": len(forbidden), "reader": reader}


@dataclass
class CtxX(S2.Ctx):
    """The scorer's context plus the paths and constants of this module (a test points them at made-up files)."""
    resid_path: Path = V.V2_RESID_CSV
    table2_path: Path = V.V2_TABLE_JSON
    table2_sha_path: Path = V.V2_TABLE_SHA
    allowed_sha256: Optional[str] = V.ALLOWED_SHA256
    expected_counts: Optional[dict] = field(default_factory=lambda: dict(V.EXPECTED_COUNTS))
    out_dry243: Path = OUT_DRY243
    out_loo_dry: Path = OUT_LOO_DRY
    out_loo: Path = OUT_LOO
    commit_paths: tuple = COMMIT_PATHS_X
    runner: Callable = subprocess.run                                               # subprocess runner of the gates (a test injects a fake one)


def load_ids243(ctx) -> dict:
    """The 243 ids of version 2's universe and their origins: the columns `id` and `origin` of the frozen residual file of version 2 (nothing else of it is used here).  The sorted ids must
    hash to `ctx.allowed_sha256` and the origins must count as `ctx.expected_counts` (None switches a check off: a test with made-up ids)."""
    p = Path(ctx.resid_path)
    if not p.is_file():
        raise S2.Refused(f"{p} is missing")
    _, rows = V._read_csv(p)
    ids = [str(r["id"]) for r in rows]
    if len(set(ids)) != len(ids):
        raise S2.Refused(f"{p.name} lists a duplicate id")
    origin = {str(r["id"]): r["origin"] for r in rows}
    got = V.ids_sha256(ids)
    if ctx.allowed_sha256 is not None and got != ctx.allowed_sha256:
        raise S2.Refused(f"the ids of {p.name} have sha256 {got}, the allow-list of version 2 has {ctx.allowed_sha256}")
    cnt = Counter(origin.values())
    if ctx.expected_counts is not None and dict(cnt) != dict(ctx.expected_counts):
        raise S2.Refused(f"{p.name} counts {dict(cnt)} by origin, expected {dict(ctx.expected_counts)}")
    return {"ids": sorted(ids), "origin": origin, "group_of": {i: ("DEV" if o == "development" else o) for i, o in origin.items()}, "sha256_ids": got, "counts": dict(cnt),
            "file_sha256": H.sha256_file(p)}


def extra_inputs(ctx) -> tuple:
    """Files hashed into run.json besides those of the scorer: this module, its runner, the frozen residual file, both independent checks."""
    root = Path(ctx.root)
    return (Path(__file__), root / RUNNER_REL, Path(ctx.resid_path), root / INDEP_REL, root / INDEPX_REL)


def outputs_present(outdir, names) -> list:
    return [n for n in (*names, SUMS) if (Path(outdir) / n).exists()]


# ============================================================================ (a) the path test on the 243 ========================================================
def run_dry243(ctx, out: str = "") -> int:
    """`dry243`: the scorer's code path (S2.run_dry) on the 243 objects of version 2's universe; the 102 ids are forbidden.  Exit status 0 when the ledger gate passes."""
    fz, ginfo = ctx.guards()
    a243 = load_ids243(ctx)
    ids_doc = S2.load_ids(ctx)                                                       # the 102: sha256 against the code, none of them in heldout_ids.json
    ids102 = frozenset(ids_doc["ids"])
    if ids102 & set(a243["ids"]):
        raise S2.Refused("one of the 243 ids is among the 102 ids: the path test stops")
    pricers = ctx.pricers()
    objs, left = S2.assemble_objects(a243["ids"], a243["group_of"], ctx, forbidden=ids102)
    ledger = V.requested_ids()
    gd = ledger_gate(ledger, a243["ids"], ids102, "par_kcal_v2.read_pool_v2 with the 243 ids as allow-list, the 102 ids as forbidden list; its ledger requested_ids() is compared here")
    res = S2.compute_all(objs, left, pricers, fz, ctx.boot)
    extra = {"ids243": {"source": S2._rel(ctx, ctx.resid_path), "file_sha256": a243["file_sha256"], "sha256_of_sorted_ids": a243["sha256_ids"], "counts_by_origin": a243["counts"],
                        "role": "the allow-list of the pool reader (version 2's universe)"},
             "forbidden_list": {"file": S2._rel(ctx, ctx.ids_path), "count": len(ids102), "role": "the 102 ids: a request that holds one is refused before the pool is opened"},
             "gates_internal": {"g_d": gd}}
    info = S2._info(ctx, "dry243", ginfo, ids_doc, ledger, res, extra)
    info["inputs_sha256"] = S2.input_hashes(ctx, extra=extra_inputs(ctx))
    outdir = Path(out) if out else Path(ctx.out_dry243)
    sums = S2.write_outputs(outdir, res, NOTICE_243, info, once=False)
    print(f"dry run on the 243 development objects ({NOTICE_243}) written to {outdir}; ledger gate {gd['pass']}")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0 if gd["pass"] else 1


# ============================================================================ (b) the leave-one-object-out endpoint Q2x ===========================================
OUTPUT_FILES_X = ("objects.csv", "left_out.csv", "cells.csv", "paired.csv", "coverage.csv", "categories.csv", "no_loo_row.csv", "train.csv", "endpoints.json", "tables.md", "run.json")
L_COLS = ["loo_row", "d_L", "src_L", "mass_L", "kcal_e0_L", "kcal_e1_L", "ape_mass_L", "sgn_mass_L", "ape_kcal_e0_L", "sgn_kcal_e0_L", "ape_kcal_e1_L", "sgn_kcal_e1_L", "row_n_L", "step_L",
          "n_train_L", "t2_L", "s2_L", "h_mass_L", "cov_mass_L", "h_kcal_e0_L", "cov_kcal_e0_L", "h_kcal_e1_L", "cov_kcal_e1_L"]
OBJECT_COLS_X = list(S2.OBJECT_COLS) + L_COLS
LINES_X = {k: S2.LINES[k] for k in ("mass_primary", "mass_all", "kcal_primary", "kcal_all")}
STRATA_X = ("all", "R12", "R2", "R0")
FUNCS_BY_STRATUM_X = {"all": ("S", "L", "F2"), "R12": ("S", "L", "F1", "F2"), "R2": ("S", "L", "F2"), "R0": ("S", "L")}      # where F1 is S (R2, R0) or F2 is S (R0) the lines would repeat S
PAIRS_X = {"all": (("L", "S"), ("L", "F2")), "R12": (("L", "S"), ("L", "F1"), ("L", "F2")), "R2": (("L", "S"), ("L", "F2")), "R0": (("L", "S"),)}      # pairs (A minus B)
COV_FUNCS_X = ("L", "F2")
KIND_LINES_X = ("mass_primary", "kcal_primary")
CAT_FIELDS_X = ["category", "family", "status", "n_all", "n_mass_ok", "n_q2x", "n_no_loo_row", "d_true_gmean", "d_S_gmean", "d_L_gmean", "d_F2_gmean", "bias_S_pct", "bias_L_pct", "bias_F2_pct",
                "median_ape_S", "median_ape_L", "median_ape_F2"]
NO_LOO_FIELDS = ["id", "category", "family", "status", "mass_ok", "reason", "mass_g", "mass_S", "ape_mass_S", "sgn_mass_S"]
TRAIN_FIELDS = ["id", "group", "category", "name", "family", "mass_ok", "scored", "volume_ml", "mass_g", "d_true", "d_S"]
TOL_RESID, TOL_TABLE = 1e-9, 1e-12                                                  # tolerances of the loo-dry reproduction gates, scaled by max(1, |a|, |b|) (planner's rule of 2026-12-06)
PLANNER_EXPECTATION_X = ("Q2x (amendment A5.2 point 4, written before any value of the 102 objects was read): S on the objects of Q2x between 10 and 18 %; the leave-one-out row between 5 and "
                         "10 %; the paired word BETTER if the cell holds at least 12 families; coverage of the 80 % range between 65 and 82 %.")
RECIPE_INFO = {
    "endpoint": "Q2x: for a scored object o, par_kcal_v2.build_table_v2(training objects, exclude_ids=(o,)) with flag mass_ok, priced by par_kcal_v2.price_v2 (mode dsh, steps a and b, no alias map) "
                "at o's mesh volume and pool name; L = that price, S = the shipped rule, F1 and F2 = versions 1 and 2 as frozen",
    "estimated_from_the_objects_given": "per category row of the training objects n, d_row, m = mean ln(d_true / d_S), d_s (the shipped rule's density of the first training object of the category by id), "
                                        "w = n t2 / (n t2 + s2), d_shrunk = d_s exp(w m); the variance components t2 (between families) and s2 (within families) of ln(d_true / d_S) over all training objects; "
                                        "the family partition (merge map of 0.3 over the categories present); all of it re-estimated for every leave-one-out table, the scored object excluded first",
    "taken_from_the_freeze": "the shipped rule S and each object's d_S (frozen pipeline), the estimator form Dsh(S) and the shrinkage formula, the population rule mass_ok, the name key and resolution steps a and b "
                             "without alias map, the kcal lookups E0 and E1, the half-widths of the 80 % ranges (v2 halfwidths.json, source row), the declared merge groups, the bootstrap (B 10000, seed 20261205)"}


def csv_rows_from_text(text: str) -> list:
    """Rows (dicts of text) of the text of a csv whose first lines may be '#' notices."""
    return list(csv.DictReader(io.StringIO("".join(ln for ln in text.splitlines(keepends=True) if not ln.startswith("#")), newline="")))


def _as_num(x):
    """float of a number or a csv text; None for None, the empty text and non-finite values."""
    if x is None:
        return None
    if isinstance(x, str):
        return None if x.strip() == "" else float(x)
    x = float(x)
    return x if math.isfinite(x) else None


# ---------------------------------------------------------------------------------------------------------------------------- the leave-one-out core
def _price_loo(o, table_o) -> dict:
    """The object priced with its leave-one-out table: mode dsh (the endpoint) and mode d (the path test); n_train, t2 and s2 of that table."""
    return {"dsh": V.price_v2(o["name"], o["volume_ml"], table_o, aliases=None, mode="dsh"), "d": V.price_v2(o["name"], o["volume_ml"], table_o, aliases=None, mode="d"),
            "n_train": table_o["n_objects"], "t2": table_o["t2"], "s2": table_o["s2"]}


def loo_predict(train, scored, fz, builder=None, flag: str = "mass_ok") -> dict:
    """{id: prediction} for every object of `scored`: the table is built from `train` WITHOUT that object (`builder(train, exclude_ids=(id,), flag=flag)`, default par_kcal_v2.build_table_v2: the
    object is removed before anything is fitted: rows, t2 and s2 alike) and the object is priced with it inside the sanctioned lift of the TEST-name guard of `fz`."""
    builder = builder or V.build_table_v2
    out = {}
    with H.heldout_guards_lifted(fz):
        for o in scored:
            out[o["id"]] = _price_loo(o, builder(train, exclude_ids=(o["id"],), flag=flag))
    return out


def leak_probe(train, scored, fz, builder=None, n_probe: int = 6, factor: float = 1.37, flag: str = "mass_ok") -> dict:
    """The scored object never trains: for up to `n_probe` probe objects (scored, mass-ok, with a mass-ok category mate; spread evenly over the ids) the object's weight and density are multiplied by
    `factor` IN MEMORY and its table is rebuilt; its own prediction (modes dsh and d) must be bit-identical (a difference is a leak).  Control: the mode-d prediction of a category mate (its table
    holds the perturbed object) must move (mode d: with t2 = 0 the shrunk row does not move).  pass = no leak, every control moved, and at least one probe."""
    builder = builder or V.build_table_v2
    train = list(train)
    pos = {str(o["id"]): i for i, o in enumerate(train)}
    mates_of = defaultdict(list)
    for o in train:
        if o.get(flag):
            mates_of[o["category"]].append(o)
    eligible = [o for o in sorted(scored, key=lambda o: str(o["id"])) if o.get(flag) and any(str(m["id"]) != str(o["id"]) for m in mates_of[o["category"]])]
    if n_probe <= 1:
        chosen = eligible[:1]
    elif len(eligible) > n_probe:
        chosen = [eligible[i] for i in sorted({round(k * (len(eligible) - 1) / (n_probe - 1)) for k in range(n_probe)})]
    else:
        chosen = eligible
    probes = []
    with H.heldout_guards_lifted(fz):
        for o in chosen:
            mate = next(m for m in mates_of[o["category"]] if str(m["id"]) != str(o["id"]))
            pert = list(train)
            i = pos[str(o["id"])]
            pert[i] = dict(train[i], mass_g=train[i]["mass_g"] * factor, d_true=train[i]["d_true"] * factor)
            own0, own1 = (_price_loo(o, builder(t, exclude_ids=(o["id"],), flag=flag)) for t in (train, pert))
            mate0, mate1 = (_price_loo(mate, builder(t, exclude_ids=(mate["id"],), flag=flag)) for t in (train, pert))
            probes.append({"id": o["id"], "category": o["category"], "mate": mate["id"],
                           "own_dsh_unchanged": bool(own0["dsh"]["mass_g"] == own1["dsh"]["mass_g"] and own0["dsh"]["density_source"] == own1["dsh"]["density_source"]),
                           "own_d_unchanged": bool(own0["d"]["mass_g"] == own1["d"]["mass_g"]), "mate_d_moved": bool(mate0["d"]["mass_g"] != mate1["d"]["mass_g"])})
    ok = bool(probes) and all(p["own_dsh_unchanged"] and p["own_d_unchanged"] and p["mate_d_moved"] for p in probes)
    return {"pass": ok, "probes": len(probes), "eligible_objects": len(eligible), "factor": factor, "details": probes,
            "what": "the weight and density of a probe object are multiplied by the factor in memory and its leave-one-out table is rebuilt: its own prediction (modes dsh and d) must be bit-identical "
                    "(a difference is a leak); a category mate's mode-d prediction, whose table holds the changed object, must move (control)"}


def add_loo_columns(rows, scored, loo, pricers) -> list:
    """Adds the L columns to the scorer's rows (in place): the leave-one-out row of the object (loo_row = 1 when its table has a row for the name), density, mass and kcal of mode dsh, the errors,
    the half-width of version 2's frozen half-widths for the density source of L (`row` when L has a row), and whether the sheet value lies in the 80 % range."""
    by_id = {o["id"]: o for o in scored}
    for r in rows:
        o, p = by_id[r["id"]], loo[r["id"]]
        d = p["dsh"]
        assert math.isclose(r["d_S"], o["d_eff"], rel_tol=1e-12), f"{r['id']}: d_S differs from the object's d_eff"
        assert d["density_source"] in ("row", "shipped rule"), f"{r['id']}: unknown density source {d['density_source']!r}"
        r["loo_row"] = int(d["density_source"] == "row")
        r["d_L"], r["src_L"], r["mass_L"] = d["density_g_ml"], d["density_source"], d["mass_g"]
        r["kcal_e0_L"], r["kcal_e1_L"] = d["kcal_e0"], d["kcal_e1"]
        for q, (pk, tk) in S2.MEASURE.items():
            pred, truth = r[pk.format(f="L")], r[tk]
            r[f"ape_{q}_L"], r[f"sgn_{q}_L"] = H.ape_signed(pred, truth)
            h = P.half_width_of(pricers.hw2, q, d["density_source"])
            r[f"h_{q}_L"] = h
            if pred is None or truth is None or not truth > 0:
                r[f"cov_{q}_L"] = None
            else:
                lo, hi = P.range_for(pred, h)
                r[f"cov_{q}_L"] = int(lo <= truth <= hi)
        r["row_n_L"], r["step_L"] = d["row_n"], d["resolve_step"] or ""
        r["n_train_L"], r["t2_L"], r["s2_L"] = p["n_train"], p["t2"], p["s2"]
        if not r["loo_row"]:
            assert r["mass_L"] == r["mass_S"], f"{r['id']}: an object without a leave-one-out row must be priced by S"
    return rows


def train_rows(train, scored_ids) -> list:
    """train.csv: every object that may enter a table (id, group, category, name, the family label the tables use, flags, volume, weight, d_true, d_S = the shipped rule's density), by id."""
    return [{"id": o["id"], "group": o.get("group") or "", "category": o["category"], "name": o["name"], "family": o["family"], "mass_ok": o["mass_ok"], "scored": int(o["id"] in scored_ids),
             "volume_ml": o["volume_ml"], "mass_g": o["mass_g"], "d_true": o["d_true"], "d_S": o["d_eff"]} for o in sorted(train, key=lambda o: str(o["id"]))]


def no_loo_rows(rows, train) -> list:
    """The scored objects whose leave-one-out table has no row for their name (priced by S): a single-object category, or no other mass-ok object in the category."""
    n_cat = Counter(o["category"] for o in train)
    n_ok = Counter(o["category"] for o in train if o["mass_ok"] == 1)
    out = []
    for r in rows:
        if r["loo_row"] == 1:
            continue
        mates = n_ok[r["category"]] - (1 if r["mass_ok"] == 1 else 0)
        assert mates == 0, f"{r['id']}: no leave-one-out row although {mates} mass-ok category mate(s) train"
        out.append({"id": r["id"], "category": r["category"], "family": r["family"], "status": r["status"], "mass_ok": r["mass_ok"],
                    "reason": "single-object category" if n_cat[r["category"]] == 1 else "no other mass-ok object", "mass_g": r["mass_g"], "mass_S": r["mass_S"],
                    "ape_mass_S": r["ape_mass_S"], "sgn_mass_S": r["sgn_mass_S"]})
    return out


# ---------------------------------------------------------------------------------------------------------------------------- cells, pairs, coverage, categories
def _sel_x(rows, pop, stratum) -> list:
    """The rows of a population and stratum whose leave-one-out table has a row (loo_row = 1)."""
    return [r for r in S2._sel(rows, pop, stratum) if r["loo_row"] == 1]


def build_cells_x(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES_X.items():
        for sk in STRATA_X:
            sel = _sel_x(rows, pop, sk)
            if not sel:
                continue
            for m in measures:
                for f in FUNCS_BY_STRATUM_X[sk]:
                    c = S2._cell(sel, f, m, B)
                    if c is not None:
                        out.append({"line": lk, "population": pop, "stratum": sk, "function": f, "measure": m, "kind": "all", **c})
        if lk in KIND_LINES_X:                                                                      # by shipped kind: all objects of the line
            sel = _sel_x(rows, pop, "all")
            for kind in sorted({r["kind"] for r in sel}):
                sub = [r for r in sel if r["kind"] == kind]
                for m in measures:
                    for f in FUNCS_BY_STRATUM_X["all"]:
                        c = S2._cell(sub, f, m, B)
                        if c is not None:
                            out.append({"line": lk, "population": pop, "stratum": "all", "function": f, "measure": m, "kind": kind, **c})
    return out


def build_paired_x(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES_X.items():
        for sk, pairs in PAIRS_X.items():
            sel = _sel_x(rows, pop, sk)
            if not sel:
                continue
            labels = [r["family"] for r in sel]
            draws = H.share_draws(labels, B)
            for m in measures:
                pk, tk = S2.MEASURE[m]
                for a, b in pairs:
                    c = H.paired_cell([r[pk.format(f=a)] for r in sel], [r[pk.format(f=b)] for r in sel], [r[tk] for r in sel], labels, draws)
                    if c is not None:
                        out.append({"line": lk, "population": pop, "stratum": sk, "measure": m, "A": a, "B": b, **c, "word_md": S2.word_md(c)})
    return out


def build_coverage_x(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES_X.items():
        for sk in STRATA_X:
            sel = _sel_x(rows, pop, sk)
            for m in measures:
                for f in COV_FUNCS_X:
                    it = [r for r in sel if r[f"cov_{m}_{f}"] is not None]
                    if not it:
                        continue
                    hs = [r[f"h_{m}_{f}"] for r in it]
                    c = H.coverage_stats([r[f"cov_{m}_{f}"] for r in it], [r["family"] for r in it], B)
                    out.append({"line": lk, "population": pop, "stratum": sk, "function": f, "quantity": m, "source": "+".join(sorted({r[f"src_{f}"] for r in it})),
                                "h": hs[0] if len(set(hs)) == 1 else None, **c, "nominal_in_ci": int(c["ci_lo"] <= P.LEVEL <= c["ci_hi"])})
    return out


def build_categories_x(rows) -> list:
    """Per category (the Q2x objects: mass-ok with a leave-one-out row): n, geometric-mean true density, the density S, L and F2 used, bias in percent and median APE of the mass."""
    out = []
    for cat in sorted({r["category"] for r in rows}):
        sub = [r for r in rows if r["category"] == cat]
        q = [r for r in sub if r["mass_ok"] == 1 and r["loo_row"] == 1]
        row = {"category": cat, "family": sub[0]["family"], "status": "+".join(sorted({r["status"] for r in sub})), "n_all": len(sub), "n_mass_ok": sum(1 for r in sub if r["mass_ok"] == 1),
               "n_q2x": len(q), "n_no_loo_row": sum(1 for r in sub if r["loo_row"] == 0), "d_true_gmean": S2._gmean([r["d_true"] for r in q])}
        for f in ("S", "L", "F2"):
            row[f"d_{f}_gmean"] = S2._gmean([r[f"d_{f}"] for r in q])
            row[f"bias_{f}_pct"] = 100.0 * (math.exp(sum(math.log(r[f"mass_{f}"] / r["mass_g"]) for r in q) / len(q)) - 1.0) if q else None
            row[f"median_ape_{f}"] = float(np.median([r[f"ape_mass_{f}"] for r in q])) if q else None
        out.append(row)
    return out


def build_endpoints_x(cells, paired, cov) -> dict:
    mp = dict(line="mass_primary", measure="mass", kind="all")

    def pair(sk, a, b):
        return S2._one(paired, line="mass_primary", stratum=sk, measure="mass", A=a, B=b)

    def block(sk):
        return {"L": S2._one(cells, stratum=sk, function="L", **mp), "S": S2._one(cells, stratum=sk, function="S", **mp), "F2": S2._one(cells, stratum=sk, function="F2", **mp),
                "paired_L_minus_S": pair(sk, "L", "S"), "paired_L_minus_F2": pair(sk, "L", "F2"),
                "coverage_L": S2._one(cov, line="mass_primary", stratum=sk, function="L", quantity="mass"), "coverage_F2": S2._one(cov, line="mass_primary", stratum=sk, function="F2", quantity="mass")}

    return {"Q2x": {"what": "PRIMARY: mass-ok objects whose leave-one-out table has a row for their name; L (the frozen recipe of version 2, the scored object left out) against S, paired, family bootstrap; "
                            "the word of par_kcal_e100.word (`word`) and the literal wording of A5.1 item 1 (`word_md`)", **block("all")},
            "R2": {"what": "stratum R2 (categories that version 2 added): L next to F2 as frozen on the same objects", **block("R2")},
            "R0": {"what": "stratum R0 (no row in either frozen version): the leave-one-out rows are built from held-out objects only", **block("R0")},
            "R12": {"what": "stratum R12 (a row in both frozen versions)", **block("R12")}}


def check_expectations_x(rows, ep) -> dict:
    """A mechanical comparison of the Q2x numbers with the bands of A5.2 point 4.  The reading is the planner's."""
    def band(v, lo, hi):
        return None if v is None else bool(lo <= v <= hi)

    g = lambda d, k: (d or {}).get(k)                                                                          # noqa: E731
    q = ep["Q2x"]
    p, cv = q["paired_L_minus_S"], q["coverage_L"]
    return {"notice": "mechanical comparison of the numbers with the bands of amendment A5.2 point 4, declared before any value was read; the reading of the result is the planner's",
            "declared": PLANNER_EXPECTATION_X,
            "Q2x_S_between_10_and_18": {"value": g(q["S"], "median_ape"), "holds": band(g(q["S"], "median_ape"), 10.0, 18.0)},
            "Q2x_L_between_5_and_10": {"value": g(q["L"], "median_ape"), "holds": band(g(q["L"], "median_ape"), 5.0, 10.0)},
            "Q2x_paired_BETTER_if_12_families": {"n_fam": g(p, "n_fam"), "word": g(p, "word"), "word_md": g(p, "word_md"), "applies": bool(p and p["n_fam"] >= 12),
                                                 "holds": (g(p, "word") == "BETTER") if (p and p["n_fam"] >= 12) else None},
            "Q2x_coverage_L_between_65_and_82_percent": {"value_percent": None if cv is None else 100.0 * cv["share"], "holds": None if cv is None else band(100.0 * cv["share"], 65.0, 82.0)}}


def make_counts_x(rows, left, train) -> dict:
    c = S2.make_counts(rows, left)
    q = [r for r in rows if r["mass_ok"] == 1 and r["loo_row"] == 1]
    c["loo"] = {"objects_with_loo_row": sum(1 for r in rows if r["loo_row"] == 1), "objects_without_loo_row": sum(1 for r in rows if r["loo_row"] == 0),
                "q2x_primary_objects": len(q), "q2x_primary_categories": len({r["category"] for r in q}), "q2x_primary_families": len({r["family"] for r in q}),
                "q2x_primary_by_status": {s: sum(1 for r in q if r["status"] == s) for s in S2.STATUSES}, "training_objects": len(train),
                "training_mass_ok": sum(1 for o in train if o["mass_ok"] == 1)}
    return c


def compute_x(train, scored, left, pricers, fz, B, builder=None, flag: str = "mass_ok") -> dict:
    """Everything of Q2x for the objects `scored` with the tables built from `train` (`loo` holds the raw leave-one-out prices: used by the path test, never written)."""
    loo = loo_predict(train, scored, fz, builder, flag)
    rows = add_loo_columns(S2.score_objects(scored, pricers, fz), scored, loo, pricers)
    cells, paired, cov = build_cells_x(rows, B), build_paired_x(rows, B), build_coverage_x(rows, B)
    ep = build_endpoints_x(cells, paired, cov)
    return {"rows": rows, "left": left, "cells": cells, "paired": paired, "coverage": cov, "categories": build_categories_x(rows), "no_loo": no_loo_rows(rows, train),
            "train": train_rows(train, {o["id"] for o in scored}), "endpoints": ep, "expectations": check_expectations_x(rows, ep), "counts": make_counts_x(rows, left, train), "loo": loo}


# ---------------------------------------------------------------------------------------------------------------------------- outputs
def _pc(c, k="median_ape"):
    return "-" if c is None else f"{H.fmt(c[k])} [{H.fmt(c[k + '_lo'])}, {H.fmt(c[k + '_hi'])}] (n {c['n']}, {c['n_fam']} fam{'' if c['n_fam'] >= S2.MIN_FAM else ', ' + S2.NOT_ASSESSED})"


def _pw(c):
    if c is None:
        return "-"
    w = f"{c['word']}" + ("" if c["word"] == c["word_md"] else f"; literal wording of A5 (interval of the median of differences): {c['word_md']}")
    return (f"median of per-object APE differences {H.fmt(c['median_of_diffs'], 2)} [{H.fmt(c['median_of_diffs_lo'], 2)}, {H.fmt(c['median_of_diffs_hi'], 2)}]; difference of medians "
            f"{H.fmt(c['diff_of_medians'], 2)} [{H.fmt(c['diff_of_medians_lo'], 2)}, {H.fmt(c['diff_of_medians_hi'], 2)}] (n {c['n']}, {c['n_fam']} fam); word: {w}")


def _cv(c):
    return "-" if c is None else (f"{H.fmt(100 * c['share'])} % [{H.fmt(100 * c['ci_lo'])}, {H.fmt(100 * c['ci_hi'])}] ({c['n_covered']} of {c['n']}, {c['n_fam']} fam, h {H.fmt(c['h'], 3)}"
                                  f"{'' if c['n_fam'] >= S2.MIN_FAM else ', ' + S2.NOT_ASSESSED})")


def render_md_x(res, notice, info) -> str:
    L = []
    if notice:
        L += [f"> **{notice}**", ""]
    cnt, ep, ex = res["counts"], res["endpoints"], res["expectations"]
    q = cnt["loo"]
    L += ["# PAR/kcal: the leave-one-object-out endpoint Q2x (amendment A5.2)", "",
          f"Mode: {info['mode']}.  Objects in the list: {cnt['objects_in_list']}; scored: {cnt['objects_scored']}; left out (no weight or no volume): {cnt['objects_left_out']}; with a leave-one-out row: "
          f"{q['objects_with_loo_row']}; without (priced by S, listed in no_loo_row.csv): {q['objects_without_loo_row']}.  Training objects: {q['training_objects']} ({q['training_mass_ok']} mass-ok).  "
          f"Q2x primary objects (mass-ok with a leave-one-out row): {q['q2x_primary_objects']} in {q['q2x_primary_categories']} categories and {q['q2x_primary_families']} families.  "
          f"Intervals: 95 % percentile bootstrap over whole families, {info['bootstrap']['B']} resamples, seed {S2.SEED}; a cell with fewer than {S2.MIN_FAM} families is printed and marked as not assessed (no word).",
          "", "L = the frozen recipe of version 2 (par_kcal_v2.build_table_v2, mode dsh, steps a and b, no alias map) with a table built WITHOUT the scored object; S = the shipped rule; F1 and F2 = versions 1 and "
          "2 as frozen (their tables never hold a pool object that is not among the 243 development objects).", "",
          "## Endpoint Q2x", "", "| endpoint | what | value |", "|---|---|---|"]
    qx = ep["Q2x"]
    L += [f"| Q2x | L, median APE of the mass | {_pc(qx['L'])} |", f"| Q2x | S on the same objects | {_pc(qx['S'])} |", f"| Q2x | F2 (version 2 as frozen) on the same objects | {_pc(qx['F2'])} |",
          f"| Q2x | L minus S, same objects | {_pw(qx['paired_L_minus_S'])} |", f"| Q2x | L minus F2, same objects | {_pw(qx['paired_L_minus_F2'])} |",
          f"| Q2x | coverage of the 80 % mass range of L (half-width of source row) | {_cv(qx['coverage_L'])} |", f"| Q2x | coverage of the 80 % mass range of F2 | {_cv(qx['coverage_F2'])} |",
          "", "Declared before any value was read (A5.2 point 4): " + PLANNER_EXPECTATION_X, "", "Mechanical comparison (the reading is the planner's):", ""]
    L += [f"- {k}: {json.dumps(v)}" for k, v in ex.items() if isinstance(v, dict) and k != "notice"]
    for lk, (txt, pop, measures) in LINES_X.items():
        L += ["", f"## Line `{lk}`: {txt}; objects with a leave-one-out row only", ""]
        for m in measures:
            L += [f"Measure {m}:", "", S2.MD_HDR]
            for sk in STRATA_X:
                for f in FUNCS_BY_STRATUM_X[sk]:
                    c = S2._one(res["cells"], line=lk, stratum=sk, function=f, measure=m, kind="all")
                    if c is not None:
                        L.append(H.cell_md(f"{sk}, {f}", c))
            L.append("")
    L += ["## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6", "",
          "| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in res["paired"]:
        L.append(f"| {c['line']} | {c['measure']} | {c['stratum']} | {c['A']} - {c['B']} | {c['n']} | {c['n_fam']} | {H.fmt(c['median_ape_A'])} | {H.fmt(c['median_ape_B'])} | "
                 f"{H.fmt(c['diff_of_medians'], 2)} [{H.fmt(c['diff_of_medians_lo'], 2)}, {H.fmt(c['diff_of_medians_hi'], 2)}] | "
                 f"{H.fmt(c['median_of_diffs'], 2)} [{H.fmt(c['median_of_diffs_lo'], 2)}, {H.fmt(c['median_of_diffs_hi'], 2)}] | {c['word']} | {c['word_md']} |")
    L += ["", "## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source; L: source row of version 2's half-widths)", "",
          "| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |", "|---|---|---|---|---|---|---|---|---|"]
    for c in res["coverage"]:
        L.append(f"| {c['line']} | {c['quantity']} | {c['stratum']} | {c['function']} | {c['source']} | {c['n']} | {c['n_fam'] if c['n_fam'] >= S2.MIN_FAM else str(c['n_fam']) + ' (' + S2.NOT_ASSESSED + ')'} | "
                 f"{c['n_covered']} | {H.fmt(100 * c['share'])} % [{H.fmt(100 * c['ci_lo'])}, {H.fmt(100 * c['ci_hi'])}] |")
    L += ["", "## By shipped kind (primary lines, all objects with a leave-one-out row)", "", S2.MD_HDR.replace("stratum, function", "line, kind, function, measure")]
    for c in res["cells"]:
        if c["kind"] != "all":
            L.append(H.cell_md(f"{c['line']}, {c['kind']}, {c['function']}, {c['measure']}", c))
    L += ["", "## Per category (Q2x objects: mass-ok with a leave-one-out row; the density each function used, bias in percent)", "",
          "| category | family | status | n all | n mass-ok | n Q2x | n no row | d true | d S | d L | d F2 | bias S % | bias L % | bias F2 % | median APE S | L | F2 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in res["categories"]:
        L.append(f"| {c['category']} | {c['family']} | {c['status']} | {c['n_all']} | {c['n_mass_ok']} | {c['n_q2x']} | {c['n_no_loo_row']} | {H.fmt(c['d_true_gmean'], 3)} | {H.fmt(c['d_S_gmean'], 3)} | "
                 f"{H.fmt(c['d_L_gmean'], 3)} | {H.fmt(c['d_F2_gmean'], 3)} | {H.fmt(c['bias_S_pct'])} | {H.fmt(c['bias_L_pct'])} | {H.fmt(c['bias_F2_pct'])} | {H.fmt(c['median_ape_S'])} | "
                 f"{H.fmt(c['median_ape_L'])} | {H.fmt(c['median_ape_F2'])} |")
    L += ["", "## Objects without a leave-one-out row (priced by S; not in any Q2x cell)", "", "| id | category | status | mass-ok | reason | mass g | mass S | APE S % |", "|---|---|---|---|---|---|---|---|"]
    for d in res["no_loo"]:
        L.append(f"| {d['id']} | {d['category']} | {d['status']} | {d['mass_ok']} | {d['reason']} | {H.fmt(d['mass_g'])} | {H.fmt(d['mass_S'])} | {H.fmt(d['ape_mass_S'])} |")
    if res["left"]:
        L += ["", "## Left out (no sheet weight or no mesh volume)", "", "| id | category | reason |", "|---|---|---|"] + [f"| {d['id']} | {d['category']} | {d['reason']} |" for d in res["left"]]
    return "\n".join(L) + "\n"


def render_files_x(res, notice, info) -> dict:
    pre = {"notice": notice} if notice else {}
    return {"objects.csv": S2.csv_text(res["rows"], OBJECT_COLS_X, notice), "left_out.csv": S2.csv_text(res["left"], S2.LEFT_FIELDS, notice), "cells.csv": S2.csv_text(res["cells"], S2.CELL_FIELDS, notice),
            "paired.csv": S2.csv_text(res["paired"], S2.PAIRED_FIELDS, notice), "coverage.csv": S2.csv_text(res["coverage"], S2.COV_FIELDS, notice),
            "categories.csv": S2.csv_text(res["categories"], CAT_FIELDS_X, notice), "no_loo_row.csv": S2.csv_text(res["no_loo"], NO_LOO_FIELDS, notice),
            "train.csv": S2.csv_text(res["train"], TRAIN_FIELDS, notice),
            "endpoints.json": H.jdump({**pre, "endpoints": res["endpoints"], "expectations": res["expectations"], "counts": res["counts"]}),
            "tables.md": render_md_x(res, notice, info), "run.json": H.jdump({**pre, **info})}


def write_outputs_x(out, res, notice, info, once: bool) -> dict:
    """Everything is rendered in memory first; with `once` the run refuses when any output file already exists (the real mode runs once).  SHA256SUMS.txt is written last."""
    files = render_files_x(res, notice, info)
    assert set(files) == set(OUTPUT_FILES_X), "the rendered files are not the declared output files"
    out = Path(out)
    if once:
        present = outputs_present(out, OUTPUT_FILES_X)
        if present:
            raise S2.Refused(f"outputs already exist in {out} ({present[:3]}): the endpoint Q2x runs once")
    out.mkdir(parents=True, exist_ok=True)
    for n, text in files.items():
        (out / n).write_bytes(text.encode("utf-8"))
    sums = {n: H.sha256_file(out / n) for n in sorted(files)}
    (out / SUMS).write_text("".join(f"{h}  {n}\n" for n, h in sums.items()))
    return sums


# ---------------------------------------------------------------------------------------------------------------------------- loo-dry: the reproduction of the frozen files
RESID_LOO_COLS = ("dens_seen_dsh", "dens_seen_d", "seen_source", "seen_row_n", "r_mass_seen_dsh", "r_mass_seen_d", "r_kcal_e0_seen_dsh", "r_kcal_e0_seen_d", "r_kcal_e1_seen_dsh", "r_kcal_e1_seen_d")
RESID_OBJ_COLS = ("volume_ml", "mass_true_g", "kcal_true", "kcal100_e0", "kcal100_e1", "d_true", "d_s", "mass_ok", "mass_suspect", "category", "name", "family", "kind")
RESID_TEXT_COLS = frozenset({"seen_source", "category", "name", "family", "kind"})
RESID_NOT_REPRODUCED = ("dens_new", "r_mass_new", "r_kcal_e0_new", "r_kcal_e1_new")                  # the leave-one-FAMILY-out columns: not part of Q2x


def resid_mine(o, p) -> dict:
    """The columns of results/par_kcal/v2/resid_true_volume.csv that this module reproduces, from an object and its leave-one-out prices (residuals by par_kcal_v2.lr, as residual_records)."""
    kt = o["kcal"] if (math.isfinite(o["kcal"]) and o["kcal"] > 0) else None
    dsh, d = p["dsh"], p["d"]
    m = {"dens_seen_dsh": dsh["density_g_ml"], "dens_seen_d": d["density_g_ml"], "seen_source": dsh["density_source"], "seen_row_n": dsh["row_n"]}
    for tag, res in (("seen_dsh", dsh), ("seen_d", d)):
        m[f"r_mass_{tag}"], m[f"r_kcal_e0_{tag}"], m[f"r_kcal_e1_{tag}"] = V.lr(res["mass_g"], o["mass_g"]), V.lr(res["kcal_e0"], kt), V.lr(res["kcal_e1"], kt)
    m.update({"volume_ml": o["volume_ml"], "mass_true_g": o["mass_g"], "kcal_true": kt, "kcal100_e0": dsh["kcal100_e0"], "kcal100_e1": dsh["kcal100_e1"], "d_true": o["d_true"], "d_s": o["d_eff"],
              "mass_ok": o["mass_ok"], "mass_suspect": o["mass_suspect"], "category": o["category"], "name": o["name"], "family": o["family"], "kind": o["kind"]})
    return m


def repro_resid(scored, loo, frozen_rows, tol: float = TOL_RESID) -> dict:
    """Gate: the leave-one-out columns of the frozen residual file of version 2 (dens_seen_dsh, dens_seen_d, seen_source, seen_row_n and the six seen residuals) and its object-side columns are
    reproduced for every object at `tol`, scaled by max(1, |a|, |b|); blank on both sides is equal, a number against a blank is a mismatch; texts must be equal."""
    by = {r["id"]: r for r in frozen_rows}
    ids = {o["id"] for o in scored}
    worst, at, per_col, n_num, n_txt, bad = {"loo": 0.0, "object": 0.0}, {"loo": None, "object": None}, {}, 0, 0, []
    if ids != set(by):
        bad.append(f"the objects differ: {len(ids - set(by))} not in the frozen file, {len(set(by) - ids)} only in the frozen file")
    for o in sorted(scored, key=lambda o: str(o["id"])):
        fr = by.get(o["id"])
        if fr is None:
            continue
        mine = resid_mine(o, loo[o["id"]])
        for grp, cols in (("loo", RESID_LOO_COLS), ("object", RESID_OBJ_COLS)):
            for c in cols:
                a, b = mine[c], fr[c]
                if c in RESID_TEXT_COLS:
                    n_txt += 1
                    if str(a) != b:
                        bad.append(f"{o['id']}.{c}: {a!r} vs {b!r}")
                    continue
                x, y = _as_num(a), _as_num(b)
                if x is None or y is None:
                    if (x is None) != (y is None):
                        bad.append(f"{o['id']}.{c}: {a!r} vs {b!r}")
                    continue
                n_num += 1
                dd = scaled_diff(x, y)
                per_col[c] = max(per_col.get(c, 0.0), dd)
                if dd > worst[grp]:
                    worst[grp], at[grp] = dd, f"{o['id']}.{c}"
                if dd > tol:
                    bad.append(f"{o['id']}.{c}: {a!r} vs {b!r} (scaled difference {dd:.3g})")
    return {"pass": bool(not bad and worst["loo"] <= tol and worst["object"] <= tol), "tolerance": tol, "objects": len(ids), "numeric_values_compared": n_num, "text_values_compared": n_txt,
            "max_scaled_difference_loo_columns": worst["loo"], "largest_loo_difference_at": at["loo"], "max_scaled_difference_object_columns": worst["object"],
            "largest_object_difference_at": at["object"], "worst_by_column": dict(sorted(per_col.items())), "mismatches": bad[:10],
            "columns_loo": list(RESID_LOO_COLS), "columns_object": list(RESID_OBJ_COLS), "not_reproduced": list(RESID_NOT_REPRODUCED),
            "what": "the leave-one-object-out columns of results/par_kcal/v2/resid_true_volume.csv (and its object-side columns) reproduced by this module's own leave-one-out tables, every object; "
                    "the leave-one-family-out columns are not part of Q2x"}


def repro_table(mine: dict, frozen: dict, tol: float = TOL_TABLE) -> dict:
    """Gate: `build_table_v2` on the 243 objects with nothing excluded equals the frozen table of version 2 (rows, t2, s2 and the bookkeeping; not the `version` text) at `tol`, scaled."""
    bad, worst, at, n_num, n_txt = [], 0.0, None, 0, 0

    def num(label, a, b):
        nonlocal worst, at, n_num
        x, y = _as_num(a), _as_num(b)
        if x is None or y is None:
            if (x is None) != (y is None):
                bad.append(f"{label}: {a!r} vs {b!r}")
            return
        n_num += 1
        dd = scaled_diff(x, y)
        if dd > worst:
            worst, at = dd, label
        if dd > tol:
            bad.append(f"{label}: {a!r} vs {b!r} (scaled difference {dd:.3g})")

    def txt(label, a, b):
        nonlocal n_txt
        n_txt += 1
        if a != b:
            bad.append(f"{label}: {str(a)[:60]!r} vs {str(b)[:60]!r}")

    for k in ("estimator", "key_rule", "built_from"):
        txt(k, mine[k], frozen[k])
    for k in ("n_objects", "n_categories"):
        txt(k, int(mine[k]), int(frozen[k]))
    for k in ("object_ids", "excluded_ids"):
        txt(k, list(mine[k]), list(frozen[k]))
    for k in ("t2", "s2"):
        num(k, mine[k], frozen[k])
    km, kf = set(mine["rows"]), set(frozen["rows"])
    if km != kf:
        bad.append(f"the row keys differ: {sorted(km - kf)[:3]} only here, {sorted(kf - km)[:3]} only in the frozen table")
    for key in sorted(km & kf):
        a, b = mine["rows"][key], frozen["rows"][key]
        for k in ("category", "name"):
            txt(f"rows[{key}].{k}", a[k], b[k])
        txt(f"rows[{key}].n", int(a["n"]), int(b["n"]))
        for k in ("d_row", "d_s", "m", "w", "d_shrunk"):
            num(f"rows[{key}].{k}", a[k], b[k])
    return {"pass": bool(not bad and km == kf), "tolerance": tol, "max_scaled_difference": worst, "largest_difference_at": at, "rows_compared": len(km & kf), "rows_here": len(km), "rows_frozen": len(kf),
            "numeric_values_compared": n_num, "text_values_compared": n_txt, "mismatches": bad[:10], "not_compared": ["version"],
            "what": "par_kcal_v2.build_table_v2 on the 243 objects with nothing excluded against results/par_kcal/v2/table.json: every row (category, name, n, d_row, d_s, m, w, d_shrunk), t2, s2, "
                    "n_objects, n_categories, object_ids, excluded_ids, built_from, estimator, key_rule"}


def _extra_243(ctx, a243, ids102) -> dict:
    return {"ids243": {"source": S2._rel(ctx, ctx.resid_path), "file_sha256": a243["file_sha256"], "sha256_of_sorted_ids": a243["sha256_ids"], "counts_by_origin": a243["counts"],
                       "role": "the allow-list of the pool reader (version 2's universe)"},
            "forbidden_list": {"file": S2._rel(ctx, ctx.ids_path), "count": len(ids102), "role": "the 102 ids: a request that holds one is refused before the pool is opened"}}


def run_loo_dry(ctx, out: str = "") -> int:
    """`loo-dry`: Q2x with scored = training = the 243 objects of version 2's universe (the 102 ids are forbidden).  It must reproduce the frozen residual file and the frozen table of version 2
    (the two gates, tolerances 1e-9 and 1e-12 scaled); exit status 0 when the ledger, the leak probe and both reproductions pass.  Path test on development objects, not a result."""
    fz, ginfo = ctx.guards()
    a243 = load_ids243(ctx)
    ids_doc = S2.load_ids(ctx)
    ids102 = frozenset(ids_doc["ids"])
    if ids102 & set(a243["ids"]):
        raise S2.Refused("one of the 243 ids is among the 102 ids: the path test stops")
    pricers = ctx.pricers()
    objs, left = S2.assemble_objects(a243["ids"], a243["group_of"], ctx, forbidden=ids102)
    ledger = V.requested_ids()
    gd = ledger_gate(ledger, a243["ids"], ids102, "par_kcal_v2.read_pool_v2 with the 243 ids as allow-list, the 102 ids as forbidden list; its ledger requested_ids() is compared here")
    res = compute_x(objs, objs, left, pricers, fz, ctx.boot)
    g_resid = repro_resid(objs, res["loo"], V._read_csv(ctx.resid_path)[1])
    g_table = repro_table(V.build_table_v2(objs), P.load_table(ctx.table2_path, ctx.table2_sha_path))
    g_leak = leak_probe(objs, objs, fz)
    gates = {"g_ledger": gd, "g_leak": g_leak, "g_repro_resid": g_resid, "g_repro_table": g_table}
    info = S2._info(ctx, "loo-dry", ginfo, ids_doc, ledger, res, {**_extra_243(ctx, a243, ids102), "recipe": RECIPE_INFO, "gates_internal": gates})
    info["inputs_sha256"] = S2.input_hashes(ctx, extra=extra_inputs(ctx))
    outdir = Path(out) if out else Path(ctx.out_loo_dry)
    sums = write_outputs_x(outdir, res, NOTICE_243, info, once=False)
    ok = all(g["pass"] for g in gates.values())
    print(f"leave-one-out path test on the 243 development objects ({NOTICE_243}) written to {outdir}")
    print(f"ledger {gd['pass']}; leak probe {g_leak['pass']} ({g_leak['probes']} probes); residual file reproduced {g_resid['pass']} (largest scaled difference {g_resid['max_scaled_difference_loo_columns']:.3g} "
          f"in the leave-one-out columns, {g_resid['max_scaled_difference_object_columns']:.3g} in the object columns, tolerance {g_resid['tolerance']}); table reproduced {g_table['pass']} "
          f"(largest scaled difference {g_table['max_scaled_difference']:.3g}, tolerance {g_table['tolerance']})")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0 if ok else 1


# ---------------------------------------------------------------------------------------------------------------------------- loo-score: the REAL mode
def guards_real(ctx, commit: str, out: str = "") -> dict:
    """Every guard of the real mode, in the scorer's order, before any pool access: both freeze files and the pipeline, GO.txt, the id file of the 102, the 243 ids of the frozen residual file, no
    overlap, outputs absent in this mode's own directory, the commit (HEAD or an ancestor, holding and equal on COMMIT_PATHS_X: the scorer, both runners, the id list, this module and k9x_indep)."""
    fz, ginfo = ctx.guards()
    go = Path(ctx.go_path)
    if not go.is_file() or not go.read_text().strip():
        raise S2.Refused(f"{go} does not exist or is empty: the real scoring needs the owner's word, which the planner records in that file")
    ids_doc = S2.load_ids(ctx)
    a243 = load_ids243(ctx)
    if frozenset(ids_doc["ids"]) & set(a243["ids"]):
        raise S2.Refused("one of the 243 ids is among the 102 ids: the scoring stops")
    outdir = Path(out) if out else Path(ctx.out_loo)
    present = outputs_present(outdir, OUTPUT_FILES_X)
    if present:
        raise S2.Refused(f"outputs already exist in {outdir} ({present[:3]}): the endpoint Q2x runs once")
    cm = S2.check_commit(commit, ctx.root, ctx.git_runner, paths=ctx.commit_paths)
    return {"fz": fz, "ginfo": ginfo, "go": go, "ids_doc": ids_doc, "a243": a243, "outdir": outdir, "commit": cm}


def relabel_scored(objs, ids_doc) -> tuple:
    """(training objects, scored objects): the training objects keep the family label of the universe of all the objects (merge map of 0.3 over the categories present); the scored objects are
    copies with the family label of the id file (the 102 alone, as the scorer's rows have, so that bootstrap draws that depend on the sorted labels equal the scorer's).  The two labelings must
    induce the same partition of the scored objects (a bijection of labels): AssertionError otherwise."""
    by_id = {o["id"]: o for o in objs}
    scored = [dict(by_id[i], family=ids_doc["family"][i]) for i in ids_doc["ids"] if i in by_id]
    pairs = {(by_id[o["id"]]["family"], o["family"]) for o in scored}
    if not (len(pairs) == len({a for a, _ in pairs}) == len({b for _, b in pairs})):
        raise AssertionError("the family labels of the id file and of the universe of all the objects do not induce the same partition of the scored objects")
    return list(objs), scored


def run_loo_score(ctx, commit: str, out: str = "", a5_dir: str = "", preflight: bool = False) -> int:
    """REAL mode: Q2x on the 102 objects, training = the 243 and the 102 except the scored object.  Every refusal comes before the first pool access; `preflight` runs exactly those guards and
    stops (no pool access, nothing written).  The pool is read once, for exactly the 345 ids, and the reader's ledger must equal them."""
    g = guards_real(ctx, commit, out)
    if preflight:
        print(f"preflight: every guard of loo-score passed (freeze files and pipeline, GO.txt, id file, the 243 ids, outputs absent in {g['outdir']}, commit {g['commit']['commit'] or g['commit']['given']}); "
              "no pool record was read and nothing was written")
        return 0
    fz, ginfo, ids_doc, a243, outdir, cm = g["fz"], g["ginfo"], g["ids_doc"], g["a243"], g["outdir"], g["commit"]
    pricers = ctx.pricers()
    ids102 = list(ids_doc["ids"])
    ids345 = sorted(set(ids102) | set(a243["ids"]))
    group_of = {**a243["group_of"], **{i: "U102" for i in ids102}}
    objs, left = S2.assemble_objects(ids345, group_of, ctx)                         # the only pool access: ONE call, allow-list = exactly the 345 ids
    ledger = V.requested_ids()
    if ledger != frozenset(ids345):
        raise AssertionError("the ledger of the reader differs from the 345 ids")
    left243 = [d["id"] for d in left if d["id"] in set(a243["ids"])]
    if left243:
        raise AssertionError(f"{len(left243)} of the 243 development objects have no truth (first: {left243[0]}): the path test of version 2 had none")
    train, scored = relabel_scored(objs, ids_doc)
    left102 = [d for d in left if d["id"] in set(ids102)]
    res = compute_x(train, scored, left102, pricers, fz, ctx.boot)
    g_leak = leak_probe(train, scored, fz)
    gd = ledger_gate(ledger, ids345, (), "par_kcal_v2.read_pool_v2 with the 345 ids as allow-list; its ledger requested_ids() is compared here")
    a5 = Path(a5_dir) if a5_dir else Path(ctx.out_real)
    g_a5 = None
    if (a5 / "objects.csv").is_file():
        g_a5 = same_rows_gate(csv_rows_from_text(S2.csv_text(res["rows"], OBJECT_COLS_X, None)), S2.read_csv_rows(a5 / "objects.csv"),
                              "every column of the scorer's objects.csv of A5 equals its value in this run (the family label is skipped: it depends on the universe)")
        g_a5["a5_objects_csv_sha256"] = H.sha256_file(a5 / "objects.csv")
    gates = {"g_ledger": gd, "g_leak": g_leak, "g_a5_same_rows": g_a5}
    extra = {"commit": cm, "go_txt_sha256": H.sha256_file(g["go"]), **_extra_243(ctx, a243, frozenset(ids102)), "recipe": RECIPE_INFO,
             "ids345": {"count": len(ids345), "sha256_of_sorted_ids": V.ids_sha256(ids345), "role": "the allow-list of the one pool read: the 243 and the 102"},
             "families": {"training": "merge map of 0.3 over the categories present among the 345 objects", "scored_rows": "the family label of ids_102.json (the 102 alone); bijection checked"},
             "gates_internal": gates}
    info = S2._info(ctx, "loo-score", ginfo, ids_doc, ledger, res, extra)
    info["inputs_sha256"] = S2.input_hashes(ctx, extra=extra_inputs(ctx))
    sums = write_outputs_x(outdir, res, None, info, once=True)
    print(f"endpoint Q2x written to {outdir}; ledger {gd['pass']}, leak probe {g_leak['pass']}, A5 shared columns {None if g_a5 is None else g_a5['pass']}")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0 if (gd["pass"] and g_leak["pass"] and (g_a5 is None or g_a5["pass"])) else 1


# ============================================================================ the gates ============================================================================
def _py(*args, runner=subprocess.run, isolated: bool = False, cwd=None) -> tuple:
    """(exit status, stdout + stderr) of a python subprocess (a module with -m or a script path)."""
    cmd = [sys.executable] + (["-I"] if isolated else []) + [str(a) for a in args]
    r = runner(cmd, cwd=str(cwd or ROOT), capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def parse_indep(text: str) -> dict:
    m = re.search(r"(\d+) checks, (\d+) mismatches", text or "")
    return {"checks": int(m.group(1)), "mismatches": int(m.group(2))} if m else {"checks": None, "mismatches": None}


def change_csv_value(path, column: str, fn: Callable, row: int = 0) -> tuple:
    """Changes the value of `column` in the first data row (from `row` on) where it is not empty, in place; '#' notice lines are kept.  Returns (row index, old text, new text)."""
    lines = Path(path).read_text().splitlines(keepends=True)
    data = [i for i, ln in enumerate(lines) if not ln.startswith("#")]
    hdr = next(csv.reader([lines[data[0]]]))
    k = hdr.index(column)
    for j in range(row, len(data) - 1):
        i = data[1 + j]
        cells = next(csv.reader([lines[i]]))
        if cells[k] != "":
            old, new = cells[k], fn(cells[k])
            cells[k] = new
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerow(cells)
            lines[i] = buf.getvalue()
            Path(path).write_text("".join(lines))
            return j, old, new
    raise ValueError(f"{path}: no non-empty value in column {column}")


def gate_indep(outdir, script, root, scratch, edits, runner=subprocess.run) -> tuple:
    """Gate (b): the independent recomputation finds 0 mismatches in `outdir` and some in a copy of it in which one value of objects.csv and one count of cells.csv are changed (`edits`: (file,
    column, function)).  Returns (gate dict, clean output, tampered output)."""
    rc, txt = _py(script, "--dir", outdir, "--root", root, runner=runner, isolated=True)
    clean = {"exit_status": rc, **parse_indep(txt)}
    tam_dir = Path(scratch) / "tamper"
    if tam_dir.exists():
        shutil.rmtree(tam_dir)
    shutil.copytree(outdir, tam_dir, ignore=shutil.ignore_patterns("evidence", "gates.json"))
    changes = []
    for fname, col, fn in edits:
        j, old, new = change_csv_value(tam_dir / fname, col, fn)
        changes.append({"file": fname, "column": col, "row": j, "old": old, "new": new})
    rc2, txt2 = _py(script, "--dir", tam_dir, "--root", root, runner=runner, isolated=True)
    tam = {"exit_status": rc2, **parse_indep(txt2)}
    ok = bool(rc == 0 and clean["mismatches"] == 0 and (clean["checks"] or 0) > 0 and rc2 != 0 and (tam["mismatches"] or 0) > 0)
    return {"pass": ok, "script": str(Path(script).name), "clean": clean, "tampered_copy": tam, "changes_in_the_copy": changes}, txt, txt2


def gate_second_run(outdir, second_dir, cmd: list, files, runner=subprocess.run) -> dict:
    """Gate (c): a second run (a subprocess of this module's own command `cmd`, run into `second_dir` unless that already holds a SHA256SUMS.txt) must give the same bytes in every file."""
    second_dir = Path(second_dir)
    ran = None
    if not (second_dir / SUMS).is_file():
        rc, txt = _py("-m", "eval.par_kcal_heldout2x", *cmd, "--out", second_dir, runner=runner)
        ran = {"exit_status": rc, "tail": txt.strip().splitlines()[-1:] or []}
    if not (second_dir / SUMS).is_file():
        return {"pass": False, "second_run": ran, "what": "the second run wrote no SHA256SUMS.txt"}
    first, second = parse_sums(Path(outdir) / SUMS), parse_sums(second_dir / SUMS)
    same_bytes = {n: (Path(outdir) / n).read_bytes() == (second_dir / n).read_bytes() for n in sorted(first) if (second_dir / n).is_file() and (Path(outdir) / n).is_file()}
    return {"pass": bool(first == second and set(first) == set(files) and len(same_bytes) == len(first) and all(same_bytes.values())), "files_compared": len(first),
            "differing": sorted(n for n in first if first[n] != second.get(n)), "second_run": ran,
            "what": "a second run into another directory: sha256 of every output file (run.json included: it carries no clock) and the bytes equal"}


def gate_verify(runner=subprocess.run) -> tuple:
    """`par_kcal_heldout verify` (version 1, 17 files) and `par_kcal_v2 verify` (version 2, 13 files)."""
    rc1, t1 = _py("-m", "eval.par_kcal_heldout", "verify", runner=runner)
    rc2, t2 = _py("-m", "eval.par_kcal_v2", "verify", runner=runner)
    ok = bool(rc1 == 0 and rc2 == 0 and "FREEZE.json valid" in t1 and "FREEZE_V2.json OK" in t2)
    return {"pass": ok, "par_kcal_heldout_verify": t1.strip()[:300], "par_kcal_v2_verify": t2.strip()[:300]}, t1, t2


def _col(name):
    return lambda b: b[name]


def _s_kcal(e):
    """kcal of the shipped rule from a batch row: the E0 / E1 value per 100 g times the shipped mass / 100 (the batch output has no column for it)."""
    def f(b):
        k, m = b[f"kcal100_{e}"], b["shipped_mass_g"]
        return "" if (k == "" or m == "") else repr(float(k) * float(m) / 100.0)
    return f


def compare_batch(rows, batch_rows, numeric, strings=()) -> dict:
    """Every object row against the row of a batch output with the same id.  `numeric`: (label, getter on the batch row, object column), compared at TOL scaled by max(1, |a|, |b|), an empty text
    on both sides is equal; `strings`: the same for exact text."""
    by_id = {r["id"]: r for r in rows}
    worst, n, ns, bad, seen = 0.0, 0, 0, [], set()
    for b in batch_rows:
        r = by_id.get(b["id"])
        if r is None:
            bad.append(f"batch row {b['id']} is not an object")
            continue
        seen.add(b["id"])
        for label, get, ok in numeric:
            x, y = get(b), r[ok]
            if x == "" or y == "":
                if x != y:
                    bad.append(f"{b['id']}.{label}: {x!r} vs {y!r}")
                continue
            n += 1
            d = scaled_diff(x, y)
            worst = max(worst, d)
            if d > TOL:
                bad.append(f"{b['id']}.{label}: {x} vs {y}")
        for label, get, ok in strings:
            ns += 1
            if get(b) != r[ok]:
                bad.append(f"{b['id']}.{label}: {get(b)!r} vs {r[ok]!r}")
    return {"pass": bool(not bad and len(batch_rows) == len(rows) and seen == set(by_id)), "objects": len(rows), "batch_rows": len(batch_rows), "values_compared": n, "text_values_compared": ns,
            "max_scaled_difference": worst, "tolerance": TOL, "mismatches": bad[:10], "columns": [t[0] for t in numeric] + [t[0] for t in strings]}


NUMERIC_V2 = (("mass_g vs mass_F2", _col("mass_g"), "mass_F2"), ("kcal_e0 vs kcal_e0_F2", _col("kcal_e0"), "kcal_e0_F2"), ("kcal_e1 vs kcal_e1_F2", _col("kcal_e1"), "kcal_e1_F2"),
              ("density_g_ml vs d_F2", _col("density_g_ml"), "d_F2"), ("shipped_mass_g vs mass_S", _col("shipped_mass_g"), "mass_S"),
              ("kcal100_e0 x shipped_mass_g / 100 vs kcal_e0_S", _s_kcal("e0"), "kcal_e0_S"), ("kcal100_e1 x shipped_mass_g / 100 vs kcal_e1_S", _s_kcal("e1"), "kcal_e1_S"))
STRINGS_V2 = (("density_source vs src_F2", _col("density_source"), "src_F2"), ("resolve_step vs step_F2", _col("resolve_step"), "step_F2"), ("row_n vs row_n_F2", _col("row_n"), "row_n_F2"))
NUMERIC_V1 = (("mass_g vs mass_F1", _col("mass_g"), "mass_F1"), ("kcal_e0 vs kcal_e0_F1", _col("kcal_e0"), "kcal_e0_F1"), ("kcal_e1 vs kcal_e1_F1", _col("kcal_e1"), "kcal_e1_F1"),
              ("density_g_ml vs d_F1", _col("density_g_ml"), "d_F1"), ("shipped_mass_g vs mass_S", _col("shipped_mass_g"), "mass_S"),
              ("kcal100_e0 x shipped_mass_g / 100 vs kcal_e0_S", _s_kcal("e0"), "kcal_e0_S"), ("kcal100_e1 x shipped_mass_g / 100 vs kcal_e1_S", _s_kcal("e1"), "kcal_e1_S"))
STRINGS_V1 = (("density_source vs src_F1", _col("density_source"), "src_F1"), ("row_n vs row_n_F1", _col("row_n"), "row_n_F1"))


def gate_batch(rows, scratch, evidence, runner=subprocess.run) -> dict:
    """Gate (a): the batch commands of version 2 and version 1 (`par_kcal_v2 price-csv --version 2|1`) on the names and volumes of the objects; S, F1 and F2 of every object against them."""
    scratch, evidence = Path(scratch), Path(evidence)
    scratch.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    inp = scratch / "batch_in.csv"
    with open(inp, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "name", "volume_ml"])
        for r in rows:
            w.writerow([r["id"], r["name"], r["volume_ml"]])
    out, res = {}, {}
    for v in (2, 1):
        o = scratch / f"batch_out_v{v}.csv"
        rc, txt = _py("-m", "eval.par_kcal_v2", "price-csv", "--version", v, "--in", inp, "--out", o, runner=runner)
        res[v] = {"exit_status": rc, "log": txt.strip()[-300:]}
        out[v] = S2.read_csv_rows(o) if rc == 0 and o.is_file() else []
        if o.is_file():
            shutil.copyfile(o, evidence / o.name)
    shutil.copyfile(inp, evidence / inp.name)
    g2 = compare_batch(rows, out[2], NUMERIC_V2, STRINGS_V2)
    g1 = compare_batch(rows, out[1], NUMERIC_V1, STRINGS_V1)
    return {"pass": bool(g2["pass"] and g1["pass"] and res[2]["exit_status"] == 0 and res[1]["exit_status"] == 0), "version_2": g2, "version_1": g1, "commands": res,
            "what": "S, F1 and F2 (mass, kcal E0 and E1, density, source, step, row count) of every object against the batch command of the two versions on the same name and volume"}


def status_table(rows, cells, paired, cov, pair_strata=None, strata=None) -> dict:
    """Gate (e): objects, categories, families and cells per row status.  Every status that occurs must have cells and coverage rows (and paired rows for the strata of `pair_strata`,
    default par_kcal_heldout2.PAIRS: R12 and R2); R0 has no paired rows in the scorer by design (every function is S there); R1 has no stratum at all and must not occur."""
    pair_strata = S2.PAIRS if pair_strata is None else pair_strata
    strata = S2.STRATA if strata is None else strata
    out, problems = {}, []
    for s in S2.STATUSES:
        sel = [r for r in rows if r["status"] == s]
        out[s] = {"objects": len(sel), "categories": len({r["category"] for r in sel}), "families": len({r["family"] for r in sel}), "mass_ok_objects": sum(1 for r in sel if r["mass_ok"] == "1"),
                  "cells_rows": sum(1 for c in cells if c["stratum"] == s), "coverage_rows": sum(1 for c in cov if c["stratum"] == s), "paired_rows": sum(1 for c in paired if c["stratum"] == s)}
        if sel and s in pair_strata and out[s]["paired_rows"] == 0:
            problems.append(f"{s}: no paired rows")
        if sel and s in strata and (out[s]["cells_rows"] == 0 or out[s]["coverage_rows"] == 0):
            problems.append(f"{s}: no cells or no coverage rows")
        if sel and s not in strata:
            problems.append(f"{s} occurs but has no stratum")
    return {"pass": not problems, "by_status": out, "problems": problems,
            "note": "a status that occurs has cells and coverage rows (and paired rows where the scorer pairs it); R0 has no rows in the scorer's paired.csv by design (every function is S there): not a failure; "
                    "a status that does not occur has no cells"}


def same_rows_gate(rows_a, rows_b, label: str, skip=("family",)) -> dict:
    """Every object of `rows_b` (a committed run) is in `rows_a` with equal text in every column of `rows_b` except those of `skip` (the family LABEL depends on the categories present in
    the universe: the partition of the objects into families does not)."""
    by = {r["id"]: r for r in rows_a}
    bad, n = [], 0
    for r in rows_b:
        a = by.get(r["id"])
        if a is None:
            bad.append(f"{r['id']} missing")
            continue
        for k, v in r.items():
            if k not in skip:
                n += 1
                if a.get(k) != v:
                    bad.append(f"{r['id']}.{k}: {a.get(k)!r} vs {v!r}")
    return {"pass": not bad, "objects_compared": len(rows_b), "values_compared": n, "columns_skipped": list(skip), "mismatches": bad[:10], "what": label}


def gates_dry243(a, ctx) -> int:
    d = Path(a.dir) if a.dir else Path(ctx.out_dry243)
    scratch = Path(a.scratch) if a.scratch else Path(tempfile.mkdtemp(prefix="k9x_gates_"))
    scratch.mkdir(parents=True, exist_ok=True)
    second = Path(a.second_dir) if a.second_dir else scratch / "second_dry243"
    ev = d / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "NOTICE.txt").write_text(NOTICE_243 + "\n")                                                    # the evidence files are plain logs and csvs: the notice marks the directory as a whole
    run = json.loads((d / "run.json").read_text())
    rows = S2.read_csv_rows(d / "objects.csv")
    cells, paired, cov = (S2.read_csv_rows(d / n) for n in ("cells.csv", "paired.csv", "coverage.csv"))
    g = {"notice": NOTICE_243, "mode": "dry243"}
    g["g_a"] = gate_batch(rows, scratch, ev, ctx.runner)
    g["g_b"], t_clean, t_tam = gate_indep(d, Path(ctx.root) / INDEP_REL, ctx.root, scratch, [("objects.csv", "mass_F2", lambda x: repr(float(x) * 1.01)), ("cells.csv", "n", lambda x: str(int(x) + 1))],
                                          ctx.runner)
    (ev / "indep.txt").write_text(t_clean)
    (ev / "indep_tamper.txt").write_text(t_tam)
    g["g_c"] = gate_second_run(d, second, ["dry243"], S2.OUTPUT_FILES, ctx.runner)
    if (second / SUMS).is_file():
        shutil.copyfile(second / SUMS, ev / "second_run_SHA256SUMS.txt")
    g["g_d"] = run["gates_internal"]["g_d"]
    g["g_e"] = status_table(rows, cells, paired, cov)
    g["verify"], t1, t2 = gate_verify(ctx.runner)
    (ev / "verify_v1.txt").write_text(t1)
    (ev / "verify_v2.txt").write_text(t2)
    c59 = Path(ctx.committed_dir).parent / "heldout2" / "dryrun" / "objects.csv" if ctx.committed_dir else None
    if c59 is not None and c59.is_file():
        g["extra_the_59_stand_ins"] = same_rows_gate(rows, S2.read_csv_rows(c59), "the rows of the 59 stand-ins of the committed dry run (dryrun/objects.csv) equal their rows in this run, column by column")
    keys = ("g_a", "g_b", "g_c", "g_d", "g_e", "verify") + (("extra_the_59_stand_ins",) if "extra_the_59_stand_ins" in g else ())
    g["all_pass"] = bool(all(g[k]["pass"] for k in keys))
    (d / "gates.json").write_bytes(H.jdump(g).encode("utf-8"))
    print(json.dumps({k: g[k]["pass"] for k in keys}), "all_pass", g["all_pass"])
    return 0 if g["all_pass"] else 1


def gates_loo_dry(a, ctx) -> int:
    """The gates of `loo-dry`: the two reproductions (read from run.json: they need the in-memory values), the ledger, the leak probe, the independent recomputation k9x_indep.py (clean, and a copy in
    which one value of objects.csv and one count of cells.csv are changed), a second run, the status table, the scorer's columns against the path test of the scorer (dryrun243) and both verifies."""
    d = Path(a.dir) if a.dir else Path(ctx.out_loo_dry)
    scratch = Path(a.scratch) if a.scratch else Path(tempfile.mkdtemp(prefix="k9x_gates_"))
    scratch.mkdir(parents=True, exist_ok=True)
    second = Path(a.second_dir) if a.second_dir else scratch / "second_loo_dry"
    ev = d / "evidence"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "NOTICE.txt").write_text(NOTICE_243 + "\n")
    run = json.loads((d / "run.json").read_text())
    rows = S2.read_csv_rows(d / "objects.csv")
    cells, paired, cov = (S2.read_csv_rows(d / n) for n in ("cells.csv", "paired.csv", "coverage.csv"))
    gi = run["gates_internal"]
    g = {"notice": NOTICE_243, "mode": "loo-dry", "g_repro_resid": gi["g_repro_resid"], "g_repro_table": gi["g_repro_table"], "g_ledger": gi["g_ledger"], "g_leak": gi["g_leak"]}
    g["g_indep"], t_clean, t_tam = gate_indep(d, Path(ctx.root) / INDEPX_REL, ctx.root, scratch, [("objects.csv", "mass_L", lambda x: repr(float(x) * 1.01)), ("cells.csv", "n", lambda x: str(int(x) + 1))],
                                              ctx.runner)
    (ev / "indep.txt").write_text(t_clean)
    (ev / "indep_tamper.txt").write_text(t_tam)
    g["g_second_run"] = gate_second_run(d, second, ["loo-dry"], OUTPUT_FILES_X, ctx.runner)
    if (second / SUMS).is_file():
        shutil.copyfile(second / SUMS, ev / "second_run_SHA256SUMS.txt")
    g["g_status"] = status_table([r for r in rows if r["loo_row"] == "1"], cells, paired, cov, pair_strata=PAIRS_X, strata=STRATA_X)
    g["g_status"]["scope"] = "the objects with a leave-one-out row (cells exist only for them); the others are listed in no_loo_row.csv and counted by status in objects_without_loo_row_by_status"
    g["g_status"]["objects_without_loo_row_by_status"] = dict(sorted(Counter(r["status"] for r in rows if r["loo_row"] == "0").items()))
    dry = Path(ctx.out_dry243) / "objects.csv"
    if dry.is_file():
        g["g_same_rows_dryrun243"] = same_rows_gate(rows, S2.read_csv_rows(dry), "every column of the scorer's objects.csv of the path test dryrun243 equals its value in this run, family label included "
                                                    "(both runs use the universe of the 243)", skip=())
    g["verify"], t1, t2 = gate_verify(ctx.runner)
    (ev / "verify_v1.txt").write_text(t1)
    (ev / "verify_v2.txt").write_text(t2)
    keys = ("g_repro_resid", "g_repro_table", "g_ledger", "g_leak", "g_indep", "g_second_run", "g_status", "verify") + (("g_same_rows_dryrun243",) if "g_same_rows_dryrun243" in g else ())
    g["all_pass"] = bool(all(g[k]["pass"] for k in keys))
    (d / "gates.json").write_bytes(H.jdump(g).encode("utf-8"))
    print(json.dumps({k: g[k]["pass"] for k in keys}), "all_pass", g["all_pass"])
    return 0 if g["all_pass"] else 1


# ============================================================================ command line ========================================================================
def _q2x_command(fn) -> int:
    """The two Q2x commands: a ValueError of the table builder (a category with two names, two categories with one key, duplicate ids) stops the run BEFORE any output is written, so it can be repeated
    once the planner has decided what to do."""
    try:
        return fn()
    except ValueError as e:
        print(f"stopped: {e}; no output written", file=sys.stderr)
        return 1


def main(argv=None, ctx=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dry243", help="the scorer's code path on the 243 objects of version 2's universe (path test, not a result)")
    d.add_argument("--out", default="")
    d.add_argument("--boot", type=int, default=S2.B_BOOT)
    ld = sub.add_parser("loo-dry", help="the leave-one-object-out endpoint Q2x on the 243 development objects (path test, not a result): reproduces the frozen residual file and table of version 2")
    ld.add_argument("--out", default="")
    ld.add_argument("--boot", type=int, default=S2.B_BOOT)
    ls = sub.add_parser("loo-score", help="REAL mode: the endpoint Q2x on the 102 held-out objects (needs GO.txt; runs once)")
    ls.add_argument("--commit", required=True, help="the commit that holds the scorer, both runners, the id list, this module and k9x_indep.py (logged in COORDINATION.md)")
    ls.add_argument("--out", default="")
    ls.add_argument("--a5-dir", default="", help="the directory of the scorer's objects.csv of A5, whose shared columns are compared (default: results/par_kcal/heldout2)")
    ls.add_argument("--preflight", action="store_true", help="run exactly the guards, read no pool record, write nothing")
    g = sub.add_parser("gates", help="the gates of a dry mode")
    g.add_argument("--mode", choices=("dry243", "loo-dry"), required=True)
    g.add_argument("--dir", default="")
    g.add_argument("--second-dir", default="")
    g.add_argument("--scratch", default="")
    a = ap.parse_args(argv)
    ctx = ctx or CtxX()
    try:
        if a.cmd == "dry243":
            ctx.boot = a.boot
            return run_dry243(ctx, a.out)
        if a.cmd == "loo-dry":
            ctx.boot = a.boot
            return _q2x_command(lambda: run_loo_dry(ctx, a.out))
        if a.cmd == "loo-score":
            return _q2x_command(lambda: run_loo_score(ctx, a.commit, a.out, a.a5_dir, a.preflight))
        return gates_dry243(a, ctx) if a.mode == "dry243" else gates_loo_dry(a, ctx)
    except (S2.Refused, H.FreezeError, PermissionError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
