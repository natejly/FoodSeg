"""s3f_vsil: the oracle cells of V_sil and the pruning rule of amendment A2 item 4 (docs/S3D_FIT.md 0.13 (c), (d)).  They use the truth (TRUE x ORACLE, SAM x ORACLE) and are never candidates.

    python -u -m eval.s3f_vsil run    --cells results/s3deasy/inputs/cells_stock_T0.tsv --root ROOT --out DIR [--workers 4] [--only TAGS] [--scenes a,b] [--limit N] [--align DIR]
    python -u -m eval.s3f_vsil rows   --out DIR --item-rows results/s3deasy/item_rows.csv --rows-out results/s3dfit/stage2 [--cells ...] [--root ROOT]
    python -u -m eval.s3f_vsil tables --rows-out results/s3dfit/stage2 [--ceil results/s3dfit/ceil] [--B 10000]
    python -u -m eval.s3f_vsil prune  --rows-out results/s3dfit/stage2 [--ceil results/s3dfit/ceil] [--vsil-in]

`run`: one unit = one group (scene, mask source) = its cells of stage 1a (`s3dfit_ceil_run.t0_cells`: GT masks at B and NP, the chain's masks at B; both sensors).  Per cell, under the S-arm guard of the mask source: the run, the item,
the carve run and F recomputed (`s3f_core.f_occupancy`); under the oracle guard: the true solid and the registration of the carve run (as `s3dfit_ceil_run.cell_record`); V_sil of the true solid and of every saved oracle
placement of stage 1a (7 and 8 parameters, local -> true frame -> run frame).  Output `<out>/vsil/<celltag>/<scene>.json` (atomic, resumable).  `rows`: the item rows in the stage-1a format (arms TRUE|V_sil, SAM|V_sil,
SAMbest|V_sil, SAM8|V_sil, and the references with `f`), the checks (the recomputed F against the committed `f` row of the earlier track to 1e-6 mL on every cell that has one).  `tables`: Q1 / Q2 with the new arms
next to the stage-1a arms.  `prune`: the pruning rule and the final candidate list, `pruning.json` and `candidates.json`.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3dfit_ceil as C
from eval import s3dfit_ceil_rows as CR
from eval import s3dfit_ceil_run as RUN
from eval import s3dfit_ceil_score as SCORE
from eval import s3dfit_data as D
from eval import s3f_core as K

TOL_F = 1e-6                                                      # mL: the recomputed F against the committed `f` row
COMPS = ("V_close", "V_tight", "V_mesh", "V_sil")
VSIL_ARMS = ("TRUE|V_sil", "SAM|V_sil", "SAMbest|V_sil", "SAM8|V_sil")
LOCAL_ALIGN = Path("/home/nate/data/foodseg_main/s3dfit/ceil/align")


# ------------------------------------------------------------------------------------------------------------------------------ one group
def work_group(pl: dict) -> str:
    scene, masks, root, out = pl["scene"], pl["masks"], Path(pl["root"]), Path(pl["out"])
    cells = pl["cells"]
    for c in cells:
        K.check_dev(c)
    todo = [c for c in cells if not (out / "vsil" / c["celltag"] / f"{scene}.json").exists()]
    if not todo:
        return f"{masks}/{scene}: skipped"
    iid = K.item_id_of(cells[0], root)
    align = K.jload(Path(pl["align_dir"]) / masks / f"{scene}.json")
    cache = K.LayeredCache(out / "solidcache_local", root / "s3dfit" / "solidcache")
    tdir = K.truth_dir(cells[0], root)
    true = None
    msgs = []
    for c in todo:
        t0 = time.time()
        stock = K.stock_root(c, root)
        with K.NoTruth(), K.scope(masks, f"vsil inputs {c['celltag']} {scene}") as g1:
            cell = D.load_cell(stock, c["celltag"], scene, iid)
            fg, fdiag = K.f_occupancy(cell.run1, cell.item, masks, c["scan_dir"], iid)
            sf = K.same_frame(cell)
        rec: dict = {"celltag": c["celltag"], "scene": scene, "sensor": c["sensor"], "rung": c["rung"], "masks": masks, "capture": c["capture"], "iid": int(iid), "dirs": cell.dirs, "same_frame": sf, "f": fdiag}
        with K.scope("oracle", f"vsil truth {c['celltag']} {scene}") as g2:
            if true is None:
                true = D.true_shape(tdir)
            carve = cell.carve
            R, t, info = K.registered(tdir, c["rung"], carve["dir"], carve["run"]["n"], carve["run"]["d"])
        rec["registration"] = info
        if fg is None:
            rec["vsil"] = {"why": fdiag.get("why")}
        else:
            n, d = carve["item"].n, carve["item"].d
            sol = true.solid_in_run(R, t)
            vt = {"V_sil": K.v_sil(sol, fg), "grid_share": K.v_sil(sol, fg.whole()) / sol.mesh_ml(n, d) if sol.mesh_ml(n, d) > 0 else None}
            views = {}
            for fid, v in sorted(align["views"].items()):
                if "iou" not in v:
                    continue
                ms = cache.load_key(v["mesh_key"])
                r = {"iou": v["iou"]}
                for tag in ("7", "8"):
                    src = v if tag == "7" else v.get("8")
                    if not src:
                        continue
                    A, b = np.asarray(src["A"], float), np.asarray(src["b"], float)
                    r[tag] = {"V_sil": K.v_sil(C.Solid(ms.F, ms.c0, ms.pitch, R.T @ A, R.T @ (b - t), order=1), fg)}
                views[fid] = r
            rec["vsil"] = {"TRUE": vt, "views": views}
        rec.update(leak_inputs=g1.receipt(), leak_oracle=g2.receipt(), seconds=round(time.time() - t0, 1))
        K.write_json(out / "vsil" / c["celltag"] / f"{scene}.json", rec)
        msgs.append(f"{c['celltag']} {rec['seconds']:.0f}s")
    return f"{masks}/{scene}: " + ", ".join(msgs)


# ------------------------------------------------------------------------------------------------------------------------------ rows and checks
def cell_arms(rec: dict) -> list[dict]:
    """The V_sil arms of one cell: TRUE|V_sil and, with at least 3 aligned views, SAM|V_sil (median), SAMbest|V_sil (the view stage 1a's SAMbest uses: the highest IoU, ties to the higher frame id) and SAM8|V_sil."""
    v = rec.get("vsil") or {}
    if "TRUE" not in v:
        return []
    out = [{"arm": "TRUE|V_sil", "volume_ml": v["TRUE"]["V_sil"], "n_meshes": None}]
    views = {fid: x for fid, x in v["views"].items() if "7" in x}
    if len(views) < CR.MIN_VIEWS:
        return out
    vals = [views[f]["7"]["V_sil"] for f in views]
    best = max(views, key=lambda f: (views[f]["iou"], f))
    med = float(np.median(vals))
    out.append({"arm": "SAM|V_sil", "volume_ml": med, "n_meshes": len(vals), "spread_pct": 100.0 * (max(vals) - min(vals)) / med if med else np.nan})
    out.append({"arm": "SAMbest|V_sil", "volume_ml": views[best]["7"]["V_sil"], "n_meshes": len(vals), "best_frame": best})
    v8 = [views[f]["8"]["V_sil"] for f in views if "8" in views[f]]
    if len(v8) >= CR.MIN_VIEWS:
        out.append({"arm": "SAM8|V_sil", "volume_ml": float(np.median(v8)), "n_meshes": len(v8)})
    return out


def build_rows(out, s3e: pd.DataFrame, cells: list[dict]) -> tuple[pd.DataFrame, dict]:
    out = Path(out)
    s3e = s3e.copy()
    s3e["gt_id"] = s3e["gt_id"].astype(float).astype(int)
    rows = []
    chk = {"n_cells": 0, "n_with_f": 0, "max_abs_f_diff_ml": 0.0, "worst_f_cell": None, "no_committed_f_row": [], "cells_without_f": [], "same_frame_failures": [], "no_reference_row": [], "dirty_receipts": [],
           "grid_share_min": None, "grid_share_median": None}
    shares = []
    for c in cells:
        p = out / "vsil" / c["celltag"] / f"{c['scene']}.json"
        rec = K.jload(p)
        ref = s3e[(s3e["celltag"] == c["celltag"]) & (s3e["scene"] == c["scene"])]
        base = ref[ref["arm"] == "stock|stock"]
        if base.empty:
            chk["no_reference_row"].append(f"{c['celltag']}/{c['scene']}")
            continue
        meta = base.iloc[0]
        chk["n_cells"] += 1
        for r in (rec["leak_inputs"], rec["leak_oracle"]):
            from eval import s3dfit_leak as OL
            from eval import s3deasy_leak as GL
            ok = OL.audit_receipt(r)["ok"] if r.get("masks") == "oracle" else GL.audit_receipt(r, r.get("masks"))["ok"]
            if not ok:
                chk["dirty_receipts"].append(f"{c['celltag']}/{c['scene']}")
        if not rec["same_frame"]["same"]:
            chk["same_frame_failures"].append(f"{c['celltag']}/{c['scene']}")
        fr = ref[ref["arm"] == "f"]
        f_new = (rec.get("f") or {}).get("f_ml")
        if f_new is None:
            chk["cells_without_f"].append(f"{c['celltag']}/{c['scene']}: {(rec.get('f') or {}).get('why')}")
        else:
            chk["n_with_f"] += 1
            if fr.empty or not np.isfinite(float(fr.iloc[0]["volume_ml"])):
                chk["no_committed_f_row"].append(f"{c['celltag']}/{c['scene']}")
            else:
                dd = abs(float(f_new) - float(fr.iloc[0]["volume_ml"]))
                if dd > chk["max_abs_f_diff_ml"]:
                    chk["max_abs_f_diff_ml"], chk["worst_f_cell"] = dd, f"{c['celltag']}/{c['scene']}"
        g = ((rec.get("vsil") or {}).get("TRUE") or {}).get("grid_share")
        if g is not None:
            shares.append(g)
        for r in ref[ref["arm"].isin(list(CR.REFS) + ["f"])].to_dict("records"):
            rows.append({k: r.get(k) for k in CR.META})
        for a in cell_arms(rec):
            row = {k: meta.get(k) for k in CR.META}
            row.update(arm=a["arm"], kind="oracle", volume_ml=a["volume_ml"], n_meshes=a.get("n_meshes"), note="")
            row.update({k: a.get(k) for k in CR.EXTRA})
            rows.append(row)
    if shares:
        chk["grid_share_min"], chk["grid_share_median"] = float(np.min(shares)), float(np.median(shares))
    chk["ok"] = bool(chk["max_abs_f_diff_ml"] <= TOL_F and not chk["same_frame_failures"] and not chk["dirty_receipts"] and not chk["no_reference_row"])
    return pd.DataFrame(rows), chk


# ------------------------------------------------------------------------------------------------------------------------------ tables and the pruning rule
def combined(ceil: Path, vsil_rows: pd.DataFrame) -> pd.DataFrame:
    base = pd.read_csv(Path(ceil) / "item_rows.csv", low_memory=False)
    both = pd.concat([base, vsil_rows], ignore_index=True)
    return both.drop_duplicates(subset=["scene", "sensor", "masks", "rung", "arm"], keep="first").reset_index(drop=True)


Q1V = SCORE.REFS + ["f", "TRUE|V_close", "TRUE|V_tight", "TRUE|V_mesh", "TRUE|V_sil"]
Q2V = SCORE.REFS + ["f"] + [f"{p}|{q}" for p in ("SAM", "SAMbest", "SAM8") for q in ("aligned", "V_close", "V_mesh", "V_sil")]


def make_tables(rows: pd.DataFrame, B: int) -> pd.DataFrame:
    return pd.concat([SCORE.table(rows, "Q1v", Q1V, B), SCORE.table(rows, "Q2v", Q2V, B)], ignore_index=True)


def score_of(M, j: int) -> float:
    return float(max(np.median(M.ape[M.sensor == s, j]) for s in M.sensors()))


def pruning_rule(rows: pd.DataFrame, comps=COMPS, masks: str = "gt", rung: str = "B") -> dict:
    """A2 item 4: a composition whose TRUE x ORACLE score (the worse sensor's median absolute percentage error, point estimate; GT masks, rung B, all 46 items, population all) is STRICTLY above the score of plane|stock on
    the same paired rows is not a candidate (it stays a read-out)."""
    out = {}
    for comp in comps:
        arm = f"TRUE|{comp}"
        M, info = SCORE.matrix(rows, masks, rung, ["plane|stock", arm], False, "all")
        if M is None:
            out[comp] = {"status": "missing", **info, "pruned": None}
            continue
        j, jp = M.name_idx[arm], M.name_idx["plane|stock"]
        sc, sp = score_of(M, j), score_of(M, jp)
        out[comp] = {"status": "ok", "true_oracle_score": sc, "plane_score": sp, "n_items": info["items_kept"], "n_dropped": info["items"] - info["items_kept"], "pruned": bool(sc > sp)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("run", "rows", "tables", "prune"))
    ap.add_argument("--cells", type=Path, default=Path("results/s3deasy/inputs/cells_stock_T0.tsv"))
    ap.add_argument("--root", default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--align", type=Path, default=None, help="the stage-1a alignments (default <root>/s3dfit/ceil/align, else the local copy)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--nice", type=int, default=10)
    ap.add_argument("--only", default="")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--shard", default="0/1", help="i/n: the groups i, i + n, ... (one shard per task of a cluster array)")
    ap.add_argument("--item-rows", type=Path, default=Path("results/s3deasy/item_rows.csv"))
    ap.add_argument("--rows-out", type=Path, default=Path("results/s3dfit/stage2"))
    ap.add_argument("--ceil", type=Path, default=Path("results/s3dfit/ceil"))
    ap.add_argument("--B", type=int, default=10_000)
    a = ap.parse_args(argv)
    root = K.mirror_root(a.root)
    if a.mode == "run":
        cells = [c for c in RUN.t0_cells(K.read_cells(a.cells, root))]
        for c in cells:
            K.check_dev(c)
        if a.only:
            cells = [c for c in cells if c["celltag"] in set(a.only.split(","))]
        if a.scenes:
            p = Path(a.scenes)
            keep = set(p.read_text().split()) if p.is_file() else set(a.scenes.split(","))
            cells = [c for c in cells if c["scene"] in keep]
        align_dir = a.align or (root / "s3dfit" / "ceil" / "align" if (root / "s3dfit" / "ceil" / "align").is_dir() else LOCAL_ALIGN)
        units = [(f"{g[0]['masks']}/{g[0]['scene']}", {"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(root), "out": str(a.out), "align_dir": str(align_dir)}) for g in RUN.groups_of(cells)]
        units = K.take_shard(units, a.shard)
        if a.limit:
            units = units[: a.limit]
        done, failed = K.run_units(units, work_group, a.workers, a.out / "vsil_log.txt", a.nice)
        print(f"vsil: {done} groups done, {failed} failed")
        return 1 if failed else 0
    ro = Path(a.rows_out)
    ro.mkdir(parents=True, exist_ok=True)
    if a.mode == "rows":
        cells = RUN.t0_cells(K.read_cells(a.cells, root))
        rows, chk = build_rows(a.out, pd.read_csv(a.item_rows, low_memory=False), cells)
        rows.to_csv(ro / "vsil_rows.csv", index=False)
        (ro / "vsil_checks.json").write_text(json.dumps(chk, indent=1))
        print(f"{len(rows)} rows; checks ok={chk['ok']} max |f diff| {chk['max_abs_f_diff_ml']:.3g} mL, cells {chk['n_cells']}, with F {chk['n_with_f']}")
        return 0 if chk["ok"] else 1
    rows = combined(a.ceil, pd.read_csv(ro / "vsil_rows.csv", low_memory=False))
    if a.mode == "tables":
        make_tables(rows, a.B).to_csv(ro / "vsil_tables.csv", index=False)
        print("tables written to", ro / "vsil_tables.csv")
        return 0
    from eval import s3f_score as SS
    pr = pruning_rule(rows)
    vsil_ok = pr["V_sil"].get("pruned") is False
    cand = SS.candidate_list(vsil_ok)
    (ro / "pruning.json").write_text(json.dumps({"rule": "A2 item 4: a composition whose TRUE x ORACLE score (GT masks, rung B, T0, all items) is above plane closing's score on the same rows is not a candidate",
                                                 "context": "GT masks, rung B, T0, all 46 items, population all", "compositions": pr, "v_sil_is_candidate": bool(vsil_ok)}, indent=1))
    (ro / "candidates.json").write_text(json.dumps(cand, indent=1))
    print(json.dumps({k: {x: v for x, v in d.items() if x in ("true_oracle_score", "plane_score", "pruned", "n_items")} for k, d in pr.items()}), "\nV_sil is a candidate:", vsil_ok, "-", cand["n_candidates"], "candidates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
