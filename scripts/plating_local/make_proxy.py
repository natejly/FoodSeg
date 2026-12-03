"""Hull proxy meshes for the local preview: convex hull of every CoACD part union per asset (collision/<id>.v2.npz -> proxy/<id>.npz).
Run from the working dir (collision/, assets_val.jsonl, assets_test.jsonl).  Hulls over-estimate concave scans (volume up to 1.7x): layout statistics only."""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
from synth import plating  # noqa: E402

Path("proxy").mkdir(exist_ok=True)
for f in ("assets_val.jsonl", "assets_test.jsonl"):
    for line in open(f):
        a = json.loads(line)
        z = np.load(f"collision/{a['id']}.v2.npz")
        V = np.concatenate(np.split(z["V"], np.cumsum(z["n"])[:-1]))
        h = trimesh.convex.convex_hull(plating.reduce_part(V, 600))
        np.savez_compressed(f"proxy/{a['id']}.npz", V=np.asarray(h.vertices, np.float32), F=np.asarray(h.faces, np.int32))
        print(a["category"], len(h.faces), round(h.volume * 1e6), round(a["volume_ml"]))
