"""Verifier-2 (cluster login node, stdlib): dump mesh_vol / vol_gt / watertight / bowl of every MF3D e2e scan gt.json (and mf3d_dd / mf3d_n5 copies) to a CSV."""
import csv
import json
import sys
from pathlib import Path

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
rows = []
for name, d in (("mf3d", P / "data/metafood3d/e2e_scans"), ("mf3dd", P / "resume_pose2/data/mf3d_dd"), ("mf3dn5", P / "resume_hull/data/mf3d_n5")):
    for g in sorted((d / "orbit").glob("*/gt.json")):
        j = json.loads(g.read_text())
        rows.append({"set": name, "key": g.parent.name, "watertight": j.get("watertight"), "bowl": j.get("bowl"), "mesh_vol": j.get("mesh_vol"), "vol_gt": j.get("vol_gt"),
                     "vol_gt_src": j.get("truth_src")})
with open(sys.argv[1], "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows))
