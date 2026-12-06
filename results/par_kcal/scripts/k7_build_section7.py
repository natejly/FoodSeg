#!/usr/bin/env python3
"""Builds section 7 of docs/KCAL_STAGE.md (stage K7a) from a template and results/par_kcal/k7/tables_a.md (standard library only).

run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_build_section7.py --template PATH --results-commit HASH
The template is prose with the placeholders {{TABLE:<id>}} (a table block of tables_a.md, copied verbatim, its heading lowered by two levels) and {{RESULTS_COMMIT}}.  The section is
inserted before '## Amendments' (or replaces section 7 in place when it is already there).  Nothing else of the document is touched.
"""
import argparse
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs" / "KCAL_STAGE.md"
TABLES = WT / "results" / "par_kcal" / "k7" / "tables_a.md"
START = "## 7. Version 2, developed after the look: density and ranges on the larger universe (stage K7a)"
END = "## Amendments\n"


def blocks(text):
    L = text.split("\n")
    idx = [i for i, l in enumerate(L) if l.startswith("## ")]
    out = {}
    for k, i in enumerate(idx):
        j = idx[k + 1] if k + 1 < len(idx) else len(L)
        blk = L[i:j]
        while blk and blk[-1] == "":
            blk.pop()
        m = re.match(r"## Table (A\w+) \(", blk[0])
        if m:
            out[m.group(1)] = ["#### " + blk[0][3:]] + blk[1:]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--results-commit", required=True)
    a = ap.parse_args(argv)
    blk = blocks(TABLES.read_text())
    tpl = Path(a.template).read_text().replace("{{RESULTS_COMMIT}}", a.results_commit)
    used = []

    def fill(m):
        key = m.group(1)
        used.append(key)
        return "\n".join(blk[key]) + "\n\n"

    sec = re.sub(r"\{\{TABLE:(\w+)\}\}\n", fill, tpl)
    assert "{{" not in sec, "unfilled placeholder"
    assert sorted(used) == sorted(blk), f"table blocks used {sorted(used)} differ from the blocks of tables_a.md {sorted(blk)}"
    if not sec.endswith("\n\n"):
        sec = sec.rstrip("\n") + "\n\n"
    doc = DOC.read_text()
    assert doc.count(END) == 1, "'## Amendments' not found exactly once"
    if START in doc:
        a0 = doc.index(START)
        b0 = doc.index(END, a0)
        doc = doc[:a0] + sec + doc[b0:]
    else:
        b0 = doc.index(END)
        doc = doc[:b0] + sec + doc[b0:]
    DOC.write_text(doc)
    print(f"section 7 written: {len(sec.splitlines())} lines, {len(used)} table blocks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
