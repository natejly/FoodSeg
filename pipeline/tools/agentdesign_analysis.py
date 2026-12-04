#!/usr/bin/env python3
"""agentdesign_analysis: development-row analyses behind docs/AGENT_SYSTEM_DESIGN.md (track MAIN/agentdesign).  A NEW file; it reads saved rows only.

Nothing here calls a model, an API or the cluster.  Inputs (all in the repository):
  results/frozen/dev/{items,rows_scenes}.csv       FROZEN-1 development dry run: 21 plate scenes, 66 scored items, 9 arms (docs/FROZEN_CONFIG.md 8.2)
  results/corrfit/dev_items.csv                    scene item -> MetaFood3D asset id
  results/error_budget/mass/rows_after.csv         MetaFood3D objects: true weight w, sheet volume V, kcal (docs/ MASS_BUDGET.md); joined to the scene items by asset
  results/error_budget/mass/heldout_keys.txt       held-out half of the objects
  results/name3d/dev/raw_retrieval_embed_dev.tar.gz   SigLIP 2 shortlists of the GT instances (docs/NAME_3D.md)
  results/lowring/dev/items.csv                    per-item volume rows of the low-ring study (docs/LOW_RING.md): arm x sensing level
  data/density, data/fndds                         the reference tables (pipeline/tools/food_ref.py reads them)
  (optional) results/frozen/val/kcal_inputs.csv    the 95-scene validation table of track MAIN/valdev, if it exists (ladder --kcal-inputs)

Join of the scene items to their true weights.  A scene item's asset ('metafood3d_Apple_apple_2') equals 'metafood3d_' + key.replace('__','_') of a mass row; the generator's serving scale is
s^3 = true volume / sheet volume; true mass = w s^3, true density = w / V, true kcal per gram = kcal_gt / w.  Check: true_kcal of the dev rows equals kcal_gt s^3 within 0.02 % for all 66 items.

Definitions follow eval.kcal_e2e_plated: signed = 100 (pred - true) / true, APE = |signed|; swaps V (true volume), D (true density), K (true kcal per gram) act as m = v rho, k = m c.
Statistics: scene-clustered percentile bootstrap (B = 10000, seed 0; plates are the clusters for per-plate quantities; items are resampled by their scene for per-item quantities).

    python3 pipeline/tools/agentdesign_analysis.py all --out results/agentdesign
    python3 pipeline/tools/agentdesign_analysis.py ladder --out results/agentdesign [--kcal-inputs results/frozen/val/kcal_inputs.csv]
    python3 pipeline/tools/agentdesign_analysis.py names|density|volume --out results/agentdesign
    python3 pipeline/tools/agentdesign_analysis.py selftest
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import statistics
import sys
import tarfile
from itertools import product
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))

B_BOOT = 10000
SEED = 0


# ------------------------------------------------------------------------------------------------------------------------------ small helpers
def read_csv(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def fnum(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def pct(x: float) -> str:
    return f"{x:.1f}"


def ci_str(m, lo, hi, nd=1) -> str:
    return f"{m:.{nd}f} [{lo:.{nd}f}, {hi:.{nd}f}]"


class Boot:
    """Cluster bootstrap with a fixed index matrix so that paired differences use the same resamples."""

    def __init__(self, n_clusters: int, B: int = B_BOOT, seed: int = SEED):
        rng = np.random.default_rng(seed)
        self.idx = rng.integers(0, n_clusters, size=(B, n_clusters))
        self.n = n_clusters

    def stat(self, per_cluster_values: list[np.ndarray], fn=np.median):
        """per_cluster_values[c] = array of the values of cluster c.  Returns (point, lo, hi) of fn over the pooled values."""
        point = float(fn(np.concatenate(per_cluster_values))) if per_cluster_values else float("nan")
        vals = np.empty(len(self.idx))
        for b, row in enumerate(self.idx):
            vals[b] = fn(np.concatenate([per_cluster_values[c] for c in row]))
        return point, float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

    def diff(self, a: list[np.ndarray], b: list[np.ndarray], fn=np.median):
        """paired difference fn(a) - fn(b) over the same clusters"""
        point = float(fn(np.concatenate(a)) - fn(np.concatenate(b)))
        vals = np.empty(len(self.idx))
        for k, row in enumerate(self.idx):
            vals[k] = fn(np.concatenate([a[c] for c in row])) - fn(np.concatenate([b[c] for c in row]))
        return point, float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def md_table(header: list[str], rows: list[list], align: str | None = None) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(["---"] * len(header)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    return float(np.mean([(p > q) + 0.5 * (p == q) for p, q in product(pos, neg)]))


# ------------------------------------------------------------------------------------------------------------------------------ the 21-scene development table
def load_dev21() -> dict:
    """Canonical per-item records of the 21-scene FROZEN-1 development table, joined to the true weights (see the module docstring)."""
    items = read_csv(ROOT / "results/frozen/dev/items.csv")
    scenes = read_csv(ROOT / "results/frozen/dev/rows_scenes.csv")
    corr = {(r["scene"], r["item_id"]): r for r in read_csv(ROOT / "results/corrfit/dev_items.csv")}
    mass = {"metafood3d_" + r["key"].replace("__", "_"): r for r in read_csv(ROOT / "results/error_budget/mass/rows_after.csv")}
    scn = {(r["arm"], r["scene"]): r for r in scenes}
    out_items: dict[str, dict[tuple, dict]] = collections.defaultdict(dict)
    for r in items:
        c = corr[(r["scene"], r["gid"])]
        m = mass[c["asset"]]
        w, vs = float(m["w"]), float(m["V"])
        s3 = float(r["V_g"]) / vs
        rec = dict(arm=r["arm"], scene=r["scene"], gid=r["gid"], true_name=r["true_name"], pred_name=r["pred_name"], exact=r["exact"] == "1", price=r["price"] == "1",
                   V_true=float(r["V_g"]), V_hat=float(r["V_hat"]), kcal_true=float(r["true_kcal"]), kcal_pred=float(r["pred_kcal"]), convex=r["convex"] == "True",
                   asset=c["asset"], cat=m["cat"], w=w, V_sheet=vs, s3=s3, m_true=w * s3, rho_true=w / vs, c_true=float(m["kcal_gt"]) / w,
                   kcal_gt_obj=float(m["kcal_gt"]), obj_key=m["key"])
        out_items[r["arm"]][(r["scene"], r["gid"])] = rec
    scene_ids = sorted({r["scene"] for r in scenes})
    extras: dict[tuple, float] = {}
    for arm in out_items:
        for s in scene_ids:
            rows = [x for (sc, g), x in out_items[arm].items() if sc == s]
            true_tot = sum(x["kcal_true"] for x in rows)
            pred_tot = true_tot * (1 + float(scn[(arm, s)]["tot_k_sgn"]) / 100.0)
            extras[(arm, s)] = pred_tot - sum(x["kcal_pred"] for x in rows)
    return dict(items=out_items, scenes=scene_ids, extras=extras, scene_rows=scn)


def plate_signed(d: dict, arm: str, kcal_fn=None) -> np.ndarray:
    """per-plate signed kcal error (%) of arm `arm`; kcal_fn(item) gives the (swapped) kcal of each matched item; extras (predicted items that match no GT item) stay as predicted"""
    out = []
    for s in d["scenes"]:
        rows = [x for (sc, g), x in d["items"][arm].items() if sc == s]
        true_tot = sum(x["kcal_true"] for x in rows)
        tot = sum((kcal_fn(x) if kcal_fn else x["kcal_pred"]) for x in rows) + d["extras"][(arm, s)]
        out.append(100.0 * (tot - true_tot) / true_tot)
    return np.array(out)


def plate_stats(sg: np.ndarray, boot: Boot) -> dict:
    """per-plate APE median [CI], signed median [CI], mean APE, p90 APE"""
    ape = np.abs(sg)
    a = boot.stat([np.array([v]) for v in ape])
    s = boot.stat([np.array([v]) for v in sg])
    return dict(ape=a, signed=s, mean_ape=float(ape.mean()), p90=float(np.percentile(ape, 90)), n=len(sg))


def loo_global_factor_ape(sg: np.ndarray) -> float:
    """median APE after removing, from each plate, the global bias estimated on the OTHER plates (median signed error of the others): a rule with one fitted number"""
    out = []
    for i in range(len(sg)):
        b = np.median(np.delete(sg, i)) / 100.0
        out.append(abs((1 + sg[i] / 100.0) / (1 + b) - 1) * 100.0)
    return float(np.median(out))


def ladder(d: dict, boot: Boot) -> dict:
    A = d["items"]
    res = {}
    ratio = lambda x: x["V_true"] / x["V_hat"]
    res["FROZEN1 (as built, T2)"] = plate_signed(d, "FROZEN1")
    res["+ oracle names and counts (ORN_T2: same masks, A1 assignment)"] = plate_signed(d, "ORN_T2")
    res["+ true volume (V swap on ORN_T2)"] = plate_signed(d, "ORN_T2", lambda x: x["kcal_pred"] * ratio(x))
    res["+ true kcal per mL = density x kcal/g (E swap): matched items exact, extras left"] = plate_signed(d, "ORN_T2", lambda x: x["kcal_true"])
    singles = {
        "single: oracle names only (= ORN_T2)": res["+ oracle names and counts (ORN_T2: same masks, A1 assignment)"],
        "single: true volume only (V swap on FROZEN1)": plate_signed(d, "FROZEN1", lambda x: x["kcal_pred"] * ratio(x)),
        "single: true kcal per mL only (E swap on FROZEN1, predicted volume kept)": plate_signed(d, "FROZEN1", lambda x: x["V_hat"] * x["kcal_true"] / x["V_true"]),
    }
    after_names = {
        "oracle names, then true volume only": plate_signed(d, "ORN_T2", lambda x: x["kcal_pred"] * ratio(x)),
        "oracle names, then true kcal per mL only (volume error left)": plate_signed(d, "ORN_T2", lambda x: x["V_hat"] * x["kcal_true"] / x["V_true"]),
    }
    other = {
        "BASE (shipped chain, stock capture)": plate_signed(d, "BASE"),
        "CAP (shipped chain, T2 capture)": plate_signed(d, "CAP"),
        "NAM8 (T2, shipped 8B namer inside the frozen chain)": plate_signed(d, "NAM8"),
        "GTM_T2 (GT masks and GT names, masks-first stage order)": plate_signed(d, "GTM_T2"),
    }
    return dict(cumulative=res, singles=singles, after_names=after_names, other=other)


def stage_table(block: dict[str, np.ndarray], boot: Boot) -> tuple[list[list], dict]:
    rows, js = [], {}
    for name, sg in block.items():
        st = plate_stats(sg, boot)
        mean_s, sd_s = float(sg.mean()), float(sg.std(ddof=1)) if len(sg) > 1 else 0.0
        bias_share = mean_s ** 2 / (mean_s ** 2 + sd_s ** 2) if (mean_s ** 2 + sd_s ** 2) > 0 else 0.0
        rows.append([name, ci_str(*st["ape"]), ci_str(*st["signed"]), pct(st["mean_ape"]), pct(st["p90"]), pct(loo_global_factor_ape(sg)), f"{mean_s:+.1f} / {sd_s:.1f} / {100 * bias_share:.0f}"])
        js[name] = dict(ape_median=st["ape"], signed_median=st["signed"], mean_ape=st["mean_ape"], p90=st["p90"], ape_after_loo_global_factor=loo_global_factor_ape(sg), n_plates=st["n"],
                        signed_mean=mean_s, signed_sd=sd_s, bias_share_of_mean_square=bias_share)
    return rows, js


def _level_names():
    from foodscan import matching
    matching.set_level("L1b")


def mass_ladder(d: dict, boot: Boot) -> dict:
    """Item-level mass (and density, kcal per gram) at the names of an arm.  Needs the kcal per gram the pipeline used: re-derived from the table row of the name (L1b, as foodscan.main._price does);
    items whose name has no table row (priced by the LLM ingredient fallback, cache not in the repository) are left out."""
    _level_names()
    from foodscan.nutrition import local_per100g
    out = {}
    for arm in ("FROZEN1", "ORN_T2", "GTM_T2"):
        recs = []
        for key, x in d["items"][arm].items():
            per = local_per100g(x["pred_name"])
            if per is None:
                continue
            c_hat = per["kcal"] / 100.0
            m_hat = x["kcal_pred"] / c_hat
            recs.append(dict(x, c_hat=c_hat, m_hat=m_hat, rho_hat=m_hat / x["V_hat"]))
        out[arm] = recs
    return out


def mass_tables(rec_by_arm: dict, scenes: list[str], boot: Boot) -> tuple[str, dict]:
    def per_scene(recs, fn):
        by = collections.defaultdict(list)
        for r in recs:
            by[r["scene"]].append(fn(r))
        return [np.array(by.get(s, []), dtype=float) for s in scenes]

    rows, js = [], {}
    defs = [
        ("mass as built: m_hat vs true mass", lambda r: 100 * (r["m_hat"] / r["m_true"] - 1)),
        ("volume error alone (V_hat vs V_true)", lambda r: 100 * (r["V_hat"] / r["V_true"] - 1)),
        ("density error alone (rho_hat = m_hat / V_hat vs rho_true)", lambda r: 100 * (r["rho_hat"] / r["rho_true"] - 1)),
        ("kcal per gram error alone (c_hat vs c_true)", lambda r: 100 * (r["c_hat"] / r["c_true"] - 1)),
    ]
    for arm in ("ORN_T2", "FROZEN1"):
        for name, fn in defs:
            vals = per_scene(rec_by_arm[arm], fn)
            a = boot.stat([np.abs(v) for v in vals])
            s = boot.stat(vals)
            rows.append([arm, name, len(np.concatenate(vals)), ci_str(*a), ci_str(*s)])
            js[f"{arm}|{name}"] = dict(n=int(len(np.concatenate(vals))), ape_median=a, signed_median=s)
    # between-name and within-name share of the log density error at oracle names (ANOVA of ln(rho_hat / rho_true) over true names)
    recs = rec_by_arm["ORN_T2"]
    ln = np.array([np.log(r["rho_hat"] / r["rho_true"]) for r in recs])
    names = [r["true_name"] for r in recs]
    grand = ln.mean()
    ss_tot = float(((ln - grand) ** 2).sum())
    ss_within = 0.0
    for n in set(names):
        v = ln[[i for i, nn in enumerate(names) if nn == n]]
        ss_within += float(((v - v.mean()) ** 2).sum())
    js["anova_density_oracle_names"] = dict(between_share=1 - ss_within / ss_tot, within_share=ss_within / ss_tot, n_items=len(ln), n_names=len(set(names)),
                                            note="in-sample, small groups: the between share is inflated by the group means being fitted on 1-5 items")
    # wrong-name cost split into density and kcal/g channels (FROZEN1 items with a table row, price-level wrong vs right)
    chan = {}
    for lab, sel in (("name right (price level)", lambda r: r["price"]), ("name wrong (price level)", lambda r: not r["price"])):
        sub = [r for r in rec_by_arm["FROZEN1"] if sel(r)]
        if not sub:
            continue
        chan[lab] = dict(n=len(sub),
                         mass_ape_median=float(np.median([abs(r["m_hat"] / r["m_true"] - 1) * 100 for r in sub])),
                         density_ape_median=float(np.median([abs(r["rho_hat"] / r["rho_true"] - 1) * 100 for r in sub])),
                         kcal_per_g_ape_median=float(np.median([abs(r["c_hat"] / r["c_true"] - 1) * 100 for r in sub])))
    js["wrong_name_channels_FROZEN1"] = chan
    md = md_table(["arm", "quantity", "N items", "median APE % [CI]", "median signed % [CI]"], rows)
    return md, js


# ------------------------------------------------------------------------------------------------------------------------------ the larger table (if it exists)
def load_kcal_inputs(path: Path) -> dict:
    """Adapter for results/frozen/val/kcal_inputs.csv (eval.valdev_kcal.ITEM_COLS) into the canonical per-item records of load_dev21.  Not exercised on real data when this file was written
    (the table did not exist yet); `selftest` runs it on the 21-scene rows written in that format."""
    rows = read_csv(path)
    items: dict[str, dict[tuple, dict]] = collections.defaultdict(dict)
    extras: dict[tuple, float] = {}
    scenes = set()
    for r in rows:
        if r.get("role", "scored") not in ("scored", "", "row"):
            continue
        if r.get("found", "1") not in ("1", "True", "true"):
            continue
        cap = r.get("cap", "")
        arm = r["arm"] + (("_" + cap) if cap and not r["arm"].endswith(("_T0", "_T2")) else "")
        mt, vt = fnum(r["true_mass_g"]), fnum(r["true_volume_ml"])
        rec = dict(arm=arm, scene=r["scene"], gid=r["gid"], true_name=r["true_name"], pred_name=r["pred_name"], exact=r["exact"] in ("1", "True"), price=r["price"] in ("1", "True"),
                   V_true=vt, V_hat=fnum(r["pred_volume_ml"]), kcal_true=fnum(r["true_kcal"]), kcal_pred=fnum(r["pred_kcal"]), convex=None, asset=r.get("true_asset"), cat=r.get("true_category"),
                   w=None, V_sheet=None, s3=None, m_true=mt, rho_true=fnum(r["true_density_g_ml"]), c_true=fnum(r["true_kcal_per_g"]),
                   c_hat=fnum(r.get("kcal_per_g_used")), m_hat=fnum(r.get("pred_mass_g")), rho_hat=(fnum(r.get("pred_mass_g")) / fnum(r["pred_volume_ml"]) if fnum(r.get("pred_mass_g")) and fnum(r["pred_volume_ml"]) else None))
        items[arm][(r["scene"], r["gid"])] = rec
        scenes.add(r["scene"])
    return dict(items=items, scenes=sorted(scenes), extras=extras, scene_rows=None, source=str(path))


def ladder16(d: dict, boot_cls=None) -> tuple[str, dict]:
    """Four-way swap ladder (volume V, density D, kcal per gram K) from the true-name state on the plates whose items all have a table row (so that the kcal per gram the pipeline used can be re-derived).
    Convention of eval.kcal_e2e_plated: v = reported volume, rho = effective density m / v, c = kcal per gram, m = v rho, k = m c.  Swaps replace one factor by its true value."""
    _level_names()
    from foodscan.nutrition import local_per100g
    ORN = d["items"]["ORN_T2"]
    c_hat = {}
    for key_, x in ORN.items():
        per = local_per100g(x["pred_name"])
        c_hat[key_] = per["kcal"] / 100.0 if per else None
    plates = [s_ for s_ in d["scenes"] if all(c_hat[k] is not None for k in ORN if k[0] == s_)]
    d16 = dict(d, scenes=plates)
    boot = Boot(len(plates))

    def fac(x):
        c = c_hat[(x["scene"], x["gid"])]
        m_hat = x["kcal_pred"] / c
        return dict(v=x["V_hat"], rho=m_hat / x["V_hat"], c=c, vt=x["V_true"], rhot=x["rho_true"], ct=x["c_true"])

    def swap(use_v, use_d, use_k):
        def fn(x):
            f = fac(x)
            v = f["vt"] if use_v else f["v"]
            rho = f["rhot"] if use_d else f["rho"]
            c = f["ct"] if use_k else f["c"]
            return v * rho * c
        return fn

    rows_def = [("true names (reference)", (0, 0, 0)), ("+ true volume", (1, 0, 0)), ("+ true volume, true density", (1, 1, 0)), ("+ true volume, density and kcal per gram", (1, 1, 1)),
                ("all true except volume", (0, 1, 1)), ("all true except density", (1, 0, 1)), ("all true except kcal per gram", (1, 1, 0))]
    rows, js = [], {}
    for lab, (a, b, c) in rows_def:
        sg = plate_signed(d16, "ORN_T2", swap(a, b, c))
        st = plate_stats(sg, boot)
        rows.append([lab, ci_str(*st["ape"]), ci_str(*st["signed"]), pct(st["mean_ape"])])
        js[lab] = dict(ape=st["ape"], signed=st["signed"], mean_ape=st["mean_ape"], n_plates=len(sg))
    md = md_table(["state (true names; N = %d plates whose items all have a table row)" % len(plates), "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %"], rows)
    return md, dict(results=js, plates=plates)


# ------------------------------------------------------------------------------------------------------------------------------ ladder report
def cmd_ladder(out: Path, kcal_inputs: Path | None = None) -> dict:
    d = load_dev21()
    boot = Boot(len(d["scenes"]))
    L = ladder(d, boot)
    js: dict = {"N_plates": len(d["scenes"]), "N_items": len(d["items"]["FROZEN1"])}
    md = ["# Per-plate calorie ladder, 21 development plate scenes (66 scored items), frozen chain FROZEN-1 (T2 capture)\n",
          "Truth: MetaFood3D sheet (circular with the FNDDS table, docs/KCAL_E2E_BASELINE.md). Per-plate = one value per scene; scene-clustered percentile bootstrap, B = 10000, seed 0. "
          "Signed = 100 (pred - true) / true. Last column: median APE after removing the global bias estimated on the other 20 plates (leave-one-plate-out), i.e. what one fitted multiplicative rule would leave.\n"]
    hdr = ["rung", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "p90 APE %", "APE after LOO global factor %", "signed: mean / SD / bias share of the mean square %"]
    for title, key in (("Cumulative ladder", "cumulative"), ("Single swaps from FROZEN1", "singles"), ("From the oracle-names state, one stage left in", "after_names"), ("Other arms, same plates", "other")):
        rows, j = stage_table(L[key], boot)
        md += [f"## {title}\n", md_table(hdr, rows), ""]
        js[key] = j
    # naming: set versus assignment
    from eval import cropname_core as CC
    nm = {}
    for arm in ("FROZEN1", "NAM8", "BASE", "SEG"):
        rr = list(d["items"][arm].values())
        by = collections.defaultdict(list)
        for r in rr:
            by[r["scene"]].append(r)
        n = len(rr)
        ex = sum(r["exact"] for r in rr)
        inter = inter_price = 0
        for s, its in by.items():
            P = collections.Counter(CC.norm_name(r["pred_name"]) for r in its)
            T = collections.Counter(CC.norm_name(r["true_name"]) for r in its)
            inter += sum((P & T).values())
            trues = [r["true_name"] for r in its]
            used = [False] * len(trues)
            for r in its:
                for j2, t in enumerate(trues):
                    if not used[j2] and CC.match_level(r["pred_name"], t)["price"]:
                        used[j2] = True
                        inter_price += 1
                        break
        nm[arm] = dict(items=n, exact=ex, price=sum(r["price"] for r in rr), true_name_in_plate_set_exact=inter, assignment_errors_exact=inter - ex, name_set_misses_exact=n - inter,
                       true_name_in_plate_set_price=inter_price, assignment_errors_price=inter_price - sum(r["price"] for r in rr), name_set_misses_price=n - inter_price)
    js["naming_set_vs_assignment"] = nm
    md += ["## Name-set misses versus name-to-item assignment errors (items, 21 plates)\n",
           md_table(["arm", "items", "exact right", "price right", "exact: true name absent from the plate's name set", "exact: present but on the wrong item", "price: absent", "price: wrong item"],
                    [[a, v["items"], v["exact"], v["price"], v["name_set_misses_exact"], v["assignment_errors_exact"], v["name_set_misses_price"], v["assignment_errors_price"]] for a, v in nm.items()]), ""]
    # cost of a wrong name
    f1, orn = d["items"]["FROZEN1"], d["items"]["ORN_T2"]
    ape = lambda x: abs(x["kcal_pred"] / x["kcal_true"] - 1) * 100
    wrong = [(k, x) for k, x in f1.items() if not x["price"]]
    right = [(k, x) for k, x in f1.items() if x["price"]]
    js["wrong_name_cost"] = dict(n_wrong=len(wrong), n_right=len(right),
                                 item_kcal_ape_median_wrong=float(np.median([ape(x) for _, x in wrong])), item_kcal_ape_median_right=float(np.median([ape(x) for _, x in right])),
                                 extra_ape_vs_oracle_name_median_wrong=float(np.median([ape(x) - ape(orn[k]) for k, x in wrong])), extra_ape_vs_oracle_name_mean_wrong=float(np.mean([ape(x) - ape(orn[k]) for k, x in wrong])),
                                 extra_ape_vs_oracle_name_median_right=float(np.median([ape(x) - ape(orn[k]) for k, x in right])),
                                 wrong_by_true_name=dict(collections.Counter(x["true_name"] for _, x in wrong)))
    md += ["## Item-level cost of a wrong name (FROZEN1 vs ORN_T2, same instances)\n",
           f"{len(wrong)} of {len(f1)} items carry a name that is not price-equivalent to the truth; their item kcal APE has median {js['wrong_name_cost']['item_kcal_ape_median_wrong']:.1f} % against "
           f"{js['wrong_name_cost']['item_kcal_ape_median_right']:.1f} % for the others, and is {js['wrong_name_cost']['extra_ape_vs_oracle_name_median_wrong']:.1f} points (median; mean "
           f"{js['wrong_name_cost']['extra_ape_vs_oracle_name_mean_wrong']:.1f}) above the oracle-name run on the same instance; items with a right name cost "
           f"{js['wrong_name_cost']['extra_ape_vs_oracle_name_median_right']:.1f} points. True names of the wrong items: {js['wrong_name_cost']['wrong_by_true_name']}.\n"]
    md16, js16 = ladder16(d)
    js["ladder_true_names_complete_plates"] = js16
    md += ["## Volume, density and kcal per gram from the true-name state (plates whose items all have a table row; the others are priced by the LLM fallback)\n", md16, ""]
    # mass
    rec = mass_ladder(d, boot)
    mmd, mjs = mass_tables(rec, d["scenes"], boot)
    md += ["## Mass, density and kcal per gram, items whose name has a table row (re-derived kcal per gram; see the module docstring)\n",
           f"N items: ORN_T2 {len(rec['ORN_T2'])} of 66, FROZEN1 {len(rec['FROZEN1'])} of 66 (the others are priced by the LLM ingredient fallback, whose cache is not in the repository). Per-item, scene-clustered CI.\n", mmd, "",
           f"Between-name share of the variance of ln(rho_hat / rho_true) at oracle names: {mjs['anova_density_oracle_names']['between_share']:.2f} "
           f"(in-sample, {mjs['anova_density_oracle_names']['n_items']} items in {mjs['anova_density_oracle_names']['n_names']} names; inflated by small groups; MASS_BUDGET s.2a: 0.62 on 290 MetaFood3D objects).\n",
           f"Wrong-name channels (FROZEN1, median APE %): {json.dumps(mjs['wrong_name_channels_FROZEN1'])}\n"]
    js["mass"] = mjs
    # per-plate mass over the scored rows (extras have no mass in these rows), items with a table row only
    pm = {}
    for arm in ("ORN_T2", "FROZEN1"):
        recs = rec[arm]
        by = collections.defaultdict(list)
        for r in recs:
            by[r["scene"]].append(r)
        full = [s for s in d["scenes"] if len(by.get(s, [])) == sum(1 for (sc, g) in d["items"][arm] if sc == s)]
        sg = np.array([100 * (sum(r["m_hat"] for r in by[s]) / sum(r["m_true"] for r in by[s]) - 1) for s in full])
        bt = Boot(len(sg))
        pm[arm] = dict(n_plates=len(sg), ape=bt.stat([np.array([abs(v)]) for v in sg]), signed=bt.stat([np.array([v]) for v in sg]))
    js["per_plate_mass_scored_rows_complete_plates"] = pm
    md += ["## Per-plate mass over the scored rows (plates whose items all have a table row)\n",
           md_table(["arm", "plates", "per-plate mass APE median % [CI]", "signed median % [CI]"], [[a, v["n_plates"], ci_str(*v["ape"]), ci_str(*v["signed"])] for a, v in pm.items()]), ""]
    # width of the interval a new test set of N plates would give for a paired difference of per-plate APE (the spread is that of FROZEN1 minus oracle names on these 21 plates:
    # the largest change an agent can make, so the width is conservative)
    diff = np.abs(plate_signed(d, "FROZEN1")) - np.abs(plate_signed(d, "ORN_T2"))
    sd = float(diff.std(ddof=1))
    pw = {str(n): 1.96 * sd / np.sqrt(n) for n in (21, 50, 100, 150, 200)}
    js["power_paired_mean_ape"] = dict(sd_paired=sd, halfwidth_by_n=pw, n_for_80pct_power={str(dl): int(np.ceil(((1.96 + 0.84) * sd / dl) ** 2)) for dl in (3, 5, 8)})
    md += ["## Width of a paired comparison on a new test set (normal approximation)\n",
           f"SD of the paired per-plate APE difference FROZEN1 minus oracle names on these 21 plates: {sd:.1f} points. Half-width of the 95 % interval of a mean paired difference: "
           + ", ".join(f"N = {n}: {v:.1f}" for n, v in pw.items()) + ". Plates needed for 80 % power (two-sided 5 %) at a true gain of 3 / 5 / 8 points: "
           + " / ".join(str(js["power_paired_mean_ape"]["n_for_80pct_power"][str(dl)]) for dl in (3, 5, 8)) + ".\n"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "ladder_dev21.md").write_text("\n".join(md) + "\n")
    (out / "ladder_dev21.json").write_text(json.dumps(js, indent=1, default=float))
    if kcal_inputs is not None and kcal_inputs.exists():
        big = load_kcal_inputs(kcal_inputs)
        (out / "ladder_val95_adapter_note.txt").write_text(f"kcal_inputs adapter read {sum(len(v) for v in big['items'].values())} item rows from {kcal_inputs}; run the full ladder on it with the same functions.\n")
    return js


# ------------------------------------------------------------------------------------------------------------------------------ names
def load_retrieval():
    t = tarfile.open(ROOT / "results/name3d/dev/raw_retrieval_embed_dev.tar.gz")
    return json.load(t.extractfile("embed_dev/retrieval_siglip2_so400m.json"))


def cmd_names(out: Path) -> dict:
    from eval import cropname_core as CC
    d = load_dev21()
    ret = load_retrieval()
    boot = Boot(len(d["scenes"]))
    F1, ORN = d["items"]["FROZEN1"], d["items"]["ORN_T2"]
    js: dict = {}
    md = ["# Naming ceilings on the 21 development plate scenes (66 items)\n"]
    # --- recall of the true name in the pooled SigLIP 2 shortlist (GT instances)
    rec_rows = []
    for key in ("n1", "n3", "n5", "c4"):
        res = {K: [] for K in (1, 5, 10, 30)}
        resp = {K: [] for K in (1, 5, 10, 30)}
        for (s, g), x in F1.items():
            lst = ret["gt"][s][g][key]["V1"]
            norms = [CC.norm_name(n) for n in lst]
            tn = CC.norm_name(x["true_name"])
            rk = norms.index(tn) + 1 if tn in norms else 999
            rkp = 999
            for i, n in enumerate(lst):
                if CC.match_level(n, x["true_name"])["price"]:
                    rkp = i + 1
                    break
            for K in res:
                res[K].append(rk <= K)
                resp[K].append(rkp <= K)
        rec_rows.append([key, *[f"{100 * np.mean(res[K]):.1f} / {100 * np.mean(resp[K]):.1f}" for K in (1, 5, 10, 30)]])
        js[f"recall_{key}"] = {K: dict(exact=float(np.mean(res[K])), price=float(np.mean(resp[K]))) for K in res}
    md += ["## Recall of the true name in the SigLIP 2 So400m shortlist, GT instances, exact / price-equivalent, %, 66 plate items\n",
           "n1, n3, n5 = views pooled per instance (n5 is the frozen A5 shortlist, V1 vocabulary of 2404 names); c4 = the naming study's four crops.\n",
           md_table(["pooling", "@1", "@5", "@10", "@30"], rec_rows), ""]
    # --- ceiling: oracle choice among the top-10 of the n5 list (true name, or any price-equivalent name, on the list and chosen correctly)
    def top10_hit(s, g, level):
        lst = ret["gt"][s][g]["n5"]["V1"][:10]
        x = F1[(s, g)]
        if level == "exact":
            return CC.norm_name(x["true_name"]) in [CC.norm_name(n) for n in lst]
        return any(CC.match_level(n, x["true_name"])["price"] for n in lst)

    cumul = {}
    for level in ("exact",):
        sg = plate_signed(d, "FROZEN1", None)
        # items whose true name is on the top-10 take the oracle-name kcal (a perfect chooser); the others keep FROZEN1's kcal
        def fn(x, level=level):
            return orn_kcal(x) if top10_hit(x["scene"], x["gid"], level) else x["kcal_pred"]
        sgx = plate_signed_mixed(d, fn)
        cumul[level] = plate_stats(sgx, boot)
    js["ceiling_true_name_in_top10_and_chosen"] = {k: dict(ape=v["ape"], signed=v["signed"], mean_ape=v["mean_ape"]) for k, v in cumul.items()}
    base = plate_stats(plate_signed(d, "FROZEN1"), boot)
    orn = plate_stats(plate_signed(d, "ORN_T2"), boot)
    # --- what the chooser achieves now
    md += ["## Plate kcal ceilings from naming (per-plate APE median % [CI]; N = 21 plates)\n",
           md_table(["state", "per-plate kcal APE", "signed", "mean APE"],
                    [["FROZEN1 as built (MiniCPM-V chooser over the top-10)", ci_str(*base["ape"]), ci_str(*base["signed"]), pct(base["mean_ape"])],
                     ["perfect chooser, true name EXACT on the pooled top-10 (items without it keep FROZEN1's name)", ci_str(*cumul["exact"]["ape"]), ci_str(*cumul["exact"]["signed"]), pct(cumul["exact"]["mean_ape"])],
                     ["oracle names and counts (ORN_T2)", ci_str(*orn["ape"]), ci_str(*orn["signed"]), pct(orn["mean_ape"])]]), ""]
    cand = candidate_prices(d, ret)
    # --- one question per plate: which item to ask about
    qjs = question_ceilings(d, ret, boot, F1, ORN, cand)
    js["questions"] = qjs
    md += ["## One or two user questions per plate (the user states the true name of the asked item)\n", qjs["md"], ""]
    # --- cheap confidence signals
    flag = confidence_flags(d, cand, ret)
    js["confidence_flags"] = flag
    md += ["## Do cheap signals flag the wrong names of FROZEN1? (66 items)\n", flag["md"], ""]
    # --- expected-value pricing over the retrieval distribution
    ev = expected_value_pricing(d, cand, boot)
    js["expected_value"] = ev["js"]
    md += ["## Expected-value pricing over the shortlist distribution instead of one name (21 plates)\n", ev["md"], ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "names_dev21.md").write_text("\n".join(md) + "\n")
    (out / "names_dev21.json").write_text(json.dumps(js, indent=1, default=float))
    return js


def orn_kcal(x):
    """kcal of the oracle-name run for the same (scene, gid): the dev table of ORN_T2"""
    return _ORN[(x["scene"], x["gid"])]["kcal_pred"]


_ORN: dict = {}


def plate_signed_mixed(d: dict, fn) -> np.ndarray:
    """per-plate signed error of FROZEN1 where fn(item) is the kcal of every matched item (extras as in FROZEN1)"""
    _ORN.clear()
    _ORN.update(d["items"]["ORN_T2"])
    return plate_signed(d, "FROZEN1", fn)


def candidate_prices(d, ret, topk_list: int = 10) -> dict:
    """For every dev item: the top-`topk_list` names of the pooled 5-view SigLIP 2 list (GT instances), their scores and the kcal the item would get under each name with the pipeline's own rules
    (estimate_mass at the item's volume, L1b table kcal per 100 g; None for a name with no table row).  The carved-versus-reported volume factor of the item is taken from FROZEN1's own pricing of its
    chosen name (a geometric property of the item), so that the chosen name reproduces FROZEN1's kcal exactly."""
    _level_names()
    from foodscan import density_table as dt
    from foodscan.nutrition import local_per100g

    def mv(name, vol):
        kind, _ = dt.infer_kind(name, None)
        return vol * dt.ENVELOPE_RATIO["single"] if kind == "single" else vol

    out = {}
    for (s, g), x in d["items"]["FROZEN1"].items():
        per = local_per100g(x["pred_name"])
        m_ch = dt.estimate_mass(x["pred_name"], None, mv(x["pred_name"], x["V_hat"]), None, None)["mass_g"]
        factor = (x["kcal_pred"] / (per["kcal"] / 100.0)) / m_ch if per is not None and m_ch > 0 else 1.0
        lst = ret["gt"][s][g]["n5"]["V1"][:topk_list]
        sc = np.array(ret["gt"][s][g]["n5"]["V1_scores"][:topk_list], dtype=float)
        ks = []
        for n in lst:
            p = local_per100g(n)
            ks.append(None if p is None else dt.estimate_mass(n, None, mv(n, x["V_hat"] * factor), None, None)["mass_g"] * p["kcal"] / 100.0)
        out[(s, g)] = dict(names=lst, scores=sc, kcal=ks)
    return out


def _chosen_rank(x, c) -> int:
    from eval import cropname_core as CC
    lst = [CC.norm_name(n) for n in c["names"]]
    p = CC.norm_name(x["pred_name"])
    return lst.index(p) + 1 if p in lst else len(lst) + 1


def _exp_loss(x, c, tau=0.01, topk=5) -> float:
    idx = [i for i in range(topk) if c["kcal"][i] is not None]
    if not idx:
        return 0.0
    w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
    w /= w.sum()
    return float(sum(w[j] * abs(x["kcal_pred"] - c["kcal"][i]) for j, i in enumerate(idx)))


def question_ceilings(d, ret, boot, F1, ORN, cand) -> dict:
    """Ask the user about K items per plate; the answer is the true name, so the item takes the oracle-name kcal.  Which items: oracle (greedy over the true effect), the largest predicted kcal,
    the smallest SigLIP 2 top-1 margin, the chosen name sitting lowest in the shortlist, the largest expected absolute kcal loss under the shortlist distribution, random (mean of 200 draws).
    The last three triggers were looked at on these same 21 plates: the table is a development comparison, not a selected result."""
    rng = np.random.default_rng(0)
    res = {}
    rules = ("none", "oracle", "largest_pred_kcal", "smallest_margin", "lowest_chosen_rank", "largest_expected_loss", "random")
    for K in (1, 2):
        per_rule = {r: [] for r in rules}
        for s in d["scenes"]:
            its = [x for (sc, g), x in F1.items() if sc == s]
            true_tot = sum(x["kcal_true"] for x in its)
            extra = d["extras"][("FROZEN1", s)]
            cur = {x["gid"]: x["kcal_pred"] for x in its}
            alt = {x["gid"]: ORN[(s, x["gid"])]["kcal_pred"] for x in its}

            def err(assign):
                return abs(sum(assign.values()) + extra - true_tot) / true_tot * 100

            per_rule["none"].append(err(cur))
            a = dict(cur)
            left = list(cur)
            for _ in range(min(K, len(its))):
                best = min(left, key=lambda gid: err({**a, gid: alt[gid]}))
                a[best] = alt[best]
                left.remove(best)
            per_rule["oracle"].append(err(a))
            by = {x["gid"]: x for x in its}

            def pick(keyfn):
                order = sorted(cur, key=keyfn)[:K]
                return err({**cur, **{g: alt[g] for g in order}})

            per_rule["largest_pred_kcal"].append(pick(lambda gid: -cur[gid]))
            per_rule["smallest_margin"].append(pick(lambda gid: float(cand[(s, gid)]["scores"][0] - cand[(s, gid)]["scores"][1])))
            per_rule["lowest_chosen_rank"].append(pick(lambda gid: (-_chosen_rank(by[gid], cand[(s, gid)]), -cur[gid])))
            per_rule["largest_expected_loss"].append(pick(lambda gid: -_exp_loss(by[gid], cand[(s, gid)])))
            vals = []
            for _ in range(200):
                chosen = list(rng.choice(list(cur), size=min(K, len(its)), replace=False))
                vals.append(err({**cur, **{g: alt[g] for g in chosen}}))
            per_rule["random"].append(float(np.mean(vals)))
        res[K] = {r: boot.stat([np.array([v]) for v in vals]) + (float(np.mean(vals)),) for r, vals in per_rule.items()}
    rows = [[0, "none", ci_str(*res[1]["none"][:3]), pct(res[1]["none"][3])]]
    for K in (1, 2):
        for r in rules[1:]:
            m, lo, hi, mean = res[K][r]
            rows.append([K, r, ci_str(m, lo, hi), pct(mean)])
    md = md_table(["questions per plate", "which item is asked", "per-plate kcal APE median % [CI]", "mean APE %"], rows)
    return dict(md=md, results={str(K): {r: list(v) for r, v in rr.items()} for K, rr in res.items()})


def confidence_flags(d, cand, ret) -> dict:
    """Does a cheap signal flag the price-wrong names of FROZEN1 (19 of 66)?"""
    from eval import cropname_core as CC
    F1 = d["items"]["FROZEN1"]
    wrong = np.array([not x["price"] for x in F1.values()])
    sig = {
        "small SigLIP 2 top-1 minus top-2 margin": np.array([-(c["scores"][0] - c["scores"][1]) for c in (cand[k] for k in F1)]),
        "chosen name sits low in the shortlist": np.array([_chosen_rank(x, cand[k]) for k, x in F1.items()], dtype=float),
        "chooser overrode the retrieval top-1": np.array([CC.norm_name(cand[k]["names"][0]) != CC.norm_name(x["pred_name"]) for k, x in F1.items()], dtype=float),
        "expected absolute kcal loss under the shortlist distribution": np.array([_exp_loss(x, cand[k]) / x["kcal_pred"] for k, x in F1.items()]),
    }
    res = {k: float(auc(v[wrong], v[~wrong])) for k, v in sig.items()}
    md = (md_table(["signal", "AUROC for the price-wrong names (19 of 66)"], [[k, f"{v:.2f}"] for k, v in res.items()])
          + "\n\n(docs/NAME_3D.md D4: the calibrated Bayes view-fusion confidence, DEV-40 incl. bowls, 122 items: AUROC 0.90; precision 80 % / recall 45 % when flagging the 20 % least confident.)")
    return dict(md=md, auroc=res, n=len(wrong), n_wrong=int(wrong.sum()))


def _short(label: str) -> str:
    if label.startswith("anchored"):
        return "anchored " + label.split("q = ")[1].split(",")[0]
    if label.startswith("expected"):
        return "raw expected value"
    return label.split(" (")[0]


def expected_value_pricing(d, cand, boot, topk=5, tau=0.01) -> dict:
    """Price an item by an expected value over the shortlist instead of by one name.  (a) raw: softmax(score / tau) over the top-k SigLIP 2 names (no chooser), candidates without a table row dropped;
    (b) anchored: the chooser's name keeps probability q, the rest (1 - q) is spread over the other top-k names by the same softmax; q is NOT tuned: 0.71 is FROZEN1's price-level accuracy on these plates (47 / 66),
    0.5 and 0.85 are shown as sensitivity.  GT-instance shortlists; compared with FROZEN1's chosen name."""
    from eval import cropname_core as CC
    F1 = d["items"]["FROZEN1"]

    def raw(x, k):
        c = cand[k]
        idx = [i for i in range(topk) if c["kcal"][i] is not None]
        if not idx:
            return x["kcal_pred"]
        w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
        w /= w.sum()
        return float(sum(w[j] * c["kcal"][i] for j, i in enumerate(idx)))

    def anchored(x, k, q):
        c = cand[k]
        ch = CC.norm_name(x["pred_name"])
        idx = [i for i in range(topk) if c["kcal"][i] is not None and CC.norm_name(c["names"][i]) != ch]
        if not idx:
            return x["kcal_pred"]
        w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
        w /= w.sum()
        return q * x["kcal_pred"] + (1 - q) * float(sum(w[j] * c["kcal"][i] for j, i in enumerate(idx)))

    def top1(x, k):
        v = cand[k]["kcal"][0]
        return x["kcal_pred"] if v is None else v

    variants = [("FROZEN1 chosen name (MiniCPM-V over the top-10)", lambda x, k: x["kcal_pred"]),
                ("SigLIP 2 top-1 name priced alone", top1),
                (f"expected kcal over the raw top-{topk} distribution (softmax, tau {tau})", raw)]
    for q in (0.5, 0.71, 0.85):
        variants.append((f"anchored: chosen name keeps q = {q}, rest over the other top-{topk}", lambda x, k, q=q: anchored(x, k, q)))
    rows, js, sgs = [], {}, {}
    for lab, fn in variants:
        sg = plate_signed(d, "FROZEN1", lambda x, fn=fn: fn(x, (x["scene"], x["gid"])))
        st = plate_stats(sg, boot)
        sgs[lab] = sg
        rows.append([lab, ci_str(*st["ape"]), ci_str(*st["signed"]), pct(st["mean_ape"])])
        js[lab] = dict(ape=st["ape"], signed=st["signed"], mean_ape=st["mean_ape"])
    base = sgs[variants[0][0]]
    dl = {lab: boot.diff([np.array([abs(v)]) for v in sg], [np.array([abs(v)]) for v in base]) for lab, sg in sgs.items() if lab != variants[0][0]}
    md = (md_table(["pricing", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %"], rows)
          + "\n\nPaired difference in per-plate APE medians against FROZEN1's chosen name: " + "; ".join(f"{_short(k)}: {ci_str(*v)}" for k, v in dl.items())
          + ".\nNo variant is better than the chosen name with a CI excluding 0, and the unanchored ones are worse: a raw retrieval score is not a calibrated name distribution (SigLIP 2 top-1 is exact for 35 % of these items). "
          "docs/NAME_3D.md D4 G3 (calibrated Bayes posterior, DEV-40 incl. bowls, SAM instances): per-scan 25.1 -> 17.8 with the top-5 expected kcal, paired -7.3 [-16.8, +3.4].")
    return dict(md=md, js=dict(results=js, delta_vs_chosen={k: v for k, v in dl.items()}, tau=tau, topk=topk))


# ------------------------------------------------------------------------------------------------------------------------------ density ceilings (MetaFood3D objects, oracle name, ground-truth volume)
KINDS = ("single", "pile", "pieces", "solid", "puree", "liquid", "leaf")


def per_source_rows(T, query: str, per_source: int = 5, margin: float = 2.5) -> dict:
    """source -> rows (score, row dict with g_ml) within `margin` of that source's best lexical score (at most per_source), rows without a density dropped.
    Same selection as pipeline/tools/food_ref.density_stats, which raises on an empty median; re-implemented here so that food_ref.py stays untouched."""
    out = {}
    rows = T.density_rows()
    for src in rows:
        if not rows[src]:
            continue
        res = T.density_index(src).search(query, per_source)
        if not res:
            continue
        top = res[0][0]
        keep = [(s, r) for s, r in res if s >= top - margin and r["g_ml"] is not None]
        if keep:
            out[src] = keep
    return out


def cmd_density(out: Path) -> dict:
    _level_names()
    import food_ref as FR
    from foodscan import density_table as dt

    rows = [r for r in read_csv(ROOT / "results/error_budget/mass/rows_after.csv") if r["bowl"] == "0"]
    T = FR.Tables(str(ROOT / "data"))
    w = np.array([float(r["w"]) for r in rows])
    V = np.array([float(r["V"]) for r in rows])
    d_true = w / V
    cats = [r["cat"] for r in rows]
    keys = [r["key"] for r in rows]
    m_tab = np.array([float(r["m_Vo_o"]) for r in rows])
    plaus = (d_true >= 0.15) & (d_true <= 1.6)
    is_held = np.array([r["split"] == "held" for r in rows])
    cat_idx = collections.defaultdict(list)
    for i, c in enumerate(cats):
        cat_idx[c].append(i)

    def mv(name, vol, kind):
        return vol * dt.ENVELOPE_RATIO["single"] if kind == "single" else vol

    # per-object candidate masses
    mass_kind = np.full((len(rows), len(KINDS)), np.nan)
    for i, r in enumerate(rows):
        for j, k in enumerate(KINDS):
            try:
                mass_kind[i, j] = dt.estimate_mass(r["name_o"], k, mv(r["name_o"], V[i], k), None, None)["mass_g"]
            except Exception:
                pass
    ape_kind = np.abs(mass_kind / w[:, None] - 1) * 100
    # LOO category mean density
    d_loo = np.full(len(rows), np.nan)
    for c, idx in cat_idx.items():
        for i in idx:
            others = [j for j in idx if j != i]
            if others:
                d_loo[i] = np.mean(d_true[others])
    m_loo = d_loo * V
    # LOO category kind: the kind with the lowest median APE over the other objects of the category
    m_loo_kind = np.full(len(rows), np.nan)
    for c, idx in cat_idx.items():
        for i in idx:
            others = [j for j in idx if j != i]
            if not others:
                continue
            med = [np.nanmedian(ape_kind[others, j]) if not np.all(np.isnan(ape_kind[others, j])) else np.inf for j in range(len(KINDS))]
            m_loo_kind[i] = mass_kind[i, int(np.argmin(med))]
    # sources: top-1 lexical row (median of the rows within the margin) per source, and the best row among all returned rows
    names = sorted({r["name_o"] for r in rows})
    SR = {n: per_source_rows(T, n) for n in names}
    srcs = ["hand_table", "hand_fao15", "fndds_cup", "ausnut", "fao_infoods"]
    m_src = {s: np.full(len(rows), np.nan) for s in srcs + ["hand_material"]}
    m_rowbest = np.full(len(rows), np.nan)
    m_srcbest = np.full(len(rows), np.nan)
    m_srcmed = np.full(len(rows), np.nan)
    n_src = np.zeros(len(rows), dtype=int)
    for i, r in enumerate(rows):
        sr = SR[r["name_o"]]
        cand_rows = []
        per_src_vals = []
        for s in srcs:
            if s in sr:
                v = statistics.median([x["g_ml"] for _, x in sr[s]])
                m_src[s][i] = V[i] * v
                per_src_vals.append(v)
                cand_rows += [x["g_ml"] for _, x in sr[s]]
                if s == "hand_table":
                    mat = sr[s][0][1].get("material_g_ml")
                    if mat:
                        m_src["hand_material"][i] = V[i] * mat
                        per_src_vals.append(mat)
                        cand_rows.append(mat)
        n_src[i] = len(per_src_vals)
        if per_src_vals:
            m_srcmed[i] = V[i] * statistics.median(per_src_vals)
            errs = [abs(V[i] * v / w[i] - 1) for v in per_src_vals]
            m_srcbest[i] = V[i] * per_src_vals[int(np.argmin(errs))]
        if cand_rows:
            errs = [abs(V[i] * v / w[i] - 1) for v in cand_rows]
            m_rowbest[i] = V[i] * cand_rows[int(np.argmin(errs))]
    variants = {
        "pipeline table at the oracle name (hand table, kind rules)": m_tab,
        "LOO category mean true density (a perfect per-name row, 1-2 other objects)": m_loo,
        "oracle kind per item (best of 7 kinds, optimistic)": np.nanmin(np.where(np.isnan(mass_kind), np.inf, np.abs(mass_kind - w[:, None])), axis=1) * 0 + 0,  # replaced below
        "LOO category kind (best kind of the other objects of the category)": m_loo_kind,
        "median over the sources' top rows (no choice made)": m_srcmed,
        "oracle best SOURCE per item (optimistic)": m_srcbest,
        "oracle best ROW among every returned row (very optimistic)": m_rowbest,
    }
    best_kind_idx = np.nanargmin(np.where(np.isnan(ape_kind), np.inf, ape_kind), axis=1)
    variants["oracle kind per item (best of 7 kinds, optimistic)"] = mass_kind[np.arange(len(rows)), best_kind_idx]
    for s in srcs + ["hand_material"]:
        variants[f"one fixed source for every item: {s}"] = m_src[s]
    # statistics: median APE with category-clustered bootstrap
    cl = sorted(cat_idx)
    bcat = Boot(len(cl))
    res_rows, js = [], {}

    def stats_for(m, mask):
        ape = np.abs(m / w - 1) * 100
        sel = mask & ~np.isnan(ape)
        per_c = [ape[[i for i in cat_idx[c] if sel[i]]] for c in cl]
        per_c = [a for a in per_c]
        n = int(sel.sum())
        point, lo, hi = bcat.stat([a if len(a) else np.array([], dtype=float) for a in per_c]) if n else (float("nan"),) * 3
        return n, point, lo, hi, float(np.nanmean(ape[sel])) if n else float("nan")

    for name, m in variants.items():
        n_all, p_all, lo_all, hi_all, mean_all = stats_for(m, np.ones(len(rows), bool))
        n_pl, p_pl, _, _, _ = stats_for(m, plaus)
        n_h, p_h, _, _, _ = stats_for(m, is_held)
        res_rows.append([name, n_all, ci_str(p_all, lo_all, hi_all), pct(mean_all), pct(p_pl), pct(p_h)])
        js[name] = dict(n=n_all, median_ape=[p_all, lo_all, hi_all], mean_ape=mean_all, median_ape_plausible=p_pl, median_ape_heldout=p_h)
    md = ["# Density ceilings on the MetaFood3D objects (oracle name, ground-truth volume): median mass APE = density APE, %\n",
          f"N = {len(rows)} non-bowl objects in {len(cl)} categories (282 with plausible true density 0.15-1.6 g/mL; {int(is_held.sum())} in the held-out half of MASS_BUDGET). "
          "Category-clustered bootstrap CI. The pipeline row reproduces MASS_BUDGET s.2 ('table error alone' 14.6 after the changes). Sources are read with the lexical search of pipeline/tools/food_ref.py "
          "(top rows within a score margin per source); 'median over sources' uses the hand-table bulk and material values, the FNDDS cup density, AUSNUT and FAO/INFOODS rows that matched; the oracle rows "
          "choose with the truth in view and are upper bounds, not estimates.\n",
          md_table(["variant", "N", "median APE % [CI]", "mean APE %", "median, plausible GT", "median, held-out half"], res_rows), ""]
    js["n_objects"] = len(rows)
    js["sources_available_per_object_median"] = float(np.median(n_src))
    # translate into per-plate kcal on the development plates at ORN_T2 (oracle names).  Convention of eval.kcal_e2e_plated: m = v rho, k = m c, v = the reported volume V_hat, rho = an effective density.
    # Density-VALUE alternatives (true density, LOO category mean, source rows) replace rho by the value itself (solid-volume basis) and keep V_hat and the table kcal per gram c_hat.
    # Kind alternatives are rules applied to the carved volume the pipeline prices, so they act by the ratio (mass under the kind / mass under the table) at the object's own volume.
    # Items whose name has no table row (LLM fallback, cache not in the repository) have no recoverable c_hat: only the plates whose items all have one are used.
    from foodscan.nutrition import local_per100g
    d = load_dev21()
    obj_idx = {k: i for i, k in enumerate(keys)}
    ORN = d["items"]["ORN_T2"]
    c_hat = {}
    for key_, x in ORN.items():
        per = local_per100g(x["pred_name"])
        c_hat[key_] = per["kcal"] / 100.0 if per else None
    plates = [s_ for s_ in d["scenes"] if all(c_hat[k] is not None for k in ORN if k[0] == s_)]
    d16 = dict(d, scenes=plates)
    boot = Boot(len(plates))
    d_of = lambda m: m / V                                        # density value of a candidate mass at the object's volume
    plate_rows, plate_js = [], {}

    def add(label, fn):
        sg = plate_signed(d16, "ORN_T2", fn)
        st = plate_stats(sg, boot)
        plate_rows.append([label, ci_str(*st["ape"]), ci_str(*st["signed"]), pct(st["mean_ape"])])
        plate_js[label] = dict(ape=st["ape"], signed=st["signed"], mean_ape=st["mean_ape"], n_plates=len(sg))

    add("oracle names, pipeline table density and kind rules (reference)", None)

    def dens_fn(dvec):
        def fn(x):
            i = obj_idx[x["obj_key"]]
            if np.isnan(dvec[i]):
                return x["kcal_pred"]
            return dvec[i] * x["V_hat"] * c_hat[(x["scene"], x["gid"])]
        return fn

    add("true density of the object (D swap: m = rho_true V_hat)", dens_fn(d_true))
    add("LOO category mean true density (a perfect per-name row from 1-2 other objects)", dens_fn(d_loo))
    add("median over the sources' top rows (no choice made)", dens_fn(d_of(m_srcmed)))
    add("oracle best SOURCE per item (optimistic)", dens_fn(d_of(m_srcbest)))
    add("oracle best ROW among every returned row (very optimistic)", dens_fn(d_of(m_rowbest)))

    def kind_fn(mk):
        def fn(x):
            i = obj_idx[x["obj_key"]]
            return x["kcal_pred"] if np.isnan(mk[i]) else x["kcal_pred"] * mk[i] / m_tab[i]
        return fn

    add("oracle kind per item (best of 7 kinds, optimistic)", kind_fn(variants["oracle kind per item (best of 7 kinds, optimistic)"]))
    add("LOO category kind (best kind of the other objects of the category)", kind_fn(m_loo_kind))
    # count x piece: kcal per piece = median kcal of the OTHER objects of the category (dataset-derived: optimistic), true count
    kc_obj = {r["key"]: float(r["kcal_gt"]) for r in rows}

    def piece(x):
        others = [kc_obj[keys[j]] for j in cat_idx[x["cat"]] if keys[j] != x["obj_key"]]
        return float(np.median(others)) if others else x["kcal_pred"]

    add("count x kcal per piece (median of the other objects of the category; true count; replaces volume x density x kcal/g)", piece)
    # one scale reading: every item's mass replaced by its true mass (per-item scale), and one total reading per plate (all masses scaled by one factor)
    add("per-item scale reading (m = true mass, table kcal per gram)", lambda x: x["m_true"] * c_hat[(x["scene"], x["gid"])])

    def plate_scale(sg_fn=None):
        out_ = []
        for s_ in plates:
            its = [x for (sc, g), x in ORN.items() if sc == s_]
            m_hat_tot = sum(x["kcal_pred"] / c_hat[(x["scene"], x["gid"])] for x in its)
            m_true_tot = sum(x["m_true"] for x in its)
            k = sum(x["kcal_pred"] for x in its) * (m_true_tot / m_hat_tot) + d16["extras"][("ORN_T2", s_)]
            t = sum(x["kcal_true"] for x in its)
            out_.append(100 * (k - t) / t)
        return np.array(out_)

    sg = plate_scale()
    st = plate_stats(sg, boot)
    plate_rows.append(["one total-mass reading per plate (all item masses scaled by true total / predicted total)", ci_str(*st["ape"]), ci_str(*st["signed"]), pct(st["mean_ape"])])
    plate_js["one total mass reading"] = dict(ape=st["ape"], signed=st["signed"], mean_ape=st["mean_ape"], n_plates=len(sg))
    md += [f"## The same alternatives on the development plates at oracle names (per-plate kcal; N = {len(plates)} plates whose items all have a table row)\n",
           "Convention of eval.kcal_e2e_plated (m = v rho with v the reported volume, k = m c, c the table kcal per gram at the oracle name). The volume error of the run stays in; extras unchanged. "
           "Medians over this few plates move by several points with a single plate (look at the mean and the CI).\n",
           md_table(["alternative", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %"], plate_rows), ""]
    js["plates_at_oracle_names"] = plate_js
    js["plates_used"] = plates
    out.mkdir(parents=True, exist_ok=True)
    (out / "density_ceilings.md").write_text("\n".join(md) + "\n")
    (out / "density_ceilings.json").write_text(json.dumps(js, indent=1, default=float))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ volume
def cmd_volume(out: Path) -> dict:
    rows = read_csv(ROOT / "results/lowring/dev/items.csv")
    scenes = sorted({r["scene"] for r in rows})
    boot = Boot(len(scenes))
    sidx = {s: i for i, s in enumerate(scenes)}

    def per_scene(xs, fn):
        by = collections.defaultdict(list)
        for x in xs:
            by[x["scene"]].append(fn(x))
        return [np.array(by.get(s, []), dtype=float) for s in scenes]

    ape = lambda x: float(x["ape"])
    sgn = lambda x: float(x["signed"])
    md = ["# Where the remaining volume error sits (low-ring study rows, plates, GT masks, learned correction off)\n",
          "Items = the 66 scored plate items of the 21 development scenes; scene-clustered bootstrap. Arms T0 = stock 24 frames, T2 = stock + 8 low frames (the frozen capture). "
          "Sensing levels: B = shipped sensing (exported drifted poses + simulated noisy depth), P = ground-truth poses + noisy depth, NP = ground-truth poses + clean depth.\n"]
    js: dict = {}
    t1 = []
    for arm in ("T0", "T2"):
        for rung in ("B", "P", "NP"):
            xs = [x for x in rows if x["arm"] == arm and x["rung"] == rung]
            a = boot.stat(per_scene(xs, ape))
            s = boot.stat(per_scene(xs, sgn))
            av = np.array([ape(x) for x in xs])
            t1.append([arm, rung, len(xs), ci_str(*a), ci_str(*s), pct(np.percentile(av, 90)), f"{100 * np.mean(av <= 10):.0f}"])
            js[f"{arm}|{rung}"] = dict(n=len(xs), ape=a, signed=s, p90=float(np.percentile(av, 90)), share_le10=float(np.mean(av <= 10)))
    md += ["## Per-item volume APE by capture and sensing level\n", md_table(["arm", "level", "items", "median APE % [CI]", "median signed % [CI]", "p90 APE %", "share of items with APE <= 10 %"], t1), ""]
    # FROZEN-1 live chain (SAM masks, A5 names) per item, from the frozen dev rows
    fi = read_csv(ROOT / "results/frozen/dev/items.csv")
    t1b = []
    for arm in ("BASE", "CAP", "FROZEN1", "GTM_T2"):
        xs = [x for x in fi if x["arm"] == arm]
        a = boot.stat(per_scene(xs, lambda x: float(x["ape"])))
        s = boot.stat(per_scene(xs, lambda x: float(x["signed"])))
        av = np.array([float(x["ape"]) for x in xs])
        t1b.append([arm, len(xs), ci_str(*a), ci_str(*s), pct(np.percentile(av, 90)), f"{100 * np.mean(av <= 10):.0f}"])
        js[f"frozen|{arm}"] = dict(n=len(xs), ape=a, signed=s, p90=float(np.percentile(av, 90)), share_le10=float(np.mean(av <= 10)))
    md += ["## The automatic chain's own volumes (frozen development rows, SAM masks except GTM_T2)\n", md_table(["arm", "items", "median APE % [CI]", "median signed % [CI]", "p90 APE %", "share APE <= 10 %"], t1b), ""]
    # where at T2
    where = []
    for rung in ("B", "P", "NP"):
        xs = [x for x in rows if x["arm"] == "T2" and x["rung"] == rung]
        av = np.array([ape(x) for x in xs])
        order = np.argsort(-av)
        share10 = float((av[order[:10]] ** 2).sum() / (av ** 2).sum())
        gt = np.array([float(x["gt_ml"]) for x in xs])
        cv = np.array([float(x["convexity"]) for x in xs])
        sg = np.array([sgn(x) for x in xs])
        small = gt < 40
        thr = np.median(cv)
        where.append([rung, f"{int((av > 20).sum())} of {len(xs)}", f"{100 * share10:.0f}", pct(float(np.median(av[order[10:]]))),
                      f"{int(small.sum())}: {np.median(av[small]):.1f} ({np.median(sg[small]):+.1f})", f"{int((~small).sum())}: {np.median(av[~small]):.1f} ({np.median(sg[~small]):+.1f})",
                      f"{np.median(av[cv >= thr]):.1f} ({np.median(sg[cv >= thr]):+.1f})", f"{np.median(av[cv < thr]):.1f} ({np.median(sg[cv < thr]):+.1f})"])
        js[f"where|T2|{rung}"] = dict(n_gt20=int((av > 20).sum()), top10_share_of_squared_error=share10, median_without_worst10=float(np.median(av[order[10:]])),
                                      small_n=int(small.sum()), small_median_ape=float(np.median(av[small])), small_signed=float(np.median(sg[small])), big_median_ape=float(np.median(av[~small])), big_signed=float(np.median(sg[~small])))
    md += ["## T2: where the error sits\n",
           md_table(["level", "items with APE > 20 %", "share of the summed squared error held by the worst 10 items %", "median APE without those 10 %",
                     "items under 40 mL: n: median APE (signed)", "items 40 mL and over: n: median APE (signed)", "convex half: median APE (signed)", "concave half: median APE (signed)"], where), ""]
    xs = [x for x in rows if x["arm"] == "T2" and x["rung"] == "B"]
    bypath = {}
    for p in ("carve", "plane"):
        g = [x for x in xs if x["path"] == p]
        if g:
            bypath[p] = (len(g), float(np.median([ape(x) for x in g])), float(np.median([sgn(x) for x in g])))
    js["T2_B_by_path"] = bypath
    byname = collections.defaultdict(list)
    for x in xs:
        byname[x["name"]].append((ape(x), sgn(x)))
    nm_rows = [[k, len(v), f"{np.median([a for a, _ in v]):.1f}", f"{np.median([s for _, s in v]):+.1f}"] for k, v in sorted(byname.items(), key=lambda kv: -np.median([a for a, _ in kv[1]])) if len(v) >= 2][:8]
    md += [f"T2 at B by volume estimator path: {bypath} (n, median APE, median signed).\n", "## T2 at B, foods with at least 2 items, largest median APE first\n", md_table(["food", "items", "median APE %", "median signed %"], nm_rows), ""]
    # agreement between captures of the same plate
    by = collections.defaultdict(dict)
    for x in rows:
        by[(x["rung"], x["scene"], x["id"])][x["arm"]] = x
    agree = []
    for rung in ("B", "P", "NP"):
        items = [k for k in by if k[0] == rung and all(a in by[k] for a in ("T2", "T6s", "T6"))]
        s2 = np.array([sgn(by[k]["T2"]) for k in items])
        s6 = np.array([sgn(by[k]["T6"]) for k in items])
        s6s = np.array([sgn(by[k]["T6s"]) for k in items])
        mean3 = []
        for k in items:
            g = float(by[k]["T2"]["gt_ml"])
            vs = [g + float(by[k][a]["total_ml"]) for a in ("T2", "T6s", "T6")]
            mean3.append(abs(np.mean(vs) / g - 1) * 100)
        agree.append([rung, len(items), f"{np.corrcoef(s2, s6)[0, 1]:.2f}", f"{np.corrcoef(s2, s6s)[0, 1]:.2f}", f"{np.median(np.abs(s2 - s6)):.1f}", f"{np.median([float(by[k]['T2']['ape']) for k in items]):.1f}", f"{np.median(mean3):.1f}"])
        js[f"agreement|{rung}"] = dict(n=len(items), corr_T2_T6=float(np.corrcoef(s2, s6)[0, 1]), corr_T2_T6s=float(np.corrcoef(s2, s6s)[0, 1]), median_abs_diff_points=float(np.median(np.abs(s2 - s6))),
                                      median_ape_T2=float(np.median([float(by[k]['T2']['ape']) for k in items])), median_ape_mean_of_three=float(np.median(mean3)))
    md += ["## Do two captures of the same plate make the same error? (T2 versus the longer scans T6 / T6s of the same items)\n",
           md_table(["level", "items", "corr of signed errors T2-T6", "T2-T6s", "median |signed T2 - signed T6| (points)", "T2 median APE %", "median APE of the mean volume of T2, T6s, T6 %"], agree),
           "\nAt level B the signed errors of the same item in two captures are uncorrelated and differ by about 23 points: in the simulator the shipped-sensing error is mostly a per-scan random effect "
           "(the drift walk and the carve / plane decision), not a property of the item; at P and NP the two captures agree (r 0.95-0.97). The mean of T2, T6s, T6 is not a fair consensus because the longer scans are "
           "biased low at B (signed -12 / -13 %, docs/LOW_RING.md 1.1); it only shows that averaging unlike scans does not help.\n"]
    # leave-one-scene-out bias corrections (global, per name, small / big)
    def loo(xs, key):
        out_ = []
        for x in xs:
            others = [sgn(y) for y in xs if key(y) == key(x) and y["scene"] != x["scene"]]
            b = (np.median(others) / 100.0) if others else 0.0
            vh = float(x["gt_ml"]) * (1 + sgn(x) / 100)
            out_.append(abs(vh / (1 + b) / float(x["gt_ml"]) - 1) * 100)
        return np.array(out_)

    lrows = []
    for rung in ("B", "P", "NP"):
        xs = [x for x in rows if x["arm"] == "T2" and x["rung"] == rung]
        a0 = np.array([ape(x) for x in xs])
        g = loo(xs, lambda y: "all")
        n_ = loo(xs, lambda y: y["name"])
        sz = loo(xs, lambda y: float(y["gt_ml"]) < 40)
        lrows.append([rung, pct(np.median(a0)), pct(np.median(g)), pct(np.median(n_)), pct(np.median(sz)), f"{100 * np.mean(a0 <= 10):.0f} / {100 * np.mean(g <= 10):.0f} / {100 * np.mean(n_ <= 10):.0f} / {100 * np.mean(sz <= 10):.0f}"])
        js[f"loo_bias|{rung}"] = dict(as_is=float(np.median(a0)), global_factor=float(np.median(g)), per_name=float(np.median(n_)), small_big=float(np.median(sz)))
    md += ["## Leave-one-scene-out bias corrections (volume divided by 1 + the median signed error of the same group in the other scenes), T2, median APE %\n",
           md_table(["level", "as is", "one global factor", "per food name (oracle name)", "small (< 40 mL) / big", "share APE <= 10 %: as is / global / per name / small-big"], lrows), ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "volume_where.md").write_text("\n".join(md) + "\n")
    (out / "volume_where.json").write_text(json.dumps(js, indent=1, default=float))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ self test and main
def selftest() -> None:
    d = load_dev21()
    boot = Boot(len(d["scenes"]), B=500)
    # the headline numbers of results/frozen/dev/summary.md must be reproduced from the rows
    exp = {"FROZEN1": 21.8, "ORN_T2": 9.4, "GTM_T2": 9.6, "BASE": 32.0, "CAP": 40.8, "SEG": 18.2, "NAM8": 29.8}
    for arm, v in exp.items():
        got = float(np.median(np.abs(plate_signed(d, arm))))
        assert abs(got - v) < 0.06, (arm, got, v)
    # the join of scene items to true weights: true kcal equals kcal_gt s^3
    for x in d["items"]["FROZEN1"].values():
        assert abs(x["kcal_true"] / (x["kcal_gt_obj"] * x["s3"]) - 1) < 3e-4
    # a known-answer check of the adapter: write the dev rows in the kcal_inputs format and read them back
    import tempfile
    _level_names()
    from foodscan.nutrition import local_per100g
    tmp = Path(tempfile.mkdtemp()) / "kcal_inputs.csv"
    cols = ["label", "arm", "cap", "scene", "role", "gid", "true_name", "true_volume_ml", "true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "found", "pred_name", "pred_volume_ml",
            "pred_mass_g", "pred_kcal", "kcal_per_g_used", "exact", "price"]
    with open(tmp, "w", newline="") as f:
        wri = csv.DictWriter(f, fieldnames=cols)
        wri.writeheader()
        for arm in ("FROZEN1", "ORN_T2"):
            for x in d["items"][arm].values():
                per = local_per100g(x["pred_name"])
                c = per["kcal"] / 100 if per else ""
                wri.writerow(dict(label="x", arm=arm, cap="", scene=x["scene"], role="scored", gid=x["gid"], true_name=x["true_name"], true_volume_ml=x["V_true"], true_mass_g=x["m_true"], true_kcal=x["kcal_true"],
                                  true_density_g_ml=x["rho_true"], true_kcal_per_g=x["c_true"], found=1, pred_name=x["pred_name"], pred_volume_ml=x["V_hat"],
                                  pred_mass_g=(x["kcal_pred"] / c if c else ""), pred_kcal=x["kcal_pred"], kcal_per_g_used=c, exact=int(x["exact"]), price=int(x["price"])))
    big = load_kcal_inputs(tmp)
    assert len(big["items"]["FROZEN1"]) == 66 and abs(sum(x["kcal_pred"] for x in big["items"]["ORN_T2"].values()) - sum(x["kcal_pred"] for x in d["items"]["ORN_T2"].values())) < 1e-6
    print("selftest ok")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["all", "ladder", "names", "density", "volume", "selftest"])
    ap.add_argument("--out", default=str(ROOT / "results/agentdesign"))
    ap.add_argument("--kcal-inputs", default=None, help="results/frozen/val/kcal_inputs.csv when it exists")
    a = ap.parse_args(argv)
    out = Path(a.out)
    ki = Path(a.kcal_inputs) if a.kcal_inputs else None
    summary = {}
    if a.cmd == "selftest":
        selftest()
        return 0
    if a.cmd in ("all", "ladder"):
        summary["ladder"] = cmd_ladder(out, ki)
    if a.cmd in ("all", "names"):
        summary["names"] = cmd_names(out)
    if a.cmd in ("all", "density"):
        summary["density"] = cmd_density(out)
    if a.cmd in ("all", "volume"):
        summary["volume"] = cmd_volume(out)
    print("done:", ", ".join(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
