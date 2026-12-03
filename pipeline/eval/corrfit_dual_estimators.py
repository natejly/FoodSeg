"""Descriptive table (no model fitted): mean signed error / mean APE of the stock, forced-carve and plane-closing volumes by stock path, on a dual items CSV (TRAIN+VAL rows only).
    python corrfit_dual_estimators.py items.csv [out.md]"""
import sys

import numpy as np
import pandas as pd

df = pd.read_csv(sys.argv[1])
df = df[df["split"].isin(["train", "val", "ext"]) & (df["true_vol_ml"] > 0)]
L = ["| rows | N items | scenes | stock signed / APE | carve (forced) signed / APE | plane closing signed / APE | median APE stock / carve / plane |", "|---|---|---|---|---|---|---|"]
for lab, g in [("all", df), ("stock path = carve", df[df.dual_path_plane == 0]), ("stock path = plane closing", df[df.dual_path_plane == 1])]:
    e = {k: g[c] / g["true_vol_ml"] - 1 for k, c in (("stock", "geom_vol_ml"), ("carve", "dual_v_carve"), ("plane", "dual_v_plane"))}
    f = lambda k: f"{100 * e[k].mean():+.1f} / {100 * e[k].abs().mean():.1f}"                                  # noqa: E731
    L.append(f"| {lab} | {len(g)} | {g.scene.nunique()} | {f('stock')} | {f('carve')} | {f('plane')} | {100 * e['stock'].abs().median():.1f} / {100 * e['carve'].abs().median():.1f} / {100 * e['plane'].abs().median():.1f} |")
out = "\n".join(L)
print(out)
if len(sys.argv) > 2:
    open(sys.argv[2], "w").write(out + "\n")
