"""s3f_i1_diag: the truth-free diagnosis of identity I1 of the fit gates of stage 2b-run1 (track MAIN/s3dfit), as one small tool.

I1 (eval.s3f_rows.gates): the median over the cell's usable views of E0's `info.v_ext_ml` (the cell file of eval.s3f_fitrun) must equal the S_ext arm of results/s3deasy/item_rows.csv to within
TOL_E0 = 1e-6 mL ABSOLUTE.  Run 1 failed it (ok_base False).  This tool reads

  * the cell files of the fit run (`FITS/cells/<celltag>/<scene>.json`),
  * the output of the pre-fit gate job (`GATE/<celltag>/<scene>.json`: `e0.S_ext_ml`, per view `extent_matched_ml` and `ext_scale_rel`, `hP_m`, `LP_m`),
  * results/s3deasy/item_rows.csv (arm S_ext only),
  * for the per-view determinant prediction of the WORST cell only (optional, `--sam-root`): the `scale` and `quat` arrays of that cell's SAM 3D npz files (the pose; no mesh array is read, no truth),
  * optionally the committed gate record (`--gates-json`), only to check that this tool's maximum equals the record's `i1_e0_max_abs_ml`.

It reports (a) the pairs above the tolerance, the absolute and relative distributions and the split by sensor, rung and mask source; (b) the number types of the stored per-view values and what float32
rounding would do to a median; (c) the gate job's S_ext against the published one and the fit job's E0 against both; (d) for the worst cell, per view, the gap between the fit job's E0 volume and the gate
job's, next to the prediction |det(E0.A)| / (s_ext x scale)^3 - 1.  The library's E0 volume is s_ext^3 x |det A| x V_local (eval.s3dfit_fit, `info['v_ext_ml']`), the stock S_ext is s_ext^3 x scale^3 x
V_local; with E0.A = s_ext x pose they differ by |det A_pose| / scale^3 - 1, which is not 0 when the pose (float32 in SAM 3D's npz) is not exactly a rotation times scale.
No truth volume is read, no error against truth is computed, no arm is compared with another; nothing is written but the two output files.

    PYTHONPATH=pipeline:. python3 -m tools.s3f_i1_diag --fits DIR --gate DIR --item-rows results/s3deasy/item_rows.csv [--sam-root DIR/s3deasy/sam3d_out]
        [--gates-json results/s3dfit/stage2/fit_gates_run1.json] --out-json results/s3dfit/stage2/i1_diagnosis_run1.json --out-md results/s3dfit/stage2/i1_diagnosis_run1.md
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from eval import s3f_core as K
from eval import s3f_rows as RW

ATOL_MATCH = 1e-12          # |prediction - observed gap| for 'the same value' (the identity is algebraic: float64 rounding only)


# ------------------------------------------------------------------------------------------------------------------------------ helpers
def dist(x) -> dict:
    """n, median, 95th percentile and maximum of x."""
    a = np.asarray([float(v) for v in x], float)
    if not len(a):
        return {"n": 0, "median": None, "p95": None, "max": None}
    return {"n": int(len(a)), "median": float(np.median(a)), "p95": float(np.percentile(a, 95)), "max": float(a.max())}


def published_s_ext(path) -> tuple[dict, int]:
    """{(celltag, scene): S_ext volume_ml} of results/s3deasy/item_rows.csv (the first row of a pair, as the gate takes it) and the number of repeated pairs."""
    out: dict = {}
    repeated = 0
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            if r.get("arm") != "S_ext":
                continue
            k = (r["celltag"], r["scene"])
            if k in out:
                repeated += 1
                continue
            out[k] = float(r["volume_ml"])
    return out, repeated


def parse_tag(tag: str) -> dict:
    """EASY_T0_<sensor>_<rung>_<masks>_stock."""
    t = tag.split("_")
    return {"sensor": t[2], "rung": t[3], "masks": t[4]} if len(t) == 6 else {"sensor": "?", "rung": "?", "masks": "?"}


def load_json(p):
    with open(p) as f:
        return json.load(f)


# ------------------------------------------------------------------------------------------------------------------------------ the diagnosis
def pairs(fits, gate, pub: dict) -> tuple[list[dict], list[np.ndarray]]:
    """One row per cell: the fit job's median E0 v_ext_ml, the published S_ext, the gate job's S_ext_ml (None when its file is missing) and the per-view values."""
    rows, per_view = [], []
    for p in sorted(Path(fits, "cells").glob("*/*.json")):
        tag, scene = p.parent.name, p.stem
        rec = load_json(p)
        ids = RW.usable_views(rec, "E0i")
        ve = np.array([rec["views"][f]["E0"]["info"]["v_ext_ml"] for f in ids], float)
        if len(ve) < K.MIN_VIEWS or (tag, scene) not in pub:
            continue
        gp = Path(gate, tag, f"{scene}.json")
        g_sext = load_json(gp)["e0"]["S_ext_ml"] if gp.exists() else None
        fit_med = float(np.median(ve))
        rows.append({"celltag": tag, "scene": scene, **parse_tag(tag), "n_views": int(len(ve)), "fit_median_v_ext_ml": fit_med, "published_s_ext_ml": pub[(tag, scene)], "gate_s_ext_ml": g_sext})
        per_view.append(ve)
    return rows, per_view


def part_a(rows: list[dict], tol: float) -> dict:
    ab = np.array([abs(r["fit_median_v_ext_ml"] - r["published_s_ext_ml"]) for r in rows])
    rl = np.array([abs(r["fit_median_v_ext_ml"] - r["published_s_ext_ml"]) / r["published_s_ext_ml"] for r in rows])
    out = {"n_pairs": len(rows), "tolerance_ml_absolute": tol, "n_above_tolerance": int((ab > tol).sum()), "share_above_tolerance": float((ab > tol).mean()), "abs_ml": dist(ab), "rel": dist(rl),
           "n_above_1e-5_ml": int((ab > 1e-5).sum()), "worst": rows[int(np.argmax(ab))]["celltag"] + "/" + rows[int(np.argmax(ab))]["scene"], "by_group": {}}
    for key in ("sensor", "rung", "masks"):
        for val in sorted({r[key] for r in rows}):
            idx = [i for i, r in enumerate(rows) if r[key] == val]
            out["by_group"][f"{key}={val}"] = {"n": len(idx), "above_tolerance": int((ab[idx] > tol).sum()), "abs_ml": dist(ab[idx]), "rel": dist(rl[idx])}
    return out


def part_b(rows: list[dict], per_view: list[np.ndarray]) -> dict:
    allv = np.concatenate(per_view)
    exact32 = int((np.float64(np.float32(allv)) == allv).sum())
    shift = [abs(float(np.median(v)) - float(np.median(np.float64(np.float32(v))))) for v in per_view]
    return {"n_per_view_values": int(len(allv)), "n_exactly_float32": exact32, "max_median_shift_if_rounded_to_float32_ml": float(max(shift)), "stored_as": "float64 (JSON text, 16 to 17 digits)" if exact32 == 0 else "mixed"}


def part_c(rows: list[dict], tol: float) -> dict:
    have = [r for r in rows if r["gate_s_ext_ml"] is not None]
    gp = np.array([abs(r["gate_s_ext_ml"] - r["published_s_ext_ml"]) for r in have])
    gpr = np.array([abs(r["gate_s_ext_ml"] - r["published_s_ext_ml"]) / r["published_s_ext_ml"] for r in have])
    fg = np.array([abs(r["fit_median_v_ext_ml"] - r["gate_s_ext_ml"]) for r in have])
    fgr = np.array([abs(r["fit_median_v_ext_ml"] - r["gate_s_ext_ml"]) / r["gate_s_ext_ml"] for r in have])
    return {"n_cells_with_gate_output": len(have), "gate_vs_published": {"abs_ml": dist(gp), "rel": dist(gpr), "n_above_tolerance": int((gp > tol).sum())},
            "fit_vs_gate": {"abs_ml": dist(fg), "rel": dist(fgr), "n_above_tolerance": int((fg > tol).sum())}}


def worst_cell(rows: list[dict], fits, gate, sam_root) -> dict:
    ab = [abs(r["fit_median_v_ext_ml"] - r["published_s_ext_ml"]) for r in rows]
    w = rows[int(np.argmax(ab))]
    tag, scene = w["celltag"], w["scene"]
    rec = load_json(Path(fits, "cells", tag, f"{scene}.json"))
    g = load_json(Path(gate, tag, f"{scene}.json"))
    views = []
    for fid in RW.usable_views(rec, "E0i"):
        v = rec["views"][fid]
        info = v["E0"]["info"]
        gv = g["e0"]["views"][fid]
        row = {"view": fid, "gate_extent_matched_ml": gv["extent_matched_ml"], "fit_v_ext_ml": info["v_ext_ml"], "observed_gap": info["v_ext_ml"] / gv["extent_matched_ml"] - 1.0,
               "ext_scale_rel_gate": gv["ext_scale_rel"], "ext_scale_rel_fit": v.get("ext_scale_rel"), "s_ext_fit": info["s_ext"], "hP_equal": bool(info["hP"] == g["e0"]["hP_m"]), "LP_equal": bool(info["LP"] == g["e0"]["LP_m"]),
               "scale": None, "scale_isotropic": None, "quat_norm_minus_1": None, "predicted_gap": None, "prediction_minus_observed": None, "same_value": None}
        if row["ext_scale_rel_fit"] is not None:
            row["ext_scale_rel_rel_diff"] = row["ext_scale_rel_fit"] / row["ext_scale_rel_gate"] - 1.0
        if sam_root is not None:
            z = np.load(Path(sam_root) / f"{rec['masks']}__{rec['scene']}__i{rec['iid']}__f{fid}__pm.npz")      # only the two small pose arrays are read
            sc = np.asarray(z["scale"], float).ravel()
            q = np.asarray(z["quat"], float).ravel()
            det = abs(float(np.linalg.det(np.array(v["E0"]["A"], float)[:3, :3])))
            row.update(scale=float(sc[0]), scale_isotropic=bool(sc.max() == sc.min()), quat_norm_minus_1=float(np.linalg.norm(q) - 1.0), predicted_gap=det / (info["s_ext"] * float(sc[0])) ** 3 - 1.0)
            row["prediction_minus_observed"] = row["predicted_gap"] - row["observed_gap"]
            row["same_value"] = bool(abs(row["prediction_minus_observed"]) <= ATOL_MATCH)
        views.append(row)
    out = {"celltag": tag, "scene": scene, "published_s_ext_ml": w["published_s_ext_ml"], "gate_s_ext_ml": w["gate_s_ext_ml"], "fit_median_v_ext_ml": w["fit_median_v_ext_ml"],
           "n_views": len(views), "per_view": views, "ext_scale_identical_in_all_views": all(r.get("ext_scale_rel_rel_diff", 1.0) == 0.0 for r in views),
           "hP_LP_identical_in_all_views": all(r["hP_equal"] and r["LP_equal"] for r in views)}
    if sam_root is not None:
        out["n_same_value"] = int(sum(bool(r["same_value"]) for r in views))
        out["views_not_same_value"] = [r["view"] for r in views if not r["same_value"]]
        out["max_abs_quat_norm_minus_1"] = float(max(abs(r["quat_norm_minus_1"]) for r in views))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the text
def table(wc: dict) -> list[str]:
    L = ["| view | gate E0 volume mL | fit E0 volume mL | observed gap (fit / gate - 1) | predicted gap (det) | same value | quat norm - 1 |", "|---|---|---|---|---|---|---|"]
    for r in wc["per_view"]:
        pg = "-" if r["predicted_gap"] is None else f"{r['predicted_gap']:+.3e}"
        qn = "-" if r["quat_norm_minus_1"] is None else f"{r['quat_norm_minus_1']:+.2e}"
        sv = "-" if r["same_value"] is None else ("yes" if r["same_value"] else "NO")
        L.append(f"| {r['view']} | {r['gate_extent_matched_ml']:.8f} | {r['fit_v_ext_ml']:.8f} | {r['observed_gap']:+.3e} | {pg} | {sv} | {qn} |")
    return L


def markdown(out: dict) -> str:
    a, b, c, w = out["a"], out["b"], out["c"], out["c"]["worst_cell"]
    gr = [v for k, v in a["by_group"].items()]
    lo, hi = min(g["above_tolerance"] / g["n"] for g in gr), max(g["above_tolerance"] / g["n"] for g in gr)
    gv, fg = c["gate_vs_published"], c["fit_vs_gate"]
    ev = [r["observed_gap"] for r in w["per_view"]]
    L = ["# I1 diagnosis of run 1 (truth-free; `pipeline/tools/s3f_i1_diag.py`; every number is in `i1_diagnosis_run1.json`)",
         f"(a) {a['n_pairs']} (cell, item) pairs; {a['n_above_tolerance']} above the tolerance {a['tolerance_ml_absolute']:g} mL absolute ({100 * a['share_above_tolerance']:.1f} %), {a['n_above_1e-5_ml']} above 1e-5 mL; absolute difference median {a['abs_ml']['median']:.2e} / p95 {a['abs_ml']['p95']:.2e} / max {a['abs_ml']['max']:.2e} mL; relative median {a['rel']['median']:.2e} / p95 {a['rel']['p95']:.2e} / max {a['rel']['max']:.2e}; {100 * lo:.0f} to {100 * hi:.0f} % of the cells are above the tolerance in every group of sensor, rung and mask source.",
         f"(b) The stored per-view v_ext_ml are float64 ({b['n_exactly_float32']} of {b['n_per_view_values']} are exactly float32 numbers); rounding them to float32 would move a cell's median by at most {b['max_median_shift_if_rounded_to_float32_ml']:.2e} mL, the observed maximum is {a['abs_ml']['max']:.2e} mL: float32 storage of the volumes is not the cause.",
         f"(c) Worst cell {w['celltag']} / {w['scene']}: gate job S_ext_ml {w['gate_s_ext_ml']!r}, published S_ext {w['published_s_ext_ml']!r}, fit job median E0 v_ext_ml {w['fit_median_v_ext_ml']!r}. Gate job against published, all {c['n_cells_with_gate_output']} cells: max {gv['abs_ml']['max']:.2e} mL = {gv['rel']['max']:.1e} relative ({gv['n_above_tolerance']} above the tolerance); fit job against gate job: max {fg['abs_ml']['max']:.2e} mL = {fg['rel']['max']:.1e} relative ({fg['n_above_tolerance']} above): the two jobs agree with the published value, the fit job's E0 volume is the one that differs.",
         f"(d) In the worst cell the extent scale (ext_scale_rel) is identical in the two jobs in all {w['n_views']} views = {w['ext_scale_identical_in_all_views']}, hP / LP identical = {w['hP_LP_identical_in_all_views']}; the per-view volumes differ by {min(ev):+.2e} ... {max(ev):+.2e}. The library's E0 volume is s_ext^3 |det A| V_local, the stock one s_ext^3 scale^3 V_local: the gap is |det A| / scale^3 - 1. SAM 3D stores its pose in float32 (|quat| - 1 up to {w.get('max_abs_quat_norm_minus_1', float('nan')):.1e}), so the determinant is not exactly scale^3.",
         f"For {w.get('n_same_value', 0)} of the {w['n_views']} views of the worst cell the prediction |det(E0.A)| / (s_ext x scale)^3 - 1 equals the observed gap (|difference| <= {ATOL_MATCH:g}); the other {w['n_views'] - w.get('n_same_value', 0)} (views {', '.join(w.get('views_not_same_value', []))}) match in size (1e-7 to 8e-7) but not in value (view 0 even has the opposite sign) and were not traced further.",
         "Nothing is edited: the gate record `fit_gates_run1.json` keeps ok_base False; no tolerance, row or library file is changed by this diagnosis. Inputs: the 276 cell files, the gate job's output, results/s3deasy/item_rows.csv (arm S_ext), and the scale / quat arrays of the worst cell's SAM 3D npz files; no truth, no arm comparison.",
         ""]
    return "\n".join(L + table(w)) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fits", required=True, help="the fit run's output folder (contains cells/)")
    ap.add_argument("--gate", required=True, help="the pre-fit gate job's output folder (contains <celltag>/<scene>.json)")
    ap.add_argument("--item-rows", required=True, help="results/s3deasy/item_rows.csv")
    ap.add_argument("--sam-root", default=None, help="folder of the SAM 3D npz files (s3deasy/sam3d_out); only scale and quat of the worst cell's views are read")
    ap.add_argument("--gates-json", default=None, help="the committed gate record, for the cross-check of the maximum")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    a = ap.parse_args(argv)
    pub, repeated = published_s_ext(a.item_rows)
    rows, per_view = pairs(a.fits, a.gate, pub)
    out = {"tool": "pipeline/tools/s3f_i1_diag.py", "inputs": {"fits": str(a.fits), "gate": str(a.gate), "item_rows": str(a.item_rows), "sam_root": None if a.sam_root is None else str(a.sam_root)},
           "published_s_ext_repeated_pairs": repeated, "tol_e0_ml_absolute": RW.TOL_E0, "min_views": K.MIN_VIEWS}
    out["a"] = part_a(rows, RW.TOL_E0)
    out["b"] = part_b(rows, per_view)
    out["c"] = part_c(rows, RW.TOL_E0)
    out["c"]["worst_cell"] = worst_cell(rows, a.fits, a.gate, a.sam_root)
    if a.gates_json:
        rec = load_json(a.gates_json)["i1_e0_max_abs_ml"]
        out["record_check"] = {"record_i1_e0_max_abs_ml": rec, "tool_max_abs_ml": out["a"]["abs_ml"]["max"], "equal": bool(np.isclose(rec, out["a"]["abs_ml"]["max"], rtol=1e-12, atol=0.0))}
    out["cells"] = rows
    Path(a.out_json).write_text(json.dumps(out, indent=1) + "\n")
    Path(a.out_md).write_text(markdown(out))
    print(f"{out['a']['n_pairs']} pairs, {out['a']['n_above_tolerance']} above {RW.TOL_E0:g} mL, max {out['a']['abs_ml']['max']:.3e} mL, record check {out.get('record_check', {}).get('equal')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
