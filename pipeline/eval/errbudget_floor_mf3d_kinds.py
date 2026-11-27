import json
import sys
from collections import defaultdict

import numpy as np

from foodscan.density_table import infer_kind

D = sys.argv[1]
rows = [r for r in json.load(open(D + "/mf3d_objects.json")) if not r["bowl"]]
cw = {r["category"] for r in rows if r["watertight"]}
cn = {r["category"] for r in rows if not r["watertight"]}
print("categories only in N:", len(cn - cw), sorted(cn - cw))
print("categories only in W:", len(cw - cn), sorted(cw - cn))
kinds = defaultdict(lambda: {"W": [], "N": []})
for r in rows:
    k = infer_kind(r["category"].replace("_", " "))[0]
    kinds[k]["W" if r["watertight"] else "N"].append(r)
print("kind | n W / n N | median APE W / N | signed W / N")
for k, v in sorted(kinds.items()):
    w, n = v["W"], v["N"]
    f = lambda S, key: (round(float(np.median([r[key] for r in S])), 1) if S else None)      # noqa: E731
    print(f"{k:8s} {len(w):3d}/{len(n):3d}  {f(w, 'ape_sheet')} / {f(n, 'ape_sheet')}   {f(w, 'sgn_sheet')} / {f(n, 'sgn_sheet')}")
tot = {k: len(v["W"]) + len(v["N"]) for k, v in kinds.items()}
print("share of kinds in W vs all non-bowl:", {k: (round(len(v["W"]) / 125, 2), round(tot[k] / 290, 2)) for k, v in kinds.items()})
