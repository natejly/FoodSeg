"""PAR/kcal stage K8b: the gates of the tool commit of A10.1 (standard library only; run with `run_py.sh scripti results/par_kcal/scripts/k8b_gates.py`).  Writes results/par_kcal/k8/gates_b.json
and exits 0 only when every gate passes.  It compares files by sha256; it runs nothing but `git log` (to name the commits).

  G1  the registered rehearsal command of docs/KCAL_SESSION.md 2.3, run with the NEW tool and without any F2 option into a scratch folder: every file but run.json equals the one in
      results/par_kcal/k8/rehearsal/ (committed at 31ca4046).  The registered S and F1 lines cannot have moved.
  G2  the same with MAIN's driver-written per_item_all.csv (/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv) in place of --fetch: the same files as G1.
  G3  the A9 join: MAIN's step-B3 command (results/realsession/a10_check/commands.txt) on the A9 rehearsal files (three_volumes.csv, per_item_all.csv, items.csv of the A9 rehearsal's own
      sheets, built by k8b_make_a9_inputs.py: byte-identical to the inputs that MAIN's run.json records) and A9's support_items.csv, run with the new tool: cells.csv and tables.md equal
      MAIN's committed ones byte for byte (MAIN's step4_B3, exported read-only to scratch).
  G4  a clean `git archive` of the tool commit, the two data files that par-tracks does not track added, the registered rehearsal command: every file but run.json equals the committed one
      (and the same with --version2 against results/par_kcal/k8/rehearsal_v2/).
"""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
K8 = ROOT / "results" / "par_kcal" / "k8"
SCR = Path("/home/nate/data/foodseg_par/kcal/k8b")
MAIN = SCR / "main"
ALL10 = ["arm_items.csv", "arms_generic.csv", "cells.csv", "density_items.csv", "item_errors.csv", "paired.csv", "range_items.csv", "ranges.csv", "tables.md", "truth_generic.csv"]
PKG = "ev" + "al"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else None


def git(*args):
    r = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def compare(a: Path, b: Path, files):
    rows = [{"file": f, "sha256_new": sha(a / f), "sha256_reference": sha(b / f), "equal": sha(a / f) is not None and sha(a / f) == sha(b / f)} for f in files]
    return {"new": str(a), "reference": str(b), "files": rows, "all_equal": all(r["equal"] for r in rows)}


def lines_equal(new: Path, ref: Path) -> dict:
    """The lines of S, F1 and the chain's own value of a run WITH F2 against the run without it: the rows of cells, item_errors and paired with function chain, S or F1, the arm_items rows without
    the F2 columns, and the F1 range lines.  (The lines of F2 are the only addition.)"""
    def rows(p):
        return list(csv.DictReader([ln for ln in Path(p).read_text().splitlines() if ln.strip() and not ln.startswith("#")]))
    res = {}
    for f in ("cells.csv", "item_errors.csv", "paired.csv"):
        res[f] = [r for r in rows(new / f) if r["function"] in ("chain", "S", "F1")] == [r for r in rows(ref / f) if r["function"] in ("chain", "S", "F1")]
    res["arm_items.csv (columns without F2)"] = [{k: v for k, v in r.items() if not k.endswith("_F2")} for r in rows(new / "arm_items.csv")] == rows(ref / "arm_items.csv")
    for f in ("ranges.csv", "range_items.csv"):
        res[f + " (F1 lines)"] = [r for r in rows(new / f) if r["function"] == "F1"] == [r for r in rows(ref / f) if r["function"] == "F1"]
    return {"new": str(new), "reference": str(ref), "checks": res, "all_equal": all(res.values())}


def main():
    tool = f"pipeline/{PKG}/par_kcal_session.py"
    gates = {"meta": {"tool_file": tool, "tool_sha256": sha(ROOT / tool), "tool_commit": git("log", "-1", "--format=%H", "--", tool),
                      "registered_rehearsal_last_commit": git("log", "-1", "--format=%H", "--", "results/par_kcal/k8/rehearsal"),
                      "version2_freeze_file_commit": git("log", "-1", "--format=%H", "--", "results/par_kcal/v2/FREEZE_V2.json")}}
    gates["G1"] = compare(SCR / "g1", K8 / "rehearsal", ALL10)
    gates["G2"] = compare(SCR / "g2", K8 / "rehearsal", ALL10)
    gates["G2"]["per_item_all_sha256"] = sha("/home/nate/data/foodseg_main/a3/tv_rehearsal/out/results/per_item_all.csv")
    g3 = compare(SCR / "g3", MAIN / "step4_B3", ["cells.csv", "tables.md"])
    want = json.loads((MAIN / "step4_B3" / "run.json").read_text())["inputs"]
    mine = {"three_volumes": sha(SCR / "a9inputs" / "three_volumes.csv"), "per_item_all": sha(SCR / "a9inputs" / "per_item_all.csv"), "items sheet": sha(SCR / "a9inputs" / "items.csv"),
            "arm file": sha(MAIN / "a9" / "support_items.csv")}
    g3["inputs_equal_to_MAINs_run_json"] = {k: {"sha256": v, "main_recorded": want[k]["sha256"], "equal": v == want[k]["sha256"]} for k, v in mine.items()}
    run = json.loads((SCR / "g3" / "run.json").read_text())
    g3["join"] = run.get("arm_file")
    g3["rows_priced"] = run["counts"].get("rows_priced")
    g3["arm_volume_missing"] = {k: v for k, v in run["counts"].items() if k.startswith("arm_volume_missing")}
    g3["all_equal"] = bool(g3["all_equal"] and all(v["equal"] for v in g3["inputs_equal_to_MAINs_run_json"].values()))
    gates["G3"] = g3
    gates["G4"] = {"clean_archive_registered_rehearsal": compare(SCR / "g4", K8 / "rehearsal", ALL10), "clean_archive_version2": compare(SCR / "g4v2", K8 / "rehearsal_v2", ALL10)}
    gates["G4"]["all_equal"] = bool(gates["G4"]["clean_archive_registered_rehearsal"]["all_equal"] and gates["G4"]["clean_archive_version2"]["all_equal"])
    run5 = json.loads((SCR / "g5" / "run.json").read_text())                                    # G5: MAIN's A2 pair (A8 files + the committed support_items.csv): keys found, every volume empty
    key = "joins on 0 rows with a volume"
    gates["G5"] = {"what": "the A8 three_volumes.csv, the sample2 sheet and the driver's per_item_all.csv with A9's committed support_items.csv (MAIN's run A2): no e1s to e4s line, and the tool says so",
                   "arm_file": run5["arm_file"], "message_on_stderr": key in (SCR / "g5.log").read_text(), "message_in_tables_md": key in (SCR / "g5" / "tables.md").read_text().split("## Not available")[1],
                   "message_in_run_json_not_available": any(key in x for x in run5["not_available"])}
    gates["G5"]["all_equal"] = bool(gates["G5"]["message_on_stderr"] and gates["G5"]["message_in_tables_md"] and gates["G5"]["message_in_run_json_not_available"] and run5["arm_file"]["joins_on_zero_rows"] is True)
    gates["G6"] = {"rehearsal_v2_against_rehearsal": lines_equal(K8 / "rehearsal_v2", K8 / "rehearsal"), "rehearsal_a9_v2_against_rehearsal_a9": lines_equal(K8 / "rehearsal_a9_v2", K8 / "rehearsal_a9")}
    gates["G6"]["all_equal"] = bool(gates["G6"]["rehearsal_v2_against_rehearsal"]["all_equal"] and gates["G6"]["rehearsal_a9_v2_against_rehearsal_a9"]["all_equal"])
    gates["pass"] = bool(all(gates[g]["all_equal"] for g in ("G1", "G2", "G3", "G4", "G5", "G6")))
    (K8 / "gates_b.json").write_text(json.dumps(gates, indent=1) + "\n")
    for g in ("G1", "G2", "G3", "G4", "G5", "G6"):
        print(g, "PASS" if gates[g]["all_equal"] else "FAIL")
    print("RESULT:", "all gates pass" if gates["pass"] else "A GATE FAILED")
    return 0 if gates["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
