"""s3deasy_test_rows: the TEST rows of the second TEST event (docs/S3D_EASY.md A3, A3.w, A4, A4.w): the join of the TEST fit JSONs (`eval.s3deasy_fit_run --split TEST`) with the first event's per-item file.

    python -m eval.s3deasy_test_rows --fits $S/s3deasy/test/fits --first results/voldial/test/test_arm_volumes.csv --split results/voldial/easy_split_v2.tsv \\
        --sam-items results/s3deasy/test_inputs/sam_items_T0_test.csv --freeze results/s3deasy/frozen_s3d.json --out results/s3deasy/test_rows.csv [--checks results/s3deasy/checks/test_rows_checks.json]

One output row per row of the first event's file at T0, rung B (28 scenes x 2 sensors x 2 mask sources = 112): the key (scene, gt_id, sensor, masks), the item id, the category of the SCENE (`easy_split_v2.tsv`, never the row's), the
S volumes of the cell (S_fuse, f, S_hid and S_mid = (S_fuse + f) / 2), the arms of the freeze (T1 = log-blend of S_mid with plane closing C2 at weight 0.75 on plane closing, T2 = S_hid, T3 = S_mid: read from the freeze file) and
the first event's C1, C2, R0 (copied; the scorer compares them again with the first event's file).  It holds NO true volume and no error: the first event's file is read with `usecols` that do not name `true_vol_ml`, and the truth
enters only the scoring step.  An item whose cell has fewer than 3 usable meshes has no S value (S_fuse, S_mid, S_hid, T1, T2, T3 empty, `has_S` False; counted); f does not need meshes and is kept.  S_hid is dropped, as in the DEV
rows, where the first event's file has no forced-carve volume (`v_carve`) for the item.

Checks written with the rows (and enforced: a failed check stops the build): the fits are TEST fits of this freeze (split TEST, `freeze_sha256` equal to the freeze file's), no scene is a DEV scene or in the sealed block, every first-event
row has exactly one fit (the join key is scene, masks, sensor, item id; for the chain's masks the item id equals the id of `sam_items_T0_test.csv`), the category of every row is its scene's, the fits' recomputation of `v_carve` against
the first event's (1e-6 mL), S_mid of the fit against (S_fuse + f) / 2, no S_raw / S_ext / per-view raw volume in any fit JSON (A4.w 6), every leak receipt audited again offline (`eval.s3deasy_leak.audit_receipt`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from eval import s3deasy_leak as L
from eval import voldial_r2a as R

MIN_MESHES = 3                                   # eval.s3deasy_fit.MIN_MESHES (a test pins the equality; this module stays light)
TOL_MATCH = 1e-6
S_MID_RTOL = 1e-9
FIRST_COLS = ["scene", "category", "split", "item_id", "gt_id", "capture", "sensor", "rung", "masks", "v_plane", "v_carve", "v_stock", "C1", "C2", "R0"]      # NO true_vol_ml
FORBIDDEN_ARMS = ("S_raw", "S_ext")
FORBIDDEN_PER_VIEW = ("raw", "extent_matched", "aligned")
COLS = ["scene", "gt_id", "item_id", "sensor", "masks", "category", "n_views", "n_meshes", "has_S", "S_fuse", "f", "S_hid", "S_mid", "T1", "T2", "T3", "C1", "C2", "R0", "S_hid_fallback", "S_hid_why", "note", "celltag"]
SEALED = range(996000, 998000)


def sha256_file(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_first(path) -> pd.DataFrame:
    """The first event's per-item rows at T0, rung B, without the truth column (`usecols` never names `true_vol_ml`)."""
    d = pd.read_csv(path, usecols=FIRST_COLS)
    assert "true_vol_ml" not in d.columns
    d = d[(d["capture"] == "T0") & (d["rung"] == "B")].copy()
    d["gt_id"], d["item_id"] = d["gt_id"].astype(float).astype(int), d["item_id"].astype(float).astype(int)
    if d.duplicated(["scene", "gt_id", "sensor", "masks"]).any():
        raise ValueError("duplicate (scene, gt_id, sensor, masks) rows in the first event's file")
    return d.reset_index(drop=True)


def read_split(path) -> dict[str, dict]:
    sp = pd.read_csv(path, sep="\t")
    return {r.scene_id: {"category": r.category, "split": r.split} for r in sp.itertuples()}


def read_sam_items(path) -> dict[str, int]:
    d = pd.read_csv(path)
    if d["scene"].duplicated().any():
        raise ValueError("a scene twice in the chain-mask item file")
    return {r.scene: int(r.item_id) for r in d.itertuples()}


def load_fits(d) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(Path(d).glob("*/*.json")) if not p.parent.name.startswith("_")]


def _vol(a) -> float:
    v = (a or {}).get("volume_ml")
    try:
        v = float(v)
    except (TypeError, ValueError):
        return np.nan
    return v if np.isfinite(v) else np.nan


def t_arm_volume(arm: dict, c2, s: dict[str, float]) -> float:
    """One T arm of the freeze: the S arm alone (`blend_w_plane` null) or its log-blend with plane closing `c2` at that weight on plane closing (`voldial_r2a.log_blend`, 1 mL floor)."""
    v = s[arm["arm"]]
    w = arm.get("blend_w_plane")
    if w is None:
        return v
    return float(R.log_blend(np.array([c2], float), np.array([v], float), float(w))[0])


def build_test_rows(first: pd.DataFrame, fits: list[dict], scenes: dict[str, dict], sam_items: dict[str, int], freeze: dict, freeze_sha: str) -> tuple[pd.DataFrame, dict]:
    chk: dict = {"n_first_rows": int(len(first)), "n_fits": len(fits), "category_mismatch": 0, "first_rows_without_fit": [], "fits_without_first_row": [], "duplicate_fits": [], "id_mismatch": [], "not_test_fits": [],
                 "wrong_freeze_hash": [], "forbidden_outputs_found": [], "leak_receipts": {"checked": 0, "ok": 0, "bad": []}, "v_carve_max_abs_diff": 0.0, "n_carve_compared": 0, "s_mid_max_rel_diff": 0.0,
                 "s_hid_without_first_carve": [], "items_without_S": [], "missing_by_arm_sensor": {}, "s_hid_fallbacks": 0, "min_meshes": MIN_MESHES, "has_truth_column": False}
    for s in sorted(set(first["scene"])):
        n = int(s.lstrip("s")) if s.lstrip("s").isdigit() else None
        if n is not None and n in SEALED:
            raise PermissionError(f"scene {s} belongs to the sealed block s996000-s997999")
        if scenes.get(s, {}).get("split") != "TEST":
            raise PermissionError(f"scene {s} is not a TEST scene of the split file: the TEST rows are built for the TEST scenes only")
    if "true_vol_ml" in first.columns:
        chk["has_truth_column"] = True
        raise ValueError("the first event's rows were read with a truth column: the rows builder never reads it")
    by_fit: dict = {}
    for j in fits:
        k = (j["scene"], j["masks"], j["sensor"], int(j["iid"]))
        if k in by_fit:
            chk["duplicate_fits"].append(list(k))
        by_fit[k] = j
        if j.get("split") != "TEST" or j.get("rung") != "B":
            chk["not_test_fits"].append(list(k))
        if j.get("freeze_sha256") != freeze_sha:
            chk["wrong_freeze_hash"].append(list(k))
        bad = [a for a in FORBIDDEN_ARMS if a in (j.get("arms") or {})] + sorted({p for v in (j.get("per_view") or {}).values() for p in FORBIDDEN_PER_VIEW if p in v})
        if bad:
            chk["forbidden_outputs_found"].append([list(k), bad])
        aud = L.audit_receipt(j.get("leak"), j["masks"])
        chk["leak_receipts"]["checked"] += 1
        chk["leak_receipts"]["ok"] += int(aud["ok"])
        if not aud["ok"]:
            chk["leak_receipts"]["bad"].append([j.get("celltag"), j["scene"], aud.get("why")])
    out, used = [], set()
    for r in first.itertuples(index=False):
        sc = scenes[r.scene]
        if str(r.category) != str(sc["category"]):
            chk["category_mismatch"] += 1
        if r.masks == "gt":
            if int(r.item_id) != int(r.gt_id):
                chk["id_mismatch"].append([r.scene, r.masks, r.sensor, int(r.item_id), int(r.gt_id)])
        elif sam_items.get(r.scene) != int(r.item_id):
            chk["id_mismatch"].append([r.scene, r.masks, r.sensor, int(r.item_id), sam_items.get(r.scene)])
        j = by_fit.get((r.scene, r.masks, r.sensor, int(r.item_id)))
        row = {"scene": r.scene, "gt_id": int(r.gt_id), "item_id": int(r.item_id), "sensor": r.sensor, "masks": r.masks, "category": sc["category"], "C1": float(r.C1), "C2": float(r.C2), "R0": float(r.R0),
               "S_fuse": np.nan, "f": np.nan, "S_hid": np.nan, "S_mid": np.nan, "T1": np.nan, "T2": np.nan, "T3": np.nan, "has_S": False, "n_views": None, "n_meshes": None, "S_hid_fallback": None, "S_hid_why": "", "note": "",
               "celltag": f"EASY_T0_{r.sensor}_B_{r.masks}_stock"}
        if j is None:
            chk["first_rows_without_fit"].append([r.scene, r.masks, r.sensor, int(r.item_id)])
            row["note"] = "no fit JSON"
            out.append(row)
            continue
        used.add((r.scene, r.masks, r.sensor, int(r.item_id)))
        arms = j.get("arms") or {}
        nm = j.get("n_meshes")
        row["n_views"], row["n_meshes"] = j.get("n_views"), nm
        row["has_S"] = bool(nm is not None and nm >= MIN_MESHES)
        row["f"] = _vol(arms.get("f"))                                                       # no SAM 3D: kept whatever the mesh count
        if row["has_S"]:
            row["S_fuse"], row["S_hid"] = _vol(arms.get("S_fuse")), _vol(arms.get("S_hid"))
            h = arms.get("S_hid") or {}
            row["S_hid_fallback"], row["S_hid_why"] = h.get("fallback"), h.get("why", "") or ""
            chk["s_hid_fallbacks"] += int(bool(h.get("fallback")))
            if h.get("v_carve_ml") is not None and np.isfinite(float(r.v_carve)):
                chk["n_carve_compared"] += 1
                chk["v_carve_max_abs_diff"] = max(chk["v_carve_max_abs_diff"], abs(float(h["v_carve_ml"]) - float(r.v_carve)))
            if np.isfinite(row["S_hid"]) and not np.isfinite(float(r.v_carve)):             # 0.9.9 as in the DEV rows: without the first event's forced-carve volume the item has no S_hid
                row["S_hid"], row["note"] = np.nan, "the first event has no forced-carve volume (v_carve) for this item"
                chk["s_hid_without_first_carve"].append([r.scene, r.masks, r.sensor])
            if np.isfinite(row["S_fuse"]) and np.isfinite(row["f"]):
                row["S_mid"] = (row["S_fuse"] + row["f"]) / 2.0
                sm = _vol(arms.get("S_mid"))
                if np.isfinite(sm):
                    chk["s_mid_max_rel_diff"] = max(chk["s_mid_max_rel_diff"], abs(sm - row["S_mid"]) / max(abs(row["S_mid"]), 1.0))
                else:
                    chk["s_mid_max_rel_diff"] = max(chk["s_mid_max_rel_diff"], 1.0)
            s = {"S_fuse": row["S_fuse"], "f": row["f"], "S_hid": row["S_hid"], "S_mid": row["S_mid"]}
            for t in ("T1", "T2", "T3"):
                row[t] = t_arm_volume(freeze["arms"][t], row["C2"], s)
        else:
            chk["items_without_S"].append([r.scene, r.masks, r.sensor, nm])
        for a in ("S_fuse", "f", "S_hid", "S_mid"):
            if not np.isfinite(row[a]):
                k = f"{a}/{r.sensor}"
                chk["missing_by_arm_sensor"][k] = chk["missing_by_arm_sensor"].get(k, 0) + 1
        out.append(row)
    chk["fits_without_first_row"] = [list(k) for k in by_fit if k not in used]
    df = pd.DataFrame(out)
    for c in COLS:
        if c not in df.columns:
            df[c] = np.nan
    df = df[COLS]
    chk["n_rows"] = int(len(df))
    chk["n_items"] = int(df[["scene", "gt_id"]].drop_duplicates().shape[0])
    chk["n_rows_with_all_S"] = int(df[["S_fuse", "f", "S_hid", "S_mid"]].notna().all(axis=1).sum())
    chk["ok"] = bool(chk["category_mismatch"] == 0 and not chk["first_rows_without_fit"] and not chk["fits_without_first_row"] and not chk["duplicate_fits"] and not chk["id_mismatch"] and not chk["not_test_fits"]
                     and not chk["wrong_freeze_hash"] and not chk["forbidden_outputs_found"] and chk["leak_receipts"]["ok"] == chk["leak_receipts"]["checked"] and chk["v_carve_max_abs_diff"] <= TOL_MATCH
                     and chk["s_mid_max_rel_diff"] <= S_MID_RTOL and not chk["has_truth_column"])
    return df, chk


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fits", type=Path, required=True)
    ap.add_argument("--first", type=Path, default=Path("results/voldial/test/test_arm_volumes.csv"))
    ap.add_argument("--split", type=Path, default=Path("results/voldial/easy_split_v2.tsv"))
    ap.add_argument("--sam-items", type=Path, default=Path("results/s3deasy/test_inputs/sam_items_T0_test.csv"))
    ap.add_argument("--freeze", type=Path, default=Path("results/s3deasy/frozen_s3d.json"))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--checks", type=Path, default=None)
    a = ap.parse_args(argv)
    freeze = json.loads(a.freeze.read_text())
    if freeze.get("frozen") is not True:
        raise PermissionError(f"{a.freeze} is not a freeze")
    df, chk = build_test_rows(read_first(a.first), load_fits(a.fits), read_split(a.split), read_sam_items(a.sam_items), freeze, sha256_file(a.freeze))
    chk["inputs_sha256"] = {"first": sha256_file(a.first), "split": sha256_file(a.split), "sam_items": sha256_file(a.sam_items), "freeze": sha256_file(a.freeze)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False, float_format="%.17g")
    chk["rows_sha256"] = sha256_file(a.out)
    (a.checks or a.out.with_name("test_rows_checks.json")).write_text(json.dumps(chk, indent=1, default=float))
    brief = {k: v for k, v in chk.items() if k not in ("inputs_sha256",)}
    print(f"{len(df)} rows -> {a.out}; checks ok = {chk['ok']}: {json.dumps(brief, default=float)[:900]}")
    return 0 if chk["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
