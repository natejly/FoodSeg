"""Merged kept items (owner of >= 2 scored GT items) split into same-name (name-merge by design) vs cross-name (lift / linker failure).

    python -m eval.samlift_merge --runs ROOT --sets gtrain,gval,v3train,v3val --variants default,mi [--out FILE.md]

ROOT/<variant>/<set>/<scene>.json with gt_match (eval.samlift_run).  Reserved held-out sets are refused (eval.samlift_report.check_sets).
Per variant: scored GT items, matched alone, in same-name merged groups, in cross-name merged groups, dropped / no lifted points.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from eval.samlift_report import check_sets


def classify(res: dict) -> Counter:
    """Counter over scored GT items of one run result: alone / same_name / cross_name / unmatched."""
    c: Counter = Counter()
    gm = res.get("gt_match") or {}
    owned = set()
    for it in gm.get("items", {}).values():
        n = it["n_gt"]
        if n <= 0:
            continue
        owned.update(it["gt_ids"])
        if n == 1:
            c["alone"] += 1
        elif len({x.lower() for x in it["gt_names"]}) == 1:
            c["same_name"] += n
        else:
            c["cross_name"] += n
    c["scored"] += sum(1 for g in gm.get("gt_items", []) if g.get("scored"))
    c["unmatched"] = c["scored"] - sum(c[k] for k in ("alone", "same_name", "cross_name"))
    return c


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--variants", required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--look", action="store_true")
    a = ap.parse_args(argv)
    sets = a.sets.split(",")
    check_sets(sets, a.look)
    rows = ["| variant | scenes | scored GT | alone | same-name merged | cross-name merged | unmatched |", "|---|---|---|---|---|---|---|"]
    for v in a.variants.split(","):
        tot, n = Counter(), 0
        for s in sets:
            for f in sorted((a.runs / v / s).glob("*.json")):
                j = json.loads(f.read_text())
                if "error" in j:
                    continue
                n += 1
                tot.update(classify(j))
        rows.append(f"| {v} | {n} | {tot['scored']} | {tot['alone']} | {tot['same_name']} | {tot['cross_name']} | {tot['unmatched']} |")
    text = "\n".join(rows)
    print(text)
    if a.out:
        a.out.write_text(text + "\n")


if __name__ == "__main__":
    main()
