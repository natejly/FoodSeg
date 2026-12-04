"""naming claims audit, script 4: NAME_3D numbers recomputed from row-level data, and the plate-only values.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_04_name3d_recompute.py

Inputs
  committed : results/name3d/{dev,test}/raw_*_grid.tar.gz (names of every arm; extracted by this script into the scratch dir), results/name3d/test/score_test_summary.json,
              results/name3d/dev/freeze_A5.json, docs/NAME_3D.md
  local (NOT committed; produced by the study, same content as the committed summaries but with per-item records):
              /home/nate/data/foodseg_main/name3d/score/{final_dev/score_dev.json, test_once/score_test.json}   [scene, gid, true, pred, exact, row, price]
              /home/nate/data/foodseg_main/name3d/truth_{dev,test}.json   (true name of every scored GT item)
              /home/nate/data/foodseg/scans/<scene>/gt.json   (container kind: plate / bowl)
Steps
  1. GT condition: every arm of interest is RE-SCORED from the committed raw names with the study's own scorer (eval.cropname_core.match_level; the nutrition table is
     read from /home/nate/Thesis/data because the work tree has none) and compared item by item with the local records.
  2. The all-items statistics (accuracy, scene-clustered CI, paired differences, McNemar) are reproduced and compared with the committed summaries.
  3. The same statistics for PLATE scenes only (DEV 21 scenes / 66 items, TEST 15 scenes / 57 items) and for bowls (information only).
  4. Shortlist recall (frozen text builder vs SigLIP 2 pooled retrieval) all items vs plates, GT condition.
Writes results/par_claims/naming_recompute/04_name3d_recompute.json
"""
import json
import sys
import tarfile
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

sys.path.insert(0, str(K.REPO / "pipeline"))
from eval import cropname_core as C  # noqa: E402
from foodscan import matching  # noqa: E402
from foodscan.density_table import estimate_mass  # noqa: E402
from foodscan.nutrition import local_per100g  # noqa: E402

NUTR = Path("/home/nate/Thesis/data")


@lru_cache(maxsize=None)
def _pk(name, fallback=False):
    matching.set_level("L1b")
    p = local_per100g(name, data_dir=NUTR)
    m = estimate_mass(name, None, 100.0, 30.0, 20.0)
    return {"row": p["source"] if p else None, "kcal_g": p["kcal"] / 100.0 if p else None, "rho": float(m["density_used_g_ml"])}


C.price_key = _pk

# ---------------------------------------------------------------- data
for tag, rel in (("raw_dev", "results/name3d/dev/raw_dev_grid.tar.gz"), ("raw_test", "results/name3d/test/raw_test_grid.tar.gz")):
    d = K.SCRATCH / tag
    if not (d / ("dev_grid" if tag == "raw_dev" else "test_grid")).exists():
        d.mkdir(parents=True, exist_ok=True)
        with tarfile.open(K.REPO / rel) as t:
            t.extractall(d)
NAMES = {"dev": {m: json.loads((K.SCRATCH / "raw_dev/dev_grid" / m / "dev/names.json").read_text()) for m in ("q8", "q4", "q2", "q35", "mcpm")},
         "test": {m: json.loads((K.SCRATCH / "raw_test/test_grid" / m / "test/names.json").read_text()) for m in ("q8", "mcpm")}}
REC = {"dev": json.loads((K.N3D_LOCAL / "score/final_dev/score_dev.json").read_text())["records"],
       "test": json.loads((K.N3D_LOCAL / "score/test_once/score_test.json").read_text())["records"]}
TRUTH = {s: json.loads((K.N3D_LOCAL / f"truth_{s}.json").read_text())["gt"] for s in ("dev", "test")}
CONT = K.containers()
SUMMARY_TEST = json.loads((K.RES / "name3d/test/score_test_summary.json").read_text())["arms"]
FREEZE = json.loads((K.RES / "name3d/dev/freeze_A5.json").read_text())

out = {"scenes": {}, "rescore_vs_records": {}, "stats": {}, "paired": {}, "recall": {}}
for s in ("dev", "test"):
    sc = sorted(TRUTH[s])
    out["scenes"][s] = {"n_scenes": len(sc), "n_items": sum(len(TRUTH[s][x]) for x in sc), "plate_scenes": sum(CONT[x] == "plate" for x in sc),
                        "bowl_scenes": sum(CONT[x] == "bowl" for x in sc),
                        "plate_items": sum(len(TRUTH[s][x]) for x in sc if CONT[x] == "plate"), "bowl_items": sum(len(TRUTH[s][x]) for x in sc if CONT[x] == "bowl")}
print("scenes", json.dumps(out["scenes"]))


def rescore(split: str, model: str, arm: str):
    nm = NAMES[split][model]["gt"][arm]
    recs = []
    for s in sorted(TRUTH[split]):
        for g in sorted(TRUTH[split][s], key=int):
            pred = (nm.get(s) or {}).get(str(g))
            lv = C.match_level(pred, TRUTH[split][s][g])
            recs.append([s, int(g), TRUTH[split][s][g], pred, int(lv["exact"]), int(lv["row"]), int(lv["price"])])
    return recs


def vec(recs, k):
    return np.array([r[k] for r in recs], float)


# ---------------------------------------------------------------- 1. re-score the GT arms and compare
ARMS = {
    "test": [("q8", "c4.T0.Cj"), ("mcpm", "c4.T0.Cj"), ("mcpm", "C2.R.k5.K10.T0")],
    "dev": [("q8", "c4.T0.Cj"), ("q8", "n1.T0.Cj"), ("q8", "n5.T0.Cj"), ("q8", "n5.T0.Cmaj"), ("q8", "c4.T1.Cj"), ("q8", "n5.T1.Cj"), ("q8", "C2.R.k5.K10.T0"),
            ("q8", "C2.U.k5.K10.T0"), ("q8", "c4.T0.Oj"), ("q8", "n5.T0.Oj"), ("q8", "S0.open"), ("q4", "c4.T0.Cj"), ("q4", "C2.U.k5.K30.T0"), ("q4", "C2.R.k5.K10.T0"),
            ("q2", "c4.T0.Cj"), ("q2", "C2.U.k5.K10.T0"), ("mcpm", "c4.T0.Cj"), ("mcpm", "C2.R.k5.K10.T0"), ("mcpm", "C2.U.k5.K10.T0"), ("q35", "c4.T0.Cj")],
}
GT = {"dev": {}, "test": {}}
for split in ("dev", "test"):
    for model, arm in ARMS[split]:
        try:
            mine = rescore(split, model, arm)
        except KeyError:
            continue
        theirs = REC[split]["gt"][model][arm]
        assert [(r[0], r[1]) for r in mine] == [(r[0], r[1]) for r in theirs], (split, model, arm)
        diff = {f: int(sum(a[k] != b[k] for a, b in zip(mine, theirs))) for f, k in (("exact", 4), ("row", 5), ("price", 6))}
        diff["pred_differs"] = int(sum(a[3] != b[3] for a, b in zip(mine, theirs)))
        out["rescore_vs_records"][f"{split}:{model}:{arm}"] = {"n": len(mine), "items_differing": diff}
        GT[split][(model, arm)] = mine
print("re-scored arms with differences vs local records:", {k: v["items_differing"] for k, v in out["rescore_vs_records"].items() if any(v["items_differing"].values())})
print("re-scored arms", len(out["rescore_vs_records"]), "all identical:", all(not any(v["items_differing"].values()) for v in out["rescore_vs_records"].values()))


# ---------------------------------------------------------------- 2./3. statistics, all items and plates
def subset(recs, which):
    if which == "all":
        return recs
    return [r for r in recs if CONT[r[0]] == which]


def acc(recs, which, field):
    rr = subset(recs, which)
    k = {"exact": 4, "row": 5, "price": 6}[field]
    return K.boot_ci(vec(rr, k), [r[0] for r in rr]) + (len(rr), len({r[0] for r in rr}))


def paired(a, b, which, field):
    ra, rb = subset(a, which), subset(b, which)
    k = {"exact": 4, "row": 5, "price": 6}[field]
    assert [(r[0], r[1]) for r in ra] == [(r[0], r[1]) for r in rb]
    x = vec(ra, k) - vec(rb, k)
    est = K.boot_ci(x, [r[0] for r in ra])
    mc = K.mcnemar(vec(ra, k), vec(rb, k))
    return {"d": est, "mcnemar": mc, "n": len(ra)}


def get(split, cond, model, arm):
    if cond == "gt" and (model, arm) in GT[split]:
        return GT[split][(model, arm)]
    return REC[split][cond][model][arm]


CONFIGS = {
    "test": [("q8", "c4.T0.Cj", "8B B0"), ("mcpm", "c4.T0.Cj", "MiniCPM-V B0"), ("mcpm", "C2.R.k5.K10.T0", "A5 (MiniCPM-V + SigLIP2 top-10, 5 views)")],
    "dev": [("q8", "c4.T0.Cj", "8B B0"), ("q8", "n5.T0.Cj", "A2-5"), ("q8", "n1.T0.Cj", "A2-1"), ("q8", "n5.T0.Cmaj", "A1-5 vote"), ("q8", "c4.T1.Cj", "B size text"),
            ("q8", "n5.T1.Cj", "B+A"), ("q8", "C2.R.k5.K10.T0", "C2 R top-10, 8B chooser"), ("q8", "C2.U.k5.K10.T0", "C2 union top-10, 8B chooser"), ("q8", "c4.T0.Oj", "open name, B0 views"),
            ("q8", "n5.T0.Oj", "open name, 5 views"), ("q8", "S0.open", "scene prompt open (D)"), ("q8", "G1.both", "G1.both"),
            ("q4", "c4.T0.Cj", "4B B0"), ("q4", "C2.U.k5.K30.T0", "4B union top-30 (best of 363)"), ("q4", "C2.R.k5.K10.T0", "4B R top-10"),
            ("q2", "C2.U.k5.K10.T0", "2B union top-10"), ("mcpm", "c4.T0.Cj", "MiniCPM-V B0"), ("mcpm", "C2.R.k5.K10.T0", "A5 (MiniCPM-V + SigLIP2 top-10, 5 views)"),
            ("mcpm", "C2.U.k5.K10.T0", "MiniCPM-V union top-10")],
}
for split in ("test", "dev"):
    for cond in ("gt", "sam"):
        for model, arm, lab in CONFIGS[split]:
            try:
                recs = get(split, cond, model, arm)
            except KeyError:
                continue
            e = {"label": lab, "source": "re-scored from committed names" if (cond == "gt" and (model, arm) in GT[split]) else "local records"}
            for which in ("all", "plate", "bowl"):
                e[which] = {f: acc(recs, which, f) for f in ("exact", "row", "price")}
            out["stats"][f"{split}:{cond}:{model}:{arm}"] = e
        # paired vs the 8B B0 and vs the own B0
        ref = get(split, cond, "q8", "c4.T0.Cj")
        for model, arm, lab in CONFIGS[split]:
            if (model, arm) == ("q8", "c4.T0.Cj"):
                continue
            try:
                recs = get(split, cond, model, arm)
            except KeyError:
                continue
            p = {"label": lab}
            for which in ("all", "plate", "bowl"):
                p[which] = {f: paired(recs, ref, which, f) for f in ("price", "exact")}
            out["paired"][f"{split}:{cond}:{model}:{arm}:vs_8B_B0"] = p
            if model != "q8" and arm != "c4.T0.Cj":
                ownb0 = get(split, cond, model, "c4.T0.Cj")
                p2 = {"label": lab + " vs own B0"}
                for which in ("all", "plate", "bowl"):
                    p2[which] = {f: paired(recs, ownb0, which, f) for f in ("price", "exact")}
                out["paired"][f"{split}:{cond}:{model}:{arm}:vs_own_B0"] = p2

# halves of DEV (even / odd scene number) for A5 vs 8B B0, all items and plates
a5 = get("dev", "gt", "mcpm", "C2.R.k5.K10.T0")
b0 = get("dev", "gt", "q8", "c4.T0.Cj")
halves = {}
for half, sel in (("even", lambda s: int(s[1:]) % 2 == 0), ("odd", lambda s: int(s[1:]) % 2 == 1)):
    for which in ("all", "plate"):
        x = np.array([ra[6] - rb[6] for ra, rb in zip(a5, b0) if sel(ra[0]) and (which == "all" or CONT[ra[0]] == "plate")], float)
        sc = [ra[0] for ra, rb in zip(a5, b0) if sel(ra[0]) and (which == "all" or CONT[ra[0]] == "plate")]
        halves[f"{half}:{which}"] = {"n": len(x), "d_price": K.boot_ci(x, sc) if len(x) else None}
# in the 69 scenes the scene-number parity IS the vessel: every even-numbered scene is a plate, every odd-numbered one a bowl
par = {}
for s in sorted(CONT):
    par.setdefault(("even" if int(s[1:]) % 2 == 0 else "odd"), {}).setdefault(CONT[s], 0)
    par["even" if int(s[1:]) % 2 == 0 else "odd"][CONT[s]] += 1
out["parity_vs_vessel_all_69_scenes"] = par
print("parity vs vessel", par)
out["paired"]["dev:gt:A5_vs_8B_B0:halves"] = halves

# ---------------------------------------------------------------- 4. shortlist recall all vs plates (GT, DEV)
RECALL_KEYS = [("lists:q8", "L.c4.T0.hit10", "frozen text builder 8B, @10"), ("lists:q8", "L.c4.T0.hit30", "frozen text builder 8B, @30"),
               ("retrieval", "R.siglip2_so400m.n1.V1.hit10", "SigLIP2 1 view @10"), ("retrieval", "R.siglip2_so400m.n1.V1.hit30", "SigLIP2 1 view @30"),
               ("retrieval", "R.siglip2_so400m.n5.V1.hit10", "SigLIP2 5 views @10"), ("retrieval", "R.siglip2_so400m.n5.V1.hit30", "SigLIP2 5 views @30"),
               ("retrieval", "R.siglip2_so400m.c4.V1.hit30", "SigLIP2 4 study crops @30")]
for grp, key, lab in RECALL_KEYS:
    recs = REC["dev"]["gt"][grp][key]
    e = {"label": lab}
    for which in ("all", "plate", "bowl"):
        e[which] = {f: acc(recs, which, f)[:3] + acc(recs, which, f)[3:] for f in ("exact", "price")}
    out["recall"][f"{grp}|{key}"] = e

# paired recall differences: what does pooling views add on top of replacing the text builder by image-text retrieval of ONE view?
RP = {}
PAIRS = [(("retrieval", "R.siglip2_so400m.n1.V1.hit10"), ("lists:q8", "L.c4.T0.hit10"), "1-view SigLIP2 minus frozen text builder, @10"),
         (("retrieval", "R.siglip2_so400m.n1.V1.hit30"), ("lists:q8", "L.c4.T0.hit30"), "1-view SigLIP2 minus frozen text builder, @30"),
         (("retrieval", "R.siglip2_so400m.n5.V1.hit10"), ("retrieval", "R.siglip2_so400m.n1.V1.hit10"), "5 views minus 1 view (pooling), @10"),
         (("retrieval", "R.siglip2_so400m.n5.V1.hit30"), ("retrieval", "R.siglip2_so400m.n1.V1.hit30"), "5 views minus 1 view (pooling), @30"),
         (("retrieval", "R.siglip2_so400m.n5.V1.hit30"), ("lists:q8", "L.c4.T0.hit30"), "5-view SigLIP2 minus frozen text builder, @30 (the document's lift)")]
for (ga, ka), (gb, kb), lab in PAIRS:
    ra, rb = REC["dev"]["gt"][ga][ka], REC["dev"]["gt"][gb][kb]
    e = {"label": lab}
    for which in ("all", "plate", "bowl"):
        e[which] = {f: paired(ra, rb, which, f) for f in ("exact", "price")}
    RP[lab] = e
out["recall_paired"] = RP
print("recall paired (GT DEV), exact: all | plate")
for lab, e in RP.items():
    a, p = e["all"]["exact"], e["plate"]["exact"]
    print(f"  {lab:70s} {a['d'][0]*100:+.1f} [{a['d'][1]*100:+.1f},{a['d'][2]*100:+.1f}] b/c {a['mcnemar']['b']}/{a['mcnemar']['c']} | plate {p['d'][0]*100:+.1f} [{p['d'][1]*100:+.1f},{p['d'][2]*100:+.1f}] b/c {p['mcnemar']['b']}/{p['mcnemar']['c']}")

# ---------------------------------------------------------------- comparison with committed numbers
chk = {}
t = SUMMARY_TEST["gt"]["mcpm"]["C2.R.k5.K10.T0"]
mine = out["stats"]["test:gt:mcpm:C2.R.k5.K10.T0"]["all"]["price"]
chk["test_gt_A5_price_committed"] = t["price"]
chk["test_gt_A5_price_mine"] = list(mine[:3])
chk["test_gt_A5_vs_8B_price_committed"] = t["dref_price"]
chk["test_gt_A5_vs_8B_price_mine"] = list(out["paired"]["test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["all"]["price"]["d"])
chk["test_gt_A5_vs_8B_exact_committed"] = t["dref_exact"]
chk["test_gt_A5_vs_8B_exact_mine"] = list(out["paired"]["test:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["all"]["exact"]["d"])
chk["test_gt_A5_vs_own_price_committed"] = t["d_price"]
chk["test_gt_A5_vs_own_price_mine"] = list(out["paired"]["test:gt:mcpm:C2.R.k5.K10.T0:vs_own_B0"]["all"]["price"]["d"])
fr = FREEZE["frozen_row"]
chk["dev_gt_A5_vs_8B_price_committed"] = fr["d"]
chk["dev_gt_A5_vs_8B_price_mine"] = list(out["paired"]["dev:gt:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["all"]["price"]["d"])
chk["dev_even_odd_committed"] = [fr["d_even"], fr["d_odd"]]
chk["dev_even_odd_mine"] = [halves["even:all"]["d_price"][0], halves["odd:all"]["d_price"][0]]
chk["dev_odd_ci_committed"] = fr["d_odd_ci"]
chk["dev_odd_ci_mine"] = list(halves["odd:all"]["d_price"])
chk["dev_even_equals_plate_only"] = [halves["even:all"]["d_price"], halves["even:plate"]["d_price"]]
chk["dev_sam_d_committed"] = fr["d_sam"]
chk["dev_sam_d_mine"] = out["paired"]["dev:sam:mcpm:C2.R.k5.K10.T0:vs_8B_B0"]["all"]["price"]["d"][0]
out["check_vs_committed"] = chk
def _r(v):
    if isinstance(v, (list, tuple)):
        return [_r(x) for x in v]
    return round(v, 4) if isinstance(v, float) else v


for k, v in chk.items():
    print(k, json.dumps(_r(v)))

# eligible / best / frozen replication from the committed freeze rows
rows = FREEZE["rows"]
elig = [r for r in rows if r["eligible"]]
best = sorted(elig, key=lambda r: (-r["price"], -r["exact"], r["calls"], r["size"]))[0]
reach = [r for r in elig if r["within_reach"]]
frozen = sorted(reach, key=lambda r: (r["size"], -r["price"], r["calls"]))[0]
out["freeze_replication"] = {"n_rows": len(rows), "n_eligible": len(elig), "best": f"{best['model']} / {best['arm']}", "n_within_reach": len(reach),
                             "frozen": f"{frozen['model']} / {frozen['arm']}", "frozen_size_B": frozen["size"] / 1e9, "matches_json_frozen": f"{frozen['model']} / {frozen['arm']}" == FREEZE["frozen"],
                             "matches_json_best": f"{best['model']} / {best['arm']}" == FREEZE["best"],
                             "frozen_d_odd_ci": frozen["d_odd_ci"], "frozen_mc": frozen["mc"],
                             "eligible_with_smaller_size_than_frozen_and_within_reach": [f"{r['model']}/{r['arm']}" for r in reach if r["size"] < frozen["size"]],
                             "rank_of_frozen_by_dev_price_among_all_rows": 1 + sum(r["price"] > frozen["price"] for r in rows),
                             "n_rows_price_ge_frozen": sum(r["price"] >= frozen["price"] for r in rows)}
print("freeze replication", json.dumps(out["freeze_replication"]))
K.dump(out, "04_name3d_recompute.json")

# ---------------------------------------------------------------- short print of the plate-only tables
def line(key, which):
    e = out["stats"].get(key)
    if not e:
        return ""
    a = e[which]
    return f"price {a['price'][0]*100:.1f} [{a['price'][1]*100:.1f}, {a['price'][2]*100:.1f}] exact {a['exact'][0]*100:.1f} (n={a['price'][3]} items / {a['price'][4]} scenes)"


for key in ("test:gt:q8:c4.T0.Cj", "test:gt:mcpm:c4.T0.Cj", "test:gt:mcpm:C2.R.k5.K10.T0", "test:sam:q8:c4.T0.Cj", "test:sam:mcpm:C2.R.k5.K10.T0",
            "dev:gt:q8:c4.T0.Cj", "dev:gt:mcpm:c4.T0.Cj", "dev:gt:mcpm:C2.R.k5.K10.T0", "dev:sam:q8:c4.T0.Cj", "dev:sam:mcpm:C2.R.k5.K10.T0"):
    for which in ("all", "plate", "bowl"):
        print(f"{key:34s} {which:5s} {line(key, which)}")
for key, p in out["paired"].items():
    if key.endswith("vs_8B_B0") and ("mcpm:C2.R.k5.K10.T0" in key or "q4:C2.U.k5.K30.T0" in key) or key.endswith("vs_own_B0") and "mcpm:C2.R.k5.K10.T0" in key:
        for which in ("all", "plate", "bowl"):
            d = p[which]["price"]
            e = p[which]["exact"]
            print(f"{key:48s} {which:5s} d price {d['d'][0]*100:+.1f} [{d['d'][1]*100:+.1f}, {d['d'][2]*100:+.1f}] b/c {d['mcnemar']['b']}/{d['mcnemar']['c']} | d exact {e['d'][0]*100:+.1f} [{e['d'][1]*100:+.1f}, {e['d'][2]*100:+.1f}] (n={d['n']})")
