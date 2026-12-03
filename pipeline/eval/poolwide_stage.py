"""poolwide step 1: the 33 passing-but-unselected MetaFood3D objects, and one streaming pass over 3D_Mesh.tar.gz.

    python -m eval.poolwide_stage select --orbit ORBIT_DIR --out selection_33.json
    python -m eval.poolwide_stage extract --tar 3D_Mesh.tar.gz --sel selection_33.json --full-out DIR --geom-out DIR

`select` re-runs the selection of scripts/bouchet/mf3dplate_select_extract.py (same filters) and returns the candidates that
were NOT selected (89 - 56 = 33). `extract` streams the tar once: every .obj of all 299 objects goes to GEOM/<cat>/<obj>.obj
(geometry only, for the repair study) and every file of the 33 objects goes to FULL/3D_Mesh/<cat>/<obj>/ (textures included,
.mtl/.obj texture names fixed for Linux case).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import tarfile
from pathlib import Path


def _sel_mod():
    here = Path(__file__).resolve()
    for up in here.parents:
        p = up / "scripts" / "bouchet" / "mf3dplate_select_extract.py"
        if p.exists():
            spec = importlib.util.spec_from_file_location("mf3dplate_select_extract", p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise FileNotFoundError("scripts/bouchet/mf3dplate_select_extract.py not found next to this checkout")


def _all_candidates(m, orbit: Path) -> list[dict]:
    """89 candidates: copy of the filter loop of select() without the per-category truncation."""
    import math
    cand = []
    for f in sorted(Path(orbit).glob("*/gt.json")):
        g = json.load(open(f))
        mv, vg = g.get("mesh_vol"), g.get("vol_gt")
        if not (isinstance(mv, (int, float)) and math.isfinite(mv)):
            continue
        if not vg or abs(mv / vg - 1) > 0.15:
            continue
        dens = g["weight_g"] / mv
        if g["bowl"] or g["category"] in m.EXCLUDE_CATS or "(" in g["category"]:
            continue
        if not 0.25 <= dens <= 1.3 or max(g["extent_cm"]) > 22 or mv > 700:
            continue
        cand.append({"key": g["key"], "category": g["category"], "food_type": g["food_type"], "inst": g["inst"],
                     "mesh_vol_ml": mv, "vol_gt_ml": vg, "weight_g": g["weight_g"], "density": dens,
                     "extent_cm": g["extent_cm"], "agree": abs(mv / vg - 1)})
    return cand


def select_extra(orbit: Path) -> dict:
    m = _sel_mod()
    sel, _ = m.select(orbit)
    allc = _all_candidates(m, orbit)
    have = {c["key"] for c in sel}
    extra = [c for c in sorted(allc, key=lambda c: (c["category"], c["agree"])) if c["key"] not in have]
    return {"n_candidates": len(allc), "n_selected_existing": len(sel), "n_extra": len(extra), "extra": extra}


def fix_case(d: Path) -> list[str]:
    return _sel_mod().fix_case(d)


def extract(tar_path: Path, extra: list[dict], full_out: Path, geom_out: Path | None) -> dict:
    want = {(c["category"], c["inst"]) for c in extra}
    got_full: dict = {}
    n_geom = 0
    with tarfile.open(tar_path, "r|gz") as t:
        for mem in t:
            parts = Path(mem.name).parts
            if not mem.isfile() or len(parts) != 4:
                continue
            cat, obj, fn = parts[1], parts[2], parts[3]
            is_obj = fn.lower().endswith(".obj")
            is_want = (cat, obj) in want
            is_obj = is_obj and geom_out is not None
            if not (is_obj or is_want):
                continue
            data = t.extractfile(mem).read()
            if is_obj:
                dest = geom_out / cat / f"{obj}__{fn}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                n_geom += 1
            if is_want:
                dest = full_out / "3D_Mesh" / cat / obj / fn
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
                got_full.setdefault((cat, obj), []).append(fn)
    fixes = {}
    for (cat, obj) in got_full:
        n = fix_case(full_out / "3D_Mesh" / cat / obj)
        if n:
            fixes[f"{cat}/{obj}"] = n
    return {"obj_files_geom": n_geom, "full_objects": len(got_full), "missing_full": sorted(map(list, want - set(got_full))),
            "case_fixes": fixes}


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select")
    s.add_argument("--orbit", required=True)
    s.add_argument("--out", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--tar", required=True)
    e.add_argument("--sel", required=True)
    e.add_argument("--full-out", required=True)
    e.add_argument("--geom-out", default=None, help="omit to skip the geometry-only copy of all .obj files")
    e.add_argument("--result", required=True)
    a = ap.parse_args()
    if a.cmd == "select":
        r = select_extra(Path(a.orbit))
        Path(a.out).write_text(json.dumps(r, indent=1))
        print({k: v for k, v in r.items() if k != "extra"})
    else:
        r = json.loads(Path(a.sel).read_text())
        res = extract(Path(a.tar), r["extra"], Path(a.full_out), Path(a.geom_out) if a.geom_out else None)
        Path(a.result).write_text(json.dumps(res, indent=1))
        print(json.dumps({k: (v if k != "case_fixes" else len(v)) for k, v in res.items()}))


if __name__ == "__main__":
    main()
