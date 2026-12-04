"""PAR/claims, study heat: the H1 diagnostics of docs/HEATMAP_CONSENSUS.md section 2 (per-name AUC raw vs cross-name normalised, Brier, top-1, entropy terciles)
recomputed from the per-scene diagnostics written by `eval.heat_report diag` (local mirror /tmp/heat/rep/{single,test}/diag.json, 25 DEV and 29 TEST scenes),
for all scenes and for PLATE scenes only (container from the volseg gtinfo of the scenes).  The all-scene values are compared with the committed
results/heat/{single,test}/diag.md.

    nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_03_h1_plates.py
Writes results/par_claims/heat_recompute/03_h1_plates.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(REPO / "pipeline"))
from eval import heat_score as S  # noqa: E402

OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
SETS = {"dev": ("/tmp/heat/rep/single/diag.json", "/tmp/heat/volseg/gtinfo.json", REPO / "results/heat/single/diag.md"),
        "test": ("/tmp/heat/rep/test/diag.json", "/tmp/heat/test/gtinfo.json", REPO / "results/heat/test/diag.md")}


def pw(per, scenes, k, w="n_food"):
    v = [(per[s][k], max(per[s].get(w, 1), 1)) for s in scenes if k in per[s] and np.isfinite(per[s][k])]
    return {"scene_mean": float(np.mean([x for x, _ in v])), "point_weighted": float(np.average([x for x, _ in v], weights=[y for _, y in v])), "n_scenes": len(v)}


def summary(per, scenes):
    out = {"n_scenes": len(scenes)}
    for k in ("acc_food_names_only_p", "acc_food_names_only_rescale", "acc_food_h0", "acc_band_p", "acc_interior_p", "acc_band_h0", "acc_interior_h0", "brier_p", "brier_raw", "nll_p"):
        out[k] = pw(per, scenes, k)
    a_raw = [d["auc_a"] for s in scenes for d in per[s]["aucs"].values() if np.isfinite(d["auc_a"])]
    a_p = [d["auc_p"] for s in scenes for d in per[s]["aucs"].values() if np.isfinite(d["auc_p"])]
    out["auc"] = {"n_names": len(a_p), "raw_mean": float(np.mean(a_raw)), "raw_median": float(np.median(a_raw)), "norm_mean": float(np.mean(a_p)), "norm_median": float(np.median(a_p)),
                  "norm_ge_0.9_share": float(np.mean(np.array(a_p) >= 0.9)), "norm_lt_0.7_share": float(np.mean(np.array(a_p) < 0.7))}
    ent = np.concatenate([np.asarray(per[s]["ent_food"], float) for s in scenes if len(per[s].get("ent_food", []))])
    cor = np.concatenate([np.asarray(per[s]["correct_food"], float) for s in scenes if len(per[s].get("correct_food", []))])
    q = np.quantile(ent, [0, 1 / 3, 2 / 3, 1])
    out["entropy_terciles"] = [{"lo": float(q[i]), "hi": float(q[i + 1]), "top1": float(cor[(ent >= q[i]) & (ent <= q[i + 1])].mean()), "n": int(((ent >= q[i]) & (ent <= q[i + 1])).sum())} for i in range(3)]
    out["spearman_entropy_correct"] = float(S.spearman(ent, cor))
    ba = sum(per[s].get("n_band", 0) for s in scenes)
    out["boundary_band_points"] = int(ba)
    return out


res = {}
for tag, (dp, gp, mdp) in SETS.items():
    d = json.loads(Path(dp).read_text())
    per = d[list(d)[0]]
    gi = json.loads(Path(gp).read_text())
    cont = {s: gi[f"segbench:{s}"]["container"] for s in per}
    scenes = sorted(per)
    plate = [s for s in scenes if cont[s] == "plate"]
    bowl = [s for s in scenes if cont[s] != "plate"]
    r = {"all": summary(per, scenes), "plate": summary(per, plate), "bowl": summary(per, bowl), "plate_scenes": plate, "bowl_scenes": bowl}
    md = mdp.read_text()
    m = re.search(r"raw a_k mean ([0-9.]+) \(median ([0-9.]+)\); cross-name normalised p_k mean ([0-9.]+) \(median ([0-9.]+)\); names with AUC_p >= 0.9: (\d+) %, < 0.7: (\d+) %", md)
    r["committed_auc_line"] = list(m.groups())
    r["recomputed_auc_line_all"] = [f"{r['all']['auc']['raw_mean']:.3f}", f"{r['all']['auc']['raw_median']:.3f}", f"{r['all']['auc']['norm_mean']:.3f}", f"{r['all']['auc']['norm_median']:.3f}",
                                    f"{r['all']['auc']['norm_ge_0.9_share'] * 100:.0f}", f"{r['all']['auc']['norm_lt_0.7_share'] * 100:.0f}"]
    r["auc_line_equal"] = r["committed_auc_line"] == r["recomputed_auc_line_all"]
    rows = {ln.split("|")[1].strip(): [c.strip() for c in ln.split("|")[1:-1]] for ln in md.splitlines() if ln.startswith("| acc_food_names_only_p") or ln.startswith("| brier_") or ln.startswith("| acc_food_h0") or ln.startswith("| acc_food_names_only_rescale")}
    r["committed_point_weighted_cells"] = {k: v[2] for k, v in rows.items()}
    r["recomputed_point_weighted_cells"] = {k: f"{r['all'][k]['point_weighted']:.3f}" for k in ("acc_food_names_only_p", "acc_food_names_only_rescale", "acc_food_h0", "brier_p", "brier_raw")}
    r["cells_equal"] = all(r["committed_point_weighted_cells"].get(k) == v for k, v in r["recomputed_point_weighted_cells"].items())
    r["committed_entropy_rows"] = re.findall(r"\| ([0-9.]+-[0-9.]+) \| ([0-9.]+) % \| (\d+) \|", md)
    r["recomputed_entropy_rows"] = [(f"{t['lo']:.2f}-{t['hi']:.2f}", f"{t['top1'] * 100:.1f}", str(t["n"])) for t in r["all"]["entropy_terciles"]]
    res[tag] = r
    print(tag, "auc line equal:", r["auc_line_equal"], "| cells equal:", r["cells_equal"], "| entropy rows committed", r["committed_entropy_rows"], "recomputed", r["recomputed_entropy_rows"])
json.dump(res, open(OUT / "03_h1_plates.json", "w"), indent=1)
print("wrote", OUT / "03_h1_plates.json")
