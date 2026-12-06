"""MAIN/realsession A10 check: files that MAIN's CURRENT driver code writes in one score step (`eval.realsession_driver score --rehearsal`, as run_session.sh step 9 calls it)
against the committed / earlier examples.

usage: python compare_fresh_driver_files.py WORKDIR MAIN_WORKTREE OUT.txt
"""
import csv
import hashlib
import sys

W, M, OUT = sys.argv[1:4]
OLD_PI = "/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv"
L = []
P = L.append


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def rd(p):
    return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig")))


P("== sess_sample2: the sample2 sheets, scored by the current driver code (scratch, --rehearsal)")
for a, b, what in ((f"{W}/sess_sample2/out/results/per_item_all.csv", OLD_PI, "per_item_all.csv (current code) vs the one written on 2026-12-04"),
                   (f"{W}/sess_sample2/out/results/three_volumes.csv", f"{M}/results/realsession/a8_rehearsal/three_volumes.csv", "three_volumes.csv (current code) vs results/realsession/a8_rehearsal")):
    P(f"  {what}: {'BYTE-IDENTICAL' if sha(a) == sha(b) else 'DIFFERENT'}  ({sha(a)[:16]} / {sha(b)[:16]})")

P("== sess_a9: the A9-rehearsal sheets (towel scan = plate P02), current driver code")
a = rd(f"{W}/sess_a9/out/results/per_item_all.csv")
b = rd(OLD_PI)
key = ["scan_folder", "pipeline", "arm", "order", "rank_by_volume", "item_id", "name", "name_source", "kind", "volume_ml", "mass_g", "kcal", "nutrition_kind"]
P(f"  per_item_all.csv: {len(a)} rows; equal to the 2026-12-04 file on every column but plate_id: {[{k: r[k] for k in key} for r in a] == [{k: r[k] for k in key} for r in b]}")
P(f"  plate_id by scan: {sorted({(r['scan_folder'][-11:], r['plate_id']) for r in a})}")
t = rd(f"{W}/sess_a9/out/results/three_volumes.csv")
P(f"  three_volumes.csv: {len(t)} rows")
for r in t:
    P(f"    {r['order']:11s} {r['scan_folder'][-11:]} plate {r['plate_id']} {r['mode']:6s} sheet item {r['item_id']} -> pipeline item {r['pred_item_id']} {r['pred_name']:13s} status {r['status']} identity_ok {r['identity_ok']} gate {r['gate_estimator']} e3_ml {float(r['e3_ml']):.3f}")
sup = rd(f"{M}/results/realsession/a9_rehearsal/support_items.csv")
tk = {(r["order"], r["scan_folder"], r["item_id"]) for r in t}
sk = {(r["order"], r["scan_folder"], r["item_id"]) for r in sup}
P(f"  keys (order, scan_folder, item_id): three_volumes {len(tk)}, A9 support_items {len(sk)}; support keys found in three_volumes: {len(sk & tk)} of {len(sk)}; masks-first rows of three_volumes found in support: {len({k for k in tk if k[0] == 'masks-first'} & sk)} of {len([k for k in tk if k[0] == 'masks-first'])}")
tk8 = {(r["order"], r["scan_folder"], r["item_id"]) for r in rd(f"{M}/results/realsession/a8_rehearsal/three_volumes.csv")}
P(f"  for comparison, the committed a8_rehearsal/three_volumes.csv: support keys found in it: {len(sk & tk8)} of {len(sk)} (the A9 rehearsal sheet puts the towel scan on plate P02, the a8 / sample2 sheet on P01)")
open(OUT, "w").write("\n".join(L) + "\n")
print("\n".join(L))
