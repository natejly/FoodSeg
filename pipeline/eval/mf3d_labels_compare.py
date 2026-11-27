"""Before/after table for the labelling fix: two per_object.csv from mf3d_e2e_report (B rows, non-bowl), paired by scan.

    python -m eval.mf3d_labels_compare BASE.csv NEW.csv OUT.md [--sets name=pairs_file ...]
Columns: % top item named "food", synonym-aware name match, items per object (mean, share == 1, share >= 4), mass and
kcal_predname APE (median / mean), failures. 'paired' = scans ok in both runs."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np


def load(p):
    rows = {}
    for r in csv.DictReader(open(p)):
        if r["mode"] == "B" and r["bowl"] == "False":
            rows[(r["key"], r["variant"])] = r
    return rows


def f(r, c):
    try:
        return float(r[c])
    except (KeyError, ValueError):
        return float("nan")


def line(name, rows, keys):
    g = [rows[k] for k in keys if k in rows]
    ok = [r for r in g if not r["error"]]
    n = max(len(ok), 1)
    items = np.array([f(r, "n_items") for r in ok])
    med = lambda c: (np.nanmedian([f(r, c) for r in ok]), np.nanmean([f(r, c) for r in ok]))   # noqa: E731
    mm, km = med("ape_mass_pipe"), med("ape_kcal_predname")
    return (f"| {name} | {len(g)} | {len(g) - len(ok)} | {100 * np.mean([r['name_empty'] == 'True' for r in ok]):.1f}% | "
            f"{100 * np.mean([r['name_match_syn'] == 'True' for r in ok]):.1f}% | {items.mean():.2f} | {100 * np.mean(items == 1):.0f}% / "
            f"{100 * np.mean(items >= 4):.0f}% | {mm[0]:.1f} / {mm[1]:.1f} | {km[0]:.1f} / {km[1]:.1f} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--sets", nargs="*", default=[], help="name=file with KEY:VARIANT lines")
    ap.add_argument("--base-label", default="robust_v1")
    ap.add_argument("--new-label", default="labels_v1")
    a = ap.parse_args()
    b, n = load(a.base), load(a.new)
    sets = {"all non-bowl (run subset)": sorted(set(b) & set(n))}
    for s in a.sets:
        nm, fn = s.split("=")
        want = {tuple(l.strip().split(":")) for l in open(fn) if l.strip()}   # (key, variant)
        sets[nm] = sorted(want & set(b) & set(n))
    for v in ("orbit", "top1"):
        sets[f"all {v}"] = [k for k in sets["all non-bowl (run subset)"] if k[1] == v]
    md = ["B non-bowl, same scans and VLM names before / after. 'food' = top item (largest envelope) is named food; match = synonym-aware "
          "matcher of mf3d_e2e_report; items = items per object (MF3D: 1 object per scan); kcal_predname = mass x leave-one-out category kcal/g of the predicted name.", "",
          "| set / run | scans | failed | top = food | name match (syn) | items / object | items == 1 / >= 4 | mass APE med / mean | kcal_predname APE med / mean |",
          "|---|---|---|---|---|---|---|---|---|"]
    for sn, keys in sets.items():
        md += [line(f"{sn}: {a.base_label}", b, keys), line(f"{sn}: {a.new_label}", n, keys)]
        both = [k for k in keys if k in b and k in n and not b[k]["error"] and not n[k]["error"]]
        d = np.array([f(n[k], "ape_mass_pipe") - f(b[k], "ape_mass_pipe") for k in both])
        dk = np.array([f(n[k], "ape_kcal_predname") - f(b[k], "ape_kcal_predname") for k in both])
        md.append(f"| {sn}: paired ({len(both)}) change | | | | | | | median {np.nanmedian(d):+.1f}, >10 pts worse {int((d > 10).sum())} / better {int((d < -10).sum())} | "
                  f"median {np.nanmedian(dk):+.1f}, worse {int((dk > 10).sum())} / better {int((dk < -10).sum())} |")
    rec = [k for k in sets["all non-bowl (run subset)"] if b[k]["error"] and not n[k]["error"]]
    new = [k for k in sets["all non-bowl (run subset)"] if not b[k]["error"] and n[k]["error"]]
    md += ["", f"failures: {a.base_label} {sum(1 for k in sets['all non-bowl (run subset)'] if b[k]['error'])} -> {a.new_label} {sum(1 for k in sets['all non-bowl (run subset)'] if n[k]['error'])}; "
           f"recovered {len(rec)}, new {len(new)}: {[(k, n[k]['error']) for k in new]}"]
    a.out.write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
