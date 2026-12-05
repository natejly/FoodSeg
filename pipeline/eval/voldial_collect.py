"""voldial_collect: the cell JSONs of eval.voldial_run -> one items CSV (one row per cell x item), one scenes CSV, one report (docs/VOL_DIAL.md sections 0.3 and 0.4).  numpy / pandas only.

    python -m eval.voldial_collect --root OUT --out-prefix PATH [--scans SCANS.tsv] [--lists CELLS.tsv] [--celltags A,B] [--allow-test FROZEN.json]
    python -m eval.voldial_collect --root OUT --lists CELLS.tsv --mark TAG          write OUT/DONE_<TAG> / INCOMPLETE_<TAG> (an error JSON counts as done: it is a result and is listed)

Items CSV columns: celltag, set, scene, capture, sensor, rung, masks, knob, knob_hash, split, object, category (joined from the scans table by scene / capture / sensor), item_id, name, true_vol_ml, n_gt, scored,
touch, v_stock, v_carve (forced carve), v_plane, v_env, v_final, gate_used (the stock gate chose carving), gate_why, sigma_mm, margin_mm, has_run2, n_frames, refine_mode, refine_gain_all, refine_gain_obj, the
resolved knobs (k_*), x_* (the run-1 item extras: footprint, heights, carve terms), x2_* (the forced-carve run's carve terms), b_* (the component budget of run 1: support, top, side, bottom_vis, hidden, neighbour, far,
deep, shell, mesh_closing, hidden_model, residual, total_ml, area_cm2, check_sum, path, ...) and b2_* (the same for the forced-carve run; on gate-on scans the stock budget is the carve budget: b2_same = 1, b2_* copied).
TEST rows are DROPPED (and counted in the report) unless --allow-test FROZEN.json is given; scenes of the forbidden range are refused.  Error and missing cells are listed in the report, never dropped silently.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_common as C
from eval.szp_collect import cells_missing, mark

COMPONENTS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "mesh_closing", "hidden_model", "residual")
SKIP_DIRS = ("claims", "preflight", "_work")


def _num(v):
    try:
        return float("nan") if v is None else float(v)
    except (TypeError, ValueError):
        return float("nan")


def read_scans(path) -> pd.DataFrame:
    d = pd.read_csv(path, sep="\t", dtype=str).fillna("")
    for c in ("scene", "capture", "sensor"):
        if c not in d.columns:
            raise ValueError(f"{path}: no column {c}")
    return d


def _flatten(prefix: str, d: dict | None, only=None) -> dict:
    out = {}
    for k, v in (d or {}).items():
        if only is not None and k not in only:
            continue
        if isinstance(v, (int, float, bool)) or v is None:
            out[f"{prefix}{k}"] = _num(v) if not isinstance(v, bool) else float(v)
        elif isinstance(v, str) and prefix.startswith("b"):
            out[f"{prefix}{k}"] = v
    return out


def cell_items(j: dict) -> tuple[list[dict], dict]:
    """(item rows, scene row) of one cell JSON (no error)."""
    g, info = j["gate"], j.get("scene_info") or {}
    ref = info.get("refine") or {}
    carve = info.get("carve_info") or {}
    srow = {"celltag": j["celltag"], "scene": j["scene"], "capture": j["capture"], "sensor": j["sensor"], "rung": j["rung"], "masks": j["masks"], "knob": j["knob"], "knob_hash": j["knob_hash"],
            "gate_used": bool(g.get("used")), "gate_why": g.get("why"), "sigma_mm": _num(g.get("sigma_mm")), "margin_mm": _num(g.get("margin_mm")), "has_run2": bool(j.get("has_run2")),
            "carve2_error": g.get("carve2_error"), "n_frames": info.get("frames"), "n_kept": info.get("n_kept"), "n_gt_items": info.get("n_gt_items"), "n_orphans": info.get("n_orphans"),
            "n_unmatched": info.get("n_unmatched"), "refine_mode": ref.get("mode"), "refine_gain_all": _num(ref.get("gain_all")), "refine_gain_obj": _num(ref.get("gain_obj")),
            "fingerprint_ok": info.get("fingerprint_ok"), "commit": j.get("commit"), "harness": j.get("harness"), "frozen_sha256": j.get("frozen_sha256"), "seconds": j.get("seconds"),
            "budget_error": (j.get("budget_scene") or {}).get("budget_error"), "reg_mode": (j.get("budget_scene") or {}).get("reg_mode"),
            "reg_icp_resid_mm": _num((j.get("budget_scene") or {}).get("reg_icp_resid_mm")), "reg_icp_t_mm": _num((j.get("budget_scene") or {}).get("reg_icp_t_mm"))}
    knobs = {f"k_{k}": v for k, v in (j.get("knobs") or {}).items()}
    rows = []
    for r in j["rows"]:
        d = {"celltag": j["celltag"], "set": j["set"], "scene": j["scene"], "capture": j["capture"], "sensor": j["sensor"], "rung": j["rung"], "masks": j["masks"], "knob": j["knob"],
             "knob_hash": j["knob_hash"], "split": j["split"], "item_id": int(r["item_id"]), "name": r.get("name"), "true_vol_ml": _num(r.get("true_vol_ml")), "n_gt": r.get("n_gt"),
             "scored": bool(r.get("scored")), "touch": _num(r.get("touch")), "v_stock": _num(r.get("v_stock")), "v_carve": _num(r.get("v_carve")), "v_plane": _num(r.get("v_plane")),
             "v_env": _num(r.get("v_env")), "v_final": _num(r.get("v_final")), "gate_used": srow["gate_used"], "gate_why": srow["gate_why"], "sigma_mm": srow["sigma_mm"],
             "margin_mm": srow["margin_mm"], "has_run2": srow["has_run2"], "n_frames": srow["n_frames"], "refine_mode": srow["refine_mode"], "refine_gain_all": srow["refine_gain_all"],
             "refine_gain_obj": srow["refine_gain_obj"], "gt_convexity": np.nan, **knobs}
        gids = r.get("gt_ids") or []
        conv = info.get("gt_convexity") or {}
        if gids and "error" not in conv and str(gids[0]) in conv:
            d["gt_convexity"] = _num(conv[str(gids[0])])
        d.update(_flatten("x_", r.get("x")))
        d.update(_flatten("x2_", r.get("x2"), only=("carve_raw_ml", "carve_model_ml", "hidden_ml", "carve_interface_cm2")))
        b = r.get("budget")
        d.update(_flatten("b_", b))
        b2 = r.get("budget_carve")
        d["b2_same"] = 0.0
        if b2 is None and b is not None and srow["gate_used"] and not srow["has_run2"]:
            b2, d["b2_same"] = b, 1.0                        # gate-on scan, no second run: the stock budget IS the carve budget
        d.update(_flatten("b2_", b2))
        rows.append(d)
    return rows, srow


def collect_cells(root, scans: pd.DataFrame | None = None, celltags=None, allow_test=None):
    """-> (items df, scenes df, report dict) over the celltag directories under root."""
    root = Path(root)
    fz = C.load_frozen(allow_test) if allow_test else None
    tags = list(celltags) if celltags else sorted(d.name for d in root.iterdir() if d.is_dir() and d.name not in SKIP_DIRS and any(d.glob("s*.json")))
    items, scenes = [], []
    rep: dict = {"celltags": {}, "n_error_cells": 0, "errors": {}, "forbidden": [], "test_rows_dropped": 0, "unjoined_scenes": []}
    for tag in tags:
        n_ok = n_err = 0
        for f in sorted((root / tag).glob("s*.json")):
            if C.forbidden_scene(f.stem):
                rep["forbidden"].append(f"{tag}/{f.stem}")
                continue
            j = json.loads(f.read_text())
            if "error" in j:
                n_err += 1
                rep["errors"][f"{tag}/{f.stem}"] = j["error"][:300]
                continue
            if j.get("split") == "TEST" and fz is None:
                rep["test_rows_dropped"] += len(j["rows"])
                continue
            rows, srow = cell_items(j)
            items += rows
            scenes.append(srow)
            n_ok += 1
        rep["celltags"][tag] = {"ok": n_ok, "error": n_err}
        rep["n_error_cells"] += n_err
    it = pd.DataFrame(items)
    sc = pd.DataFrame(scenes)
    if len(it) and scans is not None:
        keep = [c for c in ("scene", "capture", "sensor", "object", "category", "split") if c in scans.columns]
        s2 = scans[keep].rename(columns={"split": "scan_split"}).drop_duplicates(["scene", "capture", "sensor"])
        it = it.merge(s2, on=["scene", "capture", "sensor"], how="left")
        rep["unjoined_scenes"] = sorted(it.loc[it["category"].isna(), "scene"].unique().tolist()) if "category" in it.columns else []
        if "scan_split" in it.columns:
            bad = it[(it["scan_split"].notna()) & (it["scan_split"] != it["split"])]
            rep["split_mismatch_rows"] = int(len(bad))
    rep["n_items"] = int(len(it))
    rep["n_scored"] = int(it["scored"].sum()) if len(it) else 0
    return it, sc, rep


def verify(it: pd.DataFrame, tol: float = 1e-6) -> dict:
    """Structure checks: the budget closes (components sum to the item's signed error), a forced carve equals the stock volume on gate-on scans, scored rows have finite volumes."""
    out: dict = {"n_items": int(len(it))}
    if not len(it):
        return out
    cols = ["b_" + c for c in COMPONENTS if "b_" + c in it.columns]
    if cols and "b_total_ml" in it.columns:
        h = it[it["b_total_ml"].notna()]
        s = h[cols].fillna(0.0).sum(axis=1)
        resid = (s - h["b_total_ml"]).abs()
        out["budget_rows"] = int(len(h))
        out["budget_closure_max_abs_ml"] = float(resid.max()) if len(h) else 0.0
        out["budget_closure_bad"] = int((resid > tol).sum())
        if "b_check_sum" in h.columns:
            out["budget_check_sum_max_abs"] = float(h["b_check_sum"].abs().max())
        if "v_final" in h.columns:
            d = (h["b_v_final_ml"] - h["v_final"]).abs() if "b_v_final_ml" in h.columns else pd.Series(dtype=float)
            out["budget_vs_run_volume_max_abs_ml"] = float(d.max()) if len(d) else 0.0
    on = it[it["gate_used"].astype(bool) & it["has_run2"].astype(bool) & it["v_carve"].notna()]
    if len(on):
        r = ((on["v_carve"] / on["v_stock"]) - 1).abs()
        out["gate_on_forced_carve_vs_stock"] = {"n": int(len(on)), "max_rel": float(r.max()), "frac_le_1e-6": float((r <= 1e-6).mean())}
    sc = it[it["scored"].astype(bool)]
    out["scored_nonfinite_stock"] = int((~np.isfinite(sc["v_stock"])).sum())
    out["scored_missing_carve"] = int(sc["v_carve"].isna().sum())
    out["scored_missing_plane"] = int(sc["v_plane"].isna().sum())
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--celltags", default=None)
    ap.add_argument("--scans", type=Path, default=None)
    ap.add_argument("--lists", type=Path, default=None)
    ap.add_argument("--mark", default=None)
    ap.add_argument("--allow-test", type=Path, default=None)
    ap.add_argument("--out-prefix", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.mark:
        st = mark(a.root, a.lists, a.mark)
        print(json.dumps({k: (v if not isinstance(v, list) else len(v)) for k, v in st.items()}))
        return
    if a.out_prefix is None:
        ap.error("--out-prefix is required unless --mark is given")
    scans = read_scans(a.scans) if a.scans else None
    it, sc, rep = collect_cells(a.root, scans, a.celltags.split(",") if a.celltags else None, a.allow_test)
    rep["verify"] = verify(it)
    if a.lists:
        rep["missing_cells"] = cells_missing(a.lists, a.root)
    pre = str(a.out_prefix)
    it.to_csv(f"{pre}_items.csv", index=False)
    sc.to_csv(f"{pre}_scenes.csv", index=False)
    Path(f"{pre}_report.json").write_text(json.dumps(rep, indent=1, default=float))
    print(json.dumps({k: (v if k not in ("celltags", "errors", "missing_cells", "verify", "unjoined_scenes", "forbidden") else len(v)) for k, v in rep.items()}, default=float))


if __name__ == "__main__":
    main()
