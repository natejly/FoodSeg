"""Verifier-2: median APE of F / P / L on the MF3D held-out sets under both truth definitions (mesh_vol = the clean-set benchmark; vol_gt = what
real_defaults_stats.truth_of falls back to for kinds other than 'mf3d', i.e. mf3dd and mf3dn5).

    python verify2_truthcheck.py ALL.csv GTVOLS.csv HELD.txt
"""
import csv
import sys

import numpy as np

held = set(open(sys.argv[3]).read().strip().split(","))
gt = {(r["set"], r["key"]): r for r in csv.DictReader(open(sys.argv[2]))}
rows = {}
for r in csv.DictReader(open(sys.argv[1])):
    rows.setdefault((r["set"], r["cfg"]), {})[r["key"]] = r
print("set | n | truth | " + " | ".join(f"med APE {c}" for c in "FPL") + " | mean |mesh_vol/vol_gt-1| %")
GS = {"mf_s1": "mf3d", "mf_s1x15": "mf3d", "mfn5_dd": "mf3dn5"}
for st in ("mf3d", "mf3dd", "mf3dn5", "mf_s1", "mf_s1x15", "mfn5_dd"):
    gs = GS.get(st, st)
    keys = [k for k, g in ((k, gt.get((gs, k))) for k in rows[(st, "F")]) if g and g["watertight"] == "True" and g["bowl"] != "True" and k in held]
    dif = np.mean([abs(float(gt[(gs, k)]["mesh_vol"]) / float(gt[(gs, k)]["vol_gt"]) - 1) * 100 for k in keys])
    for tname in ("mesh_vol", "vol_gt"):
        out = []
        for c in "FPL":
            e = [100 * (float(rows[(st, c)][k]["est"]) / float(gt[(gs, k)][tname]) - 1) for k in keys]
            out.append(f"{np.median(np.abs(e)):.2f}")
        print(f"{st} | {len(keys)} | {tname} | " + " | ".join(out) + f" | {dif:.2f}")
