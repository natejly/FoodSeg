#!/usr/bin/env python3
"""Stage K7b: writes results/par_kcal/v2/ (byte copies of the four candidate files of stage K7a) and results/par_kcal/v2/FREEZE_V2.json (docs/KCAL_STAGE.md 8.4, amendment A4 item 8).

Run ONCE, after pipeline/eval/par_kcal_v2.py is final (its sha256 goes into the record), from the worktree root:
    run_py.sh script results/par_kcal/scripts/k7_write_freeze_v2.py --v1-commit <full hash of commit 56eeedee>
It refuses to overwrite an existing results/par_kcal/v2/.  The record lists, with sha256: the four copied files, pipeline/eval/par_kcal_v2.py, every version-1 module that it imports (directly
or through another par_kcal module, found with the ast module), results/par_kcal/frozen/FREEZE.json and results/par_kcal/frozen/vol_logerr_dev.csv; the outcome of the rule of item 2 of the
freeze text and the steps in force; the list of describing words; the date and time read from the clock when the script runs.
"""
import argparse
import ast
import datetime
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
PKG = "ev" + "al"
CAND = RES / "v2_candidate"
V2 = RES / "v2"
COPIES = ("table.json", "table.sha256.txt", "halfwidths.json", "resid_true_volume.csv")
EXPECTED = {"table.json": "352a3d3422a5275d206bfb19d50e1de149a4bdfe3b38b44140f9c1a120a63ee2", "halfwidths.json": "40749373526e4094d5357aa95f81993cc2cbb534ffafdb21d774090718175085",
            "resid_true_volume.csv": "db49153f04770a09639b251c168a2068023e0c410143988c9cf7cf4aafaa41bb"}                  # the sha256 of the freeze text (8.4 item 1)
MODULE = f"pipeline/{PKG}/par_kcal_v2.py"


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def closure(start: str) -> list:
    """The par_kcal modules that `start` imports, directly or through another one (imports anywhere in the file, also inside functions), as repo-relative paths."""
    seen, stack = set(), [start]
    while stack:
        rel = stack.pop()
        if rel in seen:
            continue
        seen.add(rel)
        tree = ast.parse((ROOT / rel).read_text())
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.ImportFrom) and node.module == PKG:
                names = [a.name for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name.split(".")[-1] for a in node.names if a.name.startswith(PKG + ".")]
            stack += [f"pipeline/{PKG}/{n}.py" for n in names if n.startswith("par_kcal_")]
    return sorted(seen - {start})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1-commit", required=True, help="full hash of the freeze commit of version 1 (56eeedee)")
    a = ap.parse_args(argv)
    if len(a.v1_commit) != 40 or not a.v1_commit.startswith("56eeedee"):
        sys.exit("--v1-commit must be the full 40-character hash of commit 56eeedee")
    if V2.exists():
        sys.exit(f"{V2} exists: version 2 is frozen once; nothing is overwritten")
    for n, h in EXPECTED.items():
        if sha(CAND / n) != h:
            sys.exit(f"the candidate file {n} does not have the sha256 of the freeze text")
    rule = json.loads((RES / "k7" / "b_names_rule.json").read_text())
    sys.path.insert(0, str(ROOT / "pipeline"))
    sys.path.insert(0, str(ROOT))
    from eval import par_kcal_v2 as V                                          # the module is final: its constants are recorded as they are
    if list(V.STEPS_IN_FORCE) != rule["steps_in_force"]:
        sys.exit("STEPS_IN_FORCE of the module differs from the outcome of the rule (b_names_rule.json)")
    V2.mkdir(parents=True)
    for n in COPIES:
        shutil.copyfile(CAND / n, V2 / n)
        if sha(V2 / n) != sha(CAND / n):
            sys.exit(f"the copy of {n} differs from the candidate")
    mods = closure(MODULE)
    files = {f"results/par_kcal/v2/{n}": sha(V2 / n) for n in COPIES}
    files[MODULE] = sha(ROOT / MODULE)
    for m in mods:
        files[m] = sha(ROOT / m)
    files["results/par_kcal/frozen/FREEZE.json"] = sha(RES / "frozen" / "FREEZE.json")
    files["results/par_kcal/frozen/vol_logerr_dev.csv"] = sha(RES / "frozen" / "vol_logerr_dev.csv")
    now = datetime.datetime.now().astimezone()
    rec = {"what": "freeze record of VERSION 2 of the kcal re-pricing function, developed after the look (docs/KCAL_STAGE.md section 8, amendment A4 item 8)",
           "version": "par_kcal version 2, developed after the look: every figure of it is a development figure",
           "clock": {"local": now.strftime("%Y-%m-%d %H:%M:%S %Z"), "iso": now.isoformat(timespec="seconds"), "utc": now.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")},
           "freeze_commit": "the commit that adds this file together with results/par_kcal/v2/ and section 8 of docs/KCAL_STAGE.md; a commit cannot name itself, its hash is logged in /home/nate/Thesis/COORDINATION.md",
           "version_1": {"freeze_commit": a.v1_commit, "freeze_file": "results/par_kcal/frozen/FREEZE.json", "freeze_file_sha256": files["results/par_kcal/frozen/FREEZE.json"]},
           "steps": {"steps_defined": ["a", "b", "c", "d"], "step_c_removed_by_the_rule": rule["step_c_removed"],
                     "rule": rule["rule"], "rule_outcome": rule["outcome"],
                     "counts_over_the_names_that_step_a_does_not_resolve": {"names": rule["names_not_resolved_by_a_items"], "step_c_to_the_row_of_the_true_category": rule["c_to_row_of_true_category_items"],
                                                                         "step_c_to_a_row_of_another_category": rule["c_to_row_of_another_category_items"], "guard_blocked": rule["guard_blocked_items"]}},
           "steps_in_force": list(V.STEPS_IN_FORCE),
           "describing_words": list(V.DESCRIBING_WORDS),
           "version_1_modules_imported": mods,
           "files": dict(sorted(files.items()))}
    (V2 / "FREEZE_V2.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(f"wrote {V2 / 'FREEZE_V2.json'}: {len(files)} files hashed, steps in force {rec['steps_in_force']}, clock {rec['clock']['local']}")
    print("version-1 modules imported:", ", ".join(mods))
    return 0


if __name__ == "__main__":
    sys.exit(main())
