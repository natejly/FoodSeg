"""E1b "answer is evidence" fusion rule F1 (generic guard), shared by the app's rename path and eval/user_hints/e1b.py.

A typed name replaces the VLM name for the nutrition and density lookup only if it resolves to FNDDS rows (the row set
C(t) = rows whose description contains every content token of t). A generic ("food", "vegetable") or unresolvable word has an
empty C(t) and carries no usable information, so the VLM name is kept for the lookup. results/user_hints/ADOPTED_F1.md.
"""
from __future__ import annotations

from functools import lru_cache

from . import nutrition as N
from .naming import GENERIC

USER = "user"
VLM_KEPT = "vlm_kept_more_specific"


def eff(name: str) -> str:
    """The main path treats a generic word (naming.GENERIC) as an unnamed item."""
    return "food" if name.lower().strip() in GENERIC else name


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


def f1(v: str, u: str) -> str:
    """Name to price: v = current VLM name, u = typed term. The VLM name stays when u resolves to no FNDDS row."""
    return u if cset(u) else v


def lookup_name(vlm_name: str, user_name: str) -> tuple[str, str]:
    """(name for the density + nutrition lookup, name_source). The displayed name is always the user's (caller's job)."""
    n = f1(vlm_name, user_name)
    return (n, USER) if n == user_name else (n, VLM_KEPT)
