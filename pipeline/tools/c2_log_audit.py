"""c2_log_audit: what the logs of the CONFIRM-2 run and of its rehearsal may show (pre-registration 8.2 item 3, P1 of 8.1).

    PYTHONPATH=pipeline:. python3 -m tools.c2_log_audit PATH [PATH ...] [--names FILE]

PATH is a log file or a directory (searched recursively; every regular file is read as text, a file with a NUL byte near its start is skipped).  While the run is in progress only (8.2 item 3 of the final text) the exit status, the wall time and, per cell, the number
of kept items and the number of items that carry a name; the ids of failing plates and which comparison failed; the keys and identity flags of their rows; and the scheduler's record of a job (state, node, times) may be read: never a name or a count by name, and no volume, calorie or error of any arm before stage 2 of the arm scorer has printed.  The audit reports, per line, the rule
that fired and NEVER the line itself:
  name           a food name as a whole word, any case: the five names of the cap's class S2 (2.2; pipeline/eval/c2_arms.py S2_NAMES) and every name of the list given with --names (one per line; the rehearsal passes the frozen prior table's)
  count_by_name  a name followed or preceded by a number (`rice: 12`, `rice=12`, `rice 12`, `12 rice`) or a mapping of quoted names to counts (`'rice': 12`)
  volume         the word volume(s), v_stock, v_c1, v_t2, ml or cm3 in a line that holds a number
  calorie        kcal or calorie(s) in a line that holds a number
  error          ape, mape, signed / median / item / absolute / pct error in a line that holds a number
PERMITTED shapes (removed from a line before the volume, calorie and error rules look at it, so that their digits are no number): the id of a plate (s and six digits), a code of an arm, hypothesis or flag (R0, T2, C1, HA3, D6t, FROZEN1: one or two capital letters and one or two digits), the key of a row (gid, chain_item_id, item_id, row_key and the integer after it) and an identity flag
(identity_pass, identity_conflict, inputs_ok, carve_available = true | false | 0 | 1).  A value next to them (a decimal, a unit, a count by name, a name) is found as before; names and counts by name are looked for in the whole line.  Everything else stays as it was.
Exit 0 = nothing found; 1 = findings; 2 = a path does not exist.  A heuristic: it finds the shapes of leak that a rehearsal can produce (the planted cases of its test); a name that is in no list is not found, and a clean audit proves nothing about a log it did not read.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CAP_NAMES = ("crisps", "potato chips", "potato crisps", "taco shell", "tortilla chips")           # S2 of 2.2 (amendment A3 of docs/FULL_PLATES_THIN.md)
NUM = r"[-+]?\d+(?:\.\d+)?"
VOLUME = re.compile(rf"\b(?:volumes?|v_stock|v_c1|v_t2|ml|cm3)\b[^\n]*{NUM}|{NUM}[^\n]*\b(?:volumes?|v_stock|v_c1|v_t2|ml|cm3)\b", re.I)
CALORIE = re.compile(rf"\b(?:kcal|calories?)\b[^\n]*{NUM}|{NUM}[^\n]*\b(?:kcal|calories?)\b", re.I)
ERROR = re.compile(rf"\b(?:ape|mape|signed(?: item)? error|median(?: item)? error|item error|abs(?:olute)? error|pct error)\b[^\n]*{NUM}", re.I)
SCENE_ID = re.compile(r"\bs\d{6}\b")                                                           # the id of a plate (failing plates may be named)
ARM_CODE = re.compile(r"\b(?:[A-Z]{1,2}\d{1,2}t?|FROZEN[12])\b")                                 # which comparison failed: R0, T2, C1, HA3, D6t, S18, FROZEN1
ROW_KEY = re.compile(r"\b(?:gid|chain_item_id|item_id|row_key)\b\s*[=:]?\s*\d+(?![\d.]*\d)", re.I)    # the key of a row: an integer that no decimal follows
IDENTITY_FLAG = re.compile(r"\b(?:identity_pass|identity_conflict|inputs_ok|carve_available)\b\s*[=:]\s*(?:true|false|0|1)\b", re.I)
PERMITTED = (ROW_KEY, IDENTITY_FLAG, SCENE_ID, ARM_CODE)
DICT_COUNT = re.compile(r"""['"][A-Za-z][A-Za-z ,'-]{2,40}['"]\s*:\s*\d+""")


def name_rules(names) -> tuple[re.Pattern, re.Pattern]:
    alt = "|".join(re.escape(n) for n in sorted(set(names), key=len, reverse=True))
    return (re.compile(rf"\b(?:{alt})\b", re.I),
            re.compile(rf"\b(?:{alt})\b\s*[:=]\s*\d+|\b(?:{alt})\b\s+\d+|\d+\s*[x\u00d7]?\s+(?:{alt})\b", re.I))


def audit_text(text: str, names=()) -> list[tuple[int, str]]:
    """[(line number, rule)] of every line that holds forbidden content (see the module text)."""
    name_re, count_re = name_rules([*CAP_NAMES, *names])
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        cleaned = ln
        for keep in PERMITTED:
            cleaned = keep.sub(" ", cleaned)
        for rule, rx in (("name", name_re), ("count_by_name", count_re), ("count_by_name", DICT_COUNT), ("volume", VOLUME), ("calorie", CALORIE), ("error", ERROR)):
            if rx.search(ln if rule in ("name", "count_by_name") else cleaned):
                out.append((i, rule))
    return sorted(set(out))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--names", type=Path, default=None, help="one food name per line: a name in a log is a finding")
    a = ap.parse_args(argv)
    names = [ln.strip() for ln in a.names.read_text().splitlines() if ln.strip() and not ln.startswith("#")] if a.names else []
    files: list[Path] = []
    for p in a.paths:
        if not p.exists():
            print(f"REFUSED: {p} does not exist", file=sys.stderr)
            return 2
        files += sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
    found = 0
    for f in files:
        b = f.read_bytes()
        if b"\0" in b[:4096]:
            continue
        for ln, rule in audit_text(b.decode("utf-8", "replace"), names):
            print(f"{f}:{ln}: {rule}")
            found += 1
    print(f"c2_log_audit: {len(files)} file(s), {found} finding(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
