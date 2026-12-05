#!/usr/bin/env python3
"""mf3_foot: pre-flight of the EASY-single generator inputs on the cluster (docs/MF3D_SINGLE.md section 0.3).

For every row of the set's asset file: the mesh file exists, the collision cache the generator will look for exists (link target, not dangling), and for the OPEN-licence rows (whose plate-rule
footprint cannot be tested locally) the plate rule `synth.mesh_place.eligible(asset, "plate")` is evaluated on the REAL mesh footprint (trimesh must be importable: the generator's own
footprint_poly silently falls back to the bounding box without it, which this tool refuses).  MetaFood3D rows were tested per mesh from `results/mf3d/mesh_plate_eligibility.tsv`; their meshes are
large and are not opened here.  Writes the record and exits 1 when any row fails (an open object that fails is removed from the set, not replaced: docs/MF3D_SINGLE.md 0.3).
    python -m tools.mf3_foot --assets $S/mf3d/plan/assets_easy.jsonl --collision $S/mf3d/collision --out $S/mf3d/plan/preflight.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def check_rows(rows: list[dict], collision_dir: Path | None) -> list[dict]:
    import trimesh  # noqa: F401  (a missing trimesh must stop the job: footprint_poly would fall back to the box)
    from synth import mesh_place as mp

    out = []
    for a in rows:
        rec = {"id": a["id"], "source": a.get("source"), "path_ok": bool(a.get("path")) and Path(a["path"]).is_file(), "volume_ml": a.get("volume_ml")}
        if collision_dir is not None:
            c = Path(collision_dir) / f"{a['id']}.v2.npz"
            rec["collision_ok"] = c.exists()                      # exists() follows the link: a dangling link is False
        open_row = str(a["id"]).startswith("polyhaven_") or a.get("source") not in (None, "metafood3d")
        if open_row and rec["path_ok"]:
            poly = mp.footprint_poly(a, cache={})
            circ = float(np.linalg.norm(poly, axis=1).max()) * mp.SCALE_RANGE[1]
            rec["footprint_radius_x1.05_cm"] = round(100 * circ, 2)
            rec["eligible_reason"] = mp.eligible(a, "plate", frozenset(), None, 0.11)          # None = eligible
            rec["plate_ok"] = rec["eligible_reason"] is None
            rec["footprint_from"] = "mesh"
        elif open_row:
            rec["plate_ok"] = False
            rec["eligible_reason"] = "mesh file missing"
        else:
            rec["plate_ok"] = None                                # MetaFood3D: tested per mesh in the committed eligibility table
        rec["ok"] = bool(rec["path_ok"]) and rec.get("collision_ok", True) and rec["plate_ok"] is not False
        out.append(rec)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", required=True)
    ap.add_argument("--collision", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = [json.loads(ln) for ln in Path(a.assets).read_text().splitlines() if ln.strip()]
    recs = check_rows(rows, Path(a.collision) if a.collision else None)
    bad = [r for r in recs if not r["ok"]]
    Path(a.out).write_text(json.dumps({"n": len(recs), "n_bad": len(bad), "bad": [r["id"] for r in bad], "rows": recs}, indent=1) + "\n")
    print(f"{len(recs)} rows, {len(bad)} failing: {[r['id'] for r in bad]}")
    for r in recs:
        if r.get("footprint_from") == "mesh":
            print(f"  open {r['id']}: radius x1.05 {r['footprint_radius_x1.05_cm']} cm, eligible {r['plate_ok']} ({r['eligible_reason']})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
