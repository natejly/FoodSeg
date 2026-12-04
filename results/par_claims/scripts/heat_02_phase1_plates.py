"""PAR/claims, study heat: phase 1 of docs/HEATMAP_CONSENSUS.md (H2 soft allocation, H3 consensus labelling vs the baselines H0 / G0), per-name volume APE,
recomputed from the row level for all scenes and for PLATE scenes only.

Re-runs the committed arms with the committed code (pipeline/eval/heat_report.py cmd_h3 recipe, imported read-only) on the local mirror /tmp/heat of the
cluster outputs: H0 = volseg run `sam`, G0 = `seg_G0`, H2-best = the chosen path of the document ({"beta":3.0,"rescale":true,"fg":"t0.3","method":"col"}),
H3_l05 = the real run_meal outputs of the lambda 0.5 labelling.  Reproduces the committed rows of results/heat/{single,test}/h3.md (cells compared as
strings), then gives the same statistics on plate scenes and bowl scenes (scene-clustered bootstrap, 2000 draws, seed 0 = the reports' own).

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/heat_02_phase1_plates.py
Writes results/par_claims/heat_recompute/02_phase1_plates.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
sys.path.insert(0, str(REPO / "pipeline"))
from eval import heat_report as R  # noqa: E402
from eval import heat_score as S  # noqa: E402
from eval import heat_volume as HV  # noqa: E402
from eval import volseg_score as VS  # noqa: E402

ROOT = Path("/tmp/heat")
B = 2000
OUT = REPO / "results/par_claims/heat_recompute"
OUT.mkdir(parents=True, exist_ok=True)
H2CFG = {"beta": 3.0, "rescale": True, "fg": "t0.3", "method": "col"}   # docs/HEATMAP_CONSENSUS.md section 7, the h3 command

H0O, H0P, G0O, G0P = "H0 (owner-named items)", "H0 (pipeline item names)", "G0 (owner-named)", "G0 (pipeline names)"
H2 = "H2-best (region allocation, soft)"
H3O, H3P = "H3_l05 (owner-named items)", "H3_l05 (pipeline item names = H3 names)"


def f3(t):
    return [round(float(x), 3) for x in t[:3]] + [int(t[3])]


def build(split: str):
    if split == "dev":
        field, runs, hroot = ROOT / "single", ROOT / "volseg/out", ROOT / "out/single"
        lst = R.read_list(ROOT / "volseg/c1.txt")
        gi = json.loads((ROOT / "volseg/gtinfo.json").read_text())
    else:
        field, runs, hroot = ROOT / "test/field", ROOT / "test/out", ROOT / "test/out"
        lst = R.read_list(ROOT / "test/list.txt")
        gi = json.loads((ROOT / "test/gtinfo.json").read_text())
    h0, g0, tags = "sam", "seg_G0", ["H3_l05"]
    gi_scene = {sc: gi[f"{sset}:{sc}"] for sset, sc in lst}
    ok = []
    for sset, sc in lst:
        fs = [runs / h0 / "B" / sset / f"{sc}.json", runs / g0 / "B" / sset / f"{sc}.json"] + [hroot / t / "B" / sset / f"{sc}.json" for t in tags]
        if all(f.exists() and "error" not in json.loads(f.read_text()) and json.loads(f.read_text()).get("gt_match") for f in fs) and (field / f"{sc}.heat.npz").exists():
            ok.append((sset, sc))
    scenes = [sc for _, sc in ok]
    gm = {sc: S.gt_names(gi_scene[sc])[1] for sc in scenes}
    arms = {}
    for nk, lab in (("names", H0O), ("namesP", H0P)):
        arms[lab] = S.from_runs(runs, h0, "B", "raw", ok, gi, nk)
    for nk, lab in (("names", G0O), ("namesP", G0P)):
        arms[lab] = S.from_runs(runs, g0, "B", "raw", ok, gi, nk)
    cfg = {**HV.DEFAULT, **H2CFG}
    al = {}
    for sc in scenes:
        Z, V = HV.load_scene(field, sc)
        al[sc] = HV.scene_alloc(Z, V, None, cfg)
    arms[H2] = S.from_alloc(al, gi_scene)
    arms[H3O] = S.from_runs(hroot, "H3_l05", "B", "raw", ok, gi, "names")
    arms[H3P] = S.from_runs(hroot, "H3_l05", "B", "raw", ok, gi, "namesP")
    cont = {sc: gi_scene[sc]["container"] for sc in scenes}
    return arms, scenes, gm, cont


def stats(arms, scenes, gm):
    U = {k: S.name_units(v, scenes, gm) for k, v in arms.items()}
    out = {"n_scenes": len(scenes), "arms": {}, "paired": {}}
    for k, u in U.items():
        out["arms"][k] = {"median": f3(VS.boot_stat(u, [s for s in scenes if s in u], B)), "mean": f3(VS.boot_stat(u, [s for s in scenes if s in u], B, fn=np.mean))}
    pairs = [(H2, G0P), (H3P, G0P), (H2, H0O), (H3P, H0O), (H2, H0P), (H3P, H0P), (G0P, H0O), (G0P, H0P), (H0P, H0O), (G0O, H0O), (H3P, H2)]
    for a, b in pairs:
        out["paired"][f"{a} minus {b}"] = f3(VS.paired(U[a], U[b], scenes, B))
    return out


res = {"B": B, "seed": 0, "h2cfg": H2CFG}
for split in ("dev", "test"):
    arms, scenes, gm, cont = build(split)
    plate = [s for s in scenes if cont[s] == "plate"]
    bowl = [s for s in scenes if cont[s] != "plate"]
    r = {"scenes": len(scenes), "plate_scenes": plate, "bowl_scenes": bowl,
         "all": stats(arms, scenes, gm), "plate": stats(arms, plate, gm), "bowl": stats(arms, bowl, gm)}
    # reproduction of the committed cells (all scenes)
    mdp = REPO / ("results/heat/single/h3.md" if split == "dev" else "results/heat/test/h3.md")
    md = mdp.read_text()
    chk = {}
    for lab in (H0O, H0P, G0O, G0P, H2, H3O, H3P):
        row = [ln for ln in md.splitlines() if ln.startswith("| " + lab + " |")][0].split("|")
        mine_med = VS.fmt(tuple(r["all"]["arms"][lab]["median"]))
        chk[lab] = {"committed_median_cell": row[3].strip(), "recomputed": mine_med, "equal": row[3].strip() == mine_med}
    r["reproduction_vs_committed_h3_md"] = chk
    # committed plate / bowl stratum cells vs recomputed (names without GT volume skipped as in the report)
    blk = md.split("## Per-name median APE by stratum")[1]
    hdr = [c.strip() for c in blk.splitlines()[2].split("|")[1:-1]]
    rows = {ln.split("|")[1].strip(): [c.strip() for c in ln.split("|")[1:-1]] for ln in blk.splitlines() if ln.startswith("| plate") or ln.startswith("| bowl")}
    st = {}
    for col, lab in ((1, H0O), (2, G0P), (3, H2), (4, H3O), (5, H3P)):
        cell_p = rows["plate"][col]
        mine = VS.fmt(tuple(r["plate"]["arms"][lab]["median"]))
        n_mine = r["plate"]["arms"][lab]["median"][3]
        st[lab] = {"committed_plate_cell": cell_p, "recomputed": mine + f" (n={n_mine})", "equal": cell_p == mine + f" (n={n_mine})"}
    r["plate_stratum_cells_vs_committed"] = st
    res[split] = r
    print(split, "all-cells equal:", {k: v["equal"] for k, v in chk.items()})
    print(split, "plate-cells equal:", {k: v["equal"] for k, v in st.items()})
json.dump(res, open(OUT / "02_phase1_plates.json", "w"), indent=1)
print("wrote", OUT / "02_phase1_plates.json")
