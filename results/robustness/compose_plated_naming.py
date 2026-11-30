"""Variant of compose.py for PLATED_NAMING_VALIDATE: the MF3D name marginal is replaced by a plated naming accuracy p_ok (judge-scored). Copy of compose.py; the regression block is removed.
    cd pipeline && OMP_NUM_THREADS=4 python ../results/robustness/compose_plated_naming.py  -> results/robustness/compose_plated_naming_out.json
Original docstring: Robustness experiment 1, part 2: (a) multivariable check of what drives strict APE; (b) model-based plated kcal error = dev strict volume ratios (C0/C1/C3) x MF3D density+name+kcal factor.
    cd pipeline && OMP_NUM_THREADS=4 python ../results/robustness/compose.py  -> results/robustness/compose_out.json
MODEL, NOT MEASUREMENT: independence between segmentation/volume error and density/name/kcal error is assumed; there is no plated weighed-kcal ground truth.
"""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import strata
from strata import ROOT, DEV, inv, load, scene_rows, ov_for, ARMS

RNG = np.random.default_rng(0)
NREP = 2000

# ---- MF3D factor pool
rows = [r for r in csv.DictReader(open(ROOT / "error_budget/mass/rows_after.csv")) if r["bowl"] == "0"]
def f(x): return float(x) if x not in ("", None) else np.nan
J = json.load(open(ROOT / "user_hints/plated_validate/judged.json"))
pool = dict(F=[], kpm=[], held=[], vr=[], joint=[], mass_joint=[], mass_ind_F=[], yes=[], len=[])
for r in rows:
    if np.isnan(f(r["kcal_pg_p"])) or not f(r["kcal_gt"]) > 0 or not f(r["m_Vo_p"]) > 0: continue
    pool["F"].append(f(r["m_Vo_p"]) * f(r["kcal_pg_p"]) / f(r["kcal_gt"]))      # kcal(oracle volume, predicted name, table density) / GT kcal
    pool["kpm"].append(f(r["kcal_gt"]) / f(r["V"]))                              # GT kcal per mL (sheet volume)
    pool["held"].append(r["split"] != "dev")
    import re as _re
    v = J.get(r["name_p"] + "\t" + _re.sub(r"\(bowl\)", "", r["cat"]).strip().lower(), "no")
    pool["yes"].append(v == "yes"); pool["len"].append(v in ("yes", "partial"))
    pool["vr"].append(f(r["m_pipe_p"]) / f(r["m_Vo_p"]))                         # pipeline-volume / oracle-volume factor
    pool["joint"].append(f(r["m_pipe_p"]) * f(r["kcal_pg_p"]) / f(r["kcal_gt"])) # actual joint kcal ratio
pool = {k: np.array(v) for k, v in pool.items()}
n_pool = len(pool["F"])
val = dict(n=n_pool, joint_med_ape=float(np.median(abs(pool["joint"] - 1)) * 100), F_med_ape=float(np.median(abs(pool["F"] - 1)) * 100))
ind = []
for _ in range(2000):
    a = RNG.integers(0, n_pool, n_pool); b = RNG.integers(0, n_pool, n_pool)
    ind.append(np.median(abs(pool["vr"][a] * pool["F"][b] - 1)) * 100)
val["independent_recomposition_med_ape"] = [float(np.median(ind)), float(np.percentile(ind, 2.5)), float(np.percentile(ind, 97.5))]
print("validation", val)

# ---- plated items per arm
def items_for(arm):
    runs = load(arm); I = []; S = []
    for si, (scn, j) in enumerate(runs.items()):
        ov = ov_for(DEV / "ov", arm, scn)
        rws, _ = scene_rows(j, scn, ov=ov, require_source=True)
        meta = inv[(j["set"], j["scene"])]
        ids = [g["id"] for g in j["gt_match"]["gt_items"]]
        est_sum = sum(r["est"] for r in rws if not r["missed"])
        orphan = max(sum(float(i.get("volume_ml") or 0) for i in j["items"]) - est_sum, 0.0)
        for r in rws:
            I.append(dict(s=si, vol=r["vol"], ratio=0.0 if r["missed"] else r["est"] / r["vol"], missed=r["missed"], kind=meta["items"][ids.index(r["gid"])]["kind"],
                          touch=[g for g in j["gt_match"]["gt_items"] if g["id"] == r["gid"]][0]["touch"]))
        S.append(orphan)
    return I, np.array(S)

def simulate(I, orphan, p_ok=None, right="yes", mask_pool=None, drop_kinds=(), perfect_seg=False, perfect_F=False, equal_w=False, nrep=NREP, seed=1):
    rng = np.random.default_rng(seed)
    keep = np.array([it["kind"] not in drop_kinds for it in I])
    s = np.array([it["s"] for it in I])[keep]; vol = np.array([it["vol"] for it in I])[keep]
    ratio = np.array([it["ratio"] for it in I])[keep]; missed = np.array([it["missed"] for it in I])[keep]
    if perfect_seg: ratio = np.ones_like(ratio); missed = np.zeros_like(missed)
    ns = len(orphan); idx_by_s = [np.where(s == k)[0] for k in range(ns)]
    pidx = np.arange(n_pool) if mask_pool is None else np.where(mask_pool)[0]
    med_item, med_dish, mean_item = [], [], []
    for _ in range(nrep):
        P = pidx[rng.integers(0, len(pidx), len(pidx))]          # resample the MF3D pool (its finite size)
        k = P[rng.integers(0, len(P), len(vol))]                 # one factor row per item (independent of the volume error)
        if p_ok is not None:                                     # name correctness per item ~ Bernoulli(p_ok); F drawn from the right-name or wrong-name pool rows
            good = P[pool[right][P]]; bad = P[~pool[right][P]]
            k = np.where(rng.random(len(vol)) < p_ok, good[rng.integers(0, len(good), len(vol))], bad[rng.integers(0, len(bad), len(vol))])
        F = np.ones(len(vol)) if perfect_F else pool["F"][k]
        kpm = np.ones(len(vol)) if equal_w else pool["kpm"][k]
        true = vol * kpm
        est = true * ratio * F
        o = rng.integers(0, len(P), ns); o_k = P[o]   # orphans keep the unconditioned draw               # orphan (extra kept item) kcal: its volume x a random est kcal/mL
        orph = orphan * (1.0 if equal_w else pool["kpm"][o_k]) * (1.0 if perfect_F else pool["F"][o_k]) * (0 if perfect_seg else 1)
        sc = rng.integers(0, ns, ns)                              # scene bootstrap
        ii = np.concatenate([idx_by_s[q] for q in sc])
        ape = np.where(missed[ii], 100.0, abs(ratio[ii] * F[ii] - 1) * 100)
        med_item.append(np.median(ape)); mean_item.append(np.mean(ape))
        tt = np.array([true[idx_by_s[q]].sum() for q in sc]); ee = np.array([est[idx_by_s[q]].sum() + orph[q] for q in sc])
        ok = tt > 0
        med_dish.append(np.median(abs(ee[ok] / tt[ok] - 1) * 100))
    q = lambda a: [float(np.median(a)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    return dict(item_median=q(med_item), item_mean=q(mean_item), dish_median=q(med_dish))

A = json.load(open(ROOT / "user_hints/plated_validate/analysis.json"))
p_yes = A["plated"]["judge_yes"]["recall_micro"]; p_len = A["plated"]["judge_lenient"]["recall_micro"]
own_yes = float(pool["yes"].mean()); own_len = float(pool["len"].mean())
print("pool own judged accuracy yes/lenient", own_yes, own_len, "plated recall micro yes/lenient", p_yes, p_len)
out = dict(validation=val, p_ok=dict(plated_yes=p_yes, plated_lenient=p_len, pool_own_yes=own_yes, pool_own_lenient=own_len), results={})
data = {a: items_for(a) for a in ARMS}
for a in ARMS:
    I, orph = data[a]
    out["results"][a] = {
        "published headline (unconditioned MF3D marginal)": simulate(I, orph),
        "control: p_ok = pool's own judge-yes accuracy": simulate(I, orph, p_ok=own_yes, right="yes"),
        "plated naming, judge-yes recall (p_ok)": simulate(I, orph, p_ok=p_yes, right="yes"),
        "plated naming, judge-lenient recall": simulate(I, orph, p_ok=p_len, right="len"),
        "name always right (p_ok=1, judge-yes pool)": simulate(I, orph, p_ok=1.0, right="yes"),
        "name always wrong (p_ok=0, judge-yes pool)": simulate(I, orph, p_ok=0.0, right="yes"),
    }
    for k, v in out["results"][a].items(): print(a, k, json.dumps(v), flush=True)
json.dump(out, open(ROOT / "robustness/compose_plated_naming_out.json", "w"), indent=1)
