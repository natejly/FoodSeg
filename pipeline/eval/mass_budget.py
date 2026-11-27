"""Mass / kcal error budget on MetaFood3D from the current-default per-object volume outputs (offline).

    python -m eval.mass_budget ROWS_OUT.csv [--items items_F.json] [--gt-dir DIR] [--names-dir DIR]

Inputs (small files pulled from the cluster, see results/error_budget/MASS_BUDGET.md):
  items_F.json   one record per run {set, cfg, key, items:[{name, kind, volume_carved_ml, volume_ml, footprint_cm2, height_mm, mass_g,..}]}
                 (resume_final/out/mf3d/F/A/orbit/*.json: current no-flag run_meal, oracle category name + GT masks, orbit scans)
  gt.json        results/metafood3d/e2e/gt/<key>/gt.json (sheet weight_g, vol_gt, kcal, fndds code, watertight)
  names          results/metafood3d/e2e/runs/naming_v2/exp/q8/crop_vote/names/orbit/<key>.json (predicted names, VLM crop vote)
Mass is RECOMPUTED with the working-tree density_table.estimate_mass, so the same file gives the before/after rows.
Per object (non-bowl and bowl, flag `bowl`): oracle volume (sheet), oracle name (category), oracle density (weight / sheet volume);
log-additive decomposition  ln(m_pipe/w) = vol + name + table  with
  table = ln(m[V_gt, oracle name] / w)        density-table error at oracle volume and oracle name
  name  = ln(m[V_gt, pred name] / m[V_gt, oracle name])
  vol   = remainder (pipeline volume error, incl. its interaction with the density)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parents[1]))

from foodscan import density_table as dt                      # noqa: E402
from foodscan.nutrition import fndds_by_code, fndds_per100g   # noqa: E402

E2E = ROOT / "results" / "metafood3d" / "e2e"
GENERIC = {"food", "foods", "fruit", "vegetable", "meat", "snack", "produce", "dish", "meal"}


def carved_mass_volume(carved_ml: float, kind: str) -> float:
    """Same rule as foodscan.volume.carved_mass_volume (single: x ENVELOPE_RATIO['single'])."""
    return carved_ml * dt.ENVELOPE_RATIO["single"] if kind == "single" else carved_ml


def mass_for(name: str, carved_ml: float, footprint, height) -> dict:
    kind, _ = dt.infer_kind(name, None)
    return dt.estimate_mass(name, kind, carved_mass_volume(carved_ml, kind), footprint, height)


def split_of(key: str, watertight: bool, heldout: set[str]) -> str:
    """MF3D held-out 63 (watertight, existing split) ; non-watertight: fixed md5(key) parity."""
    if watertight:
        return "held" if key in heldout else "dev"
    return "held" if int(hashlib.md5(key.encode()).hexdigest(), 16) % 2 else "dev"


def kcal_pg(name: str):
    if name.lower().strip() in GENERIC:
        return None
    m = fndds_per100g(name)
    return m["kcal"] / 100 if m else None


def build(items_json: Path, gt_dir: Path, names_dir: Path, heldout_file: Path, cfg: str = "F") -> list[dict]:
    held = set(heldout_file.read_text().strip().split(","))
    recs = [r for r in json.loads(items_json.read_text()) if r["set"] == "mf3d" and r["cfg"] == cfg]
    rows = []
    for r in recs:
        if not r["items"]:
            continue
        key = r["key"]
        g = json.loads((gt_dir / key / "gt.json").read_text())
        it = max(r["items"], key=lambda i: i.get("volume_envelope_ml") or 0)
        nf = names_dir / f"{key}.json"
        names = json.loads(nf.read_text()).get("names", []) if nf.exists() else None
        name_o = it["name"]
        name_p = names[0] if names else "food"
        carved = it.get("volume_carved_ml")
        if carved is None:                       # plane-closing fallback: no carved volume, keep the stored one
            carved = it["volume_ml"]
        w, V = float(g["weight_g"]), float(g["vol_gt"])
        fp, hh = it.get("footprint_cm2"), it.get("height_mm")
        m_po = mass_for(name_o, carved, fp, hh)
        m_pp = mass_for(name_p, carved, fp, hh)
        m_vo = mass_for(name_o, V, fp, hh)
        m_vp = mass_for(name_p, V, fp, hh)
        ln = lambda x: math.log(max(x, 1e-9))     # noqa: E731
        e_tot = ln(m_pp["mass_g"] / w)
        table = ln(m_vo["mass_g"] / w)
        name = ln(m_vp["mass_g"] / m_vo["mass_g"])
        code = fndds_by_code(g["fndds"]) if g.get("fndds") else None
        ko, kp = kcal_pg(name_o), kcal_pg(name_p)
        rows.append(dict(
            key=key, cat=g["category"], bowl=int(bool(g["bowl"])), watertight=int(bool(g["watertight"])),
            split=split_of(key, bool(g["watertight"]), held), w=w, V=V, d_true=w / V,
            noise=int(not 0.2 <= w / V <= 1.6), kcal_gt=g["kcal"], kcal_code_pg=(code["kcal"] / 100 if code else ""),
            V_pipe=it["volume_ml"], carved=carved, name_o=name_o, name_p=name_p, name_empty=int(not names),
            kind_o=m_po["kind"], kind_p=m_pp["kind"], rule_o=m_po["mass_rule"], rule_p=m_pp["mass_rule"],
            row_o=m_po["density_source"][:40], d_o=m_po["density_used_g_ml"],
            m_stored=it["mass_g"], m_pipe_o=m_po["mass_g"], m_pipe_p=m_pp["mass_g"], m_Vo_o=m_vo["mass_g"], m_Vo_p=m_vp["mass_g"],
            e_tot=e_tot, e_table=table, e_name=name, e_vol=e_tot - table - name,
            kcal_pg_o=kco if (kco := ko) is not None else "", kcal_pg_p=kp if kp is not None else ""))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    d = ROOT / "results" / "error_budget" / "mass"
    ap.add_argument("--items", type=Path, default=d / "items_F.json")
    ap.add_argument("--gt-dir", type=Path, default=E2E / "gt")
    ap.add_argument("--names-dir", type=Path, default=E2E / "runs/naming_v2/exp/q8/crop_vote/names/orbit")
    ap.add_argument("--heldout", type=Path, default=d / "heldout_keys.txt")
    ap.add_argument("--cfg", default="F")
    a = ap.parse_args()
    rows = build(a.items, a.gt_dir, a.names_dir, a.heldout, a.cfg)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if abs(r["m_pipe_o"] - r["m_stored"]) > 1e-6 * max(r["m_stored"], 1)]
    print(f"{len(rows)} rows -> {a.out}; recomputed mass differs from the run's stored mass for {len(bad)} rows")
    for r in bad[:10]:
        print("  ", r["key"], r["name_o"], r["m_stored"], r["m_pipe_o"])


if __name__ == "__main__":
    main()
