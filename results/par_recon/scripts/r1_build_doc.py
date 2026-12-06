#!/usr/bin/env python3
"""r1_build_doc: builds section 1 of docs/RECON_EXTENT.md from r1_section1_template.md and results/par_recon/r1/tables.md, and checks the document.  Standard library only.

  run_py.sh scripti results/par_recon/scripts/r1_build_doc.py build     # section 0 stays as committed (checked against the declaration), section 1 is rebuilt
  run_py.sh scripti results/par_recon/scripts/r1_build_doc.py check     # writes results/par_recon/r1/doccheck.txt

The check: (1) section 0 is the declaration, byte for byte; (2) the tables block of the document is tables.md (headings one level lower); (3) every number of the hand-written text
(1.1, 1.2, 1.4, 1.5, 1.6) occurs in a file this track produced (a decimal number is looked up rounded to its own number of decimals; an integer of three digits or more as such).
Not checked: numbers with an exponent (read against gates.json by eye), hashes in the text.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DOC = ROOT / "docs" / "RECON_EXTENT.md"
R1 = ROOT / "results" / "par_recon" / "r1"
DECL = Path("/home/nate/data/foodseg_par/coord/recon_decl_0.md")
MARK = "\n## 1. Stage 1:"


def tables_block():
    t = (R1 / "tables.md").read_text().split("\n")
    t = t[1:] if t and t[0].startswith("<!--") else t
    return re.sub(r"(?m)^### ", "#### ", "\n".join(t).strip("\n"))


def build():
    decl = DECL.read_text()
    cur = DOC.read_text()
    part0 = cur.split(MARK)[0] if MARK in cur else cur
    if part0.rstrip("\n") != decl.rstrip("\n"):
        raise SystemExit("section 0 of the document differs from the declaration")
    sec1 = (HERE / "r1_section1_template.md").read_text().replace("{{TABLES}}", tables_block())
    DOC.write_text(decl.rstrip("\n") + "\n\n" + sec1)
    print("built", DOC, len(DOC.read_text().splitlines()), "lines")


NUM = re.compile(r"-?\d+\.\d+(?:[eE]-?\d+)?|\d+")


def corpus():
    rounded = {1: set(), 2: set(), 3: set()}
    ints = set()
    for p in sorted(R1.iterdir()):
        if p.suffix not in (".md", ".json", ".txt", ".csv") or p.name == "doccheck.txt":
            continue
        for m in NUM.finditer(p.read_text()):
            tok = m.group(0)
            if "." in tok or "e" in tok.lower():
                x = float(tok)
                for d in rounded:
                    s = f"{x:.{d}f}"
                    rounded[d].add("0." + "0" * d if s.startswith("-0.") and float(s) == 0 else s)
            else:
                ints.add(tok)
    return rounded, ints


def check():
    doc, decl = DOC.read_text(), DECL.read_text()
    problems, n_tok = [], 0
    if not doc.startswith(decl.rstrip("\n") + "\n"):
        problems.append("section 0 is not the declaration verbatim")
    tb = tables_block()
    if tb not in doc:
        problems.append("the tables block differs from tables.md")
    sec1 = doc.split(MARK, 1)[1]
    hand = sec1.replace(tb, "")
    hand = re.sub(r"`[^`]*`", " ", hand)
    hand = re.sub(r"\b[0-9a-f]{8,}\b", " ", hand)
    hand = re.sub(r"\d{4}-\d{2}-\d{2}", " ", hand)
    rounded, ints = corpus()
    for ln in hand.splitlines():
        for m in NUM.finditer(ln):
            tok = m.group(0)
            if "e" in tok.lower():
                continue
            if "." in tok:
                d = len(tok.split(".")[1])
                if d > 3:
                    continue
                n_tok += 1
                key = "0." + "0" * d if float(tok) == 0 else tok
                if key not in rounded[d]:
                    problems.append(f"decimal {tok} not found in any produced file: {ln.strip()[:110]}")
            elif len(tok) >= 3:
                n_tok += 1
                if tok not in ints:
                    problems.append(f"integer {tok} not found in any produced file: {ln.strip()[:110]}")
    out = [f"numbers checked in the hand-written text: {n_tok}", f"problems: {len(problems)}"] + problems
    out.append("RESULT: OK" if not problems else "RESULT: PROBLEMS")
    (R1 / "doccheck.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out[:2] + problems[:25] + out[-1:]))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit({"build": build, "check": check}[sys.argv[1]]() or 0)
