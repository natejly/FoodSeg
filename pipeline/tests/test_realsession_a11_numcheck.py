"""tools.realsession_a11_numcheck: the number check of the paragraph "A11 rehearsal" on a SYNTHETIC result folder and a synthetic document, and the planted errors it must find (a decimal, a table row, a count, a missing file)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_numcheck as NC  # noqa: E402

PARAGRAPH = """## 8. Amendments

### A11 rehearsal, 2026-12-06 17:40 CST (not a session; development scans; nothing is selected from it)

The rehearsal ran 2 cells with 4 scored items; 2 of 2 cells pass the identity gate (`a11_cells.csv`, `a11_rows.csv`); 6 of 6 pass marks (`passmarks.csv`); 48 views (`gpu_summary.json`); 48 meshes (`mesh_sizes_cluster.txt`); 54 of 54 mutants caught (`mutation_check.csv`); 48 of 48 comparisons within the tolerance (`identity.csv`); 26 passed (`tests_silsam.txt`). The kiwi came out at 95.4 mL (`a11_rows.csv`).

Table 1 (`a11_rows.csv`; one row per scored item, volumes in mL):

| scan | item | E1 | F |
|---|---|---|---|
| plate | kiwi | 95.4 | 111.4 |
| towel | kiwi | 80.3 | 98.3 |

## 9. Reproduce
"""


def _csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _make(tmp: Path) -> tuple[Path, Path]:
    base = tmp / "base"
    r2 = base / "rehearsal_ii"
    _csv(r2 / "a11_cells.csv", [{"scan_folder": s, "identity_ok": "True"} for s in ("a", "b")])
    _csv(r2 / "a11_rows.csv", [{"scan": "plate", "item": "kiwi", "status_a11": "ok", "e1_ml": "95.4123", "f_ml": "111.4012"}, {"scan": "towel", "item": "kiwi", "status_a11": "ok", "e1_ml": "80.3011", "f_ml": "98.2999"},
                               {"scan": "plate", "item": "sweet", "status_a11": "ok", "e1_ml": "248.3", "f_ml": "285.7"}, {"scan": "towel", "item": "sweet", "status_a11": "ok", "e1_ml": "221.7", "f_ml": "261.0"}])
    _csv(r2 / "passmarks" / "passmarks.csv", [{"mark": f"P{i}", "result": "PASS"} for i in range(1, 7)])
    (r2 / "gpu_summary.json").write_text(json.dumps({"views": 48}))
    (r2 / "mesh_sizes_cluster.txt").write_text("".join(f"{1000 + i} m{i}.npz\n" for i in range(48)))
    (r2 / "tests_silsam.txt").write_text("26 passed in 3.0s\n")
    _csv(base / "mutation_check.csv", [{"id": f"M{i}", "caught": "True"} for i in range(54)])
    _csv(base / "identity.csv", [{"cell": str(i), "within_tolerance": "True"} for i in range(48)])
    doc = tmp / "doc.md"
    doc.write_text(PARAGRAPH)
    return base, doc


def _run(tmp: Path, base: Path, doc: Path) -> tuple[int, dict]:
    out = tmp / "out.json"
    rc = NC.main(["--doc", str(doc), "--base", str(base), "--out", str(out)])
    return rc, json.loads(out.read_text())


def test_the_clean_paragraph_passes_with_every_claim_present(tmp_path):
    base, doc = _make(tmp_path)
    rc, res = _run(tmp_path, base, doc)
    assert rc == 0 and res["not_found"] == [] and res["table_rows"]["not_found"] == [] and all(c["in_paragraph"] for c in res["claims"]) and len(res["claims"]) == 9


def test_a_planted_decimal_a_table_row_a_count_and_a_missing_file_are_found(tmp_path):
    base, doc = _make(tmp_path)
    for old, new, what in (("95.4 mL", "95.9 mL", "a decimal in the prose"), ("| towel | kiwi | 80.3 | 98.3 |", "| towel | kiwi | 80.3 | 98.9 |", "a table row"), ("54 of 54 mutants", "53 of 54 mutants", "a count"),
                           ("`gpu_summary.json`", "`gpu_summary_other.json`", "a named file that does not exist")):
        doc.write_text(PARAGRAPH.replace(old, new))
        rc, res = _run(tmp_path, base, doc)
        assert rc == 1, what
    doc.write_text(PARAGRAPH)
    (base / "rehearsal_ii" / "gpu_summary.json").unlink()
    rc, res = _run(tmp_path, base, doc)
    assert rc == 1 and any(c["file"] == "gpu_summary.json" and not c["in_paragraph"] for c in res["claims"])                   # a claim whose file is missing fails, it is not skipped
