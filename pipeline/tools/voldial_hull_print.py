"""Print the F7 columns of collected cells next to the existing three volumes and the truth (a wiring printout: raw numbers, one line per cell and item, nothing aggregated, no setting chosen).

    cd pipeline && PYTHONPATH=..:. python3 -m tools.voldial_hull_print --items PREFIX_items.csv [--out FILE.txt]

Blocks: (1) per cell and item: truth, stock / forced-carve / plane-closing volumes, the carve's raw voxel volume, the candidate-set volume, views and views used; (2) the raw voxel volumes of H_on_carve, H_only and H_deep for the
nine (d, m) settings (mL); (3) the same as signed % of the true volume.  Cells without an F7 entry (items on the plane-closing path whose forced carve run did not exist) print blanks.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

D_SET, M_SET = (2, 4, 8), (1, 2, 3)
VARS = (("on_carve", "H_on_carve"), ("only", "H_only"), ("deep", "H_deep"))


def _f(x, w=8, p=2):
    return " " * w if pd.isna(x) else f"{x:{w}.{p}f}"


def render(it: pd.DataFrame) -> str:
    it = it.sort_values(["scene", "capture", "rung", "item_id"]).reset_index(drop=True)
    L = []
    L.append("(1) truth and the existing volumes (mL); h_carve = the pipeline's raw carve survivors, h_cand = the candidate set before any carve (plane-closed solid on the 2 mm grid); views = used / all")
    L.append(f"{'scene':8s} {'cap':3s} {'rung':4s} {'item':>4s} {'true':>8s} {'stock':>8s} {'carve':>8s} {'plane':>8s} {'gate':>5s} {'h_carve':>8s} {'h_cand':>8s} {'views':>7s}")
    for _, r in it.iterrows():
        nv = "" if pd.isna(r.get("h_n_views")) else f"{int(r['h_n_views_used'])}/{int(r['h_n_views'])}"
        L.append(f"{r['scene']:8s} {r['capture']:3s} {r['rung']:4s} {int(r['item_id']):4d} {_f(r['true_vol_ml'])} {_f(r['v_stock'])} {_f(r['v_carve'])} {_f(r['v_plane'])} {('carve' if r['gate_used'] else 'plane'):>5s} "
                 f"{_f(r.get('h_carve_ml'))} {_f(r.get('h_cand_ml'))} {nv:>7s}")
    for blk, unit in (("(2) raw voxel volumes in mL", "ml"), ("(3) the same as signed % of the true volume", "pct")):
        L.append("")
        L.append(blk + ": columns dXmY = d pixels at full RGB width, m votes")
        for var, name in VARS:
            L.append(f"-- {name}")
            L.append(f"{'scene':8s} {'cap':3s} {'rung':4s} {'true':>8s} " + " ".join(f"{f'd{d}m{m}':>8s}" for d in D_SET for m in M_SET))
            for _, r in it.iterrows():
                vals = []
                for d in D_SET:
                    for m in M_SET:
                        v = r.get(f"h_{var}_d{d}m{m}_ml")
                        vals.append(v if unit == "ml" or pd.isna(v) else 100.0 * (v / r["true_vol_ml"] - 1.0))
                L.append(f"{r['scene']:8s} {r['capture']:3s} {r['rung']:4s} {_f(r['true_vol_ml'])} " + " ".join(_f(v, 8, 2 if unit == 'ml' else 1) for v in vals))
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    txt = render(pd.read_csv(a.items, low_memory=False))
    if a.out:
        a.out.write_text(txt)
    print(txt, end="")


if __name__ == "__main__":
    main()
