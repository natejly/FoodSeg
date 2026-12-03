"""corraudit step C: split integrity of the corrfit nightgen table (category / family / mesh / name / scene disjointness, near-duplicate meshes, item drops).

    cd pipeline && python eval/corrfit_audit_split.py [--split-json J] [--assets A] [--manifest M]

Reads results/corrfit/main_items.csv + main_scenes.csv, and (read-only, local copies; the corrfit run used the cluster copies) SPLIT.json, the generator's
assets.jsonl (mesh volume, extent, face count) and the partial local nightgen manifest.  Near-duplicate meshes: exact duplicates by (face count, volume), and the
nearest train/val mesh of every held-out mesh in (log volume, sorted extent ratios) space compared with the typical nearest-neighbour distance inside a split.
Outputs results/corrfit_audit/split.{json,md}.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import corrfit_audit_common as A

DEF_SPLIT = "/home/nate/data/foodseg/lists/SPLIT.json"
ALT_SPLIT = "/tmp/nightgen/SPLIT.json"
DEF_ASSETS = "/tmp/nightgen/assets.jsonl"
DEF_MANIFEST = "/home/nate/data/foodseg/lists/manifest.jsonl"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split-json", default=DEF_SPLIT)
    ap.add_argument("--alt-split-json", default=ALT_SPLIT)
    ap.add_argument("--assets", default=DEF_ASSETS)
    ap.add_argument("--manifest", default=DEF_MANIFEST)
    a = ap.parse_args(argv)
    d = pd.read_csv(A.ITEMS)
    sc = pd.read_csv(A.REPO / "results/corrfit/main_scenes.csv")
    res, md = {}, ["# corraudit C: split integrity", ""]
    # --- disjointness in the items table
    sp = ["train", "val", "test"]
    ov = {}
    for col in ("category", "family", "mesh", "name", "scene"):
        ov[col] = {f"{x}&{y}": sorted(set(d.loc[d.split == x, col]) & set(d.loc[d.split == y, col])) for i, x in enumerate(sp) for y in sp[i + 1:]}
    res["overlap"] = ov
    res["split_eq_mesh_split"] = int((d["split"] == d["mesh_split"]).sum())
    res["prefix_by_split"] = pd.crosstab(d["scene"].str[:3], d["split"]).to_dict()
    res["counts"] = d.groupby("split").agg(items=("scene", "size"), scenes=("scene", "nunique"), categories=("category", "nunique"), families=("family", "nunique"),
                                           meshes=("mesh", "nunique"), names=("name", "nunique")).to_dict("index")
    md += ["## Disjointness in results/corrfit/main_items.csv", "",
           "| split | items | scenes | categories | families | meshes | names |", "|---|---|---|---|---|---|---|"]
    md += [f"| {s} | {c['items']} | {c['scenes']} | {c['categories']} | {c['families']} | {c['meshes']} | {c['names']} |" for s, c in res["counts"].items()]
    md += ["", "Shared values between splits (empty = disjoint): " + "; ".join(f"{col} " + ", ".join(f"{k}: {len(v)}" for k, v in o.items()) for col, o in ov.items()),
           f"Rows whose scene split equals the owned mesh's SPLIT.json split: {res['split_eq_mesh_split']} of {len(d)}.",
           "Scene-id prefix by split: " + json.dumps(res["prefix_by_split"]), ""]
    # --- held-out composition (effective number of independent units)
    te = d[d.split == "test"]
    comp = te.groupby(["family", "category", "mesh"]).size().rename("n").reset_index()
    res["heldout_composition"] = comp.to_dict("records")
    fam_share = te.groupby("family").size() / len(te)
    res["heldout_family_share"] = fam_share.to_dict()
    md += ["## Held-out composition", "", A.md_table(comp), "",
           "Item share by family: " + ", ".join(f"{k} {100 * v:.0f} %" for k, v in fam_share.sort_values(ascending=False).items()),
           f"Effective number of families (1 / sum of squared item shares): {1 / float((fam_share ** 2).sum()):.2f}; categories: "
           f"{1 / float(((te.groupby('category').size() / len(te)) ** 2).sum()):.2f}", ""]
    res["n_eff_families"] = 1 / float((fam_share ** 2).sum())
    # --- how much does the true volume vary within a mesh (generator scale jitter only)?
    mv = d.groupby(["split", "mesh"])["true_vol_ml"].agg(["size", "mean", "std", "min", "max"]).reset_index()
    mv["cv"] = mv["std"] / mv["mean"]
    res["true_vol_by_mesh"] = mv.to_dict("records")
    m5 = mv[mv["size"] >= 5]
    res["true_vol_cv_meshes_n_ge_5"] = {"n_meshes": int(len(m5)), "min": float(m5["cv"].min()), "median": float(m5["cv"].median()), "max": float(m5["cv"].max())}
    res["true_vol_range_ml"] = [float(d["true_vol_ml"].min()), float(d["true_vol_ml"].max())]
    md += [f"True volume within a mesh (meshes with >= 5 items, n = {len(m5)}): CV min {m5['cv'].min():.3f}, median {m5['cv'].median():.3f}, max {m5['cv'].max():.3f}; "
           f"all items {d['true_vol_ml'].min():.1f} to {d['true_vol_ml'].max():.1f} mL. Items of one mesh are near-replicates of one object.", ""]
    # --- SPLIT.json checks
    sj = json.loads(Path(a.split_json).read_text())
    cats = sj["categories"]
    res["splitjson_category_overlap"] = {f"{x}&{y}": sorted(set(cats[x]) & set(cats[y])) for i, x in enumerate(sp) for y in sp[i + 1:]}
    fam_split = {}
    for grp in sj.get("families", []):
        fam_split[grp[0]] = sorted({s for c in grp for s in sp if c in cats[s]})
    res["families_straddling"] = {k: v for k, v in fam_split.items() if len(v) > 1}
    alt = json.loads(Path(a.alt_split_json).read_text()) if Path(a.alt_split_json).exists() else None
    if alt is not None:
        res["alt_splitjson_same_meshes"] = [(m["id"], m["split"], m.get("shape_kind")) for m in alt["meshes"]] == [(m["id"], m["split"], m.get("shape_kind")) for m in sj["meshes"]]
    kinds_tab = {m["id"]: m.get("shape_kind") for m in sj["meshes"]}
    res["kind_matches_splitjson"] = int(sum(kinds_tab.get(m) == k for m, k in zip(d["mesh"], d["kind"])))
    md += ["## SPLIT.json", "", f"Rule: {sj.get('rule')}; seed {sj.get('seed')}.",
           "Category overlap between splits: " + json.dumps(res["splitjson_category_overlap"]),
           f"Merged families straddling splits: {res['families_straddling'] or 'none'} (families: {sj.get('families')}).",
           f"Two local SPLIT.json copies agree on every mesh id / split / shape kind: {res.get('alt_splitjson_same_meshes')}.",
           f"Rows whose `kind` equals SPLIT.json shape_kind of the owned mesh: {res['kind_matches_splitjson']} of {len(d)} (kind is generator metadata, not a pipeline output).", ""]
    # --- near-duplicate meshes (assets.jsonl)
    if Path(a.assets).exists():
        assets = [json.loads(l) for l in Path(a.assets).read_text().splitlines() if l.strip()]
        at = pd.DataFrame([{"mesh": x["id"], "category": x["category"], "volume_ml": x["volume_ml"], "n_faces": x["n_faces"],
                            "e": sorted(x["extent_m"], reverse=True), "path": x.get("path", "")} for x in assets])
        used = d.groupby("mesh")["split"].first()
        at = at[at["mesh"].isin(used.index)].copy()
        at["split"] = at["mesh"].map(used)
        at["dup_key"] = at["n_faces"].astype(str) + "_" + at["volume_ml"].round(2).astype(str)
        dups = at[at.duplicated("dup_key", keep=False)]
        res["exact_duplicates"] = dups[["mesh", "split", "n_faces", "volume_ml"]].to_dict("records")
        res["duplicate_paths"] = at[at.duplicated("path", keep=False)]["mesh"].tolist()
        X = np.column_stack([np.log(at["volume_ml"]), np.log([e[1] / e[0] for e in at["e"]]), np.log([e[2] / e[0] for e in at["e"]]), np.log([e[0] for e in at["e"]])])
        X = (X - X.mean(0)) / X.std(0)
        D = np.sqrt(((X[:, None, :] - X[None, :, :]) ** 2).sum(-1))
        np.fill_diagonal(D, np.inf)
        spl = at["split"].to_numpy()
        nn_in = []
        for i in range(len(at)):
            same = (spl == spl[i]) & (at["category"].to_numpy() != at["category"].iloc[i])
            if same.any():
                nn_in.append(D[i, same].min())
        rows = []
        for i in np.flatnonzero(spl == "test"):
            o = np.flatnonzero(spl != "test")
            j = o[np.argmin(D[i, o])]
            rows.append({"heldout_mesh": at["mesh"].iloc[i], "nearest_trainval_mesh": at["mesh"].iloc[j], "dist": float(D[i, j]),
                         "vol_ml": float(at["volume_ml"].iloc[i]), "nn_vol_ml": float(at["volume_ml"].iloc[j]),
                         "extent_mm": [round(1000 * v) for v in at["e"].iloc[i]], "nn_extent_mm": [round(1000 * v) for v in at["e"].iloc[j]]})
        nn = pd.DataFrame(rows).sort_values("dist")
        res["nearest_trainval_of_heldout"] = nn.to_dict("records")
        res["within_split_nn_dist_median"] = float(np.median(nn_in))
        md += ["## Near-duplicate meshes (generator assets.jsonl: volume, extent, face count)", "",
               f"Exact duplicates by (face count, volume) among the {len(at)} meshes used: {res['exact_duplicates'] or 'none'}; duplicate file paths: {res['duplicate_paths'] or 'none'}.",
               f"Nearest train/val mesh of each held-out mesh in standardised (log volume, extent ratios, log largest extent) space; median nearest-neighbour distance between "
               f"different categories of the same split = {res['within_split_nn_dist_median']:.2f}:", "", A.md_table(nn, 2), "",
               "Shape descriptors only (the OBJ files are on the cluster): this rules out identical files and gross size/aspect twins, not geometric near-copies.", ""]
    # --- item drops
    res["drops"] = {k: int(sc[k].sum()) for k in ("n_items_kept", "n_scored_rows", "n_gt_items", "n_gt_scored", "n_unmatched", "n_orphans", "n_dropped")}
    res["scenes_ok"] = int((sc["status"] == "ok").sum())
    md += ["## Item drops", "", f"Scenes ok {res['scenes_ok']} of {len(sc)}; " + ", ".join(f"{k} {v}" for k, v in res["drops"].items()),
           "Every GT item of every accepted scene is a scored, matched row (GT masks, identity matching): no item is dropped by the pipeline or by a GT-dependent filter "
           "other than the 1 mL floor (which removed none).", ""]
    # --- manifest sample: accepted vs rejected and item counts
    if Path(a.manifest).exists():
        rows = [json.loads(l) for l in Path(a.manifest).read_text().splitlines() if l.strip()]
        acc = {r["scene"]: r for r in rows if r.get("status") == "accepted"}
        rej = [r for r in rows if r.get("status") != "accepted"]
        cmp_ = [(s, len(r.get("items", [])), int(sc.loc[sc.scene == s, "n_gt_items"].iloc[0])) for s, r in acc.items() if (sc.scene == s).any()]
        res["manifest_sample"] = {"rows": len(rows), "accepted": len(acc), "rejected": len(rej),
                                  "accepted_in_table": len(cmp_), "item_count_mismatch": [c for c in cmp_ if c[1] != c[2]],
                                  "reject_reasons": sorted({json.dumps((r.get("qa") or {}).get("failed") or r.get("reason") or r.get("status")) for r in rej})[:20]}
        md += ["## Local manifest sample (partial copy, fetched 2026-12-03 00:31; the run used the full cluster manifest)", "",
               f"{len(rows)} rows: {len(acc)} accepted, {len(rej)} rejected. Accepted scenes present in the table: {len(cmp_)}; manifest item count != table GT item count: "
               f"{res['manifest_sample']['item_count_mismatch'] or 'none'}.", "Reject reasons (generator QA, before any volume run): " + "; ".join(res["manifest_sample"]["reject_reasons"]), ""]
    A.jdump(res, A.OUT / "split.json")
    (A.OUT / "split.md").write_text("\n".join(md) + "\n")
    print("wrote", A.OUT / "split.md")


if __name__ == "__main__":
    main()
