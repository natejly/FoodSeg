"""MAIN/sizepolicy's C0 rows as the C0 condition of the size supplement (planner's correction to stage SZ-3, 2026-12-04; MAIN's docs/SIZE_POLICY.md sections 0.2 and 1.5 at commit da1d910c, `eval.szp_collect`).

Input: MAIN's items csv (`--szp-rows` of `eval.par_size_agg agg`; one row per item and cell, key (celltag, scene, item_id), 177 columns).  It is read only: nothing of it is copied, written or committed.  Only the columns of
`COLUMNS` are read (the food name, the family and every other column are never looked at, so no breakdown by either can come out of here); only aggregates (cell tables, paired differences, counts) leave this module.

Cells used (celltag = SET_CAPTURE_SENSOR): A_T0_ip and A_T2_ip = S285, the 285 spent sealed plates under the simulator's own poses (our C0 condition); D_T0_ip and D_T2_ip = D21, the 21 DEV plates; C_T2_ip = V95, capture
T2 only.  Every other celltag is ignored (A_T2_v3b: another sensor; C_R2_ip, C_R3_ip: repeat captures).  Volumes: the RAW columns `dual_v_stock` (stock gate), `dual_v_carve` (forced carve), `dual_v_plane` (plane
closing with the underside correction), the gate's path `dual_path_plane`, the truth `true_vol_ml`; their policies floor volumes at 1 mL and impute non-finite ones later, neither is done here.  Population: ours
(`par_dual_agg.eligible`: scored, exactly one GT owner, finite truth) and, for the tables of a cell, finite volumes in all three columns (`par_size_agg.policy_X`).  The `recipe` column of the file is empty: the recipe
stratum of a scene is OUR record (`pre/scenes_sz.tsv` of par_sz_pre for S285 and V95; the sidecars of our own cells for D21).  `geom_vol_ml` (the stock volume of their documentation) is only compared with `dual_v_stock`.

Products: (c) the C0 cells of MAIN's rows as `par_size_agg.cell_tables` per set, capture and view (v1, v2, all), to be read next to our RF and G cells; (b) the paired differences RF minus C0 and G minus C0 of the signed
error and of the APE of forced carve on the items both conditions hold (key (scene, item id); true volumes must agree to 1e-6 mL, a disagreement is left out and counted), per set, capture, view and size bin: the median of
the per-item differences and the difference of the two medians, each with a scene-clustered interval (`eval.lowring_agg.paired_delta`, 2000 resamples, seed 0).  Descriptive; no word is attached.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

from eval import lowring_agg as LA
from eval import par_dual_agg as PD
from eval import par_size_agg as SA

RUNG = SA.RUNG
TAGS = {"A_T0_ip": ("S285", "T0"), "A_T2_ip": ("S285", "T2"), "D_T0_ip": ("D21", "T0"), "D_T2_ip": ("D21", "T2"), "C_T2_ip": ("V95", "T2")}
SENSOR = "ip"
COLUMNS = ("celltag", "set", "capture", "sensor", "scene", "item_id", "scored", "n_gt", "true_vol_ml", "dual_v_stock", "dual_v_carve", "dual_v_plane", "dual_path_plane")   # the only columns that are read
DIAG_COLUMN = "geom_vol_ml"                                        # optional, only compared with dual_v_stock
CONDS = ("RF", "G")                                                # the conditions paired with C0
GT_TOL_ML = 1e-6                                                   # the truth of an item must be the same in both files
VOLUMES_TEXT = "raw volume columns dual_v_stock, dual_v_carve, dual_v_plane (no floor at 1 mL, no imputation), path column dual_path_plane, truth true_vol_ml"


def load_strata(pre_dir, rows_all: dict | None = None) -> tuple:
    """({(set, scene): "v1" | "v2"}, info): the stratum of every scene of S285 and V95 from `pre/scenes_sz.tsv` (par_sz_pre: columns set, scene, stratum), and for the sets it does not hold (D21) from the
    stratum our own cells record.  `info.conflicts` = scenes where a cell's sidecar says another stratum than the table (expected 0)."""
    strata: dict = {}
    info: dict = {"from_tsv": 0, "from_cells": 0, "conflicts": 0}
    p = Path(pre_dir) / "scenes_sz.tsv" if pre_dir else None
    if p is not None and p.is_file():
        with open(p, newline="") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                if r.get("stratum") in ("v1", "v2"):
                    strata[(r["set"], r["scene"])] = r["stratum"]
                    info["from_tsv"] += 1
    bad = set()
    for (s, _cap, _cond), rows in (rows_all or {}).items():
        for r in rows:
            v = r.get("recipe")
            if v not in ("v1", "v2"):
                continue
            k = (s, r["scene"])
            if k not in strata:
                strata[k] = v
                info["from_cells"] += 1
            elif strata[k] != v:
                bad.add(k)
    info["conflicts"] = len(bad)
    return strata, info


def _is_nan(x) -> bool:
    return x is None or (isinstance(x, float) and not math.isfinite(x))


def load_rows(path, strata: dict | None = None) -> tuple:
    """({(set, capture): {(scene, item id): canonical row}}, info): the eligible rows of the five cells of `TAGS` of MAIN's items csv, in the row form of `par_dual_agg.canon` (keys scene, id, gt, n_gt, scored, stock, carve,
    plane, path_plane, set, capture, cond = "C0main", recipe).  Only `COLUMNS` are read.  Rows of other celltags are ignored and counted; a row whose celltag, set, capture and sensor disagree is left out and counted;
    a duplicate key keeps the first row; `info` also holds the largest difference between `geom_vol_ml` and `dual_v_stock` (the stock volume of their documentation against the column used here)."""
    strata = strata or {}
    rows: dict = {k: {} for k in TAGS.values()}
    info: dict = {"file": Path(path).name, "sha256": SA.file_sha256(path), "columns_read": list(COLUMNS), "n_file_rows": 0, "n_other_celltags": 0, "n_celltag_mismatch": 0, "n_bad_rows": 0, "n_duplicate_keys": 0,
                  "n_not_eligible": 0, "n_unknown_stratum": 0, "n_stock_vs_geom_compared": 0, "max_abs_stock_vs_geom_ml": None, "per_cell": {}}
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        missing = [c for c in COLUMNS if c not in (rd.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: the columns {missing} are missing")
        diag = DIAG_COLUMN in (rd.fieldnames or [])
        for r in rd:
            info["n_file_rows"] += 1
            tag = r["celltag"]
            if tag not in TAGS:
                info["n_other_celltags"] += 1
                continue
            s, cap = TAGS[tag]
            if r["capture"] != cap or r["sensor"] != SENSOR or tag != f"{r['set']}_{r['capture']}_{r['sensor']}":
                info["n_celltag_mismatch"] += 1
                continue
            sel = {c: r[c] for c in COLUMNS}                       # nothing else of the row is looked at
            try:
                c = PD.canon(sel)
            except (KeyError, ValueError, TypeError):
                info["n_bad_rows"] += 1
                continue
            if not PD.eligible(c):
                info["n_not_eligible"] += 1
                continue
            k = (c["scene"], c["id"])
            if k in rows[(s, cap)]:
                info["n_duplicate_keys"] += 1
                continue
            c.update(set=s, capture=cap, cond="C0main", recipe=strata.get((s, c["scene"])))
            if c["recipe"] is None:
                info["n_unknown_stratum"] += 1
            rows[(s, cap)][k] = c
            if diag:
                try:
                    g = float(r[DIAG_COLUMN])
                except (TypeError, ValueError):
                    g = float("nan")
                if math.isfinite(g) and math.isfinite(c["stock"]):
                    info["n_stock_vs_geom_compared"] += 1
                    d = abs(g - c["stock"])
                    info["max_abs_stock_vs_geom_ml"] = d if info["max_abs_stock_vs_geom_ml"] is None else max(info["max_abs_stock_vs_geom_ml"], d)
    for (s, cap), by in rows.items():
        info["per_cell"][f"{s}_{cap}"] = {"celltag": next(t for t, v in TAGS.items() if v == (s, cap)), "n_items": len(by), "n_scenes": len({k[0] for k in by})}
    return rows, info


def paired(ours: dict, c0_rows: list, boot: int = SA.BOOT) -> dict:
    """{cond: {"n_items_ours", "n_items_c0", "n_both", "n_gt_mismatch", "bins": {label | "all": {"n", "n_scenes", "signed": {...}, "ape": {...}}}}} of RF minus C0 and G minus C0 (`ours` = {cond: rows}) on the items
    both hold, forced-carve column: per statistic `arm` and `base` (the two medians), `delta` (difference of the medians) and `item_median` (median of the per-item differences), each (point, lo, hi)."""
    Xc: dict = {c: SA.policy_X(rows)[0]["carve"] for c, rows in ours.items()}
    Xc["C0"] = SA.policy_X(c0_rows)[0]["carve"]
    out: dict = {}
    for c in ours:
        both = sorted(k for k in Xc[c][RUNG] if k in Xc["C0"][RUNG])
        bad = {k for k in both if abs(Xc[c][RUNG][k]["gt_ml"] - Xc["C0"][RUNG][k]["gt_ml"]) > GT_TOL_ML}
        keys = [k for k in both if k not in bad]
        rec: dict = {"n_items_ours": len(Xc[c][RUNG]), "n_items_c0": len(Xc["C0"][RUNG]), "n_both": len(both), "n_gt_mismatch": len(bad), "bins": {}}
        for lab in SA.SIZE_LABELS + ("all",):
            ks = [k for k in keys if lab == "all" or SA.bin_label(Xc[c][RUNG][k]["gt_ml"]) == lab]
            if not ks:
                rec["bins"][lab] = {"n": 0}
                continue
            sc = {k[0] for k in ks}
            b: dict = {"n": len(ks), "n_scenes": len(sc)}
            for name, fn in (("signed", LA.signed), ("ape", LA.ape)):
                pd_ = LA.paired_delta(Xc, c, RUNG, "C0", sc, fn, keys=ks, n=boot)
                b[name] = {"arm": SA._trip(pd_["arm"]), "base": SA._trip(pd_["base"]), "delta": SA._trip(pd_["delta"]), "item_median": SA._trip(pd_["item_median_delta"])}
            rec["bins"][lab] = b
        out[c] = rec
    return out


def build(path, rows_all: dict, strata: dict, boot: int = SA.BOOT, sets=None) -> dict:
    """The C0 cells of MAIN's rows and the paired tables against our RF and G cells (`rows_all` = {(set, capture, cond): rows} of `par_size_agg.build_tables`; `sets` = the sets asked for, default every set of
    `TAGS`).  -> {"source", "cells": {set: {capture: {view: cell tables}}}, "paired": {set: {capture: {view: paired(...)}}}}."""
    mrows, info = load_rows(path, strata)
    res: dict = {"source": {**info, "volumes": VOLUMES_TEXT, "tags": {t: list(v) for t, v in TAGS.items()}, "ignored": "A_T2_v3b (another sensor), C_R2_ip and C_R3_ip (repeat captures), every other celltag",
                            "stratum": "our record (pre/scenes_sz.tsv; for D21 the sidecars): the recipe column of the file is empty"}, "cells": {}, "paired": {}}
    for (s, cap), by in mrows.items():
        rows = list(by.values())
        if not rows or (sets is not None and s not in sets):
            continue
        for v, (r, _) in SA.split_views(rows, []).items():
            res["cells"].setdefault(s, {}).setdefault(cap, {})[v] = SA.cell_tables(r, [], boot)
            ours: dict = {}
            for c in CONDS:
                xs = [x for x in rows_all.get((s, cap, c), []) if v == "all" or x.get("recipe") == v]
                if xs and (v != "all" or {"v1", "v2"} <= {x.get("recipe") for x in xs}):         # RF has v1 scenes only: no "all" view for it
                    ours[c] = xs
            if ours:
                res["paired"].setdefault(s, {}).setdefault(cap, {})[v] = paired(ours, r, boot)
    return res


# ------------------------------------------------------------------------------------------------------------- report
def _bin_rows(ct: dict) -> list:
    out = []
    for lab in SA.SIZE_LABELS + ("all",):
        b = ct["all"] if lab == "all" else ct["bins"][lab]
        if not b.get("n"):
            out.append(f"| {lab} | 0 | | | | | | |")
            continue
        pc = b.get("plane_minus_carve") or {}
        out.append(f"| {lab} | {b['n']} / {b['n_scenes']} | {SA._cell_line(b, 'stock')} | {SA._cell_line(b, 'carve')} | {SA._cell_line(b, 'plane')} | {SA._f(pc.get('item_median_delta')) if pc.get('n') else 'n/a'} | "
                   f"{SA._f(pc.get('delta_ape')) if pc.get('n') else 'n/a'} | {SA._pct((b.get('share_carve') or {}).get('share'))} |")
    return out


def render(c0m: dict) -> list:
    """The report lines: the C0 cells of MAIN's rows (same table as every other cell, to be read next to our RF and G cells) and the paired tables RF minus C0 and G minus C0."""
    src = c0m["source"]
    L = ["## C0 cells from MAIN's rows (sizepolicy items csv), per capture and recipe stratum", "",
         f"Source: `{src['file']}` (sha256 {src['sha256']}), read only, no row of it is copied; celltags " + ", ".join(f"{t} = {v[0]} {v[1]}" for t, v in src["tags"].items()) + f"; ignored: {src['ignored']}.  "
         f"Columns read: {', '.join(src['columns_read'])}; {src['volumes']}.  The recipe stratum is {src['stratum']}.  Rows in the file {src['n_file_rows']}, of other celltags {src['n_other_celltags']}, "
         f"not eligible {src['n_not_eligible']}, duplicate keys {src['n_duplicate_keys']}, celltag mismatches {src['n_celltag_mismatch']}, bad rows {src['n_bad_rows']}, without a stratum {src['n_unknown_stratum']}; "
         f"largest |geom_vol_ml - dual_v_stock| {('%.3g' % src['max_abs_stock_vs_geom_ml']) if src.get('max_abs_stock_vs_geom_ml') is not None else 'n/a'} mL over {src['n_stock_vs_geom_compared']} rows.  "
         "Cells per set: " + "; ".join(f"{k}: {v['n_items']} items in {v['n_scenes']} scenes" for k, v in src["per_cell"].items()) + ".", ""]
    for s, by_cap in c0m["cells"].items():
        for cap, by_view in by_cap.items():
            for v, ct in by_view.items():
                it = ct["items"]
                L += [f"### {s} {cap} {SA.cond_label('C0', v)} [MAIN rows], {SA.VIEW_NAME[v]}: {ct['all'].get('n', 0)} items in {ct['all'].get('n_scenes', 0)} scenes" +
                      (f" (left out: {it['not_eligible']} not scored / not a single owner, {it['nan_volume']} with a non-finite volume)" if it["not_eligible"] or it["nan_volume"] else ""), "",
                      "| size bin (true volume) | items / scenes | median signed % / APE %: stock gate | forced carve | plane closing | D = median per-item APE(plane) - APE(carve) [CI] | difference of medians [CI] | gate sends to carve |",
                      "|---|---|---|---|---|---|---|---|"] + _bin_rows(ct)
                sl = ct["slope"]
                L += ["", f"Slope of log |error in mL| on log true volume, forced carve: {SA._f(sl.get('slope'), 2)} ({sl.get('n', 0)} items, {sl.get('n_zero_error', 0)} with a zero error left out).", ""]
    if c0m.get("paired"):
        L += ["## RF minus C0 and G minus C0 on the items both hold (C0 from MAIN's rows), forced carve, points of percent", "",
              "Per item: the signed error (or the APE) of forced carve under the condition minus the same under C0 (the scan's own poses); `median of differences` is the median of those per-item differences, `difference of "
              "medians` the median under the condition minus the median under C0 on the same items; intervals are scene-clustered (2000 resamples, seed 0); descriptive, no word.  C0 is the stock law on the v1 scenes "
              "and the recipe-v2 law on the v2 scenes.", "",
              "| set | capture | scenes | contrast | statistic | " + " | ".join(SA.SIZE_LABELS + ("all",)) + " |", "|---|---|---|---|---|" + "---|" * (len(SA.SIZE_LABELS) + 1)]
        for s, by_cap in c0m["paired"].items():
            for cap, by_view in by_cap.items():
                for v, by_cond in by_view.items():
                    for c, rec in by_cond.items():
                        for stat, sname in (("signed", "signed error"), ("ape", "APE")):
                            for key, kname in (("item_median", "median of differences"), ("delta", "difference of medians")):
                                cells = []
                                for lab in SA.SIZE_LABELS + ("all",):
                                    b = rec["bins"].get(lab, {})
                                    cells.append(f"{SA._f(b[stat][key])} (n {b['n']})" if b.get("n") else "n/a")
                                L.append(f"| {s} | {cap} | {SA.VIEW_NAME[v]} | {c} - {SA.cond_label('C0', v)} | {sname}: {kname} | " + " | ".join(cells) + " |")
        L += ["", "Items of the two files that could not be paired: " + "; ".join(f"{s} {cap} {SA.VIEW_NAME[v]} {c}: {rec['n_both']} in both, {rec['n_items_ours'] - rec['n_both']} only ours, {rec['n_items_c0'] - rec['n_both']} only C0, "
                                                                                    f"{rec['n_gt_mismatch']} with another true volume" for s, by_cap in c0m["paired"].items() for cap, by_view in by_cap.items()
                                                                                    for v, by_cond in by_view.items() for c, rec in by_cond.items()) + ".", ""]
    return L
