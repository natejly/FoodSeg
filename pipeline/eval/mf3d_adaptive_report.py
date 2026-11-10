"""Pick the adaptive carving rule on the dev categories, report the held-out categories at every noise condition.

    python -m eval.mf3d_adaptive_report SWEEP_DIR SCANS_DIR OUT_DIR [--e2e E2E_DIR]

SWEEP_DIR  eval.mf3d_adaptive_sweep output (<cond>/orbit/<key>.json); SCANS_DIR  the noise scans (mesh volume, sheet weight);
E2E_DIR    optional eval.mf3d_e2e_run output <cond>/<plane|fixed|auto>/A/orbit|top1/*.json for the mass table.
Dev = even index of the alphabetically sorted categories (same split as eval.mf3d_geom_select), test = odd. Selection
criterion (set after a first sweep, on dev only): the WORST over the conditions s1..s4 and ipad of the median volume APE vs the
exact mesh volume of the dev objects (a default must not fail at any noise level), mean as tie-break; arcs (partial orbits) are never used for the pick. numpy only.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

NOISE = ["s1", "s2", "s3", "s4", "ipad"]
ARCS = ["arc90", "arc150", "arc210"]


def load(sweep: Path, scans: Path):
    rows = []
    for f in sorted(sweep.glob("*/orbit/*.json")):
        r = json.loads(f.read_text())
        if "error" in r or not r["envelope"]:
            continue
        gt = json.loads((scans / r["cond"] / "orbit" / r["key"] / "gt.json").read_text())
        sel = [i for i, e in enumerate(r["envelope"]) if e > 0] or list(range(len(r["envelope"])))
        rows.append(dict(cond=r["cond"], key=r["key"], cat=re.sub(r"\(bowl\)", "", gt["category"]).strip().lower(), mesh=gt["mesh_vol"],
                         sigma=r["sigma_mm"], sigma_cloud=r["sigma_cloud_mm"], margin=r["margin_mm"], env=sum(r["envelope"][i] for i in sel),
                         **{k: sum(v[i] for i in sel) for k, v in r["carved"].items()}))
    return rows


def bias(g, k):
    return np.array([100 * (r[k] - r["mesh"]) / r["mesh"] for r in g])


def st(g, k):
    b = bias(g, k)
    return f"{np.median(b):+.1f}, {np.median(np.abs(b)):.1f} / {np.abs(b).mean():.1f}" if len(b) else "-"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep", type=Path)
    ap.add_argument("scans", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--e2e", type=Path)
    ap.add_argument("--ship", default=None, help="config to report as 'carve adaptive' (default: the dev pick; a tie is resolved by hand)")
    a = ap.parse_args()
    rows = load(a.sweep, a.scans)
    cats = sorted({r["cat"] for r in rows})
    dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    D = lambda cond: [r for r in rows if r["cond"] == cond and r["cat"] in dev]      # noqa: E731
    T = lambda cond: [r for r in rows if r["cond"] == cond and r["cat"] not in dev]  # noqa: E731
    cfgs = [k for k in rows[0] if k.startswith(("fix_", "ad_"))]
    per = {k: [np.median(np.abs(bias(D(c), k))) for c in NOISE] for k in cfgs}
    score = {k: max(v) + 0.01 * np.mean(v) for k, v in per.items()}      # worst condition first, mean as tie-break
    best_ad = min((k for k in cfgs if k.startswith("ad_")), key=score.get)
    best_fix = min((k for k in cfgs if k.startswith("fix_")), key=score.get)
    best_ad = a.ship or best_ad
    legacy = "fix_m2_k1"
    md = [f"{len(rows)} scan-conditions, {len(cats)} categories (dev {len(dev)}, test {len(cats) - len(dev)}). Volume vs exact mesh volume of the "
          f"object, each cell: bias median, APE median / mean (%).", ""]
    md += ["### sigma_hat (per-ray table residual) vs the nominal noise, median over all objects", "",
           "| cond | sigma_hat mm | sigma of the fused-cloud plane residual mm |", "|---|---|---|"]
    for c in NOISE + ARCS:
        g = [r for r in rows if r["cond"] == c]
        md.append(f"| {c} | {np.median([r['sigma'] for r in g]):.2f} (p10 {np.percentile([r['sigma'] for r in g], 10):.2f}, p90 "
                  f"{np.percentile([r['sigma'] for r in g], 90):.2f}) | {np.median([r['sigma_cloud'] for r in g]):.2f} |")
    md += ["", "### dev score (worst over noise conditions of the dev median APE, + 0.01 x mean), best 12 adaptive and 6 fixed", "", "| config | score | margin mm per cond (median) |", "|---|---|---|"]
    for k in sorted((k for k in cfgs if k.startswith("ad_")), key=score.get)[:12] + sorted((k for k in cfgs if k.startswith("fix_")), key=score.get)[:6]:
        mg = ", ".join(f"{c}:{np.median([r['margin'][k] for r in D(c)]):.1f}" for c in NOISE) if k.startswith("ad_") else "fixed " + k.split("_")[1][1:]
        md.append(f"| {k} | {score[k]:.2f} | {mg} |")
    md += ["", f"Chosen on dev: **{best_ad}** (adaptive), best fixed on dev: {best_fix}, shipped-before fixed: {legacy}", ""]
    for name, grp in (("held-out (test) categories", T), ("dev categories", D)):
        md += [f"### {name}", "", "| cond | n | plane envelope | plane solid (env/1.28) | carve fixed 2 mm | carve fixed best-on-dev | carve adaptive |", "|---|---|---|---|---|---|---|"]
        for c in NOISE + ARCS:
            g = grp(c)
            for r in g:
                r["envs"] = r["env"] / 1.28
            md.append(f"| {c} | {len(g)} | {st(g, 'env')} | {st(g, 'envs')} | {st(g, legacy)} | {st(g, best_fix)} | {st(g, best_ad)} |")
        md.append("")
    md += ["### arcs: is carving still better than plane closing when the orbit is partial? (adaptive vs plane solid est.)", "",
           "| cond | split | n | plane solid APE med | carved APE med | share of objects where carved is closer to the mesh |", "|---|---|---|---|---|---|"]
    for c in ARCS + ["ipad"]:
        for nm, grp in (("dev", D), ("test", T)):
            g = grp(c)
            if not g:
                continue
            pe, ce = np.abs(bias(g, "envs")), np.abs(bias(g, best_ad))
            md.append(f"| {c} | {nm} | {len(g)} | {np.median(pe):.1f} | {np.median(ce):.1f} | {np.mean(ce < pe):.2f} |")
    if a.e2e:
        paired: list[str] = []
        md += ["", "### mass APE vs sheet weight (median / mean %, signed bias median), oracle name + GT masks, as shipped solid scale", ""]
        for split, grp in (("held-out (test)", lambda k: k not in dev), ("dev", lambda k: k in dev)):
            md += [f"**{split}**", "", "| cond | variant | plane | carve fixed 2 mm | auto (adaptive) |", "|---|---|---|---|---|"]
            for c in NOISE:
                for var in ("orbit", "top1"):
                    cells, per_key = [], {}
                    for cfg in ("plane", "fixed", "auto"):
                        err, bi, keys = [], [], []
                        for f in sorted((a.e2e / c / cfg / "A" / var).glob("*.json")):
                            r = json.loads(f.read_text())
                            if "error" in r or not r["result"]["items"]:
                                continue
                            gt = json.loads((a.scans / c / "orbit" / r["key"] / "gt.json").read_text())
                            if not grp(re.sub(r"\(bowl\)", "", gt["category"]).strip().lower()):
                                continue
                            m = sum(i.get("mass_g") or 0 for i in r["result"]["items"] if i["volume_envelope_ml"] > 0)
                            bi.append(100 * (m - gt["weight_g"]) / gt["weight_g"])
                            err.append(abs(bi[-1]))
                            keys.append(r["key"])
                        per_key[cfg] = dict(zip(keys, err))
                        cells.append(f"{np.median(err):.1f} / {np.mean(err):.1f} (bias {np.median(bi):+.1f}, n={len(err)})" if err else "-")
                    md.append(f"| {c} | {var} | " + " | ".join(cells) + " |")
                    both = sorted(set(per_key["plane"]) & set(per_key["auto"]))
                    if var == "orbit" and both:
                        d = np.array([per_key["auto"][k] - per_key["plane"][k] for k in both])
                        bs = [np.mean(np.random.default_rng(i).choice(d, len(d))) for i in range(500)]
                        paired.append(f"| {split} | {c} | {len(d)} | {np.mean(d):+.1f} ({np.percentile(bs, 2.5):+.1f}, {np.percentile(bs, 97.5):+.1f}) | "
                                      f"{np.median(d):+.1f} | {np.mean(d < 0):.2f} |")
            md.append("")
        md += ["### paired mass APE, auto minus plane, orbit (negative = auto better); mean with bootstrap 95 % CI", "",
               "| split | cond | n | mean diff (CI) | median diff | share where auto is closer |", "|---|---|---|---|---|---|", *paired]
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "adaptive.md").write_text("\n".join(md) + "\n")
    (a.out / "chosen.json").write_text(json.dumps({"adaptive": best_ad, "best_fixed": best_fix, "score": score[best_ad]}))
    print("\n".join(md))


if __name__ == "__main__":
    main()
