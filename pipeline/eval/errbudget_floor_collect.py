"""Collect the default-A-orbit run on all MF3D scans into one CSV (stdlib only; runs on the cluster).

    python3 errbudget_floor_collect.py RAW_DIR SCANS_DIR OUT.csv      (RAW_DIR = .../defA/A/orbit)
"""
import csv
import json
import sys
from pathlib import Path

raw, scans, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = []
for f in sorted(raw.glob("*.json")):
    j = json.loads(f.read_text())
    key = j["key"]
    g = json.loads((scans / key / "gt.json").read_text().replace("NaN", "null"))
    r = {"key": key, "category": g["category"], "bowl": g["bowl"], "watertight": g["watertight"], "sheet_ml": g["vol_gt"],
         "mesh_ml": g["mesh_vol"], "weight_g": g["weight_g"], "ext_x": g["extent_cm"][0], "ext_y": g["extent_cm"][1],
         "ext_z": g["extent_cm"][2], "error": j.get("error", "")}
    res = j.get("result")
    if res:
        it = res["items"][0] if res.get("items") else {}
        c = (res.get("support") or {}).get("carve") or {}
        r.update(est_ml=sum((i.get("volume_ml") or 0.0) for i in res.get("items", []) if i["volume_envelope_ml"] > 0), est_totals_ml=res["totals"]["volume_ml"], env_ml=it.get("volume_envelope_ml"), carved_ml=it.get("volume_carved_ml"),
                 carve_used=c.get("used"), sigma_mm=c.get("sigma_mm"), margin_mm=c.get("margin_mm"), n_items=len(res.get("items", [])),
                 pose_mode=((res.get("support") or {}).get("pose_correct") or {}).get("mode"))
    rows.append(r)
cols = sorted({k for r in rows for k in r})
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, cols)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", out)
