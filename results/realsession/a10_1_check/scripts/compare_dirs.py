"""compare_dirs.py A B [--expect-differ f1,f2,...] : byte comparison (sha256) of the files of two folders.
Prints one line per file: name, sha256 of A, sha256 of B, IDENTICAL / DIFFERENT / (only in A) / (only in B); the last line counts.  Exit 0 when every file that is not in
--expect-differ is identical and nothing is missing on either side; exit 1 otherwise.  Files listed in --expect-differ are compared and printed but do not decide the exit code."""
import hashlib, os, sys

a, b = sys.argv[1], sys.argv[2]
expect = set()
if "--expect-differ" in sys.argv:
    expect = set(sys.argv[sys.argv.index("--expect-differ") + 1].split(","))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
fa, fb = set(os.listdir(a)), set(os.listdir(b))
same = diff = 0
bad = False
print(f"{'file':22s} {'sha256 A':64s} {'sha256 B':64s} result")
for f in sorted(fa | fb):
    ha = sha(os.path.join(a, f)) if f in fa else "-"
    hb = sha(os.path.join(b, f)) if f in fb else "-"
    if f in fa and f in fb:
        r = "IDENTICAL" if ha == hb else "DIFFERENT" + (" (expected)" if f in expect else "")
        same += ha == hb
        diff += ha != hb
        bad |= (ha != hb and f not in expect)
    else:
        r = "(only in A)" if f in fa else "(only in B)"
        bad = True
    print(f"{f:22s} {ha:64s} {hb:64s} {r}")
print(f"identical: {same}  different: {diff}  A={a}  B={b}")
sys.exit(1 if bad else 0)
