"""The size-policy study run exactly as declared in docs/SIZE_POLICY.md (section 0, amendments A1 to A4), in stages so that the order the rules demand is visible on disk.

    python -m eval.size_policy_run check                   the completeness checks of A4 (8) and the identity gates, the HOLD counts; writes rows_summary.json (no fit)
    python -m eval.size_policy_run select                  FIT rows -> LOFO outputs -> scores, band-balanced errors, guards of every policy, the decision of A4 (1) and (2);
                                                          writes rows_summary.json, lofo_folds.csv, selection.json, scores.csv, band_balanced.csv, guards.csv, deployed_params.json, decision.txt
    python -m eval.size_policy_run tables                  the reports of 0.9 on the FIT rows (out-of-fold) and on the check sets (validation, older plates, three-capture median, real cells), A3 split
    python -m eval.size_policy_run hold                    the ONE scoring of the HOLD items: refuses when its output exists or when the decision files are not committed; scores P0, P2 and the candidate
    python -m eval.size_policy_run par --par-dir DIR       the other session's matched-pose rows (A1 (3), A3 (2), A4 (5)): the C0 cross-check, then RF and G
    python -m eval.size_policy_run md                      RESULT_TABLES.md from the files above

Every stage that reads rows first applies A4 (8): the three sealed cells hold the same 285 scenes, the four train cells hold exactly the scenes of the train set's accepted list and its done marker
is present, the collector reports list no missing cell (error cells are listed in rows_summary.json), and the identity gate of 0.10 has passed for every set that is used.  The items of a HOLD family
(any set, A4 (3)) are dropped from the rows right after the metadata join (counts only are kept) and are loaded again only by the `hold` stage and by the cross-check of `par` (which lists none).
`select` records the code state and the hash of the FIT rows in selection.json (and refuses a study code that differs from HEAD unless --allow-dirty, a dry-run flag that is recorded); `tables`, `hold`
and `par` recompute the fit and refuse when the rows or the code differ.  `hold` also refuses unless the decision files of --out are committed in --decision-repo (this repository; a scratch repository
for dry runs).  Run from the repo root with PYTHONPATH=pipeline:.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import size_policy as SP
from eval import size_policy_report as RP
from eval import size_policy_study as SS
from eval.szp_meta import N_HOLD, hold_list, join_meta, load_meta

REPO = Path(__file__).resolve().parents[2]
DATA = Path("/home/nate/data/foodseg_main/sizepolicy")
SEALED_CELLS = ("A_T0_ip", "A_T2_ip", "A_T2_v3b")
TRAIN_CELLS = ("B_T0_ip", "B_T2_ip", "B_T0_v3b", "B_T2_v3b")
FIT_CELLS = SEALED_CELLS + TRAIN_CELLS
EXPECT_SEALED = 285                                                                    # A4 (8)
POLICIES = SP.POLICIES
GATE_FILES = {"A": ("identity_sealed.json", ("A_T0_ip", "A_T2_ip")), "C": ("identity_valid.json", ("C_T2_ip",)), "D": ("identity_lowring.json", ("D_T0_ip", "D_T2_ip"))}
GATE_PASS = ("PASS", "PASS_DRIFT")
CODE_FILES = tuple(f"pipeline/eval/{n}.py" for n in ("size_policy", "size_policy_study", "size_policy_run", "size_policy_report", "size_policy_par", "size_policy_md", "szp_meta"))
DECISION_FILES = ("selection.json", "decision.txt", "scores.csv", "band_balanced.csv", "guards.csv", "deployed_params.json", "rows_summary.json", "lofo_folds.csv")


# ------------------------------------------------------------------ completeness and gates (A4 (8))
def _fail(msg: str):
    raise SystemExit("REFUSED: " + msg)


def merge_reports(reports: list[dict]) -> dict:
    """The collector reports (eval.szp_collect, one per --out-prefix) as one: celltags, errors, missing cells."""
    out = {"celltags": {}, "errors": {}, "missing_cells": [], "n_error_cells": 0, "has_missing_key": True}
    for r in reports:
        out["celltags"].update(r.get("celltags", {}))
        out["errors"].update(r.get("errors", {}))
        out["n_error_cells"] += int(r.get("n_error_cells", 0))
        if "missing_cells" not in r:
            out["has_missing_key"] = False
        out["missing_cells"] += list(r.get("missing_cells", []))
    return out


def read_gate_json(path: Path) -> dict:
    """A gate report: the JSON file, or a log whose text is the JSON (the real-cell check prints it)."""
    txt = Path(path).read_text()
    try:
        return json.loads(txt)
    except ValueError:
        a, b = txt.find("{"), txt.rfind("}")
        if a < 0 or b < a:
            _fail(f"{path} holds no JSON gate report")
        return json.loads(txt[a:b + 1])


def check_gates(gate_dir: Path, sets_used) -> dict:
    """The identity gate of 0.10 must have passed (PASS or PASS_DRIFT, every published scene graded) for every set that is used: A (sealed), C (validation), D (older plates), and the real cells."""
    gate_dir = Path(gate_dir)
    rec = {}
    for st, (fn, cells) in GATE_FILES.items():
        if st not in sets_used:
            continue
        if not (gate_dir / fn).exists():
            _fail(f"identity gate report {gate_dir / fn} is missing (set {st}): the gate of 0.10 must pass before any row is used")
        j = read_gate_json(gate_dir / fn)
        caps = j.get("captures", {})
        bad = [c for c in cells if c not in caps or caps[c].get("status") not in GATE_PASS or caps[c].get("n_scenes_graded") is None or caps[c].get("n_scenes_graded") != caps[c].get("n_scenes_published")]
        if j.get("status") not in GATE_PASS or bad:
            _fail(f"identity gate of set {st} is not a pass (status {j.get('status')}, cells not passing or not fully graded: {bad})")
        rec[st] = {"file": fn, "status": j["status"], "cells": {c: caps[c]["status"] for c in cells}}
    real = next((gate_dir / n for n in ("identity_real.json", "identity_real.log") if (gate_dir / n).exists()), None)
    if real is None:
        _fail(f"identity gate report of the real cells (identity_real.json or .log) is missing in {gate_dir}")
    j = read_gate_json(real)
    if j.get("status") not in GATE_PASS or j.get("bad") or j.get("missing"):
        _fail(f"identity gate of the real cells is not a pass: {j.get('status')}")
    rec["real"] = {"file": real.name, "status": j["status"]}
    return rec


def structure_checks(items: pd.DataFrame, tol: float = 1e-6) -> dict:
    """The structure checks of rows that have no published counterpart (the train cells, the lidar_v3b cells, the repeats), on ALL collected rows, counts only: the stock gate's flag `gate_used` must be
    the opposite of `dual_path_plane`; on the carve path the forced-carve volume IS the stock volume (to `tol` relative); one runner entry and one commit for every row; counts of non-finite volumes of
    scored rows and of plane-path rows whose stock volume differs from the plane volume (reported, not refused: a forced-carve run can fail)."""
    rec: dict = {"rows": int(len(items))}
    if "gate_used" in items and "dual_path_plane" in items:
        gu = items["gate_used"].astype(bool).to_numpy()
        pp = pd.to_numeric(items["dual_path_plane"], errors="coerce").to_numpy(float) == 1
        rec["gate_used_vs_dual_path_plane_mismatch"] = int((gu == pp).sum())
        vs, vc, vp = (pd.to_numeric(items[c], errors="coerce").to_numpy(float) for c in ("geom_vol_ml", "dual_v_carve", "dual_v_plane"))
        carve = gu & ~pp
        rec["carve_path_rows"], rec["plane_path_rows"] = int(carve.sum()), int((~gu).sum())
        rec["carve_path_forced_carve_not_stock"] = int((carve & np.isfinite(vs) & ~(np.isfinite(vc) & (np.abs(vc - vs) <= tol * np.maximum(np.abs(vs), 1e-12)))).sum())     # a non-finite stock volume is counted below
        rec["plane_path_stock_not_plane"] = int(((~gu) & np.isfinite(vs) & np.isfinite(vp) & (np.abs(vs - vp) > tol * np.maximum(np.abs(vs), 1e-12))).sum())
        sc = items["scored"].astype(bool).to_numpy()
        rec["scored_nonfinite_stock"], rec["scored_nonfinite_carve"], rec["scored_nonfinite_plane"] = (int((sc & ~np.isfinite(v)).sum()) for v in (vs, vc, vp))
        if rec["gate_used_vs_dual_path_plane_mismatch"] or rec["carve_path_forced_carve_not_stock"]:
            _fail(f"structure check failed: gate_used against dual_path_plane disagree on {rec['gate_used_vs_dual_path_plane_mismatch']} rows; the forced-carve volume is not the stock volume on "
                  f"{rec['carve_path_forced_carve_not_stock']} carve-path rows")
    for c in ("entry", "commit"):
        if c in items:
            vals = sorted(set(items[c].astype(str)))
            rec[f"{c}_values"] = vals
            if len(vals) != 1:
                _fail(f"the rows come from more than one runner {c}: {vals}")
    return rec


def check_inputs(items: pd.DataFrame, reports: dict, train_plates: list[str] | None, train_done: str | None, gate_dir: Path | None) -> dict:
    """The refusals of A4 (8), on the collected rows (before any filter) and the collector reports; returns the record that goes into rows_summary.json.
    (1) the three sealed cells hold the same 285 scenes; (2) the four train cells hold exactly the scenes of the accepted list, the done marker says COMPLETE; (3) the reports list no missing cell
    (the collector must have been run with its cells file) and describe the cells of the rows; error cells are listed; (4) the identity gates passed for the sets used."""
    cells = {t: set(map(str, g["scene"])) for t, g in items.groupby(items["celltag"].astype(str))}
    rec: dict = {}
    absent = [c for c in SEALED_CELLS + TRAIN_CELLS if c not in cells]
    if absent:
        _fail(f"the FIT cells {absent} have no rows: section 0 fits on all FIT rows or on none")
    s0 = cells[SEALED_CELLS[0]]
    if any(cells[c] != s0 for c in SEALED_CELLS) or len(s0) != EXPECT_SEALED:
        _fail(f"the sealed cells do not hold the same {EXPECT_SEALED} scenes ({ {c: len(cells[c]) for c in SEALED_CELLS} }; scenes not in all three: {len(set().union(*[cells[c] for c in SEALED_CELLS]) - set.intersection(*[cells[c] for c in SEALED_CELLS]))})")
    rec["sealed_scenes"] = {"cells": list(SEALED_CELLS), "n": len(s0), "equal": True}
    if train_plates is None or train_done is None:
        _fail("the train set's accepted plate list and its done marker are required (--train-plates, --train-done)")
    if not str(train_done).split() or str(train_done).split()[0] != "COMPLETE":
        _fail(f"the train capture's done marker does not say COMPLETE (it starts with {str(train_done)[:40]!r})")
    plates = set(map(str, train_plates))
    wrong = {c: (len(cells[c] - plates), len(plates - cells[c])) for c in TRAIN_CELLS if cells[c] != plates}
    if wrong:
        _fail(f"the train cells do not hold exactly the scenes of the accepted list ({len(plates)} plates); per cell (scenes not in the list, scenes of the list without rows): {wrong}")
    rec["train_scenes"] = {"cells": list(TRAIN_CELLS), "n": len(plates), "equal_to_accepted_list": True, "done_marker": "COMPLETE"}
    if not reports.get("has_missing_key", False):
        _fail("a collector report has no `missing_cells` list: run eval.szp_collect with --lists (the cells file) so that missing cells are listed")
    if reports["missing_cells"] or any(v.get("missing") for v in reports["celltags"].values()):
        _fail(f"the collector reports list missing cells: {reports['missing_cells'][:5]} (a cell without a JSON is not a result)")
    if set(reports["celltags"]) != set(cells):
        _fail(f"the collector reports describe other cells ({sorted(set(reports['celltags']) ^ set(cells))}) than the rows")
    rec["structure"] = structure_checks(items)
    rec["error_cells"] = dict(reports["errors"])
    rec["n_error_cells"] = len(reports["errors"])
    rec["missing_cells"] = []
    if gate_dir is None:
        _fail("the identity gate reports are required (--gate-dir)")
    rec["gates"] = check_gates(Path(gate_dir), {str(s) for s in items["set"]})
    return rec


# ------------------------------------------------------------------ the rows
def drop_reasons(df: pd.DataFrame) -> dict:
    """Why rows of `df` are not usable (a partition, in this order): unscored; scored but not exactly one GT owner; true volume not above 1 mL (or not finite); non-finite stock volume."""
    scored = df["scored"].astype(bool)
    one = pd.to_numeric(df["n_gt"], errors="coerce") == 1
    vt = pd.to_numeric(df["true_vol_ml"], errors="coerce")
    vs = pd.to_numeric(df["geom_vol_ml"], errors="coerce")
    big = np.isfinite(vt) & (vt > 1.0)
    return {"unscored": int((~scored).sum()), "n_gt_not_1": int((scored & ~one).sum()), "true_volume_not_above_1_ml": int((scored & one & ~big).sum()),
            "nonfinite_stock_volume": int((scored & one & big & ~np.isfinite(vs)).sum())}


def _by(df: pd.DataFrame, col: str, mask=None) -> dict:
    d = df if mask is None else df[mask]
    return {str(k): int(v) for k, v in d.groupby(d[col].astype(str)).size().items()}


class World:
    """The usable rows with their groups and the role of every row.  `df` holds the usable rows OUTSIDE the HOLD families (any set); `hold` the usable HOLD items, or None unless the stage asked for
    them (A4 (3)); `fit`, `val` (C_T2_ip), `rep` (C, every capture), `older` (D), `real` (the four real cells), `scene_map` ({family: scenes of ALL collected rows}, A4 (4))."""

    def __init__(self, df: pd.DataFrame, summary: dict, real: pd.DataFrame | None, scene_map: dict, hold: pd.DataFrame | None = None):
        self.df, self.summary, self.real, self.scene_map, self.hold = df, summary, real, scene_map, hold
        role = SS.role_of(df)
        self.fit = df[role == "FIT"].reset_index(drop=True)
        c = df[df["set"] == "C"]
        self.val = c[(c["capture"] == "T2") & (c["sensor"] == "ip")].reset_index(drop=True)
        self.rep = c.reset_index(drop=True)
        self.older = df[df["set"] == "D"].reset_index(drop=True)


def build_world(joined: pd.DataFrame, real: pd.DataFrame | None, n_collected: int | None = None, keep_hold: bool = False, checks: dict | None = None, inputs: dict | None = None) -> World:
    """Rows already joined with the metadata -> the scene-to-family map of ALL rows (A4 (4)), the HOLD items split off (counts kept; the rows only when `keep_hold`), the usable rows (A1 (1)),
    their groups, the summary counts and the World."""
    n0 = len(joined) if n_collected is None else n_collected
    scene_map = SS.scene_family_map(joined)
    hold_mask = joined["hold"].astype(int) == 1
    hold_all, rest = joined[hold_mask], joined[~hold_mask]
    use = SS.usable(rest)
    hold_use = SS.usable(hold_all)
    if (use.groupby("scene")["set"].nunique() > 1).any():
        raise ValueError("a scene id occurs in two sets")
    if use.duplicated(["celltag", "scene", "item_id"]).any():
        raise ValueError("duplicate (cell, scene, item) rows")
    if use["recipe"].isna().any() or use["family"].isna().any():
        raise ValueError("rows without recipe or family after the join")
    df = RP.add_groups(use)
    role = SS.role_of(df)
    cells = {}
    for tag in sorted(set(joined["celltag"].astype(str))):
        c = joined["celltag"].astype(str) == tag
        cells[tag] = {"collected": int(c.sum()), "hold_collected": int((c & hold_mask).sum()), "hold_usable": int((hold_use["celltag"].astype(str) == tag).sum()),
                      "usable": int((df["celltag"].astype(str) == tag).sum()), "dropped": int(((~hold_mask) & c).sum() - (df["celltag"].astype(str) == tag).sum())}
    vc, vp = df["dual_v_carve"].to_numpy(float), df["dual_v_plane"].to_numpy(float)
    summary = {"rows_collected": int(n0), "rows_hold_collected": int(hold_mask.sum()), "rows_usable": int(len(df)), "rows_dropped": int(len(rest) - len(df)),
               "dropped_by_reason": drop_reasons(rest), "dropped_by_set": {s: int((rest["set"].astype(str) == s).sum() - (df["set"].astype(str) == s).sum()) for s in sorted(set(rest["set"].astype(str)))},
               "imputed_usable_rows": {"vc_nonfinite_replaced_by_vs": int((~np.isfinite(vc)).sum()), "vp_nonfinite_replaced_by_vs": int((~np.isfinite(vp)).sum()),
                                       "height_med_nonfinite": int((~np.isfinite(df["height_med_mm"].to_numpy(float))).sum()) if "height_med_mm" in df else int(len(df))},
               "hold_items": {"collected_by_set": _by(joined, "set", hold_mask), "collected_by_cell": _by(joined, "celltag", hold_mask), "usable_by_set": _by(hold_use, "set"),
                              "usable_by_cell": _by(hold_use, "celltag")},
               "cells": cells, "usable_by_cell": {k: v["usable"] for k, v in cells.items()}, "usable_by_set": _by(df, "set"),
               "plates": {s: int(g["scene"].nunique()) for s, g in df.groupby("set")},
               "plates_by_recipe": {f"{s}:{r}": int(g["scene"].nunique()) for (s, r), g in df.groupby(["set", "recipe"])},
               "roles": {r: int((role == r).sum()) for r in ("FIT", "CHECK")} | {"HOLD": int(len(hold_use))},
               "families": {"FIT": int(df[role == "FIT"]["family"].nunique()), "HOLD": int(hold_use["family"].nunique()), "CHECK": int(df[role == "CHECK"]["family"].nunique())},
               "checks": checks or {}, "inputs": inputs or {}}
    hold_df = RP.add_groups(hold_use) if keep_hold else None
    return World(df, summary, real, scene_map, hold_df)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_world(items_paths, train_summary, real_runs=None, real_cells=None, repo: Path = REPO, reports=None, train_plates=None, train_done=None, gate_dir=None,
               keep_hold: bool = False, check: bool = True, expect_hold: int | None = N_HOLD) -> World:
    """Collected items + metadata + real cells -> World.  With `check` (always, in the command line) the refusals of A4 (8) come first."""
    items = pd.concat([pd.read_csv(p, low_memory=False) for p in items_paths], ignore_index=True)
    checks = None
    if check:
        reps = merge_reports([json.loads(Path(p).read_text()) for p in (reports or [])])
        plates = [x for x in Path(train_plates).read_text().split() if x] if train_plates and Path(train_plates).exists() else None
        done = Path(train_done).read_text() if train_done and Path(train_done).exists() else None
        checks = check_inputs(items, reps, plates, done, gate_dir)
    joined = join_meta(items, load_meta(repo, Path(train_summary) if train_summary else None), hold_list(repo, expect_hold), expect_hold)
    real = None
    if real_runs is not None:
        from eval.szp_real import real_cells as _rc
        real = _rc(Path(real_runs), Path(real_cells) if real_cells else repo / "results/corrfit_real/real_cells.csv")
    inputs = {str(p): sha256_file(Path(p)) for p in list(items_paths) + list(reports or []) + ([train_summary] if train_summary else []) if Path(p).exists()}
    return build_world(joined, real, len(items), keep_hold, checks, inputs)


def _jsonable(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dump(obj, path: Path) -> None:
    Path(path).write_text(json.dumps(obj, indent=1, default=_jsonable, allow_nan=True))


def _load(path: Path):
    return json.loads(Path(path).read_text())


# ------------------------------------------------------------------ provenance and consistency between the stages
def fit_rows_sha256(fit: pd.DataFrame) -> str:
    """Hash of the numbers the fit and the selection read (FIT rows, sorted)."""
    cols = [c for c in ("celltag", "scene", "item_id", "family", "true_vol_ml", "geom_vol_ml", "dual_v_carve", "dual_v_plane", "height_med_mm") if c in fit]
    d = fit[cols].sort_values(["celltag", "scene", "item_id"])
    return hashlib.sha256(d.to_csv(index=False, float_format="%.17g").encode()).hexdigest()


def _git(*args, repo: Path = REPO) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def code_state(repo: Path = REPO) -> dict:
    """The commit id, the hash of every study source file and whether any of them differs from the commit."""
    head = _git("rev-parse", "HEAD", repo=repo)
    dirty = _git("status", "--porcelain", "--", *CODE_FILES, repo=repo)
    return {"git_head": head.stdout.strip() if head.returncode == 0 else None, "code_sha256": {f: sha256_file(repo / f) for f in CODE_FILES if (repo / f).exists()},
            "code_dirty": bool(dirty.stdout.strip()) if dirty.returncode == 0 else None}


def verify_selection(sel: dict, w: World, B: int | None = None, repo: Path = REPO, allow_dirty: bool = False) -> None:
    """The stages after `select` recompute the fit from whatever rows load: refuse when they are not the rows and the code of the selection, or when the deployed parameters do not come back, or when
    the selection was made with a study code that differed from its commit (`--allow-dirty`: dry runs only)."""
    prov = sel["provenance"]
    if prov.get("code_dirty") is not False and not allow_dirty:
        _fail("the selection was made with study code that differs from its commit or whose state is unknown (--allow-dirty): it is not a selection of the real run")
    if fit_rows_sha256(w.fit) != prov["fit_rows_sha256"]:
        _fail("the FIT rows differ from the rows the selection was made on (hash mismatch)")
    now = code_state(repo)["code_sha256"]
    if now != prov["code_sha256"]:
        _fail("the study code differs from the code that made the selection: " + ", ".join(sorted(f for f in set(now) | set(prov["code_sha256"]) if now.get(f) != prov["code_sha256"].get(f))))
    if B is not None and int(B) != int(sel["B"]):
        _fail(f"B = {B} differs from the B of the selection ({sel['B']})")
    dep = sel["context"]["deployed_params"]
    cur = SS.fit_params(w.fit)
    for p in POLICIES:
        for k, v in dep[p].items():
            if not np.isclose(float(cur[p][k]), float(v), rtol=1e-9, atol=1e-12):
                _fail(f"the deployed parameters of {p} ({k}) do not reproduce: {cur[p][k]} against {v}")


def decision_uncommitted(out: Path, repo: Path = REPO) -> list[str]:
    """Decision files that are not committed unchanged (A4 (3): the HOLD stage runs after the decision is committed)."""
    files = [str(Path(out) / f) for f in DECISION_FILES]
    bad = []
    for f in files:
        if _git("ls-files", "--error-unmatch", "--", f, repo=repo).returncode != 0:
            bad.append(f + " (not tracked)")
        elif _git("diff", "--quiet", "HEAD", "--", f, repo=repo).returncode != 0:
            bad.append(f + " (changed since HEAD)")
    return bad


# ------------------------------------------------------------------ stage check
def stage_check(w: World, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    dump(w.summary, out / "rows_summary.json")
    s = w.summary
    print(f"rows collected {s['rows_collected']}, HOLD rows {s['rows_hold_collected']} (counts only), usable {s['rows_usable']}, dropped {s['rows_dropped']} {s['dropped_by_reason']}; roles {s['roles']}")
    print("HOLD items by set:", s["hold_items"]["collected_by_set"], "by cell:", s["hold_items"]["collected_by_cell"])
    print("error cells:", s["checks"].get("n_error_cells"), "checks:", {k: v for k, v in s["checks"].items() if k in ("sealed_scenes", "train_scenes")})
    return s


# ------------------------------------------------------------------ stage select
def stage_select(w: World, out: Path, B: int, allow_dirty: bool = False, repo: Path = REPO) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    code = code_state(repo)
    if code["code_dirty"] is not False and not allow_dirty:
        _fail("the study code differs from the committed state (or git cannot tell): commit it first, so that selection.json names the code that ran (--allow-dirty for a dry run)")
    folds = []
    outs = SS.lofo_outputs(w.fit, w.scene_map, record=folds)
    pd.DataFrame(folds, columns=["family", "n_train_rows", "n_test_rows"]).to_csv(out / "lofo_folds.csv", index=False)
    ctx = SS.selection_context(w.fit, outs, w.val, w.real, B)
    dec = SS.decide(ctx)
    dump(w.summary, out / "rows_summary.json")
    prov = {**code, "fit_rows_sha256": fit_rows_sha256(w.fit), "n_fit_rows": int(len(w.fit)), "inputs": w.summary.get("inputs", {})}
    dump({"B": B, "seeds": ctx["seeds"], "amendment": "A4", "provenance": prov, "context": ctx, "decision": dec}, out / "selection.json")
    dump(ctx["deployed_params"], out / "deployed_params.json")
    RP.scores_table(ctx).to_csv(out / "scores.csv", index=False)
    RP.bb_table(ctx).to_csv(out / "band_balanced.csv", index=False)
    RP.guards_table(ctx).to_csv(out / "guards.csv", index=False)
    text = RP.decision_text(dec)
    (out / "decision.txt").write_text(text + "\n")
    print(text)
    print(f"select done in {time.time() - t0:.0f} s")
    return {"ctx": ctx, "decision": dec}


# ------------------------------------------------------------------ stage tables
def plates_with_three_captures(repo: Path, rep: pd.DataFrame) -> list[str]:
    """The validation plates with three valid captures (docs/VAL_REPEAT.md section 8): `results/valrep/val_plates_3valid.txt`, checked against 0.3's lists (the plates in both
    val_plates_rep2_ok.txt and val_plates_rep3_ok.txt) and against the plates that have rows in all three captures."""
    d = repo / "results/valrep"
    three = {x for x in (d / "val_plates_3valid.txt").read_text().split() if x}
    r2 = {x for x in (d / "val_plates_rep2_ok.txt").read_text().split() if x}
    r3 = {x for x in (d / "val_plates_rep3_ok.txt").read_text().split() if x}
    if three != (r2 & r3):
        _fail(f"val_plates_3valid.txt ({len(three)} plates) is not the intersection of val_plates_rep2_ok.txt and val_plates_rep3_ok.txt ({len(r2 & r3)} plates)")
    have = {c: set(map(str, rep[rep["capture"] == c]["scene"])) for c in ("T2", "R2", "R3")}
    if not three <= (have["T2"] & have["R2"] & have["R3"]):
        _fail(f"{len(three - (have['T2'] & have['R2'] & have['R3']))} plates of the three-capture list have no rows in all three captures")
    return sorted(three)


def _interval_pair(st, df, o, by, focus, scene_draws, family_draws=None):
    st = RP.add_intervals(st, df, o, by, focus, scene_draws, "scene")
    return st if family_draws is None else RP.add_intervals(st, df, o, by, focus, family_draws, "family")


def stage_tables(w: World, out: Path, B: int, plates3: list | None = None, repo: Path = REPO, verify: bool = True, allow_dirty: bool = False) -> None:
    sel = _load(out / "selection.json")
    if verify:
        verify_selection(sel, w, B, allow_dirty=allow_dirty)
    params = sel["context"]["deployed_params"]
    focus = tuple(dict.fromkeys(sel["decision"]["hold_policies"]))
    outs = SS.lofo_outputs(w.fit, w.scene_map)
    fit = w.fit
    RP.counts_table(w.df).to_csv(out / "counts_by_set_cell_band.csv", index=False)

    def table(name, by, df, o, pooled=True, families=True):
        d2, o2 = (RP.with_all(df, "recipe"), RP.tile_outs(o)) if pooled else (df, o)
        scn = SS.Draws(d2["scene"].astype(str), B, SS.SEED_SCENE)
        fam = SS.Draws(d2["family"].astype(str), B, SS.SEED_FAMILY) if families else None
        st = _interval_pair(RP.error_stats(d2, o2, POLICIES, by), d2, o2, by, focus, scn, fam)
        st.to_csv(out / f"{name}.csv", index=False)
        return st

    # FIT rows, out-of-fold outputs (A3: pooled and by recipe; 0.7: scene- and family-clustered intervals)
    table("fit_by_band", ["recipe", "capture", "sensor", "band_true"], fit, outs)
    table("fit_by_band_s", ["recipe", "capture", "sensor", "band_s"], fit, outs)
    table("fit_by_path", ["recipe", "capture", "sensor", "path"], fit, outs)
    table("fit_by_capture", ["recipe", "capture", "sensor"], fit, outs)
    table("fit_by_convexity", ["capture", "sensor", "convex"], fit, outs, pooled=False)
    table("fit_by_family", ["family"], fit, outs, pooled=False, families=False)
    t2 = ((fit["capture"] == "T2") & (fit["sensor"] == "ip")).to_numpy()
    table("fit_by_family_T2_ip", ["family"], fit[t2].reset_index(drop=True), {p: o[t2] for p, o in outs.items()}, pooled=False, families=False)

    # check sets: parameters fitted on all FIT rows (HOLD items of these sets are not in `w.df`)
    for name, df in (("validation", w.val), ("older", w.older)):
        o = SS.outputs(df, {p: params[p] for p in POLICIES})
        for tag, by in (("by_band", ["recipe", "capture", "sensor", "band_true"]), ("by_path", ["recipe", "capture", "sensor", "path"]), ("overall", ["recipe", "capture", "sensor"])):
            table(f"{name}_{tag}", by, df, o)
    if plates3 is None:
        plates3 = plates_with_three_captures(repo, w.rep)
    RP.three_capture(w.rep, params, POLICIES, plates3).to_csv(out / "validation_three_capture.csv", index=False)
    if w.real is not None:
        RP.real_table(w.real, params, POLICIES).to_csv(out / "real_cells.csv", index=False)
    print("tables written")


# ------------------------------------------------------------------ stage hold
def stage_hold(w: World, out: Path, B: int, check_git: bool = True, repo: Path = REPO, verify: bool = True, allow_dirty: bool = False) -> dict:
    """The one HOLD scoring (A4 (3)): refuses when hold.json or a hold_*.csv exists, when the decision files are not committed unchanged, or when the rows / code are not those of the selection;
    scores P0, P2 and the candidate only, by set, with the recipe split of A3; everything is computed before anything is written (hold.json last)."""
    out = Path(out)
    if (out / "hold.json").exists() or list(out.glob("hold_*.csv")):
        _fail("the HOLD stage has run (its output exists): it runs once (A4 (3))")
    if w.hold is None:
        _fail("the HOLD rows were not loaded (load the world with keep_hold)")
    if len(w.hold) == 0:
        _fail("there is no usable HOLD item among the rows: nothing to score")
    sel = _load(out / "selection.json")
    if verify:
        verify_selection(sel, w, B, allow_dirty=allow_dirty)
    if check_git:
        bad = decision_uncommitted(out, repo)
        if bad:
            _fail("the decision files are not committed (A4 (3): the HOLD stage runs after the decision is committed): " + "; ".join(bad))
    pols = list(sel["decision"]["hold_policies"])
    params = sel["context"]["deployed_params"]
    res = SS.hold_scoring(w.fit, w.hold, pols, B)
    res["decision"] = {"candidate": sel["decision"]["candidate"], "result": sel["decision"]["result"], "label": "selected" if sel["decision"]["result"] else "not selected"}
    hd, o = RP.with_all(w.hold, "recipe"), RP.tile_outs(SS.outputs(w.hold, {p: params[p] for p in pols}))
    scn = SS.Draws(hd["scene"].astype(str), B, SS.SEED_SCENE)
    fam = SS.Draws(hd["family"].astype(str), B, SS.SEED_FAMILY)
    tabs = {}
    for tag, by in (("by_band", ["set", "recipe", "capture", "sensor", "band_true"]), ("by_path", ["set", "recipe", "capture", "sensor", "path"]), ("overall", ["set", "recipe", "capture", "sensor"])):
        tabs[tag] = _interval_pair(RP.error_stats(hd, o, pols, by), hd, o, by, tuple(pols), scn, fam)
    h1, o1 = w.hold, SS.outputs(w.hold, {p: params[p] for p in pols})
    tabs["by_family"] = RP.add_intervals(RP.error_stats(h1, o1, pols, ["set", "family"]), h1, o1, ["set", "family"], tuple(pols), SS.Draws(h1["scene"].astype(str), B, SS.SEED_SCENE), "scene")
    for tag, st in tabs.items():
        st.to_csv(out / f"hold_{tag}.csv", index=False)
    dump(res, out / "hold.json")
    print("hold scored:", {t: v["median_ape"] for t, v in res["tables"].items()})
    return res


# ------------------------------------------------------------------ main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["check", "select", "tables", "hold", "par", "md"])
    ap.add_argument("--items", nargs="+", type=Path, default=[DATA / "collect/ACD_items.csv", DATA / "collect/B_items.csv"])
    ap.add_argument("--reports", nargs="+", type=Path, default=[DATA / "collect/ACD_report.json", DATA / "collect/B_report.json"])
    ap.add_argument("--train-summary", type=Path, default=DATA / "traincap_summary.json")
    ap.add_argument("--train-plates", type=Path, default=DATA / "traincap/train_plates_both.txt")
    ap.add_argument("--train-done", type=Path, default=DATA / "traincap/DONE")
    ap.add_argument("--gate-dir", type=Path, default=DATA / "gate")
    ap.add_argument("--real-runs", type=Path, default=DATA / "real")
    ap.add_argument("--real-cells", type=Path, default=REPO / "results/corrfit_real/real_cells.csv")
    ap.add_argument("--out", type=Path, default=REPO / "results/sizepolicy")
    ap.add_argument("--B", type=int, default=None, help="bootstrap replicates (default 10000; the later stages default to the B of selection.json)")
    ap.add_argument("--par-dir", type=Path, default=None)
    ap.add_argument("--allow-dirty", action="store_true", help="run although the study code differs from HEAD (dry runs only; recorded in selection.json; the later stages refuse such a selection unless they get the flag too)")
    ap.add_argument("--decision-repo", type=Path, default=REPO, help="hold: the git repository in which the decision files of --out must be committed (default: this repository; a scratch repository for dry runs)")
    return ap


def main(argv=None) -> None:
    a = build_parser().parse_args(argv)
    if a.stage == "md":
        from eval.size_policy_md import write_md
        write_md(a.out)
        return
    B = a.B
    if B is None:
        B = SS.B_DEFAULT if a.stage in ("check", "select") else int(_load(a.out / "selection.json")["B"])
    w = load_world(a.items, a.train_summary, a.real_runs, a.real_cells, reports=a.reports, train_plates=a.train_plates, train_done=a.train_done, gate_dir=a.gate_dir,
                   keep_hold=a.stage in ("hold", "par"))
    if a.stage == "check":
        stage_check(w, a.out)
    elif a.stage == "select":
        stage_select(w, a.out, B, a.allow_dirty)
    elif a.stage == "tables":
        stage_tables(w, a.out, B, allow_dirty=a.allow_dirty)
    elif a.stage == "hold":
        stage_hold(w, a.out, B, repo=a.decision_repo, allow_dirty=a.allow_dirty)
    elif a.stage == "par":
        from eval.size_policy_par import stage_par
        stage_par(w, a.out, B, a.par_dir, allow_dirty=a.allow_dirty)


if __name__ == "__main__":
    main(sys.argv[1:])
