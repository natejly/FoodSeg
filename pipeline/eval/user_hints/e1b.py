"""E1b: better fusion of user answers and better question selection (see results/user_hints/E1B_PLAN.md, committed before any scoring).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.e1b dev
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.e1b heldout      # ONCE, uses the pick stored by `dev`

Reuses the E1 simulator (e1.draw_name / draw_portion / draw_confirm_dk, seeds, profiles, NAMES) unchanged; adds one new question type (topk, rng channel 4).
Pricing = e1.price's convention (eval.mass_budget.mass_for, nutrition.local_per100g / generic_per100g) plus an optional FNDDS-row nutrition override and a geometric-mean hedge.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from eval.mass_budget import mass_for
from eval.user_hints import e1
from eval.user_hints.e1 import N_SEEDS, PROFILES, UH, eff, name_ok, rng_for
from foodscan import nutrition as N

OUT = UH / "e1b"
FUSIONS = ("F0", "F1", "F2", "F3")
POLICIES = ("S0", "S1", "S2", "S3")
QS = ("confirm", "name", "topk", "portion")                    # canonical order of application
SUBSETS = [frozenset(c) for n in range(len(QS) + 1) for c in itertools.combinations(QS, n)]
HYPER_FRAC = 0.8                                               # F2/F3 hypernym test, fixed in the plan
TOPK_N, TOPK_DK, TOPK_WRONG = 4, 0.10, 0.05                    # top-k question: options, don't-know and wrong-pick rates (x profile s)
REACH = {"name": 1.0, "confirm": 0.5, "topk": 0.7}
PORTION_S01, PORTION_S23 = 0.4, 0.10                           # flat portion ask score (S0/S1 = E1's, S2/S3 per plan)
EVOI_CAP, EVOI_ONE, EVOI_FOOD = 1.5, 0.3, 1.0


# ---------------------------------------------------------------- FNDDS helpers (reuse nutrition's index, tokeniser and scorer)
@lru_cache(maxsize=1)
def _idx():
    rows = N._fndds_index(str(N.DEFAULT_DATA_DIR / "fndds" / "fndds_2019_2020_per100g.csv"))
    return rows, [set(r["head"]) | r["rest"] for r in rows]


def qtoks(name: str) -> list[str]:
    q = N._toks(name, alias=True)
    return [w for w in q if w not in N._SHAPE_WORDS] or q


@lru_cache(maxsize=8192)
def cset(name: str) -> frozenset:
    """C(t): FNDDS rows whose description contains every content token of t (empty for a generic/unnamed word)."""
    if eff(name) == "food":
        return frozenset()
    q = set(qtoks(name))
    return frozenset(i for i, a in enumerate(_idx()[1]) if q <= a) if q else frozenset()


@lru_cache(maxsize=8192)
def ranked(name: str, n: int = TOPK_N) -> tuple:
    """Top-n (score, row) FNDDS candidates, same head-noun back-off loop as nutrition._fndds_per100g (rows are distinct food codes)."""
    if eff(name) == "food":
        return ()
    q = qtoks(name)
    rows = _idx()[0]
    for k in range(len(q), 0, -1):
        sc = sorted(((N._fndds_score(q[:k], r), i) for i, r in enumerate(rows)), key=lambda x: -x[0])
        sc = [(s, rows[i]) for s, i in sc[:n] if s > -1e8]
        if sc:
            return tuple(sc)
    return ()


def margin(name: str) -> float:
    r = ranked(name, 2)
    return 10.0 if len(r) < 2 else min(r[0][0] - r[1][0], 10.0)


def evoi_factor(name: str) -> float:
    """Expected relative kcal/g move if the name is wrong: mean |kcal_c / kcal_1 - 1| over FNDDS candidates 2..4."""
    if eff(name) == "food":
        return EVOI_FOOD
    r = ranked(name)
    if len(r) < 2:
        return EVOI_ONE
    k1 = max(r[0][1]["nutr"]["kcal"], 1.0)
    return min(float(np.mean([abs(c[1]["nutr"]["kcal"] / k1 - 1) for c in r[1:]])), EVOI_CAP)


# ---------------------------------------------------------------- data (dev / held-out)
def split():
    held = set(e1.split_keys(UH / "e1_heldout_keys.txt"))
    recs = e1.load()
    return [r for r in recs if r["key"] not in held], [r for r in recs if r["key"] in held]


def add_signals(recs):
    for r in recs:
        r["opts"] = [(f["desc"].split(",")[0].strip(), f["desc"], f["code"], f["nutr"]) for _, f in ranked(r["name_v"])] if eff(r["name_v"]) != "food" else []
        r["margin"] = margin(r["name_v"]) if eff(r["name_v"]) != "food" else 0.0
        r["evoi"] = evoi_factor(r["name_v"])
        r["fallback"] = float(mass_for(r["name_v"], r["carved"], r["fp"], r["hh"]).get("mass_confidence", 1.0) <= 0.35)
    return recs


def feats(r):
    return [r["votes"], r["margin"] / 10.0, r["fallback"], float(eff(r["name_v"]) == "food")]


def fit_pwrong(dev, held):
    """Learned P(VLM name wrong) from stored signals. dev: out-of-fold (GroupKFold by category); held: model fit on all of dev."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    X = np.array([feats(r) for r in dev]); y = np.array([float(not name_ok(r, r["name_v"])) for r in dev])
    g = [r["cat"] for r in dev]
    p = np.zeros(len(dev))
    for tr, te in GroupKFold(5).split(X, y, g):
        p[te] = LogisticRegression(C=1.0).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    for r, pi in zip(dev, p):
        r["p_learn"] = 1.0 if eff(r["name_v"]) == "food" else float(pi)
    m = LogisticRegression(C=1.0).fit(X, y)
    for r in held:
        r["p_learn"] = 1.0 if eff(r["name_v"]) == "food" else float(m.predict_proba(np.array([feats(r)]))[0, 1])
    return m, float(np.mean(p[y == 1])), float(np.mean(p[y == 0]))


# ---------------------------------------------------------------- fusion
def fuse(rule: str, v: str, u: str) -> tuple[str, str | None]:
    """(name priced, hedge partner or None). u = typed term, v = current VLM name. F0 = E1 override."""
    if rule == "F0":
        return u, None
    cu, cv = cset(u), cset(v)
    if not cu:
        return v, None                                    # generic / unresolvable answer carries no usable information
    if rule == "F1" or not cv:
        return u, None
    if len(cv & cu) >= HYPER_FRAC * len(cv):
        return v, None                                    # u is a less specific term covering v
    if rule == "F3" and not (cv & cu):
        return u, v                                       # conflict: hedge
    return u, None


# ---------------------------------------------------------------- pricing
@lru_cache(maxsize=200000)
def _price(key, name, vol, hint, fp, hh, pcode):
    """(mass g, kcal). pcode: FNDDS food code whose nutrition replaces the name's lookup, else None."""
    n = eff(name)
    m = mass_for(n, vol, fp, hh)["mass_g"]
    if hint:
        m = math.exp(e1.W_HINT * math.log(hint) + (1 - e1.W_HINT) * math.log(m))
    if pcode:
        per = N.fndds_by_code(pcode)
    else:
        per = N.generic_per100g() if n == "food" else (N.local_per100g(n) or N.generic_per100g())
    return m, m * per["kcal"] / 100.0


def price(rec, st, vol):
    a = _price(rec["key"], st["name"], vol, st["hint"], rec["fp"], rec["hh"], st["pcode"])
    if st["alt"]:
        b = _price(rec["key"], st["alt"], vol, st["hint"], rec["fp"], rec["hh"], None)
        return math.sqrt(a[0] * b[0]), math.sqrt(a[1] * b[1])
    return a


def code_of(rec, st):
    if not rec["fndds"] or N.fndds_by_code(rec["fndds"]) is None:
        return np.nan
    if st["pcode"]:
        return float(str(st["pcode"]) == str(int(rec["fndds"])))
    c = e1.code_hit(rec, st["name"])
    if st["alt"]:
        c = 0.5 * (c + e1.code_hit(rec, st["alt"]))
    return c


# ---------------------------------------------------------------- simulated answers (E1's draws untouched + topk on channel 4)
def draw_topk(rec, seed: int, s: float):
    """Index of the option picked (None = none of these / don't know)."""
    opts = rec["opts"]
    if not opts:
        return None
    rng = rng_for(rec["key"], 4, seed)
    u, j = rng.random(), int(rng.integers(len(opts)))
    if u < TOPK_DK * s:
        return None
    if u < (TOPK_DK + TOPK_WRONG) * s:
        return j
    return next((i for i, o in enumerate(opts) if name_ok(rec, o[1])), None)


def answers(rec, seed: int, s: float) -> dict:
    return {**e1.answers(rec, seed, s), "topk": draw_topk(rec, seed, s)}


def new_state(rec):
    return dict(name=rec["name_v"], alt=None, pcode=None, user_named=False, verified=False, denied=False, hint=None, asked=[])


def ask(rec, st, q, ans, rule):
    st["asked"].append(q)
    if q == "name" and ans["name"][1] is not None:
        nm, alt = fuse(rule, "food" if st["denied"] else rec["name_v"], ans["name"][1])
        st.update(name=nm, alt=alt, pcode=None, user_named=True)
    elif q == "confirm" and not st["user_named"] and not ans["confirm_dk"]:
        if name_ok(rec, st["name"]):
            st["verified"] = True
        else:
            st.update(name="food", alt=None, pcode=None, denied=True)
    elif q == "topk" and not st["user_named"] and ans["topk"] is not None:
        i = ans["topk"]
        if i == 0:
            st.update(name=rec["name_v"], alt=None, pcode=None, verified=True, denied=False)
        else:
            head, _, code, _ = rec["opts"][i]
            st.update(name=head, alt=None, pcode=code, user_named=True)
    elif q == "portion" and ans["portion"] is not None:
        st["hint"] = ans["portion"]


def score(rec, st, q, pol):
    if q in st["asked"]:
        return 0.0
    learned, evoi = pol in ("S1", "S3"), pol in ("S2", "S3")
    if q == "portion":
        return PORTION_S23 if evoi else PORTION_S01
    if st["user_named"] or st["verified"] or (q == "topk" and not rec["opts"]):
        return 0.0
    p = 1.0 if st["denied"] and q == "name" else rec["p_learn" if learned else "p_wrong"]
    return REACH[q] * p * (rec["evoi"] if evoi else 1.0)


def play(rec, ans, budget, rule, pol):
    st = new_state(rec)
    for _ in range(budget):
        sc = [score(rec, st, q, pol) for q in QS]
        if max(sc) <= 0:
            break
        ask(rec, st, QS[int(np.argmax(sc))], ans, rule)
    return frozenset(st["asked"])


def outcome(rec, asked, ans, rule):
    st = new_state(rec)
    for q in QS:
        if q in asked:
            ask(rec, st, q, ans, rule)
    m, k = price(rec, st, rec["carved"])
    mv, _ = price(rec, st, rec["V"])
    nm = name_ok(rec, st["name"]) if not st["alt"] else 0.5 * (name_ok(rec, st["name"]) + name_ok(rec, st["alt"]))
    return dict(kcal=100 * abs(k / rec["kcal"] - 1), mass=100 * abs(m / rec["w"] - 1), dens=100 * abs(mv / rec["w"] - 1),
                code=code_of(rec, st), name_ok=float(nm), n=len(asked), name=st["name"] + (f"|{st['alt']}" if st["alt"] else ""))


def arm_outcomes(rec, seed: int, s: float) -> dict:
    ans = answers(rec, seed, s)
    o_m, o_k = e1.price(rec, rec["name_o"], rec["carved"])
    o_mv, _ = e1.price(rec, rec["name_o"], rec["V"])
    out = {"ORACLE": dict(kcal=100 * abs(o_k / rec["kcal"] - 1), mass=100 * abs(o_m / rec["w"] - 1), dens=100 * abs(o_mv / rec["w"] - 1),
                          code=e1.code_hit(rec, rec["name_o"]), name_ok=1.0, n=0, name=rec["name_o"])}
    rng = rng_for(rec["key"], 5, seed)
    perm = [QS[i] for i in rng.permutation(len(QS))]
    for f in FUSIONS:
        sub = {a: outcome(rec, a, ans, f) for a in SUBSETS}
        if f == "F0":
            out["H0"] = sub[frozenset()]
            out["Q-topk"] = sub[frozenset({"topk"})]
            out["Q-portion"] = sub[frozenset({"portion"})]
            out["Q-confirm"] = sub[frozenset({"confirm"})]
        out[f"H1|{f}"] = sub[frozenset({"name"})]
        out[f"ALL|{f}"] = sub[frozenset(QS)]
        for b in (1, 2, 3):
            out[f"RAND-B{b}|{f}"] = sub[frozenset(perm[:b])]
            out[f"HIND-B{b}|{f}"] = min((sub[a] for a in SUBSETS if len(a) <= b), key=lambda o: (o["kcal"], o["n"]))
            for p in POLICIES:
                out[f"{p}-B{b}|{f}"] = sub[play(rec, ans, b, f, p)]
    return out


def run_all(recs, profiles=PROFILES):
    res = {}
    for prof, s in profiles.items():
        rows, keys = {}, []
        for rec in recs:
            for seed in range(N_SEEDS):
                keys.append(rec["key"])
                for arm, o in arm_outcomes(rec, seed, s).items():
                    d = rows.setdefault(arm, {})
                    for k, v in o.items():
                        d.setdefault(k, []).append(np.nan if v is None else v)
        res[prof] = {a: {k: (np.array(v, object) if k == "name" else np.array(v, float)) for k, v in d.items()} for a, d in rows.items()}
        res[prof]["key"] = np.array(keys, object)
    return res


# ---------------------------------------------------------------- pick rule (PLAN s.4)
def pick(res, guard=1.0, tie=0.3):
    """Lowest MED median kcal APE at B=1 among the 16 (policy, fusion) combos, excluding HIGH paired diff vs H0 > +guard; ties within `tie` -> fewer questions, lower fusion, lower policy."""
    sc = res["MED"]["key"]
    cands = []
    for f in FUSIONS:
        for p in POLICIES:
            arm = f"{p}-B1|{f}"
            hi = e1.diff(res["HIGH"][arm]["kcal"], res["HIGH"]["H0"]["kcal"], sc)[0]
            med = float(np.median(res["MED"][arm]["kcal"]))
            cands.append((med, float(res["MED"][arm]["n"].mean()), f, p, hi))
    ok = sorted(c for c in cands if c[4] <= guard)
    best = ok[0][0]
    close = sorted((c for c in ok if c[0] <= best + tie), key=lambda c: (c[1], c[2], c[3]))
    return dict(fusion=close[0][2], policy=close[0][3], med_kcal=close[0][0], n_q=close[0][1], excluded=[(c[3], c[2], round(c[4], 2)) for c in cands if c[4] > guard],
                table=[(c[3], c[2], round(c[0], 3), round(c[1], 3), round(c[4], 2)) for c in sorted(cands)])


# ---------------------------------------------------------------- report
def _f(t, d=1):
    return e1._f(t, d)


def method_rows(res, mask_keys, arms, labels=None):
    out = ["| method | noise | questions (mean) | kcal APE median [CI] | kcal diff vs H0 [CI] | mass APE median | FNDDS top-1 % | name match % |", "|---|---|---|---|---|---|---|---|"]
    for a in arms:
        for prof in PROFILES:
            P = res[prof]; sc = P["key"]; x = P[a]; h0 = P["H0"]
            code = x["code"]
            out.append(f"| {(labels or {}).get(a, a)} | {prof} | {x['n'].mean():.2f} | {_f(e1.med_ci(x['kcal'], sc))} | {'-' if a == 'H0' else _f(e1.diff(x['kcal'], h0['kcal'], sc), 2)} | "
                       f"{np.median(x['mass']):.1f} | {100 * np.nanmean(code):.1f} | {100 * x['name_ok'].mean():.1f} |")
    return out


def curve_rows(P, arms):
    sc = P["key"]
    rows = {}
    for lab, (pre, f) in arms.items():
        if pre == "never":
            rows[lab] = [e1.med_ci(P["H0"]["kcal"], sc)] * 4
        else:
            rows[lab] = [e1.med_ci(P["H0"]["kcal"], sc)] + [e1.med_ci(P[f"{pre}-B{b}|{f}"]["kcal"], sc) for b in (1, 2, 3)]
    return rows


def plot_curve(rows, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.4))
    cols = ["#555555", "#1f77b4", "#8c564b", "#d98c00", "#2a9d3c", "#9467bd"]
    for i, (lab, v) in enumerate(rows.items()):
        m = np.array([t[0] for t in v]); lo = np.array([t[1] for t in v]); hi = np.array([t[2] for t in v])
        ax.errorbar(np.arange(4) + 0.05 * (i - 2), m, yerr=[m - lo, hi - m], marker="o", ms=4, capsize=2, color=cols[i % 6], label=lab)
    ax.set_xticks(range(4)); ax.set_xlabel("question budget (policy may stop early)"); ax.set_ylabel("median kcal APE %  (95 % CI)")
    ax.set_title(title, fontsize=9); ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)


def failures(P, arm, recs, n=8):
    from collections import Counter
    sc = P["key"]; h0 = P["H0"]["kcal"]; d = P[arm]["kcal"] - h0
    byk = {r["key"]: r for r in recs}
    per = {}
    for i, k in enumerate(sc):
        per.setdefault(k, []).append(i)
    worst = sorted(per, key=lambda k: -np.mean([d[i] for i in per[k]]))[:n]
    out = ["| object | H0 kcal APE | arm kcal APE | VLM name | GT category | arm name(s) priced |", "|---|---|---|---|---|---|"]
    for k in worst:
        out.append(f"| {k} | {np.mean([h0[i] for i in per[k]]):.0f} | {np.mean([P[arm]['kcal'][i] for i in per[k]]):.0f} | {byk[k]['name_v']} | {byk[k]['cat']} | "
                   f"{Counter(P[arm]['name'][i] for i in per[k]).most_common(2)} |")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["dev", "heldout"])
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    dev, held = split()
    add_signals(dev); add_signals(held)
    _, pw_bad, pw_ok = fit_pwrong(dev, held)
    fus_arms = [f"H1|{f}" for f in FUSIONS] + ["Q-topk"]
    pol_arms = [f"{p}-B1|{f}" for f in FUSIONS for p in POLICIES]
    if a.stage == "dev":
        res = run_all(dev)
        pk = pick(res)
        (OUT / "dev_pick.json").write_text(json.dumps(pk, indent=1))
        f, p = pk["fusion"], pk["policy"]
        md = [f"Dev half: {len(dev)} objects x {N_SEEDS} seeds, clusters = objects. Learned P(name wrong): out-of-fold mean {pw_bad:.2f} on wrong names, {pw_ok:.2f} on right ones.", "",
              "### Reference arms (dev)", ""] + method_rows(res, None, ["H0", "ORACLE", "Q-confirm", "Q-portion", "Q-topk"]) + [""]
        md += ["### Fusion rules: the user is forced to type the name (H1), one question", ""] + method_rows(res, None, [f"H1|{x}" for x in FUSIONS]) + [""]
        md += ["### Policy x fusion at budget 1 (16 combinations)", ""] + method_rows(res, None, pol_arms) + [""]
        md += ["### Budget 2 and 3, all combinations, MED only (kcal median [CI], questions)", "", "| arm | B2 | B3 |", "|---|---|---|"]
        for fu in FUSIONS:
            for po in POLICIES:
                md.append(f"| {po}|{fu} | " + " | ".join(f"{_f(e1.med_ci(res['MED'][f'{po}-B{b}|{fu}']['kcal'], res['MED']['key']))} ({res['MED'][f'{po}-B{b}|{fu}']['n'].mean():.2f} q)" for b in (2, 3)) + " |")
        md += ["", "### Random and hindsight references, MED, by fusion", "", "| arm | B1 | B2 | B3 |", "|---|---|---|---|"]
        for pre in ("RAND", "HIND"):
            for fu in FUSIONS:
                md.append(f"| {pre}|{fu} | " + " | ".join(_f(e1.med_ci(res['MED'][f'{pre}-B{b}|{fu}']['kcal'], res['MED']['key'])) for b in (1, 2, 3)) + " |")
        md += ["", f"### Pick (rule of PLAN s.4): **{p} + {f}**, MED dev kcal median {pk['med_kcal']:.1f}, {pk['n_q']:.2f} questions; excluded by the HIGH guard: {pk['excluded']}", "",
               "| policy | fusion | MED kcal median (pooled) | mean questions | HIGH diff vs H0 (pts) |", "|---|---|---|---|---|"] + [f"| {t[0]} | {t[1]} | {t[2]:.1f} | {t[3]:.2f} | {t[4]} |" for t in pk["table"]] + [""]
        arms = {"never ask (H0)": ("never", f), f"E1 policy S0 + F0": ("S0", "F0"), f"pick {p} + {f}": (p, f), f"random ({f})": ("RAND", f), f"hindsight ({f})": ("HIND", f)}
        rows = curve_rows(res["MED"], arms)
        plot_curve(rows, OUT / "curve_dev.png", f"E1b DEV half: {len(dev)} MF3D single items, MED simulated user")
        md += ["### Curve (dev, MED): median kcal APE % [CI] vs budget", "", "| policy | 0 | 1 | 2 | 3 |", "|---|---|---|---|---|"] + [f"| {k} | " + " | ".join(_f(t) for t in v) + " |" for k, v in rows.items()] + [""]
        md += [f"### Failure cases on dev: {p}+{f} at B1, the 8 objects whose kcal APE rises most vs H0 (MED, mean over seeds)", ""] + failures(res["MED"], f"{p}-B1|{f}", dev)
        md += ["", f"### Failure cases on dev: E1 as run (S0+F0, B1)", ""] + failures(res["MED"], "S0-B1|F0", dev)
        (OUT / "dev_tables.md").write_text("\n".join(md) + "\n")
        print("\n".join(md))
    else:
        guard = OUT / "heldout_scored.json"
        if guard.exists():
            raise SystemExit("held-out second look already scored once; refusing to score again")
        pk = json.loads((OUT / "dev_pick.json").read_text())
        f, p = pk["fusion"], pk["policy"]
        res = run_all(held)
        pa = f"{p}-B1|{f}"
        md = [f"## Second look (held-out already used once in E1): {len(held)} objects x {N_SEEDS} seeds. Pick from dev: {p} + {f}. Learned model (if used) fit on dev only.", ""]
        md += method_rows(res, None, ["H0", "ORACLE", "H1|F0", f"H1|{f}", "S0-B1|F0", pa, f"RAND-B1|{f}", f"HIND-B1|{f}", "Q-topk"]) + [""]
        arms = {"never ask (H0)": ("never", f), "E1 policy S0 + F0": ("S0", "F0"), f"pick {p} + {f}": (p, f), f"random ({f})": ("RAND", f), f"hindsight ({f})": ("HIND", f)}
        rows = curve_rows(res["MED"], arms)
        plot_curve(rows, OUT / "curve_heldout.png", f"E1b second look (held-out already used once in E1): {len(held)} items, MED")
        md += ["### Curve (second look, MED)", "", "| policy | 0 | 1 | 2 | 3 |", "|---|---|---|---|---|"] + [f"| {k} | " + " | ".join(_f(t) for t in v) + " |" for k, v in rows.items()] + [""]
        sc = res["MED"]["key"]
        md += ["### Pick vs the others, MED paired diff of medians [CI] (negative = pick better)", ""]
        for other in ("H0", "H1|F0", "S0-B1|F0", f"RAND-B1|{f}"):
            md.append(f"- {pa} minus {other}: {_f(e1.diff(res['MED'][pa]['kcal'], res['MED'][other]['kcal'], sc), 2)}")
        ok0 = res["MED"]["H0"]["name_ok"] == 1
        md += ["", "### Strata: H0 name correct vs wrong (MED)", "", "| stratum | n objects | arm | kcal median [CI] | diff vs H0 [CI] |", "|---|---|---|---|---|"]
        for nm, m in (("H0 name correct", ok0), ("H0 name wrong", ~ok0)):
            for arm in ("H0", "ORACLE", pa, "S0-B1|F0"):
                x = res["MED"][arm]["kcal"]
                md.append(f"| {nm} | {len(set(sc[m]))} | {arm} | {_f(e1.med_ci(x[m], sc[m]))} | {'-' if arm == 'H0' else _f(e1.diff(x[m], res['MED']['H0']['kcal'][m], sc[m]), 2)} |")
        md += ["", f"### Failure cases (second look): {pa}", ""] + failures(res["MED"], pa, held)
        (OUT / "heldout_tables.md").write_text("\n".join(md) + "\n")
        guard.write_text(json.dumps(dict(pick=pk["fusion"] + pk["policy"], n=len(held))))
        print("\n".join(md))


if __name__ == "__main__":
    main()
