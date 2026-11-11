"""Tables for the SAM 3D x carve fusion on MF3D / NV-3D single items (reads the rows of eval.s3dfuse_run; numpy only).

    python -m eval.s3dfuse_report --rows OUT/mf3d --set mf3d --tune  --out OUT/report_mf3d        # picks the fusion config on MF3D dev, writes config.json
    python -m eval.s3dfuse_report --rows OUT/nv3d --set nv3d --config OUT/report_mf3d/config.json --out OUT/report_nv3d

Splits (MF3D): watertight 125 = dev 62 + held-out 63 (odd-index lower-case categories of the sorted unique categories of the 125: errbudget_ladder_report rule);
non-watertight objects scored against the sheet volume are never used for any fit or for this tuning; "held-out part" = category in the held-out category set.
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sam3d_fuse.analyze import DEEPS, TOLS  # noqa: E402
from sam3d_fuse.stats import ape, boot_delta, fmt_row, signed, summarize  # noqa: E402

RULES = ("median", "top", "oblique", "best", "vote")


def ckey(tol, deep):
    return f"t{tol:g}_d{'inf' if deep is None else format(deep, 'g')}"


def load(rows_dir: Path) -> list[dict]:
    rows = []
    for p in sorted(rows_dir.glob("*.json")):
        r = json.loads(p.read_text())
        if "error" not in r and r.get("views") is not None:
            rows.append(r)
    return rows


def truth_of(r, dset):
    if dset == "mf3d":
        return r["mesh_vol"] if r["watertight"] and r.get("mesh_vol") and np.isfinite(r["mesh_vol"]) else r["sheet_vol"]
    return r["sheet_vol"]


def pick(r, rule, combo):
    v = [x for x in r["views"] if combo in x["fused"]]
    if not v:
        return np.nan
    if rule == "vote":
        return r["vote"][combo]
    if rule == "median":
        return float(np.median([x["fused"][combo] for x in v]))
    if rule == "top":
        return max(v, key=lambda x: x["elev"])["fused"][combo]
    if rule == "oblique":
        return min(v, key=lambda x: x["elev"])["fused"][combo]
    return min(v, key=lambda x: x["cost"])["fused"][combo]       # best: lowest registration cost


def pick_sam(r, rule, field):
    v = r["views"]
    if not v:
        return np.nan
    if rule in ("median", "vote"):
        return float(np.median([x[field] for x in v]))
    if rule == "top":
        return max(v, key=lambda x: x["elev"])[field]
    if rule == "oblique":
        return min(v, key=lambda x: x["elev"])[field]
    return min(v, key=lambda x: x["cost"])[field]


def pick_oracle(r, combo):
    return r["oracle"][combo] if r.get("oracle") else np.nan


def splits(rows, dset):
    if dset != "mf3d":
        return {r["key"]: "all" for r in rows}
    cat = lambda r: re.sub(r"\(bowl\)", "", r["category"]).strip().lower()
    wt = sorted({cat(r) for r in rows if r["watertight"]})
    dev = {c for i, c in enumerate(wt) if i % 2 == 0}
    out = {}
    for r in rows:
        c = cat(r)
        out[r["key"]] = ("wt_dev" if c in dev else "wt_held") if r["watertight"] else ("nw_dev" if c not in wt or c in dev else "nw_held")
    return out


def shape_type(r):
    if r.get("kind") in ("pile", "topping", "leaves"):
        return "pile"
    if r.get("gt_h_over_L") is not None and r["gt_h_over_L"] < 0.3:
        return "flat"
    if r.get("gt_boxfill") is not None and r["gt_boxfill"] < 0.45:
        return "irregular"
    return "rounded"


def variants(rows, cfg):
    c = ckey(cfg["tol"], cfg["deep"])
    est = {"default (carve+frac)": [r["default_ml"] for r in rows], "carve+shell only": [r["shell_only_ml"] for r in rows],
           "fused SAM 3D": [pick(r, cfg["rule"], c) for r in rows],
           "SAM 3D alone (registered)": [pick_sam(r, cfg["rule"], "sam_full_ml") for r in rows],
           "SAM 3D alone (visible-only fit)": [pick_sam(r, cfg["rule"], "sam_vis_ml") for r in rows],
           "no-prior harmonic closure": [r["harmonic_ml"] for r in rows],
           "oracle fusion (GT mesh)": [pick_oracle(r, c) for r in rows]}
    return {k: np.array(v, float) for k, v in est.items()}


def table(rows, cfg, dset, title, groups=False):
    if not rows:
        return f"### {title}\n\n(no items)\n"
    t = np.array([truth_of(r, dset) for r in rows], float)
    est = {k: v for k, v in variants(rows, cfg).items() if np.isfinite(v).any()}      # no oracle on non-watertight items
    ok = np.ones(len(rows), bool)
    for v in est.values():
        ok &= np.isfinite(v)
    if not ok.all():
        rows = [r for r, o in zip(rows, ok) if o]
        t = t[ok]
        est = {k: v[ok] for k, v in est.items()}
    if len(rows) == 0:
        return f"### {title}\n\n(no items with all variants)\n"
    g = [r["key"] for r in rows] if not groups else [r["key"].split("__")[0] for r in rows]
    d, s = est["default (carve+frac)"], est["carve+shell only"]
    out = [f"### {title} (n = {len(rows)})", "", "| variant | n | median APE | median signed | mean signed | mean APE | p90 | < 5 % | d median APE vs default [95 % CI] | vs shell-only [95 % CI] |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in est.items():
        out.append(fmt_row(k, v, t, ref=[d, s], groups=g if groups else None))
    return "\n".join(out) + "\n"


def tune(rows_dev, dset):
    t = np.array([truth_of(r, dset) for r in rows_dev], float)
    res = []
    for rule, tol, deep in itertools.product(RULES, TOLS, DEEPS):
        e = np.array([pick(r, rule, ckey(tol, deep)) for r in rows_dev], float)
        if np.isfinite(e).all():
            s = summarize(e, t)
            res.append(dict(rule=rule, tol=tol, deep=deep, **s))
    res.sort(key=lambda x: (x["med_ape"], x["mean_ape"]))
    return res


def decomp_tables(rows, dset, shipped=None):
    """Task 1: bias decomposition on the watertight items (per object = median over its SAM 3D views); % of the GT volume."""
    W = [r for r in rows if r.get("gt_ml") and r["views"] and all("diag" in v for v in r["views"])]
    if not W:
        return "(no GT items)\n"

    def med(r, f):
        return float(np.median([f(v) for v in r["views"]]))

    def q(a):
        a = np.asarray(a, float)
        return f"{np.median(a):+.1f} [{np.percentile(a, 25):+.1f}, {np.percentile(a, 75):+.1f}]"

    def row(name, f, groups):
        return "| " + name + " | " + " | ".join(q([100 * med(r, f) for r in g]) if g else "-" for g in groups) + " |"

    typ = {r["key"]: shape_type(r) for r in W}
    sp = splits(rows, dset)
    groups = [("all", W)] + [(f"{t}", [r for r in W if typ[r["key"]] == t]) for t in ("rounded", "flat", "irregular", "pile")]
    if dset == "mf3d":
        groups += [("held-out", [r for r in W if sp[r["key"]] == "wt_held"]), ("dev", [r for r in W if sp[r["key"]] == "wt_dev"])]
    gs = [g for _, g in groups]
    hdr = "| signed error, % of GT volume: median [IQR] | " + " | ".join(f"{n} (n={len(g)})" for n, g in groups) + " |\n|---|" + "---|" * len(groups)
    L = ["#### (0) What each placement gives, as signed volume error (median over views per object; volume clipped above the support)", "", hdr]
    if shipped:
        L.append("| shipped fit (existing: extent scale + rigid ICP + clip; rows_fix a_clip) | " + " | ".join(
            q([100 * (shipped[r["key"]][0] / shipped[r["key"]][1] - 1) for r in g if r["key"] in shipped]) if g else "-" for g in gs) + " |")
    L.append(row("raw SAM 3D pose scale, as placed", lambda v: v["diag"]["vol_raw"], gs))
    L.append(row("shipped extent-matching scale, no ICP (approx. of the shipped fit)", lambda v: v["diag"]["vol_ext_nofit"], gs))
    L.append(row("visible-only similarity fit (scale, pose; plane constraint)", lambda v: v["diag"]["vol_vis"], gs))
    L.append(row("visible + free-space-constrained fit", lambda v: v["diag"]["vol_full"], gs))
    L.append(row("ORACLE similarity fit to the GT surface (best possible registration)", lambda v: v["diag"]["vol_orac"], gs))
    L += ["", "#### (a) scale: fitted scale relative to the oracle scale, % (median [IQR])", "", hdr]
    L.append(row("raw pose scale vs oracle (1/s_orac - 1)", lambda v: 1 / v["diag"]["s_orac"] - 1, gs))
    L.append(row("shipped extent scale vs oracle", lambda v: v["s_ext"] / v["diag"]["s_orac"] - 1, gs))
    L.append(row("visible-only fit vs oracle", lambda v: v["s_vis"] / v["diag"]["s_orac"] - 1, gs))
    L.append(row("visible + free-space fit vs oracle", lambda v: v["s_full"] / v["diag"]["s_orac"] - 1, gs))
    L += ["", "#### (b) pose: visible-only fit vs oracle pose (median [IQR])", "", "| quantity | " + " | ".join(n for n, _ in groups) + " |\n|---|" + "---|" * len(groups)]
    for lab, f in (("rotation (deg)", lambda v: v["diag"]["pose_vis_vs_orac"]["rot_deg"]), ("centroid shift (mm)", lambda v: v["diag"]["pose_vis_vs_orac"]["shift_mm"])):
        L.append("| " + lab + " | " + " | ".join((lambda a: f"{np.median(a):.2f} [{np.percentile(a, 25):.2f}, {np.percentile(a, 75):.2f}]")([med(r, f) for r in g]) if g else "-" for g in gs) + " |")
    L += ["", "#### (c) visible-region shape: signed distance of the observed surface to the visible-fit mesh surface, mm (+ = mesh surface inside the observed surface = mesh too small there)", "",
          "| | " + " | ".join(n for n, _ in groups) + " |\n|---|" + "---|" * len(groups)]
    for lab, f in (("median signed", lambda v: v["diag"]["vis_shape_mm"]["median"]), ("MAD", lambda v: v["diag"]["vis_shape_mm"]["mad"])):
        L.append("| " + lab + " | " + " | ".join((lambda a: f"{np.median(a):+.2f} [{np.percentile(a, 25):+.2f}, {np.percentile(a, 75):+.2f}]")([med(r, f) for r in g]) if g else "-" for g in gs) + " |")
    L += ["", "#### (d) hidden-region shape: signed distance (mm) of the GT hidden surface samples to the registered mesh (+ = GT outside the mesh)", "",
          "| | " + " | ".join(n for n, _ in groups) + " |\n|---|" + "---|" * len(groups)]
    for lab, nm in (("visible-only fit, median signed", "hidden_mm_vis"), ("oracle fit, median signed", "hidden_mm_orac")):
        L.append("| " + lab + " | " + " | ".join((lambda a: f"{np.median(a):+.2f} [{np.percentile(a, 25):+.2f}, {np.percentile(a, 75):+.2f}]")([med(r, lambda v: v["diag"][nm]["median"]) for r in g if all(nm in v["diag"] for v in r["views"])] or [np.nan]) if g else "-" for g in gs) + " |")
    L += ["", "#### (d') volume error by carve zone, % of GT volume (mesh minus GT; outside hull + exposed hull + unobservable hull = total in grid)", "", hdr]
    for fit in ("vis", "orac"):
        for z in ("outside_hull", "exposed", "unobs"):
            L.append(row(f"{fit} fit: {z}", lambda v, fit=fit, z=z: v["diag"][f"zones_{fit}"][z], gs))
    L += ["", f"Unobservable share of the carved hull (median): " + ", ".join(f"{n} {np.median([r['unobs_frac'] for r in g]):.2f}" for n, g in groups if g), ""]
    return "\n".join(L)


def hidden_tables(rows, cfg, dset):
    """How much of the hull excess does SAM 3D remove, relative to the oracle fusion?"""
    c = ckey(cfg["tol"], cfg["deep"])
    W = [r for r in rows if r.get("oracle")]
    if not W:
        return ""
    t = np.array([truth_of(r, dset) for r in W])
    sh = np.array([r["shell_only_ml"] for r in W])
    fu = np.array([pick(r, cfg["rule"], c) for r in W])
    orc = np.array([pick_oracle(r, c) for r in W])
    ex = sh - t                                      # shell-only excess over GT (mL; negative = already below GT)
    rs, ro = sh - fu, sh - orc                       # volume removed from the hull by SAM 3D / by the GT mesh
    ok = ex > 0.01 * t
    L = ["| quantity | value |", "|---|---|",
         f"| items with shell-only excess > 1 % of GT | {int(ok.sum())} of {len(W)} |",
         f"| median shell-only signed error (% GT) | {np.median(100 * ex / t):+.2f} |",
         f"| median volume removed by the ORACLE fusion (% GT) | {np.median(100 * ro / t):.2f} |",
         f"| median volume removed by SAM 3D fusion (% GT) | {np.median(100 * rs / t):.2f} |"]
    if ok.any():
        L.append(f"| on the excess > 1 % items: removed by oracle / SAM 3D as share of the excess (median) | {np.median(ro[ok] / ex[ok]):.2f} / {np.median(rs[ok] / ex[ok]):.2f} |")
    L.append(f"| hidden-region error of SAM 3D = fused - oracle fusion (% GT): median [IQR] | {np.median(100 * (fu - orc) / t):+.2f} [{np.percentile(100 * (fu - orc) / t, 25):+.2f}, {np.percentile(100 * (fu - orc) / t, 75):+.2f}] |")
    L.append(f"| median |fused - oracle| (% GT) | {np.median(100 * np.abs(fu - orc) / t):.2f} |")
    if len(W) > 3:
        L.append(f"| Pearson r (volume removed by SAM 3D, removed by oracle) | {np.corrcoef(rs, ro)[0, 1]:.2f} |")
    L.append(f"| oracle fusion median APE vs shell-only | {np.median(ape(orc, t)):.2f} vs {np.median(ape(sh, t)):.2f} |")
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--set", default="mf3d", choices=["mf3d", "nv3d"])
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--config", type=Path, default=None)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="NV-3D clean", help="name of the single-set table for --set nv3d (also used for the real scans)")
    ap.add_argument("--shipped", type=Path, default=None, help="dir of mf3d_sam3d_eval rows (rows_fix) for the shipped-fit row of the decomposition")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = load(a.rows)
    if a.set == "nv3d":
        rows = [r for r in rows if r.get("truth_src") not in (None, "ref") or True]
        rows = [r for r in rows if r.get("truth_src") != "ref"]
    sp = splits(rows, a.set)
    md = [f"# s3dfuse report: {a.set}", "", f"{len(rows)} rows with SAM 3D views.", ""]
    if a.tune:
        dev = [r for r in rows if sp[r["key"]] == "wt_dev"]
        res = tune(dev, a.set)
        cfg = {k: res[0][k] for k in ("rule", "tol", "deep")}
        (a.out / "config.json").write_text(json.dumps(dict(cfg, tuned_on=f"{len(dev)} MF3D dev watertight items", dev_med_ape=res[0]["med_ape"])))
        md += [f"## Tuning (MF3D dev watertight, n = {len(dev)}; the only set the knobs see)", "", "| rule | tol mm | deep mm | median APE | median signed | mean APE | p90 |", "|---|---|---|---|---|---|---|"]
        md += [f"| {x['rule']} | {x['tol']:g} | {x['deep']} | {x['med_ape']:.2f} | {x['med_signed']:+.2f} | {x['mean_ape']:.2f} | {x['p90']:.1f} |" for x in res[:40]]
        md += ["", f"Chosen: {cfg}", ""]
    else:
        cfg = json.loads(a.config.read_text())
    md += [f"## Fixed configuration: {cfg}", ""]
    sets = {"mf3d": [("MF3D watertight held-out", lambda r: sp[r["key"]] == "wt_held"), ("MF3D watertight dev (tuned on)", lambda r: sp[r["key"]] == "wt_dev"),
                     ("MF3D watertight all 125", lambda r: sp[r["key"]].startswith("wt")), ("MF3D non-watertight held-out part (sheet volume)", lambda r: sp[r["key"]] == "nw_held"),
                     ("MF3D non-watertight rest (sheet volume)", lambda r: sp[r["key"]] == "nw_dev"), ("MF3D non-watertight all 165", lambda r: sp[r["key"]].startswith("nw"))],
            "nv3d": [(a.title, lambda r: True)]}[a.set]
    for name, f in sets:
        sel = [r for r in rows if f(r)]
        md += [table(sel, cfg, a.set, name), ""]
        if a.set == "mf3d" and name.startswith("MF3D watertight held-out") or a.set == "nv3d":
            for tname in ("rounded", "flat", "irregular", "pile"):
                ss = [r for r in sel if shape_type(r) == tname]
                if len(ss) >= 3:
                    md += [table(ss, cfg, a.set, f"{name}: {tname}"), ""]
            cats = sorted({r["category"] for r in sel})
            md += ["#### per-category median APE (default / shell-only / fused / oracle), categories with >= 2 items", "", "| category | n | default | shell-only | fused | oracle |", "|---|---|---|---|---|---|"]
            for cname in cats:
                ss = [r for r in sel if r["category"] == cname]
                if len(ss) >= 2:
                    t = np.array([truth_of(r, a.set) for r in ss])
                    e = variants(ss, cfg)
                    md.append(f"| {cname} | {len(ss)} | " + " | ".join(f"{np.nanmedian(ape(e[k], t)):.1f}" for k in ("default (carve+frac)", "carve+shell only", "fused SAM 3D", "oracle fusion (GT mesh)")) + " |")
            md += [""]
        md += ["#### hidden region: SAM 3D vs the oracle", "", hidden_tables(sel, cfg, a.set), ""]
    shipped = None
    if a.shipped:
        shipped = {}
        for p in a.shipped.glob("*.json"):
            j = json.loads(p.read_text())
            if j.get("a_clip") and j.get("truth"):
                shipped[j["key"]] = (j["a_clip"], j["truth"])
    md += ["## Bias decomposition (task 1)", "", decomp_tables(rows, a.set, shipped)]
    (a.out / "report.md").write_text("\n".join(md))
    # per-item csv
    with open(a.out / "per_item.csv", "w") as fh:
        fh.write("key,category,split,type,truth,default,shell_only,fused,sam_full,sam_vis,harmonic,oracle,unobs_frac,n_views\n")
        c = ckey(cfg["tol"], cfg["deep"])
        for r in rows:
            fh.write(",".join(str(x) for x in (r["key"], r["category"], sp[r["key"]], shape_type(r), truth_of(r, a.set), r["default_ml"], r["shell_only_ml"], pick(r, cfg["rule"], c),
                                                 pick_sam(r, cfg["rule"], "sam_full_ml"), pick_sam(r, cfg["rule"], "sam_vis_ml"), r["harmonic_ml"], pick_oracle(r, c), r["unobs_frac"], len(r["views"]))) + "\n")
    print("\n".join(md[:60]))


if __name__ == "__main__":
    main()
