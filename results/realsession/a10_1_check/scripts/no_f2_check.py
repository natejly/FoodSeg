"""no_f2_check.py WORKDIR OUTFILE : without an F2 option no F2 line is produced (C8, last point), tested on the outputs of every run of this check.
For each run: the labels of the functions in run.json; the number of rows with function F2 in cells / paired / item_errors / ranges / range_items; the number of columns whose name ends _F2 in arm_items.csv and density_items.csv;
the number of table rows of tables.md that start with '| ... | F2'; whether run.json has a `version2` record or an F2 input.  Runs WITH F2 (c5a, c5b, x2, a2, the tamper run) are listed as the positive control."""
import csv, json, os, re, sys

W, OUT = sys.argv[1:3]
NOF2 = ["c3_rehearsal", "g2_per_item", "c4_B3", "x1_a9", "a1_audit_c3", "a3_audit_b3_noF2", "c6a_pair_no_key", "c6b_empty_volumes", "c6c_no_vol_column", "c6d_no_key", "x4_tamper_control_noF2"]
WITHF2 = ["c5a_v2", "c5b_v2reg", "x2_a9_v2", "a2_audit_f2_b3"]
L, res = [], []


def stats(lab):
    d = os.path.join(W, lab, "out")
    run = json.load(open(os.path.join(d, "run.json")))
    labels = [f["label"] for f in run["functions"]]
    f2rows = 0
    for fn in ("cells.csv", "paired.csv", "item_errors.csv", "ranges.csv", "range_items.csv"):
        f2rows += sum(1 for r in csv.DictReader(open(os.path.join(d, fn))) if r.get("function") == "F2" or r.get("reference") == "F2")
    f2cols = 0
    for fn in ("arm_items.csv", "density_items.csv"):
        f2cols += sum(1 for c in open(os.path.join(d, fn)).readline().strip().split(",") if c.endswith("_F2"))
    md = open(os.path.join(d, "tables.md")).read()
    f2md = len(re.findall(r"^\|[^\n]*\| F2( \(exploratory\))? \|", md, re.M)) + md.count("F2 (exploratory)") + len(re.findall(r"^F2 is version 2 as frozen", md, re.M))
    v2rec = "version2" in run or any("F2" in k for k in run["inputs"])
    return labels, f2rows, f2cols, f2md, v2rec


for lab in NOF2:
    if not os.path.isdir(os.path.join(W, lab, "out")) or not os.path.exists(os.path.join(W, lab, "out", "run.json")):
        L.append(f"---   {lab}: no complete output (not run or stopped)")
        continue
    labels, f2rows, f2cols, f2md, v2rec = stats(lab)
    ok = labels == ["F1"] and f2rows == 0 and f2cols == 0 and f2md == 0 and not v2rec
    res.append(ok)
    L.append(f"{'PASS' if ok else 'FAIL'}  {lab:26s} functions in run.json {labels}; rows with function F2 {f2rows}; columns ending _F2 {f2cols}; F2 lines in tables.md {f2md}; a version-2 record or F2 input in run.json {v2rec}")
for lab in WITHF2:
    labels, f2rows, f2cols, f2md, v2rec = stats(lab)
    ok = labels == ["F1", "F2"] and f2rows > 0 and f2cols > 0 and f2md > 0 and v2rec
    res.append(ok)
    L.append(f"{'PASS' if ok else 'FAIL'}  {lab:26s} (positive control, with F2) functions {labels}; rows with function F2 {f2rows}; columns ending _F2 {f2cols}; F2 lines in tables.md {f2md}; version-2 record {v2rec}")
L.append(f"{sum(res)} of {len(res)} runs as expected (no F2 line without an F2 option; F2 lines with --version2)")
open(OUT, "w").write("\n".join(L) + "\n")
print(L[-1])
sys.exit(0 if all(res) else 1)
