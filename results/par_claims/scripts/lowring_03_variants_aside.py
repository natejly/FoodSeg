"""PAR/claims lowring audit, script 03: recompute the exploratory-variant table (docs/LOW_RING.md 1.7, plates, results/lowring/dev_variants/items.csv)
and the all-dish aside table (1.8, results/lowring/aside_all_dishes/items.csv) from row-level data with the independent bootstrap of lowring_common.py.
Also reports the plate-only and bowl-only split of the aside rows (the plate-only rows must equal results/lowring/dev) and the rung-B effect of the
variants (which the doc's table 1.7 does not tabulate).

Writes results/par_claims/lowring_recompute/03_variants_aside.json.
"""
import json

import numpy as np

import lowring_common as C

out = {"script": "results/par_claims/scripts/lowring_03_variants_aside.py"}

# ---------------------------------------------------------------- 1.7 variants (plates)
V = C.load("dev_variants")
arms_v = sorted(V)
out["variant_arms"] = arms_v
scenes = C.complete_scenes(V, ["T0", "T2", "T6s", "T6", "T0_so", "T2_so", "T6s_so", "T6_so", "T6s_v2", "T6_v2"])
out["variant_scenes"] = len(scenes)
out["variant_kinds"] = sorted({r["kind"] for a in V for g in V[a] for r in V[a][g].values()})

DOC17 = {  # arm: (B ape, B signed, P ape, P signed, NP ape, NP signed, hidden+far NP, dP vs T0 [ci], dvsship P [ci], dvsship NP [ci])  as printed in docs/LOW_RING.md 1.7
    "T0_so": (12.7, 9.0, 10.5, 10.1, 6.5, 4.3, 13.0, (0.2, -2.8, 1.8), (0.2, -2.8, 1.8), (0.9, -2.3, 2.5)),
    "T2_so": (9.5, 4.0, 7.7, 5.6, 5.0, 0.4, 6.4, (-2.6, -6.7, -0.9), (0.0, -2.3, 1.3), (0.6, -0.8, 1.8)),
    "T6s_so": (14.8, -11.7, 6.4, 2.4, 4.4, -0.6, 5.8, (-3.9, -7.8, -0.8), (-0.8, -2.5, 1.2), (0.1, -1.6, 1.6)),
    "T6_so": (19.5, -18.2, 7.2, 2.8, 4.5, -0.3, 6.0, (-3.0, -7.3, -0.5), (-0.1, -1.6, 1.6), (0.3, -1.1, 2.0)),
    "T6s_v2": (19.6, -12.2, 7.6, 1.4, 5.5, -4.2, 3.0, (-2.7, -7.4, 0.1), (0.3, -0.3, 1.8), (1.2, 0.1, 1.8)),
    "T6_v2": (24.4, -13.1, 8.9, 3.1, 5.8, -4.1, 2.9, (-1.4, -5.8, 1.5), (1.5, 0.5, 3.5), (1.6, 0.5, 2.4)),
}
SHIPPED = {"T0_so": "T0", "T2_so": "T2", "T6s_so": "T6s", "T6_so": "T6", "T6s_v2": "T6s", "T6_v2": "T6"}


def med(R, arm, g, fn, ks):
    return float(np.median([fn(R[arm][g][k]) for k in ks]))


var = {}
mism = []
for arm, d in DOC17.items():
    row = {}
    for gi, g in enumerate(C.RUNGS):
        ks = [k for k in V[arm][g] if k[0] in scenes]
        row[g] = {"n": len(ks), "ape": round(med(V, arm, g, C.ape, ks), 1), "signed": round(med(V, arm, g, C.signed, ks), 1)}
        if (row[g]["ape"], row[g]["signed"]) != (d[2 * gi], d[2 * gi + 1]):
            mism.append((arm, g, (row[g]["ape"], row[g]["signed"]), (d[2 * gi], d[2 * gi + 1])))
    ksNP = [k for k in V[arm]["NP"] if k[0] in scenes]
    row["hidden_far_NP"] = round(med(V, arm, "NP", C.mech, ksNP), 1)
    if row["hidden_far_NP"] != d[6]:
        mism.append((arm, "hf", row["hidden_far_NP"], d[6]))
    p0 = C.paired(V, arm, "P", "T0", scenes, C.ape)
    row["delta_vs_T0_P"] = C.r1(p0["delta"])
    if tuple(row["delta_vs_T0_P"]) != d[7]:
        mism.append((arm, "dP", row["delta_vs_T0_P"], d[7]))
    sh = SHIPPED[arm]
    for g, idx in (("P", 8), ("NP", 9)):
        ps = C.paired(V, arm, g, sh, scenes, C.ape)
        row[f"delta_vs_shipped_{g}"] = C.r1(ps["delta"])
        if tuple(row[f"delta_vs_shipped_{g}"]) != d[idx]:
            mism.append((arm, f"vs{sh}{g}", row[f"delta_vs_shipped_{g}"], d[idx]))
    # not tabulated in the doc: rung B change against the shipped setting, signed bias change and hidden+far change at NP
    psB = C.paired(V, arm, "B", sh, scenes, C.ape)
    row["delta_vs_shipped_B"] = C.r1(psB["delta"])
    row["delta_signed_vs_shipped_NP"] = C.r1(C.paired(V, arm, "NP", sh, scenes, C.signed)["delta"])
    row["delta_signed_vs_shipped_B"] = C.r1(C.paired(V, arm, "B", sh, scenes, C.signed)["delta"])
    row["delta_hidden_far_vs_shipped_NP"] = C.r1(C.paired(V, arm, "NP", sh, scenes, C.mech)["delta"])
    var[arm] = row
out["table_1_7"] = var
out["table_1_7_mismatches_vs_doc"] = mism

# ---------------------------------------------------------------- 1.8 all dishes
A = C.load("aside_all_dishes")
armsA = ("T0", "T2", "T6s", "T6")
scA = C.complete_scenes(A, armsA)
out["aside_scenes"] = len(scA)
kinds = {}
for a in armsA:
    for g in C.RUNGS:
        for k, r in A[a][g].items():
            kinds[r["kind"]] = kinds.get(r["kind"], 0) + 1
out["aside_row_kinds"] = kinds
DOC18 = {  # arm: {rung: (ape arm, ape T0, delta, lo, hi, signed arm)} and hidden+far NP (arm, T0, delta, lo, hi)
    "T2": {"B": (14.5, 16.6, -2.1, -7.4, 5.6, 5.8), "P": (11.5, 10.9, 0.6, -4.7, 5.3, 9.7), "NP": (6.3, 7.1, -0.8, -3.4, 1.1, -1.7), "hf": (5.0, 10.3, -5.3, -6.5, -2.2)},
    "T6s": {"B": (25.3, 16.3, 8.9, -1.1, 18.3, -7.3), "P": (11.4, 10.9, 0.4, -5.4, 4.9, 8.5), "NP": (6.3, 7.1, -0.8, -3.7, 1.6, -1.6), "hf": (5.7, 10.3, -4.6, -6.2, -1.6)},
    "T6": {"B": (24.7, 16.5, 8.2, -2.3, 18.5, -8.3), "P": (10.6, 10.9, -0.3, -6.6, 3.2, 7.2), "NP": (6.1, 7.1, -1.0, -4.1, 1.3, -0.8), "hf": (6.1, 10.3, -4.2, -5.9, -1.2)},
}
asd = {}
mismA = []
for arm in ("T2", "T6s", "T6"):
    asd[arm] = {}
    for g in C.RUNGS:
        pa = C.paired(A, arm, g, "T0", scA, C.ape)
        ps = C.paired(A, arm, g, "T0", scA, C.signed)
        mine = (round(pa["arm"][0], 1), round(pa["base"][0], 1), round(pa["delta"][0], 1), round(pa["delta"][1], 1), round(pa["delta"][2], 1), round(ps["arm"][0], 1))
        asd[arm][g] = {"n": pa["n"], "ape_arm": mine[0], "ape_T0": mine[1], "delta": [mine[2], mine[3], mine[4]], "signed_arm": mine[5]}
        if mine != DOC18[arm][g]:
            mismA.append((arm, g, mine, DOC18[arm][g]))
    pm = C.paired(A, arm, "NP", "T0", scA, C.mech)
    mine = (round(pm["arm"][0], 1), round(pm["base"][0], 1), round(pm["delta"][0], 1), round(pm["delta"][1], 1), round(pm["delta"][2], 1))
    asd[arm]["hf"] = list(mine)
    if mine != DOC18[arm]["hf"]:
        mismA.append((arm, "hf", mine, DOC18[arm]["hf"]))
out["table_1_8_all_dishes"] = asd
out["table_1_8_mismatches_vs_doc"] = mismA

# plate-only and bowl-only split of the aside rows, and equality of the plate-only rows with the dev rows (same totals)
D = C.load("dev")
eq = 0
neq = 0
maxd = 0.0
for a in armsA:
    for g in C.RUNGS:
        for k, r in D[a][g].items():
            r2 = A[a][g].get(k)
            if r2 is None:
                neq += 1
                continue
            maxd = max(maxd, abs(r["total_ml"] - r2["total_ml"]))
            eq += 1
out["dev_rows_found_in_aside"] = eq
out["dev_rows_missing_in_aside"] = neq
out["max_abs_total_ml_diff_dev_vs_aside_plate_rows"] = maxd
split = {}
for kind in ("plate", "bowl"):
    split[kind] = {}
    for arm in ("T2", "T6s", "T6"):
        split[kind][arm] = {}
        for g in C.RUNGS:
            ks = [k for k in C.matched(A, arm, g, "T0", scA) if A[arm][g][k]["kind"] == kind]
            p = C.paired(A, arm, g, "T0", scA, C.ape, keys=ks)
            split[kind][arm][g] = {"n": p["n"], "ape_arm": round(p["arm"][0], 1), "ape_T0": round(p["base"][0], 1), "delta": C.r1(p["delta"])}
        ks = [k for k in C.matched(A, arm, "NP", "T0", scA) if A[arm]["NP"][k]["kind"] == kind]
        pm = C.paired(A, arm, "NP", "T0", scA, C.mech, keys=ks)
        split[kind][arm]["hf_NP"] = {"n": pm["n"], "arm": round(pm["arm"][0], 1), "T0": round(pm["base"][0], 1), "delta": C.r1(pm["delta"])}
out["aside_split_by_kind"] = split

# decision rule label on the all-dish set (the pre-declared 40-scene primary set), same logic as docs/LOW_RING.md 0.9
lab = {}
for arm in ("T2", "T6s", "T6"):
    v = {}
    for g in C.RUNGS:
        d = asd[arm][g]["delta"]
        v[g] = "-" if d[2] < 0 else ("+" if d[1] > 0 else "0")
    n_imp = sum(x == "-" for x in v.values())
    dB = asd[arm]["B"]["delta"]
    n_bad = sum(x == "+" for x in v.values())
    psB = C.paired(A, arm, "B", "T0", scA, C.signed)
    bias_move = abs(psB["arm"][0]) - abs(psB["base"][0])
    ds = psB["delta"]
    bias_worse = bool(bias_move > 3.0 and (ds[1] > 0 or ds[2] < 0))
    harmful = bool(dB[1] > 0 or n_bad >= 2 or bias_worse)
    null_c = bool(n_imp == 0 or abs(dB[0]) < 1.0)
    lab[arm] = {"rung_verdicts": v, "n_improving_rungs": n_imp, "delta_B": dB, "null_condition_(no rung CI below 0 or |dB|<1)": null_c,
                "bias_move_pts": round(bias_move, 1), "signed_delta_B": C.r1(ds), "harmful": harmful,
                "label_by_the_code_logic": "HARMFUL" if harmful else ("NULL" if null_c else "INCONCLUSIVE")}
out["all_dish_decision_logic"] = lab
json.dump(out, open(C.OUTDIR / "03_variants_aside.json", "w"), indent=1)

print("variant scenes", out["variant_scenes"], "kinds", out["variant_kinds"], "arms", arms_v)
print("1.7 mismatches vs doc:", mism)
for a, r in var.items():
    print(a, {k: v for k, v in r.items() if k.startswith("delta") or k == "hidden_far_NP"})
print("1.8 mismatches vs doc:", mismA)
print("aside kinds", kinds, "scenes", out["aside_scenes"], "dev rows in aside", eq, "missing", neq, "maxdiff", maxd)
print(json.dumps(lab))
for kind in ("plate", "bowl"):
    for arm in ("T2",):
        print(kind, arm, json.dumps(split[kind][arm]))
