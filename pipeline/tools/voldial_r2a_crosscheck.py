"""voldial_r2a_crosscheck: compare an independently derived table of per-item volumes (columns context, sensor, scene, gt_id, config, volume) with the offline configurations of eval.voldial_r2a on the round-1 rows.

    python -m tools.voldial_r2a_crosscheck --items1 results/voldial/round1/r1_items.csv --indep /tmp/vd_indep/indep_volumes.csv [--out FILE.json]

Prints and (with --out) writes, per configuration group (F9 plane, F9 gate, blend, F3 x F4 carve, F3 x F4 gate, P3, P5, two-scan), the number of values compared, the largest absolute and relative difference and the
names of the worst configurations; values that are NaN in the independent table (not exactly computable) are listed apart.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_r2a as R


def mine(items1: pd.DataFrame, rerun: dict | None = None) -> pd.DataFrame:
    rows = []
    T = {c: R.term_frame(items1, c) for c in R.CAPTURES}
    for cap in R.CAPTURES:
        C, _ = R.build_single(T[cap], None, (rerun or {}).get(cap))
        for n, v in C.vols.items():
            d = T[cap][["sensor", "scene", "gt_id"]].copy()
            d["context"], d["config"], d["mine"] = cap, n, v
            rows.append(d)
    for a, b, x in R.PAIRS:
        C, A = R.build_pair(T[a], T[b], x)
        for n, v in C.vols.items():
            d = A[["sensor", "scene", "gt_id"]].copy()
            d["context"], d["config"], d["mine"] = f"{a}+{b}", n, v
            rows.append(d)
    return pd.concat(rows, ignore_index=True)


def canonical(name: str) -> str:
    """The independent table names every F3 x F4 pair as hsH_ssS; the configurations of eval.voldial_r2a omit a stock level (hs1, ss1) and call the pair of stock levels 'stock'."""
    m = re.fullmatch(r"(carve|stock)\|hs([0-9.]+)_ss([0-9.]+)", name)
    if not m:
        return name
    return f"{m.group(1)}|{R.knob_label(hs=float(m.group(2)), ss=float(m.group(3)))}"


def group_of(name: str) -> str:
    if name.startswith("plane|uk"):
        return "F9 plane"
    if name.startswith("stock|uk"):
        return "F9 gate"
    if name.startswith("blend|"):
        return "blend"
    if name.startswith("carve|hs"):
        return "F3xF4 carve"
    if name.startswith("stock|hs"):
        return "F3xF4 gate"
    if name.startswith("P3|"):
        return "P3"
    if name.startswith("P5|"):
        return "P5"
    if "plane+" in name:
        return "two-scan"
    return "other"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--items1", type=Path, required=True)
    ap.add_argument("--indep", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--f9", default=None, help="the F9 wrapper batches as in tools.voldial_r2a_run (scale=items csv, comma separated): the floored rows for k < 1")
    a = ap.parse_args(argv)
    items1 = pd.read_csv(a.items1, low_memory=False)
    rerun = None
    if a.f9:
        from eval import voldial_r2a_io as IO
        f9 = {float(k): pd.read_csv(p, low_memory=False) for k, p in (x.split("=", 1) for x in a.f9.split(",") if x.strip())}
        rerun = {c: IO.f9_reruns(f9, c) for c in R.CAPTURES}
    m = mine(items1, rerun)
    i = pd.read_csv(a.indep)
    i["gt_id"] = i["gt_id"].astype(float).astype(int)
    i["config"] = i["config"].map(canonical)
    j = i.merge(m, on=["context", "sensor", "scene", "gt_id", "config"], how="left")
    out = {"indep_rows": int(len(i)), "matched": int(j["mine"].notna().sum()), "unmatched_in_mine": int(j["mine"].isna().sum()), "indep_nan": int(i["volume"].isna().sum()), "groups": {}}
    j["group"] = j["config"].map(group_of)
    for gname, g in j.groupby("group"):
        ok = g["volume"].notna() & g["mine"].notna()
        d = (g.loc[ok, "volume"] - g.loc[ok, "mine"]).abs()
        rel = d / g.loc[ok, "mine"].abs()
        worst = g.loc[ok].assign(d=d).sort_values("d", ascending=False).head(3)[["context", "sensor", "scene", "config", "volume", "mine", "d"]].to_dict("records")
        out["groups"][gname] = {"compared": int(ok.sum()), "max_abs": float(d.max()) if ok.any() else None, "max_rel": float(rel.max()) if ok.any() else None, "indep_nan": int(g["volume"].isna().sum()),
                                "mine_nan": int(g["mine"].isna().sum()), "worst": worst if ok.any() and float(d.max()) > 1e-6 else []}
    mine_only = m.merge(i[["context", "sensor", "scene", "gt_id", "config"]].drop_duplicates(), on=["context", "sensor", "scene", "gt_id", "config"], how="inner")
    out["mine_total"], out["mine_matched_by_indep"] = int(len(m)), int(len(mine_only))
    print(json.dumps(out, indent=1, default=float))
    if a.out:
        a.out.write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
