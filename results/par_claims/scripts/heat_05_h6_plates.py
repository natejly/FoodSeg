"""PAR/claims, study heat: Part B (H6 learned correction / per-food estimator) of docs/HEATMAP_CONSENSUS.md recomputed from the sample pickles and frozen
predictions with the committed scorer (pipeline/eval/heat_h6_report.py: units_name, units_item; imported read-only), for all scenes and PLATE scenes only
(container of the scene record).  Inputs are the local mirror of the cluster outputs: sample pickles /tmp/heat/h6/{single,test}.pkl and /tmp/heat/ng/h6/{val,test}.pkl,
predictions /tmp/heat/h6/preds_*.json.  The all-scene cells are compared with the committed result tables (results/heat/h6/*.md on this branch;
dev.md, test_ngtrain.md, test_dev.md; and, from commit 9e32d07d of branch worktree-state-of-work-and-fixes, full_gbm_by_recipe.md, test_full_gbm.md, test_full_nn.md
extracted to the scratch directory).

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_05_h6_plates.py
Writes results/par_claims/heat_recompute/05_h6_plates.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(REPO / "pipeline"))
from eval import heat_h6_report as HR  # noqa: E402
from eval import volseg_score as VS  # noqa: E402

H6 = Path("/tmp/heat/h6")
NG = Path("/tmp/heat/ng/h6")
LONG = Path("/home/nate/data/foodseg_par/claims/heat/long")        # files of commit 9e32d07d (git show, branch worktree-state-of-work-and-fixes)
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
B = HR.B

BAR = "A1 + frozen pipeline volume"
ARMS = [BAR, "oracle identity + frozen pipeline volume (ceiling, GT)", "H2 soft allocation (phase 1)", "H6-I corrected (GBM)", "bias-only correction",
        "H6-F gbmf_full", "H6-F gbmf_hard", "H6-F gbmf_geom", "H6-F gbmf_norb", "H6-nnp_full", "H6-nnh_full"]
ITEM = ["frozen pipeline", "H6-I corrected", "bias-only"]


def f3(t):
    return [round(float(x), 3) for x in t[:3]] + [int(t[3])]


def stats(recs, P, key, rho_key=None):
    rho = {"rho": ((P.get(key, {}) or {}).get("rho", {}) or {}).get("full", 1.0)}
    U, _ = HR.units_name(recs, P, key, None, None, rho)
    out = {"n_scenes": len(recs), "per_name": {}, "per_item": {}}
    for a in ARMS:
        if a in U and U[a]:
            sc = sorted(U[a])
            out["per_name"][a] = {"median": f3(VS.boot_stat(U[a], sc, HR.B)), "paired_vs_bar": None if a == BAR else f3(VS.paired(U[a], U[BAR], sc, HR.B))}
    Ui = HR.units_item(recs, P, key, None)
    for a in ITEM:
        if a in Ui and Ui[a]:
            sc = sorted(Ui[a])
            out["per_item"][a] = {"median": f3(VS.boot_stat(Ui[a], sc, HR.B)), "paired_vs_frozen": None if a == "frozen pipeline" else f3(VS.paired(Ui[a], Ui["frozen pipeline"], sc, HR.B))}
    return out


def md_cells(mdtext: str, block_start_regex: str, table_first_label: str, arm: str, per_item: bool = False):
    """cells of the row of `arm` in the first (per-name) or second (per-item) table of the block that starts at the heading matching block_start_regex."""
    m = re.search(block_start_regex, mdtext)
    blk = mdtext[m.end():].split("\n## ")[0]
    if per_item:
        blk = blk.split("Per scored GT item, strict")[1]
    else:
        blk = blk.split("Per scored GT item, strict")[0]
    row = [ln for ln in blk.splitlines() if ln.startswith("| " + arm + " |")][0].split("|")
    return [c.strip() for c in row]


def check(res_all, mdtext, block_re, label):
    chk = {}
    for a, v in res_all["per_name"].items():
        try:
            c = md_cells(mdtext, block_re, "", a)
        except IndexError:
            continue
        mine_med = VS.fmt(tuple(v["median"]))
        mine_d = "ref" if v["paired_vs_bar"] is None else VS.fmt(tuple(v["paired_vs_bar"]))
        chk[a] = {"md_median": c[3], "mine_median": mine_med, "md_paired": c[5], "mine_paired": mine_d, "equal": c[3] == mine_med and c[5] == mine_d}
    for a, v in res_all["per_item"].items():
        try:
            c = md_cells(mdtext, block_re, "", a, per_item=True)
        except IndexError:
            continue
        mine_med = VS.fmt(tuple(v["median"]))
        mine_d = "ref" if v["paired_vs_frozen"] is None else VS.fmt(tuple(v["paired_vs_frozen"]))
        chk["item:" + a] = {"md_median": c[3], "mine_median": mine_med, "md_paired": c[5], "mine_paired": mine_d, "equal": c[3] == mine_med and c[5] == mine_d}
    print(label, "reproduction:", {k: v["equal"] for k, v in chk.items()})
    return chk


def run(label, pkl_specs, pred_files, key, md_path, block_re):
    recs = HR.load(pkl_specs)
    P = HR.merge_preds([str(H6 / f) if not str(f).startswith("/") else f for f in pred_files])
    res = {"n_scenes_all": len(recs)}
    sub = {"all": recs,
           "plate": {u: r for u, r in recs.items() if r["meta"].get("container") == "plate"},
           "bowl": {u: r for u, r in recs.items() if r["meta"].get("container") != "plate"}}
    for k, rr in sub.items():
        res[k] = stats(rr, P, key)
    mdtext = Path(md_path).read_text()
    res["reproduction_vs_committed"] = check(res["all"], mdtext, block_re, label)
    res["md_file"] = str(md_path)
    return res


R = {"B": B}
R["dev_single_loso"] = run("dev_single_loso", [f"single={H6 / 'single.pkl'}"], ["preds_dev_gbm.json"], "loso", REPO / "results/heat/h6/dev.md", r"## leave-scene-out, dump `single`\n")
R["test29_ngtrain39"] = run("test29_ngtrain39", [f"test={H6 / 'test.pkl'}"], ["preds_test_ngtrain.json"], "xfer", REPO / "results/heat/h6/test_ngtrain.md", r"## `test` \(29 scenes\)\n")
R["test29_devtrained"] = run("test29_devtrained", [f"test={H6 / 'test.pkl'}"], ["preds_test_dev.json"], "xfer", REPO / "results/heat/h6/test_dev.md", r"## `test` \(29 scenes\)\n")
R["test29_ng298"] = run("test29_ng298", [f"test={H6 / 'test.pkl'}"], ["preds_test_full_gbm.json"], "xfer", LONG / "test_full_gbm.md", r"## `test` \(29 scenes\)\n")
# nightgen val / held-out with the 298-scene models (all recipes together); tags as in the committed report
recs_ng = HR.load([f"ngval={NG / 'val.pkl'}", f"ngheld={NG / 'test.pkl'}"])
P_ng = HR.merge_preds([str(H6 / "preds_full_gbm.json")])
mdtext = (LONG / "full_gbm_by_recipe.md").read_text()
for tag, block in (("ngval", r"## `ngval`, recipe all \(127 scenes\)\n"), ("ngheld", r"## `ngheld`, recipe all \(125 scenes\)\n")):
    rr = {u: r for u, r in recs_ng.items() if r["tag"] == tag}
    res = {"n_scenes_all": len(rr)}
    res["all"] = stats(rr, P_ng, "xfer")
    res["plate"] = stats({u: r for u, r in rr.items() if r["meta"].get("container") == "plate"}, P_ng, "xfer")
    res["bowl"] = stats({u: r for u, r in rr.items() if r["meta"].get("container") != "plate"}, P_ng, "xfer")
    res["reproduction_vs_committed"] = check(res["all"], mdtext, block, tag)
    res["md_file"] = "results/heat/h6/full_gbm_by_recipe.md @ 9e32d07d"
    R["ng298_" + tag] = res
json.dump(R, open(OUT / "05_h6_plates.json", "w"), indent=1)
print("wrote", OUT / "05_h6_plates.json")
