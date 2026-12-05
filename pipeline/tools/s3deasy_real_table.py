"""s3deasy_real_table: the four real cells under the geometric arms and the S arms in one table (docs/S3D_EASY.md, the real cells).

    python -m tools.s3deasy_real_table --s3d results/s3deasy/real/real_cells.json --geo results/voldial/test/real_cells_arms.json --out results/s3deasy/real/real_cells_all_arms

Writes OUT.csv (one row per arm: the signed errors of the four item-scans, the mean and the worst absolute error) and OUT.md (the same table with its caption).  Sources: the S-arm volumes of the 12-frame set from
`results/s3deasy/real/real_cells.json` (the midterm's own SAM 3D meshes through the ported code), the geometric arms (the shipped gate R0, plane closing C2, the owner's blend C1) from `results/voldial/test/real_cells_arms.json`
(the real cells of the volume-dial track: four item-scans, development data).  Scan A = 20261017_212836 (the plate scan), scan B = 20261017_213105 (the paper-towel scan), `docs/REAL_CHECK.md`.  The truth is the weighed mass over
the handbook density (kiwi 90.5 mL, sweet potato 252 mL), not a measured volume.  S_hid is not available on the real cells (it needs a carve capture of the pipeline run on the real scans).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

SCANS = {"A": "20261017_212836", "B": "20261017_213105"}
ORDER = [("A", "kiwi"), ("A", "sweet potato"), ("B", "sweet potato"), ("B", "kiwi")]        # the order of the geometric file's cells and of its printed table
COLS = ["A_kiwi", "A_sweet_potato", "B_sweet_potato", "B_kiwi"]
GEO = [("R0", "shipped gate (stock/stock)"), ("C2", "plane closing"), ("C1", "BL/w0.75 (the owner's blend)")]
S_ARMS = [("S_raw", "SAM 3D at its own scale, median over the frames"), ("S_ext", "extent-matched, median"), ("S_fuse", "SDF fusion of the extent-matched meshes"), ("f", "hull x height map (no SAM 3D)"),
          ("S_mid", "(S_fuse + f) / 2")]
CAPTION = ("Signed error in % of the truth, (V - V_truth) / V_truth. **Caption: scan A is the plate scan (20261017_212836) and scan B the paper-towel scan (20261017_213105) (`docs/REAL_CHECK.md`); the truth is the weighed "
           "mass over the handbook density, not a measured volume (kiwi 90.5 mL, sweet potato 252 mL); four item-scans of two foods; development data, nothing is selected from it. The S arms are the midterm's 12-frame SAM 3D "
           "outputs through the ported code (S_hid is not available on the real cells); the geometric arms are those of the volume-dial track.**")


def build(s3d: dict, geo: dict) -> list[dict]:
    cells = [f"{SCANS[s]}:{item}" for s, item in ORDER]
    assert geo["cells"] == cells, (geo["cells"], cells)
    rows = []
    for arm, label in GEO:
        g = geo["arms"][arm]
        signed = [float(x) for x in g["signed_pct"]]
        assert abs(sum(abs(x) for x in signed) / 4 - g["mean_ape_pct"]) < 1e-9 and abs(max(abs(x) for x in signed) - g["worst_ape_pct"]) < 1e-9
        rows.append({"arm": arm, "label": label, "family": "geometric", "signed": signed})
    more = s3d["datasets"]["more"]
    for arm, label in S_ARMS:
        signed = [float(more[f"{arm}/{SCANS[s]}_scan/{item}"]["signed_pct"]) for s, item in ORDER]
        rows.append({"arm": arm, "label": label, "family": "SAM 3D" if arm != "f" else "no SAM 3D", "signed": signed})
    for r in rows:
        r["mean_abs"] = sum(abs(x) for x in r["signed"]) / 4
        r["worst_abs"] = max(abs(x) for x in r["signed"])
    return rows


def write(rows: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["arm", "label", "family"] + COLS + ["mean_abs", "worst_abs"])
        for r in rows:
            w.writerow([r["arm"], r["label"], r["family"]] + [f"{x:.6f}" for x in r["signed"]] + [f"{r['mean_abs']:.6f}", f"{r['worst_abs']:.6f}"])
    L = [CAPTION, "", "| arm | what it is | A kiwi | A sweet potato | B sweet potato | B kiwi | mean abs error | worst abs error |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['arm']} | {r['label']} | " + " | ".join(f"{x:+.1f}" for x in r["signed"]) + f" | {r['mean_abs']:.1f} | {r['worst_abs']:.1f} |")
    L.append("| S_hid | the completion arm | not available | not available | not available | not available | not available | not available |")
    out.with_suffix(".md").write_text("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--s3d", type=Path, required=True)
    ap.add_argument("--geo", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="output path without suffix (writes .csv and .md)")
    a = ap.parse_args(argv)
    rows = build(json.loads(a.s3d.read_text()), json.loads(a.geo.read_text()))
    write(rows, a.out)
    print(f"wrote {a.out}.csv and {a.out}.md ({len(rows)} arms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
