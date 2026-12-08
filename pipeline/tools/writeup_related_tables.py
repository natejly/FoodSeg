"""writeup_related_tables: the two tables of docs/writeup/RELATED_WORK.md, generated from their CSV files.

    python -m tools.writeup_related_tables [--write] [--check]

Run from `pipeline/`.  Without a flag the tool only reports.  `--write` rewrites the generated blocks of `docs/writeup/RELATED_WORK.md`
(`<!-- block: NAME -->` ... `<!-- end: NAME -->`) and the booktabs files `docs/writeup/tables/NAME.tex`; `--check` regenerates and compares with the
committed text (exit status 1 on a difference, on a missing block, or on a CSV cell that is empty where a value is required).

Tables (CSV in `docs/writeup/tables/`):
  related_closest_systems.csv  system, sensor_and_input, evaluated_on, metric, number_as_reported, where, key
                               one row per number quoted from a primary page: the number is a short verbatim quote, `where` names the page, table or section of
                               the version that was read.  Numbers in different rows are not comparable (different data, sensors and metrics).
  related_repo_uses.csv        work, key, tier, used_where, used_for
                               one row per work that the repository's documents cite: tier is used, tested, evidence or background; where (document, with line) and
                               what for.  The table of the document shows the rows whose tier is not background; the CSV keeps all rows.
  related_works.csv            section, group, label, title, key, what_it_did, relation
                               one row per work, in the order of the text: what the work did (from its abstract or primary page) and how this project relates to
                               it; one generated block `related-works-<section>` per section id, with a bold line whenever `group` changes.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = "docs/writeup/RELATED_WORK.md"
WORKS_CSV = "docs/writeup/tables/related_works.csv"
WORKS_COLUMNS = ["section", "group", "label", "title", "key", "what_it_did", "relation"]
TABLES = {
    "related-closest": {
        "csv": "docs/writeup/tables/related_closest_systems.csv",
        "tex": "docs/writeup/tables/related_closest_systems.tex",
        "columns": [("system", "System"), ("sensor_and_input", "Sensor and input"), ("evaluated_on", "Evaluated on"), ("metric", "Metric"),
                    ("number_as_reported", "Number as reported"), ("where", "Where in the source"), ("key", "Source")],
        "required": ["system", "sensor_and_input", "evaluated_on", "metric", "number_as_reported", "where", "key"],
        "key_columns": ["key"],
    },
    "related-uses": {
        "csv": "docs/writeup/tables/related_repo_uses.csv",
        "tex": "docs/writeup/tables/related_repo_uses.tex",
        "columns": [("work", "Work"), ("key", "Key"), ("tier", "Kind of use"), ("used_where", "Used where (document)"), ("used_for", "Used for")],
        "required": ["work", "key", "tier", "used_where", "used_for"],
        "key_columns": ["key"],
        "shown": lambda r: r["tier"].strip() != "background",
    },
}


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _md_cell(s: str, key_col: bool) -> str:
    s = " ".join(str(s).split()).replace("|", "\\|")
    if key_col and s:
        s = "; ".join("[%s]" % k.strip() for k in re.split(r"[;,]", s) if k.strip())
    return s


def shown_rows(spec: dict, rows: list[dict]) -> list[dict]:
    f = spec.get("shown")
    return [r for r in rows if f(r)] if f else rows


def render_md(spec: dict, rows: list[dict]) -> str:
    rows = shown_rows(spec, rows)
    head = [h for _, h in spec["columns"]]
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_md_cell(r[c], c in spec["key_columns"]) for c, _ in spec["columns"]) + " |")
    return "\n".join(out)


_TEX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def _tex(s: str) -> str:
    return "".join(_TEX.get(ch, ch) for ch in " ".join(str(s).split()))


def render_tex(spec: dict, rows: list[dict]) -> str:
    rows = shown_rows(spec, rows)
    n = len(spec["columns"])
    lines = [r"\begin{tabular}{" + "p{%.2f\\linewidth}" % (0.96 / n) * n + "}", r"\toprule"]
    lines.append(" & ".join(r"\textbf{%s}" % _tex(h) for _, h in spec["columns"]) + r" \\")
    lines.append(r"\midrule")
    for r in rows:
        cells = []
        for c, _ in spec["columns"]:
            v = r[c]
            if c in spec["key_columns"]:
                v = "; ".join("\\cite{%s}" % k.strip() for k in re.split(r"[;,]", v) if k.strip())
                cells.append(v)
            else:
                cells.append(_tex(v))
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}", ""]
    return "\n".join(lines)


def problems_in_rows(spec: dict, rows: list[dict]) -> list[str]:
    out = []
    if not rows:
        out.append("no rows")
    for i, r in enumerate(rows, 2):
        for c in spec["required"]:
            if c not in r or not str(r[c]).strip():
                out.append("row %d: empty required column %s" % (i, c))
    return out


def render_works(rows: list[dict]) -> str:
    """Bullet list of the works of one section, a bold line at every change of group: label, title, key, what the work did, how the project relates."""
    out: list[str] = []
    cur = None
    for r in rows:
        g = " ".join(r["group"].split())
        if g != cur:
            if out:
                out.append("")
            out.append("**%s**" % g)
            out.append("")
            cur = g
        did = " ".join(r["what_it_did"].split())
        rel = " ".join(r["relation"].split())
        title = " ".join(r["title"].split()).replace("*", "\\*").replace("_", "\\_")
        out.append("- **%s**, *%s* [%s]. %s *Relation:* %s" % (" ".join(r["label"].split()), title, r["key"].strip(), did, rel))
    return "\n".join(out)


def works_by_section(root: Path = ROOT) -> tuple[dict[str, list[dict]], list[str]]:
    p = root / WORKS_CSV
    if not p.exists():
        return {}, ["%s is missing" % WORKS_CSV]
    rows = read_csv(p)
    probs = []
    if not rows:
        probs.append("no rows in %s" % WORKS_CSV)
    secs: dict[str, list[dict]] = {}
    for i, r in enumerate(rows, 2):
        for c in WORKS_COLUMNS:
            if c not in r or not str(r[c]).strip():
                probs.append("%s row %d: empty column %s" % (WORKS_CSV, i, c))
        secs.setdefault(r.get("section", "").strip(), []).append(r)
    return secs, probs


def replace_block(text: str, name: str, body: str) -> tuple[str, bool]:
    pat = re.compile(r"(<!--\s*block:\s*%s\s*-->\n)(.*?)(\n<!--\s*end:\s*%s\s*-->)" % (re.escape(name), re.escape(name)), re.S)
    m = pat.search(text)
    if not m:
        return text, False
    return text[:m.start(2)] + body + text[m.end(2):], True


def generate(root: Path = ROOT) -> dict[str, dict]:
    """name -> {"md", "tex", "rows", "problems"} from the committed CSV files."""
    res = {}
    for name, spec in TABLES.items():
        p = root / spec["csv"]
        rows = read_csv(p) if p.exists() else []
        res[name] = {"rows": rows, "md": render_md(spec, rows) if rows else "", "tex": render_tex(spec, rows) if rows else "", "problems": problems_in_rows(spec, rows) if p.exists() else ["%s is missing" % spec["csv"]]}
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    gen = generate()
    doc_path = ROOT / DOC
    text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
    bad = 0
    new_text = text
    for name, spec in TABLES.items():
        g = gen[name]
        for pr in g["problems"]:
            print("ERROR: %s: %s" % (spec["csv"], pr))
            bad += 1
        if g["problems"]:
            continue
        new_text, found = replace_block(new_text, name, g["md"])
        if not found:
            print("ERROR: %s has no block %s" % (DOC, name))
            bad += 1
        tex_path = ROOT / spec["tex"]
        if a.write:
            tex_path.write_text(g["tex"], encoding="utf-8")
        elif a.check:
            if not tex_path.exists() or tex_path.read_text(encoding="utf-8") != g["tex"]:
                print("ERROR: %s differs from the regenerated table" % spec["tex"])
                bad += 1
        print("%s: %d rows" % (name, len(g["rows"])))
    secs, wprobs = works_by_section()
    for pr in wprobs:
        print("ERROR:", pr)
        bad += 1
    for sid, rows in secs.items():
        new_text, found = replace_block(new_text, "related-works-" + sid, render_works(rows))
        if not found:
            print("ERROR: %s has no block related-works-%s" % (DOC, sid))
            bad += 1
    print("works: %d rows in %d sections" % (sum(len(v) for v in secs.values()), len(secs)))
    if a.write and not bad:
        doc_path.write_text(new_text, encoding="utf-8")
    elif a.check and new_text != text:
        print("ERROR: %s differs from the regenerated blocks (run --write)" % DOC)
        bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
