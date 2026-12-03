"""poolwide step 2 helpers for the 33 extra MetaFood3D meshes: index post-processing and the collision / colour report.

    python -m eval.poolwide_add33 prep  --selection selection_33.json --out selection_for_index.json
    python -m eval.poolwide_add33 post  --index assets_add33_raw.jsonl --out assets_add33.jsonl
    python -m eval.poolwide_add33 collision --index assets_add33.jsonl --cache DIR --out collision_report_33.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def prep(selection: Path, out: Path) -> int:
    ex = json.loads(Path(selection).read_text())["extra"]
    Path(out).write_text(json.dumps({"selected": ex}))
    return len(ex)


def post_rows(rows: list[dict], tag: str = "v2_extra33", report: dict | None = None) -> list[dict]:
    """Same fields as $P/mf3dplate/assets_mf3d.jsonl; the split is left to the pool builder (`split: null`) and the
    provenance is recorded."""
    out = []
    for r in rows:
        r = dict(r)
        r["split"] = None
        r["pool"] = tag
        if report is not None:                                  # repaired meshes: the OBJ is a closed copy (poolwide_patch), say so
            rp = report.get((r["category"], r["object"]))
            r["volume_source"] = "mesh_repaired_meshfix"
            r["repair"] = {k: rp.get(k) for k in ("meshfix_volume_ml", "open_div_ml", "open_boundary_edges", "n_new_faces", "n_removed_faces",
                                                 "n_new_vertices")} if rp else None
        r["leakage_note"] = "object also used to tune single-item (MF3D e2e) constants"
        out.append(r)
    return out


def collision_report(rows: list[dict], cache: Path) -> list[dict]:
    from synth import collision
    import trimesh
    rep = []
    for r in rows:
        p = Path(cache) / f"{r['id']}.{collision.CACHE_VERSION}.npz"
        if not p.exists():
            rep.append({"id": r["id"], "ok": False, "error": "missing cache"})
            continue
        parts = collision.load(p)
        hv = 0.0
        for v in parts:
            try:
                hv += float(trimesh.convex.convex_hull(v).volume) if False else float(__import__("scipy.spatial", fromlist=["ConvexHull"]).ConvexHull(v).volume)
            except Exception:
                pass
        ratio = hv * (r["to_m"] ** 3) * 1e6 / r["volume_ml"] if r.get("volume_ml") else None
        ok = ratio is not None and 0.8 <= ratio <= 3.0
        rep.append({"id": r["id"], "ok": bool(ok), "n_parts": len(parts), "hull_sum_over_mesh_volume": ratio})
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prep"); s.add_argument("--selection", required=True); s.add_argument("--out", required=True)
    s = sub.add_parser("post"); s.add_argument("--index", required=True); s.add_argument("--out", required=True)
    s.add_argument("--tag", default="v2_extra33"); s.add_argument("--report", default=None)
    s = sub.add_parser("collision"); s.add_argument("--index", required=True); s.add_argument("--cache", required=True); s.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "prep":
        print(prep(Path(a.selection), Path(a.out)), "selected")
    elif a.cmd == "post":
        rows = [json.loads(l) for l in open(a.index) if l.strip()]
        rep = None
        if a.report:
            rep = {(r["category"], r["inst"]): r for r in map(json.loads, open(a.report))}
        Path(a.out).write_text("".join(json.dumps(r) + "\n" for r in post_rows(rows, a.tag, rep)))
        print(len(rows), "rows")
    else:
        rows = [json.loads(l) for l in open(a.index) if l.strip()]
        rep = collision_report(rows, Path(a.cache))
        Path(a.out).write_text(json.dumps(rep, indent=1))
        print(sum(r["ok"] for r in rep), "ok of", len(rep))


if __name__ == "__main__":
    main()
