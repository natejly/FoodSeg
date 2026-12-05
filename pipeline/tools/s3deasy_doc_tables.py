"""s3deasy_doc_tables: the tables of the DEV-result section of docs/S3D_EASY.md, cut out of the scorer's `tables.csv` with the scorer's own row format (`eval.s3deasy_score.table_md`).

    python -m tools.s3deasy_doc_tables --tables results/s3deasy/score/tables.csv --summary results/s3deasy/score/summary.json [--context gt,B,all46,all]

`select(df, summary_ctx)` keeps, of one context (masks, rung, set, population), the rows the section discusses: the baselines (plane closing, BL|w0.75 and the other blends of the forced carve, the shipped gate, the forced carve), the four S arms,
the best-scoring blend of each S arm, the configuration the rule's in-sample choice with the guards on and off picks (as the scorer printed them), the references S_raw and f, and the oracles; the full tables are in
`results/s3deasy/score/report.md`.  Nothing is recomputed here: a row is the scorer's row, formatted as `report.md` formats it, so that `tools.s3deasy_numcheck` finds every row of the doc as one row of `tables.csv`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from eval import s3deasy_score as SC

BASE = ["plane|stock", "blend|w0.75", "blend|w0.5", "blend|w0.25", "stock|stock", "carve|stock"]
ARMS = list(SC.CAND_PURE)
REFS = ["S_raw", "f"]
ORACLES = ["O_ext", "O_hid1", "O_hid2", "O_plane"]


def context(df: pd.DataFrame, masks: str, rung: str, set_: str, pop: str) -> pd.DataFrame:
    d = df[(df["masks"] == masks) & (df["rung"] == rung) & (df["set"] == set_) & (df["pop"] == pop)]
    if d.empty:
        raise ValueError(f"no rows for context {masks}/{rung}/{set_}/{pop}")
    return d


def select(d: pd.DataFrame, extra: list[str] | None = None, oracles: list[str] = ORACLES) -> pd.DataFrame:
    """The rows of one context the section shows, in the scorer's table order."""
    cand = d[d["kind"] == "candidate"]
    blends = cand[cand["config"].str.contains(r"\|w")]
    best_blend = [blends[blends["config"].str.startswith(a + "|w")].sort_values(["score", "changes"]).iloc[0]["config"] for a in ARMS if (blends["config"].str.startswith(a + "|w")).any()]
    want = BASE + ARMS + best_blend + [c for c in (extra or []) if c in set(d["config"])] + REFS + list(oracles)
    seen, keep = set(), []
    for c in want:
        if c in set(d["config"]) and c not in seen:
            seen.add(c)
            keep.append(c)
    order = {c: i for i, c in enumerate(list(SC.BASELINE_NAMES) + SC.cand_names() + REFS + [SC.blend_name("f", w) for w in SC.WEIGHTS] + list(SC.ORACLES))}
    sub = d[d["config"].isin(keep)].copy()
    sub["_o"] = sub["config"].map(lambda c: order.get(c, 999))
    return sub.sort_values("_o").drop(columns="_o").reset_index(drop=True)


def render(df: pd.DataFrame, masks: str, rung: str, set_: str, pop: str, extra: list[str] | None = None) -> tuple[str, dict]:
    d = context(df, masks, rung, set_, pop)
    sub = select(d, extra)
    facts = {k: int(d[k].iloc[0]) for k in ("n_ip", "n_v3b", "n_scenes", "n_categories")}
    return SC.table_md(sub), facts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tables", type=Path, required=True)
    ap.add_argument("--summary", type=Path, default=None)
    ap.add_argument("--context", default="gt,B,all46,all")
    a = ap.parse_args(argv)
    df = pd.read_csv(a.tables, low_memory=False)
    m, r, s, p = a.context.split(",")
    extra = []
    if a.summary:
        sel = json.loads(a.summary.read_text()).get("selection", {}).get(f"{m}/{r}/{s}/{p}", {})
        extra = [x for x in (sel.get("insample_guarded"), sel.get("insample_unguarded")) if x]
    md, facts = render(df, m, r, s, p, extra)
    print(f"{a.context}: {facts}")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
