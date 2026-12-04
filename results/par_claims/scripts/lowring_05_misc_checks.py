"""PAR/claims lowring audit, script 05: small checks.
 (a) the 21 plate scene ids and the tuning halves quoted in docs/LOW_RING.md (lines 138, 143);
 (b) the contrasts of section 1.3 against 01_main.json;
 (c) the frac out-of-fold variants for the STOCK capture T0 (what a refit alone gives T0), the quantity that bears on 'keep the stock frac';
 (d) scored-volume field / learned correction in the stored per-scene run files of the lowring arms (FARFIX plane-path bug of COORDINATION.md L800-803),
     read from the uncommitted scratch /home/nate/data/foodseg_main/lowring/out (the committed rows are items.csv).
Writes results/par_claims/lowring_recompute/05_misc.json.
"""
import glob
import json

import numpy as np

import lowring_common as C

R = C.load("dev")
ARMS = ("T0", "T2", "T6s", "T6")
scenes = sorted(C.complete_scenes(R, ARMS))
out = {"script": "results/par_claims/scripts/lowring_05_misc_checks.py"}

DOC_SCENES = ["s901000", "s901002", "s901004", "s901006", "s901008", "s901010"] + [f"s9020{n:02d}" for n in (0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56)]
out["scene_list_equals_doc"] = scenes == sorted(DOC_SCENES)
out["scenes"] = scenes
ha = [s for s in scenes if C.half_of(s) == "A"]
hb = [s for s in scenes if C.half_of(s) == "B"]
out["half_A"] = {"n": len(ha), "scenes": ha}
out["half_B"] = {"n": len(hb), "scenes": hb}
out["items_in_half_A_B"] = [sum(1 for k in R["T0"]["B"] if C.half_of(k[0]) == "A"), sum(1 for k in R["T0"]["B"] if C.half_of(k[0]) == "B")]

M = json.load(open(C.OUTDIR / "01_main.json"))
doc13 = {"T6_vs_T2/B": ([8.4, 0.7, 19.4], [-15.1, -34.7, -3.2]), "T6_vs_T2/P": ([-0.3, -2.2, 1.2], [-1.9, -4.4, 1.0]), "T6_vs_T2/NP": ([-0.2, -1.0, 0.4], [-0.5, -1.7, 0.7]),
         "T6s_vs_T6/B": ([-0.3, -6.3, 7.0], [0.7, -9.4, 9.7]), "T6s_vs_T6/P": ([-0.1, -1.8, 1.4], [-0.6, -2.3, 0.7]), "T6s_vs_T6/NP": ([0.1, -0.1, 0.8], [-0.2, -1.2, 0.1])}
cmp13 = {k: {"mine": [M["contrasts"][k]["delta_ape"], M["contrasts"][k]["delta_signed"]], "doc": [list(v[0]), list(v[1])],
             "equal": M["contrasts"][k]["delta_ape"] == list(v[0]) and M["contrasts"][k]["delta_signed"] == list(v[1])} for k, v in doc13.items()}
out["contrasts_vs_doc_1_3"] = cmp13
out["contrasts_all_equal"] = all(v["equal"] for v in cmp13.values())
out["contrast_T6_vs_T2_hidden_far_NP"] = M["contrasts"]["T6_vs_T2/NP"]["delta_hidden_far"]

# (c) frac refit alone, per arm and rung, from the pooled out-of-fold study of 01_main.json plus paired deltas computed here
halves = {s: C.half_of(s) for s in scenes}
fr = {}
for g in C.RUNGS:
    for arm in ARMS:
        ks = sorted(k for k in R[arm][g] if k[0] in scenes)
        rows = {k: R[arm][g][k] for k in ks}
        kfit = {h: C.fit_k([rows[k] for k in ks if halves[k[0]] == h]) for h in ("A", "B")}
        koof = {k: kfit["B" if halves[k[0]] == "A" else "A"] for k in ks}
        e_stock = np.array([100 * abs(C.v_err(rows[k], 1.0)) / rows[k]["gt_ml"] for k in ks])
        e_fit = np.array([100 * abs(C.v_err(rows[k], koof[k])) / rows[k]["gt_ml"] for k in ks])
        grp = C.groups_by_scene(ks, e_fit, e_stock)
        fr[f"{arm}/{g}"] = {"k_fit_A_B": [kfit["A"], kfit["B"]], "median_ape_stock": round(float(np.median(e_stock)), 1), "median_ape_fitted_oof": round(float(np.median(e_fit)), 1),
                            "delta_fitted_minus_stock": C.r1(C.boot(grp, C.med_delta))}
out["frac_refit_alone"] = fr
# T2 with stock frac against T0 with its own out-of-fold refit, rung B and P (paired, same items): does the capture beat an estimator-only change?
cmpT = {}
for g in ("B", "P", "NP"):
    ks = C.matched(R, "T2", g, "T0", scenes)
    k0 = {h: C.fit_k([R["T0"][g][k] for k in sorted(R["T0"][g]) if k[0] in scenes and halves[k[0]] == h]) for h in ("A", "B")}
    a = np.array([100 * abs(R["T2"][g][k]["total_ml"]) / R["T2"][g][k]["gt_ml"] for k in ks])
    b = np.array([100 * abs(C.v_err(R["T0"][g][k], k0["B" if halves[k[0]] == "A" else "A"])) / R["T0"][g][k]["gt_ml"] for k in ks])
    cmpT[g] = {"n": len(ks), "T2_stock_median_ape": round(float(np.median(a)), 1), "T0_own_refit_oof_median_ape": round(float(np.median(b)), 1),
               "delta_T2stock_minus_T0refit": C.r1(C.boot(C.groups_by_scene(ks, a, b), C.med_delta)), "k_T0": [k0["A"], k0["B"]]}
out["T2_stock_vs_T0_own_refit"] = cmpT

# (d) stored run files
chk = {}
for tag in ("T0", "T2", "T6s", "T6", "T0_so", "T2_so", "T6s_so", "T6_so", "T6s_v2", "T6_v2"):
    fs = sorted(glob.glob(f"/home/nate/data/foodseg_main/lowring/out/{tag}/*/{tag}/*.json"))
    kw_none = 0
    n_vp = 0
    fields = set()
    n_items = 0
    for f in fs:
        j = json.load(open(f))
        kw_none += int(j.get("kw") in (None, {}))
        for it in j.get("items", []):
            n_items += 1
            n_vp += int("volume_pipeline_ml" in it)
            fields.add(it.get("scored_volume_field"))
    chk[tag] = {"files": len(fs), "files_with_kw_none": kw_none, "items": n_items, "items_with_volume_pipeline_ml": n_vp, "scored_volume_field": sorted(str(x) for x in fields)}
out["stored_run_files_correction_check"] = chk
json.dump(out, open(C.OUTDIR / "05_misc.json", "w"), indent=1)

print("scene list equals doc:", out["scene_list_equals_doc"], "halves", out["half_A"]["n"], out["half_B"]["n"], "items A/B", out["items_in_half_A_B"])
print("contrasts equal doc 1.3:", out["contrasts_all_equal"], out["contrast_T6_vs_T2_hidden_far_NP"])
for k, v in fr.items():
    if k.startswith("T0/") or k.startswith("T2/"):
        print(k, v)
print("T2 stock vs T0 own refit", json.dumps(cmpT))
for k, v in chk.items():
    print(k, v)
