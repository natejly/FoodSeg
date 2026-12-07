"""thinprior_mutants: hand-made mutants of pipeline/eval/thinprior.py (full-plates stage 4A, track MAIN/fullplates), each a one-line change of the module that pipeline/tests/test_thinprior.py must kill.

    PYTHONPATH=pipeline:. python3 -m tools.thinprior_mutants [--target prior|doc] [--out results/fullplates/thin/mutants_prior.json] [--only ID,ID] [--check] [--timeout S]

Target `prior` (default) is pipeline/eval/thinprior.py against pipeline/tests/test_thinprior.py (record results/fullplates/thin/mutants_prior.json); target `doc` is pipeline/tools/thinprior_doc.py (the
generator of section 1 of docs/FULL_PLATES_THIN.md, with the judgement of expectations (a) and (b)) against pipeline/tests/test_thinprior_doc.py (record results/fullplates/thin/mutants_doc.json).

A copy of `pipeline/` is made in a temporary directory ONCE (the working tree is never touched; `results/` and `docs/` are linked read-only in spirit: the tests only read them); for every mutant ONE exact source
replacement is applied to the copy of the module (the old text must occur exactly once unless an occurrence number is given), the test file is run on the copy (`pytest -x`, no bytecode written) and the module is restored.
A mutant is CAUGHT when pytest ends with test failures (exit code 1) and names a failing test; a mutant that makes the module unimportable (a collection error) is INVALID and counts as not caught; the unmutated
copy must pass first.  `--check` only verifies that every old text occurs.  The result file lists every mutant, whether it was caught and the first failing test; exit code 0 iff every mutant is caught.
The counts are reported as they are.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from tools.ptv_mutants import apply, fp, run_pytest
from tools.s3deasy_mutants import REPO, Mutant

SRC = "pipeline/eval/thinprior.py"
TESTS = ["pipeline/tests/test_thinprior.py"]
EXPLICIT_NTH: set[str] = set()


DOC_SRC = "pipeline/tools/thinprior_doc.py"
DOC_TESTS = ["pipeline/tests/test_thinprior_doc.py"]


def M(mid: str, desc: str, old: str, new: str, nth: int | None = None, doc: bool = False) -> Mutant:
    if nth is not None:
        EXPLICIT_NTH.add(mid)
    return Mutant(mid, desc, DOC_SRC if doc else SRC, old, new, list(DOC_TESTS if doc else TESTS), nth or 1)


BUDGET_LINE = "if stage_total + spent < stage_cap and project_total + spent < project_cap:"
CONF_LINE = 'who = ",".join(t for t, x in pair if (x["confidence"] if x["confidence"] is not None else 0.0) < CONFIDENCE_MIN)'

MUTANTS = [
    # ---- the class rule (0.2) and the amendment A1
    M("class_one_model_suffices", "a per-model condition fails the name only when BOTH models fail it", '            return f"{code}({who})"', '            return f"{code}({who})" if "," in who else ""'),
    M("thickness_limit_exclusive", "8 mm is outside the class", 'x["thk_typ"] > THICKNESS_MAX_MM', 'x["thk_typ"] >= THICKNESS_MAX_MM'),
    M("thickness_limit_8_5", "the limit is 8.5 mm", "THICKNESS_MAX_MM = 8.0 ", "THICKNESS_MAX_MM = 8.5 "),
    M("ratio_limit_inclusive", "a factor of exactly 2 is inside the class", "if not hi < RATIO_BELOW * lo:", "if not hi <= RATIO_BELOW * lo:"),
    M("ratio_factor_3", "the two typical thicknesses may differ by a factor below 3", "RATIO_BELOW = 2.0 ", "RATIO_BELOW = 3.0 "),
    M("ratio_on_low_thickness", "the factor is taken on the low thickness", 'lo, hi = sorted((a["thk_typ"], b["thk_typ"]))', 'lo, hi = sorted((a["thk_low"], b["thk_low"]))'),
    M("arithmetic_mean", "t, H, L are arithmetic means", "return math.sqrt(x * y)", "return (x + y) / 2"),
    M("t_from_high_not_typical", "t is the geometric mean of the high thicknesses", 'return gmean2(a["thk_typ"], b["thk_typ"]), ', 'return gmean2(a["thk_high"], b["thk_high"]), '),
    M("height_and_length_swapped", "H and L are swapped", 'gmean2(a["height_mm"], b["height_mm"]), gmean2(a["dim_mm"], b["dim_mm"])', 'gmean2(a["dim_mm"], b["dim_mm"]), gmean2(a["height_mm"], b["height_mm"])'),
    M("air_under_unknown_accepted", "an air_under that is missing or not a boolean passes", '("air_under_not_true", lambda x: x["air_under"] is not True)', '("air_under_not_true", lambda x: x["air_under"] is False)'),
    M("only_typical_thickness_required", "a missing length or height does not matter", 'NUMERIC = ("thk_typ", "dim_mm", "height_mm") ', 'NUMERIC = ("thk_typ",) '),
    M("zero_counts_as_a_usable_number", "a thickness, length or height of 0 is a given field", "return x is not None and x > 0", "return x is not None and x >= 0"),
    M("bool_counts_as_a_number", "true is a number (1.0)", "if isinstance(x, bool) or not isinstance(x, (int, float)):", "if not isinstance(x, (int, float)):"),
    M("string_numbers_accepted", "a number written as a string counts", "if isinstance(x, bool) or not isinstance(x, (int, float)):", "if isinstance(x, bool) or not isinstance(x, (int, float, str)):"),
    M("unparsable_check_dropped", "an unparsable answer is not named as such in the reason", '("unparsable", lambda x: x["parse"] == "unparsable"),', '("unparsable", lambda x: False),'),
    M("confidence_limit_exclusive", "a confidence of exactly 0.8 is not enough", "else 0.0) < CONFIDENCE_MIN)", "else 0.0) <= CONFIDENCE_MIN)"),
    M("confidence_of_one_model_only", "only J1's confidence is looked at", 'for t, x in pair if (x["confidence"] if', 'for t, x in pair[:1] if (x["confidence"] if'),
    M("confidence_missing_counts_as_one", "a missing confidence counts as 1", "else 0.0) < CONFIDENCE_MIN)", "else 1.0) < CONFIDENCE_MIN)"),
    M("confidence_threshold_0_7", "the threshold is 0.7", "CONFIDENCE_MIN = 0.8 ", "CONFIDENCE_MIN = 0.7 "),
    M("in_S_any_requires_confidence", "the class without the confidence condition is not computed", "why_any, why_s = first_failure(a, b, False), first_failure(a, b, True)",
      "why_any, why_s = first_failure(a, b, True), first_failure(a, b, True)"),
    M("in_S_without_the_amendment", "the confidence condition is not applied to S", "why_any, why_s = first_failure(a, b, False), first_failure(a, b, True)",
      "why_any, why_s = first_failure(a, b, False), first_failure(a, b, False)"),
    # ---- the repeat and the unparsable answers
    M("no_repeat", "an unparsable answer is not repeated", "        for attempt in (1, 2):", "        for attempt in (1,):", nth=1),
    M("two_repeats", "a second repeat is made", "        for attempt in (1, 2):", "        for attempt in (1, 2, 3):", nth=1),
    M("repeat_served_from_the_cache", "the repeat has the cache key of the answer it repeats", 'self.name = self.NAME if attempt == 1 else f"{self.NAME}-repeat{attempt - 1}"', "self.name = self.NAME"),
    M("unparsable_counts_as_sheet_true", "an answer that cannot be parsed counts as sheet true", "UNPARSABLE = dict(sheet=False,", "UNPARSABLE = dict(sheet=True,"),
    M("unparsable_not_flagged", "no flag on a name whose answers cannot be parsed", 'return dict(UNPARSABLE, parse="unparsable")', 'return dict(UNPARSABLE, parse="ok")'),
    M("repeat_answer_ignored", "the answer of the repeat is not read", "second = parse_answer(raws[1])", "second = None"),
    M("repeat_after_a_good_answer_accepted", "a repeat next to a parsed first answer is accepted", "        if len(raws) != 1:", "        if False:"),
    M("missing_repeat_accepted", "an unparsed first answer without a repeat is accepted", "    if len(raws) < 2:", "    if False:"),
    # ---- the request
    M("only_one_judge_asked", "J2 is never asked", "return [(n, j) for n in names for j in JUDGES if self.peek(n, j) is None]", "return [(n, j) for n in names for j in list(JUDGES)[:1] if self.peek(n, j) is None]"),
    M("judges_swapped", "J1 and J2 have each other's model", 'JUDGES = {"J1": "gpt-6-luna", "J2": "gpt-6.2-sol"}', 'JUDGES = {"J1": "gpt-6.2-sol", "J2": "gpt-6-luna"}'),
    M("request_body_carries_a_path", "the request body carries a path", 'req["text"] = {"format": dict(RESPONSE_FORMAT)}', 'req["text"] = {"format": dict(RESPONSE_FORMAT)}; req["metadata"] = {"source": str(REPO)}'),
    M("temperature_sent", "a temperature of 0 is sent", "TEMPERATURE = None ", "TEMPERATURE = 0 "),
    M("empty_instructions_sent", "an empty instructions field is sent", '            req.pop("instructions", None)', "            pass"),
    M("name_missing_from_the_prompt", "the prompt is sent without the name", 'return PROMPT.replace("{name}", name, 1)', "return PROMPT"),
    M("effort_medium", "the reasoning effort is medium", 'EFFORT = "low" ', 'EFFORT = "medium" '),
    M("reasoning_blob_requested", "encrypted reasoning is requested", '        req.pop("include", None)', "        pass"),
    M("max_output_tokens_changed", "the output limit is 5000", "MAX_OUTPUT_TOKENS = 6000 ", "MAX_OUTPUT_TOKENS = 5000 "),
    M("cache_ignored", "every request goes out even when its answer is cached", 'return self._client(judge, attempt, False).chat("", [], msgs, None, MAX_OUTPUT_TOKENS, tag=tag)', 'raise L.CacheMiss("skipped")'),
    M("substituted_model_accepted", "an answer from another model id is accepted", 'if not str(resp.get("model") or "").startswith(JUDGES[judge]):', "if False:"),
    M("error_text_not_scrubbed", "the exception text is not scrubbed of the key", 'raise ApiError(NJ.scrub(f"{type(e).__name__}: {e}", self.api_key)) from None', 'raise ApiError(f"{type(e).__name__}: {e}") from None'),
    # ---- money
    M("cap_not_applied_to_a_batch", "the batch is not trimmed to the caps", "k = budget(stage, proj, [self.per_call_usd(j) for _, j in batch], self.stage_cap, self.project_cap)", "k = len(batch)"),
    M("cap_not_applied_to_a_call", "a single call is not checked against the caps", "if budget(self.stage_total(), self.project_total(), [self.per_call_usd(judge)], self.stage_cap, self.project_cap) < 1:", "if False:"),
    M("budget_stage_cap_inclusive", "a total that reaches the stage cap is allowed", BUDGET_LINE, "if stage_total + spent <= stage_cap and project_total + spent < project_cap:"),
    M("budget_project_cap_inclusive", "a total that reaches the project stop is allowed", BUDGET_LINE, "if stage_total + spent < stage_cap and project_total + spent <= project_cap:"),
    M("budget_without_project_cap", "the project stop is not applied", BUDGET_LINE, "if stage_total + spent < stage_cap:"),
    M("budget_without_stage_cap", "the stage cap is not applied", BUDGET_LINE, "if project_total + spent < project_cap:"),
    M("project_total_is_this_stage_only", "the other ledgers are not counted", 'return project_report(self.ledger_root, extra=[self.ledger_path])["total_usd"]', "return L.ledger_total(self.ledger_path)"),
    M("stage_cap_3_usd", "the stage cap is 3 USD", "STAGE_CAP_USD = 2.00 ", "STAGE_CAP_USD = 3.00 "),
    M("project_stop_75_usd", "the project stop is 75 USD", "PROJECT_STOP_USD = 70.0 ", "PROJECT_STOP_USD = 75.0 "),
    M("ledger_glob_misses_nested_directories", "the ledgers two levels down are not found", 'LEDGER_GLOBS = ("*/llm_cache/ledger.jsonl", "*/*/llm_cache/ledger.jsonl")', 'LEDGER_GLOBS = ("*/llm_cache/ledger.jsonl",)'),
    M("measured_mean_after_one_call", "one measured call replaces the worst case", "if len(usd) >= MIN_MEASURED:", "if len(usd) >= 1:"),
    M("safety_factor_1", "no safety factor on the measured mean", "SAFETY = 1.5", "SAFETY = 1.0"),
    # ---- the run
    M("first_batch_is_a_whole_batch", "the first batch is not one name", "batch = todo[:len(JUDGES) if first else batch_names * len(JUDGES)]", "batch = todo[:batch_names * len(JUDGES)]"),
    M("status_403_not_a_hard_stop", "a 403 does not stop the run", "HARD_STATUSES = (400, 401, 403, 404, 422)", "HARD_STATUSES = (400, 401, 404, 422)"),
    M("status_400_not_a_hard_stop", "a 400 (refused model or parameter) does not stop the run", "HARD_STATUSES = (400, 401, 403, 404, 422)", "HARD_STATUSES = (401, 403, 404, 422)"),
    M("breaker_dropped", "a batch in which every call fails does not stop the run", 'if bad == len(batch) and len(batch) >= BREAKER_MIN and not s["stopped"]:', "if False:"),
    M("first_batch_failure_not_a_stop", "a failure in the first batch does not stop the run", 'if first and bad and not s["stopped"]:', "if False:"),
    M("finished_pairs_asked_again", "every pair is pending, finished or not", "if self.peek(n, j) is None]", "if True]"),
    # ---- the names stage
    M("name_not_stripped", "surrounding white space is kept", 'v = row[idx].strip() if len(row) > idx else ""', 'v = row[idx] if len(row) > idx else ""'),
    M("name_lowercased", "names are lower-cased", 'v = row[idx].strip() if len(row) > idx else ""', 'v = row[idx].strip().lower() if len(row) > idx else ""'),
    M("wrong_column_read", "the cell next to the name column is read", "idx = hits[0]", "idx = hits[0] + 1"),
    M("sources_overwritten", "a name of both sources keeps only the last source", "where.setdefault(v, set()).add(src)", "where[v] = {src}"),
    M("sources_order_swapped", "the sources are listed chain|truth", 'SOURCE_ORDER = ("truth", "chain")', 'SOURCE_ORDER = ("chain", "truth")'),
    M("names_not_sorted", "the names are in the order of first appearance", "for n, srcs in sorted(where.items())]", "for n, srcs in where.items()]"),
    # ---- the table, the answers file, the check
    M("check_always_ok", "table --check always passes", "ok = have == data and meta_sha == sha", "ok = True"),
    M("check_ignores_the_meta", "table --check does not compare the sha256 of the meta", "ok = have == data and meta_sha == sha", "ok = have == data"),
    M("check_ignores_the_table_file", "table --check does not compare the committed table", "ok = have == data and meta_sha == sha", "ok = meta_sha == sha"),
    M("cell_precision_3_digits", "numbers are written with 3 significant digits", 'return format(v, ".9g")', 'return format(v, ".3g")'),
    M("foreign_answers_ignored", "answers of names that are not in the list are ignored", "    if extra:", "    if False:"),
    M("attempt_gap_accepted", "attempts 1 and 3 without 2 are accepted", "if sorted(got) != list(range(1, len(got) + 1)):", "if False:"),
    M("unknown_judge_or_model_accepted", "an answers record of another model is accepted", 'if r["judge"] not in JUDGES or r["model"] != JUDGES[r["judge"]]:', "if False:"),
    M("duplicate_answer_accepted", "an attempt that occurs twice is accepted", 'if r["attempt"] in slot:', "if False:"),
    M("extra_fields_accepted", "an answers record with another field is accepted", 'if set(r) != {"name", "judge", "model", "attempt", "raw"}:', "if False:"),
    M("frozen_table_overwritten", "a table that differs from the rebuilt one is overwritten", "if out.exists() and out.read_bytes() != data and not a.force:", "if False:"),
    M("frozen_meta_overwritten", "the meta of an identical table is rewritten", 'if meta_path.exists() and json.loads(meta_path.read_text()).get("table_sha256") == sha and not a.force:', "if False:"),
    # ---- prior_for
    M("prior_for_ignores_the_table", "prior_for asks again for a name of the table", "    if name in table:", "    if False:"),
    M("prior_for_name_not_stripped", "prior_for does not strip surrounding white space", "    name = name.strip()", "    name = name"),
    M("prior_for_origin_always_live", "a cached answer is reported as live", 'origin="live" if live else "cache"', 'origin="live"'),
]


def D(mid: str, desc: str, old: str, new: str, nth: int | None = None) -> Mutant:
    return M(mid, desc, old, new, nth, doc=True)


DOC_MUTANTS = [
    D("a_accepts_other_truth_names", "(a) holds when tortilla chips is in S even if another truth name is too", 'return s_truth == [TC] and not rows.get("bell pepper", {}).get("in_S", False), s_truth',
      'return TC in s_truth and not rows.get("bell pepper", {}).get("in_S", False), s_truth'),
    D("a_ignores_bell_pepper", "(a) does not ask that bell pepper is outside S", 'return s_truth == [TC] and not rows.get("bell pepper", {}).get("in_S", False), s_truth', "return s_truth == [TC], s_truth"),
    D("a_counts_chain_only_names", "(a) is judged on the chain's names too", 's_truth = sorted(n for n, r in rows.items() if "truth" in r["sources"].split("|") and r["in_S"])',
      "s_truth = sorted(n for n, r in rows.items() if r[\"in_S\"])"),
    D("b_low_end_exclusive", "(b): 1.2 mm is outside the range", "TC_RANGE[0] <= x <= TC_RANGE[1]", "TC_RANGE[0] < x <= TC_RANGE[1]"),
    D("b_high_end_exclusive", "(b): 2.5 mm is outside the range", "TC_RANGE[0] <= x <= TC_RANGE[1]", "TC_RANGE[0] <= x < TC_RANGE[1]"),
    D("b_one_model_is_enough", "(b) holds when one model is in the range", "return all(x is not None and TC_RANGE[0] <= x <= TC_RANGE[1] for x in typ), typ", "return any(x is not None and TC_RANGE[0] <= x <= TC_RANGE[1] for x in typ), typ"),
    D("b_range_from_1_0", "(b): the range starts at 1.0 mm", "TC_RANGE = (1.2, 2.5) ", "TC_RANGE = (1.0, 2.5) "),
    D("a_label_inverted", "the word for (a) is swapped", "**(a) {'HELD' if a_ok else 'FAILED'}.**", "**(a) {'FAILED' if a_ok else 'HELD'}.**"),
    D("b_label_inverted", "the word for (b) is swapped", "**(b) {'HELD' if b_ok else 'FAILED'}.**", "**(b) {'FAILED' if b_ok else 'HELD'}.**"),
    D("check_does_not_look_at_section_0", "--check does not compare the planner's part", "    if why is not None:", "    if False:"),
    D("write_over_an_existing_section", "--write appends to any document", "    if len(b) != PLANNER_BYTES or planner_problem(b) is not None:", "    if False:"),
    D("write_over_a_longer_document", "--write accepts a document that is longer than the planner's part (section 1 exists already)", "    if len(b) != PLANNER_BYTES or planner_problem(b) is not None:", "    if planner_problem(b) is not None:"),
    D("write_over_an_edited_planner_part", "--write accepts an edited planner's part of the right length", "    if len(b) != PLANNER_BYTES or planner_problem(b) is not None:", "    if len(b) != PLANNER_BYTES:"),
    D("check_compares_nothing_of_section_1", "--check does not compare section 1", "    if have != want:", "    if False:"),
    D("section_1_runs_to_the_end_of_the_document", "section 1 is taken to run to the end of the document, whatever follows it", '    return rest if i < 0 else rest[:i]', '    return rest'),
    D("section_1_ends_one_byte_late", "section 1 is taken to end one byte after the line feed before the heading of section 2", '    return rest if i < 0 else rest[:i]', '    return rest if i < 0 else rest[:i + 1]'),
    D("section_2_heading_not_found", "no heading of section 2 is looked for", '    i = rest.find(b"\\n## 2. ")', '    i = -1'),
    D("planner_pin_ignores_the_hash", "the planner's files are not compared with their sha256", "        if hashlib.sha256(b[pos:pos + n]).hexdigest() != sha:", "        if False:"),
    D("planner_pin_skips_the_last_file", "the last of the planner's files is not compared", "    for name, n, sha in PLANNER_PARTS:", "    for name, n, sha in PLANNER_PARTS[:-1]:"),
    D("planner_pin_does_not_advance", "every pin is compared with the start of the document", "        pos += n", "        pos += 0"),
    D("planner_bytes_without_the_last_file", "section 1 is taken to start inside the last of the planner's files", "PLANNER_BYTES = sum(n for _, n, _ in PLANNER_PARTS)", "PLANNER_BYTES = sum(n for _, n, _ in PLANNER_PARTS[:-1])"),
    D("ok_message_hides_the_pins", "the OK message of --check does not name the files and their sha256", 'pins = "; ".join(f"{name} {n} bytes sha256 {sha}" for name, n, sha in PLANNER_PARTS)', 'pins = ""'),
    D("meta_counts_not_compared", "the counts of the meta are not compared with the table's", 'if json.loads(json.dumps(counts)) != meta["counts"]:', "if False:"),
    D("confidence_only_list_holds_all_of_S_any", "the list of names in S_any but not in S holds all of S_any", 'any_not_s = sorted((r for r in lst if r["in_S_any"] and not r["in_S"]), key=lambda r: r["name"])',
      'any_not_s = sorted((r for r in lst if r["in_S_any"]), key=lambda r: r["name"])'),
    D("disagreement_needs_both", "a name is listed only when the models disagree on sheet AND on air_under", 'if r["j1_sheet"] != r["j2_sheet"] or r["j1_air_under"] != r["j2_air_under"]), key=lambda r: r["name"])',
      'if r["j1_sheet"] != r["j2_sheet"] and r["j1_air_under"] != r["j2_air_under"]), key=lambda r: r["name"])'),
    D("rebuild_not_compared", "the section claims the table was rebuilt identically without comparing", 'identical = rebuilt == (thin / "prior_table.csv").read_bytes() and hashlib.sha256(rebuilt).hexdigest() == meta["table_sha256"]', "identical = True"),
    D("confidence_columns_swapped", "the two confidences are swapped in the list of 1.4", 'g(r["j1_confidence"]), g(r["j2_confidence"]), r["reason"],', 'g(r["j2_confidence"]), g(r["j1_confidence"]), r["reason"],'),
    D("worker_log_not_quoted", "the worker log is not in the section", 'L += ["    " + ln for ln in log_lines]', "L += []"),
    D("look_before_freeze_not_said", "a first look before the freeze is called 'after'", 'before_after = "after" if lf["look"] > lf["freeze"] else "BEFORE"', 'before_after = "after" if lf["look"] < lf["freeze"] else "BEFORE"'),
    D("log_clock_is_utc_minus_5", "the ledger's UTC is converted to the log's clock with the wrong offset", "CST = timezone(timedelta(hours=-6))", "CST = timezone(timedelta(hours=-5))"),
    D("both_sheet_list_includes_S_any", "the list of names with both models sheet true holds the names of in_S_any too", 'both_sheet = sorted((r for r in lst if r["j1_sheet"] and r["j2_sheet"] and not r["in_S_any"]), key=lambda r: r["name"])',
      'both_sheet = sorted((r for r in lst if r["j1_sheet"] and r["j2_sheet"]), key=lambda r: r["name"])'),
    D("tortilla_chips_row_hides_the_reason", "the row of tortilla chips is stated without its failing condition", 'first failing condition " + tcr["reason"]', 'first failing condition "'),
    D("geometric_values_from_the_wrong_columns", "t, H, L of the list of S are read from the any-columns' neighbours", 'g(r["t_mm"]), g(r["H_mm"]), g(r["L_mm"])] for r in in_s]))', 'g(r["t_mm"]), g(r["L_mm"]), g(r["H_mm"])] for r in in_s]))'),
]

TARGETS = {"prior": (SRC, TESTS, MUTANTS, "results/fullplates/thin/mutants_prior.json"), "doc": (DOC_SRC, DOC_TESTS, DOC_MUTANTS, "results/fullplates/thin/mutants_doc.json")}


def copy_tree(dst: Path) -> None:
    import shutil
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    os.symlink(REPO / "docs", dst / "docs")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--target", choices=sorted(TARGETS), default="prior")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the module")
    ap.add_argument("--timeout", type=int, default=600)
    a = ap.parse_args(argv)
    SRC_, TESTS_, MUT_, out_default = TARGETS[a.target]
    a.out = a.out or REPO / out_default
    todo = [m for m in MUT_ if not a.only or m.id in a.only.split(",")]
    ids = [m.id for m in MUT_]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate mutant ids")
    src = REPO / SRC_
    text = src.read_text()
    for m in MUT_:
        apply(text, m)
        if m.new == m.old:
            raise SystemExit(f"mutant {m.id} changes nothing")
        if m.id not in EXPLICIT_NTH and text.count(m.old) != 1:
            raise SystemExit(f"mutant {m.id}: the old text occurs {text.count(m.old)} times in {SRC_}; give an occurrence number or a longer text")
        if "\n" in m.old or "\n" in m.new:
            raise SystemExit(f"mutant {m.id} is not a one-line change")
    if a.check:
        print(f"{len(todo)} of {len(MUT_)} mutants: every old text occurs once (or at the named occurrence) and every change is one line")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="thin_mut_"))
    results = []
    try:
        copy_tree(tmp)
        target = tmp / SRC_
        rc, tail, _ = run_pytest(tmp, TESTS_, a.timeout)
        base = {"rc": rc, "tail": tail}
        if rc != 0:
            print("the unmutated copy fails its tests: no mutant can be decided\n" + tail, file=sys.stderr)
            return 3
        for m in todo:
            t0 = time.time()
            target.write_text(apply(text, m))
            try:
                rc, tail, first = run_pytest(tmp, TESTS_, a.timeout)
            except subprocess.TimeoutExpired:
                rc, tail, first = None, f"TIMEOUT after {a.timeout} s", None
            finally:
                target.write_text(text)
            r = {"id": m.id, "desc": m.desc, "old": m.old, "new": m.new, "rc": rc, "caught": (True if (rc == 1 and first) else None if rc is None else False), "invalid": rc == 2, "first_failure": first,
                 "seconds": round(time.time() - t0, 1)}
            results.append(r)
            print(f"{'CAUGHT' if r['caught'] else 'MISSED' if r['caught'] is False else 'UNDECIDED'} {m.id}" + (f"  <- {first}" if first else ""), flush=True)
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)
    out = {"module": SRC_, "module_sha256": fp(src), "tests": TESTS_, "tests_sha256": fp(REPO / TESTS_[0]), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
