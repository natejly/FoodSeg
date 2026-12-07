"""Tests of pipeline/tools/writeup_ledger.py: the claims ledger of docs/writeup/README.md.

Two kinds.  (1) Data tests: the committed README blocks, tables/ledger.csv and tables/ledger_sources.csv equal a fresh rendering from the
committed files, every source cell of every row exists, every number a row prints is printed by the kit file the row cites, every
id cited by the outline is a row and every row is cited.  (2) Behaviour tests on a throw-away repository: each rule of the tool is
broken once and must be refused (a wrong selector, a regex that matches twice, a typed number, an untracked source, a number the
kit does not print, an outline that misses a row, a block that was edited by hand ...).
"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))

import writeup_ledger as wl  # noqa: E402
from writeup_ledger import Ledger, LedgerError  # noqa: E402


# --------------------------------------------------------------------------- data tests on the committed ledger


def test_committed_ledger_is_in_sync_with_its_sources():
    problems = Ledger().check()
    assert problems == [], "\n".join(problems)


def test_every_group_has_rows_and_every_label_is_registered():
    led = Ledger()
    groups, rows = led.render_all()
    assert {r.group for r in rows} == {g["id"] for g in groups}
    assert {r.label for r in rows} <= set(wl.LABELS)
    assert any(r.label == "sealed test" for r in rows)
    assert any(r.label == "PENDING" for r in rows)


def test_result_rows_cite_a_kit_file_and_have_numbers():
    led = Ledger()
    _, rows = led.render_all()
    for r in rows:
        if r.label not in ("PENDING", "description", "under review"):
            assert r.sources, f"{r.id}: a result row has no numeric source"
            assert led.kit_files_of(r.evidence), f"{r.id}: no kit file in the evidence"
        if r.label == "under review":                       # a row that a finding of an independent review disputes: it names the finding
            assert "finding" in r.review, f"{r.id}: an `under review` row names its finding"
            assert led.kit_files_of(r.evidence), f"{r.id}: no kit file in the evidence"


def test_the_negative_and_null_results_the_kit_must_state_are_rows():
    """The five negative results named by the brief of the README, by claim content."""
    _, rows = Ledger().render_all()
    by_id = {r.id: r for r in rows}
    text = " ".join(by_id[i].claim.lower() for i in by_id)
    assert by_id["CLV02"].negative and "global bias" in by_id["CLV02"].claim            # a learned correction did not transfer
    assert by_id["CLV01"].negative
    assert by_id["CLC03"].negative and "refinement" in by_id["CLC03"].claim              # pose refinement arms: no gain
    assert by_id["CLF12"].negative and "layer" in by_id["CLF12"].claim                   # the layer correction did not pass
    assert by_id["CLN02"].negative and "naming" in by_id["CLN02"].claim                  # no naming arm replaced the chain's names
    assert by_id["CLP03"].label == "PENDING" and "single-image 3d" in by_id["CLP03"].claim.lower()      # fitted 3D shapes: pending
    assert "second sealed" in text


def test_numbers_are_copied_not_typed_in_the_committed_rows():
    led = Ledger()
    groups, rows = led.load()
    for r in rows:
        for key in ("claim", "number", "limit"):
            assert Ledger._typed_numbers(r[key]) == [], (r["id"], key)


def test_kit_false_is_only_used_by_pending_rows():
    _, rows = Ledger().load()
    for r in rows:
        for name, ref in (r.get("refs") or {}).items():
            if ref.get("kit", True) is False:
                assert r["label"] == "PENDING", (r["id"], name)


# --------------------------------------------------------------------------- a throw-away repository for the behaviour tests

CSV = "arm,n,median,lo,hi,note\nA,10,20.5,18.0,23.0,first\nB,12,30.25,27.0,33.5,second\nB,13,31.0,28.0,34.0,third\nC,5,,1.0,2.0,empty\n"
JSON = '{"files": {"a": 1, "b": 2, "c": 3}, "verdict": {"label": "NULL", "diff": 0.64, "lo": -4.29}, "n": 285}'
STUDY = "intro\n| arm | value |\n| x | 12.5 [10.0, 15.0] |\n| y | 12.5 [10.0, 15.0] |\nthe score is 7.25 here\nsecond sentence 7.75\nB1 first\nB2 second\n"
KIT = textwrap.dedent("""\
    # Kit result

    ## 1. First section

    ### 1.4 T-V4: the test

    **T-V4a. A table**

    The frozen arm has 20.5 [18.0, 23.0] and the other has 12.5 [10.0, 15.0]. The count is 285. The score 7.25.
    The files are 3 and the items are 2; the verdict file reads NULL +0.64.
    """)
README = textwrap.dedent("""\
    # README

    The outline cites CLA01 and CLA02.

    <!-- block: ledger_A -->
    <!-- end: ledger_A -->

    <!-- block: ledger_counts -->
    <!-- end: ledger_counts -->

    <!-- block: ledger_negative -->
    <!-- end: ledger_negative -->
    """)

ROWS = textwrap.dedent("""\
    groups:
      - {id: A, title: "Group A"}
    rows:
      - id: CLA01
        group: A
        claim: A claim about arm A with H1 and section 3.
        label: development
        refs:
          a: {file: data/t.csv, where: {arm: A}, fmt: "{median:.1f} [{lo:.1f}, {hi:.1f}]"}
          s: {file: docs/study.md, re: '^\\| x \\| (<CI>) \\|', fmt: "{1}"}
          k: {file: data/r.json, path: files, fmt: "{_len}"}
          c: {file: docs/study.md, re: '^B\\d ', count: true, fmt: "{_count}"}
          v: {file: data/r.json, path: verdict, fmt: "{label} {diff:+.2f}"}
        number: "Arm A {a}; study {s}; {k} files; {c} items; {v}."
        evidence: "`docs/writeup/KIT.md` section 1.4, table T-V4a; `docs/study.md`"
        limit: Simulated only.
      - id: CLA02
        group: A
        negative: true
        claim: A pending claim.
        label: PENDING
        pending: [docs/later.md]
        number: "PENDING: the number will come from `docs/later.md`."
        evidence: "`docs/writeup/KIT.md` section 1"
        limit: Nothing yet.
    """)


def make_repo(tmp_path: Path, rows: str = ROWS, readme: str = README, kit: str = KIT, csv: str = CSV, extra_tracked=(), extra_files=None) -> Ledger:
    files = {
        "docs/writeup/tables/ledger_rows.yaml": rows,
        "docs/writeup/README.md": readme,
        "docs/writeup/KIT.md": kit,
        "docs/study.md": STUDY,
        "data/t.csv": csv,
        "data/r.json": JSON,
    }
    files.update(extra_files or {})
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    tracked = set(files) | set(extra_tracked)
    return Ledger(tmp_path, tracked=tracked, commit_of=lambda rel: "abc12345", dirty=lambda rel: False)


def test_throwaway_ledger_renders_every_kind_of_ref(tmp_path):
    led = make_repo(tmp_path)
    groups, rows = led.render_all()
    assert rows[0].number == "Arm A 20.5 [18.0, 23.0]; study 12.5 [10.0, 15.0]; 3 files; 2 items; NULL +0.64."
    assert rows[1].label == "PENDING"
    assert led.check() != []                      # the blocks of the README are still empty
    led.write()
    assert led.check() == []
    text = (tmp_path / "docs/writeup/README.md").read_text()
    assert "| CLA01 | A claim about arm A" in text and "Rows that state a negative or null result: CLA02." in text
    assert (tmp_path / wl.CSV_REL).read_text().startswith("id,group,label,negative_or_null,claim")
    assert "data/t.csv,abc12345,CLA01" in (tmp_path / wl.SOURCES_REL).read_text()


def edit(rows: str, old: str, new: str) -> str:
    assert old in rows, old
    return rows.replace(old, new)


@pytest.mark.parametrize("old,new,msg", [
    ("where: {arm: A}", "where: {arm: B}", "selects 2 rows"),                 # two rows
    ("where: {arm: A}", "where: {arm: Z}", "selects 0 rows"),                 # no row
    ("where: {arm: A}", "where: {color: A}", "column 'color'"),               # unknown column
    ("{median:.1f}", "{medain:.1f}", "does not have"),                         # unknown field
    (r"re: '^\| x \| (<CI>) \|'", r"re: '^\| (x|y) \| (<CI>) \|'", "matches 2 times"),     # a regex that matches twice
    (r"re: '^\| x \| (<CI>) \|'", r"re: '^\| z \|'", "matches 0 times"),
    ("path: files, fmt", "path: nope, fmt", "does not exist"),                 # a path that is not in the json
    ("claim: A claim about arm A with H1 and section 3.", "claim: A claim about arm A with 42 plates.", "typed numbers"),
    ('number: "Arm A {a};', 'number: "Arm A 20.5 {a};', "typed numbers"),
    ('number: "Arm A {a};', 'number: "Arm A {zz} {a};', "placeholder without a ref"),
    ("label: development", "label: proven", "is not one of"),
    ("id: CLA01", "id: CLA1", "must look like"),
    ("id: CLA02", "id: CLA01", "duplicate row id"),
    ("group: A\n    negative", "group: B\n    negative", "unknown group"),
    ("pending: [docs/later.md]", "pending: []", "names the file"),
    ("`docs/writeup/KIT.md` section 1.4, table T-V4a; `docs/study.md`", "`docs/study.md`", "no kit file"),
    ("section 1.4", "section 9.9", "is not a heading"),
    ("table T-V4a", "table T-V9z", "no caption"),
    ('`docs/study.md`"\n    limit', '`docs/missing.txt`"\n    limit', "not a tracked file"),
])
def test_each_rule_is_enforced(tmp_path, old, new, msg):
    led = make_repo(tmp_path, edit(ROWS, old, new))
    with pytest.raises(LedgerError) as exc:
        led.render_all()
    assert msg in str(exc.value)


def test_a_ref_used_only_in_the_limit_is_legal(tmp_path):
    rows = edit(ROWS, 'number: "Arm A {a}; study', 'number: "Arm A; study')
    rows = edit(rows, "limit: Simulated only.", "limit: Simulated only, arm A {a}.")
    _, out = make_repo(tmp_path, rows).render_all()
    assert out[0].limit == "Simulated only, arm A 20.5 [18.0, 23.0]."


def test_unused_ref_is_refused(tmp_path):
    rows = edit(ROWS, "number: \"Arm A {a};", "number: \"Arm A;")
    rows = edit(rows, "{k} files", "files")
    with pytest.raises(LedgerError) as exc:
        make_repo(tmp_path, rows).render_all()
    assert "never used" in str(exc.value)


def test_a_missing_value_is_never_written(tmp_path):
    rows = edit(ROWS, "where: {arm: A}", "where: {arm: C}")
    with pytest.raises(LedgerError) as exc:
        make_repo(tmp_path, rows).render_all()
    assert "cannot be applied" in str(exc.value)


def test_untracked_source_is_refused(tmp_path):
    led = make_repo(tmp_path)
    led.tracked.discard("data/t.csv")
    with pytest.raises(LedgerError) as exc:
        led.render_all()
    assert "not tracked" in str(exc.value)


def test_a_number_the_kit_does_not_print_is_refused(tmp_path):
    kit = KIT.replace("20.5 [18.0, 23.0]", "20.6 [18.0, 23.0]")
    with pytest.raises(LedgerError) as exc:
        make_repo(tmp_path, kit=kit).render_all()
    assert "not printed together" in str(exc.value)


def test_numbers_printed_in_another_order_are_refused(tmp_path):
    kit = KIT.replace("12.5 [10.0, 15.0]", "12.5 [15.0, 10.0]")
    with pytest.raises(LedgerError):
        make_repo(tmp_path, kit=kit).render_all()


def test_a_prefix_of_a_longer_number_is_not_a_match(tmp_path):
    kit = KIT.replace("20.5 [18.0, 23.0]", "20.55 [18.0, 23.0]")
    with pytest.raises(LedgerError):
        make_repo(tmp_path, kit=kit).render_all()


def test_kit_false_is_refused_outside_pending_rows(tmp_path):
    rows = edit(ROWS, 'where: {arm: A}, fmt: "{median:.1f} [{lo:.1f}, {hi:.1f}]"}', 'where: {arm: A}, kit: false, fmt: "{median:.1f} [{lo:.1f}, {hi:.1f}]"}')
    with pytest.raises(LedgerError) as exc:
        make_repo(tmp_path, rows).render_all()
    assert "PENDING rows only" in str(exc.value)


def test_a_block_edited_by_hand_is_found_and_write_repairs_it(tmp_path):
    led = make_repo(tmp_path)
    led.write()
    readme = tmp_path / "docs/writeup/README.md"
    readme.write_text(readme.read_text().replace("Arm A 20.5", "Arm A 20.6"))
    problems = led.check()
    assert any("ledger_A" in p for p in problems)
    led.write()
    assert led.check() == []


def test_the_outline_must_cite_every_row_and_only_rows(tmp_path):
    led = make_repo(tmp_path, readme=README.replace("CLA01 and CLA02", "CLA01 and CLA09"))
    led.write()
    problems = led.check()
    assert any("CLA09" in p and "not a row" in p for p in problems)
    assert any("CLA02" in p and "not cited" in p for p in problems)


def test_write_refuses_a_source_with_uncommitted_changes(tmp_path):
    led = make_repo(tmp_path)
    led.dirty = lambda rel: rel == "data/t.csv"
    with pytest.raises(LedgerError) as exc:
        led.write()
    assert "uncommitted" in str(exc.value)
    led.write(allow_dirty=True)


def test_sources_file_follows_the_commit_of_a_source(tmp_path):
    led = make_repo(tmp_path)
    led.write()
    led.commit_of = lambda rel: "def67890"
    assert any("ledger_sources.csv" in p for p in led.check())


def test_block_markers_must_pair(tmp_path):
    with pytest.raises(LedgerError):
        Ledger.split_blocks("<!-- block: x -->\ntext\n")
    with pytest.raises(LedgerError):
        Ledger.split_blocks("<!-- block: x -->\n<!-- end: y -->\n")
    assert Ledger.split_blocks("a\n<!-- block: x -->\nt\n<!-- end: x -->\n") == {"x": (2, 3)}


def test_the_kit_token_rule_reads_signs_and_boundaries():
    toks = wl.number_tokens("+0.2 [-0.2, +1.3] and 19.6 %, L3 12.44, CONFIRM-1")
    assert toks[:5] == ["0.2", "-0.2", "1.3", "19.6", "12.44"]
    assert wl.tokens_in_text(["0.2", "-0.2"], "change +0.2 [-0.2, +1.3]")
    assert not wl.tokens_in_text(["0.2", "-0.2"], "change +0.2 [0.2, +1.3]")          # the sign matters
    assert not wl.tokens_in_text(["19.6"], "19.65 and 119.6")                          # no prefix or suffix matches
    assert wl.tokens_in_text(["1209"], "of the 1209.")                                 # a full stop after a number is fine
    assert not wl.tokens_in_text(["1", "2"], "1 " + "x" * 600 + " 2")                  # near each other


# --------------------------------------------------------------------------- the pointers of the outline

FIGS = "# Figures\n\n**P1: a**\n\n**P2a: b**\n\n**P2b: c**\n\n**P3: d**\n\n| id | chart |\n|---|---|\n| C13 | slot |\n"


def pointer_ledger(tmp_path: Path, line: str) -> Ledger:
    readme = README.replace("The outline cites CLA01 and CLA02.", "The outline cites CLA01 and CLA02.\n\n" + line)
    led = make_repo(tmp_path, readme=readme, extra_files={"docs/writeup/FIGURES.md": FIGS})
    led.write()
    return led


@pytest.mark.parametrize("line", [
    "* (b) `KIT.md` section 1.4 (T-V4a); `docs/study.md` section 77; figures P1 to P3, C13.",
    "* (b) `KIT.md` sections 1 and 1.4, table T-V4 and T-V4a to T-V4a; figure P2a.",
    "* (b) `docs/other.md` section 12 and Part 9; `KIT.md` section 1.",
])
def test_pointers_that_resolve_pass(tmp_path, line):
    assert pointer_ledger(tmp_path, line).check() == []


@pytest.mark.parametrize("line,msg", [
    ("* (b) `KIT.md` section 2.9.", "section 2.9 is not a heading"),
    ("* (b) `KIT.md` sections 1.4 and 7.", "section 7 is not a heading"),
    ("* (b) `KIT.md` section 1.4 (T-V9).", "table id T-V9"),
    ("* (b) figures P1 to P3, P4.", "figure P4"),
    ("* (b) figures C12.", "figure C12"),
    ("* (b) `KIT.md` Part 3.", "Part 3 is not a heading"),
])
def test_a_pointer_that_does_not_resolve_is_found(tmp_path, line, msg):
    problems = pointer_ledger(tmp_path, line).check()
    assert any(msg in p for p in problems), problems


def test_pointer_ranges_list_every_member():
    assert wl.expand_numbers("1.1 to 1.3, 1.5, 2.1 to 2.2") == ["1.1", "1.2", "1.3", "1.5", "2.1", "2.2"]
    assert wl.expand_numbers("1 to 3 and 14") == ["1", "2", "3", "14"]
    assert wl.expand_numbers("1.9 to 2.1") == ["1.9", "2.1"]                          # different parents: endpoints only
    pat = r"(?P<pre>T-[A-Z])(?P<num>\d+)(?P<let>[a-z]?)"
    assert wl.expand_ids("T-V4a to T-V4d, T-V6", pat) == ["T-V4a", "T-V4b", "T-V4c", "T-V4d", "T-V6"]
    assert wl.expand_ids("T-V1 to T-V3", pat) == ["T-V1", "T-V2", "T-V3"]


def test_the_committed_outline_names_only_existing_sections_tables_and_figures():
    led = Ledger()
    assert led.pointer_problems((ROOT / wl.README_REL).read_text()) == []
