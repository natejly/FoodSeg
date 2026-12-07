"""realsession_a9_numcheck: check the paragraph "A9 rehearsal" of docs/REAL_SESSION_PREREG.md (section 8) against the committed rehearsal files it names.  Model: tools.covgap_numcheck, whose checker
(`tools.voldial_r2a_numcheck.Checker`) does the work for the prose and the tables:

    PYTHONPATH=pipeline:. python -m tools.realsession_a9_numcheck [--doc docs/REAL_SESSION_PREREG.md] [--out results/realsession/a9_rehearsal/numcheck_paragraph.json]

1. Every decimal number of the paragraph must be a cell of a file NAMED in the same paragraph, list item or table caption, within rounding (the document number equals the cell rounded to the same number of
   decimals; a signed number must have that sign); every row of a markdown table must be ONE row of the single file its caption names.  A file name that cannot be resolved (not found, ambiguous, a glob without a match) fails the
   check even when another file named next to it resolves (the checker lists it in `unresolved_files`; an earlier version of this tool read a key that is never set and let it pass).  The checker looks up the names of a paragraph, list item or
   table only where it finds a decimal number to check; a name in a sentence without one is not looked up.
2. Integer claims (counts of runs, cells, rows, tests, mutants) are recomputed here from the files (`claims()`) and each must appear in the paragraph with its stated value.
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
BASE = ROOT / "results/realsession/a9_rehearsal"
HEADING = "### A9 rehearsal, "


def paragraph(text: str) -> str:
    """The text of the section that starts at the heading `### A9 rehearsal, ...` and runs to the next heading of the same or a higher level."""
    i = text.index(HEADING)
    m = re.search(r"^#{1,3} ", text[i + 4:], re.M)
    return text[i: i + 4 + m.start()] if m else text[i:]


def claims() -> list[dict]:
    """Integer claims recomputed from the committed files: {"text": the phrase that must be in the paragraph, "value": what the files give, "file": where}."""
    out = []
    runs = sorted((BASE / "runs").glob("*/s*.json"))
    cells = list(csv.DictReader(open(BASE / "identity.csv")))
    items = list(csv.DictReader(open(BASE / "support_items.csv")))
    mut = list(csv.DictReader(open(BASE / "mutation_check.csv"))) if (BASE / "mutation_check.csv").is_file() else []
    out.append({"text": f"{len(runs)} runs", "value": len(runs), "file": "runs/*/s*.json"})
    out.append({"text": f"{len(cells)} cells", "value": len(cells), "file": "identity.csv"})
    out.append({"text": f"{sum(1 for r in items if r['status_a9'] == 'ok')} scored items", "value": sum(1 for r in items if r["status_a9"] == "ok"), "file": "support_items.csv"})
    out.append({"text": f"{sum(1 for c in cells if c['identity_ok'] == 'True')} of {len(cells)} cells pass the identity gate", "value": sum(1 for c in cells if c["identity_ok"] == "True"), "file": "identity.csv"})
    if mut:
        out.append({"text": f"{sum(1 for r in mut if r['caught'] == 'True')} of {len(mut)} mutants", "value": sum(1 for r in mut if r["caught"] == "True"), "file": "mutation_check.csv"})
    for name in ("tests_before.txt", "tests_before_venv.txt", "tests_after.txt"):
        f = BASE / name
        if f.is_file():
            m = re.search(r"(\d+) passed", f.read_text())
            if m:
                out.append({"text": f"{m.group(1)} passed", "value": int(m.group(1)), "file": name})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--doc", type=Path, default=ROOT / "docs/REAL_SESSION_PREREG.md")
    ap.add_argument("--out", type=Path, default=BASE / "numcheck_paragraph.json")
    a = ap.parse_args(argv)
    par = paragraph(a.doc.read_text())
    res = R.Checker(ROOT, BASE).check_doc(par)
    cl = []
    for c in claims():
        found = c["text"] in par
        cl.append({**c, "in_paragraph": found})
    res["claims"] = cl
    res["paragraph_lines"] = len(par.splitlines())
    unresolved = list(dict.fromkeys(res["unresolved_files"]))          # the key the checker sets (indexed, not .get: a renamed key must stop the run, not blind it); this tool read "unresolved", which no one sets
    failed = (len(res["not_found"]) + len(res["triples"]["not_found"]) + len(res["pairs"]["not_found"]) + len(res["table_rows"]["not_found"]) + len(res["units_without_source"])
              + sum(1 for c in cl if not c["in_paragraph"]) + len(unresolved))
    res["unresolved"] = unresolved                                      # the names the verdict used (the record has carried this key since its first run)
    a.out.write_text(json.dumps(res, indent=1, default=str))
    print(f"numbers checked {res['numbers_checked']}, found in a cell {res['found_in_cell']}, not found {len(res['not_found'])}; table rows {res['table_rows']['checked']}, found as one row {res['table_rows']['found_as_one_row']}; "
          f"claims {sum(1 for c in cl if c['in_paragraph'])} of {len(cl)} present; units without a source {len(res['units_without_source'])}")
    for k in ("not_found",):
        for x in res[k][:20]:
            print("NOT FOUND:", x)
    for x in res["table_rows"]["not_found"][:10]:
        print("ROW NOT FOUND:", x)
    for x in unresolved[:10]:
        print("UNRESOLVED NAME:", x)
    for c in cl:
        if not c["in_paragraph"]:
            print("CLAIM NOT IN THE PARAGRAPH:", c)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
