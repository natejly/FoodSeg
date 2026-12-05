#!/usr/bin/env python3
"""Stage K4, part D (1) and (2): writes results/par_kcal/frozen/FREEZE.json and inserts section 4 into docs/KCAL_STAGE.md.  Standard library only.

Run (from the worktree, through the wrapper), after every other file has been committed:
  run_py.sh scripti results/par_kcal/scripts/k4_write_freeze.py --schema-commit HASH --section4 /home/nate/data/foodseg_par/coord/kcal_freeze_4.md

FREEZE.json: version, the settings of section 4.1 (mode dsh, lookup E0 primary and E1 secondary, level 0.8, the six half-widths, t2 and s2), the header line and the commit of
the schema file of MAIN's branch, the frozen pipeline's fingerprint and data hashes as recorded by stage K0a (results/par_kcal/k0a/gates.json; the scorer compares them with the
live ones), and `files`: the sha256 of every file the scoring depends on.  The scorer refuses to run when one of them differs.
The document: the text of the planner's freeze section is inserted VERBATIM immediately before the heading "## Amendments"; everything else stays byte-identical (checked here by
removing the inserted block again).  The script refuses to run twice (FREEZE.json or section 4 already present).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results" / "par_kcal"
FREEZE = RES / "frozen" / "FREEZE.json"
DOC = ROOT / "docs" / "KCAL_STAGE.md"
ARM_HEADER = "scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name"
FILES = ["pipeline/eval/par_kcal_truth.py", "pipeline/eval/par_kcal_rows.py", "pipeline/eval/par_kcal_est.py", "pipeline/eval/par_kcal_e100.py", "pipeline/eval/par_kcal_price.py",
         "pipeline/eval/par_kcal_heldout.py", "scripts/par_kcal_heldout.sh", "results/par_kcal/scripts/k4_indep.py", "results/par_kcal/frozen/table.json",
         "results/par_kcal/frozen/halfwidths.json", "results/par_kcal/frozen/resid_true_volume.csv", "results/par_kcal/frozen/vol_logerr_dev.csv",
         "results/par_kcal/frozen/heldout_ids.json", "results/poolwide/v2/pool_v2_index.jsonl", "results/poolwide/v2/SPLIT_v2.json", "results/par_kcal/inputs/easy_split_v2.tsv",
         "results/par_kcal/inputs/test_raw_categories.json"]


def sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema-commit", required=True)
    ap.add_argument("--section4", required=True)
    a = ap.parse_args()
    if FREEZE.exists():
        raise SystemExit("FREEZE.json exists already: nothing is written twice")
    if len(a.schema_commit) != 40 or any(c not in "0123456789abcdef" for c in a.schema_commit):
        raise SystemExit("--schema-commit must be a full 40-digit commit hash")
    hw = json.loads((RES / "frozen" / "halfwidths.json").read_text())
    table = json.loads((RES / "frozen" / "table.json").read_text())
    k0a = json.loads((RES / "k0a" / "gates.json").read_text())
    if not (k0a["fingerprint"].get("match") and k0a["hash_checks_all_match"]):
        raise SystemExit("stage K0a recorded a pipeline or data mismatch")
    record = {
        "version": "par_kcal freeze v1 (track PAR/kcal, docs/KCAL_STAGE.md section 4)",
        "meaning": "The commit that adds this file together with section 4 of docs/KCAL_STAGE.md is the freeze commit of track PAR/kcal, made before any held-out weight or TEST row was read. "
                   "The scorer pipeline/eval/par_kcal_heldout.py refuses to run when one of the files below differs from its sha256.",
        "settings": {"function": "pipeline/eval/par_kcal_price.py price(name, volume_ml, table, mode='dsh') with the table results/par_kcal/frozen/table.json",
                     "mode": "dsh", "secondary_modes": ["d", "s"], "lookup_primary": "E0", "lookup_secondary": "E1", "level": hw["level"],
                     "half_widths": {k: v["h"] for k, v in sorted(hw["half_widths"].items())}, "half_width_rule": hw["rule"], "t2": table["t2"], "s2": table["s2"],
                     "table_rows": len(table["rows"]), "table_objects": table["n_objects"],
                     "bootstrap": {"B": 10000, "seed": 20261205, "unit": "family (SPLIT_v2.json map)", "interval": "95 % percentile", "fresh_generator_per_cell": True},
                     "family_threshold_for_a_word": 5, "arms": ["C1", "C2", "R0", "R1"], "primary_arm": "C1", "rung": "B", "capture": "T0", "sensors": ["ip", "v3b"],
                     "masks": ["gt", "sam"], "primary_masks": "gt"},
        "arm_volume_schema": {"header_line": ARM_HEADER, "schema_file": "results/voldial/test/arm_volumes_schema.md", "branch": "worktree-state-of-work-and-fixes",
                              "last_commit_touching_the_schema_file": a.schema_commit},
        "pipeline": {"fingerprint": k0a["fingerprint"]["expected"], "data_sha256": {h["path"]: h["expected_sha256"] for h in k0a["hash_checks"]},
                     "recorded_by": "results/par_kcal/k0a/gates.json (stage K0a); the scorer compares both with the live pipeline"},
        "files": {rel: sha(ROOT / rel) for rel in sorted(FILES)},
    }
    section = Path(a.section4).read_bytes()
    old = DOC.read_bytes()
    marker = b"\n## Amendments\n"
    if old.count(marker) != 1:
        raise SystemExit("the heading '## Amendments' must occur exactly once")
    if b"## 4. Freeze" in old:
        raise SystemExit("section 4 is already in the document")
    if not section.startswith(b"## 4. Freeze") or not section.endswith(b"\n"):
        raise SystemExit("the section 4 file does not look like the planner's text")
    i = old.index(marker) + 1                                   # the position of '## Amendments'
    new = old[:i] + section + b"\n" + old[i:]
    assert new.replace(section + b"\n", b"", 1) == old           # everything else is byte-identical
    FREEZE.write_text(json.dumps(record, indent=1) + "\n")
    DOC.write_bytes(new)
    print(f"FREEZE.json written ({len(record['files'])} files); section 4 inserted before '## Amendments' ({len(section)} bytes verbatim)")
    print("sha256 FREEZE.json", sha(FREEZE))
    print("sha256 section 4 text", hashlib.sha256(section).hexdigest())
    print("sha256 docs/KCAL_STAGE.md before", hashlib.sha256(old).hexdigest(), "after", hashlib.sha256(new).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
