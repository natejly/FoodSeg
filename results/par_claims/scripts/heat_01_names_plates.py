"""PAR/claims, study heat: Part A (heatmap name assignment A1, docs/HEATMAP_CONSENSUS.md) recomputed from the row level, all scenes and PLATE scenes only.

Re-runs the committed code (pipeline/eval/heat_name_report.py, heat_name.py: imported read-only) on the local mirror of the cluster outputs (/tmp/heat, the
layout of docs/HEATMAP_CONSENSUS.md section 7) for the 25 DEV single-dump scenes and the 29 TEST scenes with the FROZEN configurations of
results/heat/names/frozen.json, then

  1. reproduces the committed tables (TEST: every per-scene row of results/heat/names/test.json to 1e-9; DEV and TEST: the cells quoted in the
     document, compared with the committed results/heat/names/{dev,test}.md strings),
  2. recomputes the same statistics on the scenes whose container is a plate (scene-clustered bootstrap, 2000 draws, seed 0 = the report's own),
     including the paired deltas of the adoption rule (A1 vs the geometric Hungarian renaming) and A1 vs the oracle-identity ceiling.

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_01_names_plates.py
Writes results/par_claims/heat_recompute/01_names_plates.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(REPO / "pipeline"))
from eval import heat_name as N  # noqa: E402
from eval import heat_name_report as NR  # noqa: E402
from eval import volseg_score as VS  # noqa: E402

import foodscan.nutrition as FN  # noqa: E402

# the work tree has no data/nutrition_local.csv / data/fndds (untracked there); read them from the main checkout (read-only), as the original runs did
_DATA = Path("/home/nate/Thesis/data")
_orig_local, _orig_generic = FN.local_per100g, FN.generic_per100g
FN.local_per100g = lambda name, data_dir=_DATA: _orig_local(name, data_dir)
FN.generic_per100g = lambda data_dir=_DATA: _orig_generic(data_dir)

ROOT = Path("/tmp/heat")
B = 2000
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
frozen = json.loads((REPO / "results/heat/names/frozen.json").read_text())
HUNG = "H0 geometric Hungarian renaming (count stage alone)"
OWN = "H0 own names"
ORC = "H0 oracle identity (CEILING, uses GT)"
A1, A2, A3 = "A1 (heatmap evidence, frozen)", "A2 (A1 + priors, frozen)", "A3 (A1 on G0 instances, frozen)"
G0OWN = "G0 own names"


def f3(t):
    return None if t is None else [round(float(x), 3) for x in t[:3]] + [int(t[3])]


def summarise(arms, sds, scenes, tag):
    """per arm: accuracy mean, per-name APE median, capped mean, kcal per-name median, per-scan median, with scene-clustered bootstrap CIs, on `scenes`."""
    U = {k: {w: N.units(e, w) for w in ("name", "acc", "scan", "kname", "kscan")} for k, e in arms.items()}
    out = {"n_scenes": len(scenes), "arms": {}, "paired": {}}
    for k in arms:
        u = U[k]
        nm = {s: u["name"][s] for s in scenes if s in u["name"]}
        capped = np.concatenate([np.minimum(x, 100.0) for x in nm.values()]) if nm else np.zeros(0)
        out["arms"][k] = {
            "acc": f3(VS.boot_stat(u["acc"], scenes, B, fn=np.mean)),
            "name_ape_median": f3(VS.boot_stat(u["name"], scenes, B)),
            "name_ape_capped_mean": float(capped.mean()) if len(capped) else None,
            "kname_median": f3(VS.boot_stat(u["kname"], scenes, B)),
            "scan_median": f3(VS.boot_stat(u["scan"], scenes, B)),
        }
    for a, b in ((A1, HUNG), (A1, OWN), (A1, ORC), (A2, HUNG), (A3, HUNG), (A1, G0OWN), (HUNG, OWN)):
        if a in U and b in U:
            out["paired"][f"{a} minus {b}"] = {
                "name_ape_paired_delta_of_medians": f3(VS.paired(U[a]["name"], U[b]["name"], scenes, B)),
                "acc_paired_delta_of_means_pp": f3(NR.paired_mean(U[a]["acc"], U[b]["acc"], scenes, B)),
                "kname_paired_delta_of_medians": f3(VS.paired(U[a]["kname"], U[b]["kname"], scenes, B)),
            }
    return out


def run(which: str, ds: str):
    D = NR.datasets(ROOT, which)[ds]
    sds = D["H0"]
    scenes = sorted(sds)
    R0, R3 = NR.Runner(sds), NR.Runner(D["G0"])
    arms = NR.comparators(sds, D["G0"])
    arms[A1] = NR.full_evals(R0, frozen["A1"])
    arms[A2] = NR.full_evals(R0, frozen["A2"])
    arms[A3] = NR.full_evals(R3, frozen["A3"])
    common = [s for s in scenes if s in D["G0"]]
    cont = {s: sds[s].meta["container"] for s in common}
    plate = [s for s in common if cont[s] == "plate"]
    bowl = [s for s in common if cont[s] != "plate"]
    res = {"scenes_all": len(common), "scenes_plate": len(plate), "scenes_bowl": len(bowl),
           "all": summarise(arms, sds, common, "all"), "plate": summarise(arms, sds, plate, "plate"), "bowl": summarise(arms, sds, bowl, "bowl")}
    return arms, res, plate


# ------------------------------------------------------------------ TEST
arms_t, res_t, plate_t = run("test", "test")
committed = json.loads((REPO / "results/heat/names/test.json").read_text())
chk = {}
for k, v in committed.items():
    mx = 0.0
    nsc = 0
    for w in ("name", "acc", "scan", "kname", "kscan"):
        mine = N.units(arms_t[k], w)
        for s, lst in v[w].items():
            a = np.asarray(lst, float)
            b = np.asarray(mine[s], float)
            assert a.shape == b.shape, (k, w, s, a.shape, b.shape)
            mx = max(mx, float(np.max(np.abs(a - b))) if len(a) else 0.0)
            nsc += 1
    chk[k] = {"max_abs_diff_vs_committed_test_json": mx, "scene_vectors_compared": nsc}
res_t["reproduction_vs_committed_test_json"] = chk
print("TEST reproduction vs committed test.json:", {k: v["max_abs_diff_vs_committed_test_json"] for k, v in chk.items()})

# committed markdown cells (strings) vs recomputed all-scene cells
md = (REPO / "results/heat/names/test.md").read_text()
cells = {}
for k in (OWN, HUNG, ORC, G0OWN, A1, A2, A3):
    row = [ln for ln in md.splitlines() if ln.startswith("| " + k + " |")][0].split("|")
    cells[k] = {"acc_md": row[3].strip(), "name_ape_md": row[5].strip(), "kname_md": row[12].strip()}
    a = res_t["all"]["arms"][k]
    cells[k]["acc_mine"] = VS.fmt(tuple(a["acc"][:3]) + (a["acc"][3],))
    cells[k]["name_ape_mine"] = VS.fmt(tuple(a["name_ape_median"][:3]) + (a["name_ape_median"][3],))
    cells[k]["kname_mine"] = VS.fmt(tuple(a["kname_median"][:3]) + (a["kname_median"][3],))
    cells[k]["match"] = (cells[k]["acc_md"] == cells[k]["acc_mine"], cells[k]["name_ape_md"] == cells[k]["name_ape_mine"], cells[k]["kname_md"] == cells[k]["kname_mine"])
res_t["reproduction_vs_committed_test_md_cells"] = cells
print("TEST md cells match:", {k: v["match"] for k, v in cells.items()})

# ------------------------------------------------------------------ DEV
arms_d, res_d, plate_d = run("dev", "single")
md = (REPO / "results/heat/names/dev.md").read_text()
dev_block = md.split("## DEV single dump (25 scenes)")[1].split("### name-to-instance accuracy")[0]
cells = {}
for k in (OWN, HUNG, ORC, G0OWN, A1, A2, A3):
    row = [ln for ln in dev_block.splitlines() if ln.startswith("| " + k + " |")][0].split("|")
    cells[k] = {"acc_md": row[3].strip(), "name_ape_md": row[5].strip(), "kname_md": row[12].strip()}
    a = res_d["all"]["arms"][k]
    cells[k]["acc_mine"] = VS.fmt(tuple(a["acc"][:3]) + (a["acc"][3],))
    cells[k]["name_ape_mine"] = VS.fmt(tuple(a["name_ape_median"][:3]) + (a["name_ape_median"][3],))
    cells[k]["kname_mine"] = VS.fmt(tuple(a["kname_median"][:3]) + (a["kname_median"][3],))
    cells[k]["match"] = (cells[k]["acc_md"] == cells[k]["acc_mine"], cells[k]["name_ape_md"] == cells[k]["name_ape_mine"], cells[k]["kname_md"] == cells[k]["kname_mine"])
res_d["reproduction_vs_committed_dev_md_cells"] = cells
print("DEV md cells match:", {k: v["match"] for k, v in cells.items()})

# plate / bowl stratum cells of the committed md vs recomputed (name-to-instance accuracy and per-name APE median)
def strat_cells(mdtext, header_marker, arm):
    blk = mdtext.split(header_marker)[1]
    blk = blk.split("###")[0]
    row = [ln for ln in blk.splitlines() if ln.startswith("| " + arm + " |")][0].split("|")
    return row[-3].strip(), row[-2].strip()


for tag, mdtext, res in (("dev", md.split("## DEV food dump")[0], res_d), ("test", (REPO / "results/heat/names/test.md").read_text(), res_t)):
    out = {}
    for arm in (A1, HUNG, OWN, ORC):
        pa, ba = strat_cells(mdtext, "### name-to-instance accuracy % by stratum", arm)
        pn, bn = strat_cells(mdtext, "### per-name volume APE median % by stratum", arm)
        mine_pa = res["plate"]["arms"][arm]["acc"]
        mine_pn = res["plate"]["arms"][arm]["name_ape_median"]
        out[arm] = {"plate_acc_md": pa, "plate_acc_mine": VS.fmt(tuple(mine_pa)), "plate_name_ape_md": pn, "plate_name_ape_mine": VS.fmt(tuple(mine_pn))}
    res["plate_stratum_cells_vs_md"] = out
    print(tag, "plate stratum cells equal:", {k: (re.sub(r" \(n=\d+\)", "", v["plate_acc_md"]) == v["plate_acc_mine"], re.sub(r" \(n=\d+\)", "", v["plate_name_ape_md"]) == v["plate_name_ape_mine"]) for k, v in out.items()})

json.dump({"B": B, "seed": 0, "root": str(ROOT), "frozen": frozen, "test": res_t, "dev": res_d, "plate_scenes_test": plate_t, "plate_scenes_dev": plate_d}, open(OUT / "01_names_plates.json", "w"), indent=1)
print("wrote", OUT / "01_names_plates.json")
