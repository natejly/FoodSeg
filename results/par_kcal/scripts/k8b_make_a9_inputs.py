"""PAR/kcal stage K8b: builds the two files of the A9 rehearsal that MAIN's driver wrote on the A9 rehearsal's own sheets, from files this track may read (standard library only; run with
`run_py.sh scripti results/par_kcal/scripts/k8b_make_a9_inputs.py --out DIR`).

MAIN's step B2/B3 of results/realsession/a10_check/ (branch worktree-state-of-work-and-fixes) ran the session tool on `three_volumes.csv` and `per_item_all.csv` that its score step wrote for
the A9 rehearsal's sheets (results/realsession/a9_rehearsal/session/items.csv: the paper-towel scan 20261017_213105_scan is its OWN plate P02, items P02a and P02b; the plate scan is plate P01).
MAIN's own check (a10_check/fresh_driver_files_check.txt) says what differs from the files of the A8 / A3 rehearsal: in `per_item_all.csv` only `plate_id` (of the towel scan); in
`three_volumes.csv` the plate and item ids of the towel scan (the volumes and everything else come from the same run files).  This script makes the same two edits, byte for byte, on the
files this track may read:
  three_volumes.csv  = results/realsession/a8_rehearsal/three_volumes.csv with, on the rows of the towel scan, plate_id P01 -> P02 and item_id P01a / P01b -> the item of the A9 sheet's
                       plate P02 with the same food_name (P02a kiwi, P02b sweet potato);
  per_item_all.csv   = the driver-written file of 2026-12-04 (the one file MAIN allowed) with plate_id P02 on the rows of the towel scan.
It prints the sha256 of both and compares them with the sha256 that MAIN's committed run.json of step B3 records for ITS inputs (results/realsession/a10_check/step4_B3/run.json): equal
means that these are the same files byte for byte.  Exit status 0 only when both are equal.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

TOWEL = "20261017_213105_scan"
A8_TV = Path("/home/nate/data/foodseg_par/kcal/k8/main/results/realsession/a8_rehearsal/three_volumes.csv")
PER_ITEM = Path("/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv")
A9_SHEET = Path("/home/nate/data/foodseg_par/kcal/k8b/main/a9session/items.csv")
B3_RUN = Path("/home/nate/data/foodseg_par/kcal/k8b/main/step4_B3/run.json")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sheet_p02(path: Path) -> dict:
    lines = [ln for ln in path.read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    return {r["food_name"]: r["item_id"] for r in csv.DictReader(lines) if r["plate_id"] == "P02" and r["kind"] == "food"}


def edit(data: bytes, cols: dict) -> bytes:
    """Line by line: the header gives the column positions; on a row of the towel scan the named columns are replaced (`cols`: name -> function(old value, row dict) -> new value).
    The file has no quoted field (checked), so splitting on commas keeps every other byte."""
    text = data.decode("utf-8")
    assert '"' not in text, "a quoted field: this byte-level edit does not apply"
    lines = text.splitlines(keepends=True)
    head = lines[0].rstrip("\r\n").split(",")
    pos = {c: head.index(c) for c in head}
    out, changed = [lines[0]], 0
    for ln in lines[1:]:
        body = ln.rstrip("\r\n")
        end = ln[len(body):]
        f = body.split(",")
        if f[pos["scan_folder"]] == TOWEL:
            row = {c: f[i] for c, i in pos.items()}
            for c, fn in cols.items():
                f[pos[c]] = fn(f[pos[c]], row)
            changed += 1
        out.append(",".join(f) + end)
    return "".join(out).encode("utf-8"), changed


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    p02 = sheet_p02(A9_SHEET)
    tv_bytes, n_tv = edit(A8_TV.read_bytes(), {"plate_id": lambda old, r: "P02", "item_id": lambda old, r: p02[r["food_name"]]})
    pi_bytes, n_pi = edit(PER_ITEM.read_bytes(), {"plate_id": lambda old, r: "P02"})
    (out / "three_volumes.csv").write_bytes(tv_bytes)
    (out / "per_item_all.csv").write_bytes(pi_bytes)
    (out / "items.csv").write_bytes(A9_SHEET.read_bytes())
    want = json.loads(B3_RUN.read_text())["inputs"]
    ok = True
    for name, got, key in (("three_volumes.csv", sha(tv_bytes), "three_volumes"), ("per_item_all.csv", sha(pi_bytes), "per_item_all"), ("items.csv", sha(A9_SHEET.read_bytes()), "items sheet")):
        eq = got == want[key]["sha256"]
        ok &= eq
        print(f"{name}: sha256 {got} ; MAIN's step B3 recorded {want[key]['sha256']} : {'EQUAL' if eq else 'DIFFERENT'}")
    print(f"rows edited: three_volumes.csv {n_tv}, per_item_all.csv {n_pi}; plate P02 items of the A9 sheet by food name: {p02}")
    print("RESULT:", "both files equal MAIN's inputs byte for byte" if ok else "NOT EQUAL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
