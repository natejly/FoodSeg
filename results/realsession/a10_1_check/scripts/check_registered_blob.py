"""A10.1 registration, check on the COMMITTED blobs (not on the working file): the registration commit adds one block to docs/REAL_SESSION_PREREG.md and changes nothing else; the block is PAR's note
VERBATIM (first line a bold line instead of '### '), followed by MAIN's note, which is the filled template with the check commit put in.
usage: python -I check_registered_blob.py WORKTREE REGCOMMIT NOTE.md EXPECTED_SHA256 FILLED_TEMPLATE.md CHKCOMMIT OUT.txt   (reads git objects with `git show` only)"""
import hashlib, subprocess, sys
WT, REG, NOTEF, EXPECT, FILLED, CHK, OUT = sys.argv[1:8]
def show(rev, path):
    return subprocess.check_output(["git", "-C", WT, "show", f"{rev}:{path}"]).decode("utf-8")
V = []
def say(ok, s):
    V.append(f"{'PASS' if ok else 'FAIL'}  {s}")
P = "docs/REAL_SESSION_PREREG.md"
new, old = show(REG, P), show(REG + "^", P)
raw = open(NOTEF, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
say(sha == EXPECT, f"the note file has sha256 {sha} (expected {EXPECT})")
text = raw.decode("utf-8")
plines = text.split("\n")[:-1]
say(len(plines) == 25, f"the note has {len(plines)} lines")
parents = subprocess.check_output(["git", "-C", WT, "rev-list", "--parents", "-n", "1", REG], text=True).split()
say(len(parents) == 2, f"the registration commit {REG} has one parent ({parents[1][:8] if len(parents) > 1 else '?'})")
files = subprocess.check_output(["git", "-C", WT, "show", "--name-only", "--format=", REG], text=True).split()
say(files == [P], f"the registration commit changes exactly one file: {files}")
j = new.index("### A10.1, ")
ins_len = len(new) - len(old)
ins = new[j:j + ins_len]
say(new[:j] + new[j + ins_len:] == old, f"the previous version of the document equals the new one with the inserted block ({ins_len} characters, {ins.count(chr(10))} lines) cut out: old text kept byte for byte")
say(new[:j].endswith("\n\n") and new[j + ins_len:].startswith("## 9. Reproduce\n"), "the block lies directly before the heading '## 9. Reproduce' and after a blank line")
prev_heads = [ln for ln in new[:j].split("\n") if ln.startswith("### ")]
say(prev_heads[-1].startswith("### Planner's note of 2026-12-06 16:33 CST"), f"the last amendment heading before the block is: {prev_heads[-1][:90]}")
parts = ins.split("\n")
heading, source = parts[0], parts[2]
bold_first = "**" + plines[0][4:] + "**"
k = parts.index(bold_first)
m = next(i for i, ln in enumerate(parts) if ln.startswith("**MAIN's note on A10.1**"))
block = parts[k:m - 1]
say(parts[1] == "" and parts[3] == "" and k == 4, "heading, blank, source line, blank, then the note (bold first line)")
say(block == [bold_first] + plines[1:], f"PAR's block ({len(block)} lines) equals the note file line by line; lines 2 to 25 identical, line 1 = the note's first line without '### ' inside ** **")
say("\n".join(["### " + block[0][2:-2]] + block[1:]) + "\n" == text, "the note text re-built from the block (line 1 converted back) equals the note file byte for byte")
filled = open(FILLED, encoding="utf-8").read().replace("@@CHK@@", CHK)
if not filled.endswith("\n"):
    filled += "\n"
tail = "\n".join(parts[m:])
say(tail.rstrip("\n") == filled.rstrip("\n"), f"MAIN's note as committed ({len(tail.splitlines())} lines) equals the filled template with the check commit {CHK} put in")
say(heading.startswith("### A10.1, ") and " CST: dated note to A10 by PAR/kcal" in heading and heading.endswith("registered by MAIN after its own checks, before any scan of the session exists"), f"heading: {heading[:70]}...")
cd = subprocess.check_output(["git", "-C", WT, "show", "-s", "--format=%cd", "--date=format:%Y-%m-%d %H:%M:%S %z", REG], text=True).strip()
say(heading[len("### A10.1, "):len("### A10.1, ") + 16] == cd[:16], f"the heading time ({heading[len('### A10.1, '):len('### A10.1, ') + 16]} CST) is the minute of the registration commit ({cd})")
say(new.count("### A10.1, ") == 1 and new.count("\n## 9. Reproduce\n") == 1, "one A10.1 heading, one section 9")
V.append(f"{sum(v.startswith('PASS') for v in V)} of {len(V)} checks pass")
open(OUT, "w").write("\n".join(V) + "\n")
print("\n".join(V))
