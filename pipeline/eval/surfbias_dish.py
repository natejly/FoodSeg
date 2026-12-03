"""Bowl vs plate component tables for the dish arms: stock vs a_p70 vs oracle_s (paired, same items), rungs B / P / NP.

    python -m eval.surfbias_dish --runs ROOT --tags stock,a_p70,oracle_s --out DIR [--boot 1000]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import surfbias_agg as AG


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--tags", default="stock,a_p70,oracle_s")
    ap.add_argument("--rungs", default="B,P,NP")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    tags = a.tags.split(",")
    md, js = [], {}
    for rg in a.rungs.split(","):
        R = {t: AG.load_rows(a.runs, t, rg) for t in tags}
        ref = {(r["scene"], r["id"]) for r in R[tags[0]]}
        for t in tags[1:]:
            ref &= {(r["scene"], r["id"]) for r in R[t]}
        R = {t: [r for r in rows if (r["scene"], r["id"]) in ref] for t, rows in R.items()}
        md.append(f"#### rung {rg}: {len(ref)} items present in every arm\n")
        md.append("| arm | dish | n | signed % | APE % | support % | top | side | hidden | hidden_model | shell | far | support err mm |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for t in tags:
            for dish in ("plate", "bowl"):
                sub = [r for r in R[t] if r.get("kind") == dish]
                if len(sub) < 3:
                    continue
                x = AG.table(sub, max(a.boot // 2, 200))
                js[f"{rg}/{t}/{dish}"] = x
                md.append(f"| {t} | {dish} | {x['n_items']} | {AG.fmt(x['signed_pct'])} | {AG.fmt(x['ape_pct'])} | " + " | ".join(f"{x[c]['pct'][0]:.1f}" for c in ("support", "top", "side", "hidden", "hidden_model", "shell", "far")) + f" | {x['support_err_mm'][0]:.2f} |")
        md.append("\npaired change vs stock (median % of V_true [CI]; APE = per-item |error| change):\n")
        md.append("| arm | dish | n | APE change | support | top | side | hidden | hidden_model | shell | far | total signed |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
        for t in tags[1:]:
            for dish in ("plate", "bowl"):
                A0 = [r for r in R[tags[0]] if r.get("kind") == dish]
                A1 = [r for r in R[t] if r.get("kind") == dish]
                if len(A0) < 3:
                    continue
                p = AG.paired(A0, A1, max(a.boot // 2, 200))
                k0 = {(r["scene"], r["id"]): r for r in A0}
                d = np.array([100 * abs(r["total_ml"]) / r["gt_ml"] - 100 * abs(k0[(r["scene"], r["id"])]["total_ml"]) / r["gt_ml"] for r in A1])
                ci = AG.boot_ci(d, [r["scene"] for r in A1], np.median, a.boot)
                js[f"{rg}/{t}/{dish}/paired"] = p
                md.append(f"| {t} | {dish} | {p['n_items']} | {AG.fmt(ci)} | " + " | ".join(f"{p[c]['pct'][0]:.1f}" for c in ("support", "top", "side", "hidden", "hidden_model", "shell", "far")) + f" | {p['total_ml']['pct'][0]:.1f} |")
        md.append("")
    (a.out / "dish.md").write_text("\n".join(md) + "\n")
    (a.out / "dish.json").write_text(json.dumps(js, default=float))
    print("\n".join(md))


if __name__ == "__main__":
    main()
