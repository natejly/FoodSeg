#!/usr/bin/env python3
"""Independent recomputation of the headline numbers of family M on the sealed set (MAIN/famM-sealed).

Reads only the row CSVs in auto_rows/ and m_rows/ (the primary's published rows and family M's rows) and compares
with famm_dev.json (written by eval.famm_table).  Uses csv + numpy; nothing from pipeline/eval is imported.
The bootstrap is re-implemented here (scene-clustered percentile, B = 10000) with a DIFFERENT random stream
(default_rng(20261204)), so interval end points agree with the scorer's only to Monte Carlo error (a few hundredths
of a point to about 0.1); point estimates and counts must agree exactly.

usage: python3 -I results/famm/sealed/recompute_check.py > results/famm/sealed/recompute_check.txt
"""
import csv
import json
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ARMS = ["BASE", "CAP", "SEG", "FROZEN1"]
B = 10000
rng = np.random.default_rng(20261204)


def load(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


auto_i = [r for r in load(HERE / "auto_rows/rows_items.csv") if r["arm"] in ARMS]
auto_s = [r for r in load(HERE / "auto_rows/rows_scenes.csv") if r["arm"] in ARMS]
m_i = load(HERE / "m_rows/rows_items.csv")
m_s = load(HERE / "m_rows/rows_scenes.csv")
J = json.load(open(HERE / "famm_dev.json"))

fails = []
END_DIFFS = []   # |own bootstrap end point - scorer's end point| over every interval compared


def check(name, mine, theirs, tol=1e-9):
    ok = abs(mine - theirs) <= tol * max(1.0, abs(theirs))
    if not ok:
        fails.append(name)
    return "ok" if ok else f"MISMATCH (scorer {theirs!r})"


def arm_items(rows, arm):
    out = sorted([r for r in rows if r["arm"] == arm], key=lambda r: (r["scene"], int(r["gid"])))
    return out


def vec(rows):
    """APE and signed error recomputed from V_hat and V_g; a missed item counts APE 100 and signed -100 (the scorer's convention, checked below against the CSV columns)."""
    ape, sgn, found = [], [], []
    for r in rows:
        f = int(r["found"])
        found.append(f)
        if f:
            vh, vg = float(r["V_hat"]), float(r["V_g"])
            ape.append(100.0 * abs(vh - vg) / vg)
            sgn.append(100.0 * (vh - vg) / vg)
        else:
            ape.append(100.0)
            sgn.append(-100.0)
    return np.array(ape), np.array(sgn), np.array(found)


def csv_col(rows, col):
    return np.array([float(r[col]) if r[col] != "" else np.nan for r in rows])


def groups(labels):
    labels = np.asarray(labels, object)
    return [np.flatnonzero(labels == s) for s in sorted(set(labels.tolist()))]


def boot_diff(a, b, labels, stat=np.median):
    """stat(a) - stat(b), scenes resampled jointly: point, 2.5 and 97.5 percentiles."""
    g = groups(labels)
    d = np.empty(B)
    for k in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = stat(a[idx]) - stat(b[idx])
    return float(stat(a) - stat(b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def fmt(t):
    return f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"


print("# Independent recomputation, family M on the sealed set (recompute_check.py)\n")
D = {}
for arm in ARMS:
    ia, im = arm_items(auto_i, arm), arm_items(m_i, arm)
    ka = [(r["scene"], r["gid"]) for r in ia]
    km = [(r["scene"], r["gid"]) for r in im]
    same = ka == km and [r["V_g"] for r in ia] == [r["V_g"] for r in im]
    if not same:
        fails.append(f"{arm} row keys differ")
    sc = np.array([r["scene"] for r in ia], object)
    aA, sA, fA = vec(ia)
    aM, sM, fM = vec(im)
    colcheck = max(np.abs(aA - csv_col(ia, "ape")).max(), np.abs(sA - csv_col(ia, "signed")).max(),
                   np.abs(aM - csv_col(im, "ape")).max(), np.abs(sM - csv_col(im, "signed")).max())
    if colcheck > 1e-6:
        fails.append(f"{arm} ape/signed columns differ from the recomputation ({colcheck})")
    D[arm] = dict(ia=ia, im=im, sc=sc, aA=aA, sA=sA, fA=fA, aM=aM, sM=sM, fM=fM)
    print(f"## {arm}: {len(ia)} item rows, {len(set(sc.tolist()))} scenes, same (scene, gid, V_g) rows in both families: {same}; "
          f"missed items automatic {int((fA == 0).sum())}, M {int((fM == 0).sum())}; max |CSV ape/signed - recomputed| = {colcheck:.2e}")

print("\n## Absolute medians (recomputed | scorer's famm_dev.json)\n")
print("| arm | order | median APE | median signed (all) | per-plate kcal APE (n) | per-plate kcal signed |\n|---|---|---|---|---|---|")
for arm in ARMS:
    d = D[arm]
    for order, a, s, scn, key in (("automatic", d["aA"], d["sA"], auto_s, arm), ("M", d["aM"], d["sM"], m_s, arm + "_M")):
        if order == "automatic":
            srows = [r for r in auto_s if r["arm"] == arm and r["kcal_pop"] == "1"]
        else:
            srows = [r for r in m_s if r["arm"] == arm and r["kcal_pop"] == "1"]
        ka = np.array([float(r["tot_k_ape"]) for r in srows if r["tot_k_ape"] != ""])
        ks = np.array([float(r["tot_k_sgn"]) for r in srows if r["tot_k_sgn"] != ""])
        J_ = J["absolute"][key]
        print(f"| {arm} | {order} | {np.median(a):.3f} ({check('ape ' + key, np.median(a), J_['median_ape'][0])}) | "
              f"{np.median(s):+.3f} ({check('signed ' + key, np.median(s), J_['median_signed_all'][0])}) | "
              f"{np.median(ka):.3f} n={len(ka)} ({check('kape ' + key, np.median(ka), J_['per_plate_kcal_ape'][0])}) | "
              f"{np.median(ks):+.3f} ({check('ksgn ' + key, np.median(ks), J_['per_plate_kcal_signed'][0])}) |")

print("\n## M minus automatic, paired (point estimate recomputed; interval from this script's own bootstrap | scorer's interval)\n")
print("| arm | median APE | scorer | median signed | scorer |\n|---|---|---|---|---|")
for arm in ARMS:
    d = D[arm]
    ba = boot_diff(d["aM"], d["aA"], d["sc"])
    bs = boot_diff(d["sM"], d["sA"], d["sc"])
    ja, js = J["paired_m_minus_auto"][arm]["median_ape"], J["paired_m_minus_auto"][arm]["median_signed_all"]
    check("paired ape point " + arm, ba[0], ja["point"])
    check("paired sgn point " + arm, bs[0], js["point"])
    d_end = max(abs(ba[1] - ja["lo"]), abs(ba[2] - ja["hi"]), abs(bs[1] - js["lo"]), abs(bs[2] - js["hi"]))
    END_DIFFS.append(d_end)
    if d_end > 0.35:
        fails.append(f"paired interval end points differ by {d_end:.2f} ({arm})")
    print(f"| {arm} | {fmt(ba)} | {ja['point']:+.2f} [{ja['lo']:+.2f}, {ja['hi']:+.2f}] | {fmt(bs)} | {js['point']:+.2f} [{js['lo']:+.2f}, {js['hi']:+.2f}] |  (largest end-point difference {d_end:.2f})")

print("\n## Contrasts inside each family, median APE (arm of the claim minus comparator)\n")
print("| id | contrast | family | recomputed | scorer |\n|---|---|---|---|---|")
for cid, (x, y) in (("C1", ("FROZEN1", "BASE")), ("C2", ("CAP", "BASE")), ("C3", ("SEG", "BASE")), ("C4", ("FROZEN1", "CAP")), ("C5", ("FROZEN1", "SEG"))):
    for fam, ka, kb in (("automatic", "aA", "aA"), ("M", "aM", "aM")):
        # item rows of the two arms are aligned by the sorted (scene, gid) keys; check
        kx = [(r["scene"], r["gid"]) for r in D[x]["ia"]]
        ky = [(r["scene"], r["gid"]) for r in D[y]["ia"]]
        if kx != ky:
            fails.append(f"{x} and {y} rows not aligned")
        t = boot_diff(D[x][ka], D[y][kb], D[x]["sc"])
        jj = J["family_contrasts"][fam][cid]["median_ape"]
        check(f"{cid} {fam} point", t[0], jj["point"])
        d_end = max(abs(t[1] - jj["lo"]), abs(t[2] - jj["hi"]))
        END_DIFFS.append(d_end)
        if d_end > 0.35:
            fails.append(f"{cid} {fam} interval end points differ by {d_end:.2f}")
        name = f"{x}{'-M' if fam == 'M' else ''} - {y}{'-M' if fam == 'M' else ''}"
        print(f"| {cid} | {name} | {fam} | {fmt(t)} | {jj['point']:+.2f} [{jj['lo']:+.2f}, {jj['hi']:+.2f}] |")

print("\n## Refinement decision, carve gate, item changes (recomputed from rows_scenes.csv / rows_items.csv | scorer)\n")
print("| arm | automatic refine / refused | M refine / refused | flips | refused->refined | refined->refused | carve gate agrees | items moving > 2 % | names changed | price flag changed (1->0 / 0->1) | scenes without flip but an item > 2 % (scorer's table code rounds the item change to 0.01 % first) |\n|---|---|---|---|---|---|---|---|---|---|---|")
for arm in ARMS:
    sa = {r["scene"]: r for r in auto_s if r["arm"] == arm}
    sm = {r["scene"]: r for r in m_s if r["arm"] == arm}
    sc_ = sorted(sa)
    acc = lambda r: r["refine_mode"] == "refine"  # noqa: E731
    flips = [s for s in sc_ if acc(sa[s]) != acc(sm[s])]
    r2f = [s for s in flips if acc(sm[s])]
    f2r = [s for s in flips if acc(sa[s])]
    cag = sum(1 for s in sc_ if sa[s]["carve_used"] == sm[s]["carve_used"])
    d = D[arm]
    ch, chs = [], []
    for ra, rm in zip(d["ia"], d["im"]):
        if int(ra["found"]) and int(rm["found"]) and float(ra["V_hat"]) > 0:
            ch.append(100.0 * (float(rm["V_hat"]) / float(ra["V_hat"]) - 1.0))
            chs.append(ra["scene"])
    ch = np.array(ch)
    n2 = int((np.abs(ch) > 2).sum())
    names = sum(1 for ra, rm in zip(d["ia"], d["im"]) if ra["pred_name"] != rm["pred_name"])
    p10 = sum(1 for ra, rm in zip(d["ia"], d["im"]) if ra["price"] == "1" and rm["price"] == "0")
    p01 = sum(1 for ra, rm in zip(d["ia"], d["im"]) if ra["price"] == "0" and rm["price"] == "1")
    moved_no_flip_unrounded = len({s for s, c in zip(chs, ch) if abs(c) > 2 and s not in flips})
    moved_no_flip = len({s for s, c in zip(chs, ch) if abs(round(float(c), 2)) > 2 and s not in flips})   # famm_table rounds each item change to 0.01 % before the scene-level test
    J_ = J["decisions"][arm]
    for nm, mine, theirs in (("n_flip", len(flips), J_["n_flip"]), ("r2f", len(r2f), len(J_["flip_refused_to_refined"])), ("f2r", len(f2r), len(J_["flip_refined_to_refused"])),
                             ("carve_agree", cag, J_["carve_agree"]), ("n2", n2, J_["n_items_abs_change_gt_2pct"]), ("names", names, J_["names_changed_items"]),
                             ("noflip", moved_no_flip, J_["n_items_changing_scene_set_without_flip"]), ("both", len(ch), J_["n_items_both_found"])):
        check(f"{arm} {nm}", mine, theirs)
    cnt = lambda rows, key, val: sum(1 for s in sc_ if rows[s][key] == val)  # noqa: E731
    print(f"| {arm} | {cnt(sa, 'refine_mode', 'refine')} / {cnt(sa, 'refine_mode', 'refused')} | {cnt(sm, 'refine_mode', 'refine')} / {cnt(sm, 'refine_mode', 'refused')} | {len(flips)} | {len(r2f)} | {len(f2r)} | "
          f"{cag} / {len(sc_)} | {n2} of {len(ch)} | {names} | {p10} / {p01} | {moved_no_flip} of {len(sc_) - len(flips)} (unrounded test: {moved_no_flip_unrounded}) |")
    print(f"|   | carve automatic True {cnt(sa, 'carve_used', 'True')} False {cnt(sa, 'carve_used', 'False')}; M True {cnt(sm, 'carve_used', 'True')} False {cnt(sm, 'carve_used', 'False')} | item change median {np.median(ch):+.2f} % (p10 {np.percentile(ch, 10):+.1f}, p90 {np.percentile(ch, 90):+.1f}; min {ch.min():+.1f}, max {ch.max():+.1f}) |||||||||")

print("\n## Item error inside flipped and unflipped scenes (descriptive; the groups are defined by the outcome of the refinement decision, no interval, no label)\n")
print("| arm | group | scenes | items | median APE automatic -> M | median signed automatic -> M | items better / worse | median item APE change (points) |\n|---|---|---|---|---|---|---|---|")
for arm in ARMS:
    sa = {r["scene"]: r for r in auto_s if r["arm"] == arm}
    sm = {r["scene"]: r for r in m_s if r["arm"] == arm}
    acc = lambda r: r["refine_mode"] == "refine"  # noqa: E731
    r2f = {s for s in sa if not acc(sa[s]) and acc(sm[s])}
    f2r = {s for s in sa if acc(sa[s]) and not acc(sm[s])}
    d = D[arm]
    sc_item = np.array([r["scene"] for r in d["ia"]], object)
    for lab, scenes in (("refused -> refined", r2f), ("refined -> refused", f2r), ("no flip", set(sa) - r2f - f2r)):
        sel = np.array([s in scenes for s in sc_item])
        if not sel.any():
            print(f"| {arm} | {lab} | 0 | 0 | - | - | - | - |")
            continue
        a, m = d["aA"][sel], d["aM"][sel]
        sa_, sm_ = d["sA"][sel], d["sM"][sel]
        print(f"| {arm} | {lab} | {len(scenes)} | {int(sel.sum())} | {np.median(a):.1f} -> {np.median(m):.1f} | {np.median(sa_):+.1f} -> {np.median(sm_):+.1f} | "
              f"{100 * np.mean(m < a):.0f} % / {100 * np.mean(m > a):.0f} % | {np.median(m - a):+.2f} |")

print("\n## Verdict of the recomputation\n")
if fails:
    print("DISAGREEMENTS:", "; ".join(fails))
    sys.exit(1)
print("all point estimates, counts and medians agree with famm_dev.json; interval end points agree within Monte Carlo error "
      f"(largest difference over the {len(END_DIFFS)} intervals re-bootstrapped here: {max(END_DIFFS):.3f} points; allowed 0.35).")
