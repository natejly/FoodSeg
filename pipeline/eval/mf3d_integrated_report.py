"""Integrated benchmark table: original baseline vs integrated plane vs integrated auto, A/B x orbit/top1 (CPU, numpy + openpyxl).

    python3 -m eval.mf3d_integrated_report BASE_RAW PLANE_RAW AUTO_RAW GT_ROOT XLSX --out DIR

*_RAW = a run's raw/ (A/, B/, names/). Scoring = mf3d_e2e_report.run_row (same failure rules, sheet / mesh ground truth) plus
  vol_rep  = sum of the reported `volume_ml` (carved when --volume auto carved, else the plane-closing envelope),
  kcal     = real offline lookup (nutrition.local_per100g) x pipeline mass, oracle name (sheet category) and predicted names (per item);
             an unnamed ("food") item gets the generic fallback only in the integrated runs (the baseline pipeline had none: undefined, excluded).
bias = signed median % of vol_rep vs the exact watertight mesh volume (n = watertight objects), APE likewise."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval.mf3d_e2e_report import Kcal, ape, base, load_sheet, run_row, stat
from foodscan.nutrition import generic_per100g, local_per100g


def oracle_name(gt: dict) -> str:
    return gt["category"].lower().replace("(bowl)", "").replace("_", " ").strip()


def rows_of(raw: Path, gt_root: Path, kc: Kcal, generic: bool) -> list[dict]:
    rows = []
    for mode in ("A", "B"):
        for f in sorted((raw / mode).glob("*/*.json")):
            r = json.loads(f.read_text())
            key, variant = r["key"], r["variant"]
            gt = json.loads((gt_root / key / "gt.json").read_text())
            nf = raw / "names" / variant / f"{key}.json"
            names = json.loads(nf.read_text()).get("names") if nf.exists() else None
            row = run_row(mode, variant, key, gt, r, names, kc)
            row["cfg"] = ""
            res = r.get("result")
            if res and not row["error"]:
                items = [i for i in res["items"] if i["volume_envelope_ml"] > 0]
                vol = sum(i.get("volume_ml") or 0.0 for i in items)
                row.update(vol_rep_ml=vol, ape_vol_rep_mesh=ape(vol, gt["mesh_vol"]) if gt.get("watertight") else None,
                           bias_vol_rep_mesh=100 * (vol - gt["mesh_vol"]) / gt["mesh_vol"] if gt.get("watertight") else None,
                           ape_vol_rep_sheet=ape(vol, gt["vol_gt"]))
                mass = sum(i.get("mass_g") or 0.0 for i in items)
                o = local_per100g(oracle_name(gt))
                row["ape_kcal_fndds_oracle"] = ape(mass * o["kcal"] / 100, gt["kcal"]) if o else None
                ks = []
                for i in items:
                    p = (generic_per100g() if generic else None) if i["name"].strip().lower() == "food" else local_per100g(i["name"])
                    ks.append(None if p is None else (i.get("mass_g") or 0.0) * p["kcal"] / 100)
                row["ape_kcal_fndds_pred"] = ape(sum(ks), gt["kcal"]) if all(k is not None for k in ks) else None
                row["n_generic"] = sum(i["name"].strip().lower() == "food" for i in items)
            rows.append(row)
    return rows


def ms(g, c):
    n, med, mean = stat(g, c)
    return f"{med:.1f} / {mean:.1f}" if n else "-"


def line(label, g_all, mode) -> str:
    ok = [r for r in g_all if not r["error"]]
    wt = [r for r in ok if r.get("bias_vol_rep_mesh") is not None]
    bias = f"{np.median([r['bias_vol_rep_mesh'] for r in wt]):+.1f}" if wt else "-"
    name = f"{100 * np.mean([r['name_match_syn'] for r in ok]):.0f}%" if mode == "B" and ok else "-"
    items = f"{np.mean([r['n_items'] for r in ok]):.2f}" if ok else "-"
    return (f"| {label} | {len(ok)}/{len(g_all)} | {bias} | {ms(wt, 'ape_vol_rep_mesh')} (n={len(wt)}) | {ms(ok, 'ape_mass_pipe')} | "
            f"{ms(ok, 'ape_kcal_fndds_oracle')} | {ms(ok, 'ape_kcal_fndds_pred')} (n={stat(ok, 'ape_kcal_fndds_pred')[0]}) | {name} | {items} | "
            f"{len(g_all) - len(ok)} |")


def main() -> None:
    ap = argparse.ArgumentParser()
    for n in ("base", "plane", "auto", "gt_root", "xlsx"):
        ap.add_argument(n, type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    kc = Kcal(load_sheet(a.xlsx))
    cfgs = [("baseline", rows_of(a.base, a.gt_root, kc, False)), ("integrated plane", rows_of(a.plane, a.gt_root, kc, True)),
            ("integrated auto", rows_of(a.auto, a.gt_root, kc, True))]
    allrows = [dict(r, cfg=c) for c, rs in cfgs for r in rs]
    cols = sorted({k for r in allrows for k in r})
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "per_object.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(allrows)
    head = ("| run | n ok / runs | vol bias vs mesh, % (median) | vol APE vs mesh, % med / mean | mass APE, % med / mean | kcal APE, oracle name | "
            "kcal APE, predicted name | name match (syn) | items / object | failures |\n|" + "---|" * 10)
    md = []
    for bowl, title in ((False, "non-bowl (290 objects)"), (True, "bowls (9 objects, reported separately: the GT mask includes the bowl)")):
        md += [f"### {title}", "", head]
        for mode in ("A", "B"):
            for variant in ("orbit", "top1"):
                for c, rs in cfgs:
                    g = [r for r in rs if r["mode"] == mode and r["variant"] == variant and r["bowl"] == bowl]
                    md.append(line(f"{mode} {variant} {c}", g, mode))
        md.append("")
    (a.out / "table.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
