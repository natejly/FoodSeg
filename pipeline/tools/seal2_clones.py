"""CONFIRM-2: the generation chain scripts are CLONES of the nightgen2 chain that generated the first sealed set (docs/CONFIRM2_CAPTURE.md section 2).

`scripts/bouchet/c2_{lib.sh,gen.sbatch,fin.sbatch,ngctl.sh}` are produced from `scripts/bouchet/ng2_{lib.sh,worker.sbatch,fin.sbatch,ctl.sh}` by the exact text substitutions of `RULES` below (nothing else is changed: the generator
command, the QA gate, the finisher logic, the claim / retry / reap logic are the chain's own).  What the substitutions do: the chain's root `$S/nightgen2` becomes `$S/seal2/ng` (own queue, manifest, scenes, state), its plan directory
`$S/nightgen2/plan` becomes `$S/seal2/plan` (the CONFIRM-2 plan.json / queue.jsonl; the assets file is a copy of the first set's, same sha256), its logs go to `$S/seal2/logs`, the job names get the prefix `c2_`, the status line
file is `$S/seal2/STATUS_gen.md` (never `$P/poolwide/STATUS.md`), the one read of `$S/nightgen2/inputs/SPLIT_v1.json` becomes a read of the copy in the plan directory, and two defaults of the control script (target 270, deadline).
The originals are never written to.  `check` fails when a committed clone differs from what the rules produce; `tests/test_seal2_clones.py` runs it.

    python -m tools.seal2_clones write [--repo REPO]     (re-creates the four clones)
    python -m tools.seal2_clones check [--repo REPO]     (exit 1 and the differing file when a clone is not exactly original + rules)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HEADER = "# CONFIRM-2 clone of {orig} (tools/seal2_clones.py: the original text with the path / prefix substitutions of RULES, nothing else; checked by tests/test_seal2_clones.py)\n"

# original -> (clone, [(old, new, expected number of occurrences)])
RULES: dict[str, tuple[str, list[tuple[str, str, int]]]] = {
    "ng2_lib.sh": ("c2_lib.sh", [
        ("ND=$S/nightgen2${NG2_TAG:+/$NG2_TAG}", "ND=$S/seal2/ng${NG2_TAG:+/$NG2_TAG}", 1),
        ("PLAN=$S/nightgen2/plan", "PLAN=$S/seal2/plan", 1),
        ("LOGS=$S/nightgen2/logs", "LOGS=$S/seal2/logs", 1),
        ("STATUS=$P/poolwide/STATUS.md", "STATUS=$S/seal2/STATUS_gen.md", 1),
        ("PFX=ng2${NG2_TAG:+_$NG2_TAG}", "PFX=c2${NG2_TAG:+_$NG2_TAG}", 1),
        ('echo "$(date -Is) ng2 [${ROLE:-?}] $*" >> $STATUS', 'echo "$(date -Is) c2 [${ROLE:-?}] $*" >> $STATUS', 1),
    ]),
    "ng2_worker.sbatch": ("c2_gen.sbatch", [
        ("#SBATCH --job-name=ng2_gen", "#SBATCH --job-name=c2_gen", 1),
        ("#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2/logs/%x-%A_%a.out", "#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%A_%a.out", 1),
        ("source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2${NG2_TAG:+/$NG2_TAG}/config.env", "source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/ng${NG2_TAG:+/$NG2_TAG}/config.env", 1),
        ("source $CODE/scripts/bouchet/ng2_lib.sh", "source $CODE/scripts/bouchet/c2_lib.sh", 1),
    ]),
    "ng2_fin.sbatch": ("c2_fin.sbatch", [
        ("#SBATCH --job-name=ng2_fin", "#SBATCH --job-name=c2_fin", 1),
        ("#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2/logs/%x-%j.out", "#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out", 1),
        ("source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2${NG2_TAG:+/$NG2_TAG}/config.env", "source /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/ng${NG2_TAG:+/$NG2_TAG}/config.env", 1),
        ("source $CODE/scripts/bouchet/ng2_lib.sh", "source $CODE/scripts/bouchet/c2_lib.sh", 1),
        ("--export=ALL $CODE/scripts/bouchet/ng2_fin.sbatch", "--export=ALL $CODE/scripts/bouchet/c2_fin.sbatch", 1),
        ("--export=ALL $CODE/scripts/bouchet/ng2_worker.sbatch", "--export=ALL $CODE/scripts/bouchet/c2_gen.sbatch", 1),
        ("SPLITV1=$S/nightgen2/inputs/SPLIT_v1.json", "SPLITV1=$PLAN/SPLIT_v1.json", 1),
    ]),
    "ng2_ctl.sh": ("c2_ngctl.sh", [
        ("ND=$S/nightgen2${NG2_TAG:+/$NG2_TAG}; PFX=ng2${NG2_TAG:+_$NG2_TAG}", "ND=$S/seal2/ng${NG2_TAG:+/$NG2_TAG}; PFX=c2${NG2_TAG:+_$NG2_TAG}", 1),
        ("head -${DRY_N:-2} $S/nightgen2/plan/queue.jsonl > $ND/queue.jsonl", "head -${DRY_N:-2} $S/seal2/plan/queue.jsonl > $ND/queue.jsonl", 1),
        ("TARGET_CONFIRM=${TARGET_CONFIRM:-200}", "TARGET_CONFIRM=${TARGET_CONFIRM:-270}", 1),
        ('DEADLINE_EPOCH=$(date -d "${DL:-2026-12-07T09:00:00-05:00}" +%s)', 'DEADLINE_EPOCH=$(date -d "${DL:-2026-12-10T09:00:00-05:00}" +%s)', 1),
        ("$CODE_DIR/scripts/bouchet/ng2_worker.sbatch", "$CODE_DIR/scripts/bouchet/c2_gen.sbatch", 1),
        ("$CODE_DIR/scripts/bouchet/ng2_fin.sbatch", "$CODE_DIR/scripts/bouchet/c2_fin.sbatch", 1),
    ]),
}


def derive(orig_text: str, orig_name: str) -> str:
    """The clone text: the original with every rule applied (each rule must match exactly its expected number of times) behind a header line.  A shebang stays the first line."""
    clone, rules = RULES[orig_name]
    t = orig_text
    for old, new, n in rules:
        if t.count(old) != n:
            raise ValueError(f"{orig_name}: expected {n} occurrence(s) of {old!r}, found {t.count(old)}")
        t = t.replace(old, new)
    head = HEADER.format(orig=f"scripts/bouchet/{orig_name}")
    if t.startswith("#!"):
        first, rest = t.split("\n", 1)
        return first + "\n" + head + rest
    return head + t


def repo_root(arg) -> Path:
    return Path(arg) if arg else Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("write", "check"))
    ap.add_argument("--repo", default=None)
    a = ap.parse_args(argv)
    d = repo_root(a.repo) / "scripts" / "bouchet"
    bad = []
    for orig, (clone, _) in RULES.items():
        want = derive((d / orig).read_text(), orig)
        if a.cmd == "write":
            (d / clone).write_text(want)
            (d / clone).chmod((d / orig).stat().st_mode & 0o777)
            print("wrote", d / clone)
        elif not (d / clone).exists() or (d / clone).read_text() != want:
            bad.append(clone)
    if bad:
        print("DIFFERS FROM original + rules:", ", ".join(bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
