"""voldial_test_mutants: mutation testing of pipeline/eval/voldial_test.py (the scorer of the one TEST event of amendment A7 of docs/VOL_DIAL.md) with pipeline/tests/test_voldial_test.py.  Run from the repo root:

  PYTHONPATH=pipeline:. python3 -m tools.voldial_test_mutants --out results/voldial/test/mutants.json [--jobs 16] [--only M1,M5] [--no-auto] [--log-dir DIR] [--list]

For every mutant: one or more EXACT text substitutions of the module source (each original snippet must occur exactly once in the module; the snippets of one mutant must not overlap; they are applied together, so two snippets can
swap), written to a temporary copy; `VOLDIAL_TEST_SRC` names that copy and `python3 -m pytest -x -q pipeline/tests/test_voldial_test.py` runs in a subprocess (PYTHONPATH=pipeline:.).  The test file registers the copy as `eval.voldial_test`
before it imports tools.voldial_test_run, so tests and command line see the same mutated module.
  caught   = pytest exit code 1 (a test failed or errored);   survived = exit code 0;
  invalid  = anything else (2: collection / import error, 3: internal error, 4: usage error, 5: no tests, a timeout, a mutant that does not compile or does not change the text): a mutant to fix, not a result.
The unmutated module (a copy, through the same path) is run first and must pass.  The JSON lists, per mutant: id, description, the snippets changed, caught, valid, the pytest exit code, the first failing test and its failure line;
plus the mutants that are not run (with the reason) and the totals.  A surviving mutant means the tests are too weak (strengthen the TESTS) or the mutant is equivalent (no observable effect: say why).

Two sets: `mutants` (written by hand: the planner's list and more; every one must be caught) and `auto` (generated, to check that the hand-written list is not biased toward what the tests catch: every comparison, boolean and arithmetic
operator, True / False and number of the module, one at a time, and the deletion of every simple statement inside a function (`pass`, or `return None` for a return), each as an exact substitution of its source lines, with the following
lines added until the text is unique; a mutant that does not compile or does not change the text is left out and counted).
A survivor of the auto set is accepted only when it is listed in AUTO_EQUIVALENT with the reason why it has no observable effect; any other survivor fails the run.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import ast
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MODULE = REPO / "pipeline" / "eval" / "voldial_test.py"
TESTS = REPO / "pipeline" / "tests" / "test_voldial_test.py"
TIMEOUT_S = 900


class MutantError(ValueError):
    pass


# ------------------------------------------------------------------------------------------------------------------------------ the mutants
def M(mid: str, desc: str, *subs: tuple) -> dict:
    return {"id": mid, "description": desc, "subs": [{"old": o, "new": n} for o, n in subs]}


def mutants() -> list[dict]:
    plane_term = 'return R.log_blend(a, b, float(e["w_a"]))'
    return [
        # ---- the five named by the planner, then the rest of the planner's list (M1 .. M20); M21 is not in this module
        M("M1", "two arms swapped: the volume column of C1 is computed from the definition of C3 and the other way round",
          ('    arms = {aid: a for aid, a in frozen["arms"].items() if capture in a["captures"]}',
           '    arms = {aid: frozen["arms"][{"C1": "C3", "C3": "C1"}.get(aid, aid)] for aid, a in frozen["arms"].items() if capture in a["captures"]}')),
        M("M1b", "the F7 columns of C4 and C5 swapped inside _term (C4 reads h_only_d2m1_ml, C5 reads h_on_carve_d8m8_ml)",
          ('    col = t["column"]\n', '    col = {"h_on_carve_d8m8_ml": "h_only_d2m1_ml", "h_only_d2m1_ml": "h_on_carve_d8m8_ml"}.get(t["column"], t["column"])\n')),
        M("M1c", "the two terms of a blend exchanged (log_blend(b, a, w) instead of log_blend(a, b, w))", (plane_term, 'return R.log_blend(b, a, float(e["w_a"]))')),
        M("M2", "no floor: an unfloored log blend (exp(w ln a + (1 - w) ln b)) in place of R.log_blend", (plane_term, 'w = float(e["w_a"])\n    return a if w >= 1.0 else np.exp(w * np.log(a) + (1.0 - w) * np.log(b))')),
        M("M2b", "floor on the first term only (the second term is not floored)", (plane_term, 'w = float(e["w_a"])\n    return a if w >= 1.0 else np.exp(w * np.log(np.maximum(a, 1.0)) + (1.0 - w) * np.log(b))')),
        M("M2c", "floor on the second term only (the first term is not floored)", (plane_term, 'w = float(e["w_a"])\n    return a if w >= 1.0 else np.exp(w * np.log(a) + (1.0 - w) * np.log(np.maximum(b, 1.0)))')),
        M("M3", "sign of the signed error flipped (-M.sg in sensor_stats)", ('a, g = M.ape[m, j], M.sg[m, j]', 'a, g = M.ape[m, j], -M.sg[m, j]')),
        M("M4", "the better instead of the worse sensor (AGG = min, AGG_REPS = np.min)", ('AGG = max', 'AGG = min'), ('AGG_REPS = np.max', 'AGG_REPS = np.min')),
        M("M4a", "the better sensor for the point score only (AGG = min)", ('AGG = max', 'AGG = min')),
        M("M4b", "the better sensor for the bootstrap replicates of the score only (AGG_REPS = np.min)", ('AGG_REPS = np.max', 'AGG_REPS = np.min')),
        M("M5", "cluster by scene instead of category (CLUSTER_COL = 'scene')", ('CLUSTER_COL = "category"', 'CLUSTER_COL = "scene"')),
        M("M6", "p90 replaced by p50 (P_HIGH = 50)", ('P_HIGH = 90.0', 'P_HIGH = 50.0')),
        M("M7", "the ge20 threshold is ignored (every population is all items)", ('thr = frozen["populations"][pop].get("min_true_vol_ml")', 'thr = None')),
        M("M8", "items without F7 volumes are not dropped (the rows stay in every arm; the count is still made)", ('fr = fr[ok].copy()', 'fr = fr.copy()')),
        M("M9", "no fallback to the stock volume for a missing carve / plane volume", ('fb = t.get("fallback")', 'fb = None')),
        M("M10", "the G1 limit is 3 instead of the 2 of the frozen file", ('lim = float(guards["G1"]["signed_median_abs_max_pct"])', 'lim = 3.0')),
        M("M10b", "G1 needs one sensor within the limit (any) instead of both (all)", ('return bool(all(abs(v) <= lim for v in signed_by_sensor.values()))', 'return bool(any(abs(v) <= lim for v in signed_by_sensor.values()))')),
        M("M11", "the G2 thresholds swapped (R0 below 15 and the arm above 10)", ('lowc, highc = float(guards["G2"]["below_pct"]), float(guards["G2"]["above_pct"])', 'lowc, highc = float(guards["G2"]["above_pct"]), float(guards["G2"]["below_pct"])')),
        M("M12a", "statement (a): score <= 5 read as score < 5", ('met = bool(score <= lim_m and', 'met = bool(score < lim_m and')),
        M("M12b", "statement (a): |signed median| <= 2 read as < 2", ('abs(v) <= lim_s', 'abs(v) < lim_s')),
        M("M12c", "statement (a): upper end <= 5 read as < 5", ('if met and score_hi <= lim_m:', 'if met and score_hi < lim_m:')),
        M("M12d", "statement (a): the upper end of the interval is ignored (never 'met with confidence' is withheld)", ('if met and score_hi <= lim_m:', 'if met:')),
        M("M12e", "statement (a): one sensor within 2 % is enough (any)", ('all(abs(v) <= lim_s', 'any(abs(v) <= lim_s')),
        M("M13", "statement (b): 'holds' when the lower end is above 0 (lo > 0) instead of the upper end below 0",
          ('    if hi < 0:\n        return "holds: the interval of the score difference excludes 0 on the improving side"', '    if lo > 0:\n        return "holds: the interval of the score difference excludes 0 on the improving side"')),
        M("M14", "statement (c): the two sides swapped (C1 better when the lower end is above 0, C2 better when the upper end is below 0)",
          ('    if hi < 0:\n        return "C1 is better than C2 (interval of C1 - C2 excludes 0)"', '    if lo > 0:\n        return "C1 is better than C2 (interval of C1 - C2 excludes 0)"'),
          ('    if lo > 0:\n        return "C2 is better than C1 (interval of C1 - C2 excludes 0)"', '    if hi < 0:\n        return "C2 is better than C1 (interval of C1 - C2 excludes 0)"')),
        M("M15", "paired difference reversed (b - a): point and interval", ('lo, hi = S.interval(st.rep_score(ja) - st.rep_score(jb))', 'lo, hi = S.interval(st.rep_score(jb) - st.rep_score(ja))'),
          ('out = {"diff": float(sa - sb), "lo": lo, "hi": hi, "per_sensor": {}}', 'out = {"diff": float(sb - sa), "lo": lo, "hi": hi, "per_sensor": {}}')),
        M("M15a", "paired difference: the interval reversed, the point not", ('lo, hi = S.interval(st.rep_score(ja) - st.rep_score(jb))', 'lo, hi = S.interval(st.rep_score(jb) - st.rep_score(ja))')),
        M("M15b", "paired difference: the point reversed, the interval not", ('out = {"diff": float(sa - sb), "lo": lo, "hi": hi, "per_sensor": {}}', 'out = {"diff": float(sb - sa), "lo": lo, "hi": hi, "per_sensor": {}}')),
        M("M15c", "per-sensor paired difference reversed", ('S.diff_median_ci(st.boot, M.ape[m, ja], M.ape[m, jb], st.ci[m])', 'S.diff_median_ci(st.boot, M.ape[m, jb], M.ape[m, ja], st.ci[m])')),
        M("M16", "B taken from the constant of eval.voldial_stats instead of the frozen file", ('B = int(iv["B"]) if B is None else int(B)', 'B = S.B_DEFAULT if B is None else int(B)')),
        M("M16b", "the seed taken from the constant of eval.voldial_stats instead of the frozen file", ('seed = int(iv["seed"])', 'seed = S.SEED')),
        M("M16c", "the seed of the draws (ArmStats) taken from the constant", ('self.boot = S.Boot(sorted(set(M.cat)), B=B, seed=seed)', 'self.boot = S.Boot(sorted(set(M.cat)), B=B, seed=S.SEED)')),
        M("M17", "percentile_reps: the upper neighbour rank is the lower one (lo + 1 -> lo): no interpolation", ('hi = np.minimum(lo + 1, np.maximum(tot - 1, 0))', 'hi = np.minimum(lo, np.maximum(tot - 1, 0))')),
        M("M18", "mean instead of median for the per-sensor median (point value)", ('("median_ape", S.median(a), st.rep_median(j, s))', '("median_ape", float(np.mean(a)), st.rep_median(j, s))')),
        M("M18b", "mean instead of median in the point score of a paired difference", ('sa = AGG([float(np.median(M.ape[M.sensor == s, ja])) for s in M.sensors()])', 'sa = AGG([float(np.mean(M.ape[M.sensor == s, ja])) for s in M.sensors()])')),
        M("M18c", "mean instead of median in the bootstrap replicates of the per-sensor median", ('self._med[(j, s)] = self.boot.median(self.M.ape[m, j], self.ci[m])', 'self._med[(j, s)] = self.boot.mean(self.M.ape[m, j], self.ci[m])')),
        M("M19", "the interval of the score uses the first sensor only", ('AGG_REPS(np.stack([self.rep_median(j, s) for s in self.M.sensors()]), axis=0)', 'AGG_REPS(np.stack([self.rep_median(j, s) for s in self.M.sensors()[:1]]), axis=0)')),
        M("M20", "the comparisons ignore their capture (every comparison whose arms exist is made in every capture)", ('for c in cmp_by_cap.get(capture, []):', 'for c in frozen.get("comparisons", []):')),
        # M21 (TEST rows pass without the frozen file) is not in this module: see SKIPPED
        M("M22", "the cluster is the pipeline item name instead of the category (CLUSTER_COL = 'name'; the chain names some SAM-mask items 'food')", ('CLUSTER_COL = "category"', 'CLUSTER_COL = "name"')),
        # ---- more: the loss rule and the counts
        M("M23", "the count of items dropped for a missing F7 volume is the number kept", ('info["n_dropped_missing_f7"] = int((~ok).sum())', 'info["n_dropped_missing_f7"] = int(ok.sum())')),
        M("M24", "the loss rule looks at the first F7 column only", ('    for c in need:\n', '    for c in need[:1]:\n')),
        M("M25", "the loss rule needs the F7 columns of every arm of the file, also at T2 and T6", ('need = f7_columns(arms)', 'need = f7_columns(frozen["arms"])')),
        M("M26", "the imputation count counts events (1 per arm term) instead of rows", ('counts.get(f"imputed_with_{fb}:{col}", 0) + int(bad.sum())', 'counts.get(f"imputed_with_{fb}:{col}", 0) + 1')),
        M("M27", "n_rows after the loss rule is the number before it", ('info["n_rows"] = int(len(fr))', 'info["n_rows"] = info["n_rows_before"]')),
        M("M28", "n_categories of the context counts scenes", ('info["n_categories"] = int(fr["category"].nunique())', 'info["n_categories"] = int(fr["scene"].nunique())')),
        M("M29", "n_items of the context counts scenes (one scene holds two items)", ('info["n_items"] = int(fr[["scene", "gt_id"]].drop_duplicates().shape[0])', 'info["n_items"] = int(fr["scene"].nunique())')),
        M("M30", "the population of 'all' is cut at the threshold of ge20 as well (the threshold is read from ge20)", ('thr = frozen["populations"][pop].get("min_true_vol_ml")', 'thr = frozen["populations"]["ge20"].get("min_true_vol_ml")')),
        M("M31", "the ge20 boundary is exclusive (> 20 instead of >= 20)", ('fr = fr[fr["true_vol_ml"].astype(float) >= float(thr)]', 'fr = fr[fr["true_vol_ml"].astype(float) > float(thr)]')),
        # ---- the statistics
        M("M32", "signed median taken from the APE (point and interval)", ('("signed_median", S.median(g), st.boot.median(g, ci))', '("signed_median", S.median(a), st.boot.median(a, ci))')),
        M("M33", "the interval of p90 is that of the median", ('percentile_reps(st.boot, a, ci, P_HIGH)', 'st.rep_median(j, s)')),
        M("M34", "mean APE: the point value is the median", ('("mean_ape", float(np.mean(a)), st.boot.mean(a, ci))', '("mean_ape", float(np.median(a)), st.boot.mean(a, ci))')),
        M("M35", "n per sensor counts all rows of the context", ('"n": int(m.sum())', '"n": int(len(m))')),
        M("M36", "n_scenes per sensor counts the scenes of both sensors", ('int(M.meta["scene"][m].nunique())', 'int(M.meta["scene"].nunique())')),
        M("M37", "n_categories per sensor counts the categories of both sensors", ('int(len(set(M.cat[m])))', 'int(len(set(M.cat)))')),
        M("M38", "the score of an arm is the mean of the two sensors' medians", ('score = AGG([per[s]["median_ape"] for s in per])', 'score = float(np.mean([per[s]["median_ape"] for s in per]))')),
        M("M39", "the interval of the score is the interval of the mean of the sensors' replicates", ('AGG_REPS = np.max', 'AGG_REPS = np.mean')),
        M("M40", "percentile_reps: the position uses the number of rows instead of rows - 1", ('pos = (q / 100.0) * np.maximum(tot - 1, 0)', 'pos = (q / 100.0) * tot')),
        M("M41", "percentile_reps: the weights of the two neighbours exchanged", ('r = xs[i_lo] * (1.0 - frac) + xs[i_hi] * frac', 'r = xs[i_lo] * frac + xs[i_hi] * (1.0 - frac)')),
        M("M42", "percentile_reps: a replicate without a row is not set to NaN", ('r[tot == 0] = np.nan', 'pass')),
        # ---- guards
        M("M43", "G1: |signed median| < limit instead of <= limit", ('abs(v) <= lim for v in signed_by_sensor.values()', 'abs(v) < lim for v in signed_by_sensor.values()')),
        M("M44", "G2: the reference median < 10 read as <= 10", ('if float(np.median(M.ape[m, ref_j])) < lowc and', 'if float(np.median(M.ape[m, ref_j])) <= lowc and')),
        M("M45", "G2: the arm median > 15 read as >= 15", ('float(np.median(M.ape[m, j])) > highc:', 'float(np.median(M.ape[m, j])) >= highc:')),
        M("M46", "G2: the reference arm is R1 instead of R0", ('M.stock_idx = M.name_idx.get("R0")', 'M.stock_idx = M.name_idx.get("R1")')),
        M("M47", "G2 is computed without a reference arm", ('"g2_violations": g2_violations(M, j, ref_j, guards)', '"g2_violations": g2_violations(M, j, None, guards)')),
        # ---- statements
        M("M48", "statement (b): 'holds' for an upper end <= 0 (the end at 0 counts as excluding 0)",
          ('    if hi < 0:\n        return "holds: the interval of the score difference excludes 0 on the improving side"', '    if hi <= 0:\n        return "holds: the interval of the score difference excludes 0 on the improving side"')),
        M("M49", "statement (b): worsening for a lower end >= 0",
          ('    if lo > 0:\n        return "does not hold: the interval excludes 0 on the worsening side"', '    if lo >= 0:\n        return "does not hold: the interval excludes 0 on the worsening side"')),
        M("M50", "statement (c): C1 better for an upper end <= 0",
          ('    if hi < 0:\n        return "C1 is better than C2 (interval of C1 - C2 excludes 0)"', '    if hi <= 0:\n        return "C1 is better than C2 (interval of C1 - C2 excludes 0)"')),
        M("M51", "statement (c): C2 better for a lower end >= 0",
          ('    if lo > 0:\n        return "C2 is better than C1 (interval of C1 - C2 excludes 0)"', '    if lo >= 0:\n        return "C2 is better than C1 (interval of C1 - C2 excludes 0)"')),
        M("M52", "statements (a) are made for the arm R0 instead of the arm of the frozen file", ('r = arms.get((masks, a["rung"], a["capture"], pop, a["arm"]))', 'r = arms.get((masks, a["rung"], a["capture"], pop, "R0"))')),
        M("M53", "statements (b): every mask source is primary", ('"primary": masks == b.get("primary_mask_source")', '"primary": True')),
        M("M54", "statements (c) look up the comparison with the arms in the other order", ("f\"{c['a']}-{c['b']}\"", "f\"{c['b']}-{c['a']}\"")),
        M("M55", "statements (a) are made for the population 'all' only", ('for pop in a["populations"]:', 'for pop in ("all",):')),
        # ---- the frozen file
        M("M56", "load_frozen accepts any floor", ('if float(e.get("floor_ml", SP.FLOOR_ML)) != SP.FLOOR_ML:', 'if False:')),
        M("M57", "load_frozen accepts a term without a column", ('if not isinstance(t.get("column"), str):', 'if False:')),
        M("M58", "load_frozen accepts a comparison of an arm that is not scored at its capture", ('or c["capture"] not in j["arms"][c[k]]["captures"]', '')),
        M("M59", "load_frozen accepts a file that is not frozen", ('j.get("frozen") is not True or ', '')),
        M("M60", "load_frozen accepts a weight outside [0, 1]", ('if not 0.0 <= w <= 1.0:', 'if False:')),
        M("M61", "load_frozen accepts an F7 column that is not the blend partner column", ('if a.get("f7") and a["f7"]["column"] != e["b"]["column"]:', 'if False:')),
        M("M62", "load_frozen accepts B below 1000 down to 100", ('if int(iv["B"]) < 1000:', 'if int(iv["B"]) < 100:')),
        M("M63", "load_frozen accepts unknown captures", ('if not caps or not set(caps) <= set(CAPTURES):', 'if not caps:')),
        M("M64", "load_frozen's sha256 is not that of the file", ('j["sha256"] = C.sha256_file(path)', 'j["sha256"] = "0" * 64')),
        M("M65", "load_frozen accepts an unknown estimator kind", ('raise FrozenError(f"arm {aid}: estimator kind {e.get(\'kind\')}")', 'pass')),
        M("M66", "FrozenError is not a ValueError", ('class FrozenError(ValueError):', 'class FrozenError(Exception):')),
        M("M67", "the captures of the scoring loop are T0 and T2 only", ('CAPTURES = ("T0", "T2", "T6")', 'CAPTURES = ("T0", "T2")')),
        # ---- inputs, the category check
        M("M68", "prepare_rows: gt_id stays a float", ('d["gt_id"] = d["gt_id"].astype(float).astype(int) if "gt_id" in d.columns', 'd["gt_id"] = d["gt_id"].astype(float) if "gt_id" in d.columns')),
        M("M69", "prepare_rows: the item id fallback is a float", ('else d["item_id"].astype(int)', 'else d["item_id"].astype(float)')),
        M("M70", "check_scene_categories: a scene that is not in the split file passes", ('    if unknown:\n', '    if False:\n')),
        M("M71", "check_scene_categories: a row whose category is not its scene's passes", ('    if len(bad):\n', '    if False:\n')),
        M("M72", "check_scene_categories: a scene of another split passes", ('    if wrong_split:\n', '    if False:\n')),
        M("M73", "check_scene_categories compares the row's name (not its category) with the scene's category", ('bad = d[(d["category"].astype(str) != want).to_numpy()]', 'bad = d[(d["name"].astype(str) != want).to_numpy()]')),
        M("M74", "check_scene_categories counts the rows whose category (not name) is food", ('int((d["name"].astype(str) == "food").sum()) if "name" in d.columns else None', 'int((d["category"].astype(str) == "food").sum()) if "name" in d.columns else None')),
        M("M75", "score_items does not run the category check even when it gets a split table", ('    if split_table is not None:', '    if False:')),
        M("M76", "load_split_table accepts a scene twice", ('if miss or t["scene_id"].duplicated().any():', 'if miss:')),
        M("M77", "load_split_table accepts a table without the needed columns", ('miss = [c for c in ("scene_id", "category", "split") if c not in t.columns]', 'miss = []')),
        # ---- score_items arguments and outputs
        M("M78", "score_items ignores its pops argument", ('pops = list(frozen["populations"]) if pops is None else list(pops)', 'pops = list(frozen["populations"])')),
        M("M79", "score_items never calls the progress callback", ('if progress:', 'if False:')),
        M("M80", "score_items does not return the sha256 of the frozen file", ('"frozen_sha256": frozen.get("sha256")', '"frozen_sha256": None')),
        # ---- the tables and the report
        M("M81", "arms_table drops the second sensor", ('        for s, p in r["per_sensor"].items():\n            rows.append(', '        for s, p in list(r["per_sensor"].items())[:1]:\n            rows.append(')),
        M("M82", "comparisons_table swaps the ends of the per-sensor interval", ('f"diff_{s}_lo": p["lo"], f"diff_{s}_hi": p["hi"]', 'f"diff_{s}_lo": p["hi"], f"diff_{s}_hi": p["lo"]')),
        M("M83", "to_markdown lists only the first arm of every context", ('        for r in arms[key]:', '        for r in arms[key][:1]:')),
        M("M84", "to_markdown does not list the empty contexts", ('    if ctx_empty:', '    if False:')),
        M("M85", "to_markdown marks a comparison whose interval excludes 0 only when both ends do (and)", ('star = "*" if (r["hi"] < 0 or r["lo"] > 0) else ""', 'star = "*" if (r["hi"] < 0 and r["lo"] > 0) else ""')),
        M("M86", "to_markdown prints signed numbers without their sign", ('return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"', 'return f"{x:.{nd}f}"')),
        M("M87", "to_markdown orders the contexts with the sam masks first", ('key=lambda k: (k[0] != "gt", k[1] != "B", k[3] != "all", k[2], k)', 'key=lambda k: (k[0] == "gt", k[1] != "B", k[3] != "all", k[2], k)')),
        M("M88", "to_markdown orders the populations with ge20 first", ('key=lambda k: (k[0] != "gt", k[1] != "B", k[3] != "all", k[2], k)', 'key=lambda k: (k[0] != "gt", k[1] != "B", k[3] == "all", k[2], k)')),
        # ---- more wiring and report text
        M("M89", "the replicates of the per-sensor median are cached without the sensor (both sensors get those of the first one asked)", ('if (j, s) not in self._med:', 'if (j,) not in self._med:'),
          ('self._med[(j, s)] = self.boot.median(', 'self._med[(j,)] = self.boot.median('), ('return self._med[(j, s)]', 'return self._med[(j,)]')),
        M("M90", "the point score of the second arm of a paired difference is computed from the first arm", ('sb = AGG([float(np.median(M.ape[M.sensor == s, jb])) for s in M.sensors()])', 'sb = AGG([float(np.median(M.ape[M.sensor == s, ja])) for s in M.sensors()])')),
        M("M91", "statement (a) gets the lower end of the interval of the score instead of the upper end", ('"verdict": statement_a(r["score"], r["score_hi"], sg, a)', '"verdict": statement_a(r["score"], r["score_lo"], sg, a)')),
        M("M92", "statement (b) gets the two ends of the interval exchanged", ('"verdict": statement_b(r["lo"], r["hi"])', '"verdict": statement_b(r["hi"], r["lo"])')),
        M("M93", "statement (c) gets the two ends of the interval exchanged", ('"verdict": statement_c(r["lo"], r["hi"])', '"verdict": statement_c(r["hi"], r["lo"])')),
        M("M94", "percentile_reps: the lower rank is the ceiling of the position", ('lo = np.floor(pos).astype(np.int64)', 'lo = np.ceil(pos).astype(np.int64)')),
        M("M95", "percentile_reps: the lower element is the first with cumulative count > rank (not >=)", ('i_lo = (cum >= (lo + 1)[:, None]).argmax(axis=1)', 'i_lo = (cum > (lo + 1)[:, None]).argmax(axis=1)')),
        M("M96", "percentile_reps: the interpolation weight is 1 - frac", ('frac = pos - lo', 'frac = 1.0 - (pos - lo)')),
        M("M97", "per_item: the signed error column holds the absolute error", ('**{f"sg_{aid}": float(M.sg[i, j]) for j, aid in enumerate(M.names)}', '**{f"sg_{aid}": float(M.ape[i, j]) for j, aid in enumerate(M.names)}')),
        M("M98", "score_items scores the first rung of every mask source only", ('for rung in ms["rungs"]:', 'for rung in ms["rungs"][:1]:')),
        M("M99", "the arm table reports the number of rows as the number of items", ('"n_items": info["n_items"], **row}', '"n_items": info["n_rows"], **row}')),
        M("M100", "an empty context carries no n_rows marker", ('res["contexts"].append({**key, "n_rows": 0})', 'res["contexts"].append({**key})')),
        M("M101", "every comparison is primary", ('"primary": bool(c.get("primary"))', '"primary": True')),
        M("M102", "the report says the score is the smaller of the two sensors' medians", ("score = the larger of the two sensors' median APE; every interval", "score = the smaller of the two sensors' median APE; every interval")),
        M("M103", "the report states the sign convention of the paired differences the wrong way round", ("negative = the first is better", "positive = the first is better")),
        M("M104", "the report prints the statement (b) difference as R0 - C1", ('C1 against the shipped gate, {s[\'masks\']} masks, population {s[\'pop\']}{\' (the primary statement)\' if s[\'primary\'] else \'\'}: C1 - R0 = ', 'C1 against the shipped gate, {s[\'masks\']} masks, population {s[\'pop\']}{\' (the primary statement)\' if s[\'primary\'] else \'\'}: R0 - C1 = ')),
    ]


SKIPPED = [{"id": "M21", "reason": "TEST rows pass without the frozen file: the gate is eval.voldial_score.load_items (and the allow rule of tools.voldial_test_run.load_rows), not a line of pipeline/eval/voldial_test.py; tests/test_voldial_test.py checks the gate "
                                   "(test_test_rows_are_read_only_with_the_frozen_file) but a mutant of that other module is out of this tool's reach"}]


# ------------------------------------------------------------------------------------------------------------------------------ the automatic mutants
DELETE = "<delete the statement>"
AUTO_SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "+": "-", "-": "+", "*": "/", "/": "*", "and": "or", "or": "and", "True": "False", "False": "True"}

# survivors of the automatic set that have no observable effect: (the source line stripped starts with, the token, which occurrence of that token on the line (0-based), its replacement) -> why
AUTO_EQUIVALENT = [
    ("pos = (q / 100.0) * np.maximum(tot - 1, 0)", "0", 0, "1", "percentile_reps: a replicate with one row has the same value whatever the position (its two neighbours are the same row, the weight is 0 or the row is clamped); one without a row is set to NaN afterwards"),
    ("hi = np.minimum(lo + 1, np.maximum(tot - 1, 0))", "-", 0, "+", "percentile_reps: the clamp of the upper neighbour to the last row binds only for a replicate with at most one row or for q = 100, where the interpolation weight is exactly 0 (a finite value times 0): equivalent for finite data and q < 100"),
    ("hi = np.minimum(lo + 1, np.maximum(tot - 1, 0))", "1", 1, "0", "percentile_reps: same clamp (tot - 0 instead of tot - 1): binds only where the weight of the upper neighbour is 0"),
    ("hi = np.minimum(lo + 1, np.maximum(tot - 1, 0))", "0", 0, "1", "percentile_reps: same clamp (at least 1 instead of at least 0): binds only where the weight of the upper neighbour is 0"),
    ("sa = AGG([float(np.median(M.ape[M.sensor == s, ja])) for s in M.sensors()])", "==", 0, "!=", "paired_scores: with exactly two sensors the larger (or smaller) of the two medians is the same whichever sensor's rows are taken first: AGG is symmetric"),
    ("sb = AGG([float(np.median(M.ape[M.sensor == s, jb])) for s in M.sensors()])", "==", 0, "!=", "paired_scores: with exactly two sensors the larger (or smaller) of the two medians is the same whichever sensor's rows are taken first: AGG is symmetric"),
    ('cfgs = [{"name": aid, "fam": "ARM", "var": aid, "d": None, "m": None, "w": None, "changes": 0,', "0", 0, "1", "the configuration dicts handed to FMatrix: `changes` is metadata that nothing in this module or in the scorer reads"),
    ('cfgs = [{"name": aid, "fam": "ARM", "var": aid, "d": None, "m": None, "w": None, "changes": 0,', "0.0", 0, "1.0", "the configuration dicts handed to FMatrix: `dist` is metadata that nothing in this module or in the scorer reads"),
    ("d = d.copy()", DELETE, 0, "pass", "prepare_rows: a defensive copy; eval.voldial_score.prepare already returns a copy, so nothing is shared with the caller's frame"),
    ('fr["category"] = fr[CLUSTER_COL].astype(str)', DELETE, 0, "pass", "with CLUSTER_COL = 'category' (the A7 setting) the line only casts the category to str, which eval.voldial_score.prepare has already done; "
                                                                      "the line is what makes the cluster column selectable, and CLUSTER_COL = 'scene' or 'name' (M5, M22) is caught"),
]


def _unique_block(src: str, lines: list[str], a: int, b: int, new_first: str) -> tuple[str, str] | None:
    """The source lines a..b (1-based, inclusive) replaced by `new_first`, extended with the following lines until the original text occurs exactly once in `src`; None when that is not possible within 6 lines."""
    k = 0
    while True:
        old_text, new_text = "".join(lines[a - 1:b + k]), new_first + "".join(lines[b:b + k])
        if src.count(old_text) == 1:
            return old_text, new_text
        if b + k >= len(lines) or k >= 6:
            return None
        k += 1


def auto_mutants(src: str) -> tuple[list[dict], dict]:
    """Token-level mutants of `src` and the deletion of every simple statement inside a function, as exact substitutions of the source lines (extended to a unique text).  Returns (mutants, counts)."""
    lines = src.splitlines(keepends=True)
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    out, counts, seen = [], {"candidates": 0, "not_compiling": 0, "not_unique": 0, "no_change": 0, "token_mutants": 0, "statement_deletions": 0}, {}

    def add(desc: str, a: int, b: int, new_first: str, token: str, nth: int, new: str) -> None:
        counts["candidates"] += 1
        blk = _unique_block(src, lines, a, b, new_first)
        if blk is None:
            counts["not_unique"] += 1
            return
        old_text, new_text = blk
        if old_text == new_text:
            counts["no_change"] += 1
            return
        try:
            compile(src.replace(old_text, new_text), "<auto>", "exec")
        except SyntaxError:
            counts["not_compiling"] += 1
            return
        out.append({"id": f"A{len(out) + 1:04d}", "description": desc, "subs": [{"old": old_text, "new": new_text}], "_line": lines[a - 1].strip(), "_token": token, "_nth": nth, "_new": new})

    for i, t in enumerate(toks):
        (r, c), (r2, c2) = t.start, t.end
        if r != r2:
            continue
        s, new = t.string, []
        prev = toks[i - 1].string if i else ""
        if t.type == tokenize.OP and s in AUTO_SWAP and not (s == "*" and prev in ("(", ",", "[")):
            new = [AUTO_SWAP[s]]
        elif t.type == tokenize.NAME and s in ("and", "or", "True", "False"):
            new = [AUTO_SWAP[s]]
        elif t.type == tokenize.NAME and s == "not":
            new = [""]
        elif t.type == tokenize.NAME and s == "is" and toks[i + 1].string != "not":
            new = ["is not"]
        elif t.type == tokenize.NUMBER:
            try:
                v = float(s) if any(ch in s for ch in ".eE") else int(s)
            except ValueError:
                continue
            new = ["0"] if (v == 1 and not isinstance(v, float)) else [repr(v + 1.0) if isinstance(v, float) else str(v + 1)]
        nth = seen.get((r, s), 0)
        seen[(r, s)] = nth + 1
        for n in new:
            n_before = len(out)
            add(f"line {r}: `{s}` -> `{n}` in `{lines[r - 1].strip()[:90]}`", r, r, lines[r - 1][:c] + n + lines[r - 1][c2:], s, nth, n)
            counts["token_mutants"] += len(out) - n_before
    leaf = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Expr, ast.Return, ast.Raise, ast.Delete)

    def walk(node, in_fn: bool):
        for ch in ast.iter_child_nodes(node):
            if in_fn and isinstance(ch, leaf) and not (isinstance(ch, ast.Expr) and isinstance(ch.value, ast.Constant) and isinstance(ch.value.value, str)):
                indent = lines[ch.lineno - 1][:len(lines[ch.lineno - 1]) - len(lines[ch.lineno - 1].lstrip())]
                repl = "return None" if isinstance(ch, ast.Return) else "pass"
                n_before = len(out)
                add(f"line {ch.lineno}: delete `{lines[ch.lineno - 1].strip()[:90]}`", ch.lineno, ch.end_lineno, indent + repl + "\n", DELETE, 0, repl)
                counts["statement_deletions"] += len(out) - n_before
            walk(ch, in_fn or isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)))
    walk(ast.parse(src), False)
    counts["mutants"] = len(out)
    return out, counts


def auto_reason(m: dict) -> str | None:
    for line, tok, nth, new, why in AUTO_EQUIVALENT:
        if m["_line"].startswith(line) and m["_token"] == tok and m["_nth"] == nth and m["_new"] == new:
            return why
    return None


# ------------------------------------------------------------------------------------------------------------------------------ applying and running
def apply(src: str, subs: list[dict]) -> str:
    """All substitutions at once, each snippet exactly once in the ORIGINAL text, no overlaps."""
    spans = []
    for s in subs:
        n = src.count(s["old"])
        if n != 1:
            raise MutantError(f"snippet occurs {n} times (needs exactly 1): {s['old']!r}")
        i = src.index(s["old"])
        spans.append((i, i + len(s["old"]), s["new"]))
    spans.sort()
    for (a0, a1, _), (b0, b1, _) in zip(spans, spans[1:]):
        if a1 > b0:
            raise MutantError("overlapping snippets")
    out, pos = [], 0
    for a, b, new in spans:
        out += [src[pos:a], new]
        pos = b
    out.append(src[pos:])
    return "".join(out)


def run_pytest(src_path: Path, log: Path | None) -> dict:
    env = {**os.environ, "PYTHONPATH": "pipeline:.", "VOLDIAL_TEST_SRC": str(src_path), "COLUMNS": "400", "PYTHONDONTWRITEBYTECODE": "1",
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}              # one BLAS thread per run: many runs in parallel do not fight for the cores
    cmd = [sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "--tb=short", "-rfE", str(TESTS.relative_to(REPO))]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True, timeout=TIMEOUT_S)
        code, out = p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        code, out = "timeout", ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) + f"\nTIMEOUT after {TIMEOUT_S} s"
    sec = round(time.time() - t0, 1)
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(out)
    first = next((ln for ln in out.splitlines() if re.match(r"^(FAILED|ERROR) ", ln)), None)
    test = re.match(r"^(?:FAILED|ERROR) (\S+)", first).group(1) if first else None
    summary = next((ln for ln in reversed(out.splitlines()) if re.search(r"\b(passed|failed|error|errors)\b", ln) and " in " in ln), "")
    return {"exit_code": code, "seconds": sec, "first_failing_test": test, "failure_line": (first or "")[:400], "summary": summary.strip("= ").strip()}


def one(m: dict, src: str, tmp: Path, log_dir: Path | None) -> dict:
    rec = {"id": m["id"], "description": m["description"], "snippets": m["subs"]}
    try:
        mutated = apply(src, m["subs"])
        if mutated == src:
            raise MutantError("the substitution does not change the text")
        compile(mutated, f"<mutant {m['id']}>", "exec")
    except (MutantError, SyntaxError) as e:
        return {**rec, "valid": False, "caught": False, "pytest_exit_code": None, "first_failing_test": None, "failure_line": "", "invalid_reason": f"{type(e).__name__}: {e}"}
    d = tmp / m["id"]
    d.mkdir(parents=True, exist_ok=True)
    path = d / "voldial_test.py"
    path.write_text(mutated)
    r = run_pytest(path, (log_dir / f"{m['id']}.log") if log_dir else None)
    code = r["exit_code"]
    valid = code in (0, 1)
    return {**rec, "valid": valid, "caught": code == 1, "pytest_exit_code": code, "first_failing_test": r["first_failing_test"], "failure_line": r["failure_line"], "seconds": r["seconds"],
            **({} if valid else {"invalid_reason": f"pytest exit code {code}: a collection / import error or a crash of the run, not a failing test"})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=REPO / "results" / "voldial" / "test" / "mutants.json")
    ap.add_argument("--jobs", type=int, default=min(16, os.cpu_count() or 1))
    ap.add_argument("--only", default=None, help="comma-separated mutant ids (hand-written or auto)")
    ap.add_argument("--no-auto", action="store_true", help="skip the generated mutants")
    ap.add_argument("--log-dir", type=Path, default=Path("/tmp/voldial_mutants"))
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    src = MODULE.read_text()
    ms = mutants()
    ids = [m["id"] for m in ms]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"duplicate mutant ids: {sorted({i for i in ids if ids.count(i) > 1})}")
    am, acounts = ([], {}) if a.no_auto else auto_mutants(src)
    if a.only:
        want = set(a.only.split(","))
        if want - set(ids) - {m["id"] for m in am}:
            raise SystemExit(f"unknown mutant ids: {sorted(want - set(ids) - {m['id'] for m in am})}")
        ms, am = [m for m in ms if m["id"] in want], [m for m in am if m["id"] in want]
    if a.list:
        for m in ms + am:
            print(m["id"], m["description"])
        return 0
    with tempfile.TemporaryDirectory(prefix="voldial_mutants_") as td:
        tmp = Path(td)
        base_dir = tmp / "baseline"
        base_dir.mkdir()
        base_src = base_dir / "voldial_test.py"
        shutil.copyfile(MODULE, base_src)                                                    # the unmutated module, through the same path as the mutants
        base = run_pytest(base_src, a.log_dir / "baseline.log")
        print(f"baseline: exit {base['exit_code']} in {base['seconds']} s: {base['summary']}", flush=True)
        if base["exit_code"] != 0:
            raise SystemExit(f"the unmutated module does not pass the tests (log: {a.log_dir / 'baseline.log'}): {base['failure_line']}")
        results, auto_results = [], []
        with cf.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            futs = {m["id"]: ex.submit(one, m, src, tmp, a.log_dir) for m in ms + am}
            for m in ms + am:
                r = futs[m["id"]].result()
                if m["id"].startswith("A") and "_line" in m:
                    why = auto_reason(m)
                    r = {**r, **({"equivalent": True, "equivalent_reason": why} if (why and not r["caught"] and r["valid"]) else {})}
                (auto_results if m in am else results).append(r)
                state = "CAUGHT  " if r["caught"] else ("INVALID " if not r["valid"] else ("EQUIVAL." if r.get("equivalent") else "SURVIVED"))
                print(f"{state} {r['id']:5s} {r.get('first_failing_test') or r.get('invalid_reason') or r.get('equivalent_reason') or ''}", flush=True)
    valid = [r for r in results if r["valid"]]
    avalid = [r for r in auto_results if r["valid"]]
    out = {"tool": "pipeline/tools/voldial_test_mutants.py", "module": str(MODULE.relative_to(REPO)), "module_sha256": hashlib.sha256(MODULE.read_bytes()).hexdigest(), "tests": str(TESTS.relative_to(REPO)),
           "tests_sha256": hashlib.sha256(TESTS.read_bytes()).hexdigest(), "pytest_command": "PYTHONPATH=pipeline:. VOLDIAL_TEST_SRC=<mutated copy> python3 -m pytest -x -q -p no:cacheprovider --tb=short -rfE pipeline/tests/test_voldial_test.py",
           "rule": "caught = pytest exit code 1; survived = exit code 0; invalid = any other exit code, a timeout, a mutant that does not compile or does not change the text",
           "versions": {"python": sys.version.split()[0], **{k: __import__(k).__version__ for k in ("numpy", "pandas", "pytest")}},
           "baseline": {k: base[k] for k in ("exit_code", "seconds", "summary")}, "mutants": results, "skipped": SKIPPED,
           "totals": {"mutants": len(results), "valid": len(valid), "invalid": len(results) - len(valid), "caught": sum(r["caught"] for r in valid), "survived": sum(not r["caught"] for r in valid),
                      "survivors": [r["id"] for r in valid if not r["caught"]], "invalid_ids": [r["id"] for r in results if not r["valid"]]}}
    if not a.no_auto:
        unexplained = [r["id"] for r in avalid if not r["caught"] and not r.get("equivalent")]
        out["auto"] = {"generator": "every comparison / boolean / arithmetic operator, True / False and number token of the module, one at a time, and the deletion of every simple statement inside a function (exact substitutions of the source lines, extended to a unique text)",
                       "counts": acounts, "mutants": auto_results,
                       "totals": {"mutants": len(auto_results), "valid": len(avalid), "invalid": len(auto_results) - len(avalid), "caught": sum(r["caught"] for r in avalid), "survived": sum(not r["caught"] for r in avalid),
                                  "survived_equivalent": sum(1 for r in avalid if not r["caught"] and r.get("equivalent")), "survived_unexplained": unexplained,
                                  "invalid_ids": [r["id"] for r in auto_results if not r["valid"]]}}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["totals"]))
    if not a.no_auto:
        print(json.dumps({"auto_" + k: v for k, v in out["auto"]["totals"].items()}))
    bad = out["totals"]["survivors"] or out["totals"]["invalid_ids"] or (not a.no_auto and (out["auto"]["totals"]["survived_unexplained"] or out["auto"]["totals"]["invalid_ids"]))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
