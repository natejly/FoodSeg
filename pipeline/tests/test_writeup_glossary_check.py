"""Tests of tools.writeup_glossary_check: a quote on its cited line passes; a quote that moved, is elsewhere, or is gone is classified so
(a pass means something); the committed evidence table of the glossary has no missing quote."""
from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import pytest

from tools import writeup_glossary_check as G


@pytest.fixture()
def root(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "STUDY.md").write_text("# Study\n\nline three\n* **C1** is the blend of plane closing   and carving.\nline five\nline six\nline seven\nline eight\nline nine\nline ten\nlast: weights 0.75 and 0.25\n")
    return tmp_path


def rows(*specs):
    return [dict(label=l, study="STUDY", file=f, line=str(n), quote=q) for (l, f, n, q) in specs]


def test_classes(root):
    res = G.check_rows(rows(
        ("C1", "docs/STUDY.md", 4, "**C1** is the blend of plane closing and carving."),     # whitespace collapsed: at the line
        ("C1b", "docs/STUDY.md", 6, "**C1** is the blend"),                                   # two lines away: moved
        ("W", "docs/STUDY.md", 1, "weights 0.75 and 0.25"),                                  # far away: elsewhere
        ("X", "docs/STUDY.md", 4, "weights 0.75 and 0.30"),                                  # a changed number: missing
        ("Y", "docs/NOFILE.md", 4, "anything"),                                              # absent file: missing
        ("Z", "docs/STUDY.md", 4, ""),                                                       # empty quote: missing
    ), root)
    assert (res["at_line"], res["moved"], res["elsewhere"], res["missing"]) == (1, 1, 1, 3)
    assert [p["label"] for p in res["problems"]] == ["C1b", "W", "X", "Y", "Z"]


def test_main_exit_status(root, monkeypatch, capsys):
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "t.csv").write_text("label,study,file,line,quote\nC1,STUDY,docs/STUDY.md,4,**C1** is the blend\n")
    monkeypatch.chdir(root)
    assert G.main(["--csv", "t.csv"]) == 0
    (root / "t.csv").write_text("label,study,file,line,quote\nC1,STUDY,docs/STUDY.md,4,**C1** is the mixture\n")
    assert G.main(["--csv", "t.csv"]) == 1
    assert "missing" in capsys.readouterr().out


def test_committed_glossary_evidence_has_no_missing_quote():
    top = G.repo_root(Path(__file__).parent)
    f = top / "docs" / "writeup" / "tables" / "glossary_evidence.csv"
    if not f.exists():
        pytest.skip("no evidence table committed")
    with open(f, newline="") as fh:
        table = list(csv.DictReader(fh))
    assert len(table) > 100
    res = G.check_rows(table, top)
    assert res["missing"] == 0, res["problems"][:5]


DOC = """# Glossary

## The glossary, by label

| label | reader's name | kind | definition | defined in |
|---|---|---|---|---|
| `A` | first set | set | x | `docs/STUDY.md` |
| `B`, `B2` | an arm | arm | y with a bar \\| inside | `docs/STUDY.md` |
| `J1, J2` | the judges | setting | z | `docs/STUDY.md` |
| `A` | an arm called A | arm | w | `docs/STUDY.md` |

## The studies

| document (stage) | what it is | outcome | evidence label | status |
|---|---|---|---|---|
| `docs/STUDY.md` stage 1 | s | o | e | done |
"""


def ev(label, kind):
    return dict(label=label, kind=kind, study="STUDY", file="docs/STUDY.md", line="4", quote="q")


FULL = [ev("A", "set"), ev("A", "arm"), ev("B2", "arm"), ev("J1, J2", "setting")]
STUDIES = [dict(label="docs/STUDY.md stage 1", kind="study row", study="outcome", file="docs/STUDY.md", line="4", quote="q")]


def test_coverage_complete_passes():
    cov = G.check_coverage(DOC, FULL, STUDIES)
    assert (cov["table_rows"], cov["uncovered"], cov["too_few"], cov["orphans"]) == (4, [], [], [])
    assert (cov["studies_rows"], cov["studies_uncovered"], cov["studies_orphans"]) == (1, [], [])


def test_coverage_defects_are_reported():
    # a row without evidence, a kind that does not match, and an evidence row without a table row
    cov = G.check_coverage(DOC, [ev("A", "set"), ev("B2", "set"), ev("Z", "arm")], STUDIES)
    assert sorted(cov["uncovered"]) == ["A / arm", "B, B2 / arm", "J1, J2 / setting"]
    assert sorted(cov["orphans"]) == ["B2 / set", "Z / arm"]
    # two table rows of one label and kind, one evidence row
    doc2 = DOC.replace("| `J1, J2` | the judges | setting | z |", "| `A` | again a set | set | q |")
    cov = G.check_coverage(doc2, [ev("A", "set"), ev("A", "arm"), ev("B2", "arm")], STUDIES)
    assert cov["too_few"] == ["A / set: 2 rows, 1 evidence rows"]
    # a studies row without evidence and a studies key without a row
    cov = G.check_coverage(DOC, FULL, [dict(STUDIES[0], label="docs/OTHER.md")])
    assert cov["studies_uncovered"] == ["docs/STUDY.md stage 1"] and cov["studies_orphans"] == ["docs/OTHER.md"]


def test_main_reports_uncovered_row_in_exit_status(root, monkeypatch, capsys):
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "docs" / "GLOSSARY.md").write_text(DOC)
    header = "label,kind,study,file,line,quote\n"
    good = "".join(f"{r['label'] if ',' not in r['label'] else chr(34) + r['label'] + chr(34)},{r['kind']},STUDY,docs/STUDY.md,4,**C1** is the blend\n" for r in FULL)
    (root / "t.csv").write_text(header + good)
    (root / "s.csv").write_text(header + 'docs/STUDY.md stage 1,study row,outcome,docs/STUDY.md,4,**C1** is the blend\n')
    monkeypatch.chdir(root)
    args = ["--csv", "t.csv", "--studies-csv", "s.csv", "--doc", "docs/GLOSSARY.md"]
    assert G.main(args) == 0
    (root / "t.csv").write_text(header + good.split("\n", 1)[1])        # the first row (A, set) loses its evidence
    assert G.main(args) == 1
    assert "uncovered" in capsys.readouterr().out


def test_committed_glossary_has_evidence_for_every_row():
    top = G.repo_root(Path(__file__).parent)
    doc = top / "docs" / "writeup" / "GLOSSARY.md"
    f = top / "docs" / "writeup" / "tables" / "glossary_evidence.csv"
    g = top / "docs" / "writeup" / "tables" / "glossary_studies_evidence.csv"
    if not (doc.exists() and f.exists() and g.exists()):
        pytest.skip("glossary or its evidence tables not committed")
    with open(f, newline="") as fh:
        table = list(csv.DictReader(fh))
    with open(g, newline="") as fh:
        studies = list(csv.DictReader(fh))
    cov = G.check_coverage(doc.read_text(errors="ignore"), table, studies)
    assert cov["table_rows"] > 100 and cov["studies_rows"] > 20
    for k in ("uncovered", "too_few", "orphans", "studies_uncovered", "studies_orphans"):
        assert cov[k] == [], (k, cov[k][:5])
    assert G.check_rows(studies, top)["missing"] == 0
