"""PAR/claims lowring audit, script 01: recompute the plate-only headline tables of docs/LOW_RING.md section 1 from the row-level
file results/lowring/dev/items.csv (791 rows: 21 plate scenes, 66 items, arms T0 / T2 / T6s / T6, rungs B / P / NP) with the
independent bootstrap of lowring_common.py, and compare with results/lowring/dev/summary.json.

Writes results/par_claims/lowring_recompute/01_main.json.  Run:  python -I lowring_01_recompute_main.py
"""
import json

import numpy as np

import lowring_common as C

R = C.load("dev")
ARMS = ("T0", "T2", "T6s", "T6")
S = json.load(open(C.RES / "dev" / "summary.json"))
scenes = C.complete_scenes(R, ARMS)
out = {"script": "results/par_claims/scripts/lowring_01_recompute_main.py", "input": "results/lowring/dev/items.csv (+ summary.json for comparison)"}
out["scenes"] = len(scenes)
out["kinds"] = sorted({r["kind"] for a in R for g in R[a] for r in R[a][g].values()})
out["rows"] = sum(len(R[a][g]) for a in R for g in R[a])
out["items_per_arm_rung"] = {f"{a}/{g}": len({k for k in R[a][g] if k[0] in scenes}) for a in ARMS for g in C.RUNGS}

# 0. stored ape / signed columns equal the recomputation from total_ml, gt_ml
d_ape = max(abs(C.ape(r) - r["ape"]) for a in R for g in R[a] for r in R[a][g].values())
d_sig = max(abs(C.signed(r) - r["signed"]) for a in R for g in R[a] for r in R[a][g].values())
out["max_abs_diff_ape_column"] = d_ape
out["max_abs_diff_signed_column"] = d_sig

# 1. table 1.1 and mechanism
cmp = []


def cmp_triplet(name, mine, theirs):
    dd = max(abs(a - b) for a, b in zip(mine, theirs))
    cmp.append((name, dd))
    return dd


t11 = {}
for arm in ("T2", "T6s", "T6"):
    for g in C.RUNGS:
        pa = C.paired(R, arm, g, "T0", scenes, C.ape)
        ps = C.paired(R, arm, g, "T0", scenes, C.signed)
        sj_a, sj_s = S["paired"][arm][g]["ape"], S["paired"][arm][g]["signed"]
        for nm, mine, theirs in (("ape.arm", pa["arm"], sj_a["arm"]), ("ape.base", pa["base"], sj_a["base"]), ("ape.delta", pa["delta"], sj_a["delta"]),
                                 ("signed.arm", ps["arm"], sj_s["arm"]), ("signed.base", ps["base"], sj_s["base"]), ("signed.delta", ps["delta"], sj_s["delta"])):
            cmp_triplet(f"{arm}/{g}/{nm}", mine, theirs)
        t11[f"{arm}/{g}"] = {"n": pa["n"], "n_scenes": pa["n_scenes"], "ape_arm": C.r1(pa["arm"]), "ape_T0": C.r1(pa["base"]), "delta_ape": C.r1(pa["delta"]),
                             "signed_arm": C.r1(ps["arm"]), "signed_T0": C.r1(ps["base"]), "delta_signed": C.r1(ps["delta"]),
                             "share_improved": round(pa["share_improved"], 2), "share_worse": round(pa["share_worse"], 2),
                             "n_summary_json": sj_a["n"]}
out["table_1_1"] = t11

mech = {}
for arm in ("T2", "T6s", "T6"):
    pm = C.paired(R, arm, "NP", "T0", scenes, C.mech)
    pb = C.paired(R, arm, "NP", "T0", scenes, lambda r: C.mech(r, True))
    sj = S["paired"][arm]["NP"]
    cmp_triplet(f"{arm}/NP/mech.arm", pm["arm"], sj["mech"]["arm"])
    cmp_triplet(f"{arm}/NP/mech.delta", pm["delta"], sj["mech"]["delta"])
    cmp_triplet(f"{arm}/NP/mech_bv.delta", pb["delta"], sj["mech_with_bottom_vis"]["delta"])
    mech[arm] = {"hidden_far_arm": C.r1(pm["arm"]), "hidden_far_T0": C.r1(pm["base"]), "delta": C.r1(pm["delta"]), "delta_with_bottom_vis": C.r1(pb["delta"]),
                 "share_improved": round(pm["share_improved"], 2), "n": pm["n"]}
out["mechanism_NP"] = mech

# support component (median % of V_true) at B and NP
sup = {}
for arm in ARMS:
    sup[arm] = {g: round(float(np.median([100 * (r["support"] or 0) / r["gt_ml"] for k, r in R[arm][g].items() if k[0] in scenes])), 2) for g in ("B", "NP")}
out["support_component_median_pct"] = sup

# budget medians (hidden, far, hidden+far, hidden_model, signed) per arm x rung for the claims about the frac and the cavity
bud = {}
for arm in ARMS:
    for g in C.RUNGS:
        rows = [r for k, r in R[arm][g].items() if k[0] in scenes]
        bud[f"{arm}/{g}"] = {"n": len(rows), "ape": round(float(np.median([C.ape(r) for r in rows])), 1), "signed": round(float(np.median([C.signed(r) for r in rows])), 1),
                             "hidden_far": round(float(np.median([C.mech(r) for r in rows])), 1),
                             "hidden_model": round(float(np.median([100 * (r["hidden_model"] or 0) / r["gt_ml"] for r in rows])), 1)}
out["budget_medians"] = bud

# 2. strata: convex / concave and the 10 heaviest far items
B0, NP0 = R["T0"]["B"], R["T0"]["NP"]
keys0 = {k for k in B0 if k[0] in scenes} | {k for k in NP0 if k[0] in scenes}
ref = {k: (B0.get(k) or NP0.get(k)) for k in keys0}
cm = float(np.median([r["convexity"] for r in ref.values()]))
conc = {k for k, r in ref.items() if r["convexity"] < cm}
conv = {k for k, r in ref.items() if r["convexity"] >= cm}
far10 = {k for _, k in sorted(((r["far"] or 0.0, k) for k, r in B0.items() if k[0] in scenes), reverse=True)[:10]}
out["convexity_cut"] = cm
strata = {}
for arm in ("T2", "T6s", "T6"):
    for nm, sel in (("concave", conc), ("convex", conv), ("far10", far10)):
        for g, fn, lab in (("B", C.ape, "ape@B"), ("NP", C.ape, "ape@NP"), ("NP", C.mech, "mech@NP")):
            ks = [k for k in C.matched(R, arm, g, "T0", scenes) if k in sel]
            p = C.paired(R, arm, g, "T0", scenes, fn, keys=ks)
            sj = S["paired"][arm]["strata"]
            sjkey = {"concave": [x for x in sj if x.startswith("concave")][0], "convex": [x for x in sj if x.startswith("convex")][0], "far10": [x for x in sj if x.startswith("10 heaviest")][0]}[nm]
            cmp_triplet(f"{arm}/{nm}/{lab}", p["delta"], sj[sjkey][lab]["delta"])
            strata.setdefault(arm, {}).setdefault(nm, {})[lab] = {"n": p["n"], "n_scenes": p["n_scenes"], "delta": C.r1(p["delta"])}
out["strata"] = strata

# interaction concave - convex of the paired change at NP and at B (scene-clustered, both strata resampled jointly)
inter = {}
for arm in ("T2", "T6s", "T6"):
    for g in ("B", "NP"):
        ks = C.matched(R, arm, g, "T0", scenes)
        a = np.array([C.ape(R[arm][g][k]) for k in ks])
        b = np.array([C.ape(R["T0"][g][k]) for k in ks])
        isc = np.array([k in conc for k in ks])
        sc = np.array([k[0] for k in ks])
        grp = []
        for s in sorted(set(sc)):
            m = sc == s
            grp.append((a[m & isc], b[m & isc], a[m & ~isc], b[m & ~isc]))

        def st(x):
            return (np.median(x[0]) - np.median(x[1])) - (np.median(x[2]) - np.median(x[3]))
        inter[f"{arm}/{g}"] = C.r1(C.boot(grp, st))
out["interaction_concave_minus_convex_delta_ape"] = inter

# 3. contrasts
con = {}
for a_, b_ in (("T6", "T2"), ("T6s", "T6")):
    for g in C.RUNGS:
        p = C.paired(R, a_, g, b_, scenes, C.ape)
        ps = C.paired(R, a_, g, b_, scenes, C.signed)
        sj = S["contrasts"][f"{a_}_vs_{b_}"]
        con[f"{a_}_vs_{b_}/{g}"] = {"n": p["n"], "delta_ape": C.r1(p["delta"]), "delta_signed": C.r1(ps["delta"])}
    pm = C.paired(R, a_, "NP", b_, scenes, C.mech)
    con[f"{a_}_vs_{b_}/NP"]["delta_hidden_far"] = C.r1(pm["delta"])
out["contrasts"] = con
# direct comparison with summary.json contrasts block
cj = S["contrasts"]
out["contrasts_summary_json_keys"] = {k: list(v.keys()) for k, v in cj.items()}

# 4. path flips at rung B (carve <-> plane) against T0 and B - P gap
pf = {}
for arm in ("T2", "T6s", "T6"):
    ks = C.matched(R, arm, "B", "T0", scenes)
    ch = [(R["T0"]["B"][k]["path"], R[arm]["B"][k]["path"]) for k in ks if R["T0"]["B"][k]["path"] != R[arm]["B"][k]["path"]]
    pf[arm] = {"n": len(ks), "changed": len(ch), "carve_to_plane": sum(1 for a_, b_ in ch if a_ == "carve" and b_ == "plane"),
               "plane_to_carve": sum(1 for a_, b_ in ch if a_ == "plane" and b_ == "carve"),
               "path_counts_arm_B": {p: sum(1 for k in ks if R[arm]["B"][k]["path"] == p) for p in ("carve", "plane")},
               "path_counts_T0_B": {p: sum(1 for k in ks if R["T0"]["B"][k]["path"] == p) for p in ("carve", "plane")}}
out["path_flips_B"] = pf
out["B_minus_P_median_ape"] = {arm: round(bud[f"{arm}/B"]["ape"] - bud[f"{arm}/P"]["ape"], 1) for arm in ARMS}

# 5. frac study replicated (pooled out-of-fold; declared grid 0..2)
fr = {}
halves = {s: C.half_of(s) for s in scenes}
for g in C.RUNGS:
    for arm in ARMS:
        ks = sorted(k for k in R[arm][g] if k[0] in scenes)
        rows = {k: R[arm][g][k] for k in ks}
        kfit = {h: C.fit_k([rows[k] for k in ks if halves[k[0]] == h]) for h in ("A", "B")}
        koof = {k: kfit["B" if halves[k[0]] == "A" else "A"] for k in ks}

        def stat(kf):
            e = np.array([100 * abs(C.v_err(rows[k], kf(k))) / rows[k]["gt_ml"] for k in ks])
            s_ = np.array([100 * C.v_err(rows[k], kf(k)) / rows[k]["gt_ml"] for k in ks])
            grp = C.groups_by_scene(ks, e, s_)
            return {"ape": C.r1(C.boot(grp, C.med_one)), "signed": round(float(np.median(s_)), 1)}
        a_ = stat(lambda k: 1.0)
        b_ = stat(lambda k: 0.0)
        c_ = stat(lambda k: koof[k])
        sj = S["frac"][g][arm]
        sjp = sj["pooled out-of-fold"]
        ok = (abs(kfit["A"] - sj["k_fit_on_A"]) < 1e-9 and abs(kfit["B"] - sj["k_fit_on_B"]) < 1e-9
              and abs(a_["ape"][0] - sjp["a_stock"]["ape"][0]) < 0.06 and abs(b_["ape"][0] - sjp["b_off"]["ape"][0]) < 0.06 and abs(c_["ape"][0] - sjp["c_fitted"]["ape"][0]) < 0.06)
        fr[f"{arm}/{g}"] = {"k_fit_A": kfit["A"], "k_fit_B": kfit["B"], "stock": a_, "off": b_, "fitted_oof": c_, "n": len(ks), "matches_summary_json": bool(ok),
                            "k_summary_json": [sj["k_fit_on_A"], sj["k_fit_on_B"]]}
out["frac_pooled_oof"] = fr

# 6. decision rule re-implemented
dec = {}
for arm in ("T2", "T6s", "T6"):
    v = {}
    for g in C.RUNGS:
        d = t11[f"{arm}/{g}"]["delta_ape"]
        v[g] = "-" if d[2] < 0 else ("+" if d[1] > 0 else "0")
    n_imp = sum(x == "-" for x in v.values())
    n_bad = sum(x == "+" for x in v.values())
    dB = t11[f"{arm}/B"]["delta_ape"]
    mech_ok = mech[arm]["delta"][2] < 0
    bias_move = abs(t11[f"{arm}/B"]["signed_arm"][0]) - abs(t11[f"{arm}/B"]["signed_T0"][0])
    dec[arm] = {"rung_verdicts": v, "two_of_three": bool(n_imp >= 2 and n_bad == 0), "delta_B": dB, "mechanism_ci_below_0": bool(mech_ok), "bias_move_pts": round(bias_move, 1),
                "ADOPT_all_conditions": bool(n_imp >= 2 and n_bad == 0 and dB[0] <= -2.0 and mech_ok and bias_move <= 3.0),
                "NULL_condition": bool(n_imp == 0 or abs(dB[0]) < 1.0), "summary_json_label": S["decision"][arm]["label"]}
out["decision_rule"] = dec

out["comparison_with_summary_json"] = {"n_compared_triplets": len(cmp), "max_abs_diff": max(d for _, d in cmp),
                                       "worst": sorted(cmp, key=lambda t: -t[1])[:6],
                                       "n_over_rounding_0.06": sum(1 for _, d in cmp if d > 0.06),
                                       "over_rounding_0.06": [(n, round(d, 3)) for n, d in cmp if d > 0.06],
                                       "n_headline_triplets_over_0.06": sum(1 for n, d in cmp if d > 0.06 and "/far10/" not in n and "/concave/" not in n and "/convex/" not in n)}
json.dump(out, open(C.OUTDIR / "01_main.json", "w"), indent=1)

print("scenes", out["scenes"], "kinds", out["kinds"], "rows", out["rows"], "ape/signed column diffs", d_ape, d_sig)
print("compared", len(cmp), "max abs diff vs summary.json", out["comparison_with_summary_json"]["max_abs_diff"], out["comparison_with_summary_json"]["worst"][:3])
for k, v in t11.items():
    print(k, v)
print("mech", json.dumps(mech))
print("sup", sup)
print("decision", json.dumps(dec))
print("frac match all:", all(v["matches_summary_json"] for v in fr.values()))
print("interaction", inter)
print("path flips", json.dumps(pf))
