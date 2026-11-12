"""Tables for the ceiling ablation (amodalscene_budget.py output) + the gt_ml vs mesh-volume distribution.

    python eval/amodalscene_budget_report.py BUDGET_DIR CEIL_DIR --out tables.md
Item set = the 'clean' items of ladder A (CEIL_DIR JSON: mesh fill within 8 % of gt_ml, observed points within 4 mm of the GT mesh at GT pose) present in every config.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

TERMS = ["vox", "fn_footprint", "fn_above_top", "fn_below_support", "fn_carved", "fn_partition", "fp_d1", "fp_d3", "fp_far", "fp_partition"]


def clean_keys(cdir):
    keys, kind = set(), {}
    for f in sorted(Path(cdir).glob("s*.json")):
        d = json.load(open(f))
        for k, it in d["items"].items():
            if int(k) in d["gt_ids"] and it.get("gt_ml") and it["gt_ml"] > 1 and it.get("mesh_fill_ml") and abs(it["mesh_fill_ml"] / it["gt_ml"] - 1) < .08 \
                    and (it.get("place_nn_med_mm") or 99) < 4.0:
                keys.add((d["scene"], int(k)))
                kind[(d["scene"], int(k))] = (it.get("kind"), (it.get("stack_frac_any") or 0) >= 0.1)
    return keys, kind


def load(bdir, cfg):
    out = {}
    for f in sorted((Path(bdir) / cfg).glob("s*.json")):
        d = json.load(open(f))
        for k, r in d["items"].items():
            out[(d["scene"], int(k))] = r
    return out


def row(r):
    g = r["gt_ml"]
    t = {"vox": r["nG"] / g - 1}
    for k in TERMS[1:]:
        t[k] = (-r[k] if k.startswith("fn") else r[k]) / g
    t["err"] = r["V"] / g - 1
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("bdir")
    ap.add_argument("cdir")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    keys, kind = clean_keys(a.cdir)
    cfgs = [p.name for p in sorted(Path(a.bdir).iterdir()) if p.is_dir()]
    data = {c: load(a.bdir, c) for c in cfgs}
    common = keys & set.intersection(*[set(d) for d in data.values()])
    L = [f"# Ceiling ablation, v3 val: GT shapes at GT pose, rule b (n = {len(common)} clean items present in all {len(cfgs)} configs)", "",
         "Medians over items, % of gt_ml (signed terms: FN negative, FP positive); err = V/gt_ml - 1; APE = |err|. `vox` = voxelised GT shape vs gt_ml.", "",
         "| config | n | median APE | median err | p90 APE | " + " | ".join(TERMS) + " |", "|---|---|---|---|---|" + "---|" * len(TERMS)]
    order = ["base", "drift", "G", "N", "GN", "vox2", "vox15", "envgt", "nocarve", "envgt_nocarve", "dishest", "dishplane", "allfused", "all"]
    for c in [x for x in order if x in data] + [x for x in cfgs if x not in order]:
        rr = [row(data[c][k]) for k in sorted(common) if data[c][k]["gt_ml"] and data[c][k]["gt_ml"] > 1]
        e = np.array([r["err"] for r in rr])
        L.append(f"| {c} | {len(rr)} | {np.median(abs(e)) * 100:.1f} | {np.median(e) * 100:+.1f} | {np.percentile(abs(e), 90) * 100:.1f} | "
                 + " | ".join(f"{np.median([r[t] for r in rr]) * 100:+.1f}" for t in TERMS) + " |")
    for lab, sel in (("stacked", lambda k: kind[k][1]), ("isolated", lambda k: not kind[k][1])):
        L += ["", f"### {lab}", "", "| config | n | median APE | median err |", "|---|---|---|---|"]
        for c in [x for x in order if x in data]:
            ks = [k for k in sorted(common) if sel(k)]
            e = np.array([row(data[c][k])["err"] for k in ks])
            if len(e):
                L.append(f"| {c} | {len(e)} | {np.median(abs(e)) * 100:.1f} | {np.median(e) * 100:+.1f} |")
    # gt_ml vs mesh fill distribution
    fr, kinds = [], {}
    for f in sorted(Path(a.cdir).glob("s*.json")):
        d = json.load(open(f))
        for k, it in d["items"].items():
            if it.get("mesh_fill_ml") and it.get("gt_ml"):
                kk = (it.get("kind"), (it["mesh_info"] or {}).get("fmt"))
                kinds.setdefault(kk, []).append(it["mesh_fill_ml"] / it["gt_ml"])
                fr.append(it["mesh_fill_ml"] / it["gt_ml"])
    fr = np.array(fr)
    L += ["", "## (f) gt_ml vs the GT mesh volume (filled, as the composition sees it), ratio mesh / gt_ml, all 75 items with a mesh", "",
          f"overall: median {np.median(fr):.4f}, p10 {np.percentile(fr, 10):.4f}, p90 {np.percentile(fr, 90):.4f}, within 2 %: {(abs(fr - 1) < .02).sum()} / {len(fr)}, within 8 %: {(abs(fr - 1) < .08).sum()}", "",
          "| kind, mesh format | n | median | min | max |", "|---|---|---|---|---|"]
    for k, v in sorted(kinds.items(), key=str):
        L.append(f"| {k} | {len(v)} | {np.median(v):.4f} | {min(v):.3f} | {max(v):.3f} |")
    Path(a.out).write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
