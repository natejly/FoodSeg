"""Density audit of the MF3D end-to-end benchmark (numpy only; reads saved A/B raw outputs, no GPU).

    python3 -m eval.mf3d_density_audit [--mode A|B] [--variant orbit] [--out DIR]

Per non-bowl object: the item the pipeline chose (name, kind, kind_source), the density-table row that
name hits (exact / synonym / fuzzy / kind-median / global), the density the mass rule applied
(bulk for bulk-rule kinds, material for single/leaf/topping), and the sheet density weight / volume.
Oracle-volume density error = |d_used / d_true - 1|: with the true volume, mass error equals this, so
geometry cannot confound it. Sheet-noise flag: d_true outside [0.2, 1.6] g/mL, or > 50 % from the
median of its own category (n >= 3). Writes audit.csv + audit.md.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from foodscan import density_table as dt

E2E = Path(__file__).resolve().parents[2] / "results" / "metafood3d" / "e2e"


def audit_rows(mode: str = "A", variant: str = "orbit", table=None) -> list[dict]:
    t = table or dt.default_table()
    rows = [r for r in csv.DictReader(open(E2E / "per_object.csv"))
            if r["mode"] == mode and r["variant"] == variant and not r["error"] and r["bowl"] == "False"]
    out = []
    for r in rows:
        raw = json.loads((E2E / "raw" / mode / variant / f"{r['key']}.json").read_text())
        items = [i for i in raw["result"]["items"] if i["volume_envelope_ml"] > 0] or raw["result"]["items"]
        it = max(items, key=lambda i: i["volume_envelope_ml"])
        row, meth, _ = t.match(it["name"], it["kind"])
        out.append(dict(
            key=r["key"], category=r["category"], name=it["name"], kind=it["kind"], kind_source=it["kind_source"],
            rule=it["mass_rule"], method=meth, row=row.food if row else meth, row_kind=row.kind if row else "",
            d_used=it["density_used_g_ml"], d_true=float(r["density_true"]), weight_g=float(r["weight_g"]),
            vol_sheet=float(r["vol_sheet_ml"]), vol_env=it["volume_envelope_ml"], mass_pipe=float(r["mass_pipe_g"]),
            ape_mass=float(r["ape_mass_pipe"])))
    cat = defaultdict(list)
    for o in out:
        cat[o["category"]].append(o["d_true"])
    for o in out:
        c = cat[o["category"]]
        far = len(c) >= 3 and abs(o["d_true"] / np.median(c) - 1) > 0.5
        o["noise"] = bool(not 0.2 <= o["d_true"] <= 1.6 or far)
        o["ape_dens"] = 100 * abs(o["d_used"] / o["d_true"] - 1)
    return out


def summarize(rows: list[dict], key: str) -> list[str]:
    g = defaultdict(list)
    for r in rows:
        g[r[key]].append(r)
    md = [f"| {key} | n | n noisy | density APE med/mean | mass APE med/mean | d_used/d_true median |", "|---|---|---|---|---|---|"]
    for k, v in sorted(g.items(), key=lambda kv: -len(kv[1])):
        a = [x["ape_dens"] for x in v]
        m = [x["ape_mass"] for x in v]
        md.append(f"| {k} | {len(v)} | {sum(x['noise'] for x in v)} | {np.median(a):.1f} / {np.mean(a):.1f} | "
                  f"{np.median(m):.1f} / {np.mean(m):.1f} | {np.median([x['d_used'] / x['d_true'] for x in v]):.2f} |")
    return md


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="A")
    ap.add_argument("--variant", default="orbit")
    ap.add_argument("--out", type=Path, default=E2E / "runs" / "density_20261109")
    a = ap.parse_args()
    rows = audit_rows(a.mode, a.variant)
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "audit.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    clean = [r for r in rows if not r["noise"]]
    md = [f"# Density audit, {a.mode} {a.variant}, non-bowl: {len(rows)} objects, {len(rows) - len(clean)} sheet-noise flagged",
          "", f"all: density APE median {np.median([r['ape_dens'] for r in rows]):.1f}, mean {np.mean([r['ape_dens'] for r in rows]):.1f}; "
          f"without flagged: median {np.median([r['ape_dens'] for r in clean]):.1f}, mean {np.mean([r['ape_dens'] for r in clean]):.1f}", ""]
    for key in ("kind", "method", "kind_source", "rule"):
        md += summarize(rows, key) + [""]
    md += ["## worst 25 categories by median density APE (n>=1, noise-flagged objects dropped)", "",
           "| category | n | name -> row (method) | kind | d_used | d_true med | APE med |", "|---|---|---|---|---|---|---|"]
    byc = defaultdict(list)
    for r in clean:
        byc[r["category"]].append(r)
    worst = sorted(byc.items(), key=lambda kv: -np.median([x["ape_dens"] for x in kv[1]]))[:25]
    for c, v in worst:
        x = v[0]
        md.append(f"| {c} | {len(v)} | {x['name']} -> {x['row']} ({x['method']}) | {x['kind']} | {x['d_used']:.2f} | "
                  f"{np.median([y['d_true'] for y in v]):.2f} | {np.median([y['ape_dens'] for y in v]):.0f} |")
    (a.out / "audit.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
