"""tools.realsession_a9_numcheck: a file name of the checked paragraph that cannot be resolved must FAIL the check.

The tool read `res.get("unresolved")`, a key the checker (`tools.voldial_r2a_numcheck.Checker.check_doc`) never sets: it sets `unresolved_files`.  So a name that did not resolve (not found, ambiguous, a glob without a match)
failed the check only when it was the ONLY file of its unit (that case is `units_without_source`); next to a file that did resolve, and with every number found in that file, the check passed.

SYNTHETIC result folder and document (the first four tests); the last test runs the committed paragraph against its committed record (skipped when those files are not present)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a9_numcheck as NC  # noqa: E402

PARAGRAPH = """## 8. Amendments

### A9 rehearsal, 2026-12-06 12:00 CST (synthetic paragraph)

The synthetic rehearsal has 2 runs, 2 cells and 2 scored items; 2 of 2 cells pass the identity gate. The base height of the plate scan is 6.26 mm and its signed error is -2.46 mm (`support_items.csv`).

## 9. Reproduce
"""

# the three strings Checker's resolve() can return for a name it cannot resolve: (the name as written in the paragraph, the start of the entry in `unresolved_files`)
UNRESOLVED = {"not found": ("plate_scan_missing.csv", "plate_scan_missing.csv: not found"),
              "ambiguous": ("dup.csv", "dup.csv: ambiguous ("),
              "a glob without a match": ("runs/*/zzz*.json", "no file matches runs/*/zzz*.json")}


def _csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _make(tmp: Path, monkeypatch) -> Path:
    """A synthetic results folder with the files `claims()` reads (2 runs, 2 cells, 2 scored items) and the document with the clean paragraph; the module's ROOT and BASE point at it."""
    base = tmp / "base"
    for n in ("s1", "s2"):
        (base / "runs" / "r1").mkdir(parents=True, exist_ok=True)
        (base / "runs" / "r1" / f"{n}.json").write_text("{}")
    (base / "runs" / "r2").mkdir(parents=True, exist_ok=True)
    for r in ("r1", "r2"):                                                  # two files of the same name: a name that is a suffix of both is ambiguous
        (base / "runs" / r / "dup.csv").write_text("a,b\n1.5,2.5\n")
    _csv(base / "identity.csv", [{"cell": c, "identity_ok": "True"} for c in ("a", "b")])
    _csv(base / "support_items.csv", [{"scan": "plate", "item": "kiwi", "status_a9": "ok", "base_mm": "6.26", "err_mm": "-2.46"},
                                      {"scan": "plate", "item": "mango", "status_a9": "ok", "base_mm": "5.43", "err_mm": "-4.65"}])
    (tmp / "doc.md").write_text(PARAGRAPH)
    monkeypatch.setattr(NC, "ROOT", tmp)
    monkeypatch.setattr(NC, "BASE", base)
    return base


def _run(tmp: Path) -> tuple[int, dict]:
    out = tmp / "out.json"
    rc = NC.main(["--doc", str(tmp / "doc.md"), "--out", str(out)])
    return rc, json.loads(out.read_text())


def test_the_clean_synthetic_paragraph_passes(tmp_path, monkeypatch):
    _make(tmp_path, monkeypatch)
    rc, res = _run(tmp_path)
    assert rc == 0
    assert res["numbers_checked"] == 2 and res["found_in_cell"] == 2 and res["not_found"] == [] and res["units_without_source"] == []
    assert len(res["claims"]) == 4 and all(c["in_paragraph"] for c in res["claims"])
    assert res["unresolved_files"] == [] and res["unresolved"] == []


@pytest.mark.parametrize("kind", list(UNRESOLVED))
def test_a_name_that_does_not_resolve_fails_the_check_next_to_a_file_that_does(tmp_path, monkeypatch, capsys, kind):
    _make(tmp_path, monkeypatch)
    name, expected = UNRESOLVED[kind]
    (tmp_path / "doc.md").write_text(PARAGRAPH.replace("(`support_items.csv`)", f"(`support_items.csv`, `{name}`)"))
    rc, res = _run(tmp_path)
    # everything else is as in the clean paragraph: both numbers are cells of support_items.csv, the unit has a source, every claim is present
    assert res["numbers_checked"] == 2 and res["found_in_cell"] == 2 and res["not_found"] == [] and res["units_without_source"] == []
    assert all(c["in_paragraph"] for c in res["claims"])
    assert [u for u in res["unresolved_files"] if u.startswith(expected)], f"the checker did not list the name: {res['unresolved_files']}"
    assert rc == 1, f"a name that is {kind} did not fail the check"
    assert res["unresolved"] == res["unresolved_files"]                                         # the record carries the names the verdict used
    assert f"UNRESOLVED NAME: {res['unresolved'][0]}" in capsys.readouterr().out                # and the run says why it failed


def test_a_unit_whose_only_file_does_not_resolve_fails_as_before_the_fix(tmp_path, monkeypatch):
    _make(tmp_path, monkeypatch)
    (tmp_path / "doc.md").write_text(PARAGRAPH.replace("(`support_items.csv`)", "(`plate_scan_missing.csv`)"))
    rc, res = _run(tmp_path)
    assert rc == 1 and len(res["units_without_source"]) == 1                                  # this case was caught before: no source for the numbers


def test_the_same_missing_name_in_two_units_is_listed_once(tmp_path, monkeypatch):
    _make(tmp_path, monkeypatch)
    two = PARAGRAPH.replace("(`support_items.csv`).", "(`support_items.csv`, `plate_scan_missing.csv`).\n\nThe base height of the mango scan is 5.43 mm (`support_items.csv`, `plate_scan_missing.csv`).")
    (tmp_path / "doc.md").write_text(two)
    rc, res = _run(tmp_path)
    assert res["numbers_checked"] == 3 and res["found_in_cell"] == 3 and res["not_found"] == []
    assert rc == 1 and res["unresolved"] == ["plate_scan_missing.csv: not found"]


def test_the_committed_paragraph_passes_and_its_record_is_unchanged(tmp_path):
    doc, record = NC.ROOT / "docs/REAL_SESSION_PREREG.md", NC.BASE / "numcheck_paragraph.json"
    if not (doc.is_file() and NC.HEADING in doc.read_text() and record.is_file() and (NC.BASE / "identity.csv").is_file()):
        pytest.skip("docs/REAL_SESSION_PREREG.md with the paragraph 'A9 rehearsal' or results/realsession/a9_rehearsal not present")
    out = tmp_path / "out.json"
    rc = NC.main(["--doc", str(doc), "--out", str(out)])
    res = json.loads(out.read_text())
    assert rc == 0 and res["not_found"] == [] and res["units_without_source"] == [] and res["unresolved_files"] == [] and res["unresolved"] == []
    assert all(c["in_paragraph"] for c in res["claims"])
    assert res == json.loads(record.read_text())                                               # the fix changes nothing in the result of the committed paragraph
