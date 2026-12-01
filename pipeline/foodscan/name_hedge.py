"""Hedge over the VLM's sampled name candidates instead of trusting top-1 (results/food_matching/HEDGE_PREREG.md).

A candidate is a dict with kcal (FNDDS top-1 kcal/100 g), kp (priced kcal/100 g), mass (g at the object's volume), code (FNDDS code or None).
`hedge(cands, arm)` -> dict(kcal, kp, mass, code) for arm in H1..H4 (weights = occurrence counts, one candidate per occurrence).
"""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

ARMS = ("H1", "H2", "H3", "H4")
FACTOR = 2.0                                   # H4 window
FLOOR = 1.0                                    # geometric mean floor (kcal/100 g, g) so a 0-kcal candidate does not zero the mean


def wmedian(v) -> float:
    """median of the occurrence list (each entry weight 1); mean of the two middle values on an even count."""
    return float(np.median(v))


def _near(v, target):
    return min(range(len(v)), key=lambda i: (abs(math.log(max(v[i], FLOOR) / max(target, FLOOR))), i))


def _h4(v) -> float:
    m = wmedian(v)
    keep = [x for x in v if abs(math.log(max(x, FLOOR) / max(m, FLOOR))) <= math.log(FACTOR) + 1e-12]
    return wmedian(keep or [m])


def _geo(v) -> float:
    return float(math.exp(np.mean([math.log(max(x, FLOOR)) for x in v])))


def hedge(cands: list[dict], arm: str) -> dict:
    ks = {f: [c[f] for c in cands] for f in ("kcal", "kp", "mass")}
    if arm == "H3":
        cnt = Counter(c["code"] for c in cands).most_common()
        if len(cnt) == 1 or cnt[0][1] > cnt[1][1]:
            sub = [c for c in cands if c["code"] == cnt[0][0]]
            return dict(kcal=wmedian([c["kcal"] for c in sub]), kp=wmedian([c["kp"] for c in sub]), mass=wmedian([c["mass"] for c in sub]),
                        code=cnt[0][0], tie=False)
        return dict(hedge(cands, "H1"), tie=True)               # tie for the mode -> H1
    f = {"H1": wmedian, "H2": _geo, "H4": _h4}[arm]
    out = {k: f(v) for k, v in ks.items()}
    out["code"] = cands[_near(ks["kcal"], out["kcal"])]["code"]
    return out


if __name__ == "__main__":
    c = [dict(kcal=k, kp=k, mass=2 * k, code=i) for i, k in enumerate((50, 55, 60, 400))]
    assert hedge(c, "H1")["kcal"] == 57.5 and hedge(c, "H4")["kcal"] == 55 and 90 < hedge(c, "H2")["kcal"] < 100
    assert hedge(c, "H3")["tie"] and hedge(c + [c[0]], "H3")["code"] == 0
    print("name_hedge ok")
