"""Lookup-arm tables (L0..L4) for TUNE or TEST, paired cluster bootstrap vs L0, sensitivity without the 38 alias-shaped categories,
and the downstream MF3D end-to-end mass / kcal effect with stored volumes (E1 H0 conventions).

    cd pipeline && OMP_NUM_THREADS=4 python -m eval.food_matching_report tune|test [--levels L0,L1,L2,L3,L4] > ../results/food_matching/lookup_<split>.md
TEST is scored once: run it only after the pick is written down.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from eval import food_matching as fm
from eval.user_hints import e1
from foodscan import matching as M

TUNED_P = {"head_in": 1.5, "x_head": 1.0, "nfs": 0.0, "raw": 0.0, "cooked": 0.0}      # coordinate descent on TUNE (L2 / L3 weights)
ALIAS = set((fm.OUT / "alias_shaped_categories.txt").read_text().splitlines())


def stat_rows(recs, level, names):
    M.set_level(level)
    return fm.per_object(recs, "v0", names)


def paired(a, b, field, stat, dens=False):
    ok = [i for i in range(len(a)) if not (dens and a[i]["noise"])]
    x, y = [a[i][field] for i in ok], [b[i][field] for i in ok]
    return fm.boot_diff(x, y, [a[i]["cat"] for i in ok], stat)


def downstream(recs, level):
    """E1 H0: stored carved volume x name, current mass + nutrition calls. Returns per-object (mass APE, kcal APE)."""
    M.set_level(level)
    out = {}
    for r in recs:
        m, k = e1.price(r, r["name_v"], r["carved"])
        out[r["key"]] = (abs(m / r["w"] - 1) * 100, abs(k / r["kcal"] - 1) * 100 if r["kcal"] else float("nan"), r["cat"].lower())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("split"); ap.add_argument("--levels", default="L0,L1,L2,L3,L4"); ap.add_argument("--base", default="L0", help="level the paired differences are taken against (must be in --levels)")
    a = ap.parse_args()
    M.P.update(TUNED_P)
    levels = a.levels.split(",")
    recs = fm.records(a.split)
    print(f"# Lookup arms on {a.split.upper()} ({len(recs)} objects); L2+ weights {TUNED_P}\n")
    for scope, keep in (("all categories", lambda r: True), ("excluding 38 alias-shaped categories", lambda r: r["cat"].lower() not in ALIAS)):
        sub = [r for r in recs if keep(r)]
        print(f"## {scope} (n={len(sub)})\n")
        print("| level | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |\n|---|---|---|---|---|---|---|")
        rows = {(L, nm): stat_rows(sub, L, nm) for L in levels for nm in ("oracle", "vlm")}
        for (L, nm), rs in rows.items():
            s = fm.summary(rs)
            print(f"| {L} | {nm} | {s['n']} | {s['top1']:.1f} | {s['top5']:.1f} | {s['kape_med']:.1f} / {s['kape_mean']:.1f} | {s['dape_med']:.1f} / {s['dape_mean']:.1f} |")
        print(f"\nPaired difference vs {a.base} (cluster bootstrap by category, 95 % CI; top-1 and top-5 in points, APE as difference of medians in points; negative APE is better)\n")
        print("| level | names | top-1 | top-5 | kcal/100 g APE | density APE |\n|---|---|---|---|---|---|")
        for L in [x for x in levels if x != a.base]:
            for nm in ("oracle", "vlm"):
                a0, a1 = rows[(a.base, nm)], rows[(L, nm)]
                f = lambda d: f"{d[0]:+.1f} [{d[1]:+.1f}, {d[2]:+.1f}]"      # noqa: E731
                t1 = paired(a1, a0, "top1", lambda v: 100 * v.mean()); t5 = paired(a1, a0, "top5", lambda v: 100 * v.mean())
                ka = paired(a1, a0, "kape", np.nanmedian); da = paired(a1, a0, "dape", np.median, dens=True)
                print(f"| {L} | {nm} | {f(t1)} | {f(t5)} | {f(ka)} | {f(da)} |")
        print()
    print("## Downstream: MF3D mass and kcal APE, stored carved volumes, VLM names (E1 H0 conventions)\n")
    print("| level | n | mass APE med / mean | kcal APE med / mean | mass diff vs base | kcal diff vs base |\n|---|---|---|---|---|---|")
    base = downstream(recs, a.base)
    for L in levels:
        d = downstream(recs, L); ks = sorted(d)
        m = np.array([d[k][0] for k in ks]); kc = np.array([d[k][1] for k in ks]); cats = [d[k][2] for k in ks]
        b_m = np.array([base[k][0] for k in ks]); b_k = np.array([base[k][1] for k in ks])
        ok = ~np.isnan(kc)
        dm = fm.boot_diff(m, b_m, cats, np.median); dk = fm.boot_diff(kc[ok], b_k[ok], np.array(cats)[ok], np.median)
        print(f"| {L} | {len(ks)} | {np.median(m):.1f} / {m.mean():.1f} | {np.nanmedian(kc):.1f} / {np.nanmean(kc):.1f} | {dm[0]:+.2f} [{dm[1]:+.2f}, {dm[2]:+.2f}] | {dk[0]:+.2f} [{dk[1]:+.2f}, {dk[2]:+.2f}] |")


if __name__ == "__main__":
    main()
