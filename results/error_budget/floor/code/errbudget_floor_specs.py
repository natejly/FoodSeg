"""MPM volume conservation / spec-vs-scene volume from the settled spec.json + gt.json files (stdlib + statistics; cluster).

    python3 errbudget_floor_specs.py OUT.csv ROOT [ROOT ...]     ROOT = .../nvpilot_v3 or .../nvpilot_v4_test (contains <split>/{specs,scans})
"""
import csv
import json
import sys
from pathlib import Path

rows = []
for root in map(Path, sys.argv[2:]):
    for sp in sorted(root.glob("*/specs/*/spec.json")):
        scene = sp.parent.name
        gtp = sp.parent.parent.parent / "scans" / scene / "gt.json"
        if not gtp.exists():
            continue
        s, g = json.loads(sp.read_text()), json.loads(gtp.read_text())
        gi = {it["id"]: it for it in g["items"]}
        for it in s["items"]:
            d = it.get("disp") or {}
            o = gi.get(it["id"])
            rows.append(dict(root=root.name, split=sp.parent.parent.parent.name, scene=scene, id=it["id"], name=it["name"], source=it["source"],
                             kind=(it.get("shape") or {}).get("kind"), mpm=bool(it.get("mpm")), volume_spec_ml=it.get("volume_ml"),
                             volume_ml_raw=it.get("volume_ml_raw"), vol_change=d.get("vol_change"), flipped_frac=d.get("flipped_frac"),
                             rms_mm=d.get("rms_mm"), max_mm=d.get("max_mm"), gt_volume_ml=o and o["volume_ml"],
                             scene_volume_ml=o and o["scene_volume_ml"], off=o and o["off_container"], vsf=o and o.get("visible_surface_frac"),
                             fit_rms_m=it.get("mpm_fit_rms_m"), cloth=bool(it.get("cloth")), volume_source=None))
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "items")
