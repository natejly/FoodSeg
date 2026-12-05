"""voldial_r2b_numcheck: every decimal number in the results sections of docs/VOL_DIAL_F7.md (from the heading '## 1.' on) must appear, as written, in one of the source files (the generated report, csv files, json files).

    python -m tools.voldial_r2b_numcheck --doc docs/VOL_DIAL_F7.md --sources results/voldial/round2b/round2b_report.md [more files or directories ...] [--allow 0.3 0.05 ...]

Prints the numbers that are found nowhere (exit 1) and the counts.  Integers are not checked (counts and years); a number with a decimal point in a code span or a table is checked like any other.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

NUM = re.compile(r"(?<![\w.])-?\d+\.\d+(?![\w.]*\d)")


def tokens(text: str) -> set[str]:
    return {m.group(0).lstrip("-") for m in NUM.finditer(text)}


def source_text(paths) -> str:
    out = []
    for p in map(Path, paths):
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.suffix in (".csv", ".json", ".md", ".txt"))
        out += [f.read_text(errors="ignore") for f in files]
    return "\n".join(out)


def check(doc: str, sources: str, allow=()) -> dict:
    body = doc.split("\n## 1.", 1)[1] if "\n## 1." in doc else doc
    want = tokens(body) - set(allow)
    have = sources
    missing = sorted(t for t in want if not re.search(r"(?<![\w.])-?" + re.escape(t) + r"(?![\d])", have))
    # a rounded value may be written with one decimal in the doc and more in a csv: accept a source number that rounds to it
    nums = [float(x) for x in re.findall(r"-?\d+\.\d+", have)] if missing else []
    still = []
    for t in missing:
        d = len(t.split(".")[1])
        v = float(t)
        if not any(abs(round(x, d) - v) < 10 ** -(d + 1) or abs(round(-x, d) - v) < 10 ** -(d + 1) for x in nums):
            still.append(t)
    return {"numbers_checked": len(want), "found_as_written": len(want) - len(missing), "found_by_rounding": len(missing) - len(still), "not_found": still}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, required=True)
    ap.add_argument("--sources", nargs="+", required=True)
    ap.add_argument("--allow", nargs="*", default=[])
    a = ap.parse_args(argv)
    r = check(a.doc.read_text(), source_text(a.sources), a.allow)
    print(r)
    raise SystemExit(1 if r["not_found"] else 0)


if __name__ == "__main__":
    main()
