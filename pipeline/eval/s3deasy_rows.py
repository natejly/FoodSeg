"""s3deasy_rows: the item rows of docs/S3D_EASY.md: one row per item x sensor x mask source x rung x arm, joined to the true volume, the category of the SCENE and the round-1 baselines.

    python -m eval.s3deasy_rows --items results/voldial/round1/r1_items.csv --split results/voldial/easy_split_v2.tsv --fits FITS --oext OEXT --out results/s3deasy/item_rows.csv [--checks results/s3deasy/checks/rows_checks.json]

Inputs: the round-1 rows (`r1_items.csv`: the scored single-owner DEV rows at T0, stock knobs; truth and the baselines live here and ONLY here), the split file (scene -> object -> category; the category of a row is its
SCENE's category, never the pipeline's item name: some chain-mask rows are named `food`), the fit JSONs (`eval.s3deasy_fit_run --mode fit`) and the oracle JSONs (`--mode oext`).

Columns: scene, gt_id (the true item), item_id (the pipeline instance: equal to gt_id for GT masks), category, object, sensor (ip, v3b), masks (gt, sam), rung (B, P, NP), arm, kind, volume_ml, true_vol_ml, n_meshes, n_views,
frames_used, fallback, note, flagged, gt_convexity, v_stock, v_carve, v_plane, v_env, hidden_ml, celltag.  Kinds:
    baseline   plane|stock (v_plane), carve|stock (v_carve), stock|stock (v_stock; the shipped gate), blend|w0.75 (the log-blend of plane and carve, `voldial_r2a.log_blend`): volumes of round 1, not recomputed;
               a missing carve / plane volume is replaced by the stock volume, as `voldial_r2a.gen_f2` does
    S          S_ext, S_fuse, S_mid, S_hid: the candidates of the rule (their blends with plane closing are formed by the scorer)
    ref        S_raw, f: reference rows (no extent matching; no SAM 3D), never candidates
    oracle     O_ext (amendment A2, this track), O_hid1, O_hid2, O_plane, O_hid1c, O_hid2c (stage 1, `eval.s3deasy_ceiling`, GT masks): they use the truth and select nothing
Checks written with the rows (and enforced: a failed check stops the build): the fits' own recomputation of `v_carve` and of the hidden-volume model against round 1 (1e-6 mL), the true volume of the oracle JSON against
round 1, the category of every row against the scene's, every receipt of the leak guard audited again offline (eval.s3deasy_leak.audit_receipt), no TEST scene.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_ceiling as C
from eval import s3deasy_leak as L
from eval import voldial_r2a as R
from eval import voldial_score as VS

CONVEX_CUT = 0.8411
S_ARMS = ("S_ext", "S_fuse", "S_mid", "S_hid")
REF_ARMS = ("S_raw", "f")
COLS = ["scene", "gt_id", "item_id", "category", "object", "sensor", "masks", "rung", "arm", "kind", "volume_ml", "true_vol_ml", "n_meshes", "n_views", "frames_used", "fallback", "note", "flagged", "gt_convexity",
        "v_stock", "v_carve", "v_plane", "v_env", "hidden_ml", "celltag"]
FLAGGED = C.FLAGGED
TOL_MATCH = 1e-6


def load_split(path: Path) -> pd.DataFrame:
    sp = pd.read_csv(path, sep="\t")
    return sp


def scene_table(split: pd.DataFrame) -> dict[str, dict]:
    return {r.scene_id: {"category": r.category, "object": r.object, "split": r.split} for r in split.itertuples()}


def r1_frame(items: pd.DataFrame, capture: str = "T0") -> pd.DataFrame:
    """The scored single-owner DEV rows of round 1 at one capture, stock knobs: GT masks at rungs B, P, NP and the chain's masks at rung B, both sensors; one row per (masks, rung, sensor, scene, gt item)."""
    d = items[(items["capture"] == capture) & (items["knob"] == "stock") & (((items["masks"] == "gt") & items["rung"].isin(["B", "P", "NP"])) | ((items["masks"] == "sam") & (items["rung"] == "B")))]
    d, _ = VS.prepare(d, "DEV")
    d = d.copy()
    d["gt_id"] = d["gt_id"].astype(float).astype(int)
    d["item_id"] = d["item_id"].astype(float).astype(int)
    if d.duplicated(["masks", "rung", "sensor", "scene", "gt_id"]).any():
        raise ValueError("duplicate (masks, rung, sensor, scene, gt item) rows in the round-1 rows")
    return d.reset_index(drop=True)


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return np.nan
    return v if np.isfinite(v) else np.nan


def baseline_volumes(r: pd.Series) -> dict[str, float]:
    vs, vc, vp = _num(r["v_stock"]), _num(r["v_carve"]), _num(r["v_plane"])
    vc, vp = (vc if np.isfinite(vc) else vs), (vp if np.isfinite(vp) else vs)
    return {"stock|stock": vs, "carve|stock": vc, "plane|stock": vp, "blend|w0.75": float(R.log_blend(np.array([vp]), np.array([vc]), 0.75)[0])}


def build_rows(r1: pd.DataFrame, scenes: dict[str, dict], fits: list[dict], oexts: list[dict], items_full: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """The item rows and the checks.  `r1` = r1_frame(...); `fits` / `oexts` = the JSON dicts of eval.s3deasy_fit_run; `items_full` = the whole round-1 frame (for the stage-1 oracles O_hid*, GT masks)."""
    checks: dict = {"n_r1_rows": int(len(r1)), "category_mismatch": 0, "named_food_rows": int((r1["name"] == "food").sum()) if "name" in r1.columns else 0, "test_scene_rows": 0, "leak_receipts": {"checked": 0, "ok": 0, "bad": []},
                    "v_carve_max_abs_diff": 0.0, "hidden_ml_max_abs_diff": 0.0, "n_carve_compared": 0, "true_volume_max_abs_diff": 0.0, "fits_without_r1_row": [], "oracles_without_r1_row": [], "s_hid_without_r1_carve": []}
    for s in sorted(set(r1["scene"])):
        if scenes.get(s, {}).get("split") != "DEV":
            raise PermissionError(f"scene {s} is not a DEV scene of the split file: this track never reads a TEST row")
    key = {(r.masks, r.rung, r.sensor, r.scene, int(r.item_id)): r for r in r1.itertuples(index=False)}
    base = {}
    out: list[dict] = []

    def common(r) -> dict:
        sc = scenes[r.scene]
        if str(r.category) != str(sc["category"]):
            checks["category_mismatch"] += 1
        hm = _num(getattr(r, "b2_hidden_model", np.nan))
        return {"scene": r.scene, "gt_id": int(r.gt_id), "item_id": int(r.item_id), "category": sc["category"], "object": sc["object"], "sensor": r.sensor, "masks": r.masks, "rung": r.rung,
                "true_vol_ml": float(r.true_vol_ml), "flagged": bool(r.scene in FLAGGED), "gt_convexity": _num(r.gt_convexity), "v_stock": _num(r.v_stock), "v_carve": _num(r.v_carve), "v_plane": _num(r.v_plane),
                "v_env": _num(r.v_env), "hidden_ml": (-hm if np.isfinite(hm) else np.nan), "celltag": r.celltag}

    for r in r1.itertuples(index=False):
        c = common(r)
        base[(r.masks, r.rung, r.sensor, r.scene, int(r.item_id))] = c
        for arm, v in baseline_volumes(pd.Series(r._asdict())).items():
            out.append({**c, "arm": arm, "kind": "baseline", "volume_ml": v})
    for j in fits:                                                                                  # the S arms
        k = (j["masks"], j["rung"], j["sensor"], j["scene"], int(j["iid"]))
        c = base.get(k)
        if c is None:
            checks["fits_without_r1_row"].append(list(k))
            continue
        aud = L.audit_receipt(j.get("leak"), j["masks"])
        checks["leak_receipts"]["checked"] += 1
        checks["leak_receipts"]["ok"] += int(aud["ok"])
        if not aud["ok"]:
            checks["leak_receipts"]["bad"].append([j["celltag"], j["scene"], aud.get("why")])
        picked = ";".join(str(i) for i in j.get("frames_picked", []))
        for arm, a in (j.get("arms") or {}).items():
            kind = "S" if arm in S_ARMS else "ref"
            vol = a.get("volume_ml")
            note = a.get("why", "")
            if arm == "S_hid" and vol is not None and not np.isfinite(c["v_carve"]):           # 0.9.9: v_carve is round 1's forced-carve volume; without it the item has no S_hid
                vol, note = None, "round 1 has no forced-carve volume (v_carve) for this item"
                checks["s_hid_without_r1_carve"].append(list(k))
            row = {**c, "arm": arm, "kind": kind, "volume_ml": np.nan if vol is None else float(vol), "n_meshes": (None if arm == "f" else a.get("n", j.get("n_meshes"))),
                   "n_views": (a.get("n_views") if arm == "f" else j.get("n_views")),
                   "frames_used": (";".join(str(i) for i in a.get("frames", [])) if arm == "f" else picked), "fallback": a.get("fallback"), "note": note}
            out.append(row)
            if arm == "S_hid" and a.get("v_carve_ml") is not None and np.isfinite(c["v_carve"]):
                checks["n_carve_compared"] += 1
                checks["v_carve_max_abs_diff"] = max(checks["v_carve_max_abs_diff"], abs(a["v_carve_ml"] - c["v_carve"]))
                if np.isfinite(c["hidden_ml"]):
                    checks["hidden_ml_max_abs_diff"] = max(checks["hidden_ml_max_abs_diff"], abs(a["hidden_ml"] - c["hidden_ml"]))
    if fits:                                                                                         # round-1 rows (T0, GT masks B / P / NP, chain masks B) that no fit covers: counted, their items drop out of the contexts
        have = {(j["masks"], j["rung"], j["sensor"], j["scene"], int(j["iid"])) for j in fits}
        missing = [list(k) for k in base if k not in have]
        checks["r1_rows_without_fit"] = {"n": len(missing), "first": missing[:20]}
    for o in oexts:                                                                                  # the oracle O_ext
        k = (o["masks"] if "masks" in o else ("sam" if "_sam_" in o["celltag"] else "gt"), o["rung"], o["sensor"], o["scene"], int(o["iid"]))
        c = base.get(k)
        if c is None:
            checks["oracles_without_r1_row"].append(list(k))
            continue
        if o.get("v_true_ml") is not None:
            checks["true_volume_max_abs_diff"] = max(checks["true_volume_max_abs_diff"], abs(o["v_true_ml"] - c["true_vol_ml"]))
        aud = L.audit_receipt(o.get("leak"), "oracle")
        checks["leak_receipts"]["checked"] += 1
        checks["leak_receipts"]["ok"] += int(aud["ok"])
        if not aud["ok"]:
            checks["leak_receipts"]["bad"].append([o["celltag"], o["scene"], aud.get("why")])
        vol = o.get("volume_ml")
        out.append({**c, "arm": "O_ext", "kind": "oracle", "volume_ml": np.nan if vol is None else float(vol), "note": o.get("why", "")})
    if items_full is not None:                                                                       # the stage-1 oracles at GT masks
        for rung in ("B", "P", "NP"):
            try:
                T = C.term_frame(items_full, "T0", rung, "gt")
            except Exception:                                                                        # noqa: BLE001
                continue
            O = C.ceilings(T)
            for i, r in enumerate(T.itertuples(index=False)):
                c = base.get(("gt", rung, r.sensor, r.scene, int(r.gt_id)))
                if c is None:
                    continue
                for name, v in O.items():
                    if np.isfinite(v[i]):
                        out.append({**c, "arm": name, "kind": "oracle", "volume_ml": float(v[i])})
    df = pd.DataFrame(out)
    for col in COLS:
        if col not in df.columns:
            df[col] = np.nan
    df = df[COLS]
    checks["n_rows"] = int(len(df))
    checks["ok"] = bool(checks["category_mismatch"] == 0 and checks["leak_receipts"]["ok"] == checks["leak_receipts"]["checked"] and checks["v_carve_max_abs_diff"] <= TOL_MATCH and checks["hidden_ml_max_abs_diff"] <= TOL_MATCH
                        and checks["true_volume_max_abs_diff"] <= TOL_MATCH)
    return df, checks


def load_json_dir(d: Path | None) -> list[dict]:
    if d is None or not Path(d).exists():
        return []
    return [json.loads(p.read_text()) for p in sorted(Path(d).glob("*/*.json")) if not p.parent.name.startswith("_")]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--items", type=Path, default=Path("results/voldial/round1/r1_items.csv"))
    ap.add_argument("--split", type=Path, default=Path("results/voldial/easy_split_v2.tsv"))
    ap.add_argument("--fits", type=Path, required=True)
    ap.add_argument("--oext", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--checks", type=Path, default=None)
    ap.add_argument("--scenes", default="", help="restrict to these scenes (a dry run on two scenes)")
    a = ap.parse_args(argv)
    items = pd.read_csv(a.items, low_memory=False)
    r1 = r1_frame(items)
    fits, oexts = load_json_dir(a.fits), load_json_dir(a.oext)
    if a.scenes:
        keep = set(a.scenes.split(","))
        r1, items = r1[r1["scene"].isin(keep)].reset_index(drop=True), items[items["scene"].isin(keep)]
        fits, oexts = [j for j in fits if j["scene"] in keep], [j for j in oexts if j["scene"] in keep]
    df, checks = build_rows(r1, scene_table(load_split(a.split)), fits, oexts, items)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False, float_format="%.10g")
    chk = a.checks or a.out.with_name("rows_checks.json")
    chk.write_text(json.dumps(checks, indent=1, default=float))
    print(f"{len(df)} rows -> {a.out}; fits {len(fits)}, oracles {len(oexts)}; checks ok = {checks['ok']}: {json.dumps({k: v for k, v in checks.items() if k not in ('fits_without_r1_row', 'oracles_without_r1_row')}, default=float)[:600]}")
    return 0 if checks["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
