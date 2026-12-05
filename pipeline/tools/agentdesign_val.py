#!/usr/bin/env python3
"""agentdesign_val: the design-study ladder and ceilings (docs/AGENT_SYSTEM_DESIGN.md sections 1 and 3, pipeline/tools/agentdesign_analysis.py) redone on the 95-scene validation table
(docs/VAL_DEV_TABLE.md, results/frozen/val/).  A NEW file; reads saved rows only, calls no model, no API, no cluster.  DEVELOPMENT data: nothing here is a test result.

Inputs (repository):  results/frozen/val/kcal_inputs.csv (5147 rows: every per-item input of every arm), kcal_scenes.csv (per arm and plate totals), rows_items.csv / rows_scenes.csv (scorer, only for checks),
                      results/agentdesign/{ladder_dev21,names_dev21,density_ceilings}.json (the 21-plate numbers, for the comparison), data/ (density and nutrition tables, for the pricing tool and the density rules).

Populations.  PLATES (per-plate kcal): the 55 scenes of the kcal population (every item has a true mass, no mass-suspect item; 226 items per arm; the population of the table's per-plate columns) = "pop55";
the same analyses on all 95 scenes (381 items; the pre-registered sensitivity S7, mass-suspect items included) = "pop95".  ITEMS (mass): the 335 items of the mass population (not mass-suspect), or all 381.

Method (as the design study).  signed = 100 (pred - true) / true of the plate total (matched items + predicted extras, as scored); APE = |signed|; swaps replace a factor by its truth:
kcal = V x rho x c with V the reported volume, rho = pred_mass / V (effective density), c = kcal per gram used; truth V_true, rho_true = true mass / V_true, c_true.  Statistics: scene-clustered percentile
bootstrap, B = 10000, seed 0, the same index matrix as agentdesign_analysis.Boot (FastBoot reproduces Boot exactly; checked in `selftest`).
"Re-priced" = the item's own instance and volume priced under another name with the shipped rules (foodscan.density_table.estimate_mass at the kind and mass volume of the new name, the nutrition table);
validated: it reproduces every item's own kcal and the ORN_T2 (oracle-name) arm's kcal for the same instance (counts in the output, `checks`).

    python3 pipeline/tools/agentdesign_val.py all [--out results/agentdesign]
    python3 pipeline/tools/agentdesign_val.py ladder|names|density|compare|selftest
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "pipeline" / "tools"))
import agentdesign_analysis as AD  # noqa: E402  (unsealed; Boot, helpers)

VAL = ROOT / "results/frozen/val"
OUT = ROOT / "results/agentdesign"
ARMS = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")
ORACLE_ARM = {"FROZEN1": "ORN_T2", "SEG": "ORN_T0"}
FAMS = ("Falafel", "Crab cake", "Kiwi", "Tomato+Tomato_slice", "Yeast_bread")
B_BOOT, SEED = AD.B_BOOT, AD.SEED
ci_str, md_table = AD.ci_str, AD.md_table


# ------------------------------------------------------------------------------------------------------------------------------ bootstrap
class FastBoot:
    """The index matrix of agentdesign_analysis.Boot (same seed, same draw), with vectorised statistics.  Clusters = scenes."""

    def __init__(self, n: int, B: int = B_BOOT, seed: int = SEED):
        self.n, self.B = n, B
        self.idx = np.random.default_rng(seed).integers(0, n, size=(B, n))
        self._counts = None

    @property
    def counts(self) -> np.ndarray:
        if self._counts is None:
            flat = (np.arange(self.B)[:, None] * self.n + self.idx).ravel()
            self._counts = np.bincount(flat, minlength=self.B * self.n).reshape(self.B, self.n)
        return self._counts

    @staticmethod
    def _ci(stat: np.ndarray, point: float):
        return float(point), float(np.nanpercentile(stat, 2.5)), float(np.nanpercentile(stat, 97.5))

    def plate(self, v, fn: str = "median"):
        """one value per cluster; (point, lo, hi) of the median / mean over clusters"""
        v = np.asarray(v, float)
        s = v[self.idx]
        return self._ci(np.median(s, axis=1) if fn == "median" else s.mean(axis=1), np.median(v) if fn == "median" else v.mean())

    def plate_diff(self, a, b, fn: str = "median"):
        a, b = np.asarray(a, float), np.asarray(b, float)
        f = (lambda s: np.median(s, axis=1)) if fn == "median" else (lambda s: s.mean(axis=1))
        pf = np.median if fn == "median" else np.mean
        return self._ci(f(a[self.idx]) - f(b[self.idx]), pf(a) - pf(b))

    def item(self, x, cl, fn: str = "median"):
        """items x with cluster ids cl (0..n-1): median / mean over the pooled items of the resampled clusters (identical to Boot.stat on per-scene arrays)"""
        x, cl = np.asarray(x, float), np.asarray(cl)
        W = self.counts[:, cl].astype(np.int64)
        tot = W.sum(1)
        ok = tot > 0
        if fn == "mean":
            stat = np.where(ok, (W * x).sum(1) / np.maximum(tot, 1), np.nan)
            return self._ci(stat, x.mean())
        order = np.argsort(x, kind="stable")
        xs, cum = x[order], np.cumsum(W[:, order], axis=1)
        k1, k2 = (tot + 1) // 2, tot // 2 + 1
        p1, p2 = (cum >= k1[:, None]).argmax(1), (cum >= k2[:, None]).argmax(1)
        stat = np.where(ok, 0.5 * (xs[p1] + xs[p2]), np.nan)
        return self._ci(stat, np.median(x))

    def ratio(self, num_by_cluster, den_by_cluster, scale: float = 1.0, minus: float = 0.0):
        """scale x (sum num / sum den - minus) over the resampled clusters (a pooled, energy-weighted ratio)"""
        num, den = np.asarray(num_by_cluster, float), np.asarray(den_by_cluster, float)
        d = self.counts @ den
        stat = np.where(d > 0, scale * ((self.counts @ num) / np.where(d > 0, d, 1) - minus), np.nan)
        return self._ci(stat, scale * (num.sum() / den.sum() - minus))


_FB: dict[int, FastBoot] = {}


def fb_for(n: int) -> FastBoot:
    if n not in _FB:
        _FB[n] = FastBoot(n)
    return _FB[n]


# ------------------------------------------------------------------------------------------------------------------------------ data
def fl(x):
    try:
        return float(x) if x not in ("", None) else None
    except ValueError:
        return None


def load_val() -> dict:
    rows = AD.read_csv(VAL / "kcal_inputs.csv")
    recs: dict[str, dict[tuple, dict]] = {a: {} for a in ARMS}
    for r in rows:
        if r["label"] != "auto" or r["role"] != "scored" or r["arm"] not in recs:
            continue
        found = r["found"] in ("1", "True")
        recs[r["arm"]][(r["scene"], r["gid"])] = dict(
            arm=r["arm"], scene=r["scene"], gid=r["gid"], family=r["family"], true_name=r["true_name"], asset=r["true_asset"], suspect=r["mass_suspect"] == "1", kcal_pop=r["kcal_pop"] == "1", found=found,
            Vt=fl(r["true_volume_ml"]), mt=fl(r["true_mass_g"]), kt=fl(r["true_kcal"]), rt=fl(r["true_density_g_ml"]), ct=fl(r["true_kcal_per_g"]),
            name=r["pred_name"], kind=r["pred_kind"], Vh=fl(r["pred_volume_ml"]), mv=fl(r["mass_volume_ml"]), env=fl(r["volume_envelope_ml"]), fp=fl(r["footprint_cm2"]), hh=fl(r["height_mm"]),
            mh=fl(r["pred_mass_g"]) or 0.0, kh=fl(r["pred_kcal"]) or 0.0, ch=fl(r["kcal_per_g_used"]), exact=r["exact"] in ("1", "True"), price=r["price"] in ("1", "True"), pred_item=r["pred_item"],
            shortlist=r["a5_shortlist"], in_exact=r["a5_in_shortlist_exact"] in ("1", "True"), in_price=r["a5_in_shortlist_price"] in ("1", "True"),
            rank_exact=fl(r["a5_rank_exact"]), rank_price=fl(r["a5_rank_price"]), recipe=r["recipe"],
            n8_exact=r["namer8b_has_true_exact"] in ("1", "True"), n8_price=r["namer8b_has_true_price"] in ("1", "True"))
    sc: dict[tuple, dict] = {}
    for r in AD.read_csv(VAL / "kcal_scenes.csv"):
        if r["label"] != "auto" or r["arm"] not in ARMS:
            continue
        sc[(r["arm"], r["scene"])] = dict(pop=r["kcal_pop"] == "1", true_k=fl(r["true_kcal"]), true_m=fl(r["true_mass_g"]), pred_k_all=fl(r["pred_kcal_all"]), pred_k_rows=fl(r["pred_kcal_rows"]),
                                          pred_m_all=fl(r["pred_mass_g_all"]), tot_k_sgn=fl(r["tot_k_sgn"]), tot_k_ape=fl(r["tot_k_ape"]), n_found=int(r["n_found"]), n_scored=int(r["n_scored_gt"]))
    for (arm, s), d in sc.items():
        d["extra_k"] = d["pred_k_all"] - d["pred_k_rows"]
        d["extra_m"] = d["pred_m_all"] - sum(x["mh"] for (s2, g), x in recs[arm].items() if s2 == s)
    scenes = sorted({s for (_, s) in sc})
    pop55 = [s for s in scenes if sc[("FROZEN1", s)]["pop"]]
    fam_scene = {s: {x["family"] for (s2, g), x in recs["FROZEN1"].items() if s2 == s} for s in scenes}
    return dict(recs=recs, sc=sc, scenes=scenes, pop55=pop55, pop95=scenes, fam_scene=fam_scene)


def arrays(V: dict, arm: str, scenes: list[str], drop: str | None = None, item_ok=None) -> dict:
    """aligned per-item arrays of one arm over the given scenes (scenes without a retained item are dropped); extras and true totals per scene"""
    sset = set(scenes)
    keep = [(k, x) for k, x in sorted(V["recs"][arm].items(), key=lambda kv: (kv[0][0], int(kv[0][1]))) if k[0] in sset and (drop is None or x["family"] != drop) and (item_ok is None or item_ok(x))]
    sl = sorted({k[0] for k, _ in keep})
    sidx = {s: i for i, s in enumerate(sl)}
    A: dict = dict(keys=[k for k, _ in keep], rec=[x for _, x in keep], scenes=sl, n=len(sl), sc=np.array([sidx[k[0]] for k, _ in keep]))
    g = lambda f: np.array([x[f] for _, x in keep], dtype=float)
    for f in ("Vt", "mt", "kt", "rt", "ct", "Vh", "mh", "kh"):
        A[f] = g(f)
    A["ch"] = np.array([x["ch"] if x["ch"] is not None else np.nan for _, x in keep], dtype=float)
    A["rh"] = A["mh"] / A["Vh"]
    A["price"] = np.array([x["price"] for _, x in keep])
    A["exact"] = np.array([x["exact"] for _, x in keep])
    A["fam"] = np.array([x["family"] for _, x in keep])
    A["extra"] = np.array([V["sc"][(arm, s)]["extra_k"] for s in sl])
    A["extra_m"] = np.array([V["sc"][(arm, s)]["extra_m"] for s in sl])
    A["T"] = np.bincount(A["sc"], weights=A["kt"], minlength=A["n"])
    A["Tm"] = np.bincount(A["sc"], weights=A["mt"], minlength=A["n"])
    return A


def signed(A: dict, k: np.ndarray, extra=None) -> np.ndarray:
    """per-plate signed kcal error (%) when the matched items carry kcal k (extras as scored)"""
    tot = np.bincount(A["sc"], weights=k, minlength=A["n"]) + (A["extra"] if extra is None else extra)
    return 100.0 * (tot - A["T"]) / A["T"]


# ------------------------------------------------------------------------------------------------------------------------------ the pricing tool (shipped rules)
class Pricer:
    """An item's own instance and volume priced under another name with the shipped rules (see the module docstring).  Kind from the name (infer_kind), the mass volume of that kind
    (carved single: 1.28 x carved + amodal; plane-closed items keep their envelope), estimate_mass, the nutrition table row of the name."""

    def __init__(self):
        from foodscan import matching
        matching.set_level("L1b")
        from foodscan import density_table as dt
        from foodscan.nutrition import local_per100g
        self.dt, self.lp = dt, local_per100g
        self._c: dict = {}
        self._k: dict = {}

    def c(self, name: str):
        if name not in self._c:
            try:
                per = self.lp(name)
            except Exception:  # noqa: BLE001
                per = None
            self._c[name] = per["kcal"] / 100.0 if per else None
        return self._c[name]

    def kind(self, name: str) -> str:
        if name not in self._k:
            self._k[name] = self.dt.infer_kind(name, None)[0]
        return self._k[name]

    def mass_volume(self, r: dict, name: str) -> float:
        Vh, mv, env, k0, kn = r["Vh"], r["mv"], r["env"], r["kind"], self.kind(name)
        tol = 1e-9 * max(Vh, 1.0)
        if env is not None and abs(mv - env) <= tol:
            return mv
        if k0 == "single" and mv > Vh + tol:
            c = (mv - Vh) / 0.28
            return (1.28 * c if kn == "single" else c) + (Vh - c)
        if k0 != "single" and abs(mv - Vh) <= tol:
            return 1.28 * Vh if kn == "single" else Vh
        return mv

    def mass(self, r: dict, name: str) -> float:
        return float(self.dt.estimate_mass(name, None, self.mass_volume(r, name), r["fp"], r["hh"])["mass_g"])

    def price(self, r: dict, name: str):
        """(mass, kcal or None, kcal per gram or None)"""
        m, c = self.mass(r, name), self.c(name)
        return m, (m * c if c is not None else None), c


def reprice_true(V: dict, P: Pricer, arm: str) -> dict:
    """key -> (mass, kcal, c) of every item of `arm` priced under its TRUE name (own instance, own volume)"""
    out = {}
    for k, r in V["recs"][arm].items():
        m, kc, c = P.price(r, r["true_name"])
        if c is None:
            c = r["ct"]
            kc = m * c
        out[k] = (m, kc, c)
    return out


def pricing_checks(V: dict, P: Pricer) -> dict:
    """own-name reproduction per arm; true-name reproduction of ORN_T2 / ORN_T0 from FROZEN1 / SEG on items with the same instance and volume"""
    js = {}
    for arm in ARMS:
        ok = n = 0
        for r in V["recs"][arm].values():
            n += 1
            ok += abs(P.mass(r, r["name"]) / r["mh"] - 1) < 1e-6
        js[f"own_name_mass_reproduced|{arm}"] = [ok, n]
    for src, orn in ORACLE_ARM.items():
        same = exact = within1 = 0
        for k, r in V["recs"][src].items():
            o = V["recs"][orn][k]
            if r["pred_item"] == o["pred_item"] and abs(r["Vh"] / o["Vh"] - 1) < 1e-6:
                same += 1
                kc = P.price(r, o["name"])[1]
                if kc is not None:
                    exact += abs(kc / o["kh"] - 1) < 1e-6
                    within1 += abs(kc / o["kh"] - 1) < 0.01
        js[f"{src}_repriced_at_{orn}_names_vs_{orn}_kcal"] = dict(items_same_instance_and_volume=same, equal_1e6=int(exact), within_1pct=int(within1), items_total=len(V["recs"][src]))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ the ladder
def loo_apes(sg: np.ndarray) -> np.ndarray:
    """per-plate APE after removing the global bias estimated on the OTHER plates (median signed error of the others; leave-one-plate-out)"""
    out = np.empty(len(sg))
    for i in range(len(sg)):
        b = np.median(np.delete(sg, i)) / 100.0
        out[i] = abs((1 + sg[i] / 100.0) / (1 + b) - 1) * 100.0
    return out


def state_row(lab: str, sg: np.ndarray, fb: FastBoot):
    ape = np.abs(sg)
    a, s = fb.plate(ape), fb.plate(sg)
    loo = loo_apes(sg)
    gain = fb.plate_diff(ape, loo)
    m, sd = float(sg.mean()), float(sg.std(ddof=1)) if len(sg) > 1 else 0.0
    share = m * m / (m * m + sd * sd) if (m * m + sd * sd) > 0 else 0.0
    row = [lab, ci_str(*a), ci_str(*s), f"{ape.mean():.1f}", f"{np.percentile(ape, 90):.1f}", f"{np.median(loo):.1f}", ci_str(*gain), f"{m:+.1f} / {sd:.1f} / {100 * share:.0f}"]
    js = dict(n=len(sg), ape=a, signed=s, mean_ape=float(ape.mean()), p90=float(np.percentile(ape, 90)), ape_after_loo_global_factor=float(np.median(loo)), global_factor_gain=gain, signed_mean=m, signed_sd=sd, bias_share=share)
    return row, js


LAD_HDR = ["rung", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "p90 APE %", "APE after LOO global factor %", "gain of one global factor (points) [CI]", "signed: mean / SD / bias share of mean square %"]


def assignment_fixed(A: dict) -> np.ndarray:
    """items that a perfect name-to-item assignment of the arm's OWN name set would fix: per plate, every predicted name is a slot; items that are right (price level) keep their slot; a wrong item takes a free slot
    whose name is price-equivalent to its true name (the greedy pass of the design study); the others stay wrong (their true name is not in the plate's names)"""
    from eval import cropname_core as CC
    fixed = np.zeros(len(A["keys"]), bool)
    for si in range(A["n"]):
        ii = np.where(A["sc"] == si)[0]
        free = [A["rec"][i]["name"] for i in ii if not A["rec"][i]["price"]]
        for i in ii:
            if A["rec"][i]["price"]:
                continue
            for j, nm in enumerate(free):
                if CC.match_level(nm, A["rec"][i]["true_name"])["price"]:
                    fixed[i] = True
                    free.pop(j)
                    break
    return fixed


def ladder_states(V: dict, P: Pricer, arm: str, scenes: list[str], drop: str | None = None, rp: dict | None = None):
    """name -> per-plate signed errors for the cumulative ladder (re-priced construction), single swaps and all-true-except rows of one arm; plus the oracle-arm block"""
    A = arrays(V, arm, scenes, drop)
    rp = rp or reprice_true(V, P, arm)
    mp = np.array([rp[k][0] for k in A["keys"]])
    cp = np.array([rp[k][2] for k in A["keys"]])
    rp_ = mp / A["Vh"]                                                # effective density under the true name
    kp = mp * cp
    VH, VT, RH, RT, CH, CT = A["Vh"], A["Vt"], A["rh"], A["rt"], A["ch"], A["ct"]
    cum, single, alltrue, orn = {}, {}, {}, {}
    cum["as built"] = signed(A, A["kh"])
    cum["+ true names, counts and name-to-item assignment (every matched item re-priced under its true name)"] = signed(A, kp)
    cum["+ true volume"] = signed(A, VT * rp_ * cp)
    cum["+ true density"] = signed(A, VT * RT * cp)
    cum["+ true kcal per gram (= the truth; extras left)"] = signed(A, A["kt"])
    single["true names only (re-priced)"] = signed(A, kp)
    fixed = assignment_fixed(A)
    single["true name-to-item assignment of the arm's own name set (%d wrong items fixed; the others' true names are not in the plate's names)" % int(fixed.sum())] = signed(A, np.where(fixed, kp, A["kh"]))
    single["true volume only"] = signed(A, VT * RH * CH)
    single["true density only"] = signed(A, VH * RT * CH)
    single["true kcal per gram only"] = signed(A, VH * RH * CT)
    single["true density and kcal per gram only (true kcal per mL)"] = signed(A, VH * RT * CT)
    alltrue["all true except volume (V as built)"] = signed(A, VH * RT * CT)
    alltrue["all true except density (names priced)"] = signed(A, VT * rp_ * CT)
    alltrue["all true except kcal per gram (names priced)"] = signed(A, VT * RT * cp)
    if arm in ORACLE_ARM:
        B = arrays(V, ORACLE_ARM[arm], scenes, drop)
        assert B["keys"] == A["keys"]
        o = ORACLE_ARM[arm]
        orn[f"{o} as built (oracle names and counts through the chain; A1 assigns)"] = signed(B, B["kh"])
        orn[f"{o} + true volume"] = signed(B, B["Vt"] * B["rh"] * B["ch"])
        orn[f"{o} + true volume, true density"] = signed(B, B["Vt"] * B["rt"] * B["ch"])
        orn[f"{o}: all true except volume"] = signed(B, B["Vh"] * B["rt"] * B["ct"])
    return dict(A=A, cum=cum, single=single, alltrue=alltrue, orn=orn, repriced=dict(kp=kp, mp=mp, cp=cp, rho=rp_))


def ladder_tables(V, P, arm, scenes, title, drop=None):
    L = ladder_states(V, P, arm, scenes, drop)
    fb = fb_for(L["A"]["n"])
    md, js = [f"#### {title}: {arm}, {L['A']['n']} plates, {len(L['A']['keys'])} items\n"], {}
    for key, name in (("cum", "cumulative ladder"), ("single", "one swap at a time from the as-built state"), ("alltrue", "all true except one factor"), ("orn", "oracle-names arm of the chain")):
        if not L[key]:
            continue
        rows, j = [], {}
        for lab, sg in L[key].items():
            r, jj = state_row(lab, sg, fb)
            rows.append(r)
            j[lab] = jj
        md += [f"*{name}*\n", md_table(LAD_HDR, rows), ""]
        js[key] = j
    return md, js, L


def check_names_split(V, arm):
    """name set versus assignment (as the design study): exact / price right; true name present among the plate's matched predicted names but on another item; absent"""
    from eval import cropname_core as CC
    by = collections.defaultdict(list)
    for (s, g), r in V["recs"][arm].items():
        by[s].append(r)
    n = ex = pr = inter = inter_p = 0
    for s, its in by.items():
        P_ = collections.Counter(CC.norm_name(r["name"]) for r in its)
        T_ = collections.Counter(CC.norm_name(r["true_name"]) for r in its)
        inter += sum((P_ & T_).values())
        trues = [r["true_name"] for r in its]
        used = [False] * len(trues)
        for r in its:
            for j, t in enumerate(trues):
                if not used[j] and CC.match_level(r["name"], t)["price"]:
                    used[j] = True
                    inter_p += 1
                    break
        n += len(its)
        ex += sum(r["exact"] for r in its)
        pr += sum(r["price"] for r in its)
    return dict(items=n, exact=int(ex), price=int(pr), exact_true_name_absent_from_plate=n - inter, exact_assignment_errors=inter - ex, price_absent=n - inter_p, price_assignment_errors=inter_p - pr)


# ------------------------------------------------------------------------------------------------------------------------------ decomposition of the signed error
def lmdi_parts(A: dict, price_mask=None) -> dict:
    """exact additive split of (k_hat - k_true) per item into volume, density and kcal-per-gram parts (log-mean Divisia: part_x = L ln(x_hat / x_true), L = (k_hat - k_true) / ln(k_hat / k_true))"""
    kh, kt = A["kh"], A["kt"]
    with np.errstate(divide="ignore", invalid="ignore"):
        L = np.where(np.isclose(kh, kt, rtol=1e-12), kh, (kh - kt) / np.log(kh / kt))
        lv, ld, lc = np.log(A["Vh"] / A["Vt"]), np.log(A["rh"] / A["rt"]), np.log(A["ch"] / A["ct"])
    parts = dict(v=L * lv, d=L * ld, c=L * lc)
    assert np.allclose(parts["v"] + parts["d"] + parts["c"], kh - kt, atol=1e-6, rtol=1e-6)
    return parts


def decomposition(V, arm, scenes):
    A = arrays(V, arm, scenes)
    parts = lmdi_parts(A)
    fb = fb_for(A["n"])
    n = A["n"]
    per = lambda w: np.bincount(A["sc"], weights=w, minlength=n)
    Tt = per(A["kt"])
    rows, js = [], {}
    groups = {"wrong name (not price-equivalent)": ~A["price"], "right name (price-equivalent)": A["price"]}
    tot = np.zeros(n)
    for gl, gm in groups.items():
        for ch, cl in (("kcal per gram", "c"), ("density", "d"), ("volume", "v")):
            w = per(parts[cl] * gm)
            tot += w
            ci = fb.ratio(w, Tt, 100.0)
            rows.append([f"{gl}: {ch}", f"{int(gm.sum())} items", ci_str(*ci)])
            js[f"{gl}|{ch}"] = dict(items=int(gm.sum()), pooled_points=ci)
    ex = fb.ratio(A["extra"], Tt, 100.0)
    rows.append(["predicted extras (items matching no true item; no true item is missed)", "", ci_str(*ex)])
    js["extras"] = dict(pooled_points=ex)
    tot += A["extra"]
    total = fb.ratio(tot, Tt, 100.0)
    rows.append(["**total = pooled signed error (sum pred / sum true - 1)**", "", ci_str(*total)])
    js["total_pooled"] = dict(pooled_points=total, check_equals_sum=bool(np.isclose(100 * tot.sum() / Tt.sum(), 100 * (A["kh"].sum() + A["extra"].sum() - A["kt"].sum()) / A["kt"].sum())))
    # by family
    frows = []
    for f in FAMS:
        m = A["fam"] == f
        if not m.any():
            continue
        w_c, w_d, w_v = (per(parts[c] * m) for c in ("c", "d", "v"))
        Tf = per(A["kt"] * m)
        tot_f = per((A["kh"] - A["kt"]) * m)
        wrong = (~A["price"] & m).sum()
        frows.append([f, int(m.sum()), f"{100 * A['kt'][m].sum() / A['kt'].sum():.1f}", f"{100 * wrong / m.sum():.0f}", ci_str(*fb.ratio(tot_f, Tf, 100.0)), ci_str(*fb.ratio(w_c, Tf, 100.0)), ci_str(*fb.ratio(w_d, Tf, 100.0)),
                      ci_str(*fb.ratio(w_v, Tf, 100.0)), ci_str(*fb.ratio(tot_f, Tt, 100.0))])
        js[f"family|{f}"] = dict(items=int(m.sum()), share_of_true_kcal=float(A["kt"][m].sum() / A["kt"].sum()), wrong_name_share=float(wrong / m.sum()), pooled_signed=fb.ratio(tot_f, Tf, 100.0),
                                 kcal_per_gram_points=fb.ratio(w_c, Tf, 100.0), density_points=fb.ratio(w_d, Tf, 100.0), volume_points=fb.ratio(w_v, Tf, 100.0), points_of_plate_total=fb.ratio(tot_f, Tt, 100.0))
    return rows, frows, js, A


# ------------------------------------------------------------------------------------------------------------------------------ report: ladder
def per_family_ladder(V, P, arm, scenes):
    L = ladder_states(V, P, arm, scenes)
    A, rp = L["A"], L["repriced"]
    fb = fb_for(A["n"])
    kstates = {"as built": A["kh"], "true names": rp["kp"], "+ true volume": A["Vt"] * rp["rho"] * rp["cp"], "+ true density": A["Vt"] * A["rt"] * rp["cp"]}
    per = lambda w: np.bincount(A["sc"], weights=w, minlength=A["n"])
    rows, js = [], {}
    for f in FAMS:
        m = A["fam"] == f
        if not m.any():
            continue
        row, j = [f, int(m.sum()), f"{100 * A['kt'][m].sum() / A['kt'].sum():.1f}"], {}
        for lab, k in kstates.items():
            sg = fb.ratio(per(k * m), per(A["kt"] * m), 100.0, 1.0)
            ape = fb.item(100 * np.abs(k[m] / A["kt"][m] - 1), A["sc"][m])
            row.append(f"{sg[0]:+.1f} [{sg[1]:+.1f}, {sg[2]:+.1f}] / {ape[0]:.1f}")
            j[lab] = dict(pooled_signed=sg, item_median_ape=ape)
        rows.append(row)
        js[f] = j
    return md_table(["family", "items", "share of true kcal %"] + [f"{k}: pooled signed % [CI] / item median APE %" for k in kstates], rows), js


def mass_ladder(V, P, arm, item_ok, label):
    A = arrays(V, arm, V["scenes"], None, item_ok)
    rp = reprice_true(V, P, arm)
    mp = np.array([rp[k][0] for k in A["keys"]])
    fb = fb_for(A["n"])
    rho_p = mp / A["Vh"]
    defs = [("mass as built", A["mh"]), ("true names and assignment (re-priced)", mp), ("+ true volume", A["Vt"] * rho_p), ("volume error alone (true volume, density as built)", A["Vt"] * A["rh"]),
            ("density error alone (true density, volume as built)", A["Vh"] * A["rt"])]
    rows, js = [], {}
    for lab, m in defs:
        sg = 100 * (m / A["mt"] - 1)
        a, s = fb.item(np.abs(sg), A["sc"]), fb.item(sg, A["sc"])
        rows.append([lab, len(sg), ci_str(*a), ci_str(*s)])
        js[lab] = dict(n=len(sg), ape=a, signed=s)
    cc = 100 * (A["ch"] / A["ct"] - 1)
    a, s = fb.item(np.abs(cc), A["sc"]), fb.item(cc, A["sc"])
    rows.append(["kcal per gram error alone (c as built against the sheet)", len(cc), ci_str(*a), ci_str(*s)])
    js["kcal per gram alone"] = dict(n=len(cc), ape=a, signed=s)
    chan = {}
    for lab, sel in (("name right", A["price"]), ("name wrong", ~A["price"])):
        if sel.any():
            chan[lab] = dict(n=int(sel.sum()), mass_ape_median=float(np.median(np.abs(100 * (A["mh"][sel] / A["mt"][sel] - 1)))), density_ape_median=float(np.median(np.abs(100 * (A["rh"][sel] / A["rt"][sel] - 1)))),
                             kcal_per_g_ape_median=float(np.median(np.abs(cc[sel]))))
    js["wrong_name_channels"] = chan
    return md_table([f"{arm}: per-item quantity ({label})", "items", "median APE % [CI]", "median signed % [CI]"], rows), js


def cmd_ladder(V, P, out: Path) -> dict:
    js: dict = {"pop55_plates": len(V["pop55"]), "pop95_plates": len(V["pop95"])}
    md = ["# Per-plate calorie ladder on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)\n",
          "Source: `results/frozen/val/kcal_inputs.csv`, `kcal_scenes.csv`; code `pipeline/tools/agentdesign_val.py`. Truth = MetaFood3D sheet (its kcal per gram is the FNDDS row the table prices from: circular, optimistic). "
          "Per-plate = one value per scene; scene-clustered percentile bootstrap, B = 10000, seed 0. Signed = 100 (pred - true) / true of the plate total. 'LOO global factor' = median APE after removing the global bias "
          "estimated on the OTHER plates; its gain is paired. Population pop55 = the 55 scenes of the kcal population (no mass-suspect item; the table's per-plate columns); pop95 = all 95 scenes (sensitivity S7, mass-suspect items included).\n"]
    chk = pricing_checks(V, P)
    js["checks"] = chk
    md += ["## Checks of the pricing tool\n", "```", json.dumps(chk, indent=1), "```\n"]
    # as-built, all arms
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        rows, j = [], {}
        for arm in ARMS:
            A = arrays(V, arm, pop)
            r, jj = state_row(arm, signed(A, A["kh"]), fb_for(A["n"]))
            rows.append(r)
            j[arm] = jj
        md += [f"## As built, every arm ({nm}: {len(pop)} plates)\n", md_table(LAD_HDR, rows), ""]
        js[f"arms_{nm}"] = j
    # ladders
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        for arm in ("FROZEN1", "BASE"):
            m, j, _ = ladder_tables(V, P, arm, pop, f"Ladder {nm}")
            md += m
            js[f"ladder_{nm}_{arm}"] = j
    # with and without falafel
    fal_scenes = {s for s in V["scenes"] if "Falafel" in V["fam_scene"][s]}
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        nof = [s for s in pop if s not in fal_scenes]
        md += [f"## Without falafel ({nm})\n", f"Scenes with at least one falafel item: {sum(s in fal_scenes for s in pop)} of {len(pop)}; scenes without: {len(nof)}.\n"]
        js[f"falafel_split_{nm}"] = dict(scenes_with=sum(s in fal_scenes for s in pop), scenes_without=len(nof))
        for arm in ("FROZEN1", "BASE"):
            m, j, _ = ladder_tables(V, P, arm, nof, f"{nm}, scenes WITHOUT any falafel item")
            md += m
            js[f"nofalafel_scenes_{nm}_{arm}"] = j
            m, j, _ = ladder_tables(V, P, arm, pop, f"{nm}, falafel items removed from every plate (their true and predicted kcal; extras kept)", drop="Falafel")
            md += m
            js[f"falafel_items_removed_{nm}_{arm}"] = j
    # decomposition and families
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        for arm in ("FROZEN1", "BASE", "SEG", "NAM8"):
            rows, frows, j, A = decomposition(V, arm, pop)
            md += [f"## Decomposition of the signed error: {arm} ({nm}, pooled over {A['n']} plates, in points of the true kcal; scene-clustered CI)\n",
                   "Exact additive split (log-mean Divisia) of each item's (kcal pred - kcal true) into volume, density (pred mass / pred volume against true mass / true volume) and kcal-per-gram parts; name groups at the price level; "
                   "no item is missed in any arm (381 of 381 found).\n", md_table(["part", "items", "points of the pooled true kcal [CI]"], rows), "",
                   md_table(["family", "items", "share of true kcal %", "wrong-name items %", "family pooled signed % [CI]", "kcal-per-gram part (% of family kcal) [CI]", "density part [CI]", "volume part [CI]",
                             "contribution to the plate-total error (points) [CI]"], frows), ""]
            js[f"decomp_{nm}_{arm}"] = j
    for arm in ("FROZEN1", "BASE"):
        for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
            t, j = per_family_ladder(V, P, arm, pop)
            md += [f"## Ladder per food family: {arm} ({nm}; items pooled over plates; pooled signed % = sum pred / sum true - 1 inside the family)\n", t, ""]
            js[f"family_ladder_{nm}_{arm}"] = j
    # items: mass
    for arm in ("FROZEN1", "BASE"):
        for ok, lab in ((lambda x: not x["suspect"], "mass population: 335 items, not mass-suspect"), (None, "all 381 items")):
            t, j = mass_ladder(V, P, arm, ok, lab)
            md += [f"## Per-item mass ladder: {arm}, {lab}\n", t, "", f"Wrong-name channels (median APE %): {json.dumps(j['wrong_name_channels'])}\n"]
            js[f"mass_{arm}_{'335' if ok else '381'}"] = j
    # names
    rows, nm_js = [], {}
    for arm in ("FROZEN1", "SEG", "NAM8", "CAP", "BASE"):
        d = check_names_split(V, arm)
        nm_js[arm] = d
        rows.append([arm, d["items"], d["exact"], d["price"], d["exact_true_name_absent_from_plate"], d["exact_assignment_errors"], d["price_absent"], d["price_assignment_errors"]])
    md += ["## Name-set misses versus name-to-item assignment errors (all 381 items)\n", md_table(["arm", "items", "exact right", "price right", "exact: true name absent from the plate's names", "exact: present, wrong item",
                                                                                                    "price: absent", "price: wrong item"], rows), ""]
    js["naming_set_vs_assignment"] = nm_js
    # wrong-name cost, FROZEN1 vs ORN_T2 and re-priced
    A = arrays(V, "FROZEN1", V["pop55"])
    O = arrays(V, "ORN_T2", V["pop55"])
    ape = lambda a: np.abs(a["kh"] / a["kt"] - 1) * 100
    w = ~A["price"]
    js["wrong_name_cost_pop55"] = dict(n_wrong=int(w.sum()), n_right=int((~w).sum()), item_kcal_ape_median_wrong=float(np.median(ape(A)[w])), item_kcal_ape_median_right=float(np.median(ape(A)[~w])),
                                       extra_ape_vs_oracle_median_wrong=float(np.median((ape(A) - ape(O))[w])), extra_ape_vs_oracle_mean_wrong=float(np.mean((ape(A) - ape(O))[w])),
                                       extra_ape_vs_oracle_median_right=float(np.median((ape(A) - ape(O))[~w])))
    md += ["## Item-level cost of a wrong name (FROZEN1 against ORN_T2, same instances, pop55 items)\n", json.dumps(js["wrong_name_cost_pop55"]), ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "ladder_val95.md").write_text("\n".join(md) + "\n")
    (out / "ladder_val95.json").write_text(json.dumps(js, indent=1, default=_jd))
    return js


def _jd(o):
    if hasattr(o, "item"):
        return o.item()
    return str(o)


# ------------------------------------------------------------------------------------------------------------------------------ names: shortlist, questions, expected value
def parse_short(s: str):
    names, scores = [], []
    for part in s.split("|"):
        if not part:
            continue
        n, sc = part.rsplit(":", 1)
        names.append(n)
        scores.append(float(sc))
    return names, np.array(scores)


def oracle_kcal(V, P, arm) -> dict:
    """kcal of every item (key) when its name is made right: the chain's own oracle-name arm (FROZEN1: ORN_T2, SEG: ORN_T0, as the design study) else the item re-priced under its true name"""
    if arm in ORACLE_ARM:
        return {k: r["kh"] for k, r in V["recs"][ORACLE_ARM[arm]].items()}
    return {k: v[1] for k, v in reprice_true(V, P, arm).items()}


def candidates(V, P, arm, topk: int = 5) -> dict:
    """key -> dict(names, scores, kcal list under each of the top-k shortlist names (None without a table row)); the arm's own pricing geometry (kind, mass volume) carried by the Pricer"""
    out = {}
    for k, r in V["recs"][arm].items():
        names, sc = parse_short(r["shortlist"])
        names, sc = names[:topk], sc[:topk]
        out[k] = dict(names=names, scores=sc, kcal=[P.price(r, n)[1] for n in names], c=[P.c(n) for n in names])
    return out


def chosen_rank(r, c) -> int:
    from eval import cropname_core as CC
    lst = [CC.norm_name(n) for n in c["names"]]
    p = CC.norm_name(r["name"])
    return lst.index(p) + 1 if p in lst else len(lst) + 1


def exp_loss(r, c, tau=0.01, topk=5) -> float:
    idx = [i for i in range(min(topk, len(c["names"]))) if c["kcal"][i] is not None]
    if not idx:
        return 0.0
    w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
    w /= w.sum()
    return float(sum(w[j] * abs(r["kh"] - c["kcal"][i]) for j, i in enumerate(idx)))


def question_table(V, P, arm, scenes, alt, cand, with_scores: bool):
    A = arrays(V, arm, scenes)
    fb = fb_for(A["n"])
    rng = np.random.default_rng(0)
    rules = ["oracle", "largest_pred_kcal"] + (["smallest_margin", "lowest_chosen_rank", "largest_expected_loss"] if with_scores else []) + ["random"]
    per = {K: {r: [] for r in ["none"] + rules} for K in (1, 2)}
    for K in (1, 2):
        for si, s in enumerate(A["scenes"]):
            ii = np.where(A["sc"] == si)[0]
            T = A["T"][si]
            ex = A["extra"][si]
            cur = np.array([A["kh"][i] for i in ii])
            al = np.array([alt[A["keys"][i]] for i in ii])
            err = lambda a: abs(a.sum() + ex - T) / T * 100
            per[K]["none"].append(err(cur))
            a, left = cur.copy(), list(range(len(ii)))
            for _ in range(min(K, len(ii))):
                best = min(left, key=lambda j: err(np.where(np.arange(len(ii)) == j, al, a)))
                a[best] = al[best]
                left.remove(best)
            per[K]["oracle"].append(err(a))

            def pick(keyvals):
                order = sorted(range(len(ii)), key=lambda j: keyvals[j])[:K]
                a2 = cur.copy()
                a2[order] = al[order]
                return err(a2)

            per[K]["largest_pred_kcal"].append(pick([-cur[j] for j in range(len(ii))]))
            if with_scores:
                cs = [cand[A["keys"][i]] for i in ii]
                rs = [A["rec"][i] for i in ii]
                per[K]["smallest_margin"].append(pick([float(c["scores"][0] - c["scores"][1]) for c in cs]))
                per[K]["lowest_chosen_rank"].append(pick([(-chosen_rank(rs[j], cs[j]), -cur[j]) for j in range(len(ii))]))
                per[K]["largest_expected_loss"].append(pick([-exp_loss(rs[j], cs[j]) for j in range(len(ii))]))
            vals = []
            for _ in range(200):
                ch = rng.choice(len(ii), size=min(K, len(ii)), replace=False)
                a2 = cur.copy()
                a2[ch] = al[ch]
                vals.append(err(a2))
            per[K]["random"].append(float(np.mean(vals)))
    rows, js = [], {}
    base = np.array(per[1]["none"])
    rows.append([0, "none", ci_str(*fb.plate(base)), f"{base.mean():.1f}", "", "", "", ""])
    for K in (1, 2):
        orc = np.array(per[K]["oracle"])
        rnd = np.array(per[K]["random"])
        for r in rules:
            v = np.array(per[K][r])
            gm, gmean = fb.plate_diff(v, base, "median"), fb.plate_diff(v, base, "mean")
            vr = fb.plate_diff(v, rnd, "mean")
            share = 100 * (base.mean() - v.mean()) / (base.mean() - orc.mean())
            rows.append([K, r, ci_str(*fb.plate(v)), f"{v.mean():.1f}", ci_str(*gm), ci_str(*gmean), f"{share:.0f}", ci_str(*vr) if r not in ("random", "oracle") else ""])
            js[f"{K}|{r}"] = dict(ape=fb.plate(v), mean_ape=float(v.mean()), gain_median=gm, gain_mean=gmean, share_of_oracle_mean_gain_pct=float(share), mean_vs_random=vr)
    js["0|none"] = dict(ape=fb.plate(base), mean_ape=float(base.mean()))
    return md_table(["questions per plate", "which item is asked", "per-plate kcal APE median % [CI]", "mean APE %", "change in median APE (points) [CI]", "change in mean APE (points) [CI]",
                     "share of the oracle's mean gain %", "mean APE minus random's (points) [CI]"], rows), js, per


def flags_auroc(V, P, arm, cand):
    from eval import cropname_core as CC
    items = list(V["recs"][arm].items())
    wrong = np.array([not r["price"] for _, r in items])
    sig = {
        "small SigLIP 2 top-1 minus top-2 margin": np.array([-(cand[k]["scores"][0] - cand[k]["scores"][1]) for k, _ in items]),
        "chosen name sits low in the shortlist": np.array([chosen_rank(r, cand[k]) for k, r in items], dtype=float),
        "chooser overrode the retrieval top-1": np.array([CC.norm_name(cand[k]["names"][0]) != CC.norm_name(r["name"]) for k, r in items], dtype=float),
        "expected absolute kcal loss under the shortlist distribution": np.array([exp_loss(r, cand[k]) / r["kh"] for k, r in items]),
    }
    return {k: float(AD.auc(v[wrong], v[~wrong])) for k, v in sig.items()}, int(wrong.sum()), len(wrong)


def ev_pricing(V, P, arm, scenes, cand, topk=5, tau=0.01):
    from eval import cropname_core as CC
    A = arrays(V, arm, scenes)
    fb = fb_for(A["n"])
    acc = float(np.mean([r["price"] for r in V["recs"][arm].values()]))

    def raw(r, c):
        idx = [i for i in range(topk) if c["kcal"][i] is not None]
        if not idx:
            return r["kh"]
        w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
        w /= w.sum()
        return float(sum(w[j] * c["kcal"][i] for j, i in enumerate(idx)))

    def anchored(r, c, q):
        ch = CC.norm_name(r["name"])
        idx = [i for i in range(topk) if c["kcal"][i] is not None and CC.norm_name(c["names"][i]) != ch]
        if not idx:
            return r["kh"]
        w = np.exp((c["scores"][idx] - c["scores"][idx].max()) / tau)
        w /= w.sum()
        return q * r["kh"] + (1 - q) * float(sum(w[j] * c["kcal"][i] for j, i in enumerate(idx)))

    variants = [("chosen name (as built)", lambda r, c: r["kh"]), ("SigLIP 2 top-1 name priced alone", lambda r, c: r["kh"] if c["kcal"][0] is None else c["kcal"][0]),
                (f"expected kcal over the raw top-{topk} distribution (softmax, tau {tau})", raw)]
    for q in (round(acc, 2), 0.5, 0.71, 0.85):
        variants.append((f"anchored: chosen name keeps q = {q}" + (" (= this arm's price-level accuracy on VAL, not tuned)" if q == round(acc, 2) else ""), lambda r, c, q=q: anchored(r, c, q)))
    rows, js, sgs = [], {}, {}
    for lab, fn in variants:
        k = np.array([fn(r, cand[key]) for key, r in zip(A["keys"], A["rec"])])
        sg = signed(A, k)
        sgs[lab] = sg
        a, s = fb.plate(np.abs(sg)), fb.plate(sg)
        rows.append([lab, ci_str(*a), ci_str(*s), f"{np.abs(sg).mean():.1f}"])
        js[lab] = dict(ape=a, signed=s, mean_ape=float(np.abs(sg).mean()))
    base = np.abs(sgs[variants[0][0]])
    dl = {lab: dict(median=fb.plate_diff(np.abs(sg), base, "median"), mean=fb.plate_diff(np.abs(sg), base, "mean")) for lab, sg in sgs.items() if lab != variants[0][0]}
    return md_table(["pricing", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %"], rows), js, dl


def recall_tables(V, arm="FROZEN1"):
    """true name in the A5 top-10 per family, all 381 items (names need no true mass)"""
    items = list(V["recs"][arm].values())
    sidx = {s: i for i, s in enumerate(V["scenes"])}
    cl = np.array([sidx[r["scene"]] for r in items])
    fb = fb_for(len(V["scenes"]))
    cols = {"true name in top-10, exact %": np.array([r["in_exact"] for r in items], float), "true name in top-10, price %": np.array([r["in_price"] for r in items], float),
            "true name is the top candidate, exact %": np.array([(r["rank_exact"] == 1) for r in items], float), "final name right, exact %": np.array([r["exact"] for r in items], float),
            "final name right, price %": np.array([r["price"] for r in items], float)}
    fam = np.array([r["family"] for r in items])
    rows, js = [], {}
    for f in list(FAMS) + ["all"]:
        m = np.ones(len(items), bool) if f == "all" else fam == f
        row, j = [f, int(m.sum())], {}
        for lab, v in cols.items():
            ci = fb.item(100 * v[m], cl[m], "mean")
            row.append(ci_str(*ci))
            j[lab] = ci
        rows.append(row)
        js[f] = dict(items=int(m.sum()), **j)
    return md_table(["family", "items"] + list(cols), rows), js


def recall_8b(V, arm):
    """BASE / CAP / NAM8: the shipped 8B namer returns a free-text name set (no scores); does the set hold the true name?  (all 381 items)"""
    items = list(V["recs"][arm].values())
    sidx = {s: i for i, s in enumerate(V["scenes"])}
    cl = np.array([sidx[r["scene"]] for r in items])
    fb = fb_for(len(V["scenes"]))
    cols = {"true name in the 8B name set, exact %": np.array([r["n8_exact"] for r in items], float), "true name in the 8B name set, price %": np.array([r["n8_price"] for r in items], float),
            "final name right, exact %": np.array([r["exact"] for r in items], float), "final name right, price %": np.array([r["price"] for r in items], float)}
    fam = np.array([r["family"] for r in items])
    rows, js = [], {}
    for f in list(FAMS) + ["all"]:
        m = np.ones(len(items), bool) if f == "all" else fam == f
        row, j = [f, int(m.sum())], {}
        for lab, v in cols.items():
            ci = fb.item(100 * v[m], cl[m], "mean")
            row.append(ci_str(*ci))
            j[lab] = ci
        rows.append(row)
        js[f] = dict(items=int(m.sum()), **j)
    return md_table(["family", "items"] + list(cols), rows), js


def cmd_names(V, P, out: Path) -> dict:
    js: dict = {}
    md = ["# Naming ceilings on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)\n",
          "FROZEN1 = T2 capture, SAM 3 + A5 + A1. Shortlist = the A5 SigLIP 2 top-10 of the pass-A instance linked to the item by pixel overlap (`a5_*` columns of kcal_inputs.csv). The oracle-name kcal of an item is the "
          "ORN_T2 arm's kcal for the same item (as the design study); BASE has no oracle arm and no shortlist: re-priced true names. Intervals: scene-clustered, B = 10000, seed 0.\n"]
    t, j = recall_tables(V, "FROZEN1")
    md += ["## Recall of the true name in the A5 shortlist of FROZEN1, by family (all 381 items)\n", t, ""]
    js["recall_FROZEN1"] = j
    t, j = recall_tables(V, "SEG")
    md += ["## The same for SEG (stock capture)\n", t, ""]
    js["recall_SEG"] = j
    t, j = recall_8b(V, "BASE")
    md += ["## BASE: does the shipped 8B namer's name set hold the true name? (no shortlist, no scores)\n", t, ""]
    js["recall_8b_BASE"] = j
    cand = candidates(V, P, "FROZEN1")
    alt = oracle_kcal(V, P, "FROZEN1")
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        A = arrays(V, "FROZEN1", pop)
        fb = fb_for(A["n"])
        base = np.abs(signed(A, A["kh"]))
        ak = np.array([alt[k] for k in A["keys"]])
        in_e = np.array([r["in_exact"] for r in A["rec"]])
        in_p = np.array([r["in_price"] for r in A["rec"]])
        states = {"FROZEN1 as built": A["kh"], "perfect chooser, true name EXACT on the top-10 (others keep FROZEN1's name)": np.where(in_e, ak, A["kh"]),
                  "perfect chooser, price-equivalent name on the top-10": np.where(in_p, ak, A["kh"]), "oracle names and counts (ORN_T2)": ak}
        rows, jj = [], {}
        for lab, k in states.items():
            sg = signed(A, k, extra=None if lab != "oracle names and counts (ORN_T2)" else np.array([V["sc"][("ORN_T2", s)]["extra_k"] for s in A["scenes"]]))
            ape = np.abs(sg)
            gm, gmean = fb.plate_diff(ape, base, "median"), fb.plate_diff(ape, base, "mean")
            rows.append([lab, ci_str(*fb.plate(ape)), ci_str(*fb.plate(sg)), f"{ape.mean():.1f}", ci_str(*gm), ci_str(*gmean)])
            jj[lab] = dict(ape=fb.plate(ape), signed=fb.plate(sg), mean_ape=float(ape.mean()), gain_median=gm, gain_mean=gmean, share_items_with_oracle_kcal=float(np.mean(k != A["kh"])) if lab != "FROZEN1 as built" else 0.0)
        md += [f"## Plate kcal ceilings from naming, FROZEN1 ({nm}: {A['n']} plates)\n", md_table(["state", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "change in median APE (points) [CI]",
                                                                                                   "change in mean APE (points) [CI]"], rows), ""]
        js[f"ceilings_names_{nm}"] = jj
        t, jq, _ = question_table(V, P, "FROZEN1", pop, alt, cand, True)
        md += [f"## One or two user questions per plate, FROZEN1 ({nm}); the user states the true name of the asked item; every trigger of the design study\n", t, ""]
        js[f"questions_{nm}_FROZEN1"] = jq
        altb = oracle_kcal(V, P, "BASE")
        AB = arrays(V, "BASE", pop)
        fbb = fb_for(AB["n"])
        baseb = np.abs(signed(AB, AB["kh"]))
        akb = np.array([altb[k] for k in AB["keys"]])
        rows_b, jb = [], {}
        for lab, k in (("BASE as built", AB["kh"]), ("perfect chooser from the 8B name set, true name EXACT in it", np.where([r["n8_exact"] for r in AB["rec"]], akb, AB["kh"])),
                       ("perfect chooser from the 8B name set, price-equivalent name in it", np.where([r["n8_price"] for r in AB["rec"]], akb, AB["kh"])), ("true names (re-priced)", akb)):
            sg = signed(AB, k)
            ape = np.abs(sg)
            gm, gmean = fbb.plate_diff(ape, baseb, "median"), fbb.plate_diff(ape, baseb, "mean")
            rows_b.append([lab, ci_str(*fbb.plate(ape)), ci_str(*fbb.plate(sg)), f"{ape.mean():.1f}", ci_str(*gm), ci_str(*gmean)])
            jb[lab] = dict(ape=fbb.plate(ape), signed=fbb.plate(sg), mean_ape=float(ape.mean()), gain_median=gm, gain_mean=gmean)
        md += [f"## BASE: ceiling of a perfect chooser over the 8B namer's own name set ({nm}: {AB['n']} plates)\n", md_table(["state", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "change in median APE (points) [CI]",
                                                                                                                   "change in mean APE (points) [CI]"], rows_b), ""]
        js[f"ceilings_names_BASE_{nm}"] = jb
        t, jq, _ = question_table(V, P, "BASE", pop, altb, None, False)
        md += [f"## The same for BASE ({nm}): only the triggers that need no shortlist (BASE's namer returns a name set without scores)\n", t, ""]
        js[f"questions_{nm}_BASE"] = jq
        t, jev, dl = ev_pricing(V, P, "FROZEN1", pop, cand)
        md += [f"## Expected-value pricing over the A5 shortlist scores, FROZEN1 ({nm})\n", t, "", "Paired change against the chosen name (median / mean of per-plate APE, points [CI]): "
               + "; ".join(f"{k.split(':')[0][:48]}: {ci_str(*v['median'])} / {ci_str(*v['mean'])}" for k, v in dl.items()) + "\n"]
        js[f"expected_value_{nm}"] = dict(results=jev, delta=dl)
    au, nw, n = flags_auroc(V, P, "FROZEN1", cand)
    md += ["## Do cheap signals flag the price-wrong names of FROZEN1?\n", md_table(["signal", f"AUROC for the price-wrong names ({nw} of {n} items)"], [[k, f"{v:.2f}"] for k, v in au.items()]), ""]
    js["confidence_flags"] = dict(auroc=au, n_wrong=nw, n=n)
    out.mkdir(parents=True, exist_ok=True)
    (out / "names_val95.md").write_text("\n".join(md) + "\n")
    (out / "names_val95.json").write_text(json.dumps(js, indent=1, default=_jd))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ density rules and scale readings
def cmd_density(V, P, out: Path) -> dict:
    import food_ref as FR
    js: dict = {}
    md = ["# Density rules and scale readings on the 95-scene validation table (DEVELOPMENT data: nothing here is a test result)\n",
          "Density rules act at ORACLE names (ORN_T2 as built: the table's kcal per gram at the true name, the run's volume error stays in), as in `results/agentdesign/density_ceilings.md`: the candidate density value replaces the "
          "effective density (kcal = d x V_pred x c). Sources are read with the lexical search of `pipeline/tools/food_ref.py`; the oracle rows choose with the truth in view (upper bounds). Scale readings: per item the true mass replaces "
          "the predicted mass (kcal = m_true x c); per plate every predicted mass is multiplied by true total / predicted total (kcal of the whole plate, extras included, scaled by the same factor).\n"]
    T = FR.Tables(str(ROOT / "data"))
    srcs = ["hand_table", "hand_fao15", "fndds_cup", "ausnut", "fao_infoods"]
    names = sorted({r["true_name"] for r in V["recs"]["ORN_T2"].values()})
    cand_vals = {}
    for n in names:
        sr = AD.per_source_rows(T, n)
        per_src, rows_all = [], []
        for s in srcs:
            if s in sr:
                per_src.append(float(np.median([x["g_ml"] for _, x in sr[s]])))
                rows_all += [float(x["g_ml"]) for _, x in sr[s]]
                if s == "hand_table":
                    mat = sr[s][0][1].get("material_g_ml")
                    if mat:
                        per_src.append(float(mat))
                        rows_all.append(float(mat))
        cand_vals[n] = (per_src, rows_all)
    js["source_densities_by_true_name"] = {n: dict(per_source=v[0], all_rows=v[1]) for n, v in cand_vals.items()}
    # leave-one-asset-out per-name mean of the true density (items with a trusted true mass)
    pool = [r for r in V["recs"]["ORN_T2"].values() if not r["suspect"]]
    for pop, nm in ((V["pop55"], "pop55"), (V["pop95"], "pop95")):
        A = arrays(V, "ORN_T2", pop)
        fb = fb_for(A["n"])
        ref = np.abs(signed(A, A["kh"]))
        names_i = [r["true_name"] for r in A["rec"]]

        def loo(r):
            o = [x["rt"] for x in pool if x["true_name"] == r["true_name"] and x["asset"] != r["asset"]]
            return float(np.mean(o)) if o else np.nan

        d_loo = np.array([loo(r) for r in A["rec"]])
        d_med = np.array([np.median(cand_vals[n][0]) if cand_vals[n][0] else np.nan for n in names_i])
        d_sbest = np.array([min(cand_vals[n][0], key=lambda v, t=rt: abs(v / t - 1)) if cand_vals[n][0] else np.nan for n, rt in zip(names_i, A["rt"])])
        d_rbest = np.array([min(cand_vals[n][1], key=lambda v, t=rt: abs(v / t - 1)) if cand_vals[n][1] else np.nan for n, rt in zip(names_i, A["rt"])])
        rules = {"oracle names, pipeline table density (reference = ORN_T2 as built)": A["kh"], "true density of the item (D swap)": A["rt"] * A["Vh"] * A["ch"],
                 "leave-one-asset-out mean true density of the same name (a perfect per-name row)": np.where(np.isnan(d_loo), A["kh"], d_loo * A["Vh"] * A["ch"]),
                 "median over the sources' top rows (no choice made)": np.where(np.isnan(d_med), A["kh"], d_med * A["Vh"] * A["ch"]),
                 "oracle best SOURCE per item (optimistic)": np.where(np.isnan(d_sbest), A["kh"], d_sbest * A["Vh"] * A["ch"]),
                 "oracle best ROW among every returned row (very optimistic)": np.where(np.isnan(d_rbest), A["kh"], d_rbest * A["Vh"] * A["ch"])}
        rows, jj = [], {}
        for lab, k in rules.items():
            sg = signed(A, k)
            ape = np.abs(sg)
            gm, gmean = fb.plate_diff(ape, ref, "median"), fb.plate_diff(ape, ref, "mean")
            rows.append([lab, ci_str(*fb.plate(ape)), ci_str(*fb.plate(sg)), f"{ape.mean():.1f}", ci_str(*gm), ci_str(*gmean)])
            jj[lab] = dict(ape=fb.plate(ape), signed=fb.plate(sg), mean_ape=float(ape.mean()), gain_median=gm, gain_mean=gmean)
        md += [f"## Density rules at oracle names ({nm}: {A['n']} plates)\n", md_table(["density rule", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "change in median APE (points) [CI]",
                                                                                      "change in mean APE (points) [CI]"], rows), ""]
        js[f"density_rules_{nm}"] = jj
        # scale readings at as-built and oracle-name states
        rows, jj = [], {}
        for arm, lab0 in (("FROZEN1", "FROZEN1 as built"), ("BASE", "BASE as built"), ("ORN_T2", "oracle names (ORN_T2)")):
            B = arrays(V, arm, pop)
            base = np.abs(signed(B, B["kh"]))
            item = signed(B, B["mt"] * B["ch"])
            totk = np.bincount(B["sc"], weights=B["kh"], minlength=B["n"]) + B["extra"]
            totm = np.bincount(B["sc"], weights=B["mh"], minlength=B["n"]) + B["extra_m"]
            plate = 100 * (totk * (B["Tm"] / totm) - B["T"]) / B["T"]
            for lab, sg in ((lab0, signed(B, B["kh"])), (lab0 + " + one total-mass reading per plate", plate), (lab0 + " + per-item scale reading (true mass, table kcal per gram as built)", item)):
                ape = np.abs(sg)
                gm, gmean = fb.plate_diff(ape, base, "median"), fb.plate_diff(ape, base, "mean")
                rows.append([lab, ci_str(*fb.plate(ape)), ci_str(*fb.plate(sg)), f"{ape.mean():.1f}", ci_str(*gm), ci_str(*gmean)])
                jj[lab] = dict(ape=fb.plate(ape), signed=fb.plate(sg), mean_ape=float(ape.mean()), gain_median=gm, gain_mean=gmean)
        md += [f"## Scale readings ({nm}: {A['n']} plates)\n", md_table(["state", "per-plate kcal APE median % [CI]", "signed median % [CI]", "mean APE %", "change in median APE (points) [CI]", "change in mean APE (points) [CI]"], rows), ""]
        js[f"scale_{nm}"] = jj
    out.mkdir(parents=True, exist_ok=True)
    (out / "density_val95.md").write_text("\n".join(md) + "\n")
    (out / "density_val95.json").write_text(json.dumps(js, indent=1, default=_jd))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ comparison with the 21-plate study
def g(js, *path):
    for p in path:
        js = js[p]
    return js


def fmt3(v, nd=1):
    return ci_str(v[0], v[1], v[2], nd)


def cmd_compare(out: Path) -> dict:
    d_l = json.load(open(OUT / "ladder_dev21.json"))
    d_n = json.load(open(OUT / "names_dev21.json"))
    d_d = json.load(open(OUT / "density_ceilings.json"))
    v_l = json.load(open(OUT / "ladder_val95.json"))
    v_n = json.load(open(OUT / "names_val95.json"))
    v_d = json.load(open(OUT / "density_val95.json"))
    rows, js = [], {}

    def add(q, dev, val, val95=""):
        rows.append([q, dev, val, val95])
        js[q] = dict(dev21=dev, val55=val, val95=val95)

    L = lambda key, lab: d_l[key][lab]
    VA = lambda pop, lab, blk="cum": v_l[f"ladder_{pop}_FROZEN1"][blk][lab]
    pl = lambda j: f"{fmt3(j['ape'])}; mean {j['mean_ape']:.1f}"
    k_as = "as built"
    k_nm = "+ true names, counts and name-to-item assignment (every matched item re-priced under its true name)"
    add("FROZEN1 as built: per-plate APE median [CI]; mean", pl(L("cumulative", "FROZEN1 (as built, T2)") | dict(ape=L("cumulative", "FROZEN1 (as built, T2)")["ape_median"])), pl(VA("pop55", k_as)), pl(VA("pop95", k_as)))
    add("FROZEN1 as built: signed median [CI]", fmt3(L("cumulative", "FROZEN1 (as built, T2)")["signed_median"]), fmt3(VA("pop55", k_as)["signed"]), fmt3(VA("pop95", k_as)["signed"]))
    add("+ true names and counts (ORN_T2 / re-priced)", pl(L("cumulative", "+ oracle names and counts (ORN_T2: same masks, A1 assignment)") | dict(ape=L("cumulative", "+ oracle names and counts (ORN_T2: same masks, A1 assignment)")["ape_median"])),
        pl(VA("pop55", k_nm)), pl(VA("pop95", k_nm)))
    key_o = [k for k in v_l["ladder_pop55_FROZEN1"]["orn"] if k.endswith("as built (oracle names and counts through the chain; A1 assigns)")][0]
    add("   ORN_T2 itself", "see above", pl(v_l["ladder_pop55_FROZEN1"]["orn"][key_o]), pl(v_l["ladder_pop95_FROZEN1"]["orn"][key_o]))
    add("+ true volume as well", pl(L("cumulative", "+ true volume (V swap on ORN_T2)") | dict(ape=L("cumulative", "+ true volume (V swap on ORN_T2)")["ape_median"])), pl(VA("pop55", "+ true volume")), pl(VA("pop95", "+ true volume")))
    s1 = "single: true volume only (V swap on FROZEN1)"
    add("from FROZEN1, true volume only", fmt3(L("singles", s1)["ape_median"]), fmt3(VA("pop55", "true volume only", "single")["ape"]), fmt3(VA("pop95", "true volume only", "single")["ape"]))
    s2 = "single: true kcal per mL only (E swap on FROZEN1, predicted volume kept)"
    add("from FROZEN1, true kcal per mL only (density x kcal/g)", fmt3(L("singles", s2)["ape_median"]), fmt3(VA("pop55", "true density and kcal per gram only (true kcal per mL)", "single")["ape"]),
        fmt3(VA("pop95", "true density and kcal per gram only (true kcal per mL)", "single")["ape"]))
    add("from true names: only the volume error left", fmt3(d_l["ladder_true_names_complete_plates"]["results"]["all true except volume"]["ape"]) + " (16 plates)", fmt3(VA("pop55", "all true except volume (V as built)", "alltrue")["ape"]),
        fmt3(VA("pop95", "all true except volume (V as built)", "alltrue")["ape"]))
    add("from true names: only the density error left", fmt3(d_l["ladder_true_names_complete_plates"]["results"]["all true except density"]["ape"]) + " (16 plates)", fmt3(VA("pop55", "all true except density (names priced)", "alltrue")["ape"]),
        fmt3(VA("pop95", "all true except density (names priced)", "alltrue")["ape"]))
    add("from true names: only the kcal-per-gram error left", fmt3(d_l["ladder_true_names_complete_plates"]["results"]["all true except kcal per gram"]["ape"]) + " (16 plates)", fmt3(VA("pop55", "all true except kcal per gram (names priced)", "alltrue")["ape"]),
        fmt3(VA("pop95", "all true except kcal per gram (names priced)", "alltrue")["ape"]))
    add("bias share of the mean square, FROZEN1 as built (%)", f"{100 * L('cumulative', 'FROZEN1 (as built, T2)')['bias_share_of_mean_square']:.0f}", f"{100 * VA('pop55', k_as)['bias_share']:.0f}", f"{100 * VA('pop95', k_as)['bias_share']:.0f}")
    add("APE after one LOO global factor, FROZEN1 (median)", f"{L('cumulative', 'FROZEN1 (as built, T2)')['ape_after_loo_global_factor']:.1f}", f"{VA('pop55', k_as)['ape_after_loo_global_factor']:.1f} (gain {fmt3(VA('pop55', k_as)['global_factor_gain'])})",
        f"{VA('pop95', k_as)['ape_after_loo_global_factor']:.1f} (gain {fmt3(VA('pop95', k_as)['global_factor_gain'])})")
    add("BASE as built: per-plate APE median [CI]; signed", f"{fmt3(L('other', 'BASE (shipped chain, stock capture)')['ape_median'])}; {L('other', 'BASE (shipped chain, stock capture)')['signed_median'][0]:.1f}",
        f"{fmt3(v_l['ladder_pop55_BASE']['cum'][k_as]['ape'])}; {v_l['ladder_pop55_BASE']['cum'][k_as]['signed'][0]:.1f}", f"{fmt3(v_l['ladder_pop95_BASE']['cum'][k_as]['ape'])}; {v_l['ladder_pop95_BASE']['cum'][k_as]['signed'][0]:.1f}")
    add("APE after one LOO global factor, BASE (median)", f"{L('other', 'BASE (shipped chain, stock capture)')['ape_after_loo_global_factor']:.1f}", f"{v_l['ladder_pop55_BASE']['cum'][k_as]['ape_after_loo_global_factor']:.1f}",
        f"{v_l['ladder_pop95_BASE']['cum'][k_as]['ape_after_loo_global_factor']:.1f}")
    nv = v_l["naming_set_vs_assignment"]["FROZEN1"]
    nd = d_l["naming_set_vs_assignment"]["FROZEN1"]
    add("FROZEN1 names exact / price-equivalent (items)", f"{nd['exact']} / {nd['price']} of {nd['items']}", f"{nv['exact']} / {nv['price']} of {nv['items']}", "")
    add("FROZEN1 true name absent from the plate's names / on the wrong item (exact, items)", f"{nd['name_set_misses_exact']} / {nd['assignment_errors_exact']}", f"{nv['exact_true_name_absent_from_plate']} / {nv['exact_assignment_errors']}", "")
    wc = d_l["wrong_name_cost"]
    vc = v_l["wrong_name_cost_pop55"]
    add("extra item kcal APE of a price-wrong name against the oracle name (median; mean, points)", f"{wc['extra_ape_vs_oracle_name_median_wrong']:.1f}; {wc['extra_ape_vs_oracle_name_mean_wrong']:.1f}",
        f"{vc['extra_ape_vs_oracle_median_wrong']:.1f}; {vc['extra_ape_vs_oracle_mean_wrong']:.1f}", "")
    # ceilings
    cd = d_n["ceiling_true_name_in_top10_and_chosen"]["exact"]
    cv = v_n["ceilings_names_pop55"]
    cv95 = v_n["ceilings_names_pop95"]
    kp = "perfect chooser, true name EXACT on the top-10 (others keep FROZEN1's name)"
    add("top-10 recall of the true name, exact (items)", f"{100 * g(d_n, 'recall_n5', '10', 'exact'):.1f} %", fmt3(v_n["recall_FROZEN1"]["all"]["true name in top-10, exact %"]) + " %", "")
    add("perfect chooser on the top-10: per-plate APE median [CI]; mean", pl(dict(ape=cd["ape"], mean_ape=cd["mean_ape"])), pl(cv[kp]), pl(cv95[kp]))
    ev0 = d_n["expected_value"]["results"]["FROZEN1 chosen name (MiniCPM-V over the top-10)"]
    add("   change in median / mean APE (points)", f"{cd['ape'][0] - ev0['ape'][0]:.1f} / {cd['mean_ape'] - ev0['mean_ape']:.1f}", f"{fmt3(cv[kp]['gain_median'])} / {fmt3(cv[kp]['gain_mean'])}", f"{fmt3(cv95[kp]['gain_median'])} / {fmt3(cv95[kp]['gain_mean'])}")
    ko = "oracle names and counts (ORN_T2)"
    add("perfect names (ORN_T2): change in median / mean APE (points)", f"{L('cumulative', '+ oracle names and counts (ORN_T2: same masks, A1 assignment)')['ape_median'][0] - L('cumulative', 'FROZEN1 (as built, T2)')['ape_median'][0]:.1f} / "
        f"{L('cumulative', '+ oracle names and counts (ORN_T2: same masks, A1 assignment)')['mean_ape'] - L('cumulative', 'FROZEN1 (as built, T2)')['mean_ape']:.1f}", f"{fmt3(cv[ko]['gain_median'])} / {fmt3(cv[ko]['gain_mean'])}", f"{fmt3(cv95[ko]['gain_median'])} / {fmt3(cv95[ko]['gain_mean'])}")
    qd = d_n["questions"]["results"]
    qv, qv95 = v_n["questions_pop55_FROZEN1"], v_n["questions_pop95_FROZEN1"]
    for K in ("1", "2"):
        gain_or = qd[K]["none"][3] - qd[K]["oracle"][3]
        for rule in ("oracle", "largest_pred_kcal", "smallest_margin", "lowest_chosen_rank", "largest_expected_loss", "random"):
            a = qd[K][rule]
            dsh = 100 * (qd[K]["none"][3] - a[3]) / gain_or
            v1, v2 = qv[f"{K}|{rule}"], qv95[f"{K}|{rule}"]
            add(f"{K} question(s), {rule}: median APE [CI]; mean; change in mean [CI]; share of the oracle's mean gain",
                f"{a[0]:.1f} [{a[1]:.1f}, {a[2]:.1f}]; {a[3]:.1f}; {a[3] - qd[K]['none'][3]:+.1f}; {dsh:.0f} %",
                f"{fmt3(v1['ape'])}; {v1['mean_ape']:.1f}; {fmt3(v1['gain_mean'])}; {v1['share_of_oracle_mean_gain_pct']:.0f} %",
                f"{fmt3(v2['ape'])}; {v2['mean_ape']:.1f}; {fmt3(v2['gain_mean'])}; {v2['share_of_oracle_mean_gain_pct']:.0f} %")
    add("trigger AUROC for price-wrong names: margin / chosen rank / overrode top-1 / expected loss", " / ".join(f"{v:.2f}" for v in d_n["confidence_flags"]["auroc"].values()), " / ".join(f"{v:.2f}" for v in v_n["confidence_flags"]["auroc"].values()), "")
    dd = d_d["plates_at_oracle_names"]
    dv, dv95 = v_d["density_rules_pop55"], v_d["density_rules_pop95"]
    pairs = [("true density of the item (D swap)", "true density of the object (D swap: m = rho_true V_hat)"),
             ("leave-one-asset-out mean true density of the same name (a perfect per-name row)", "LOO category mean true density (a perfect per-name row from 1-2 other objects)"),
             ("median over the sources' top rows (no choice made)", "median over the sources' top rows (no choice made)"), ("oracle best SOURCE per item (optimistic)", "oracle best SOURCE per item (optimistic)"),
             ("oracle best ROW among every returned row (very optimistic)", "oracle best ROW among every returned row (very optimistic)")]
    refd = dd["oracle names, pipeline table density and kind rules (reference)"]["mean_ape"]
    for kv, kd in pairs:
        add(f"density rule at oracle names: {kv[:60]} (mean APE; change vs table, points)", f"{dd[kd]['mean_ape']:.1f} ({dd[kd]['mean_ape'] - refd:+.1f})", f"{dv[kv]['mean_ape']:.1f} ({fmt3(dv[kv]['gain_mean'])})", f"{dv95[kv]['mean_ape']:.1f} ({fmt3(dv95[kv]['gain_mean'])})")
    sd = v_d["scale_pop55"]
    sd95 = v_d["scale_pop95"]
    add("scale: one total mass reading per plate at oracle names (mean APE; median APE)", f"{dd['one total mass reading']['mean_ape']:.1f}; {dd['one total mass reading']['ape'][0]:.1f}", f"{sd['oracle names (ORN_T2) + one total-mass reading per plate']['mean_ape']:.1f}; {sd['oracle names (ORN_T2) + one total-mass reading per plate']['ape'][0]:.1f}",
        f"{sd95['oracle names (ORN_T2) + one total-mass reading per plate']['mean_ape']:.1f}; {sd95['oracle names (ORN_T2) + one total-mass reading per plate']['ape'][0]:.1f}")
    kk = "oracle names (ORN_T2) + per-item scale reading (true mass, table kcal per gram as built)"
    add("scale: per-item reading at oracle names (mean APE; median APE)", f"{dd['per-item scale reading (m = true mass, table kcal per gram)']['mean_ape']:.1f}; {dd['per-item scale reading (m = true mass, table kcal per gram)']['ape'][0]:.1f}", f"{sd[kk]['mean_ape']:.1f}; {sd[kk]['ape'][0]:.1f}",
        f"{sd95[kk]['mean_ape']:.1f}; {sd95[kk]['ape'][0]:.1f}")
    for arm in ("FROZEN1", "BASE"):
        for lab in (" + one total-mass reading per plate", " + per-item scale reading (true mass, table kcal per gram as built)"):
            k = f"{arm} as built" + lab
            add(f"scale on the automatic arm: {k} (median APE [CI]; mean)", "not computed in the 21-plate study", f"{fmt3(sd[k]['ape'])}; {sd[k]['mean_ape']:.1f}", f"{fmt3(sd95[k]['ape'])}; {sd95[k]['mean_ape']:.1f}")
    ed = d_n["expected_value"]["results"]
    ev = v_n["expected_value_pop55"]["results"]
    ev95 = v_n["expected_value_pop95"]["results"]
    ev_keys = [k for k in ev if k.startswith("expected kcal over")][0]
    add("expected-value pricing, raw top-5 softmax: per-plate APE median [CI]; mean", pl(dict(ape=ed["expected kcal over the raw top-5 distribution (softmax, tau 0.01)"]["ape"], mean_ape=ed["expected kcal over the raw top-5 distribution (softmax, tau 0.01)"]["mean_ape"])),
        pl(ev[ev_keys]), pl(ev95[ev_keys]))
    add("expected-value pricing, chosen name as built (reference)", pl(dict(ape=ed["FROZEN1 chosen name (MiniCPM-V over the top-10)"]["ape"], mean_ape=ed["FROZEN1 chosen name (MiniCPM-V over the top-10)"]["mean_ape"])), pl(ev["chosen name (as built)"]), pl(ev95["chosen name (as built)"]))
    md = ["# 21-plate design study against the 95-scene validation table (both DEVELOPMENT data)\n",
          "Left: `results/agentdesign/{ladder_dev21,names_dev21,density_ceilings}.json` (21 plates, 66 items, 25 foods; the plates helped choose FROZEN-1's parts); middle: the 55 plates of the kcal population of the validation table "
          "(226 items, five families); right: all 95 validation scenes (sensitivity, mass-suspect items included). Intervals scene-clustered, B = 10000, seed 0. Rows marked 'change' are paired against the same table's as-built state. "
          "Triggers of the 21-plate study were looked at on those plates; on the validation table they are applied unchanged.\n", md_table(["quantity", "21 development plates", "VAL: 55 plates (kcal population)", "VAL: all 95 scenes"], rows), ""]
    out.mkdir(parents=True, exist_ok=True)
    (out / "compare_val95_dev21.md").write_text("\n".join(md) + "\n")
    (out / "compare_val95_dev21.json").write_text(json.dumps(js, indent=1, default=_jd))
    return js


# ------------------------------------------------------------------------------------------------------------------------------ self test and main
def selftest() -> None:
    V = load_val()
    # 1. headline per-plate numbers of results/frozen/val/summary.md (median APE and signed) on the 55 scenes of the kcal population
    exp = {"BASE": (53.0, -50.5), "CAP": (52.5, -49.4), "SEG": (27.4, -22.1), "FROZEN1": (26.3, -22.7), "NAM8": (47.7, -45.2), "GTM_T0": (9.8, 5.4), "GTM_T2": (7.6, 2.3), "ORN_T0": (8.7, 4.4), "ORN_T2": (7.5, 1.2)}
    for arm, (a, s) in exp.items():
        A = arrays(V, arm, V["pop55"])
        sg = signed(A, A["kh"])
        assert abs(np.median(np.abs(sg)) - a) < 0.06 and abs(np.median(sg) - s) < 0.06, (arm, np.median(np.abs(sg)), np.median(sg), a, s)
        scorer = np.array([V["sc"][(arm, sc_)]["tot_k_sgn"] for sc_ in A["scenes"]])
        assert np.allclose(sg, scorer, atol=1e-6), arm                       # equals the scorer's per-plate signed error plate by plate
    assert len(V["pop55"]) == 55 and len(V["pop95"]) == 95
    # 2. the fast bootstrap equals agentdesign_analysis.Boot
    A = arrays(V, "FROZEN1", V["pop55"])
    sg = signed(A, A["kh"])
    ref = AD.Boot(A["n"], B=500).stat([np.array([v]) for v in np.abs(sg)])
    fb = FastBoot(A["n"], B=500)
    got = fb.plate(np.abs(sg))
    assert np.allclose(ref, got), (ref, got)
    its = arrays(V, "FROZEN1", V["scenes"])
    per = [np.array([100 * abs(k / t - 1) for k, t, s in zip(its["kh"], its["kt"], its["sc"]) if s == i]) for i in range(its["n"])]
    fb2 = FastBoot(its["n"], B=500)
    r1 = AD.Boot(its["n"], B=500).stat(per)
    r2 = fb2.item(100 * np.abs(its["kh"] / its["kt"] - 1), its["sc"])
    assert np.allclose(r1, r2), (r1, r2)
    r3 = AD.Boot(its["n"], B=500).stat(per, np.mean)
    assert np.allclose(r3, fb2.item(100 * np.abs(its["kh"] / its["kt"] - 1), its["sc"], "mean"))
    # 3. the decomposition adds up; rungs end at the truth; the all-true state has zero error
    P = Pricer()
    L = ladder_states(V, P, "FROZEN1", V["pop55"])
    assert np.allclose(L["cum"]["+ true kcal per gram (= the truth; extras left)"], 100 * L["A"]["extra"] / L["A"]["T"], atol=1e-6)
    lmdi_parts(L["A"])
    chk = pricing_checks(V, P)
    for src, orn in ORACLE_ARM.items():
        d = chk[f"{src}_repriced_at_{orn}_names_vs_{orn}_kcal"]
        assert d["equal_1e6"] == d["items_same_instance_and_volume"] >= 370, d
    print("selftest ok", json.dumps({k: v for k, v in chk.items() if "repriced" in k}))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["all", "ladder", "names", "density", "compare", "selftest"])
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.cmd == "selftest":
        selftest()
        return 0
    V = load_val()
    P = Pricer()
    done = []
    if a.cmd in ("all", "ladder"):
        cmd_ladder(V, P, out)
        done.append("ladder")
    if a.cmd in ("all", "names"):
        cmd_names(V, P, out)
        done.append("names")
    if a.cmd in ("all", "density"):
        cmd_density(V, P, out)
        done.append("density")
    if a.cmd in ("all", "compare"):
        cmd_compare(out)
        done.append("compare")
    print("done:", ", ".join(done))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
