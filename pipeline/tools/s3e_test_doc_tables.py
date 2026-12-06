"""s3e_test_doc_tables: the tables of section 7 of docs/S3D_EASY.md (the second TEST event, SAM 3D arms), cut out of the scorer's wide `tables.csv` (`eval.s3deasy_test_score.wide_table`) so that every row of the document is ONE row of
the file and `tools.s3deasy_numcheck` finds it.  Nothing is recomputed here.

    python -m tools.s3e_test_doc_tables --tables results/s3deasy/test_score/tables.csv --kind arms|readouts|refs --masks gt --pop all [--group all|I|II] [--basis event|first_all]
    python -m tools.s3e_test_doc_tables --tables results/s3deasy/checks/dev_tables.csv --kind readouts --masks gt --pop all          (the DEV rows of the A4 read-outs, from the gate G-dev run)

arms      C1, C2, R0, T1, T2, T3 with the score, the per-sensor medians, the signed medians, p90 and the paired differences of each arm to C1, C2 and R0 where they exist
readouts  T1 and the four component read-outs of A4 (f, S_fuse, f blended, S_fuse blended) with their paired differences to C1, C2 and T1
refs      C1, C2, R0 alone (the first event's own rows)
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import pandas as pd

ARM_SETS = {"arms": ["C1", "C2", "R0", "T1", "T2", "T3"], "readouts": ["T1", "RO_f", "RO_fuse", "RO_f075", "RO_fuse075"], "refs": ["C1", "C2", "R0"]}
DIFFS = {"arms": (("c1", "C1"), ("c2", "C2"), ("r0", "R0")), "readouts": (("c1", "C1"), ("c2", "C2"), ("t1", "T1")), "refs": (("c2", "C2"), ("r0", "R0"))}
NAME = {"C1": "C1 (owner's blend)", "C2": "C2 (plane closing)", "R0": "R0 (shipped gate)", "T1": "T1 = S_mid, w 0.75", "T2": "T2 = S_hid", "T3": "T3 = S_mid", "RO_f": "RO_f = f", "RO_fuse": "RO_fuse = S_fuse",
        "RO_f075": "RO_f075 = f, w 0.75", "RO_fuse075": "RO_fuse075 = S_fuse, w 0.75"}


def f1(x) -> str:
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.1f}"


def ci(m, lo, hi) -> str:
    return "" if m is None or (isinstance(m, float) and math.isnan(m)) else f"{f1(m)} [{f1(lo)}, {f1(hi)}]"


def context(df: pd.DataFrame, group: str, masks: str, pop: str, basis: str) -> pd.DataFrame:
    d = df[(df["group"] == group) & (df["basis"] == basis) & (df["masks"] == masks) & (df["pop"] == pop)]
    if d.empty:
        raise ValueError(f"no rows for {group}/{basis}/{masks}/{pop}")
    return d


def render(df: pd.DataFrame, kind: str, group: str = "all", masks: str = "gt", pop: str = "all", basis: str = "event") -> tuple[str, dict]:
    d = context(df, group, masks, pop, basis)
    head = ["arm", "score [95 %]", "median ip [95 %]", "median v3b [95 %]", "signed ip / v3b", "p90 ip / v3b"] + [f"minus {ref} [95 %]" for _, ref in DIFFS[kind]]
    L = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for arm in ARM_SETS[kind]:
        r = d[d["arm"] == arm]
        if r.empty:
            continue
        r = r.iloc[0]
        cells = [NAME[arm], ci(r.score, r.score_lo, r.score_hi), ci(r.median_ip, r.lo_ip, r.hi_ip), ci(r.median_v3b, r.lo_v3b, r.hi_v3b), f"{f1(r.signed_ip)} / {f1(r.signed_v3b)}", f"{f1(r.p90_ip)} / {f1(r.p90_v3b)}"]
        cells += [ci(r[f"d_{t}"], r[f"d_{t}_lo"], r[f"d_{t}_hi"]) for t, _ in DIFFS[kind]]
        L.append("| " + " | ".join(cells) + " |")
    first = d.iloc[0]
    facts = {"n_items": int(first.n_items), "n_ip": int(first.n_ip), "n_v3b": int(first.n_v3b), "n_scenes": int(first.n_scenes), "n_categories": int(first.n_categories)}
    return "\n".join(L), facts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tables", type=Path, required=True)
    ap.add_argument("--kind", choices=tuple(ARM_SETS), required=True)
    ap.add_argument("--masks", default="gt")
    ap.add_argument("--pop", default="all")
    ap.add_argument("--group", default="all")
    ap.add_argument("--basis", default="event")
    a = ap.parse_args(argv)
    md, facts = render(pd.read_csv(a.tables), a.kind, a.group, a.masks, a.pop, a.basis)
    print(f"{a.group}/{a.basis}/{a.masks}/{a.pop}: {facts}")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
