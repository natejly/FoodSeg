"""scripts/tools/par_build_index.py: number matching, audit counts, table rendering, --check on synthetic repositories."""
import importlib.util
import json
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
    assert "Generated 2026-12-04" in text and "2 studies, 1 audited (2 claims)" in text
    row_a = next(l for l in text.splitlines() if "(`alpha`)" in l)
    assert "Audited one-liner." in row_a and "Median APE" not in row_a
    assert "2 claims: 1 hold, 1 wrong" in row_a and "[file](../results/par_claims/alpha.json)" in row_a
    assert "final (header stale) (audit: null result)" in row_a and "[ALPHA.md](ALPHA.md)" in row_a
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
                   "ghost.json: study id 'ghost' is not in studies.json", "broken.json: unreadable"):
        assert needle in joined, needle
    clean = [_record("alpha")]
    _write(repo, clean)
    (repo / "docs" / "BETA.md").unlink()
    assert PBI.check(clean, {}) == ([], [])


def test_audit_mismatch_and_uncovered_docs_are_warnings(repo):
    studies = [_record("alpha")]
    audit = {"study": "alpha", "docs": ["docs/OTHER.md"], "status": "withdrawn", "one_line": "x", "claims": []}
    _write(repo, studies, {"alpha": audit})
    errors, warns = PBI.check(studies, PBI.load_audits())
    assert errors == []
    text = "\n".join(warns)
    assert "audit status 'withdrawn' differs" in text and "audit docs" in text and "docs/BETA.md: not listed" in text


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
    assert PBI.main(["--check"]) == 0                          # docs/BETA.md is listed by no study: a warning only
    assert "docs/BETA.md: not listed by any study" in capsys.readouterr().out
    _write(repo, [_record("alpha", status="done")])
    assert PBI.main(["--check"]) == 1
    assert PBI.main(["--date", "yesterday"]) == 2
