"""The adapter of the sealed run: builds the input tables of eval.c2_s18 (items.csv, plates.csv) from the joined rows that the CONFIRM-2 arm scorer (eval.c2_arms, command `score`) publishes
for one root (joined/items_<root>.csv, nonrow_<root>.csv, plates_<root>.csv; the columns of DECISIONS_3 item 10 of the arm scorer's session).  It reads nothing else and FILLS NOTHING from
elsewhere: a column that the arm scorer's rows do not hold, or hold empty (for example `asset_id` and `true_mass_g` when the arm scorer was given no scene list, or the kind, the chain's mass
and calories and the path-K calories when it was given no run JSON), stops the adapter with the name of every such column; the arm scorer's side supplies it.
    PYTHONPATH=pipeline:. python3 -m eval.c2_s18_adapt --joined DIR --root main --out OUT          (OUT must not exist; exit 3 when it stops)

Mapping (script column <- arm scorer column).  A found item = a row of items_<root>.csv with found = 1 (is_row 1):
  item <- row_item, name <- item_name (the chain's name of the row item), object_id <- asset_id, vol_R0 <- V_R0 (the scorer's PUBLISHED volume of the item, R0 = V_hat; NOT the replay's own
  v_stock), vol_T2C1 <- V_T2_C1, mass_g <- chain_mass_g, kcal <- chain_kcal, kcal_K_T2C1 <- kcal_K_T2_C1 (path K under T2(C1)); scene, gid, kind, gate_path, mass_volume_ml, true_mass_g,
  true_kcal and mass_suspect keep their names.  A kept item that is no row = a row of nonrow_<root>.csv (is_row 0): item <- chain_item_id, name <- item_name, vol_R0 <- V_R0, vol_T2C1 <- V_T2_C1,
  kcal <- chain_kcal, kcal_K_T2C1 <- kcal_K_T2_C1, kind, gate_path; its chain mass, mass volume, gid, object id and truth stay empty (the arm scorer's non-row file does not hold them; no
  read-out of the script reads them for a non-row item).  Plates: scene and kcal_pop from plates_<root>.csv; T = the sum of true_kcal over ALL scored items of the scene in items_<root>.csv
  (found and missed; empty where one scored item has no true calories): the arm scorer's plates file holds `true_total`, which is the true VOLUME total (V_g), not calories."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ITEM_COLS = ["root", "scene", "item", "is_row", "gid", "name", "kind", "gate_path", "object_id", "vol_R0", "vol_T2C1", "mass_volume_ml", "mass_g", "kcal", "kcal_K_T2C1", "true_mass_g", "true_kcal", "mass_suspect"]
PLATE_COLS = ["root", "scene", "T", "kcal_pop"]
FOUND_MAP = {"scene": "scene", "item": "row_item", "gid": "gid", "name": "item_name", "kind": "kind", "gate_path": "gate_path", "object_id": "asset_id", "vol_R0": "V_R0", "vol_T2C1": "V_T2_C1",
             "mass_volume_ml": "mass_volume_ml", "mass_g": "chain_mass_g", "kcal": "chain_kcal", "kcal_K_T2C1": "kcal_K_T2_C1", "true_mass_g": "true_mass_g", "true_kcal": "true_kcal", "mass_suspect": "mass_suspect"}
NONROW_MAP = {"scene": "scene", "item": "chain_item_id", "name": "item_name", "kind": "kind", "gate_path": "gate_path", "vol_R0": "V_R0", "vol_T2C1": "V_T2_C1", "kcal": "chain_kcal", "kcal_K_T2C1": "kcal_K_T2_C1"}
ANY_EMPTY_STOPS = ("scene", "gid", "row_item", "asset_id", "kind", "gate_path", "V_R0", "V_T2_C1", "mass_suspect")       # no found item may lack these
NUMERIC = ("item", "is_row", "gid", "vol_R0", "vol_T2C1", "mass_volume_ml", "mass_g", "kcal", "kcal_K_T2C1", "true_mass_g", "true_kcal", "mass_suspect")


class AdapterError(RuntimeError):
    """The arm scorer's rows lack something the script needs, or the output directory exists."""


def sha256_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _read(path, what: str) -> pd.DataFrame:
    p = Path(path)
    if not p.is_file():
        raise AdapterError(f"{what}: {p} does not exist")
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def _empty(s: pd.Series) -> pd.Series:
    return s.str.strip() == ""


def _need_columns(df: pd.DataFrame, cols, what: str, problems: list) -> None:
    miss = [c for c in cols if c not in df.columns]
    if miss:
        problems.append(f"{what}: the arm scorer's rows do not hold the column(s) {miss}")


def _numeric(s: pd.Series, what: str) -> pd.Series:
    try:
        return pd.to_numeric(s.where(~_empty(s), np.nan))
    except ValueError as e:
        raise AdapterError(f"{what}: a value is not a number ({e})")


def adapt(joined_dir, root: str, out_dir, log=print) -> dict:
    out = Path(out_dir)
    if out.exists():
        raise AdapterError(f"REFUSED: the output directory {out} exists")
    jd = Path(joined_dir)
    files = {"items": jd / f"items_{root}.csv", "nonrow": jd / f"nonrow_{root}.csv", "plates": jd / f"plates_{root}.csv"}
    it, nr, pl = (_read(files[k], k) for k in ("items", "nonrow", "plates"))
    problems: list = []
    _need_columns(it, sorted(set(FOUND_MAP.values()) | {"found"}), f"items_{root}.csv", problems)
    _need_columns(nr, sorted(set(NONROW_MAP.values())), f"nonrow_{root}.csv", problems)
    _need_columns(pl, ("scene", "kcal_pop"), f"plates_{root}.csv", problems)
    if problems:
        raise AdapterError("; ".join(problems))
    is_found = _numeric(it["found"], "found") == 1
    fd = it[is_found].reset_index(drop=True)
    empties = {}
    for col in FOUND_MAP.values():
        e = _empty(fd[col])
        empties[col] = int(e.sum())
        if len(fd) and e.all():
            problems.append(f"items_{root}.csv: the column {col!r} is empty on every found item")
        elif col in ANY_EMPTY_STOPS and e.any():
            problems.append(f"items_{root}.csv: the column {col!r} is empty on {int(e.sum())} of {len(fd)} found items")
    for col in set(NONROW_MAP.values()) - {"item_name"}:
        if len(nr) and _empty(nr[col]).all():
            problems.append(f"nonrow_{root}.csv: the column {col!r} is empty on every row")
    if problems:
        raise AdapterError("; ".join(problems))
    a = pd.DataFrame({k: fd[v] for k, v in FOUND_MAP.items()})
    a.insert(0, "root", root)
    a["is_row"] = 1
    b = pd.DataFrame({k: nr[v] for k, v in NONROW_MAP.items()})
    b.insert(0, "root", root)
    b["is_row"] = 0
    items = pd.concat([a, b], ignore_index=True)
    for c in ITEM_COLS:
        if c not in items.columns:
            items[c] = ""
    for c in NUMERIC:
        items[c] = _numeric(items[c].fillna("").astype(str), c)
    items = items[ITEM_COLS].sort_values(["scene", "item"], kind="stable").reset_index(drop=True)
    if items.duplicated(["scene", "item"]).any():
        raise AdapterError("a (scene, item) occurs twice among the kept items")
    scored_k = _numeric(it["true_kcal"], "true_kcal")
    total = scored_k.groupby(it["scene"]).apply(lambda x: x.sum(skipna=False))
    if not set(pl["scene"]) <= set(total.index) or not set(items["scene"]) <= set(pl["scene"]):
        raise AdapterError("the plates file and the items files do not hold the same scenes")
    plates = pd.DataFrame({"root": root, "scene": pl["scene"], "T": total.reindex(pl["scene"]).to_numpy(float), "kcal_pop": _numeric(pl["kcal_pop"], "kcal_pop").astype(int).to_numpy()})[PLATE_COLS]
    out.mkdir(parents=True)
    items.to_csv(out / "items.csv", index=False)
    plates.to_csv(out / "plates.csv", index=False)
    rec = {"module_sha256": sha256_file(__file__), "root": root, "inputs_sha256": {k: sha256_file(v) for k, v in files.items()}, "outputs_sha256": {k: sha256_file(out / f"{k}.csv") for k in ("items", "plates")},
           "n_scored_items": len(it), "n_found": int(len(fd)), "n_kept_non_rows": int(len(nr)), "n_plates": int(len(plates)), "n_kcal_pop": int(plates["kcal_pop"].sum()),
           "empty_cells_on_found_items_by_arm_scorer_column": empties, "mapping_found": FOUND_MAP, "mapping_nonrow": NONROW_MAP}
    (out / "adapter.json").write_text(json.dumps(rec, indent=1, sort_keys=True) + "\n")
    log(f"adapter {root}: {len(fd)} found items, {len(nr)} kept items that are no row, {len(plates)} plates ({rec['n_kcal_pop']} in the calorie population)")
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--joined", type=Path, required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    try:
        adapt(a.joined, a.root, a.out)
    except AdapterError as e:
        print(f"ADAPTER STOPPED: {e}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
