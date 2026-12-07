"""Tests of pipeline/tools/thinprior_doc.py: section 1 of docs/FULL_PLATES_THIN.md is generated from the committed files of stage 4A and `--check` regenerates it and compares.  A synthetic world of hand-made
answers (no real answer, no network): the expectations (a) and (b) of 0.8 at their limits, the lists of S, of the confidence-only names and of the disagreements, the counts per source, the refusal to write
over an existing section 1, and the check that fails when a number of the section, of section 0 or of the table changes."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import thinprior as T  # noqa: E402
from tools import thinprior_doc as D  # noqa: E402
from test_thinprior import ans  # noqa: E402

REAL_DOC = ROOT / "docs" / "FULL_PLATES_THIN.md"
LOG = ["2026-12-06 22:28:31 CST  worker log of stage 4A", "2026-12-06 22:29:00 CST  amendment A1 message received; no call made, no answer exists", "2026-12-06 22:52:10 CST  starting the real calls",
       "2026-12-06 22:54:06 CST  FREEZE committed: commit 4991aeaf3dad", "2026-12-06 22:54:16 CST  FIRST LOOK at the contents of the table"]

# name: (sources, J1 answer(s), J2 answer(s)); what each name does is in the comment
BASE = {
    "tortilla chips": ("truth|chain", ans(low=1.0, typ=1.6, high=2.2, dim=90.0, height=14.0, conf=0.95), ans(low=1.2, typ=2.0, high=2.8, dim=100.0, height=18.0, conf=0.9)),     # in S
    "bell pepper": ("truth", ans(sheet=False), ans(sheet=False)),
    "pizza": ("truth", ans(sheet=False), ans(sheet=False)),
    "crisp": ("chain", ans(low=0.8, typ=1.1, high=1.4, dim=60.0, height=9.0, conf=0.6), ans(low=0.9, typ=1.3, high=1.8, dim=70.0, height=11.0, conf=0.85)),                      # in S_any only
    "leaf": ("chain", ans(low=0.2, typ=0.3, high=0.5, dim=120.0, height=30.0, conf=0.75), ans(sheet=False)),                                                                    # models disagree on sheet
    "wafer": ("chain", ans(air=False, typ=1.5), ans(air=True, typ=1.5)),                                                                                                          # disagree on air_under
    "junk": ("chain", ["not json", "{"], ans(sheet=False)),                                                                                                                       # J1 unparsable twice
}


def world(directory, mapping=None, log=None):
    mapping = mapping or BASE
    directory = Path(directory)
    thin = directory / "thin"
    thin.mkdir()
    names, answers, recs = [], {}, []
    for n, (src, a, b) in sorted(mapping.items()):
        names.append(dict(name=n, sources=src))
        for j, raws in (("J1", a), ("J2", b)):
            raws = raws if isinstance(raws, list) else [raws]
            answers[(n, j)] = {i + 1: r for i, r in enumerate(raws)}
            recs += [dict(name=n, judge=j, model=T.JUDGES[j], attempt=i + 1, raw=r) for i, r in enumerate(raws)]
    T.write_names(thin / "names.csv", names)
    T.write_jsonl(thin / "prior_answers.jsonl", recs)
    rows = T.build_table(names, answers)
    data = T.table_bytes(rows)
    (thin / "prior_table.csv").write_bytes(data)
    facts = dict(models_returned={"J1": {"gpt-6-luna-x": 7}, "J2": {"gpt-6.2-sol-x": 7}}, stop_reasons={"end_turn": 14}, cost_usd=0.012345, real_calls=14,
                 by_model={"gpt-6-luna-x": dict(calls=7, usd=0.001), "gpt-6.2-sol-x": dict(calls=7, usd=0.011345)}, first_call_utc="2026-12-07T04:52:10+00:00", last_call_utc="2026-12-07T05:01:00+00:00")
    meta = T.build_meta(rows, table_sha=T.sha256_bytes(data), answers_sha=T.sha256_file(thin / "prior_answers.jsonl"), names_sha=T.sha256_file(thin / "names.csv"), facts=facts)
    (thin / "prior_meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True))
    (thin / "mutants_prior.json").write_text(json.dumps({"n_mutants": 79, "n_caught": 79, "module_sha256": "ab" * 32}))
    (thin / "worker_log.txt").write_text("\n".join(log or LOG) + "\n")
    docp = directory / "doc.md"
    docp.write_bytes(REAL_DOC.read_bytes()[:D.PLANNER_BYTES])
    return thin, docp


def written(directory, mapping=None, log=None):
    thin, docp = world(directory, mapping, log)
    D.write(docp, thin, directory)
    return thin, docp


def section(tmp_path, mapping, sub, heading):
    d = tmp_path / sub
    d.mkdir()
    thin, docp = written(d, mapping)
    return docp.read_text().split(heading)[1]


# the planner's files, pinned here independently of the generator's constants: name, length, sha256 (the amendments are listed in the order they stand in the document)
PLANNER_FILES = (
    ("DECL_STAGE4.md", 14224, "2f288298df4f4683554ca50d44afa302a226de880ec09e73156b875325aa8a4c"),
    ("AMEND_STAGE4_A1.md", 1214, "c2e9404cee8a9844081a633e6a1e6cedb152d0ff614227a14dd333a6427b5663"),
    ("AMEND_STAGE4_A2.md", 1221, "328f0cc97edfb1dc423273758aff0cc8d429a9c83c64dd315623a9efae21455e"),
    ("AMEND_STAGE4_A3.md", 3888, "6061bec92dedf9a4e70cfbe6c9313b35dffaaa3c0960298a297db4a487af6619"),
)
PLANNER_DIR = Path("/home/nate/data/foodseg_main/fullplates")


def test_the_real_document_begins_with_section_0_of_the_hash_the_generator_expects():
    assert hashlib.sha256(REAL_DOC.read_bytes()[:D.SECTION0_BYTES]).hexdigest() == D.SECTION0_SHA256        # the declaration and A1: what the text of section 1 cites
    assert D.SECTION0_BYTES == 15438 and D.SECTION0_SHA256 == "f559658b6040e81813a8834feb8d4a536788d354184fbe8fb6acb6b17c61801f"


def test_the_real_document_begins_with_the_planners_files_each_pinned_by_its_own_sha256():
    b = REAL_DOC.read_bytes()
    assert D.PLANNER_PARTS == PLANNER_FILES and D.PLANNER_BYTES == sum(n for _, n, _ in PLANNER_FILES)
    pos = 0
    for name, n, sha in PLANNER_FILES:
        assert hashlib.sha256(b[pos:pos + n]).hexdigest() == sha, name
        pos += n
    assert D.planner_problem(b) is None and b[pos:].startswith(("\n" + D.HEADING).encode("utf-8"))             # section 1 follows the last of the planner's files


@pytest.mark.skipif(not (PLANNER_DIR / "DECL_STAGE4.md").exists(), reason="the planner's files are not on this machine")
def test_data_the_planners_part_is_the_planners_files_concatenated_byte_for_byte():
    b = REAL_DOC.read_bytes()
    want = b"".join((PLANNER_DIR / name).read_bytes() for name, _, _ in PLANNER_FILES)
    assert len(want) == D.PLANNER_BYTES and b[:len(want)] == want
    for name, n, sha in PLANNER_FILES:
        assert hashlib.sha256((PLANNER_DIR / name).read_bytes()).hexdigest() == sha


def test_section_1_is_generated_from_the_files_and_the_check_passes(tmp_path):
    thin, docp = written(tmp_path)
    ok, msg = D.check(docp, thin, tmp_path)
    assert ok, msg
    text = docp.read_text()
    sec = text.split("## 1. The prior table (stage 4A; written after the freeze)")[1]
    assert text.count("## 1. The prior table (stage 4A; written after the freeze)") == 1 and "```" not in sec
    assert "The stage-4A worker's text, not the planner's" in sec
    for ln in LOG:
        assert "    " + ln in sec                                                  # the worker log, verbatim
    assert "7 distinct names" in sec and "2 only in the truth rows" in sec and "4 only in the chain's names" in sec and "1 in both" in sec
    assert "J1 requested `gpt-6-luna`, answered as `gpt-6-luna-x` (7 answers)" in sec and "0.012345 USD in 14 real calls" in sec and "2026-12-07T04:52:10+00:00" in sec
    assert "rebuilt when this section was generated: identical (same bytes, same sha256)" in sec
    assert "79 of 79 one-line mutants" in sec and "ab" * 32 in sec


def test_the_list_of_S_holds_the_names_with_both_answers_and_t_h_l(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.3")[1].split("### 1.4")[0]
    assert "1 of 7 names are in S (truth|chain: 1)" in sec
    assert "| tortilla chips | truth\\|chain | 1/1.6/2.2 | 90 | 14 | 0.95 | 1.2/2/2.8 | 100 | 18 | 0.9 | 1.79 | 15.9 | 94.9 |" in sec
    assert '"confidence": 0.95' in sec and "tortilla chips / J1: attempt 1: `{" in sec and "tortilla chips / J2: attempt 1: `{" in sec
    assert "crisp" not in sec and "leaf" not in sec and "wafer" not in sec


def test_names_in_S_any_but_not_in_S_are_listed_with_both_confidences(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.4")[1].split("### 1.5")[0].split("Names where both models")[0]
    assert "2 names are in `in_S_any` (the class as 0.2 wrote it), and of these 1 are not in S" in sec
    assert "| crisp | chain | 0.6 | 0.85 | confidence_below_0.8(j1) | 1.2 | 9.95 | 64.8 |" in sec and "tortilla chips" not in sec and "leaf" not in sec and "wafer" not in sec


def test_disagreements_on_sheet_or_air_under_are_listed(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.5")[1].split("### 1.6")[0]
    assert "`sheet` differs for 1 names and `air_under` for 2" in sec and "Both models say `sheet` true for 3 names; J1 says it for 4, J2 for 3; `air_under` true: J1 5, J2 7" in sec
    assert "| leaf | chain | true | true | 0.75 | false | true | 0.9 |" in sec
    assert "| wafer | chain | true | false | 0.9 | true | true | 0.9 |" in sec
    assert "| junk | chain | false | - | - | false | true | 0.9 |" in sec                   # the name whose first model could not be parsed: sheet false, no air_under, no confidence
    assert "| tortilla chips |" not in sec and "| pizza |" not in sec and "| crisp |" not in sec


def test_counts_per_source(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.6")[1].split("### 1.7")[0]
    assert "| truth | 2 | 0 | 0 | 0 | 0 | 0 |" in sec and "| truth\\|chain | 1 | 1 | 1 | 1 | 1 | 1 |" in sec and "| chain | 4 | 0 | 1 | 3 | 2 | 2 |" in sec
    assert "| all | 7 | 1 | 2 | 4 | 3 | 3 |" in sec
    assert "Truth names (those occurring in `rows_slim3.csv.gz`): 3, of which 1 in S. Chain names (those occurring in the three `tv_rows` files): 5, of which 1 in S." in sec
    assert sec.index("| truth | 2") < sec.index("| truth\\|chain | 1") < sec.index("| chain | 4")


def test_expectation_a_held_when_only_tortilla_chips_of_the_truth_names_is_in_S(tmp_path):
    sec = section(tmp_path, BASE, "a", "### 1.7")
    assert "**(a) HELD.**" in sec and 'the truth names in S are: "tortilla chips"' in sec and '"bell pepper" is not in S' in sec
    assert 'the truth names in `in_S_any` are "tortilla chips"' in sec


def test_expectation_a_fails_when_another_truth_name_is_in_S(tmp_path):
    sec = section(tmp_path, BASE | {"pizza": ("truth", ans(typ=3.0, conf=0.9), ans(typ=3.5, conf=0.9))}, "a", "### 1.7")
    assert "**(a) FAILED.**" in sec and 'the truth names in S are: "pizza", "tortilla chips"' in sec


def test_expectation_a_fails_when_bell_pepper_is_in_S(tmp_path):
    sec = section(tmp_path, BASE | {"bell pepper": ("truth", ans(typ=5.0), ans(typ=6.0))}, "a", "### 1.7")
    assert "**(a) FAILED.**" in sec and '"bell pepper" is in S' in sec


def test_expectation_a_fails_when_bell_pepper_is_in_S_even_as_a_chain_only_name(tmp_path):
    sec = section(tmp_path, BASE | {"bell pepper": ("chain", ans(typ=5.0), ans(typ=6.0))}, "a", "### 1.7")
    assert "**(a) FAILED.**" in sec and '"bell pepper" is in S' in sec and 'the truth names in S are: "tortilla chips"' in sec          # the truth names in S are right, the second clause of (a) fails


def test_expectation_a_fails_when_tortilla_chips_is_not_in_S(tmp_path):
    sec = section(tmp_path, BASE | {"tortilla chips": ("truth|chain", ans(air=False), ans())}, "a", "### 1.7")
    assert "**(a) FAILED.**" in sec and "the truth names in S are: none" in sec and "the truth names in `in_S_any` are none" in sec


def test_expectation_a_ignores_names_that_are_only_chain_names(tmp_path):
    sec = section(tmp_path, BASE | {"extra chips": ("chain", ans(typ=1.5), ans(typ=1.6))}, "a", "### 1.7")
    assert "**(a) HELD.**" in sec                                                    # a chain-only name in S does not matter for (a)


def test_expectation_a_notes_a_missing_bell_pepper(tmp_path):
    sec = section(tmp_path, {k: v for k, v in BASE.items() if k != "bell pepper"}, "a", "### 1.7")
    assert "**(a) HELD.**" in sec and "(it is not a name of the list)" in sec


@pytest.mark.parametrize("t1,t2,held", [(1.2, 1.2, True), (2.5, 2.5, True), (1.6, 2.0, True), (1.19, 1.5, False), (1.5, 2.51, False), (1.2, 2.5, True), (0.5, 0.9, False), (2.6, 2.6, False)])
def test_expectation_b_is_the_range_1_2_to_2_5_inclusive_for_both_models(tmp_path, t1, t2, held):
    sec = section(tmp_path, BASE | {"tortilla chips": ("truth|chain", ans(typ=t1, conf=0.9), ans(typ=t2, conf=0.9))}, "b", "### 1.7")
    assert f"**(b) {'HELD' if held else 'FAILED'}.**" in sec


def test_expectation_b_fails_when_the_name_or_a_thickness_is_missing(tmp_path):
    sec = section(tmp_path, {k: v for k, v in BASE.items() if k != "tortilla chips"}, "a", "### 1.7")
    assert "**(b) FAILED.**" in sec and "(the name is not in the list)" in sec and "J1 gives - mm, J2 gives - mm" in sec
    no_sheet = ans(sheet=False, air=False, thickness_mm=None, piece_max_dimension_mm=None, piece_max_height_mm=None)         # a model that says "not a sheet" gives null numbers
    sec = section(tmp_path, BASE | {"tortilla chips": ("truth|chain", no_sheet, ans(typ=1.5))}, "b", "### 1.7")
    assert "**(b) FAILED.**" in sec and "J1 gives - mm, J2 gives 1.5 mm" in sec


def test_the_amendment_question_is_answered_from_the_log_and_the_ledger(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.2")[1].split("### 1.3")[0]
    assert "When amendment A1 arrived (2026-12-06 22:29:00 CST) no real call had been made and no answer existed." in sec
    assert "The first real call of this stage is at 2026-12-07T04:52:10+00:00 UTC = 2026-12-06 22:52:10 CST" in sec and "'starting the real calls' is at 2026-12-06 22:52:10 CST" in sec
    assert "The freeze commit is logged at 2026-12-06 22:54:06 CST; the worker first looked at the contents of an answer or of the table at 2026-12-06 22:54:16 CST, after the freeze commit." in sec


def test_a_look_before_the_freeze_is_said_to_be_before(tmp_path):
    log = [LOG[0], LOG[1], LOG[2], "2026-12-06 22:50:00 CST  FIRST LOOK at the table", "2026-12-06 22:54:06 CST  FREEZE committed: commit 4991aeaf3dad"]
    thin, docp = written(tmp_path, log=log)
    sec = docp.read_text().split("### 1.2")[1].split("### 1.3")[0]
    assert "at 2026-12-06 22:50:00 CST, BEFORE the freeze commit." in sec and "after the freeze commit." not in sec


@pytest.mark.parametrize("missing", ["amendment A1 message received", "starting the real calls", "FREEZE committed", "FIRST LOOK"])
def test_a_worker_log_without_one_of_the_events_is_refused(tmp_path, missing):
    thin, docp = world(tmp_path, log=[ln for ln in LOG if missing not in ln])
    with pytest.raises(ValueError):
        D.build_section(thin, tmp_path)


def test_both_models_sheet_true_but_outside_in_S_any_are_listed(tmp_path):
    thin, docp = written(tmp_path)
    sec = docp.read_text().split("### 1.4")[1].split("### 1.5")[0]
    assert "Names where both models say `sheet` true but which are not in `in_S_any` (1;" in sec
    assert "| wafer | chain | false | true | 1.5/3 | 1.5/3 | 0.9 | 0.9 | air_under_not_true(j1) |" in sec
    assert sec.count("| wafer |") == 1 and "| tortilla chips |" not in sec.split("Names where both models")[1] and "| crisp |" not in sec.split("Names where both models")[1]


def test_the_section_states_the_row_of_tortilla_chips_itself(tmp_path):
    sec = section(tmp_path, BASE, "a", "### 1.7")
    assert '"tortilla chips" itself: in S; J1 `sheet` true, `air_under` true, confidence 0.95; J2 `sheet` true, `air_under` true, confidence 0.9.' in sec
    sec = section(tmp_path, BASE | {"tortilla chips": ("truth|chain", ans(air=False, conf=0.94), ans())}, "b", "### 1.7")
    assert '"tortilla chips" itself: not in S, first failing condition air_under_not_true(j1); J1 `sheet` true, `air_under` false, confidence 0.94; J2 `sheet` true, `air_under` true, confidence 0.9.' in sec
    sec = section(tmp_path, {k: v for k, v in BASE.items() if k != "tortilla chips"}, "c", "### 1.7")
    assert "itself:" not in sec


def test_check_fails_when_a_number_of_the_section_changes(tmp_path):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    assert D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good.replace(b"| 1.79 | 15.9 | 94.9 |", b"| 1.78 | 15.9 | 94.9 |"))
    ok, msg = D.check(docp, thin, tmp_path)
    assert not ok and "section 1 differs" in msg
    docp.write_bytes(good.replace(b"**(b) HELD.**", b"**(b) FAILED.**"))
    assert not D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good + b"One more line.\n")
    assert not D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good)
    assert D.check(docp, thin, tmp_path)[0]


def test_check_fails_when_section_0_is_edited(tmp_path):
    thin, docp = written(tmp_path)
    b = docp.read_bytes()
    docp.write_bytes(b.replace(b"Declaration (planner", b"Declaration (Planner", 1))
    ok, msg = D.check(docp, thin, tmp_path)
    assert not ok and "section 0" in msg


@pytest.mark.parametrize("k", range(len(PLANNER_FILES)))
def test_check_fails_when_any_one_of_the_planners_files_is_edited_and_names_it(tmp_path, k):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    start = sum(n for _, n, _ in PLANNER_FILES[:k])
    name, n, _ = PLANNER_FILES[k]
    for at in (start, start + n // 2, start + n - 1):                                    # the first, a middle and the last byte of that file
        bad = bytearray(good)
        bad[at] = ord("X") if bad[at] != ord("X") else ord("Y")
        docp.write_bytes(bytes(bad))
        ok, msg = D.check(docp, thin, tmp_path)
        assert not ok and "section 0" in msg and name in msg and f"bytes {start} to {start + n}" in msg
    docp.write_bytes(good[:start + n - 1] + good[start + n:])                           # one byte removed from the end of that file
    assert not D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good[:start + n] + b"x" + good[start + n:])                        # one byte added after it
    assert not D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good)
    assert D.check(docp, thin, tmp_path)[0]


def test_check_fails_when_the_planners_files_are_swapped_or_one_is_missing(tmp_path):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    n0, n1 = PLANNER_FILES[0][1], PLANNER_FILES[1][1]
    docp.write_bytes(good[:n0] + good[n0 + n1:n0 + n1 + PLANNER_FILES[2][1]] + good[n0:n0 + n1] + good[n0 + n1 + PLANNER_FILES[2][1]:])      # A2 before A1
    assert not D.check(docp, thin, tmp_path)[0]
    last = D.PLANNER_BYTES - PLANNER_FILES[-1][1]
    docp.write_bytes(good[:last] + good[D.PLANNER_BYTES:])                              # the last amendment removed
    assert not D.check(docp, thin, tmp_path)[0]


def test_the_ok_message_of_check_names_every_file_with_its_length_and_sha256(tmp_path):
    thin, docp = written(tmp_path)
    ok, msg = D.check(docp, thin, tmp_path)
    assert ok and f"{D.PLANNER_BYTES} bytes" in msg
    for name, n, sha in PLANNER_FILES:
        assert f"{name} {n} bytes sha256 {sha}" in msg


def test_check_fails_when_the_table_or_the_answers_change_after_the_text_was_written(tmp_path):
    thin, docp = written(tmp_path)
    t = (thin / "prior_table.csv").read_bytes()
    assert b"1.78885438" in t
    (thin / "prior_table.csv").write_bytes(t.replace(b"1.78885438", b"1.78885439", 1))
    assert not D.check(docp, thin, tmp_path)[0]                                      # the section says "NOT identical" now, so it differs from the text written
    (thin / "prior_table.csv").write_bytes(t)
    assert D.check(docp, thin, tmp_path)[0]
    recs = [json.loads(x) for x in (thin / "prior_answers.jsonl").read_text().splitlines()]
    for r in recs:
        if r["name"] == "pizza" and r["judge"] == "J1":
            r["raw"] = ans(typ=2.0)
    T.write_jsonl(thin / "prior_answers.jsonl", recs)
    assert not D.check(docp, thin, tmp_path)[0]


def test_the_counts_of_the_meta_must_be_the_counts_of_the_table(tmp_path):
    thin, docp = written(tmp_path)
    meta = json.loads((thin / "prior_meta.json").read_text())
    meta["counts"]["in_S"] = 5
    (thin / "prior_meta.json").write_text(json.dumps(meta))
    with pytest.raises(ValueError):
        D.build_section(thin, tmp_path)


def test_write_refuses_when_the_document_is_not_exactly_section_0(tmp_path):
    thin, docp = written(tmp_path)
    with pytest.raises(SystemExit):
        D.write(docp, thin, tmp_path)                                                # section 1 exists already
    (tmp_path / "again").mkdir()
    thin2, doc2 = world(tmp_path / "again")
    doc2.write_bytes(doc2.read_bytes().replace(b"Declaration (planner", b"Declaration (Planner", 1))
    with pytest.raises(SystemExit):
        D.write(doc2, thin2, tmp_path)


@pytest.mark.parametrize("k", range(len(PLANNER_FILES)))
def test_write_refuses_when_one_of_the_planners_files_is_edited_or_missing(tmp_path, k):
    thin, doc = world(tmp_path)
    good = doc.read_bytes()
    start = sum(n for _, n, _ in PLANNER_FILES[:k])
    n = PLANNER_FILES[k][1]
    bad = bytearray(good)
    bad[start + n // 2] = ord("X") if bad[start + n // 2] != ord("X") else ord("Y")
    doc.write_bytes(bytes(bad))
    with pytest.raises(SystemExit):
        D.write(doc, thin, tmp_path)
    doc.write_bytes(good[:start] + good[start + n:])                                    # the file removed (same text, shorter document)
    with pytest.raises(SystemExit):
        D.write(doc, thin, tmp_path)
    doc.write_bytes(good + b"\n")                                                       # one byte more than the planner's part
    with pytest.raises(SystemExit):
        D.write(doc, thin, tmp_path)
    doc.write_bytes(good)
    D.write(doc, thin, tmp_path)                                                        # the exact planner's part is accepted
    assert D.check(doc, thin, tmp_path)[0]


def test_freeze_commit_is_unknown_outside_a_repository(tmp_path):
    assert D.freeze_commit(tmp_path) == "unknown"


def test_main_prints_the_check_result_and_returns_its_exit_code(tmp_path, capsys):
    thin, docp = written(tmp_path)
    args = ["--doc", str(docp), "--thin", str(thin), "--repo", str(tmp_path)]
    assert D.main(["--check", *args]) == 0 and capsys.readouterr().out.startswith("OK: ")
    docp.write_bytes(docp.read_bytes() + b"x")
    assert D.main(["--check", *args]) == 1 and capsys.readouterr().out.startswith("MISMATCH: ")


SECTION2 = b"\n## 2. Readings fixed before the numbers\n\nText of the stage-4B worker with a number 12345 that this tool does not look at.\n"


def test_check_treats_section_1_as_the_text_up_to_the_heading_of_section_2(tmp_path):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    docp.write_bytes(good + SECTION2)
    ok, msg = D.check(docp, thin, tmp_path)
    assert ok, msg
    assert D.section1_bytes(good + SECTION2) == good[D.PLANNER_BYTES:] and D.section1_bytes(good) == good[D.PLANNER_BYTES:]
    docp.write_bytes(good + SECTION2 + b"## 2. a later line that begins like the heading\n\n## 3. more\n")
    assert D.check(docp, thin, tmp_path)[0]                                           # whatever follows the first heading of section 2 is not this tool's business


def test_check_still_fails_for_an_edit_inside_section_1_when_a_section_2_follows(tmp_path):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    docp.write_bytes((good + SECTION2).replace(b"| 1.79 | 15.9 | 94.9 |", b"| 1.78 | 15.9 | 94.9 |"))
    ok, msg = D.check(docp, thin, tmp_path)
    assert not ok and "section 1 differs" in msg
    docp.write_bytes(good[:-30] + SECTION2)                                           # the end of section 1 cut off
    assert not D.check(docp, thin, tmp_path)[0]
    cut = good.index(b"### 1.3")
    docp.write_bytes(good[:cut] + b"\n## 2. a heading inside section 1\n" + good[cut:] + SECTION2)                      # a section 2 heading inserted inside section 1
    assert not D.check(docp, thin, tmp_path)[0]
    docp.write_bytes(good + b"x" + SECTION2)                                          # text added at the end of section 1
    assert not D.check(docp, thin, tmp_path)[0]


def test_check_fails_for_an_edit_of_the_planners_part_when_a_section_2_follows(tmp_path):
    thin, docp = written(tmp_path)
    good = docp.read_bytes()
    bad = bytearray(good + SECTION2)
    bad[D.PLANNER_BYTES - 5] ^= 1
    docp.write_bytes(bytes(bad))
    ok, msg = D.check(docp, thin, tmp_path)
    assert not ok and "section 0" in msg and "AMEND_STAGE4_A3.md" in msg
