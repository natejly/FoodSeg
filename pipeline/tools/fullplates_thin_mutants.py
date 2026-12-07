"""fullplates_thin_mutants: deliberate defects (mutants) of pipeline/eval/fullplates_thin.py (full-plates stage 4B, track MAIN/fullplates), each a one-line change of the module that
pipeline/tests/test_fullplates_thin.py must catch.

    PYTHONPATH=pipeline:. python3 -m tools.fullplates_thin_mutants [--out results/fullplates/thin/mutants_arm.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` is made in a temporary directory ONCE (the working tree is never touched; `results/` and `docs/` are linked); for every mutant ONE exact source replacement is applied to the
copy of the module (the old text must occur exactly once unless an occurrence number is given), the unit tests are run on the copy (`pytest -x`, no bytecode written) and the module is restored.  A
mutant is CAUGHT when pytest ends with test failures (exit code 1) and names a failing test; a mutant that makes the module unimportable (a collection error) is INVALID and counts as not caught;
the unmutated copy must pass first.  `--check` only verifies that every old text occurs.  The result file lists every mutant, whether it was caught and the first failing test; exit code 0 iff every
mutant is caught.  The counts are reported as they are; nothing is dropped from the list when a mutant survives.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.ptv_mutants import apply, fp, run_pytest
from tools.s3deasy_mutants import REPO, Mutant

SRC = "pipeline/eval/fullplates_thin.py"
TESTS = ["pipeline/tests/test_fullplates_thin.py"]
EXPLICIT_NTH: set[str] = set()


def M(mid: str, desc: str, old: str, new: str, nth: int | None = None) -> Mutant:
    if nth is not None:
        EXPLICIT_NTH.add(mid)
    return Mutant(mid, desc, SRC, old, new, list(TESTS), nth or 1)


MUTANTS = [
    # ---- the class S / S2 and the read-out classes (0.2, A1, A3)
    M("flat_high_limit_5", "the flat clause of S2 allows a high thickness up to 5 mm", "FLAT_HIGH_MM = 4.0", "FLAT_HIGH_MM = 5.0"),
    M("flat_high_exclusive", "the flat clause: a high thickness of exactly 4 mm is outside", 'x["thk_high"] <= FLAT_HIGH_MM for x in (a, b)', 'x["thk_high"] < FLAT_HIGH_MM for x in (a, b)'),
    M("flat_high_one_model", "the flat clause is met when one model's high thickness is at most 4 mm", 'all(x["thk_high"] is not None and', 'any(x["thk_high"] is not None and'),
    M("flat_clause_needs_air", "the flat clause also needs air under the piece by both models", "if not (both_air or all(", "if not (both_air and all("),
    M("air_by_either_model", "air_under true by one model is enough for the air condition", 'both_air = a["air_under"] is True and b["air_under"] is True', 'both_air = a["air_under"] is True or b["air_under"] is True'),
    M("typical_8_exclusive", "a typical thickness of exactly 8 mm is outside", 'x["thk_typ"] > TP.THICKNESS_MAX_MM for x in (a, b)', 'x["thk_typ"] >= TP.THICKNESS_MAX_MM for x in (a, b)'),
    M("ratio_2_inclusive", "two typical thicknesses a factor of exactly 2 apart are accepted", "if not hi < TP.RATIO_BELOW * lo:", "if not hi <= TP.RATIO_BELOW * lo:"),
    M("confidence_0_8_exclusive", "a confidence of exactly 0.8 is below the limit", "_confidence(x) < TP.CONFIDENCE_MIN for x in (a, b)", "_confidence(x) <= TP.CONFIDENCE_MIN for x in (a, b)"),
    M("missing_confidence_is_1", "a missing confidence counts as 1", 'if x["confidence"] is not None else 0.0', 'if x["confidence"] is not None else 1.0'),
    M("sheet_by_one_model", "`sheet` true by one model is enough", 'if any(x["sheet"] is not True for x in (a, b)):', 'if all(x["sheet"] is not True for x in (a, b)):'),
    M("numeric_fields_in_one_model", "the three numeric fields are needed in one model only", "if not all(_pos(x[f]) for x in (a, b) for f in TP.NUMERIC):", "if not any(_pos(x[f]) for x in (a, b) for f in TP.NUMERIC):"),
    M("cap_variant_uses_typical", "T_cap takes the typical thickness", 'TP.gmean2(a["thk_high"], b["thk_high"]), H, L)', 'TP.gmean2(a["thk_typ"], b["thk_typ"]), H, L)'),
    M("one_variant_other_model", "T_one takes the numbers of the model that did not qualify", "x = a if oa else b", "x = b if oa else a"),
    M("flat_variant_with_confidence", "T_flat keeps the confidence condition", 'ok = pair_class(a, b, "both_or_flat", False)', 'ok = pair_class(a, b, "both_or_flat", True)'),
    M("S2_without_the_flat_clause", "S2 is S", 'ok = pair_class(a, b, "both_or_flat", True)', 'ok = pair_class(a, b, "both", True)'),
    M("any_variant_with_confidence", "T_any keeps the confidence condition", 'ok = pair_class(a, b, "both", False)', 'ok = pair_class(a, b, "both", True)'),
    # ---- names
    M("names_not_stripped", "a name is matched with its surrounding white space", "hit = m.get(norm_name(x))", "hit = m.get(x)"),
    M("names_case_folded", "a name is matched without its case", 'return x.strip() if isinstance(x, str) else ""', 'return x.strip().lower() if isinstance(x, str) else ""'),
    # ---- the arm (0.3)
    M("cap_in_hundredths", "A t / 100 instead of A t / 10", "cap = area * np.asarray(t, float) / 10.0", "cap = area * np.asarray(t, float) / 100.0", nth=1),
    M("height_condition_exclusive", "h < H instead of h <= H", "size_ok = ((height <= np.asarray(H, float))", "size_ok = ((height < np.asarray(H, float))"),
    M("area_condition_exclusive", "A < L^2 / 100 instead of A <= L^2 / 100", "& (area <= np.asarray(L, float) ** 2 / 100.0)) if size_conditions", "& (area < np.asarray(L, float) ** 2 / 100.0)) if size_conditions"),
    M("area_limit_in_wrong_unit", "A <= L^2 / 10", "** 2 / 100.0)) if size_conditions", "** 2 / 10.0)) if size_conditions"),
    M("size_conditions_either", "one size condition is enough", "((height <= np.asarray(H, float)) & (area <=", "((height <= np.asarray(H, float)) | (area <="),
    M("arm_raises_volumes", "the arm returns the cap even where it is above the volume", "v = np.where(use, np.minimum(vx, cap), vx)", "v = np.where(use, cap, vx)"),
    M("arm_ignores_the_class", "the arm acts on every name that has a number", "use = np.asarray(cls, bool) & size_ok & np.isfinite(cap)", "use = size_ok & np.isfinite(cap)"),
    M("arm_applied_to_missing_numbers", "a missing footprint or thickness gives a NaN volume", "use = np.asarray(cls, bool) & size_ok & np.isfinite(cap)", "use = np.asarray(cls, bool) & size_ok"),
    M("size_flag_ignored", "T_nosize still applies the size conditions", "if size_conditions else np.ones(len(vx), bool)", "if True else np.ones(len(vx), bool)"),
    M("affected_means_in_class", "an item is affected when it is in the class and passes the size conditions, even when the cap is not below its volume", "return v, v != vx", "return v, np.asarray(cls, bool) & size_ok"),
    # ---- statistics and the bootstrap
    M("affected_diff_sign", "difference of medians taken base minus arm", "aff_diff=_med(at) - _med(ax)", "aff_diff=_med(ax) - _med(at)"),
    M("worse_threshold_minus_tolerance", "an increase of exactly 10 points counts as more than 10", "at - ax > WORSE_PP + TOL", "at - ax > WORSE_PP - TOL"),
    M("worse_threshold_5", "more than 5 points worse", "WORSE_PP = 10.0", "WORSE_PP = 5.0"),
    M("signed_median_over_all_items", "the signed median counts the missed items", '"signed_x": _med(SP.signed(ox[found], vt[found]))', '"signed_x": _med(SP.signed(ox, vt))'),
    M("interval_5_95", "a 90 % interval", "= SS.interval(d)", "= (float(np.nanpercentile(d, 5)), float(np.nanpercentile(d, 95)))"),
    M("draws_not_paired", "the two columns use different rows of the shared draws", "- draws.medians(ax, np.asarray(idx)[aff])", "- draws.medians(ax, np.asarray(idx)[aff][::-1])"),
    M("scene_draws_with_the_family_seed", "the scene clusters use the seed of the families", '"scene": SS.Draws(pd.Series(labels["scene"]).astype(str), B, seeds[1])', '"scene": SS.Draws(pd.Series(labels["scene"]).astype(str), B, seeds[0])'),
    M("rule_cells_use_own_draws", "the four cells of the rule get draws of their own", 'if cell.role == "fit":', 'if cell.role == "none":'),
    # ---- the rule of 0.6
    M("min_affected_19", "at least 19 affected items", "MIN_AFFECTED = 20", "MIN_AFFECTED = 19"),
    M("min_affected_strict", "more than 20 affected items", 'bool(r["n_affected"] >= MIN_AFFECTED)', 'bool(r["n_affected"] > MIN_AFFECTED)'),
    M("median_lower_not_strict", "the median of the arm may equal the base's on the affected items", 'bool(r["med_t"] < r["med_x"])', 'bool(r["med_t"] <= r["med_x"])'),
    M("upper_end_not_strict", "an upper end of exactly 0 passes", 'bool(r["hi"] < 0)', 'bool(r["hi"] <= 0)'),
    M("condition1_reads_the_family_interval", "condition 1 uses the family-clustered interval", '"hi": c["aff_diff_scene_hi"]', '"hi": c["aff_diff_family_hi"]'),
    M("median_all_without_tolerance", "the median over all FIT items must be strictly lower", 'bool(r["med_t"] <= r["med_x"] + TOL)', 'bool(r["med_t"] < r["med_x"])'),
    M("mean_all_loose", "the mean over all FIT items may rise by a point", 'bool(r["mean_t"] <= r["mean_x"] + TOL)', 'bool(r["mean_t"] <= r["mean_x"] + 1.0)'),
    M("validation_limit_half_a_point", "validation: not worse by more than 0.5 point", "VAL_LIMIT_PP = 0.25", "VAL_LIMIT_PP = 0.5"),
    M("validation_plate_total_unchecked", "validation: the per-plate total is not compared", 'r["pass"] = r["median_ok"] and r["plate_ok"]', 'r["pass"] = r["median_ok"]'),
    M("validation_difference_sign", "validation: base minus arm", 'r["median_diff"], r["plate_diff"] = r["med_t"] - r["med_x"], r["plate_med_t"] - r["plate_med_x"]', 'r["median_diff"], r["plate_diff"] = r["med_x"] - r["med_t"], r["plate_med_x"] - r["plate_med_t"]'),
    M("worse_share_a_third", "at most a third", "WORSE_SHARE_MAX = 0.25", "WORSE_SHARE_MAX = 0.34"),
    M("worse_share_strict", "fewer than a quarter", 'r["pass"] = bool(r["share"] <= WORSE_SHARE_MAX + TOL)', 'r["pass"] = bool(r["share"] < WORSE_SHARE_MAX)'),
    M("worse_cells_ip_only", "condition 3 under iphone_v2 only", 'WORSE_CELLS = ("K/ip", "K/v3b")', 'WORSE_CELLS = ("K/ip",)'),
    M("rule_cells_without_G_v3b", "the rule looks at three cells", 'RULE_CELLS = ("G/ip", "G/v3b", "K/ip", "K/v3b")', 'RULE_CELLS = ("G/ip", "K/ip", "K/v3b")'),
    M("gate_equal_triggers", "the second gate is triggered when the means are equal", 'bool(hold_k[lab]["mean_t"] > hold_k[lab]["mean_x"] + TOL)', 'bool(hold_k[lab]["mean_t"] > hold_k[lab]["mean_x"] - TOL)'),
    M("gate_needs_both_sensors", "the second gate needs both sensor models", 'return {"cells": per, "triggered": any(v["larger"] for v in per.values())}', 'return {"cells": per, "triggered": all(v["larger"] for v in per.values())}'),
    M("offer_ignores_the_gate", "an arm whose second gate is triggered is still offered", "return bool(holds06 and meets_a2 and not gate_triggered)", "return bool(holds06 and meets_a2)"),
    M("offer_without_a2", "A2: an arm that holds by 0.6 is offered without stage 2's five conditions", "return bool(holds06 and meets_a2 and not gate_triggered)", "return bool(holds06 and not gate_triggered)"),
    # ---- the expectations
    M("expectation_c_range_to_40", "(c): up to 40 percent", "EXP_C = (10.0, 35.0)", "EXP_C = (10.0, 40.0)"),
    M("range_exclusive", "a number at the end of a range is outside", "return bool(lo - TOL <= x <= hi + TOL)", "return bool(lo < x < hi)"),
    M("expectation_d_80_exclusive", "(d): more than 80 percent", "(share_class >= EXP_D_FOUND_MIN - TOL)", "(share_class > EXP_D_FOUND_MIN)"),
    M("expectation_d_not_chips_20", "(d): up to 20 percent of the affected items are not chips", "EXP_D_NOT_CHIPS_MAX = 0.15", "EXP_D_NOT_CHIPS_MAX = 0.2"),
    M("expectation_e_any_arm", "(e): one arm holding is enough", "parts, ok_all = {}, all(holds.values())", "parts, ok_all = {}, any(holds.values())"),
    M("expectation_f_strict", "(f): fewer than 3 items", "all(v <= EXP_F_MAX for v in n_affected.values())", "all(v < EXP_F_MAX for v in n_affected.values())"),
    M("expectation_g_5_inclusive", "(g): 5 percent or fewer", "all(v < EXP_G_SHARE for v in shares.values())", "all(v <= EXP_G_SHARE for v in shares.values())"),
    M("expectation_g_ignores_the_gate", "(g): the second gate is not looked at", 'for v in shares.values()) and not gate["triggered"])}', 'for v in shares.values()) and True)}'),
    M("expectation_class_swapped", "(d) for T reads the class S2 and (d) for T2 the class S", '["S" if spec == "T" else "S2"]', '["S2" if spec == "T" else "S"]'),
    M("expectation_c_reads_C1", "(c) reads the chips under T(C1)", '["median_ape"][f"{spec}_C2"]', '["median_ape"][f"{spec}_C1"]'),
    # ---- stage 2's own functions with the arms added, the decision
    M("pairs_not_added", "the pairs of arms against R0 are not added to stage 2's PAIRS", 'FC.PAIRS = saved[3] + tuple((a, "R0") for a in arm_names)', "FC.PAIRS = saved[3]"),
    M("pairs_not_restored", "stage 2's PAIRS is not restored after the call", "FC.item_arms, FC.nonrow_arms, FC.plate_frame, FC.PAIRS = saved", "FC.item_arms, FC.nonrow_arms, FC.plate_frame = saved[:3]"),
    M("wrapper_swaps_area_and_height", "the wrapper reads the height where the footprint is read", 'df["chain_name"].tolist(), None, df["footprint_cm2"], df["height_med_mm"], prior, specs)', 'df["chain_name"].tolist(), None, df["height_med_mm"], df["footprint_cm2"], prior, specs)'),
    M("wrapper_extras_read_the_wrong_name", "the kept chain items that are no row are capped by the name of the plate's first item", 'extra, _ = thin_arms({x: base[x] for x in BASE_X}, nonrow["item_name"].tolist(), None,', 'extra, _ = thin_arms({x: base[x] for x in BASE_X}, ["potato chips"] * len(nonrow), None,'),
    M("wrapper_plate_arms_default", "the plate frame is built for stage 2's six arms only", "return orig_plate(items, outs, nonrow, nonrow_outs, arms=tuple(outs))", "return orig_plate(items, outs, nonrow, nonrow_outs)"),
    M("rule_inputs_wrong_base", "the rule reads C1 as the base of every arm", "    x = base_of(arm)\n    cells = {lab: rec", '    x = "C1"\n    cells = {lab: rec'),
    M("decision_offers_on_either", "the decision offers an arm that holds by 0.6 or meets stage 2's five conditions", 'offered_as_primary(rules[a]["holds"], a2[a]["holds"], False)', 'offered_as_primary(rules[a]["holds"] or a2[a]["holds"], True, False)'),
    # ---- frames, refusals
    M("g_area_from_height", "G: the footprint is read from the height column", '"area": df["f_footprint_cm2"].astype(float).to_numpy()', '"area": df["height_med_mm"].astype(float).to_numpy()'),
    M("k_found_inverted", "K: found and missed swapped", '"found": df["found"].to_numpy(float) == 1, "R0": outs["R0"]', '"found": df["found"].to_numpy(float) != 1, "R0": outs["R0"]'),
    M("k_name_is_the_true_name", "K: the name is the matched item's true name", '"name": [norm_name(x) for x in df["chain_name"]]', '"name": [norm_name(x) for x in df["true_name"]]'),
    M("plate_frame_extras_uncapped", "the kept chain items that are no row are not capped by their own name in the plate totals", 'non_extra, non_aff = thin_arms({x: non_base[x] for x in BASE_X}, nonrow["item_name"].tolist(), None,', 'non_extra, non_aff = thin_arms({x: non_base[x] for x in BASE_X}, [""] * len(nonrow), None,'),
    M("hold_plates_hit_ignores_extras", "a plate whose only affected item is an extra is not counted as a plate with an affected item", 'hit = (set(c.frame["scene"][c.aff[a]]) | extra_scenes.get(a, set())) if a in c.aff else set()', 'hit = set(c.frame["scene"][c.aff[a]]) if a in c.aff else set()'),
    M("hold_runs_twice", "the HOLD stage does not refuse when its output exists", 'if (out / "hold4.json").exists() or list(out.glob("hold4_*.csv")):', "if False:"),
    M("hold_without_commit_check", "the HOLD stage does not ask for committed files", 'require_files([out / f for f in DECISION_FILES] + [Path(doc)], repo, allow_dirty, "the files of the decision record")', "pass"),
    M("hold_without_result_block", "the HOLD stage does not ask for the result block", 'if f"<!-- block: {RESULT_BLOCK} -->" not in Path(doc).read_text():', "if False:"),
    M("hold_without_verdict", "the HOLD stage does not ask for a verdict", 'if "rules" not in load_json(out / "decision4.json"):', "if False:"),
    M("identity_gate_ignored", "a failed identity gate does not stop the stages", 'if not j.get("passed"):', "if False:"),
    M("table_hash_unchecked", "any prior table is accepted", "if sha256_file(path) != TABLE_SHA256:", "if False:"),
    M("planner_pin_does_not_advance", "every planner file is compared with the start of the document", "        pos += n\n    return True", "        pos += 0\n    return True"),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    os.symlink(REPO / "docs", dst / "docs")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/thin/mutants_arm.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the module")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args(argv)
    todo = [m for m in MUTANTS if not a.only or m.id in a.only.split(",")]
    ids = [m.id for m in MUTANTS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    src = REPO / SRC
    text = src.read_text()
    for m in MUTANTS:
        apply(text, m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
        if m.id not in EXPLICIT_NTH and text.count(m.old) != 1:
            raise SystemExit(f"mutant {m.id}: the old text occurs {text.count(m.old)} times in {SRC}; give an occurrence number or a longer text")
        if m.old.count("\n") != m.new.count("\n"):
            raise SystemExit(f"mutant {m.id} changes the number of lines")
    if a.check:
        print(f"{len(todo)} of {len(MUTANTS)} mutants: every old text occurs once (or at the named occurrence)")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="thin_arm_mut_"))
    results = []
    try:
        copy_tree(tmp)
        target = tmp / SRC
        rc, tail, _ = run_pytest(tmp, TESTS, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(text)
            r = {"id": m.id, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2, "first_failure": first,
                 "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id}" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"module": SRC, "module_sha256": fp(src), "tests": TESTS, "tests_sha256": fp(REPO / TESTS[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
