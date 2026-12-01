"""Score the semantic-retrieval arms S-a..S-d (results/food_matching/SEMANTIC_PREREG.md). Needs sentence-transformers (scratch venv); CPU.

    cd pipeline && PYTHONPATH=. OMP_NUM_THREADS=4 <venv_emb>/bin/python -m eval.food_matching_semantic tune|test > ../results/food_matching/semantic_<split>.md
TEST only after the TUNE pick is committed. Per-object rows go to results/food_matching/semantic_runs/<split>.json.
"""
from __future__ import annotations

import csv
import json
import sys
import zlib

import numpy as np

from eval import food_matching as fm
from foodscan import matching as M
from foodscan import nutrition as N
from foodscan import semantic_match as S

ARMS = ["S-a", "S-b", "S-c", "S-d"]
ALIAS = set((fm.OUT / "alias_shaped_categories.txt").read_text().splitlines())
LEX = N.fndds_ranked                                            # L1 lexical, captured before patching
f = lambda d: f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"         # noqa: E731


def use(arm: str):
    """Route nutrition.fndds_ranked (hence fndds_per100g / local_per100g and the harness) through the arm."""
    def rk(name, k=5, data_dir=N.DEFAULT_DATA_DIR):
        if arm == "S-a":
            return LEX(name, k, data_dir)
        r = S.ranked(name, k, arm[-1].lower(), lambda n, kk: LEX(n, kk, data_dir))
        assert r is not None, "embedding path unavailable"
        return r
    N.fndds_ranked = rk
    N._fndds_per100g.cache_clear()


def mf3d(split):
    recs = fm.records(split)
    out, rows = {}, {}
    for arm in ARMS:
        use(arm)
        for nm in ("oracle", "vlm"):
            rows[arm, nm] = fm.per_object(recs, "v0", nm)
    return rows


def n5k(split):
    want = 1 if split == "test" else 0
    ing = []
    for r in csv.DictReader(open(fm.OUT / "n5k_ingredients_metadata.csv")):
        n = r["ingr"].strip()
        if n in ("", "deprecated") or float(r["cal/g"]) <= 0 or zlib.crc32(n.split()[-1].encode()) % 2 != want:
            continue
        ing.append((n, float(r["cal/g"])))
    rows = {}
    for arm in ARMS:
        use(arm)
        rows[arm] = []
        for n, t in ing:
            x = N.local_per100g(n)
            rows[arm].append(dict(name=n, cat=n.split()[-1], matched=x["matched"] if x else None, kape=abs(x["kcal"] / 100 / t - 1) * 100 if x else float("nan"), noise=False))
    return rows


def tables(split):
    rows = mf3d(split)
    print(f"# Semantic arms on {split.upper()}\n")
    for scope, keep in (("all categories", lambda x: True), ("excluding the 38 alias-shaped categories", lambda x: x["cat"] not in ALIAS)):
        if scope != "all categories" and split != "test":
            continue
        print(f"## MF3D {scope}{' (reused held-out)' if split == 'test' else ''}\n")
        print("| names | arm | n | top-1 % | top-5 % | kcal/100 g APE med / mean |\n|---|---|---|---|---|---|")
        sub = {k: [x for x in v if keep(x)] for k, v in rows.items()}
        for nm in ("oracle", "vlm"):
            for arm in ARMS:
                s = fm.summary(sub[arm, nm])
                print(f"| {nm} | {arm} | {s['n']} | {s['top1']:.1f} | {s['top5']:.1f} | {s['kape_med']:.1f} / {s['kape_mean']:.1f} |")
        print("\nPaired difference vs S-a (category bootstrap; points; negative APE is better)\n\n| names | arm | top-1 | top-5 | kcal/100 g APE median | kcal/100 g APE mean |\n|---|---|---|---|---|---|")
        for nm in ("oracle", "vlm"):
            for arm in ARMS[1:]:
                a, b = sub[arm, nm], sub["S-a", nm]
                c = [x["cat"] for x in a]
                d = lambda k, st: f(fm.boot_diff([x[k] for x in a], [x[k] for x in b], c, st))   # noqa: E731
                print(f"| {nm} | {arm} | {d('top1', lambda v: 100 * v.mean())} | {d('top5', lambda v: 100 * v.mean())} | {d('kape', np.nanmedian)} | {d('kape', np.nanmean)} |")
        print()
    nr = n5k(split)
    print(f"## Nutrition5k ingredient name -> kcal/g, {split.upper()} ({len(nr['S-a'])} ingredients){' (primary held-out, reused)' if split == 'test' else ''}\n")
    print("| arm | median APE | mean APE | diff of median vs S-a [95 % CI] | diff of mean vs S-a |\n|---|---|---|---|---|")
    base = nr["S-a"]
    for arm in ARMS:
        a = nr[arm]
        k = [x["kape"] for x in a]
        if arm == "S-a":
            print(f"| {arm} | {np.nanmedian(k):.1f} | {np.nanmean(k):.1f} | | |"); continue
        c = [x["cat"] for x in a]
        print(f"| {arm} | {np.nanmedian(k):.1f} | {np.nanmean(k):.1f} | {f(fm.boot_diff(k, [x['kape'] for x in base], c, np.nanmedian))} | {f(fm.boot_diff(k, [x['kape'] for x in base], c, np.nanmean))} |")
    json.dump(dict(mf3d={f"{a}|{n}": v for (a, n), v in rows.items()}, n5k=nr), open(fm.OUT / "semantic_runs" / f"{split}.json", "w"), default=float)


if __name__ == "__main__":
    (fm.OUT / "semantic_runs").mkdir(exist_ok=True)
    M.set_level("L1")
    N.generic_per100g()                                        # prime the flagged fallback with the unpatched L1 value (same in every arm)
    tables(sys.argv[1])
