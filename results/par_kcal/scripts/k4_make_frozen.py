#!/usr/bin/env python3
"""Stage K4, part A: the frozen input files of the held-out scoring (docs/KCAL_STAGE.md section 4.1).  Standard library only; METADATA and development volumes only.

Run (from the worktree, through the wrapper):  run_py.sh scripti results/par_kcal/scripts/k4_make_frozen.py [--dev-arm-volumes PATH]

Writes
  results/par_kcal/frozen/{table.json, halfwidths.json, resid_true_volume.csv}  byte copies of the K3 candidate files (sha256 asserted),
  results/par_kcal/frozen/vol_logerr_dev.csv   ln(arm volume / true volume) of every DEV item of MAIN's dev_arm_volumes.csv (rung B, capture T0, masks gt and sam,
                                               sensors ip and v3b, arms C1 C2 R0 R1); volume truth only, no weight,
  results/par_kcal/frozen/heldout_ids.json     G1, G2, G3 and the open-licence object, from ids, categories and split labels only (SPLIT_v2.json `meshes`, easy_split_v2.tsv,
                                               test_raw_categories.json); the expected counts are asserted,
  results/par_kcal/k4/gate_c1.json             gate: C1 at T0 equals the blend that stages K0b / K3 computed from the round-1 rows (1e-9 relative),
  results/par_kcal/k4/frozen_build.json        sha256 and counts of what was written.
The pool index is not opened by this script.  Nothing is written when a gate or an expected count fails (exit status 1).
"""
import argparse
import csv
import hashlib
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
FROZEN = RES / "frozen"
K3 = RES / "k3"
K4 = RES / "k4"
SPLIT_V2 = ROOT / "results" / "poolwide" / "v2" / "SPLIT_v2.json"
EASY_TSV = RES / "inputs" / "easy_split_v2.tsv"
TEST_RAW = RES / "inputs" / "test_raw_categories.json"
DEV_ARM_DEFAULT = Path("/home/nate/data/foodseg_par/kcal/main_docs/dev_arm_volumes.csv")
ARM_HEADER = "scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name"
ARMS = ("C1", "C2", "R0", "R1")
COPIES = {"table.json": (RES / "frozen_candidate" / "table.json", "c1508b1539ceffc66e1170aeea59d492fbc705e98363862e755022ede61cc8ea"),
          "halfwidths.json": (K3 / "halfwidths.json", "171ffe95be97fa2503235ac95ccaa2d9b07bc34304fb42752dd184da9d74f121"),
          "resid_true_volume.csv": (K3 / "resid_true_volume.csv", "d5eae0382c8330ebeef81937c6a36050ced37af327296ccd7f8525c37d130205")}
EXPECT = {"G1": 27, "G1_train_val": 13, "G1_test": 14, "G2": 19, "G3": 13, "OL": 1,
          "G3_by_category": {"Bagel": 7, "Baked_Potato": 3, "Cauliflower": 1, "Tomato": 2},
          "G1_in_G3_categories": {"Bagel": 1, "Baked_Potato": 3, "Cauliflower": 3, "Tomato": 3}}


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def f12(x: float) -> str:
    return format(float(x), ".12g")


def read_arm_rows(path):
    with open(path, newline="") as f:
        rd = csv.reader(f)
        header = next(rd)
        if ",".join(header) != ARM_HEADER:
            raise SystemExit(f"header of {path} is not the schema header")
        return [dict(zip(header, r)) for r in rd]


def build_vol_logerr(rows):
    out = []
    for r in rows:
        if r["rung"] != "B" or r["capture"] != "T0":
            continue
        if r["split"] != "DEV":
            raise SystemExit("a non-DEV row in the DEV file")
        t = float(r["true_vol_ml"])
        for arm in ARMS:
            if r[arm] == "":
                continue
            v = float(r[arm])
            out.append((r["masks"], "T0", r["sensor"], arm, r["scene"], r["object"], r["item_id"], t, v, math.log(v / t)))
    out.sort(key=lambda x: (x[0], x[2], x[3], x[4], x[5], x[6]))
    return out


def gate_c1(rows, k3_logerr_csv, k3_items_csv):
    """C1 (T0, rung B) against the blend of K3: gt masks against dev_volume_logerr.csv (all scenes), sam masks against dev_items.csv (the weighed objects), and against the formula
    exp(0.75 ln max(v_plane, 1) + 0.25 ln max(v_carve, 1)) of the row's own v_plane and v_carve."""
    c1 = {(r["masks"], r["sensor"], r["scene"], r["object"], r["item_id"]): float(r["C1"]) for r in rows if r["rung"] == "B" and r["capture"] == "T0" and r["C1"] != ""}
    res = {"gt": {"n_compared": 0, "max_rel_diff": 0.0, "scenes": set()}, "sam": {"n_compared": 0, "max_rel_diff": 0.0, "scenes": set()},
           "formula": {"n_compared": 0, "max_rel_diff": 0.0, "n_skipped_no_carve_or_plane": 0}}
    with open(k3_logerr_csv, newline="") as f:
        for k in csv.DictReader(f):
            if k["masks"] != "gt" or k["capture"] != "T0" or k["path"] != "blend":
                continue
            keys = [key for key in c1 if key[0] == "gt" and key[1] == k["sensor"] and key[3] == k["object"]]
            if len(keys) != 1:
                raise SystemExit(f"gate C1: {len(keys)} gt rows for {k['object']} {k['sensor']}")
            d = abs(c1[keys[0]] - float(k["vol_reported"])) / abs(float(k["vol_reported"]))
            res["gt"]["n_compared"] += 1
            res["gt"]["max_rel_diff"] = max(res["gt"]["max_rel_diff"], d)
            res["gt"]["scenes"].add(keys[0][2])
    with open(k3_items_csv, newline="") as f:
        for k in csv.DictReader(f):
            if k["masks"] != "sam" or k["capture"] != "T0" or k["mode"] != "dsh":
                continue
            key = ("sam", k["sensor"], k["scene"], k["object"], k["item_id"])
            if key not in c1:
                raise SystemExit(f"gate C1: no sam row for {key}")
            d = abs(c1[key] - float(k["vol_blend"])) / abs(float(k["vol_blend"]))
            res["sam"]["n_compared"] += 1
            res["sam"]["max_rel_diff"] = max(res["sam"]["max_rel_diff"], d)
            res["sam"]["scenes"].add(key[2])
    for r in rows:
        if r["rung"] != "B" or r["capture"] != "T0" or r["C1"] == "":
            continue
        if r["v_plane"] == "" or r["v_carve"] == "":
            res["formula"]["n_skipped_no_carve_or_plane"] += 1
            continue
        b = math.exp(0.75 * math.log(max(float(r["v_plane"]), 1.0)) + 0.25 * math.log(max(float(r["v_carve"]), 1.0)))
        res["formula"]["n_compared"] += 1
        res["formula"]["max_rel_diff"] = max(res["formula"]["max_rel_diff"], abs(float(r["C1"]) - b) / b)
    for k in ("gt", "sam"):
        res[k]["n_scenes"] = len(res[k].pop("scenes"))
    worst = max(res["gt"]["max_rel_diff"], res["sam"]["max_rel_diff"], res["formula"]["max_rel_diff"])
    res["largest_relative_difference"] = worst
    res["pass"] = bool(worst <= 1e-9 and res["gt"]["n_compared"] == 92 and res["gt"]["n_scenes"] == 46 and res["sam"]["n_compared"] > 0)
    return res


def build_ids():
    sp = json.loads(SPLIT_V2.read_text())
    meshes = {m["id"]: m for m in sp["meshes"]}
    test_raw = set(json.loads(TEST_RAW.read_text())["test_raw"])
    with open(EASY_TSV, newline="") as f:
        easy = list(csv.DictReader(f, delimiter="\t"))
    easy_objects = {r["object"] for r in easy}

    def entry(r, m):
        return {"id": r["object"], "category": m["category"], "easy_category": r["category"], "pool_split": m["split"], "scene_id": r["scene_id"]}

    g1, g2, ol = [], [], []
    for r in easy:
        m = meshes.get(r["object"])
        if r["split"] == "TEST":
            if m is None:
                ol.append({"id": r["object"], "category": None, "easy_category": r["category"], "pool_split": None, "scene_id": r["scene_id"]})
            else:
                g1.append(entry(r, m))
        elif r["split"] == "DEV" and m is not None and m["split"] == "test":
            g2.append(entry(r, m))
    g3 = [{"id": m["id"], "category": m["category"], "pool_split": m["split"]} for m in meshes.values()
          if m["split"] in ("train", "val") and any(c in test_raw for c in (m.get("category"), m.get("new_category"))) and m["id"] not in easy_objects]
    for g in (g1, g2, g3):
        g.sort(key=lambda e: e["id"])
    c_g3 = dict(sorted(Counter(e["category"] for e in g3).items()))
    c_g1 = dict(sorted(Counter(e["category"] for e in g1 if e["category"] in c_g3).items()))
    counts = {"G1": len(g1), "G1_train_val": sum(e["pool_split"] in ("train", "val") for e in g1), "G1_test": sum(e["pool_split"] == "test" for e in g1),
              "G2": len(g2), "G3": len(g3), "OL": len(ol), "G3_by_category": c_g3, "G1_in_G3_categories": c_g1,
              "G1_by_category": dict(sorted(Counter(e["category"] for e in g1).items())), "G2_by_category": dict(sorted(Counter(e["category"] for e in g2).items())),
              "union_pool_objects": len({e["id"] for e in g1 + g2 + g3})}
    bad = {k: (counts[k], v) for k, v in EXPECT.items() if counts[k] != v}
    if bad:
        raise SystemExit(f"expected counts not met (found, expected): {bad}")
    if counts["union_pool_objects"] != 59:
        raise SystemExit("G1, G2 and G3 do not hold 59 distinct pool objects")
    if any(e["category"] not in test_raw for e in g1):
        raise SystemExit("a G1 object outside the TEST categories")
    return {"notice": "built from METADATA ONLY (ids, categories, split labels): no weight, density, volume or kcal of any object was read to build this file",
            "rule": {"G1": "objects of the single-food TEST scenes (easy_split_v2.tsv split TEST) that are pool meshes of SPLIT_v2.json",
                     "G2": "objects of the single-food DEV scenes (split DEV) whose pool mesh split is test",
                     "G3": "pool meshes of split train or val whose category is a TEST category (test_raw_categories.json) and that are not objects of the single-food set",
                     "OL": "objects of the single-food TEST scenes that are not pool meshes (open licence, volume lines only)"},
            "sources_sha256": {"results/poolwide/v2/SPLIT_v2.json": sha(SPLIT_V2), "results/par_kcal/inputs/easy_split_v2.tsv": sha(EASY_TSV),
                               "results/par_kcal/inputs/test_raw_categories.json": sha(TEST_RAW)},
            "counts": counts, "h2_categories": sorted(c_g3), "G1": g1, "G2": g2, "G3": g3, "OL": ol}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-arm-volumes", default=str(DEV_ARM_DEFAULT))
    a = ap.parse_args()
    FROZEN.mkdir(parents=True, exist_ok=True)
    K4.mkdir(parents=True, exist_ok=True)
    rows = read_arm_rows(a.dev_arm_volumes)
    gate = gate_c1(rows, K3 / "dev_volume_logerr.csv", K3 / "dev_items.csv")
    gate["dev_arm_volumes_sha256"] = sha(a.dev_arm_volumes)
    (K4 / "gate_c1.json").write_text(json.dumps(gate, indent=1) + "\n")
    print("C1 gate:", json.dumps(gate))
    if not gate["pass"]:
        print("STOP: the C1 gate failed; nothing frozen was written")
        return 1
    ids = build_ids()
    for name, (src, want) in COPIES.items():
        if sha(src) != want:
            raise SystemExit(f"{src} has the wrong sha256")
        shutil.copyfile(src, FROZEN / name)
        if sha(FROZEN / name) != want:
            raise SystemExit(f"byte copy of {name} differs")
    vl = build_vol_logerr(rows)
    with open(FROZEN / "vol_logerr_dev.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["masks", "capture", "sensor", "arm", "scene", "object", "item_id", "true_vol_ml", "vol_ml", "ln_ratio"])
        for r in vl:
            w.writerow(list(r[:7]) + [f12(r[7]), f12(r[8]), f12(r[9])])
    (FROZEN / "heldout_ids.json").write_text(json.dumps(ids, indent=1, sort_keys=True) + "\n")
    build = {"files": {n: sha(FROZEN / n) for n in ("table.json", "halfwidths.json", "resid_true_volume.csv", "vol_logerr_dev.csv", "heldout_ids.json")},
             "vol_logerr_rows": len(vl), "vol_logerr_rows_by_cell": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in sorted(Counter((r[0], r[2], r[3]) for r in vl).items())},
             "heldout_ids_counts": ids["counts"]}
    (K4 / "frozen_build.json").write_text(json.dumps(build, indent=1) + "\n")
    print("written:", json.dumps(build["files"]))
    print("counts:", json.dumps(ids["counts"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
