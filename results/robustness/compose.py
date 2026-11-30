"""Robustness experiment 1, part 2: (a) multivariable check of what drives strict APE; (b) model-based plated kcal error = dev strict volume ratios (C0/C1/C3) x MF3D density+name+kcal factor.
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
pool = dict(F=[], kpm=[], held=[], vr=[], joint=[], mass_joint=[], mass_ind_F=[])
for r in rows:
    if np.isnan(f(r["kcal_pg_p"])) or not f(r["kcal_gt"]) > 0 or not f(r["m_Vo_p"]) > 0: continue
    pool["F"].append(f(r["m_Vo_p"]) * f(r["kcal_pg_p"]) / f(r["kcal_gt"]))      # kcal(oracle volume, predicted name, table density) / GT kcal
    pool["kpm"].append(f(r["kcal_gt"]) / f(r["V"]))                              # GT kcal per mL (sheet volume)
    pool["held"].append(r["split"] != "dev")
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

def simulate(I, orphan, mask_pool=None, drop_kinds=(), perfect_seg=False, perfect_F=False, equal_w=False, nrep=NREP, seed=1):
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
        F = np.ones(len(vol)) if perfect_F else pool["F"][k]
        kpm = np.ones(len(vol)) if equal_w else pool["kpm"][k]
        true = vol * kpm
        est = true * ratio * F
        o = rng.integers(0, len(P), ns); o_k = P[o]               # orphan (extra kept item) kcal: its volume x a random est kcal/mL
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

out = dict(validation=val, results={})
data = {a: items_for(a) for a in ARMS}
held = pool["held"]
for a in ARMS:
    I, orph = data[a]
    out["results"][a] = {
        "headline": simulate(I, orph),
        "seg perfect (ratio=1)": simulate(I, orph, perfect_seg=True),
        "density/name/kcal perfect (F=1)": simulate(I, orph, perfect_F=True),
        "pool = MF3D held-out only": simulate(I, orph, mask_pool=held),
        "excl. leaves + toppings": simulate(I, orph, drop_kinds=("leaves", "topping")),
        "equal kcal/mL across items": simulate(I, orph, equal_w=True),
    }
    print(a, json.dumps(out["results"][a]["headline"]), flush=True)

# ---- multivariable drivers (OLS on strict APE capped at 100, scene-cluster bootstrap)
recs = {a: strata.build(a, load(a)) for a in ("C1", "C3")}
def design(R):
    X = []
    for r in R:
        X.append([1, r["touch"] / 0.1, np.log(r["vol"] / 100), r["n_items"] / 3, r["dish"] == "bowl", r["table"] == "textile", (r["elev"] if r["elev"] == r["elev"] else 40) / 10 - 4,
                  r["kind"] == "pile", r["kind"] == "topping", r["kind"] == "leaves", r["hdri"] == "none", r["scanned"] == "gso dish"])
    return np.array(X, float)
names = ["intercept", "touch (per 0.1)", "ln(GT vol/100mL)", "items/3", "bowl", "textile table", "min camera elev (per 10deg)", "kind pile", "kind topping", "kind leaves", "HDRI none", "gso dish"]
reg = {}
for a, R in recs.items():
    X = design(R); y = np.minimum([r["ape"] for r in R], 100.0); sc = np.array([r["scn"] for r in R])
    u, inv_ = np.unique(sc, return_inverse=True); idx = [np.where(inv_ == k)[0] for k in range(len(u))]
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    rng = np.random.default_rng(0); bs = []
    for _ in range(2000):
        ii = np.concatenate([idx[k] for k in rng.integers(0, len(u), len(u))])
        bs.append(np.linalg.lstsq(X[ii], y[ii], rcond=None)[0])
    bs = np.array(bs)
    reg[a] = {n: [float(beta[i]), float(np.percentile(bs[:, i], 2.5)), float(np.percentile(bs[:, i], 97.5))] for i, n in enumerate(names)}
out["regression_capped_ape"] = reg
json.dump(out, open(ROOT / "robustness/compose_out.json", "w"), indent=1)
