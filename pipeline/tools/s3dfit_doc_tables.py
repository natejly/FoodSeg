"""s3dfit_doc_tables: the markdown tables of docs/S3D_FIT.md section 1, cut out of the committed CSVs of stage 1a (results/s3dfit/ceil/*.csv) with the row format the number check finds as ONE row of a named file.

    python -m tools.s3dfit_doc_tables q1|q2 --csv results/s3dfit/ceil/q1_tables.csv --context gt,B,all46,all [--configs a,b,c]
    python -m tools.s3dfit_doc_tables align|placement|extent|paired|category|convexity --csv FILE [--filter col=value ...] [--columns c1,c2,...]

Nothing is recomputed: a row is a row of the file, every number rounded as the earlier track's scorer rounds (`eval.s3deasy_score.ci`, `f1`).  The Q1 / Q2 rows are the scorer's own format (`eval.s3deasy_score.table_md`).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_score as SC

Q1_ORDER = ["plane|stock", "blend|w0.75", "stock|stock", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2", "TRUE|V_close", "TRUE|V_tight", "TRUE|V_mesh", "TRUE|V_close_unclipped", "TRUE|V_tight_shell"]
Q2_ORDER = ["plane|stock", "blend|w0.75", "stock|stock", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2", "SAM|aligned", "SAM|V_close", "SAM|V_tight", "SAM|V_mesh", "SAMbest|aligned", "SAMbest|V_close",
            "SAMbest|V_tight", "SAMbest|V_mesh", "SAM8|aligned", "SAM8|V_close", "SAM8|V_tight", "SAM8|V_mesh", "SAM|V_close_unclipped", "SAM|V_tight_shell"]


def fmt(x, d=1) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return f"{x:.{d}f}"


def q_table(df: pd.DataFrame, context: str, configs: list[str] | None, order: list[str]) -> str:
    masks, rung, set_, pop = context.split(",")
    d = df[(df["masks"] == masks) & (df["rung"] == rung) & (df["set"] == set_) & (df["pop"] == pop)]
    if d.empty:
        raise ValueError(f"no rows for {context}")
    want = configs or order
    d = d[d["config"].isin(want)].copy()
    d["_o"] = d["config"].map({c: i for i, c in enumerate(want)})
    return SC.table_md(d.sort_values("_o").drop(columns="_o"))


def generic(df: pd.DataFrame, filters: list[str], columns: list[str], decimals: int = 1) -> str:
    for f in filters:
        k, v = f.split("=", 1)
        df = df[df[k].astype(str) == v]
    cols = columns or list(df.columns)
    L = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, (float, np.floating)):
                cells.append(fmt(float(v), 3 if c in ("iou", "iou8", "p10_iou", "spearman", "p") else decimals))
            else:
                cells.append(str(v).replace("|", "/"))
        L.append("| " + " | ".join(cells) + " |")
    return "\n".join(L)


def pivots(ceil: Path) -> dict[str, pd.DataFrame]:
    """The wide tables of the doc, one row per (placement, masks, sensor) or per (capture, masks, rung, sensor): `doc_placement.csv` (item level: the median and the 90th percentile of the six distances and k8) and
    `doc_extent.csv` (the medians of the extent quantities); every number is a cell of placement_summary.csv / extent_summary.csv, so a row of the doc is one row of a committed file."""
    ps = pd.read_csv(Path(ceil) / "placement_summary.csv")
    it = ps[ps["level"] == "item"]
    pl = it.pivot_table(index=["placement", "masks", "sensor"], columns="quantity", values=["median", "p90"]).reset_index()
    pl.columns = ["_".join(c for c in col if c) if isinstance(col, tuple) else col for col in pl.columns]
    pl["n_items"] = it.groupby(["placement", "masks", "sensor"])["n"].max().reindex(pd.MultiIndex.from_frame(pl[["placement", "masks", "sensor"]])).to_numpy()
    es = pd.read_csv(Path(ceil) / "extent_summary.csv")
    ex = es.pivot_table(index=["capture", "masks", "rung", "sensor"], columns="quantity", values="median").reset_index()
    ex["n_items"] = es.groupby(["capture", "masks", "rung", "sensor"])["n"].max().reindex(pd.MultiIndex.from_frame(ex[["capture", "masks", "rung", "sensor"]])).to_numpy()
    cat = ps[(ps["level"] == "category") & (ps["placement"] == "e0") & (ps["masks"] == "gt") & (ps["sensor"] == "ip")]
    pc = cat.pivot_table(index="category", columns="quantity", values="median").reset_index()
    pc.columns = [c if c == "category" else f"median_{c}" for c in pc.columns]
    pc["n_items"] = cat.groupby("category")["n"].max().reindex(pc["category"]).to_numpy()
    return {"doc_placement.csv": pl, "doc_extent.csv": ex, "doc_placement_category.csv": pc.sort_values("median_tilt_deg").reset_index(drop=True)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=("q1", "q2", "align", "placement", "extent", "paired", "category", "convexity", "generic", "pivots"))
    ap.add_argument("--csv", type=Path, default=None)
    ap.add_argument("--ceil", type=Path, default=Path("results/s3dfit/ceil"))
    ap.add_argument("--context", default="gt,B,all46,all")
    ap.add_argument("--configs", default="")
    ap.add_argument("--filter", nargs="*", default=[])
    ap.add_argument("--columns", default="")
    ap.add_argument("--decimals", type=int, default=1)
    a = ap.parse_args(argv)
    if a.kind == "pivots":
        for name, d in pivots(a.ceil).items():
            d.to_csv(a.ceil / name, index=False)
            print(name, len(d))
        return 0
    df = pd.read_csv(a.csv, low_memory=False)
    if a.kind in ("q1", "q2"):
        print(q_table(df, a.context, [c for c in a.configs.split(",") if c] or None, Q1_ORDER if a.kind == "q1" else Q2_ORDER))
    else:
        print(generic(df, a.filter, [c for c in a.columns.split(",") if c], a.decimals))
    return 0


if __name__ == "__main__":
    sys.exit(main())
