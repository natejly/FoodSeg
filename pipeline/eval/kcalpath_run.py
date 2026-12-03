"""Test bed 1 (MetaFood3D single items) for the kcal-path study. CPU only. Registered in docs/KCAL_PATHS.md before any score.

    cd pipeline
    PYTHONPATH=. python -m eval.kcalpath_run tune  [--p6 P6_JSONL ...]            # develop + select on TUNE (139); writes results/kcalpath/tune.json, TUNE.md
    PYTHONPATH=. python -m eval.kcalpath_run freeze                                  # writes results/kcalpath/FROZEN.json from the TUNE selection (git-committed before TEST)
    PYTHONPATH=. python -m eval.kcalpath_run test  [--p6 ...]                        # TEST (151) ONCE with FROZEN.json; refuses a second run (results/kcalpath/test_lock.json)

--p6 files (JSONL from eval.kcalpath_p6) give, per name, the composite {d, k100, e, lo/hi}; without them the P6 arms are reported as "not measured".
Conventions follow eval.densagent_score: kcal truth = sheet kcal, GT-volume metrics drop items whose sheet w/V is outside 0.2-1.6, pipeline-volume metrics keep all.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eval import kcalpath_core as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "kcalpath"

# ---- the frozen grid (docs/KCAL_PATHS.md section "Grid") ----------------------------------------------------------------------------
ALPHAS = (0.0, 0.25, 0.5, 0.75)                 # P5 size scaling exponent
LAMS = (0.1, 0.2, 0.3, 0.5)                     # P7 prior weight
TAUS = (0.0, 0.7, 1.2)                          # P7 outlier gate (|ln mass/prior| > tau)
MATCH_VARIANTS = ("l1b", "p6_nonstrict", "p6_always", "p6_composite")
MIXED_WORDS = {"soup", "stew", "salad", "casserole", "lasagna", "mac", "nachos", "pasta mixed dishes", "burrito", "sandwich", "pizza", "quesadilla", "taco", "sushi",
               "fried rice", "omelet", "pie", "meatloaf", "chili", "curry", "stir fry", "dumpling", "gyoza", "frankfurter sandwich", "peanut butter and jelly sandwiches"}


def stratum(oracle_name: str, dt) -> str:
    """discrete / pile / mixed-dish / fluid from the ORACLE name (independent of any path): hand list fixed before scoring (MIXED_WORDS)."""
    n = oracle_name.lower()
    if any(w in n for w in MIXED_WORDS):
        return "mixed dish"
    k, _ = dt.infer_kind(n, None)
    return {"single": "discrete", "pieces": "discrete", "pile": "pile", "solid": "pile", "leaf": "pile"}.get(k, "fluid/puree")


def load_p6(paths):
    """name -> composite dict {d, k100, e, d_lo, d_hi, k_lo, k_hi, strict_model, source}; later files override earlier. Files: eval.kcalpath_p6 run output
    (one JSON line per unique name: valid, resolved = table-resolved composite). Invalid answers are skipped (the item keeps the L1b path) and counted by the caller."""
    out = {}
    for p in paths or []:
        for line in open(p):
            if not line.strip():
                continue
            j = json.loads(line)
            r = j.get("resolved")
            if j.get("valid") and r and r.get("density") and r.get("kcal100") is not None:
                out[j["name"].lower()] = dict(d=r["density"], k100=r["kcal100"], e=r["kcal_ml"], d_lo=r.get("density_lo"), d_hi=r.get("density_hi"),
                                              k_lo=r.get("kcal100_lo"), k_hi=r.get("kcal100_hi"), strict_model=r.get("strict_match"), source=r.get("source"))
    return out


def comp_for(ctx, p6, variant):
    c = p6.get(ctx.name.lower()) if p6 else None
    if variant == "l1b" or c is None:
        return None
    if variant == "p6_nonstrict" and ctx.strict:
        return None
    if variant == "p6_composite" and not any(w in ctx.name.lower() for w in MIXED_WORDS):
        return None
    return c


def build(recs, names: str, e1, N, M, dt):
    return [K.Ctx(r["name_o"] if names == "oracle" else r["name_v"], r["fp"], r["hh"], e1, N, M, dt) for r in recs]


def run_arm(recs, ctxs, vol: str, conv: str, p6=None, variant="l1b", **kw):
    """per-item dict list for one arm."""
    rows = []
    for r, c in zip(recs, ctxs):
        v = r["V"] if vol == "gt" else r["carved"]
        p = K.price(c, v, conv, comp=comp_for(c, p6, variant), **kw)
        rows.append(dict(key=r["key"], kcal=p["kcal"], mass=p["mass"], k100=p["k100"], used=p["used"],
                         kcal_ape=K.ape(p["kcal"], r["kcal"]), mass_ape=K.ape(p["mass"], r["w"])))
    return rows


def vec(rows, recs, key, vol):
    """APE vector with the registered noise filter for GT-volume metrics."""
    return [x[key] if not (vol == "gt" and r["noise"]) else float("nan") for x, r in zip(rows, recs)]


def summarize(name, rows, recs, vol, n_boot):
    cats = [r["cat"].lower() for r in recs]
    k = K.boot_median(vec(rows, recs, "kcal_ape", vol), cats, n=n_boot)
    m = K.boot_median(vec(rows, recs, "mass_ape", vol), cats, n=n_boot)
    return dict(arm=name, vol=vol, n=int(np.sum(~np.isnan(vec(rows, recs, "kcal_ape", vol)))), kcal=k, mass=m,
                kcal_mean=float(np.nanmean(vec(rows, recs, "kcal_ape", vol))))


def ensemble(arms: list[list[dict]], recs):
    """median of the member kcal estimates per item."""
    rows = []
    for i, r in enumerate(recs):
        ks = [a[i]["kcal"] for a in arms]
        ms = [a[i]["mass"] for a in arms]
        k, m = float(np.median(ks)), float(np.median(ms))
        rows.append(dict(key=r["key"], kcal=k, mass=m, k100=float("nan"), used="ens", kcal_ape=K.ape(k, r["kcal"]), mass_ape=K.ape(m, r["w"]),
                         spread=(max(ks) - min(ks)) / k if k else float("nan")))
    return rows


def evaluate_all(recs, e1, N, M, dt, p6, cfg: dict | None, n_boot: int, select: bool):
    """Compute every arm of the factorial that exists on test bed 1 (aggregation levels coincide for single items).
    select=True (TUNE): grids are scanned and the selection written to the returned dict['selected']; select=False (TEST): cfg (FROZEN.json) is used as is."""
    res = {"arms": {}, "grid": {}, "selected": {}}
    cats = [r["cat"].lower() for r in recs]
    strata = [stratum(r["name_o"], dt) for r in recs]
    ctx = {nm: build(recs, nm, e1, N, M, dt) for nm in ("vlm", "oracle")}
    for nm in ("vlm", "oracle"):
        res["grid"][f"coverage_{nm}"] = dict(n=len(recs), generic=sum(c.generic for c in ctx[nm]), kcal_strict=sum(c.kstrict for c in ctx[nm]),
                                            density_strict=sum(c.dstrict for c in ctx[nm]), strict=sum(c.strict for c in ctx[nm]),
                                            p2_table=sum(K.kcal_per_ml_for(c.code)[0] is not None and c.kstrict for c in ctx[nm]),
                                            p2_table_any_source=sum(K.kcal_per_ml_for(c.code, ("fndds_cup", "ausnut", "fao"))[0] is not None and c.kstrict for c in ctx[nm]),
                                            p5_ok=sum(c.unit_ok for c in ctx[nm]), p7_prior=sum(bool(K.portion_prior(c.code)) and c.kstrict for c in ctx[nm]))
    # ---- selection on the deployed condition (VLM names, pipeline volume) ----
    if select:
        sc = {}
        for a in ALPHAS:
            rows = run_arm(recs, ctx["vlm"], "pipe", "P5", alpha=a)
            sc[a] = float(np.nanmedian(vec(rows, recs, "kcal_ape", "pipe"))) * .5 + float(np.nanmean(vec(rows, recs, "kcal_ape", "pipe"))) * .5
        alpha = min(sc, key=lambda a: (sc[a], a))
        res["grid"]["alpha_scores"] = {str(a): v for a, v in sc.items()}
        sp = {}
        for conv in ("P1", "P2", "P5"):
            for lam, tau in itertools.product(LAMS, TAUS):
                rows = run_arm(recs, ctx["vlm"], "pipe", conv, alpha=alpha, lam=lam, tau=tau)
                sp[(conv, lam, tau)] = float(np.nanmedian(vec(rows, recs, "kcal_ape", "pipe"))) * .5 + float(np.nanmean(vec(rows, recs, "kcal_ape", "pipe"))) * .5
        res["grid"]["p7_scores"] = {f"{c}|{l}|{t}": v for (c, l, t), v in sp.items()}
        # one (lam, tau) for all conversions: the one with the lowest summed score over P1/P2/P5
        tot = {(l, t): sum(sp[(c, l, t)] for c in ("P1", "P2", "P5")) for l, t in itertools.product(LAMS, TAUS)}
        lam, tau = min(tot, key=lambda k: (tot[k], k))
        res["selected"] = dict(alpha=alpha, lam=lam, tau=tau, score_rule="(median + mean)/2 of kcal APE, VLM names, pipeline volume, TUNE")
        # split-conformal 80 % half-widths of |ln(pred/true)| for the P1 chain, separately for strict / non-strict matches (TUNE only)
        cq = {}
        for nm in ("vlm", "oracle"):
            for vol in ("pipe", "gt"):
                rows = run_arm(recs, ctx[nm], vol, "P1")
                for flag in (True, False):
                    z = [abs(np.log(max(x["kcal"], 1e-9) / r["kcal"])) for x, r, c in zip(rows, recs, ctx[nm])
                         if c.strict == flag and not (vol == "gt" and r["noise"])]
                    cq.setdefault(f"{nm}|{vol}", {})["strict" if flag else "nonstrict"] = float(np.quantile(z, 0.8)) if len(z) >= 5 else float("nan")
        res["selected"]["conformal_q80"] = cq
    else:
        res["selected"] = dict(cfg)
    alpha, lam, tau = res["selected"]["alpha"], res["selected"]["lam"], res["selected"]["tau"]
    # ---- the factorial ----
    base = {}
    for nm in ("vlm", "oracle"):
        for vol in ("pipe", "gt"):
            arms = {}
            for conv in ("P1", "P2", "P5"):
                for prior in (False, True):
                    for var in MATCH_VARIANTS:
                        if var != "l1b" and not p6:
                            continue
                        key = f"{nm}|{vol}|{conv}|{var}|{'prior' if prior else 'noprior'}"
                        arms[key] = run_arm(recs, ctx[nm], vol, conv, p6=p6, variant=var, alpha=alpha, lam=lam if prior else 0.0, tau=tau)
            # P2 with secondary density sources
            arms[f"{nm}|{vol}|P2alt|l1b|noprior"] = run_arm(recs, ctx[nm], vol, "P2", p2_sources=("fndds_cup", "ausnut", "fao"))
            # ensembles
            for tag, members in (("ENS3", [f"{nm}|{vol}|P1|l1b|noprior", f"{nm}|{vol}|P2|l1b|noprior", f"{nm}|{vol}|P5|l1b|noprior"]),
                                 ("ENS3+P7", [f"{nm}|{vol}|P1|l1b|prior", f"{nm}|{vol}|P2|l1b|prior", f"{nm}|{vol}|P5|l1b|prior"]),
                                 ("ENS2", [f"{nm}|{vol}|P1|l1b|noprior", f"{nm}|{vol}|P2|l1b|noprior"])):
                arms[f"{nm}|{vol}|{tag}|l1b|-"] = ensemble([arms[m] for m in members], recs)
            res["arms"].update(arms)
    # ---- stored GPT agent answers (agentic_food v2, pick policy: kind overrides ignored), priced at both volumes: comparator, VLM-name condition ----
    try:
        from eval import agentic_food as af
        from eval import densagent_score as ds
        from eval import food_matching as fm
        split = "test" if recs[0]["key"] in set((ROOT / "results/food_matching/test_keys.txt").read_text().splitlines()) else "tune"
        g = ds.gpt_rows(split, recs, fm, e1, N, af)
        for vol, kk, mk in (("pipe", "kcal_ape_pipe", "mass_ape_pipe"), ("gt", "kcal_ape_gt", "mass_ape_gt")):
            res["arms"][f"gpt|{vol}|GPTstored|l1b|-"] = [dict(key=r["key"], kcal=float("nan"), mass=float("nan"), k100=g[r["key"]]["k100"], used="gpt", kcal_ape=g[r["key"]][kk],
                                                           mass_ape=g[r["key"]][mk]) for r in recs]
    except Exception as ex:      # noqa: BLE001
        res["grid"]["gpt_stored_error"] = repr(ex)
    # ---- summaries, paired deltas vs P1 (adopted chain) ----
    summ, paired = [], []
    for key, rows in res["arms"].items():
        nm, vol = key.split("|")[:2]
        s = summarize(key, rows, recs, vol, n_boot)
        summ.append(s)
        ref = res["arms"][f"{'vlm' if nm == 'gpt' else nm}|{vol}|P1|l1b|noprior"]
        d = K.paired_diff(vec(rows, recs, "kcal_ape", vol), vec(ref, recs, "kcal_ape", vol), cats, n=n_boot)
        dm = K.paired_diff(vec(rows, recs, "mass_ape", vol), vec(ref, recs, "mass_ape", vol), cats, n=n_boot)
        paired.append(dict(arm=key, d_kcal=d, d_mass=dm))
        s["strata"] = {st: float(np.nanmedian([x for x, t in zip(vec(rows, recs, "kcal_ape", vol), strata) if t == st] or [float("nan")])) for st in sorted(set(strata))}
    res["summary"], res["paired"], res["strata_n"] = summ, paired, {st: strata.count(st) for st in sorted(set(strata))}
    # ---- disagreement-based uncertainty: spread of path estimates vs error (VLM names, pipeline volume) ----
    for nm in ("vlm", "oracle"):
        for vol in ("pipe", "gt"):
            ens = res["arms"][f"{nm}|{vol}|ENS3|l1b|-"]
            sp = [x["spread"] for x in ens]
            err = vec(ens, recs, "kcal_ape", vol)
            P1r = res["arms"][f"{nm}|{vol}|P1|l1b|noprior"]
            e1v = vec(P1r, recs, "kcal_ape", vol)
            ok = np.array([not np.isnan(e) for e in err])
            top = np.array(e1v) > np.nanpercentile(np.array(e1v)[ok], 75) if ok.any() else None
            from_ = {"spearman_spread_vs_ens_ape": K.spearman(sp, err), "spearman_spread_vs_P1_ape": K.spearman(sp, e1v)}
            if top is not None:
                s_ = np.array(sp)
                pos, neg = s_[ok & top], s_[ok & ~top]
                from_["auc_spread_flags_P1_top_quartile_error"] = float(np.mean([[(p > q) + 0.5 * (p == q) for q in neg] for p in pos])) if len(pos) and len(neg) else float("nan")
            # range calibration: truth kcal within [min, max] of the three paths' estimates
            lo = [min(res["arms"][f"{nm}|{vol}|{c}|l1b|noprior"][i]["kcal"] for c in ("P1", "P2", "P5")) for i in range(len(recs))]
            hi = [max(res["arms"][f"{nm}|{vol}|{c}|l1b|noprior"][i]["kcal"] for c in ("P1", "P2", "P5")) for i in range(len(recs))]
            cov = [float(l <= r["kcal"] <= h) for l, h, r in zip(lo, hi, recs) if not (vol == "gt" and r["noise"])]
            from_["range_min_max_coverage"] = float(np.mean(cov))
            from_["range_median_rel_width"] = float(np.median([(h - l) / k for l, h, k in zip(lo, hi, [x["kcal"] for x in ens]) if k]))
            # strictness as an uncertainty signal and the TUNE-calibrated conformal range around P1
            st = [c.strict for c in ctx[nm]]
            for flag, lab in ((True, "strict"), (False, "nonstrict")):
                v_ = [x for x, s in zip(e1v, st) if s == flag and not np.isnan(x)]
                from_[f"P1_median_ape_{lab}"] = float(np.median(v_)) if v_ else float("nan")
                from_[f"n_{lab}"] = len(v_)
            q = res["selected"]["conformal_q80"][f"{nm}|{vol}"]
            hit = []
            for x, r, s in zip(P1r, recs, st):
                if vol == "gt" and r["noise"]:
                    continue
                w = q["strict" if s else "nonstrict"]
                hit.append(float(abs(np.log(max(x["kcal"], 1e-9) / r["kcal"])) <= w) if w == w else float("nan"))
            from_["conformal80_coverage"] = float(np.nanmean(hit))
            from_["conformal80_halfwidth_strict_nonstrict"] = [q["strict"], q["nonstrict"]]
            res["grid"][f"uncertainty_{nm}_{vol}"] = from_
    return res


def fmt(x):
    m, lo, hi = x
    return f"{m:.1f} [{lo:.1f}, {hi:.1f}]"


def report(res, recs, split, label):
    L = [f"# kcal paths, test bed 1, split {split} (n={len(recs)}) {label}", "", f"selected / frozen parameters: {json.dumps(res['selected'])}", "",
         f"strata sizes (oracle-name strata): {res['strata_n']}", "", "## coverage (what each path costs)", ""]
    for nm in ("vlm", "oracle"):
        L.append(f"- names={nm}: {json.dumps(res['grid'][f'coverage_{nm}'])}")
    L += ["", "## median kcal APE and mass APE [95% CI, category-cluster bootstrap] and paired delta vs P1 (negative = better)", "",
          "| arm (names|volume|conversion|matching|prior) | n | kcal APE med [CI] | mean | mass APE med [CI] | d kcal vs P1 [CI] | d mass vs P1 [CI] | " + " | ".join(f"med kcal APE {s}" for s in res["strata_n"]) + " |",
          "|---|---|---|---|---|---|---|" + "---|" * len(res["strata_n"])]
    pd = {p["arm"]: p for p in res["paired"]}
    for s in res["summary"]:
        p = pd[s["arm"]]
        L.append(f"| {s['arm']} | {s['n']} | {fmt(s['kcal'])} | {s['kcal_mean']:.1f} | {fmt(s['mass'])} | {p['d_kcal'][0]:+.1f} [{p['d_kcal'][1]:+.1f}, {p['d_kcal'][2]:+.1f}] | "
                 f"{p['d_mass'][0]:+.1f} [{p['d_mass'][1]:+.1f}, {p['d_mass'][2]:+.1f}] | " + " | ".join(f"{s['strata'][st]:.1f}" for st in res["strata_n"]) + " |")
    L += ["", "## disagreement-based uncertainty (spread = (max-min)/median of the P1, P2, P5 estimates)", ""]
    for k, v in res["grid"].items():
        if k.startswith("uncertainty"):
            L.append(f"- {k}: {json.dumps({a: (round(b, 3) if isinstance(b, float) else ([round(y, 3) for y in b] if isinstance(b, list) else b)) for a, b in v.items()})}")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["tune", "freeze", "test"])
    ap.add_argument("--p6", nargs="*", default=[])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--tag", default="", help="suffix of the output files (TUNE only; the TEST outputs and the lock are untagged)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "freeze":
        t = json.loads((OUT / "tune.json").read_text())
        sc = {x["arm"]: (x["kcal"][0] + x["kcal_mean"]) / 2 for x in t["summary"] if x["arm"].startswith("vlm|pipe|")}
        single = {k: v for k, v in sc.items() if k.split("|")[3] == "l1b" and k.split("|")[4] == "noprior" and k.split("|")[2] in ("P1", "P2", "P5", "P2alt")}
        comb = {k: v for k, v in sc.items() if k not in single and not k.startswith("gpt|")}
        from eval import kcalpath_p6 as P6
        pj = [json.loads(l) for f in a.p6 for l in open(f) if l.strip()]
        fr = dict(t["selected"], tune_json_sha256=hashlib.sha256((OUT / "tune.json").read_bytes()).hexdigest(),
                  best_single_on_tune=min(single, key=single.get), best_combination_on_tune=min(comb, key=comb.get), tune_scores={k: round(v, 3) for k, v in sorted(sc.items(), key=lambda kv: kv[1])[:15]},
                  p6=dict(files=a.p6, models=sorted({j.get("model") for j in pj}), efforts=sorted({str(j.get("effort")) for j in pj}),
                          prompt_sha256_16=hashlib.sha256((P6.SYSTEM + str(P6.ANSWER_SCHEMA)).encode()).hexdigest()[:16], n_names=len(pj),
                          n_invalid=sum(not j.get("valid") for j in pj), tune_cost_usd=round(sum(j.get("cost_usd", 0) for j in pj), 4)))
        (OUT / "FROZEN.json").write_text(json.dumps(fr, indent=1))
        print(fr)
        return
    from eval import densagent_score as ds
    fm, e1, N, M, dt = ds.setup("L1b")
    p6 = load_p6(a.p6)
    split = "tune" if a.cmd == "tune" else "test"
    recs = fm.records(split)
    cfg = None
    if split == "test":
        lock = OUT / "test_lock.json"
        if lock.exists() and not a.force:
            raise SystemExit(f"TEST already scored once ({lock}); the registration allows one run. Use --force only for a documented amendment.")
        cfg = json.loads((OUT / "FROZEN.json").read_text())
    res = evaluate_all(recs, e1, N, M, dt, p6, cfg, a.boot, select=(split == "tune"))
    keep = {k: v for k, v in res.items() if k != "arms"}
    (OUT / f"{split}{a.tag}.json").write_text(json.dumps(dict(keep, items=res["arms"]), indent=1, default=float))
    L = report(res, recs, split, "(reused held-out, scored once)" if split == "test" else "(development split)")
    (OUT / f"{split.upper()}{a.tag}.md").write_text("\n".join(L) + "\n")
    if split == "test":
        (OUT / "test_lock.json").write_text(json.dumps(dict(frozen=cfg, p6=a.p6)))
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
