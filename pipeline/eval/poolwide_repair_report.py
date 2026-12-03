"""poolwide step 3c: summarise the repair study (controls and rejects) into small JSON / CSV files.

    python -m eval.poolwide_repair_report --controls controls.jsonl --rejects rejects.jsonl --inventory inventory.json --audit audit.json --out results/poolwide
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

METHODS = ["weld_fill", "fan_cap", "meshfix", "voxel_table", "winding", "ftetwild"]
CFGS = ["cap25", "cap45", "cap60", "slab05", "slab10", "slab20", "patches", "cap45+patches"]
TOL = 0.15
AGREE = 1.15


def controls_table(rows: list[dict]) -> list[dict]:
    out = []
    for cfg in CFGS:
        for m in METHODS:
            v = [r for r in rows if r["cfg"] == cfg and r["method"] == m]
            ok = [r["rel_err"] for r in v if r.get("rel_err") is not None]
            e = np.array(ok) if ok else np.array([np.nan])
            a = np.abs(e)
            out.append({"cfg": cfg, "method": m, "n": len(v), "closed_frac": float(np.mean([bool(r["closed"]) for r in v])) if v else None,
                        "volume_returned_frac": len(ok) / len(v) if v else None, "median_signed_err": float(np.nanmedian(e)),
                        "median_abs_err": float(np.nanmedian(a)), "p90_abs_err": float(np.nanpercentile(a, 90)) if ok else None,
                        "max_abs_err": float(np.nanmax(a)) if ok else None, "median_seconds": float(np.median([r["seconds"] for r in v])) if v else None})
    return out


def accept(rec: dict, inv: dict, aud: dict) -> tuple[bool, str]:
    R = rec["results"]
    sv = inv["sheet_vol_ml"]
    mf = R["meshfix"]
    if not mf.get("closed") or not mf.get("volume_ml"):
        return False, "meshfix_not_closed"
    if abs(mf["volume_ml"] / sv - 1) > TOL:
        return False, "meshfix_vs_sheet_gt15pct"
    v = [R[m]["volume_ml"] for m in ("meshfix", "winding", "ftetwild") if R[m].get("volume_ml")]
    if max(v) / min(v) > AGREE:
        return False, "methods_disagree_gt15pct"
    d = inv["weight_g"] / mf["volume_ml"] if inv.get("weight_g") else None
    if d is None or not 0.25 <= d <= 1.3:
        return False, "density_out_of_range"
    hard = [f for f in aud["flags"] if f in ("hull", "vol_ratio", "density", "fill")]
    if hard:
        return False, "audit_" + ",".join(hard)
    return True, ""


def rejects_table(rows: list[dict], inv: dict, aud: dict, census: dict) -> list[dict]:
    out = []
    for rec in rows:
        k = f"{rec['category']}__{rec['inst']}"
        i = inv[k]
        d = {"key": k, "category": rec["category"], "fixability": i["fixability"], "sheet_vol_ml": i["sheet_vol_ml"], "weight_g": i["weight_g"],
             "n_boundary_edges": i.get("n_boundary_edges"), "n_nonmanifold_edges": i.get("n_nonmanifold_edges"), "n_components": i.get("n_components"),
             "open_div_ml": census.get(k, {}).get("volume_div_bottomz_ml")}
        for m in METHODS:
            x = rec["results"][m]
            d[m + "_ml"] = x.get("volume_ml")
            d[m + "_closed"] = x.get("closed")
            d[m + "_ratio_sheet"] = (x["volume_ml"] / i["sheet_vol_ml"]) if x.get("volume_ml") and i["sheet_vol_ml"] else None
        if i["fixability"] == "repair_candidate":
            ok, why = accept(rec, i, aud[k])
            d["accepted"], d["reject_reason"] = ok, why
            mf = d["meshfix_ml"]
            if mf and d["open_div_ml"] is not None:
                d["meshfix_added_ml"] = mf - abs(d["open_div_ml"])
                d["meshfix_added_frac"] = d["meshfix_added_ml"] / mf
        out.append(d)
    return out


def summarize(rt: list[dict]) -> dict:
    cand = [r for r in rt if r["fixability"] == "repair_candidate"]
    s: dict = {"n_open": len(rt), "n_candidates": len(cand), "n_accepted": sum(bool(r.get("accepted")) for r in cand),
               "reject_reasons": dict(Counter(r["reject_reason"] for r in cand if not r["accepted"])), "methods": {}}
    for m in METHODS:
        rat = np.array([r[m + "_ratio_sheet"] for r in cand if r[m + "_ratio_sheet"]])
        s["methods"][m] = {"closed": int(sum(bool(r[m + "_closed"]) for r in cand)), "volume": int(len(rat)),
                           "median_ratio_to_sheet": float(np.median(rat)), "p10_p90": [float(np.percentile(rat, 10)), float(np.percentile(rat, 90))],
                           "within_15pct": int((np.abs(rat - 1) <= 0.15).sum()), "within_5pct": int((np.abs(rat - 1) <= 0.05).sum())}
    add = np.array([r["meshfix_added_frac"] for r in cand if r.get("meshfix_added_frac") is not None])
    if len(add):
        s["meshfix_closure_added_frac_of_volume"] = {"median": float(np.median(add)), "p90": float(np.percentile(add, 90)), "max": float(add.max())}
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", required=True)
    ap.add_argument("--rejects", required=True)
    ap.add_argument("--inventory", required=True)
    ap.add_argument("--audit", required=True)
    ap.add_argument("--census", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    ct = controls_table([json.loads(l) for l in open(a.controls)])
    inv = {r["key"]: r for r in json.loads(Path(a.inventory).read_text())}
    aud = {r["key"]: r for r in json.loads(Path(a.audit).read_text())}
    census = {f"{r['category']}__{r['inst']}": r for r in map(json.loads, open(a.census))}
    rt = rejects_table([json.loads(l) for l in open(a.rejects)], inv, aud, census)
    for name, rows in (("repair_controls", ct), ("repair_rejects", rt)):
        with open(out / f"{name}.csv", "w", newline="") as f:
            keys = list(dict.fromkeys(k for r in rows for k in r))
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(rows)
    s = summarize(rt)
    s["controls_p90_abs_err"] = {m: {c["cfg"]: c["p90_abs_err"] for c in ct if c["method"] == m} for m in METHODS}
    (out / "repair_summary.json").write_text(json.dumps(s, indent=1))
    (out / "repair_accepted.json").write_text(json.dumps([{k: r[k] for k in ("key", "category", "sheet_vol_ml", "meshfix_ml", "winding_ml", "ftetwild_ml", "meshfix_added_frac")}
                                                          for r in rt if r.get("accepted")], indent=1))
    print(json.dumps({k: v for k, v in s.items() if k != "controls_p90_abs_err"}, indent=1))


if __name__ == "__main__":
    main()
