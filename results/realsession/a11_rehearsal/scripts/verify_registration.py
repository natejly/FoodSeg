#!/usr/bin/env python3
"""Check of the registration of amendment A11 in docs/REAL_SESSION_PREREG.md (track MAIN/realsession A11).
Run from the repository root: python3 results/realsession/a11_rehearsal/scripts/verify_registration.py > results/realsession/a11_rehearsal/registration_verification.txt
Checks: (1) the planner's file hashes to the sha256 the document states; (2) the lines of the planner's text in the document are the file's lines, verbatim and in order;
(3) the block sits after A10 with MAIN's note and before section 9; (4) against the parent of the A11 commit the document only gained lines (nothing outside the A11 block was edited);
(5) the worker's reading follows the verbatim text inside the A11 block."""
import hashlib
import re
import subprocess
import sys

SRC = "/home/nate/data/foodseg_main/realsession/AMEND_A11.md"
DOC = "docs/REAL_SESSION_PREREG.md"
A11_COMMIT = "571cb79a"


def main() -> int:
    ok = True
    raw = open(SRC, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    doc = open(DOC, encoding="utf-8").read()
    lines = doc.split("\n")
    src = raw.decode("utf-8").rstrip("\n").split("\n")
    stated = re.search(r"AMEND_A11\.md` \((\d+) lines, sha256 `([0-9a-f]{64})`", doc)
    c1 = bool(stated) and stated.group(2) == sha and int(stated.group(1)) == len(src)
    print(f"1. sha256 of {SRC}: {sha}; the document states {stated.group(2) if stated else None} and {stated.group(1) if stated else None} lines: {'OK' if c1 else 'MISMATCH'}")
    i = lines.index(src[0])
    c2 = lines[i:i + len(src)] == src
    print(f"2. the {len(src)} lines of the planner's text start at line {i + 1} of the document and equal the file line by line: {'OK' if c2 else 'MISMATCH'}")
    h11 = next(k for k, l in enumerate(lines) if l.startswith("### A11, "))
    h9 = next(k for k, l in enumerate(lines) if l == "## 9. Reproduce")
    note = next(k for k, l in enumerate(lines) if l.startswith("**MAIN's note on A10**"))
    rd = next(k for k, l in enumerate(lines) if l.startswith("*Worker's reading of A11 ("))
    c3 = note < h11 < i < rd < h9
    print(f"3. order of the lines: MAIN's note on A10 at {note + 1}, heading of A11 at {h11 + 1}, planner's text at {i + 1}, the worker's reading at {rd + 1}, section 9 at {h9 + 1}: {'OK' if c3 else 'WRONG ORDER'}")
    parent = subprocess.run(["git", "show", f"{A11_COMMIT}^:{DOC}"], capture_output=True, text=True, check=True).stdout.split("\n")
    # the parent must be a subsequence of the current document with every extra line inside [h11, h9)
    j, extra_outside = 0, 0
    for k, l in enumerate(lines):
        if j < len(parent) and l == parent[j]:
            j += 1
        elif not (h11 <= k < h9):
            extra_outside += 1
    c4 = j == len(parent) and extra_outside == 0
    print(f"4. against the parent of {A11_COMMIT} the document gained {len(lines) - len(parent)} lines, all inside the A11 block (lines {h11 + 1} to {h9}); {len(parent) - j} parent lines missing, {extra_outside} extra lines outside the block: {'OK' if c4 else 'FAILED'}")
    c5 = rd == i + len(src) + 1
    print(f"5. the worker's reading starts at line {rd + 1}, one blank line after the planner's last line (line {i + len(src)}): {'OK' if c5 else 'NOT ADJACENT'}")
    ok = c1 and c2 and c3 and c4 and c5
    print("RESULT:", "all checks passed" if ok else "A CHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
