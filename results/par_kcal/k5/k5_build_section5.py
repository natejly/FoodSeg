#!/usr/bin/env python3
"""K5: assemble section 5 of docs/KCAL_STAGE.md from the hand-written template and the runner's files (standard library only).

run (from the worktree root):  run_py.sh scripti results/par_kcal/k5/k5_build_section5.py

The template (results/par_kcal/k5/section5_template.md) holds the text of section 5 and markers on lines of their own:
  @@COUNTLINE <prefix>@@   the first line of results/par_kcal/k5/counts.txt that starts with <prefix>
  @@ENDPOINTS@@            the endpoint table of results/par_kcal/heldout/tables.md
  @@BLOCKS <prefix>@@      every '### ' block of tables.md whose title starts with <prefix> (title as '##### ', then the table rows, verbatim)
  @@SECTION <prefix>@@     the body of the '## ' section of tables.md whose title starts with <prefix> (verbatim)
  @@H2PER@@                results/par_kcal/k5/h2_per_object.md
The result is inserted into docs/KCAL_STAGE.md immediately before '## Amendments' (an earlier section 5 is replaced); nothing else of the document is touched.
"""
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
DOC = WT / "docs/KCAL_STAGE.md"
K5 = WT / "results/par_kcal/k5"
HELD = WT / "results/par_kcal/heldout"
START = "## 5. The held-out scoring (run once, after the freeze)"
END = "## Amendments\n"

tables = (HELD / "tables.md").read_text().split("\n")
counts = (K5 / "counts.txt").read_text().split("\n")


def blocks(prefix):
    """All '### ' blocks of tables.md whose title starts with prefix: list of (title, [table rows])."""
    out = []
    i = 0
    while i < len(tables):
        line = tables[i]
        if line.startswith("### ") and line[4:].startswith(prefix):
            rows = []
            j = i + 1
            while j < len(tables) and not tables[j].startswith("#"):
                if tables[j].startswith("|"):
                    rows.append(tables[j])
                j += 1
            out.append((line[4:], rows))
            i = j
        else:
            i += 1
    return out


def section(prefix):
    """Body of the '## ' section of tables.md whose title starts with prefix (without the closing run.json remark)."""
    for i, line in enumerate(tables):
        if line.startswith("## ") and line[3:].startswith(prefix):
            j = i + 1
            while j < len(tables) and not tables[j].startswith("## "):
                j += 1
            body = [l for l in tables[i + 1:j] if not l.startswith("run.json carries")]
            while body and body[0] == "":
                body.pop(0)
            while body and body[-1] == "":
                body.pop()
            return body
    raise SystemExit("section not found: " + prefix)


def expand(line):
    m = re.fullmatch(r"(- )?@@(\w+)(?: (.*))?@@", line)
    if not m:
        return [line]
    bullet, kind, arg = m.group(1) or "", m.group(2), m.group(3)
    if kind == "COUNTLINE":
        hit = [c for c in counts if c.startswith(arg)]
        if not hit:
            raise SystemExit("counts.txt has no line starting with: " + arg)
        return [bullet + hit[0].strip()]
    if kind == "ENDPOINTS":
        i = next(k for k, l in enumerate(tables) if l.startswith("| endpoint |"))
        j = i
        while tables[j].startswith("|"):
            j += 1
        return tables[i:j]
    if kind == "BLOCKS":
        bl = blocks(arg)
        if not bl:
            raise SystemExit("no block starts with: " + arg)
        out = []
        for title, rows in bl:
            out += ["##### " + title, ""] + rows + [""]
        return out[:-1]
    if kind == "SECTION":
        return section(arg)
    if kind == "H2PER":
        return [l for l in (K5 / "h2_per_object.md").read_text().split("\n") if l]
    raise SystemExit("unknown marker: " + line)


def main():
    tpl = (K5 / "section5_template.md").read_text()
    out = []
    for line in tpl.split("\n"):
        out += expand(line)
    text = "\n".join(out)
    if not text.endswith("\n\n"):
        text = text.rstrip("\n") + "\n\n"
    assert text.startswith(START), "the template must start with the heading of section 5"
    doc = DOC.read_text()
    if START in doc:                                   # rebuild: cut the old section 5 out first
        a = doc.index(START)
        b = doc.index(END, a)
        doc = doc[:a] + doc[b:]
    assert doc.count(END) == 1
    k = doc.index(END)
    DOC.write_text(doc[:k] + text + doc[k:])
    print(f"section 5 written: {len(text.splitlines())} lines, {len(text)} characters; document now {len((doc[:k] + text + doc[k:]).splitlines())} lines")


if __name__ == "__main__":
    sys.exit(main())
