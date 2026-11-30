"""Food-matching benchmark on MetaFood3D (results/food_matching/PREREG.md). CPU only.

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching keys          # writes the TUNE / TEST key lists (once)
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching score METHOD [--split tune|test|all]

Truth that does NOT come from our tables: (a) the dataset's own FNDDS food code per object, (b) measured weight_g / vol_gt.
A METHOD is a (fndds_rank(name, k) -> [code..], mass_at(name, volume_ml, fp, hh) -> mass_g) pair; see METHODS.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from eval.mass_budget import mass_for
from eval.user_hints import e1
from foodscan import matching as M
from foodscan import nutrition as N

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "food_matching"
ND_LO, ND_HI = 0.2, 1.6                    # MASS_BUDGET plausibility filter on measured w / V


def split_keys() -> tuple[list[str], list[str]]:
    """E1 / E1b category split (results/user_hints/e1_heldout_keys.txt = TEST, 151 objects; the other 139 non-bowl objects = TUNE = E1b dev)."""
    held = set((ROOT / "results" / "user_hints" / "e1_heldout_keys.txt").read_text().splitlines())
    keys = [r["key"] for r in e1.load()]
    return [k for k in keys if k not in held], [k for k in keys if k in held]


def records(split: str = "all") -> list[dict]:
    recs = e1.load()
    if split != "all":
        keys = set((OUT / f"{split}_keys.txt").read_text().splitlines())
        recs = [r for r in recs if r["key"] in keys]
    for r in recs:
        r["noise"] = not ND_LO <= r["w"] / r["V"] <= ND_HI
    return recs


# ---------------------------------------------------------------- methods
def _lex_rank(name, k):
    return [r["code"] for r in N.fndds_ranked(name, k)]


def _lex_mass(name, V, fp, hh):
    return mass_for(name, V, fp, hh)["mass_g"]


METHODS = {"v0": (_lex_rank, _lex_mass)}


def _k100(code):
    f = N.fndds_by_code(code) if code else None
    return f["kcal"] if f else None


def per_object(recs, method: str, names: str) -> list[dict]:
    rank, mass = METHODS[method]
    rows = []
    for r in recs:
        n = e1.eff(r["name_o"] if names == "oracle" else r["name_v"])
        codes = [] if n == "food" else rank(n, 5)
        true = str(int(r["fndds"]))
        kt = _k100(true)
        if kt is None:
            continue
        k1 = _k100(codes[0]) if codes else N.generic_per100g()["kcal"]
        if codes and M.at_least("L4") and (c := N.composite_per100g(n)):
            k1 = c["kcal"]
        m = mass("food" if n == "food" else n, r["V"], r["fp"], r["hh"])
        rows.append(dict(key=r["key"], cat=r["cat"].lower(), name=n, noise=r["noise"], top1=float(bool(codes) and str(codes[0]) == true),
                         top5=float(true in [str(c) for c in codes]), kape=abs(k1 / kt - 1) * 100 if kt else float("nan"),
                         dape=abs(m / r["w"] - 1) * 100, code=codes[0] if codes else None))
    return rows


def boot_diff(a, b, cats, stat, n=2000, seed=0):
    """paired cluster (category) bootstrap of stat(a) - stat(b); returns (diff, lo, hi)."""
    a, b, cats = np.asarray(a, float), np.asarray(b, float), np.asarray(cats)
    u = sorted(set(cats))
    idx = {c: np.where(cats == c)[0] for c in u}
    rng = np.random.default_rng(seed)
    d = []
    for _ in range(n):
        s = np.concatenate([idx[c] for c in rng.choice(u, len(u))])
        d.append(stat(a[s]) - stat(b[s]))
    return stat(a) - stat(b), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def summary(rows) -> dict:
    ok = [x for x in rows if not x["noise"]]
    nz = lambda k, rs: float(np.nanmedian([x[k] for x in rs])) if rs else float("nan")   # noqa: E731
    return dict(n=len(rows), n_dens=len(ok), top1=100 * np.mean([x["top1"] for x in rows]), top5=100 * np.mean([x["top5"] for x in rows]),
                kape_med=nz("kape", rows), kape_mean=float(np.nanmean([x["kape"] for x in rows])), dape_med=nz("dape", ok),
                dape_mean=float(np.mean([x["dape"] for x in ok])))


def fmt(s):
    return (f"n={s['n']} (dens n={s['n_dens']})  top1 {s['top1']:.1f}  top5 {s['top5']:.1f}  kcal/100g APE med {s['kape_med']:.1f} mean {s['kape_mean']:.1f}"
            f"  density APE med {s['dape_med']:.1f} mean {s['dape_mean']:.1f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["keys", "score"])
    ap.add_argument("method", nargs="?", default="v0")
    ap.add_argument("--split", default="all")
    a = ap.parse_args()
    if a.cmd == "keys":
        t, h = split_keys()
        assert not (OUT / "test_keys.txt").exists(), "key lists already written"
        (OUT / "tune_keys.txt").write_text("\n".join(t) + "\n")
        (OUT / "test_keys.txt").write_text("\n".join(h) + "\n")
        print(len(t), len(h))
        return
    for names in ("oracle", "vlm"):
        print(a.method, a.split, names, fmt(summary(per_object(records(a.split), a.method, names))))


if __name__ == "__main__":
    main()
