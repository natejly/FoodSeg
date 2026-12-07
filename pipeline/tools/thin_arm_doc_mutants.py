"""thin_arm_doc_mutants: deliberate defects (mutants) of pipeline/tools/thin_arm_doc.py (the generator and checker of the blocks of docs/FULL_PLATES_THIN.md from section 3 onward, full-plates stage 4B,
track MAIN/fullplates), each a one-line change that pipeline/tests/test_thin_arm_doc.py must catch.

    PYTHONPATH=pipeline:. python3 -m tools.thin_arm_doc_mutants [--out results/fullplates/thin/mutants_arm_doc.json] [--only ID,ID] [--check] [--timeout S]

A copy of `pipeline/` is made in a temporary directory ONCE (the working tree is never touched; `results/` and `docs/` are linked, so the data tests read the committed files and the committed document);
for every mutant ONE exact source replacement is applied to the copy of the tool (the old text must occur exactly once unless an occurrence number is given), the tests are run on the copy (`pytest -x`,
no bytecode written) and the tool is restored.  A mutant is CAUGHT when pytest ends with test failures (exit code 1) and names a failing test; a mutant that makes the tool unimportable is INVALID and
counts as not caught; the unmutated copy must pass first.  The test that compares the mutation record with the committed tool is deselected here (it would fail for every mutant).  `--check` only verifies
that every old text occurs.  The result file lists every mutant, whether it was caught and the first failing test; exit code 0 iff every mutant is caught.  A mutant that survives is reported as it is and
is a missing test.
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

SRC = "pipeline/tools/thin_arm_doc.py"
TESTFILE = "pipeline/tests/test_thin_arm_doc.py"
DESELECT = "--deselect=pipeline/tests/test_thin_arm_doc.py::test_data_the_mutation_record_of_this_tool_names_the_committed_tool_and_every_mutant_was_caught"
TESTS = [TESTFILE, DESELECT]
EXPLICIT_NTH: set[str] = set()


def M(mid: str, desc: str, old: str, new: str, nth: int | None = None) -> Mutant:
    if nth is not None:
        EXPLICIT_NTH.add(mid)
    return Mutant(mid, desc, SRC, old, new, list(TESTS), nth or 1)


MUTANTS = [
    # ---- formatting helpers
    M("num_one_more_decimal", "numbers are printed with one decimal more", 'return "-" if v is None else f"{v:.{nd}f}"', 'return "-" if v is None else f"{v:.{nd + 1}f}"'),
    M("snum_without_sign", "a signed number loses its plus sign", 'return "-" if v is None else f"{v:+.{nd}f}"', 'return "-" if v is None else f"{v:.{nd}f}"'),
    M("ints_truncates", "an integer is truncated, not rounded", "return \"-\" if v is None else str(int(round(v)))", "return \"-\" if v is None else str(int(v))"),
    M("pct_not_multiplied", "a share is printed as a fraction with a percent sign", 'return "-" if v is None else f"{100.0 * v:.{nd}f} %"', 'return "-" if v is None else f"{v:.{nd}f} %"'),
    M("arrow_reversed", "before and after swapped", 'return f"{num(a, nd)} -> {num(b, nd)}"', 'return f"{num(b, nd)} -> {num(a, nd)}"'),
    M("ci_bounds_swapped", "the lower and the upper end of an interval swapped", 'return f"{fmt(est, nd)} [{fmt(lo, nd)}, {fmt(hi, nd)}]"', 'return f"{fmt(est, nd)} [{fmt(hi, nd)}, {fmt(lo, nd)}]"'),
    M("ci_needs_both_ends_missing", "an interval with one end missing prints the half-defined interval", "if _f(lo) is None or _f(hi) is None:", "if _f(lo) is None and _f(hi) is None:"),
    M("yn_swapped", "yes and no swapped", '{True: "yes", False: "no"}', '{True: "no", False: "yes"}'),
    M("pf_inverted", "pass and fail swapped", 'return "pass" if b else "fail"', 'return "fail" if b else "pass"'),
    M("held_inverted", "HELD and FAILED swapped", 'return "HELD" if b else "FAILED"', 'return "FAILED" if b else "HELD"'),
    M("fails_empty_is_dash", "no failing condition is written as a dash", 'return ", ".join(str(x) for x in lst) or "none"', 'return ", ".join(str(x) for x in lst) or "-"'),
    M("label_square_brackets", "an arm is labelled T2[C1]", 'return f"{m.group(1)}({m.group(2)})" if m else arm', 'return f"{m.group(1)}[{m.group(2)}]" if m else arm'),
    M("md_pipe_not_escaped", "a pipe inside a cell is not escaped", 'str(c).replace("|", "\\\\|")', "str(c)"),
    M("order_key_unknown_first", "a name that is not in the order comes first", "pos.get(k, len(pos))", "pos.get(k, -1)"),
    # ---- the outcome and the notes
    M("sentence_may_swapped", "the offer sentence says may where the record says may not", "{'may' if r['offered_as_primary_before_hold'] else 'may not'}", "{'may not' if r['offered_as_primary_before_hold'] else 'may'}"),
    M("sentence_holds_swapped", "the rule sentence says holds where the record says it does not", "{'holds' if r['holds_0_6'] else 'does not hold'}", "{'does not hold' if r['holds_0_6'] else 'holds'}"),
    M("outcome_meets_column_is_holds", "the column of stage 2's five conditions repeats the verdict of the rule", 'fails(dec["arms"][a]["failing_0_6"]), yn(dec["arms"][a]["meets_stage2_five"])', 'fails(dec["arms"][a]["failing_0_6"]), yn(dec["arms"][a]["holds_0_6"])'),
    M("outcome_drops_expectation_f", "the expectations line leaves out (f)", 'for k in "cdef") + f", (g) {e[\'g\']}.")', 'for k in "cde") + f", (g) {e[\'g\']}.")'),
    M("notes_smallest_margin_is_largest", "the smallest margin is the largest one", "low = min(m, key=lambda k: m[k])", "low = max(m, key=lambda k: m[k])"),
    M("notes_point_interval_tolerance", "an interval of positive width counts as a single point", "elif abs(r.aff_diff_family_hi - r.aff_diff_family_lo) <= 1e-12:", "elif abs(r.aff_diff_family_hi - r.aff_diff_family_lo) <= 1e3:"),
    M("notes_below_zero_inclusive", "an upper end of exactly 0 counts as below 0", "elif r.aff_diff_family_hi < 0:", "elif r.aff_diff_family_hi <= 0:"),
    M("notes_family_units_counted_by_rows", "the family units are counted by rows of the table, not distinct", 'counts = fam.groupby(["arm", "cell"])["family"].nunique()', 'counts = fam.groupby(["arm", "cell"])["family"].count()'),
    # ---- rows, identity, rule
    M("rows_missed_is_found", "the missed items column prints the found items", 'ints(v["n"] - v["n_found"]), ints(v["plates"])', 'ints(v["n_found"]), ints(v["plates"])'),
    M("identity_note_always_same", "the empty-name note says the numbers agree without comparing them", "{', the same number' if empty == missed_k else ', NOT the same number'}", "{', the same number' if True else ', NOT the same number'}"),
    M("rule_upper_end_is_difference", "the upper end column shows the difference of the medians", 'snum(c1[lab]["hi"]), yn(c1[lab]["n_ok"])', 'snum(c1[lab]["diff"]), yn(c1[lab]["n_ok"])'),
    M("rule_share_is_limit", "the condition 3 share column shows the limit", 'pct(c3[lab]["share"]), pct(c3[lab]["limit"], 0)', 'pct(c3[lab]["limit"]), pct(c3[lab]["limit"], 0)'),
    M("rule_margin_is_difference", "the margin of stage 2's condition 1 shows the difference", 'num(c["cond1"]["margin"], 3), pf(c["cond1"]["pass"])]', 'num(c["cond1"]["diff"], 3), pf(c["cond1"]["pass"])]'),
    M("rule_validation_difference_is_plate", "the validation difference of the item median shows the per-plate difference", 'snum(v["median_diff"], 2), arrow', 'snum(v["plate_diff"], 2), arrow'),
    # ---- affected, family, names, chips
    M("affected_share_recomputed_wrongly", "the share of the FIT items is the affected count over the found items of the cell", "pct(r.share_affected), ints(r.n_affected_true_in_class)", "pct(r.n_affected / r.n_found), ints(r.n_affected_true_in_class)"),
    M("affected_sorted_by_cell_first", "the affected table is sorted by cell before arm", 'd["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(CELLS4))\n    d = d.sort_values(["_a", "_c"])', 'd["_a"], d["_c"] = d["arm"].map(order_key(ARMS4)), d["cell"].map(order_key(CELLS4))\n    d = d.sort_values(["_c", "_a"])'),
    M("affected_family_ascending_counts", "the families are listed with the fewest affected items first", "ascending=[True, True, False, True])", "ascending=[True, True, True, True])", nth=1),
    M("chips_share_over_wrong_count", "the share of named chips is over one more than the found chips", "k['named_tortilla_chips'] / n if n else", "k['named_tortilla_chips'] / (n + 1) if n else"),
    M("overall_keeps_every_arm", "the overall tables keep the read-out arms too", 'd = df[df["arm"].isin(SHOWN)].copy()\n    units', 'd = df.copy()\n    units'),
    M("overall_family_interval_is_scene", "the family-clustered interval column prints the scene-clustered one", "ci(r.median_ape, r.ape_fam_lo, r.ape_fam_hi)", "ci(r.median_ape, r.ape_scn_lo, r.ape_scn_hi)"),
    M("binds_drops_validation_cells", "the size-condition table leaves out the validation cells", 'binds["cell"].isin(BINDS_CELLS)', 'binds["cell"].isin(CELLS4)'),
    M("plates_wrong_group", "the per-plate tables read the carve stratum", '(df["group"] == "all")', '(df["group"] == "carve plates")'),
    M("plates_falls_inclusive", "a plate whose APE does not change counts as one where it falls", 'ints(int((s["ape_t"] < s["ape_x"]).sum()))', 'ints(int((s["ape_t"] <= s["ape_x"]).sum()))'),
    M("readouts_base_order_reversed", "the read-out variants are ordered C2 before C1", 'd["_b"], d["_c"] = d["base"].map(order_key(("C1", "C2")))', 'd["_b"], d["_c"] = d["base"].map(order_key(("C2", "C1")))'),
    M("readouts_validation_without_the_four_arms", "the validation table leaves out the four arms", "in READOUTS or a in ARMS4)].copy()", "in READOUTS or False)].copy()"),
    M("expectations_c_reads_d", "the verdict of (c) is the verdict of (d)", 'held(ex[spec]["c"]["held"])]\n              for spec in ("T", "T2")]', 'held(ex[spec]["d"]["held"])]\n              for spec in ("T", "T2")]'),
    M("expectations_share_in_class_is_named", "the share named in the class prints the share named tortilla chips", 'pct(p["share_in_class"]), pct(p["share_named_chips"])', 'pct(p["share_named_chips"]), pct(p["share_named_chips"])'),
    M("decision_commit_of_the_wrong_file", "the decision record's commit is the score file's", "(first committed in {commits['decision4.json']};", "(first committed in {commits['score4.json']};"),
    # ---- the HOLD blocks
    M("hold_gate_inverted", "the second gate column is inverted", 'yn(ga["triggered"]),\n                     f"{pct', 'yn(not ga["triggered"]),\n                     f"{pct'),
    M("hold_g_reads_the_gate", "the (g) column shows the gate instead of expectation (g)", 'held(g["held"]), yn(g["offered_as_primary_final"])])', 'held(g["gate_triggered"]), yn(g["offered_as_primary_final"])])'),
    M("hold_final_offer_is_the_earlier_one", "the final offer column repeats the offer before the HOLD step", 'held(g["held"]), yn(g["offered_as_primary_final"])])', 'held(g["held"]), yn(ar["offered_as_primary_before_hold"])])'),
    M("hold_expectation_g_reads_the_gate", "the (g) of each arm in the list of all expectations is the gate", "{held(hold['g'][spec + '_' + x]['held'])}", "{held(hold['g'][spec + '_' + x]['gate_triggered'])}"),
    M("hold_expectations_drop_f", "the list of all expectations leaves out (f)", 'lines.append(f"- {spec}: " + ", ".join(f"({k}) {held(e[k][\'held\'])}" for k in "cdef") + f", (g) {gs}.")', 'lines.append(f"- {spec}: " + ", ".join(f"({k}) {held(e[k][\'held\'])}" for k in "cde") + f", (g) {gs}.")'),
    M("share_worse_over_all_items", "the share worse is over the items of the cell", 'return (c["n_worse10"] / n) if n else float("nan")', 'return (c["n_worse10"] / c["n"]) if n else float("nan")'),
    M("hold_share_affected_is_share_worse", "the share of the items prints the share worse", 'ints(c["n_affected"]), pct(c["share_affected"]), ints(c["n_worse10"])', 'ints(c["n_affected"]), pct(share_worse(c)), ints(c["n_worse10"])'),
    M("hold_family_median_is_mean", "the HOLD family table prints the mean instead of the median", 'mx=("ape_x", "median"), mt=("ape_t", "median")).reset_index().sort_values(["_a", "_c", "n", "family"]', 'mx=("ape_x", "mean"), mt=("ape_t", "mean")).reset_index().sort_values(["_a", "_c", "n", "family"]'),
    M("hold_plates_affected_is_plates", "the plates with an affected item print all the plates", 'ints(p.get("n_plates_affected")), arrow', 'ints(p.get("n_plates")), arrow'),
    M("records_caught_is_all", "the mutation table prints the number of mutants as the number caught", 'ints(m["n_mutants"]), ints(m["n_caught"]), fails(m["missed"])', 'ints(m["n_mutants"]), ints(m["n_mutants"]), fails(m["missed"])'),
    # ---- inputs, history, assembling
    M("verify_inputs_accepts_changed_files", "a file that is not the one the record names is accepted", "bad = [f for f, h in dec[\"inputs_sha256\"].items() if sha256_file(thin / f) != h]", "bad = [f for f, h in dec[\"inputs_sha256\"].items() if sha256_file(thin / f) == h]"),
    M("verify_inputs_accepts_other_decision", "a HOLD record made from another decision record is accepted", 'if hold is not None and hold["decision_sha256"] != sha256_file(thin / "decision4.json"):', 'if hold is not None and hold["decision_sha256"] == sha256_file(thin / "decision4.json"):'),
    M("first_commit_takes_the_newest", "the commit named is the newest that added the file", "return ids[-1][:12] if ids else", "return ids[0][:12] if ids else"),
    M("first_commit_counts_modifications", "the commit named is the first that modified the file", '"--diff-filter=A"', '"--diff-filter=M"'),
    M("hold_blocks_never_built", "the blocks of the HOLD stage are never built", 'if d["hold"] is not None:\n        h = d["hold"]', 'if False:\n        h = d["hold"]'),
    # ---- the checks of the document
    M("prose_keeps_code_spans", "code spans are not removed before the number check", 't = CODE_SPAN.sub("", t)', "t = t"),
    M("prose_keeps_references", "references to stages and sections are counted as numbers", 't = REFERENCE.sub("", t)', "t = t"),
    M("prose_keeps_headings", "heading lines are read by the number check", 'if not line.startswith("#"))\n    return NUMBER', 'if True)\n    return NUMBER'),
    M("number_glued_to_letters", "a digit glued to a letter is a number", r"(?<![A-Za-z0-9_])\d+(?:[.,:/]\d+)*(?![A-Za-z0-9_])", r"(?<![0-9_])\d+(?:[.,:/]\d+)*(?![A-Za-z0-9_])"),
    M("word_hits_inside_words", "a word is found inside a longer word", '(?<![a-z])" + re.escape(w) + r"(?![a-z])', '" + re.escape(w) + r"'),
    M("sections_rest_skips_a_byte", "the rest of the document starts one byte late", '"rest": b"" if i3 < 0 else b[i3:]}', '"rest": b"" if i3 < 0 else b[i3 + 1:]}'),
    M("problems_section2_either", "section 2 is accepted when the length or the hash is right", 'len(sec["s2"]) != SECTION2_BYTES or hashlib.sha256(sec["s2"]).hexdigest() != SECTION2_SHA256', 'len(sec["s2"]) != SECTION2_BYTES and hashlib.sha256(sec["s2"]).hexdigest() != SECTION2_SHA256'),
    M("problems_no_result_block_ok", "a document without the result block is accepted", "if RESULT_BLOCK not in in_doc:", "if False:"),
    M("problems_forbidden_words_unchecked", "forbidden words are not looked for", "bad = word_hits(rest, FORBIDDEN_WORDS)", "bad = []"),
    M("problems_explaining_words_everywhere", "the explaining words are looked for in the whole of the rest", "decision_part = rest if k < 0 else rest[:k]", "decision_part = rest"),
    M("problems_hold_sections_without_record_ok", "sections of the HOLD stage are accepted without a HOLD record", "if not has_hold and any(h.startswith(w) for h in hs for w in HEADS_HOLD):", "if False and any(h.startswith(w) for h in hs for w in HEADS_HOLD):"),
    M("problems_block_bytes_not_compared", "a block of the document that differs from the generated one is accepted", "out += [f\"block {k} of the document is not the generated block\" for k in blocks if k in in_doc and in_doc[k] != blocks[k]]", "out += []"),
    M("stage_doc_changes_not_noticed", "pasting may change the planner's part, section 1 or section 2", 'if any(before[k] != after[k] for k in ("planner", "s1", "s2")):', "if False:"),
    M("stage_doc_unplaced_blocks_ok", "a generated block without a region is accepted", 'missing = [k for k, v in tables.items() if v.encode("utf-8") not in new]', "missing = []"),
]


def copy_tree(dst: Path) -> None:
    shutil.copytree(REPO / "pipeline", dst / "pipeline", ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
    os.symlink(REPO / "results", dst / "results")
    os.symlink(REPO / "docs", dst / "docs")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=REPO / "results/fullplates/thin/mutants_arm_doc.json")
    ap.add_argument("--only", default="")
    ap.add_argument("--check", action="store_true", help="only verify that every old text occurs in the tool")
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
    tmp = Path(tempfile.mkdtemp(prefix="thin_doc_mut_"))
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
    out = {"module": SRC, "module_sha256": fp(src), "tests": TESTS, "tests_sha256": fp(REPO / TESTFILE), "baseline": base, "n_mutants": len(results), "n_caught": sum(1 for r in results if r["caught"] is True),
           "missed": [r["id"] for r in results if r["caught"] is False], "undecided": [r["id"] for r in results if r["caught"] is None], "mutants": results}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(f"mutants: {out['n_caught']} of {out['n_mutants']} caught; missed {out['missed']}; undecided {out['undecided']}; written to {a.out}")
    return 0 if out["n_caught"] == out["n_mutants"] else 1


if __name__ == "__main__":
    sys.exit(main())
