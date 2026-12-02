"""MF3D plated pilot, step 1: choose rigid-friendly watertight MetaFood3D objects and extract only those.

    python mf3dplate_select_extract.py --orbit P/data/metafood3d/e2e_scans/orbit --tar P/data/metafood3d/3D_Mesh.tar.gz \
        --out S/mf3dplate/meshes --selection P/mf3dplate/selection.json

Selection: finite mesh volume that agrees with the spreadsheet volume within 15 %, plausible density
(weight / volume 0.25-1.3 g/mL), not a bowl scan, not a liquid / pile / puree food, <= 22 cm, <= 700 mL;
best-agreeing object per category (two for categories that are served in multiples).
The tar is streamed once; the .mtl / .obj texture references are repaired for Linux file-name case.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import tarfile
from pathlib import Path

EXCLUDE_CATS = {"Soup", "Applesauce", "Guacamole", "Pudding", "Yogurt", "Mashed_Potato", "Cottage cheese", "Ice_cream",
                "Rice", "Fried_rice", "Mac",                                   # liquid / pile / puree
                "Beans", "Coleslaw", "Peanuts", "Nachos", "Tuna_salad", "Stew_Beef", "Grapes", "Bacon",   # piles / tangles
                "Whole_Chicken", "Pineapple", "Papaya", "Steak"}               # too big / mass inconsistent with volume
MULTI = {"Cookies", "Chicken_Nugget", "Strawberry", "Sushi", "Gyoza"}


def select(orbit: Path) -> tuple[list[dict], dict]:
    rows = [json.load(open(f)) for f in sorted(orbit.glob("*/gt.json"))]
    stats = {"objects": len(rows), "watertight": 0, "vol_agree_15pct": 0, "after_filters": 0}
    cand = []
    for g in rows:
        mv, vg = g.get("mesh_vol"), g.get("vol_gt")
        if not (isinstance(mv, (int, float)) and math.isfinite(mv)):
            continue
        stats["watertight"] += 1
        if not vg or abs(mv / vg - 1) > 0.15:
            continue
        stats["vol_agree_15pct"] += 1
        dens = g["weight_g"] / mv
        if g["bowl"] or g["category"] in EXCLUDE_CATS or "(" in g["category"]:
            continue
        if not 0.25 <= dens <= 1.3 or max(g["extent_cm"]) > 22 or mv > 700:
            continue
        cand.append({"key": g["key"], "category": g["category"], "food_type": g["food_type"], "inst": g["inst"], "mesh_vol_ml": mv,
                     "vol_gt_ml": vg, "weight_g": g["weight_g"], "density": dens, "extent_cm": g["extent_cm"],
                     "agree": abs(mv / vg - 1)})
    stats["after_filters"] = len(cand)
    by: dict = {}
    for c in sorted(cand, key=lambda c: (c["agree"], c["key"])):
        by.setdefault(c["category"], []).append(c)
    sel = [c for cat, v in sorted(by.items()) for c in v[: 2 if cat in MULTI else 1]]
    stats["categories"] = len(by)
    stats["selected"] = len(sel)
    return sel, stats


def fix_case(d: Path) -> list[str]:
    """Make the obj's mtllib and the mtl's map_* texture names match the files on disk (case-insensitive match)."""
    notes = []
    files = {p.name.lower(): p.name for p in d.iterdir()}
    for p in d.glob("*.obj"):
        txt = p.read_text(errors="replace")

        def sub_mtl(m):
            real = files.get(m.group(1).strip().lower())
            return f"mtllib {real}" if real else m.group(0)
        new = re.sub(r"^mtllib\s+(.+)$", sub_mtl, txt, flags=re.M)
        if new != txt:
            p.write_text(new)
            notes.append(f"{p.name}: mtllib")
    for p in d.glob("*.mtl"):
        txt = p.read_text(errors="replace")

        def sub_map(m):
            real = files.get(Path(m.group(2).strip().replace("\\", "/")).name.lower())
            return f"{m.group(1)} {real}" if real else m.group(0)
        new = re.sub(r"^(map_\w+)\s+(.+)$", sub_map, txt, flags=re.M)
        if new != txt:
            p.write_text(new)
            notes.append(f"{p.name}: map")
    return notes


def extract(tar_path: Path, sel: list[dict], out: Path) -> dict:
    want = {(c["category"], c["inst"]) for c in sel}
    got: dict = {}
    out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tar_path, "r|gz") as t:
        for m in t:
            parts = Path(m.name).parts
            if not m.isfile() or len(parts) != 4 or (parts[1], parts[2]) not in want:
                continue
            dest = out / "/".join(parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(t.extractfile(m).read())
            got.setdefault((parts[1], parts[2]), []).append(parts[3])
    fixes = {}
    for (cat, obj), fs in got.items():
        n = fix_case(out / "3D_Mesh" / cat / obj)
        if n:
            fixes[f"{cat}/{obj}"] = n
    missing = sorted(want - set(got))
    return {"extracted": len(got), "missing": missing, "case_fixes": fixes}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--orbit", required=True)
    ap.add_argument("--tar", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--selection", required=True)
    a = ap.parse_args()
    sel, stats = select(Path(a.orbit))
    Path(a.selection).write_text(json.dumps({"stats": stats, "selected": sel}, indent=1))
    print(json.dumps(stats), flush=True)
    for c in sel:
        print(f"  {c['key']:55s} vol {c['mesh_vol_ml']:7.1f} w {c['weight_g']:6.1f} rho {c['density']:.2f} ext {c['extent_cm']}", flush=True)
    res = extract(Path(a.tar), sel, Path(a.out))
    print(json.dumps({k: (v if k != "case_fixes" else len(v)) for k, v in res.items()}), flush=True)
    Path(a.selection).with_name("extract_result.json").write_text(json.dumps(res, indent=1))
