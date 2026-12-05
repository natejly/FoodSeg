"""s3deasy_picks_summary: one row per item of the picked frames of the SAM 3D views (the `picks/*.json` the view builder writes), and the counts the hand-off quotes.

    python -m tools.s3deasy_picks_summary --picks /home/nate/data/foodseg_main/s3deasy/views/picks --out results/s3deasy/views
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def summarize(picks_dir: Path) -> tuple[pd.DataFrame, dict]:
    rows = []
    for f in sorted(Path(picks_dir).glob("*.json")):
        r = json.loads(f.read_text())
        el = [p["elev"] for p in r["picks"]]
        rows.append({"prefix": r["prefix"], "scene": r["scene"], "item_id": r["item_id"], "mask_src": r["mask_src"], "tier": r["tier"], "n_frames_tracked": r["n_frames_tracked"], "n_candidates": r["n_candidates"],
                     "n_picked": r["n_picked"], "max_az_gap_deg": r["max_az_gap_deg"], "pool_max_az_gap_deg": r.get("pool_max_az_gap_deg"), "elev_min": min(el) if el else None, "elev_max": max(el) if el else None,
                     "area_min": min(p["area"] for p in r["picks"]) if r["picks"] else None, "picked_idx": " ".join(str(p["idx"]) for p in r["picks"])})
    df = pd.DataFrame(rows)
    s = {"items": int(len(df)), "views": int(df["n_picked"].sum()), "by_prefix": {k: {"items": int(len(g)), "views": int(g["n_picked"].sum())} for k, g in df.groupby("prefix")},
         "items_with_fewer_than_12": int((df["n_picked"] < 12).sum()), "tiers": {str(int(k)): int(v) for k, v in df["tier"].value_counts().items()},
         "max_az_gap_deg": {"median": float(df["max_az_gap_deg"].median()), "p90": float(np.percentile(df["max_az_gap_deg"].dropna(), 90)), "max": float(df["max_az_gap_deg"].max())},
         "pool_max_az_gap_deg": {"median": float(df["pool_max_az_gap_deg"].median()), "p90": float(np.percentile(df["pool_max_az_gap_deg"].dropna(), 90)), "max": float(df["pool_max_az_gap_deg"].max())}}
    return df, s


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--picks", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    df, s = summarize(a.picks)
    a.out.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out / "picks_summary.csv", index=False)
    (a.out / "picks_summary.json").write_text(json.dumps(s, indent=1))
    print(json.dumps(s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
