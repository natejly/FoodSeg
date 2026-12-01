"""Name -> density row / FNDDS entry matching levels (results/food_matching/PREREG.md).

LEVEL["v"] selects a cumulative feature set; "L0" is the code as it was before this work (byte-identical behaviour).
    L1b L1 + generic bug classes (R1-R4, results/food_matching/L1B_PREREG.md): substitute / dish entries filtered, function words never the head noun, common-food synonyms
    L1  bug fixes: alias tokens re-singularised, wrong proxy synonyms dropped, part words (tail, claw, leg, ring) stripped before the lookup
    L2  L1 + IDF-weighted FNDDS scoring (rare extra words cost more, the NFS boilerplate costs nothing)
    L3  L2 + raw/cooked state agreement (query word, default-cooked foods, FNDDS state steers the density row) and containment-before-proxy
    L1d L1 + measured-density rows (data/density/bulk_density_fao.csv, FAO/INFOODS Density Database v2.0) ahead of the proxy synonyms
    L1z / L1dz / L1zf  L1 (or L1d) + measured volume-measure densities from USDA FNDDS portion weights and AUSNUT (Z3, foodscan/multisource.py)
    L4  L3 + composite fallback ("A with B", "A and B") when no FNDDS entry explains the whole name
main.SETTINGS["matching"] sets the level for the app; eval scripts call set_level().
"""
from __future__ import annotations

import math
import re
from functools import lru_cache

LEVELS = ("L0", "L1", "L2", "L3", "L4", "L1b", "L1d", "L1z", "L1dz", "L1zf", "L1zw")
RANK = {"L0": 0, "L1": 1, "L1b": 1, "L1d": 1, "L2": 2, "L3": 3, "L4": 4, "L1z": 1, "L1dz": 1, "L1zf": 1, "L1zw": 1}      # L1d is L1 plus the density extension, not a step above L4
DEFAULT = "L0"
LEVEL = {"v": DEFAULT}
# L2/L3 FNDDS scorer weights (nutrition._fndds_score_idf); start = the L0 constants
P = {"head_in": 3.0, "head_out": 1.5, "x_head": 1.5, "x_rest": 0.4, "nfs": 1.5, "raw": 3.0, "cooked": 0.0}


def set_level(v: str) -> None:
    assert v in LEVELS, v
    LEVEL["v"] = v
    for f in (fndds_cache_clear,):
        f()


def at_least(v: str) -> bool:
    return RANK[LEVEL["v"]] >= RANK[v]


def fao_rows() -> bool:
    return LEVEL["v"] in ("L1d", "L1dz")


# Z3 multi-source density (foodscan/multisource.py, results/mass_model/ZEROSHOT_PREREG.md): L1z = L1 + FNDDS + AUSNUT, L1dz = L1d + both, L1zf = L1 + FNDDS only
def ext_sources() -> frozenset:
    return {"L1z": frozenset({"fndds", "ausnut"}), "L1dz": frozenset({"fndds", "ausnut"}), "L1zf": frozenset({"fndds"}), "L1zw": frozenset({"fndds_wb", "ausnut"})}.get(LEVEL["v"], frozenset())


def fndds_cache_clear() -> None:
    from . import nutrition as N
    N._fndds_per100g.cache_clear()
    N._idf.cache_clear()
    N.generic_per100g.cache_clear()      # the flagged 'food' fallback is the median over the density rows' FNDDS entries: level dependent (stale across set_level before 2026-11-30)
    from . import name_fusion
    name_fusion.cset.cache_clear()


# ---- L1 data fixes -----------------------------------------------------------------
# generic mixtures that sat as synonyms of single-food rows ("vegetable" -> garlic) and wrong-class proxies
DROP_SYNONYMS = {"vegetables", "mixed vegetables", "vegetable medley", "root vegetables", "onion rings", "onion ring",
                 "cheeseburger", "cheeseburgers", "lime"}
# dropped synonym -> row it moves to (absent: falls through to the generic fallbacks)
MOVE_SYNONYMS = {"cheeseburger": "ground beef cooked", "cheeseburgers": "ground beef cooked", "lime": "orange segments"}
# words that name a part or cut of the food in front of them ("lobster tail", "pineapple ring"): the head noun is the first word
PART_WORDS = {"tail", "claw", "leg", "ring", "wedge", "chunk", "stick", "piece"}


# whole names where the part word IS the food (stripping gave raw onion 38 kcal): rewritten to the FNDDS wording instead
NAME_REWRITE = {"onion ring": "fried onion ring", "onion rings": "fried onion rings"}
# "corn stick" is deliberately NOT rewritten: MF3D's Corn_Stick is corn on the cob (FNDDS 75216111), so stripping to "corn" is right for the dataset
# FNDDS says "Doughnut"; the L0 alias mapped doughnut -> donut (no entry), so both spellings found nothing
ALIAS_L1 = {"donut": "doughnut"}


def strip_parts(name: str) -> str:
    if name.lower().strip() in NAME_REWRITE:
        return NAME_REWRITE[name.lower().strip()]
    w = name.lower().split()
    return " ".join(w[:-1]) if len(w) > 1 and w[-1].rstrip("s") in PART_WORDS else name


# ---- L1b generic bug classes (results/food_matching/L1B_PREREG.md) ----------------------
def l1b() -> bool:
    return LEVEL["v"] == "L1b"


SUBSTITUTE_WORDS = {"meatless", "imitation", "substitute", "vegetarian", "vegan", "mock", "analog", "analogue"}      # R1
DISH_WORDS = {"sandwich", "souffle", "casserole", "pie", "stew", "soup", "salad", "pizza", "burrito", "taco", "quesadilla", "lasagna", "quiche", "wrap"}      # R2
FUNCTION_WORDS = {"the", "a", "an", "of", "on", "in", "with", "and", "or", "to", "for", "over", "at", "from"}      # R3
PHRASE_ALIAS = {"bok choy": "chinese cabbage", "pak choi": "chinese cabbage", "pok choy": "chinese cabbage", "bok choi": "chinese cabbage",
                "courgette": "zucchini", "aubergine": "eggplant", "coriander": "cilantro"}      # R4
_CONNECTOR_RE = re.compile(r"\b(?:and|with)\b|[&+,]")


def phrase_alias(name: str) -> str:
    norm = " ".join(name.lower().replace("_", " ").replace("-", " ").split())
    low = norm
    for k, v in PHRASE_ALIAS.items():
        low = re.sub(rf"\b{k}s?\b", v, low)
    return low if low != norm else name


def single_ingredient(name: str, q: list[str], skip: set) -> bool:
    """R2 scope: no connector in the name and at most 2 content tokens (function, shape and state words dropped)."""
    return not _CONNECTOR_RE.search(name.lower()) and len([w for w in q if w not in FUNCTION_WORDS and w not in skip and w not in STATE]) <= 2


def ineligible(entry_words: set, q: set, single: bool) -> bool:
    """R1 (always) and R2 (single-ingredient query): the entry carries a substitute / dish word the query did not ask for."""
    return (not q & SUBSTITUTE_WORDS and bool(entry_words & SUBSTITUTE_WORDS)) or (single and bool((entry_words & DISH_WORDS) - q))


# ---- L3 state handling -----------------------------------------------------------------
COOKED_WORDS = {"cooked", "boiled", "baked", "roasted", "steamed", "fried", "grilled", "toasted", "sauteed", "scrambled", "poached", "broiled", "braised"}
STATE = {"raw", "fresh"} | COOKED_WORDS
# foods eaten cooked unless said otherwise: FNDDS' "raw" entry is the wrong default for them (egg: 143 raw vs 155 boiled is small, but
# rice / pasta / meat / fish / potato raw is 3x off)
COOKED_DEFAULT = {"egg", "rice", "pasta", "noodle", "spaghetti", "macaroni", "potato", "chicken", "beef", "pork", "turkey", "lamb", "fish",
                  "salmon", "tuna", "shrimp", "bacon", "sausage", "steak", "bean", "lentil", "oatmeal"}
# a query word -> the word FNDDS uses
STATE_SYN = {"steamed": "cooked", "boiled": "cooked", "sauteed": "cooked", "braised": "cooked", "broiled": "baked", "roasted": "baked"}


def state_of(toks) -> set[str]:
    return {STATE_SYN.get(t, t) for t in toks if t in STATE}


# ---- L4 composite -----------------------------------------------------------------
SPLIT_RE = re.compile(r"\s+(?:with|and|&|in|on|over|topped with)\s+|,\s*|\s*\+\s*")


def components(name: str) -> list[str]:
    return [p.strip() for p in SPLIT_RE.split(name.lower()) if p.strip()]
