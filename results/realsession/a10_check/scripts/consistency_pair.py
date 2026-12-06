"""MAIN/realsession A10 check, step 4 pre-condition: do a per_item_all.csv (written by the driver) and a three_volumes.csv come from the same runs?

usage: python consistency_pair.py THREE_VOLUMES.csv PER_ITEM_ALL.csv OUT.txt

Compares, without any code of the tool: the set of (order, scan, arm) cells, the set of (order, scan, arm, item id) items, the names and the gate volume
(three_volumes `stock_ml` against per_item `volume_ml`) of every item that the three-volume rows name as `pred_item_id`.
The pairing rule of MAIN: arm of the scan mode = FROZEN1 (guided) / SEG (free) (eval.realsession_threevol.ARM_OF_MODE), pipeline family `frozen`.
"""
import csv
import sys

ARM_OF_MODE = {"guided": "FROZEN1", "free": "SEG"}
tv_path, pi_path, out_path = sys.argv[1:4]


def rd(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


tv, pi = rd(tv_path), rd(pi_path)
L = []
P = L.append
P(f"three_volumes: {tv_path}  rows {len(tv)}")
P(f"per_item_all : {pi_path}  rows {len(pi)}")
fz = [r for r in pi if r["pipeline"] == "frozen"]
P(f"per_item_all rows with pipeline == frozen: {len(fz)} (other pipeline values: {sorted({r['pipeline'] for r in pi} - {'frozen'})})")
P(f"values: order {sorted({r['order'] for r in pi})}; arm {sorted({r['arm'] for r in pi})}; mode {sorted({r['mode'] for r in pi})}")
P(f"three_volumes values: order {sorted({r['order'] for r in tv})}; mode {sorted({r['mode'] for r in tv})}; status {sorted({r['status'] for r in tv})}; identity_ok {sorted({r['identity_ok'] for r in tv})}; scan_valid {sorted({r['scan_valid'] for r in tv})}; valid_volume {sorted({r['valid_volume'] for r in tv})}; gate_estimator {sorted({r['gate_estimator'] for r in tv})}")

cells_tv = {(r["order"], r["scan_folder"], ARM_OF_MODE[r["mode"]]) for r in tv}
cells_pi = {(r["order"], r["scan_folder"], r["arm"]) for r in fz}
P(f"cells (order, scan, arm) in three_volumes: {len(cells_tv)}; in per_item (frozen): {len(cells_pi)}; equal: {cells_tv == cells_pi}")
if cells_tv != cells_pi:
    P(f"  only in three_volumes: {sorted(cells_tv - cells_pi)}")
    P(f"  only in per_item     : {sorted(cells_pi - cells_tv)}")

items_pi = {(r["order"], r["scan_folder"], r["arm"], r["item_id"]): r for r in fz}
items_tv = {(r["order"], r["scan_folder"], ARM_OF_MODE[r["mode"]], r["pred_item_id"]): r for r in tv if r["pred_item_id"] != ""}
P(f"items (order, scan, arm, pipeline item id): in per_item (frozen) {len(items_pi)}; named as pred_item_id in three_volumes {len(items_tv)}; equal sets: {set(items_pi) == set(items_tv)}")
bad = 0
P("")
P("| order | scan | mode | sheet item | pred_item_id | pred_name (tv) | name (per_item) | stock_ml (tv) | volume_ml (per_item) | rel diff | name equal | per_item mass_g | per_item kcal |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for k, r in sorted(items_tv.items()):
    p = items_pi.get(k)
    if p is None:
        P(f"| {k[0]} | {k[1]} | {r['mode']} | {r['item_id']} | {r['pred_item_id']} | {r['pred_name']} | NOT FOUND in per_item | | | | | | |")
        bad += 1
        continue
    a, b = float(r["stock_ml"]), float(p["volume_ml"])
    rel = abs(a - b) / max(abs(a), 1e-12)
    ne = r["pred_name"] == p["name"]
    bad += int((not ne) or rel > 1e-9)
    P(f"| {k[0]} | {k[1]} | {r['mode']} | {r['item_id']} | {r['pred_item_id']} | {r['pred_name']} | {p['name']} | {a:.6f} | {b:.6f} | {rel:.2e} | {ne} | {float(p['mass_g']):.4f} | {float(p['kcal']):.4f} |")
P("")
P(f"RESULT: {'the two files come from the same runs (cells, items, names and gate volumes agree on every row)' if bad == 0 and cells_tv == cells_pi and set(items_pi) == set(items_tv) else 'MISMATCH: ' + str(bad) + ' row(s), see above'}")
open(out_path, "w").write("\n".join(L) + "\n")
print("\n".join(L))
