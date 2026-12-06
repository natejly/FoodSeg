"""MAIN/realsession A10.1: register PAR/kcal's dated note to A10 VERBATIM as A10.1 in docs/REAL_SESSION_PREREG.md (end of section 8, before the section 'Reproduce', as every amendment before it),
followed by MAIN's note, and verify by script.  Only ever ADDS text: the old text of the document is kept byte for byte (checked), PAR's text is copied line by line except that its first line,
a heading, becomes a bold line.

usage: python register_a10_1.py WORKTREE NOTE.md EXPECTED_SHA256 MAIN_NOTE_TEMPLATE.md CHECK_COMMIT VERIFICATION_OUT.txt
  WORKTREE            a folder that has docs/REAL_SESSION_PREREG.md (MAIN's worktree, or a copy of docs/ for a dry run)
  MAIN_NOTE_TEMPLATE  the text of "MAIN's note on A10.1"; the words @@TS@@ and @@CHK@@ are replaced by the registration time and the commit of the check folder
The registration time is read from `date` when the script runs (it must be CST).
"""
import hashlib
import subprocess
import sys
from pathlib import Path

WT, NOTEF, EXPECT, TEMPL, CHK, VOUT = sys.argv[1:7]
WT, NOTEF = Path(WT), Path(NOTEF)
prereg = WT / "docs" / "REAL_SESSION_PREREG.md"
V = []


def say(s):
    V.append(s)
    print(s)


raw = NOTEF.read_bytes()
sha = hashlib.sha256(raw).hexdigest()
say(f"note {NOTEF}: sha256 {sha}; expected {EXPECT}: {'equal' if sha == EXPECT else 'DIFFERENT'}")
if sha != EXPECT:
    raise SystemExit("the note changed: stop")
text = raw.decode("utf-8")
assert "\r" not in text, "carriage return in the note"
plines = text.split("\n")
assert plines[-1] == "" and len(plines) == 26, len(plines)            # 25 lines, each ending in a newline
plines = plines[:-1]
assert plines[0].startswith("### Dated note A10.1 to the addendum A10: ")
bold_first = "**" + plines[0][len("### "):] + "**"
ts = subprocess.check_output(["date", "+%Y-%m-%d %H:%M"], text=True).strip()
tz = subprocess.check_output(["date", "+%Z"], text=True).strip()
assert tz == "CST", tz
CHECK = "results/realsession/a10_1_check"
heading = (f"### A10.1, {ts} CST: dated note to A10 by PAR/kcal (the freeze commit of F2, the commit of the tool that reads it, the command with F2, the rehearsal of the A9 arms); "
           "registered by MAIN after its own checks, before any scan of the session exists")
source = (f"Source: `{NOTEF}` ({len(plines)} lines, sha256 `{sha}`), the dated note of PAR/kcal (branch `par-tracks`; freeze commit `c0c9754d0bbbba63eee680f52e3b3df6e7d42d12`, tool commit "
          "`7ecf718a6a2963ec3c8a4d2814bec86fbedfa747`), which is the dated note that point 2 of A10 asks for. The text between this line and the line **MAIN's note on A10.1** is that file VERBATIM, line by line; "
          "the only change is that its first line, a heading (`###`) in the file, is a bold line here so that the heading levels of this document stay as they are "
          f"(checked by script: `{CHECK}/scripts/register_a10_1.py`, result in `{CHECK}/registration_verification.txt`).")
tmpl = Path(TEMPL).read_text(encoding="utf-8")
assert "@@CHK@@" in tmpl
note = tmpl.replace("@@TS@@", ts).replace("@@CHK@@", CHK)
assert "@@" not in note
if not note.endswith("\n"):
    note += "\n"

# ------------------------------------------------------------------ PREREG
old = prereg.read_text(encoding="utf-8")
assert "### A10.1" not in old and old.count("\n## 9. Reproduce\n") == 1
idx = old.index("\n## 9. Reproduce\n") + 1
assert old[:idx].endswith("\n\n") and "### Planner's note of 2026-12-06 15:03 CST" in old[:idx]
block_lines = [bold_first] + plines[1:]
ins = heading + "\n\n" + source + "\n\n" + "\n".join(block_lines) + "\n\n" + note
if not ins.endswith("\n\n"):
    ins += "\n"
new = old[:idx] + ins + old[idx:]
prereg.write_text(new, encoding="utf-8")

# ------------------------------------------------------------------ verification (re-read from disk)
got = prereg.read_text(encoding="utf-8")
gl = got.split("\n")
say(f"registration time read from `date`: {ts} {tz}")
say(f"heading written: {heading}")
say(f"PREREG: old text kept byte for byte before and after the inserted block (new == old[:i] + block + old[i:]): {got == old[:idx] + ins + old[idx:] and got.startswith(old[:idx]) and got.endswith(old[idx:])}")
say(f"PREREG: lines before {len(old[:idx].split(chr(10))) - 1}; inserted {len(ins.split(chr(10))) - 1}; after {len(old[idx:].split(chr(10))) - 1}; total {len(gl) - 1}")
i0 = gl.index(bold_first)
i1 = next(i for i, ln in enumerate(gl) if ln.startswith("**MAIN's note on A10.1**"))
reg = gl[i0:i1 - 1]                                                       # up to the line before the blank line that precedes MAIN's note
say(f"registered block: lines {i0 + 1} to {i1 - 1} of the document, {len(reg)} lines; blank line before the note: {gl[i1 - 1] == ''}")
say(f"registered block == note file modulo its first line (bold instead of '### '): {reg == [bold_first] + plines[1:]} ; lines 2..{len(plines)} identical: {reg[1:] == plines[1:]}; first line is the note's first line without '### ' inside ** **: {reg[0] == '**' + plines[0][4:] + '**'}")
say(f"whole note text, with line 1 re-converted, equals the block: {(chr(10).join(['### ' + reg[0][2:-2]] + reg[1:]) + chr(10)) == text}")
say(f"'### A10.1' headings in the document: {sum(1 for ln in gl if ln.startswith('### A10.1'))}; A10.1 lies after the planner's note of 15:03 CST and before the section 'Reproduce': {gl.index(heading) > max(i for i, ln in enumerate(gl) if ln.startswith('### Planner')) and gl.index(heading) < gl.index('## 9. Reproduce')}")
say(f"every earlier heading of the document unchanged: {[ln for ln in old.split(chr(10)) if ln.startswith('#')] == [ln for ln in gl if ln.startswith('#') and not ln.startswith('### A10.1')]}")
say(f"'## 9. Reproduce' occurs once at the start of a line: {got.count(chr(10) + '## 9. Reproduce' + chr(10)) == 1}; the string '## 9. Reproduce' occurs {got.count('## 9. Reproduce')} time(s) in the document")
Path(VOUT).write_text("\n".join(V) + "\n")
