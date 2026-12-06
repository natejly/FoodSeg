"""realsession_a11_armtable: every arm's value of rehearsal (ii) of A11 for the four item-scans, next to the value of rehearsal (i) where the arm has one (track MAIN/realsession A11; development scans, nothing is selected from it).

    PYTHONPATH=pipeline:. python3 -m tools.realsession_a11_armtable --ii DIR/a11_rows.csv --i results/realsession/a11_rehearsal/identity.csv --out DIR

(ii) = the rows of the A11 table step (`a11_rows.csv`: the chain's own masks, all frames, the chain's refined poses and plane); (i) = the replay of the midterm's stored inputs through the A11 code (`identity.csv`, column a11_ml: the 12-frame views, the
midterm's masks and raw frame).  The two are not an identity: other masks, other frames, other poses.  Writes arm_values.csv (one row per arm, base arms and `s` arms: the base at the measured plate height, where the plate has a line) and
ARM_VALUES.md.  The (i) column of an arm that rehearsal (i) does not make (E2, E3, E4, T1, and every `s` arm) is empty; (i)'s E1 is the plane closing of the F7 job's automatic run."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ARMS = [("E1", "e1", "E1 (plane closing of the auto run)"), ("E2", "e2", None), ("E3", "e3", None), ("E4", "e4", None), ("E5", "e5", "E5"), ("E6", "e6", "E6"), ("H5", "h5", "H5"), ("H6", "h6", "H6"), ("F", "f", "F"),
        ("F_old", "f_old", "F_old"), ("S_ext", "s_ext", "S_ext"), ("S_fuse", "s_fuse", "S_fuse"), ("S_mid", "s_mid", "S_mid"), ("S_mid_old", "s_mid_old", "S_mid_old"), ("T1", "t1", None)]


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def build(ii_csv: Path, i_csv: Path) -> tuple[list[str], list[dict]]:
    ii = {(r["scan_folder"], r["food_name"]): r for r in csv.DictReader(open(ii_csv, newline=""))}
    i_rows = list(csv.DictReader(open(i_csv, newline="")))
    keys = sorted(ii, key=lambda k: (k[0], k[1]))
    cols = []
    for scan, food in keys:
        tag = f"{scan[9:15]}_{food.replace(' ', '_')}"
        cols += [f"{tag}_ii", f"{tag}_i"]
    rows = []
    for suffix in ("", "s"):
        for name, key, i_name in ARMS:
            row = {"arm": name + suffix}
            for scan, food in keys:
                tag = f"{scan[9:15]}_{food.replace(' ', '_')}"
                r = ii[(scan, food)]
                v = _num(r.get(f"{key}_s_ml" if suffix else f"{key}_ml"))
                row[f"{tag}_ii"] = "" if v is None else repr(v)
                iv = None
                if i_name and not suffix:
                    hit = [x for x in i_rows if x["arm_of_A11"] == i_name and x["cell"].replace("_", " ").replace(scan.replace("_", " "), scan) == f"{scan}/{food}"]      # the rows of rehearsal (i) write "sweet_potato" or "sweet potato"
                    iv = _num(hit[0]["a11_ml"]) if hit else None
                row[f"{tag}_i"] = "" if iv is None else repr(iv)
            if any(row[c] != "" for c in cols if c.endswith("_ii")):
                rows.append(row)
    return cols, rows


def markdown(cols: list[str], rows: list[dict]) -> str:
    def f(x):
        return "" if x == "" else f"{float(x):.1f}"
    heads = {}
    for c in cols:
        tag, kind = c.rsplit("_", 1)
        heads.setdefault(tag, []).append(kind)
    out = ["# Rehearsal (ii) of A11: every arm's value (mL) for the four item-scans, next to rehearsal (i) where the arm has one", "",
           "(ii) = the chain's own masks, all frames, refined poses; (i) = the replay of the midterm's stored inputs (12 frames).  Not an identity.  Arms with the suffix s: the base at the measured plate height (only the plate with a line).", "",
           "| arm | " + " | ".join(f"{t.replace('_', ' ')} (ii) | {t.replace('_', ' ')} (i)" for t in heads) + " |", "|---|" + "---|" * (2 * len(heads))]
    for r in rows:
        out.append(f"| {r['arm']} | " + " | ".join(f(r[c]) for c in cols) + " |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ii", type=Path, required=True)
    ap.add_argument("--i", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    cols, rows = build(a.ii, a.i)
    a.out.mkdir(parents=True, exist_ok=True)
    with open(a.out / "arm_values.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arm"] + cols)
        w.writeheader()
        w.writerows(rows)
    (a.out / "ARM_VALUES.md").write_text(markdown(cols, rows))
    print(f"{len(rows)} arm rows, {len(cols) // 2} item-scans -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
