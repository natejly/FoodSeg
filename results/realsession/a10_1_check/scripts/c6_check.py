"""c6_check.py WORKDIR OUTFILE : check C6.  For each case (and the control run c4_B3, where the A9 file joins) read stderr, run.json and tables.md of the run and test that the message exists in all
three places, that the counts in run.json are those the case needs, and that the arms e1s to e4s give no line (cells.csv).  Prints PASS / FAIL per assertion."""
import csv, json, os, sys

W, OUT = sys.argv[1:3]
lines, res = [], []


def say(s=""):
    lines.append(s)


def ok(tag, cond, what):
    res.append(cond)
    say(f"{'PASS' if cond else 'FAIL'}  {tag}  {what}")


def load(label):
    d = os.path.join(W, label)
    rc = int(open(os.path.join(d, "rc.txt")).read())
    err = open(os.path.join(d, "stderr.txt")).read()
    run = json.load(open(os.path.join(d, "out", "run.json")))
    md = open(os.path.join(d, "out", "tables.md")).read()
    arms = {r.get("arm") for r in csv.DictReader(open(os.path.join(d, "out", "cells.csv")))}
    return rc, err, run, md, arms


cases = [
    ("c6d_no_key", "case 1, no key found (B3 files, synthetic arm file whose scan_folder names no scan)", "it joins on 0 of the 8 used rows of three_volumes.csv", 0, 0),
    ("c6a_pair_no_key", "MAIN's pair of the A10 check, run A2 (a8 three_volumes + the driver's per_item_all.csv + sample2 sheet + the A9 support file as committed; the towel scan is plate P02 in the A9 file and P01 in the a8 file; "
                        "the run label was chosen before the run: the plate scan's two rows DO find their keys, they carry no volume, so it is the message of the second case)",
     "it joins on 0 rows with a volume: 2 of the 8 used rows", 2, 0),
    ("c6b_empty_volumes", "case 2, keys found with every volume empty (B3 files, synthetic arm file with e1s_ml..e4s_ml emptied)", "it joins on 0 rows with a volume: 4 of the 8 used rows", 4, 0),
    ("c6c_no_vol_column", "case 3, no volume column that the tool prices (B3 files, synthetic arm file with the columns renamed e1s_vol..e4s_vol)", "it has no volume column to price", None, 0),
]
for label, title, start, found, withvol in cases:
    rc, err, run, md, arms = load(label)
    af = run.get("arm_file") or {}
    say(f"== {title}")
    say(f"run {label}: exit status {rc}; stderr: {err.strip()[:420]}")
    say(f"run.json arm_file: " + json.dumps({k: v for k, v in af.items() if k not in ('file_columns', 'path')})[:700])
    msgs = [m for m in run.get("not_available", []) if m.startswith("arm file")]
    ok(f"{label}-rc", rc == 0, "the run itself succeeds (exit status 0): the message is a warning, nothing stops")
    ok(f"{label}-stderr", ("par_kcal_session: WARNING: arm file" in err) and (start in err), f"stderr carries the warning, starting '{start}'")
    ok(f"{label}-runjson", len(msgs) == 1 and start in msgs[0] and isinstance(af, dict) and af.get("three_volume_rows_used_with_a_volume") == withvol, "run.json: the message is in `not_available` and the counts of `arm_file` are those of the case")
    if found is not None:
        ok(f"{label}-runjson-keys", af.get("three_volume_rows_used_that_found_their_key") == found, f"run.json arm_file.three_volume_rows_used_that_found_their_key = {af.get('three_volume_rows_used_that_found_their_key')} (case needs {found})")
    na_part = md.split("## Not available", 1)[1] if "## Not available" in md else ""
    ok(f"{label}-tables", ("arm file" in na_part) and (start in na_part), "tables.md: the message is in the 'Not available' part")
    ok(f"{label}-no-lines", not ({"e1s", "e2s", "e3s", "e4s"} & arms), f"no e1s..e4s line in cells.csv (arms present: {sorted(a for a in arms if a)})")
    say()
rc, err, run, md, arms = load("c4_B3")
af = run.get("arm_file") or {}
say("== control: the A9 file as MAIN's step B3 uses it (joins)")
say(f"run c4_B3: exit status {rc}; stderr: '{err.strip()[:200]}'")
say("run.json arm_file: " + json.dumps({k: v for k, v in af.items() if k not in ('file_columns', 'path')})[:700])
ok("control-silent", err.strip() == "" and not [m for m in run.get("not_available", []) if m.startswith("arm file")] and ("arm file" not in md.split("## Not available", 1)[1]), "a file that joins prints no message (stderr empty, nothing in not_available or in tables.md)")
ok("control-lines", {"e1s", "e2s", "e3s", "e4s"} <= arms and af.get("three_volume_rows_used_with_a_volume") == 2 and af.get("three_volume_rows_used_that_found_their_key") == 4, "e1s..e4s lines exist; 4 of 8 used rows find their key, 2 carry a volume (the note's point 6)")
say()
say(f"C6 sub-checks: {sum(res)} pass, {len(res) - sum(res)} fail")
open(OUT, "w").write("\n".join(lines) + "\n")
print(lines[-1])
sys.exit(0 if all(res) else 1)
