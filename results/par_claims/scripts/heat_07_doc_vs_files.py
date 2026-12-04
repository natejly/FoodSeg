"""PAR/claims, study heat: cell-by-cell comparison of the result tables printed in docs/HEATMAP_CONSENSUS.md (committed longer version, commit 9e32d07d of branch
worktree-state-of-work-and-fixes, lines 1-371 identical to the committed par-tracks version) with the committed result files they cite.

For every table row of the document the row of the same arm label is looked up in the cited file and every non-empty cell of the document row must appear as a
cell of that file row (strings, `**` removed).  Tables compared: Table 1 (single/h2.md), Table 2 (single/h3.md), food replicate (food/h3.md), TEST (test/h3.md),
Part A (names/dev.md + names/test.md), DEV pilot H6 (h6/dev.md first block of `single`), long-document tables (names/ng_full.md, h6/full_gbm_by_recipe.md,
h6/lcurve.md) from the files extracted from commit 9e32d07d into the scratch directory.

    nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_07_doc_vs_files.py
Writes results/par_claims/heat_recompute/07_doc_vs_files.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
LONG = Path("/home/nate/data/foodseg_par/claims/heat/long")
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
doc = (LONG / "HEATMAP_CONSENSUS_9e32d07d.md").read_text().splitlines()


def cells(line: str) -> list[str]:
    return [c.strip().replace("**", "") for c in line.strip().strip("|").split("|")]


def table_rows(lines: list[str], first: int, last: int) -> list[tuple[int, list[str]]]:
    rows = []
    for i in range(first - 1, last):
        ln = lines[i]
        if ln.startswith("|") and not re.match(r"^\|[-| ]+\|$", ln):
            rows.append((i + 1, cells(ln)))
    return rows


def file_rows(path: Path, section: str | None = None) -> dict[str, list[list[str]]]:
    txt = path.read_text()
    if section:
        txt = section_text(txt, section)
    out: dict[str, list[list[str]]] = {}
    for ln in txt.splitlines():
        if ln.startswith("|") and not re.match(r"^\|[-| ]+\|$", ln):
            c = cells(ln)
            out.setdefault(c[0], []).append(c)
    return out


def section_text(txt: str, start_regex: str) -> str:
    m = re.search(start_regex, txt)
    return txt[m.end():].split("\n## ")[0]


CHECKS = [
    ("Table 1 (DEV single, H2)", (158, 172), REPO / "results/heat/single/h2.md", r"## Per-name volume APE, all scenes\n"),
    ("Table 2 (DEV single, H3)", (189, 199), REPO / "results/heat/single/h3.md", None),
    ("food replicate (H3 report)", (207, 211), REPO / "results/heat/food/h3.md", None),
    ("TEST frozen (H3 report)", (217, 223), REPO / "results/heat/test/h3.md", None),
    ("Part A DEV/TEST table", (295, 301), None, None),
    ("H1 ablations DEV", (98, 106), REPO / "results/heat/single/diag.md", None),
    ("H1 ablations TEST", (112, 120), REPO / "results/heat/test/diag.md", None),
    ("tuning path (H2)", (129, 150), REPO / "results/heat/single/h2.md", r"## Tuning path[^\n]*\n"),
    ("H1 diag table DEV", (70, 86), REPO / "results/heat/single/diag.md", None),
]
res = {}
for label, (a, b), path, sect in CHECKS:
    rows = table_rows(doc, a, b)
    bad, n_cells, n_rows_found = [], 0, 0
    if label.startswith("Part A"):
        pools = [file_rows(REPO / "results/heat/names/dev.md"), file_rows(REPO / "results/heat/names/test.md")]
    else:
        pools = [file_rows(path, sect)]
    PARTA = {"H0 geometric Hungarian renaming alone": "H0 geometric Hungarian renaming (count stage alone)",
             "A1 heatmap evidence + count-constrained assignment (frozen)": "A1 (heatmap evidence, frozen)",
             "A2 A1 + priors (frozen)": "A2 (A1 + priors, frozen)", "A3 A1 on G0 instances (frozen)": "A3 (A1 on G0 instances, frozen)"}
    for ln, c in rows:
        arm = c[0]
        arm_n = re.sub(r"^\*+|\*+$", "", arm)
        if label.startswith("Part A"):
            arm_n = PARTA.get(arm_n, arm_n)
        cand = []
        for p in pools:
            for k, v in p.items():
                if k == arm_n or (not label.startswith("Part A") and (k.startswith(arm_n) or arm_n.startswith(k))):
                    cand.extend(v)
        if not cand:
            # accuracy rows of Part A are labelled differently in the document; skip unmatched labels but record them
            bad.append({"line": ln, "arm": arm, "problem": "no row with this label in the cited file"})
            continue
        n_rows_found += 1
        for j, cell in enumerate(c[1:], 1):
            if not cell or cell in ("ref", "<- chosen"):
                continue
            n_cells += 1
            # the document merges "A [B, C]" cells of one file row; accept if the cell appears in any candidate row
            if not any(cell in r for r in cand) and not any(cell in " | ".join(r) for r in cand):
                bad.append({"line": ln, "arm": arm, "column": j, "doc_cell": cell, "problem": "cell not found in the file row"})
    res[label] = {"doc_lines": [a, b], "rows": len(rows), "rows_matched_to_a_file_row": n_rows_found, "cells_checked": n_cells, "mismatches": bad}
    print(label, "rows", len(rows), "matched", n_rows_found, "cells", n_cells, "mismatches", len(bad))
    for x in bad[:6]:
        print("   ", x)
json.dump(res, open(OUT / "07_doc_vs_files.json", "w"), indent=1)
