"""Builds the two synthetic arm files of check C6 from MAIN's committed A9 rehearsal file results/realsession/a9_rehearsal/support_items.csv (4 rows; keys order, scan_folder, item_id).
  armfile_empty_volumes.csv    same keys, the four volume columns e1s_ml..e4s_ml emptied   -> keys are found, no row carries a volume   (the note's second case)
  armfile_no_volume_columns.csv same keys, the four volume columns renamed e1s_vol..e4s_vol  -> no column the tool prices              (the note's third case)
  armfile_no_key.csv           the volumes kept, every scan_folder replaced by a folder name that no scan has -> no key is found      (the note's first case)
Usage: python -I make_synth_armfiles.py SUPPORT_ITEMS.csv OUTDIR"""
import csv, hashlib, os, sys

src, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
with open(src, newline="") as f:
    rd = csv.DictReader(f)
    head, rows = rd.fieldnames, list(rd)
VOL = ["e1s_ml", "e2s_ml", "e3s_ml", "e4s_ml"]
assert all(c in head for c in VOL)
with open(os.path.join(out, "armfile_empty_volumes.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, head, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({**r, **{c: "" for c in VOL}})
ren = {c: c.replace("_ml", "_vol") for c in VOL}
head2 = [ren.get(c, c) for c in head]
with open(os.path.join(out, "armfile_no_volume_columns.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, head2, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({ren.get(k, k): v for k, v in r.items()})
with open(os.path.join(out, "armfile_no_key.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, head, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({**r, "scan_folder": "19990101_000000_scan"})
for n in sorted(os.listdir(out)):
    print(hashlib.sha256(open(os.path.join(out, n), "rb").read()).hexdigest(), n)
