"""PAR/kcal stage K9a: the scorer of ONE scoring of the frozen versions 1 and 2 on the 102 held-out pool meshes that this track has never read
(docs/KCAL_STAGE.md amendment A5).  Written and proved on development stand-ins; the real mode has NOT been run when this file is committed.

What it scores.  Each object of U102 (the ids of results/par_kcal/heldout2/ids_102.json) at its TRUE volume (mesh volume) and TRUE name (the pool's category name) by
  S  = the shipped rule fed with the true volume through the carve convention (par_kcal_price.price, mode s),
  F1 = version 1 (par_kcal_price.price, mode dsh, table of the version-1 freeze),
  F2 = version 2 (par_kcal_v2.price_v2, mode dsh, steps (a) and (b), no alias map, table of the version-2 freeze),
against the sheet weight (mass) and the sheet kcal (kcal = mass x the E0 value per 100 g, primary, and the E1 value, secondary).  Row status from the name alone:
R12 (a row in F1 and in F2), R2 (a row in F2 only), R0 (no row: every function is S).  Populations (A4 item 3): mass lines on the mass-ok objects (no cat_density flag, primary),
on all weighed objects, and on the objects without mass_suspect (the definition of section 5, for comparison); kcal lines on the objects without mass_suspect (primary) and on all.
Primary endpoints Q1 (SEEN FOOD, version 2), Q2 (SEEN FOOD, version 1), Q3 (coverage of the 80 % mass range), then the descriptive lines of A5 item 5.  Intervals: 95 % percentile
bootstrap over whole families, 10000 resamples, seed 20261205 (the functions of par_kcal_heldout: imported, not copied).  Words by the rule of 0.6 (par_kcal_e100.word).

Guards (exit status 2 for every refusal; no pool record is read before the last of them has passed).
  1. FREEZE.json (version 1, 17 files) and FREEZE_V2.json (version 2, 13 files) are validated first; a differing hashed file stops everything; so does a changed pipeline fingerprint.
  2. REAL mode (`score`) needs results/par_kcal/heldout2/GO.txt (the planner writes it with the owner's words and the time; it is never created by a worker or by this code),
     the sha256 of ids_102.json must equal IDS_SHA256 below, and a run refuses to start when any of its output files already exists (it runs once).  `--commit HASH` is recorded
     and must be HEAD or an ancestor of HEAD, and the scorer, the runner and the id list of the working tree must be those of that commit.
  3. The pool index is read only through `par_kcal_v2.read_pool_v2` (the allow-list reader of version 2, which also records every id it was asked for in `requested_ids()`),
     called with the ids of the list and an allow-list equal to that list; after the read the ledger must equal the list.
  4. DRY-RUN mode (`dry-run`): the SAME code path with the 59 objects of heldout_ids.json in the place of the 102; the reader refuses any id of the 102 (forbidden list) before it
     opens the pool, and the run records that the ledger of the reader holds none of them.  Every file of a dry run says "path test on stand-ins, not a result".

Outputs (directory results/par_kcal/heldout2/ for `score`, .../dryrun/ for `dry-run`; deterministic: sorted rows, 12 significant digits, no clock; a second run is byte-identical):
objects.csv left_out.csv cells.csv paired.csv coverage.csv categories.csv endpoints.json tables.md run.json SHA256SUMS.txt.

Command line (from the checkout root, PYTHONPATH = root and root/pipeline; scripts/par_kcal_heldout2.sh does all of this):
  python -m eval.par_kcal_heldout2 verify
  python -m eval.par_kcal_heldout2 score --commit HASH [--out DIR]          (real; needs GO.txt)
  python -m eval.par_kcal_heldout2 dry-run [--out DIR] [--boot B]
  python -m eval.par_kcal_heldout2 batch-input --dryrun-dir DIR --out CSV     (name, volume_ml of the objects of a dry run, for the batch command of version 2)
  python -m eval.par_kcal_heldout2 gates --dryrun-dir DIR --second-dir DIR2 --batch-v2 CSV --batch-v1 CSV --verify-v2-log F --verify-v1-log F [--out F]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

import numpy as np

from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

ROOT = T.ROOT
RES = T.RES
OUT_DIR = RES / "heldout2"
IDS_JSON = OUT_DIR / "ids_102.json"
GO_TXT = OUT_DIR / "GO.txt"
OUT_DRY = OUT_DIR / "dryrun"
IDS_SHA256 = "3fabaf7d02d92a3bde2a318a4531a4c1679b1fdd8c7decb761f7a4c9886c9361"      # sha256 of the FILE ids_102.json (the real mode refuses any other file)
IDS_COUNT = 102
COMMIT_PATHS = ("pipeline/eval/par_kcal_heldout2.py", "scripts/par_kcal_heldout2.sh", "results/par_kcal/heldout2/ids_102.json")
SEED, B_BOOT, MIN_FAM = T.SEED, T.B_BOOT, H.MIN_FAM
NOT_ASSESSED = H.NOT_ASSESSED
NOTICE_DRY = "path test on stand-ins, not a result"
FUNCS = ("S", "F1", "F2")
STATUSES = ("R12", "R2", "R0", "R1")
OUTPUT_FILES = ("objects.csv", "left_out.csv", "cells.csv", "paired.csv", "coverage.csv", "categories.csv", "endpoints.json", "tables.md", "run.json")
SUMS = "SHA256SUMS.txt"
PLANNER_EXPECTATION = ("Counts: most of the 102 objects belong to categories that have a row (R12 or R2); the planner does not know the split. Q1: F2 between 5 and 9 %, S on the "
                       "same objects between 9 and 14 %, the paired difference BETTER if at least 12 families are in the cell. Q2: F1 between 5 and 9 %, BETTER against S. Q3: "
                       "between 68 and 82 % for F2. NEW FOOD by S: between 8 and 14 % if the cell has at least 10 objects. (A5 item 6, written before any value was read)")

# population key -> (text, predicate on an object row)
POPULATIONS = {
    "mass_ok": ("mass-ok objects (no cat_density flag)", lambda r: r["mass_ok"] == 1),
    "all_weighed": ("all weighed objects", lambda r: True),
    "no_mass_suspect": ("objects without mass_suspect", lambda r: r["mass_suspect"] == 0),
    "flag_cat_density": ("objects with the cat_density flag", lambda r: r["cat_density"] == 1),
    "flag_mass_suspect": ("objects with mass_suspect", lambda r: r["mass_suspect"] == 1),
}
# line key -> (text, population, measures)
LINES = {
    "mass_primary": ("mass, mass-ok objects (primary line)", "mass_ok", ("mass",)),
    "mass_all": ("mass, all weighed objects (second line)", "all_weighed", ("mass",)),
    "mass_v1def": ("mass, objects without mass_suspect (the definition of section 5, for comparison)", "no_mass_suspect", ("mass",)),
    "mass_flagged": ("mass, objects with the cat_density flag", "flag_cat_density", ("mass",)),
    "kcal_primary": ("kcal, objects without mass_suspect (primary line)", "no_mass_suspect", ("kcal_e0", "kcal_e1")),
    "kcal_all": ("kcal, all weighed objects (second line)", "all_weighed", ("kcal_e0", "kcal_e1")),
    "kcal_flagged": ("kcal, objects with mass_suspect", "flag_mass_suspect", ("kcal_e0", "kcal_e1")),
}
# stratum key -> (text, predicate on an object row)
STRATA = {
    "all": ("all objects", lambda r: True),
    "seen": ("SEEN FOOD: the name has a row in version 2 (R12 and R2)", lambda r: r["status"] in ("R12", "R2")),
    "R12": ("R12: a row in version 1 and in version 2", lambda r: r["status"] == "R12"),
    "R2": ("R2: a row in version 2 only (a category that version 2 added)", lambda r: r["status"] == "R2"),
    "R0": ("R0, NEW FOOD: no row in either version (every function is S)", lambda r: r["status"] == "R0"),
}
FUNCS_BY_STRATUM = {"all": FUNCS, "seen": FUNCS, "R12": FUNCS, "R2": ("S", "F2"), "R0": ("S",)}      # where F1 is S (R2, R0) or F2 is S (R0) the lines would repeat S
PAIRS = {"all": (("F2", "S"), ("F1", "S"), ("F2", "F1")), "seen": (("F2", "S"), ("F1", "S"), ("F2", "F1")),
         "R12": (("F2", "S"), ("F1", "S"), ("F2", "F1")), "R2": (("F2", "S"),)}                  # pairs (A minus B) that can differ in the stratum
MEASURE = {"mass": ("mass_{f}", "mass_g"), "kcal_e0": ("kcal_e0_{f}", "kcal"), "kcal_e1": ("kcal_e1_{f}", "kcal")}      # prediction column template, truth column

OBJECT_COLS = (["id", "group", "category", "name", "family", "audit_flags", "cat_density", "mass_suspect", "mass_ok", "status", "volume_ml", "mass_g", "kcal", "kcal100_own",
                "d_true", "kind", "kcal100_e0", "kcal100_e1"]
               + [f"{x}_{f}" for f in FUNCS for x in ("d", "src", "mass", "kcal_e0", "kcal_e1", "ape_mass", "sgn_mass", "ape_kcal_e0", "sgn_kcal_e0", "ape_kcal_e1", "sgn_kcal_e1")]
               + [f"{x}_{f}" for f in ("F1", "F2") for x in ("row_n", "h_mass", "cov_mass", "h_kcal_e0", "cov_kcal_e0", "h_kcal_e1", "cov_kcal_e1")] + ["step_F2"])
CELL_FIELDS = ["line", "population", "stratum", "function", "measure", "kind"] + H.CELL_COLS
PAIRED_FIELDS = ["line", "population", "stratum", "measure", "A", "B", "n", "n_fam", "n_fam_draw", "assessed", "median_ape_A", "median_ape_B", "diff_of_medians",
                 "diff_of_medians_lo", "diff_of_medians_hi", "median_of_diffs", "median_of_diffs_lo", "median_of_diffs_hi", "rule_word", "word", "word_md", "n_same_value"]
COV_FIELDS = ["line", "population", "stratum", "function", "quantity", "source", "h", "n", "n_fam", "assessed", "n_covered", "share", "ci_lo", "ci_hi", "nominal_in_ci"]
CAT_FIELDS = ["category", "family", "status", "n_all", "n_mass_ok", "n_cat_density", "d_true_gmean", "d_S_gmean", "d_F1_gmean", "d_F2_gmean", "bias_S_pct", "bias_F1_pct",
              "bias_F2_pct", "median_ape_S", "median_ape_F1", "median_ape_F2"]
LEFT_FIELDS = ["id", "category", "family", "reason"]


class Refused(RuntimeError):
    """The scorer refuses to run (exit status 2)."""


# ============================================================================ the id list =========================================================================
def build_ids_text(split_path=None, heldout_path=None, expected: int = IDS_COUNT) -> str:
    """The text of ids_102.json from METADATA ONLY: the mesh entries of SPLIT_v2.json with split 'test' (id, category, split label; nothing else of a mesh entry is indexed) minus every
    id listed in heldout_ids.json; families by par_kcal_truth.family_map.  Raises ValueError when the count is not `expected`."""
    split_bytes, held_bytes = Path(split_path or T.SPLIT_V2).read_bytes(), Path(heldout_path or H.HELDOUT_IDS).read_bytes()
    sp, ho = json.loads(split_bytes), json.loads(held_bytes)
    listed = {str(e["id"]) for k in ("G1", "G2", "G3", "OL") for e in ho[k]}
    test = [(str(m["id"]), m["category"]) for m in sp["meshes"] if m["split"] == "test"]
    rest = sorted(((i, c) for i, c in test if i not in listed), key=lambda t: t[0])
    if len(rest) != expected or len({i for i, _ in rest}) != expected:
        raise ValueError(f"the count is {len(rest)}, not {expected}")
    fam = T.family_map({c for _, c in rest}, sp["families"])
    doc = {
        "what": "ids of the 102 held-out pool meshes of SPLIT_v2.json that are not listed in heldout_ids.json (docs/KCAL_STAGE.md amendment A5 item 1); one scoring of the frozen versions 1 and 2",
        "metadata_only": "ids, categories, split labels and families only; no weight, kcal, volume, density, audit flag, mesh or image of any of these objects was read when this list was made",
        "rule": "mesh entries of results/poolwide/v2/SPLIT_v2.json with split == 'test', minus every id listed in results/par_kcal/frozen/heldout_ids.json (G1, G2, G3, OL); "
                "family = par_kcal_truth.family_map over the categories of this list with the merge groups of SPLIT_v2.json",
        "split_file_sha256": hashlib.sha256(split_bytes).hexdigest(),
        "heldout_ids_file_sha256": hashlib.sha256(held_bytes).hexdigest(),
        "n_test_meshes_in_split_file": len(test),
        "n_excluded_as_listed_in_heldout_ids": len(test) - len(rest),
        "count": len(rest),
        "ids_sha256": V.ids_sha256([i for i, _ in rest]),
        "objects": [{"id": i, "category": c, "family": fam[c], "split": "test"} for i, c in rest],
    }
    return json.dumps(doc, indent=1) + "\n"


def load_ids(ctx, check_overlap: bool = True) -> dict:
    """The verified id list: the file must have the sha256 written in the code (`ctx.ids_sha256`), `ctx.ids_count` distinct ids, none of them listed in heldout_ids.json."""
    p = Path(ctx.ids_path)
    if not p.is_file():
        raise Refused(f"{p} is missing")
    got = H.sha256_file(p)
    if got != ctx.ids_sha256:
        raise Refused(f"the id file {p.name} has sha256 {got}, the code expects {ctx.ids_sha256}: the list is not the one that was declared")
    doc = json.loads(p.read_text())
    objs = doc["objects"]
    ids = [str(o["id"]) for o in objs]
    if len(ids) != ctx.ids_count or len(set(ids)) != ctx.ids_count:
        raise Refused(f"the id file holds {len(ids)} ids ({len(set(ids))} distinct), expected {ctx.ids_count}")
    if check_overlap:
        ho = H.load_heldout_ids(ctx.heldout_path)
        listed = {str(e["id"]) for k in ("G1", "G2", "G3", "OL") for e in ho[k]}
        both = sorted(set(ids) & listed)
        if both:
            raise Refused(f"{len(both)} id(s) of the list are also in heldout_ids.json (first: {both[0]}): the two populations must be disjoint")
    return {"ids": sorted(ids), "family": {str(o["id"]): o["family"] for o in objs}, "category": {str(o["id"]): o["category"] for o in objs}, "sha256": got}


# ============================================================================ context, guards =====================================================================
def default_guards():
    """Both freeze files and the frozen pipeline, validated: (ValidatedFreeze of version 1, record).  Raises par_kcal_heldout.FreezeError."""
    fz = H.validate_freeze()
    v2 = V.verify_v2()
    pipe = H.verify_pipeline(fz.record)
    return fz, {"freeze_v1": {"file": H.FREEZE_REL, "sha256": fz.sha256, "files_validated": fz.n_files},
                "freeze_v2": {"file": "results/par_kcal/v2/FREEZE_V2.json", **v2}, "pipeline_check": pipe}


class Pricers:
    """S, F1 and F2 as frozen, at a given volume and name (the TEST-name guard must have been lifted by the caller, `par_kcal_heldout.heldout_guards_lifted`)."""

    def __init__(self, table1, hw1, table2, hw2):
        self.table1, self.hw1, self.table2, self.hw2 = table1, hw1, table2, hw2

    def price(self, name, volume_ml) -> dict:
        return {"S": P.price(name, volume_ml, self.table1, mode="s"), "F1": P.price(name, volume_ml, self.table1, mode="dsh"),
                "F2": V.price_v2(name, volume_ml, self.table2, aliases=None, mode="dsh")}


def default_pricers() -> Pricers:
    from eval import par_kcal_rows as R
    R.hermetic(None)                                         # no LLM endpoint, no cached answer can reach the kcal fallback (as in the batch command)
    return Pricers(json.loads(H.TABLE_JSON.read_text()), json.loads(H.HALFWIDTHS_JSON.read_text()),
                   P.load_table(V.V2_TABLE_JSON, V.V2_TABLE_SHA), json.loads(V.V2_HALFWIDTHS_JSON.read_text()))


@dataclass
class Ctx:
    root: Path = ROOT
    pool_path: Path = T.POOL_INDEX
    split_path: Path = T.SPLIT_V2
    heldout_path: Path = H.HELDOUT_IDS
    ids_path: Path = IDS_JSON
    ids_sha256: str = IDS_SHA256
    ids_count: int = IDS_COUNT
    go_path: Path = GO_TXT
    out_real: Path = OUT_DIR
    out_dry: Path = OUT_DRY
    committed_dir: Optional[Path] = RES / "heldout"          # the committed outputs of the one scoring of version 1 (gate g1 of the dry run)
    boot: int = B_BOOT
    guards: Optional[Callable] = None
    pricers: Optional[Callable] = None
    git_runner: Callable = subprocess.run

    def __post_init__(self):
        self.guards = self.guards or default_guards
        self.pricers = self.pricers or default_pricers


def check_commit(given: str, root, runner=subprocess.run, paths=COMMIT_PATHS) -> dict:
    """`--commit`: the commit that holds the scorer, the runner, the id list and the document.  In a git checkout it must be HEAD or an ancestor of HEAD, hold every path of `paths`,
    and the working tree must equal it on those paths.  Outside a git checkout it is only recorded."""
    g = (given or "").strip().lower()
    if len(g) < 7 or any(c not in "0123456789abcdef" for c in g):
        raise Refused(f"--commit must be a git commit hash (at least 7 hex digits), got {given!r}")
    root = Path(root)
    if not (root / ".git").exists():
        return {"given": g, "git_checkout": False, "commit": None}

    def git(*args):
        return runner(["git", *args], cwd=str(root), capture_output=True, text=True, timeout=60)

    r = git("rev-parse", "--verify", "--quiet", g + "^{commit}")
    if r.returncode != 0 or not r.stdout.strip():
        raise Refused(f"--commit {g} is not a commit of this checkout")
    full = r.stdout.strip()
    if git("merge-base", "--is-ancestor", full, "HEAD").returncode != 0:
        raise Refused(f"--commit {full} is not HEAD or an ancestor of HEAD")
    tree = git("ls-tree", "-r", "--name-only", full, "--", *paths)
    missing = [p for p in paths if p not in tree.stdout.split()]
    if tree.returncode != 0 or missing:
        raise Refused(f"commit {full} does not hold: {missing}")
    if git("diff", "--quiet", full, "--", *paths).returncode != 0:
        raise Refused(f"the working tree differs from commit {full} on {list(paths)}")
    return {"given": g, "git_checkout": True, "commit": full}


# ============================================================================ truth, objects, rows ================================================================
def _reason(o) -> str:
    bad = []
    if not (math.isfinite(o["mass_g"]) and o["mass_g"] > 0):
        bad.append("no_weight")
    if not (math.isfinite(o["volume_ml"]) and o["volume_ml"] > 0):
        bad.append("no_volume")
    return "+".join(bad) or "no_truth"


def assemble_objects(ids, group_of, ctx, forbidden=()):
    """Truth of exactly `ids` through the allow-list reader of version 2 (`par_kcal_v2.read_pool_v2`; allow-list = `ids`), then the objects by the helpers of the earlier stages
    (par_kcal_heldout.build_objects).  `forbidden` ids are refused before the pool is opened.  Returns (objects with truth, left-out list)."""
    allowed = frozenset(str(i) for i in ids)
    bad = sorted(allowed & {str(i) for i in forbidden})
    if bad:
        raise PermissionError(f"{len(bad)} requested pool id(s) are on the forbidden list (first: {bad[0]}): nothing was read")
    V.reset_requests()
    recs = V.read_pool_v2(sorted(allowed), allowed, ctx.pool_path)
    if {r["id"] for r in recs} != set(allowed):
        raise AssertionError("the reader returned a different set of records than the ids asked for")
    flags = {r["id"]: V.parse_flags(r.pop("audit_flags")) for r in recs}
    objs, no_truth = H.build_objects(recs, split_path=ctx.split_path, group_of=group_of)
    for o in objs:
        fl = flags[o["id"]]
        o["audit_flags"] = ";".join(sorted(fl))
        o["flag_cat_density"] = int("cat_density" in fl)
        o["mass_ok"] = int("cat_density" not in fl)
    left = [{"id": o["id"], "category": o["category"], "family": o["family"], "reason": _reason(o)} for o in no_truth]
    return objs, sorted(left, key=lambda d: d["id"])


def status_of(f1, f2) -> str:
    r1, r2 = f1["density_source"] == "row", f2["density_source"] == "row"
    return "R12" if (r1 and r2) else ("R2" if r2 else ("R1" if r1 else "R0"))


def build_row(o, res, hw1, hw2) -> dict:
    """The object row: truth side, row status, and for S, F1 and F2 the density and its source, mass and kcal (E0, E1), the errors, and for F1 and F2 the 80 % ranges and whether the sheet
    value lies inside (lo <= truth <= hi, as in the one scoring of version 1)."""
    s, f1, f2 = res["S"], res["F1"], res["F2"]
    kcal = o["kcal"] if math.isfinite(o["kcal"]) else None
    row = {"id": o["id"], "group": o.get("group") or "", "category": o["category"], "name": o["name"], "family": o["family"], "audit_flags": o["audit_flags"],
           "cat_density": o["flag_cat_density"], "mass_suspect": o["mass_suspect"], "mass_ok": o["mass_ok"], "status": status_of(f1, f2), "volume_ml": o["volume_ml"],
           "mass_g": o["mass_g"], "kcal": kcal, "kcal100_own": o["kcal100_own"], "d_true": o["d_true"], "kind": s["shipped_kind"], "kcal100_e0": s["kcal100_e0"],
           "kcal100_e1": s["kcal100_e1"]}
    for f, r in (("S", s), ("F1", f1), ("F2", f2)):
        row[f"d_{f}"], row[f"src_{f}"], row[f"mass_{f}"] = r["density_g_ml"], r["density_source"], r["mass_g"]
        row[f"kcal_e0_{f}"], row[f"kcal_e1_{f}"] = r["kcal_e0"], r["kcal_e1"]
        for q, (pk, tk) in MEASURE.items():
            row[f"ape_{q}_{f}"], row[f"sgn_{q}_{f}"] = H.ape_signed(row[pk.format(f=f)], row[tk])
    for f, r, hw in (("F1", f1, hw1), ("F2", f2, hw2)):
        row[f"row_n_{f}"] = r["row_n"]
        for q, (pk, tk) in MEASURE.items():
            h = P.half_width_of(hw, q, r["density_source"])
            pred, truth = row[pk.format(f=f)], row[tk]
            row[f"h_{q}_{f}"] = h
            if pred is None or truth is None or not truth > 0:
                row[f"cov_{q}_{f}"] = None
            else:
                lo, hi = P.range_for(pred, h)
                row[f"cov_{q}_{f}"] = int(lo <= truth <= hi)
    row["step_F2"] = f2["resolve_step"] or ""
    # properties of the frozen functions that must hold for every object (a violation is a bug, not a result)
    assert math.isclose(s["mass_g"], f1["shipped_mass_g"], rel_tol=1e-12) and math.isclose(s["mass_g"], f2["shipped_mass_g"], rel_tol=1e-12), f"{o['id']}: S differs between the functions"
    assert s["kcal100_e0"] == f1["kcal100_e0"] == f2["kcal100_e0"] and s["kcal100_e1"] == f1["kcal100_e1"] == f2["kcal100_e1"], f"{o['id']}: kcal lookups differ"
    if row["status"] == "R0":
        assert f1["mass_g"] == s["mass_g"] == f2["mass_g"], f"{o['id']}: a name without a row must be priced by S in every function"
    return row


def score_objects(objs, pricers, fz) -> list:
    """Rows of all objects (sorted by group, id); the functions are called inside the sanctioned lift of the TEST-name guard of `fz`."""
    with H.heldout_guards_lifted(fz):
        rows = [build_row(o, pricers.price(o["name"], o["volume_ml"]), pricers.hw1, pricers.hw2) for o in objs]
    return sorted(rows, key=lambda r: (H.GROUP_ORDER.get(r["group"], 9), str(r["id"])))


# ============================================================================ cells ================================================================================
def _sel(rows, pop, stratum):
    return [r for r in rows if POPULATIONS[pop][1](r) and STRATA[stratum][1](r)]


def _cell(rows, f, measure, B):
    pk, tk = MEASURE[measure]
    return H.cell_stats([r[pk.format(f=f)] for r in rows], [r[tk] for r in rows], [r["family"] for r in rows], B)


def build_cells(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES.items():
        for sk in STRATA:
            sel = _sel(rows, pop, sk)
            if not sel:
                continue
            for m in measures:
                for f in FUNCS_BY_STRATUM[sk]:
                    c = _cell(sel, f, m, B)
                    if c is not None:
                        out.append({"line": lk, "population": pop, "stratum": sk, "function": f, "measure": m, "kind": "all", **c})
        if lk in ("mass_primary", "kcal_primary"):                                             # by shipped kind (the kind S gives the name), all objects of the line
            sel = _sel(rows, pop, "all")
            for kind in sorted({r["kind"] for r in sel}):
                sub = [r for r in sel if r["kind"] == kind]
                for m in measures:
                    for f in FUNCS:
                        c = _cell(sub, f, m, B)
                        if c is not None:
                            out.append({"line": lk, "population": pop, "stratum": "all", "function": f, "measure": m, "kind": kind, **c})
    return out


def word_md(c) -> str:
    """The literal wording of A5 item 4 (Q1): BETTER or WORSE when the interval of the median of the per-object APE differences excludes zero, otherwise NO RESOLVABLE DIFFERENCE."""
    if c["n_fam"] < MIN_FAM:
        return NOT_ASSESSED
    if c["median_of_diffs_hi"] < 0:
        return "BETTER"
    if c["median_of_diffs_lo"] > 0:
        return "WORSE"
    return "NO RESOLVABLE DIFFERENCE"


def build_paired(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES.items():
        for sk, pairs in PAIRS.items():
            sel = _sel(rows, pop, sk)
            if not sel:
                continue
            labels = [r["family"] for r in sel]
            draws = H.share_draws(labels, B)
            for m in measures:
                pk, tk = MEASURE[m]
                for a, b in pairs:
                    c = H.paired_cell([r[pk.format(f=a)] for r in sel], [r[pk.format(f=b)] for r in sel], [r[tk] for r in sel], labels, draws)
                    if c is not None:
                        out.append({"line": lk, "population": pop, "stratum": sk, "measure": m, "A": a, "B": b, **c, "word_md": word_md(c)})
    return out


def build_coverage(rows, B) -> list:
    out = []
    for lk, (_, pop, measures) in LINES.items():
        for sk in STRATA:
            sel = _sel(rows, pop, sk)
            for m in measures:
                for f in ("F1", "F2"):
                    it = [r for r in sel if r[f"cov_{m}_{f}"] is not None]
                    if not it:
                        continue
                    hs = [r[f"h_{m}_{f}"] for r in it]
                    c = H.coverage_stats([r[f"cov_{m}_{f}"] for r in it], [r["family"] for r in it], B)
                    out.append({"line": lk, "population": pop, "stratum": sk, "function": f, "quantity": m, "source": "+".join(sorted({r[f"src_{f}"] for r in it})),
                                "h": hs[0] if len(set(hs)) == 1 else None, **c, "nominal_in_ci": int(c["ci_lo"] <= P.LEVEL <= c["ci_hi"])})
    return out


def _gmean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def build_categories(rows) -> list:
    out = []
    for cat in sorted({r["category"] for r in rows}):
        sub = [r for r in rows if r["category"] == cat]
        ok = [r for r in sub if r["mass_ok"] == 1]
        row = {"category": cat, "family": sub[0]["family"], "status": "+".join(sorted({r["status"] for r in sub})), "n_all": len(sub), "n_mass_ok": len(ok),
               "n_cat_density": len(sub) - len(ok), "d_true_gmean": _gmean([r["d_true"] for r in ok])}
        for f in FUNCS:
            row[f"d_{f}_gmean"] = _gmean([r[f"d_{f}"] for r in ok])
            row[f"bias_{f}_pct"] = 100.0 * (math.exp(sum(math.log(r[f"mass_{f}"] / r["mass_g"]) for r in ok) / len(ok)) - 1.0) if ok else None
            row[f"median_ape_{f}"] = float(np.median([r[f"ape_mass_{f}"] for r in ok])) if ok else None
        out.append(row)
    return out


def _one(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    return None


def build_endpoints(cells, paired, cov) -> dict:
    mp = dict(line="mass_primary", measure="mass", kind="all")
    q1 = {"what": "SEEN FOOD, version 2: mass-ok objects of R12 and R2; F2 and S, and the paired difference F2 minus S",
          "F2": _one(cells, stratum="seen", function="F2", **mp), "S": _one(cells, stratum="seen", function="S", **mp),
          "paired_F2_minus_S": _one(paired, line="mass_primary", stratum="seen", measure="mass", A="F2", B="S")}
    q2 = {"what": "SEEN FOOD, version 1: mass-ok objects of R12; F1 and S, and the paired difference F1 minus S",
          "F1": _one(cells, stratum="R12", function="F1", **mp), "S": _one(cells, stratum="R12", function="S", **mp),
          "paired_F1_minus_S": _one(paired, line="mass_primary", stratum="R12", measure="mass", A="F1", B="S")}
    q3 = {"what": "RANGES: share of the mass-ok objects whose sheet weight lies inside the 80 % mass range of the function (half-width of its own density source)",
          "F2": _one(cov, line="mass_primary", stratum="all", function="F2", quantity="mass"), "F1": _one(cov, line="mass_primary", stratum="all", function="F1", quantity="mass")}
    nf = {"what": "NEW FOOD (R0) by S, mass-ok objects (primary) and all weighed objects", "S": _one(cells, stratum="R0", function="S", **mp),
          "S_all_weighed": _one(cells, line="mass_all", stratum="R0", function="S", measure="mass", kind="all")}
    return {"Q1": q1, "Q2": q2, "Q3": q3, "NEW_FOOD": nf}


def check_expectations(rows, ep) -> dict:
    """A mechanical comparison of the endpoint numbers with the bands declared in A5 item 6.  The reading is the planner's."""
    def band(v, lo, hi):
        return None if v is None else bool(lo <= v <= hi)

    st = Counter(r["status"] for r in rows)
    seen = st["R12"] + st["R2"]
    q1, q2, q3, nf = ep["Q1"], ep["Q2"], ep["Q3"], ep["NEW_FOOD"]
    g = lambda d, k: (d or {}).get(k)                                                                          # noqa: E731
    p1, p2 = q1["paired_F2_minus_S"], q2["paired_F1_minus_S"]
    return {
        "notice": "mechanical comparison of the numbers with the bands declared in amendment A5 item 6 before any value was read; the reading of the result is the planner's",
        "declared": PLANNER_EXPECTATION,
        "counts_most_have_a_row": {"n_objects": len(rows), "n_R12_or_R2": seen, "holds": bool(seen > len(rows) / 2)},
        "Q1_F2_between_5_and_9": {"value": g(q1["F2"], "median_ape"), "holds": band(g(q1["F2"], "median_ape"), 5.0, 9.0)},
        "Q1_S_between_9_and_14": {"value": g(q1["S"], "median_ape"), "holds": band(g(q1["S"], "median_ape"), 9.0, 14.0)},
        "Q1_paired_BETTER_if_12_families": {"n_fam": g(p1, "n_fam"), "word": g(p1, "word"), "applies": bool(p1 and p1["n_fam"] >= 12), "holds": (g(p1, "word") == "BETTER") if (p1 and p1["n_fam"] >= 12) else None},
        "Q2_F1_between_5_and_9": {"value": g(q2["F1"], "median_ape"), "holds": band(g(q2["F1"], "median_ape"), 5.0, 9.0)},
        "Q2_paired_BETTER": {"word": g(p2, "word"), "holds": None if p2 is None else bool(p2["word"] == "BETTER")},
        "Q3_F2_between_68_and_82_percent": {"value_percent": None if q3["F2"] is None else 100.0 * q3["F2"]["share"],
                                            "holds": None if q3["F2"] is None else band(100.0 * q3["F2"]["share"], 68.0, 82.0)},
        "NEW_FOOD_S_between_8_and_14_if_10_objects": {"n": g(nf["S"], "n"), "value": g(nf["S"], "median_ape"), "applies": bool(nf["S"] and nf["S"]["n"] >= 10),
                                                      "holds": band(g(nf["S"], "median_ape"), 8.0, 14.0) if (nf["S"] and nf["S"]["n"] >= 10) else None},
    }


def make_counts(rows, left) -> dict:
    return {"objects_in_list": len(rows) + len(left), "objects_scored": len(rows), "objects_left_out": len(left), "status": {s: sum(r["status"] == s for r in rows) for s in STATUSES},
            "categories": len({r["category"] for r in rows}), "families": len({r["family"] for r in rows}),
            "populations": {k: {"n": sum(bool(p(r)) for r in rows), "n_families": len({r["family"] for r in rows if p(r)})} for k, (_, p) in POPULATIONS.items()},
            "status_by_population": {k: {s: sum(1 for r in rows if p(r) and r["status"] == s) for s in STATUSES} for k, (_, p) in POPULATIONS.items()}}


def compute_all(objs, left, pricers, fz, B) -> dict:
    rows = score_objects(objs, pricers, fz)
    cells, paired, cov = build_cells(rows, B), build_paired(rows, B), build_coverage(rows, B)
    ep = build_endpoints(cells, paired, cov)
    return {"rows": rows, "left": left, "cells": cells, "paired": paired, "coverage": cov, "categories": build_categories(rows), "endpoints": ep,
            "expectations": check_expectations(rows, ep), "counts": make_counts(rows, left)}


# ============================================================================ outputs ==============================================================================
def csv_text(rows, cols, notice=None) -> str:
    buf = io.StringIO()
    if notice:
        buf.write(f"# {notice}\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c) if isinstance(r.get(c), str) else H.fnum(r.get(c)) for c in cols])
    return buf.getvalue()


def read_csv_rows(path) -> list:
    """Rows (dicts of text) of a csv whose first lines may be '#' notices."""
    text = Path(path).read_bytes().decode("utf-8")
    return list(csv.DictReader(io.StringIO("".join(ln for ln in text.splitlines(keepends=True) if not ln.startswith("#")), newline="")))


def _cell_line(label, c) -> str:
    return H.cell_md(label, c)


MD_HDR = "| stratum, function | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |\n|---|---|---|---|---|---|---|"


def render_md(res, notice, info) -> str:
    L = []
    if notice:
        L += [f"> **{notice}**", ""]
    cnt, ep, ex = res["counts"], res["endpoints"], res["expectations"]
    L += ["# PAR/kcal: one scoring of the frozen versions 1 and 2 on held-out pool meshes at true volume (amendment A5)", "",
          f"Mode: {info['mode']}.  Objects in the list: {cnt['objects_in_list']}; scored: {cnt['objects_scored']}; left out (no weight or no volume): {cnt['objects_left_out']}; "
          f"categories {cnt['categories']}, families {cnt['families']}.  Intervals: 95 % percentile bootstrap over whole families, 10000 resamples, seed {SEED}; "
          f"a cell with fewer than {MIN_FAM} families is printed and marked as not assessed (no word).", "",
          "## Row status and populations", "", "| status | n objects |", "|---|---|"] + [f"| {s} | {cnt['status'][s]} |" for s in STATUSES]
    L += ["", "| population | n objects | n families | R12 | R2 | R0 | R1 |", "|---|---|---|---|---|---|---|"]
    for k, (txt, _) in POPULATIONS.items():
        d, sb = cnt["populations"][k], cnt["status_by_population"][k]
        L.append(f"| {txt} | {d['n']} | {d['n_families']} | {sb['R12']} | {sb['R2']} | {sb['R0']} | {sb['R1']} |")

    def pc(c, k="median_ape"):
        return "-" if c is None else f"{H.fmt(c[k])} [{H.fmt(c[k + '_lo'])}, {H.fmt(c[k + '_hi'])}] (n {c['n']}, {c['n_fam']} fam{'' if c['n_fam'] >= MIN_FAM else ', ' + NOT_ASSESSED})"

    def pw(c):
        if c is None:
            return "-"
        w = f"{c['word']}" + ("" if c["word"] == c["word_md"] else f"; literal wording of A5 (interval of the median of differences): {c['word_md']}")
        return (f"median of per-object APE differences {H.fmt(c['median_of_diffs'], 2)} [{H.fmt(c['median_of_diffs_lo'], 2)}, {H.fmt(c['median_of_diffs_hi'], 2)}]; difference of medians "
                f"{H.fmt(c['diff_of_medians'], 2)} [{H.fmt(c['diff_of_medians_lo'], 2)}, {H.fmt(c['diff_of_medians_hi'], 2)}] (n {c['n']}, {c['n_fam']} fam); word: {w}")

    def cv(c):
        return "-" if c is None else (f"{H.fmt(100 * c['share'])} % [{H.fmt(100 * c['ci_lo'])}, {H.fmt(100 * c['ci_hi'])}] ({c['n_covered']} of {c['n']}, {c['n_fam']} fam, h {H.fmt(c['h'], 3)}"
                                      f"{'' if c['n_fam'] >= MIN_FAM else ', ' + NOT_ASSESSED})")

    q1, q2, q3, nf = ep["Q1"], ep["Q2"], ep["Q3"], ep["NEW_FOOD"]
    L += ["", "## Primary endpoints", "", "| endpoint | what | value |", "|---|---|---|",
          f"| Q1 | F2, median APE of the mass, mass-ok objects of R12 and R2 | {pc(q1['F2'])} |", f"| Q1 | S on the same objects | {pc(q1['S'])} |",
          f"| Q1 | F2 minus S, same objects | {pw(q1['paired_F2_minus_S'])} |",
          f"| Q2 | F1, median APE of the mass, mass-ok objects of R12 | {pc(q2['F1'])} |", f"| Q2 | S on the same objects | {pc(q2['S'])} |",
          f"| Q2 | F1 minus S, same objects | {pw(q2['paired_F1_minus_S'])} |",
          f"| Q3 | F2, share of the mass-ok objects whose sheet weight lies inside the 80 % mass range | {cv(q3['F2'])} |", f"| Q3 | F1, the same | {cv(q3['F1'])} |",
          f"| NEW FOOD | S on the R0 objects, mass-ok (primary) | {pc(nf['S'])} |", f"| NEW FOOD | S on the R0 objects, all weighed | {pc(nf['S_all_weighed'])} |",
          "", "Declared before any value was read (A5 item 6): " + PLANNER_EXPECTATION, "",
          "Mechanical comparison (the reading is the planner's):", ""]
    L += [f"- {k}: {json.dumps(v)}" for k, v in ex.items() if isinstance(v, dict) and k != "notice"]
    for lk, (txt, pop, measures) in LINES.items():
        L += ["", f"## Line `{lk}`: {txt}", ""]
        for m in measures:
            L += [f"Measure {m}:", "", MD_HDR]
            for sk in STRATA:
                for f in FUNCS_BY_STRATUM[sk]:
                    c = _one(res["cells"], line=lk, stratum=sk, function=f, measure=m, kind="all")
                    if c is not None:
                        L.append(_cell_line(f"{sk}, {f}", c))
            L.append("")
    L += ["## Paired differences (A minus B; per-object APE; negative favours A) and the words of the rule of 0.6", "",
          "| line | measure | stratum | A minus B | n | n fam | median APE A | median APE B | difference of medians [CI] | median of differences [CI] | word | literal A5 word |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in res["paired"]:
        L.append(f"| {c['line']} | {c['measure']} | {c['stratum']} | {c['A']} - {c['B']} | {c['n']} | {c['n_fam']} | {H.fmt(c['median_ape_A'])} | {H.fmt(c['median_ape_B'])} | "
                 f"{H.fmt(c['diff_of_medians'], 2)} [{H.fmt(c['diff_of_medians_lo'], 2)}, {H.fmt(c['diff_of_medians_hi'], 2)}] | "
                 f"{H.fmt(c['median_of_diffs'], 2)} [{H.fmt(c['median_of_diffs_lo'], 2)}, {H.fmt(c['median_of_diffs_hi'], 2)}] | {c['word']} | {c['word_md']} |")
    L += ["", "## Coverage of the 80 % ranges at true volume (the half-width of the function's own density source)", "",
          "| line | quantity | stratum | function | source | n | n fam | covered | share [CI] |", "|---|---|---|---|---|---|---|---|---|"]
    for c in res["coverage"]:
        L.append(f"| {c['line']} | {c['quantity']} | {c['stratum']} | {c['function']} | {c['source']} | {c['n']} | {c['n_fam'] if c['n_fam'] >= MIN_FAM else str(c['n_fam']) + ' (' + NOT_ASSESSED + ')'} | "
                 f"{c['n_covered']} | {H.fmt(100 * c['share'])} % [{H.fmt(100 * c['ci_lo'])}, {H.fmt(100 * c['ci_hi'])}] |")
    L += ["", "## By shipped kind (primary lines, all objects)", "", MD_HDR.replace("stratum, function", "line, kind, function, measure")]
    for c in res["cells"]:
        if c["kind"] != "all":
            L.append(_cell_line(f"{c['line']}, {c['kind']}, {c['function']}, {c['measure']}", c))
    L += ["", "## Per category (mass-ok objects: n, geometric-mean true density, the density each function used, bias in percent)", "",
          "| category | family | status | n all | n mass-ok | d true | d S | d F1 | d F2 | bias S % | bias F1 % | bias F2 % | median APE S | F1 | F2 |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in res["categories"]:
        L.append(f"| {c['category']} | {c['family']} | {c['status']} | {c['n_all']} | {c['n_mass_ok']} | {H.fmt(c['d_true_gmean'], 3)} | {H.fmt(c['d_S_gmean'], 3)} | {H.fmt(c['d_F1_gmean'], 3)} | "
                 f"{H.fmt(c['d_F2_gmean'], 3)} | {H.fmt(c['bias_S_pct'])} | {H.fmt(c['bias_F1_pct'])} | {H.fmt(c['bias_F2_pct'])} | {H.fmt(c['median_ape_S'])} | {H.fmt(c['median_ape_F1'])} | {H.fmt(c['median_ape_F2'])} |")
    if res["left"]:
        L += ["", "## Left out (no sheet weight or no mesh volume)", "", "| id | category | reason |", "|---|---|---|"] + [f"| {d['id']} | {d['category']} | {d['reason']} |" for d in res["left"]]
    return "\n".join(L) + "\n"


def _rel(ctx, p) -> str:
    try:
        return str(Path(p).resolve().relative_to(Path(ctx.root).resolve()))
    except ValueError:
        return Path(p).name


def input_hashes(ctx, extra=()) -> dict:
    """sha256 of every input file, of both freeze files, of the frozen tables and half-widths, and of the code (keys relative to the root)."""
    out = {}
    for p in (ctx.pool_path, ctx.split_path, ctx.heldout_path, ctx.ids_path, Path(__file__), Path(ctx.root) / "scripts" / "par_kcal_heldout2.sh", H.FREEZE_JSON, V.FREEZE_V2_JSON,
              H.TABLE_JSON, H.HALFWIDTHS_JSON, V.V2_TABLE_JSON, V.V2_HALFWIDTHS_JSON, *extra):
        if Path(p).is_file():
            out[_rel(ctx, p)] = H.sha256_file(p)
    return dict(sorted(out.items()))


def render_files(res, notice, info) -> dict:
    pre = {"notice": notice} if notice else {}
    return {"objects.csv": csv_text(res["rows"], OBJECT_COLS, notice), "left_out.csv": csv_text(res["left"], LEFT_FIELDS, notice), "cells.csv": csv_text(res["cells"], CELL_FIELDS, notice),
            "paired.csv": csv_text(res["paired"], PAIRED_FIELDS, notice), "coverage.csv": csv_text(res["coverage"], COV_FIELDS, notice),
            "categories.csv": csv_text(res["categories"], CAT_FIELDS, notice),
            "endpoints.json": H.jdump({**pre, "endpoints": res["endpoints"], "expectations": res["expectations"], "counts": res["counts"]}),
            "tables.md": render_md(res, notice, info), "run.json": H.jdump({**pre, **info})}


def write_outputs(out: Path, res, notice, info, once: bool) -> dict:
    """Everything is rendered in memory first; with `once` the run refuses when any output file already exists (the real mode runs once).  SHA256SUMS.txt is written last."""
    files = render_files(res, notice, info)
    out = Path(out)
    if once:
        present = [n for n in (*OUTPUT_FILES, SUMS) if (out / n).exists()]
        if present:
            raise Refused(f"outputs already exist in {out} ({present[:3]}): the real scoring runs once")
    out.mkdir(parents=True, exist_ok=True)
    for n, text in files.items():
        (out / n).write_bytes(text.encode("utf-8"))
    sums = {n: H.sha256_file(out / n) for n in sorted(files)}
    (out / SUMS).write_text("".join(f"{h}  {n}\n" for n, h in sums.items()))
    return sums


def _versions() -> dict:
    return {"python": sys.version.split()[0], "numpy": np.__version__}


def _info(ctx, mode, ginfo, ids_doc, ledger, res, extra) -> dict:
    return {"mode": mode, "freeze": ginfo, "ids_file": {"path": _rel(ctx, ctx.ids_path), "sha256": ids_doc["sha256"], "count": len(ids_doc["ids"])},
            "reader": {"function": "par_kcal_v2.read_pool_v2 (allow-list) -> par_kcal_heldout.read_pool_records", "ids_requested_count": len(ledger)},
            "inputs_sha256": input_hashes(ctx), "counts": res["counts"], "bootstrap": {"B": ctx.boot, "seed": SEED, "unit": "family", "interval": "95 % percentile"},
            **_versions(), **extra}


# ============================================================================ the two modes ========================================================================
def run_score(ctx, commit: str, out: str = "") -> int:
    """REAL mode.  Every refusal comes before the first pool access."""
    fz, ginfo = ctx.guards()                                                      # (1) both freeze files and the pipeline
    go = Path(ctx.go_path)
    if not go.is_file() or not go.read_text().strip():
        raise Refused(f"{go} does not exist or is empty: the real scoring needs the owner's word, which the planner records in that file")
    ids_doc = load_ids(ctx)                                                       # (2) the id list is the declared one
    outdir = Path(out) if out else Path(ctx.out_real)
    present = [n for n in (*OUTPUT_FILES, SUMS) if (outdir / n).exists()]
    if present:
        raise Refused(f"outputs already exist in {outdir} ({present[:3]}): the real scoring runs once")
    cm = check_commit(commit, ctx.root, ctx.git_runner)
    pricers = ctx.pricers()
    group_of = {i: "U102" for i in ids_doc["ids"]}
    objs, left = assemble_objects(ids_doc["ids"], group_of, ctx)                  # the only pool access
    ledger = V.requested_ids()
    if ledger != frozenset(ids_doc["ids"]):
        raise AssertionError("the ledger of the reader differs from the id list")
    fam_bad = [o["id"] for o in objs if o["family"] != ids_doc["family"][o["id"]]]
    if fam_bad:
        raise AssertionError(f"the family of {len(fam_bad)} object(s) differs from the id list (first: {fam_bad[0]})")
    res = compute_all(objs, left, pricers, fz, ctx.boot)
    info = _info(ctx, "real", ginfo, ids_doc, ledger, res, {"commit": cm, "go_txt_sha256": H.sha256_file(go)})
    sums = write_outputs(outdir, res, None, info, once=True)
    print(f"scoring written to {outdir}")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0


def _g1_compare(rows, committed_dir, B) -> dict:
    """Gate g1: every cell of the committed h1_cells.csv of the one scoring of version 1 (section 5) and every object of its h1_objects.csv against this scorer's S and F1."""
    cdir = Path(committed_dir)
    cells, objs = read_csv_rows(cdir / "h1_cells.csv"), read_csv_rows(cdir / "h1_objects.csv")
    sets = {"G1": ("G1",), "G2": ("G2",), "G1+G2": ("G1", "G2"), "G3": ("G3",)}
    meas = {"mass": ("mass_{f}", "mass_g"), "kcal100_e0": ("kcal100_e0", "kcal100_own"), "kcal100_e1": ("kcal100_e1", "kcal100_own"), "kcal_e0": ("kcal_e0_{f}", "kcal"),
            "kcal_e1": ("kcal_e1_{f}", "kcal")}
    worst, n_cmp, bad = 0.0, 0, []

    def num(a, b, what):
        nonlocal worst, n_cmp
        n_cmp += 1
        d = abs(float(a) - float(b)) / max(1.0, abs(float(b)))
        worst = max(worst, d)
        if d > 1e-9:
            bad.append(f"{what}: {a} vs {b}")

    n_cells = 0
    for c in cells:
        sel = [r for r in rows if r["group"] in sets[c["group"]] and (c["line"] == "with_suspect" or r["mass_suspect"] == 0) and (c["kind"] == "all" or r["kind"] == c["kind"])]
        pk, tk = meas[c["measure"]]
        for f in (("S",) if c["measure"].startswith("kcal100") else ("S", "F1")):
            mine = H.cell_stats([r[pk.format(f=f)] for r in sel], [r[tk] for r in sel], [r["family"] for r in sel], B)
            tag = f"{c['group']}/{c['line']}/{c['kind']}/{c['measure']}/{f}"
            if mine is None:
                bad.append(f"{tag}: no cell")
                continue
            for k in H.CELL_COLS:
                if k == "assessed":
                    n_cmp += 1
                    if mine[k] != c[k]:
                        bad.append(f"{tag}.{k}: {mine[k]} vs {c[k]}")
                elif k in ("n", "n_fam", "n_fam_draw"):
                    n_cmp += 1
                    if int(mine[k]) != int(c[k]):
                        bad.append(f"{tag}.{k}: {mine[k]} vs {c[k]}")
                else:
                    num(mine[k], c[k], f"{tag}.{k}")
        n_cells += 1
    by_id = {r["id"]: r for r in rows}
    pairs = (("mass_fn", "mass_F1"), ("mass_dsh", "mass_F1"), ("mass_s", "mass_S"), ("kcal_e0", "kcal_e0_F1"), ("kcal_e1", "kcal_e1_F1"), ("d_true", "d_true"), ("mass_g", "mass_g"),
             ("volume_ml", "volume_ml"), ("kcal100_own", "kcal100_own"), ("kcal100_e0", "kcal100_e0"), ("kcal100_e1", "kcal100_e1"), ("kcal", "kcal"))
    for o in objs:
        r = by_id.get(o["id"])
        if r is None:
            bad.append(f"object {o['id']} missing")
            continue
        for ck, mk in pairs:
            if o[ck] == "" or r[mk] is None:
                n_cmp += 1
                if not (o[ck] == "" and r[mk] is None):
                    bad.append(f"object {o['id']}.{ck}: {r[mk]} vs {o[ck]!r}")
            else:
                num(r[mk], o[ck], f"object {o['id']}.{ck}")
        for ck, mk in (("family", "family"), ("kind", "kind"), ("group", "group")):
            n_cmp += 1
            if o[ck] != str(r[mk]):
                bad.append(f"object {o['id']}.{ck}: {r[mk]} vs {o[ck]}")
        n_cmp += 1
        if int(o["mass_suspect"]) != int(r["mass_suspect"]):
            bad.append(f"object {o['id']}.mass_suspect")
    return {"pass": bool(not bad and n_cells == len(cells) and len(objs) == len(rows)), "committed_cells_in_file": len(cells), "committed_cells_compared": n_cells, "committed_objects_in_file": len(objs),
            "objects_in_dry_run": len(rows), "values_compared": n_cmp, "max_scaled_difference": worst, "tolerance": 1e-9, "mismatches": bad[:10],
            "compared": "every row of results/par_kcal/heldout/h1_cells.csv (groups G1, G2, G1+G2, G3; lines primary and with_suspect; kind all and every shipped kind; measures mass, kcal100_e0, "
                        "kcal100_e1, kcal_e0, kcal_e1; every numeric column, n, n_fam, n_fam_draw, assessed) against this scorer's S and F1 cells, and every object of h1_objects.csv",
            "committed_files_sha256": {n: H.sha256_file(cdir / n) for n in ("h1_cells.csv", "h1_objects.csv")}}


def run_dry(ctx, out: str = "") -> int:
    """DRY-RUN mode: the same code path on the 59 stand-ins of heldout_ids.json.  The 102 ids are known only to be forbidden."""
    fz, ginfo = ctx.guards()
    ids59 = H.load_heldout_ids(ctx.heldout_path)
    group_of = {str(e["id"]): g for g in ("G1", "G2", "G3") for e in ids59[g]}
    allowed = sorted(H.all_pool_ids(ids59))
    ids_doc = load_ids(ctx)
    ids102 = frozenset(ids_doc["ids"])
    if ids102 & set(allowed):
        raise Refused("a stand-in id is among the 102 ids: the dry run stops")
    pricers = ctx.pricers()
    objs, left = assemble_objects(allowed, group_of, ctx, forbidden=ids102)
    ledger = V.requested_ids()
    g5 = {"pass": bool(ledger == frozenset(allowed) and not (ledger & ids102)), "stand_ins": len(allowed), "ids_requested_from_the_pool_reader": len(ledger),
          "ids_requested_that_are_among_the_102": len(ledger & ids102), "ids_of_the_102_in_the_list": len(ids102),
          "reader": "par_kcal_v2.read_pool_v2 with the 59 ids as allow-list, the 102 ids as forbidden list; its ledger requested_ids() is compared here"}
    res = compute_all(objs, left, pricers, fz, ctx.boot)
    g1 = _g1_compare(res["rows"], ctx.committed_dir, ctx.boot) if ctx.committed_dir else None
    info = _info(ctx, "dry-run", ginfo, ids_doc, ledger, res, {"gates_internal": {"g1": g1, "g5": g5}})
    outdir = Path(out) if out else Path(ctx.out_dry)
    sums = write_outputs(outdir, res, NOTICE_DRY, info, once=False)
    print(f"dry run ({NOTICE_DRY}) written to {outdir}; g1 {None if g1 is None else g1['pass']}, g5 {g5['pass']}")
    for n, h in sums.items():
        print(f"{h}  {n}")
    return 0 if (g5["pass"] and (g1 is None or g1["pass"])) else 1


# ============================================================================ gates of the dry run ================================================================
def cmd_batch_input(dryrun_dir, out) -> int:
    rows = read_csv_rows(Path(dryrun_dir) / "objects.csv")
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "name", "volume_ml"])
        for r in rows:
            w.writerow([r["id"], r["name"], r["volume_ml"]])
    print(f"{len(rows)} rows written to {out}")
    return 0


def _batch_gate(rows, batch_csv, pairs) -> dict:
    by_id = {r["id"]: r for r in rows}
    got = read_csv_rows(batch_csv)
    worst, n, missing = 0.0, 0, 0
    for b in got:
        r = by_id.get(b["id"])
        if r is None:
            missing += 1
            continue
        for bk, ok in pairs:
            if b[bk] == "" or r[ok] == "":
                if b[bk] != r[ok]:
                    missing += 1
                continue
            n += 1
            worst = max(worst, abs(float(b[bk]) - float(r[ok])) / max(1.0, abs(float(r[ok]))))
    return {"pass": bool(len(got) == len(rows) and not missing and worst <= 1e-9), "objects": len(rows), "batch_rows": len(got), "values_compared": n, "max_scaled_difference": worst,
            "columns": [f"batch {a} vs objects {b}" for a, b in pairs]}


def cmd_gates(a) -> int:
    d = Path(a.dryrun_dir)
    run = json.loads((d / "run.json").read_text())
    rows = read_csv_rows(d / "objects.csv")
    g = {"notice": NOTICE_DRY, "g1": run["gates_internal"]["g1"], "g5": run["gates_internal"]["g5"]}
    g["g2"] = {"pass": None, "version_2": _batch_gate(rows, a.batch_v2, (("mass_g", "mass_F2"), ("kcal_e0", "kcal_e0_F2"), ("kcal_e1", "kcal_e1_F2"), ("density_g_ml", "d_F2"))),
               "version_1": _batch_gate(rows, a.batch_v1, (("mass_g", "mass_F1"), ("kcal_e0", "kcal_e0_F1"), ("shipped_mass_g", "mass_S"))),
               "what": "F2's mass (and kcal, density) of every stand-in object against the batch command of version 2 on the same name and volume; version 1 likewise"}
    g["g2"]["pass"] = bool(g["g2"]["version_2"]["pass"] and g["g2"]["version_1"]["pass"])
    first = {ln.split()[1]: ln.split()[0] for ln in (d / SUMS).read_text().splitlines()}
    second = {ln.split()[1]: ln.split()[0] for ln in (Path(a.second_dir) / SUMS).read_text().splitlines()}
    g["g3"] = {"pass": bool(first == second and set(first) == {*OUTPUT_FILES}), "files_compared": len(first), "differing": sorted(n for n in first if first[n] != second.get(n)),
               "what": "a second dry run into another directory: sha256 of every output file (run.json included: it carries no clock) equal"}
    v2_log, v1_log = Path(a.verify_v2_log).read_text(), Path(a.verify_v1_log).read_text()
    g["g4"] = {"pass": bool("FREEZE_V2.json OK" in v2_log and "FREEZE.json valid" in v1_log), "par_kcal_v2_verify": v2_log.strip()[:300], "par_kcal_heldout_verify": v1_log.strip()[:300]}
    g["all_pass"] = bool(all(g[k]["pass"] for k in ("g1", "g2", "g3", "g4", "g5")))
    Path(a.out).write_text(H.jdump(g))
    print(json.dumps({k: g[k]["pass"] for k in ("g1", "g2", "g3", "g4", "g5")}), "all_pass", g["all_pass"])
    return 0 if g["all_pass"] else 1


# ============================================================================ command line ========================================================================
def main(argv=None, ctx=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify", help="validate both freeze files, the pipeline and the id file; reads no pool record")
    s = sub.add_parser("score", help="REAL mode: the one scoring of the 102 objects (needs GO.txt)")
    s.add_argument("--commit", required=True, help="the commit that holds the scorer, the runner, the id list and amendment A5 (logged in COORDINATION.md)")
    s.add_argument("--out", default="")
    d = sub.add_parser("dry-run", help="the same code path on the 59 stand-ins of heldout_ids.json")
    d.add_argument("--out", default="")
    d.add_argument("--boot", type=int, default=B_BOOT)
    b = sub.add_parser("batch-input", help="id,name,volume_ml of the objects of a dry run, for the batch command of version 2")
    b.add_argument("--dryrun-dir", required=True)
    b.add_argument("--out", required=True)
    g = sub.add_parser("gates", help="assemble the gates g1 to g5 of a dry run")
    for k in ("--dryrun-dir", "--second-dir", "--batch-v2", "--batch-v1", "--verify-v2-log", "--verify-v1-log"):
        g.add_argument(k, required=True)
    g.add_argument("--out", default="")
    a = ap.parse_args(argv)
    ctx = ctx or Ctx()
    try:
        if a.cmd == "verify":
            fz, ginfo = ctx.guards()
            ids = load_ids(ctx)
            print(f"both freeze files valid ({ginfo['freeze_v1']['files_validated']} and {ginfo['freeze_v2']['files']} files), pipeline matches; id file sha256 {ids['sha256']}, {len(ids['ids'])} ids")
            return 0
        if a.cmd == "score":
            return run_score(ctx, a.commit, a.out)
        if a.cmd == "dry-run":
            ctx.boot = a.boot
            return run_dry(ctx, a.out)
        if a.cmd == "batch-input":
            return cmd_batch_input(a.dryrun_dir, a.out)
        a.out = a.out or str(Path(a.dryrun_dir) / "gates.json")
        return cmd_gates(a)
    except (Refused, H.FreezeError, PermissionError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
