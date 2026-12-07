"""writeup_numcheck_power: how many wrong numbers does the number check of a kit document catch?

    python -m tools.writeup_numcheck_power --doc docs/writeup/METHODS.md --n 80 --seed 1 [--allow 100] [--csv docs/writeup/tables/methods_numcheck_power.csv --note "..."]

Picks `--n` numbers at random among those that `tools.writeup_numcheck` checks (cross-reference numbers, heading numbers, numbers of `Sources:` lines are not
candidates), changes ONE of them at a time (a decimal by three units of its last digit, an integer by 7, an ISO date by its last digit), runs the check on the
changed copy, and counts a mutation as caught when the changed number is reported as not found or unanchored.  Prints `mutations N, caught K`; with `--csv`
appends one row (seed, mutations, caught, document, note) to the file.  A copy of the document in the temporary folder is used; the document is not touched.
A run takes about 3 to 6 seconds per mutation.
"""
from __future__ import annotations

import argparse
import csv
import random
import re
import tempfile
from pathlib import Path

from tools import writeup_numcheck as N


def candidates(text: str) -> list[tuple[int, int, str, str]]:
    out = []
    for m in N.NUM_RE.finditer(text):
        tok, kind = N.norm_token(m.group(0)), m.lastgroup
        if kind == "int" and len(tok) < 2:
            continue
        if kind != "date" and N.XREF.search(text[max(0, m.start() - 60):m.start()]):
            continue
        ls = text.rfind("\n", 0, m.start()) + 1
        if re.match(r"#{1,6}\s", text[ls:ls + 8]) or re.match(r"\s*(\*\*)?Sources?\b", text[ls:ls + 20], re.I):
            continue
        out.append((m.start(), m.end(), tok, kind))
    return out


def mutate(tok: str, kind: str) -> str:
    if kind == "date":
        return tok[:-1] + ("9" if tok[-1] != "9" else "8")
    if "." in tok:
        d = len(tok.split(".")[1])
        return f"{float(tok) + 10 ** -d * 3:.{d}f}"
    return str(int(tok) + 7)


def run(doc: Path, n: int, seed: int, allow=("100",), root: Path | None = None) -> tuple[int, int, list[tuple[str, str, str]]]:
    root = root or N.repo_root(doc.parent)
    text = doc.read_text()
    cands = candidates(text)
    random.seed(seed)
    pick = random.sample(cands, min(n, len(cands)))
    caught, missed = 0, []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "mutant.md"
        for a, b, tok, kind in pick:
            new = mutate(tok, kind)
            tmp.write_text(text[:a] + new + text[b:])
            r = N.check(tmp, root, allow=allow)
            if any(x["number"] == N.norm_token(new) for x in r["not_found"] + r["unanchored"]):
                caught += 1
            else:
                missed.append((tok, new, text[max(0, a - 40):b + 20].replace("\n", " ")))
    return len(pick), caught, missed


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, required=True)
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--allow", nargs="*", default=["100"])
    ap.add_argument("--csv", type=Path, default=None)
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    n, caught, missed = run(a.doc.resolve(), a.n, a.seed, tuple(a.allow))
    print(f"mutations {n}, caught {caught}, missed {n - caught}")
    for t in missed[:20]:
        print("  MISSED", t)
    if a.csv:
        new = not a.csv.exists()
        with a.csv.open("a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if new:
                w.writerow(["seed", "mutations", "caught", "document", "note"])
            w.writerow([a.seed, n, caught, str(a.doc), a.note])


if __name__ == "__main__":
    main()
