"""voldial_identity: the identity gate of the harness and the knob-direction sanity print (docs/VOL_DIAL.md section 0.8).  numpy / pandas only.

    python -m eval.voldial_identity szp     --items ITEMS.csv --published ACD_items.csv [--out FILE]      stock cells vs MAIN/sizepolicy's rows (geom_vol_ml, dual_v_carve, dual_v_plane, gate path, true volume)
    python -m eval.voldial_identity lowring --items ITEMS.csv --published results/lowring/dev/items.csv [--out FILE]   rungs B / P / NP volumes and the budget components (mL) vs the lowring dev rows
    python -m eval.voldial_identity frozen  --items ITEMS.csv --published results/frozen/dev/rows_items.csv [--arms T0=BASE,T2=CAP] [--out FILE]   SAM-source cells (saved chain masks, masks "samdir") vs the frozen arms' published V_hat
    python -m eval.voldial_identity replay  --items ITEMS.csv --published DIR [--out FILE]   SAM-replay cells (masks "sam", rung B, stock) vs the published run JSONs <DIR>/<scene>.json of eval.volseg_run (items[].id, volume_ml)
    python -m eval.voldial_identity real    --runs DIR --cells results/corrfit_real/real_cells.csv [--knob stock] [--out FILE]   the four real cells vs the committed cells
    python -m eval.voldial_identity directions --items ITEMS.csv [--stock stock] [--out FILE]              sanity print: does each knob move the volume in the expected direction (nothing tabulated or tuned on it)

ITEMS.csv = the output of eval.voldial_collect.  PASS = every published item present and within 1e-6 mL (and the same gate path / true volume); PASS_DRIFT = within 0.1 % relative; anything else = STOP.
Joins: szp: (set, capture, sensor, scene, item_id) with the set letter of the published celltag (A / C / D) = the `set` of the harness cell; lowring: (capture = the arm, rung, scene, item id).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

TOL_ML = 1e-6
DRIFT_REL = 1e-3
COMPONENTS = ("support", "top", "side", "bottom_vis", "hidden", "neighbour", "far", "deep", "shell", "hidden_model")


def verdict(max_abs: float, max_rel: float, n_missing: int, n_mismatch: int) -> str:
    if n_missing or n_mismatch:
        return "STOP"
    if max_abs <= TOL_ML:
        return "PASS"
    return "PASS_DRIFT" if max_rel <= DRIFT_REL else "STOP"


def dedupe(it: pd.DataFrame, key: list[str], cols=("v_stock", "v_carve", "v_plane")) -> tuple[pd.DataFrame, dict]:
    """The same cell run twice (two batches, two workers) must give the same rows: the largest difference inside duplicate groups is reported (a free reproducibility check), then one row per key is kept."""
    d = it.duplicated(key, keep=False)
    info = {"duplicate_rows": int(d.sum()), "duplicate_max_abs_ml": 0.0}
    if d.any():
        g = it[d].groupby(key)
        for c in cols:
            if c in it.columns:
                spread = (g[c].max() - g[c].min()).dropna()
                if len(spread):
                    info["duplicate_max_abs_ml"] = max(info["duplicate_max_abs_ml"], float(spread.max()))
    return it.drop_duplicates(key, keep="first"), info


def _cmp(a: pd.Series, b: pd.Series) -> tuple[float, float, int]:
    """(max abs, max rel, n where exactly one side is NaN) of two aligned series; both NaN = equal."""
    a, b = a.astype(float), b.astype(float)
    nan_mismatch = int((a.isna() ^ b.isna()).sum())
    ok = a.notna() & b.notna()
    d = (a[ok] - b[ok]).abs()
    rel = d / b[ok].abs().clip(lower=1e-12)
    return (float(d.max()) if len(d) else 0.0, float(rel.max()) if len(rel) else 0.0, nan_mismatch)


def gate_szp(items: pd.DataFrame, pub: pd.DataFrame) -> dict:
    """Stock cells (rung B, GT masks) of the harness against the published rows of MAIN/sizepolicy."""
    it = items[(items["rung"] == "B") & (items["masks"] == "gt") & (items["knob"] == "stock")].copy()
    pub = pub.copy()
    pub["set"] = pub["celltag"].str.split("_").str[0]
    pub = pub.rename(columns={"item_id": "item_id"})
    key = ["set", "capture", "sensor", "scene", "item_id"]
    it["item_id"] = it["item_id"].astype(int)
    pub["item_id"] = pub["item_id"].astype(int)
    it, dup = dedupe(it, key)
    scenes = it[["set", "capture", "sensor", "scene"]].drop_duplicates()
    pub = pub.merge(scenes, on=["set", "capture", "sensor", "scene"], how="inner")      # only the published rows of the scenes the harness ran
    m = pub.merge(it, on=key, how="outer", suffixes=("_pub", "_new"), indicator=True)
    missing = m[m["_merge"] == "left_only"]
    extra = m[m["_merge"] == "right_only"]
    both = m[m["_merge"] == "both"]
    res: dict = {"gate": "szp", **dup, "scenes": int(len(scenes)), "items_published": int(len(pub)), "items_compared": int(len(both)), "missing_in_harness": int(len(missing)), "extra_in_harness": int(len(extra))}
    worst_abs = worst_rel = 0.0
    nan_mm = 0
    per = {}
    for name, new, old in (("stock", "v_stock", "geom_vol_ml"), ("carve", "v_carve", "dual_v_carve"), ("plane", "v_plane", "dual_v_plane"), ("true", "true_vol_ml_new", "true_vol_ml_pub")):
        a, r, nn = _cmp(both[new], both[old])
        per[name] = {"max_abs_ml": a, "max_rel": r, "nan_mismatch": nn}
        worst_abs, worst_rel, nan_mm = max(worst_abs, a), max(worst_rel, r), nan_mm + nn
    res["per_volume"] = per
    path_new = (~both["gate_used_new" if "gate_used_new" in both.columns else "gate_used"].astype(bool)).astype(int)
    res["gate_path_mismatch"] = int((path_new != both["dual_path_plane"].astype(int)).sum())
    res["refine_mode_mismatch"] = int((both["refine_mode_new"].astype(str) != both["refine_mode_pub"].astype(str)).sum()) if "refine_mode_new" in both.columns and "refine_mode_pub" in both.columns else None
    res["max_abs_ml"], res["max_rel"] = worst_abs, worst_rel
    res["status"] = verdict(worst_abs, worst_rel, int(len(missing)) + nan_mm, res["gate_path_mismatch"] + (1 if dup["duplicate_max_abs_ml"] > TOL_ML else 0))
    return res


def gate_lowring(items: pd.DataFrame, pub: pd.DataFrame, rungs=("B", "P", "NP")) -> dict:
    """Harness rows (GT masks, stock knobs, budget on) against results/lowring/dev/items.csv: V = gt_ml + total_ml, the path, and every component in % of the true volume."""
    it = items[(items["masks"] == "gt") & (items["knob"] == "stock") & (items["rung"].isin(rungs)) & items["b_total_ml"].notna()].copy()
    pub = pub.rename(columns={"arm": "capture", "id": "item_id"}).copy()
    pub["V_pub"] = pub["gt_ml"] + pub["total_ml"]
    it["item_id"] = it["item_id"].astype(int)
    pub["item_id"] = pub["item_id"].astype(int)
    key = ["capture", "rung", "scene", "item_id"]
    it, dup = dedupe(it, key)
    scenes = it[["capture", "rung", "scene"]].drop_duplicates()
    pub = pub.merge(scenes, on=["capture", "rung", "scene"], how="inner")
    m = pub.merge(it, on=key, how="outer", suffixes=("_pub", "_new"), indicator=True)
    missing, both = m[m["_merge"] == "left_only"], m[m["_merge"] == "both"]
    res: dict = {"gate": "lowring", **dup, "scenes": int(len(scenes)), "items_published": int(len(pub)), "items_compared": int(len(both)), "missing_in_harness": int(len(missing)), "extra_in_harness": int((m["_merge"] == "right_only").sum())}
    a, r, nn = _cmp(both["v_stock"], both["V_pub"])
    res["volume"] = {"max_abs_ml": a, "max_rel": r, "nan_mismatch": nn}
    comp = {}
    worst_c = 0.0
    for c in COMPONENTS:                                                             # the published components are in mL (not %): compared in mL
        if c not in both.columns or f"b_{c}" not in both.columns:
            continue
        d = (both[f"b_{c}"].astype(float) - both[c].astype(float)).abs()
        comp[c] = float(d.max()) if len(d) else 0.0
        worst_c = max(worst_c, comp[c])
    res["component_max_abs_ml"] = comp
    res["component_worst_ml"] = worst_c
    res["path_mismatch"] = int((both["b_path"].astype(str) != both["path"].astype(str)).sum()) if "b_path" in both.columns and "path" in both.columns else None
    res["by_rung"] = {rg: int((both["rung"] == rg).sum()) for rg in rungs}
    st = verdict(a, r, int(len(missing)) + nn, (res["path_mismatch"] or 0) + (1 if dup["duplicate_max_abs_ml"] > TOL_ML else 0))
    if st in ("PASS", "PASS_DRIFT") and worst_c > TOL_ML:
        st = "PASS_DRIFT" if worst_c <= 1e-3 else "STOP"                            # components: 1e-6 mL PASS, 1e-3 mL drift, else STOP
    res["status"] = st
    res["component_note"] = "components compared in mL (the published table holds mL); tolerance 1e-6 (PASS), 1e-3 (PASS_DRIFT)"
    return res


def gate_frozen(items: pd.DataFrame, pub: pd.DataFrame, arms: dict | None = None) -> dict:
    """The SAM-source cells (masks 'samdir': the saved masks of the frozen arms' automatic runs given to run_meal with the automatic pose-refinement order emulated, stock knobs, rung B) against the published V_hat of the
    arm that made those masks (T0 <- BASE, T2 <- CAP of results/frozen/dev/rows_items.csv), matched by (scene, pipeline item id = row_item)."""
    arms = arms or {"T0": "BASE", "T2": "CAP"}
    it = items[(items["masks"] == "samdir") & (items["knob"] == "stock") & (items["rung"] == "B")].copy()
    it["item_id"] = it["item_id"].astype(int)
    key = ["capture", "scene", "item_id"]
    it, dup = dedupe(it, key)
    pub = pub[pub["found"] == 1].copy()
    pub["capture"] = pub["arm"].map({v: k for k, v in arms.items()})
    pub = pub[pub["capture"].notna()].rename(columns={"row_item": "item_id"})
    pub["item_id"] = pub["item_id"].astype(int)
    scenes = it[["capture", "scene"]].drop_duplicates()
    pub = pub.merge(scenes, on=["capture", "scene"], how="inner")
    m = pub.merge(it, on=key, how="outer", suffixes=("_pub", "_new"), indicator=True)
    missing, both = m[m["_merge"] == "left_only"], m[m["_merge"] == "both"]
    a, r, nn = _cmp(both["v_stock"], both["V_hat"])
    res = {"gate": "frozen", **dup, "scenes": int(len(scenes)), "items_published": int(len(pub)), "items_compared": int(len(both)), "missing_in_harness": int(len(missing)),
           "extra_in_harness": int((m["_merge"] == "right_only").sum()), "stock": {"max_abs_ml": a, "max_rel": r, "nan_mismatch": nn}, "arms": arms}
    res["max_abs_ml"], res["max_rel"] = a, r
    res["status"] = verdict(a, r, int(len(missing)) + nn, 1 if dup["duplicate_max_abs_ml"] > TOL_ML else 0)
    return res


def gate_replay(items: pd.DataFrame, pub_dir: Path) -> dict:
    """The SAM-replay entry (masks 'sam', rung B, stock knobs) against published eval.volseg_run run files (`<dir>/<scene>.json`: items[].id and volume_ml, or volume_pipeline_ml where a correction replaced it), per pipeline item id;
    every item present on one side must be present on the other."""
    it = items[(items["masks"] == "sam") & (items["knob"] == "stock") & (items["rung"] == "B")].copy()
    it["item_id"] = it["item_id"].astype(int)
    it, dup = dedupe(it, ["scene", "item_id"])
    res: dict = {"gate": "replay", **dup, "scenes": int(it["scene"].nunique()), "items_harness": int(len(it)), "items_compared": 0, "missing_in_harness": 0, "missing_in_published": 0, "missing_files": []}
    worst = rel = 0.0
    for scene, g in it.groupby("scene"):
        f = Path(pub_dir) / f"{scene}.json"
        if not f.exists():
            res["missing_files"].append(scene)
            continue
        j = json.loads(f.read_text())
        pubv = {int(x["id"]): float(x["volume_pipeline_ml"] if x.get("volume_pipeline_ml") is not None else x["volume_ml"]) for x in j.get("items", [])}
        mine = dict(zip(g["item_id"], g["v_stock"]))
        res["missing_in_harness"] += len(set(pubv) - set(mine))
        res["missing_in_published"] += len(set(mine) - set(pubv))
        for i in set(mine) & set(pubv):
            res["items_compared"] += 1
            d = abs(float(mine[i]) - pubv[i])
            worst, rel = max(worst, d), max(rel, d / max(abs(pubv[i]), 1e-12))
    res["max_abs_ml"], res["max_rel"] = worst, rel
    res["status"] = verdict(worst, rel, res["missing_in_harness"] + res["missing_in_published"] + len(res["missing_files"]), 1 if dup["duplicate_max_abs_ml"] > TOL_ML else 0)
    return res


def gate_real(runs: Path, cells_csv: Path, knob: str = "stock") -> dict:
    """The auto / carve runs of the four real cells (eval.voldial_run real) against the committed cells: stock, forced carve and plane volumes."""
    pub = {(r["scan"], r["item"]): r for r in pd.read_csv(cells_csv).astype({"n": str}).query("n == 'all'").to_dict("records")}
    out: dict = {"gate": "real", "cells": 0, "max_abs_ml": 0.0, "bad": [], "missing": []}
    for (scan, item), r in pub.items():
        got = {}
        for mode in ("auto", "carve"):
            fs = sorted(Path(runs).glob(f"{scan}*__nall_p0_{mode}__{knob}.json"))                 # the run files are named <scan dir name>__..., the committed cells carry the short scan id
            if not fs:
                out["missing"].append(f"{scan} {mode}")
                continue
            j = json.loads(fs[0].read_text())
            if "error" in j:
                out["missing"].append(f"{scan} {mode}: {j['error'][:80]}")
                continue
            got[mode] = {i["name"]: i for i in j["items"]}
        if "auto" not in got or "carve" not in got or item not in got["auto"] or item not in got["carve"]:
            continue
        pairs = {"stock_ml": got["auto"][item]["volume_ml"], "carve_ml": got["carve"][item]["volume_ml"], "plane_ml": got["auto"][item]["volume_plane_ml"]}
        out["cells"] += 1
        for k, v in pairs.items():
            d = abs(float(v) - float(r[k]))
            out["max_abs_ml"] = max(out["max_abs_ml"], d)
            if d > TOL_ML:
                out["bad"].append(f"{scan} {item} {k}: now {float(v):.9f} committed {float(r[k]):.9f}")
    out["status"] = "PASS" if out["cells"] == len(pub) and not out["bad"] and not out["missing"] else "STOP"
    return out


def repro(a: pd.DataFrame, b: pd.DataFrame, key=("celltag", "scene", "item_id", "knob"), cols=("v_stock", "v_carve", "v_plane", "v_env", "v_final", "b_total_ml")) -> dict:
    """Bit-reproducibility of the same cells run twice (two batches, two workers): rows are matched by `key`, every volume column and the budget total must agree to TOL_ML (1e-6 mL); a row on one side only, or a value
    that is NaN on one side only, is a STOP.  PASS only (a drift is not accepted here: the same code on the same scan must give the same number)."""
    key = list(key)
    for name, t in (("A", a), ("B", b)):
        if t.duplicated(key).any():
            raise ValueError(f"side {name} has duplicate rows for the key {key}: collect each run separately")
    m = a.merge(b, on=key, how="outer", suffixes=("_a", "_b"), indicator=True)
    both = m[m["_merge"] == "both"]
    n_missing = int((m["_merge"] != "both").sum())
    res: dict = {"n_a": int(len(a)), "n_b": int(len(b)), "n_matched": int(len(both)), "n_missing": n_missing, "columns": {}}
    max_abs, nan_mismatch = 0.0, 0
    for c in cols:
        if f"{c}_a" in both.columns and f"{c}_b" in both.columns:
            ma, mr, nm = _cmp(both[f"{c}_a"], both[f"{c}_b"])
            res["columns"][c] = {"max_abs": ma, "max_rel": mr, "nan_mismatch": nm}
            max_abs, nan_mismatch = max(max_abs, ma), nan_mismatch + nm
    res["max_abs_ml"], res["nan_mismatch"] = max_abs, nan_mismatch
    res["status"] = "PASS" if (len(both) and not n_missing and not nan_mismatch and max_abs <= TOL_ML) else "STOP"
    return res


def directions(items: pd.DataFrame, stock: str = "stock") -> dict:
    """Sanity print: for every knob set present next to the stock rows of the same cells, the median signed change of the stock-gate volume and of the raw carved volume, and whether it has the expected sign.
    Exact check for the hidden scale: V(s) - V(1) = -(s - 1) x hidden_ml(stock) = (s - 1) x hidden_model(stock) item by item on the carve-path scans (up to the 0.5 x carved clip)."""
    it = items[(items["masks"] == "gt") & (items["rung"] == "B")].copy()
    key = ["set", "capture", "sensor", "scene", "item_id"]
    base = it[it["knob"] == stock].set_index(key)
    out: dict = {}
    for knob, g in it[it["knob"] != stock].groupby("knob"):
        g = g.set_index(key)
        idx = g.index.intersection(base.index)
        if not len(idx):
            continue
        a, b = g.loc[idx], base.loc[idx]
        dv = (a["v_stock"] - b["v_stock"]).astype(float)
        row = {"n": int(len(idx)), "median_dV_ml": float(dv.median()), "median_dV_pct": float((dv / b["true_vol_ml"]).median() * 100), "frac_up": float((dv > 1e-9).mean()), "frac_down": float((dv < -1e-9).mean())}
        if "v_carve" in a.columns:                                                           # the forced-carve volume exists for plane-path scans too: the carve knobs act on it everywhere
            dc = (a["v_carve"] - b["v_carve"]).astype(float).dropna()
            row["carve_volume"] = {"n": int(len(dc)), "median_dV_ml": float(dc.median()) if len(dc) else None, "frac_up": float((dc > 1e-9).mean()) if len(dc) else None, "frac_down": float((dc < -1e-9).mean()) if len(dc) else None}
        if "b_carve_raw_ml" in a.columns and b["gate_used"].astype(bool).any():
            gi = idx.intersection(b[b["gate_used"].astype(bool)].index)               # carve-path scans only (on a plane-path scan the 'raw' volume is the cap prism)
            dr = (a.loc[gi, "b_carve_raw_ml"] - b.loc[gi, "b_carve_raw_ml"]).astype(float)
            row["median_d_carve_raw_ml"] = float(dr.median())
            row["frac_raw_up"], row["frac_raw_down"] = float((dr > 1e-9).mean()), float((dr < -1e-9).mean())
        k = {c: float(a[c].iloc[0]) for c in a.columns if c.startswith("k_") and c != "k_refine_order"}
        row["knobs"] = {**k, "k_refine_order": str(a["k_refine_order"].iloc[0]) if "k_refine_order" in a.columns else None}
        s = row["knobs"].get("k_hidden_scale")
        if s is not None and s != 1.0 and "b_hidden_model" in b.columns:
            carve = b[b["gate_used"].astype(bool)]
            ci = idx.intersection(carve.index)
            if len(ci):
                pred = (s - 1.0) * b.loc[ci, "b_hidden_model"].astype(float)          # hidden_model = -hidden_ml: V(s) - V(1) = -(s - 1) hidden_ml = (s - 1) hidden_model
                got = (g.loc[ci, "v_stock"] - b.loc[ci, "v_stock"]).astype(float)
                row["hidden_exact_max_abs_ml"] = float((got - pred).abs().max())
        exp = {}
        if row["knobs"].get("k_margin_k", 1.0) < 1.0 and row["knobs"].get("k_vote_frac", 0.05) == 0.05:
            exp["carve_raw"] = "down (smaller margin carves more)"
        if row["knobs"].get("k_vote_frac", 0.05) > 0.05 and row["knobs"].get("k_margin_k", 1.0) == 1.0:
            exp["carve_raw"] = "up (more votes needed, fewer voxels removed)"
        if s is not None and s < 1.0:
            exp["volume"] = "up (less subtracted)"
        if s is not None and s > 1.0:
            exp["volume"] = "down (more subtracted)"
        row["expected"] = exp
        out[knob] = row
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("szp", "lowring", "frozen"):
        p = sp.add_parser(name)
        p.add_argument("--items", type=Path, required=True)
        p.add_argument("--published", type=Path, required=True)
        p.add_argument("--out", type=Path, default=None)
        if name == "frozen":
            p.add_argument("--arms", default="T0=BASE,T2=CAP", help="capture=arm pairs: the frozen arm whose saved masks the cells of that capture use")
    rp = sp.add_parser("replay")
    rp.add_argument("--items", type=Path, required=True)
    rp.add_argument("--published", type=Path, required=True)
    rp.add_argument("--out", type=Path, default=None)
    r = sp.add_parser("real")
    r.add_argument("--runs", type=Path, required=True)
    r.add_argument("--cells", type=Path, required=True)
    r.add_argument("--knob", default="stock")
    r.add_argument("--out", type=Path, default=None)
    q = sp.add_parser("repro")
    q.add_argument("--a", type=Path, required=True, help="items CSV of the first run of the cells (eval.voldial_collect)")
    q.add_argument("--b", type=Path, required=True, help="items CSV of the second run of the same cells (a different output root)")
    q.add_argument("--out", type=Path, default=None)
    d = sp.add_parser("directions")
    d.add_argument("--items", type=Path, required=True)
    d.add_argument("--stock", default="stock")
    d.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "szp":
        res = gate_szp(pd.read_csv(a.items, low_memory=False), pd.read_csv(a.published, low_memory=False))
    elif a.cmd == "lowring":
        res = gate_lowring(pd.read_csv(a.items, low_memory=False), pd.read_csv(a.published, low_memory=False))
    elif a.cmd == "replay":
        res = gate_replay(pd.read_csv(a.items, low_memory=False), a.published)
    elif a.cmd == "frozen":
        res = gate_frozen(pd.read_csv(a.items, low_memory=False), pd.read_csv(a.published, low_memory=False), dict(x.split("=") for x in a.arms.split(",")))
    elif a.cmd == "real":
        res = gate_real(a.runs, a.cells, a.knob)
    elif a.cmd == "repro":
        res = repro(pd.read_csv(a.a, low_memory=False), pd.read_csv(a.b, low_memory=False))
    else:
        res = directions(pd.read_csv(a.items, low_memory=False), a.stock)
    txt = json.dumps(res, indent=1, default=float)
    print(txt)
    if a.out:
        a.out.write_text(txt)
    if a.cmd != "directions":
        raise SystemExit(0 if res["status"] in ("PASS", "PASS_DRIFT") else 1)


if __name__ == "__main__":
    main()
