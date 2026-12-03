"""poolwide step 4: truth audit of the sheet labels and of the mesh volumes, over all objects (and the pool).

    python -m eval.poolwide_audit closure --work W --census C.jsonl --out closure.jsonl [--workers 8]     # cluster, closed meshes
    python -m eval.poolwide_audit audit --inventory inventory.json --sheet sheet.json --closure closure.jsonl --out DIR

Checks per object (flags are independent evidence, none uses the generator):
  density      weight / volume (volume = mesh if closed, else sheet) outside 0.2-1.6 g/mL
  cat_density  |log(density / category median)| > log(2) (needs >= 3 objects in the category), robust z (MAD) > 3.5
  atwater      |kcal - (4 protein + 4 carb + 9 fat)| / kcal > 0.15  (a typo in any macro or the kcal)
  hull         sheet volume > 1.1 x convex-hull volume of the scan: impossible for a solid object (label / scale error)
  fill         sheet volume / bounding-box volume > 0.95 or < 0.03
  vol_ratio    closed mesh: mesh volume vs sheet volume differs > 15 %; and `circular` = they agree to < 1e-3 (sheet derived from the mesh)
  typo         the sheet row only matched the object folder by fuzzy name
`closure`: for each closed mesh, how much volume the underside contributes if it were an unscanned patch: remove the faces facing down by more
than 45 deg, close with pymeshfix, compare. Also the area fraction of the flat bottom.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

DENS_LO, DENS_HI = 0.2, 1.6


def closure_one(args) -> dict:
    from . import poolwide_repair as R
    from .poolwide_repair_run import load_work, orient_outward, punch_normal
    path, rec = args
    V, F = load_work(path)
    V, F = orient_outward(V, F)
    true = R.abs_volume_ml(V, F)
    t = V[F]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-30)
    z = t[:, :, 2].mean(1)
    h = V[:, 2].max() - V[:, 2].min()
    flat = (nz < -0.95) & (z < V[:, 2].min() + 0.02 * h)
    down45 = nz < -0.707
    Vp, Fp = punch_normal(V, F, 0.707)
    out = {"category": rec["category"], "inst": rec["inst"], "closed_ml": true, "flat_bottom_area_frac": float(area[flat].sum() / area.sum()),
           "down45_area_frac": float(area[down45].sum() / area.sum()), "height_cm": h * 100}
    if len(Fp) > 100 and len(Fp) < len(F):
        _, _, info = R.meshfix(Vp, Fp)
        out["fan_closed"] = info["closed"]      # (key name kept) closed by meshfix
        if info["closed"]:
            out["volume_without_underside_ml"] = info["volume_ml"]
            out["underside_volume_frac"] = 1 - info["volume_ml"] / true
    return out


def run_closure(work: Path, census: list[dict], outp: Path, workers: int) -> None:
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(Path(work) / f"{r['category']}__{r['inst']}.npz", r) for r in census if r.get("closed_weld") and r.get("work_faces")]
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("fork")) as ex, open(outp, "w") as fo:
        for r in ex.map(closure_one, jobs):
            fo.write(json.dumps(r) + "\n")


def robust_z(x: np.ndarray) -> np.ndarray:
    med = np.median(x)
    mad = np.median(np.abs(x - med)) * 1.4826
    return (x - med) / (mad if mad > 1e-9 else np.nan)


def audit(inv: list[dict], sheet: list[dict], census: dict, closure: dict) -> list[dict]:
    from .poolwide_inventory import sheet_lookup
    get = sheet_lookup(sheet)
    rows = []
    for r in inv:
        sh, how = get(r["category"], r["inst"])
        c = census.get((r["category"], r["inst"]), {})
        vol = r["mesh_vol_ml"] if r["watertight"] else r["sheet_vol_ml"]
        w = r["weight_g"]
        row = {"key": r["key"], "category": r["category"], "inst": r["inst"], "id": r["id"], "in_pool_51": r["in_pool_51"],
               "watertight": r["watertight"], "weight_g": w, "sheet_vol_ml": r["sheet_vol_ml"], "mesh_vol_ml": r["mesh_vol_ml"],
               "density_g_ml": (w / vol) if (w and vol) else None, "sheet_density_g_ml": (w / r["sheet_vol_ml"]) if (w and r["sheet_vol_ml"]) else None,
               "flags": []}
        if how != "exact":
            row["flags"].append("typo")
        if row["density_g_ml"] is not None and not DENS_LO <= row["density_g_ml"] <= DENS_HI:
            row["flags"].append("density")
        if sh and sh.get("kcal") and all(sh.get(k) is not None for k in ("protein_g", "fat_g", "carb_g")):
            at = 4 * sh["protein_g"] + 4 * sh["carb_g"] + 9 * sh["fat_g"]
            row["atwater_kcal"] = at
            row["kcal"] = sh["kcal"]
            if sh["kcal"] > 0 and abs(sh["kcal"] - at) / sh["kcal"] > 0.15:
                row["flags"].append("atwater")
        if r["sheet_vol_ml"] and c.get("hull_ml"):
            row["hull_ml"] = c["hull_ml"]
            row["sheet_over_hull"] = r["sheet_vol_ml"] / c["hull_ml"]
            if r["sheet_vol_ml"] > 1.1 * c["hull_ml"]:
                row["flags"].append("hull")
        if r["sheet_vol_ml"] and c.get("extent_raw"):
            bb = float(np.prod(c["extent_raw"])) * 1e6
            row["fill_frac"] = r["sheet_vol_ml"] / bb if bb else None
            if row["fill_frac"] and (row["fill_frac"] > 0.95 or row["fill_frac"] < 0.03):
                row["flags"].append("fill")
        if r["watertight"] and r["sheet_vol_ml"] and r["mesh_vol_ml"]:
            ratio = r["mesh_vol_ml"] / r["sheet_vol_ml"]
            row["mesh_over_sheet"] = ratio
            row["circular"] = abs(ratio - 1) < 1e-3
            if abs(ratio - 1) > 0.15:
                row["flags"].append("vol_ratio")
        cl = closure.get((r["category"], r["inst"]))
        if cl:
            row.update({k: cl.get(k) for k in ("flat_bottom_area_frac", "down45_area_frac", "underside_volume_frac")})
        rows.append(row)
    by = defaultdict(list)
    for x in rows:
        if x["density_g_ml"] and x["density_g_ml"] > 0:
            by[x["category"]].append(x)
    for cat, v in by.items():
        if len(v) < 3:
            continue
        ld = np.log([x["density_g_ml"] for x in v])
        z = robust_z(ld)
        med = float(np.exp(np.median(ld)))
        for x, zz in zip(v, z):
            x["cat_density_median"] = med
            x["cat_density_z"] = None if not np.isfinite(zz) else float(zz)
            if abs(math.log(x["density_g_ml"] / med)) > math.log(2) or (np.isfinite(zz) and abs(zz) > 3.5):
                x["flags"].append("cat_density")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("closure")
    c.add_argument("--work", required=True)
    c.add_argument("--census", required=True)
    c.add_argument("--out", required=True)
    c.add_argument("--workers", type=int, default=8)
    a_ = sub.add_parser("audit")
    a_.add_argument("--inventory", required=True)
    a_.add_argument("--sheet", required=True)
    a_.add_argument("--census", required=True)
    a_.add_argument("--closure", default=None)
    a_.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "closure":
        run_closure(Path(a.work), [json.loads(l) for l in open(a.census) if l.strip()], Path(a.out), a.workers)
        return
    inv = json.loads(Path(a.inventory).read_text())
    sheet = json.loads(Path(a.sheet).read_text())
    census = {(r["category"], r["inst"]): r for r in map(json.loads, open(a.census))}
    closure = {}
    if a.closure and Path(a.closure).exists():
        closure = {(r["category"], r["inst"]): r for r in map(json.loads, open(a.closure))}
    rows = audit(inv, sheet, census, closure)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "audit.json").write_text(json.dumps(rows, indent=1))
    keys = ["key", "category", "in_pool_51", "watertight", "weight_g", "sheet_vol_ml", "mesh_vol_ml", "density_g_ml", "mesh_over_sheet", "sheet_over_hull",
            "fill_frac", "cat_density_median", "cat_density_z", "flat_bottom_area_frac", "underside_volume_frac", "flags"]
    with open(out / "audit.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({**r, "flags": "|".join(r["flags"])})
    from collections import Counter
    cnt = Counter(f for r in rows for f in r["flags"])
    print(dict(cnt))


if __name__ == "__main__":
    main()
