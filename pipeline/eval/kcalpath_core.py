"""Core of the kcal-path study (docs/KCAL_PATHS.md): per-item context, the pricing paths P1, P2, P5, P7 (+ P6 composite injection), metrics. CPU only.

Definitions are in docs/KCAL_PATHS.md, written before any scoring. Imports (does not edit) foodscan matching / nutrition / density code.
Everything here is a pure function of (name, volume, footprint, height) and the reference tables; no truth enters a path.
"""
from __future__ import annotations

import csv
import math
import re
import statistics
from functools import lru_cache
from pathlib import Path

import numpy as np

KP = Path("/tmp/kcalpath")                    # tables built by tools/kcalpath_tables.py
BULK_KINDS = ("pile", "pieces", "solid")      # RULE_BY_KIND == bulk (kept in sync below)
UNIT_KINDS = ("single", "pieces")             # P5 qualifies only discrete-item kinds
ND_LO, ND_HI = 0.2, 1.6


# ---------------------------------------------------------------------------------------------- tables
@lru_cache(maxsize=1)
def _kcalml():
    """code -> dict(src -> list[kcal_per_ml]) from /tmp/kcalpath/kcal_per_ml.csv ; strict rows only for the secondary sources."""
    out: dict = {}
    f = KP / "kcal_per_ml.csv"
    if not f.exists():
        raise SystemExit(f"{f} missing: run tools/kcalpath_tables.py build (see its docstring)")
    for r in csv.DictReader(open(f)):
        if r["source"] != "fndds_cup" and r["strict"] != "1":
            continue
        out.setdefault(r["food_code"], {}).setdefault(r["source"], []).append(float(r["kcal_per_ml"]))
    return out


def kcal_per_ml_for(code: str | None, sources=("fndds_cup",)) -> tuple[float | None, str | None]:
    """P2 table lookup for a FNDDS code: median kcal/mL over the requested sources, first source that has the code wins (primary: fndds_cup)."""
    if not code:
        return None, None
    d = _kcalml().get(str(code))
    if not d:
        return None, None
    for s in sources:
        if s in d:
            return float(statistics.median(d[s])), s
    return None, None


@lru_cache(maxsize=1)
def _portions():
    out: dict = {}
    f = KP / "fndds_portions.csv"
    if not f.exists():
        raise SystemExit(f"{f} missing: run tools/kcalpath_tables.py build")
    for r in csv.DictReader(open(f)):
        out.setdefault(r["food_code"], []).append(dict(desc=r["portion_description"], amt=float(r["amount"]) if r["amount"] else None, g=float(r["gram_weight"]), cls=r["class"]))
    return out


def unit_portion(code: str | None) -> tuple[float | None, str | None]:
    """grams of ONE unit (per-amount weight of a small/medium/large/slice/piece ... portion): 'medium' if present, else the median over unit portions. (g, description)."""
    if not code:
        return None, None
    ps = [p for p in _portions().get(str(code), []) if p["cls"] == "unit" and p["amt"]]
    if not ps:
        return None, None
    med = [p for p in ps if "medium" in p["desc"].lower()]
    use = med or ps
    return float(statistics.median(p["g"] / p["amt"] for p in use)), ("medium" if med else "median of unit portions") + ": " + use[0]["desc"]


def portion_prior(code: str | None) -> float | None:
    """P7 prior centre: median gram weight of one unit portion; if the code has none, median weight of its 'cup'-class portions with amount 0.5-2 (a serving); else None."""
    g, _ = unit_portion(code)
    if g:
        return g
    ps = [p["g"] / p["amt"] for p in _portions().get(str(code), []) if p["cls"] == "volume" and p["amt"] and 0.5 <= p["amt"] <= 2]
    return float(statistics.median(ps)) if ps else None


# ---------------------------------------------------------------------------------------------- per-name context
_CONTENT_DROP = {"nfs", "ns", "the", "a", "an", "of", "on", "in", "with", "and", "or", "to", "for", "over", "at", "from", "fresh"}


def is_strict(name: str, code: str | None, N, M) -> bool:
    """STRICT kcal match (definition, docs/KCAL_PATHS.md): the matched FNDDS entry exists, was not built as a composite, and EVERY content word of the query
    (after part-word stripping, alias folding, shape words removed) is in the entry's description (same head noun and no missing modifier), and when the
    query names a preparation state the entry has a compatible one (raw vs cooked-family)."""
    if not code:
        return False
    ent = N.fndds_by_code(code)
    if not ent:
        return False
    q = [w for w in N._toks(M.strip_parts(name), alias=True) if w not in N._SHAPE_WORDS and w not in _CONTENT_DROP and w != ","]
    if not q:
        return False
    e = set(N._toks(ent["matched"], alias=True))
    if not set(q) <= e:
        return False
    qs, es = M.state_of(set(q)), M.state_of(e)
    if qs and es and not (qs & es or (qs & M.COOKED_WORDS and es & M.COOKED_WORDS)):
        return False
    return True


class CtxFactory:
    """caches the per-name resolution (matching, density kind, strictness) so a scene with many items resolves each name once."""

    def __init__(self, e1, N, M, dt):
        self.args, self.cache = (e1, N, M, dt), {}

    def get(self, name, fp=None, hh=None):
        c = self.cache.get(name)
        if c is None:
            c = self.cache[name] = Ctx(name, None, None, *self.args)
        return c.geom(fp, hh)


class Ctx:
    """everything the paths need for one (name, geometry): resolved name, kcal/100 g, FNDDS code, strictness flags, density kind / rule."""

    def __init__(self, name, fp, hh, e1, N, M, dt):
        self.N, self.M, self.dt = N, M, dt
        n = e1.eff(name)
        self.name, self.generic = n, n == "food"
        self.fp, self.hh = fp, hh
        if self.generic:
            nut = N.generic_per100g()
            self.code = None
        else:
            nut = N.local_per100g(n) or N.generic_per100g()
            self.code = nut.get("food_code")
        self.k100 = nut["kcal"]
        self.kind, _ = dt.infer_kind(n, None)
        self.rule = dt.RULE_BY_KIND[self.kind]
        row, self.dmethod, self.dconf = dt.default_table().match(n, self.kind) if not self.generic else (None, "global", 0.2)
        self.kstrict = (not self.generic) and nut.get("food_code") is not None and is_strict(n, self.code, N, M) and "composite" not in str(nut.get("source", ""))
        self.dstrict = self.dmethod in ("exact", "synonym", "contain")
        self.strict = bool(self.kstrict and self.dstrict)
        self.unit_g, self.unit_desc = unit_portion(self.code) if self.kstrict else (None, None)
        self.unit_ok = bool(self.unit_g) and self.kind in UNIT_KINDS

    def geom(self, fp, hh):
        """shallow copy with another footprint / height (the name-level resolution is kept)."""
        import copy
        c = copy.copy(self)
        c.fp, c.hh = fp, hh
        return c

    # --- volumes ---------------------------------------------------------------------------------
    def vol_eff(self, v: float) -> float:
        """the volume the pipeline multiplies by its density: envelope (bulk rule) or solid estimate (solid rule), same rules as dt.estimate_mass."""
        env = v * self.dt.ENVELOPE_RATIO["single"] if self.kind == "single" else v     # eval.mass_budget.carved_mass_volume
        return env if self.rule == "bulk" else env / self.dt.ENVELOPE_RATIO[self.kind]

    def p1_mass(self, v: float) -> float:
        env = v * self.dt.ENVELOPE_RATIO["single"] if self.kind == "single" else v
        return self.dt.estimate_mass(self.name, self.kind, env, self.fp, self.hh)["mass_g"]

    def thin(self, v: float) -> bool:
        env = v * self.dt.ENVELOPE_RATIO["single"] if self.kind == "single" else v
        return self.dt.estimate_mass(self.name, self.kind, env, self.fp, self.hh)["mass_rule"] == "thin_layer"


# ---------------------------------------------------------------------------------------------- paths
def price(ctx: Ctx, v: float, conv: str, *, alpha: float = 1.0, lam: float = 0.0, tau: float = 0.0, p2_sources=("fndds_cup",), comp: dict | None = None) -> dict:
    """kcal of one item at volume v (the pipeline's carved volume, or the GT volume).
    conv:  P1  chain: mass = bulk/material density(name, kind rules) x volume ; kcal = mass x kcal/100 g
           P2  direct: kcal = effective volume x kcal/mL(code) from the cup-density table; no strict table entry or thin layer -> P1
           P5  unit/count: strict match + unit portion + discrete kind -> mass = unit_g^(1-alpha) x (P1 mass)^alpha (alpha=0: count x portion weight; alpha=1: P1) ; else P1
    P7 (lam>0): shrink ln mass towards ln(portion prior) by weight lam, applied only when |ln mass - ln prior| > tau ; needs a prior for the matched code
    comp: P6 composite for this item {d: bulk g/mL, k100: kcal/100 g, e: kcal/mL}; replaces the table density / kcal / kcal-per-mL
    Returns dict(kcal, mass, k100, used) with used = the path actually applied (fallbacks are reported, never silent)."""
    k100 = comp["k100"] if comp else ctx.k100
    used = conv
    if comp and ctx.rule == "solid":
        # solid-rule kinds (one whole item, topping): the P6 density is a heap (cup) density, the wrong quantity for a solid body measured by its volume;
        # keep the table's material-density mass and take only kcal/100 g from the composite (Amendment 1, docs/KCAL_PATHS.md)
        mass = ctx.p1_mass(v)
        return dict(kcal=mass * k100 / 100, mass=mass, k100=k100, used="P1+P6k")
    if comp:
        ve = ctx.vol_eff(v)
        mass = comp["d"] * ve
        if conv == "P2":
            kcal = ve * comp["e"]
            mass = kcal / (k100 / 100) if k100 else mass
        else:
            kcal = mass * k100 / 100
            used = "P1" if conv != "P1" else conv
        return dict(kcal=kcal, mass=mass, k100=k100, used=used + "+P6")
    if conv == "P2":
        e, src = kcal_per_ml_for(ctx.code, p2_sources) if ctx.kstrict else (None, None)
        if e is None or ctx.thin(v):
            used, mass = "P1", ctx.p1_mass(v)
            kcal = mass * k100 / 100
        else:
            kcal = ctx.vol_eff(v) * e
            mass = kcal / (k100 / 100) if k100 else float("nan")
            used = "P2:" + src
    elif conv == "P5" and ctx.unit_ok and not ctx.thin(v):
        m1 = ctx.p1_mass(v)
        mass = ctx.unit_g ** (1 - alpha) * m1 ** alpha if m1 > 0 else ctx.unit_g
        kcal = mass * k100 / 100
        used = "P5"
    else:
        used = "P1" if conv in ("P1", "P5") else conv
        mass = ctx.p1_mass(v)
        kcal = mass * k100 / 100
    if lam > 0 and ctx.kstrict:
        mu = portion_prior(ctx.code)
        if mu and mass > 0 and abs(math.log(mass / mu)) > tau:
            new = math.exp((1 - lam) * math.log(mass) + lam * math.log(mu))
            kcal *= new / mass
            mass = new
            used += "+P7"
    return dict(kcal=kcal, mass=mass, k100=k100, used=used)


def ape(x, y):
    return 100 * abs(x / y - 1) if y else float("nan")


# ---------------------------------------------------------------------------------------------- statistics
def boot_median(x, cats, n=2000, seed=0):
    """(median, lo, hi) category-cluster bootstrap CI of the median (NaN dropped)."""
    x, cats = np.asarray(x, float), np.asarray(cats)
    m = ~np.isnan(x)
    x, cats = x[m], cats[m]
    if not len(x):
        return float("nan"), float("nan"), float("nan")
    u = sorted(set(cats))
    idx = {c: np.where(cats == c)[0] for c in u}
    rng = np.random.default_rng(seed)
    d = [np.median(x[np.concatenate([idx[c] for c in rng.choice(u, len(u))])]) for _ in range(n)]
    return float(np.median(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def paired_diff(a, b, cats, n=2000, seed=0):
    """median(a)-median(b) on items where both finite; (diff, lo, hi, n pairs). Clustered paired bootstrap (resample categories, keep pairs)."""
    a, b, cats = np.asarray(a, float), np.asarray(b, float), np.asarray(cats)
    m = ~(np.isnan(a) | np.isnan(b))
    a, b, cats = a[m], b[m], cats[m]
    if not len(a):
        return float("nan"), float("nan"), float("nan"), 0
    u = sorted(set(cats))
    idx = {c: np.where(cats == c)[0] for c in u}
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(n):
        ii = np.concatenate([idx[c] for c in rng.choice(u, len(u))])
        d.append(np.median(a[ii]) - np.median(b[ii]))
    return float(np.median(a) - np.median(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)), int(m.sum())


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = ~(np.isnan(x) | np.isnan(y))
    if m.sum() < 5:
        return float("nan")
    rx, ry = np.argsort(np.argsort(x[m])), np.argsort(np.argsort(y[m]))
    return float(np.corrcoef(rx, ry)[0, 1])
