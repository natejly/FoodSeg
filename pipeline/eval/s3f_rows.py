"""s3f_rows: the gates and the rows of the DEV fits (docs/S3D_FIT.md 0.13 (f), (i)), built from the cell JSONs of `eval.s3f_fitrun`.  Rows are committed BEFORE any table is made from them.

    python -m eval.s3f_rows gates --out DIR [--cells ...] [--root ROOT] [--item-rows results/s3deasy/item_rows.csv] [--rows-out results/s3dfit/stage2] [--run2]
    python -m eval.s3f_rows rows  --out DIR [--cells ...] [--root ROOT] [--item-rows ...] [--rows-out results/s3dfit/stage2] [--align DIR] [--fallback MODE]

Gates (before any row): every expected cell present, no error file, one specification hash, `same_frame` on every cell, both leak receipts of every cell re-audited clean, the identities (I1: E0's unclipped mesh volume, the
median over the usable views, equals S_ext of the earlier rows to 1e-6 mL on every cell that has one; I2: V_close with M = all of space / empty on the cell the fit used, 1e-9 mL; I3: `v_carve` and `hidden_ml` equal the
earlier track's to 1e-6 mL; I4: the recomputed F equals the committed `f` row to 1e-6 mL), the counts of usable meshes per group, the do-no-harm counts by fit, the median relative difference between the library's own
volumes and the native ones.  Rows: `fit_rows.csv` in the item-row format (`<FIT>|<composition>|<aggregate>`: FIT in E0i and the fits of the specification, composition in V_close, V_tight, V_mesh, V_sil, V_close_unclipped,
aggregate in MED, SIL, BESTSIL, BESTRES; `E0|v_ext|MED`; the oracle arms `TRUEfit-<FIT>|<composition>`; the references copied from the earlier rows), `mesh_rows.csv` (one per cell, mesh and fit), `truefit_rows.csv` (one per
cell, fit and seed).  The do-no-harm fallback mode (none / e0i / plane / drop) is the one the specification file names; the unmodified arms are stored with the suffix `|raw` when a mode other than none is used.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_leak as GL
from eval import s3dfit_ceil_rows as CR
from eval import s3dfit_ceil_run as RUN
from eval import s3dfit_leak as OL
from eval import s3f_core as K

COMPS = ("V_close", "V_tight", "V_mesh", "V_sil", "V_close_unclipped")
AGGS = ("MED", "SIL", "BESTSIL", "BESTRES")
TOL_E0, TOL_ID, TOL_ROW = 1e-6, 1e-9, 1e-6
TOL_E0_REL = 1e-6                                   # identity I1 of RUN 2 (docs/S3D_FIT.md A4 item 5 (c)): |median E0 volume - S_ext| / S_ext, RELATIVE; run 1's gate keeps the absolute TOL_E0
NONFIT_VIEW = ("E0", "mesh_key", "conv", "ext_scale_rel", "s_ext_ml", "shape_input")        # the keys of a view that are not fits
LOCAL_ALIGN = Path("/home/nate/data/foodseg_main/s3dfit/ceil/align")


def usable_views(rec: dict, fit: str) -> list[str]:
    return sorted((fid for fid, v in rec["views"].items() if fit in v and "A" in v[fit] and "E0" in v), key=K.frame_key)


def e0_views(rec: dict) -> list[str]:
    """The views with an E0 record: every view with a mesh, also a view whose corrected shape is not valid (A4 item 4: it is not fitted, E0 on the raw mesh is kept).  S_ext of the earlier track is the median of
    E0's volume over exactly these views."""
    return sorted((fid for fid, v in rec["views"].items() if isinstance(v, dict) and "E0" in v and "info" in v["E0"]), key=K.frame_key)


def is_candidate_cell(rec: dict) -> bool:
    """A cell of the corrected shape input (A4): its tag is not `raw` (run 1's cells carry no tag at all)."""
    return (rec.get("shape_input") or {}).get("tag", "raw") != "raw"


def effective(rec: dict, fit: str, comp: str, mode: str, plane_ml: float | None) -> dict:
    """The per-view values of (fit, composition) after the do-no-harm fallback of `mode`: ids, values, S_sil, residuals, flags; `item_fallback` = the item takes plane closing's volume (mode drop with fewer than 3 views left)."""
    ids = usable_views(rec, fit)
    vals, ss, res, flags = [], [], [], []
    for fid in ids:
        v = rec["views"][fid][fit]
        flag = bool(v["dnh"])
        x, s, r = v["comps"].get(comp), v["s_sil"], v["res_med_mm"]
        if flag and mode == "e0i":
            e = rec["views"][fid].get("E0i")
            if e is None or "A" not in e:
                flags.append(flag)
                vals.append(None)
                ss.append(np.nan)
                res.append(np.nan)
                continue
            x, s, r = e["comps"].get(comp), e["s_sil"], e["res_med_mm"]
        elif flag and mode == "plane" and plane_ml is not None:
            x = plane_ml
        vals.append(x)
        ss.append(np.nan if s is None else s)
        res.append(np.nan if r is None else r)
        flags.append(flag)
    keep = [i for i, x in enumerate(vals) if x is not None and np.isfinite(x) and not (mode == "drop" and flags[i])]
    out = {"ids": [ids[i] for i in keep], "values": np.array([vals[i] for i in keep], float), "ssil": np.array([ss[i] for i in keep], float), "res": np.array([res[i] for i in keep], float),
           "n_flagged": int(sum(flags)), "n_usable": len(ids), "item_fallback": False}
    if mode == "drop" and len(keep) < K.MIN_VIEWS and plane_ml is not None:
        out["item_fallback"] = True
    return out


def aggregates(e: dict, plane_ml: float | None) -> dict:
    """MED, SIL, BESTSIL, BESTRES of one (fit, composition) (at least 3 views, else absent); the plane volume under the item-level fallback."""
    if e["item_fallback"]:
        return {a: (plane_ml, None) for a in AGGS}
    n = len(e["values"])
    if n < K.MIN_VIEWS:
        return {}
    out = {"MED": (K.aggregate_med(e["values"]), None), "SIL": (K.aggregate_sil(e["values"], e["ssil"], e["ids"]), None)}
    v, f = K.best_view(e["values"], e["ssil"], e["ids"], highest=True)
    out["BESTSIL"] = (v, f)
    v, f = K.best_view(e["values"], e["res"], e["ids"], highest=False)
    out["BESTRES"] = (v, f)
    return out


# ------------------------------------------------------------------------------------------------------------------------------ gates
def jl(p) -> dict:
    return json.loads(Path(p).read_text())


def gates(out, cells: list[dict], s3e: pd.DataFrame, run2: bool = False) -> dict:
    """The base gates.  `run2` (docs/S3D_FIT.md A4 item 5 (c); the default is run 1's gate, unchanged): identity I1 with the RELATIVE tolerance TOL_E0_REL (run 1's keeps the absolute TOL_E0 in mL), over every view that
    has an E0 record (a view whose corrected shape is not valid is not fitted, but E0 on the raw mesh is kept and S_ext counts it), and the usable-views count of a cell is its VALID views (`n_valid`)."""
    out = Path(out)
    s3e = s3e.copy()
    g: dict = {"expected_cells": len(cells), "missing_cells": [], "dirty_receipts": [], "same_frame_failures": [], "identity_violations": [], "specs": {}, "few_meshes": [], "usable": {}, "errors": [],
               "i1_e0_max_abs_ml": 0.0, "i1_worst": None, "i1_e0_max_rel": 0.0, "i1_worst_rel": None, "i1_mode": f"relative {TOL_E0_REL}" if run2 else f"absolute {TOL_E0} mL", "i1_missing_s_ext": [], "i3_max_abs": 0.0, "i4_max_abs": 0.0,
               "f_missing": [], "dnh": {}, "lib_vs_native_median_rel": {}, "view_errors": {}}
    lib: dict = {}
    for c in cells:
        p = out / "cells" / c["celltag"] / f"{c['scene']}.json"
        if not p.exists():
            g["missing_cells"].append(f"{c['celltag']}/{c['scene']}")
            continue
        rec = jl(p)
        tag = f"{c['celltag']}/{c['scene']}"
        g["specs"][rec["specs"]] = g["specs"].get(rec["specs"], 0) + 1
        if not rec["same_frame"]["same"]:
            g["same_frame_failures"].append(tag)
        for r in (rec["leak_inputs"], rec.get("leak_oracle")):
            if r is None:
                continue
            ok = OL.audit_receipt(r)["ok"] if r.get("masks") == "oracle" else GL.audit_receipt(r, r.get("masks"))["ok"]
            if not ok:
                g["dirty_receipts"].append(tag)
        idn = rec["identities"]
        bad = {k: idn[k] for k in ("I1_all_space_diff", "I2_empty_diff", "I1_tight_all_diff", "I2_tight_empty") if abs(idn[k]) > TOL_ID}
        if bad:
            g["identity_violations"].append({"cell": tag, **bad})
        n_fit = rec.get("n_valid", rec["n_usable"]) if run2 else rec["n_usable"]
        g["usable"][tag] = n_fit
        if n_fit < K.MIN_VIEWS:
            g["few_meshes"].append(f"{tag}: {n_fit}")
        ref = s3e[(s3e["celltag"] == c["celltag"]) & (s3e["scene"] == c["scene"])]
        base = ref[ref["arm"] == "stock|stock"]
        if not base.empty:
            m = base.iloc[0]
            g["i3_max_abs"] = max(g["i3_max_abs"], abs(idn["v_carve"] - float(m["v_carve"])), abs(idn["hidden_ml"] - float(m["hidden_ml"])))
        sx = ref[ref["arm"] == "S_ext"]
        ids = e0_views(rec) if run2 else usable_views(rec, "E0i")
        ve = [rec["views"][f]["E0"]["info"]["v_ext_ml"] for f in ids]
        if len(sx) and np.isfinite(float(sx.iloc[0]["volume_ml"])):
            if len(ve) >= K.MIN_VIEWS:
                pub = float(sx.iloc[0]["volume_ml"])
                d = abs(float(np.median(ve)) - pub)
                if d > g["i1_e0_max_abs_ml"]:
                    g["i1_e0_max_abs_ml"], g["i1_worst"] = d, tag
                rel = d / abs(pub) if pub != 0 else float("inf")
                if rel > g["i1_e0_max_rel"]:
                    g["i1_e0_max_rel"], g["i1_worst_rel"] = rel, tag
            else:
                g["i1_e0_max_abs_ml"] = g["i1_e0_max_rel"] = float("inf")
        elif len(ve) >= K.MIN_VIEWS:
            g["i1_missing_s_ext"].append(tag)
        fr = ref[ref["arm"] == "f"]
        fnew = (rec.get("f") or {}).get("f_ml")
        if fnew is None or fr.empty:
            g["f_missing"].append(tag)
        else:
            g["i4_max_abs"] = max(g["i4_max_abs"], abs(float(fnew) - float(fr.iloc[0]["volume_ml"])))
        for fid, v in rec["views"].items():
            for fit, r in v.items():
                if not isinstance(r, dict) or fit in NONFIT_VIEW:
                    continue
                if "error" in r:
                    g["view_errors"][fit] = g["view_errors"].get(fit, 0) + 1
                    continue
                d = g["dnh"].setdefault(fit, {"views": 0, "flagged": 0})
                d["views"] += 1
                d["flagged"] += int(bool(r["dnh"]))
                for comp, lk in (("V_close", "v_close_ml"), ("V_tight", "v_tight_ml"), ("V_mesh", "v_mesh_ml"), ("V_sil", "v_sil_ml")):
                    a, b = r["comps"].get(comp), r["lib"].get(lk)
                    if a is not None and b is not None and a > 1:
                        lib.setdefault((fit, comp), []).append(abs(b - a) / a)
    g["lib_vs_native_median_rel"] = {f"{k[0]}|{k[1]}": float(np.median(v)) for k, v in lib.items()}
    if (out / "_errors").exists():
        g["errors"] = sorted(p.name for p in (out / "_errors").glob("*.json"))
    g["n_specs"] = len(g["specs"])
    g["ok"] = bool(not (g["missing_cells"] or g["dirty_receipts"] or g["same_frame_failures"] or g["identity_violations"] or g["errors"] or g["few_meshes"] or g["i1_missing_s_ext"] or g["f_missing"])
                   and g["n_specs"] == 1 and (g["i1_e0_max_rel"] <= TOL_E0_REL if run2 else g["i1_e0_max_abs_ml"] <= TOL_E0) and g["i3_max_abs"] <= TOL_ROW and g["i4_max_abs"] <= TOL_ROW)
    return g


# ------------------------------------------------------------------------------------------------------------------------------ rows
def build_rows(out, s3e: pd.DataFrame, cells: list[dict], align_dir: Path | None, mode: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    out = Path(out)
    s3e = s3e.copy()
    s3e["gt_id"] = s3e["gt_id"].astype(float).astype(int)
    rows, mrows, trows = [], [], []
    aligns: dict = {}
    for c in cells:
        rec = jl(out / "cells" / c["celltag"] / f"{c['scene']}.json")
        ref = s3e[(s3e["celltag"] == c["celltag"]) & (s3e["scene"] == c["scene"])]
        base = ref[ref["arm"] == "stock|stock"]
        meta = base.iloc[0]
        plane = ref[ref["arm"] == "plane|stock"]
        plane_ml = float(plane.iloc[0]["volume_ml"]) if len(plane) else None
        for r in ref[ref["arm"].isin(list(CR.REFS) + ["f"])].to_dict("records"):
            rows.append({k: r.get(k) for k in CR.META})

        def add(arm, value, kind, n_meshes, **extra):
            row = {k: meta.get(k) for k in CR.META}
            row.update(arm=arm, kind=kind, volume_ml=value, n_meshes=n_meshes, note="")
            row.update(extra)
            rows.append(row)
        ve = [rec["views"][f]["E0"]["info"]["v_ext_ml"] for f in (e0_views(rec) if is_candidate_cell(rec) else usable_views(rec, "E0i"))]        # E0 is a read-out over every view with a mesh (S_ext's views); the fits below only over the valid ones
        if len(ve) >= K.MIN_VIEWS:
            add("E0|v_ext|MED", float(np.median(ve)), "S", len(ve))
        fits = [k for k in next((v for v in rec["views"].values() if "E0i" in v), {"E0i": 1}) if k not in NONFIT_VIEW]
        for fit in fits:
            for comp in COMPS:
                e = effective(rec, fit, comp, mode, plane_ml)
                for agg, (val, frm) in aggregates(e, plane_ml).items():
                    add(f"{fit}|{comp}|{agg}", val, "S", len(e["values"]), n_flagged=e["n_flagged"], n_fallback=1 if e["item_fallback"] else 0, best_frame=frm if agg.startswith("BEST") else None)
                if mode != "none":
                    e0 = effective(rec, fit, comp, "none", plane_ml)
                    for agg, (val, frm) in aggregates(e0, plane_ml).items():
                        add(f"{fit}|{comp}|{agg}|raw", val, "S", len(e0["values"]), n_flagged=e0["n_flagged"])
        # mesh rows with the oracle placement's scale for the per-sensor read-out
        al = None
        if align_dir is not None:
            ak = (c["masks"], c["scene"])
            if ak not in aligns:
                p = Path(align_dir) / c["masks"] / f"{c['scene']}.json"
                aligns[ak] = jl(p) if p.exists() else None
            al = aligns[ak]
        for fid, v in sorted(rec["views"].items(), key=lambda kv: K.frame_key(kv[0])):
            for fit in fits:
                r = v.get(fit)
                if not isinstance(r, dict):
                    continue
                m = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "frame": fid, "fit": fit}
                if "A" not in r:
                    m["error"] = r.get("error")
                else:
                    m.update({k: r[k] for k in ("objective", "j_seen", "j_free", "j_sil", "j_prior", "res_med_mm", "res_p90_mm", "frac_out", "s_sil", "start", "nfev", "time_s", "failed", "dnh", "scale_h", "kappa", "centroid_gap_mm")})
                    m.update({f"c_{k}": x for k, x in r["comps"].items() if k in COMPS})
                    m.update({f"lib_{k}": x for k, x in r["lib"].items()})
                    if al is not None and fid in al["views"] and "A" in al["views"][fid]:
                        a7 = al["views"][fid]
                        m["scale_oracle7"] = float(abs(np.linalg.det(np.asarray(a7["A"], float))) ** (1 / 3))
                        m["scale_ratio_7"] = r["scale_h"] / m["scale_oracle7"]
                        pl = (a7.get("placements") or {}).get(c["sensor"]) or {}
                        if "8" in a7 and "up" in pl:
                            sh8, k8 = K.scale_kappa(np.asarray(a7["8"]["A"], float), np.asarray(pl["up"], float))
                            m.update(scale_oracle8_h=sh8, kappa_oracle8=k8, scale_ratio_8=r["scale_h"] / sh8, kappa_over_oracle8=r["kappa"] / k8)
                mrows.append(m)
        tf = rec.get("truefit")
        if tf:
            by: dict = {}
            for seed, sd in tf["seeds"].items():
                for fit, r in sd["fits"].items():
                    if fit == "E0" or "A" not in r:
                        continue
                    t = {"celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "rung": c["rung"], "masks": c["masks"], "fit": fit, "seed": int(seed), "scale_pert": sd["pert"]["scale"], "angle_pert_deg": float(np.degrees(sd["pert"]["angle"])),
                         "shift_pert_mm": float(np.linalg.norm(sd["pert"]["shift"]) * 1e3), "h_true_mm": tf["h_true_m"] * 1e3}
                    t.update({k: r[k] for k in ("res_med_mm", "frac_out", "s_sil", "start", "failed", "dnh", "scale_h", "kappa", "h_ratio", "time_s")})
                    t.update({f"c_{k}": x for k, x in r["comps"].items() if k in COMPS})
                    trows.append(t)
                    for comp in COMPS:
                        if r["comps"].get(comp) is not None:
                            by.setdefault((fit, comp), []).append(r["comps"][comp])
            for (fit, comp), v in by.items():
                if len(v) == len(tf["seeds"]):
                    add(f"TRUEfit-{fit}|{comp}", float(np.median(v)), "oracle", len(v))
    return pd.DataFrame(rows), pd.DataFrame(mrows), pd.DataFrame(trows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("gates", "rows"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--item-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--rows-out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--align", type=Path, default=None)
    ap.add_argument("--fallback", default=None, help="none / e0i / plane / drop (default: the mode of the specification file used by the run)")
    ap.add_argument("--run2", action="store_true", help="gates of run 2 (docs/S3D_FIT.md A4 item 5 (c)): identity I1 with the relative tolerance, over every view with an E0 record")
    a = ap.parse_args(argv)
    root = K.mirror_root(a.root)
    cells = RUN.t0_cells(K.read_cells(a.cells, root))
    s3e = pd.read_csv(a.item_rows, low_memory=False)
    a.rows_out.mkdir(parents=True, exist_ok=True)
    if a.mode == "gates":
        g = gates(a.out, cells, s3e, run2=a.run2)
        (a.rows_out / "fit_gates.json").write_text(json.dumps(g, indent=1, default=float))
        print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in g.items() if k not in ("usable",)})
        return 0 if g["ok"] else 1
    mode = a.fallback or json.loads((a.out / "fit_specs_used.json").read_text()).get("fallback", "none")
    align = a.align or ((root / "s3dfit" / "ceil" / "align") if (root / "s3dfit" / "ceil" / "align").is_dir() else LOCAL_ALIGN)
    rows, mrows, trows = build_rows(a.out, s3e, cells, align, mode)
    rows.to_csv(a.rows_out / "fit_rows.csv", index=False)
    mrows.to_csv(a.rows_out / "mesh_rows.csv", index=False)
    trows.to_csv(a.rows_out / "truefit_rows.csv", index=False)
    print(f"{len(rows)} item rows, {len(mrows)} mesh rows, {len(trows)} true-fit rows (fallback mode {mode})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
