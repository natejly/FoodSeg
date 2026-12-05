#!/usr/bin/env python3
"""Stage K6: the `meta` part of results/par_kcal/k6/gates.json and the list results/par_kcal/k6/SHA256SUMS.txt (standard library only).

Records, after the last run of k6_a.py, k6_b.py, k6_c.py: the sha256 of the three files exported from MAIN's branch (and the one the brief names for the reference-arm table), of the files of
the scoring that the analyses read (and that they are those of results/par_kcal/heldout/SHA256SUMS.txt), that every file of FREEZE.json still has its frozen sha256 (nothing frozen was
changed by this stage), of the scripts of this stage; then the sha256 of every file of the result folder.
Run:  run_py.sh scripti results/par_kcal/scripts/k6_meta.py
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
K6 = RES / "k6"
SCRATCH = Path("/home/nate/data/foodseg_par/kcal/k6")
EXPECT_ITEMS = "c890a6ddf4c220a65368280d2b366a7d5e33754e5deb0881632ba9639492aeb7"
SOURCES = {"dev_arm_volumes.csv": ("results/voldial/test/dev_arm_volumes.csv", "2ed70548ae8fb1349c4551c4301eb20ceaacf059", "6d62e4b7757f5a93f6689f3549415dd5a79b430bf476a8baba305dfadf32e0a2"),
           "dev_added_arm_volumes.csv": ("results/voldial/test/dev_added_arm_volumes.csv", "77e7ce37747ff3c6d9c46624fef8e9d0cc79e7f5", None),
           "dev_items_for_par.csv": ("results/mf3d/arms/dev_items_for_par.csv", "214762bd", EXPECT_ITEMS)}


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main() -> int:
    g = json.loads((K6 / "gates.json").read_text())
    inputs = {}
    for name, (path, commit, expect) in SOURCES.items():
        s = sha(SCRATCH / name)
        inputs[name] = {"path_in_the_other_branch": path, "commit": commit, "sha256": s, "expected_sha256": expect, "matches_expected": (s == expect) if expect else None}
    held = {}
    sums = dict(ln.split()[::-1] for ln in (RES / "heldout" / "SHA256SUMS.txt").read_text().splitlines() if ln.strip())
    for n in ("h1_objects.csv", "h3_items.csv", "h1_cells.csv", "h3_cells.csv", "h3_paired.csv", "h4_coverage.csv"):
        s = sha(RES / "heldout" / n)
        held[n] = {"sha256": s, "equals_SHA256SUMS_of_the_scoring": s == sums[n]}
    fr = json.loads((RES / "frozen" / "FREEZE.json").read_text())
    bad = [p for p, h in fr["files"].items() if sha(ROOT / p) != h]
    freeze = {"FREEZE.json_sha256": sha(RES / "frozen" / "FREEZE.json"), "files_listed": len(fr["files"]), "files_with_a_different_sha256_now": bad, "pass": not bad}
    scripts = {p.name: sha(p) for p in sorted((RES / "scripts").glob("k6_*.py"))}
    g["meta"] = {"stage": "K6, after the look", "python": sys.version.split()[0], "inputs_exported_from_the_other_branch": inputs, "files_of_the_scoring_read": held, "frozen_files_unchanged": freeze,
                 "scripts_sha256": scripts, "inputs_pass": all(v["matches_expected"] in (True, None) for v in inputs.values()) and all(v["equals_SHA256SUMS_of_the_scoring"] for v in held.values())}
    ref = list(csv.DictReader(open(SCRATCH / "dev_items_for_par.csv", newline="")))
    g["meta"]["reference_arm_table"] = {"rows": len(ref), "scored_rows": sum(r["role"] == "scored" for r in ref), "extra_rows": sum(r["role"] == "extra" for r in ref),
                                        "fragment_rows": sum(r["role"] == "fragment" for r in ref), "scenes": len({r["scene"] for r in ref}), "arms": sorted({r["arm"] for r in ref})}
    g["all_parts_pass"] = bool(g["a"]["pass"] and g["b"]["pass"] and g["c"]["pass"] and g["meta"]["inputs_pass"] and freeze["pass"])
    (K6 / "gates.json").write_text(json.dumps(g, indent=1) + "\n")
    lines = [f"{sha(p)}  {p.name}" for p in sorted(K6.iterdir()) if p.is_file() and p.name not in ("SHA256SUMS.txt", "doccheck.txt")]
    (K6 / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n")
    print("meta written; all_parts_pass =", g["all_parts_pass"], "| frozen files changed:", len(bad), "| inputs pass:", g["meta"]["inputs_pass"])
    return 0 if g["all_parts_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
