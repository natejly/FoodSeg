#!/usr/bin/env python3
"""K0a inputs of track PAR/kcal (standard library only; run isolated: run_py.sh scripti <this file> ...).

Writes results/par_kcal/inputs/:
  easy_split_v2.tsv          byte copy of MAIN's split by whole category (branch worktree-state-of-work-and-fixes)
  easy_objects_dev.tsv       MAIN's easy-object table restricted to the objects whose category is DEV in that split, plus one column
                             pool_split (train / val / test / not_in_pool, by object id against results/poolwide/v2/SPLIT_v2.json,
                             key meshes); the columns mass_g_sheet, kcal_sheet and mass_g_truth are BLANKED for every row whose
                             pool_split is test (held-out pool meshes; amendment A1 of docs/KCAL_STAGE.md)
  test_raw_categories.json   NAMES of the TEST categories (friendly and raw), the loader's guard
  pins.json                  source branch, commit and sha256 of each source path, sha256 of every copy, date

Prints COUNTS only: no row of a TEST category and no value of a held-out mesh is ever printed or kept.
"""
import argparse
import csv
import datetime
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

WT = Path("/home/nate/Thesis/.claude/worktrees/par-tracks")
BLANK = ("mass_g_sheet", "kcal_sheet", "mass_g_truth")
BRANCH = "worktree-state-of-work-and-fixes"
SRC_OBJECTS = "results/mf3d/easy_objects.tsv"
SRC_SPLIT = "results/voldial/easy_split_v2.tsv"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def read_tsv(p):
    with open(p, newline="") as f:
        rd = csv.DictReader(f, delimiter="\t")
        return list(rd.fieldnames), list(rd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--main-docs", default="/home/nate/data/foodseg_par/kcal/main_docs")
    ap.add_argument("--blob-objects", required=True, help="git show BRANCH:path exported to a scratch file")
    ap.add_argument("--blob-split", required=True)
    ap.add_argument("--commit-objects", required=True)
    ap.add_argument("--commit-split", required=True)
    ap.add_argument("--out", default=str(WT / "results/par_kcal/inputs"))
    a = ap.parse_args()
    md, out = Path(a.main_docs), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src_split, src_objs = md / "easy_split_v2.tsv", md / "easy_objects.tsv"
    eq_split, eq_objs = sha(src_split) == sha(a.blob_split), sha(src_objs) == sha(a.blob_objects)
    print("export equals the branch blob: split", eq_split, "| objects", eq_objs)

    # 1. the split table: byte copy
    (out / "easy_split_v2.tsv").write_bytes(src_split.read_bytes())
    _, srows = read_tsv(src_split)
    obj_split = {r["object"]: r["split"] for r in srows}
    by_cat = {}
    for r in srows:
        by_cat.setdefault(r["category"], set()).add(r["split"])
    assert all(len(v) == 1 for v in by_cat.values()), "a category has two split values"
    cat_split = {k: next(iter(v)) for k, v in by_cat.items()}

    # 2. MAIN's objects: the guard names, then DEV rows only
    ofields, orows = read_tsv(src_objs)
    n_disagree = sum(1 for r in orows if cat_split.get(r["category"]) != obj_split.get(r["object"]))
    test_friendly = sorted(c for c, s in cat_split.items() if s == "TEST")
    test_raw = sorted({r["raw_category"] for r in orows if cat_split.get(r["category"]) == "TEST"})
    guard = {"note": "Names of the TEST categories (no number). The loader of pipeline/ev?l/par_kcal_truth.py removes every pool object whose raw "
                     "category is one of test_raw (exact match) before anything is computed. test_raw = raw_category of the objects of MAIN's "
                     "easy_objects.tsv whose category is TEST in easy_split_v2.tsv.",
             "test_friendly": test_friendly, "test_raw": test_raw,
             "derived_from_sha256": {"easy_objects.tsv": sha(src_objs), "easy_split_v2.tsv": sha(src_split)}}
    (out / "test_raw_categories.json").write_text(json.dumps(guard, indent=1) + "\n")

    sp = json.loads((WT / "results/poolwide/v2/SPLIT_v2.json").read_text())
    mesh_split = {m["id"]: m["split"] for m in sp["meshes"]}
    dev_rows = []
    for r in orows:
        if cat_split.get(r["category"]) != "DEV":
            continue
        row = dict(r)
        row["pool_split"] = mesh_split.get(r["object"], "not_in_pool")
        if row["pool_split"] == "test":
            for c in BLANK:
                row[c] = ""
        dev_rows.append(row)
    with open(out / "easy_objects_dev.tsv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ofields + ["pool_split"], delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(dev_rows)

    # 3. re-read the written file: no weight may be left on a held-out row, no TEST category may be in it
    _, back = read_tsv(out / "easy_objects_dev.tsv")
    assert all(all(r[c] == "" for c in BLANK) for r in back if r["pool_split"] == "test"), "a held-out row kept a truth value"
    assert all(cat_split.get(r["category"]) == "DEV" for r in back), "a non-DEV row is in the output"
    assert not ({r["raw_category"] for r in back} & set(test_raw)), "a TEST raw category is in the output"
    ps = Counter(r["pool_split"] for r in back)
    cats = {k: len({r["category"] for r in back if r["pool_split"] == k}) for k in ps}
    print("DEV rows:", len(back), "| by pool_split:", dict(ps), "| categories by pool_split:", cats)
    print("TEST categories:", len(test_friendly), "friendly,", len(test_raw), "raw names (names not printed)")
    print("object-level and category-level split disagree for", n_disagree, "rows")
    a1 = ps.get("train", 0) + ps.get("val", 0) == 27 and ps.get("test", 0) == 19 and ps.get("not_in_pool", 0) == 5
    print("amendment A1 counts (27 train or val, 19 test, 5 not in pool):", "MATCH" if a1 else "MISMATCH")

    pins = {"date": datetime.date.today().isoformat(), "source_branch": BRANCH,
            "sources": {SRC_OBJECTS: {"commit": a.commit_objects, "sha256_export": sha(src_objs), "sha256_blob_at_branch_head": sha(a.blob_objects),
                                      "export_equals_blob": eq_objs},
                        SRC_SPLIT: {"commit": a.commit_split, "sha256_export": sha(src_split), "sha256_blob_at_branch_head": sha(a.blob_split),
                                    "export_equals_blob": eq_split}},
            "copies": {n: sha(out / n) for n in ("easy_split_v2.tsv", "easy_objects_dev.tsv", "test_raw_categories.json")},
            "worktree_sources": {p: sha(WT / p) for p in ("results/poolwide/v2/SPLIT_v2.json", "results/poolwide/v2/pool_v2_index.jsonl")},
            "counts": {"dev_rows": len(back), "pool_split": dict(ps), "categories_by_pool_split": cats, "test_friendly": len(test_friendly),
                       "test_raw": len(test_raw), "blanked_columns": list(BLANK), "blanked_rows": ps.get("test", 0),
                       "object_vs_category_split_disagree": n_disagree}}
    (out / "pins.json").write_text(json.dumps(pins, indent=1) + "\n")
    print("written:", sorted(p.name for p in out.iterdir()))
    return 0 if (eq_split and eq_objs and a1 and n_disagree == 0) else 1


if __name__ == "__main__":
    sys.exit(main())
