"""scripts/tools/par_build_index.py: number matching, audit counts, table rendering (index and audit summary), --check on
synthetic repositories."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "par_build_index", Path(__file__).resolve().parents[2] / "scripts" / "tools" / "par_build_index.py")
PBI = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(PBI)


def _record(sid, **kw):
    r = {"id": sid, "title": f"Title {sid}", "group": "capture, geometry, volume", "docs": [f"docs/{sid.upper()}.md"],
         "status": "final", "adopted_in_frozen1": "no", "scope": "mixed", "headline": "Median APE 13.3 on 66 items.",
         "stale_header": False, "last_change": "2026-12-03", "numbers_checked_in_doc": "yes"}
    r.update(kw)
    return r


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "worktrees" / "repo"          # like .claude/worktrees/<this worktree>: siblings are other worktrees
    (root / "docs").mkdir(parents=True)
    claims = root / "results" / "par_claims"
    claims.mkdir(parents=True)
    monkeypatch.setattr(PBI, "ROOT", root)
    monkeypatch.setattr(PBI, "CLAIMS", claims)
    monkeypatch.setattr(PBI, "STUDIES", claims / "studies.json")
    (root / "docs" / "ALPHA.md").write_text("table: APE 13.3 [9.8, 18.9]\n66 items\n", encoding="utf-8")
    (root / "docs" / "BETA.md").write_text("nothing here\n", encoding="utf-8")
    return root


def _write(repo, studies, audits=None):
    claims = repo / "results" / "par_claims"
    (claims / "studies.json").write_text(json.dumps(studies), encoding="utf-8")
    for name, data in (audits or {}).items():
        (claims / f"{name}.json").write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


def _claim(i, verdict, doc="docs/ALPHA.md", line=1, **kw):
    c = {"id": f"c{i}", "doc": doc, "line": line, "quote": f"quote {i}", "verdict": verdict, "reason": f"reason {i}",
         "plates_only": "same", "proposed_banner": None}
    c.update(kw)
    return c


def _audit(sid, claims, **kw):
    a = {"study": sid, "docs": [f"docs/{sid.upper()}.md"], "status": "adopted", "one_line": f"One line of {sid}.", "claims": claims}
    a.update(kw)
    return a


def _cells(line):
    """The cells of one markdown table row (pipes escaped with a backslash do not split)."""
    return [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]


def test_number_matching():
    assert PBI.has_number("APE -13.3 %", "13.3")
    assert PBI.has_number(PBI.norm_text("1,209 items"), "1209")
    assert not PBI.has_number("APE 13.30", "13.3")
    assert not PBI.has_number("APE 113.3", "13.3")
    assert not PBI.has_number("APE 13.31", "13.3")
    assert not PBI.has_number("0.66 items", "66")
    assert PBI.norm_text("1,209 and −3.3") == "1209 and -3.3"
    assert PBI.checkable_numbers("T2 vs P8a: 13.3 [-9.3, +1.8], FROZEN-1 on 66 items, SAM 3") == ["13.3", "9.3", "1.8", "66"]


def test_audit_summary():
    claims = [{"id": i, "verdict": v} for i, v in enumerate(
        ["HOLDS", "HOLDS", "HOLDS_PLATES_DIFFER", "OVERSTATED", "UNTRACEABLE"])]
    assert PBI.audit_summary({"claims": claims}) == "5 claims: 2 hold, 1 hold (plates differ), 1 overstated, 1 untraceable"
    assert PBI.audit_summary({"claims": claims[:1]}) == "1 claim: 1 hold"
    assert PBI.audit_summary({"claims": []}) == "0 claims"
    assert PBI.audit_summary({"claims": [{"id": 1, "verdict": "MAYBE"}]}).endswith("1 other")


def test_render_audited_and_not(repo):
    studies = [_record("alpha", stale_header=True), _record("beta", docs=["docs/BETA.md"], headline="No numbers.",
                                                           numbers_checked_in_doc="none", group="older and reference")]
    audit = {"study": "alpha", "docs": ["docs/ALPHA.md"], "status": "null result", "one_line": "Audited one-liner.",
             "claims": [{"id": "c1", "verdict": "HOLDS"}, {"id": "c2", "verdict": "WRONG"}]}
    _write(repo, studies, {"alpha": audit})
    text = PBI.render(studies, PBI.load_audits(), "2026-12-04", repo / "docs" / "INDEX.md")
    assert "Generated 2026-12-04" in text and "2 studies, 1 audited by 1 audit file (2 claims)" in text
    assert "[SUMMARY.md](../results/par_claims/SUMMARY.md)" in text
    row_a = next(l for l in text.splitlines() if "(`alpha`)" in l)
    assert "Audited one-liner." in row_a and "Median APE" not in row_a
    assert "2 claims: 1 hold, 1 wrong" in row_a and "[file](../results/par_claims/alpha.json)" in row_a
    # the Status cell is the study's own word; the audit's own word (another vocabulary) is in the Audit cell
    assert "| final (header stale) |" in row_a and "(audit:" not in row_a and "[ALPHA.md](ALPHA.md)" in row_a
    assert "audit status: null result" in row_a and "shared audit" not in row_a
    row_b = next(l for l in text.splitlines() if "(`beta`)" in l)
    assert "not audited" in row_b and "No numbers." in row_b
    assert text.index("## Capture, geometry, volume") < text.index("## Older and reference")


def test_check_reports_problems(repo):
    studies = [_record("alpha"),
               _record("alpha"),                                                   # duplicate id
               _record("gone", docs=["docs/GONE.md"], numbers_checked_in_doc="none", headline="No numbers."),
               _record("beta", docs=["docs/BETA.md"]),                             # 13.3 / 66 are not in BETA.md
               _record("wordy", docs=["docs/BETA.md"], headline=" ".join(["w"] * 41), numbers_checked_in_doc="none"),
               _record("badstatus", status="done", docs=["docs/BETA.md"])]
    audits = {"alpha": {"study": "alpha", "one_line": "x", "claims": [{"id": 1, "verdict": "MAYBE"}]},
              "ghost": {"study": "ghost", "one_line": "x", "claims": []},
              "broken": "{not json"}
    _write(repo, studies, audits)
    errors, warns = PBI.check(studies, PBI.load_audits())
    joined = "\n".join(errors)
    for needle in ("alpha: duplicate id", "gone: document docs/GONE.md not found", "beta: headline numbers not found",
                   "wordy: headline has 41 words", "badstatus: status 'done'", "verdict outside the list",
                   "ghost.json: audit id 'ghost' is not the id or the \"audit\" field of any study",
                   "broken.json: unreadable"):
        assert needle in joined, needle
    clean = [_record("alpha")]
    _write(repo, clean)
    (repo / "docs" / "BETA.md").unlink()
    assert PBI.check(clean, {}) == ([], [])


def test_audit_docs_mismatch_and_uncovered_docs_are_warnings(repo):
    studies = [_record("alpha")]
    audit = {"study": "alpha", "docs": ["docs/OTHER.md"], "status": "withdrawn", "one_line": "x", "claims": []}
    _write(repo, studies, {"alpha": audit})
    errors, warns = PBI.check(studies, PBI.load_audits())
    assert errors == []
    text = "\n".join(warns)
    assert "audit docs" in text and "docs/BETA.md: not listed" in text
    assert "status" not in text         # the audit's 'withdrawn' is its own word, not compared with the study's 'final'


def test_annotated_audit_paths_are_compared_by_their_path_part(repo):
    studies = [_record("alpha")]
    audit = {"study": "alpha", "docs": ["docs/ALPHA.md (longer version on branch x, 433 lines)"], "status": "final",
             "one_line": "x", "claims": []}
    _write(repo, studies, {"alpha": audit})
    (repo / "docs" / "BETA.md").unlink()
    assert PBI.check(studies, PBI.load_audits()) == ([], [])


def test_side_branch_documents_are_looked_up_in_the_worktree(repo):
    wt = repo.parent / "wt-x" / "docs"
    wt.mkdir(parents=True)
    (wt / "SIDE.md").write_text("exact 36.6\n", encoding="utf-8")
    ok = _record("side", group="side branches", docs=["docs/SIDE.md"], branch="exp/x", worktree="wt-x", headline="Exact 36.6.")
    lost = _record("lost", group="side branches", docs=["docs/SIDE.md"], branch="exp/y", worktree="wt-y", headline="Exact 36.6.")
    nobranch = _record("nob", group="side branches", docs=["docs/SIDE.md"], headline="Exact 36.6.")
    errors, _ = PBI.check([ok, lost, nobranch], {})
    joined = "\n".join(errors)
    assert "side:" not in joined
    assert "lost: worktree 'wt-y' not found" in joined and "nob: a side-branch record needs" in joined


def test_worktree_dir_from_the_main_checkout(tmp_path, monkeypatch):
    main = tmp_path / "main"
    (main / ".claude" / "worktrees" / "wt-z").mkdir(parents=True)
    (tmp_path / "wt-z").mkdir()                       # a stray directory next to the main checkout must not be taken
    monkeypatch.setattr(PBI, "ROOT", main)
    assert PBI.worktree_dir("wt-z") == main / ".claude" / "worktrees" / "wt-z"
    assert PBI.worktree_dir("nope") is None


def test_sealed_document_is_never_read(repo):
    (repo / "docs" / "CONFIRM_PREREG.md").write_text("999\n", encoding="utf-8")
    rec = _record("prereg", docs=["docs/CONFIRM_PREREG.md"], headline="Sealed list has 285 scenes.")
    errors, _ = PBI.check([rec], {})
    assert errors == []                       # 285 is not in the file, but the tool must not open it to find out
    assert PBI.doc_lines(rec) == []
    assert "never opened" in "\n".join(PBI.evidence(rec))


def test_evidence_shows_the_line_and_the_missing_numbers(repo):
    rec = _record("alpha", headline="APE 13.3 on 66 items; also 77.7.")
    _write(repo, [rec])
    out = "\n".join(PBI.evidence(rec))
    assert "ALPHA.md:1" in out and "MISSING 77.7" in out


def test_main_writes_the_index_and_check_sets_the_exit_code(repo, capsys):
    _write(repo, [_record("alpha")])
    out = repo / "docs" / "INDEX.md"
    assert PBI.main(["--date", "2026-12-04", "--out", str(out)]) == 0
    assert "(`alpha`)" in out.read_text(encoding="utf-8") and not (repo / "docs" / "INDEX.md.tmp").exists()
    assert (repo / "results" / "par_claims" / "SUMMARY.md").exists()      # written by the same run (no audit: empty tables)
    assert PBI.main(["--check"]) == 0                          # docs/BETA.md is listed by no study: a warning only
    assert "docs/BETA.md: not listed by any study" in capsys.readouterr().out
    _write(repo, [_record("alpha", status="done")])
    assert PBI.main(["--check"]) == 1
    assert PBI.main(["--date", "yesterday"]) == 2


# ----------------------------------------------------------------------------------------------------------------------
# audits shared by several studies ("audit" field), status vocabularies
# ----------------------------------------------------------------------------------------------------------------------
def test_a_shared_audit_is_named_by_the_audit_field_and_shown_on_every_row(repo):
    (repo / "docs" / "GAMMA.md").write_text("table: APE 13.3\n66 items\n", encoding="utf-8")
    nonum = dict(headline="No numbers.", numbers_checked_in_doc="none")
    studies = [_record("alpha", audit="pair"), _record("gamma", audit="pair", docs=["docs/GAMMA.md"]),
               _record("beta", docs=["docs/BETA.md"], **nonum)]
    audit = _audit("pair", [_claim(1, "HOLDS"), _claim(2, "WRONG"), _claim(3, "OVERSTATED")], status="report-only",
                   docs=["docs/ALPHA.md", "docs/GAMMA.md"], one_line="Pair one-liner.")
    _write(repo, studies, {"pair": audit})
    # no unknown audit id; the audit's documents are the union of those of the studies that share it
    assert PBI.check(studies, PBI.load_audits()) == ([], [])
    text = PBI.render(studies, PBI.load_audits(), "2026-12-04", repo / "docs" / "INDEX.md")
    row = {sid: next(l for l in text.splitlines() if f"(`{sid}`)" in l) for sid in ("alpha", "gamma", "beta")}
    for sid in ("alpha", "gamma"):
        assert "3 claims: 1 hold, 1 overstated, 1 wrong" in row[sid] and "Pair one-liner." in row[sid]
        assert "[file](../results/par_claims/pair.json)" in row[sid] and "shared audit: pair" in row[sid]
        assert "audit status: report-only" in row[sid] and "| final |" in row[sid]      # the study's own status stays
    assert "shared audit" not in row["beta"] and "not audited" in row["beta"]
    assert "3 studies, 2 audited by 1 audit file (3 claims)" in text                   # claims of a shared audit: once


def test_audit_field_must_name_an_existing_file_and_every_file_must_be_used(repo):
    studies = [_record("alpha", audit="nofile"), _record("beta", docs=["docs/ALPHA.md"], audit="pair"),
               _record("gamma", docs=["docs/ALPHA.md"], audit="Bad Id"), _record("delta", docs=["docs/ALPHA.md"], audit=["x"])]
    _write(repo, studies, {"pair": _audit("pair", []), "ghost": _audit("ghost", [])})
    errors, _ = PBI.check(studies, PBI.load_audits())
    joined = "\n".join(errors)
    assert "alpha: audit 'nofile' names no file results/par_claims/nofile.json" in joined
    assert "gamma: audit 'Bad Id' must match" in joined and "delta: audit ['x'] must match" in joined
    assert "ghost.json: audit id 'ghost' is not the id or the \"audit\" field of any study" in joined
    assert "pair.json" not in joined                       # used through the audit field of beta


def test_both_status_vocabularies_are_accepted(repo):
    assert set(PBI.AUDIT_STATUSES) != set(PBI.STATUSES)
    for name in ("ALPHA.md", "BETA.md"):
        (repo / "docs" / name).unlink()
    studies, audits = [], {}
    for i in range(max(len(PBI.STATUSES), len(PBI.AUDIT_STATUSES))):      # every word of both lists, paired at will
        doc = f"docs/S{i}.md"
        (repo / doc).write_text("APE 13.3 on 66 items\n", encoding="utf-8")
        studies.append(_record(f"s{i}", status=PBI.STATUSES[i % len(PBI.STATUSES)], docs=[doc]))
        audits[f"s{i}"] = _audit(f"s{i}", [], status=PBI.AUDIT_STATUSES[i % len(PBI.AUDIT_STATUSES)], docs=[doc])
    _write(repo, studies, audits)
    assert PBI.check(studies, PBI.load_audits()) == ([], [])             # a different word on each side is no finding
    audits["s0"]["status"] = PBI.STATUSES[0]                             # the study list's own word is accepted in an audit
    audits["s1"]["status"] = "done"                                      # in neither list: a warning
    _write(repo, studies, audits)
    errors, warns = PBI.check(studies, PBI.load_audits())
    assert errors == [] and len(warns) == 1 and "s1.json: status 'done' is in neither status list" in warns[0]
    assert PBI.structure_problems(_record("x", status=PBI.AUDIT_STATUSES[0]))   # a study's status stays in its own list
    text = PBI.render(studies, PBI.load_audits(), "2026-12-04", repo / "docs" / "INDEX.md")
    row = _cells(next(l for l in text.splitlines() if "(`s0`)" in l))
    assert row[3] == PBI.STATUSES[0] and f"audit status: {PBI.STATUSES[0]}" in row[6]


# ----------------------------------------------------------------------------------------------------------------------
# results/par_claims/SUMMARY.md
# ----------------------------------------------------------------------------------------------------------------------
def test_summary_has_a_row_per_audit_and_a_total_row(repo):
    nonum = dict(docs=["docs/BETA.md"], headline="No numbers.", numbers_checked_in_doc="none")
    studies = [_record("alpha"), _record("beta", audit="pair", **nonum), _record("gamma", audit="pair", **nonum)]
    audits = {"alpha": _audit("alpha", [_claim(1, "HOLDS"), _claim(2, "HOLDS"), _claim(3, "WRONG")], one_line="A line | with a pipe."),
              "pair": _audit("pair", [_claim(4, "HOLDS_PLATES_DIFFER"), _claim(5, "SUPERSEDED")], status="report-only",
                             docs=["docs/BETA.md (longer version on branch x)", "docs/GAMMA.md"], one_line="Pair line.")}
    _write(repo, studies, audits)
    out = repo / "results" / "par_claims" / "SUMMARY.md"
    text = PBI.render_summary(studies, PBI.load_audits(), "2026-12-04", out)
    # (c) the header: what it is, the method file, no document edited, the date
    head = text.split("## Audits")[0]
    assert "Generated 2026-12-04" in head and "`results/par_claims/README.md`" in head and "No document was edited" in head
    table = text.split("## Audits")[1].split("## Claims that are not")[0]
    rows = [_cells(l) for l in table.splitlines() if l.startswith("|")]
    verdicts = [v for v, _ in PBI.VERDICTS]
    assert rows[0] == ["Study", "Documents", "Audit status", "Claims", *verdicts, "One line"]       # no "other" column
    alpha, pair, total = rows[2], rows[3], rows[4]
    assert alpha[0] == "[`alpha`](alpha.json)" and alpha[1] == "`docs/ALPHA.md`" and alpha[2] == "adopted"
    assert pair[0] == "[`pair`](pair.json) (studies `beta`, `gamma`)" and pair[2] == "report-only"
    assert pair[1] == "`docs/BETA.md`, `docs/GAMMA.md`"            # the annotation after a path is dropped
    n = {v: i for i, v in enumerate(["Claims", *verdicts], 3)}
    assert [alpha[i] for i in n.values()] == ["3", "2", "0", "0", "1", "0", "0", "0"]
    assert [pair[i] for i in n.values()] == ["2", "0", "1", "0", "0", "0", "1", "0"]
    assert total[0] == "**Total** (2 audits)" and [total[i] for i in n.values()] == ["5", "2", "1", "0", "1", "0", "1", "0"]
    assert alpha[-1] == "A line \\| with a pipe." and pair[-1] == "Pair line."                      # pipe escaped
    assert all(len(r) == len(rows[0]) for r in rows if r[0] != "---")


def test_summary_lists_the_claims_that_are_not_holds_by_document_and_line(repo):
    claims = [
        _claim(1, "OVERSTATED", doc="docs/B.md", line=10),
        _claim(2, "HOLDS", doc="docs/A.md", line=1),
        _claim(3, "WRONG", doc="docs/A.md", line="149-151", plates_only="N = 9: 1.0"),
        _claim(4, "HOLDS_PLATES_DIFFER", doc="docs/A.md", line="3, 107-108", plates_only="N = 5 plates: 9.9",
               proposed_banner="Plates: 9.9."),
        _claim(5, "SUPERSEDED", doc="docs/A.md", line=20, quote="one two three four five six seven eight nine ten eleven "
                                                                   "twelve thirteen fourteen"),
        _claim(6, "WITHDRAWN", doc="docs/A.md", line=3, quote="has | a pipe\nand a newline", reason="why | not\r\nok",
               proposed_banner="banner | x"),
        _claim(7, "UNTRACEABLE", doc="docs/B.md", line=2, quote="exactly twelve words here one two three four five six seven eight"),
        _claim(8, "OVERSTATED", doc="docs/A.md@abc", line=1),                  # a commit-qualified document follows the plain one
        _claim(9, "MAYBE", doc="docs/B.md", line=None),                        # no line: last in its document
    ]
    studies = [_record("alpha"), _record("beta", docs=["docs/BETA.md"], headline="No numbers.", numbers_checked_in_doc="none")]
    audits = {"alpha": _audit("alpha", claims), "beta": _audit("beta", [_claim(1, "HOLDS")])}
    _write(repo, studies, audits)
    text = PBI.render_summary(studies, PBI.load_audits(), "2026-12-04", repo / "results" / "par_claims" / "SUMMARY.md")
    section = text.split("### alpha")[1].split("### beta")[0]
    rows = {c[0]: c for c in (_cells(l) for l in section.splitlines() if l.startswith("| c"))}
    order = [c[0] for c in (_cells(l) for l in section.splitlines() if l.startswith("| c"))]
    # document, then first line number of "line"; the same line keeps the audit's order; HOLDS (c2) is not listed
    assert order == ["c4", "c6", "c5", "c3", "c8", "c7", "c1", "c9"]
    assert "Not HOLDS: 8 of 9." in section and "c2" not in rows
    assert rows["c4"][1] == "`docs/A.md:3, 107-108`" and rows["c4"][2] == "HOLDS_PLATES_DIFFER"
    assert rows["c4"][5] == "N = 5 plates: 9.9" and rows["c4"][6] == "Plates: 9.9."
    assert rows["c3"][5] == ""                                  # the plates-only value is shown for HOLDS_PLATES_DIFFER only
    assert rows["c1"][6] == "" and rows["c9"][1] == "`docs/B.md`"                 # null banner: empty; no line: document only
    assert rows["c5"][3] == "one two three four five six seven eight nine ten eleven twelve ..."
    assert rows["c7"][3] == "exactly twelve words here one two three four five six seven eight"     # 12 words: no cut
    assert rows["c6"][3] == "has \\| a pipe and a newline" and rows["c6"][4] == "why \\| not ok" and rows["c6"][6] == "banner \\| x"
    assert all(len(c) == 7 for c in rows.values())
    assert "No claim other than HOLDS (1 audited)." in text.split("### beta")[1]


def test_summary_other_column_and_unreadable_audit(repo):
    studies = [_record("alpha"), _record("beta", docs=["docs/BETA.md"], headline="No numbers.", numbers_checked_in_doc="none")]
    _write(repo, studies, {"alpha": _audit("alpha", [_claim(1, "HOLDS"), _claim(2, "MAYBE")]), "broken": "{not json"})
    text = PBI.render_summary(studies, PBI.load_audits(), "2026-12-04", repo / "results" / "par_claims" / "SUMMARY.md")
    rows = [_cells(l) for l in text.splitlines() if l.startswith("|")]
    assert rows[0][-2:] == ["other", "One line"] and rows[2][3] == "2" and rows[2][-2] == "1" and rows[3][-2] == "1"
    assert "Left out, the audit file is unreadable (run `--check`): `broken`." in text
    assert "MAYBE" in text.split("### alpha")[1]


def test_main_writes_the_summary_and_check_writes_nothing(repo):
    _write(repo, [_record("alpha")], {"alpha": _audit("alpha", [_claim(1, "WRONG")])})
    out, summary = repo / "docs" / "INDEX.md", repo / "results" / "par_claims" / "SUMMARY.md"
    assert PBI.main(["--check"]) == 0 and not out.exists() and not summary.exists()
    assert PBI.main(["--date", "2026-12-04", "--out", str(out)]) == 0
    text = summary.read_text(encoding="utf-8")
    assert "Generated 2026-12-04" in text and "| c1 |" in text and not summary.with_name("SUMMARY.md.tmp").exists()
    other = repo / "elsewhere.md"                                                    # --summary redirects the file and the link
    assert PBI.main(["--out", str(out), "--summary", str(other)]) == 0
    assert other.exists() and "[SUMMARY.md](../elsewhere.md)" in out.read_text(encoding="utf-8")


def test_first_words_and_line_key():
    assert PBI.first_words("a  b\nc") == "a b c" and PBI.first_words(None) == ""
    assert PBI.first_words("a b c d", 3) == "a b c ..." and PBI.first_words("a b c", 3) == "a b c"
    assert [PBI.line_key(x) for x in (7, "3, 107-108", "149-151", None, "n/a")] == [7, 3, 149, sys.maxsize, sys.maxsize]
    assert PBI.cell(None) == "" and PBI.cell("a|b\r\nc\rd\ne ") == "a\\|b c d e"
