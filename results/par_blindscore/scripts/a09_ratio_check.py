"""A09 on the sealed rows: which cluster set reproduces the published interval of a found-only RATIO statistic?
The only (arm, scene) cell of the sealed roots with no found item is NAM8 in the E2-only root (one scene, both items missed).
For the statistics 'name accuracy among found items' (exact, price) the plain numpy recomputation below draws
B = 10 000 resamples of the clusters, default_rng(0).integers(0, n, (B, n)) (3.5), and takes the 2.5 / 97.5 percentiles of
sum(flag over found items) / sum(found items) over the drawn clusters, for two cluster sets:
  all scenes of the list (22), or only the scenes that hold a found item (A09: "scenes holding a unit", 21).
usage (from the work directory): python results/par_blindscore/scripts/a09_ratio_check.py --rows <e2only rows> --official <e2only summary.json> [--arm NAM8] [--out file]
Independent of the scorer module (pandas and numpy only); reads the published exact / price columns, which the scorer's
data checks reproduce for every found row (0 disagreements).
"""
import argparse
import json

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--rows", required=True)
ap.add_argument("--official", required=True)
ap.add_argument("--arm", default="NAM8")
ap.add_argument("--out", default=None)
a = ap.parse_args()

B = 10000
df = pd.read_csv(a.rows + "/rows_items.csv", dtype=str, keep_default_na=False)
df = df[df["arm"] == a.arm]
scenes = sorted(df["scene"].unique())
with open(a.official) as fh:
    off = json.load(fh)["absolute"][a.arm]
found = df[df["found"] == "1"]
L = [f"A09 ratio check, arm {a.arm}: {len(scenes)} scenes, {len(df)} scored items, {len(found)} found items, "
     f"{len(set(found['scene']))} scenes hold a found item", "",
     "| statistic | cluster set | clusters | point | lo | hi | official lo | official hi | |lo - official| | |hi - official| |", "|---|---|---|---|---|---|---|---|---|---|"]
for stat, col in (("name_acc_found_exact", "exact"), ("name_acc_found_price", "price")):
    o = off[stat]
    for name, sc in (("all scenes", scenes), ("scenes holding a found item", sorted(set(found["scene"])))):
        n = len(sc)
        num = np.array([(found[found["scene"] == s][col] == "1").sum() for s in sc], float)
        den = np.array([(found["scene"] == s).sum() for s in sc], float)
        cnt = np.zeros((B, n))
        idx = np.random.default_rng(0).integers(0, n, size=(B, n))
        for b in range(B):
            cnt[b] = np.bincount(idx[b], minlength=n)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = (cnt @ num) / (cnt @ den)
        lo, hi = np.percentile(d, [2.5, 97.5])
        pt = num.sum() / den.sum()
        L.append(f"| {stat} | {name} | {n} | {pt!r} | {lo!r} | {hi!r} | {o[1]!r} | {o[2]!r} | {abs(lo - o[1]):.3g} | {abs(hi - o[2]):.3g} |")
text = "\n".join(L)
print(text)
if a.out:
    with open(a.out, "w") as fh:
        fh.write(text + "\n")
