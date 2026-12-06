#!/usr/bin/env python3
"""Gate GA4 of stage K7a (standard library only): the frozen files of version 1 are unchanged and no existing file of the repository changed except docs/KCAL_STAGE.md.

The two commands are run by hand from the worktree root, their output is saved, and this script reads the saved files and merges the verdict into results/par_kcal/k7/gates_a.json:
  run_py.sh mod par_kcal_heldout verify                  > results/par_kcal/k7/ga4/verify.txt        ; echo "rc=$?" >> ...   (exit code in the last line)
  git diff --stat 6915c694 HEAD                          > results/par_kcal/k7/ga4/diff_stat.txt
  git diff --name-status 6915c694 HEAD                   > results/par_kcal/k7/ga4/name_status.txt
  git status --short                                     > results/par_kcal/k7/ga4/status_short.txt
run (worktree root):  run_py.sh scripti results/par_kcal/scripts/k7_gate_a4.py
GA4 passes when verify exited 0 and says 17 files, and every line of name_status.txt is an addition (A) except docs/KCAL_STAGE.md (M); the sealed-set files of version 1 are among them.
"""
import json
import re
import sys
from pathlib import Path

WT = Path(__file__).resolve().parents[3]
K7 = WT / "results" / "par_kcal" / "k7"
GA = K7 / "ga4"
BASE = "6915c694"


def main() -> int:
    verify = (GA / "verify.txt").read_text()
    rc = re.search(r"rc=(\d+)\s*$", verify)
    names = [l.split("\t") for l in (GA / "name_status.txt").read_text().splitlines() if l.strip()]
    status = [l for l in (GA / "status_short.txt").read_text().splitlines() if l.strip()]
    stat_tail = (GA / "diff_stat.txt").read_text().strip().splitlines()[-1]
    existing_changed = [(s, p) for s, *ps in names for p in ps[-1:] if s != "A" and p != "docs/KCAL_STAGE.md"]
    docs_status = [s for s, *ps in names if ps and ps[-1] == "docs/KCAL_STAGE.md"]
    base_tree = set((GA / "base_tree.txt").read_text().split("\n"))                                                                  # git ls-tree -r --name-only 6915c694
    uncommitted_tracked = [l for l in status if l[:2] not in ("??", "A ", "AM") and l[3:] in base_tree and l[3:] != "docs/KCAL_STAGE.md"]   # only files that exist in the base commit count
    n_files = re.search(r"(\d+) (?:frozen )?files", verify)
    g = {"verify": {"command": "run_py.sh mod par_kcal_heldout verify", "exit_code": int(rc.group(1)) if rc else None, "files_reported": int(n_files.group(1)) if n_files else None,
                    "output_tail": " | ".join(l for l in verify.strip().splitlines()[-3:])},
         "diff": {"command": f"git diff --stat {BASE} HEAD", "summary_line": stat_tail, "files_added": sum(1 for s, *_ in names if s == "A"), "docs_status": docs_status,
                  "existing_files_changed_other_than_docs": existing_changed, "uncommitted_changes_to_tracked_files_other_than_docs": uncommitted_tracked},
         "status_note": "added files only: every line of name_status.txt other than docs/KCAL_STAGE.md is an addition (status A); files of other workers that are added in the same worktree appear as additions too"}
    g["pass"] = bool(g["verify"]["exit_code"] == 0 and g["verify"]["files_reported"] == 17 and not existing_changed and docs_status in ([], ["M"]) and not uncommitted_tracked)
    gates = json.loads((K7 / "gates_a.json").read_text())
    gates["GA4"] = g
    gates["all_pass"] = bool(gates["GA1"]["pass"] and gates["GA2"]["pass"] and gates["GA3"]["pass"] and gates["extras"]["pass"] and
                             gates["after_results"]["new_food_identity_of_the_residual_tables"]["pass"] and g["pass"])
    (K7 / "gates_a.json").write_text(json.dumps(gates, indent=1) + "\n")
    print("GA4:", json.dumps(g)[:900])
    print("all gates pass:", gates["all_pass"])
    return 0 if g["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
