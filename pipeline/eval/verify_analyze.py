"""Independent scoring of the verification runs (own metric + own paired bootstrap; does not import any other eval script).

    python pipeline/eval/verify_analyze.py CSV_DIR [--est estsum|estall]
CSV_DIR holds mf3d.csv, mf3dd.csv, nvc.csv, nvd.csv (+ *_vols.json) from verify_collect.py (cluster) and keys_mf3d_heldout.txt is read from the repo.
Labels: rec_<cfg> = the run recorded earlier by the claim's author (resume_hull/out), ver_<cfg> = my re-run from the clean commit.
APE = |est/GT - 1| in %, signed = (est/GT - 1) in %, IQR is of the signed error, d = change of the median APE (config - reference), paired bootstrap CI over
scans (10k resamples, seed 12345), one set of resample indices shared by both configs.
"""
import csv
import json
import sys
import zlib
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
HELD = set((REPO / "results/error_budget/ladder/keys_mf3d_heldout.txt").read_text().strip().split(","))
D = Path(sys.argv[1])
EST = "estsum"
if "--est" in sys.argv:
    EST = sys.argv[sys.argv.index("--est") + 1]


def fl(x):
    try:
        return float(x) if x not in ("", None) else np.nan
    except ValueError:
        return np.nan


def load(name):
    return list(csv.DictReader(open(D / f"{name}.csv")))


def truth(r):
    return fl(r["truth_mesh"])


def get(rows, lab):
    """(est array, ok mask) for the label over rows; missing / error / no-item scans -> NaN."""
    e = np.array([fl(r.get(f"{EST}_{lab}")) if r.get(f"status_{lab}") == "ok" else np.nan for r in rows])
    return e


def stats(est, gt):
    ok = np.isfinite(est) & np.isfinite(gt) & (gt > 0)
    s = 100 * (est[ok] / gt[ok] - 1)
    a = np.abs(s)
    return dict(n=int(ok.sum()), of=len(est), med=np.median(a), bias=np.median(s), iqr=np.subtract(*np.percentile(s, [75, 25])), u5=(a < 5).mean() * 100,
                mean=a.mean(), p90=np.percentile(a, 90), mx=a.max())


def boot(a_ape, b_ape, n=10000, seed=12345):
    rng = np.random.default_rng(seed)
    ix = rng.integers(0, len(a_ape), (n, len(a_ape)))
    d = np.median(b_ape[ix], 1) - np.median(a_ape[ix], 1)
    return np.median(b_ape) - np.median(a_ape), *np.percentile(d, [2.5, 97.5])


def fmt(s):
    return f"n={s['n']}/{s['of']} med {s['med']:.2f} bias {s['bias']:+.2f} IQR {s['iqr']:.1f} <5% {s['u5']:.0f}% mean {s['mean']:.2f} p90 {s['p90']:.1f} max {s['mx']:.0f}"


def compare(title, rows, ref, cfgs):
    gt = np.array([truth(r) for r in rows])
    E = {c: get(rows, c) for c in [ref] + cfgs}
    print(f"\n### {title}  (rows {len(rows)})")
    for c in [ref] + cfgs:
        line = f"  {c:18s} {fmt(stats(E[c], gt))}"
        if c != ref:
            m = np.isfinite(E[c]) & np.isfinite(E[ref]) & (gt > 0)
            d, lo, hi = boot(np.abs(100 * (E[ref][m] / gt[m] - 1)), np.abs(100 * (E[c][m] / gt[m] - 1)))
            line += f" | d vs {ref}: {d:+.2f} [{lo:+.2f},{hi:+.2f}] (n paired {m.sum()})"
        print(line)


def agreement(name, rows, labs):
    """per-scan bit comparison between recorded and re-run volumes."""
    vols = json.load(open(D / f"{name}_vols.json"))
    for lab in labs:
        r_, v_ = f"rec_{lab}", f"ver_{lab}"
        a, b = get(rows, r_), get(rows, v_)
        both = np.isfinite(a) & np.isfinite(b)
        ident = (a[both] == b[both])
        rel = np.abs(b[both] / a[both] - 1)
        item_ident = sum(1 for k in vols if r_ in vols[k] and v_ in vols[k] and vols[k][r_] == vols[k][v_])
        item_n = sum(1 for k in vols if r_ in vols[k] and v_ in vols[k])
        print(f"  {name} {lab:11s}: both ok {both.sum()}/{len(rows)}; est identical {ident.sum()}, differ {(~ident).sum()}"
              + (f"; rel diff of differing: median {np.median(rel[~ident]):.2e} max {rel.max():.2e}" if (~ident).any() else "")
              + f"; per-item list identical {item_ident}/{item_n}")


def status_counts(name, rows, labs):
    for lab in labs:
        c = {}
        for r in rows:
            s = r.get(f"status_{lab}", "absent")
            c[s] = c.get(s, 0) + 1
        print(f"  {name} {lab}: {c}")


def main():
    mf, mfd, nvc, nvd = load("mf3d"), load("mf3dd"), load("nvc"), load("nvd")
    print(f"estimate definition: {EST}; bowls in MF3D dir: {sum(r['bowl']=='1' for r in mf)} of {len(mf)}; NV ref-truth scans: {sum(r['truth_src']=='ref' for r in nvc)} of {len(nvc)}")
    for nm, rows, labs in (("mf3d", mf, ["rec_default", "ver_default", "rec_fAC", "ver_fAC", "ver_pr_default"]), ("nvc", nvc, ["rec_default", "ver_default", "rec_fAC", "ver_fAC", "ver_pr_default"]),
                           ("nvd", nvd, ["rec_default", "ver_default", "rec_pr_default", "ver_pr_default", "ver_pr2_default", "rec_pr_fAC", "ver_pr_fAC", "ver_pr2_fAC"]),
                           ("mf3dd", mfd, ["rec_default", "ver_default", "rec_pr_default", "ver_pr_default", "ver_pr2_default", "rec_pr_fAC", "ver_pr_fAC", "ver_pr2_fAC"])):
        print(f"\nrun status {nm}")
        status_counts(nm, rows, labs)

    def mfsel(rows):
        nb = [r for r in rows if r["bowl"] == "0"]
        return {"MF3D watertight 125": [r for r in nb if r["watertight"] == "1"],
                "MF3D held-out 63": [r for r in nb if r["watertight"] == "1" and r["key"] in HELD],
                "MF3D dev 62": [r for r in nb if r["watertight"] == "1" and r["key"] not in HELD],
                "MF3D non-watertight 165 (sheet vol)": [r for r in nb if r["watertight"] == "0"],
                "MF3D all non-bowl (watertight + sheet)": nb,
                "MF3D ALL incl. 9 bowls": rows}

    def nvsel(rows):
        nb = [r for r in rows if r["truth_src"] != "ref"]
        te = [r for r in nb if zlib.crc32(r["key"].encode()) % 2 == 1]
        de = [r for r in nb if zlib.crc32(r["key"].encode()) % 2 == 0]
        return {"NV-3D 99 closed/mass-GT": nb, "NV-3D ALL 105": rows, "NV-3D test half": te, "NV-3D dev half": de}

    print("\n\n=== CLEAN SETS (default vs AC+frac), re-run (ver) and recorded (rec) ===")
    for nm, sel in list(mfsel(mf).items()) + list(nvsel(nvc).items()):
        rows = sel
        compare(nm + " [ver]", rows, "ver_default", ["ver_fAC"])
        compare(nm + " [rec]", rows, "rec_default", ["rec_fAC"])
    print("\n=== CLEAN SETS: refine on clean data (ver_pr_default vs ver_default) ===")
    for nm, sel in (("MF3D watertight 125", mfsel(mf)["MF3D watertight 125"]), ("MF3D held-out 63", mfsel(mf)["MF3D held-out 63"]), ("NV-3D 99", nvsel(nvc)["NV-3D 99 closed/mass-GT"]), ("NV-3D ALL 105", nvc)):
        compare(nm, sel, "ver_default", ["ver_pr_default"])
        lab = "ver_pr_default"
        ms = [r.get(f"refmode_{lab}") for r in sel]
        print(f"    accepted(refine mode): {sum(m=='refine' for m in ms)}/{len(ms)}; refused {sum(m=='refused' for m in ms)}; other {[m for m in set(ms) if m not in ('refine','refused')]}")
    print("\n=== DRIFTED SETS ===")
    for nm, sel in list(nvsel(nvd).items()) + list(mfsel(mfd).items()):
        for pre in ("ver", "rec"):
            compare(f"{nm} [{pre}]", sel, f"{pre}_default", [f"{pre}_pr_default", f"{pre}_pr_fAC"])
            if pre == "ver":
                compare(f"{nm} [ver] refine-only -> AC+frac+refine", sel, "ver_pr_default", ["ver_pr_fAC", "ver_pr2_default", "ver_pr2_fAC"])
        # accepted fraction
        ms = [r.get("refmode_ver_pr_fAC") for r in sel]
        print(f"    accepted by refine (ver_pr_fAC): {sum(m=='refine' for m in ms)}/{len(ms)}")
    print("\n=== PER-SCAN AGREEMENT recorded vs re-run ===")
    for nm, rows, labs in (("mf3d", mf, ["default", "fAC"]), ("nvc", nvc, ["default", "fAC"]), ("nvd", nvd, ["default", "pr_default", "pr_fAC"]), ("mf3dd", mfd, ["default", "pr_default", "pr_fAC"])):
        agreement(nm, rows, labs)
    print("\n=== RUN-TO-RUN (ver pr vs ver pr2) ===")
    for nm, rows in (("nvd", nvd), ("mf3dd", mfd)):
        for c in ("pr_default", "pr_fAC"):
            a, b = get(rows, f"ver_{c}"), get(rows, f"ver_pr2_{c.replace('pr_', '')}")
            m = np.isfinite(a) & np.isfinite(b)
            rel = np.abs(b[m] / a[m] - 1)
            print(f"  {nm} {c}: identical {(a[m]==b[m]).sum()}/{m.sum()}, max rel diff {rel.max():.2e}, median of differing {np.median(rel[a[m]!=b[m]]) if (a[m]!=b[m]).any() else 0:.2e}")
    print("\n=== NV-3D drifted dev vs test balance ===")
    nb = [r for r in nvd if r["truth_src"] != "ref"]
    for nm, sub in (("dev", [r for r in nb if zlib.crc32(r["key"].encode()) % 2 == 0]), ("test", [r for r in nb if zlib.crc32(r["key"].encode()) % 2 == 1])):
        t = np.array([truth(r) for r in sub])
        cats = {}
        for r in sub:
            cats[r["category"]] = cats.get(r["category"], 0) + 1
        print(f"  {nm}: n={len(sub)} GT volume mL median {np.median(t):.0f} IQR [{np.percentile(t,25):.0f},{np.percentile(t,75):.0f}], <30 mL: {(t<30).sum()}, <60 mL: {(t<60).sum()}, >200 mL {(t>200).sum()}; n categories {len(cats)}")
    cd_ = {r["category"] for r in nb if zlib.crc32(r["key"].encode()) % 2 == 0}
    ct_ = [r["category"] for r in nb if zlib.crc32(r["key"].encode()) % 2 == 1]
    print(f"  category overlap: dev {len(cd_)} categories, test {len(set(ct_))}, shared {len(cd_ & set(ct_))}; test items whose category also occurs in dev: {sum(c in cd_ for c in ct_)}/{len(ct_)}")
    print("  GT-volume size bins (all 99) vs default/refine/AC+frac+refine median APE: ")
    t = np.array([truth(r) for r in nb])
    ed, er, ef = get(nb, "ver_default"), get(nb, "ver_pr_default"), get(nb, "ver_pr_fAC")
    for lo, hi in ((0, 30), (30, 100), (100, 1e9)):
        m = (t >= lo) & (t < hi)
        print(f"   {lo}-{hi} mL n={m.sum()}: default {stats(ed[m], t[m])['med']:.1f}, refine {stats(er[m], t[m])['med']:.1f}, AC+frac+refine {stats(ef[m], t[m])['med']:.1f}")
    # drifted: dev vs test default per size
    for nm, sub in (("dev", [i for i, r in enumerate(nb) if zlib.crc32(r["key"].encode()) % 2 == 0]), ("test", [i for i, r in enumerate(nb) if zlib.crc32(r["key"].encode()) % 2 == 1])):
        sub = np.array(sub)
        print(f"   {nm}: default {stats(ed[sub], t[sub])['med']:.2f}, refine {stats(er[sub], t[sub])['med']:.2f}, AC+frac+refine {stats(ef[sub], t[sub])['med']:.2f}")


main()
