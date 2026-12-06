"""Tests of pipeline/tools/doc_notes_indep_check.py, the number check of the three dated notes on the independent re-derivations
(docs/S3D_EASY.md 3.8 and 7.10, docs/S3D_FIT.md 1A).

The tool renders each note from a template whose numbers are bound to the independent checks' result files and requires that the note in its document equals the render.
These tests require that the committed documents pass, that a changed number in a copy of a note is caught, that a changed value in a copy of a source file is caught (the
note then no longer equals the render, or a fact the wording relies on fails), that the lint finds a typed number, and that the time in the heading is the only free part.
Run niced: PYTHONPATH=pipeline:. nice -n 10 python3 -m pytest -q -p no:cacheprovider pipeline/tests/test_doc_notes_indep_check.py
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pandas as pd
import pytest

from tools import doc_notes_indep_check as D

SOURCES = {
    "dev": ["verdict.json", "freeze_check.json", "mutation_check.json", "label_stability.csv", "readings_sensitivity.csv", "indep_report.md"],
    "test": ["verdict.json", "mutation_check.json", "tests_summary.json", "statements.csv", "item3_intervals.csv", "reading_table.csv", "seed_summary.csv", "indep_report.md"],
    "ceil": ["verdict.json", "mutation_check.json", "tests_summary.json", "part2_interval_robustness.csv", "part2_A2_pruning_robustness.csv", "part2_single_median_robustness.csv",
             "part6_sentences.csv", "part7_git_facts.json", "indep_report.md"],
}
HAVE = all((D.default_paths()[k] / n).exists() for k, names in SOURCES.items() for n in names) and all(D.default_paths()[k].exists() for k in ("easy", "fit", "vol"))
needs_files = pytest.mark.skipif(not HAVE, reason="the independent checks' files or the documents are not present")


def copies(tmp_path: Path) -> dict:
    """Paths whose three source folders and three documents are copies (the repo for git stays the real one)."""
    P = D.default_paths()
    for key, names in SOURCES.items():
        dst = tmp_path / key
        dst.mkdir()
        for n in names:
            shutil.copy(P[key] / n, dst / n)
        P[key] = dst
    for key in ("easy", "fit", "vol"):
        dst = tmp_path / f"{key}.md"
        shutil.copy(P[key], dst)
        P[key] = dst
    return P


def change_in_note(P: dict, nid: str, pattern: str, repl) -> None:
    """Change the first match of pattern inside the note nid of its document copy."""
    spec = D.TEMPLATES[nid]
    path = Path(P[spec["doc"]])
    text = path.read_text()
    blk = D.block(text, "^" + re.escape(spec["head"]), spec["level"])
    assert blk is not None
    new_blk, n = re.subn(pattern, repl, blk, count=1)
    assert n == 1 and new_blk != blk
    path.write_text(text.replace(blk, new_blk, 1))


def bump(m):
    return m.group(1) + str(int(m.group(2)) + 1)


def only_not_equal(res: dict, nid: str) -> bool:
    return (not res["ok"]) and (not res["notes"][nid]["equal"]) and all(res["notes"][o]["equal"] for o in res["notes"] if o != nid)


@needs_files
def test_the_committed_documents_equal_the_rendered_notes_and_every_fact_holds(tmp_path):
    res = D.check(D.default_paths(), out=tmp_path / "out", verbose=False)
    assert res["facts_failed"] == [] and all(i["found"] and i["equal"] for i in res["notes"].values()) and all(v == [] for v in res["lint_leftovers"].values()) and res["ok"]
    assert res["n_claims"] > 150 and res["n_facts"] > 50 and res["unused_values"] == []
    claims = pd.read_csv(tmp_path / "out/claims.csv", keep_default_na=False)
    assert set(claims["status"]) == {"ok"} and {"n1", "n2", "n3"} <= set(claims["note"])
    assert json.loads((tmp_path / "out/check.json").read_text())["ok"] is True


def test_every_number_of_the_templates_is_bound_or_allowed():
    for nid, spec in D.TEMPLATES.items():
        assert D.lint(spec["text"]) == [], nid
    assert not any(ln.lstrip().startswith("|") for ln in D.N2.split("\n")), "section 7 of S3D_EASY must keep its number of tables: note 7.10 has no table"


def test_the_lint_flags_a_typed_number_and_leaves_names_and_placeholders_alone():
    assert D.lint("A typed number 12.5 in the text") == ["12.5"]
    assert D.lint("It compared <<d_n>> numbers (<<d_p1>>).") == []
    assert D.lint("T1 = S_mid|w0.75, SAM8/V_tight, lidar_v3b, includes 0, the 2.5 % that would put") == []
    assert D.lint("the lower end is 0.0125 points above 0") == ["0.0125"]
    assert D.lint("one of 3 table files") == ["3"]
    assert D.lint("<<q:S03>>S03 (1.2, \"x\"): 7 of 46 items lose 4.3 %.<</q>> and 9 more") == ["9"]


@needs_files
def test_the_time_in_the_heading_is_the_only_free_part(tmp_path):
    P = copies(tmp_path)
    change_in_note(P, "n1", r"(Note of 2026-12-06 )(\d\d):\d\d", lambda m: m.group(1) + "03:07")
    res = D.check(P, verbose=False)
    assert res["ok"] and res["notes"]["n1"]["time"] == "03:07"
    P2 = copies(tmp_path / "b") if (tmp_path / "b").mkdir() is None else None
    change_in_note(P2, "n1", r"(Note of 2026-)(\d\d)", lambda m: m.group(1) + "13")
    assert not D.check(P2, verbose=False)["ok"]


@needs_files
@pytest.mark.parametrize("nid", ["n1", "n2", "n3"])
def test_a_changed_number_in_a_copy_of_a_note_is_caught(tmp_path, nid):
    P = copies(tmp_path)
    change_in_note(P, nid, r"(It compared )(\d+)", bump)
    res = D.check(P, verbose=False)
    assert only_not_equal(res, nid) and res["facts_failed"] == [] and "diff" in res["notes"][nid]


CHANGES = [("n1", r"(sd )0\.0258", r"\g<1>0.0259"), ("n1", r"about \[-0\.008", "about [-0.009"), ("n2", r"item 3 of the report", "item 4 of the report"), ("n2", r"7\.10 Independent", "7.11 Independent"),
           ("n3", r"V_close 40\.1", "V_close 40.2"), ("n3", r"Commit 7c961f52", "Commit 8c961f52")]


@needs_files
@pytest.mark.parametrize("nid, pattern, repl", CHANGES)
def test_a_changed_digit_or_word_anywhere_in_a_copy_of_a_note_is_caught(tmp_path, nid, pattern, repl):
    P = copies(tmp_path)
    change_in_note(P, nid, pattern, repl) if "7.10 Independent" not in pattern else None
    if "7.10 Independent" in pattern:                               # the heading itself: the note is then not found under its heading
        path = Path(P["easy"])
        path.write_text(path.read_text().replace("### 7.10 Independent", "### 7.11 Independent", 1))
        res = D.check(P, verbose=False)
        assert not res["ok"] and not res["notes"]["n2"]["found"]
        return
    res = D.check(P, verbose=False)
    assert only_not_equal(res, nid)


@needs_files
def test_a_changed_value_in_a_copy_of_a_source_file_is_caught(tmp_path):
    # DEV: the number of numbers compared
    P = copies(tmp_path / "a") if (tmp_path / "a").mkdir() is None else None
    v = json.loads((P["dev"] / "verdict.json").read_text())
    v["n_compared"] += 1
    (P["dev"] / "verdict.json").write_text(json.dumps(v))
    assert only_not_equal(D.check(P, verbose=False), "n1")
    # TEST: the exact probability of C1 - R0 with GT masks (a cell of reading_table.csv)
    P = copies(tmp_path / "b") if (tmp_path / "b").mkdir() is None else None
    r = pd.read_csv(P["test"] / "reading_table.csv", keep_default_na=False)
    i = r[(r["name"] == "C1-R0") & (r["group"] == "all") & (r["pop"] == "all") & (r["masks"] == "gt")].index[0]
    r.loc[i, "p_ge0"] = 0.0261
    r.to_csv(P["test"] / "reading_table.csv", index=False)
    res = D.check(P, verbose=False)
    assert not res["ok"] and not res["notes"]["n2"]["equal"] and res["notes"]["n1"]["equal"] and res["notes"]["n3"]["equal"]
    # CEIL: the share of replicates of V_close above plane closing
    P = copies(tmp_path / "c") if (tmp_path / "c").mkdir() is None else None
    a = pd.read_csv(P["ceil"] / "part2_A2_pruning_robustness.csv")
    a.loc[a["composition"] == "V_close", "share_of_replicates_above_plane"] = 0.41
    a.to_csv(P["ceil"] / "part2_A2_pruning_robustness.csv", index=False)
    assert only_not_equal(D.check(P, verbose=False), "n3")


@needs_files
def test_a_changed_fact_the_wording_relies_on_is_caught(tmp_path):
    # a statement that no longer reads "does not hold"
    P = copies(tmp_path / "a") if (tmp_path / "a").mkdir() is None else None
    s = pd.read_csv(P["test"] / "statements.csv", keep_default_na=False)
    s.loc[0, "verdict"] = "holds"
    s.to_csv(P["test"] / "statements.csv", index=False)
    res = D.check(P, verbose=False)
    assert not res["ok"] and any("six statements" in f for f in res["facts_failed"])
    # a class that is not the one the note names (item 3 of the test report, row 4)
    P = copies(tmp_path / "b") if (tmp_path / "b").mkdir() is None else None
    t = pd.read_csv(P["test"] / "item3_intervals.csv", keep_default_na=False)
    t.loc[3, "label_robust"] = "edge"
    t.to_csv(P["test"] / "item3_intervals.csv", index=False)
    res = D.check(P, verbose=False)
    assert not res["ok"] and res["facts_failed"]
    # a sentence verdict of the ceilings report
    P = copies(tmp_path / "c") if (tmp_path / "c").mkdir() is None else None
    c = pd.read_csv(P["ceil"] / "part6_sentences.csv", keep_default_na=False)
    c.loc[c["id"] == "S15", "verdict"] = "supported"
    c.to_csv(P["ceil"] / "part6_sentences.csv", index=False)
    res = D.check(P, verbose=False)
    assert not res["ok"] and any("S15" in f for f in res["facts_failed"])
    # the DEV label stability: the number of seeds with a lower end at or below 0 no longer agrees with verdict.json
    P = copies(tmp_path / "d") if (tmp_path / "d").mkdir() is None else None
    ls = pd.read_csv(P["dev"] / "label_stability.csv", keep_default_na=False)
    ls.loc[0, "seeds_null"] = int(ls.loc[0, "seeds_null"]) + 1
    ls.to_csv(P["dev"] / "label_stability.csv", index=False)
    res = D.check(P, verbose=False)
    assert not res["ok"] and any("label_stability" in f for f in res["facts_failed"])


@needs_files
def test_a_changed_quote_block_of_note_3_is_caught(tmp_path):
    P = copies(tmp_path)
    change_in_note(P, "n3", r"(true at the median; at rung NP )(\d)", lambda m: m.group(1) + "8")
    res = D.check(P, verbose=False)
    assert only_not_equal(res, "n3")
    c = pd.DataFrame(D.sentence_blocks(D.build(P), P, D.N3.replace("at rung NP 7 of 46", "at rung NP 8 of 46")))
    assert not c.empty and (c["status"] != "ok").any() and (c[c["placeholder"] != "q:S03"]["status"] == "ok").all()
