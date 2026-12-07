"""fullplates_kcal_mutants: deliberate defects (mutants) of pipeline/eval/fullplates_kcal.py (full-plates stage 5, track MAIN/fullplates), each a one-line change of the module that
pipeline/tests/test_fullplates_kcal.py must catch.

    PYTHONPATH=pipeline:. python3 -m tools.fullplates_kcal_mutants [--out results/fullplates/kcal/mutants_kcal.json] [--only ID,ID] [--check] [--timeout S]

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

SRC = "pipeline/eval/fullplates_kcal.py"
TESTS = ["pipeline/tests/test_fullplates_kcal.py"]
EXPLICIT_NTH: set[str] = set()


def M(mid: str, desc: str, old: str, new: str, nth: int | None = None) -> Mutant:
    if nth is not None:
        EXPLICIT_NTH.add(mid)
    return Mutant(mid, desc, SRC, old, new, list(TESTS), nth or 1)


MUTANTS = [
    # ---- the declaration
    M("decl_bytes_short", "the declaration is one byte shorter", "DECL_BYTES = 9231", "DECL_BYTES = 9230"),
    M("decl_hash_inverted", "a document whose first part differs from the declaration is accepted", "sha256_bytes(data[:DECL_BYTES]) == DECL_SHA256", "sha256_bytes(data[:DECL_BYTES]) != DECL_SHA256"),
    # ---- the calories of a kept item under an arm (0.4)
    M("r0_absent_counts_one", "R0: a kept item without kcal counts 1", "return np.where(pres, kcal, 0.0), cnt", "return np.where(pres, kcal, 1.0), cnt"),
    M("ratio_inverted", "k(X) = kcal * v_stock / V_X", "k[prop] = kcal[prop] * vx[prop] / v_stock[prop]", "k[prop] = kcal[prop] * v_stock[prop] / vx[prop]"),
    M("proportional_for_absent_kcal", "an item without kcal is scaled too (NaN)", "prop = pres & vs_ok & vx_ok", "prop = vs_ok & vx_ok"),
    M("chain_volume_zero_is_usable", "a chain volume of exactly 0 counts as above 0", "vs_ok = np.isfinite(v_stock) & (v_stock > 0)", "vs_ok = np.isfinite(v_stock) & (v_stock >= 0)"),
    M("arm_volume_zero_is_usable", "an arm volume of exactly 0 counts as above 0", "vx_ok = np.isfinite(vx) & (vx > 0)", "vx_ok = np.isfinite(vx) & (vx >= 0)"),
    M("median_rule_for_absent_kcal", "the median rule also prices an item whose kcal is absent", "rule = pres & ~vs_ok & vx_ok", "rule = ~vs_ok & vx_ok"),
    M("median_rule_times_chain_volume", "the median calories per mL are multiplied with v_stock instead of V_X", "k[i] = m * vx[i]", "k[i] = m * v_stock[i]"),
    M("vx_not_positive_counts_absent", "the count of arm volumes not above 0 includes the absent items", 'cnt["vx_not_positive"] = int((pres & ~vx_ok).sum())', 'cnt["vx_not_positive"] = int((~vx_ok).sum())'),
    M("name_median_is_mean", "the calories per mL of a name are a mean", 'return (d["k"] / d["v"]).groupby(d["n"]).median().to_dict() if len(d) else {}', 'return (d["k"] / d["v"]).groupby(d["n"]).mean().to_dict() if len(d) else {}'),
    M("name_median_uses_zero_volumes", "an item with a chain volume of 0 enters the median", 'np.isfinite(d["v"]) & (d["v"] > 0)]', 'np.isfinite(d["v"]) & (d["v"] >= 0)]'),
    M("name_not_stripped_in_the_median", "the names of the median are not stripped", 'd = pd.DataFrame({"n": [FT.norm_name(x) for x in names], "k": np.asarray(kcal, float)', 'd = pd.DataFrame({"n": [x for x in names], "k": np.asarray(kcal, float)'),
    M("name_not_stripped_in_the_lookup", "the lookup of the median is not stripped", "m = med.get(FT.norm_name(names[i]))", "m = med.get(names[i])"),
    M("exact_price_inverted", "path E: true_kcal / V_X * V_g", "out[ok] = t[ok] / g[ok] * v[ok]", "out[ok] = t[ok] / v[ok] * g[ok]"),
    M("exact_price_zero_truth_volume", "path E: a truth volume of 0 is usable", "np.isfinite(g) & (g > 0) & np.isfinite(v)", "np.isfinite(g) & (g >= 0) & np.isfinite(v)"),
    M("path_e_rows_swapped", "path E: the rows keep path K and the extras take the exact price", 'out[a] = np.where(kept["is_row"].to_numpy(int) == 1, ke, kk)', 'out[a] = np.where(kept["is_row"].to_numpy(int) == 0, ke, kk)'),
    # ---- plates and items (0.5)
    M("plate_error_not_relative", "the plate error is P / T, not P / T - 1", "r = P / T - 1.0\n        out[f", "r = P / T\n        out[f"),
    M("plate_ape_signed", "the per-plate APE is the signed error", "P, 100.0 * np.abs(r), 100.0 * r", "P, 100.0 * r, 100.0 * r"),
    M("missed_item_has_one_kcal", "a missed item has 1 kcal", "k = np.where(found, np.asarray(kvals[a], float)[np.maximum(where, 0)], 0.0)", "k = np.where(found, np.asarray(kvals[a], float)[np.maximum(where, 0)], 1.0)"),
    M("item_truth_zero_is_usable", "an item whose true calories are 0 gets an error", "np.where(t > 0, 100.0 * np.abs(k / t - 1.0), np.nan)", "np.where(t >= 0, 100.0 * np.abs(k / t - 1.0), np.nan)"),
    M("missed_term_sign", "the missed-item term has the wrong sign", "tM = np.where(~found, -T_i, 0.0)", "tM = np.where(~found, T_i, 0.0)"),
    M("spurious_term_not_relative", "the spurious-item term is not divided by T", "- z(np.where(found, k, 0.0))) / T", "- z(np.where(found, k, 0.0))) * T"),
    M("r_defined_for_zero_volume", "a found item with V_X = 0 gets an R term", "(vx != 0) & (T_i > 0) & np.isfinite(k)", "(vx != vx + 1) & (T_i > 0) & np.isfinite(k)"),
    M("cross_term_is_a_sum", "the cross term is a sum", "tX = np.where(found, T_i * (v - 1.0) * rm1, 0.0)", "tX = np.where(found, T_i * (v - 1.0) + rm1, 0.0)"),
    M("exact_flag_inverted", "R of the exact names is taken over the other names", "tRe, tRo = np.where(found & exact, T_i * rm1, 0.0)", "tRe, tRo = np.where(found & ~exact, T_i * rm1, 0.0)"),
    M("volume_term_divides_by_calories", "the volume ratio is V_X / T_i", "v = np.where(found & np.isfinite(vx), vx / v_g, 0.0)", "v = np.where(found & np.isfinite(vx), vx / T_i, 0.0)"),
    # ---- statistics
    M("within_20_exclusive", "a plate at exactly 20 percent is outside", '100.0 * float(np.mean(e <= WITHIN_PCT + TOL))', '100.0 * float(np.mean(e < WITHIN_PCT))'),
    M("paired_difference_reversed", "the paired difference is R0 minus the arm", 'r["diff_R0"] = {"diff": finite_median(e) - finite_median(pt["R0_ape"].to_numpy(float)), "lo": dl, "hi": dh}', 'r["diff_R0"] = {"diff": finite_median(pt["R0_ape"].to_numpy(float)) - finite_median(e), "lo": dl, "hi": dh}'),
    M("within_pct_25", "the share is taken within 25 percent", "WITHIN_PCT = 20.0", "WITHIN_PCT = 25.0"),
    M("seeds_swapped", "scenes and families have each other's seed", "SEED_FAMILY, SEED_SCENE = SS.SEED_FAMILY, SS.SEED_SCENE", "SEED_FAMILY, SEED_SCENE = SS.SEED_SCENE, SS.SEED_FAMILY"),
    M("family_interval_from_scene_draws", "the family interval is read from the scene draws", "lo_f, hi_f = SS.interval(mf[a])", "lo_f, hi_f = SS.interval(ms[a])"),
    # ---- arms
    M("c2_is_carve", "C2 takes the carve volume", '"C2": base["C2"], "C1"', '"C2": base["CV"], "C1"'),
    M("thin_arm_reads_json_height", "the thin cap reads the JSON height instead of the median height", 'kept["footprint_cm2"].to_numpy(float), kept["height_med_mm"].to_numpy(float), prior', 'kept["footprint_cm2"].to_numpy(float), kept["height_mm"].to_numpy(float), prior'),
    # ---- identity gate
    M("rel_close_uses_the_smaller", "the relative tolerance is taken of the smaller value", "rtol * np.maximum(np.abs(a), np.abs(b)) + atol", "rtol * np.minimum(np.abs(a), np.abs(b)) + atol"),
    M("row_tolerance_loose", "point 1 accepts 1e-3", "ROW_RTOL = 1e-9", "ROW_RTOL = 1e-3"),
    M("plate_tolerance_loose", "point 2 accepts 1e-2", "PLATE_RTOL = 1e-6", "PLATE_RTOL = 1e-2"),
    M("printed_median_wrong", "point 3 compares with 23.4", "PRINTED_MAIN_MEDIAN = (23.3, 1)", "PRINTED_MAIN_MEDIAN = (23.4, 1)"),
    M("absent_kcal_counts_one_in_the_gate", "the plate sum of the gate counts an absent kcal as 1", 'kept.assign(_k=kept["kcal"].fillna(0.0))', 'kept.assign(_k=kept["kcal"].fillna(1.0))'),
    M("gate_ignores_the_absolute_value", "point 2 does not compare tot_k_ape", "ok2 = ok_s & ok_a", "ok2 = ok_s"),
    M("gate_row_tolerance_is_the_plate_tolerance", "point 1 uses the tolerance of point 2", "ok1 = rel_close(kj, f[\"pred_kcal\"].to_numpy(float), ROW_RTOL)", "ok1 = rel_close(kj, f[\"pred_kcal\"].to_numpy(float), PLATE_RTOL)"),
    # ---- the expectations of 0.8
    M("exp_c_near_3_5", "(c) accepts 3.5 points", "EXP_C_NEAR = 2.5", "EXP_C_NEAR = 3.5"),
    M("exp_c_signed_to_9", "(c) accepts a signed median up to 9 below R0's", "EXP_C_SIGNED_BELOW = (2.0, 8.0)", "EXP_C_SIGNED_BELOW = (2.0, 9.0)"),
    M("exp_c_signed_reversed", "(c) compares the signed medians the other way round", 'sg = r0["signed_median"] - p[a]["signed_median"]', 'sg = p[a]["signed_median"] - r0["signed_median"]'),
    M("exp_d_gain_one_sided", "(d) accepts a C1 that is not 2.5 below R0", 'bool(np.isfinite(c1) and r0 - c1 >= EXP_D_GAIN - TOL)', 'bool(np.isfinite(c1) and r0 - c1 <= EXP_D_GAIN - TOL)'),
    M("exp_e_near_2_5", "(e) accepts 2.5 points", "EXP_E_NEAR = 2.0", "EXP_E_NEAR = 2.5"),
    M("exp_f_near_2_5", "(f) accepts 2.5 points", "EXP_F_NEAR = 2.0", "EXP_F_NEAR = 2.5"),
    M("at_most_exclusive", "a limit is exclusive", "return bool(np.isfinite(x) and x <= lim + TOL)", "return bool(np.isfinite(x) and x < lim)"),
    M("in_range_exclusive", "a range is exclusive", "return bool(np.isfinite(x) and lo - TOL <= x <= hi + TOL)", "return bool(np.isfinite(x) and lo < x < hi)"),
    # ---- HOLD discipline and the guards
    M("hold_split_inverted", "the plates without an item of a HOLD family are split off as the HOLD part", 'hold = set(built["plates"].loc[built["plates"]["hold_plate"] == 1, "scene"])', 'hold = set(built["plates"].loc[built["plates"]["hold_plate"] == 0, "scene"])'),
    M("hold_flag_inverted", "a plate is flagged when it holds no item of a HOLD family", 'hold_scenes = set(sc.loc[sc["hold"].astype(int) == 1, "scene"])', 'hold_scenes = set(sc.loc[sc["hold"].astype(int) == 0, "scene"])'),
    M("step_1_accepts_a_hold_plate", "step 1 accepts a plate with a HOLD item", 'if step == "fit" and (d["plates"]["hold_plate"] == 1).any():', 'if False and (d["plates"]["hold_plate"] == 1).any():'),
    M("gate_record_not_required", "a failed identity gate does not stop the stages", 'if not j.get("passed"):\n        _fail("the identity gate did not pass', 'if False:\n        _fail("the identity gate did not pass'),
    M("prop_record_not_checked", "the formula against the pipeline's function is not checked before the scores", 'or any(v["n_equal"] != v["n"] for v in x["formula_vs_pipeline_function"].values())):', "or False):"),
    M("guard_leaves_the_endpoint_set", "the guard does not unset OPENAI_BASE_URL", 'os.environ.pop("OPENAI_BASE_URL", None)\n        KF.reset()\n        KF.ask = spy', 'pass\n        KF.reset()\n        KF.ask = spy'),
    M("guard_not_installed", "kcal_fallback.ask is not replaced", "KF.reset()\n        KF.ask = spy", "KF.reset()\n        KF.ask = orig"),
    M("guard_passes_the_callers_chat", "the guard hands the caller's chat function through", "out = orig(name, refuse, model, variant, messages)", "out = orig(name, chat, model, variant, messages)"),
    M("guard_does_not_restore_env", "the guard leaves the environment changed", "            if v is None:\n                os.environ.pop(k, None)\n            else:\n                os.environ[k] = v", "            if v is None:\n                os.environ.pop(k, None)\n            else:\n                os.environ[k] = 'x'"),
    # ---- the join
    M("spread_relative_to_the_maximum", "the relative spread is divided by the maximum", '(g["max"] - g["min"]) / g["min"].where(g["min"] > 0, np.nan)', '(g["max"] - g["min"]) / g["max"].where(g["min"] > 0, np.nan)'),
    M("kept_items_matched_on_the_wrong_key", "the kept items are matched to stage 2 on the scene only", 'kept = runs.merge(s2, on=["scene", "item"], how="outer", validate="one_to_one", indicator=True)', 'kept = runs.merge(s2.drop_duplicates("scene"), on=["scene"], how="outer", validate="many_to_one", indicator=True).assign(item=lambda d: d["item_x"])'),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    os.symlink(REPO / "docs", dst / "docs")
    if (REPO / "data").exists():                                                                             # the nutrition table the pricing function reads (foodscan.nutrition.DEFAULT_DATA_DIR)
        os.symlink(REPO / "data", dst / "data")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/kcal/mutants_kcal.json")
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
    tmp = Path(tempfile.mkdtemp(prefix="kcal_mut_"))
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
