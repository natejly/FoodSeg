"""Headline tables of the low-ring study from a lowring_agg summary.json (docs/LOW_RING.md section 1): arm x rung APE / signed bias / hidden + far with the paired deltas against the base arm, plate vs bowl, and the
held-out frac variants.  Pure formatting of numbers that eval.lowring_agg wrote; prints markdown.

    python -m eval.lowring_headline results/lowring/dev/summary.json [--rungs B,P,NP] [--base T0]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def fmt(t, d=1):
    return "n/a" if not t or t[0] != t[0] else f"{t[0]:.{d}f} [{t[1]:.{d}f}, {t[2]:.{d}f}]"


def headline(res: dict, base: str = "T0") -> str:
    L = ["| arm | rung | n | APE arm (T0 on the same items) | Delta APE [CI] | signed bias arm (T0) | Delta signed [CI] |", "|---|---|---|---|---|---|---|"]
    for a, P in res["paired"].items():
        for g in res["rungs"]:
            x, s = P[g]["ape"], P[g]["signed"]
            if x.get("n"):
                L.append(f"| {a} | {g} | {x['n']} | {x['arm'][0]:.1f} ({x['base'][0]:.1f}) | **{fmt(x['delta'])}** | {s['arm'][0]:.1f} ({s['base'][0]:.1f}) | {fmt(s['delta'])} |")
    L += ["", "| arm | hidden + far at NP, % of V_true (T0) | Delta [CI] | with bottom_vis: Delta [CI] | support component at B / NP (median % of V_true) |", "|---|---|---|---|---|"]
    for a, P in res["paired"].items():
        m = P.get("NP", {}).get("mech")
        if m and m.get("n"):
            L.append(f"| {a} | {m['arm'][0]:.1f} ({m['base'][0]:.1f}) | **{fmt(m['delta'])}** | {fmt(P['NP']['mech_with_bottom_vis']['delta'])} | "
                     f"{res['budget'][a]['B']['support']:.1f} / {res['budget'][a]['NP']['support']:.1f} (T0 {res['budget'][base]['B']['support']:.1f} / {res['budget'][base]['NP']['support']:.1f}) |")
    L += ["", "| arm | stratum | Delta APE@B [CI] | Delta APE@NP [CI] | Delta (hidden+far)@NP [CI] |", "|---|---|---|---|---|"]
    for a, P in res["paired"].items():
        for s in ("plate", "bowl"):
            d = (P.get("strata") or {}).get(s)
            if d:
                L.append(f"| {a} | {s} | " + " | ".join(fmt((d.get(c) or {}).get("delta")) for c in ("ape@B", "ape@NP", "mech@NP")) + " |")
    L += ["", "frac variants, pooled out-of-fold (every item checked with the k fitted on the other scene half; pre-declared grid 0..2): APE / signed bias [APE CI]", "", "| arm | rung | (a) stock | (b) off | (c) fitted | k fit on A / B |", "|---|---|---|---|---|---|"]
    for g in res["rungs"]:
        for a, r in res["frac"][g].items():
            t = r.get("pooled out-of-fold")
            if t:
                L.append(f"| {a} | {g} | {t['a_stock']['ape'][0]:.1f} / {t['a_stock']['signed'][0]:.1f} | {t['b_off']['ape'][0]:.1f} / {t['b_off']['signed'][0]:.1f} | {t['c_fitted']['ape'][0]:.1f} / {t['c_fitted']['signed'][0]:.1f} | {r['k_fit_on_A']:.2f} / {r['k_fit_on_B']:.2f} |")
    return "\n".join(L)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("summary", type=Path)
    ap.add_argument("--base", default="T0")
    a = ap.parse_args(argv)
    print(headline(json.loads(a.summary.read_text()), a.base))


if __name__ == "__main__":
    main()
