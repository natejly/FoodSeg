"""Load every asset mesh, report watertightness + volume; write assets/manifest.json (metric, metres).
    python check_assets.py <assets_dir>"""
import sys, json
from pathlib import Path
import numpy as np, trimesh

root = Path(sys.argv[1])
rows = []
for obj in sorted(root.glob("*/*/textured.obj")) + sorted(root.glob("gso/*/meshes/model.obj")):
    src = "ycb" if "ycb" in obj.parts[-3:-1] or obj.parts[-3] == "ycb" else "gso"
    name = obj.parent.name if src == "ycb" else obj.parent.parent.name
    try:
        m = trimesh.load(obj, force="mesh", process=False)
        m = trimesh.Trimesh(m.vertices, m.faces, process=True)   # drop UVs so texture seams weld
        m.merge_vertices(); m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
        bb = m.extents
        r = dict(name=name, src=src, path=str(obj.relative_to(root)), watertight=bool(m.is_watertight),
                 volume_ml=float(abs(m.volume) * 1e6) if m.is_watertight else None,
                 extents_cm=[round(float(x) * 100, 1) for x in bb], n_faces=len(m.faces),
                 bodies=len(m.split(only_watertight=False)), winding=bool(m.is_winding_consistent))
    except Exception as e:  # noqa: BLE001
        r = dict(name=name, src=src, path=str(obj), error=str(e))
    rows.append(r)
    print(r)
json.dump(rows, open(root / "manifest.json", "w"), indent=1)
