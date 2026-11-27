"""Alone / merged same-name / merged other-name / unmatched GT items per run variant (numpy only; the BEST_RESULTS section 10 SAM table).

    python -m eval.samprompt_taxo --runs ROOT --variants default,fs,sp --sets gtrain,gval,v3train,v3val

A merged item = kept item owning >= 2 scored GT items (eval.samlift_report.gt_rows); its GT items are 'same name' when all share a normalised name, else 'other name'.
unmatched = dropped / no lifted points / other.  Reserved sets refused.
"""
import argparse
from collections import Counter, defaultdict
from pathlib import Path

from eval.samlift_report import check_sets, gt_rows, load, norm_name


def taxo(runs: dict) -> Counter:
    c = Counter()
    for sc, j in runs.items():
        rows = gt_rows(j, sc)
        grp = defaultdict(set)
        for r in rows:
            if r["status"] == "merged":
                grp[r["item"]].add(norm_name(r["name"]))
        for r in rows:
            c[{"matched": "alone", "merged": "same-name" if len(grp[r["item"]]) == 1 else "other-name"}.get(r["status"], "unmatched")] += 1
    return c


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--sets", required=True)
    a = ap.parse_args(argv)
    check_sets(a.sets.split(","))
    print("| variant | alone | merged, same name | merged, other name | unmatched |\n|---|---|---|---|---|")
    for v in a.variants.split(","):
        c = taxo(load(a.runs, v, a.sets.split(",")))
        print(f"| {v} | {c['alone']} | {c['same-name']} | {c['other-name']} | {c['unmatched']} |")


if __name__ == "__main__":
    main()
