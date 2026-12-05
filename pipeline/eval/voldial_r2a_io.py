"""voldial_r2a_io: the data side of round 2a (docs/VOL_DIAL.md A4 and the readings under it): the F5 knob-set frames, the F9 re-runs, the four real cells (guard G3) and the verification of the offline formulas
against the re-runs.  numpy / pandas only.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import voldial_r2a as R
from eval import voldial_score as VS

F5_SETS = [(m, v) for m in R.MK_GRID for v in R.VF_GRID if not (m == 1.0 and v == R.VOTE_STOCK)]       # the eleven non-stock knob sets (A4: eight, A6: three more at margin factor 0.25)
G3_POINTS = VS.G3_POINTS


def f5_name(mk: float, vf: float) -> str:
    return R.knob_label(mk=mk, vf=vf)


# ------------------------------------------------------------------------------------------------------------------------------ F5 frames and F9 re-runs
def f5_frames(items_r2a: pd.DataFrame, capture: str, T_stock: pd.DataFrame, masks: str = "gt") -> tuple[pd.DataFrame, dict, dict]:
    """The term frames of the F5 knob sets (the eleven of A4 and A6; sets without rows are skipped) of a capture plus the stock frame, aligned on the same rows.  Returns (stock frame, {(mk, vf): frame}, info)."""
    frames = {"stock": T_stock}
    for mk, vf in F5_SETS:
        name = f5_name(mk, vf)
        sub = items_r2a[(items_r2a["knob"] == name) & (items_r2a["capture"] == capture) & (items_r2a["masks"] == masks)]
        if not len(sub):
            continue
        frames[name] = R.term_frame(items_r2a, capture, masks, name)
    if len(frames) == 1:
        return T_stock, {}, {"sets": 0, "dropped": 0}
    al, dropped = R.align(frames)
    if not len(al["stock"]):
        raise ValueError(f"no row of {capture} is present in the stock frame and in every F5 knob-set frame ({sorted(frames)}): cells are missing (collect with --lists and read missing_cells)")
    out = {(1.0, R.VOTE_STOCK): al["stock"]}
    for mk, vf in F5_SETS:
        name = f5_name(mk, vf)
        if name in al:
            out[(mk, vf)] = al[name]
    return al["stock"], out, {"sets": len(out) - 1, "dropped": int(dropped), "rows": len(al["stock"])}


def f9_reruns(items_by_k: dict[float, pd.DataFrame], capture: str) -> dict[float, dict]:
    """{k: {(sensor, scene, gt_id): re-run plane-closing volume}} of one capture from the collected wrapper cells (`v_plane` of the stock knob set, ground-truth masks, rung B)."""
    out = {}
    for k, d in items_by_k.items():
        d = d[(d["capture"] == capture) & (d["masks"] == "gt") & (d["rung"] == "B")]
        out[k] = {(r.sensor, r.scene, int(r.gt_id)): float(r.v_plane) for r in d.itertuples() if np.isfinite(r.v_plane)}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the four real cells (guard G3)
REAL_ITEMS = ("kiwi", "sweet potato")


def real_truth(real_cells_csv: Path) -> pd.DataFrame:
    """The four item-scan cells and their weighed truth (the 'all' frames rows of results/corrfit_real/real_cells.csv)."""
    d = pd.read_csv(real_cells_csv).astype({"n": str})
    d = d[d["n"] == "all"]
    return d[["scan", "item", "truth_ml", "stock_ml", "carve_ml", "plane_ml", "envelope_ml", "stock_err_pct"]].reset_index(drop=True)


def read_real_run(runs_dir: Path, scan: str, mode: str, knob: str) -> dict | None:
    fs = sorted(Path(runs_dir).glob(f"{scan}*__nall_p0_{mode}__{knob}.json"))
    if not fs:
        return None
    j = json.loads(fs[0].read_text())
    return None if "error" in j else j


def real_frame(runs_dir: Path, truth: pd.DataFrame, knob: str) -> pd.DataFrame | None:
    """A term frame of the four real cells under one knob set from the real runs (`eval.voldial_run real`: auto = the stock gate, carve = forced): the same columns as a round-1 frame, so that every offline
    configuration can be evaluated on them.  None if a run is missing."""
    rows = []
    for _, t in truth.iterrows():
        a, c = read_real_run(runs_dir, t["scan"], "auto", knob), read_real_run(runs_dir, t["scan"], "carve", knob)
        if a is None or c is None:
            return None
        ia = {i["name"]: i for i in a["items"]}
        ic = {i["name"]: i for i in c["items"]}
        if t["item"] not in ia or t["item"] not in ic:
            return None
        x, y = ia[t["item"]], ic[t["item"]]
        raw, model, hid = y.get("carve_raw_ml"), y.get("carve_model_ml"), y.get("hidden_ml")
        rows.append({"scene": f"{t['scan']}:{t['item']}", "item_id": 0, "gt_id": len(rows), "sensor": "real", "capture": "all", "category": t["item"], "object": t["item"], "true_vol_ml": float(t["truth_ml"]),
                     "gate_used": bool((a.get("gate") or {}).get("used")), "v_stock": x["volume_ml"], "v_carve": y.get("volume_carved_ml") if y.get("volume_carved_ml") is not None else x["volume_ml"],
                     "v_plane": x.get("volume_plane_ml"), "v_env": x.get("volume_envelope_ml"), "x_height_med_mm": x.get("height_med_mm"),
                     "b2_carve_raw_ml": raw if raw is not None else np.nan, "b2_shell": (model - raw) if (model is not None and raw is not None) else 0.0,
                     "b2_hidden_model": -(hid or 0.0)})
    return pd.DataFrame(rows)


def real_configs(frames: dict[str, pd.DataFrame]) -> R.Cfgs | None:
    """Every offline configuration (and the F5 ones) on the four real cells; frames[knob name] from real_frame, 'stock' required."""
    if "stock" not in frames:
        return None
    T = frames["stock"]
    C, _ = R.build_single(T, {(1.0, R.VOTE_STOCK): T, **{(mk, vf): frames[f5_name(mk, vf)] for mk, vf in F5_SETS if f5_name(mk, vf) in frames}} if len(frames) > 1 else None)
    return C


def g3_table(C: R.Cfgs, T: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    """Guard G3 for configurations: the absolute error (in %) of each of the four real cells against the weighed truth under the configuration and under the stock gate; passes when no cell is worse than stock by
    more than 2 points."""
    rows = []
    truth = T["true_vol_ml"].to_numpy(float)
    stock = 100.0 * np.abs(C.vols[R.STOCK_NAME] - truth) / truth
    for n in names:
        if n not in C.vols:
            rows.append({"config": n, "g3": None, "note": "not computable on the real cells"})
            continue
        ape = 100.0 * np.abs(C.vols[n] - truth) / truth
        worse = ape - stock
        r = {"config": n, "g3": bool((worse <= G3_POINTS + 1e-12).all()), "worst_excess_points": float(worse.max()), "note": ""}
        for i, cell in enumerate(T["scene"]):
            r[f"ape_{cell}"] = float(ape[i])
            r[f"stock_{cell}"] = float(stock[i])
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------------ verification of the offline formulas against the re-runs
def _key(d: pd.DataFrame) -> pd.Series:
    return d["capture"].astype(str) + "|" + d["sensor"].astype(str) + "|" + d["scene"].astype(str) + "|" + d["gt_id"].astype(float).astype(int).astype(str)


STOCK_COMPARE_COLS = ("v_stock", "v_carve", "v_plane", "v_env", "b_carve_raw_ml", "b_shell", "b_hidden_model", "b2_carve_raw_ml", "b2_shell", "b2_hidden_model", "b_total_ml", "b2_total_ml")


def verify_stock_identity(items_r2a: pd.DataFrame, items_r1: pd.DataFrame) -> dict:
    """The stock knob set re-run in batch r2a (verification sample) against round 1: the largest absolute difference per column over all matched rows."""
    a = items_r2a[(items_r2a["knob"] == "stock") & (items_r2a["masks"] == "gt") & (items_r2a["rung"] == "B")]
    b = items_r1[(items_r1["knob"] == "stock") & (items_r1["masks"] == "gt") & (items_r1["rung"] == "B")]
    a = a.assign(_k=_key(a)).set_index("_k")
    b = b.assign(_k=_key(b)).set_index("_k")
    common = a.index.intersection(b.index)
    out = {"rows_r2a": int(len(a)), "rows_matched": int(len(common)), "columns": {}}
    for c in STOCK_COMPARE_COLS:
        if c in a.columns and c in b.columns:
            x, y = a.loc[common, c].astype(float), b.loc[common, c].astype(float)
            both = np.isfinite(x) & np.isfinite(y)
            out["columns"][c] = {"max_abs": float(np.abs(x - y)[both].max()) if both.any() else 0.0, "nan_mismatch": int((np.isfinite(x) != np.isfinite(y)).sum())}
    out["max_abs"] = max([v["max_abs"] for v in out["columns"].values()] + [0.0])
    out["gate_mismatch"] = int((a.loc[common, "gate_used"].astype(bool) != b.loc[common, "gate_used"].astype(bool)).sum())
    return out


def verify_f34(items_r2a: pd.DataFrame, items_r1: pd.DataFrame, knob: str, hs: float, ss: float, mk: float | None = None, vf: float | None = None, base_knob: str | None = None) -> dict:
    """The offline formula against the re-run of a verification knob set: for every row of the re-run, V(h, s) from the stored terms of the BASE knob set (round 1's stock rows, or the rows of the F5 knob set
    `base_knob` in the same batch for the combined set) versus the re-run's forced-carve volume `v_carve` and shell-corrected stock volume `v_stock`."""
    rr = items_r2a[(items_r2a["knob"] == knob) & (items_r2a["masks"] == "gt") & (items_r2a["rung"] == "B")]
    src = items_r2a if base_knob else items_r1
    out = {"knob": knob, "rows": int(len(rr)), "max_abs_carve": float("nan"), "max_abs_stock": float("nan"), "max_rel_carve": float("nan"), "rows_compared": 0}
    dc, ds, dr = [], [], []
    for cap in sorted(set(rr["capture"])):
        T = R.term_frame(src, cap, "gt", base_knob or "stock")
        Tr = R.term_frame(rr, cap, "gt", knob)
        al, _ = R.align({"t": T, "r": Tr})
        T, Tr = al["t"], al["r"]
        if not len(T):
            continue
        v = R.carve_f34(T, hs, ss)
        dc.append(np.abs(v - Tr["v_carve"].to_numpy(float)))
        dr.append(np.abs(v - Tr["v_carve"].to_numpy(float)) / Tr["v_carve"].to_numpy(float))
        ds.append(np.abs(R.gate_with(T, v) - Tr["v_stock"].to_numpy(float)))
    if dc:
        dc, ds, dr = np.concatenate(dc), np.concatenate(ds), np.concatenate(dr)
        out.update(max_abs_carve=float(dc.max()), max_abs_stock=float(ds.max()), max_rel_carve=float(dr.max()), rows_compared=int(len(dc)))
    return out


def verify_f9(items_f9: pd.DataFrame, items_r1: pd.DataFrame, k: float) -> dict:
    """The offline F9 formula against the wrapper re-run at scale k: `v_plane` (and `v_stock` of the shipped gate), the floored rows apart (for them the re-run is the reference when 0 < k < 1)."""
    out = {"k": k, "rows": int(len(items_f9)), "max_abs_plane": float("nan"), "max_abs_plane_unfloored": float("nan"), "max_abs_stock": float("nan"), "rows_floored": 0, "rows_compared": 0}
    dp, dpu, ds, nf = [], [], [], 0
    for cap in sorted(set(items_f9["capture"])):
        T = R.term_frame(items_r1, cap, "gt", "stock")
        Tr = R.term_frame(items_f9, cap, "gt", "stock")
        al, _ = R.align({"t": T, "r": Tr})
        T, Tr = al["t"], al["r"]
        if not len(T):
            continue
        fl = R.floored_rows(T)
        v = R.plane_k(T, k, None)
        got = Tr["v_plane"].to_numpy(float)
        d = np.abs(np.where(np.isfinite(v), v, got) - got)
        dp.append(d)
        dpu.append(d[~fl])
        nf += int(fl.sum())
        vs = R.gate_with(T, T["v_stock"].to_numpy(float), np.where(np.isfinite(v), v, got))
        ds.append(np.abs(vs - Tr["v_stock"].to_numpy(float)))
    if dp:
        dp, dpu, ds = np.concatenate(dp), np.concatenate(dpu), np.concatenate(ds)
        out.update(max_abs_plane=float(dp.max()), max_abs_plane_unfloored=float(dpu.max()) if len(dpu) else 0.0, max_abs_stock=float(ds.max()), rows_floored=nf, rows_compared=int(len(dp)))
    return out


def verify_f5_plane(items_r2a: pd.DataFrame, items_r1: pd.DataFrame) -> dict:
    """F5 does not touch plane closing: `v_plane` and `v_env` of every F5 cell must equal round 1's (and `v_stock` of the plane-path items)."""
    f5 = {f5_name(m, v) for m, v in F5_SETS}
    a = items_r2a[items_r2a["knob"].isin(f5) & (items_r2a["masks"] == "gt") & (items_r2a["rung"] == "B")]
    b = items_r1[(items_r1["knob"] == "stock") & (items_r1["masks"] == "gt") & (items_r1["rung"] == "B")]
    b = b.assign(_k=_key(b)).set_index("_k")
    a = a.assign(_k=_key(a))
    a = a[a["_k"].isin(b.index)]
    out = {"rows": int(len(a)), "per_knob": {}}
    worst = 0.0
    for kn, g in a.groupby("knob"):
        ref = b.loc[g["_k"]]
        dp = float(np.nanmax(np.abs(g["v_plane"].to_numpy(float) - ref["v_plane"].to_numpy(float))))
        de = float(np.nanmax(np.abs(g["v_env"].to_numpy(float) - ref["v_env"].to_numpy(float))))
        pp = ~g["gate_used"].astype(bool).to_numpy() & ~ref["gate_used"].astype(bool).to_numpy()
        ds = float(np.nanmax(np.abs(g["v_stock"].to_numpy(float)[pp] - ref["v_stock"].to_numpy(float)[pp]))) if pp.any() else 0.0
        gm = int((g["gate_used"].astype(bool).to_numpy() != ref["gate_used"].astype(bool).to_numpy()).sum())
        out["per_knob"][kn] = {"rows": int(len(g)), "max_abs_plane": dp, "max_abs_env": de, "max_abs_stock_plane_path": ds, "gate_changed_rows": gm}
        worst = max(worst, dp, de, ds)
    out["max_abs"] = worst
    return out
