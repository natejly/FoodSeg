"""poolwide step 0: why each of the 299 MetaFood3D objects is in or out of the generator pool.

    python -m eval.poolwide_inventory --raw results/poolwide/raw --out results/poolwide

Inputs (copied from the cluster, small): orbit/*/gt.json (per-object sheet fields + closedness under the weld rule),
mf3dplate/{selection.json, asset_rejects.json, assets_mf3d.jsonl}, nightgen/SPLIT.json, collision_list.txt.
Output: inventory.json / inventory.csv (one row per object), inventory_by_category.csv, inventory_summary.json,
repair_candidates.json.

Reasons are recorded as a list (`reasons`, every failing test) and one `status` (first match in PRIMARY_ORDER).
Filters are those of scripts/bouchet/mf3dplate_select_extract.py. For non-watertight objects the density and the
volume limit use the SHEET volume (no mesh volume exists); `vol_basis` says which was used.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

LIQUID_PILE = {"Soup", "Applesauce", "Guacamole", "Pudding", "Yogurt", "Mashed_Potato", "Cottage cheese", "Ice_cream",
               "Rice", "Fried_rice", "Mac"}
PILES = {"Beans", "Coleslaw", "Peanuts", "Nachos", "Tuna_salad", "Stew_Beef", "Grapes", "Bacon"}
TOO_BIG = {"Whole_Chicken", "Pineapple", "Papaya", "Steak"}
MULTI = {"Cookies", "Chicken_Nugget", "Strawberry", "Sushi", "Gyoza"}
PRIMARY_ORDER = ["category_excluded", "bowl_scan", "paren_category", "not_watertight", "volume_disagree_15pct",
                 "density_out_of_range", "too_large_22cm", "too_big_700ml", "passes_not_selected", "passes_never_considered", "colour_reject",
                 "missing_collision", "downranked", "in_pool"]


def excluded_group(cat: str) -> str | None:
    if cat in LIQUID_PILE:
        return "liquid_pile_puree"
    if cat in PILES:
        return "piles_tangles"
    if cat in TOO_BIG:
        return "too_big_or_mass_inconsistent"
    return None


def finite(x) -> bool:
    return isinstance(x, (int, float)) and math.isfinite(x)


def object_id(cat: str, inst: str) -> str:
    return f"metafood3d_{cat}_{inst}"


def load_gt(orbit: Path) -> list[dict]:
    return [json.load(open(f)) for f in sorted(Path(orbit).glob("*/gt.json"))]


def sheet_lookup(sheet: list[dict]):
    """(category, food_type lower-case) -> row, with a same-category fuzzy fallback for the sheet's typos
    ('carrrot_8', 'new_edammame_4'); the fallback is recorded as `sheet_match`."""
    import difflib
    exact = {(s["category"], str(s["food_type"]).lower()): s for s in sheet}
    by_cat: dict = defaultdict(list)
    for (c, f), s in exact.items():
        by_cat[c].append(f)

    def get(cat: str, inst: str):
        k = (cat, inst.lower())
        if k in exact:
            return exact[k], "exact"
        m = difflib.get_close_matches(inst.lower(), by_cat.get(cat, []), n=1, cutoff=0.8)
        return (exact[(cat, m[0])], f"fuzzy:{m[0]}") if m else (None, "none")
    return get


def rows_from_census(census: list[dict], sheet: list[dict], orbit_gt: list[dict]) -> list[dict]:
    """gt.json-shaped rows for ALL staged objects: closedness / mesh volume / extent from the census (weld rule), weight and volume from the sheet.
    `in_orbit` / `closed_orbit_gt` keep the e2e gt.json view for cross-checking."""
    get = sheet_lookup(sheet)
    og = {(g["category"], g["inst"]): g for g in orbit_gt}
    rows = []
    for r in sorted(census, key=lambda r: (r["category"], r["inst"])):
        sh, how = get(r["category"], r["inst"])
        g = og.get((r["category"], r["inst"]))
        wt = bool(r.get("closed_weld"))
        rows.append({
            "key": f"{r['category']}__{r['inst']}", "category": r["category"], "inst": r["inst"],
            "food_type": sh["food_type"] if sh else None, "sheet_match": how,
            "weight_g": sh["weight_g"] if sh and finite(sh.get("weight_g")) else None,
            "vol_gt": sh["volume_ml"] if sh else None, "kcal": sh.get("kcal") if sh else None,
            "watertight": wt, "mesh_vol": r.get("volume_closed_ml") if wt else None,
            "extent_cm": [round(e * 100, 2) for e in r["extent_raw"]], "bowl": bool(g["bowl"]) if g else "(" in r["category"],
            "in_orbit": g is not None, "closed_orbit_gt": bool(g["watertight"]) if g else None,
            "n_faces": r.get("n_faces_raw"), "n_components": r.get("n_components"),
            "n_nonmanifold_edges": r["edge_stats"]["n_nonmanifold"], "n_boundary_edges": r["edge_stats"]["n_boundary"],
        })
    return rows


def filter_reasons(g: dict) -> tuple[list[str], str, float | None]:
    """Candidate-filter reasons for one gt.json row -> (reasons, vol_basis, volume used)."""
    cat = g["category"]
    r: list[str] = []
    wt = bool(g.get("watertight")) and finite(g.get("mesh_vol"))
    vg = g.get("vol_gt") if finite(g.get("vol_gt")) else None
    vol = g["mesh_vol"] if wt else vg
    basis = "mesh" if wt else ("sheet" if vg else "none")
    grp = excluded_group(cat)
    if grp:
        r.append("category_excluded")
    if g.get("bowl"):
        r.append("bowl_scan")
    if "(" in cat:
        r.append("paren_category")
    if not wt:
        r.append("not_watertight")
    elif not vg or abs(g["mesh_vol"] / vg - 1) > 0.15:
        r.append("volume_disagree_15pct")
    if vol and g.get("weight_g"):
        if not 0.25 <= g["weight_g"] / vol <= 1.3:
            r.append("density_out_of_range")
    if max(g["extent_cm"]) > 22:
        r.append("too_large_22cm")
    if vol and vol > 700:
        r.append("too_big_700ml")
    return r, basis, vol


def build(gt: list[dict], selection: dict, rejects: dict, pool_rows: list[dict], split: dict, collision_files: set[str]) -> list[dict]:
    sel_keys = {c["key"] for c in selection["selected"]}
    pool_ids = {r["id"] for r in pool_rows}
    col_rej = {r["id"]: r["reason"] for r in rejects["rejects"]}
    down = {r["id"]: r["reason"] for r in rejects["downrank"]}
    split_by_id = {m["id"]: m for m in split["meshes"]}
    col_ids = {f.split(".v")[0] for f in collision_files}
    rows = []
    for g in gt:
        reasons, basis, vol = filter_reasons(g)
        oid = object_id(g["category"], g["inst"])
        passes = not reasons
        in_sel = g["key"] in sel_keys
        if passes and not in_sel:
            reasons.append("passes_not_selected" if g.get("in_orbit", True) else "passes_never_considered")
        if oid in col_rej:
            reasons.append("colour_reject")
        if in_sel and oid not in col_ids:
            reasons.append("missing_collision")
        if oid in down:
            reasons.append("downranked")
        status = next((s for s in PRIMARY_ORDER if s in reasons), "in_pool")
        sm = split_by_id.get(oid)
        rows.append({
            "key": g["key"], "id": oid, "category": g["category"], "inst": g["inst"], "food_type": g.get("food_type"),
            "weight_g": g.get("weight_g"), "sheet_vol_ml": g.get("vol_gt"), "mesh_vol_ml": g["mesh_vol"] if finite(g.get("mesh_vol")) else None,
            "kcal": g.get("kcal"), "extent_cm": g["extent_cm"], "watertight": bool(g.get("watertight")), "bowl": bool(g.get("bowl")),
            "vol_basis": basis, "density_g_ml": (g["weight_g"] / vol) if vol and g.get("weight_g") else None,
            "passes_filters": passes, "selected_56": in_sel, "in_pool_51": oid in pool_ids and oid not in col_rej,
            "split": sm["split"] if sm else None, "pool_status": sm["status"] if sm else None,
            "reasons": reasons, "status": status,
            "reason_text": col_rej.get(oid) or down.get(oid) or "",
            "excluded_group": excluded_group(g["category"]),
            **{k: g[k] for k in ("in_orbit", "closed_orbit_gt", "sheet_match", "n_faces", "n_components", "n_nonmanifold_edges", "n_boundary_edges") if k in g},
        })
    return rows


def fixability(r: dict) -> str:
    """Coarse class of each non-pool object (what could bring it in)."""
    if r["in_pool_51"]:
        return "in_pool"
    rs = set(r["reasons"])
    if "category_excluded" in rs or "bowl_scan" in rs or "paren_category" in rs:
        return "not_servable_by_this_generator"
    if "colour_reject" in rs:
        return "colour_texture_problem"
    if rs == {"passes_not_selected"}:
        return "add_now_extra_instance"
    if rs == {"passes_never_considered"}:
        return "add_now_never_considered"
    if "not_watertight" in rs:
        other = rs - {"not_watertight", "downranked"}
        return "repair_candidate" if not other else "repair_blocked_" + "+".join(sorted(other))
    if "volume_disagree_15pct" in rs:
        return "volume_disagree_check_scale_or_label"
    return "filtered_" + "+".join(sorted(rs - {"downranked"}))


def by_category(rows: list[dict]) -> list[dict]:
    cats = defaultdict(list)
    for r in rows:
        cats[r["category"]].append(r)
    out = []
    for c, v in sorted(cats.items()):
        out.append({
            "category": c, "objects": len(v), "watertight": sum(r["watertight"] for r in v),
            "pass_filters": sum(r["passes_filters"] for r in v), "selected_56": sum(r["selected_56"] for r in v),
            "in_pool_51": sum(r["in_pool_51"] for r in v),
            "split": ",".join(sorted({r["split"] for r in v if r["split"]})),
            "in_orbit": sum(bool(r.get("in_orbit")) for r in v), "fixability": ";".join(f"{k}:{n}" for k, n in sorted(Counter(r["fixability"] for r in v).items())),
            "status": ";".join(f"{k}:{n}" for k, n in sorted(Counter(r["status"] for r in v).items())),
        })
    return out


def summary(rows: list[dict]) -> dict:
    fx = Counter(r["fixability"] for r in rows)
    cats = {r["category"] for r in rows}
    pool_cats = {r["category"] for r in rows if r["in_pool_51"]}
    cand = [r for r in rows if r["fixability"] == "repair_candidate"]
    cand_cats = {r["category"] for r in cand}
    return {
        "objects": len(rows), "categories": len(cats), "watertight": sum(r["watertight"] for r in rows),
        "agree15_of_watertight": sum(r["watertight"] and "volume_disagree_15pct" not in r["reasons"] for r in rows),
        "pass_filters": sum(r["passes_filters"] for r in rows), "pass_filter_categories": len({r["category"] for r in rows if r["passes_filters"]}),
        "selected_56": sum(r["selected_56"] for r in rows), "in_orbit": sum(bool(r.get("in_orbit")) for r in rows),
        "watertight_in_orbit": sum(r["watertight"] and bool(r.get("in_orbit")) for r in rows),
        "watertight_outside_orbit": sum(r["watertight"] and not r.get("in_orbit") for r in rows),
        "pass_filters_outside_orbit": sum(r["passes_filters"] and not r.get("in_orbit") for r in rows), "in_pool_51": sum(r["in_pool_51"] for r in rows),
        "pool_categories": len(pool_cats), "primary_status": dict(Counter(r["status"] for r in rows)),
        "fixability": dict(fx), "any_reason_counts": dict(Counter(x for r in rows for x in r["reasons"])),
        "repair_candidates": len(cand), "repair_candidate_categories": len(cand_cats),
        "repair_candidate_new_categories": sorted(cand_cats - pool_cats),
        "pool_categories_list": sorted(pool_cats),
    }


def write(rows: list[dict], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for r in rows:
        r["fixability"] = fixability(r)
    (out / "inventory.json").write_text(json.dumps(rows, indent=1))
    keys = [k for k in rows[0] if k not in ("extent_cm", "reasons")] + ["extent_cm", "reasons"]
    with open(out / "inventory.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        for r in rows:
            w.writerow({**r, "extent_cm": "x".join(map(str, r["extent_cm"])), "reasons": "|".join(r["reasons"])})
    bc = by_category(rows)
    with open(out / "inventory_by_category.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(bc[0]))
        w.writeheader()
        w.writerows(bc)
    (out / "inventory_summary.json").write_text(json.dumps(summary(rows), indent=1))
    cand = [{k: r[k] for k in ("key", "id", "category", "inst", "weight_g", "sheet_vol_ml", "extent_cm", "density_g_ml")}
            for r in rows if r["fixability"] == "repair_candidate"]
    (out / "repair_candidates.json").write_text(json.dumps(cand, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    raw = Path(a.raw)
    orbit_gt = load_gt(raw / "data/metafood3d/e2e_scans/orbit")
    census = [json.loads(l) for l in (raw / "census.jsonl").read_text().splitlines() if l.strip()]
    sheet = json.loads((Path(a.out) / "sheet.json").read_text())
    gt = rows_from_census(census, sheet, orbit_gt)
    sel = json.loads((raw / "mf3dplate/selection.json").read_text())
    rej = json.loads((raw / "mf3dplate/asset_rejects.json").read_text())
    pool = [json.loads(l) for l in (raw / "mf3dplate/assets_mf3d.jsonl").read_text().splitlines() if l.strip()]
    split = json.loads((raw / "nightgen/SPLIT.json").read_text())
    col = {l.strip() for l in (raw / "collision_list.txt").read_text().splitlines() if l.strip().endswith(".npz")}
    rows = build(gt, sel, rej, pool, split, col)
    write(rows, Path(a.out))
    s = json.loads((Path(a.out) / "inventory_summary.json").read_text())
    print(json.dumps({k: v for k, v in s.items() if k != "pool_categories_list"}, indent=1))


if __name__ == "__main__":
    main()
