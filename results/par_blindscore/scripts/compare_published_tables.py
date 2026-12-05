"""Compare the published sensitivity tables of the sealed run (S1 / S2 sensor variants: variants.json; S9 selection check: s9.json)
with the records of the frozen blind run (blind.json of the main root scored with --variant-rows and --s9-rows).
Every leaf of each published JSON is compared or listed; the leaf coverage (official leaves - compared - listed) must be 0.
EXACT means |difference| <= 1e-9 max(1, |official|); the bound of the bootstrap noise (mc_spread.json) covers the main root only,
so a bootstrap value that differs is DIFFERENT here (no MC class).
usage (from the work directory): python results/par_blindscore/scripts/compare_published_tables.py --blind <blind.json> \
    --variants <variants.json> --s9 <s9.json> --out <compare_published_tables.md>
"""
import argparse
import json


def fmt(v):
    return f"{v:.12g}" if isinstance(v, float) else str(v)


ap = argparse.ArgumentParser()
ap.add_argument("--blind", required=True)
ap.add_argument("--variants", required=True)
ap.add_argument("--s9", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()
blind = json.load(open(a.blind))
recs = {}
for r in blind["records"]:
    recs.setdefault((r["arm_or_contrast"], r["subset"], r["statistic"]), []).append(r)
rows, listed = [], []


def get(arm, subset, stat):
    c = recs.get((arm, subset, stat), [])
    return c[0] if len(c) == 1 else None


def add(label, official, rec, field):
    if rec is None or rec.get(field) is None:
        listed.append((label, official, "no blind record"))
        return
    b = rec[field]
    d = abs(float(official) - float(b))
    rows.append((label, official, b, d, "EXACT" if d <= 1e-9 * max(1.0, abs(float(official))) else "DIFFERENT"))


def ci3(label, o3, rec):
    add(label + " point", o3[0], rec, "value")
    add(label + " lo", o3[1], rec, "ci_low")
    add(label + " hi", o3[2], rec, "ci_high")


def leaves(x):
    if isinstance(x, dict):
        return sum(leaves(v) for v in x.values())
    if isinstance(x, list):
        return len(x)
    return 1


var = json.load(open(a.variants))
for root, sec in (("v3b_nom", "S1"), ("v3b_high", "S2")):
    node = var[root]
    for basis, arm_tag, subset in (("variant", root, f"{sec}_{root}_scenes_with_both_arms"),
                                   ("iphone_v2_same_scenes", "iphone_v2", f"{sec}_iphone_v2_numbers_of_the_same_scenes")):
        n = node[basis]
        lab = f"{sec} {root} {basis}"
        base = get(f"BASE [{arm_tag}]", subset, "vol_ape_median")
        fro = get(f"FROZEN1 [{arm_tag}]", subset, "vol_ape_median")
        con = get(f"C1: FROZEN1 - BASE [{arm_tag}]", subset, "vol_ape_median_delta")
        add(lab + " n_items", n["n_items"], base, "n_items")
        ci3(lab + " BASE median_ape", n["BASE_median_ape"], base)
        ci3(lab + " FROZEN1 median_ape", n["FROZEN1_median_ape"], fro)
        p = n["paired"]
        add(lab + " paired point", p["point"], con, "value")
        add(lab + " paired lo", p["lo"], con, "ci_low")
        add(lab + " paired hi", p["hi"], con, "ci_high")
        add(lab + " paired p", p["p"], con, "p_boot")
        add(lab + " paired n", p["n"], con, "n_items")
        add(lab + " paired n_scenes", p["n_scenes"], con, "n_scenes")
    add(f"{sec} {root} n_scenes", node["n_scenes"], get(f"BASE [{root}]", f"{sec}_{root}_scenes_with_both_arms", "vol_ape_median"), "n_scenes")
n_var = leaves(var)

s9 = json.load(open(a.s9))
for key, subset in (("included", "included_scenes"), ("excluded_t2_failed", "S9_excluded_scenes")):
    rec = get("BASE", subset, "vol_ape_median")
    add(f"S9 {key} n_items", s9[key]["n_items"], rec, "n_items")
    add(f"S9 {key} n_scenes", s9[key]["n_scenes"], rec, "n_scenes")
    ci3(f"S9 {key} median_ape", s9[key]["median_ape"], rec)
d = s9["difference_excluded_minus_included"]
rec = get("S9 - included: BASE", "S9_excluded_vs_included", "vol_ape_median_delta")
add("S9 difference point", d["point"], rec, "value")
add("S9 difference lo", d["lo"], rec, "ci_low")
add("S9 difference hi", d["hi"], rec, "ci_high")
n_s9 = leaves(s9)

cnt = {}
for r in rows:
    cnt[r[4]] = cnt.get(r[4], 0) + 1
L = ["# compare: published sensitivity tables (S1 / S2: variants.json, S9: s9.json) against the frozen blind run", "",
     f"Blind: `{a.blind}`. **Counts: EXACT {cnt.get('EXACT', 0)}, DIFFERENT {cnt.get('DIFFERENT', 0)}** over {len(rows)} compared numbers.", "",
     f"Coverage: variants.json has {n_var} leaves and s9.json {n_s9}; {len(rows)} compared, {len(listed)} listed as not computed; "
     f"{n_var + n_s9} - {len(rows)} - {len(listed)} = {n_var + n_s9 - len(rows) - len(listed)} (0: no leaf dropped silently).", "",
     "| quantity | official | blind | abs diff | verdict |", "|---|---|---|---|---|"]
for lab, o, b, dd, v in rows:
    L.append(f"| {lab} | {fmt(o)} | {fmt(b)} | {dd:.3g} | {v} |")
if listed:
    L += ["", "Listed (not compared):", ""] + [f"* {lab}: {fmt(o)} ({why})" for lab, o, why in listed]
with open(a.out, "w") as fh:
    fh.write("\n".join(L) + "\n")
print(f"compare_published_tables: {cnt} rows {len(rows)} listed {len(listed)} leaves {n_var + n_s9} gap {n_var + n_s9 - len(rows) - len(listed)}")
for lab, o, b, dd, v in rows:
    if v == "DIFFERENT":
        print("  DIFFERENT:", lab, o, b, dd)
