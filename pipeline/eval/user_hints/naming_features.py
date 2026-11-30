"""Features from the raw naming signals (formulas frozen in results/user_hints/NAMING_PREREG.md point 4). CPU only; NaN = signal missing."""
from __future__ import annotations

import math
from collections import Counter

import numpy as np

from foodscan.naming import _norm

SIG_COLS = {
    "s1": ["lp_name", "lp_first", "gap_first", "ent_first"],
    "s2": ["p_h0_cands", "rank_h0", "lp_margin"],
    "s3": ["samp_frac", "samp_ent", "samp_ndist"],
    "s4": ["view_frac", "view_ndist"],
    "s5": ["pyes_mean", "pyes_min", "pyes_margin"],
}
# single raw score per family, sign fixed in advance: larger = more likely wrong
RAW_SCORE = {"s1": ("lp_name", -1), "s2": ("p_h0_cands", -1), "s3": ("samp_frac", -1), "s4": ("view_frac", -1), "s5": ("pyes_mean", -1)}
SETS = {"S_B0": [], "S_1": ["s1"], "S_12": ["s1", "s2"], "S_34": ["s3", "s4"], "S_5": ["s5"], "S_all": ["s1", "s2", "s3", "s4", "s5"]}
NAN = float("nan")


def _ok(d, k):
    return k in d and "err" not in d[k]


def h0_name(d) -> str:
    return d["h0"]["items"][0]["name"] if _ok(d, "h0") and d["h0"]["items"] else "food"


def _lists(names, n0):
    return n0 in {_norm(x) for x in names}


def _ent(c):
    t = sum(c.values())
    return -sum(v / t * math.log(v / t) for v in c.values()) if t else NAN


def features(d: dict) -> dict:
    f = {c: NAN for cs in SIG_COLS.values() for c in cs}
    n0 = _norm(h0_name(d))
    if _ok(d, "logprobs") and d["logprobs"]["name_span"]:
        sp = d["logprobs"]["name_span"]; top = sorted((t[1] for t in sp[0]["top"]), reverse=True)
        p = np.exp(top); p = p / p.sum()
        f.update(lp_name=sum(t["lp"] for t in sp), lp_first=sp[0]["lp"], gap_first=top[0] - top[1] if len(top) > 1 else NAN, ent_first=float(-(p * np.log(p)).sum()))
    if _ok(d, "forced") and d.get("cands"):
        lps = np.array([d["forced"][c]["lp"] for c in d["cands"]]); sm = np.exp(lps - lps.max()); sm /= sm.sum()
        f.update(p_h0_cands=float(sm[0]), rank_h0=float((lps[1:] > lps[0]).sum()), lp_margin=float(lps[0] - (lps[1:].max() if len(lps) > 1 else lps[0])))
    if _ok(d, "samples"):
        ss = [s["names"] for v in d["samples"].values() for s in v]
        first = Counter(_norm(s[0]) for s in ss if s)
        f.update(samp_frac=sum(_lists(s, n0) for s in ss) / len(ss), samp_ent=_ent(first), samp_ndist=float(len(first)))
    if _ok(d, "h0"):
        vs = d["h0"]["views"]
        f.update(view_frac=sum(_lists(v, n0) for v in vs) / len(vs), view_ndist=float(len({_norm(v[0]) for v in vs if v})))
    if _ok(d, "verify") and d.get("cands"):
        m = {c: [x["p_yes"] for x in d["verify"].get(c, []) if x["p_yes"] is not None] for c in d["cands"][:5]}
        if m.get(d["cands"][0]):
            mine = m[d["cands"][0]]; oth = [np.mean(v) for c, v in m.items() if c != d["cands"][0] and v]
            f.update(pyes_mean=float(np.mean(mine)), pyes_min=float(np.min(mine)), pyes_margin=float(np.mean(mine) - (max(oth) if oth else 0.0)))
    return f


def cols(sets) -> list[str]:
    return [c for s in sets for c in SIG_COLS[s]]


if __name__ == "__main__":     # self-check on a synthetic scan
    tok = lambda t, lp, alts: {"tok": t, "lp": lp, "top": [[t, lp]] + alts}
    d = {"h0": {"items": [{"name": "kiwi"}], "views": [["kiwi"], ["kiwi"], ["apple"], ["kiwi"]]},
         "logprobs": {"name_span": [tok("ki", -0.1, [["app", -2.5]]), tok("wi", -0.05, []), tok('"', 0.0, [])]},
         "cands": ["kiwi", "apple"], "forced": {"kiwi": {"lp": -0.2}, "apple": {"lp": -2.0}},
         "samples": {"joint": [{"names": ["kiwi"]}] * 6 + [{"names": ["apple"]}] * 2},
         "verify": {"kiwi": [{"p_yes": 0.9}, {"p_yes": 0.8}], "apple": [{"p_yes": 0.1}]}}
    f = features(d)
    assert abs(f["lp_name"] + 0.15) < 1e-9 and f["rank_h0"] == 0 and f["lp_margin"] > 1.7
    assert f["view_frac"] == 0.75 and f["samp_frac"] == 0.75 and abs(f["pyes_margin"] - 0.75) < 1e-9
    assert math.isnan(features({"h0": {"err": "x"}})["samp_frac"]) and h0_name({"h0": {"err": "x"}}) == "food"
    print("ok")
