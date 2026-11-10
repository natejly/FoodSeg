"""Does the multi-view name vote (item 'votes') predict a wrong name, and does shrinking kcal/100 g toward the generic median help?

    python3 -m eval.mf3d_kcal_shrink

Joins mf3d_kcal_tail.rescore() rows (B/orbit item names + mass) with votes from naming_v2/raw_q8_crop_vote/names/orbit by key and
normalised item name ('food' items = generic fallback, votes 1; shrink is a no-op on them). CPU only. dev/held-out split as in mf3d_kcal_tail.
"""
from __future__ import annotations

import json

import numpy as np

from eval.mf3d_e2e_report import toks
from eval.mf3d_kcal_tail import E2E, per100, rescore
from foodscan.nutrition import generic_per100g
from foodscan.naming import _norm

NAMES = E2E / "runs" / "naming_v2" / "raw_q8_crop_vote" / "names" / "orbit"
G = generic_per100g()["kcal"]


def auc(score, pos):
    """P(score of a random positive > score of a random negative), ties 0.5."""
    s, p = np.asarray(score, float), np.asarray(pos, bool)
    a, b = s[p], s[~p]
    return float(((a[:, None] > b[None]).sum() + 0.5 * (a[:, None] == b[None]).sum()) / (len(a) * len(b)))


def load():
    rows, miss = [], []
    for r in rescore():
        f = NAMES / f"{r['key']}.json"
        if r["p_ape"] is None:
            continue
        if not f.exists():
            miss.append(r["key"])   # no names file: keep the plate with votes = 1 (shrink off), so the baseline equals mf3d_kcal_tail
        v = {_norm(i["name"]): i["votes"] for i in json.loads(f.read_text())["items"]} if f.exists() else {}
        r["votes"] = [1.0 if n == "food" else v.get(_norm(n), 1.0) for n in r["names"]]
        r["unmatched"] = sum(n != "food" and _norm(n) not in v for n in r["names"])
        rows.append(r)
    return rows, miss


def plate_ape(r, w, key="votes"):
    """APE with item kcal/100 g = w(votes)*named + (1-w)*generic; needs the saved masses (rescore() has none, so recompute from p_k)."""
    k = sum(m * (w(v) * pk + (1 - w(v)) * G) for m, pk, v in zip(r["mass"], r["p_k"], r["votes"])) / 100
    return 100 * abs(k - r["gt"]) / r["gt"]


def stats(rows, w):
    a = np.array([plate_ape(r, w) for r in rows])
    return round(float(np.median(a)), 1), round(float(a.mean()), 1)


if __name__ == "__main__":
    import csv
    from eval.mf3d_kcal_tail import CSV, RAW
    rows, miss = load()
    for r in rows:   # masses: same filter as rescore()
        r["mass"] = [i.get("mass_g") or 0.0 for i in json.loads((RAW / f"{r['key']}.json").read_text())["result"]["items"] if i["volume_envelope_ml"] > 0]
    dev, held = [r for r in rows if r["dev"]], [r for r in rows if not r["dev"]]
    dev_o = [r for r in dev if r["o_ape"] is not None]   # AUC / oracle rows need an oracle row
    print(f"plates {len(rows)} (dev {len(dev)}, held {len(held)}), no votes file (votes=1) {len(miss)}: {miss}; unmatched named items {sum(r['unmatched'] for r in rows)}")
    one = lambda v: 1.0  # noqa: E731
    assert abs(stats(rows, one)[1] - np.mean([r["p_ape"] for r in rows])) < 0.06   # w=1 reproduces mf3d_kcal_tail

    # step 2: AUC on dev. plate score = mass-weighted mean votes (low = suspect)
    def pv(r):
        m = np.array(r["mass"]); return float((m * r["votes"]).sum() / m.sum()) if m.sum() > 0 else 1.0
    wrong_ape = [r["p_ape"] > r["o_ape"] for r in dev_o]
    wrong_name = [not any(toks(n) & toks(r["cat"].replace("_", " ")) for n in r["names"] if n != "food") for r in dev_o]
    sc = [-pv(r) for r in dev_o]
    print(f"dev plates: wrong_ape {sum(wrong_ape)}/{len(dev_o)}, wrong_name {sum(wrong_name)}/{len(dev_o)}")
    print(f"AUC(low votes -> pred APE worse than oracle APE) = {auc(sc, wrong_ape):.3f}")
    print(f"AUC(low votes -> name mismatches category)       = {auc(sc, wrong_name):.3f}")
    gap = np.array([r["p_ape"] - r["o_ape"] for r in dev_o])
    big = gap > np.percentile(gap, 90)
    print(f"AUC(low votes -> worst-10% APE gap tail)          = {auc(sc, big):.3f}")
    print("votes level: n plates, wrong_name rate, mean gap:")
    for lv in (0.25, 0.5, 0.75, 1.0):
        s = [i for i, r in enumerate(dev_o) if abs(pv(r) - lv) < 0.125]
        if s: print(f"  ~{lv}: {len(s)}  {np.mean([wrong_name[i] for i in s]):.2f}  {gap[s].mean():.1f}")

    # step 3: fit on dev
    grid = {f"v^{p}": (lambda p: lambda v: v ** p)(p) for p in (0, .5, 1, 1.5, 2, 3, 4, 6)}
    grid.update({f"min(1,v/{t})": (lambda t: lambda v: min(1.0, v / t))(t) for t in (.5, .75, 1.0, 1.25, 1.5)})
    print("\nfit (median / mean kcal APE %)")
    print("| shrink | dev | held-out |\n|---|---|---|")
    for k, w in grid.items():
        print(f"| {k} | {stats(dev, w)} | {stats(held, w)} |")
    print("oracle names (unaffected): dev", (round(float(np.median([r['o_ape'] for r in dev_o])), 1), round(float(np.mean([r['o_ape'] for r in dev_o])), 1)),
          "held", (round(float(np.median([r['o_ape'] for r in held if r['o_ape'] is not None])), 1), round(float(np.mean([r['o_ape'] for r in held if r['o_ape'] is not None])), 1)))
