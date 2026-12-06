"""json_diff.py A B : list the leaf paths at which two JSON files differ (values shortened to 110 characters); used for the run.json of a re-run against the committed one."""
import json, sys


def leaves(x, p=""):
    if isinstance(x, dict):
        for k in sorted(x):
            yield from leaves(x[k], f"{p}/{k}")
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, f"{p}[{i}]")
    else:
        yield p, x


a, b = (dict(leaves(json.load(open(f)))) for f in sys.argv[1:3])
n = 0
for k in sorted(set(a) | set(b)):
    if a.get(k, "<absent>") != b.get(k, "<absent>"):
        n += 1
        print(f"{k}\n    A: {str(a.get(k, '<absent>'))[:110]}\n    B: {str(b.get(k, '<absent>'))[:110]}")
print(f"{n} leaf paths differ ({len(a)} in A, {len(b)} in B)")
