"""Analysis of the raw naming signals, per results/user_hints/NAMING_PREREG.md. CPU only.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.naming_analysis pilot       # pilot gate: H0 reproduction + logprob diagnostics (dev keys only)
    ... naming_analysis dev        # signal AUROCs, set selection by dev OOF AUROC, freezes naming/frozen_model.json (reads dev signals only)
    ... naming_analysis policy-dev # E1b policy re-run on dev with the new OOF P(wrong), once
    ... naming_analysis heldout    # ONCE: frozen model on held-out (+ policy re-run if the dev criterion passed); refuses a rerun
Raw signals: naming/signals_dev/<key>.json and naming/signals_heldout/<key>.json (held-out dir is only read by `heldout`).
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from eval.user_hints import e1, e1b
from eval.user_hints import naming_features as NF
from eval.user_hints.e1 import UH, eff, name_ok

OUT = UH / "naming"
CGRID = [0.01, 0.1, 1, 10]
THR_DEV_GAIN, THR_DEV_FLOOR, THR_HELD_GAIN = 0.10, 0.75, 0.05      # B0 itself is recomputed on this run's names (Amendment 1): naming/baseline_new_dev.json
TIE = 0.005
RESERVED = ("pilot", "baseline-new", "dev", "policy-dev", "heldout")


def load_raw(sub, keys):
    return {k: json.loads((OUT / sub / f"{k}.json").read_text()) for k in keys if (OUT / sub / f"{k}.json").exists()}


def adopt_names(recs, raw):
    """Amendment 1: H0 name and vote share come from THIS run's own `h0` section, not the stored crop_vote names."""
    for r in recs:
        d = raw.get(r["key"])
        r["name_v"], r["votes"] = ("food", 0.5) if d is None or "err" in d["h0"] or not d["h0"]["items"] else (d["h0"]["items"][0]["name"], float(d["h0"]["items"][0].get("votes", 0.5)))
        r["p_wrong"] = e1.p_wrong(r)
    return recs


def build(recs, raw):
    """Attach B0 features and the new features to each record; returns (X dict by column, y, groups, n_missing_by_family)."""
    for r in recs:
        r["nf"] = NF.features(raw[r["key"]]) if r["key"] in raw else {c: NF.NAN for cs in NF.SIG_COLS.values() for c in cs}
    miss = {s: sum(any(np.isnan(r["nf"][c]) for c in cs) for r in recs) for s, cs in NF.SIG_COLS.items()}
    return miss


def matrix(recs, sets):
    return np.array([e1b.feats(r) + [r["nf"][c] for c in NF.cols(sets)] for r in recs], float)


def make():
    return Pipeline([("imp", SimpleImputer(strategy="median", keep_empty_features=True)), ("sc", StandardScaler()), ("lr", LogisticRegression(max_iter=2000))])


def fit_cv(X, y, g):
    gs = GridSearchCV(make(), {"lr__C": CGRID}, cv=GroupKFold(3), scoring="roc_auc", error_score=0.5)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        gs.fit(X, y, groups=g)
    return gs.best_estimator_, gs.best_params_["lr__C"]


def oof(X, y, g):
    p = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, g):
        m, _ = fit_cv(X[tr], y[tr], np.array(g)[tr])
        p[te] = m.predict_proba(X[te])[:, 1]
    return p


def override(recs, p):
    return np.array([1.0 if eff(r["name_v"]) == "food" else pi for r, pi in zip(recs, p)])


def boot(y, g, scores, n=2000, seed=0):
    """Category-cluster bootstrap: CI of each score's AUROC and of (scores[0] - scores[1]) when two are given."""
    rng = np.random.default_rng(seed); g = np.array(g); cats = sorted(set(g)); idx = {c: np.where(g == c)[0] for c in cats}
    A = [[] for _ in scores]; D = []
    for _ in range(n):
        ii = np.concatenate([idx[c] for c in rng.choice(cats, len(cats))])
        if 0 < y[ii].sum() < len(ii):
            a = [roc_auc_score(y[ii], s[ii]) for s in scores]
            for l, v in zip(A, a):
                l.append(v)
            D.append(a[0] - a[1]) if len(a) > 1 else None
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]  # noqa: E731
    return [ci(v) for v in A], (ci(D) if D else None)


def apply_frozen(fz, recs, sets):
    X = matrix(recs, sets)
    X = np.where(np.isnan(X), np.array(fz["impute"]), X)
    z = (X - np.array(fz["mean"])) / np.array(fz["scale"])
    return 1 / (1 + np.exp(-(z @ np.array(fz["coef"]) + fz["intercept"])))


def raw_scores(recs):
    out = {}
    for s, (c, sgn) in NF.RAW_SCORE.items():
        v = np.array([r["nf"][c] for r in recs], float); v = np.where(np.isnan(v), np.nanmedian(v), v)
        out[s] = sgn * v
    return out


def labels(recs):
    return np.array([float(not name_ok(r, r["name_v"])) for r in recs]), [r["cat"] for r in recs]


# ---------------------------------------------------------------------------------------------------------------------------------------
def pilot(dev):
    keys = [k for k in (OUT / "keys_pilot.txt").read_text().splitlines()]
    raw = load_raw("signals_dev", keys)
    byk = {r["key"]: r for r in dev}
    exact = loose = 0; rows = []
    for k in keys:
        d = raw[k]; new = NF.h0_name(d)
        old = json.loads((e1.NAMES_DIR / f"{k}.json").read_text())
        on, os_ = old["names"][0], set(old["names"])
        nn = {i["name"] for i in d["h0"]["items"]} if "err" not in d["h0"] else set()
        exact += new == on; loose += (new == on) or (new in os_ and on in nn)
        rows.append((k, on, new, sorted(os_) == sorted(nn)))
    print(f"pilot scans {len(keys)}: top name identical {exact}, top-or-swapped {loose}; full name set identical {sum(r[3] for r in rows)}")
    for r in rows:
        print(("  same " if r[1] == r[2] else "  DIFF ") + f"{r[0]}: stored={r[1]!r} new={r[2]!r}")
    errs = {s: sum("err" in raw[k].get(s, {"err": 1}) for k in keys) for s in ("h0", "logprobs", "samples", "forced", "verify")}
    print("sections with errors:", errs)
    d0 = raw[keys[0]]
    if "err" not in d0["logprobs"]:
        print("logprob head (first 4 tokens, chosen / top5):")
        for t in d0["logprobs"]["head"][:4]:
            print("  ", repr(t["tok"]), round(t["lp"], 4), [(a, round(b, 2)) for a, b in t["top"][:5]])
        print("  name span:", [(t["tok"], round(t["lp"], 3)) for t in d0["logprobs"]["name_span"]], "ok_text", d0["logprobs"]["ok_text"])
    # schema-respecting vs raw: in structural positions a schema-masked distribution puts all mass on the allowed token
    nonjson = 0; tot = 0
    for k in keys:
        L = raw[k]["logprobs"]
        if "err" in L:
            continue
        for t in L["head"][:2]:       # token 0 must be '{' under the schema; alternatives other than '{...' tokens would mean raw (unmasked) logprobs
            tot += 1; nonjson += any(not a.strip().startswith("{") and b > -8 for a, b in t["top"][1:]) if t["tok"].startswith("{") else 0
    print(f"tokens at schema-forced positions whose top-20 holds a non-'{{' alternative within e^-8: {nonjson}/{tot}")
    f = [NF.features(raw[k]) for k in keys]
    for c in sum(NF.SIG_COLS.values(), []):
        v = np.array([x[c] for x in f]); print(f"  {c}: n={int((~np.isnan(v)).sum())} mean={np.nanmean(v):.3f}")
    fl = [raw[k]["forced"][c]["ok"] for k in keys if "err" not in raw[k].get("forced", {"err": 1}) for c in raw[k]["forced"]]
    print("forced-candidate token alignment ok:", sum(fl), "/", len(fl))


def baseline_new(dev):
    """B0 on this run's names, dev only, from the h0 sections (no new-signal feature is touched)."""
    from sklearn.metrics import roc_auc_score as auc
    y, g = labels(dev)
    e1b.fit_pwrong(dev, [])
    b0 = np.array([r["p_learn"] for r in dev]); vs = np.array([1 - r["votes"] for r in dev])
    (c0, cv), _ = boot(y, g, [b0, vs])
    out = dict(n=len(dev), n_wrong=int(y.sum()), n_generic=int(sum(eff(r["name_v"]) == "food" for r in dev)),
               B0_learned_pwrong=dict(auroc=float(auc(y, b0)), ci95=c0), vote_share=dict(auroc=float(auc(y, vs)), ci95=cv))
    (OUT / "baseline_new_dev.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


def dev_stage(dev):
    keys = [r["key"] for r in dev]
    raw = load_raw("signals_dev", keys)
    miss = build(dev, raw)
    y, g = labels(dev)
    res = dict(n=len(dev), n_wrong=int(y.sum()), n_have=len(raw), n_missing_by_family=miss, n_generic=int(sum(eff(r["name_v"]) == "food" for r in dev)))
    print(f"dev: {len(dev)} recs, signals for {len(raw)}, missing by family {miss}")
    # B0 reference for the paired difference (E1b learned model, as in the baseline file)
    e1b.fit_pwrong(dev, [])
    b0 = np.array([r["p_learn"] for r in dev])
    B0_DEV = json.loads((OUT / "baseline_new_dev.json").read_text())["B0_learned_pwrong"]["auroc"]
    THR_DEV = B0_DEV + THR_DEV_GAIN
    assert abs(roc_auc_score(y, b0) - B0_DEV) < 1e-9, "B0 dev AUROC no longer matches the committed baseline_new_dev.json"
    res["B0_dev"], res["thr_dev"] = B0_DEV, THR_DEV
    sc = raw_scores(dev); res["single_signal_auroc"] = {}
    ci, _ = boot(y, g, [b0] + list(sc.values()))
    for (s, v), c in zip(sc.items(), ci[1:]):
        res["single_signal_auroc"][s] = dict(auroc=float(roc_auc_score(y, v)), ci95=c)
    res["sets"] = {}
    P = {}
    for name, sets in NF.SETS.items():
        X = matrix(dev, sets)
        P[name] = override(dev, oof(X, y, g))
        a = float(roc_auc_score(y, P[name]))
        (cs, cb), dd = boot(y, g, [P[name], b0])
        res["sets"][name] = dict(auroc=a, ci95=cs, minus_B0=a - B0_DEV, paired_diff_ci95=dd, n_signals=len(sets))
        print(f"  {name:6s} dev OOF AUROC {a:.3f} [{cs[0]:.3f},{cs[1]:.3f}]  minus B0 {a - B0_DEV:+.3f} paired CI {dd}")
    # leave-one-family-out of S_all
    res["ablation_leave_out"] = {}
    for s in NF.SETS["S_all"]:
        sub = [x for x in NF.SETS["S_all"] if x != s]
        a = float(roc_auc_score(y, override(dev, oof(matrix(dev, sub), y, g))))
        res["ablation_leave_out"][s] = dict(auroc=a, drop=res["sets"]["S_all"]["auroc"] - a)
    # selection rule: highest AUROC, ties within TIE go to fewer signals
    best = max(r["auroc"] for r in res["sets"].values())
    pick = sorted((n for n, r in res["sets"].items() if r["auroc"] >= best - TIE), key=lambda n: (res["sets"][n]["n_signals"], -res["sets"][n]["auroc"]))[0]
    a = res["sets"][pick]["auroc"]
    res["pick"] = pick; res["pass_dev"] = bool(a >= THR_DEV and a >= THR_DEV_FLOOR)
    print(f"pick {pick}: dev OOF AUROC {a:.3f}; threshold {THR_DEV:.3f}; pass_dev={res['pass_dev']}")
    # freeze: fit on all of dev with inner-CV C
    m, C = fit_cv(matrix(dev, NF.SETS[pick]), y, np.array(g))
    fz = dict(set=pick, sets=NF.SETS[pick], C=C, impute=m["imp"].statistics_.tolist(), mean=m["sc"].mean_.tolist(), scale=m["sc"].scale_.tolist(), coef=m["lr"].coef_[0].tolist(),
              intercept=float(m["lr"].intercept_[0]), dev_oof_auroc=a, columns=["votes", "margin/10", "fallback", "is_generic"] + NF.cols(NF.SETS[pick]))
    (OUT / "frozen_model.json").write_text(json.dumps(fz, indent=1))
    (OUT / "dev_results.json").write_text(json.dumps(res, indent=1))
    (OUT / "dev_pnew.json").write_text(json.dumps({r["key"]: float(p) for r, p in zip(dev, P[pick])}))
    print("frozen ->", OUT / "frozen_model.json")


def tbl(res, arms, labels):
    out = ["| arm | noise | questions | kcal APE median [CI] | diff vs H0 [CI] | wrong-name stratum diff |", "|---|---|---|---|---|---|"]
    for a, lab in zip(arms, labels):
        for prof in e1.PROFILES:
            P = res[prof]; sc = P["key"]; x = P[a]; ok = P["H0"]["name_ok"] == 1
            out.append(f"| {lab} | {prof} | {x['n'].mean():.2f} | {e1._f(e1.med_ci(x['kcal'], sc))} | {'-' if a == 'H0' else e1._f(e1.diff(x['kcal'], P['H0']['kcal'], sc), 2)} | "
                       f"{'-' if a == 'H0' else e1._f(e1.diff(x['kcal'][~ok], P['H0']['kcal'][~ok], sc[~ok]), 2)} |")
    return out


def policy(recs, pnew, tag, arms_new=("S1", "S3")):
    """E1b policy arms with F1: old S1/S3 (B0 learned P) vs S1'/S3' (new detector P) vs S2 (E1b pick) and references."""
    e1b.add_signals(recs)
    old = {r["key"]: r["p_learn"] for r in recs}
    res_old = e1b.run_all(recs)
    for r in recs:
        r["p_learn"] = float(pnew[r["key"]])
    res_new = e1b.run_all(recs)
    md = [f"## Policy re-run ({tag}): {len(recs)} objects x {e1.N_SEEDS} seeds, fusion F1, budget 1; S1'/S3' use the new detector's P(wrong)", ""]
    md += ["### Arms from the new run (S1', S3' use the new P; H0, S2, hindsight do not use P(wrong))", ""]
    md += tbl(res_new, ["H0", "ORACLE", "S2-B1|F1", "S1-B1|F1", "S3-B1|F1", "HIND-B1|F1"], ["H0", "ORACLE names", "S2+F1 (E1b pick)", "S1' (new P)", "S3' (new P x EVOI)", "hindsight"]) + [""]
    md += ["### Same arms with the old B0 learned P (E1b's S1, S3)", ""] + tbl(res_old, ["S1-B1|F1", "S3-B1|F1"], ["S1 (B0 P)", "S3 (B0 P x EVOI)"]) + [""]
    sc = res_new["MED"]["key"]
    md += ["### Paired MED kcal-APE diffs of medians [CI] (negative = first is better)", ""]
    for a, b in (("S1-B1|F1", "H0"), ("S3-B1|F1", "H0"), ("S1-B1|F1", "S2-B1|F1"), ("S3-B1|F1", "S2-B1|F1")):
        md.append(f"- {a.split('|')[0]}' minus {b.split('|')[0]}: {e1._f(e1.diff(res_new['MED'][a]['kcal'], res_new['MED'][b]['kcal'], sc), 2)}")
    for a in ("S1-B1|F1", "S3-B1|F1"):
        md.append(f"- {a.split('|')[0]}' (new P) minus {a.split('|')[0]} (B0 P): {e1._f(e1.diff(res_new['MED'][a]['kcal'], res_old['MED'][a]['kcal'], sc), 2)}")
    for r in recs:
        r["p_learn"] = old[r["key"]]
    return md


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("stage", choices=RESERVED); a = ap.parse_args(argv)
    dev, held = e1b.split()
    if a.stage != "pilot":      # dev records carry this run's names; held-out raw files are opened only in the heldout stage
        adopt_names(dev, load_raw("signals_dev", [r["key"] for r in dev])); e1b.add_signals(dev)
    if a.stage == "pilot":
        pilot(dev)
    elif a.stage == "baseline-new":
        baseline_new(dev)
    elif a.stage == "dev":
        dev_stage(dev)
    elif a.stage == "policy-dev":
        g = OUT / "policy_dev_done.json"
        if g.exists():
            raise SystemExit("dev policy re-run already done once (prereg point 8); refusing")
        e1b.fit_pwrong(dev, held)
        md = policy(dev, json.loads((OUT / "dev_pnew.json").read_text()), "dev, first look")
        (OUT / "policy_dev.md").write_text("\n".join(md) + "\n"); g.write_text("{}"); print("\n".join(md))
    else:
        g = OUT / "heldout_scored.json"
        if g.exists():
            raise SystemExit("held-out third look already scored once; refusing to score again")
        fz = json.loads((OUT / "frozen_model.json").read_text()); dres = json.loads((OUT / "dev_results.json").read_text())
        raw = load_raw("signals_heldout", [r["key"] for r in held]); adopt_names(held, raw); e1b.add_signals(held); miss = build(held, raw)
        y, gr = labels(held)
        e1b.fit_pwrong(dev, held)
        b0 = np.array([r["p_learn"] for r in held])
        B0_HELD = float(roc_auc_score(y, b0))      # B0 on this run's held-out names, from the h0 sections only (Amendment 1)
        p = override(held, apply_frozen(fz, held, fz["sets"]))
        auc = float(roc_auc_score(y, p)); (cs, cb), dd = boot(y, gr, [p, b0])
        sc = raw_scores(held); ci, _ = boot(y, gr, list(sc.values()))
        out = dict(B0_heldout=B0_HELD, set=fz["set"], n=len(held), n_wrong=int(y.sum()), missing_by_family=miss, auroc=auc, ci95=cs, minus_B0=auc - B0_HELD, paired_diff_ci95=dd,
                   pass_heldout=bool(auc >= B0_HELD + THR_HELD_GAIN), pass_dev=dres["pass_dev"],
                   single_signal_auroc={s: dict(auroc=float(roc_auc_score(y, v)), ci95=c) for (s, v), c in zip(sc.items(), ci)})
        md = [f"Held-out third look: frozen {fz['set']} (C={fz['C']}), AUROC {auc:.3f} [{cs[0]:.3f},{cs[1]:.3f}], B0 {B0_HELD:.3f}, minus B0 {auc - B0_HELD:+.3f}, paired CI {dd}; needs >= {B0_HELD + THR_HELD_GAIN:.3f}: {out['pass_heldout']}"]
        if dres["pass_dev"]:
            md += policy(held, {r["key"]: float(pi) for r, pi in zip(held, p)}, "held-out, third look, 2 arms")
        else:
            md.append("Dev criterion not met: held-out policy re-run NOT run (prereg points 6 and 8).")
        out["md"] = md
        (OUT / "heldout_tables.md").write_text("\n".join(md) + "\n"); g.write_text(json.dumps(out, indent=1)); print("\n".join(md))


if __name__ == "__main__":
    main()
