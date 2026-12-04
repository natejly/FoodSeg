"""corrfit claims audit, script 3: refit the TRAIN models of results/corrfit with the committed code, reproduce the held-out / DEV-40 / TEST-29 / geometry-condition numbers
of B.2, B.5, B.6, and recompute them on PLATE rows only (owner scope).  Also the learning curves of B.4 (VAL, mixed and plate rows).

    OMP_NUM_THREADS=2 nice -n 10 /home/nate/venvs/foodseg-cls/bin/python results/par_claims/scripts/corrfit_03_trainfit_platesonly.py

Uses the repository's own model code (pipeline/eval/corrfit_fit.py, same factories and hyper-parameters as the study and the audit) on the committed item tables
(results/corrfit/main_items.csv, dev_items.csv, test_items.csv, np_items.csv, ap70_items.csv, npap70_items.csv); frozen_old = the shipped stack_sam_v2.pkl, read through a
stubbing unpickler because the file was pickled under numpy 2 (the stub replaces numpy.random bit generators only; predictions do not use them).
Plate-only = the same fitted models (trained on plates and bowls) scored on the rows whose container is a plate.  Bootstrap: B = 2000, seed 0, scene / family / category clusters.
Writes results/par_claims/corrfit_recompute/03_trainfit_platesonly.json.
"""
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import corrfit_common as K  # noqa: E402

REPO = K.REPO
sys.path.insert(0, str(REPO / "pipeline" / "eval"))
sys.path.insert(0, str(REPO / "pipeline"))


class _Stub:
    def __init__(self, *a, **k):
        pass

    def __setstate__(self, s):
        self.s = s


class _U(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "numpy.random._pickle":
            return lambda *a, **k: _Stub()
        return super().find_class(module, name)


pickle.load = lambda f, *a, **k: _U(f).load()
import corrfit_fit as C  # noqa: E402

R = K.RES
MODELS = ["none", "bias_global", "bias_kind", "two_param", "small_gbm", "frozen_recipe_refit", "frozen_old"]


def mk(n):
    if n == "small_gbm":
        return C.factory(n, with_q=False, features=list(C.SMALL_FEATURES))
    if n == "frozen_old":
        return None
    return C.factory(n, with_q=False)


def fit_all(train, names=MODELS):
    fitted = {}
    for n in names:
        if n == "frozen_old":
            fitted[n] = C.make_model("frozen_old", ckpt=C.DEFAULT_CKPT)
        else:
            fitted[n] = mk(n)().fit(train)
    return fitted


def predict_all(fitted, rows):
    return {n: m.predict(rows) for n, m in fitted.items()}


def units(rows, yh, level):
    pred = rows["geom_vol_ml"].to_numpy(float) * np.exp(yh)
    d = pd.DataFrame({"scene": rows["scene"].to_numpy(), "name": rows["name"].to_numpy(), "pred": pred, "true": rows["true_vol_ml"].to_numpy(float)})
    if level == "item":
        return 100 * np.abs(d["pred"] / d["true"] - 1).to_numpy(), d["scene"].to_numpy()
    keys = ["scene", "name"] if level == "name" else ["scene"]
    g = d.groupby(keys, sort=False)[["pred", "true"]].sum().reset_index()
    return 100 * np.abs(g["pred"] / g["true"] - 1).to_numpy(), g["scene"].to_numpy()


def evaluate(rows, yhats, cluster="scene", refs=("none", "bias_global"), pairs=(), B=K.B_DEF):
    A = {m: K.ape(rows["geom_vol_ml"], rows["true_vol_ml"], y) for m, y in yhats.items()}
    r = K.cluster_boot(A, rows[cluster] if cluster in rows else rows["scene"], pairs=pairs, refs=refs, B=B)
    for m, y in yhats.items():
        r["models"][m]["signed_mean"] = float(K.signed(rows["geom_vol_ml"], rows["true_vol_ml"], y).mean())
    return r


def subsets(rows):
    return {"all": rows, "plate": rows[rows["dish"] == "plate"].reset_index(drop=True), "bowl": rows[rows["dish"] == "bowl"].reset_index(drop=True)}


def show(tag, res, models=MODELS, refs=("none", "bias_global")):
    print(f"--- {tag}: N {res['n_items']}, clusters {res['n_clusters']}")
    for m in models:
        if m not in res["models"]:
            continue
        e = res["models"][m]
        s = f"   {m:20s} mean {K.fmt(e)} median {K.fmt(e, 'median')} signed {e['signed_mean']:+.1f}"
        for ref in refs:
            p = res["pairs"].get(f"{m} - {ref}")
            if p:
                s += f" | d vs {ref}: {K.fmt_pair(p, 'mean', 1)}"
        print(s)


out = {}
df = C.load_items(R / "corrfit/main_items.csv")
tr, va, te = (C.split_df(df, s) for s in ("train", "val", "test"))
tv = pd.concat([tr, va], ignore_index=True)
for d in (tr, va, te, tv):
    d["fam"] = d["family"].astype(str)

# ------------------------------------------------------------------ B.2 held-out, TRAIN fit
fitted = fit_all(tr)
yh = predict_all(fitted, te)
chk = {m: float(K.ape(te["geom_vol_ml"], te["true_vol_ml"], yh[m]).mean()) for m in yh}
out["heldout_train_fit_reproduction_mean_ape"] = chk
print("held-out TRAIN fit, mean APE (doc: none 24.7, bias_global 17.2, small_gbm 17.2, refit 9.7, frozen_old 20.3):", {m: round(v, 2) for m, v in chk.items()})
PAIRS = [("small_gbm", "bias_global"), ("frozen_recipe_refit", "bias_global"), ("frozen_recipe_refit", "two_param"), ("frozen_recipe_refit", "small_gbm"), ("small_gbm", "frozen_old")]
ho = {}
for sub, rows in subsets(te).items():
    ysub = {m: yh[m][te["dish"].to_numpy() == sub] if sub != "all" else yh[m] for m in yh}
    ho[sub] = {"scene": evaluate(rows, ysub, "scene", pairs=PAIRS)}
    if sub in ("all", "plate"):
        ho[sub]["family"] = evaluate(rows, ysub, "fam", pairs=PAIRS)
        ho[sub]["category"] = evaluate(rows, ysub, "category", pairs=PAIRS)
    # per-scan and per-name (aggregated volumes), scene-clustered
    for lv in ("name", "scan"):
        ape_l = {}
        for m in ysub:
            a, s_ = units(rows, ysub[m], "name" if lv == "name" else "scan")
            ape_l[m] = a
        sc = pd.Series(s_)
        ho[sub][lv] = {m: {"mean": float(a.mean()), "median": float(np.median(a))} for m, a in ape_l.items()}
        # scene bootstrap on the aggregated units (same scene draws)
        bl = K.cluster_boot(ape_l, s_, pairs=[("small_gbm", "none")], refs=("none",))
        ho[sub][lv + "_ci"] = {m: bl["models"][m] for m in ape_l}
        ho[sub][lv + "_pair_small_gbm_vs_none"] = bl["pairs"].get("small_gbm - none")
out["heldout_train_fit"] = ho
for sub in ("all", "plate", "bowl"):
    show(f"HELD-OUT TRAIN fit, {sub}, scene-clustered", ho[sub]["scene"])
for sub in ("all", "plate"):
    show(f"HELD-OUT TRAIN fit, {sub}, FAMILY-clustered", ho[sub]["family"])
    show(f"HELD-OUT TRAIN fit, {sub}, CATEGORY-clustered", ho[sub]["category"])
    for lv in ("name", "scan"):
        print(f"   per-{lv} ({sub}):", {m: (round(v["mean"], 1)) for m, v in ho[sub][lv].items()})

# gain share of the refit by family on held-out (B.2 audit claim: 99 % from two of six families, Gyoza 62 %)
a_none = K.ape(te["geom_vol_ml"], te["true_vol_ml"], yh["none"])
a_ref = K.ape(te["geom_vol_ml"], te["true_vol_ml"], yh["frozen_recipe_refit"])
a_bg = K.ape(te["geom_vol_ml"], te["true_vol_ml"], yh["bias_global"])
gain = pd.Series(a_none - a_ref).groupby(te["category"].to_numpy()).sum() / len(te)
gain_fam = pd.Series(a_none - a_ref).groupby(te["fam"].to_numpy()).sum() / len(te)
out["refit_gain_share_held_out"] = {"by_category_pp": gain.to_dict(), "by_family_pp": gain_fam.to_dict(), "total_pp": float((a_none - a_ref).mean())}
pl = te["dish"].to_numpy() == "plate"
gp = pd.Series((a_none - a_ref)[pl]).groupby(te["fam"].to_numpy()[pl]).sum() / pl.sum()
out["refit_gain_share_held_out_plates"] = {"by_family_pp": gp.to_dict(), "total_pp": float((a_none - a_ref)[pl].mean()), "n": int(pl.sum())}
print("refit gain by family (pp of pooled mean):", {k: round(v, 2) for k, v in gain_fam.items()}, "total", round(out["refit_gain_share_held_out"]["total_pp"], 2))
print("  plates only:", {k: round(v, 2) for k, v in gp.items()}, "total", round(out["refit_gain_share_held_out_plates"]["total_pp"], 2))

# ------------------------------------------------------------------ B.2 held-out, TRAIN+VAL fit (post hoc numbers)
fitted_tv = fit_all(tv, [m for m in MODELS if m != "frozen_old"])
yh_tv = predict_all(fitted_tv, te)
yh_tv["frozen_old"] = yh["frozen_old"]
out["heldout_trainval_fit"] = {}
for sub, rows in subsets(te).items():
    ysub = {m: yh_tv[m][te["dish"].to_numpy() == sub] if sub != "all" else yh_tv[m] for m in yh_tv}
    out["heldout_trainval_fit"][sub] = evaluate(rows, ysub, "scene", pairs=PAIRS)
for sub in ("all", "plate"):
    show(f"HELD-OUT TRAIN+VAL fit, {sub}", out["heldout_trainval_fit"][sub])

# ------------------------------------------------------------------ B.2 recipe-specific pre-registered rows (v1: small_gbm, v2: bias_kind; fitted on that recipe's TRAIN rows)
rec = {}
for rc, pick in (("v1", "small_gbm"), ("v2", "bias_kind")):
    trr, ter = tr[tr["recipe"] == rc].reset_index(drop=True), te[te["recipe"] == rc].reset_index(drop=True)
    m_sel = mk(pick)().fit(trr)
    y_sel = m_sel.predict(ter)
    y_none = np.zeros(len(ter))
    y_old = fitted["frozen_old"].predict(ter)
    rec[rc] = {}
    for sub in ("all", "plate"):
        msk = np.ones(len(ter), bool) if sub == "all" else ter["dish"].to_numpy() == "plate"
        rec[rc][sub] = evaluate(ter[msk].reset_index(drop=True), {"none": y_none[msk], pick: y_sel[msk], "frozen_old": y_old[msk]}, "scene", refs=("none",))
    print(f"recipe {rc} pre-registered pick {pick}: all {K.fmt(rec[rc]['all']['models'][pick])} none {K.fmt(rec[rc]['all']['models']['none'])} | plates N {rec[rc]['plate']['n_items']}: {K.fmt(rec[rc]['plate']['models'][pick])} vs none {K.fmt(rec[rc]['plate']['models']['none'])}")
out["recipe_specific_preregistered"] = rec

# ------------------------------------------------------------------ B.5 DEV-40 / TEST-29 with the TRAIN fit
ext = {}
for tag, path in (("DEV40", "corrfit/dev_items.csv"), ("TEST29", "corrfit/test_items.csv")):
    d = C.load_items(R / path)
    y = predict_all(fitted, d)
    ext[tag] = {}
    for sub, rows in subsets(d).items():
        msk = np.ones(len(d), bool) if sub == "all" else d["dish"].to_numpy() == sub
        ext[tag][sub] = evaluate(rows, {m: y[m][msk] for m in y}, "scene")
        show(f"{tag} TRAIN fit, {sub}", ext[tag][sub], models=["none", "bias_global", "small_gbm", "frozen_recipe_refit", "frozen_old"], refs=("none",))
out["B5_segbench"] = ext

# ------------------------------------------------------------------ B.6 geometry conditions on held-out v1 rows (pooled TRAIN fit applied unchanged)
cond = {}
for tag, path in (("B", None), ("a_p70", "corrfit/ap70_items.csv"), ("NP", "corrfit/np_items.csv"), ("NP+a_p70", "corrfit/npap70_items.csv")):
    d = te[te["recipe"] == "v1"].reset_index(drop=True) if path is None else C.load_items(R / path)
    y = predict_all(fitted, d)
    cond[tag] = {}
    for sub, rows in subsets(d).items():
        msk = np.ones(len(d), bool) if sub == "all" else d["dish"].to_numpy() == sub
        cond[tag][sub] = evaluate(rows, {m: y[m][msk] for m in y}, "scene", refs=("none",))
    cond[tag]["_geom_equals_B_on_plates"] = None
out["B6_conditions"] = cond
# does a_p70 change plates?  compare geometric volumes of plate rows with the B rows
b_rows = te[te["recipe"] == "v1"].set_index(["scene", "item_id"])
for tag, path in (("a_p70", "corrfit/ap70_items.csv"), ("NP", "corrfit/np_items.csv"), ("NP+a_p70", "corrfit/npap70_items.csv")):
    d = C.load_items(R / path).set_index(["scene", "item_id"])
    pl_idx = d[d["dish"] == "plate"].index
    rel = (d.loc[pl_idx, "geom_vol_ml"] / b_rows.loc[pl_idx, "geom_vol_ml"] - 1).abs()
    cond[tag]["_geom_equals_B_on_plates"] = {"max_rel_diff_vs_B_on_plate_rows": float(rel.max()), "median_rel_diff": float(rel.median()), "n_plate_rows": int(len(pl_idx))}
    print(f"{tag}: plate-row geometric volume vs rung B: max rel diff {rel.max():.3g}, median {rel.median():.3g} (n {len(pl_idx)})")
for sub in ("all", "plate"):
    print(f"=== B.6 conditions, {sub} (d vs none, pp, scene CI)")
    for tag in ("B", "a_p70", "NP", "NP+a_p70"):
        r = cond[tag][sub]
        cells = [f"none {r['models']['none']['mean']:.1f} (med {r['models']['none']['median']:.1f})"]
        for m in ("bias_global", "bias_kind", "two_param", "small_gbm", "frozen_recipe_refit", "frozen_old"):
            p = r["pairs"].get(f"{m} - none")
            e = r["models"][m]
            cells.append(f"{m} {K.fmt_pair(p, 'mean', 1)} (med {e['median']:.1f})")
        print(f"  {tag:9s} N {r['n_items']}: " + " | ".join(cells))

# ------------------------------------------------------------------ B.4 learning curves, VAL mixed and VAL plates
feats = list(C.SMALL_FEATURES)
lcm = {n: (C.factory(n, with_q=False, features=feats) if n == "small_gbm" else C.factory(n, with_q=False)) for n in ("bias_global", "small_gbm", "frozen_recipe_refit")}
ev = {"val": va, "val_plates": va[va["dish"] == "plate"].reset_index(drop=True)}
curves = [C.learning_curve(tr, ev, lcm, "scenes", repeats=5, seed=0), C.learning_curve(tr, ev, lcm, "groups", repeats=5, seed=1)]
lc = C.summarize_curve(pd.concat(curves, ignore_index=True))
out["B4_learning_curves"] = lc.to_dict("records")
for ax in ("scenes", "groups"):
    print(f"--- learning curve axis={ax}: mean per-item APE on VAL (mixed) | VAL plates; sd over repeats")
    for m in ("bias_global", "frozen_recipe_refit", "small_gbm"):
        a = lc[(lc["axis"] == ax) & (lc["model"] == m) & (lc["eval"] == "val")].sort_values("frac")
        b = lc[(lc["axis"] == ax) & (lc["model"] == m) & (lc["eval"] == "val_plates")].sort_values("frac")
        print(f"   {m:20s}", " / ".join(f"{u}u: {x:.1f} (sd {s:.1f}) | {y:.1f}" for u, x, s, y in zip(a["n_units"], a["item_mape"], a["item_mape_sd"].fillna(0), b["item_mape"])))

p = K.dump(out, "03_trainfit_platesonly.json")
print("wrote", p)
