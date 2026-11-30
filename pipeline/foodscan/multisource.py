"""Z3 multi-source density (results/mass_model/ZEROSHOT_PREREG.md): measured volume-measure densities from USDA FNDDS household-measure portion weights
(data/density/fndds_cup_density.csv) and the AUSNUT 2023 density column (data/density/ausnut_density.csv), matched to a name ONLY by the existing L1
FNDDS lexical matcher's exact-head rule: the top-ranked entry's head tokens must equal the query's core tokens. Used at matching levels L1z / L1dz / L1zf.
"""
from __future__ import annotations

import csv
import math
from functools import lru_cache
from pathlib import Path

from . import matching as M
from . import nutrition as N

D = Path(__file__).resolve().parents[2] / "data" / "density"


def core_tokens(name: str) -> list[str]:
    """The query tokens `nutrition.fndds_ranked` matches on (same L1 stripping, aliasing and shape-word removal)."""
    q = N._toks(M.strip_parts(name), alias=True)
    qstate = M.state_of(q) if M.at_least("L3") else set()
    core = [w for w in q if w not in N._SHAPE_WORDS and not (qstate and w in M.STATE)]
    return core or q


@lru_cache(maxsize=2)
def _fndds(wb: bool = False) -> dict[str, tuple[float, str]]:
    """wb: the post-hoc whole-word-exclusion file (level L1zw); the pre-registered run used the substring-exclusion file."""
    with open(D / ("fndds_cup_density_wb.csv" if wb else "fndds_cup_density.csv"), newline="") as f:
        return {r["food_code"]: (float(r["density_g_ml"]), f"{r['description']} ({r['n_portions']} portions)") for r in csv.DictReader(f)}


@lru_cache(maxsize=1)
def _ausnut() -> list[dict]:
    rows = []
    with open(D / "ausnut_density.csv", newline="") as f:
        for r in csv.DictReader(f):
            t = N._toks(r["food_name"])
            i = t.index(",") if "," in t else len(t)
            rows.append({"head": t[:i], "rest": {w for w in t[i:] if w != ","}, "d": float(r["density_g_ml"]), "name": r["food_name"]})
    return rows


def fndds_density(name: str):
    top = N.fndds_ranked(name, 1)
    if not top or set(top[0]["head"]) != set(core_tokens(name)):
        return None
    hit = _fndds("fndds_wb" in M.ext_sources()).get(top[0]["code"])
    return (hit[0], "FNDDS " + hit[1]) if hit else None


def ausnut_density(name: str):
    """AUSNUT has no code index: rank its rows with the same L1 scorer; the value is the median over the rows tied at the top score (many varieties score equal)."""
    q = core_tokens(name)
    sc = [(N._fndds_score(q, r), r) for r in _ausnut()]
    top = max((s for s, _ in sc), default=-1e9)
    if top < -1e8:
        return None
    tied = [r for s, r in sc if s == top]
    if set(tied[0]["head"]) != set(q):
        return None
    ds = sorted(r["d"] for r in tied)
    return ds[len(ds) // 2] if len(ds) % 2 else (ds[len(ds) // 2 - 1] + ds[len(ds) // 2]) / 2, f"AUSNUT {tied[0]['name']} (median of {len(tied)} tied rows)"


@lru_cache(maxsize=4096)
def external(name: str) -> tuple[float, str] | None:
    """(density g/mL, provenance): geometric mean of the sources that accept the name, or None."""
    from .naming import GENERIC
    if name.lower().strip() == "food" or name.lower().strip() in {x.lower() for x in GENERIC}:
        return None
    srcs = M.ext_sources()
    hits = [h for h in (fndds_density(name) if srcs & {"fndds", "fndds_wb"} else None, ausnut_density(name) if "ausnut" in srcs else None) if h]
    if not hits:
        return None
    return math.exp(sum(math.log(d) for d, _ in hits) / len(hits)), " + ".join(s for _, s in hits)


def combine(name: str, row, method: str, d: float):
    """(density, provenance suffix | ''): geometric mean with an exact-named table row, replacement of a proxy / fuzzy / median row."""
    e = external(name)
    if e is None:
        return d, ""
    if row is not None and method == "exact":
        return math.sqrt(d * e[0]), f" | multi-source mean with {e[1]} = {e[0]:.3f}"
    return e[0], f" | replaced proxy by {e[1]}"
