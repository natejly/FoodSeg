"""naming claims audit, script 2: checks of docs/CROP_NAMING.md that need more than a cell comparison.

    /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/naming_02_cropname_checks.py

Reads results/cropname/{dev_frozen,test_frozen,dev_all_arms,cpu_analyses_boot500,shortlist_recall_dev,shortlist_recall_test}.json only.
Writes results/par_claims/naming_recompute/02_cropname_checks.json.

 A. selection rule: re-applied to dev_all_arms.json (every DEV arm of every resolution, SAM instances, per model and per family; price, then exact,
    then per-scan kcal) and compared with the 8 arms the document says were frozen; margin of the winner over the runner-up.
 B. DEV -> TEST of every frozen arm (absolute accuracy, paired difference to N0, kcal).
 C. plate-only values (strata of the committed JSON: group "plate", N items) for N0 and the frozen arms.
 D. foods that are 0 % in every Qwen arm; hard-food share DEV vs TEST; N0 on the other foods.
 E. GT-mask controls against their SAM counterparts.
 F. shortlist recall ranges, N0 decomposition, vocabulary coverage, wording ranges of Reading 1.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_common as K  # noqa: E402

R = K.RES / "cropname"
DEV = json.loads((R / "dev_frozen.json").read_text())
TEST = json.loads((R / "test_frozen.json").read_text())
ALL = json.loads((R / "dev_all_arms.json").read_text())
CPU = json.loads((R / "cpu_analyses_boot500.json").read_text())
SLD = json.loads((R / "shortlist_recall_dev.json").read_text())
SLT = json.loads((R / "shortlist_recall_test.json").read_text())
out = {}

# ------------------------------------------------------------------ A. selection rule
FROZEN_DOC = {  # as written in docs/CROP_NAMING.md lines 33
    ("8B", "N1"): "qwen8b_hr:sam:O-dim-j", ("8B", "N2"): "qwen8b_hr:sam:C-dim-a30", ("8B", "N4"): "qwen8b:sam:P-C-dim-c",
    ("32B", "N1"): "qwen32b_hr:sam:O-dim-sc", ("32B", "N2"): "qwen32b_hr:sam:C-dim-a10", ("32B", "N4"): "qwen32b_hr:sam:P-O-dim-sc",
    ("FR1", "N2"): "foodr1c:sam:C-plain-a10", ("FR1", "N1"): "foodr1c:sam:O-plain-sc",
}
MODEL_OF = {"qwen8b": "8B", "qwen8b_hr": "8B", "qwen32b": "32B", "qwen32b_hr": "32B", "foodr1c": "FR1", "foodr1t": "FR1"}


def fam(arm: str):
    if arm.startswith("O-"):
        return "N1"
    if arm.startswith("C-") and not arm.endswith("-o"):
        return "N2"
    if arm.startswith("P-"):
        return "N4"
    return None


pools = {}
for k, v in ALL.items():
    if k in ("N0", "ORACLE"):
        continue
    mod, src, arm = k.split(":", 2)
    if src != "sam" or fam(arm) is None:
        continue
    pools.setdefault((MODEL_OF[mod], fam(arm)), []).append((k, v, arm))


def rank(item):
    k, v, arm = item
    return (-round(v["price"][0], 9), -round(v["exact"][0], 9), round(v["kcal_scan"][0], 6))


sel = {}
for (m, f), lst in sorted(pools.items()):
    lst2 = sorted(lst, key=rank)
    w = lst2[0]
    r2 = lst2[1]
    n_within_1item = sum(1 for x in lst2 if abs(x[1]["price"][0] - w[1]["price"][0]) <= 1.0 / 122 + 1e-9)
    n_within_3pts = sum(1 for x in lst2 if abs(x[1]["price"][0] - w[1]["price"][0]) <= 0.03 + 1e-9)
    sel[f"{m}/{f}"] = {
        "n_candidates": len(lst2), "winner": w[0], "winner_price": w[1]["price"], "winner_exact": w[1]["exact"][0], "winner_kcal_scan": w[1]["kcal_scan"][0],
        "runner_up": r2[0], "runner_up_price": r2[1]["price"][0], "margin_pts": 100 * (w[1]["price"][0] - r2[1]["price"][0]),
        "n_within_1_item": n_within_1item, "n_within_3_pts": n_within_3pts,
        "doc_frozen": FROZEN_DOC.get((m, f)), "doc_matches_rule": FROZEN_DOC.get((m, f)) == w[0],
        "top5": [(x[0], round(100 * x[1]["price"][0], 1), round(100 * x[1]["exact"][0], 1), round(x[1]["kcal_scan"][0], 1)) for x in lst2[:5]],
    }
out["A_selection"] = sel
out["A_n_dev_arms_total_sam_deployable"] = sum(len(v) for v in pools.values())
out["A_n_dev_arm_keys_all"] = len(ALL)
print("A. selection rule vs document")
for k, v in sel.items():
    print(f"  {k:7s} cand {v['n_candidates']:3d} winner {v['winner']:28s} price {100*v['winner_price'][0]:.1f} margin {v['margin_pts']:.1f} within-1-item {v['n_within_1_item']} within-3pts {v['n_within_3_pts']} doc {v['doc_frozen']} match={v['doc_matches_rule']}")

# ------------------------------------------------------------------ B. DEV -> TEST
FR = {"8B N1 O-dim-j@896": "q8_896:sam:O-dim-j", "8B N2 C-dim-a30@896": "q8_896:sam:C-dim-a30", "8B N4 P-C-dim-c@448": "q8_448:sam:P-C-dim-c",
      "32B N1 O-dim-sc@896": "q32_896:sam:O-dim-sc", "32B N2 C-dim-a10@896": "q32_896:sam:C-dim-a10", "32B N4 P-O-dim-sc@896": "q32_896:sam:P-O-dim-sc",
      "FR1 N1 O-plain-sc@448": "fr_448:sam:O-plain-sc", "FR1 N2 C-plain-a10@448": "fr_448:sam:C-plain-a10", "N0": "N0"}
B = {}
for lab, k in FR.items():
    d, t = DEV["arms"][k], TEST["arms"][k]
    row = {}
    for fld in ("exact", "price"):
        row[fld] = {"dev": 100 * d[fld][0], "test": 100 * t[fld][0], "shift": 100 * (t[fld][0] - d[fld][0])}
    if k != "N0":
        for fld in ("d_exact", "d_price"):
            row[fld] = {"dev": 100 * d[fld][0], "dev_ci": [100 * d[fld][1], 100 * d[fld][2]], "test": 100 * t[fld][0], "test_ci": [100 * t[fld][1], 100 * t[fld][2]]}
        for fld in ("d_kcal_scan", "d_kcal_item"):
            row[fld] = {"dev": d[fld][0], "dev_ci": [d[fld][1], d[fld][2]], "test": t[fld][0], "test_ci": [t[fld][1], t[fld][2]]}
    B[lab] = row
out["B_dev_to_test"] = B
print("B. DEV -> TEST (points)")
for lab, r in B.items():
    s = f"  {lab:24s} exact {r['exact']['dev']:.1f}->{r['exact']['test']:.1f}  price {r['price']['dev']:.1f}->{r['price']['test']:.1f}"
    if "d_exact" in r:
        s += f" | d exact {r['d_exact']['dev']:+.1f}->{r['d_exact']['test']:+.1f} d price {r['d_price']['dev']:+.1f}->{r['d_price']['test']:+.1f}"
    print(s)
dep = [k for k in FR if k != "N0"]
out["B_ranges"] = {
    "test_exact_min_max": [min(B[k]["exact"]["test"] for k in dep), max(B[k]["exact"]["test"] for k in dep)],
    "test_price_min_max": [min(B[k]["price"]["test"] for k in dep), max(B[k]["price"]["test"] for k in dep)],
    "test_d_price_min_max": [min(B[k]["d_price"]["test"] for k in dep), max(B[k]["d_price"]["test"] for k in dep)],
    "test_d_price_ci_lower_min": min(B[k]["d_price"]["test_ci"][0] for k in dep),
    "test_d_exact_ci_lower_min": min(B[k]["d_exact"]["test_ci"][0] for k in dep),
    "dev_d_price_min_max_all8": [min(B[k]["d_price"]["dev"] for k in dep), max(B[k]["d_price"]["dev"] for k in dep)],
    "dev_d_price_min_max_qwen6": [min(B[k]["d_price"]["dev"] for k in dep if not k.startswith("FR1")), max(B[k]["d_price"]["dev"] for k in dep if not k.startswith("FR1"))],
    "test_d_kcal_scan_min_max": [min(B[k]["d_kcal_scan"]["test"] for k in dep), max(B[k]["d_kcal_scan"]["test"] for k in dep)],
    "test_d_kcal_item_min_max": [min(B[k]["d_kcal_item"]["test"] for k in dep), max(B[k]["d_kcal_item"]["test"] for k in dep)],
    "test_d_kcal_scan_ci_excludes_0": [k for k in dep if B[k]["d_kcal_scan"]["test_ci"][1] < 0 or B[k]["d_kcal_scan"]["test_ci"][0] > 0],
    "test_d_kcal_item_ci_excludes_0": [k for k in dep if B[k]["d_kcal_item"]["test_ci"][1] < 0 or B[k]["d_kcal_item"]["test_ci"][0] > 0],
    "dev_d_exact_ci_excludes_0": [k for k in dep if B[k]["d_exact"]["dev_ci"][0] > 0 or B[k]["d_exact"]["dev_ci"][1] < 0],
    "dev_d_price_ci_excludes_0": [k for k in dep if B[k]["d_price"]["dev_ci"][0] > 0],
}
print("B ranges", json.dumps(out["B_ranges"], indent=1))
# oracle share
o_t, o_d = TEST["arms"]["ORACLE"], DEV["arms"]["ORACLE"]
n0_t, n0_d = TEST["arms"]["N0"], DEV["arms"]["N0"]
out["B_oracle_share"] = {
    "test_oracle_gain_scan": n0_t["kcal_scan"][0] - o_t["kcal_scan"][0], "dev_oracle_gain_scan": n0_d["kcal_scan"][0] - o_d["kcal_scan"][0],
    "test_share_best3": [-TEST["arms"][k]["d_kcal_scan"][0] / (n0_t["kcal_scan"][0] - o_t["kcal_scan"][0]) for k in ("q8_896:sam:O-dim-j", "q8_896:sam:C-dim-a30", "q32_896:sam:O-dim-sc")],
    "dev_share_best3": [-DEV["arms"][k]["d_kcal_scan"][0] / (n0_d["kcal_scan"][0] - o_d["kcal_scan"][0]) for k in ("q8_896:sam:O-dim-j", "q8_896:sam:C-dim-a30", "q32_896:sam:O-dim-sc")],
    "n0_test_scan": n0_t["kcal_scan"], "oracle_test_scan": o_t["kcal_scan"], "n0_dev_scan": n0_d["kcal_scan"], "oracle_dev_scan": o_d["kcal_scan"],
}
print("oracle share", out["B_oracle_share"])

# ------------------------------------------------------------------ C. plate-only (strata)
C = {}
for split, J in (("dev", DEV), ("test", TEST)):
    C[split] = {}
    for lab, k in FR.items():
        g = J["strata"][k]["groups"]
        C[split][lab] = {"plate": {"n": g["plate"]["n_items"], "exact": g["plate"]["exact"], "price": g["plate"]["price"]},
                         "bowl": {"n": g["bowl"]["n_items"], "exact": g["bowl"]["exact"], "price": g["bowl"]["price"]}}
    # ceiling
    ck = "q32_896:sam:C-dim-o"
    g = J["strata"][ck]["groups"]
    C[split]["ceiling 32B C-dim-o@896"] = {"plate": {"n": g["plate"]["n_items"], "exact": g["plate"]["exact"], "price": g["plate"]["price"]},
                                          "bowl": {"n": g["bowl"]["n_items"], "exact": g["bowl"]["exact"], "price": g["bowl"]["price"]}}
out["C_plate_only"] = C
print("C. plate-only absolute accuracy (strata; unpaired CIs)")
for split in ("dev", "test"):
    for lab, r in C[split].items():
        print(f"  {split} {lab:28s} plate n={r['plate']['n']} exact {K.fci(r['plate']['exact'])} price {K.fci(r['plate']['price'])} | all-item exact {100*(DEV if split=='dev' else TEST)['arms'].get(FR.get(lab,'x'),{'exact':[float('nan')]})['exact'][0]:.1f}")

# ------------------------------------------------------------------ D. foods
qarms = [k for k in TEST["strata"] if k not in ("N0", "ORACLE") and (k.startswith("q8") or k.startswith("q32"))]
qarms_dev = [k for k in DEV["strata"] if k not in ("N0", "ORACLE") and (k.startswith("q8") or k.startswith("q32"))]
foods = {}
for split, J, ar in (("dev", DEV, qarms_dev), ("test", TEST, qarms)):
    for k in ar:
        for nm, v in J["strata"][k]["food"].items():
            e = foods.setdefault(nm, {"n_dev": 0, "n_test": 0, "ex_nonzero_arms": [], "pr_nonzero_arms": []})
            e["n_" + split] = v["n"]
            if v["exact"] > 0:
                e["ex_nonzero_arms"].append(f"{split}:{k}")
            if v["price"] > 0:
                e["pr_nonzero_arms"].append(f"{split}:{k}")
zero_all = {nm: e for nm, e in foods.items() if not e["ex_nonzero_arms"] and not e["pr_nonzero_arms"]}
nonceil = lambda L: [x for x in L if not x.endswith(":C-dim-o")]
zero_wo_ceiling = {nm: {"n_dev": e["n_dev"], "n_test": e["n_test"]} for nm, e in foods.items() if not nonceil(e["ex_nonzero_arms"]) and not nonceil(e["pr_nonzero_arms"])}
out["D_zero_foods_every_qwen_arm_incl_ceiling"] = {nm: {"n_dev": e["n_dev"], "n_test": e["n_test"]} for nm, e in zero_all.items()}
out["D_zero_foods_every_qwen_arm_excl_ceiling"] = zero_wo_ceiling
out["D_zero_foods_detail_ceiling_hits"] = {nm: {"exact_hits_in": [x for x in e["ex_nonzero_arms"] if x.endswith(":C-dim-o")], "price_hits_in": [x for x in e["pr_nonzero_arms"] if x.endswith(":C-dim-o")]}
                                          for nm, e in foods.items() if nm in ("gyoza", "falafel", "crab cake", "quickbread", "meatloaf", "melons", "tomato")}
out["D_n_qwen_arms_checked"] = {"dev": len(qarms_dev), "test": len(qarms)}
print("D. foods 0 % in every Qwen arm (incl. ceiling):", {nm: (e['n_dev'], e['n_test']) for nm, e in zero_all.items()})
print("   excluding the ceiling arms:", zero_wo_ceiling)
print("   ceiling hits for the doc list:", out["D_zero_foods_detail_ceiling_hits"])
# hard foods and split shift
hard = set(zero_wo_ceiling)
for split, J in (("dev", DEV), ("test", TEST)):
    fo = J["strata"]["N0"]["food"]
    n_all = sum(v["n"] for v in fo.values())
    n_hard = sum(v["n"] for nm, v in fo.items() if nm in hard)
    ex_other = sum(v["n"] * v["exact"] for nm, v in fo.items() if nm not in hard)
    n_other = n_all - n_hard
    out.setdefault("D_hard_share", {})[split] = {"n_items": n_all, "n_hard": n_hard, "hard_share": n_hard / n_all, "n0_exact_on_other_foods": ex_other / n_other, "n_other": n_other,
                                                 "n0_exact_all": sum(v["n"] * v["exact"] for v in fo.values()) / n_all}
print("D hard share", out["D_hard_share"])
for nm in ("gyoza", "falafel", "crab cake", "tomato", "tomato slice"):
    print("   ", nm, "DEV n", DEV["strata"]["N0"]["food"].get(nm, {}).get("n"), "TEST n", TEST["strata"]["N0"]["food"].get(nm, {}).get("n"))

# ------------------------------------------------------------------ E. controls vs SAM arms
E = []
pairs = [("q8_896:gt:O-dim-j", "q8_896:sam:O-dim-j"), ("q8_896:gt:C-dim-a30", "q8_896:sam:C-dim-a30"), ("q8_448:gt:P-C-dim-c", "q8_448:sam:P-C-dim-c"),
         ("q32_896:gt:O-dim-sc", "q32_896:sam:O-dim-sc"), ("q32_896:gt:C-dim-a10", "q32_896:sam:C-dim-a10"), ("q32_896:gt:P-O-dim-sc", "q32_896:sam:P-O-dim-sc"),
         ("fr_448:gt:O-plain-sc", "fr_448:sam:O-plain-sc"), ("fr_448:gt:C-plain-a10", "fr_448:sam:C-plain-a10")]
for k_gt, k_sam in pairs:
    r = {"control": k_gt, "sam": k_sam}
    for fld in ("exact", "price"):
        r["test_" + fld] = [100 * TEST["arms"][k_gt][fld][0], 100 * TEST["arms"][k_sam][fld][0]]
    E.append(r)
out["E_controls_test"] = E
gap = [abs(r["test_exact"][0] - r["test_exact"][1]) for r in E] + [abs(r["test_price"][0] - r["test_price"][1]) for r in E]
out["E_controls_test_max_abs_gap_pts"] = max(gap)
out["E_controls_test_gaps"] = [{"arm": r["sam"], "exact_gap": round(r["test_exact"][0] - r["test_exact"][1], 1), "price_gap": round(r["test_price"][0] - r["test_price"][1], 1)} for r in E]
print("E. control - SAM-arm gaps TEST (points)", out["E_controls_test_gaps"])

# ------------------------------------------------------------------ F. recall, N0, vocab
def rng_of(S, models, fam_names, fld):
    vals = []
    for m in models:
        for a in fam_names:
            if a in S.get(m, {}):
                vals.append(100 * S[m][a][fld])
    return [min(vals), max(vals), len(vals)]


F = {}
for nm, S in (("dev", SLD), ("test", SLT)):
    for lst, names in (("a30", ["C-plain-a30", "C-dim-a30"]), ("a10", ["C-plain-a10", "C-dim-a10"])):
        for fld in ("recall_exact", "recall_price"):
            F[f"{nm}_{lst}_{fld}_all_models_dim_plain"] = rng_of(S, ["q8_896", "q32_896", "q8_448"], names, fld)
            F[f"{nm}_{lst}_{fld}_dim_only_q8_896_q32_896"] = rng_of(S, ["q8_896", "q32_896"], [names[1]], fld)
    F[f"{nm}_b_recall_exact"] = rng_of(S, ["q8_896", "q32_896", "q8_448"], ["C-plain-b", "C-dim-b"], "recall_exact")
    F[f"{nm}_b_recall_price"] = rng_of(S, ["q8_896", "q32_896", "q8_448"], ["C-plain-b", "C-dim-b"], "recall_price")
out["F_shortlist_recall_ranges"] = F
out["F_recall_q8_896_dim_a30"] = {"dev": SLD["q8_896"]["C-dim-a30"], "test": SLT["q8_896"]["C-dim-a30"]}
n0 = CPU["n0"]
out["F_n0"] = {sp: {"n": n0[sp]["n_items"], "exact": n0[sp]["exact"], "row": n0[sp]["row"], "price": n0[sp]["price"], "in_set": n0[sp]["in_set"], "breakdown": n0[sp]["not_exact_breakdown"]} for sp in ("dev", "test", "all")}
a = n0["all"]
ne = a["not_exact_breakdown"]
out["F_n0_decomposition"] = {"items": a["n_items"], "exact_n": round(a["exact"][0] * a["n_items"]), "row_n": round(a["row"][0] * a["n_items"]), "price_n": round(a["price"][0] * a["n_items"]),
                             "not_price_equivalent_n": ne["recognition_failure"], "not_price_equivalent_pct": 100 * ne["recognition_failure"] / a["n_items"],
                             "near_miss_n": ne["vocab_near_miss_row"] + ne["vocab_near_miss_price"], "not_exact_n": a["n_items"] - round(a["exact"][0] * a["n_items"]),
                             "near_miss_share_of_not_exact": (ne["vocab_near_miss_row"] + ne["vocab_near_miss_price"]) / (a["n_items"] - round(a["exact"][0] * a["n_items"])),
                             "recognition_share_of_not_exact": ne["recognition_failure"] / (a["n_items"] - round(a["exact"][0] * a["n_items"]))}
voc = CPU["vocab"]
out["F_vocab"] = {"n_true_names": len(voc), "n_exact_in_vocab": sum(1 for v in voc.values() if v["exact_in_vocab"]), "not_in_vocab": [k for k, v in voc.items() if not v["exact_in_vocab"]]}
print("F recall", json.dumps(F))
print("F n0", json.dumps(out["F_n0_decomposition"]))
print("F vocab", out["F_vocab"])
print("F q8 dim a30 recall", out["F_recall_q8_896_dim_a30"])
print("N0 in_set", {sp: n0[sp]["in_set"] for sp in n0})
print("set_recall of arms in committed JSON:", TEST["arms"]["q8_896:sam:C-dim-a30"].get("set_recall"), DEV["arms"]["N0"].get("set_recall"), TEST["arms"]["N0"].get("set_recall"))
# ------------------------------------------------------------------ G. how much of the DEV -> TEST drop of N0 does the food mix explain?
G = {}
fd, ft = DEV["strata"]["N0"]["food"], TEST["strata"]["N0"]["food"]
G["n0_per_food"] = {nm: {"n_dev": fd.get(nm, {}).get("n", 0), "exact_dev": fd.get(nm, {}).get("exact"), "n_test": ft.get(nm, {}).get("n", 0), "exact_test": ft.get(nm, {}).get("exact")}
                    for nm in sorted(set(fd) | set(ft))}
n_d = sum(v["n"] for v in fd.values())
n_t = sum(v["n"] for v in ft.values())
w_d = {nm: v["n"] / n_d for nm, v in fd.items()}
w_t = {nm: v["n"] / n_t for nm, v in ft.items()}
common = sorted(set(fd) & set(ft))
# direct standardisation over the foods present in both splits
sd_dev_rate_test_mix = sum(w_t[nm] * fd[nm]["exact"] for nm in common) / sum(w_t[nm] for nm in common)
sd_test_rate_dev_mix = sum(w_d[nm] * ft[nm]["exact"] for nm in common) / sum(w_d[nm] for nm in common)
G["n0_exact_dev"] = sum(v["n"] * v["exact"] for v in fd.values()) / n_d
G["n0_exact_test"] = sum(v["n"] * v["exact"] for v in ft.values()) / n_t
G["share_items_in_foods_present_in_both"] = {"dev": sum(w_d[nm] for nm in common), "test": sum(w_t[nm] for nm in common)}
G["n0_exact_if_DEV_rates_on_TEST_mix"] = sd_dev_rate_test_mix
G["n0_exact_if_TEST_rates_on_DEV_mix"] = sd_test_rate_dev_mix
G["drop_points"] = 100 * (G["n0_exact_dev"] - G["n0_exact_test"])
G["explained_by_mix_points_range"] = [100 * (G["n0_exact_dev"] - sd_dev_rate_test_mix), 100 * (G["n0_exact_dev"] - G["n0_exact_test"]) - 100 * (G["n0_exact_dev"] - sd_dev_rate_test_mix)]
G["explained_by_mix_alt_points"] = 100 * (sd_test_rate_dev_mix - G["n0_exact_test"])
out["G_n0_split_shift"] = G
print("G. N0 exact DEV %.1f TEST %.1f; DEV rates on TEST mix %.1f; TEST rates on DEV mix %.1f" % (100 * G["n0_exact_dev"], 100 * G["n0_exact_test"], 100 * sd_dev_rate_test_mix, 100 * sd_test_rate_dev_mix))
# meatloaf and the other doc-listed foods: arms with a non-zero value (deployable arms, ceiling excluded)
H = {}
for nm in ("meatloaf", "gyoza", "falafel", "crab cake", "quickbread", "melons", "tomato"):
    H[nm] = {}
    for split, J in (("dev", DEV), ("test", TEST)):
        for k, v in J["strata"].items():
            if k in ("ORACLE",) or k.endswith(":C-dim-o") or nm not in v["food"]:
                continue
            if v["food"][nm]["exact"] > 0 or v["food"][nm]["price"] > 0:
                H[nm][f"{split}:{k}"] = {"n": v["food"][nm]["n"], "exact": v["food"][nm]["exact"], "price": v["food"][nm]["price"]}
out["H_nonzero_arms_of_listed_foods"] = H
print("H. non-zero arms (ceiling excluded):", {nm: len(v) for nm, v in H.items()})
print("   meatloaf:", H["meatloaf"])
K.dump(out, "02_cropname_checks.json")
