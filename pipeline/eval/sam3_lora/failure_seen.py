"""v5 failure analysis, seen vs unseen name strings (descriptive only; same data path and bootstrap as failure.py).

    python -m eval.sam3_lora.failure_seen --runs R --ov OV --list test.txt --sets v5h --seen chicken-leg,meatloaf,salad-beef-strip --out FILE.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval.samlift_report import gt_rows
from eval.samprompt_strict_paired import per_item
from eval.sam3_lora.score import expected_scenes, load_strict
from eval.synthstack_report import N_BOOT, boot
from foodscan.segment import simplify


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--ov", type=Path, required=True)
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sets", required=True)
    ap.add_argument("--seen", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    seen, sets = set(a.seen.split(",")), a.sets.split(",")
    exp = expected_scenes(a.list, sets)
    L = {v: load_strict(a.runs, v, sets, exp)[0] for v in ("stock", "lora")}
    P = {v: per_item(L[v], a.ov, v, require_source=True, require_ov=True) for v in L}
    G = {v: {(g["scene"], g["gid"]): g for scn, j in L[v].items() for g in gt_rows(j, scn)} for v in L}
    keys = sorted(set(P["stock"]) & set(P["lora"]))
    strat = {"seen name string": [], "unseen name string": []}
    for k in keys:
        strat["seen name string" if simplify(G["stock"][k]["name"], False) in seen else "unseen name string"].append(k)
    rows = {}
    for name, ks in strat.items():
        sc = np.array([k[0] for k in ks], object)
        x = np.array([P["stock"][k][0] for k in ks], float)
        y = np.array([P["lora"][k][0] for k in ks], float)
        d, ci = boot(sc, y, x, N_BOOT, 0)
        rows[name] = {"n": len(ks), "stock_median": float(np.median(x)), "lora_median": float(np.median(y)), "median_gap": float(d), "ci": [float(ci[0]), float(ci[1])]}
        for v in ("stock", "lora"):
            rows[name][f"{v}_merged_share_pct"] = 100.0 * float(np.mean([G[v][k]["status"] == "merged" for k in ks]))
            rows[name][f"{v}_missed_pct"] = 100.0 * float(np.mean([G[v][k]["status"] not in ("matched", "merged") for k in ks]))
    md = ["| stratum | n | stock median APE | LoRA median APE | median gap (LoRA-stock) [95% CI] | merged share stock / LoRA | missed stock / LoRA |", "|---|---|---|---|---|---|---|"]
    md += [f"| {k} | {v['n']} | {v['stock_median']:.1f} | {v['lora_median']:.1f} | {v['median_gap']:+.1f} [{v['ci'][0]:+.1f}, {v['ci'][1]:+.1f}] | {v['stock_merged_share_pct']:.1f} % / {v['lora_merged_share_pct']:.1f} % | {v['stock_missed_pct']:.1f} % / {v['lora_missed_pct']:.1f} % |" for k, v in rows.items()]
    print("\n".join(md))
    a.out.write_text("\n".join(md) + "\n")
    a.out.with_suffix(".json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
