#!/usr/bin/env python3
"""K5: counts of the held-out scoring, from the runner's own files (standard library only).

run:  run_py.sh scripti results/par_kcal/k5/k5_counts.py > results/par_kcal/k5/counts.txt

Reads results/par_kcal/heldout/{h1_objects,h3_items,h3_paired,h4_coverage}.csv, run.json, h2_summary.json and the frozen files
results/par_kcal/frozen/{heldout_ids.json,vol_logerr_dev.csv}; writes nothing but its printout.  The numbers of section 5.1 and of the
reading in 5.4 that are counts (objects, families, rows, words, overlap of G2 with the objects that built the pipeline half-width) come from here.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
H = WT / "results/par_kcal/heldout"
FZ = WT / "results/par_kcal/frozen"


def rd(p):
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


obj = rd(H / "h1_objects.csv")
items = rd(H / "h3_items.csv")
paired = rd(H / "h3_paired.csv")
run = json.loads((H / "run.json").read_text())
h2 = json.loads((H / "h2_summary.json").read_text())
ids = json.loads((FZ / "heldout_ids.json").read_text())
vle = rd(FZ / "vol_logerr_dev.csv")

print("# K5 counts (from the runner's files)")
print(f"objects in h1_objects.csv: {len(obj)}; per group: " + ", ".join(f"{g} {n}" for g, n in sorted(Counter(r['group'] for r in obj).items())))
for g in ("G1", "G2", "G3"):
    o = [r for r in obj if r["group"] == g]
    prim = [r for r in o if r["mass_suspect"] == "0"]
    susp = [r for r in o if r["mass_suspect"] != "0"]
    fam_all = {r["family"] for r in o}
    fam_prim = {r["family"] for r in prim}
    print(f"{g}: {len(o)} objects, {len(prim)} primary in {len(fam_prim)} families, {len(susp)} mass_suspect, {len(fam_all)} families in all")
    print(f"   pool_split: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['pool_split'] for r in o).items())))
    print(f"   pool meshes of split train or val: {sum(1 for r in o if r['pool_split'] in ('train', 'val'))}; of split test (held-out meshes): {sum(1 for r in o if r['pool_split'] == 'test')}")
    print(f"   categories (objects / of them mass_suspect): " + ", ".join(
        f"{c} {sum(1 for r in o if r['category'] == c)}/{sum(1 for r in susp if r['category'] == c)}" for c in sorted({r['category'] for r in o})))
    print(f"   kinds of the primary objects: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['kind'] for r in prim).items())))
    print(f"   density_source: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['density_source'] for r in o).items())))
    print(f"   fn_mode: " + ", ".join(f"{k} {v}" for k, v in sorted(Counter(r['fn_mode'] for r in o).items())))
g12 = [r for r in obj if r["group"] in ("G1", "G2")]
prim12 = [r for r in g12 if r["mass_suspect"] == "0"]
print(f"G1 and G2 together: {len(g12)} objects in {len({r['family'] for r in g12})} families; primary {len(prim12)} in {len({r['family'] for r in prim12})} families; "
      f"mass_suspect {len(g12) - len(prim12)}")
print(f"G1 and G2 together, categories shared by both groups: {sorted({r['category'] for r in g12 if r['group'] == 'G1'} & {r['category'] for r in g12 if r['group'] == 'G2'})}")
ids_all = [d["id"] for g in ("G1", "G2", "G3") for d in ids[g]]
print(f"heldout_ids.json: " + ", ".join(f"{g} {len(ids[g])}" for g in ids if isinstance(ids[g], list)) + f"; distinct ids over G1, G2, G3: {len(set(ids_all))}")
print(f"keys of heldout_ids.json: {sorted(ids.keys())}")

print("\n# h3_items.csv (rung B, capture T0)")
print(f"rows: {len(items)}; groups: " + ", ".join(f"{g} {n}" for g, n in sorted(Counter(r['group'] for r in items).items())))
cell = defaultdict(set)
for r in items:
    cell[(r["group"], r["masks"], r["sensor"], r["arm"])].add((r["object"], r["item_id"]))
arms = sorted({r["arm"] for r in items})
print(f"arms: {arms}")
for g in ("G1", "G2", "G3", "OL"):
    for m in ("gt", "sam"):
        for s in ("ip", "v3b"):
            counts = {a: len(cell.get((g, m, s, a), ())) for a in arms}
            if any(counts.values()):
                print(f"   {g} {m} {s}: items per arm {counts}")
blank = Counter()
for r in items:
    if r["vol_ml"] in ("", "nan", "NaN", "None"):
        blank[r["arm"]] += 1
print(f"items with a blank volume per arm: {dict(blank) if blank else 'none'}")
cells = rd(H / "h3_cells.csv")
ck = lambda r: (r["group"], r["line"], r["masks"], r["sensor"], r["quantity"])
c_r0 = {ck(r): r for r in cells if r["arm"] == "R0"}
c_r1 = {ck(r): r for r in cells if r["arm"] == "R1"}
cfields = [c for c in cells[0].keys() if c not in ("arm", "label")]
same = sum(1 for k in c_r0 if k in c_r1 and all(c_r0[k][f] == c_r1[k][f] for f in cfields))
print(f"h3_cells.csv: the R0 cell equals the R1 cell in every field but the arm and its label in {same} of {len(c_r0)} cells")
objs_used = {r["object"] for r in items}
print(f"distinct objects in h3_items.csv: {len(objs_used)} (4 cells each: masks gt and sam, sensors ip and v3b, so {4 * len(objs_used)} rows of the input files are used)")
susp_items = Counter(r["group"] for r in items if r["mass_suspect"] != "0" and r["arm"] == "C1" and r["masks"] == "gt" and r["sensor"] == "ip")
print(f"mass_suspect objects per group among the C1 gt ip items: {dict(susp_items)}")
print(f"items without truth object (run.json): {run['counts']['items_without_truth_object']}; rows used by the scorer = {run['counts']['rows_total']} - {run['counts']['rows_other_rung_capture_masks_sensor']} - {run['counts']['rows_ignored_other_objects']} = "
      f"{run['counts']['rows_total'] - run['counts']['rows_other_rung_capture_masks_sensor'] - run['counts']['rows_ignored_other_objects']}")
ol = [r for r in items if r["group"] == "OL"]
print(f"OL rows: {len(ol)}; objects {sorted({r['object'] for r in ol})}; arms {sorted({r['arm'] for r in ol})}; has mass values: {any(r['mass_g'] not in ('', 'nan') for r in ol)}")

print("\n# h3_paired.csv (the function on C1 minus the function on R0)")
W = ("BETTER", "WORSE", "DISAGREE", "NO RESOLVABLE DIFFERENCE")
print(f"lines of the file: {len(paired)} (lines: {sorted(Counter(r['line'] for r in paired).items())}); words of all lines: " + ", ".join(f"{w} {sum(1 for r in paired if r['word'] == w)}" for w in W))
pp = [r for r in paired if r["line"] == "primary"]
print(f"primary lines (the ones printed in tables.md): {len(pp)}; words: " + ", ".join(f"{w} {sum(1 for r in pp if r['word'] == w)}" for w in W))
for g in ("G1", "G2", "G1+G2"):
    sel = [r for r in pp if r["group"] == g]
    print(f"   {g} primary: {len(sel)} lines; " + ", ".join(f"{w} {sum(1 for r in sel if r['word'] == w)}" for w in W))
    for q in ("mass", "kcal_e0"):
        s2 = [r for r in sel if r["quantity"] == q]
        print(f"      {q}: {len(s2)} lines; diff of medians below 0 (C1 lower) in {sum(1 for r in s2 if float(r['diff_of_medians']) < 0)}; median of diffs below 0 in {sum(1 for r in s2 if float(r['median_of_diffs']) < 0)}")
sel = [r for r in pp if r["group"] in ("G1", "G2", "G1+G2")]
print(f"   all primary lines: diff of medians below 0 in {sum(1 for r in sel if float(r['diff_of_medians']) < 0)} of {len(sel)} lines; median of diffs below 0 in {sum(1 for r in sel if float(r['median_of_diffs']) < 0)} of {len(sel)}")
print(f"   lines whose rule_word differs from word: {sum(1 for r in paired if r['rule_word'] != r['word'])}")
print("   lines read DISAGREE (primary): " + "; ".join(f"{r['group']} {r['masks']} {r['sensor']} {r['quantity']}" for r in pp if r["word"] == "DISAGREE"))

print("\n# H1: where the shipped rule misses at the true volume (primary G1 and G2 objects)")
import math
h_mass = float(next(r for r in rd(H / "h4_coverage.csv") if r["group"] == "G1+G2" and r["line"] == "primary" and r["basis"] == "true volume" and r["quantity"] == "mass")["h"])
print(f"half-width of the mass range of a name priced by the shipped rule: h = {h_mass:.4f}")
out = []
for r in obj:
    if r["group"] in ("G1", "G2") and r["mass_suspect"] == "0":
        ln = math.log(float(r["mass_fn"]) / float(r["mass_g"]))
        if abs(ln) > h_mass:
            out.append((r["category"], r["group"], float(r["mass_signed"])))
print(f"objects whose true mass lies outside the range: {len(out)} of {sum(1 for r in obj if r['group'] in ('G1', 'G2') and r['mass_suspect'] == '0')}")
for c, g, s in sorted(out):
    print(f"   {g} {c}: signed mass error {s:+.1f} %")
print(f"of them the shipped rule is too low (predicted mass below the true mass) for {sum(1 for _, _, s in out if s < 0)} objects and too high for {sum(1 for _, _, s in out if s > 0)} objects; "
      f"categories: too low {sorted({c for c, _, s in out if s < 0})}, too high {sorted({c for c, _, s in out if s > 0})}")
cats = [r for r in rd(H / "h1_categories.csv") if r["group"] in ("G1", "G2") and int(r["n"]) > 0]
print("mass bias of the categories of G1 and G2 (primary objects, percent, sorted from the largest over-estimate of the density; n objects):")
for r in sorted(cats, key=lambda r: -float(r["mass_bias_pct"])):
    print(f"   {r['group']} {r['category']}: mass bias {float(r['mass_bias_pct']):+.1f} (n {r['n']}), kcal/100 g bias E0 {float(r['kcal100_e0_bias_pct']):+.1f}, E1 {float(r['kcal100_e1_bias_pct']):+.1f}")
print("categories with all objects mass_suspect (no primary object): " + ", ".join(f"{r['group']} {r['category']}" for r in rd(H / "h1_categories.csv") if int(r["n"]) == 0))

print("\n# H2")
print(f"h2_row_objects {run['counts']['h2_row_objects']}, h2_scored_objects {run['counts']['h2_scored_objects']}; objects of h2_objects.csv: {len(rd(H / 'h2_objects.csv'))}; scored without a row: {h2['scored_objects_without_a_row']}")

print("\n# overlap of the held-out objects with the objects that built the pipeline half-width (frozen vol_logerr_dev.csv)")
dev_items = {(r["scene"], r["object"], r["item_id"]) for r in vle}
dev_objs = {r["object"] for r in vle}
g2 = {d["id"] for d in ids["G2"]}
g1 = {d["id"] for d in ids["G1"]}
print(f"vol_logerr_dev.csv: {len(vle)} rows, {len(dev_items)} distinct items, {len(dev_objs)} distinct objects, arms {sorted({r['arm'] for r in vle})}")
print(f"G2 objects among them: {len(g2 & dev_objs)} of {len(g2)}; G1 objects among them: {len(g1 & dev_objs)} of {len(g1)}")
prim_g2 = {r["id"] for r in obj if r["group"] == "G2" and r["mass_suspect"] == "0"}
print(f"primary G2 objects {len(prim_g2)}, of them in vol_logerr_dev.csv: {len(prim_g2 & dev_objs)}")
