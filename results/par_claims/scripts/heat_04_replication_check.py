"""PAR/claims, study heat: the replication check of docs/HEATMAP_CONSENSUS.md section 1 ("point-for-point identical ... max deviation 0.0 m", "max relative
deviation 4.4e-16", "median 4.0 %, p90 19.2 % over 81 items").  The per-scene validation records written by `eval.heat_field --validate` are NOT in any
committed file; they are read here from the local mirror of the cluster outputs (/tmp/heat/{single,food,test/field}/<scene>.heat.json, the same files the
reports were built from).  The 4.0 % / 19.2 % instance-level figure is in the committed results/heat/single/extras.md (compared, not recomputed).

    nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_04_replication_check.py
Writes results/par_claims/heat_recompute/04_replication_check.json
"""
from __future__ import annotations

import glob
import json
from pathlib import Path

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
sets = {"single": "/tmp/heat/single/*.heat.json", "food": "/tmp/heat/food/*.heat.json", "test": "/tmp/heat/test/field/*.heat.json"}
res = {}
example = None
for k, pat in sets.items():
    fs = sorted(glob.glob(pat))
    mx_cloud, n_bc, n_used = 0.0, 0, 0
    rel_vals, keys = [], set()
    n_cloud_missing = 0
    for f in fs:
        x = json.loads(Path(f).read_text())
        c = x.get("cloud_max_dev_m")
        if c is None:
            n_cloud_missing += 1
        else:
            mx_cloud = max(mx_cloud, float(c))
        bc = x.get("baseline_check")
        if bc:
            n_bc += 1
            if example is None:
                example = {"file": f, "baseline_check": bc}
            keys.update(bc.keys())
            mine, ref = bc.get("mine") or {}, bc.get("ref") or {}
            for i, rv in ref.items():
                if i in mine and rv and float(rv) != 0.0:
                    rel_vals.append(abs(float(mine[i]) / float(rv) - 1.0))
            n_used += 1 if bc.get("used") else 0
    res[k] = {"n_scene_files": len(fs), "n_with_baseline_check": n_bc, "n_cloud_missing": n_cloud_missing, "max_cloud_max_dev_m": mx_cloud,
              "n_items_compared": len(rel_vals), "max_rel_dev_item_volume": max(rel_vals) if rel_vals else None, "n_used_true": n_used, "baseline_check_keys": sorted(keys)}
    print(k, res[k])
print("example baseline_check:", json.dumps(example)[:800] if example else None)
ex = (REPO / "results/heat/single/extras.md").read_text()
res["committed_extras_md_region_emulation_line"] = [ln for ln in ex.splitlines() if ln.startswith("n = ")]
res["example"] = example
json.dump(res, open(OUT / "04_replication_check.json", "w"), indent=1)
