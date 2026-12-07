"""Development-row builder of the S18 rehearsal (docs/S18_REHEARSAL.md): the tables `c2_s18` reads, made from the committed tables of stage 5 of the full plates.

Three roots: val (the validation plates), main (the first sealed set under the iPhone model), v3b_nom (the first sealed set under the second sensor model).  For each root and each step
("fit" = the plates outside the held-out families, "all" = every plate of the first sealed set) it writes, into a directory that must not exist,

  <out>/<root>/items.csv    one row per KEPT chain item (rows and items that are no row): root, scene, item, is_row, gid, name, kind, gate_path, object_id, vol_R0, vol_T2C1,
                            mass_volume_ml, mass_g, kcal, kcal_K_T2C1, true_mass_g, true_kcal, mass_suspect
  <out>/<root>/plates.csv   one row per plate: root, scene, T (the sum of the true calories over ALL scored items of the plate, missed ones included), kcal_pop
  <out>/builder.json        the counts of every join and every identity check, the sha256 of every input file

Where the columns come from (nothing is computed here that stage 5 has not computed; NO ERROR AGAINST THE TRUTH IS COMPUTED HERE, the errors are `c2_s18`'s):
  vol_R0 = v_stock = stage 5's volume of arm R0; vol_T2C1 = stage 5's volume of arm T2(C1); kcal = the chain's own calories (empty = absent); kcal_K_T2C1 = path K under T2(C1) for EVERY kept item
  (`fullplates_kcal.item_calories(..., "K", ...)`, an absent chain value counts 0 as in stage 5); name, kind, gate_path, mass_g, mass_volume_ml = the chain's stored values.
  object_id, true_mass_g, true_kcal, mass_suspect of a found item (is_row = 1, gid) = the scored ground-truth item with the same (scene, gid) in the collect table of arm FROZEN1
  (`kcal_inputs.csv`, role scored); object_id is that table's `true_asset`; the join must be one-to-one.
Identity checks that stop the build: the truth's calories equal the kept table's `true_kcal` (1e-9 relative); the volumes of R0 and T2(C1) and the calories of R0 and of path K under T2(C1) of every
found item, and the per-plate sums, equal the committed items5 / plates5 tables of stage 5 (1e-9 relative); `true_asset` equals the mesh name of results/confirm/sealed/META.json for the first sealed set.
Reported, not stopping: how many found items have the chain item index and the final name that the collect row records for them; how many have an empty `true_asset`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
ROOTS = ("val", "main", "v3b_nom")
ITEM_COLS = ["root", "scene", "item", "is_row", "gid", "name", "kind", "gate_path", "object_id", "vol_R0", "vol_T2C1", "mass_volume_ml", "mass_g", "kcal", "kcal_K_T2C1",
             "true_mass_g", "true_kcal", "mass_suspect"]
PLATE_COLS = ["root", "scene", "T", "kcal_pop"]
RTOL = 1e-9
VAL_INPUTS = REPO / "results/frozen/val/kcal_inputs.csv"
SEALED_INPUTS = REPO / "results/namer2/inputs/collect/sealed/kcal_inputs.csv"
META_JSON = REPO / "results/confirm/sealed/META.json"
WHERE = {"label": "auto", "arm": "FROZEN1", "cap": "T2", "role": "scored"}
TRUTH_SOURCE = {"val": VAL_INPUTS, "main": SEALED_INPUTS, "v3b_nom": SEALED_INPUTS}


class BuilderError(RuntimeError):
    pass


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel_gap(a, b) -> np.ndarray:
    """|a - b| / max(|a|, |b|); 0 where both are 0 or both are NaN; infinite where only one is NaN."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    den = np.maximum(np.abs(a), np.abs(b))
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(den > 0, np.abs(a - b) / den, 0.0)
    both = np.isnan(a) & np.isnan(b)
    r = np.where(both, 0.0, r)
    return np.where(np.isnan(a) != np.isnan(b), np.inf, r)


def _flag(s: pd.Series) -> pd.Series:
    if s.dtype == bool:
        return s.astype(int)
    m = {"true": 1, "false": 0, "1": 1, "0": 0, "1.0": 1, "0.0": 0}
    out = s.astype(str).str.strip().str.lower().map(m)
    if out.isna().any():
        raise BuilderError("mass_suspect is not a flag (True / False / 1 / 0) on every scored row")
    return out.astype(int)


def ensure_new_dir(out: Path) -> Path:
    out = Path(out)
    if out.exists():
        raise BuilderError(f"{out} exists: a build goes into a directory that does not exist")
    out.mkdir(parents=True)
    return out


def truth_table(inputs: pd.DataFrame, where: dict = WHERE) -> tuple[pd.DataFrame, int]:
    """The scored rows of one arm of a collect table (`kcal_inputs.csv`), one row per (scene, gid), and how many identical repeats were dropped.  The same (scene, gid) with different truth stops."""
    d = inputs
    for col, val in where.items():
        if col not in d.columns:
            raise BuilderError(f"truth table: column {col!r} missing")
        d = d[d[col].astype(str) == str(val)]
    need = ["scene", "gid", "true_asset", "true_mass_g", "true_kcal", "mass_suspect"]
    miss = [c for c in need if c not in d.columns]
    if miss:
        raise BuilderError(f"truth table: columns missing: {miss}")
    d = d[need + [c for c in ("pred_item", "pred_name") if c in d.columns]].copy()
    d["scene"] = d["scene"].astype(str)
    d["gid"] = pd.to_numeric(d["gid"]).astype(int)
    d["mass_suspect"] = _flag(d["mass_suspect"])
    for c in ("true_mass_g", "true_kcal"):
        d[c] = pd.to_numeric(d[c])
    d["true_asset"] = d["true_asset"].where(d["true_asset"].notna(), "").astype(str)
    n0 = len(d)
    d = d.drop_duplicates()
    if d.duplicated(["scene", "gid"]).any():
        raise BuilderError("truth table: a (scene, gid) occurs with different truth")
    return d.reset_index(drop=True), n0 - len(d)


def build_items(root: str, kept: pd.DataFrame, vol_R0, vol_T2C1, k_T2C1, truth: pd.DataFrame, n_dup_dropped: int = 0, rtol: float = RTOL) -> tuple[pd.DataFrame, dict]:
    """The items table of one root.  `kept` = every kept chain item (columns scene, item, is_row, gid, name, kind, kcal, mass_g, mass_volume_ml, v_stock, gate_path, true_kcal); the three arrays are
    aligned with its rows.  Found items join the truth by (scene, gid), one-to-one; the rest keep empty truth columns."""
    kept = kept.reset_index(drop=True)
    n = len(kept)
    arrs = {k: np.asarray(v, float) for k, v in (("vol_R0", vol_R0), ("vol_T2C1", vol_T2C1), ("kcal_K_T2C1", k_T2C1))}
    if any(len(v) != n for v in arrs.values()):
        raise BuilderError("the volume and calorie arrays do not have one value per kept item")
    is_row = kept["is_row"].to_numpy(int) == 1
    gid = pd.to_numeric(kept["gid"], errors="coerce")
    if gid[is_row].isna().any():
        raise BuilderError("a found item has no gid")
    left = pd.DataFrame({"scene": kept["scene"].astype(str), "gid": gid, "pos": np.arange(n)})[is_row].copy()
    left["gid"] = left["gid"].astype(int)
    if left.duplicated(["scene", "gid"]).any():
        raise BuilderError("two found items share (scene, gid): the join to the truth would not be one-to-one")
    m = left.merge(truth, on=["scene", "gid"], how="left", indicator=True)
    lost = m[m["_merge"] == "left_only"]
    if len(lost):
        raise BuilderError(f"{len(lost)} found items have no truth row, e.g. {list(zip(lost['scene'], lost['gid']))[:3]}")
    pos = m["pos"].to_numpy(int)
    obj = np.full(n, "", dtype=object)
    tmass, tkcal, susp = (np.full(n, np.nan) for _ in range(3))
    obj[pos] = m["true_asset"].to_numpy(object)
    tmass[pos], tkcal[pos], susp[pos] = m["true_mass_g"].to_numpy(float), m["true_kcal"].to_numpy(float), m["mass_suspect"].to_numpy(float)
    gap = rel_gap(tkcal[pos], kept["true_kcal"].to_numpy(float)[pos])
    if len(gap) and (gap > rtol).any():
        raise BuilderError(f"the truth's calories differ from the kept table's true_kcal on {int((gap > rtol).sum())} found items (largest relative difference {gap.max():.3g})")
    out = pd.DataFrame({"root": root, "scene": kept["scene"].astype(str), "item": kept["item"].astype(int), "is_row": kept["is_row"].astype(int),
                        "gid": gid.round().astype("Int64"), "name": kept["name"], "kind": kept["kind"], "gate_path": kept["gate_path"], "object_id": obj,
                        "vol_R0": arrs["vol_R0"], "vol_T2C1": arrs["vol_T2C1"], "mass_volume_ml": kept["mass_volume_ml"].to_numpy(float), "mass_g": kept["mass_g"].to_numpy(float),
                        "kcal": kept["kcal"].to_numpy(float), "kcal_K_T2C1": arrs["kcal_K_T2C1"], "true_mass_g": tmass, "true_kcal": tkcal,
                        "mass_suspect": pd.Series(susp).astype("Int64")})[ITEM_COLS]
    rep = {"root": root, "n_kept": n, "n_found": int(is_row.sum()), "n_non_row": int((~is_row).sum()), "n_joined": int(len(m)), "n_truth_rows": int(len(truth)),
           "n_truth_unused": int(len(truth) - len(m)), "n_truth_repeats_dropped": int(n_dup_dropped), "n_asset_empty": int((m["true_asset"] == "").sum()),
           "max_rel_true_kcal": float(gap.max()) if len(gap) else 0.0, "n_mass_suspect_found": int(np.nansum(susp))}
    if "pred_item" in m:
        rep["n_chain_item_index_agrees"] = int((pd.to_numeric(m["pred_item"], errors="coerce").to_numpy() == kept["item"].to_numpy()[pos]).sum())
    if "pred_name" in m:
        rep["n_final_name_agrees"] = int((m["pred_name"].astype(str).to_numpy() == kept["name"].astype(str).to_numpy()[pos]).sum())
    return out, rep


def build_plates(root: str, scored: pd.DataFrame, plates: pd.DataFrame) -> pd.DataFrame:
    """One row per plate: T = the sum of true_kcal over ALL scored items of the plate (missed items included), kcal_pop as stage 5 flagged it."""
    t = scored.assign(scene=scored["scene"].astype(str)).groupby("scene")["true_kcal"].apply(lambda x: x.sum(skipna=False))      # NaN where a scored item has no true calories
    d = plates.assign(scene=plates["scene"].astype(str))[["scene", "kcal_pop"]]
    if d["scene"].duplicated().any():
        raise BuilderError("a plate occurs twice in the plates table")
    if not d["scene"].isin(t.index).all():
        raise BuilderError("a plate has no scored item")
    out = pd.DataFrame({"root": root, "scene": d["scene"].to_numpy(), "T": t.reindex(d["scene"]).to_numpy(float), "kcal_pop": d["kcal_pop"].to_numpy(int)})[PLATE_COLS]
    if out.loc[out["kcal_pop"] == 1, "T"].isna().any():
        raise BuilderError("a plate of the calorie population has a scored item without true calories")
    return out


def check_stage5(root: str, items: pd.DataFrame, plates: pd.DataFrame, items5: pd.DataFrame, plates5: pd.DataFrame, rtol: float = RTOL) -> dict:
    """The built tables equal the committed tables of stage 5 (path K rows) on the calorie population: the volumes of R0 and T2(C1) and the calories of R0 and of path K under T2(C1) of every found item,
    and per plate T, the sum of the chain's own calories (R0_P) and the sum of path K under T2(C1) (T2_C1_P)."""
    pop = set(plates.loc[plates["kcal_pop"] == 1, "scene"].astype(str))
    i5 = items5[(items5["root"] == root) & (items5["path"] == "K") & (items5["found"].astype(int) == 1)].copy()
    i5["scene"], i5["gid"] = i5["scene"].astype(str), i5["gid"].astype(int)
    mine = items[(items["is_row"] == 1) & items["scene"].isin(pop)].copy()
    mine["gid"] = mine["gid"].astype(int)
    if set(zip(i5["scene"], i5["gid"])) != set(zip(mine["scene"], mine["gid"])):
        raise BuilderError("the found items of the calorie population are not the found items of stage 5's table")
    a, b = mine.set_index(["scene", "gid"]).sort_index(), i5.set_index(["scene", "gid"]).sort_index()
    pairs = {"vol_R0": (a["vol_R0"], b["R0_v"]), "vol_T2C1": (a["vol_T2C1"], b["T2_C1_v"]), "kcal_own": (a["kcal"].fillna(0.0), b["R0_k"]), "kcal_K_T2C1": (a["kcal_K_T2C1"], b["T2_C1_k"])}
    res = {"n_found_items": int(len(a))}
    bad = []
    for k, (x, y) in pairs.items():
        g = rel_gap(x.to_numpy(), y.to_numpy())
        res[f"max_rel_{k}"] = float(g.max()) if len(g) else 0.0
        if len(g) and (g > rtol).any():
            bad.append(k)
    p5 = plates5[(plates5["root"] == root) & (plates5["path"] == "K")].copy()
    p5["scene"] = p5["scene"].astype(str)
    if set(p5["scene"]) != pop:
        raise BuilderError("the plates of the calorie population are not the plates of stage 5's table")
    sums = items.assign(kcal0=items["kcal"].fillna(0.0)).groupby("scene")[["kcal0", "kcal_K_T2C1"]].sum()
    pm = plates[plates["kcal_pop"] == 1].set_index("scene").sort_index()
    p5 = p5.set_index("scene").sort_index()
    res["n_plates"] = int(len(p5))
    for k, x, y in (("T", pm["T"], p5["T"]), ("own_P", sums["kcal0"].reindex(p5.index), p5["R0_P"]), ("K_T2C1_P", sums["kcal_K_T2C1"].reindex(p5.index), p5["T2_C1_P"])):
        g = rel_gap(x.to_numpy(), y.to_numpy())
        res[f"max_rel_plate_{k}"] = float(g.max()) if len(g) else 0.0
        if len(g) and (g > rtol).any():
            bad.append("plate_" + k)
    res["ok"] = not bad
    if bad:
        raise BuilderError(f"{root}: the built tables differ from stage 5's committed tables in {bad}: {res}")
    return res


def meta_check(items: pd.DataFrame, meta_items: dict) -> dict:
    """`true_asset` of every found item equals the mesh name that results/confirm/sealed/META.json records for the same scene and gid (the join the first scorer checks against gt.json)."""
    f = items[items["is_row"] == 1]
    agree = absent = 0
    wrong = []
    for s, g, o in zip(f["scene"], f["gid"].astype(int), f["object_id"]):
        e = meta_items.get(f"{s}:{g}")
        if not isinstance(e, dict) or "mesh" not in e:
            absent += 1
        elif str(e["mesh"]) == str(o):
            agree += 1
        else:
            wrong.append((s, g, o, e["mesh"]))
    if wrong:
        raise BuilderError(f"{len(wrong)} found items have a true_asset different from META.json's mesh, e.g. {wrong[:3]}")
    return {"n_checked": agree, "n_agree": agree, "n_absent_in_meta": absent}


def write_tables(root_dir: Path, items: pd.DataFrame, plates: pd.DataFrame) -> None:
    root_dir = Path(root_dir)
    root_dir.mkdir(parents=True, exist_ok=True)
    items.to_csv(root_dir / "items.csv", index=False, float_format="%.17g")
    plates.to_csv(root_dir / "plates.csv", index=False, float_format="%.17g")


def build_command(step: str, out: Path, roots=ROOTS, log=print) -> dict:
    """The real rows: stage 5's loader, one directory per root.  Prints counts of joins and identity checks only."""
    from eval import fullplates_kcal as FK, fullplates_thin as FT
    out = ensure_new_dir(out)
    cells = FK.load_cells(step, FT.load_prior())
    rd = {"dtype": {"scene": str, "root": str, "path": str}, "float_precision": "round_trip"}
    i5 = pd.read_csv(FK.OUT / f"items5_{step}.csv.gz", **rd)
    p5 = pd.read_csv(FK.OUT / f"plates5_{step}.csv", **rd)
    meta = json.loads(META_JSON.read_text())["items"]
    files = {"items5": FK.OUT / f"items5_{step}.csv.gz", "plates5": FK.OUT / f"plates5_{step}.csv", "meta": META_JSON, "kcal_inputs_val": VAL_INPUTS, "kcal_inputs_sealed": SEALED_INPUTS}
    for part, names in FK.FILES.items():
        if part == "fit" or step == "all":
            for nm in names:
                files[f"{part}:{nm}"] = FK.OUT / nm
    rec = {"step": step, "inputs_sha256": {k: sha256_file(v) for k, v in files.items()}, "roots": {}}
    cache = {}
    for root in roots:
        cell = cells[root]
        kept = cell.kept
        r0 = np.asarray(cell.vols["R0"], float)
        if (rel_gap(r0, kept["v_stock"].to_numpy(float)) > RTOL).any():
            raise BuilderError(f"{root}: stage 5's volume of arm R0 is not v_stock")
        k = FK.item_calories(kept, cell.vols, "K", cell.med, arms=("T2_C1",))[0]["T2_C1"]
        src = TRUTH_SOURCE[root]
        if src not in cache:
            cache[src] = truth_table(pd.read_csv(src, low_memory=False, dtype={"scene": str}))
        truth, ndrop = cache[src]
        items, rep = build_items(root, kept, r0, cell.vols["T2_C1"], k, truth, ndrop)
        plates = build_plates(root, cell.scored, cell.plates)
        rep["stage5"] = check_stage5(root, items, plates, i5, p5)
        if root != "val":
            rep["meta"] = meta_check(items, meta)
        write_tables(out / root, items, plates)
        rec["roots"][root] = rep
        log(f"{step} {root}: kept {rep['n_kept']}, found {rep['n_found']}, joined {rep['n_joined']}, empty asset {rep['n_asset_empty']}, item index agrees {rep.get('n_chain_item_index_agrees')}, "
            f"name agrees {rep.get('n_final_name_agrees')}, plates {len(plates)} (calorie population {int(plates['kcal_pop'].sum())}), stage-5 identity ok {rep['stage5']['ok']}, meta {rep.get('meta')}")
    (out / "builder.json").write_text(json.dumps(rec, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n")
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--step", choices=("fit", "all"), required=True)
    b.add_argument("--out", type=Path, required=True)
    b.add_argument("--roots", default=",".join(ROOTS))
    a = ap.parse_args(argv)
    try:
        build_command(a.step, a.out, tuple(a.roots.split(",")))
    except BuilderError as e:
        print("BUILD STOPPED:", e)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
