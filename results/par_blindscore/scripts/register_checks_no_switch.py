"""Facts about the sealed main root that bear on register entries without a switch (plain pandas and numpy on the published row files):
A26  median of an even count: for every arm with an even number of found items, the two middle values of the found signed errors
     (the primary statistic median_signed_found); if they differ, the mean of the two (default) and the lower one give different
     medians, so an official value equal to the default decides the entry.
A27  items with an empty family name (they would form one cluster) and crash cells (the extra share is undefined there).
A14  scenes of each variant root that lack one of the arms BASE and FROZEN1.
A19 / A24 / A20  crash cells, absent item rows, price flags that were closed.
usage (from the work directory): python results/par_blindscore/scripts/register_checks_no_switch.py --main <dir> --variants <dir> <dir> --out <file>
"""
import argparse

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--main", required=True)
ap.add_argument("--variants", nargs="*", default=[])
ap.add_argument("--out", default=None)
a = ap.parse_args()
L = []
df = pd.read_csv(a.main + "/rows_items.csv", dtype=str, keep_default_na=False)
sc = pd.read_csv(a.main + "/rows_scenes.csv", dtype=str, keep_default_na=False)
L.append(f"A26: main root, found signed errors per arm (published `signed` of found rows)")
L.append("")
L.append("| arm | found items | even | two middle values | differ | mean of the two | lower one |")
L.append("|---|---|---|---|---|---|---|")
for arm, d in df[df["found"] == "1"].groupby("arm"):
    s = np.sort(d["signed"].astype(float).to_numpy())
    n = len(s)
    if n % 2 == 0:
        lo, hi = s[n // 2 - 1], s[n // 2]
        L.append(f"| {arm} | {n} | yes | {lo!r}, {hi!r} | {'yes' if lo != hi else 'no'} | {(lo + hi) / 2!r} | {lo!r} |")
    else:
        L.append(f"| {arm} | {n} | no | {s[n // 2]!r} | - | - | - |")
L.append("")
fam_empty = int((df["family"] == "").sum())
L.append(f"A27: item rows with an empty family: {fam_empty} of {len(df)}; scene cells with status other than ok: {int((sc['status'] != 'ok').sum())} of {len(sc)}.")
L.append(f"A19 / A24: crash cells {int((sc['status'] != 'ok').sum())}; item rows of a scored item missing in a live cell: not checkable here (see the data check item_rows_absent of blind.md).")
for v in a.variants:
    vi = pd.read_csv(v + "/rows_items.csv", dtype=str, keep_default_na=False)
    arms = sorted(vi["arm"].unique())
    by = vi.groupby("scene")["arm"].nunique()
    L.append(f"A14: variant root {v.rsplit('/', 1)[-1]}: arms {arms}, scenes {vi['scene'].nunique()}, scenes lacking an arm {int((by < len(arms)).sum())}.")
text = "\n".join(L)
print(text)
if a.out:
    with open(a.out, "w") as fh:
        fh.write(text + "\n")
