"""Tables for the oracle-substitution ladder (local, numpy only).

    python -m eval.errbudget_ladder_report RAW_DIR OUT_DIR       # RAW_DIR = rsync of cluster resume_diag/ladder/{runs,hull,nf/*/true/orbit/*/done}

Writes OUT_DIR/{ladder.md, rows.csv, worst15_<bench>.csv, repro.txt}.  APE = 100|est/gt - 1|, signed = 100(est/gt - 1); CI = paired bootstrap
(10000 resamples over items; single-item scenes, so item = scan) of the CHANGE in median APE vs the default row.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
REC = {"mf3d": (REPO / "results/metafood3d/e2e/runs/gate_validation/raw/off/A/orbit", None),
       "nv3d_c": (REPO / "results/nv3d/e2e/gate_validation/raw/g_c_off/A/orbit", None),
       "nv3d_d": (REPO / "results/nv3d/e2e/gate_validation/raw/g_d_off/A/orbit", None)}
BENCHES = ["mf3d", "nv3d_c", "nv3d_d"]
TYPES = ["round", "flat", "leafy/thin", "piled", "irregular"]
ORDER = {"mf3d": ["default", "a", "c07", "c0", "ac07", "ac0", "ac_m025", "d13", "d26"],
         "nv3d_c": ["default", "a", "c07", "c0", "ac07", "ac0", "ac_m025", "d13", "d26"],
         "nv3d_d": ["default", "a", "b", "c07", "c0", "ab", "abc07", "abc0", "abc_m025", "d13", "d26"]}
LABEL = {
    "default": "DEFAULT (pose-corr off, auto carve, shell 0.7)",
    "a": "(a) GT support plane (alone)",
    "b": "(b) GT camera poses (alone)",
    "c07": "(c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0.7",
    "c0": "(c) noise-free depth (alone), forced carve, floor margin 1 mm, shell 0",
    "ac07": "cum: a + c, shell 0.7",
    "ac0": "cum: a + c, shell 0",
    "ab": "cum: a + b",
    "abc07": "cum: a + b + c, shell 0.7",
    "abc0": "cum: a + b + c, shell 0",
    "ac_m025": "cum: a + c, margin 0.25 mm, shell 0 (2 mm voxels still)",
    "abc_m025": "cum: a + b + c, margin 0.25 mm, shell 0 (2 mm voxels still)",
    "d13": "cum (d): ideal 0.5 mm carve, exact plane + noise-free depth, margin 0, the 13 views run_meal keeps (stride 2)",
    "d26": "cum (d)+(e): ideal 0.5 mm carve, all 26 views = VH_ideal (all-oracle pipeline error = hidden-volume term)",
    "f": "(f) ref: plane-closing ideal height map of the GT mesh (2 mm cells)",
}


def shape_type(kind, extent_cm, fill):
    e = sorted(extent_cm)
    if kind == "leaves":
        return "leafy/thin"
    if kind in ("pile", "topping"):
        return "piled"
    if e[0] / e[-1] < 0.3:
        return "flat"
    if fill < 0.45:
        return "irregular"
    return "round"


def boot_delta(a, b, B=10000, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    ix = rng.integers(0, len(a), (B, len(a)))
    d = np.median(b[ix], 1) - np.median(a[ix], 1)
    return float(np.median(b) - np.median(a)), *np.percentile(d, [2.5, 97.5])


def load(raw: Path):
    """rows[bench][key] = {setting: est_ml}, meta[bench][key]"""
    rows, meta = {}, {}
    hull = {}
    for p in (raw / "hull").glob("*/*.json"):
        hull[p.stem] = json.loads(p.read_text())
    for b in BENCHES:
        rows[b], meta[b] = {}, {}
        for p in sorted((raw / "runs" / b).glob("*/*.json")):
            r = json.loads(p.read_text())
            if "error" in r:
                continue
            rows[b].setdefault(r["key"], {})[r["setting"]] = r
        for k, d in rows[b].items():
            if "default" not in d:
                continue
            h = hull.get(k)
            r0 = d["default"]
            it = r0["items"][0] if r0["items"] else {}
            meta[b][k] = {"gt": r0["gt_ml"], "kind": it.get("kind", "pile"), "hull": h}
            if h:
                d["d13"] = {"est_ml": h["vh05_n13"]}
                d["d26"] = {"est_ml": h["vh05_n26"]}
                d["f"] = {"est_ml": h["gt_topmap_ml"]}
                meta[b][k]["type"] = shape_type(meta[b][k]["kind"], h["extent_cm"], h["gt_fill"])
    return rows, meta


def heldout_mf3d(raw: Path, keys):
    """cells.py rule: dev = even index of the sorted unique (lower-case, bowl-stripped) categories of the 125; held-out = odd."""
    cats = {k: re.sub(r"\(bowl\)", "", k.split("__")[0].replace("_", " ")).strip().lower() for k in keys}
    # gt.json category is 'Corn_Stick' etc.; cells.py uses gt['category'] lowered WITHOUT replacing '_' -> same ordering rule
    cats = {k: re.sub(r"\(bowl\)", "", k.split("__")[0]).strip().lower() for k in keys}
    uc = sorted(set(cats.values()))
    dev = {c for i, c in enumerate(uc) if i % 2 == 0}
    return {k: cats[k] not in dev for k in keys}, cats


def stats(rows, meta, keys, setting):
    est = np.array([rows[k][setting]["est_ml"] for k in keys])
    gt = np.array([meta[k]["gt"] for k in keys])
    s = 100 * (est / gt - 1)
    return s


def table(rows, meta, keys, order, title):
    ks = [k for k in keys if all(s in rows[k] for s in order)]
    out = [f"\n**{title}** (n={len(ks)})\n", "| setting | n | median APE % | median signed % | mean APE % | d median APE vs default [95% CI] |", "|---|---|---|---|---|---|"]
    base = np.abs(stats(rows, meta, ks, "default"))
    for s in order:
        sg = stats(rows, meta, ks, s)
        ap = np.abs(sg)
        ci = "-" if s == "default" else "%+.2f [%+.2f, %+.2f]" % boot_delta(base, ap)
        out.append(f"| {LABEL[s]} | {len(ks)} | {np.median(ap):.2f} | {np.median(sg):+.2f} | {ap.mean():.2f} | {ci} |")
    return "\n".join(out), ks


def breakdown(rows, meta, keys, order, group, title, groups):
    out = [f"\n**{title}**\n", "| group | n | " + " | ".join(f"{s}: APE / signed" for s in order) + " |", "|---|---|" + "---|" * len(order)]
    for g in groups:
        ks = [k for k in keys if group(k) == g]
        if not ks:
            continue
        cells = []
        for s in order:
            sg = stats(rows, meta, ks, s)
            cells.append(f"{np.median(np.abs(sg)):.1f} / {np.median(sg):+.1f}")
        out.append(f"| {g} | {len(ks)} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def main():
    raw, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rows, meta = load(raw)
    md = ["# Oracle-substitution ladder (generated by eval/errbudget_ladder_report.py)\n"]
    # ---------------- reproduction
    rep = []
    for b in BENCHES:
        rd = REC[b][0]
        diffs, n = [], 0
        for k, d in rows[b].items():
            p = rd / f"{k}.json"
            if not p.exists() or "default" not in d:
                continue
            j = json.loads(p.read_text())
            if "error" in j:
                continue
            old = sum(i.get("volume_ml") or 0 for i in j["result"]["items"] if i["volume_envelope_ml"] > 0)
            diffs.append(abs(d["default"]["est_ml"] / old - 1))
            n += 1
        diffs = np.array(diffs)
        rep.append(f"{b}: n={n} scans compared with the recorded gate_validation OFF run; max rel diff {diffs.max():.3e}, median {np.median(diffs):.3e}, "
                   f"scans with rel diff > 1e-6: {(diffs > 1e-6).sum()}, > 1e-3: {(diffs > 1e-3).sum()}, > 1%: {(diffs > 0.01).sum()}")
    (out / "repro.txt").write_text("\n".join(rep) + "\n")
    md += ["## Reproduction of the default\n", "```", *rep, "```\n"]
    # ---------------- ladder tables
    csv_rows = []
    sets = {}
    ho, cats = heldout_mf3d(raw, list(meta["mf3d"]))
    for b in BENCHES:
        ks_all = sorted(k for k in meta[b] if meta[b][k].get("hull"))
        sets[(b, "all")] = ks_all
    sets[("mf3d", "held-out")] = [k for k in sets[("mf3d", "all")] if ho[k]]
    for (b, nm), ks in sets.items():
        t, kk = table(rows[b], meta[b], ks, ORDER[b] + ["f"], f"{b} {nm}")
        md.append(f"### Ladder: {b} {nm}\n{t}\n")
        for k in kk:
            for s in ORDER[b] + ["f"]:
                csv_rows.append([b, nm, k, s, rows[b][k][s]["est_ml"], meta[b][k]["gt"]])
    with open(out / "rows.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["bench", "set", "key", "setting", "est_ml", "gt_ml"])
        w.writerows(csv_rows)
    # ---------------- breakdowns
    show = {"mf3d": ["default", "a", "c0", "d26"], "nv3d_c": ["default", "a", "c0", "d26"], "nv3d_d": ["default", "b", "abc0", "d26"]}
    for (b, nm), ks in sets.items():
        ks = [k for k in ks if all(s in rows[b][k] for s in show[b])]
        tq = np.percentile([meta[b][k]["gt"] for k in ks], [100 / 3, 200 / 3])
        sz = lambda k: "small" if meta[b][k]["gt"] <= tq[0] else "mid" if meta[b][k]["gt"] <= tq[1] else "large"   # noqa: E731
        md.append(f"### Breakdown: {b} {nm}; cells = median APE % / median signed % (settings: {', '.join(show[b])})\n")
        md.append(breakdown(rows[b], meta[b], ks, show[b], lambda k: meta[b][k]["type"], "by shape class", TYPES + ["ALL"]) if False else
                  breakdown(rows[b], meta[b], ks, show[b], lambda k: meta[b][k]["type"], "by shape class", TYPES))
        md.append(breakdown(rows[b], meta[b], ks, show[b], sz, f"by size tercile of GT volume (<= {tq[0]:.0f} mL, <= {tq[1]:.0f} mL, larger)", ["small", "mid", "large"]))
    # ---------------- hidden volume + view sweep
    for b, fam in (("mf3d", "mf3d"), ("nv3d_c", "nv3d")):
        ks = sets[(b, "all")]
        H = [meta[b][k]["hull"] for k in ks]
        gt = np.array([h["gt_ml"] for h in H])
        md.append(f"\n### Hull excess over GT (visual hull of the views, depth carving, noise-free, exact plane), {b}, n={len(ks)}; signed % = 100(VH/GT - 1)\n")
        md.append("| hull | median signed % | median APE % | p90 signed % | min signed % | n with VH < GT-1% |\n|---|---|---|---|---|---|")
        for nm, key in (("0.5 mm, 26 views (VH_ideal)", "vh05_n26"), ("0.5 mm, 13 views (run_meal stride 2)", "vh05_n13"), ("1 mm, 12 orbit views", "vh1_n12"),
                        ("1 mm, 24 orbit views", "vh1_n24"), ("1 mm, 26 views", "vh1_n26"),
                        ("1 mm, 26 views, silhouette only (no depth carving)", "vh1_sil26"),
                        ("1 mm, 100 ideal orbit views", "vh1_orbit100"), ("1 mm, 100 ideal hemisphere views", "vh1_sphere100"),
                        ("GT plane-closing height map (2 mm)", "gt_topmap_ml")):
            e = np.array([h[key] for h in H])
            s = 100 * (e / gt - 1)
            md.append(f"| {nm} | {np.median(s):+.2f} | {np.median(np.abs(s)):.2f} | {np.percentile(s, 90):+.2f} | {s.min():+.1f} | {(s < -1).sum()} |")
        by = {}
        for k, h in zip(ks, H):
            by.setdefault(meta[b][k]["type"], []).append(100 * (h["vh05_n26"] / h["gt_ml"] - 1))
        md.append("\nVH_ideal (0.5 mm, 26 views) excess by shape class: " + "; ".join(f"{t}: n={len(by[t])}, median {np.median(by[t]):+.1f} %" for t in TYPES if t in by) + "\n")
    # ---------------- decomposition of the default: hidden volume (VH_ideal vs GT) + what the pipeline's carving does relative to the ideal hull
    md.append("\n### Default = hidden volume + carve-vs-ideal-hull (per item, signed %; median over items)\n")
    md.append("| set | n | default | VH_ideal vs GT (hidden volume, 26 views) | default vs VH_ideal (carve effect: erosion by margin/noise/2 mm voxels + shell 0.7, 13 views) | Pearson r(default, VH_ideal excess) | share of items with VH_ideal excess > 5 % | share with default APE < 5 % |\n|---|---|---|---|---|---|---|---|")
    for (b, nm), ks in sets.items():
        d0 = stats(rows[b], meta[b], ks, "default")
        dv = stats(rows[b], meta[b], ks, "d26")
        cv = 100 * ((1 + d0 / 100) / (1 + dv / 100) - 1)
        md.append(f"| {b} {nm} | {len(ks)} | {np.median(d0):+.2f} | {np.median(dv):+.2f} | {np.median(cv):+.2f} | {np.corrcoef(d0, dv)[0, 1]:+.2f} | {(dv > 5).mean():.2f} | {(np.abs(d0) < 5).mean():.2f} |")
    # ---------------- worst 15
    wsets = [("mf3d", "held-out"), ("nv3d_c", "all"), ("nv3d_d", "all")]
    for b, nm in wsets:
        ks = sets[(b, nm)]
        sg = {k: float(stats(rows[b], meta[b], [k], "default")[0]) for k in ks}
        worst = sorted(ks, key=lambda k: -abs(sg[k]))[:15]
        with open(out / f"worst15_{b}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            cols = ["key", "type", "gt_ml", "default_signed", "a", "b", "c0", "ac0", "d26", "gt_topmap", "plane_off_mm", "sigma_hat_mm", "margin_mm", "extent_cm", "gt_fill", "drift_rms_mm"]
            drift = json.loads((REPO / "results/error_budget/ladder/drift_stats.json").read_text()) if b == "nv3d_d" else {}
            w.writerow(cols)
            for k in worst:
                d, m = rows[b][k], meta[b][k]
                sgn = lambda s: round(float(stats(rows[b], meta[b], [k], s)[0]), 1) if s in d else ""   # noqa: E731
                cv = d["default"].get("carve") or {}
                w.writerow([k, m["type"], round(m["gt"], 1), round(sg[k], 1), sgn("a"), sgn("b"), sgn("c0"), sgn("ac0"), sgn("d26"), sgn("f"),
                            round(d["default"].get("plane_off_mm", float("nan")), 2), round(cv.get("sigma_mm") or float("nan"), 2),
                            round(cv.get("margin_mm") or float("nan"), 2), m["hull"]["extent_cm"], round(m["hull"]["gt_fill"], 2), round(drift[k]["trans_rms_mm"], 1) if k in drift else ""])
        md.append(f"\n### Worst 15 at default, {b} {nm} (signed %, see worst15_{b}.csv)\n")
    # ---------------- drifted decomposition
    kd = [k for k in sets[("nv3d_d", "all")] if k in rows["nv3d_c"] and "default" in rows["nv3d_c"][k] and "b" in rows["nv3d_d"][k]]
    ap = lambda r, s, ks: np.abs(stats(r, meta["nv3d_d"], ks, s))   # noqa: E731
    dd, bb = ap(rows["nv3d_d"], "default", kd), ap(rows["nv3d_d"], "b", kd)
    cc = np.abs(100 * (np.array([rows["nv3d_c"][k]["default"]["est_ml"] for k in kd]) / np.array([meta["nv3d_d"][k]["gt"] for k in kd]) - 1))
    md.append("\n### NV-3D drifted: pose drift vs 2.8 vs 2.0 mm sigma (paired, same %d objects)\n" % len(kd))
    md.append("| config | median APE % | median signed % |\n|---|---|---|")
    for nm, a_ in (("drifted poses, sigma 2.8 (benchmark default)", dd), ("TRUE poses, sigma 2.8 (scans_d)", bb), ("TRUE poses, sigma 2.0 (clean benchmark)", cc)):
        md.append(f"| {nm} | {np.median(a_):.2f} | - |")
    d1 = boot_delta(dd, bb)
    d2 = boot_delta(bb, cc)
    md.append(f"\npose drift effect (default -> true poses, sigma fixed 2.8): {d1[0]:+.2f} pp [{d1[1]:+.2f}, {d1[2]:+.2f}]; sigma effect (2.8 -> 2.0, true poses): {d2[0]:+.2f} pp [{d2[1]:+.2f}, {d2[2]:+.2f}]\n")
    dr = json.loads((REPO / "results/error_budget/ladder/drift_stats.json").read_text())
    rms = np.array([dr[k]["trans_rms_mm"] for k in kd])
    rk = lambda x: np.argsort(np.argsort(x)).astype(float)   # noqa: E731
    md.append(f"Spearman(default APE, drift translation RMS) = {np.corrcoef(rk(rms), rk(dd))[0, 1]:+.2f}; with TRUE poses (b) = {np.corrcoef(rk(rms), rk(bb))[0, 1]:+.2f}. "
              + "Default median APE by drift RMS tercile: " + ", ".join(
                  f"{lo:.0f}-{hi:.0f} mm: {np.median(dd[(rms >= lo) & (rms <= hi)]):.1f} % (n={((rms >= lo) & (rms <= hi)).sum()})"
                  for lo, hi in zip(np.r_[rms.min(), np.percentile(rms, [100 / 3, 200 / 3])], np.r_[np.percentile(rms, [100 / 3, 200 / 3]), rms.max()])) + "\n")
    (out / "ladder.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
