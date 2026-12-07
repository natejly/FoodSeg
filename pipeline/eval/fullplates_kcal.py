"""docs/FULL_PLATES_KCAL.md, stage 5: calories per plate by volume arm (a read-out; no arm is selected).  Arithmetic over rows that exist: the chain's own calories per kept item (the `kcal` of the items of the
chain's final run JSON, arm FROZEN1, capture T2), stage 2's joined rows (the three volumes of every kept item), stage 4's thin-sheet arm on its frozen prior table, and the published rows of the frozen scorer.
No scan is run, no cluster is used, no model is called (the one place that calls the pipeline's pricing function runs it under a guard that refuses every model call), no sealed set of CONFIRM-2 and no held-out
single-food TEST file is read.  numpy / pandas only.

    python -m eval.fullplates_kcal join            run JSON of the three roots + stage 2's rows + the published rows -> the sha256 lists and the derived item tables (the plates without an item of a HOLD family; with --part hold, the others)
    python -m eval.fullplates_kcal identity        0.3 (three points, and the checks that the joins are one to one) -> identity5.json; a failed gate stops the stage and nothing is scored
    python -m eval.fullplates_kcal proportionality 0.4: which function maps name and volume to calories, the data check kcal / volume per name, the pipeline's function against the formula -> prop5.json, prop5_names.csv
    python -m eval.fullplates_kcal score           order step 1 (0.6): validation plates and the plates of the first sealed set without an item of a HOLD family -> readout5.json and its tables
    python -m eval.fullplates_kcal all-plates      order step 2: the same over all kcal_pop plates of the first sealed set, labelled "sixth use of these rows" -> readout5_all.json (only after step 1 is committed)
    python -m eval.fullplates_kcal tables          the generated blocks -> TABLES_KCAL.md
    python -m eval.fullplates_kcal doc             pastes the blocks into docs/FULL_PLATES_KCAL.md (between the <!-- block: NAME --> markers; the declaration is never touched)
Run from `pipeline/` (or with PYTHONPATH=pipeline).

Reused, not re-implemented: the arms R0, CV, C2, C1 (eval.fullplates_chain.arm_volumes, i.e. eval.voldial_r2a.log_blend), the thin-sheet arm T2 (eval.fullplates_thin.thin_arms on the frozen prior table), the cluster draws and the
percentile intervals (eval.size_policy_study.Draws), the block / paste helpers (eval.fullplates_blend).  Nothing is fitted here.

Calories of a kept item under an arm X (0.4; the readings are written out in docs/FULL_PLATES_KCAL.md section 1 before any number): R0 is the chain's own `kcal` (absent = 0); for another arm, `kcal` present and v_stock > 0:
kcal * V_X / v_stock; `kcal` absent: 0; v_stock not above 0 with `kcal` present and V_X above 0: the median of kcal / v_stock of the other items of the same name in the same loaded set (0 if there is none); V_X negative,
zero or not finite: 0.  Path E: a found row takes true_kcal / V_g * V_X, an item that is no row keeps its path-K value.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import fullplates_blend as FB
from eval import fullplates_chain as FC
from eval import fullplates_thin as FT
from eval import size_policy_study as SS
from eval import szp_meta as META

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/kcal"
DOC = REPO / "docs/FULL_PLATES_KCAL.md"
RUNS = Path("/home/nate/data/foodseg_main/fullplates/stage5/runs")                     # outside git: the FROZEN1 run JSON of the three roots (one directory per root)
S2_DIR = REPO / "results/fullplates/stage2"
CODE_FILES = ("pipeline/eval/fullplates_kcal.py", "pipeline/tests/test_fullplates_kcal.py")
DECL_SHA256 = "a35b5f686bd961c6e361a0fd8d6aa3b0fa41846db30b672112bd8770e9fa2da2"      # DECL_STAGE5.md of the planner
DECL_BYTES = 9231
DECL_FILE = Path("/home/nate/data/foodseg_main/fullplates/DECL_STAGE5.md")             # the planner's file (outside git): the tests compare the document with it when it exists

# ------------------------------------------------------------------ the roots (0.2)
ROOTS = FC.ROOTS                                                                       # ("val", "main", "v3b_nom")
SEALED = FC.SEALED
SENSOR = FC.SENSOR
ROOT_LABEL = FC.ROOT_LABEL
PUB = {r: FC.SRC[r]["pub"] for r in ROOTS}
ARM_NAME = FC.ARM_NAME                                                                 # FROZEN1

# ------------------------------------------------------------------ declared constants
ARMS = ("R0", "CV", "C2", "C1", "T2_C1", "T2_C2")                                      # 0.4: R0 = v_stock, CV = v_carve, C2 = v_plane, C1 = blend, T2(C1), T2(C2) = stage 4's arm on class S2
ARM_LABEL = {"R0": "R0", "CV": "CV", "C2": "C2", "C1": "C1", "T2_C1": "T2(C1)", "T2_C2": "T2(C2)"}
PATHS = ("K", "E")
PATH_LABEL = {"K": "K (the chain's prices)", "E": "E (exact calories per mL)"}
STEPS = ("fit", "all")
WITHIN_PCT = 20.0                                                                      # 0.5: share of plates within 20 percent
TOL = SS.TOL                                                                           # 1e-9: a comparison at a limit is inclusive with this tolerance
B_DEFAULT = SS.B_DEFAULT                                                               # 10 000
SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE                                # 20261204, 20261205
ROW_RTOL = 1e-9                                                                        # 0.3 point 1
PLATE_RTOL = 1e-6                                                                      # 0.3 point 2
ATOL = 1e-12                                                                           # floor of the absolute tolerance (a value that is exactly 0)
PRINTED_MAIN_MEDIAN = (23.3, 1)                                                        # 0.3 point 3: the published median of tot_k_ape over the kcal_pop plates of main
CONST_TOL = 1e-9                                                                       # 0.4 data check: kcal / volume is constant per name when its relative spread is at most this
PIPE_RTOL = 1e-9                                                                       # the pipeline's function against the chain's kcal and against the formula
# 0.8 (c) to (f)
EXP_C_NEAR = 2.5
EXP_C_SIGNED_BELOW = (2.0, 8.0)
EXP_D_R0 = (12.0, 17.0)
EXP_D_GAIN = 2.5
EXP_D_T2_OVER_C1 = 0.3
EXP_E_NEAR = 2.0
EXP_F_NEAR = 2.0
# published two-term numbers of docs/CONFIRM_ANATOMY.md section 4 (results/confirm_anatomy/q4_kcal_terms.csv, q4_cancellation.csv): (root, column, printed value, decimals)
ANATOMY_FILES = ("results/confirm_anatomy/q4_kcal_terms.csv", "results/confirm_anatomy/q4_cancellation.csv")
ANATOMY_SET = {"main": "sealed", "val": "val"}
ANATOMY_CHECKS = (("q4_kcal_terms.csv", "median V volume", "V"), ("q4_kcal_terms.csv", "median R total", "R"), ("q4_cancellation.csv", "APE if kcal per mL were exact (oracle)", "E_exact"))

KEPT_COLS = ("root", "scene", "item", "is_row", "gid", "name", "kind", "kcal", "mass_g", "mass_volume_ml", "volume_envelope_ml", "json_footprint_cm2", "height_mm", "per100_kcal", "prov", "v_stock",
             "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm", "gate_path", "family", "hold", "true_kcal", "V_g")
SCORED_COLS = ("root", "scene", "gid", "true_name", "family", "hold", "found", "row_item", "V_g", "true_kcal", "pred_kcal", "k_ape", "exact")
PLATE_COLS = ("root", "scene", "status", "n_items", "extras", "absorbed", "tot_k_ape", "tot_k_sgn", "kcal_ok", "any_mass_suspect", "kcal_pop", "hold_plate")
FILES = {"fit": ("kept_fit.csv.gz", "scored_fit.csv.gz", "plates_fit.csv"), "hold": ("kept_holdplates.csv.gz", "scored_holdplates.csv.gz", "plates_holdplates.csv")}


def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


sha256_file, sha256_bytes, dump, load_json = FB.sha256_file, FB.sha256_bytes, FB.dump, FB.load_json


# ------------------------------------------------------------------ the declaration
def doc_prefix_ok(data: bytes) -> bool:
    """The document starts with the planner's declaration, byte for byte (9231 bytes, sha256 a35b5f68...); what follows is the stage's own text."""
    return bool(len(data) >= DECL_BYTES and sha256_bytes(data[:DECL_BYTES]) == DECL_SHA256)


def committed_bytes(rel: str, repo: Path = REPO):
    r = FB._git("show", f"HEAD:{rel}", repo=repo)
    return r.stdout.encode() if r.returncode == 0 else None


def require_declaration(repo: Path = REPO, doc: Path = DOC, allow_dirty: bool = False) -> None:
    """Every stage starts only when the document holds the declaration byte for byte and (unless allow_dirty) when HEAD holds it too."""
    doc = Path(doc)
    if not doc.exists() or not doc_prefix_ok(doc.read_bytes()):
        _fail("docs/FULL_PLATES_KCAL.md is missing or does not start with the planner's declaration (sha256 " + DECL_SHA256[:16] + ")")
    if not allow_dirty:
        try:
            rel = str(doc.resolve().relative_to(Path(repo).resolve()))
        except ValueError:
            _fail("the document is outside the repository")
        c = committed_bytes(rel, repo)
        if c is None or not doc_prefix_ok(c):
            _fail("HEAD does not hold the declaration in docs/FULL_PLATES_KCAL.md (commit it first)")


def code_state(repo: Path = REPO) -> dict:
    head = FB._git("rev-parse", "HEAD", repo=repo)
    dirty = FB._git("status", "--porcelain", "--", *CODE_FILES, repo=repo)
    return {"git_head": head.stdout.strip() if head.returncode == 0 else None, "code_sha256": {f: sha256_file(Path(repo) / f) for f in CODE_FILES if (Path(repo) / f).exists()},
            "code_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}


def require_clean_code(allow_dirty: bool, repo: Path = REPO) -> dict:
    st = code_state(repo)
    if st["code_dirty"] is not False and not allow_dirty:
        _fail("the stage code differs from the committed state (or git cannot tell): commit it first, so that the output names the code that ran (--allow-dirty for a dry run)")
    return st


def require_files(files, repo: Path = REPO, allow_dirty: bool = False, what: str = "the files") -> None:
    """The stages after the gate run only on committed files."""
    bad = FB.uncommitted(files, repo)
    if bad and not allow_dirty:
        _fail(f"{what} are not committed ({'; '.join(bad)}): commit them first")


def require_identity(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """The gate record exists, passed, and is committed."""
    f = Path(out) / "identity5.json"
    if not f.exists():
        _fail("identity5.json does not exist: run the identity gate first")
    j = load_json(f)
    if not j.get("passed"):
        _fail("the identity gate did not pass (identity5.json): nothing is scored")
    require_files([f], repo, allow_dirty, "identity5.json")
    return j


def require_prop(out: Path = OUT, repo: Path = REPO, allow_dirty: bool = False) -> dict:
    """The proportionality question of 0.4 is answered before anything is scored: prop5.json exists and is committed, and for every kept item the pipeline's function reproduces the chain's kcal and is exactly
    proportional in its own volume input, and equals the formula at the mass volume mass_volume * V_X / v_stock.  If not, the fallback of 0.4 applies, which this module does not implement: stop and report."""
    f = Path(out) / "prop5.json"
    if not f.exists():
        _fail("prop5.json does not exist: the proportionality question of 0.4 comes before the scores")
    require_files([f, Path(out) / "prop5_names.csv"], repo, allow_dirty, "prop5.json and prop5_names.csv")
    j = load_json(f)
    for r in ROOTS:
        x = j["roots"][r]
        if (x["pipeline_proportional_in_mass_volume"]["n_not_proportional"] or x["pipeline_reproduces_kcal"]["n_not_equal"]
                or any(v["n_equal"] != v["n"] for v in x["formula_vs_pipeline_function"].values())):
            _fail("the pipeline's pricing function is not proportional in its volume input, or differs from the formula, for some kept item: the declared fallback of 0.4 applies; stop and report")
    return j


# ------------------------------------------------------------------ reading the run JSON (0.2: the kcal of each kept item of the chain's final run JSON)
def num(x) -> float:
    """A JSON number as float, None / non-numeric as NaN."""
    try:
        return float(x) if x is not None else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def read_runs(run_dir: Path) -> tuple[pd.DataFrame, dict, dict]:
    """One row per kept chain item of every `<scene>.json` of a directory: id, name, kind, the volume fields, footprint, height, mass, kcal (NaN when absent), the implied kcal per 100 g of the item's price
    (nutrition_per_100g.kcal when the run recorded it), the provenance kind; plus {scene: sha256 of the file} and {scene: status}.  A file with an error entry is refused."""
    rows, sha, status = [], {}, {}
    files = sorted(Path(run_dir).glob("*.json"))
    if not files:
        raise FileNotFoundError(f"no run JSON in {run_dir}")
    for f in files:
        data = f.read_bytes()
        j = json.loads(data)
        if "error" in j:
            raise ValueError(f"{f.name}: the run file holds an error entry")
        sha[f.stem], status[f.stem] = sha256_bytes(data), j.get("status")
        for it in j.get("items") or []:
            per = it.get("nutrition_per_100g")
            rows.append({"scene": f.stem, "item": int(it["id"]), "name": it.get("name"), "kind": it.get("kind"), "kcal": num(it.get("kcal")), "mass_g": num(it.get("mass_g")),
                         "volume_ml": num(it.get("volume_ml")), "volume_pipeline_ml": num(it.get("volume_pipeline_ml")), "mass_volume_ml": num(it.get("mass_volume_ml")),
                         "volume_envelope_ml": num(it.get("volume_envelope_ml")), "json_footprint_cm2": num(it.get("footprint_cm2")), "height_mm": num(it.get("height_mm")),
                         "per100_kcal": num(per.get("kcal")) if isinstance(per, dict) else float("nan"), "prov": (it.get("nutrition_provenance") or {}).get("kind")})
    return pd.DataFrame(rows), sha, status


def rel_close(a, b, rtol: float, atol: float = ATOL) -> np.ndarray:
    """|a - b| <= rtol * max(|a|, |b|) + atol, elementwise (both zero are equal; NaN is never equal)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        return np.abs(a - b) <= rtol * np.maximum(np.abs(a), np.abs(b)) + atol


def build_root(root: str, runs_dir: Path = RUNS, repo: Path = REPO) -> dict:
    """The tables of one root over ALL its plates: `kept` (one row per kept chain item: the JSON fields of the chain's final run, stage 2's three volumes, footprint and median height, the gate path; for a row
    item also its family, HOLD flag, the truth's calories and volume), `scored` (one row per scored ground-truth item with the published columns), `plates` (the published plate rows, with `hold_plate` = the plate
    holds at least one item of a HOLD family), the sha256 of every run file and the counts of the join (kept items of the JSON against stage 2's chain rows, both ways)."""
    repo = Path(repo)
    rows = FC.read_rows(repo / "results/fullplates/stage2/rows_chain.csv.gz")
    non = FC.read_rows(repo / "results/fullplates/stage2/rows_chain_nonrow.csv.gz")
    rows, non = rows[rows["root"] == root].reset_index(drop=True), non[non["root"] == root].reset_index(drop=True)
    pub_items, pub_scenes = FC.read_published(repo / PUB[root])
    runs, sha, status = read_runs(Path(runs_dir) / root)
    # stage 2's rows and the published rows describe the same scored items
    sc = rows.merge(pub_items[["scene", "gid", "true_kcal", "pred_kcal", "k_ape", "exact"]], on=["scene", "gid"], how="outer", validate="one_to_one", indicator=True)
    if not (sc["_merge"] == "both").all():
        raise ValueError(f"{root}: stage 2's rows and the published rows are not the same scored items ({sc['_merge'].value_counts().to_dict()})")
    sc = sc.drop(columns="_merge")
    hold_scenes = set(sc.loc[sc["hold"].astype(int) == 1, "scene"])
    fr = rows[rows["found"] == 1]
    s2 = pd.concat([fr[["scene", "row_item", "gid", "family", "hold", "v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm", "gate_path"]].rename(columns={"row_item": "item"}).assign(is_row=1),
                    non[["scene", "chain_item_id", "v_stock", "v_carve", "v_plane", "v_env", "footprint_cm2", "height_med_mm", "gate_path"]].rename(columns={"chain_item_id": "item"}).assign(is_row=0, gid=-1, family="", hold=0)],
                   ignore_index=True)
    s2["item"] = s2["item"].astype(int)
    kept = runs.merge(s2, on=["scene", "item"], how="outer", validate="one_to_one", indicator=True)
    counts = {"kept_json": int(len(runs)), "kept_stage2": int(len(s2)), "both": int((kept["_merge"] == "both").sum()), "json_only": int((kept["_merge"] == "left_only").sum()),
              "stage2_only": int((kept["_merge"] == "right_only").sum())}
    if counts["json_only"] or counts["stage2_only"]:
        raise ValueError(f"{root}: the kept items of the run JSON and stage 2's chain rows differ: {counts}")
    kept = kept.drop(columns="_merge")
    kept["root"] = root
    truth = pub_items[["scene", "gid", "true_kcal", "V_g"]]
    kept = kept.merge(truth, on=["scene", "gid"], how="left")
    kept = kept.sort_values(["scene", "item"]).reset_index(drop=True)
    scored = sc.assign(root=root)[list(SCORED_COLS)].sort_values(["scene", "gid"]).reset_index(drop=True)
    plates = pub_scenes.assign(root=root, hold_plate=pub_scenes["scene"].isin(hold_scenes).astype(int))[list(PLATE_COLS)].sort_values("scene").reset_index(drop=True)
    return {"kept": kept[list(KEPT_COLS) + ["volume_ml", "volume_pipeline_ml"]], "scored": scored, "plates": plates, "sha": sha, "status": status, "counts": counts}


def split_hold_plates(built: dict) -> tuple[dict, dict]:
    """(the part of a root's tables on the plates that hold no item of a HOLD family, the part on the others): the scored items, the kept items and the plate rows split by the plate flag."""
    hold = set(built["plates"].loc[built["plates"]["hold_plate"] == 1, "scene"])
    fit, held = {}, {}
    for k in ("kept", "scored", "plates"):
        m = built[k]["scene"].isin(hold).to_numpy()
        fit[k], held[k] = built[k][~m].reset_index(drop=True), built[k][m].reset_index(drop=True)
    return fit, held


def runs_sha_text(sha: dict) -> str:
    """The list of the files used: one line `<sha256>  <scene>.json` per file, sorted by scene."""
    return "".join(f"{h}  {s}.json\n" for s, h in sorted(sha.items()))


# ------------------------------------------------------------------ calories of a kept item under an arm (0.4)
def name_medians(names, kcal, v_stock) -> dict:
    """{name: median of kcal / v_stock over the items of that name with kcal present and v_stock above 0}: the calories per mL that an item without a usable chain volume takes (0.4, third bullet).  A name is
    matched as stage 4 matches it (stripped, nothing else)."""
    d = pd.DataFrame({"n": [FT.norm_name(x) for x in names], "k": np.asarray(kcal, float), "v": np.asarray(v_stock, float)})
    d = d[np.isfinite(d["k"]) & np.isfinite(d["v"]) & (d["v"] > 0)]
    return (d["k"] / d["v"]).groupby(d["n"]).median().to_dict() if len(d) else {}


def calories_arm(arm: str, kcal, v_stock, vx, names, med: dict | None = None) -> tuple[np.ndarray, dict]:
    """k(X) per kept item and the counts of the special cases.  R0 is the chain's own calories (`kcal` absent counts 0, M10; a chain volume that is not above 0 changes nothing).  For another arm:
    `kcal` absent -> 0; `kcal` present and v_stock above 0 -> kcal * V_X / v_stock; v_stock not above 0 and V_X above 0 -> the median kcal / v_stock of the same name (`med`; 0 when the name has none);
    V_X negative, zero or not finite -> 0."""
    kcal, v_stock, vx = (np.asarray(x, float) for x in (kcal, v_stock, vx))
    n = len(kcal)
    pres = np.isfinite(kcal)
    cnt = {"n_items": int(n), "absent": int((~pres).sum()), "median_rule": 0, "median_rule_no_name": 0, "vx_not_positive": 0}
    if arm == "R0":
        return np.where(pres, kcal, 0.0), cnt
    vx_ok = np.isfinite(vx) & (vx > 0)
    vs_ok = np.isfinite(v_stock) & (v_stock > 0)
    k = np.zeros(n)
    prop = pres & vs_ok & vx_ok
    k[prop] = kcal[prop] * vx[prop] / v_stock[prop]
    rule = pres & ~vs_ok & vx_ok
    med = med or {}
    for i in np.flatnonzero(rule):
        m = med.get(FT.norm_name(names[i]))
        if m is None or not np.isfinite(m):
            cnt["median_rule_no_name"] += 1
        else:
            k[i] = m * vx[i]
    cnt["median_rule"] = int(rule.sum())
    cnt["vx_not_positive"] = int((pres & ~vx_ok).sum())
    return k, cnt


def calories_exact(true_kcal, v_g, vx) -> np.ndarray:
    """Path E for the found rows (0.4): true_kcal / V_g * V_X; V_X negative, zero or not finite -> 0 (also when the truth's volume or calories are not usable)."""
    t, g, v = (np.asarray(x, float) for x in (true_kcal, v_g, vx))
    ok = np.isfinite(t) & np.isfinite(g) & (g > 0) & np.isfinite(v) & (v > 0)
    out = np.zeros(len(t))
    out[ok] = t[ok] / g[ok] * v[ok]
    return out


def arm_volumes_kept(kept: pd.DataFrame, prior: FT.Prior) -> tuple[dict, dict]:
    """The volume of every kept chain item under every arm of 0.4: R0 = v_stock, CV = v_carve, C2 = v_plane, C1 = the log blend of stage 2 (eval.fullplates_chain.arm_volumes), T2(C1) and T2(C2) = stage 4's
    thin-sheet arm on class S2 with the chain's name, footprint and median height (eval.fullplates_thin.thin_arms), for the items that are rows and the ones that are not alike.  Returns ({arm: volume},
    {arm: item changed by the thin cap})."""
    base = FC.arm_volumes(kept["v_stock"], kept["v_carve"], kept["v_plane"])
    names = [FT.norm_name(x) for x in kept["name"]]
    thin, aff = FT.thin_arms({x: base[x] for x in FT.BASE_X}, names, None, kept["footprint_cm2"].to_numpy(float), kept["height_med_mm"].to_numpy(float), prior, {"T2": FT.SPECS["T2"]})
    vols = {"R0": base["R0"], "CV": base["CV"], "C2": base["C2"], "C1": base["C1"], "T2_C1": thin["T2_C1"], "T2_C2": thin["T2_C2"]}
    return vols, {a: aff[a] for a in ("T2_C1", "T2_C2")}


def item_calories(kept: pd.DataFrame, vols: dict, path: str, med: dict | None = None, arms=ARMS) -> tuple[dict, dict]:
    """{arm: calories per kept item} and {arm: counts of the special cases} on path K or E.  Path E: a kept item that is a row takes true_kcal / V_g * V_X, an item that is no row keeps its path-K value."""
    names = kept["name"].tolist()
    out, cnt = {}, {}
    for a in arms:
        kk, cnt[a] = calories_arm(a, kept["kcal"], kept["v_stock"], vols[a], names, med)
        if path == "K":
            out[a] = kk
        elif path == "E":
            ke = calories_exact(kept["true_kcal"], kept["V_g"], vols[a])
            out[a] = np.where(kept["is_row"].to_numpy(int) == 1, ke, kk)
        else:
            raise ValueError(f"unknown path {path!r}")
    return out, cnt


# ------------------------------------------------------------------ plates and items (0.5)
def plate_table(kept: pd.DataFrame, scored: pd.DataFrame, pop, kvals: dict, arms=ARMS) -> pd.DataFrame:
    """One row per plate of `pop` (the kcal_pop plates, sorted): T = the sum of true_kcal over ALL scored items of the plate (a missed item included) and, per arm, P = the sum of the arm's calories over ALL
    kept chain items of the plate (rows and items that are no row), ape = 100 |P / T - 1| and signed = 100 (P / T - 1) (M10)."""
    scenes = np.array(sorted(set(map(str, pop))))
    ks, ss = kept["scene"].astype(str).to_numpy(), scored["scene"].astype(str).to_numpy()
    km, sm = np.isin(ks, scenes), np.isin(ss, scenes)
    ki, si = np.searchsorted(scenes, ks[km]), np.searchsorted(scenes, ss[sm])
    n = len(scenes)
    T = np.bincount(si, weights=scored["true_kcal"].to_numpy(float)[sm], minlength=n)
    out = pd.DataFrame({"scene": scenes, "T": T})
    for a in arms:
        P = np.bincount(ki, weights=np.asarray(kvals[a], float)[km], minlength=n)
        with np.errstate(divide="ignore", invalid="ignore"):
            r = P / T - 1.0
        out[f"{a}_P"], out[f"{a}_ape"], out[f"{a}_signed"] = P, 100.0 * np.abs(r), 100.0 * r
    return out


def item_table(kept: pd.DataFrame, scored: pd.DataFrame, pop, kvals: dict, vols: dict, arms=ARMS) -> pd.DataFrame:
    """One row per scored item of the kcal_pop plates: a found item takes the calories and the volume of its chain item (`row_item`), a missed item has none (calories 0, volume 0); ape = 100 |k / true_kcal - 1|,
    so a missed item has 100 (0.5)."""
    pop = set(map(str, pop))
    sc = scored[scored["scene"].astype(str).isin(pop)].reset_index(drop=True)
    pos = {(str(s), int(i)): j for j, (s, i) in enumerate(zip(kept["scene"], kept["item"]))}
    found = sc["found"].to_numpy(int) == 1
    where = np.array([pos[(str(s), int(r))] if f else -1 for s, r, f in zip(sc["scene"], sc["row_item"].fillna(-1), found)], int)
    if (found & (where < 0)).any():
        raise ValueError("a found item has no kept chain item")
    out = sc[["scene", "gid", "family", "found", "true_kcal", "V_g", "exact"]].copy()
    t = sc["true_kcal"].to_numpy(float)
    for a in arms:
        k = np.where(found, np.asarray(kvals[a], float)[np.maximum(where, 0)], 0.0)
        v = np.where(found, np.asarray(vols[a], float)[np.maximum(where, 0)], 0.0)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[f"{a}_k"], out[f"{a}_v"], out[f"{a}_ape"] = k, v, np.where(t > 0, 100.0 * np.abs(k / t - 1.0), np.nan)
    return out


def kcal_terms(T_i, v_g, found, exact, vx, k, plate_idx, plate_total, n_plates: int) -> dict:
    """The two terms of docs/CONFIRM_ANATOMY.md section 4 (pipeline/tools/confirm_anatomy.py kcal_terms), in percent of the plate's true calories T: with, per scored item i of true calories T_i,
    v_i = V_X / V_g and r_i = (k_i / V_X) / (T_i / V_g) for a found item: V = sum T_i (v_i - 1) / T, R = sum T_i (r_i - 1) / T (split by exact name / other), X = sum T_i (v_i - 1)(r_i - 1) / T,
    M = - missed true calories / T, E = (P - sum of the found items' k) / T with P the plate's total of all kept items.  The terms add up to the signed error 100 (P / T - 1) exactly.  A found item whose
    V_X is zero or not finite counts v = 0 and has no R and X terms (its calories are 0 by 0.4); `r` is defined for a nonzero finite V_X."""
    T_i, v_g, vx, k = (np.asarray(x, float) for x in (T_i, v_g, vx, k))
    found = np.asarray(found).astype(int) == 1
    exact = np.asarray(exact).astype(float) > 0.5
    plate_idx = np.asarray(plate_idx, int)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.where(found & np.isfinite(vx), vx / v_g, 0.0)
        defined = found & np.isfinite(vx) & (vx != 0) & (T_i > 0) & np.isfinite(k)
        r = np.where(defined, k * v_g / (vx * T_i), np.nan)
    z = lambda a: np.bincount(plate_idx, weights=np.asarray(a, float), minlength=n_plates)          # noqa: E731
    T = z(T_i)
    tV = np.where(found, T_i * (v - 1.0), 0.0)
    rm1 = np.where(defined, r - 1.0, 0.0)
    tRe, tRo = np.where(found & exact, T_i * rm1, 0.0), np.where(found & ~exact, T_i * rm1, 0.0)
    tX = np.where(found, T_i * (v - 1.0) * rm1, 0.0)
    tM = np.where(~found, -T_i, 0.0)
    E = (np.asarray(plate_total, float) - z(np.where(found, k, 0.0))) / T
    out = {key: 100.0 * z(a) / T for key, a in (("V", tV), ("R_exact", tRe), ("R_other", tRo), ("X", tX), ("M", tM))}
    out["E"] = 100.0 * E
    out["R"] = out["R_exact"] + out["R_other"]
    out["e"] = 100.0 * (np.asarray(plate_total, float) / T - 1.0)
    out["e_check"] = out["V"] + out["R"] + out["X"] + out["M"] + out["E"]
    out["undefined_r"] = int((found & ~defined).sum())
    return out


# ------------------------------------------------------------------ statistics and intervals (0.5)
def finite_median(x) -> float:
    x = np.asarray(x, float)
    return float(np.median(x)) if len(x) else float("nan")


def plate_stats(pt: pd.DataFrame, arms, draws: SS.Draws, idx: np.ndarray) -> dict:
    """Per arm over the plates of `pt` (the same plates for every arm): n, median per-plate APE with its percentile interval over the SAME draws for every arm, signed median, mean APE, share of plates within
    20 percent, and the paired difference (median APE of the arm minus that of R0, same plates) with its interval from the same draws."""
    med = {a: draws.medians(pt[f"{a}_ape"].to_numpy(float), idx) for a in arms}
    out = {}
    for a in arms:
        e, s = pt[f"{a}_ape"].to_numpy(float), pt[f"{a}_signed"].to_numpy(float)
        lo, hi = SS.interval(med[a])
        r = {"n_plates": int(len(pt)), "median_ape": finite_median(e), "lo": lo, "hi": hi, "signed_median": finite_median(s), "mean_ape": float(np.mean(e)) if len(e) else float("nan"),
             "share_within": 100.0 * float(np.mean(e <= WITHIN_PCT + TOL)) if len(e) else float("nan")}
        if a != "R0":
            dl, dh = SS.interval(med[a] - med["R0"])
            r["diff_R0"] = {"diff": finite_median(e) - finite_median(pt["R0_ape"].to_numpy(float)), "lo": dl, "hi": dh}
        out[a] = r
    return out


def item_stats(it: pd.DataFrame, arms, draws_s: SS.Draws, idx_s: np.ndarray, draws_f: SS.Draws, idx_f: np.ndarray) -> dict:
    """Per arm over the scored items of the kcal_pop plates (a missed item has APE 100): n items, median APE with percentile intervals for scenes and for family units as clusters (the same draws for every
    arm), the paired difference to R0 with both intervals, and the signed median of the found items."""
    ape = {a: it[f"{a}_ape"].to_numpy(float) for a in arms}
    ms = {a: draws_s.medians(ape[a], idx_s) for a in arms}
    mf = {a: draws_f.medians(ape[a], idx_f) for a in arms}
    found = it["found"].to_numpy(int) == 1
    t = it["true_kcal"].to_numpy(float)
    out = {}
    for a in arms:
        lo_s, hi_s = SS.interval(ms[a])
        lo_f, hi_f = SS.interval(mf[a])
        k = it[f"{a}_k"].to_numpy(float)
        sg = 100.0 * (k[found] / t[found] - 1.0)
        r = {"n_items": int(len(it)), "n_found": int(found.sum()), "median_ape": finite_median(ape[a]), "lo_scene": lo_s, "hi_scene": hi_s, "lo_family": lo_f, "hi_family": hi_f,
             "signed_median_found": finite_median(sg)}
        if a != "R0":
            d = finite_median(ape[a]) - finite_median(ape["R0"])
            dls, dhs = SS.interval(ms[a] - ms["R0"])
            dlf, dhf = SS.interval(mf[a] - mf["R0"])
            r["diff_R0"] = {"diff": d, "lo_scene": dls, "hi_scene": dhs, "lo_family": dlf, "hi_family": dhf}
        out[a] = r
    return out


def terms_stats(terms: dict, draws: SS.Draws, idx: np.ndarray) -> dict:
    """Medians over plates of the terms of one arm with their intervals (the plate draws), and the means (the means add up, the medians do not)."""
    out = {}
    for key in ("V", "R", "R_exact", "R_other", "X", "M", "E", "e"):
        x = np.asarray(terms[key], float)
        lo, hi = SS.interval(draws.medians(x, idx))
        out[key] = {"median": finite_median(x), "lo": lo, "hi": hi, "mean": float(np.mean(x))}
    out["closure_max_abs"] = float(np.max(np.abs(np.asarray(terms["e_check"]) - np.asarray(terms["e"])))) if len(terms["e"]) else 0.0
    out["undefined_r"] = int(terms["undefined_r"])
    return out


# ------------------------------------------------------------------ the cells of the tables
class Cell:
    """One root's plates at one order step: `kept` = every kept chain item of the loaded plates (the median rule of 0.4 reads the whole loaded set of the root), `scored` = the scored items, `plates` = the plate
    rows, `pop` = the kcal_pop plates (the population of every table), `vols` = every arm's volume per kept item, `aff` = the items the thin cap changes, `med` = the calories per mL by name (0.4)."""

    def __init__(self, root: str, kept: pd.DataFrame, scored: pd.DataFrame, plates: pd.DataFrame, prior: FT.Prior):
        self.root = root
        self.kept, self.scored, self.plates = kept.reset_index(drop=True), scored.reset_index(drop=True), plates.reset_index(drop=True)
        self.pop = sorted(self.plates.loc[self.plates["kcal_pop"] == 1, "scene"].astype(str))
        self.vols, self.aff = arm_volumes_kept(self.kept, prior)
        self.med = name_medians(self.kept["name"], self.kept["kcal"], self.kept["v_stock"])

    def pop_mask(self) -> np.ndarray:
        return self.kept["scene"].astype(str).isin(set(self.pop)).to_numpy()


def score_cell(cell: Cell, B: int = B_DEFAULT) -> tuple[dict, dict]:
    """Every number of one cell (one root at one step): per path K / E and arm, the per-plate numbers, the per-item numbers and (path K and E) the terms of CONFIRM_ANATOMY section 4; the same draws serve every
    arm (scenes: seed 20261205; family units for the per-item numbers: seed 20261204).  Returns (the record, {path: (plate table, item table)})."""
    pop = cell.pop
    draws_s = SS.Draws(pop, B, SEED_SCENE)
    pm = cell.pop_mask()
    rec = {"root": cell.root, "n_plates_loaded": int(len(cell.plates)), "n_plates_pop": int(len(pop)), "n_kept_loaded": int(len(cell.kept)), "n_kept_pop": int(pm.sum()), "paths": {}}
    tabs = {}
    draws_f = None
    for path in PATHS:
        kv, cnt_all = item_calories(cell.kept, cell.vols, path, cell.med)
        _, cnt_pop = item_calories(cell.kept[pm], {a: v[pm] for a, v in cell.vols.items()}, path, cell.med)
        pt = plate_table(cell.kept, cell.scored, pop, kv)
        it = item_table(cell.kept, cell.scored, pop, kv, cell.vols)
        if draws_f is None:
            draws_f = SS.Draws(it["family"].astype(str), B, SEED_FAMILY)
        idx_p, idx_s, idx_f = draws_s.index(pt["scene"]), draws_s.index(it["scene"]), draws_f.index(it["family"].astype(str))
        plate_idx = np.searchsorted(pt["scene"].to_numpy(), it["scene"].astype(str).to_numpy())
        terms = {}
        for a in ARMS:
            tm = kcal_terms(it["true_kcal"], it["V_g"], it["found"], it["exact"], it[f"{a}_v"], it[f"{a}_k"], plate_idx, pt[f"{a}_P"], len(pt))
            terms[a] = terms_stats(tm, draws_s, idx_p)
        rec["paths"][path] = {"plate": plate_stats(pt, ARMS, draws_s, idx_p), "item": item_stats(it, ARMS, draws_s, idx_s, draws_f, idx_f), "terms": terms,
                              "special_cases_loaded": cnt_all, "special_cases_pop": cnt_pop}
        tabs[path] = (pt, it)
    rec["thin_cap_items_pop"] = {a: int(np.asarray(cell.aff[a])[pm].sum()) for a in ("T2_C1", "T2_C2")}
    return rec, tabs


def read_derived(out: Path, files: tuple) -> dict:
    """The derived tables of one part (kept items, scored items, plates; all roots in each file)."""
    out = Path(out)
    kept = FC.read_rows(out / files[0])
    scored = FC.read_rows(out / files[1])
    plates = pd.read_csv(out / files[2], dtype={"root": str, "scene": str}, float_precision="round_trip")
    for d, col in ((kept, "name"), (kept, "family"), (kept, "gate_path"), (kept, "kind"), (kept, "prov"), (scored, "family"), (scored, "true_name")):
        d[col] = d[col].fillna("")
    return {"kept": kept, "scored": scored, "plates": plates}


def load_cells(step: str, prior: FT.Prior, out: Path = OUT) -> dict:
    """{root: Cell}: step "fit" = validation and the plates of the first sealed set without an item of a HOLD family; step "all" = the same plus the other plates of the first sealed set (their files are read
    only here, after step 1 is committed)."""
    if step not in STEPS:
        raise ValueError(f"unknown step {step!r}")
    parts = [read_derived(out, FILES["fit"])]
    if step == "all":
        parts.append(read_derived(out, FILES["hold"]))
    cells = {}
    for root in ROOTS:
        sel = [{k: p[k][p[k]["root"] == root] for k in ("kept", "scored", "plates")} for p in parts]
        d = {k: pd.concat([s[k] for s in sel], ignore_index=True) for k in ("kept", "scored", "plates")}
        if step == "fit" and (d["plates"]["hold_plate"] == 1).any():
            raise ValueError("a plate with an item of a HOLD family is among the plates of step 1")
        cells[root] = Cell(root, d["kept"].sort_values(["scene", "item"]), d["scored"].sort_values(["scene", "gid"]), d["plates"].sort_values("scene"), prior)
    return cells


# ------------------------------------------------------------------ the pipeline's own pricing function, under a guard that refuses every model call (0.4)
@contextlib.contextmanager
def cache_only(cache_file, misses: list):
    """Inside the block the pipeline's pricing function reads kcal_fallback's cache ($KCAL_FALLBACK_CACHE = `cache_file`, then the shipped cache) and every language-model call is refused: kcal_fallback.ask() is
    replaced by a wrapper that hands it a chat function that raises, OPENAI_BASE_URL is unset, so that even a configured endpoint cannot lead to a call; an ask() without a cached answer is appended to `misses`
    as (name, variant).  Everything is restored on exit; the in-process cache is reset on entry and exit."""
    from foodscan import kcal_fallback as KF
    orig = KF.ask
    saved = {k: os.environ.get(k) for k in ("KCAL_FALLBACK_CACHE", "OPENAI_BASE_URL")}

    def refuse(messages, model):
        raise RuntimeError("fullplates_kcal: a model call is not allowed in cache-only pricing")

    def spy(name, chat=None, model=None, variant="", messages=None):
        out = orig(name, refuse, model, variant, messages)
        if out[0] is None:
            misses.append((name, variant))
        return out

    tmp = None
    try:
        if cache_file is None:
            tmp = tempfile.mkdtemp(prefix="kcal_cache_none_")
            cache_file = Path(tmp) / "none.json"
        os.environ["KCAL_FALLBACK_CACHE"] = str(cache_file)
        os.environ.pop("OPENAI_BASE_URL", None)
        KF.reset()
        KF.ask = spy
        yield
    finally:
        KF.ask = orig
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        KF.reset()
        if tmp:
            try:
                os.rmdir(tmp)
            except OSError:
                pass


def pipeline_kcal(name, mass_volume, envelope, footprint, height) -> float:
    """The calories the pipeline's own pricing function (foodscan.main._price: the mass rule density_table.estimate_mass on the mass volume, then the nutrition table, then the cached fallback) gives an item of
    this name, footprint and height at this mass volume; NaN when the pipeline gives it no calories (an envelope not above 0).  Call it only inside `cache_only`."""
    from foodscan import main as M
    it = {"name": name, "volume_envelope_ml": float(envelope), "mass_volume_ml": float(mass_volume), "footprint_cm2": float(footprint), "height_mm": float(height), "warnings": []}
    M._price(it)
    k = it.get("kcal")
    return float("nan") if k is None else float(k)


def mass_rule_of(name, mass_volume, footprint, height) -> str:
    """The mass rule density_table.estimate_mass applies to the item (envelope_bulk, solid_material or thin_layer)."""
    from foodscan.density_table import estimate_mass
    return estimate_mass(name, None, float(mass_volume), float(footprint), float(height))["mass_rule"]


# ------------------------------------------------------------------ identity gate (0.3)
def kept_kcal_sum(kept: pd.DataFrame) -> pd.Series:
    """Per plate: the sum of the kept items' kcal (absent counts 0, M10)."""
    return kept.assign(_k=kept["kcal"].fillna(0.0)).groupby("scene")["_k"].sum()


def identity_points(root: str, kept: pd.DataFrame, scored: pd.DataFrame, plates: pd.DataFrame) -> dict:
    """The three points of 0.3 for one root (point 3 is evaluated for `main`; for another root the median is recorded).  Point 1: for every found row the JSON's kcal of the chain item `row_item` (absent
    counts 0) equals the published pred_kcal to 1e-9 relative.  Point 2: per plate 100 (sum of the kept items' kcal / sum of true_kcal over the scored items - 1) equals the published tot_k_sgn to 1e-6 relative
    and its absolute value the published tot_k_ape (every plate that has a published value).  Point 3: the median of tot_k_ape over the kcal_pop plates, against the printed 23.3 (main)."""
    pos = {(str(s), int(i)): k for s, i, k in zip(kept["scene"], kept["item"], kept["kcal"].fillna(0.0))}
    f = scored[scored["found"].astype(int) == 1]
    kj = np.array([pos[(str(s), int(r))] for s, r in zip(f["scene"], f["row_item"])], float)
    ok1 = rel_close(kj, f["pred_kcal"].to_numpy(float), ROW_RTOL)
    p1 = {"n_rows": int(len(f)), "n_fail": int((~ok1).sum()), "max_rel_dev": float(np.max(np.abs(kj - f["pred_kcal"].to_numpy(float)) / np.maximum(np.abs(f["pred_kcal"].to_numpy(float)), ATOL))) if len(f) else 0.0}
    p1["passed"] = bool(p1["n_fail"] == 0 and p1["n_rows"] > 0)
    P = kept_kcal_sum(kept)
    T = scored.groupby("scene")["true_kcal"].sum()
    pl = plates[plates["tot_k_sgn"].notna()]
    sc = pl["scene"].astype(str).to_numpy()
    sgn = 100.0 * (P.reindex(sc).to_numpy(float) / T.reindex(sc).to_numpy(float) - 1.0)
    ok_s = rel_close(sgn, pl["tot_k_sgn"].to_numpy(float), PLATE_RTOL)
    ok_a = rel_close(np.abs(sgn), pl["tot_k_ape"].to_numpy(float), PLATE_RTOL)
    ok2 = ok_s & ok_a
    dev = np.abs(sgn - pl["tot_k_sgn"].to_numpy(float)) / np.maximum(np.abs(pl["tot_k_sgn"].to_numpy(float)), ATOL)
    p2 = {"n_plates": int(len(pl)), "n_plates_pop": int((plates["kcal_pop"] == 1).sum()), "n_fail": int((~ok2).sum()), "max_rel_dev_signed": float(np.max(dev)) if len(dev) else 0.0,
          "failed_scenes": sorted(sc[~ok2].tolist())[:20]}
    p2["passed"] = bool(p2["n_fail"] == 0 and p2["n_plates"] > 0)
    popv = plates.loc[plates["kcal_pop"] == 1, "tot_k_ape"].to_numpy(float)
    med = float(np.median(popv)) if len(popv) else float("nan")
    p3 = {"median_tot_k_ape_pop": med, "n_plates_pop": int(len(popv))}
    if root == "main":
        p3.update(printed=PRINTED_MAIN_MEDIAN[0], decimals=PRINTED_MAIN_MEDIAN[1], passed=FC.printed_ok(med, *PRINTED_MAIN_MEDIAN))
    else:
        p3.update(printed=None, decimals=None, passed=True, note="no printed value is declared for this root; recorded only")
    return {"point1": p1, "point2": p2, "point3": p3, "declared_passed": bool(p1["passed"] and p2["passed"] and p3["passed"])}


def join_checks(root: str, built: dict, tv_names: dict | None = None) -> dict:
    """What the three points assume about the joins (not part of 0.3, but the gate fails if one does not hold): the kept items of the JSON are exactly stage 2's chain items (counted in build_root); the JSON's
    volume_pipeline_ml, volume_ml, envelope and footprint equal stage 2's v_stock, v_env and footprint; the learned correction is off (volume_ml equals volume_pipeline_ml); the chain's names equal the names of
    stage 2's three-volume rows; the number of kept items of a plate equals the published n_items and the items that are no row equal the published extras plus absorbed."""
    k, pl = built["kept"], built["plates"]
    d_vol = rel_close(k["volume_pipeline_ml"], k["v_stock"], 1e-9)
    d_alias = rel_close(k["volume_ml"], k["volume_pipeline_ml"], 1e-12)
    d_env = rel_close(k["volume_envelope_ml"], k["v_env"], 1e-9)
    d_fp = rel_close(k["json_footprint_cm2"], k["footprint_cm2"], 1e-9)
    n_kept = k.groupby("scene").size()
    n_non = (k["is_row"] == 0).groupby(k["scene"]).sum()
    sc = pl["scene"].astype(str).to_numpy()
    ok_n = (n_kept.reindex(sc).to_numpy() == pl["n_items"].to_numpy(int))
    ok_x = (n_non.reindex(sc).to_numpy() == (pl["extras"] + pl["absorbed"]).to_numpy(int))
    out = {"counts": built["counts"], "n_kept": int(len(k)), "volume_pipeline_vs_v_stock_fail": int((~d_vol).sum()), "volume_ml_vs_pipeline_fail": int((~d_alias).sum()),
           "envelope_vs_v_env_fail": int((~d_env).sum()), "footprint_fail": int((~d_fp).sum()), "n_items_vs_published_fail": int((~ok_n).sum()), "extras_vs_published_fail": int((~ok_x).sum()),
           "statuses": {str(s): int(n) for s, n in pd.Series(list(built["status"].values())).value_counts().items()}}
    if tv_names is not None:
        bad = [(s, int(i)) for s, i, n in zip(k["scene"], k["item"], k["name"]) if FT.norm_name(tv_names.get((root, str(s), int(i)))) != FT.norm_name(n)]
        out["names_vs_stage2_fail"] = len(bad)
    out["passed"] = bool(all(out[c] == 0 for c in ("volume_pipeline_vs_v_stock_fail", "volume_ml_vs_pipeline_fail", "envelope_vs_v_env_fail", "footprint_fail", "n_items_vs_published_fail",
                                                      "extras_vs_published_fail") + (("names_vs_stage2_fail",) if tv_names is not None else ())) and out["counts"]["json_only"] == 0 and out["counts"]["stage2_only"] == 0)
    return out


def r0_readout(kept: pd.DataFrame, scored: pd.DataFrame, plates: pd.DataFrame) -> dict:
    """R0 only: the medians over the kcal_pop plates of the volume term V, the calories-per-mL term R (path K) and of the per-plate APE with exact calories per mL (path E), the numbers that
    docs/CONFIRM_ANATOMY.md section 4 prints for FROZEN-1 ('APE if kcal per mL were exact (oracle)' is |V + M + E|, which is path E at R0)."""
    pop = sorted(plates.loc[plates["kcal_pop"] == 1, "scene"].astype(str))
    vols = {"R0": kept["v_stock"].to_numpy(float)}
    kk, _ = item_calories(kept, vols, "K", None, arms=("R0",))
    ke, _ = item_calories(kept, vols, "E", None, arms=("R0",))
    ptk = plate_table(kept, scored, pop, kk, arms=("R0",))
    pte = plate_table(kept, scored, pop, ke, arms=("R0",))
    itk = item_table(kept, scored, pop, kk, vols, arms=("R0",))
    pi = np.searchsorted(ptk["scene"].to_numpy(), itk["scene"].astype(str).to_numpy())
    tm = kcal_terms(itk["true_kcal"], itk["V_g"], itk["found"], itk["exact"], itk["R0_v"], itk["R0_k"], pi, ptk["R0_P"], len(ptk))
    return {"n_plates": int(len(pop)), "V": finite_median(tm["V"]), "R": finite_median(tm["R"]), "E_exact_ape": finite_median(pte["R0_ape"]), "median_ape_K": finite_median(ptk["R0_ape"]),
            "closure_max_abs": float(np.max(np.abs(tm["e_check"] - tm["e"]))) if len(pop) else 0.0, "undefined_r": int(tm["undefined_r"])}


def anatomy_reference(repo: Path = REPO) -> dict:
    """The committed numbers of docs/CONFIRM_ANATOMY.md section 4 for FROZEN-1, full precision: {root: {"V", "R", "E_exact"}} for main (the 'sealed' set) and val."""
    out = {}
    for root, set_ in ANATOMY_SET.items():
        rec = {}
        for fname, col, key in ANATOMY_CHECKS:
            d = pd.read_csv(Path(repo) / "results/confirm_anatomy" / fname)
            r = d[(d["set"] == set_) & (d["arm"] == "FROZEN1")]
            if len(r) != 1:
                raise ValueError(f"{fname}: no unique FROZEN1 row for the set {set_}")
            rec[key] = float(r.iloc[0][col])
        out[root] = rec
    return out


def terms_reproduction(r0: dict, ref: dict | None) -> dict:
    """Does the read-out reproduce the published two terms of FROZEN-1 on R0?  Each of V, R and the oracle APE equals the committed value to 1e-6 (and so the printed one)."""
    if ref is None:
        return {"checked": False, "reproduced": None}
    chk = {}
    for key, mine in (("V", r0["V"]), ("R", r0["R"]), ("E_exact", r0["E_exact_ape"])):
        chk[key] = {"mine": mine, "published": ref[key], "abs_diff": abs(mine - ref[key]), "equal_1e6": bool(abs(mine - ref[key]) <= 1e-6), "equal_printed_1dec": bool(round(mine, 1) == round(ref[key], 1))}
    return {"checked": True, "terms": chk, "reproduced": bool(all(c["equal_1e6"] for c in chk.values()))}


def stage_identity(out: Path = OUT, runs_dir: Path = RUNS, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """0.3 on the committed code, over ALL plates of the three roots (only compared with the published numbers; nothing is tabulated by family): the three points, the join checks, the R0 reproduction of the
    published two terms.  Writes identity5.json; the stage stops (nothing is scored) when `passed` is false."""
    require_declaration(repo, doc, allow_dirty)
    st = require_clean_code(allow_dirty, repo)
    tv = FT.chain_name_lookup(repo)
    ref = anatomy_reference(repo)
    res = {"declaration_sha256": DECL_SHA256, "code": st, "roots": {}, "left_out_by_stage2": None}
    ident2 = load_json(Path(repo) / "results/fullplates/stage2/identity2.json")
    res["left_out_by_stage2"] = {r: len(ident2["left_out_scenes"].get(r, [])) for r in ROOTS}
    sha_files = {}
    for root in ROOTS:
        built = build_root(root, runs_dir, repo)
        pts = identity_points(root, built["kept"], built["scored"], built["plates"])
        jc = join_checks(root, built, tv)
        r0 = r0_readout(built["kept"], built["scored"], built["plates"])
        rep = terms_reproduction(r0, ref.get(root))
        res["roots"][root] = {"points": pts, "joins": jc, "r0_terms": r0, "terms_reproduction": rep, "n_run_files": int(len(built["sha"])), "runs_sha256_list_sha256": sha256_bytes(runs_sha_text(built["sha"]).encode())}
        sha_files[root] = runs_sha_text(built["sha"])
    res["declared_passed"] = bool(all(r["points"]["declared_passed"] for r in res["roots"].values()))
    res["joins_ok"] = bool(all(r["joins"]["passed"] for r in res["roots"].values()) and not any(res["left_out_by_stage2"].values()))
    res["passed"] = bool(res["declared_passed"] and res["joins_ok"])
    res["two_term_readout_reproduced"] = {r: res["roots"][r]["terms_reproduction"]["reproduced"] for r in ROOTS}
    Path(out).mkdir(parents=True, exist_ok=True)
    dump(res, Path(out) / "identity5.json")
    return res


# ------------------------------------------------------------------ the proportionality question (0.4)
def spread_by_name(names, values) -> pd.DataFrame:
    """Per name (stripped): n, min, max and the relative spread (max - min) / min of `values` over the items of that name (0 when constant; NaN when the minimum is not above 0); items with a missing value are
    left out."""
    d = pd.DataFrame({"name": [FT.norm_name(x) for x in names], "v": np.asarray(values, float)})
    d = d[np.isfinite(d["v"])]
    g = d.groupby("name")["v"].agg(["size", "min", "max"]).reset_index().rename(columns={"size": "n"})
    g["spread"] = np.where(g["min"] > 0, (g["max"] - g["min"]) / g["min"].where(g["min"] > 0, np.nan), np.nan)
    return g


def prop_root(root: str, kept: pd.DataFrame, vols: dict, cache_file) -> tuple[dict, pd.DataFrame]:
    """The data checks of 0.4 for one root: (1) the mass rule of every priced item (the pipeline's own estimate_mass), (2) the pipeline's whole pricing function (foodscan.main._price, cache-only) at the
    item's own mass volume reproduces the chain's kcal, and at half and twice the mass volume gives half and twice the calories (is it exactly proportional to its own volume input?), (3) the ratio of the
    mass volume the pricing function takes to the volume the chain reports (v_stock) by gate path, (4) kcal / v_stock and kcal / mass volume per name (is it constant within the root?), (5) the formula
    kcal * V_X / v_stock against the pipeline's function at the mass volume mass_volume * V_X / v_stock, for every arm.  Returns (the record, the table of the names whose kcal / v_stock deviates)."""
    k = kept.reset_index(drop=True)
    pres = k["kcal"].notna().to_numpy()
    pos = (k["v_stock"] > 0).to_numpy()
    rec = {"n_kept": int(len(k)), "n_kcal_absent": int((~pres).sum()), "n_priced": int(pres.sum()), "n_priced_v_stock_not_positive": int((pres & ~pos).sum()),
           "n_absent_v_stock_positive": int((~pres & pos).sum())}
    # (1) the mass rules
    rules = {}
    for i in np.flatnonzero(pres):
        r = mass_rule_of(k["name"][i], k["mass_volume_ml"][i], k["json_footprint_cm2"][i], k["height_mm"][i])
        rules[r] = rules.get(r, 0) + 1
    rec["mass_rules_of_priced_items"] = rules
    # (2) the pipeline's function: reproduction and proportionality in its own volume input
    misses: list = []
    kf = np.full(len(k), np.nan)
    half, dbl = np.full(len(k), np.nan), np.full(len(k), np.nan)
    absent_nan = []
    with cache_only(cache_file, misses):
        for i in range(len(k)):
            args = (k["name"][i], None, k["volume_envelope_ml"][i], k["json_footprint_cm2"][i], k["height_mm"][i])
            mv = float(k["mass_volume_ml"][i])
            if pres[i]:
                kf[i] = pipeline_kcal(args[0], mv, *args[2:])
                half[i], dbl[i] = pipeline_kcal(args[0], 0.5 * mv, *args[2:]), pipeline_kcal(args[0], 2.0 * mv, *args[2:])
            else:
                absent_nan.append(bool(np.isnan(pipeline_kcal(args[0], mv, *args[2:]))))
    same = rel_close(kf[pres], k["kcal"].to_numpy(float)[pres], PIPE_RTOL)
    lin = rel_close(dbl[pres], 2.0 * kf[pres], PIPE_RTOL) & rel_close(half[pres], 0.5 * kf[pres], PIPE_RTOL)
    rec["pipeline_reproduces_kcal"] = {"n": int(pres.sum()), "n_equal": int(same.sum()), "n_not_equal": int((~same).sum()), "absent_items_priced_nothing": bool(all(absent_nan)) if absent_nan else True,
                                       "cache_misses": sorted({m[0] for m in misses})}
    rec["pipeline_proportional_in_mass_volume"] = {"n": int(pres.sum()), "n_proportional": int(lin.sum()), "n_not_proportional": int((~lin).sum())}
    # (3) the mass volume against the reported volume
    sel = pres & pos
    phi = k["mass_volume_ml"].to_numpy(float)[sel] / k["v_stock"].to_numpy(float)[sel]
    path = k["gate_path"].to_numpy(str)[sel]
    ph = {}
    for p in ("carve", "plane"):
        x = phi[path == p]
        ph[p] = {"n": int(len(x)), "min": float(x.min()) if len(x) else None, "median": float(np.median(x)) if len(x) else None, "max": float(x.max()) if len(x) else None,
                 "n_not_one": int((np.abs(x - 1.0) > 1e-9).sum()), "n_distinct": int(len(np.unique(np.round(x, 9))))}
    rec["mass_volume_over_v_stock_by_gate_path"] = ph
    # (4) per name
    ratio = np.where(sel, k["kcal"].to_numpy(float) / np.where(pos, k["v_stock"].to_numpy(float), np.nan), np.nan)
    price_mv = np.where(pres, k["kcal"].to_numpy(float) / k["mass_volume_ml"].to_numpy(float), np.nan)
    a = spread_by_name(k["name"], np.where(sel, ratio, np.nan))
    b = spread_by_name(k["name"], np.where(sel, price_mv, np.nan))
    a2, b2 = a[a["n"] >= 2], b[b["n"] >= 2]
    dev = a2[a2["spread"] > CONST_TOL].sort_values("spread", ascending=False)
    rec["per_name_kcal_per_v_stock"] = {"n_names": int(len(a)), "n_names_with_2_items_or_more": int(len(a2)), "n_deviating": int(len(dev)), "largest_spread": float(a2["spread"].max()) if len(a2) else None,
                                         "tolerance": CONST_TOL}
    rec["per_name_kcal_per_mass_volume"] = {"n_names_with_2_items_or_more": int(len(b2)), "n_deviating": int((b2["spread"] > CONST_TOL).sum()), "largest_spread": float(b2["spread"].max()) if len(b2) else None}
    nm = dev.merge(b[["name", "spread"]].rename(columns={"spread": "spread_per_mass_volume"}), on="name", how="left").rename(columns={"min": "kcal_per_ml_min", "max": "kcal_per_ml_max", "n": "n_items"})
    d2 = pd.DataFrame({"name": [FT.norm_name(x) for x in k["name"]], "phi": np.where(sel, k["mass_volume_ml"].to_numpy(float) / np.where(pos, k["v_stock"].to_numpy(float), np.nan), np.nan),
                       "path": k["gate_path"].to_numpy(str)})
    g = d2[np.isfinite(d2["phi"])].groupby("name").agg(phi_min=("phi", "min"), phi_max=("phi", "max"), n_carve=("path", lambda s: int((s == "carve").sum())), n_plane=("path", lambda s: int((s == "plane").sum()))).reset_index()
    nm = nm.merge(g, on="name", how="left")
    nm.insert(0, "root", root)
    # (5) the formula against the pipeline's function, every arm
    fv = {}
    with cache_only(cache_file, []):
        for arm in ARMS:
            if arm == "R0":
                continue
            vx = np.asarray(vols[arm], float)
            ok = sel & np.isfinite(vx) & (vx > 0)
            form, func = [], []
            for i in np.flatnonzero(ok):
                form.append(k["kcal"][i] * vx[i] / k["v_stock"][i])
                func.append(pipeline_kcal(k["name"][i], k["mass_volume_ml"][i] * vx[i] / k["v_stock"][i], k["volume_envelope_ml"][i], k["json_footprint_cm2"][i], k["height_mm"][i]))
            form, func = np.array(form, float), np.array(func, float)
            same_f = rel_close(form, func, PIPE_RTOL)
            fv[arm] = {"n": int(ok.sum()), "n_equal": int(same_f.sum()), "max_rel_dev": float(np.max(np.abs(form - func) / np.maximum(np.abs(form), ATOL))) if len(form) else 0.0}
    rec["formula_vs_pipeline_function"] = fv
    return rec, nm


def stage_prop(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """prop5.json and prop5_names.csv over the items of order step 1 (validation and the plates without an item of a HOLD family; no name of an item of a HOLD plate is listed)."""
    require_declaration(repo, doc, allow_dirty)
    st = require_clean_code(allow_dirty, repo)
    require_identity(out, repo, allow_dirty)
    require_files([Path(out) / f for f in FILES["fit"]], repo, allow_dirty, "the derived tables of step 1")
    prior = FT.load_prior()
    cells = load_cells("fit", prior, out)
    res = {"set": "validation and the plates of the first sealed set without an item of a HOLD family (order step 1)", "code": st, "roots": {}}
    names = []
    for root in ROOTS:
        c = cells[root]
        cache = Path(repo) / PUB[root] / "kcal_cache.json"
        res["roots"][root], nm = prop_root(root, c.kept, c.vols, cache if cache.exists() else None)
        res["roots"][root]["cache_file"] = (PUB[root] + "/kcal_cache.json") if cache.exists() else None
        names.append(nm)
    pd.concat(names, ignore_index=True).to_csv(Path(out) / "prop5_names.csv", index=False)
    dump(res, Path(out) / "prop5.json")
    return res


# ------------------------------------------------------------------ join: the derived tables
def write_part(parts: dict, files: tuple, out: Path) -> dict:
    """Writes one part's three files (`parts` = {root: {kept, scored, plates}}); returns {file: sha256, rows}."""
    out = Path(out)
    kept = pd.concat([parts[r]["kept"][list(KEPT_COLS)] for r in ROOTS if r in parts], ignore_index=True)
    scored = pd.concat([parts[r]["scored"][list(SCORED_COLS)] for r in ROOTS if r in parts], ignore_index=True)
    plates = pd.concat([parts[r]["plates"][list(PLATE_COLS)] for r in ROOTS if r in parts], ignore_index=True)
    info = {}
    info[files[0]] = FC.write_gz_csv(kept, out / files[0])
    info[files[1]] = FC.write_gz_csv(scored, out / files[1])
    (out / files[2]).write_text(plates.to_csv(index=False))
    info[files[2]] = {"sha256": sha256_file(out / files[2]), "rows": int(len(plates))}
    return info


def stage_join(part: str = "fit", out: Path = OUT, runs_dir: Path = RUNS, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """The derived tables from the run JSON of the three roots (outside git), stage 2's rows and the published rows.  part "fit": validation and, for the first sealed set, the plates that hold no item of a HOLD
    family (the others are not written); part "hold": the plates of the first sealed set that hold such an item (only after order step 1 is committed).  The sha256 lists of the run files used are written
    with part "fit" (a file name carries no content)."""
    if part not in FILES:
        raise ValueError(f"unknown part {part!r}")
    require_declaration(repo, doc, allow_dirty)
    st = require_clean_code(allow_dirty, repo)
    out = Path(out)
    if part == "hold":
        require_files([out / "readout5.json", out / "plates5_fit.csv", out / "TABLES_KCAL.md"], repo, allow_dirty, "the files of order step 1")
    out.mkdir(parents=True, exist_ok=True)
    built = {r: build_root(r, runs_dir, repo) for r in ROOTS}
    split = {r: split_hold_plates(built[r]) for r in ROOTS}
    if part == "fit":
        for r in ROOTS:
            (out / f"runs_sha256_{r}.txt").write_text(runs_sha_text(built[r]["sha"]))
        sel = {r: split[r][0] for r in ROOTS}
    else:
        sel = {r: split[r][1] for r in SEALED}
    info = write_part(sel, FILES[part], out)
    rec = {"part": part, "code": st, "files": info, "plates": {r: int(len(sel[r]["plates"])) for r in sel}, "kept_items": {r: int(len(sel[r]["kept"])) for r in sel},
           "scored_items": {r: int(len(sel[r]["scored"])) for r in sel}, "kcal_pop_plates": {r: int((sel[r]["plates"]["kcal_pop"] == 1).sum()) for r in sel},
           "run_files": {r: int(len(built[r]["sha"])) for r in ROOTS}}
    dump(rec, out / f"join5_{part}.json")
    return rec


# ------------------------------------------------------------------ cross-checks of the arms against the committed files of stages 2 and 4
def crosscheck_thin(cell: Cell, label: str, repo: Path = REPO, out: Path = OUT) -> dict:
    """The arms R0, C2, C1, T2(C1), T2(C2) of every scored item of the plates of `cell` (found: its chain item's volume; missed: 0) against stage 4's committed rows (results/fullplates/thin/rows_thin.csv.gz,
    cell `label` K/ip, K/v3b or K/val: the non-HOLD items of the root), matched on (scene, true volume); equal to 1e-9 relative.  Items of the plates of the cell all appear there (a plate of step 1 holds no
    HOLD item)."""
    rt = pd.read_csv(Path(repo) / "results/fullplates/thin/rows_thin.csv.gz", low_memory=False, float_precision="round_trip", dtype={"scene": str})
    rt = rt[rt["cell"] == label]
    key = lambda s, v: (str(s), round(float(v), 9))                                                     # noqa: E731
    ref = {}
    for s, v, *a in zip(rt["scene"], rt["vt"], rt["R0"], rt["C2"], rt["C1"], rt["T2_C1"], rt["T2_C2"]):
        ref.setdefault(key(s, v), []).append(a)
    arms = ("R0", "C2", "C1", "T2_C1", "T2_C2")
    pos = {(str(s), int(i)): j for j, (s, i) in enumerate(zip(cell.kept["scene"], cell.kept["item"]))}
    sc = cell.scored
    n, bad, dup, missing = 0, 0, 0, 0
    worst = 0.0
    for s, g, f, ri, vg in zip(sc["scene"], sc["gid"], sc["found"], sc["row_item"], sc["V_g"]):
        r = ref.get(key(s, vg))
        if r is None:
            missing += 1
            continue
        if len(r) > 1:
            dup += 1
            continue
        mine = [float(cell.vols[a][pos[(str(s), int(ri))]]) if int(f) == 1 else 0.0 for a in arms]
        n += 1
        d = np.abs(np.array(mine) - np.array(r[0])) / np.maximum(np.maximum(np.abs(mine), np.abs(r[0])), ATOL)
        worst = max(worst, float(d.max()))
        bad += int((d > 1e-9).any())
    return {"cell": label, "n_items_compared": n, "n_not_equal": bad, "n_without_partner": missing, "n_ambiguous_keys": dup, "max_rel_dev": worst,
            "passed": bool(n > 0 and bad == 0 and missing == 0)}


def volume_plate_totals(cell: Cell, arms=("R0", "CV", "C2", "C1")) -> pd.DataFrame:
    """Per plate of the loaded set: the sum of the arm's volume over ALL kept chain items (stage 2's plate total) and the sum of the true volumes of the scored items; ape = 100 |V / Vt - 1|."""
    ks = cell.kept["scene"].astype(str).to_numpy()
    scenes = np.array(sorted(set(ks)))
    ki = np.searchsorted(scenes, ks)
    ss = cell.scored["scene"].astype(str).to_numpy()
    si = np.searchsorted(scenes, ss)
    vt = np.bincount(si, weights=cell.scored["V_g"].to_numpy(float), minlength=len(scenes))
    out = pd.DataFrame({"scene": scenes, "vt_sum": vt})
    for a in arms:
        v = np.bincount(ki, weights=np.asarray(cell.vols[a], float), minlength=len(scenes))
        out[f"{a}_v"], out[f"{a}_ape"] = v, 100.0 * np.abs(v / vt - 1.0)
    return out


def crosscheck_volume_val(cell: Cell, repo: Path = REPO) -> dict:
    """Validation: the median per-plate total volume APE of R0, CV, C2, C1 over all 95 plates against stage 2's committed table (results/fullplates/stage2/plates2_val.csv, group all)."""
    ref = pd.read_csv(Path(repo) / "results/fullplates/stage2/plates2_val.csv")
    ref = ref[ref["group"] == "all"].set_index("arm")
    t = volume_plate_totals(cell)
    out = {}
    for a in ("R0", "CV", "C2", "C1"):
        m = float(np.median(t[f"{a}_ape"]))
        out[a] = {"mine": m, "stage2": float(ref.loc[a, "median_ape"]), "equal_1e9": bool(abs(m - float(ref.loc[a, "median_ape"])) <= 1e-9 * max(1.0, abs(m)))}
    out["passed"] = bool(all(v["equal_1e9"] for v in out.values()))
    return out


def crosscheck_volume_sealed(cell: Cell, repo: Path = REPO) -> dict:
    """Order step 2: the per-plate volume totals of every plate of a sealed root against stage 2's committed hold2_plate_totals.csv (R0_v, CV_v, C2_v, C1_v), equal to 1e-9 relative."""
    ref = pd.read_csv(Path(repo) / "results/fullplates/stage2/hold2_plate_totals.csv", dtype={"scene": str})
    ref = ref[ref["root"] == cell.root].set_index("scene")
    t = volume_plate_totals(cell).set_index("scene")
    miss = sorted(set(t.index) - set(ref.index))
    both = t.index.intersection(ref.index)
    worst, bad = 0.0, 0
    for a in ("R0", "CV", "C2", "C1"):
        d = np.abs(t.loc[both, f"{a}_v"].to_numpy(float) - ref.loc[both, f"{a}_v"].to_numpy(float)) / np.maximum(np.abs(ref.loc[both, f"{a}_v"].to_numpy(float)), ATOL)
        worst, bad = max(worst, float(d.max())), bad + int((d > 1e-9).sum())
    return {"root": cell.root, "n_plates": int(len(both)), "n_without_partner": int(len(miss)), "n_not_equal": bad, "max_rel_dev": worst, "passed": bool(len(both) > 0 and not miss and bad == 0)}


# ------------------------------------------------------------------ the two order steps (0.6)
STEP_LABEL = {"fit": "order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family",
              "all": "all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows"}


def run_step(step: str, out: Path, B: int, repo: Path, prior: FT.Prior, st: dict) -> dict:
    cells = load_cells(step, prior, out)
    roots = ROOTS if step == "fit" else SEALED
    res = {"step": step, "label": STEP_LABEL[step], "code": st, "identity5_sha256": sha256_file(Path(out) / "identity5.json"), "B": B, "seeds": {"scene": SEED_SCENE, "family": SEED_FAMILY},
           "arms": list(ARMS), "paths": list(PATHS), "cells": {}, "crosschecks": {}}
    plate_rows, item_rows = [], []
    for root in roots:
        rec, tabs = score_cell(cells[root], B)
        res["cells"][root] = rec
        for path, (pt, it) in tabs.items():
            plate_rows.append(pt.assign(root=root, path=path))
            item_rows.append(it.assign(root=root, path=path))
    if step == "fit":
        res["crosschecks"]["volume_val"] = crosscheck_volume_val(cells["val"], repo)
        for root, lab in (("val", "K/val"), ("main", "K/ip"), ("v3b_nom", "K/v3b")):
            res["crosschecks"][f"thin_rows_{root}"] = crosscheck_thin(cells[root], lab, repo, out)
    else:
        for root in SEALED:
            res["crosschecks"][f"volume_sealed_{root}"] = crosscheck_volume_sealed(cells[root], repo)
    res["crosschecks_passed"] = bool(all(v["passed"] for v in res["crosschecks"].values()))
    sfx = step
    pd.concat(plate_rows, ignore_index=True).to_csv(Path(out) / f"plates5_{sfx}.csv", index=False)
    FC.write_gz_csv(pd.concat(item_rows, ignore_index=True), Path(out) / f"items5_{sfx}.csv.gz")
    return res


def stage_score(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """Order step 1: validation plates and the plates of the first sealed set that hold no item of a HOLD family, both sensor models.  Writes readout5.json, plates5_fit.csv, items5_fit.csv.gz."""
    require_declaration(repo, doc, allow_dirty)
    st = require_clean_code(allow_dirty, repo)
    require_identity(out, repo, allow_dirty)
    require_prop(out, repo, allow_dirty)
    require_files([Path(out) / f for f in FILES["fit"]], repo, allow_dirty, "the derived tables of step 1")
    res = run_step("fit", out, B, repo, FT.load_prior(), st)
    dump(res, Path(out) / "readout5.json")
    return res


def stage_all(out: Path = OUT, B: int = B_DEFAULT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    """Order step 2: the same tables over all kcal_pop plates of main and v3b_nom; refuses to start before order step 1 and the derived tables of the other plates are committed.  Writes readout5_all.json."""
    require_declaration(repo, doc, allow_dirty)
    st = require_clean_code(allow_dirty, repo)
    require_identity(out, repo, allow_dirty)
    require_prop(out, repo, allow_dirty)
    require_files([Path(out) / f for f in ("readout5.json", "plates5_fit.csv", "items5_fit.csv.gz", "TABLES_KCAL.md")], repo, allow_dirty, "the files of order step 1")
    require_files([Path(out) / f for f in FILES["fit"] + FILES["hold"]], repo, allow_dirty, "the derived tables")
    res = run_step("all", out, B, repo, FT.load_prior(), st)
    dump(res, Path(out) / "readout5_all.json")
    return res


# ------------------------------------------------------------------ the expectations of 0.8, judged mechanically
def in_range(x: float, lo: float, hi: float) -> bool:
    return bool(np.isfinite(x) and lo - TOL <= x <= hi + TOL)


def at_most(x: float, lim: float) -> bool:
    return bool(np.isfinite(x) and x <= lim + TOL)


def judge_a(ident: dict) -> dict:
    ok = {r: bool(ident["roots"][r]["points"]["declared_passed"] and ident["roots"][r]["joins"]["passed"]) for r in ROOTS}
    return {"id": "a", "held": bool(all(ok.values()) and ident.get("passed")), "per_root": ok, "text": "the identity gate passes on all three roots"}


def judge_b(prop: dict) -> dict:
    """(b), read as the data check of 0.4 (kcal / v_stock constant per name within a root, to 1e-9 relative, over the items with kcal present and v_stock above 0): held when no name deviates in any root.  The
    second record is what the pricing function does in its own volume input (the mass volume)."""
    r = prop["roots"]
    dev = {k: r[k]["per_name_kcal_per_v_stock"]["n_deviating"] for k in ROOTS}
    lg = {k: r[k]["per_name_kcal_per_v_stock"]["largest_spread"] for k in ROOTS}
    pm = {k: r[k]["pipeline_proportional_in_mass_volume"]["n_not_proportional"] for k in ROOTS}
    return {"id": "b", "held": bool(all(v == 0 for v in dev.values())), "deviating_names": dev, "largest_spread": lg, "pipeline_not_proportional_in_mass_volume": pm,
            "text": "for a fixed name the calories are exactly proportional to the volume for every kept item that has a price"}


def judge_c(r2: dict | None) -> dict:
    if r2 is None:
        return {"id": "c", "held": None, "text": "path K, all kcal_pop plates, main: C1 and T2(C1) within 2.5 points of R0; signed medians 2 to 8 points below R0's", "note": "not judged: order step 2 has not run"}
    p = r2["cells"]["main"]["paths"]["K"]["plate"]
    r0 = p["R0"]
    out = {}
    for a in ("C1", "T2_C1"):
        d = p[a]["median_ape"] - r0["median_ape"]
        sg = r0["signed_median"] - p[a]["signed_median"]
        out[a] = {"diff_median_ape": d, "within_2_5": at_most(abs(d), EXP_C_NEAR), "signed_below_r0_by": sg, "signed_2_to_8_below": in_range(sg, *EXP_C_SIGNED_BELOW)}
    return {"id": "c", "held": bool(all(v["within_2_5"] and v["signed_2_to_8_below"] for v in out.values())), "arms": out, "r0": {"median_ape": r0["median_ape"], "signed_median": r0["signed_median"]},
            "text": "path K, all kcal_pop plates, main: C1 and T2(C1) within 2.5 points of R0; signed medians 2 to 8 points below R0's"}


def judge_d(r2: dict | None) -> dict:
    if r2 is None:
        return {"id": "d", "held": None, "text": "path E, main, all kcal_pop plates: R0 between 12 and 17; C1 at least 2.5 below R0; T2(C1) not above C1 by more than 0.3", "note": "not judged: order step 2 has not run"}
    p = r2["cells"]["main"]["paths"]["E"]["plate"]
    r0, c1, t2 = p["R0"]["median_ape"], p["C1"]["median_ape"], p["T2_C1"]["median_ape"]
    parts = {"r0_in_12_17": in_range(r0, *EXP_D_R0), "c1_at_least_2_5_below_r0": bool(np.isfinite(c1) and r0 - c1 >= EXP_D_GAIN - TOL), "t2c1_over_c1_at_most_0_3": at_most(t2 - c1, EXP_D_T2_OVER_C1)}
    return {"id": "d", "held": bool(all(parts.values())), "parts": parts, "values": {"R0": r0, "C1": c1, "T2_C1": t2, "r0_minus_c1": r0 - c1, "t2c1_minus_c1": t2 - c1},
            "text": "path E, main, all kcal_pop plates: R0 between 12 and 17; C1 at least 2.5 below R0; T2(C1) not above C1 by more than 0.3"}


def judge_e(r1: dict) -> dict:
    p = r1["cells"]["val"]["paths"]["K"]["plate"]
    d = p["C1"]["median_ape"] - p["R0"]["median_ape"]
    return {"id": "e", "held": at_most(abs(d), EXP_E_NEAR), "diff_c1_minus_r0": d, "values": {"R0": p["R0"]["median_ape"], "C1": p["C1"]["median_ape"]},
            "text": "path K, validation plates: C1 within 2 points of R0"}


def judge_f(r2: dict | None, r1: dict) -> dict:
    out = {"id": "f", "text": "per item (path K, main): the median calorie error of T2(C1) within 2 points of R0's"}
    rr = r2 if r2 is not None else None
    if rr is not None:
        p = rr["cells"]["main"]["paths"]["K"]["item"]
        d = p["T2_C1"]["median_ape"] - p["R0"]["median_ape"]
        out.update(held=at_most(abs(d), EXP_F_NEAR), diff_t2c1_minus_r0=d, values={"R0": p["R0"]["median_ape"], "T2_C1": p["T2_C1"]["median_ape"]}, population="all kcal_pop plates of main (order step 2)")
    else:
        out.update(held=None, note="not judged: order step 2 has not run")
    p1 = r1["cells"]["main"]["paths"]["K"]["item"]
    out["step1"] = {"diff_t2c1_minus_r0": p1["T2_C1"]["median_ape"] - p1["R0"]["median_ape"], "within_2": at_most(abs(p1["T2_C1"]["median_ape"] - p1["R0"]["median_ape"]), EXP_F_NEAR),
                    "population": "the plates of main without an item of a HOLD family (order step 1), recorded, not the judged one"}
    return out


def judge_all(ident: dict, prop: dict, r1: dict, r2: dict | None) -> list:
    return [judge_a(ident), judge_b(prop), judge_c(r2), judge_d(r2), judge_e(r1), judge_f(r2, r1)]


# ------------------------------------------------------------------ the generated blocks
def pm(est, lo, hi, nd=1) -> str:
    return FB._ci(est, lo, hi, nd)


def md_rows(head: list, rows: list) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def f1(x, nd=1, signed=False) -> str:
    if x is None or not np.isfinite(x):
        return "n.a."
    return f"{x:+.{nd}f}" if signed else f"{x:.{nd}f}"


def render_plates(rec: dict, path: str, step_label: str) -> str:
    out = [f"Per-plate calorie error, path {PATH_LABEL[path]}; {step_label}.  Median of 100 |P / T - 1| over the kcal_pop plates (P = the arm's calories over all kept items, T = the true calories over all scored items) with the 95 % percentile "
           "interval of the median (scenes as clusters, B = 10 000, seed 20261205, the same draws for every arm); the difference is the median of the arm minus the median of R0 on the same plates with its interval from the same draws.", ""]
    for root in rec["cells"]:
        c = rec["cells"][root]
        pl = c["paths"][path]["plate"]
        rows = []
        for a in ARMS:
            r = pl[a]
            d = r.get("diff_R0")
            rows.append([ARM_LABEL[a], r["n_plates"], pm(r["median_ape"], r["lo"], r["hi"]), f1(r["signed_median"], 1, True), f1(r["mean_ape"]), f1(r["share_within"], 0), pm(d["diff"], d["lo"], d["hi"]) if d else "-"])
        out += [f"**{ROOT_LABEL[root]}**: {c['n_plates_pop']} kcal_pop plates", "", md_rows(["arm", "plates", "median per-plate error, % [95 % CI]", "signed median, %", "mean, %", "within 20 %, % of plates", "difference to R0, points [95 % CI]"], rows), ""]
    return "\n".join(out)


def render_items(rec: dict, path: str, step_label: str) -> str:
    out = [f"Per-item calorie error, path {PATH_LABEL[path]}; {step_label}.  Median of 100 |k / true_kcal - 1| over the scored items of the kcal_pop plates (a missed item counts 100), intervals with scenes as clusters "
           "(seed 20261205) and with family units as clusters (seed 20261204), the same draws for every arm; the difference is the paired difference of medians (arm minus R0).", ""]
    for root in rec["cells"]:
        c = rec["cells"][root]
        it = c["paths"][path]["item"]
        rows = []
        for a in ARMS:
            r = it[a]
            d = r.get("diff_R0")
            rows.append([ARM_LABEL[a], r["n_items"], pm(r["median_ape"], r["lo_scene"], r["hi_scene"]), pm(r["median_ape"], r["lo_family"], r["hi_family"]), f1(r["signed_median_found"], 1, True),
                         pm(d["diff"], d["lo_scene"], d["hi_scene"]) if d else "-", pm(d["diff"], d["lo_family"], d["hi_family"]) if d else "-"])
        out += [f"**{ROOT_LABEL[root]}**", "", md_rows(["arm", "items", "median error, % [scene CI]", "[family CI]", "signed median of the found items, %", "difference to R0 [scene CI]", "[family CI]"], rows), ""]
    return "\n".join(out)


def render_terms(rec: dict, path: str, step_label: str) -> str:
    out = [f"The two terms of docs/CONFIRM_ANATOMY.md section 4 per arm, path {PATH_LABEL[path]}; {step_label}.  Percent of the plate's true calories; V = volume term, R = calories-per-mL term, X = cross term, M = missed items, "
           "E = kept items that no truth item owns; the terms add up to the signed plate error exactly (largest deviation in the last column).  Medians over plates [scene CI]; the means add up, the medians do not.", ""]
    for root in rec["cells"]:
        c = rec["cells"][root]["paths"][path]["terms"]
        rows, rows_m = [], []
        for a in ARMS:
            t = c[a]
            rows.append([ARM_LABEL[a]] + [pm(t[k]["median"], t[k]["lo"], t[k]["hi"]) if k in ("V", "R") else f1(t[k]["median"], 1, True) for k in ("V", "R", "X", "M", "E", "e")] + [f"{t['closure_max_abs']:.1e}"])
            rows_m.append([ARM_LABEL[a]] + [f1(t[k]["mean"], 1, True) for k in ("V", "R", "X", "M", "E", "e")])
        out += [f"**{ROOT_LABEL[root]}**, medians", "", md_rows(["arm", "V", "R", "X", "M", "E", "signed error e", "closure"], rows), "",
                "means", "", md_rows(["arm", "V", "R", "X", "M", "E", "e"], rows_m), ""]
    return "\n".join(out)


def render_counts(rec: dict, step_label: str) -> str:
    out = [f"Special cases of 0.4 and items counted; {step_label}.  `loaded` = every kept item of the loaded plates of the root (the set of the median rule), `kcal_pop` = the kept items of the kcal_pop plates.  "
           "kcal absent = the chain priced nothing (0 in every arm); the median rule = kcal present, v_stock not above 0, V_X above 0 (the item takes the median calories per mL of its name; no_name = 0 because no other item "
           "carries the name); V_X not above 0 = kcal present, the arm's volume is zero, negative or not finite (0 calories).  Path K counts; path E changes only the found rows.", ""]
    for root in rec["cells"]:
        c = rec["cells"][root]
        rows = []
        for a in ARMS:
            if a == "R0":
                continue
            k = c["paths"]["K"]
            l, p = k["special_cases_loaded"][a], k["special_cases_pop"][a]
            rows.append([ARM_LABEL[a], l["n_items"], l["absent"], l["median_rule"], l["median_rule_no_name"], l["vx_not_positive"], p["n_items"], p["absent"], p["median_rule"], p["median_rule_no_name"], p["vx_not_positive"],
                         c["thin_cap_items_pop"].get(a, "-")])
        out += [f"**{ROOT_LABEL[root]}**", "", md_rows(["arm", "loaded: kept items", "kcal absent", "median rule", "of which no_name", "V_X not above 0", "kcal_pop: kept items", "kcal absent", "median rule", "of which no_name",
                                                       "V_X not above 0", "kept items the thin cap changes"], rows), ""]
    return "\n".join(out)


def render_step_blocks(rec: dict, prefix: str, step_label: str) -> dict:
    b = {}
    for path in PATHS:
        b[f"{prefix}_plates_{path}"] = FB.block(f"{prefix}_plates_{path}", render_plates(rec, path, step_label))
        b[f"{prefix}_items_{path}"] = FB.block(f"{prefix}_items_{path}", render_items(rec, path, step_label))
        b[f"{prefix}_terms_{path}"] = FB.block(f"{prefix}_terms_{path}", render_terms(rec, path, step_label))
    b[f"{prefix}_counts"] = FB.block(f"{prefix}_counts", render_counts(rec, step_label))
    b[f"{prefix}_checks"] = FB.block(f"{prefix}_checks", render_checks(rec))
    return b


def render_checks(rec: dict) -> str:
    rows = []
    for k, v in rec["crosschecks"].items():
        n = v.get("n_items_compared", v.get("n_plates", "-"))
        rows.append([k, n, "passed" if v["passed"] else "FAILED", v.get("max_rel_dev", "-") if not isinstance(v.get("max_rel_dev"), float) else f"{v['max_rel_dev']:.1e}"])
    return "Cross-checks of the arms against the committed files of stages 2 and 4 (not part of 0.3): volumes of the arms of every scored item against stage 4's rows, plate volume totals against stage 2's tables.\n\n" + md_rows(["check", "n", "result", "largest relative difference"], rows)


def render_identity(ident: dict) -> str:
    rows = []
    for r in ROOTS:
        p = ident["roots"][r]["points"]
        p1, p2, p3 = p["point1"], p["point2"], p["point3"]
        rows.append([ROOT_LABEL[r], f"{p1['n_rows']} rows, {p1['n_fail']} not equal, largest relative deviation {p1['max_rel_dev']:.1e}", f"{p2['n_plates']} plates, {p2['n_fail']} not equal, largest relative deviation {p2['max_rel_dev_signed']:.1e}",
                     (f"median {p3['median_tot_k_ape_pop']:.3f} over {p3['n_plates_pop']} plates; printed {p3['printed']}: " + ("equal" if p3["passed"] else "NOT equal")) if p3["printed"] is not None else f"median {p3['median_tot_k_ape_pop']:.3f} over {p3['n_plates_pop']} plates (no printed value declared)",
                     "passed" if p["declared_passed"] else "FAILED"])
    jr = []
    for r in ROOTS:
        j = ident["roots"][r]["joins"]
        jr.append([ROOT_LABEL[r], j["n_kept"], j["counts"]["json_only"] + j["counts"]["stage2_only"], j["volume_pipeline_vs_v_stock_fail"] + j["volume_ml_vs_pipeline_fail"], j["envelope_vs_v_env_fail"], j["footprint_fail"],
                   j["n_items_vs_published_fail"], j["extras_vs_published_fail"], j.get("names_vs_stage2_fail", "-"), json.dumps(j["statuses"]), "passed" if j["passed"] else "FAILED"])
    tr = []
    for r in ROOTS:
        rp = ident["roots"][r]["terms_reproduction"]
        r0 = ident["roots"][r]["r0_terms"]
        if rp["checked"]:
            t = rp["terms"]
            tr.append([ROOT_LABEL[r], r0["n_plates"], f"{r0['V']:+.6f} / {t['V']['published']:+.6f}", f"{r0['R']:+.6f} / {t['R']['published']:+.6f}", f"{r0['E_exact_ape']:.6f} / {t['E_exact']['published']:.6f}", "reproduced" if rp["reproduced"] else "NOT reproduced"])
        else:
            tr.append([ROOT_LABEL[r], r0["n_plates"], f"{r0['V']:+.6f}", f"{r0['R']:+.6f}", f"{r0['E_exact_ape']:.6f}", "no committed reference (CONFIRM_ANATOMY has no such set)"])
    return "\n".join([
        f"Identity gate (0.3), recorded in `identity5.json`, run on the committed code (git head {str(ident['code']['git_head'])[:12]}); over all plates of every root, compared only with the published numbers.  **Passed: {ident['passed']}** "
        f"(declared points: {ident['declared_passed']}; joins: {ident['joins_ok']}).", "",
        md_rows(["root", "point 1: JSON kcal of the row item = published pred_kcal (1e-9)", "point 2: 100 (sum of kept kcal / sum of true_kcal - 1) = published tot_k_sgn and its absolute value tot_k_ape (1e-6)", "point 3: median tot_k_ape over the kcal_pop plates", "result"], rows), "",
        "What the points assume about the joins (checked, not part of 0.3):", "",
        md_rows(["root", "kept items", "kept items without a partner", "volume_pipeline_ml = v_stock, volume_ml = volume_pipeline_ml: failures", "envelope = v_env: failures", "footprint: failures", "kept items per plate = published n_items: failures",
                 "items that are no row = published extras + absorbed: failures", "names = stage 2's three-volume rows: failures", "run status", "result"], jr), "",
        "R0 reproduces the two terms of docs/CONFIRM_ANATOMY.md section 4 (this module's value / the committed value of results/confirm_anatomy; medians over the kcal_pop plates):", "",
        md_rows(["root", "plates", "V, volume term", "R, calories-per-mL term", "per-plate APE with exact calories per mL (path E at R0)", "result"], tr)])


def render_prop(prop: dict, names: pd.DataFrame, max_names: int = 60) -> str:
    r = prop["roots"]
    t1 = [[ROOT_LABEL[k], r[k]["n_kept"], r[k]["n_priced"], r[k]["n_kcal_absent"], r[k]["n_priced_v_stock_not_positive"], json.dumps(r[k]["mass_rules_of_priced_items"]),
           f"{r[k]['pipeline_reproduces_kcal']['n_equal']} of {r[k]['pipeline_reproduces_kcal']['n']}", f"{r[k]['pipeline_proportional_in_mass_volume']['n_proportional']} of {r[k]['pipeline_proportional_in_mass_volume']['n']}",
           ", ".join(r[k]["pipeline_reproduces_kcal"]["cache_misses"]) or "none"] for k in ROOTS]
    t2 = []
    for k in ROOTS:
        for p in ("carve", "plane"):
            x = r[k]["mass_volume_over_v_stock_by_gate_path"][p]
            t2.append([ROOT_LABEL[k], p, x["n"], f1(x["min"], 3), f1(x["median"], 3), f1(x["max"], 3), x["n_not_one"], x["n_distinct"]])
    t3 = [[ROOT_LABEL[k], r[k]["per_name_kcal_per_v_stock"]["n_names_with_2_items_or_more"], r[k]["per_name_kcal_per_v_stock"]["n_deviating"], f1(r[k]["per_name_kcal_per_v_stock"]["largest_spread"], 3),
           r[k]["per_name_kcal_per_mass_volume"]["n_deviating"], f1(r[k]["per_name_kcal_per_mass_volume"]["largest_spread"], 3)] for k in ROOTS]
    t4 = []
    for k in ROOTS:
        for a, v in r[k]["formula_vs_pipeline_function"].items():
            t4.append([ROOT_LABEL[k], ARM_LABEL[a], v["n"], v["n_equal"], f"{v['max_rel_dev']:.1e}"])
    shown = names.sort_values("spread", ascending=False).head(max_names)
    t5 = [[x.root, x.name, x.n_items, x.n_carve, x.n_plane, f"{x.kcal_per_ml_min:.4f}", f"{x.kcal_per_ml_max:.4f}", f"{x.spread:.3f}", f"{x.spread_per_mass_volume:.1e}", f"{x.phi_min:.3f}", f"{x.phi_max:.3f}"] for x in shown.itertuples()]
    return "\n".join([
        f"Data checks of 0.4 over the kept items of order step 1 (validation and the plates of the first sealed set without an item of a HOLD family; recorded in `prop5.json`).  The pipeline's pricing function "
        "(`foodscan.main._price`) was run on every kept item under a guard that refuses every model call, with the root's published cache.", "",
        "(1) The pricing function on the items: mass rules, reproduction of the chain's kcal at the item's own mass volume, and exact proportionality in its own volume input (kcal at half and twice the mass volume).", "",
        md_rows(["root", "kept items", "kcal present", "kcal absent", "kcal present, v_stock not above 0", "mass rule of the priced items", "function = chain kcal (1e-9)", "function proportional in its mass volume (1e-9)", "cache misses"], t1), "",
        "(2) The volume the pricing function takes (`mass_volume_ml`) over the volume the chain reports (`v_stock`), items with kcal present and v_stock above 0, by gate path:", "",
        md_rows(["root", "gate path", "items", "minimum", "median", "maximum", "items with a factor other than 1", "distinct factors"], t2), "",
        f"(3) kcal / v_stock per name within a root (a name with two items or more; deviating = relative spread (max - min) / min above {CONST_TOL:g}), and the same for kcal / mass volume:", "",
        md_rows(["root", "names with 2 items or more", "names whose kcal / v_stock deviates", "largest relative spread", "names whose kcal / mass volume deviates", "largest relative spread"], t3), "",
        f"(4) The formula kcal * V_X / v_stock against the pipeline's function at the mass volume mass_volume * V_X / v_stock (items with kcal present, v_stock and V_X above 0), per arm:", "",
        md_rows(["root", "arm", "items", "equal (1e-9)", "largest relative difference"], t4), "",
        f"(5) The names whose kcal / v_stock deviates, largest spread first ({len(shown)} of {len(names)} shown; all of them are in `prop5_names.csv`):", "",
        md_rows(["root", "name", "items", "on carve-path plates", "on plane-path plates", "kcal per mL, smallest", "largest", "relative spread", "spread of kcal / mass volume", "mass volume / v_stock, smallest", "largest"], t5)])


def render_sources(ident: dict, join_fit: dict, join_hold: dict | None, repo: Path = REPO) -> str:
    rows = [[ROOT_LABEL[r], ident["roots"][r]["n_run_files"], f"`runs_sha256_{r}.txt`", ident["roots"][r]["runs_sha256_list_sha256"][:16]] for r in ROOTS]
    tf = [[n, v.get("rows", "-"), v["sha256"][:16]] for n, v in join_fit["files"].items()]
    if join_hold:
        tf += [[n, v.get("rows", "-"), v["sha256"][:16]] for n, v in join_hold["files"].items()]
    pr = [[r, join_fit["plates"].get(r, "-"), join_fit["kcal_pop_plates"].get(r, "-"), join_fit["kept_items"].get(r, "-"), join_fit["scored_items"].get(r, "-")] for r in ROOTS]
    return "\n".join([
        "Run JSON files used (the chain's final run files of arm FROZEN1; the validation files from the committed `results/frozen/val/runs_json.tar.gz`, the files of the two roots of the first sealed set copied from the university "
        "cluster, the run tree of the first sealed test, JSON files of that one level only; none of them is in git, their sha256 lists are):", "",
        md_rows(["root", "run files", "list", "sha256 of the list (first 16 characters)"], rows), "",
        "Derived tables (committed; the plates of order step 1; the other plates of the first sealed set are written only for order step 2):", "",
        md_rows(["file", "rows", "sha256 (first 16 characters)"], tf), "",
        "Order step 1 population:", "", md_rows(["root", "plates", "kcal_pop plates", "kept items", "scored items"], pr)])


def summary_table(rec: dict, path: str, what: str) -> str:
    rows = []
    for root in rec["cells"]:
        c = rec["cells"][root]["paths"][path]["plate"]
        row = [ROOT_LABEL[root], rec["cells"][root]["n_plates_pop"]]
        for a in ARMS:
            if what == "median":
                row.append(pm(c[a]["median_ape"], c[a]["lo"], c[a]["hi"]))
            elif a != "R0":
                d = c[a]["diff_R0"]
                row.append(pm(d["diff"], d["lo"], d["hi"]))
        rows.append(row)
    head = ["cell", "plates"] + [ARM_LABEL[a] for a in ARMS if what == "median" or a != "R0"]
    return md_rows(head, rows)


def render_headline(r1: dict, r2: dict | None) -> str:
    out = ["Headline: the median per-plate calorie error, % [95 % CI, scenes as clusters], and the difference to R0 in points (arm minus R0, paired), per cell and path.", ""]
    for rec, lab in ((r1, "order step 1"), (r2, "order step 2: all plates of the first sealed set; items of the HOLD families enter; sixth use of these rows")):
        if rec is None:
            continue
        for path in PATHS:
            out += [f"**{lab}, path {PATH_LABEL[path]}**", "", summary_table(rec, path, "median"), "", summary_table(rec, path, "diff"), ""]
    return "\n".join(out)


def render_expectations(exps: list) -> str:
    rows = []
    for e in exps:
        held = "not judged" if e["held"] is None else ("HELD" if e["held"] else "FAILED")
        rows.append([f"({e['id']})", e["text"], held, "`" + json.dumps({k: v for k, v in e.items() if k not in ("id", "held", "text")}, sort_keys=True)[:700] + "`"])
    return "Expectations of 0.8, judged mechanically from the committed files by `eval.fullplates_kcal` (the numbers behind each verdict are in the last column and in `expect5.json`):\n\n" + md_rows(["", "expectation", "verdict", "numbers"], rows)


def blocks_from_files(out: Path = OUT, repo: Path = REPO) -> tuple[dict, list]:
    """Every generated block from the committed record files (the identity record, the proportionality record, the read-outs of the two order steps); also returns the judged expectations."""
    out = Path(out)
    ident, prop = load_json(out / "identity5.json"), load_json(out / "prop5.json")
    r1 = load_json(out / "readout5.json")
    r2 = load_json(out / "readout5_all.json") if (out / "readout5_all.json").exists() else None
    names = pd.read_csv(out / "prop5_names.csv")
    jf = load_json(out / "join5_fit.json")
    jh = load_json(out / "join5_hold.json") if (out / "join5_hold.json").exists() else None
    blocks = {"kcal5_sources": FB.block("kcal5_sources", render_sources(ident, jf, jh, repo)), "kcal5_identity": FB.block("kcal5_identity", render_identity(ident)),
              "kcal5_prop": FB.block("kcal5_prop", render_prop(prop, names))}
    blocks.update(render_step_blocks(r1, "step1", STEP_LABEL["fit"]))
    if r2 is not None:
        blocks.update(render_step_blocks(r2, "step2", STEP_LABEL["all"]))
    exps = judge_all(ident, prop, r1, r2)
    blocks["kcal5_headline"] = FB.block("kcal5_headline", render_headline(r1, r2))
    blocks["kcal5_expect"] = FB.block("kcal5_expect", render_expectations(exps))
    return blocks, exps


def tables_md(blocks: dict) -> str:
    head = "# Generated tables of docs/FULL_PLATES_KCAL.md (eval.fullplates_kcal; every number of the document after the declaration is in one of these blocks)\n"
    return head + "\n" + "\n".join(blocks.values())


def stage_tables(out: Path = OUT, allow_dirty: bool = False, repo: Path = REPO, doc: Path = DOC) -> dict:
    require_declaration(repo, doc, allow_dirty)
    require_identity(out, repo, allow_dirty)
    require_clean_code(allow_dirty, repo)
    blocks, exps = blocks_from_files(out, repo)
    Path(out, "TABLES_KCAL.md").write_text(tables_md(blocks))
    dump({"expectations": exps}, Path(out) / "expect5.json")
    return blocks


def stage_doc(out: Path = OUT, doc: Path = DOC) -> None:
    """Paste the generated blocks into the document (the regions between the <!-- block: NAME --> and <!-- end: NAME --> markers); the declaration and the hand-written text are not touched."""
    tables = FB.parse_blocks(Path(out, "TABLES_KCAL.md").read_text())
    text = Path(doc).read_text()
    if not doc_prefix_ok(text.encode()):
        _fail("the document does not start with the planner's declaration")
    new = FB.paste_blocks(text, tables)
    missing = [k for k in tables if tables[k] not in new]
    if missing:
        raise ValueError(f"blocks of TABLES_KCAL.md that the document has no region for: {missing}")
    if not doc_prefix_ok(new.encode()):
        raise ValueError("pasting the blocks changed the declaration")
    Path(doc).write_text(new)


# ------------------------------------------------------------------ main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("command", choices=["join", "identity", "proportionality", "score", "all-plates", "tables", "doc"])
    ap.add_argument("--part", choices=sorted(FILES), default="fit", help="join: the plates of order step 1 (fit) or the others of the first sealed set (hold)")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--runs", type=Path, default=RUNS)
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--allow-dirty", action="store_true", help="dry run on uncommitted code or files (the outputs name the code that ran, so do not commit them)")
    return ap


def main(argv=None) -> int:
    a = build_parser().parse_args(argv)
    t0 = time.time()
    if a.command == "join":
        r = stage_join(a.part, a.out, a.runs, a.allow_dirty)
        print(f"join {a.part}: plates {r['plates']}, kept items {r['kept_items']}, scored items {r['scored_items']}")
    elif a.command == "identity":
        r = stage_identity(a.out, a.runs, a.allow_dirty)
        print(f"identity gate passed: {r['passed']} (declared points {r['declared_passed']}, joins {r['joins_ok']})")
        if not r["passed"]:
            print("THE GATE FAILED: nothing is scored; see identity5.json", file=sys.stderr)
            return 3
    elif a.command == "proportionality":
        r = stage_prop(a.out, a.allow_dirty)
        print("prop5.json and prop5_names.csv written")
    elif a.command == "score":
        r = stage_score(a.out, a.B, a.allow_dirty)
        print(f"readout5.json written; cross-checks passed: {r['crosschecks_passed']}")
    elif a.command == "all-plates":
        r = stage_all(a.out, a.B, a.allow_dirty)
        print(f"readout5_all.json written; cross-checks passed: {r['crosschecks_passed']}")
    elif a.command == "tables":
        b = stage_tables(a.out, a.allow_dirty)
        print(f"TABLES_KCAL.md written: {len(b)} blocks")
    elif a.command == "doc":
        stage_doc(a.out)
        print("blocks pasted into docs/FULL_PLATES_KCAL.md")
    print(f"{a.command}: {time.time() - t0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
