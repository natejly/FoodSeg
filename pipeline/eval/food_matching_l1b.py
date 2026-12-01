"""L1b vs L1 (results/food_matching/L1B_PREREG.md): list of every name whose FNDDS match / density row changes (MF3D oracle + VLM names, N5k ingredient names)
and the N5k ingredient-name -> kcal/g benchmark (c1; same definition as SEMANTIC.md).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_l1b changes > ../results/food_matching/l1b_changes.md
    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_l1b n5k > ../results/food_matching/l1b_n5k.md
"""
from __future__ import annotations

import csv
import sys
import zlib

import numpy as np

from eval import food_matching as fm
from foodscan import density_table as dt
from foodscan import matching as M
from foodscan import nutrition as N

LV = ("L1", "L1b")


def look(name):
    out = []
    for L in LV:
        M.set_level(L)
        x = N.local_per100g(name)
        d = dt.default_table().match(name)[0]
        out.append(((x["matched"], x["kcal"]) if x else (None, None), d.food if d else None))
    return out


def n5k_ingredients():
    ing = []
    for r in csv.DictReader(open(fm.OUT / "n5k_ingredients_metadata.csv")):
        n = r["ingr"].strip()
        if n in ("", "deprecated") or float(r["cal/g"]) <= 0:
            continue
        ing.append((n, float(r["cal/g"]), "test" if zlib.crc32(n.split()[-1].encode()) % 2 else "tune"))
    return ing


def changes():
    recs = fm.records("all")
    tune = set((fm.OUT / "tune_keys.txt").read_text().splitlines())
    names = {}
    for r in recs:
        for kind, n in (("oracle", r["cat"]), ("vlm", r["name_v"])):
            names.setdefault(n, set()).add(f"MF3D {'TUNE' if r['key'] in tune else 'TEST'} {kind}")
    for n, t, sp in n5k_ingredients():
        names.setdefault(n, set()).add(f"N5k {sp.upper()} ingredient (truth {t:.2f} kcal/g)")
    print("# Names whose match changes, L1 -> L1b\n")
    tot = {"mf3d": 0, "n5k": 0}
    for title, key in (("MF3D (oracle category strings and stored VLM names, 290 objects)", "MF3D"), ("Nutrition5k ingredient names (551)", "N5k")):
        print(f"## {title}\n\n| name | where | L1 entry (kcal/100 g) | L1b entry (kcal/100 g) | density row L1 -> L1b |\n|---|---|---|---|---|")
        n_changed = 0
        for n in sorted(names):
            where = sorted(w for w in names[n] if w.startswith(key))
            if not where:
                continue
            (a, da), (b, db) = look(n)
            if a == b and da == db:
                continue
            n_changed += 1
            f = lambda x: f"{x[0]} ({x[1]:.0f})" if x[0] else "none"      # noqa: E731
            print(f"| {n} | {'; '.join(where)} | {f(a)} | {f(b)} | {da} -> {db} |" if da != db else f"| {n} | {'; '.join(where)} | {f(a)} | {f(b)} | same |")
        print(f"\n{n_changed} of {sum(1 for n in names if any(w.startswith(key) for w in names[n]))} distinct names change.\n")


def n5k():
    f = lambda d: f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"      # noqa: E731
    ing = n5k_ingredients()
    for split in ("tune", "test"):
        sub = [(n, t) for n, t, s in ing if s == split]
        res = {}
        for L in LV:
            M.set_level(L)
            res[L] = [abs(x["kcal"] / 100 / t - 1) * 100 if (x := N.local_per100g(n)) else float("nan") for n, t in sub]
        cats = [n.split()[-1] for n, _ in sub]
        print(f"## N5k ingredient name -> kcal/g, {split.upper()} ({len(sub)} ingredients){' (reused)' if split == 'test' else ''}\n\n| level | median APE | mean APE | unmatched |\n|---|---|---|---|")
        for L in LV:
            k = np.array(res[L])
            print(f"| {L} | {np.nanmedian(k):.1f} | {np.nanmean(k):.1f} | {int(np.isnan(k).sum())} |")
        print(f"\nL1b minus L1 (category bootstrap by head noun): median {f(fm.boot_diff(res['L1b'], res['L1'], cats, np.nanmedian))}, mean {f(fm.boot_diff(res['L1b'], res['L1'], cats, np.nanmean))}\n")


if __name__ == "__main__":
    M.set_level("L1")
    N.generic_per100g()
    {"changes": changes, "n5k": n5k}[sys.argv[1]]()
