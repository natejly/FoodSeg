"""s3f_readouts_mutants: deliberate defects of the read-outs module of the scoring event (eval.s3f_score_readouts, docs/S3D_FIT.md A4.2 item 2) and of the scorer's path for the appended TRUEfit arms (A4.2 item 1 (i)), the way
`tools.s3f_mutants` does it for the stage-2a code (and with its machinery: a copy of `pipeline/` in a temporary directory, ONE exact source replacement, `pytest -x` on the copy; the working tree is never touched).

    PYTHONPATH=pipeline:. python3 -m tools.s3f_readouts_mutants [--out results/s3dfit/checks/mutants_s3f_readouts.json] [--only ID,ID] [--workers 4] [--timeout 900] [--check]

A mutant is CAUGHT when its test selection fails; the unmutated selections must pass first (a failing baseline stops the run).  `--check` only verifies that every old text occurs exactly where it is said to.  The mutants of the
scorer's path (ids `scorer_*`) change a COPY of eval/s3f_score.py: the file is frozen and never edited; they show that tests/test_s3f_score_trueappend.py sees the two ways an extra arm could get into the pick or the rows.
Exit code 0 iff every mutant is caught.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import sys
from pathlib import Path

from tools.s3deasy_mutants import REPO, Mutant
from tools.s3f_mutants import run_mutant, summarise, try_tests

T = "pipeline/tests/"
RO_TESTS = [T + "test_s3f_score_readouts.py"]
APP_TESTS = [T + "test_s3f_score_trueappend.py"]
M_ = "pipeline/eval/s3f_score_readouts.py"
S_ = "pipeline/eval/s3f_score.py"
FIT_FILES = ["pipeline/eval/s3f_score_readouts.py", "pipeline/eval/s3f_score.py", "pipeline/tests/test_s3f_score_readouts.py", "pipeline/tests/test_s3f_score_trueappend.py", "pipeline/tests/s3f_testkit.py"]

MUTANTS = [
    # ---- 2b: the guard
    Mutant("guard_fires_at_exactly_three_times", "the guard replaces a view whose placed solid is exactly 3 times E0's", M_, "det_abs(f) / d0 > factor", "det_abs(f) / d0 >= factor", RO_TESTS),
    Mutant("guard_factor_four", "the guard's factor is 4", M_, "GUARD_FACTOR = 3.0 ", "GUARD_FACTOR = 4.0 ", RO_TESTS),
    Mutant("guard_ratio_against_one", "the placed solid is compared with 3, not with 3 times E0's placed solid", M_, "det_abs(f) / d0 > factor", "det_abs(f) > factor", RO_TESTS),
    Mutant("guard_follows_the_do_no_harm_flag", "the guard replaces the views that the do-no-harm flag marks instead of the inflating ones", M_, '{**v[fit], "dnh": inflates(v, fit, factor)}', '{**v[fit], "dnh": v[fit]["dnh"]}', RO_TESTS),
    Mutant("guard_replaces_nothing", "the guarded aggregate is the plain one (fallback mode none)", M_, 'RW.effective(with_guard_flags(rec, fit, factor), fit, comp, "e0i", None)', 'RW.effective(with_guard_flags(rec, fit, factor), fit, comp, "none", None)', RO_TESTS),
    Mutant("guard_covers_e0i_too", "E0i is guarded as well (it would replace itself)", M_, 'GUARD_FITS = ("R7", "R8")', 'GUARD_FITS = ("E0i", "R7", "R8")', RO_TESTS),
    Mutant("guard_count_forgets_a_missing_e0i", "a guarded view without an E0i is not counted as such", M_, "noe0i += int(not good(e0i))", "noe0i += 0", RO_TESTS),
    Mutant("guarded_rows_unlabelled", "the guarded rows carry no label", M_, "note=GUARD_LABEL, best_frame", 'note="", best_frame', RO_TESTS),
    Mutant("guarded_label_missing_in_the_tables", "the guarded configurations of the tables carry no label", M_, 't["label"] = np.where(t["config"].str.contains(f"\\\\|{GUARD_TAG}"), GUARD_LABEL, "")', 't["label"] = ""', RO_TESTS),
    # ---- the preconditions
    Mutant("reconstruction_tolerance_loose", "a committed row that the cell files do not reproduce passes up to 1 %", M_, "if d > 1e-9:", "if d > 1e-2:", RO_TESTS),
    Mutant("reconstruction_ignores_rows_without_a_cell", "a committed row without its cell file is not a failure", M_, '"ok": bool(bad == 0 and not unmatched)}', '"ok": bool(bad == 0)}', RO_TESTS),
    Mutant("precheck_ignores_the_stage_2e_count", "a guard count that is not the stage-2e count does not stop the run", M_, 'and all(v["equal"] for k, v in out.get("stage_2e_counts", {}).items() if k != "run2_readouts_sha256"))', "and True)", RO_TESTS),
    Mutant("scorer_comparison_tolerance_huge", "the guard run's tables may differ from the scorer's by anything", M_, "def compare_with_scored(guard_plain: pd.DataFrame, scored_dir, tol: float = 1e-9)", "def compare_with_scored(guard_plain: pd.DataFrame, scored_dir, tol: float = 1e9)", RO_TESTS),
    # ---- 2a: the groups
    Mutant("group_names_case_insensitive", "a category is in the group whatever its case", M_, 'return "inflating5" if str(category) in INFLATING else "others"', 'return "inflating5" if str(category).lower() in INFLATING else "others"', RO_TESTS),
    Mutant("groups_swapped", "the group of the five categories holds the others", M_, '    if group == "inflating5":\n        return rows[inside]', '    if group == "inflating5":\n        return rows[~inside]', RO_TESTS),
    Mutant("group_loses_edamame", "edamame is not in the group", M_, 'INFLATING = ("green bean", "yeast bread", "asparagus", "melons", "edamame")', 'INFLATING = ("green bean", "yeast bread", "asparagus", "melons")', RO_TESTS),
    Mutant("group_sets_keep_the_whole_study_labels", "the sets of a group keep the labels all46 / without6", M_, 'SET_LABEL = {"all46": "all_in_group", "without6": "without6_in_group"}', 'SET_LABEL = {"all46": "all46", "without6": "without6"}', RO_TESTS),
    # ---- 2c: E0i on the two shape inputs
    Mutant("e0i_difference_reversed", "the paired difference is run 1 minus run 2", M_, "d, lo, hi = R.delta(st, j2, j1)", "d, lo, hi = R.delta(st, j1, j2)", RO_TESTS),
    Mutant("e0i_run1_arms_not_renamed", "run 1's E0i arms keep their names", M_, 'r1["arm"] = r1["arm"].astype(str) + f"|{RUN1_TAG}"', 'r1["arm"] = r1["arm"].astype(str)', RO_TESTS),
    Mutant("e0i_run1_appended_whole", "every arm of run 1 is appended, not the E0i arms", M_, 'r1 = rows1[rows1["arm"].astype(str).str.startswith("E0i|")].copy()', "r1 = rows1.copy()", RO_TESTS),
    # ---- the judgement
    Mutant("judge_e1_forgets_improves", "a verdict NULL that improves on the blend counts as the expected one", M_, 'verdict["label"] in ("NULL", "WORSE") and not verdict["improves"]', 'verdict["label"] in ("NULL", "WORSE")', RO_TESTS),
    Mutant("judge_e2_inclusive", "a pure V_mesh arm at exactly 15 % is above 15 %", M_, "all(v > E2_ABOVE for v in sc.values())", "all(v >= E2_ABOVE for v in sc.values())", RO_TESTS),
    Mutant("judge_e3_against_plane_closing", "the V_close arms are compared with plane closing, not with the blend", M_, "abs(v - c1) <= E3_WITHIN", "abs(v - c2) <= E3_WITHIN", RO_TESTS),
    Mutant("judge_e3_limit_two", "the limit of the V_close arms is 2 points", M_, "E3_WITHIN = 1.5 ", "E3_WITHIN = 2.0 ", RO_TESTS),
    Mutant("judge_e4_against_the_blend", "the blended candidates are compared with the blend, not with plane closing", M_, "abs(v - c2) <= E4_WITHIN", "abs(v - c1) <= E4_WITHIN", RO_TESTS),
    Mutant("judge_e5_gain_reversed", "the gain of the guard is guarded minus unguarded", M_, 'gain = {n: score_of(plain, n) - score_of(guard, f"{n}|{GUARD_TAG}") for n in vm}', 'gain = {n: score_of(guard, f"{n}|{GUARD_TAG}") - score_of(plain, n) for n in vm}', RO_TESTS),
    Mutant("judge_e5_gain_not_strict", "a gain of exactly 2 points is more than 2 points", M_, "all(v > E5_GAIN for v in gain.values())", "all(v >= E5_GAIN for v in gain.values())", RO_TESTS),
    Mutant("judge_e6_one_sided", "a guard that makes a V_close arm worse by more than 0.5 still leaves it within 0.5", M_, "all(abs(v) <= E6_WITHIN for v in d.values())", "all(v <= E6_WITHIN for v in d.values())", RO_TESTS),
    Mutant("judge_e7_not_strict", "an arm that ties with plane closing is worse than it", M_, "all(v > gc2 for v in sc.values())", "all(v >= gc2 for v in sc.values())", RO_TESTS),
    Mutant("judge_t1_inclusive", "a TRUE x FIT score of exactly 5 % is below 5 %", M_, 'tf["TRUEfit-R7|V_mesh"] < TRUEFIT_BELOW', 'tf["TRUEfit-R7|V_mesh"] <= TRUEFIT_BELOW', RO_TESTS),
    Mutant("height_prediction_with_the_wrong_sign", "the predicted height loss is a gain", M_, 'HEIGHT_PREDICTION = {("R8", "ip"): (-0.8, -2.0), ("R8", "v3b"): (-2.4, -6.0)}', 'HEIGHT_PREDICTION = {("R8", "ip"): (0.8, 2.0), ("R8", "v3b"): (2.4, 6.0)}', RO_TESTS),
    Mutant("height_order_of_the_fits_not_checked", "the 7-parameter fit may lose more than the 8-parameter fit", M_, ' and r7["ip"]["median"] > r8["ip"]["median"] and r7["v3b"]["median"] > r8["v3b"]["median"])', ")", RO_TESTS),
    # ---- what may be opened, the scorer's own main
    Mutant("sealed_scenes_accepted", "a scene of the sealed block is accepted", M_, "if K.scene_number(s) in K.FORBIDDEN:\n            raise PermissionError(f\"scene {s} belongs to the sealed block s996000-s997999\")", "if False:\n            raise PermissionError(f\"scene {s} belongs to the sealed block s996000-s997999\")", RO_TESTS),
    Mutant("sealed_mirror_path_accepted", "the path of the sealed test mirror is accepted", M_, 'SEALED_PARTS = ("voldial/test", "s3deasy/test_", "mirror_test_sealed", "seal2", "confirm2cap")', 'SEALED_PARTS = ("voldial/test", "s3deasy/test_", "seal2", "confirm2cap")', RO_TESTS),
    Mutant("serialisation_stand_in_keeps_the_frames", "the stand-in for json does not drop the dicts of DataFrames", M_, "if not (isinstance(v, dict) and v and all(isinstance(x, pd.DataFrame) for x in v.values()))}", "if True}", RO_TESTS + APP_TESTS),
    # ---- the scorer's path for appended TRUEfit arms (a COPY of the frozen file is mutated)
    Mutant("scorer_picks_among_oracle_arms", "the candidate mask lets the TRUEfit arms into the pick", S_, '    return np.array([c["name"] in names for c in M.cfgs])', '    return np.array([(c["name"] in names) or c["name"].startswith("TRUEfit-") for c in M.cfgs])', APP_TESTS),
    Mutant("scorer_requires_every_arm_on_every_row", "an arm with no value on an item drops the item from the matrix", S_, "keep, info = SC.paired_rows(meta, piv, list(need))", 'keep, info = SC.paired_rows(meta, piv, list(need) + [a for a in piv if a.startswith("TRUEfit-")])', APP_TESTS),
    Mutant("scorer_admits_arms_with_missing_values", "an arm that is not finite on the kept rows is added to the matrix", S_, "if a in cf.vols or a in need or not np.isfinite(v).all() or (extra is not None and a not in extra):", "if a in cf.vols or a in need or (extra is not None and a not in extra):", APP_TESTS),
]


def fingerprint() -> str:
    h = hashlib.sha256()
    for f in FIT_FILES:
        h.update(f.encode() + b"\0" + (REPO / f).read_bytes() + b"\0")
    return h.hexdigest()


def check(ms) -> int:
    bad = 0
    for m in ms:
        src = (REPO / m.file).read_text()
        n = src.count(m.old)
        if n < m.nth or m.old == m.new:
            print(f"{m.id}: old text occurs {n} times in {m.file} (nth {m.nth}) or old == new")
            bad += 1
    ids = [m.id for m in ms]
    if len(ids) != len(set(ids)):
        print("duplicate ids")
        bad += 1
    print(f"{len(ms)} mutants, {bad} problems")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/s3dfit/checks/mutants_s3f_readouts.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    if a.check:
        return check(todo)
    if check(todo):
        return 2
    base = {}
    for name, tests in (("readouts", RO_TESTS), ("trueappend", APP_TESTS)):
        rc, tail = try_tests(REPO, tests, a.timeout)
        base[name] = {"returncode": rc, "tail": tail.splitlines()[-1] if tail else ""}
        print(f"baseline {name}: rc {rc}: {base[name]['tail']}", flush=True)
        if rc != 0:
            return 2
    with cf.ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        results = list(ex.map(lambda m: run_mutant(m, a.timeout), todo))
    state = {"fingerprint": fingerprint(), "baselines": base, "mutants": results, "workers": a.workers, "only": a.only or None}
    summarise(state)
    state["complete"] = bool(len(results) == len(MUTANTS) and not a.only)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(state, indent=1) + "\n")
    for r in results:
        print(f"{'CAUGHT ' if r['caught'] else 'MISSED ' if r['caught'] is False else 'UNDECIDED '}{r['id']}: {r['first_failure'][:110]}", flush=True)
    print(f"{state['n_caught']} of {state['n_mutants']} caught; missed {state['missed']}; undecided {state['undecided']}")
    return 0 if state["n_caught"] == state["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
