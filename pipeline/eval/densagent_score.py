"""Scorer for the density-agent experiment (docs/DENSITY_AGENT.md). CPU only.

    cd pipeline
    python -m eval.densagent_score --validate                       # reproduce the published comparator numbers, no agent answers needed
    python -m eval.densagent_score --split tune --answers DIR [--volume gt|pipeline] [--label A1] [--out report.md]

DIR holds one answer per item: `<item_id>.json` or `<item_id>/answer.json` (schema in eval/densagent_packets.py ANSWER_SCHEMA); item_id -> key
comes from /tmp/densagent_private/truth/<split>.json (outside the packet tree). Truth never comes from a packet.

Definitions (fixed before any run, see the pre-registration):
  density truth   w / V_gt  (sheet weight over sheet volume), 'noise' items (w/V outside 0.2-1.6, MASS_BUDGET filter) are dropped from density / mass APE only
  agent density   bulk_density_g_ml.estimate, defined against the measured volume it was shown
  mass @GT vol    d x V_gt     mass @pipeline vol  d x V_carved (stored pipeline carved volume);  kcal = mass x kcal_per_100g / 100
  kcal/100 g APE  vs the FNDDS entry of the dataset's own code (so it measures retrieval, as in the earlier studies)
  comparators     (i) VLM name -> L1b lookup  (ii) oracle name -> L1b lookup  (iii) stored GPT answers (agentic_food, pick policy: kind overrides ignored)
                  (iv) per-category density floor: d_hat = mean(w/V) of the OTHER objects of the same category, with the true FNDDS kcal/100 g
An unusable agent answer falls back to the A0 value for that item and is counted (`n_fallback`).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

WT_ROOT = Path(__file__).resolve().parents[2]
DATA_ROOT = Path("/home/nate/Thesis")                 # gitignored data (results/metafood3d/e2e/gt)
WORK = Path("/tmp/densagent_private")
GPT_MODEL = "gpt-6.1-terra"                           # the TUNE pick of results/agentic_food/RESULTS.md
ND_LO, ND_HI = 0.2, 1.6


# ---------------------------------------------------------------------------------------------- context
def setup(level: str = "L1b"):
    """point the stored-run loaders at the gitignored data and set the matching level. Returns (fm, e1, N, M, dt)."""
    from eval import food_matching as fm
    from eval.user_hints import e1
    from foodscan import density_table as dt
    from foodscan import matching as M
    from foodscan import nutrition as N
    e1.E2E = DATA_ROOT / "results" / "metafood3d" / "e2e"
    e1.NAMES_DIR = WORK / "naming_v2" / "names" / "orbit"
    if not e1.NAMES_DIR.exists():
        raise SystemExit(f"stored VLM names missing: {e1.NAMES_DIR} (rsync from cluster results/metafood3d/e2e/runs/naming_v2/exp/q8/crop_vote/names, see docs/DENSITY_AGENT.md)")
    M.set_level(level)
    return fm, e1, N, M, dt


def ape(x, y):
    return 100 * abs(x / y - 1) if y else float("nan")


# ---------------------------------------------------------------------------------------------- comparators
def lookup_rows(recs, names: str, fm, e1, N, M, dt):
    """standard lookup: name -> L1b FNDDS entry + density row through the pipeline's kind rules. names 'vlm' | 'oracle'."""
    from eval.mass_budget import mass_for
    out = {}
    for r in recs:
        n = e1.eff(r["name_o"] if names == "oracle" else r["name_v"])
        true = str(int(r["fndds"])) if r["fndds"] else None
        kt = N.fndds_by_code(true)["kcal"] if true and N.fndds_by_code(true) else None
        codes = [] if n == "food" else [x["code"] for x in N.fndds_ranked(n, 5)]
        k_fm = N.fndds_by_code(codes[0])["kcal"] if codes else N.generic_per100g()["kcal"]
        per = (N.generic_per100g() if n == "food" else (N.local_per100g(n) or N.generic_per100g()))["kcal"]     # agentic_hybrid / E1 P0 convention (end-to-end kcal)
        mV, mC = (mass_for(n, v, r["fp"], r["hh"])["mass_g"] for v in (r["V"], r["carved"]))
        out[r["key"]] = dict(name=n, name_ok=float(e1.name_ok(r, n)), code_ok=float(bool(codes) and codes[0] == true) if true else float("nan"),
                             k100=k_fm, k100_ape=ape(k_fm, kt) if kt else float("nan"), d_ape=ape(mV, r["w"]), mass_ape_gt=ape(mV, r["w"]), mass_ape_pipe=ape(mC, r["w"]),
                             kcal_ape_gt=ape(mV * per / 100, r["kcal"]), kcal_ape_pipe=ape(mC * per / 100, r["kcal"]), dens=mV / r["V"], per=per)
    return out


def gpt_rows(split: str, recs, fm, e1, N, af, model: str = GPT_MODEL):
    """stored agentic_food answers (variant 2, medium, kind overrides ignored = the registered pick) priced at the GT and the pipeline volume."""
    rows = af.load_config(split, 2, model, "medium", None)
    out = {}
    for r in recs:
        x = rows[r["key"]]
        b = dict(cands=json.loads((af.RUNS / f"v2_{model}_{split}_medium_cands.json").read_text())[r["key"]]["cands"]) if x["ans"] else dict(cands=dict(fn=[], dn=[]))
        pc = af.price(r, b, x["ans"], r["carved"], 2, True)
        pv = af.price(r, b, x["ans"], r["V"], 2, True)
        out[r["key"]] = dict(name_ok=x["name_ok"], code_ok=x["top1"], k100=pc["kcal100"], k100_ape=x["kape"], d_ape=ape(pv["mass"], r["w"]), mass_ape_gt=ape(pv["mass"], r["w"]),
                             mass_ape_pipe=ape(pc["mass"], r["w"]), kcal_ape_gt=ape(pv["kcal"], r["kcal"]), kcal_ape_pipe=ape(pc["kcal"], r["kcal"]), used=pc["used"])
    return out


def floor_rows(pool, recs, N):
    """(iv) per-category density floor with the true FNDDS kcal/100 g: d_hat = mean(w/V) of the other objects of the category in `pool`."""
    by = {}
    for r in pool:
        by.setdefault(r["cat"].lower(), []).append((r["key"], r["w"] / r["V"]))
    out = {}
    for r in recs:
        others = [d for k, d in by.get(r["cat"].lower(), []) if k != r["key"]]
        if not others:
            continue
        dh = float(np.mean(others))
        true = N.fndds_by_code(int(r["fndds"])) if r["fndds"] else None
        k = true["kcal"] if true else float("nan")
        out[r["key"]] = dict(name_ok=1.0, code_ok=1.0, k100=k, k100_ape=0.0 if true else float("nan"), d_ape=ape(dh * r["V"], r["w"]), mass_ape_gt=ape(dh * r["V"], r["w"]),
                             mass_ape_pipe=ape(dh * r["carved"], r["w"]), kcal_ape_gt=ape(dh * r["V"] * k / 100, r["kcal"]) if true else float("nan"),
                             kcal_ape_pipe=ape(dh * r["carved"] * k / 100, r["kcal"]) if true else float("nan"), dens=dh)
    return out


# ---------------------------------------------------------------------------------------------- agent answers
def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def parse_answer(text: str) -> dict | None:
    """tolerant JSON load (fenced block or surrounding prose); None when no usable density / kcal per 100 g."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        a = json.loads(m.group(0))
    except Exception:                                                    # noqa: BLE001
        return None
    bd = a.get("bulk_density_g_ml")
    est = _num(bd.get("estimate")) if isinstance(bd, dict) else _num(bd)
    k = _num(a.get("kcal_per_100g"))
    if est is None or est <= 0 or k is None or k < 0:
        return None
    lo = _num(bd.get("low")) if isinstance(bd, dict) else None
    hi = _num(bd.get("high")) if isinstance(bd, dict) else None
    return dict(name=str(a.get("name", "")), code=a.get("fndds_code"), d=est, lo=lo, hi=hi, k100=k, unchanged=bool(a.get("table_row_unchanged")),
                mass=_num(a.get("mass_g")), kcal=_num(a.get("kcal")), conf=_num(a.get("confidence")), tools=a.get("sources_used"))


def load_answers(d: Path, truth: dict) -> dict:
    out = {}
    for iid, t in truth.items():
        for f in (d / f"{iid}.json", d / iid / "answer.json"):
            if f.exists():
                out[t["key"]] = parse_answer(f.read_text())
                break
    return out


def agent_rows(ans: dict, recs, base: dict, e1, N, volume: str):
    out = {}
    for r in recs:
        a = ans.get(r["key"])
        if a is None:
            out[r["key"]] = dict(base[r["key"]], fallback=True)
            continue
        true = str(int(r["fndds"])) if r["fndds"] else None
        kt = N.fndds_by_code(true)["kcal"] if true and N.fndds_by_code(true) else None
        code = str(int(a["code"])) if a["code"] not in (None, "") and str(a["code"]).strip().isdigit() else None
        dtrue = r["w"] / r["V"]
        mV, mC = a["d"] * r["V"], a["d"] * r["carved"]
        stated_m, stated_k = a["mass"], a["kcal"]
        v = r["V"] if volume == "gt" else r["carved"]
        cover = float(a["lo"] <= dtrue <= a["hi"]) if a["lo"] is not None and a["hi"] is not None else float("nan")
        out[r["key"]] = dict(name_ok=float(e1.name_ok(r, a["name"])), code_ok=float(code == true) if true else float("nan"), k100=a["k100"], k100_ape=ape(a["k100"], kt) if kt else float("nan"),
                             d_ape=ape(a["d"], dtrue), mass_ape_gt=ape(mV, r["w"]), mass_ape_pipe=ape(mC, r["w"]), kcal_ape_gt=ape(mV * a["k100"] / 100, r["kcal"]),
                             kcal_ape_pipe=ape(mC * a["k100"] / 100, r["kcal"]), dens=a["d"], cover=cover, width=(a["hi"] - a["lo"]) / a["d"] if cover == cover else float("nan"),
                             unchanged=float(a["unchanged"]), fallback=False,
                             stated_mass_ape=ape(stated_m, r["w"]) if stated_m else float("nan"), stated_kcal_ape=ape(stated_k, r["kcal"]) if stated_k else float("nan"),
                             arith_ok=float(abs(stated_m - a["d"] * v) <= 0.05 * a["d"] * v) if stated_m else float("nan"))
    return out


# ---------------------------------------------------------------------------------------------- statistics
def boot_ci(x, cats, stat=np.median, n=2000, seed=0):
    """category-cluster bootstrap CI of stat(x) (NaNs dropped)."""
    x, cats = np.asarray(x, float), np.asarray(cats)
    m = ~np.isnan(x)
    x, cats = x[m], cats[m]
    if not len(x):
        return float("nan"), float("nan"), float("nan")
    u = sorted(set(cats))
    idx = {c: np.where(cats == c)[0] for c in u}
    rng = np.random.default_rng(seed)
    d = [stat(x[np.concatenate([idx[c] for c in rng.choice(u, len(u))])]) for _ in range(n)]
    return float(stat(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired(a, b, cats, n=2000):
    """median(a) - median(b) over items where both are finite, with a category-cluster paired bootstrap CI."""
    from eval.food_matching import boot_diff
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = ~(np.isnan(a) | np.isnan(b))
    return boot_diff(a[m], b[m], np.asarray(cats)[m], np.median, n=n) + (int(m.sum()),)


METRICS = [("k100_ape", "kcal/100 g APE"), ("d_ape", "density APE (@GT vol)"), ("mass_ape_gt", "mass APE @GT vol"), ("mass_ape_pipe", "mass APE @pipeline vol"),
           ("kcal_ape_gt", "kcal APE @GT vol"), ("kcal_ape_pipe", "kcal APE @pipeline vol")]
NOISE_FREE = {"d_ape", "mass_ape_gt", "kcal_ape_gt"}      # w/V outside 0.2-1.6 means the sheet weight or volume is noise (MASS_BUDGET); GT-volume metrics drop those items, pipeline-volume and k100 metrics keep all (published convention)


def vec(rows: dict, recs, key: str, noise_free: bool):
    return [rows[r["key"]][key] if r["key"] in rows and not (noise_free and r["noise"]) else float("nan") for r in recs]


def table(arms: dict, recs, ref: str, n_boot: int):
    cats = [r["cat"].lower() for r in recs]
    L = ["| arm | " + " | ".join(f"{lab} med [95% CI]" for _, lab in METRICS) + " | name acc % | FNDDS code acc % |", "|---|" + "---|" * (len(METRICS) + 2)]
    for name, rows in arms.items():
        cells = []
        for k, _ in METRICS:
            v = vec(rows, recs, k, k in NOISE_FREE)
            med, lo, hi = boot_ci(v, cats, n=n_boot)
            cells.append(f"{med:.1f} [{lo:.1f}, {hi:.1f}] (n={int(np.sum(~np.isnan(v)))})")
        na = np.nanmean(vec(rows, recs, "name_ok", False)) * 100
        ca = np.nanmean(vec(rows, recs, "code_ok", False)) * 100
        L.append(f"| {name} | " + " | ".join(cells) + f" | {na:.1f} | {ca:.1f} |")
    L += ["", f"Paired difference of medians vs `{ref}` on the same items (negative = better than {ref}); category-cluster bootstrap [95% CI] (n pairs)", "",
          "| arm | " + " | ".join(lab for _, lab in METRICS) + " |", "|---|" + "---|" * len(METRICS)]
    for name, rows in arms.items():
        if name == ref:
            continue
        cells = []
        for k, _ in METRICS:
            d, lo, hi, n = paired(vec(rows, recs, k, k in NOISE_FREE), vec(arms[ref], recs, k, k in NOISE_FREE), cats, n_boot)
            cells.append(f"{d:+.1f} [{lo:+.1f}, {hi:+.1f}] ({n})")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    return L


def calibration(rows: dict, recs, nominal: float = 0.8):
    cv = np.array(vec(rows, recs, "cover", True))
    w = np.array(vec(rows, recs, "width", True))
    un = np.array(vec(rows, recs, "unchanged", False))
    ok = ~np.isnan(cv)
    L = [f"Range calibration (nominal {nominal:.0%}; noise-filtered items with a valid low/high): n={int(ok.sum())}, coverage {np.nanmean(cv):.1%}, median relative width (high-low)/estimate "
         f"{np.nanmedian(w):.2f}; 'use the table row unchanged' on {np.nanmean(un):.1%} of answers."]
    if ok.sum() >= 10:
        o = np.argsort(w[ok])
        for part, name in zip(np.array_split(o, 3), ("narrowest third", "middle third", "widest third")):
            L.append(f"  - {name}: coverage {cv[ok][part].mean():.1%} (median width {np.median(w[ok][part]):.2f})")
    return L


# ---------------------------------------------------------------------------------------------- published numbers
PUBLISHED = [   # (what, value, source file)  TEST, L1b
    ("kcal/100 g APE med, VLM names", 10.5, "results/food_matching/ADOPTED_L1B.md (TEST, L1b, VLM)"),
    ("kcal/100 g APE med, oracle names", 2.4, "results/food_matching/ADOPTED_L1B.md (TEST, L1b, oracle)"),
    ("density APE med, VLM names", 15.3, "results/food_matching/ADOPTED_L1B.md (TEST, L1b, VLM)"),
    ("density APE med, oracle names", 12.9, "results/food_matching/ADOPTED_L1B.md (TEST, L1b, oracle)"),
    ("mass APE med @stored volume, VLM names", 19.6, "results/food_matching/lookup_test_l1b.md downstream table (151 objects)"),
    ("kcal APE med @stored volume, VLM names", 27.1, "results/food_matching/lookup_test_l1b.md downstream table; results/agentic_food/RESULTS.md P0"),
    ("GPT v2 terra kcal/100 g APE med", 5.1, "results/agentic_food/RESULTS.md TEST table"),
    ("GPT v2 terra (overrides ignored) mass APE med @stored volume", 21.7, "results/agentic_food/RESULTS.md TEST table"),
    ("GPT v2 terra (overrides ignored) kcal APE med @stored volume", 31.7, "results/agentic_food/RESULTS.md TEST table"),
    ("GPT v2 terra (overrides ignored) density APE med @V", 19.9, "results/agentic_food/RESULTS.md TEST table"),
    ("per-category density floor, held-out 147 (MASS_BUDGET split), median", 9.8, "results/error_budget/MASS_BUDGET.md section 2a (mean 27.3)"),
]


def med(rows, recs, k, nf):
    v = np.array(vec(rows, recs, k, nf))
    return float(np.nanmedian(v))


def validate(n_boot: int):
    fm, e1, N, M, dt = setup("L1b")
    from eval import agentic_food as af
    recs = fm.records("test")
    got = {}
    A0 = lookup_rows(recs, "vlm", fm, e1, N, M, dt)
    OR = lookup_rows(recs, "oracle", fm, e1, N, M, dt)
    G = gpt_rows("test", recs, fm, e1, N, af)
    allrecs = fm.records("all")
    pool = [r for r in allrecs]
    F = floor_rows(pool, recs, N)
    got["kcal/100 g APE med, VLM names"] = med(A0, recs, "k100_ape", False)
    got["kcal/100 g APE med, oracle names"] = med(OR, recs, "k100_ape", False)
    got["density APE med, VLM names"] = med(A0, recs, "d_ape", True)
    got["density APE med, oracle names"] = med(OR, recs, "d_ape", True)
    got["mass APE med @stored volume, VLM names"] = med(A0, recs, "mass_ape_pipe", False)
    got["kcal APE med @stored volume, VLM names"] = med(A0, recs, "kcal_ape_pipe", False)
    got["GPT v2 terra kcal/100 g APE med"] = med(G, recs, "k100_ape", False)
    got["GPT v2 terra (overrides ignored) mass APE med @stored volume"] = med(G, recs, "mass_ape_pipe", False)
    got["GPT v2 terra (overrides ignored) kcal APE med @stored volume"] = med(G, recs, "kcal_ape_pipe", False)
    got["GPT v2 terra (overrides ignored) density APE med @V"] = med(G, recs, "d_ape", True)
    # floor on the MASS_BUDGET held-out half (147 non-bowl, not the TEST split)
    import csv
    held = {x["key"] for x in csv.DictReader(open(WT_ROOT / "results/error_budget/mass/rows_before.csv")) if x["split"] == "held" and x["bowl"] == "0"}
    hrecs = [r for r in allrecs if r["key"] in held]
    Fh = floor_rows(allrecs, hrecs, N)
    got["per-category density floor, held-out 147 (MASS_BUDGET split), median"] = med(Fh, hrecs, "d_ape", False)
    L = ["| quantity (TEST, 151 objects unless stated) | published | reproduced | match (|diff| <= 0.1) | source |", "|---|---|---|---|---|"]
    for what, pub, src in PUBLISHED:
        g = got[what]
        L.append(f"| {what} | {pub} | {g:.1f} | {'yes' if abs(g - pub) <= 0.1 else 'NO'} | {src} |")
    L += ["", f"Floor on held-out 147: n={len(hrecs)} (results/error_budget/mass/rows_before.csv split=held, non-bowl; this is NOT the TEST split); mean APE {np.nanmean(vec(Fh, hrecs, 'd_ape', False)):.1f} (published 27.3).",
          f"Floor on TEST (leave-one-out within category, pool = all 290): density APE med {med(F, recs, 'd_ape', True):.1f}, kcal APE med @GT vol {med(F, recs, 'kcal_ape_gt', True):.1f}."]
    return L, dict(A0=A0, OR=OR, G=G, F=F), recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--split", default="test", choices=["tune", "test"])
    ap.add_argument("--answers", type=Path)
    ap.add_argument("--truth", type=Path, default=WORK / "truth")
    ap.add_argument("--volume", default="gt", choices=["gt", "pipeline"], help="volume condition the agent was run under (selects which stated mass/kcal are checked)")
    ap.add_argument("--label", default="agent")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.validate:
        L, _, _ = validate(a.boot)
        print("\n".join(L))
        return
    if not a.answers:
        ap.error("--answers DIR or --validate")
    fm, e1, N, M, dt = setup("L1b")
    from eval import agentic_food as af
    truth = json.loads((a.truth / f"{a.split}.json").read_text())
    keys = {t["key"] for t in truth.values()}
    recs = [r for r in fm.records(a.split) if r["key"] in keys]
    arms = {"A0 VLM name -> L1b lookup": lookup_rows(recs, "vlm", fm, e1, N, M, dt), "oracle name -> L1b lookup": lookup_rows(recs, "oracle", fm, e1, N, M, dt),
            "stored GPT v2 (pick policy)": gpt_rows(a.split, recs, fm, e1, N, af), "per-category density floor (oracle code)": floor_rows(fm.records("all"), recs, N)}
    ans = load_answers(a.answers, truth)
    base = arms["A0 VLM name -> L1b lookup"]
    arms[a.label] = agent_rows(ans, recs, base, e1, N, a.volume)
    L = [f"# Density-agent scoring: {a.label}, split {a.split}, n={len(recs)} items, {sum(1 for r in recs if arms[a.label][r['key']].get('fallback'))} fell back to A0 (no/invalid answer)", ""]
    L += table(arms, recs, "A0 VLM name -> L1b lookup", a.boot)
    L += [""] + calibration(arms[a.label], recs)
    ag = arms[a.label]
    stated = [ag[r["key"]] for r in recs if not ag[r["key"]].get("fallback")]
    if stated:
        L.append(f"Stated-vs-derived check: stated mass_g within 5 % of density x volume on {np.nanmean([s['arith_ok'] for s in stated]):.1%} of answers; "
                 f"median APE of the agent's own stated mass {np.nanmedian([s['stated_mass_ape'] for s in stated]):.1f}, own stated kcal {np.nanmedian([s['stated_kcal_ape'] for s in stated]):.1f} "
                 f"(the table above uses density x volume x kcal/100 g, not the stated mass/kcal).")
    print("\n".join(L))
    if a.out:
        a.out.write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
