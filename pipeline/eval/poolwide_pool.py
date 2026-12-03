"""poolwide step 5a: merge the v1 pool (56 rows) with the accepted extra / repaired meshes into pool_v2.

    python -m eval.poolwide_pool build --base assets_mf3d.jsonl --base-rejects asset_rejects.json --base-texstats texture_stats.json \
        --extra assets_add33.jsonl --extra assets_add114.jsonl [--extra assets_repaired.jsonl] \
        --extra-rejects rejects_extra.json --extra-texstats texstats_extra.json --audit audit.json --out-dir DIR

Writes in DIR: pool_v2.json (one entry per mesh: origin, status, volume source, density, audit flags, split left to SPLIT_v2),
pool_v2_index.jsonl (generator-ready rows = usable + usable_downranked, same schema as assets_mf3d.jsonl), texture_stats_v2.json,
asset_rejects_v2.json (union of the reject / down-rank files).

Status of a row: excluded_reject (visual / colour review), excluded_audit (extras only: sheet volume impossible for the mesh -- `hull`, `vol_ratio`
-- or density outside 0.2-1.6 g/mL), usable_downranked, usable. v1 meshes are never dropped by the audit (their split assignments are fixed); their
flags are reported in `audit_flags`. `mass_suspect` marks rows whose weight is out of line with the category (cat_density / atwater): fine for
segmentation and volume, not for calorie truth.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

HARD = {"hull", "vol_ratio", "density"}
SOFT_MASS = {"cat_density", "atwater"}


def read_jsonl(p) -> list[dict]:
    return [json.loads(l) for l in open(p) if l.strip()]


def merge_rejects(files: list[dict]) -> dict:
    out = {"rejects": [], "downrank": []}
    seen = set()
    for f in files:
        for k in out:
            for r in f.get(k, []):
                if (k, r["id"]) not in seen:
                    seen.add((k, r["id"]))
                    out[k].append(r)
    return out


def fill_from_sheet(rows: list[dict], sheet: list[dict]) -> int:
    """Rows whose (category, object) did not match the sheet exactly (typos: 'carrrot_8', 'new_edammame_4') have no mass / nutrition: take them
    from the fuzzy-matched sheet row and record it in `sheet_match`."""
    from .poolwide_inventory import sheet_lookup
    get = sheet_lookup(sheet)
    n = 0
    for r in rows:
        if r.get("mass_g") is None:
            sh, how = get(r["category"], r["object"])
            if sh:
                r.update(mass_g=sh["weight_g"], kcal=sh["kcal"], protein_g=sh["protein_g"], fat_g=sh["fat_g"], carb_g=sh["carb_g"],
                         fndds_code=sh["fndds"], ref_volume_ml=sh["volume_ml"], sheet_match=how)
                r["density_g_ml"] = sh["weight_g"] / r["volume_ml"] if r["volume_ml"] else None
                n += 1
    return n


def build(base: list[dict], extra: list[dict], rejects: dict, audit: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    rej = {r["id"]: r["reason"] for r in rejects["rejects"]}
    down = {r["id"]: r["reason"] for r in rejects["downrank"]}
    entries, index = [], []
    for origin, rows in (("v1", base), ("extra", extra)):
        for r in rows:
            a = audit.get(r["id"], {})
            flags = list(a.get("flags", []))
            hard = [f for f in flags if f in HARD]
            if r["id"] in rej:
                status, why = "excluded_reject", rej[r["id"]]
            elif origin == "extra" and hard:
                status, why = "excluded_audit", ",".join(hard)
            elif r["id"] in down:
                status, why = "usable_downranked", down[r["id"]]
            else:
                status, why = "usable", ""
            e = {"id": r["id"], "category": r["category"], "name": r["name"], "origin": r.get("pool", "v1") if origin == "extra" else "v1",
                 "status": status, "reason": why, "volume_ml": r["volume_ml"], "volume_source": r["volume_source"], "mass_g": r.get("mass_g"),
                 "density_g_ml": r.get("density_g_ml"), "extent_m": r["extent_m"], "audit_flags": flags,
                 "mass_suspect": bool(set(flags) & SOFT_MASS), "split": None}
            entries.append(e)
            if status.startswith("usable"):
                row = dict(r)
                row.update(pool=e["origin"], status=status, audit_flags=flags, mass_suspect=e["mass_suspect"])
                index.append(row)
    return entries, index


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--base", required=True)
    b.add_argument("--base-rejects", required=True)
    b.add_argument("--base-texstats", required=True)
    b.add_argument("--extra", action="append", default=[])
    b.add_argument("--extra-rejects", action="append", default=[])
    b.add_argument("--extra-texstats", action="append", default=[])
    b.add_argument("--audit", default=None)
    b.add_argument("--sheet", default=None, help="sheet.json: fills mass for rows that matched the sheet only by fuzzy name")
    b.add_argument("--drop-id", action="append", default=[], help="ids to drop from --extra (superseded rows)")
    b.add_argument("--drop-ids-file", default=None, help="jsonl whose rows' ids are dropped from the earlier --extra files (later files win)")
    b.add_argument("--out-dir", required=True)
    a = ap.parse_args()
    base = read_jsonl(a.base)
    extra: list[dict] = []
    for p in a.extra:                                               # a later file replaces rows of the same id
        new = read_jsonl(p)
        ids = {r["id"] for r in new}
        extra = [r for r in extra if r["id"] not in ids] + new
    if a.sheet:
        print("mass filled from fuzzy sheet match:", fill_from_sheet(extra, json.loads(Path(a.sheet).read_text())))
    rejects = merge_rejects([json.loads(Path(p).read_text()) for p in [a.base_rejects, *a.extra_rejects]])
    audit = {}
    if a.audit:
        audit = {r["id"]: r for r in json.loads(Path(a.audit).read_text())}
    entries, index = build(base, extra, rejects, audit)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tex = json.loads(Path(a.base_texstats).read_text())
    for p in a.extra_texstats:
        tex.update(json.loads(Path(p).read_text()))
    (out / "texture_stats_v2.json").write_text(json.dumps({k: v for k, v in tex.items() if k in {r["id"] for r in index}}, indent=0))
    (out / "asset_rejects_v2.json").write_text(json.dumps(rejects, indent=1))
    with open(out / "pool_v2_index.jsonl", "w") as f:
        for r in index:
            f.write(json.dumps(r) + "\n")
    cnt = Counter((e["origin"], e["status"]) for e in entries)
    usable = [e for e in entries if e["status"].startswith("usable")]
    pool = {"version": "pool_v2", "n_entries": len(entries), "n_usable": len(usable), "categories_usable": len({e["category"] for e in usable}),
            "by_origin_status": {f"{o}/{s}": n for (o, s), n in sorted(cnt.items())}, "meshes": entries}
    (out / "pool_v2.json").write_text(json.dumps(pool, indent=1))
    print(json.dumps({k: v for k, v in pool.items() if k != "meshes"}, indent=1))


if __name__ == "__main__":
    main()
