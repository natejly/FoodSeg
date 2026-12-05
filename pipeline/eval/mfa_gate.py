"""MF3D arms: read-outs on the gate path, from the per-item table for PAR (results/mf3d/arms/dev_items_for_par.csv; that table carries no truth mass and no truth kcal, and nothing else is read here).  Track MAIN/mf3d-arms.

    python -m eval.mfa_gate readout --table D/dev_items_for_par.csv --out D/gate_readout

(a) the number of items per gate path (carve | plane_closing | plane_closing_item_not_carved | unknown) per arm, scored items and extras separately;
(b) the volume the mass rule took relative to the reported volume, per gate path (and per item kind): `mass_vol_over_reported` = mass_volume_ml / pred_volume_ml (the rule's input volume: on the plane-closing path the RAW envelope,
    on the carve path the carved volume x the kind's envelope ratio 1.28 for kind single) and `solid_over_reported` = solid_ml_in_mass_rule / pred_volume_ml (the volume the density was multiplied with, = pred_mass_g / density_g_per_ml);
    n, median, minimum and maximum over the rows that have both volumes (a missed item has none).  The two columns are recomputed from the volumes and must equal the table's own (the readout records the number of rows that do not).
The gate decision is the scene's (run JSON `support.carve.used`): every item of a scene shares its path.  Descriptive; nothing is tuned or selected.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ARM_ORDER = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]
PATHS = ["carve", "plane_closing", "plane_closing_item_not_carved", "unknown"]


def read_rows(path) -> list[dict]:
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _num(x):
    return None if x in ("", None) else float(x)


def counts(rows: list[dict]) -> dict:
    """{arm: {role: {path: n}}} and the total per path."""
    out: dict = {}
    for r in rows:
        out.setdefault(r["arm"], {}).setdefault(r["role"], {}).setdefault(r["gate_used"], 0)
        out[r["arm"]][r["role"]][r["gate_used"]] += 1
    tot: dict = {}
    for r in rows:
        tot[r["gate_used"]] = tot.get(r["gate_used"], 0) + 1
    return {"by_arm": out, "total": tot}


def _stats(v: list[float]) -> dict:
    if not v:
        return {"n": 0, "median": None, "min": None, "max": None}
    return {"n": len(v), "median": float(np.median(v)), "min": float(np.min(v)), "max": float(np.max(v))}


def ratios(rows: list[dict]) -> dict:
    """{path: {kind or 'all': {n, the two ratios: median / min / max}}}; rows without a reported volume are skipped."""
    out: dict = {}
    bad = {"mass_vol_over_reported": 0, "solid_over_reported": 0, "envelope_flag": 0, "rows_used": 0}
    groups: dict = {}
    for r in rows:
        pv, mv, sv = _num(r["pred_volume_ml"]), _num(r["mass_volume_ml"]), _num(r["solid_ml_in_mass_rule"])
        if pv is None or pv <= 0 or mv is None or sv is None:
            continue
        bad["rows_used"] += 1
        a, b = mv / pv, sv / pv
        ta, tb = _num(r["mass_vol_over_reported"]), _num(r["solid_over_reported"])
        if ta is None or abs(ta - a) > 1e-6 * max(1.0, abs(a)):
            bad["mass_vol_over_reported"] += 1
        if tb is None or abs(tb - b) > 1e-6 * max(1.0, abs(b)):
            bad["solid_over_reported"] += 1
        env = _num(r["volume_envelope_ml"])
        if r["gate_used"] == "plane_closing" and r.get("mass_vol_is_envelope") in ("1", "True", 1) and (env is None or abs(env - mv) > 1e-6 * max(1.0, abs(mv))):
            bad["envelope_flag"] += 1
        for kind in ("all", r["pred_kind"]):
            groups.setdefault((r["gate_used"], kind), []).append((a, b))
    for (path, kind), v in groups.items():
        out.setdefault(path, {})[kind] = {"n": len(v), "mass_vol_over_reported": _stats([x for x, _ in v]), "solid_over_reported": _stats([y for _, y in v])}
    return {"by_path": out, "recomputation_mismatches": bad}


def plane_rows(rows: list[dict]) -> list[dict]:
    keep = ("scene", "category", "arm", "role", "pred_kind", "pred_volume_ml", "volume_envelope_ml", "mass_volume_ml", "solid_ml_in_mass_rule", "mass_vol_over_reported", "solid_over_reported", "mass_vol_is_envelope")
    return [{k: r[k] for k in keep} for r in rows if r["gate_used"] != "carve" and _num(r["pred_volume_ml"]) is not None]


def _f(x, d: int = 3) -> str:
    return "n/a" if x is None else f"{x:.{d}f}"


def to_md(res: dict) -> str:
    L = ["# Gate path read-outs (51 DEV scenes of EASY-single, nine arms; development assets, nothing tuned or selected)", "",
         "Source: `dev_items_for_par.csv` (no truth mass or kcal).  The gate decision is the scene's: every item of a scene is on the scene's path.", "",
         "## (a) Items per gate path per arm (scored items + extras)", "", "| arm | " + " | ".join(f"{p}: scored + extra" for p in PATHS[:2]) + " | other paths |", "|---|---|---|---|"]
    for arm in [a for a in ARM_ORDER if a in res["counts"]["by_arm"]]:
        c = res["counts"]["by_arm"][arm]
        cells = [f"{c.get('scored', {}).get(p, 0)} + {c.get('extra', {}).get(p, 0)}" for p in PATHS[:2]]
        other = sum(v for r in c.values() for p, v in r.items() if p not in PATHS[:2])
        L.append(f"| {arm} | " + " | ".join(cells) + f" | {other} |")
    t = res["counts"]["total"]
    L += ["", "Total rows per path: " + ", ".join(f"{p} {t.get(p, 0)}" for p in PATHS if p in t) + ".", "",
          "## (b) The volume the mass rule took relative to the reported volume (`pred_volume_ml`)", "",
          "`mass_volume_ml / pred_volume_ml` (the rule's input volume) and `solid_ml_in_mass_rule / pred_volume_ml` (the volume the density was multiplied with); n, median, [min, max].", "",
          "| gate path | kind | n rows | mass_volume_ml / reported: median [min, max] | solid_ml_in_mass_rule / reported: median [min, max] |", "|---|---|---|---|---|"]
    for p in PATHS:
        for kind, e in sorted(res["ratios"]["by_path"].get(p, {}).items(), key=lambda kv: (kv[0] != "all", kv[0])):
            a, b = e["mass_vol_over_reported"], e["solid_over_reported"]
            L.append(f"| {p} | {kind} | {e['n']} | {_f(a['median'])} [{_f(a['min'])}, {_f(a['max'])}] | {_f(b['median'])} [{_f(b['min'])}, {_f(b['max'])}] |")
    bad = res["ratios"]["recomputation_mismatches"]
    L += ["", f"Recomputation check: of {bad['rows_used']} rows with both volumes, {bad['mass_vol_over_reported']} differ from the table's `mass_vol_over_reported`, {bad['solid_over_reported']} from `solid_over_reported`, "
          f"and {bad['envelope_flag']} plane-closing rows flagged `mass_vol_is_envelope` have a mass volume different from `volume_envelope_ml`.", "",
          "## The rows that are not on the carve path", "", "| scene | category | arm | role | kind | reported (ml) | envelope (ml) | mass_volume (ml) | solid in mass rule (ml) | mass_volume / reported | solid / reported | mass volume is the envelope |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res["plane_rows"]:
        L.append("| " + " | ".join([r["scene"], r["category"], r["arm"], r["role"], r["pred_kind"]] + [_f(_num(r[k]), 3) for k in ("pred_volume_ml", "volume_envelope_ml", "mass_volume_ml", "solid_ml_in_mass_rule", "mass_vol_over_reported", "solid_over_reported")] + [r["mass_vol_is_envelope"]]) + " |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["readout"])
    ap.add_argument("--table", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="prefix: writes <out>.json and <out>.md")
    a = ap.parse_args(argv)
    rows = read_rows(a.table)
    hdr = set(rows[0].keys())
    for bad in ("true_mass_g", "true_kcal", "true_density_g_ml", "mass_ape", "kcal_ape"):
        if bad in hdr:
            raise SystemExit(f"REFUSED: the table has the truth column {bad}")
    res = {"n_rows": len(rows), "counts": counts(rows), "ratios": ratios(rows), "plane_rows": plane_rows(rows)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.with_suffix(".json").write_text(json.dumps(res, indent=1))
    a.out.with_suffix(".md").write_text(to_md(res))
    print(json.dumps({"n_rows": res["n_rows"], "total": res["counts"]["total"], "recomputation_mismatches": res["ratios"]["recomputation_mismatches"]}))


if __name__ == "__main__":
    main()
