"""E8: classifies the difference between two sha256 manifests of the clean extraction (lines 'sha256  path', the output of sha256sum): files changed, files removed, files added.
An added file counts as a bytecode cache when its path is <folder>/__pycache__/<name>.pyc (what Python writes when it imports a source file; derived data, never a source, a script or a data file).
usage: python -I classify_manifest.py BEFORE AFTER
Prints the classification and ONE last line:  RESULT PASS (identical)  |  RESULT PASS EXCEPT BYTECODE CACHES (nothing changed or removed, every added file a bytecode cache)  |  RESULT FAIL (CLASSIFIED)."""
import sys


def load(p):
    d = {}
    for ln in open(p, encoding="utf-8", errors="replace"):
        ln = ln.rstrip("\n")
        if ln:
            h, path = ln.split("  ", 1)
            d[path] = h
    return d


def is_pyc(p):
    parts = p.split("/")
    return len(parts) >= 2 and parts[-2] == "__pycache__" and parts[-1].endswith(".pyc")


b, a = load(sys.argv[1]), load(sys.argv[2])
changed = sorted(p for p in b if p in a and a[p] != b[p])
removed = sorted(p for p in b if p not in a)
added = sorted(p for p in a if p not in b)
pyc = [p for p in added if is_pyc(p)]
other = [p for p in added if not is_pyc(p)]
print(f"classification (scripts/classify_manifest.py): files before {len(b)}, after {len(a)}; changed {len(changed)}, removed {len(removed)}, added {len(added)} (bytecode caches {len(pyc)}, any other kind {len(other)})")
for tag, lst in (("changed", changed), ("removed", removed), ("added, other kind", other)):
    for p in lst[:20]:
        print(f"   {tag}: {p}")
for p in pyc[:20]:
    print(f"   added, bytecode cache: {p}  (sha256 {a[p]})")
if not (changed or removed or added):
    print("RESULT PASS (identical)")
elif not (changed or removed or other):
    print(f"RESULT PASS EXCEPT BYTECODE CACHES ({len(pyc)} added; no file changed, none removed, no addition of another kind)")
else:
    print("RESULT FAIL (CLASSIFIED)")
