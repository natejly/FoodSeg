"""s3deasy_numcheck: check the stage-2b sections of docs/S3D_EASY.md against the committed files they name (track MAIN/s3deasy).

    PYTHONPATH=pipeline:. python3 -m tools.s3deasy_numcheck --doc docs/S3D_EASY.md --from '^## 3\\.' --claims results/s3deasy/numcheck_claims.json --out results/s3deasy/numcheck_stage2b.json

The checking engine is the model tool `tools.voldial_r2a_numcheck`, reused unchanged (`Checker.check_doc`, `check_claims`); this module only
  * cuts the sections to check out of the document (`--from` = a regular expression for the heading line that opens the first section, `--to` = one for the heading that closes the last; default: to the end), so that the numbers of
    the earlier sections (the planner's pre-declaration, the stage-1 and stage-2a records) are not part of this check;
  * knows the (point, lo, hi) column triples of the scorer's tables (`score, score_lo, score_hi`, `median_ip, lo_ip, hi_ip`, `d_plane, d_plane_lo, d_plane_hi`, `d_bl75, ...` are found by the model tool already) and of the
    comparison tables of `eval.s3deasy_freeze` / the later TEST scoring (`diff, lo, hi`).
Rules of the model tool (they decide how the sections are written): every decimal number of a paragraph, list item or table row must be a cell of a file NAMED in that paragraph (or in the table's caption paragraph, or on a
`Sources:` line of its section), equal to the cell rounded to the number of decimals written; a signed number carries the sign of the cell; an interval `x [lo, hi]` must be the point and the two ends of ONE row; every row of a
table must be found as ONE row of a named file (all its decimals in the same row); the integer claims of `--claims` are computed from the files and must be stated in the text.  Prints what could not be found (exit 1) and writes
the full result with `--out`.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from tools import voldial_r2a_numcheck as R

_orig_triples = R.interval_triples


def _triples(cols):
    out = list(_orig_triples(cols))
    if {"diff", "lo", "hi"} <= set(cols) and ("diff", "lo", "hi") not in out:
        out.append(("diff", "lo", "hi"))
    return out


R.interval_triples = _triples


def cut_sections(text: str, start: str, end: str | None = None) -> tuple[str, int]:
    """The lines from the first heading that matches `start` to the first later heading that matches `end` (or the end of the document); the 1-based number of the first line."""
    lines = text.splitlines()
    head = re.compile(r"^#{1,6}\s")
    s = re.compile(start)
    e = re.compile(end) if end else None
    i0 = next((i for i, ln in enumerate(lines) if head.match(ln) and s.search(ln)), None)
    if i0 is None:
        raise ValueError(f"no heading matches {start!r}")
    i1 = len(lines)
    if e is not None:
        i1 = next((i for i in range(i0 + 1, len(lines)) if head.match(lines[i]) and e.search(lines[i])), len(lines))
    return "\n".join(lines[i0:i1]) + "\n", i0 + 1


def check(doc_text: str, start: str, end: str | None, root: Path, base: Path, claims: list[dict] | None, allow: list[str] | None = None) -> dict:
    section, first = cut_sections(doc_text, start, end)
    ck = R.Checker(root, base)
    res = ck.check_doc(section, allow or [])
    res["first_line"] = first
    res["section_lines"] = section.count("\n")
    if claims is not None:
        res["integer_claims"] = R.check_claims(claims, section, root, base)
    res["ok"] = bool(res["not_found_count"] == 0 and not res["units_without_source"] and not res["unresolved_files"] and not (res.get("integer_claims") or {}).get("failed"))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--doc", type=Path, default=Path("docs/S3D_EASY.md"))
    ap.add_argument("--from", dest="start", required=True, help="regular expression for the heading that opens the first section to check")
    ap.add_argument("--to", dest="end", default=None, help="regular expression for the heading that closes the last section (default: the end of the document)")
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--base", type=Path, default=Path("results/s3deasy"))
    ap.add_argument("--claims", type=Path, default=None)
    ap.add_argument("--allow", nargs="*", default=[], help="document numbers that are declared values and not results (listed in the output)")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    claims = json.loads(a.claims.read_text()) if a.claims else None
    res = check(a.doc.read_text(), a.start, a.end, a.root, a.base, claims, a.allow)
    res["doc"] = str(a.doc)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1) + "\n")
    summary = {k: (v if not isinstance(v, (dict, list)) else (len(v) if isinstance(v, list) else {kk: (len(vv) if isinstance(vv, list) else vv) for kk, vv in v.items()}))
               for k, v in res.items() if k not in ("not_found", "units_without_source", "context_warnings", "wording_warnings", "allowed")}
    print(json.dumps(summary, indent=1))
    for key in ("not_found", "units_without_source", "unresolved_files"):
        for x in res.get(key, []):
            print(f"{key}: {x}")
    for key in ("triples", "pairs", "table_rows"):
        for x in res[key]["not_found"]:
            print(f"{key} not found: {x}")
    for x in (res.get("integer_claims") or {}).get("failed", []):
        print(f"integer claim failed: {x}")
    for x in res["wording_warnings"]:
        print(f"wording warning: {x}")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
