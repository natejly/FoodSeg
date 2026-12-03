"""corrfit dual-estimator collector: per-scene JSONs of eval.corrfit_dual_run -> one items CSV (stock columns of corrfit_collect + dual_* columns), one scene CSV, one verification CSV.

    python -m eval.corrfit_dual_collect --root DIR --tag dual_ppipeline_dpipeline_adopted [--list FILE] --out-prefix PATH

Items CSV: corrfit_collect's columns (stock run: HEAD, META, 119 f_ features) plus
  dual_v_stock (= geom_vol_ml), dual_v_carve (forced-carve volume_ml; the stock volume when the stock gate chose carving; NaN if carving was impossible, e.g. container support),
  dual_v_plane (plane closing with underside correction), dual_v_env (mesh-prism envelope), dual_path_plane (1 = the stock gate chose plane closing), dual_gate_why, dual_sigma_mm,
  dual_carve_raw, dual_carve_model, dual_hidden, dual_interface_cm2, dual_hf_convexity, dual_hf_fullness, dual_hf_contact, dual_hf_aspect, dual_hf_fU_tot, dual_fill_ratio, dual_d_hidden_frac
  (the carve-block quantities come from the forced-carve run, so they exist for plane-path items too).
Verification CSV (rows of scenes that have both runs): per item stock, carve-forced and plane volumes with the relative differences; the study's check is  stock == carve on gate-on scenes,
stock == plane on gate-off scenes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval.corrfit_collect import HEAD, META
from eval.corrfit_run import F_COLS

CARVE_KEYS = {"dual_carve_raw": "carve_raw_ml", "dual_carve_model": "carve_model_ml", "dual_hidden": "hidden_ml", "dual_interface_cm2": "carve_interface_cm2",
              "dual_hf_convexity": "hf_convexity", "dual_hf_fullness": "hf_fullness", "dual_hf_contact": "hf_contact_ratio", "dual_hf_aspect": "hf_aspect",
              "dual_hf_fU_tot": "hf_fU_tot", "dual_fill_ratio": "fill_ratio", "dual_d_hidden_frac": "d_hidden_frac"}


def _num(v):
    try:
        return float("nan") if v is None else float(v)
    except (TypeError, ValueError):
        return float("nan")


def collect(root, tag: str, scenes=None):
    root = Path(root)
    want = list(scenes) if scenes is not None else None
    items, srows, vrows, errors, seen = [], [], [], {}, set()
    for f in sorted((root / tag).glob("s*.json")):
        if want is not None and f.stem not in want:
            continue
        j = json.loads(f.read_text())
        seen.add(f.stem)
        if "error" in j:
            errors[f.stem] = j["error"]
            continue
        g = j["gate"]
        srow = {**j["scene_row"], "gate_used": g["used"], "gate_why": g["why"], "gate_sigma_mm": g["sigma_mm"], "gate_margin_mm": g["margin_mm"], "has_carve2": j["rows_carve"] is not None}
        srows.append(srow)
        carve_rows = {int(r["item_id"]): r for r in (j["rows_carve"] or (j["rows_stock"] if (g["used"] or g["forced_rung"]) else []))}
        for r in j["rows_stock"]:
            iid = int(r["item_id"])
            c = carve_rows.get(iid)
            d = {k: r.get(k) for k in HEAD if k != "kind"}
            d["kind"] = r.get("shape_kind", "")
            for k in META:
                d[k] = r.get(k)
            d["gt_ids"] = " ".join(str(x) for x in (r.get("gt_ids") or []))
            d["gt_names"] = "|".join(r.get("gt_names") or [])
            d.update({f"f_{k}": (r["f"].get(k) if r.get("f") else None) for k in F_COLS})
            d["dual_v_stock"] = r["geom_vol_ml"]
            d["dual_v_carve"] = _num(c["v_carved"]) if c is not None and c.get("v_carved") is not None else float("nan")
            d["dual_v_plane"] = _num(r.get("v_plane"))
            d["dual_v_env"] = _num(r.get("v_env"))
            d["dual_path_plane"] = 0 if (g["used"] or g["forced_rung"]) else 1
            d["dual_gate_why"] = g["why"]
            d["dual_sigma_mm"] = _num(g["sigma_mm"])
            for out, key in CARVE_KEYS.items():
                d[out] = _num((c["f"] or {}).get(key)) if c is not None and c.get("v_carved") is not None else float("nan")
            items.append(d)
            if j["rows_carve"] is not None and c is not None:
                vrows.append({"scene": f.stem, "item_id": iid, "gate_used": g["used"], "v_stock": r["geom_vol_ml"], "v_carve": _num(c.get("v_carved")), "v_carve_final": _num(c.get("v_final")),
                              "v_plane": _num(r.get("v_plane")), "v_plane_in_carve_run": _num(c.get("v_plane"))})
    cols = HEAD + META + [f"f_{c}" for c in F_COLS]
    dcols = ["dual_v_stock", "dual_v_carve", "dual_v_plane", "dual_v_env", "dual_path_plane", "dual_gate_why", "dual_sigma_mm"] + list(CARVE_KEYS)
    it = pd.DataFrame(items, columns=cols + dcols)
    for c in ["true_vol_ml", "geom_vol_ml", "y", "y_unclipped", "touch"] + [f"f_{c}" for c in F_COLS] + [c for c in dcols if c != "dual_gate_why"]:
        it[c] = pd.to_numeric(it[c], errors="coerce")
    rep = {"tag": tag, "n_files": len(seen), "n_ok": len(srows), "n_error": len(errors), "errors": errors, "missing": sorted(set(want) - seen) if want is not None else [],
           "n_items": int(len(it)), "n_scored": int(it["y"].notna().sum())}
    return it, pd.DataFrame(srows), pd.DataFrame(vrows), rep


def verify(v: pd.DataFrame) -> dict:
    """stock vs forced paths on the items of scenes that have both runs."""
    out = {"n_items": int(len(v))}
    if not len(v):
        return out
    on, off = v[v["gate_used"]], v[~v["gate_used"].astype(bool)]
    rel = lambda a, b: (a / b - 1).abs()                                                     # noqa: E731
    if len(on):
        r = rel(on["v_carve"], on["v_stock"]).dropna()
        out["gate_on_carve_vs_stock"] = {"n": int(len(r)), "median_rel": float(r.median()), "max_rel": float(r.max()), "frac_le_1e-6": float((r <= 1e-6).mean())}
    if len(off):
        r = rel(off["v_plane"], off["v_stock"]).dropna()
        out["gate_off_plane_vs_stock"] = {"n": int(len(r)), "median_rel": float(r.median()), "max_rel": float(r.max()), "frac_le_1e-6": float((r <= 1e-6).mean())}
    r = rel(v["v_plane"], v["v_plane_in_carve_run"]).dropna()
    out["plane_capture_stock_run_vs_carve_run"] = {"n": int(len(r)), "median_rel": float(r.median()), "max_rel": float(r.max())}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--list", type=Path)
    ap.add_argument("--out-prefix", type=Path, required=True)
    a = ap.parse_args(argv)
    scenes = [Path(ln.split("\t")[-1].strip()).name for ln in a.list.read_text().splitlines() if ln.strip()] if a.list else None
    it, sc, vr, rep = collect(a.root, a.tag, scenes)
    pre = str(a.out_prefix)
    it.to_csv(f"{pre}_items.csv", index=False)
    sc.to_csv(f"{pre}_scenes.csv", index=False)
    vr.to_csv(f"{pre}_verify.csv", index=False)
    rep["verify"] = verify(vr)
    Path(f"{pre}_report.json").write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({k: v for k, v in rep.items() if k != "errors"}, default=float), "errors:", len(rep["errors"]))


if __name__ == "__main__":
    main()
