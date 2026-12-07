"""writeup_glossary_check: every evidence quote of the glossary is still in the document it cites, and every row of the glossary has evidence.

    python -m tools.writeup_glossary_check [--csv docs/writeup/tables/glossary_evidence.csv]
        [--studies-csv docs/writeup/tables/glossary_studies_evidence.csv] [--doc docs/writeup/GLOSSARY.md] [--json out.json]

Run from `pipeline/` (`export PYTHONPATH=pipeline:.` from the repository root works as well); the repository root is found with
`git rev-parse --show-toplevel`.  The table `glossary_evidence.csv` has the columns label, kind, study, file, line, quote: for every row of the
glossary's table of labels at least one verbatim piece of one line of `file` (the line the drafting worker took the definition from;
a row that rests on two lines has two evidence rows).  `glossary_studies_evidence.csv` has the same columns for the studies table: label is
the first cell of the row (document and stage), study is "what it is" or "outcome", and the quote is the sentence the table gives.

Quotes.  A row is

* `at_line`   when the quote (whitespace collapsed) is a substring of line `line` of `file`;
* `moved`     when it is on a line within 5 lines of `line` (the document was edited above it);
* `elsewhere` when it is on another line of the file;
* `missing`   when it is nowhere in the file, or the file is absent.

Coverage (when `--doc` exists).  Every row of the table of labels must have an evidence row with the same label and the same kind (the
columns `label` and `kind` of the evidence table; a label and kind with n table rows needs n evidence rows), every evidence row must belong to a
row of the table, and every row of the studies table must have a row in the studies evidence table.

Exit status 1 when a quote is missing or a row is uncovered.  The check proves that the quoted line exists where the glossary says and that no row
is without a quote; that the definition follows from the quote was checked by a second reader and by the worker (docs/writeup/GLOSSARY.md, section
"How this file was checked"), not by this tool.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


def repo_root(start: Path | None = None) -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, cwd=start or Path.cwd(), check=True)
    return Path(out.stdout.strip())


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def check_rows(rows: list[dict], root: Path) -> dict:
    cache: dict[str, list[str] | None] = {}

    def lines(path: str) -> list[str] | None:
        if path not in cache:
            f = root / path
            cache[path] = [_norm(x) for x in f.read_text(errors="ignore").split("\n")] if f.is_file() else None
        return cache[path]

    counts = {"at_line": 0, "moved": 0, "elsewhere": 0, "missing": 0}
    problems: list[dict] = []
    for r in rows:
        L = lines(r["file"])
        q = _norm(r["quote"])
        status = "missing"
        if L is not None and q:
            try:
                n = int(r["line"])
            except ValueError:
                n = -1
            if 1 <= n <= len(L) and q in L[n - 1]:
                status = "at_line"
            else:
                near = [m for d in range(1, 6) for m in (n - d, n + d) if 1 <= m <= len(L) and q in L[m - 1]]
                if near:
                    status = "moved"
                elif any(q in x for x in L):
                    status = "elsewhere"
        counts[status] += 1
        if status != "at_line":
            problems.append({"label": r["label"], "study": r["study"], "file": r["file"], "line": r["line"], "status": status})
    return {"rows": len(rows), **counts, "problems": problems}


def _cells(line: str) -> list[str]:
    """Cells of a markdown table row (an escaped bar stays inside its cell)."""
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def _section_rows(text: str, heading: str) -> list[list[str]]:
    """The table rows (cells) of the section whose heading is `## <heading>`; header and separator rows are skipped."""
    out: list[list[str]] = []
    inside = False
    for ln in text.split("\n"):
        if ln.startswith("## "):
            inside = ln[3:].strip() == heading
            continue
        if inside and ln.startswith("|"):
            cells = _cells(ln)
            if cells and not set(cells[0]) <= set("-: ") and cells[0] != "label" and not cells[0].startswith("document"):
                out.append(cells)
    return out


def _plain(cell: str) -> str:
    return cell.replace("`", "").replace("\\|", "|").strip()


def label_items(cell: str) -> list[str]:
    """The labels a label cell names: its backticked items and the whole cell without backticks (`J1, J2` is one label)."""
    items = [x.replace("\\|", "|") for x in re.findall(r"`([^`]+)`", cell)]
    return items + [_plain(cell)]


def check_coverage(doc_text: str, evidence: list[dict], studies_evidence: list[dict] | None) -> dict:
    """Rows of the table of labels without evidence, evidence rows without a table row, rows of the studies table without evidence.
    A table row (label cell, kind cell) is covered by an evidence row with the same label and kind; a (label, kind) that has n table rows
    needs at least n evidence rows (a row with two quotes can hide a missing quote of another row of the same label and kind)."""
    ev_count: dict[tuple[str, str], int] = defaultdict(int)
    for r in evidence:
        ev_count[(r["label"], r.get("kind", ""))] += 1
    table = _section_rows(doc_text, "The glossary, by label")
    need: dict[tuple[str, str], int] = defaultdict(int)
    uncovered: list[str] = []
    for cells in table:
        kind = _plain(cells[2]) if len(cells) > 2 else ""
        hit = [x for x in label_items(cells[0]) if (x, kind) in ev_count]
        if not hit:
            uncovered.append(f"{_plain(cells[0])} / {kind}")
            continue
        need[(hit[0], kind)] += 1
    too_few = [f"{lab} / {kind}: {n} rows, {ev_count[(lab, kind)]} evidence rows" for (lab, kind), n in need.items() if ev_count[(lab, kind)] < n]
    orphans = sorted(f"{lab} / {kind}" for (lab, kind) in set(ev_count) - set(need))
    res = {"table_rows": len(table), "uncovered": uncovered, "too_few": too_few, "orphans": orphans}
    if studies_evidence is not None:
        keys = {r["label"] for r in studies_evidence}
        srows = _section_rows(doc_text, "The studies")
        res["studies_rows"] = len(srows)
        res["studies_uncovered"] = [_plain(c[0]) for c in srows if _plain(c[0]) not in keys]
        res["studies_orphans"] = sorted(keys - {_plain(c[0]) for c in srows})
    return res


def _read(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="docs/writeup/tables/glossary_evidence.csv")
    ap.add_argument("--studies-csv", default="docs/writeup/tables/glossary_studies_evidence.csv")
    ap.add_argument("--doc", default="docs/writeup/GLOSSARY.md")
    ap.add_argument("--json", default=None)
    a = ap.parse_args(argv)
    root = repo_root()
    rows = _read(root / a.csv)
    res = check_rows(rows, root)
    print(f"{res['rows']} rows: {res['at_line']} at the cited line, {res['moved']} moved (within 5 lines), {res['elsewhere']} elsewhere in the file, {res['missing']} missing")
    for p in res["problems"][:20]:
        print("  ", p["status"], p["label"], p["study"], p["file"], p["line"])
    bad = res["missing"]
    srows = None
    if (root / a.studies_csv).is_file():
        srows = _read(root / a.studies_csv)
        sres = check_rows(srows, root)
        res["studies"] = sres
        print(f"studies table: {sres['rows']} rows: {sres['at_line']} at the cited line, {sres['moved']} moved, {sres['elsewhere']} elsewhere, {sres['missing']} missing")
        for p in sres["problems"][:20]:
            print("  ", p["status"], p["label"], p["study"], p["file"], p["line"])
        bad += sres["missing"]
    if (root / a.doc).is_file():
        cov = check_coverage((root / a.doc).read_text(errors="ignore"), rows, srows)
        res["coverage"] = cov
        line = (f"coverage: {cov['table_rows']} rows of the table of labels, {len(cov['uncovered'])} without evidence, "
                f"{len(cov['too_few'])} labels with fewer evidence studies than rows, {len(cov['orphans'])} evidence labels without a row")
        if "studies_rows" in cov:
            line += f"; {cov['studies_rows']} rows of the studies table, {len(cov['studies_uncovered'])} without evidence, {len(cov['studies_orphans'])} evidence keys without a row"
        print(line)
        for k in ("uncovered", "too_few", "orphans", "studies_uncovered", "studies_orphans"):
            for x in cov.get(k, [])[:10]:
                print("  ", k, x[:140])
        bad += sum(len(cov.get(k, [])) for k in ("uncovered", "too_few", "orphans", "studies_uncovered", "studies_orphans"))
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=1))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
