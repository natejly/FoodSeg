"""s3dfit_ceil_rows: the gates, the item rows, the alignment rows and the extent rows of stage 1a of track MAIN/s3dfit (docs/S3D_FIT.md 0.12 (f)), built from the JSONs that `eval.s3dfit_ceil_run` wrote.

    python -m eval.s3dfit_ceil_rows gates --ceil DIR --cells CELLS_T0.tsv [--diag6 DIR --cells6 CELLS_T6.tsv] --out checks.json
    python -m eval.s3dfit_ceil_rows rows  --ceil DIR --s3deasy-rows results/s3deasy/item_rows.csv [--diag6 DIR] --out results/s3dfit/ceil [--r1-items results/voldial/round1/r1_items.csv]

Gates (before any table): every expected cell and group present, no error file, every leak receipt re-audited clean (`eval.s3dfit_leak.audit_receipt`), the identities M = all space and M = empty hold on every cell to 1e-9 mL, the
counts of aligned meshes per (scene, mask source).  Rows: one row per (scene, sensor, masks, rung, arm) in the format of `results/s3deasy/item_rows.csv` (meta columns and the reference arms copied from it), the arms

    TRUE|V_close, TRUE|V_tight, TRUE|V_mesh (+ TRUE|V_close_unclipped, TRUE|V_tight_shell)       the true shape at its true pose (ORACLE)
    SAM|aligned, SAM|V_close, SAM|V_tight, SAM|V_mesh (+ unclipped / shell read-outs)             the median over the views of a SAM 3D mesh at its best placement for the truth (ORACLE; at least 3 views)
    SAMbest|...   the same for the view with the highest IoU      SAM8|...   the median over views with the separate vertical scale (8 parameters)

`SAM|aligned` carries the IoU, Chamfer (mm) and volume-ratio medians over the views.  The alignment rows are one per mesh (IoU, Chamfer, ratio, the 8-parameter read-out, the starts); the extent rows one per cell at T0 and at T6.
Item meta (category, flags, convexity) and the references (plane|stock, blend|w0.75, stock|stock, carve|stock, S_hid, S_ext, O_ext, O_hid1, O_hid2) come from the earlier track's rows for the SAME cell.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3dfit_ceil_run as RUN
from eval import s3dfit_data as D
from eval import s3dfit_leak as L

MIN_VIEWS = 3
REFS = ("plane|stock", "blend|w0.75", "stock|stock", "carve|stock", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2")
COMPS = ("V_close", "V_tight", "V_mesh", "V_close_unclipped", "V_tight_shell")
META = ["scene", "gt_id", "item_id", "category", "object", "sensor", "masks", "rung", "arm", "kind", "volume_ml", "true_vol_ml", "n_meshes", "n_views", "frames_used", "fallback", "note", "flagged", "gt_convexity",
        "v_stock", "v_carve", "v_plane", "v_env", "hidden_ml", "celltag"]
EXTRA = ["iou", "chamfer_mm", "vol_ratio", "spread_pct", "best_frame"]
EXTENT_KEYS = ("hP", "hM", "LP", "LM", "WP", "WM", "r_h", "r_L", "r_W", "s_ext", "s_ext_cubed", "cover_2mm", "az_gap_deg", "n_cams", "n_P", "n_Pall")
TOL_IDENT = 1e-9


def jload(p: Path) -> dict:
    return json.loads(Path(p).read_text())


# ------------------------------------------------------------------------------------------------------------------------------ the gates
def gates(ceil: Path, cells_file: Path, diag6: Path | None = None, cells6_file: Path | None = None) -> dict:
    """Every cell and group present, no error file, receipts clean, identities hold, counts of aligned meshes (a dict with `ok`)."""
    ceil = Path(ceil)
    cells = RUN.t0_cells(D.read_cells(cells_file))
    out: dict = {"expected_cells": len(cells), "missing_cells": [], "missing_groups": [], "dirty_receipts": [], "identity_violations": [], "cells_without_comps": [], "errors": [], "aligned": {}, "few_meshes": []}
    for g in RUN.groups_of(cells):
        scene, masks = g[0]["scene"], g[0]["masks"]
        ap = ceil / "align" / masks / f"{scene}.json"
        if not ap.exists():
            out["missing_groups"].append(f"{masks}/{scene}")
        else:
            al = jload(ap)
            out["aligned"][f"{masks}/{scene}"] = [al["n_aligned"], al["n_views"]]
            if al["n_aligned"] < MIN_VIEWS:
                out["few_meshes"].append(f"{masks}/{scene}: {al['n_aligned']} of {al['n_views']}")
            r = L.audit_receipt(al.get("leak"))
            if not r["ok"]:
                out["dirty_receipts"].append(f"align {masks}/{scene}: {r.get('why')}")
        for c in g:
            cp = ceil / "cells" / c["celltag"] / f"{scene}.json"
            if not cp.exists():
                out["missing_cells"].append(f"{c['celltag']}/{scene}")
                continue
            rec = jload(cp)
            r = L.audit_receipt(rec.get("leak"))
            if not r["ok"]:
                out["dirty_receipts"].append(f"{c['celltag']}/{scene}: {r.get('why')}")
            comps = rec.get("comps") or {}
            if "identities" not in comps:
                out["cells_without_comps"].append(f"{c['celltag']}/{scene}: {comps.get('why')}")
                continue
            idn = comps["identities"]
            bad = {k: idn[k] for k in ("I1_all_space_diff", "I2_empty_diff", "I1_tight_all_diff", "I2_tight_empty") if abs(idn[k]) > TOL_IDENT}
            if bad:
                out["identity_violations"].append({"cell": f"{c['celltag']}/{scene}", **bad})
    if (ceil / "_errors").exists():
        out["errors"] += sorted(p.name for p in (ceil / "_errors").glob("*.json"))
    if diag6 is not None and cells6_file is not None:
        c6 = D.read_cells(cells6_file)
        out["expected_diag6"] = len(c6)
        out["missing_diag6"] = [f"{c['celltag']}/{c['scene']}" for c in c6 if not (Path(diag6) / "diag" / c["celltag"] / f"{c['scene']}.json").exists()]
        for c in c6:
            p = Path(diag6) / "diag" / c["celltag"] / f"{c['scene']}.json"
            if p.exists():
                r = L.audit_receipt(jload(p).get("leak"))
                if not r["ok"]:
                    out["dirty_receipts"].append(f"diag6 {c['celltag']}/{c['scene']}: {r.get('why')}")
        if (Path(diag6) / "_errors").exists():
            out["errors"] += sorted("diag6/" + p.name for p in (Path(diag6) / "_errors").glob("*.json"))
    out["ok"] = not (out["missing_cells"] or out["missing_groups"] or out["dirty_receipts"] or out["identity_violations"] or out["errors"] or out.get("missing_diag6"))
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the arms of one cell
def _median(x) -> float:
    return float(np.median(np.asarray(x, float)))


def cell_arms(rec: dict, align: dict) -> list[dict]:
    """The oracle arms of one cell: [{arm, volume_ml, n_meshes, + EXTRA}] (empty when the cell has no compositions)."""
    comps = rec.get("comps") or {}
    if "TRUE" not in comps:
        return []
    out = []
    for q in COMPS:
        out.append({"arm": f"TRUE|{q}", "volume_ml": comps["TRUE"][q], "n_meshes": None})
    views = {fid: v for fid, v in comps["views"].items() if "7" in v and fid in align["views"] and "iou" in align["views"][fid]}
    if len(views) < MIN_VIEWS:
        return out
    av = {fid: align["views"][fid] for fid in views}
    iou, ch, vr = [a["iou"] for a in av.values()], [a["chamfer_mm"] for a in av.values()], [a["vol_ratio"] for a in av.values()]
    best = max(av, key=lambda fid: (av[fid]["iou"], fid))
    for q in ("aligned", *COMPS):
        key = "aligned_ml" if q == "aligned" else q
        vals = [views[fid]["7"][key] for fid in views]
        row = {"arm": f"SAM|{q}", "volume_ml": _median(vals), "n_meshes": len(vals), "spread_pct": 100.0 * (max(vals) - min(vals)) / _median(vals) if _median(vals) else np.nan}
        if q == "aligned":
            row.update(iou=_median(iou), chamfer_mm=_median(ch), vol_ratio=_median(vr))
        out.append(row)
        out.append({"arm": f"SAMbest|{q}", "volume_ml": views[best]["7"][key], "n_meshes": len(vals), "best_frame": best, **({"iou": av[best]["iou"], "chamfer_mm": av[best]["chamfer_mm"], "vol_ratio": av[best]["vol_ratio"]} if q == "aligned" else {})})
        v8 = [views[fid]["8"][key] for fid in views if "8" in views[fid]]
        if len(v8) >= MIN_VIEWS:
            r8 = {"arm": f"SAM8|{q}", "volume_ml": _median(v8), "n_meshes": len(v8)}
            if q == "aligned":
                a8 = [align["views"][fid]["8"] for fid in views if "8" in align["views"][fid]]
                r8.update(iou=_median([a["iou"] for a in a8]), chamfer_mm=_median([a["chamfer_mm"] for a in a8]), vol_ratio=_median([a["vol_ratio"] for a in a8]))
            out.append(r8)
    return out


def build_rows(ceil: Path, s3e_rows: pd.DataFrame, cells_file: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """The item rows (oracle arms + references) and the alignment rows; `checks` holds the comparisons with the earlier track's rows (v_carve, hidden_ml to 1e-6 mL; the O_ext identity of the extent step)."""
    ceil = Path(ceil)
    cells = RUN.t0_cells(D.read_cells(cells_file))
    s3e = s3e_rows.copy()
    s3e["gt_id"] = s3e["gt_id"].astype(float).astype(int)
    rows, arows = [], []
    chk = {"n_cells": 0, "max_abs_v_carve_diff": 0.0, "max_abs_hidden_diff": 0.0, "max_o_ext_rel_diff": 0.0, "no_reference_row": [], "cells_without_comps": []}
    for c in cells:
        scene, tag = c["scene"], c["celltag"]
        cp = ceil / "cells" / tag / f"{scene}.json"
        ap = ceil / "align" / c["masks"] / f"{scene}.json"
        if not cp.exists() or not ap.exists():
            raise FileNotFoundError(f"{tag}/{scene}: cell or alignment output missing (run the gates first)")
        rec, al = jload(cp), jload(ap)
        ref = s3e[(s3e["celltag"] == tag) & (s3e["scene"] == scene)]
        base = ref[ref["arm"] == "stock|stock"]
        if base.empty:
            chk["no_reference_row"].append(f"{tag}/{scene}")
            continue
        meta = base.iloc[0]
        chk["n_cells"] += 1
        comps = rec.get("comps") or {}
        if "identities" in comps:
            chk["max_abs_v_carve_diff"] = max(chk["max_abs_v_carve_diff"], abs(comps["identities"]["v_carve"] - float(meta["v_carve"])))
            chk["max_abs_hidden_diff"] = max(chk["max_abs_hidden_diff"], abs(comps["identities"]["hidden_ml"] - float(meta["hidden_ml"])))
        else:
            chk["cells_without_comps"].append(f"{tag}/{scene}: {comps.get('why')}")
        oe = ref[ref["arm"] == "O_ext"]
        ex = rec["extent"]
        if len(oe) and ex.get("s_ext_cubed") is not None:
            chk["max_o_ext_rel_diff"] = max(chk["max_o_ext_rel_diff"], abs(float(oe.iloc[0]["volume_ml"]) / float(meta["true_vol_ml"]) - ex["s_ext_cubed"]) / ex["s_ext_cubed"])
        for r in ref[ref["arm"].isin(REFS)].to_dict("records"):
            rows.append({k: r.get(k) for k in META})
        for a in cell_arms(rec, al):
            row = {k: meta.get(k) for k in META}
            row.update(arm=a["arm"], kind="oracle", volume_ml=a["volume_ml"], n_meshes=a.get("n_meshes"), note="")
            row.update({k: a.get(k) for k in EXTRA})
            rows.append(row)
    for p in sorted((ceil / "align").glob("*/*.json")):
        al = jload(p)
        m = s3e[(s3e["scene"] == al["scene"])].iloc[0]
        for fid, v in sorted(al["views"].items()):
            r = {"scene": al["scene"], "masks": al["masks"], "frame": fid, "category": m["category"], "object": m["object"], "true_ml": al["true"]["volume_ml"]}
            if "iou" not in v:
                r["error"] = v.get("error")
            else:
                st = {s["name"]: s for s in v["starts"]}
                e0i = st.get("e0i")                                                              # absent when the ICP onto P failed (thin items)
                r.update(iou=v["iou"], chamfer_mm=v["chamfer_mm"], vol_ratio=v["vol_ratio"], start=v["start"], iou_e0=st["e0_yaw0_up"].get("iou_polished", st["e0_yaw0_up"]["iou_icp"]),
                         iou_e0i=np.nan if e0i is None else e0i.get("iou_polished", e0i["iou_icp"]),
                         iou_icp_best=max(s["iou_icp"] for s in v["starts"]), n_polished=sum(1 for s in v["starts"] if "iou_polished" in s), e0i_resid_mm=v.get("e0i_resid_mm"), seconds=v.get("seconds"))
                if "8" in v:
                    r.update(iou8=v["8"]["iou"], chamfer8_mm=v["8"]["chamfer_mm"], vol_ratio8=v["8"]["vol_ratio"], k8=v["8"]["k"])
            arows.append(r)
    return pd.DataFrame(rows), pd.DataFrame(arows), chk


def extent_rows(ceil: Path, diag6: Path | None, s3e_rows: pd.DataFrame, cells_file: Path, cells6_file: Path | None = None) -> pd.DataFrame:
    """One row per cell with the extent diagnostics: the T0 cells from the ceilings' cell JSONs, the T6 cells from the diag JSONs."""
    meta = s3e_rows[s3e_rows["arm"] == "stock|stock"].drop_duplicates(["scene", "sensor", "masks", "rung"]).set_index(["scene", "masks"]).sort_index()
    srcs = [(c, Path(ceil) / "cells" / c["celltag"] / f"{c['scene']}.json") for c in RUN.t0_cells(D.read_cells(cells_file))]
    if diag6 is not None and cells6_file is not None:
        srcs += [(c, Path(diag6) / "diag" / c["celltag"] / f"{c['scene']}.json") for c in D.read_cells(cells6_file)]
    out = []
    for c, p in srcs:
        rec = jload(p)
        m = meta.loc[(c["scene"], "gt")].iloc[0] if (c["scene"], "gt") in meta.index else None
        ex = rec["extent"]
        r = {"capture": rec["capture"], "celltag": c["celltag"], "scene": c["scene"], "sensor": c["sensor"], "masks": c["masks"], "rung": c["rung"], "category": None if m is None else m["category"],
             "true_vol_ml": None if m is None else float(m["true_vol_ml"]), "flagged": None if m is None else m["flagged"], "gt_convexity": None if m is None else m["gt_convexity"]}
        r.update({k: ex.get(k) for k in EXTENT_KEYS})
        r["register_resid_mm"] = (ex.get("registration") or {}).get("register_resid_mm")
        out.append(r)
    return pd.DataFrame(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("gates", "rows"))
    ap.add_argument("--ceil", type=Path, required=True)
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--diag6", type=Path, default=None)
    ap.add_argument("--cells6", type=Path, default=Path("results/s3dfit/inputs/cells_stock_T6.tsv"))
    ap.add_argument("--s3deasy-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.mode == "gates":
        g = gates(a.ceil, a.cells, a.diag6, a.cells6 if a.diag6 else None)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(g, indent=1))
        print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in g.items()})
        return 0 if g["ok"] else 1
    s3e = pd.read_csv(a.s3deasy_rows, low_memory=False)
    rows, arows, chk = build_rows(a.ceil, s3e, a.cells)
    ext = extent_rows(a.ceil, a.diag6, s3e, a.cells, a.cells6 if a.diag6 else None)
    a.out.mkdir(parents=True, exist_ok=True)
    rows.to_csv(a.out / "item_rows.csv", index=False)
    arows.to_csv(a.out / "align_rows.csv", index=False)
    ext.to_csv(a.out / "extent_rows.csv", index=False)
    (a.out / "rows_checks.json").write_text(json.dumps(chk, indent=1))
    print(f"{len(rows)} item rows, {len(arows)} alignment rows, {len(ext)} extent rows; checks {chk}")
    return 0 if not chk["no_reference_row"] and chk["max_abs_v_carve_diff"] < 1e-6 and chk["max_abs_hidden_diff"] < 1e-6 else 1


if __name__ == "__main__":
    sys.exit(main())
