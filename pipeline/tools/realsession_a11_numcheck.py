"""realsession_a11_numcheck: check the paragraph "A11 rehearsal" of docs/REAL_SESSION_PREREG.md (section 8) against the committed result files it names.  Model: tools.realsession_a9_numcheck, whose checker
(`tools.voldial_r2a_numcheck.Checker`) does the work for the prose and the tables:

    PYTHONPATH=pipeline:. python -m tools.realsession_a11_numcheck [--doc docs/REAL_SESSION_PREREG.md] [--base results/realsession/a11_rehearsal] [--out results/realsession/a11_rehearsal/numcheck_paragraph.json]

1. Every decimal number of the paragraph must be a cell of a file NAMED in the same paragraph, list item or table caption, within rounding (the document number equals the cell rounded to the same number of decimals; a signed number
   must have that sign); every row of a markdown table must be ONE row of the single file its caption names.
2. Integer claims (counts of cells, items, views, meshes, comparisons, marks, mutants, tests) are recomputed here from the committed files (`claims()`) and each must appear in the paragraph with its stated value; a claim whose
   file is missing or unreadable FAILS.
Exit status 1 when anything is not found; the full result is written with --out."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from tools import voldial_r2a_numcheck as R

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "results/realsession/a11_rehearsal"
HEADING = "### A11 rehearsal, "


def paragraph(text: str) -> str:
    """The text of the section that starts at the heading `### A11 rehearsal, ...` and runs to the next heading of the same or a higher level."""
    i = text.index(HEADING)
    m = re.search(r"^#{1,3} ", text[i + 4:], re.M)
    return text[i: i + 4 + m.start()] if m else text[i:]


def _rows(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def claims(base: Path) -> list[dict]:
    """Integer claims recomputed from the committed files: {"text": the phrase that must be in the paragraph, "value": what the files give (None = not computable), "file": where}."""
    out: list[dict] = []

    def add(file, fn):
        """fn() -> (the phrase, the value), both made from the file's own numbers; a missing or unreadable file makes the claim fail, it is not skipped."""
        try:
            text, v = fn()
        except Exception:
            text, v = f"<{file} not readable>", None
        out.append({"text": text, "value": v, "file": file})

    r2 = base / "rehearsal_ii"

    def count(rows, key, val="True"):
        return sum(1 for r in rows if str(r[key]) == val)

    add("a11_cells.csv", lambda: (f"{len(_rows(r2 / 'a11_cells.csv'))} cells", len(_rows(r2 / "a11_cells.csv"))))
    add("a11_rows.csv", lambda: (f"{count(_rows(r2 / 'a11_rows.csv'), 'status_a11', 'ok')} scored items", count(_rows(r2 / "a11_rows.csv"), "status_a11", "ok")))
    add("a11_cells.csv", lambda: (f"{count(_rows(r2 / 'a11_cells.csv'), 'identity_ok')} of {len(_rows(r2 / 'a11_cells.csv'))} cells pass the identity gate", count(_rows(r2 / "a11_cells.csv"), "identity_ok")))
    add("passmarks.csv", lambda: (f"{count(_rows(r2 / 'passmarks' / 'passmarks.csv'), 'result', 'PASS')} of {len(_rows(r2 / 'passmarks' / 'passmarks.csv'))} pass marks", count(_rows(r2 / "passmarks" / "passmarks.csv"), "result", "PASS")))
    add("gpu_summary.json", lambda: (f"{json.loads((r2 / 'gpu_summary.json').read_text())['views']} views", json.loads((r2 / "gpu_summary.json").read_text())["views"]))
    add("mesh_sizes_cluster.txt", lambda: (f"{len([l for l in (r2 / 'mesh_sizes_cluster.txt').read_text().splitlines() if l.strip()])} meshes", len([l for l in (r2 / "mesh_sizes_cluster.txt").read_text().splitlines() if l.strip()])))
    add("mutation_check.csv", lambda: (f"{count(_rows(base / 'mutation_check.csv'), 'caught')} of {len(_rows(base / 'mutation_check.csv'))} mutants caught", count(_rows(base / "mutation_check.csv"), "caught")))
    add("identity.csv", lambda: (f"{count(_rows(base / 'identity.csv'), 'within_tolerance')} of {len(_rows(base / 'identity.csv'))} comparisons within the tolerance", count(_rows(base / "identity.csv"), "within_tolerance")))
    if (base / "local_identity" / "local_vs_cluster.csv").is_file():
        add("local_vs_cluster.csv", lambda: (f"{count(_rows(base / 'local_identity' / 'local_vs_cluster.csv'), 'within_tolerance')} of {len(_rows(base / 'local_identity' / 'local_vs_cluster.csv'))} local comparisons within the tolerance",
                                             count(_rows(base / "local_identity" / "local_vs_cluster.csv"), "within_tolerance")))
    for name in sorted(base.glob("rehearsal_ii/tests_*.txt")) + sorted(base.glob("rehearsal_ii/doc_tests_*.txt")):
        m = re.search(r"(\d+) passed", name.read_text())
        if m:
            out.append({"text": f"{m.group(1)} passed", "value": int(m.group(1)), "file": name.name})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--doc", type=Path, default=ROOT / "docs/REAL_SESSION_PREREG.md")
    ap.add_argument("--base", type=Path, default=BASE)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    out = a.out or a.base / "numcheck_paragraph.json"
    par = paragraph(a.doc.read_text())
    res = R.Checker(ROOT, a.base).check_doc(par)
    cl = []
    for c in claims(a.base):
        found = c["text"] in par and c["value"] is not None
        cl.append({**c, "in_paragraph": found})
    res["claims"] = cl
    res["paragraph_lines"] = len(par.splitlines())
    failed = (len(res["not_found"]) + len(res["triples"]["not_found"]) + len(res["pairs"]["not_found"]) + len(res["table_rows"]["not_found"]) + len(res["units_without_source"])
              + sum(1 for c in cl if not c["in_paragraph"]) + len(res.get("unresolved_files", [])))
    out.write_text(json.dumps(res, indent=1, default=str))
    print(f"numbers checked {res['numbers_checked']}, found in a cell {res['found_in_cell']}, not found {len(res['not_found'])}; table rows {res['table_rows']['checked']}, found as one row {res['table_rows']['found_as_one_row']}; "
          f"claims {sum(1 for c in cl if c['in_paragraph'])} of {len(cl)} present; units without a source {len(res['units_without_source'])}; unresolved names {len(res['unresolved_files'])}")
    for x in res["not_found"][:20]:
        print("NOT FOUND:", x)
    for x in res["table_rows"]["not_found"][:10]:
        print("ROW NOT FOUND:", x)
    for x in res["unresolved_files"][:10]:
        print("UNRESOLVED NAME:", x)
    for c in cl:
        if not c["in_paragraph"]:
            print("CLAIM NOT IN THE PARAGRAPH (or its file is missing):", c)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
