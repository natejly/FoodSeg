"""naming claims audit, script 1: every cell of the DEV / TEST / control tables of docs/CROP_NAMING.md against the committed JSON.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_01_trace_cropname.py

Reads docs/CROP_NAMING.md, results/cropname/{dev,test}_frozen.{json,md}.  Writes results/par_claims/naming_recompute/01_cropname_tables.json.
A cell passes when the string of the document equals the string the scorer's own formatter (eval.cropname_core.fmt: one decimal) gives for the JSON value.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

DOC = (K.DOCS / "CROP_NAMING.md").read_text().splitlines()

LABELS = {
    "N0 adopted scan-level naming (stored)": "N0",
    "ORACLE true name on the representing instance": "ORACLE",
    "N1 Qwen3-VL-8B open, joint, dim, 896px": "q8_896:sam:O-dim-j",
    "N2 Qwen3-VL-8B closed a30 (retrieval), dim, 896px": "q8_896:sam:C-dim-a30",
    "N4 Qwen3-VL-8B plate pass over closed a30+scene list, dim, 448px": "q8_448:sam:P-C-dim-c",
    "N3 Qwen3-VL-32B-FP8 open, self-consistency, dim, 896px": "q32_896:sam:O-dim-sc",
    "N3 32B closed a10, dim, 896px": "q32_896:sam:C-dim-a10",
    "N3 32B plate pass over open sc, dim, 896px": "q32_896:sam:P-O-dim-sc",
    "N3 Food-R1 open, self-consistency, plain, 448px": "fr_448:sam:O-plain-sc",
    "N3 Food-R1 closed a10, plain, 448px": "fr_448:sam:C-plain-a10",
    "(ceiling, not deployable) 32B closed over the 52-name benchmark label space, dim, 896px": "q32_896:sam:C-dim-o",
}


def key_of(label: str) -> str:
    if label in LABELS:
        return LABELS[label]
    if label.startswith("control "):
        return label[len("control "):]
    raise KeyError(label)


def expected(r: dict, col: int, is_n0: bool) -> str:
    """col order of the tables: exact row price kcal_scan kcal_item d_exact d_price d_kcal_scan d_kcal_item"""
    names = ["exact", "row", "price", "kcal_scan", "kcal_item", "d_exact", "d_price", "d_kcal_scan", "d_kcal_item"]
    n = names[col]
    if n not in r:
        return "-"
    return K.fci(r[n], pct=n in ("exact", "row", "price", "d_exact", "d_price"))


def parse_rows(lo: int, hi: int):
    rows = []
    for i in range(lo - 1, hi):
        ln = DOC[i]
        if not ln.startswith("|") or ln.startswith("|---"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(cells) == 10 and cells[0] != "arm":
            rows.append((i + 1, cells))
    return rows


res = {"cells_checked": 0, "cells_failed": [], "rows": 0, "tables": {}}
for split, blocks in (("dev", [(44, 56), (60, 67)]), ("test", [(76, 86), (92, 99)])):
    J = json.loads((K.RES / "cropname" / f"{split}_frozen.json").read_text())["arms"]
    md = (K.RES / "cropname" / f"{split}_frozen.md").read_text()
    if split == "dev":      # the DEV tables of the document were assembled with the descriptive labels of dev_frozen_tables.md
        md += (K.RES / "cropname" / "dev_frozen_tables.md").read_text()
    n_rows = n_cells = 0
    missing_in_md = []
    for lo, hi in blocks:
        for line_no, cells in parse_rows(lo, hi):
            lab = cells[0]
            k = key_of(lab)
            r = J[k]
            n_rows += 1
            for c in range(9):
                exp = expected(r, c, k == "N0")
                got = cells[c + 1]
                n_cells += 1
                if exp != got:
                    res["cells_failed"].append({"split": split, "doc_line": line_no, "arm": k, "col": c, "doc": got, "json": exp})
            if DOC[line_no - 1].strip() not in md:
                missing_in_md.append(line_no)
    res["tables"][split] = {"rows": n_rows, "cells": n_cells, "doc_rows_not_verbatim_in_md": missing_in_md}
    res["rows"] += n_rows
    res["cells_checked"] += n_cells

# headers of the tables
res["headers"] = {
    "dev_json_n_scenes": json.loads((K.RES / "cropname/dev_frozen.json").read_text())["n_scenes"],
    "test_json_n_scenes": json.loads((K.RES / "cropname/test_frozen.json").read_text())["n_scenes"],
}
res["n_items_dev"] = {k: v["n_items"] for k, v in list(json.loads((K.RES / "cropname/dev_frozen.json").read_text())["arms"].items())[:3]}
res["n_items_test"] = {k: v["n_items"] for k, v in list(json.loads((K.RES / "cropname/test_frozen.json").read_text())["arms"].items())[:3]}
print(json.dumps({k: v for k, v in res.items() if k != "cells_failed"}, indent=1))
print("FAILED CELLS", len(res["cells_failed"]))
for f in res["cells_failed"][:30]:
    print(f)
K.dump(res, "01_cropname_tables.json")
