"""PAR/kcal stage K4: the scorer of the ONE held-out scoring (docs/KCAL_STAGE.md section 4.4).  Written and proved on development stand-ins BEFORE the freeze commit.

What it does (real mode, on a checkout of the freeze commit, after the planner has logged the freeze commit and MAIN has published its TEST rows):
  H1  new food at true volume (truth only): G1, G2, G1+G2, G3; mass by the function (= the shipped rule S: no held-out name has a row), kcal per 100 g and kcal at true
      volume by E0 and E1, by shipped kind, per category; family bootstrap.
  H2  seen-food confirmation: rows for the four G3 categories built from the G3 objects only with the FROZEN t2 and s2, applied to the G1 objects of those categories.
  H3  pipeline volumes (MAIN's arm-volume files): arms C1 (primary), C2, R0, R1 at rung B, capture T0, both sensors, masks gt (primary) and sam; mass and kcal by the
      function fed with the arm's volume; paired C1 minus R0.
  H4  ranges: coverage of the 80 % ranges at true volume (shipped-rule half-widths) and at pipeline volume (C1, T0, gt masks: the convolved half-width).
The three primary endpoints P1, P2, P3 are written first (endpoints.json, tables.md).

Guards.  (1) FREEZE.json is validated first: every sha256 listed there must equal the file on disk; otherwise nothing runs.  (2) Real mode needs --event and --freeze-commit
(recorded in the outputs and, in a git checkout, compared with the commit that last touched FREEZE.json).  (3) The pool index is read only through `read_pool_records`, which
takes the ids to read and the list of allowed ids, returns exactly those records and raises on any other id.  (4) The development modules refuse a TEST category name
(par_kcal_e100.check_name); the context manager `heldout_guards_lifted` lifts that one guard from inside the scorer, only with a FREEZE.json that has been validated, and
restores it on exit.  Nothing in pipeline/foodscan/ or in the earlier stage modules is edited.

Dry run (`run --dry-run-dev`): the SAME code on development stand-ins, truth only through the sanctioned loader of the earlier stages (par_kcal_est.build_universe) and the
development rows of MAIN's dev_arm_volumes.csv; it proves three identities against stages K0a and K3 (written to dryrun_gates.json) and writes under results/par_kcal/k4/dryrun/.
Every file of a dry run says "development stand-ins, not held out".

Outputs (directory --out): h1_objects.csv h1_cells.csv h1_categories.csv h2_objects.csv h2_summary.json h3_items.csv h3_cells.csv h3_paired.csv h4_coverage.csv
endpoints.json tables.md tables.json run.json.  Everything but run.json (which carries the time) is deterministic: sorted rows, fixed number formats (12 significant digits).

Command line (from the checkout root, PYTHONPATH = root and root/pipeline):
  python -m <package>.par_kcal_heldout verify
  python -m <package>.par_kcal_heldout run --event --freeze-commit HASH --test-rows test_arm_volumes.csv --dev-rows dev_arm_volumes.csv [--out DIR]
  python -m <package>.par_kcal_heldout run --dry-run-dev --dev-rows dev_arm_volumes.csv [--out DIR] [--boot B]
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import json
import math
import platform
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

ROOT = T.ROOT
RES = ROOT / "results" / "par_kcal"
FROZEN_DIR = RES / "frozen"
FREEZE_JSON = FROZEN_DIR / "FREEZE.json"
HELDOUT_IDS = FROZEN_DIR / "heldout_ids.json"
TABLE_JSON = FROZEN_DIR / "table.json"
HALFWIDTHS_JSON = FROZEN_DIR / "halfwidths.json"
RESID_CSV = FROZEN_DIR / "resid_true_volume.csv"
VOLERR_CSV = FROZEN_DIR / "vol_logerr_dev.csv"
OUT_REAL = RES / "heldout"
OUT_DRY = RES / "k4" / "dryrun"
GATES_JSON = RES / "k4" / "dryrun_gates.json"
POOL_INDEX, SPLIT_V2 = T.POOL_INDEX, T.SPLIT_V2
FREEZE_REL = "results/par_kcal/frozen/FREEZE.json"
REQUIRED_FILES = ("pipeline/eval/par_kcal_truth.py", "pipeline/eval/par_kcal_rows.py", "pipeline/eval/par_kcal_est.py", "pipeline/eval/par_kcal_e100.py",
                  "pipeline/eval/par_kcal_price.py", "pipeline/eval/par_kcal_heldout.py", "scripts/par_kcal_heldout.sh", "results/par_kcal/scripts/k4_indep.py",
                  "results/par_kcal/frozen/table.json", "results/par_kcal/frozen/halfwidths.json", "results/par_kcal/frozen/resid_true_volume.csv",
                  "results/par_kcal/frozen/vol_logerr_dev.csv", "results/par_kcal/frozen/heldout_ids.json", "results/poolwide/v2/pool_v2_index.jsonl",
                  "results/poolwide/v2/SPLIT_v2.json", "results/par_kcal/inputs/easy_split_v2.tsv", "results/par_kcal/inputs/test_raw_categories.json")

SEED, B_BOOT = T.SEED, T.B_BOOT
MIN_FAM = 5
LEVEL = P.LEVEL
MODES = P.MODES
ARMS = ("C1", "C2", "R0", "R1")
MASKS = ("gt", "sam")
SENSORS = ("ip", "v3b")
ARM_HEADER = ("scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name")
NOT_ASSESSED = "not assessed (fewer than 5 families)"
NOTICE_DRY = "development stand-ins, not held out"
GROUP_ORDER = {"G1": 0, "DEV": 0, "G2": 1, "G3": 2, "OL": 3}
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
# development reference printed next to H1 (stage K1, NEW FOOD protocol, shipped rule S, primary line); the dry run checks it against results/par_kcal/k1/tables.json
REF_NEW_FOOD = {"cell": "NEW|S|primary|all|all objects", "n": 166, "n_fam": 36, "median_ape": 10.606957354735986, "ci": [7.471209327574957, 13.925835507083477]}
PLANNER_EXPECTATION = "P1 near the development figure of 10.6 with a wide interval; P3 between 65 and 90 % (planner's expectation, freeze text 4.4, for the record)"
# (measure, prediction column, truth column, text)
H1_MEASURES = (("mass", "mass_fn", "mass_g", "mass by the function at true volume and true name"),
               ("kcal100_e0", "kcal100_e0", "kcal100_own", "kcal per 100 g, shipped lookup E0"),
               ("kcal100_e1", "kcal100_e1", "kcal100_own", "kcal per 100 g, FNDDS-only lookup E1 (secondary)"),
               ("kcal_e0", "kcal_e0", "kcal", "kcal at true volume, E0"),
               ("kcal_e1", "kcal_e1", "kcal", "kcal at true volume, E1 (secondary)"))
H3_QUANTITIES = (("volume", "vol", "true_vol_ml"), ("mass", "mass", "mass_true"), ("kcal_e0", "kcal_e0", "kcal_true"), ("kcal_e1", "kcal_e1", "kcal_true"))
H4_QUANTITIES = (("mass", "mass_fn", "mass_g"), ("kcal_e0", "kcal_e0", "kcal"), ("kcal_e1", "kcal_e1", "kcal"))
CELL_COLS = ["n", "n_fam", "n_fam_draw", "assessed"] + [s + x for s in STATS for x in ("", "_lo", "_hi")]


class FreezeError(RuntimeError):
    """FREEZE.json is missing, invalid, or differs from the files on disk."""


# ============================================================================ formatting ==========================================================================
def fnum(x) -> str:
    """Fixed number format of every csv: 12 significant digits (the independent check recomputes at 1e-9); None and non-finite values are empty."""
    if x is None:
        return ""
    if isinstance(x, (bool, np.bool_)):
        return "1" if x else "0"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    x = float(x)
    if not math.isfinite(x):
        return ""
    s = format(x, ".12g")
    return "0" if s in ("-0", "0") else s


def write_csv(path, rows, cols, notice=None):
    with open(path, "w", newline="") as f:
        if notice:
            f.write(f"# {notice}\n")
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c) if isinstance(r.get(c), str) else fnum(r.get(c)) for c in cols])


def jclean(o):
    if isinstance(o, dict):
        return {str(k): jclean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jclean(v) for v in o]
    if isinstance(o, (float, np.floating)):
        x = float(o)
        return float(format(x, ".12g")) if math.isfinite(x) else None
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def jdump(o) -> str:
    return json.dumps(jclean(o), indent=1) + "\n"


def fmt(v, d=1) -> str:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return ""
    s = f"{v:.{d}f}"
    return s[1:] if s.startswith("-") and float(s) == 0.0 else s


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


# ============================================================================ FREEZE.json, commit, pipeline =======================================================
_TOKEN = object()


class ValidatedFreeze:
    """A FREEZE.json whose file list has been checked against the disk.  Created only by `validate_freeze`; `heldout_guards_lifted` accepts nothing else."""

    def __init__(self, token, record: dict, file_sha256: str, n_files: int):
        if token is not _TOKEN:
            raise PermissionError("a ValidatedFreeze can only be created by validate_freeze()")
        self.record, self.sha256, self.n_files = record, file_sha256, n_files


def validate_freeze(root=None, freeze_path=None, required=REQUIRED_FILES) -> ValidatedFreeze:
    """Every sha256 listed in FREEZE.json must equal the file on disk (paths relative to `root`); every name of `required` must be listed.  Raises FreezeError otherwise."""
    root = Path(root) if root else ROOT
    fp = Path(freeze_path) if freeze_path else (root / FREEZE_REL)
    if not fp.is_file():
        raise FreezeError(f"{fp} is missing: the scorer refuses to run without a valid FREEZE.json")
    try:
        rec = json.loads(fp.read_text())
    except ValueError as e:
        raise FreezeError(f"{fp} is not valid json: {e}") from e
    files = rec.get("files")
    if not isinstance(files, dict) or not files:
        raise FreezeError("FREEZE.json lists no files")
    unlisted = [r for r in required if r not in files]
    if unlisted:
        raise FreezeError(f"FREEZE.json does not list required file(s): {unlisted}")
    bad = []
    for rel in sorted(files):
        p = root / rel
        got = sha256_file(p) if p.is_file() else None
        if got != files[rel]:
            bad.append((rel, str(files[rel])[:12], (got or "missing")[:12]))
    if bad:
        raise FreezeError(f"{len(bad)} file(s) differ from FREEZE.json (file, listed, on disk): {bad}")
    return ValidatedFreeze(_TOKEN, rec, sha256_file(fp), len(files))


def last_commit_of(rel_path: str, root=None, runner=subprocess.run):
    """Hash of the commit that last touched `rel_path` in the git checkout at `root`; None when `root` is not a checkout or git cannot answer."""
    root = Path(root) if root else ROOT
    try:
        r = runner(["git", "log", "-1", "--format=%H", "--", rel_path], cwd=str(root), capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip() or None


def check_freeze_commit(given: str, root=None, runner=subprocess.run) -> dict:
    """The freeze commit given on the command line is recorded; in a git checkout it must be the commit that last touched FREEZE.json."""
    root = Path(root) if root else ROOT
    g = (given or "").strip().lower()
    if len(g) < 7 or any(c not in "0123456789abcdef" for c in g):
        raise FreezeError(f"--freeze-commit must be a git commit hash (at least 7 hex digits), got {given!r}")
    if not (root / ".git").exists():
        return {"given": g, "git_checkout": False, "last_commit_of_FREEZE_json": None, "match": None}
    actual = last_commit_of(FREEZE_REL, root, runner)
    if actual is None:
        raise FreezeError("this directory is a git checkout but git cannot name the commit that last touched FREEZE.json (is it committed?)")
    if not actual.startswith(g):
        raise FreezeError(f"--freeze-commit {g} is not the commit that last touched FREEZE.json ({actual})")
    return {"given": g, "git_checkout": True, "last_commit_of_FREEZE_json": actual, "match": True}


def verify_pipeline(rec: dict, root=None) -> dict:
    """The frozen pipeline's fingerprint and data files, as recorded in FREEZE.json (`pipeline`), against the live ones; raises FreezeError on a difference."""
    root = Path(root) if root else ROOT
    want = rec.get("pipeline") or {}
    out = {"data": {}, "fingerprint": {"expected": want.get("fingerprint")}}
    for rel, h in sorted((want.get("data_sha256") or {}).items()):
        p = root / rel
        got = sha256_file(p) if p.is_file() else None
        out["data"][rel] = {"expected": h, "actual": got, "match": got == h}
    from synth_learn.rm_features import pipeline_fingerprint
    out["fingerprint"]["actual"] = pipeline_fingerprint()
    out["fingerprint"]["match"] = out["fingerprint"]["actual"] == want.get("fingerprint")
    out["all_match"] = bool(out["fingerprint"]["match"] and out["data"] and all(v["match"] for v in out["data"].values()))
    if not out["all_match"]:
        raise FreezeError(f"the frozen pipeline differs from the one recorded in FREEZE.json: {json.dumps(out)[:600]}")
    return out


@contextlib.contextmanager
def heldout_guards_lifted(freeze):
    """Lifts the one guard that stands between the function and a TEST category name: `par_kcal_e100.check_name` (called first by par_kcal_price.price_modes and by
    par_kcal_e100.lookup) reads the Guard object stored in `par_kcal_e100._GUARD["g"]`.  Inside this context that entry is an EMPTY Guard (no name is refused); on exit the
    previous state (the loaded guard, or no entry) is restored, also when an exception leaves the block.  Requires a ValidatedFreeze, i.e. FREEZE.json has been validated.
    The development code itself is not edited; no other guard exists on the path (par_kcal_truth.price_true_volume and par_kcal_est.prepare have none)."""
    if not isinstance(freeze, ValidatedFreeze):
        raise PermissionError("the TEST-name guard is lifted only with a validated FREEZE.json")
    had, old = "g" in E100._GUARD, E100._GUARD.get("g")
    E100._GUARD["g"] = T.Guard([], [])
    try:
        yield
    finally:
        if had:
            E100._GUARD["g"] = old
        else:
            E100._GUARD.pop("g", None)


# ============================================================================ held-out ids and the truth loader ===================================================
def load_heldout_ids(path=None) -> dict:
    d = json.loads(Path(path or HELDOUT_IDS).read_text())
    for k in ("G1", "G2", "G3", "OL"):
        if k not in d:
            raise ValueError(f"heldout_ids.json has no {k}")
    return d


def all_pool_ids(ids: dict) -> list:
    return sorted({e["id"] for k in ("G1", "G2", "G3") for e in ids[k]})


def read_pool_records(pool_path, ids, allowed) -> list:
    """The ONLY reader of the pool index in this module.  Returns exactly the records of `ids` (only the fields of par_kcal_truth._KEEP), sorted by id.  Raises
    PermissionError when `ids` holds an id that is not in `allowed`, KeyError when an id is not in the file.  Every other record is parsed for its id and dropped."""
    want, allow = {str(i) for i in ids}, {str(i) for i in allowed}
    extra = sorted(want - allow)
    if extra:
        raise PermissionError(f"{len(extra)} requested pool id(s) are not on the list of allowed ids (first: {extra[0]})")
    got = {}
    with open(pool_path) as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            rid = r.get("id")
            if rid in want:
                if rid in got:
                    raise ValueError(f"duplicate pool record for {rid}")
                got[rid] = {k: r.get(k) for k in T._KEEP}
    missing = sorted(want - set(got))
    if missing:
        raise KeyError(f"{len(missing)} requested id(s) are not in the pool index (first: {missing[0]})")
    return [got[i] for i in sorted(got)]


def build_objects(records, split_path=None, group_of=None):
    """Object dicts of the records by the SAME helpers as the development loader (par_kcal_truth.make_objects, par_kcal_est.prepare): name-side values (kind, S mass, E0 row,
    ...) come from the frozen calls at the true volume.  Returns (objects with truth, objects without truth).  `group_of`: id -> group label."""
    sp = json.loads(Path(split_path or SPLIT_V2).read_text())
    mesh = {m["id"]: m for m in sp["meshes"]}
    recs = []
    for r in records:
        d = dict(r)
        d["mesh_split"] = (mesh.get(r["id"]) or {}).get("split")
        recs.append(d)
    u = {"objects": recs, "family_of": T.family_map({r["category"] for r in recs}, sp["families"]), "easy_cat_raw": set(), "easy_obj_ids": set()}
    allo = T.make_objects(u)
    truth = [o for o in allo if o["has_truth"]]
    for o in truth:
        o["d_true"] = o["mass_g"] / o["volume_ml"]
    E.prepare(truth)
    add_truth_side(allo)
    for o in allo:
        o["group"] = (group_of or {}).get(o["id"])
    return truth, [o for o in allo if not o["has_truth"]]


def add_truth_side(objs) -> None:
    """kcal per 100 g of the object's own sheet values (the truth of the kcal-per-100-g lines); None without a kcal value."""
    for o in objs:
        o["kcal100_own"] = 100.0 * o["kcal"] / o["mass_g"] if (o.get("has_truth") and math.isfinite(o["kcal"])) else None


def price_objects(objs, table) -> None:
    """The function at the TRUE volume in all three modes (shared frozen S call and lookups)."""
    for o in objs:
        o["modes"] = P.price_modes(o["name"], o["volume_ml"], table)


def assert_every_mode_is_S(objs) -> None:
    """No held-out name has a row in the frozen table: every mode is the shipped rule S (the freeze text, 4.3)."""
    for o in objs:
        m = o["modes"]
        if any(m[k]["density_source"] != "shipped rule" for k in MODES) or not (m["dsh"]["mass_g"] == m["d"]["mass_g"] == m["s"]["mass_g"]):
            raise AssertionError(f"object {o['id']} (name {o['name']!r}) has a row in the frozen table: the held-out names must be priced by the shipped rule in every mode")


# ============================================================================ statistics ===========================================================================
def ape_signed(p, t):
    if p is None or t is None or not (math.isfinite(p) and math.isfinite(t) and t > 0):
        return None, None
    return 100.0 * abs(p / t - 1.0), 100.0 * (p / t - 1.0)


def valid_pairs(pred, truth):
    p = np.array([np.nan if x is None else x for x in pred], float)
    t = np.array([np.nan if x is None else x for x in truth], float)
    return p, t, np.isfinite(p) & np.isfinite(t) & (t > 0)


def share_draws(labels, B):
    """(inv, F, counts): the family draws of a whole cell (K3 convention: the families of every item of the cell, so that all lines and both arms of a pair share them)."""
    inv, F = T._factorize(list(labels))
    return inv, F, T._draw_counts(F, B, SEED)


def cell_stats(pred, truth, labels, B, draws=None):
    """Median / mean / 90th percentile of APE and median signed error with 95 % family-bootstrap intervals (generator numpy.random.default_rng(SEED), fresh per cell).
    pred, truth, labels are aligned over the items of the cell.  `draws` None: the families are those of the valid items (K0a convention); else the draws of the whole cell."""
    p, t, ok = valid_pairs(pred, truth)
    if not ok.any():
        return None
    ape, sg = 100.0 * np.abs(p[ok] / t[ok] - 1.0), 100.0 * (p[ok] / t[ok] - 1.0)
    if draws is None:
        inv, F = T._factorize([x for x, k in zip(labels, ok) if k])
        counts = T._draw_counts(F, B, SEED)
    else:
        inv_all, F, counts = draws
        inv = inv_all[ok]
    with np.errstate(invalid="ignore", divide="ignore"):
        st = T.stats_from_counts(ape, sg, inv, counts)
    keep = counts[:, inv].sum(axis=1) > 0                       # a resample that draws no family with a valid item has no statistic (as in stage K0b): it is left out
    pt = T.point_stats(ape, sg)
    n_fam = int(len(np.unique(inv)))
    out = {"n": int(ok.sum()), "n_fam": n_fam, "n_fam_draw": int(F), "assessed": "yes" if n_fam >= MIN_FAM else NOT_ASSESSED}
    for k in STATS:
        out[k], out[k + "_lo"], out[k + "_hi"] = float(pt[k]), float(np.percentile(st[k][keep], 2.5)), float(np.percentile(st[k][keep], 97.5))
    return out


def paired_cell(pred_a, pred_b, truth, labels, draws):
    """A minus B on the items where both are valid, same family draws for both arms (the words of stage K1: BETTER / WORSE / DISAGREE / NO RESOLVABLE DIFFERENCE;
    a cell with fewer than 5 families gets no word)."""
    pa, ta, oka = valid_pairs(pred_a, truth)
    pb, tb, okb = valid_pairs(pred_b, truth)
    ok = oka & okb
    if not ok.any():
        return None
    ape_a, ape_b = 100.0 * np.abs(pa[ok] / ta[ok] - 1.0), 100.0 * np.abs(pb[ok] / tb[ok] - 1.0)
    inv_all, F, counts = draws
    inv = inv_all[ok]
    d = ape_a - ape_b
    with np.errstate(invalid="ignore", divide="ignore"):
        ma = T.stats_from_counts(ape_a, ape_a, inv, counts)["median_ape"]
        mb = T.stats_from_counts(ape_b, ape_b, inv, counts)["median_ape"]
        md = T.stats_from_counts(d, d, inv, counts)["median_ape"]
    keep = counts[:, inv].sum(axis=1) > 0                       # resamples without a valid item are left out (as in stage K0b)
    ci_dm = [float(np.percentile((ma - mb)[keep], 2.5)), float(np.percentile((ma - mb)[keep], 97.5))]
    ci_md = [float(np.percentile(md[keep], 2.5)), float(np.percentile(md[keep], 97.5))]
    p_dm, p_md = float(np.median(ape_a) - np.median(ape_b)), float(np.median(d))
    rule = E100.word(p_dm, ci_dm, p_md)                          # the word rule of stages K1 and K2 (DISAGREE / BETTER / WORSE / NO RESOLVABLE DIFFERENCE)
    n_fam = int(len(np.unique(inv)))
    return {"n": int(ok.sum()), "n_fam": n_fam, "n_fam_draw": int(F), "assessed": "yes" if n_fam >= MIN_FAM else NOT_ASSESSED,
            "median_ape_A": float(np.median(ape_a)), "median_ape_B": float(np.median(ape_b)),
            "diff_of_medians": p_dm, "diff_of_medians_lo": ci_dm[0], "diff_of_medians_hi": ci_dm[1],
            "median_of_diffs": p_md, "median_of_diffs_lo": ci_md[0], "median_of_diffs_hi": ci_md[1], "rule_word": rule, "word": rule if n_fam >= MIN_FAM else NOT_ASSESSED,
            "n_same_value": int(np.sum(pa[ok] == pb[ok]))}


def coverage_stats(covered, labels, B):
    """Share of covered items with the 95 % percentile interval over B resamples of whole families (fresh default_rng(SEED))."""
    cov = np.asarray(covered, float)
    inv, F = T._factorize(list(labels))
    counts = T._draw_counts(F, B, SEED)
    cov_f = np.bincount(inv, weights=cov, minlength=F)
    n_f = np.bincount(inv, minlength=F).astype(float)
    share = (counts @ cov_f) / (counts @ n_f)
    return {"n": int(len(cov)), "n_fam": int(F), "assessed": "yes" if F >= MIN_FAM else NOT_ASSESSED, "n_covered": int(cov.sum()), "share": float(cov.sum() / len(cov)),
            "ci_lo": float(np.percentile(share, 2.5)), "ci_hi": float(np.percentile(share, 97.5))}


# ============================================================================ H1 ===================================================================================
def h1_rows(objs, fn_mode) -> list:
    rows = []
    for o in sorted(objs, key=lambda o: (GROUP_ORDER.get(o["group"], 9), str(o["id"]))):
        m = o["modes"]
        f = m[fn_mode]
        r = {"group": o["group"], "id": o["id"], "category": o["category"], "name": o["name"], "family": o["family"], "mass_suspect": o["mass_suspect"],
             "pool_split": o.get("mesh_split") or "", "kind": f["shipped_kind"], "fn_mode": fn_mode, "density_source": f["density_source"],
             "volume_ml": o["volume_ml"], "mass_g": o["mass_g"], "kcal": o["kcal"] if math.isfinite(o["kcal"]) else None, "kcal100_own": o["kcal100_own"],
             "d_true": o["d_true"], "d_s": m["s"]["mass_g"] / o["volume_ml"], "mass_fn": f["mass_g"], "mass_s": m["s"]["mass_g"], "mass_dsh": m["dsh"]["mass_g"],
             "mass_d": m["d"]["mass_g"], "kcal100_e0": f["kcal100_e0"], "kcal100_e1": f["kcal100_e1"], "kcal_e0": f["kcal_e0"], "kcal_e1": f["kcal_e1"]}
        for tag, pc, tc in (("mass", "mass_fn", "mass_g"), ("k100e0", "kcal100_e0", "kcal100_own"), ("k100e1", "kcal100_e1", "kcal100_own"),
                            ("kcale0", "kcal_e0", "kcal"), ("kcale1", "kcal_e1", "kcal")):
            r[f"{tag}_ape"], r[f"{tag}_signed"] = ape_signed(r[pc], r[tc])
        rows.append(r)
    return rows


H1_OBJECT_COLS = ["group", "id", "category", "name", "family", "mass_suspect", "pool_split", "kind", "fn_mode", "density_source", "volume_ml", "mass_g", "kcal", "kcal100_own",
                  "d_true", "d_s", "mass_fn", "mass_s", "mass_dsh", "mass_d", "kcal100_e0", "kcal100_e1", "kcal_e0", "kcal_e1", "mass_ape", "mass_signed", "k100e0_ape",
                  "k100e0_signed", "k100e1_ape", "k100e1_signed", "kcale0_ape", "kcale0_signed", "kcale1_ape", "kcale1_signed"]


def select_rows(rows, members, line):
    return [r for r in rows if r["group"] in members and (line == "with_suspect" or not r["mass_suspect"])]


def h1_cells(rows, sets, B) -> list:
    cells = []
    for gname, members in sets:
        for line in ("primary", "with_suspect"):
            sel = select_rows(rows, members, line)
            for kind in ["all"] + sorted({r["kind"] for r in sel}):
                sub = sel if kind == "all" else [r for r in sel if r["kind"] == kind]
                for mname, pc, tc, _ in H1_MEASURES:
                    c = cell_stats([r[pc] for r in sub], [r[tc] for r in sub], [r["family"] for r in sub], B)
                    if c is not None:
                        cells.append({"group": gname, "line": line, "kind": kind, "measure": mname, **c})
    return cells


def _gmean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def h1_categories(rows) -> list:
    out = []
    for g in sorted({r["group"] for r in rows}, key=lambda g: GROUP_ORDER.get(g, 9)):
        for cat in sorted({r["category"] for r in rows if r["group"] == g}):
            sub = [r for r in rows if r["group"] == g and r["category"] == cat]
            prim = [r for r in sub if not r["mass_suspect"]]
            lm = [math.log(r["mass_fn"] / r["mass_g"]) for r in prim]
            k0 = [math.log(r["kcal100_e0"] / r["kcal100_own"]) for r in prim if r["kcal100_own"] and r["kcal100_e0"]]
            k1 = [math.log(r["kcal100_e1"] / r["kcal100_own"]) for r in prim if r["kcal100_own"] and r["kcal100_e1"]]
            out.append({"group": g, "category": cat, "name": sub[0]["name"], "family": sub[0]["family"], "n": len(prim), "n_suspect": len(sub) - len(prim),
                        "kinds": ";".join(sorted({r["kind"] for r in sub})), "d_true_gmean": _gmean([r["d_true"] for r in prim]), "d_s_gmean": _gmean([r["d_s"] for r in prim]),
                        "mass_bias_pct": 100.0 * (math.exp(sum(lm) / len(lm)) - 1.0) if lm else None,
                        "mass_median_ape": float(np.median([r["mass_ape"] for r in prim])) if prim else None,
                        "kcal100_e0_bias_pct": 100.0 * (math.exp(sum(k0) / len(k0)) - 1.0) if k0 else None,
                        "kcal100_e1_bias_pct": 100.0 * (math.exp(sum(k1) / len(k1)) - 1.0) if k1 else None})
    return out


# ============================================================================ H2 ===================================================================================
class _FrozenVar:
    """Stands in for par_kcal_est.Fit: `E.shrink_weight(fit, X, n)` only asks `fit.variance(X)`; here that is the FROZEN (t2, s2) of the table."""

    def __init__(self, t2, s2):
        self._v = (float(t2), float(s2))

    def variance(self, X):
        return self._v


def h2_build_rows(src_objs, t2, s2) -> dict:
    """Rows of the frozen recipe (par_kcal_price.build_table) from `src_objs` (non-suspect objects only), with the frozen t2 and s2: n, d_row (geometric mean of the true
    densities), d_s (the S density), m (mean ln(true / S)), w = n t2 / (n t2 + s2) by par_kcal_est.shrink_weight, d_shrunk = d_s exp(w m); key = norm(pool name)."""
    stub, by = _FrozenVar(t2, s2), defaultdict(list)
    for o in sorted((o for o in src_objs if not o["mass_suspect"]), key=lambda o: str(o["id"])):
        by[o["category"]].append(o)
    rows = {}
    for cat in sorted(by):
        lst = by[cat]
        n = len(lst)
        d_s = lst[0]["d_eff"]
        m = sum(math.log(o["d_true"] / o["d_eff"]) for o in lst) / n
        w = E.shrink_weight(stub, "S", n)
        key = P.norm_name(lst[0]["name"])
        if key in rows:
            raise ValueError(f"two categories normalise to the same key {key!r}")
        rows[key] = {"category": cat, "name": lst[0]["name"], "n": n, "d_row": _gmean([o["d_true"] for o in lst]), "d_s": d_s, "m": m, "w": w, "d_shrunk": d_s * math.exp(w * m)}
    return rows


def h2_score(rows, scored_objs, t2, s2, skipped=None) -> list:
    """Per scored object: mass in modes dsh, d, s (the H2 rows as the table), APE, the differences dsh minus s and d minus s.  An object whose name has no H2 row (all G3
    objects of its category were suspect or absent) is not scored; its id goes to `skipped` and is reported."""
    mini = {"version": "H2 rows from the G3 objects only (frozen recipe, frozen t2 and s2)", "rows": rows, "t2": t2, "s2": s2}
    out = []
    for o in sorted(scored_objs, key=lambda o: str(o["id"])):
        key = P.norm_name(o["name"])
        if key not in rows:
            if skipped is not None:
                skipped.append(o["id"])
            continue
        res = P.price_modes(o["name"], o["volume_ml"], mini)
        row = rows[key]
        r = {"id": o["id"], "category": o["category"], "name": o["name"], "family": o["family"], "mass_suspect": o["mass_suspect"], "n_rows": row["n"], "d_row": row["d_row"],
             "d_s_row": row["d_s"], "m": row["m"], "w": row["w"], "d_shrunk": row["d_shrunk"], "volume_ml": o["volume_ml"], "mass_g": o["mass_g"]}
        for mode in MODES:
            r[f"mass_{mode}"] = res[mode]["mass_g"]
            r[f"ape_{mode}"] = ape_signed(res[mode]["mass_g"], o["mass_g"])[0]
        r["diff_dsh_minus_s"], r["diff_d_minus_s"] = r["ape_dsh"] - r["ape_s"], r["ape_d"] - r["ape_s"]
        r["improves_dsh"], r["improves_d"] = int(r["diff_dsh_minus_s"] < 0), int(r["diff_d_minus_s"] < 0)
        out.append(r)
    return out


H2_OBJECT_COLS = ["id", "category", "name", "family", "mass_suspect", "n_rows", "d_row", "d_s_row", "m", "w", "d_shrunk", "volume_ml", "mass_g", "mass_dsh", "mass_d", "mass_s",
                  "ape_dsh", "ape_d", "ape_s", "diff_dsh_minus_s", "diff_d_minus_s", "improves_dsh", "improves_d"]


def h2_summary(rows, objs, t2, s2, label) -> dict:
    out = {"what": label, "frozen_t2": t2, "frozen_s2": s2,
           "rows": [{"key": k, **v} for k, v in sorted(rows.items())],
           "descriptive_only": "descriptive only: four categories cannot carry a family interval (no interval, no word)", "lines": {}}
    for line in ("primary", "with_suspect"):
        sel = [r for r in objs if line == "with_suspect" or not r["mass_suspect"]]
        if not sel:
            continue

        def cnt(col, op):
            return int(sum(1 for r in sel if op(r[col])))

        out["lines"][line] = {"n_objects": len(sel), "by_category": dict(sorted(Counter(r["category"] for r in sel).items())),
                              "median_ape": {m: float(np.median([r[f"ape_{m}"] for r in sel])) for m in MODES},
                              "median_of_diffs_dsh_minus_s": float(np.median([r["diff_dsh_minus_s"] for r in sel])),
                              "median_of_diffs_d_minus_s": float(np.median([r["diff_d_minus_s"] for r in sel])),
                              "n_improve_dsh": cnt("diff_dsh_minus_s", lambda x: x < 0), "n_equal_dsh": cnt("diff_dsh_minus_s", lambda x: x == 0),
                              "n_worse_dsh": cnt("diff_dsh_minus_s", lambda x: x > 0), "n_improve_d": cnt("diff_d_minus_s", lambda x: x < 0),
                              "n_equal_d": cnt("diff_d_minus_s", lambda x: x == 0), "n_worse_d": cnt("diff_d_minus_s", lambda x: x > 0)}
    return out


def h2_standin_split(objs) -> tuple:
    """Dry run only: development stand-ins for (G3, G1 of the four categories): in the four categories with the most primary objects (at least 4), the last three objects by id
    are 'scored', the others build the rows."""
    prim = [o for o in objs if not o["mass_suspect"]]
    cnt = Counter(o["category"] for o in prim)
    cats = [c for c, n in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])) if n >= 4][:4]
    src, scored = [], []
    for c in sorted(cats):
        lst = sorted((o for o in prim if o["category"] == c), key=lambda o: str(o["id"]))
        src += lst[:-3]
        scored += lst[-3:]
    return src, scored


# ============================================================================ H3 ===================================================================================
def read_arm_file(path) -> list:
    with open(path, newline="") as f:
        rd = csv.reader(f)
        try:
            header = next(rd)
        except StopIteration:
            raise ValueError(f"{path} is empty") from None
        if ",".join(header) != ARM_HEADER:
            raise ValueError(f"{path}: the header line is not the schema header of results/voldial/test/arm_volumes_schema.md")
        return [dict(zip(header, r)) for r in rd if r]


def _text(s) -> str:
    return " ".join(str(s).lower().replace("_", " ").replace("-", " ").split())


def select_arm_rows(rows, which, group_of, ol_ids, scene_of, cat_of, counts):
    """Rows of rung B, capture T0, masks gt / sam, sensors ip / v3b.  which='test': every such row must belong to an object of `group_of` (G1) or to `ol_ids` (the open-licence
    object), else ValueError.  which='dev': rows of objects of `group_of` (G2) are taken, every other row is ignored (counted).  Scene and category are checked against the
    frozen id list; the category and name used for pricing never come from the row's item_name."""
    used = []
    for r in rows:
        counts["rows_total"] += 1
        if r["rung"] != "B" or r["capture"] != "T0" or r["masks"] not in MASKS or r["sensor"] not in SENSORS:
            counts["rows_other_rung_capture_masks_sensor"] += 1
            continue
        obj = r["object"]
        if obj in group_of:
            g = group_of[obj]
        elif which == "test" and obj in ol_ids:
            g = "OL"
        elif which == "dev":
            counts["rows_ignored_other_objects"] += 1
            continue
        else:
            raise ValueError(f"the TEST rows hold a row of object {obj}, which is neither in G1 nor the open-licence object")
        if r["split"] != ("TEST" if which == "test" else "DEV"):
            raise ValueError(f"row of {obj}: split {r['split']!r} in the {which} file")
        if scene_of.get(obj) != r["scene"]:
            raise ValueError(f"row of {obj}: scene {r['scene']!r} differs from the frozen id list ({scene_of.get(obj)!r})")
        if _text(cat_of.get(obj)) != _text(r["category"]):                                        # spelling-insensitive (case, '_' and '-'), never the item_name
            raise ValueError(f"row of {obj}: category {r['category']!r} differs from the frozen id list ({cat_of.get(obj)!r})")
        used.append((g, r))
    return used


def h3_items(sel_rows, obj_by_id, fn_mode, table, counts) -> list:
    items = []
    for g, r in sel_rows:
        o = obj_by_id.get(r["object"])
        it = {"group": g, "scene": r["scene"], "object": r["object"], "item_id": r["item_id"], "masks": r["masks"], "sensor": r["sensor"], "category": r["category"],
              "true_vol_ml": float(r["true_vol_ml"]), "arms": {}}
        if o is not None:
            it.update(name=o["name"], family=o["family"], mass_suspect=o["mass_suspect"], mass_true=o["mass_g"], kcal_true=o["kcal"] if math.isfinite(o["kcal"]) else None)
            counts["max_rel_diff_true_vol_vs_pool"] = max(counts.get("max_rel_diff_true_vol_vs_pool", 0.0), abs(it["true_vol_ml"] / o["volume_ml"] - 1.0))
        else:
            it.update(name=None, family=str(r["category"]), mass_suspect=0, mass_true=None, kcal_true=None)
            counts["items_without_truth_object"] += 1
        for arm in ARMS:
            s = r[arm].strip()
            v = float(s) if s != "" else float("nan")
            if not (math.isfinite(v) and v > 0):
                counts[f"empty_arm_cells|{arm}|{r['masks']}|{r['sensor']}"] += 1
                it["arms"][arm] = None
                continue
            a = {"vol": v}
            if o is not None:
                p = P.price_modes(o["name"], v, table)[fn_mode]
                a.update(mass=p["mass_g"], kcal_e0=p["kcal_e0"], kcal_e1=p["kcal_e1"], density_source=p["density_source"], kind=p["shipped_kind"])
            it["arms"][arm] = a
        items.append(it)
    items.sort(key=lambda it: (GROUP_ORDER.get(it["group"], 9), it["masks"], it["sensor"], it["scene"], it["object"], str(it["item_id"])))
    return items


H3_ITEM_COLS = ["group", "scene", "object", "item_id", "category", "name", "family", "mass_suspect", "masks", "sensor", "arm", "true_vol_ml", "vol_ml", "vol_ape", "vol_signed",
                "vol_ln", "mass_g", "mass_true", "mass_ape", "mass_signed", "kcal_e0", "kcal_e1", "kcal_true", "kcal_e0_ape", "kcal_e0_signed", "kcal_e1_ape", "kcal_e1_signed",
                "density_source", "kind"]


def h3_item_rows(items) -> list:
    out = []
    for it in items:
        for arm in ARMS:
            a = it["arms"][arm]
            if a is None:
                continue
            r = {"group": it["group"], "scene": it["scene"], "object": it["object"], "item_id": it["item_id"], "category": it["category"], "name": it["name"] or "",
                 "family": it["family"], "mass_suspect": it["mass_suspect"], "masks": it["masks"], "sensor": it["sensor"], "arm": arm, "true_vol_ml": it["true_vol_ml"],
                 "vol_ml": a["vol"], "mass_g": a.get("mass"), "mass_true": it["mass_true"], "kcal_e0": a.get("kcal_e0"), "kcal_e1": a.get("kcal_e1"), "kcal_true": it["kcal_true"],
                 "density_source": a.get("density_source") or "", "kind": a.get("kind") or ""}
            r["vol_ape"], r["vol_signed"] = ape_signed(a["vol"], it["true_vol_ml"])
            r["vol_ln"] = math.log(a["vol"] / it["true_vol_ml"])
            r["mass_ape"], r["mass_signed"] = ape_signed(a.get("mass"), it["mass_true"])
            r["kcal_e0_ape"], r["kcal_e0_signed"] = ape_signed(a.get("kcal_e0"), it["kcal_true"])
            r["kcal_e1_ape"], r["kcal_e1_signed"] = ape_signed(a.get("kcal_e1"), it["kcal_true"])
            out.append(r)
    return out


def _cell_items(items, members, line, masks, sensor):
    return [it for it in items if it["group"] in members and it["masks"] == masks and it["sensor"] == sensor and (line == "with_suspect" or not it["mass_suspect"])]


def arm_label(arm, fn_mode) -> str:
    return {"C1": "C1 owner's primary arm (blend, w 0.75)", "C2": "C2 plane closing",
            "R0": "R0 shipped gate volume" + (": the function = the shipped rule on the shipped gate's volume" if fn_mode in ("s", "dsh") else ""),
            "R1": "R1 forced carve volume"}[arm]


def h3_cells(items, sets, B, fn_mode):
    cells, paired = [], []
    for gname, members in sets:
        for line in ("primary", "with_suspect"):
            for masks in MASKS:
                for sensor in SENSORS:
                    ci = _cell_items(items, members, line, masks, sensor)
                    if not ci:
                        continue
                    labels = [it["family"] for it in ci]
                    draws = share_draws(labels, B)
                    for arm in ARMS:
                        for qname, pk, tk in H3_QUANTITIES:
                            if qname != "volume" and gname == "OL":
                                continue
                            pred = [(it["arms"][arm] or {}).get(pk) for it in ci]
                            truth = [it[tk] for it in ci]
                            c = cell_stats(pred, truth, labels, B, draws)
                            if c is not None:
                                cells.append({"group": gname, "line": line, "masks": masks, "sensor": sensor, "arm": arm, "quantity": qname, "label": arm_label(arm, fn_mode), **c})
                    if gname == "OL":
                        continue
                    for qname, pk, tk in (("mass", "mass", "mass_true"), ("kcal_e0", "kcal_e0", "kcal_true")):
                        a = [(it["arms"]["C1"] or {}).get(pk) for it in ci]
                        b = [(it["arms"]["R0"] or {}).get(pk) for it in ci]
                        c = paired_cell(a, b, [it[tk] for it in ci], labels, draws)
                        if c is not None:
                            paired.append({"group": gname, "line": line, "masks": masks, "sensor": sensor, "quantity": qname, "A": "function on C1", "B": "function on R0", **c})
    return cells, paired


H3_CELL_COLS = ["group", "line", "masks", "sensor", "arm", "quantity", "label"] + CELL_COLS
H3_PAIRED_COLS = ["group", "line", "masks", "sensor", "quantity", "A", "B", "n", "n_fam", "n_fam_draw", "assessed", "median_ape_A", "median_ape_B", "diff_of_medians",
                  "diff_of_medians_lo", "diff_of_medians_hi", "median_of_diffs", "median_of_diffs_lo", "median_of_diffs_hi", "rule_word", "word", "n_same_value"]


# ============================================================================ H4 ===================================================================================
def load_resid(path=None, hw=None) -> dict:
    """column -> finite values of results/par_kcal/frozen/resid_true_volume.csv (the residuals of the stage at true volume)."""
    with open(path or RESID_CSV, newline="") as f:
        rd = csv.DictReader(f)
        cols = {c: [] for c in rd.fieldnames}
        text_cols = set()
        for r in rd:
            for c, v in r.items():
                if v in ("", None) or c in text_cols:
                    continue
                try:
                    cols[c].append(float(v))
                except ValueError:
                    text_cols.add(c)                          # id, category, name, family, seen_source: not residuals
    return {c: np.array(v, float) for c, v in cols.items() if c not in text_cols}


def load_volerr(path=None) -> dict:
    """(arm, sensor, masks) -> ln(reported / true volume) of the DEV items (results/par_kcal/frozen/vol_logerr_dev.csv)."""
    out = defaultdict(list)
    with open(path or VOLERR_CSV, newline="") as f:
        for r in csv.DictReader(f):
            out[(r["arm"], r["sensor"], r["masks"])].append(float(r["ln_ratio"]))
    return {k: np.array(v, float) for k, v in out.items()}


def conv_h(hw, resid, volerr, sensor, quantity, source, arm="C1", masks="gt") -> float:
    """Convolved half-width of the volume arm and the stage: P.conv_halfwidth(L, R, 0.8); L = the frozen volume log-errors of the same arm, sensor and mask source,
    R = the stage residuals of the half-width entry (quantity, source)."""
    col = hw["half_widths"][f"{quantity}|{source}"]["residual_column"]
    return P.conv_halfwidth(volerr[(arm, sensor, masks)], resid[col], LEVEL)


def h4_true_volume(rows, sets, hw, B) -> list:
    out = []
    for gname, members in sets:
        for line in ("primary", "with_suspect"):
            sel = select_rows(rows, members, line)
            for q, pc, tc in H4_QUANTITIES:
                it = [r for r in sel if r[pc] is not None and r[tc] is not None and r[tc] > 0]
                if not it:
                    continue
                cov, hs = [], []
                for r in it:
                    h = P.half_width_of(hw, q, r["density_source"])
                    lo, hi = P.range_for(r[pc], h)
                    cov.append(lo <= r[tc] <= hi)
                    hs.append(h)
                out.append({"group": gname, "line": line, "basis": "true volume", "quantity": q, "source": "+".join(sorted({r["density_source"] for r in it})),
                            "h": hs[0] if len(set(hs)) == 1 else None, **coverage_stats(cov, [r["family"] for r in it], B)})
    return out


def h4_pipeline(items, sets, hw, resid, volerr, B) -> list:
    out = []
    for gname, members in sets:
        if gname == "OL":
            continue
        for line in ("primary", "with_suspect"):
            for sensor in SENSORS:
                sel = [it for it in _cell_items(items, members, line, "gt", sensor) if it["arms"]["C1"] is not None]
                for q, pk, tk in (("mass", "mass", "mass_true"), ("kcal_e0", "kcal_e0", "kcal_true"), ("kcal_e1", "kcal_e1", "kcal_true")):
                    it = [x for x in sel if x["arms"]["C1"].get(pk) is not None and x[tk] is not None and x[tk] > 0]
                    if not it:
                        continue
                    cov, hs = [], []
                    for x in it:
                        h = conv_h(hw, resid, volerr, sensor, q, x["arms"]["C1"]["density_source"])
                        lo, hi = P.range_for(x["arms"]["C1"][pk], h)
                        cov.append(lo <= x[tk] <= hi)
                        hs.append(h)
                    out.append({"group": gname, "line": line, "basis": f"C1 T0 gt {sensor}", "quantity": q,
                                "source": "+".join(sorted({x["arms"]["C1"]["density_source"] for x in it})), "h": hs[0] if len(set(hs)) == 1 else None,
                                **coverage_stats(cov, [x["family"] for x in it], B)})
    return out


H4_COLS = ["group", "line", "basis", "quantity", "source", "h", "n", "n_fam", "assessed", "n_covered", "share", "ci_lo", "ci_hi"]


# ============================================================================ endpoints and rendering ==============================================================
def _find(rows, **kw):
    for r in rows:
        if all(r.get(k) == v for k, v in kw.items()):
            return r
    return None


def endpoints(res, together) -> dict:
    p1 = _find(res["h1_cells"], group=together, line="primary", kind="all", measure="mass")
    p3 = _find(res["h4"], group=together, line="primary", basis="true volume", quantity="mass")
    keep = lambda c: None if c is None else {k: c[k] for k in ("n", "n_fam", "assessed", "median_ape", "median_ape_lo", "median_ape_hi") if k in c}  # noqa: E731
    p2 = {s: keep(_find(res["h3_cells"], group=together, line="primary", masks="gt", sensor=s, arm="C1", quantity="kcal_e0")) for s in SENSORS}
    return {"P1": {"what": f"H1: median APE of the mass at true volume, {together}, primary line (no mass_suspect object)", "cell": keep(p1)},
            "P2": {"what": f"H3: median APE of kcal E0 with arm C1 at T0, ground-truth masks, {together}, primary line, each sensor", "cells": p2},
            "P3": {"what": f"H4: coverage of the 80 % mass range at true volume, {together}, primary line",
                   "cell": None if p3 is None else {k: p3[k] for k in ("n", "n_fam", "assessed", "n_covered", "share", "ci_lo", "ci_hi", "h")}},
            "planner_expectation": PLANNER_EXPECTATION}


def _nf(c):
    return f"{c['n_fam']} ({NOT_ASSESSED})" if c["n_fam"] < MIN_FAM else str(c["n_fam"])


def _one(c, k):
    return f"{fmt(c[k])} [{fmt(c[k + '_lo'])}, {fmt(c[k + '_hi'])}]"


def cell_md(label, c) -> str:
    return f"| {label} | {c['n']} | {_nf(c)} | {_one(c, 'median_ape')} | {_one(c, 'mean_ape')} | {_one(c, 'p90_ape')} | {_one(c, 'median_signed')} |"


CELL_HDR = "| line | n obj | n fam | median APE [95% CI] | mean APE [95% CI] | p90 APE [95% CI] | median signed [95% CI] |\n|---|---|---|---|---|---|---|"


def render_md(res, notice, meta) -> str:
    ep, tog = res["endpoints"], meta["together"]
    L = [f"# {notice}" if notice else "# Held-out scoring of track PAR/kcal (docs/KCAL_STAGE.md section 4.4)", ""]
    if notice:
        L += [f"This is a dry run: {notice}.  It is not a result about any held-out object.", ""]
    L += ["APE = 100 |predicted / true - 1| in percent; signed = 100 (predicted / true - 1).  Intervals: 95 % percentile bootstrap over whole families (families by SPLIT_v2.json), "
          f"{meta['B']} resamples, numpy.random.default_rng({SEED}), a fresh generator per cell.  A cell with fewer than 5 families is printed with its numbers and marked as not "
          "assessed (no word).  Primary lines leave out mass_suspect objects; the second line holds them.  kcal truth = the sheet kcal, the dataset's own FNDDS code times the weight: "
          "every kcal figure is agreement with that table.", "", "## Primary endpoints (named in the freeze text, 4.4)", "",
          "| endpoint | what | value | n | n fam |", "|---|---|---|---|---|"]
    c = ep["P1"]["cell"]
    L.append(f"| P1 | {ep['P1']['what']} | {_one(c, 'median_ape')} | {c['n']} | {_nf(c)} |" if c else f"| P1 | {ep['P1']['what']} | none | 0 | 0 |")
    for s in SENSORS:
        c = ep["P2"]["cells"][s]
        L.append(f"| P2 ({s}) | {ep['P2']['what']} | {_one(c, 'median_ape')} | {c['n']} | {_nf(c)} |" if c else f"| P2 ({s}) | {ep['P2']['what']} | none | 0 | 0 |")
    c = ep["P3"]["cell"]
    L.append(f"| P3 | {ep['P3']['what']} | {fmt(100 * c['share'])} % [{fmt(100 * c['ci_lo'])}, {fmt(100 * c['ci_hi'])}] ({c['n_covered']} of {c['n']}; h {fmt(c['h'], 3)}) | {c['n']} | "
             f"{c['n_fam'] if c['n_fam'] >= MIN_FAM else str(c['n_fam']) + ' (' + NOT_ASSESSED + ')'} |" if c else f"| P3 | {ep['P3']['what']} | none | 0 | 0 |")
    L += ["", ep["planner_expectation"], "", f"Reference from development, next to P1: NEW FOOD, S, {fmt(REF_NEW_FOOD['median_ape'])} [{fmt(REF_NEW_FOOD['ci'][0])}, {fmt(REF_NEW_FOOD['ci'][1])}] "
          f"(stage K1, {REF_NEW_FOOD['n']} primary objects, {REF_NEW_FOOD['n_fam']} families).", "", "## H1 New food at true volume (truth only)", ""]
    for gname, _ in meta["sets_h1"]:
        for mname, _, _, text in H1_MEASURES:
            sub = [x for x in res["h1_cells"] if x["group"] == gname and x["measure"] == mname]
            if not sub:
                continue
            L += [f"### {gname}: {text}", "", CELL_HDR]
            prim = {x["kind"]: x for x in sub if x["line"] == "primary"}
            ws = {x["kind"]: x for x in sub if x["line"] == "with_suspect"}
            for kind in sorted(set(prim) | set(ws), key=lambda k: (k != "all", k)):
                lab = "all objects" if kind == "all" else f"shipped kind {kind}"
                if kind in prim:
                    L.append(cell_md(lab, prim[kind]))
                if kind in ws and (kind not in prim or ws[kind]["n"] != prim[kind]["n"]):
                    L.append(cell_md(f"{lab} (with suspect)", ws[kind]))
            L.append("")
    L += ["### Per category (primary objects; bias = geometric-mean ratio predicted / true minus 1, percent)", "",
          "| group | category | n | n suspect | kinds | true density (gmean) | S density (gmean) | mass bias % | median mass APE | kcal/100 g bias E0 % | kcal/100 g bias E1 % |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["h1_categories"]:
        L.append(f"| {r['group']} | {r['category']} | {r['n']} | {r['n_suspect']} | {r['kinds']} | {fmt(r['d_true_gmean'], 3)} | {fmt(r['d_s_gmean'], 3)} | {fmt(r['mass_bias_pct'])} | "
                 f"{fmt(r['mass_median_ape'])} | {fmt(r['kcal100_e0_bias_pct'])} | {fmt(r['kcal100_e1_bias_pct'])} |")
    h2 = res["h2_summary"]
    L += ["", "## H2 Seen-food confirmation (descriptive only)", "", f"{h2['what']}.  {h2['descriptive_only']}.  Frozen t2 {fmt(h2['frozen_t2'], 4)}, s2 {fmt(h2['frozen_s2'], 4)}.", "",
          "| key | n (rows) | d_row | d_S | m | w | d_shrunk |", "|---|---|---|---|---|---|---|"]
    for r in h2["rows"]:
        L.append(f"| {r['category']} | {r['n']} | {fmt(r['d_row'], 4)} | {fmt(r['d_s'], 4)} | {fmt(r['m'], 4)} | {fmt(r['w'], 4)} | {fmt(r['d_shrunk'], 4)} |")
    L += ["", "| line | n objects | median APE dsh | median APE d | median APE s | n improve dsh / equal / worse | n improve d / equal / worse | median of diffs dsh-s | median of diffs d-s |",
          "|---|---|---|---|---|---|---|---|---|"]
    for line, v in h2["lines"].items():
        L.append(f"| {line} | {v['n_objects']} | {fmt(v['median_ape']['dsh'])} | {fmt(v['median_ape']['d'])} | {fmt(v['median_ape']['s'])} | {v['n_improve_dsh']} / {v['n_equal_dsh']} / {v['n_worse_dsh']} | "
                 f"{v['n_improve_d']} / {v['n_equal_d']} / {v['n_worse_d']} | {fmt(v['median_of_diffs_dsh_minus_s'])} | {fmt(v['median_of_diffs_d_minus_s'])} |")
    L += ["", "## H3 Pipeline volumes (rung B, capture T0; primary line shown, the line with suspect objects is in h3_cells.csv)", ""]
    for gname, _ in meta["sets_h3"]:
        for masks in MASKS:
            for sensor in SENSORS:
                sub = [x for x in res["h3_cells"] if x["group"] == gname and x["masks"] == masks and x["sensor"] == sensor and x["line"] == "primary"]
                if not sub:
                    continue
                L += [f"### {gname}, masks {masks}, sensor {sensor}", "", CELL_HDR]
                for arm in ARMS:
                    for qname, _, _ in H3_QUANTITIES:
                        c = _find(sub, arm=arm, quantity=qname)
                        if c:
                            L.append(cell_md(f"{arm} {qname}", c))
                L.append("")
    L += ["### H3 paired: the function on C1 minus the function on R0 (negative = C1 better; words as in stage K1)", "",
          "| group | masks | sensor | quantity | line | n obj | n fam | median APE C1 | median APE R0 | diff of medians [CI] | median of diffs [CI] | word |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["h3_paired"]:
        if r["line"] != "primary":
            continue
        L.append(f"| {r['group']} | {r['masks']} | {r['sensor']} | {r['quantity']} | {r['line']} | {r['n']} | {_nf(r)} | {fmt(r['median_ape_A'])} | {fmt(r['median_ape_B'])} | "
                 f"{fmt(r['diff_of_medians'])} [{fmt(r['diff_of_medians_lo'])}, {fmt(r['diff_of_medians_hi'])}] | {fmt(r['median_of_diffs'])} [{fmt(r['median_of_diffs_lo'])}, "
                 f"{fmt(r['median_of_diffs_hi'])}] | {r['word']} |")
    L += ["", "## H4 Ranges (80 % nominal; covered = the true value lies inside [v exp(-h), v exp(h)])", "",
          "| group | line | basis | quantity | source | h | n obj | n fam | covered | share % [95% CI] |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["h4"]:
        L.append(f"| {r['group']} | {r['line']} | {r['basis']} | {r['quantity']} | {r['source']} | {fmt(r['h'], 3)} | {r['n']} | {_nf(r)} | {r['n_covered']} | "
                 f"{fmt(100 * r['share'])} [{fmt(100 * r['ci_lo'])}, {fmt(100 * r['ci_hi'])}] |")
    L += ["", "run.json carries the time of the run and is the only file that is not byte-identical between two runs.", ""]
    return "\n".join(L)


# ============================================================================ the whole scoring ===================================================================
def compute(objs, table, hw, resid, volerr, h3_sel_rows, sets_h1, sets_h3, together, fn_mode, h2_src, h2_scored, h2_label, B, counts, check_s: bool) -> dict:
    """All of H1 to H4 from priced objects (price_objects already called) and the selected arm rows; no I/O."""
    if check_s:
        assert_every_mode_is_S(objs)
    rows = h1_rows(objs, fn_mode)
    res = {"h1_objects": rows, "h1_cells": h1_cells(rows, sets_h1, B), "h1_categories": h1_categories(rows)}
    h2rows = h2_build_rows(h2_src, table["t2"], table["s2"])
    h2_skipped: list = []
    h2o = h2_score(h2rows, h2_scored, table["t2"], table["s2"], h2_skipped)
    res["h2_objects"], res["h2_summary"] = h2o, h2_summary(h2rows, h2o, table["t2"], table["s2"], h2_label)
    res["h2_summary"]["scored_objects_without_a_row"] = sorted(h2_skipped)
    obj_by_id = {o["id"]: o for o in objs}
    items = h3_items(h3_sel_rows, obj_by_id, fn_mode, table, counts)
    res["h3_items"], res["h3_item_rows"] = items, h3_item_rows(items)
    res["h3_cells"], res["h3_paired"] = h3_cells(items, sets_h3, B, fn_mode)
    res["h4"] = h4_true_volume(rows, sets_h3, hw, B) + h4_pipeline(items, sets_h3, hw, resid, volerr, B)
    res["endpoints"] = endpoints(res, together)
    return res


def write_outputs(out: Path, res: dict, notice, meta: dict, run_info: dict) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "h1_objects.csv", res["h1_objects"], H1_OBJECT_COLS, notice)
    write_csv(out / "h1_cells.csv", res["h1_cells"], ["group", "line", "kind", "measure"] + CELL_COLS, notice)
    write_csv(out / "h1_categories.csv", res["h1_categories"], ["group", "category", "name", "family", "n", "n_suspect", "kinds", "d_true_gmean", "d_s_gmean", "mass_bias_pct",
                                                                "mass_median_ape", "kcal100_e0_bias_pct", "kcal100_e1_bias_pct"], notice)
    write_csv(out / "h2_objects.csv", res["h2_objects"], H2_OBJECT_COLS, notice)
    write_csv(out / "h3_items.csv", res["h3_item_rows"], H3_ITEM_COLS, notice)
    write_csv(out / "h3_cells.csv", res["h3_cells"], H3_CELL_COLS, notice)
    write_csv(out / "h3_paired.csv", res["h3_paired"], H3_PAIRED_COLS, notice)
    write_csv(out / "h4_coverage.csv", res["h4"], H4_COLS, notice)
    pre = {"notice": notice} if notice else {}
    (out / "h2_summary.json").write_text(jdump({**pre, **res["h2_summary"]}))
    (out / "endpoints.json").write_text(jdump({**pre, **res["endpoints"]}))
    (out / "tables.json").write_text(jdump({**pre, "seed": SEED, "B": meta["B"], "h1_cells": res["h1_cells"], "h1_categories": res["h1_categories"], "h2_summary": res["h2_summary"],
                                            "h3_cells": res["h3_cells"], "h3_paired": res["h3_paired"], "h4": res["h4"], "endpoints": res["endpoints"]}))
    (out / "tables.md").write_text(render_md(res, notice, meta))
    run = {**pre, **run_info, "bootstrap": {"B": meta["B"], "seed": SEED, "unit": "family", "interval": "95 % percentile"}, "python": sys.version.split()[0], "numpy": np.__version__,
           "platform": platform.platform()}
    (out / "run.json").write_text(jdump(run))
    return {p.name: sha256_file(p) for p in sorted(out.iterdir()) if p.is_file()}


# ============================================================================ real mode ============================================================================
def load_frozen_inputs():
    table = json.loads(TABLE_JSON.read_text())
    hw = json.loads(HALFWIDTHS_JSON.read_text())
    return table, hw, load_resid(), load_volerr()


def run_real(a) -> int:
    if not a.event:
        raise SystemExit("refused: the held-out scoring runs only with --event (after the freeze commit is logged and MAIN's log says 'TEST rows committed')")
    if not a.freeze_commit:
        raise SystemExit("refused: --freeze-commit HASH is required in real mode")
    if not (a.test_rows and a.dev_rows):
        raise SystemExit("refused: --test-rows and --dev-rows are required in real mode")
    t0 = time.time()
    try:
        fz = validate_freeze()
        commit = check_freeze_commit(a.freeze_commit)
        pipe = verify_pipeline(fz.record)
    except FreezeError as e:
        raise SystemExit(f"refused: {e}") from None
    T._frozen()
    ids = load_heldout_ids()
    table, hw, resid, volerr = load_frozen_inputs()
    group_of = {e["id"]: g for g in ("G1", "G2", "G3") for e in ids[g]}
    records = read_pool_records(POOL_INDEX, all_pool_ids(ids), all_pool_ids(ids))
    truth_objs, no_truth = build_objects(records, group_of=group_of)
    counts = Counter()
    counts["objects_without_truth"] = len(no_truth)
    out = Path(a.out) if a.out else OUT_REAL
    with heldout_guards_lifted(fz):
        price_objects(truth_objs, table)
        g1 = {e["id"]: "G1" for e in ids["G1"]}
        g2 = {e["id"]: "G2" for e in ids["G2"]}
        ol = {e["id"] for e in ids["OL"]}
        scene_of = {e["id"]: e["scene_id"] for g in ("G1", "G2", "OL") for e in ids[g]}
        cat_of = {e["id"]: e["easy_category"] for g in ("G1", "G2", "OL") for e in ids[g]}
        test_rows, dev_rows = read_arm_file(a.test_rows), read_arm_file(a.dev_rows)
        sel = select_arm_rows(test_rows, "test", g1, ol, scene_of, cat_of, counts) + select_arm_rows(dev_rows, "dev", g2, set(), scene_of, cat_of, counts)
        g3_cats = set(ids["h2_categories"])
        h2_src = [o for o in truth_objs if o["group"] == "G3"]
        h2_scored = [o for o in truth_objs if o["group"] == "G1" and o["category"] in g3_cats]
        sets_h1 = [("G1", ("G1",)), ("G2", ("G2",)), ("G1+G2", ("G1", "G2")), ("G3", ("G3",))]
        sets_h3 = [("G1", ("G1",)), ("G2", ("G2",)), ("G1+G2", ("G1", "G2")), ("OL", ("OL",))]
        res = compute(truth_objs, table, hw, resid, volerr, sel, sets_h1, sets_h3, "G1+G2", "dsh", h2_src, h2_scored,
                      "Rows built from the G3 objects only (non-suspect) with the frozen t2 and s2, applied to the G1 objects of the same categories at true volume", a.boot, counts, True)
    counts["objects"] = dict(Counter(o["group"] for o in truth_objs))
    counts["h2_row_objects"], counts["h2_scored_objects"] = len(h2_src), len(h2_scored)
    for g in ("G1", "G2"):
        have = {it["object"] for it in res["h3_items"] if it["group"] == g}
        counts[f"{g}_objects_without_rows"] = sorted(e["id"] for e in ids[g] if e["id"] not in have)
    counts["h1_every_mode_equals_S"] = True
    meta = {"together": "G1+G2", "B": a.boot, "sets_h1": sets_h1, "sets_h3": sets_h3}
    info = {"mode": "real", "event": True, "freeze_commit_given": commit["given"], "freeze_commit_check": commit, "freeze_json_sha256": fz.sha256, "freeze_files_validated": fz.n_files,
            "pipeline_check": pipe, "inputs_sha256": {"test_arm_volumes": sha256_file(a.test_rows), "dev_arm_volumes": sha256_file(a.dev_rows), **fz.record["files"]},
            "counts": dict(sorted(counts.items(), key=lambda kv: kv[0])), "written_at_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "seconds": round(time.time() - t0, 1)}
    hashes = write_outputs(out, res, None, meta, info)
    print(f"held-out scoring written to {out}")
    for k, v in hashes.items():
        print(f"{v}  {k}")
    return 0


# ============================================================================ dry run ==============================================================================
def _cmp(a, b, tol=1e-9) -> float:
    """Scaled absolute difference: |a - b| / max(1, |b|)."""
    return abs(a - b) / max(1.0, abs(b))


def gate_h1_vs_k0a(cells, k0a) -> dict:
    idx = {c["id"]: c for c in k0a["cells"]}
    mapping = {"mass": "all|all objects|primary|mass_S", "kcal100_e0": "all|all objects|primary|kcal100_S", "kcal_e0": "all|all objects|primary|kcal_S"}
    out = {"measures": {}}
    for m, cid in mapping.items():
        mine = _find(cells, group="DEV", line="primary", kind="all", measure=m)
        k = idx[cid]
        diffs, same_print = [], True
        for s in STATS:
            for val, ref in ((mine[s], k["point"][s]), (mine[s + "_lo"], k["ci"][s][0]), (mine[s + "_hi"], k["ci"][s][1])):
                diffs.append(_cmp(val, ref))
                same_print &= fmt(val) == fmt(ref)
        out["measures"][m] = {"k0a_cell": cid, "n": [mine["n"], k["n"]], "n_fam": [mine["n_fam"], k["n_fam"]], "max_scaled_abs_diff": max(diffs), "printed_digits_equal": same_print,
                              "pass": bool(mine["n"] == k["n"] and mine["n_fam"] == k["n_fam"] and max(diffs) <= 1e-9 and same_print)}
    out["pass"] = all(v["pass"] for v in out["measures"].values())
    return out


def gate_h3_vs_k3(cells, k3_csv) -> dict:
    with open(k3_csv, newline="") as f:
        k3 = [r for r in csv.DictReader(f) if r["population"] == "mass_prim" and r["capture"] == "T0" and r["path"] == "blend" and r["kind_group"] == "all"]
    line_of = {"volume": "vol", "mass": "mass_s", "kcal_e0": "kcal_e0_s", "kcal_e1": "kcal_e1_s"}
    out = {"what": "H3 (arm C1 = the blend, capture T0, rung B, function in mode s) against the cells of stage K3; gt masks are the required gate, sam masks are an extra", "cells": {}}
    for masks in MASKS:
        for sensor in SENSORS:
            for q, kl in line_of.items():
                ref = [r for r in k3 if r["masks"] == masks and r["sensor"] == sensor and r["line"] == kl]
                mine = _find(cells, group="DEV", line="primary", masks=masks, sensor=sensor, arm="C1", quantity=q)
                key = f"{masks}|{sensor}|{q}"
                if len(ref) != 1 or mine is None:
                    out["cells"][key] = {"pass": False, "reason": f"{len(ref)} K3 cells, mine {'found' if mine else 'missing'}"}
                    continue
                r = ref[0]
                diffs = [_cmp(mine[s + x], float(r[s + x])) for s in STATS for x in ("", "_lo", "_hi")]
                out["cells"][key] = {"n": [mine["n"], int(r["n_items"])], "n_fam": [mine["n_fam"], int(r["n_families"])], "max_scaled_abs_diff": max(diffs),
                                     "pass": bool(mine["n"] == int(r["n_items"]) and mine["n_fam"] == int(r["n_families"]) and max(diffs) <= 1e-9)}
    out["n_cells_gt"] = sum(k.startswith("gt|") for k in out["cells"])
    out["pass"] = bool(out["n_cells_gt"] == 8 and all(v["pass"] for k, v in out["cells"].items() if k.startswith("gt|")))
    out["pass_sam_extra"] = bool(all(v["pass"] for k, v in out["cells"].items() if k.startswith("sam|")))
    return out


def gate_halfwidth_vs_k3(hw, resid, volerr, k3_csv) -> dict:
    with open(k3_csv, newline="") as f:
        k3 = list(csv.DictReader(f))
    out = {"cells": {}}
    for sensor in SENSORS:
        for q3, q in (("mass", "mass"), ("kcal", "kcal_e0")):
            ref = sorted({float(r["h_conv"]) for r in k3 if r["sensor"] == sensor and r["quantity"] == q3 and r["source"] == "row" and r["masks"] == "gt" and r["capture"] == "T0"})
            mine = conv_h(hw, resid, volerr, sensor, q, "row")
            out["cells"][f"{sensor}|{q}|row"] = {"mine": mine, "k3": ref, "abs_diff": abs(mine - ref[0]) if len(ref) == 1 else None,
                                                  "shipped_rule_value_used_for_new_foods": conv_h(hw, resid, volerr, sensor, q, "shipped rule"),
                                                  "pass": bool(len(ref) == 1 and abs(mine - ref[0]) <= 1e-12)}
    out["pass"] = all(v["pass"] for v in out["cells"].values())
    return out


def gate_loader_equivalence(objs, records_objs) -> dict:
    """The pool loader (read_pool_records + build_objects), called with DEVELOPMENT ids only, builds the same objects as the sanctioned development loader."""
    a = {o["id"]: o for o in objs}
    b = {o["id"]: o for o in records_objs}
    keys = ("category", "name", "family", "mesh_split", "mass_suspect", "mass_g", "volume_ml", "kcal", "d_true", "kind", "mass_ship", "nutr_kcal100", "fndds_code", "food_group")
    bad = []
    for i in sorted(a):
        if i not in b:
            bad.append((i, "missing"))
            continue
        for k in keys:
            x, y = a[i][k], b[i][k]
            same = (x == y) or (isinstance(x, float) and isinstance(y, float) and math.isnan(x) and math.isnan(y))
            if not same:
                bad.append((i, k))
    return {"n_dev_objects": len(a), "n_loader_objects": len(b), "fields_compared": list(keys), "mismatches": len(bad), "first_mismatches": bad[:5],
            "pass": bool(not bad and len(a) == len(b))}


def gate_reference(k1) -> dict:
    c = next(x for x in k1["cells"] if x["id"] == REF_NEW_FOOD["cell"])
    ok = (c["n"] == REF_NEW_FOOD["n"] and c["n_fam"] == REF_NEW_FOOD["n_fam"] and abs(c["point"]["median_ape"] - REF_NEW_FOOD["median_ape"]) <= 1e-12
          and all(abs(x - y) <= 1e-12 for x, y in zip(c["ci"]["median_ape"], REF_NEW_FOOD["ci"])))
    return {"cell": REF_NEW_FOOD["cell"], "pass": bool(ok)}


def run_dry(a) -> int:
    t0 = time.time()
    if not a.dev_rows:
        raise SystemExit("refused: --dev-rows (MAIN's dev_arm_volumes.csv) is required in the dry run")
    fz, pipe, fz_note = None, None, "FREEZE.json absent (dry run before the freeze commit)"
    if (ROOT / FREEZE_REL).is_file():
        try:
            fz = validate_freeze()
            pipe = verify_pipeline(fz.record)
            fz_note = f"FREEZE.json validated: {fz.n_files} files; frozen pipeline fingerprint and data hashes match"
        except FreezeError as e:
            raise SystemExit(f"refused: {e}") from None
    T._frozen()
    u, objs = E.build_universe(verbose=True)                      # the sanctioned development loader: development objects only
    ids = load_heldout_ids()
    held = set(all_pool_ids(ids))
    dev_ids = [o["id"] for o in objs]
    if held & set(dev_ids):
        raise PermissionError("a held-out id is among the development objects: the dry run stops")
    table, hw, resid, volerr = load_frozen_inputs()
    for o in objs:
        o["group"] = "DEV"
    add_truth_side(objs)
    price_objects(objs, table)
    # the pool loader, exercised on DEVELOPMENT ids only (a guard refuses any held-out id)
    recs = read_pool_records(POOL_INDEX, dev_ids, dev_ids)
    loader_objs, loader_no_truth = build_objects(recs, group_of={i: "DEV" for i in dev_ids})
    counts = Counter()
    rows = read_arm_file(a.dev_rows)
    dev_by_id = {o["id"]: "DEV" for o in objs}
    scene_of, cat_of = {}, {}
    for r in rows:
        scene_of.setdefault(r["object"], r["scene"])
        cat_of.setdefault(r["object"], r["category"])
    sel = select_arm_rows(rows, "dev", dev_by_id, set(), scene_of, cat_of, counts)
    h2_src, h2_scored = h2_standin_split(objs)
    sets = [("DEV", ("DEV",))]
    res = compute(objs, table, hw, resid, volerr, sel, sets, sets, "DEV", "s", h2_src, h2_scored,
                  "Development stand-ins (the last three primary objects of the four largest categories are scored; the others build the rows)", a.boot, counts, False)
    # gates
    k0a = json.loads((RES / "k0a" / "tables.json").read_text())
    k1 = json.loads((RES / "k1" / "tables.json").read_text())
    gates = {"notice": NOTICE_DRY, "boot_B": a.boot, "freeze_json": fz_note, "gate_i_h1_vs_k0a": gate_h1_vs_k0a(res["h1_cells"], k0a),
             "gate_ii_h3_vs_k3": gate_h3_vs_k3(res["h3_cells"], RES / "k3" / "dev_cells.csv"),
             "gate_iii_halfwidth_vs_k3": gate_halfwidth_vs_k3(hw, resid, volerr, RES / "k3" / "dev_ranges.csv"),
             "gate_iv_loader_equivalence_on_dev_ids": gate_loader_equivalence(objs, loader_objs), "gate_v_reference_new_food_vs_k1": gate_reference(k1),
             "gate_c1_from_part_a": json.loads((RES / "k4" / "gate_c1.json").read_text()) if (RES / "k4" / "gate_c1.json").is_file() else None}
    gates["all_pass"] = bool(all(v["pass"] for k, v in gates.items() if isinstance(v, dict) and "pass" in v) and (gates["gate_c1_from_part_a"] or {}).get("pass"))
    out = Path(a.out) if a.out else OUT_DRY
    counts["objects"] = {"DEV": len(objs)}
    counts["dev_objects_with_rows"] = len({it["object"] for it in res["h3_items"]})
    counts["h2_row_objects"], counts["h2_scored_objects"] = len(h2_src), len(h2_scored)
    meta = {"together": "DEV", "B": a.boot, "sets_h1": sets, "sets_h3": sets}
    info = {"mode": "dry-run-dev", "freeze_json": fz_note, "freeze_json_sha256": fz.sha256 if fz else None, "pipeline_check": pipe,
            "inputs_sha256": {"dev_arm_volumes": sha256_file(a.dev_rows), **{r: sha256_file(ROOT / r) for r in ("results/par_kcal/frozen/table.json", "results/par_kcal/frozen/halfwidths.json",
                                                                                                                 "results/par_kcal/frozen/resid_true_volume.csv", "results/par_kcal/frozen/vol_logerr_dev.csv")}},
            "counts": dict(sorted(counts.items(), key=lambda kv: kv[0])), "written_at_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "seconds": round(time.time() - t0, 1)}
    hashes = write_outputs(out, res, NOTICE_DRY, meta, info)
    if a.gates_out:
        Path(a.gates_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.gates_out).write_text(jdump(gates))
    print(f"dry run ({NOTICE_DRY}) written to {out}")
    print("gates:", json.dumps({k: v["pass"] for k, v in gates.items() if isinstance(v, dict) and "pass" in v}), "all_pass", gates["all_pass"])
    for k, v in hashes.items():
        print(f"{v}  {k}")
    return 0 if gates["all_pass"] else 1


# ============================================================================ command line ========================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify", help="validate FREEZE.json against the files on disk")
    r = sub.add_parser("run", help="the scoring (real mode needs --event; --dry-run-dev uses development stand-ins)")
    r.add_argument("--dry-run-dev", action="store_true")
    r.add_argument("--event", action="store_true", help="real mode: confirm that this is the one held-out scoring")
    r.add_argument("--freeze-commit", default="")
    r.add_argument("--test-rows", default="")
    r.add_argument("--dev-rows", default="")
    r.add_argument("--out", default="")
    r.add_argument("--boot", type=int, default=B_BOOT)
    r.add_argument("--gates-out", default="", help="dry run: where to write dryrun_gates.json")
    a = ap.parse_args(argv)
    if a.cmd == "verify":
        try:
            fz = validate_freeze()
        except FreezeError as e:
            raise SystemExit(f"refused: {e}") from None
        print(f"FREEZE.json valid: {fz.n_files} files match; FREEZE.json sha256 {fz.sha256}")
        return 0
    if a.dry_run_dev:
        if a.event:
            raise SystemExit("refused: --dry-run-dev and --event exclude each other")
        return run_dry(a)
    return run_real(a)


if __name__ == "__main__":
    sys.exit(main())
