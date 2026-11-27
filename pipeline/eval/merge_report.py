"""Instance-aware merge study tables (numpy only).

    python -m eval.merge_report ROOT DS VARIANT[,VARIANT...] [--items items.csv]

ROOT/<variant>/<scene>.json from eval.final_synth_run (items[].gt_id = majority GT label under the item's points; merge.merged / merge.pairs).
Per variant: GT items matched / split (>= 2 pipeline items carry the same GT id = fragmentation) / not matched (merged into a neighbour, dropped, other);
pipeline items that are pure fragments of one GT item; and the pair log (merge.pairs: a, b, frames, joint, co_frac, keep_apart).
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from eval.plated_report import load, status


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("ds")
    ap.add_argument("variants")
    ap.add_argument("--items", type=Path, default=Path(__file__).resolve().parents[2] / "results/error_budget/synth/items.csv")
    a = ap.parse_args(argv)
    gt = {(r["scene"], int(r["id"])): float(r["gt"]) for r in csv.DictReader(open(a.items)) if r["ds"] == a.ds}
    print("| variant | scenes | GT items | matched | split (>=2 items per GT item) | pipeline items | merged into neighbour | dropped | other |\n|---|---|---|---|---|---|---|---|---|")
    for v in a.variants.split(","):
        R = load(a.root, v)
        keys = [k for k in gt if k[0] in R]
        st = Counter(status(R[k[0]], k[1]) for k in keys)
        cnt = Counter()
        for sc, j in R.items():
            for it in j["items"]:
                cnt[(sc, int(it.get("gt_id", it["id"])))] += 1
        matched = sum(1 for k in keys if cnt[k] >= 1)
        split = sum(1 for k in keys if cnt[k] >= 2)
        nitems = sum(len(j["items"]) for j in R.values())
        print(f"| {v} | {len(R)} | {len(keys)} | {matched} | {split} | {nitems} | {st['merged into neighbour']} | {sum(n for s, n in st.items() if s.startswith('dropped'))} | "
              f"{sum(n for s, n in st.items() if s.startswith(('other', 'no lifted')))} |")
    for v in a.variants.split(","):
        rows = [dict(p, scene=j["scene"]) for j in load(a.root, v).values() for p in ((j.get("merge") or {}).get("pairs") or [])]
        if rows:
            print(f"\n{v}: {len(rows)} touching same-name pairs evaluated; keep_apart {sum(r['keep_apart'] for r in rows)}")
            json.dump(rows, open(a.root / f"pairs_{v}.json", "w"))


if __name__ == "__main__":
    main()
