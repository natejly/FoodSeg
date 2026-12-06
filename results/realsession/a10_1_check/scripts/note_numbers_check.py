"""note_numbers_check.py WORKDIR OUTFILE : every number of points 5 and 6 of PAR's note (signed mass errors in % of the weighed mass, true name, S / F1 / F2; counts) against the files MAIN's re-runs
produced (c5b_v2reg = the registered F2 command on the rehearsal inputs; x2_a9_v2 = the A9 rehearsal inputs of step B3 with --version2).  Values are printed with one decimal and a sign, as in the note."""
import csv, json, os, sys

W, OUT = sys.argv[1:3]
lines, res = [], []


def say(s=""):
    lines.append(s)


def rd(label, name):
    return list(csv.DictReader(open(os.path.join(W, label, "out", name))))


def truth(label):
    return {r["item"]: (r["food_name"], float(r["mass_g"])) for r in rd(label, "truth_generic.csv")}


def val(rows, cell, arm, fn, item):
    x = [r for r in rows if r["readout"] == "M" and r["cell"] == cell and r["arm"] == arm and r["name_kind"] == "true" and r["function"] == fn and r["item"] == item]
    assert len(x) == 1, (cell, arm, fn, item, len(x))
    return f"{float(x[0]['err_pct']):+.1f}"


def check(tag, got, want):
    ok = got == want
    res.append(ok)
    say(f"{'PASS' if ok else 'FAIL'}  {tag}: produced {got}  note {want}")


# ---- point 5: rehearsal with F2, guided scan, masks-first
rows = rd("c5b_v2reg", "item_errors.csv")
tr = truth("c5b_v2reg")
say(f"point 5: items of the rehearsal sheet: {tr}")
CELL = "guided scans, stage order masks-first [primary cell]"
want5 = {"kiwi": {"gate": "+5.9 +6.8 +6.8", "e1": "+0.4 +1.3 +1.3", "e3": "+1.8 +2.6 +2.7", "e4": "+3.1 +4.0 +4.0"},
         "sweet potato": {"gate": "+5.7 +2.6 +2.4", "e1": "+1.1 -1.9 -2.0", "e3": "+2.3 -0.8 -0.9", "e4": "+3.4 +0.3 +0.2"}}
for food, arms in want5.items():
    item = [i for i, (n, m) in tr.items() if n == food][0]
    for arm, w in arms.items():
        check(f"point 5, {food} ({tr[item][1]:g} g), {arm}, S / F1 / F2", " ".join(val(rows, CELL, arm, f, item) for f in ("S", "F1", "F2")), w)
run5 = json.load(open(os.path.join(W, "c5b_v2reg", "out", "run.json")))
n_a = run5["counts"].get("rows_F2_row_by_step_a_true", 0) + run5["counts"].get("rows_F2_row_by_step_a_chain", 0)
check("point 5, priced F2 rows resolved by step (a)", str(n_a), "80")
check("point 5, priced F2 rows resolved by step (b)", str(sum(v for k, v in run5["counts"].items() if k.startswith("rows_F2_row_by_step_b"))), "0")
check("point 5, items whose true name has a row in F1 / in F2 (of 2)", f"{run5['counts']['items_true_name_has_row_F1']} {run5['counts']['items_true_name_has_row_F2']}", "2 2")
say()
# ---- point 6: A9 arms, towel scan = free scan, masks-first
rows = rd("x2_a9_v2", "item_errors.csv")
tr = truth("x2_a9_v2")
say(f"point 6: items of the A9 rehearsal sheet: {tr}")
CELLF = "free scans, stage order masks-first [descriptive]"
want6 = {"kiwi": {"e1s": "-2.4 -1.5 -1.5", "e2s": "+12.2 +13.1 +13.2", "e3s": "+1.1 +1.9 +2.0", "e4s": "+4.7 +5.5 +5.6"},
         "sweet potato": {"e1s": "+0.6 -2.4 -2.5", "e2s": "+15.3 +11.9 +11.7", "e3s": "+4.1 +1.0 +0.8", "e4s": "+7.7 +4.5 +4.4"}}
for food, arms in want6.items():
    item = [i for i, (n, m) in tr.items() if n == food and i.startswith("P02")][0]
    for arm, w in arms.items():
        check(f"point 6, towel scan, {food} (item {item}), {arm}, S / F1 / F2", " ".join(val(rows, CELLF, arm, f, item) for f in ("S", "F1", "F2")), w)
plain = {("kiwi", "e1"): "-14.7", ("kiwi", "e3"): "-12.2", ("sweet potato", "e1"): "-12.4", ("sweet potato", "e3"): "-9.8"}
for (food, arm), w in plain.items():
    item = [i for i, (n, m) in tr.items() if n == food and i.startswith("P02")][0]
    check(f"point 6, plain arm of the same free scan, F1, {food}, {arm}", val(rows, CELLF, arm, "F1", item), w)
arm_rows = rd("x2_a9_v2", "arm_items.csv")
n16 = sum(1 for r in arm_rows if r["arm"] in ("e1s", "e2s", "e3s", "e4s"))
check("point 6, arm rows of e1s..e4s (true and chain name)", str(n16), "16")
af = json.load(open(os.path.join(W, "x2_a9_v2", "out", "run.json")))["arm_file"]
check("point 6, support file rows / used rows / found their key / carry a volume", f"{af['file_rows']} {af['three_volume_rows_used']} {af['three_volume_rows_used_that_found_their_key']} {af['three_volume_rows_used_with_a_volume']}", "4 8 4 2")
say()
say(f"numbers of points 5 and 6 of the note: {sum(res)} of {len(res)} equal the produced files")
open(OUT, "w").write("\n".join(lines) + "\n")
print(lines[-1])
sys.exit(0 if all(res) else 1)
