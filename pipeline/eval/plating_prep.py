"""One-off caches for the plating benchmark (CPU): stable resting poses of every asset (synth.plating) and the decimated meshes (synth.plating_metrics).

    python -m eval.plating_prep --assets assets_all.jsonl --collision-cache DIR --pose-cache DIR --mesh-cache DIR [--ids ID ...]

Poses come from the CoACD parts in the collision cache (the parts must exist: they do for every asset the nightgen chain served); meshes are decimated to
plating_metrics.MAX_FACES faces once per asset.  Both caches are plain npz per asset id; a second run is a no-op.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--collision-cache", required=True)
    ap.add_argument("--pose-cache", required=True)
    ap.add_argument("--mesh-cache", required=True)
    ap.add_argument("--ids", nargs="*", default=None)
    a = ap.parse_args(argv)
    from synth import plating, plating_metrics
    rows = [json.loads(ln) for ln in Path(a.assets).read_text().splitlines() if ln.strip()]
    for r in rows:
        if a.ids and r["id"] not in a.ids:
            continue
        t = time.time()
        col = Path(a.collision_cache) / f"{r['id']}.v2.npz"
        if not col.exists():
            print(r["id"], "NO collision parts, skipped", flush=True)
            continue
        it = {"asset_id": r["id"], "scale": 1.0, "to_m": r.get("to_m", 1.0), "collision": str(col), "volume_ml": r["volume_ml"], "mass_g": r.get("mass_g"),
              "mesh": r["path"], "fmt": r["fmt"], "up_axis": r.get("up_axis", "Z")}
        g = plating.item_geom(it, pose_cache=Path(a.pose_cache))
        V, F = plating_metrics.load_item_local(it, Path("."), Path(a.mesh_cache))
        print(f"{r['id']}: {len(g.poses)} stable poses, mesh {len(F)} faces, {time.time() - t:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
