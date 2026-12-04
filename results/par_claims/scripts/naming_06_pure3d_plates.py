"""naming claims audit, script 6: pure-3D arms (Uni3D, PointLLM; docs/NAME_3D.md D5) all items vs plates, GT condition, DEV.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_06_pure3d_plates.py

Reads the local per-item records /home/nate/data/foodseg_main/name3d/score/pllm_dev/score_dev.json (NOT committed; its summary is the committed
results/name3d/dev/pllm_uni3d_score_dev.md) and the vessel of each scene (gt.json container kind).  Writes naming_recompute/06_pure3d_plates.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

CONT = K.containers()
d = json.loads((K.N3D_LOCAL / "score/pllm_dev/score_dev.json").read_text())
rec = d["records"]
out = {"keys": {c: {m: len(v) for m, v in rec[c].items()} for c in rec}}
res = {}
for cond in ("gt", "sam"):
    for grp, arms in rec[cond].items():
        for arm, rows in arms.items():
            if not (arm.startswith("D.pointllm") or arm.startswith("R.uni3d.b_swapyz.V1") or arm.startswith("R.uni3d.b_asis.V1") or arm in ("c4.T0.Cj",)):
                continue
            e = {}
            for which in ("all", "plate", "bowl"):
                rr = [r for r in rows if which == "all" or CONT[r[0]] == which]
                if not rr:
                    continue
                for f, k in (("exact", 4), ("price", 6)):
                    e[f"{which}_{f}"] = K.boot_ci([r[k] for r in rr], [r[0] for r in rr])
                e[f"{which}_n"] = len(rr)
            res[f"{cond}:{grp}:{arm}"] = e
out["arms"] = res
K.dump(out, "06_pure3d_plates.json")
for k, e in res.items():
    if k.startswith("gt:"):
        print(k.ljust(52), " | ".join(f"{w} n={e[w+'_n']} price {100*e[w+'_price'][0]:.1f} [{100*e[w+'_price'][1]:.1f},{100*e[w+'_price'][2]:.1f}] exact {100*e[w+'_exact'][0]:.1f}" for w in ("all", "plate") if w + "_n" in e))
