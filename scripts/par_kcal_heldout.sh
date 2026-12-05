#!/bin/bash
# The ONE held-out scoring of track PAR/kcal (docs/KCAL_STAGE.md section 4.4), on a checkout of the freeze commit.
#
#   scripts/par_kcal_heldout.sh <freeze commit hash> <test_arm_volumes.csv> <dev_arm_volumes.csv> [<out dir>]
#
# Run it only after (1) the freeze commit hash is logged in COORDINATION.md and (2) MAIN's log says "TEST rows committed".
# What it does: finds the repository root from its own location; sets PYTHONPATH to the root and root/pipeline; uses the python of $PAR_KCAL_PY
# (default /home/nate/venvs/foodseg-cls/bin/python); makes sure the frozen nutrition and density code finds its tables (gitignored data/: symbolic links to
# ${PAR_KCAL_DATA:-/home/nate/Thesis/data}/{density,fndds,nutrition_local.csv} when missing); verifies results/par_kcal/frozen/FREEZE.json against the files;
# runs the scorer in real mode (needs --event; the freeze commit is recorded in the outputs and compared with the commit that last touched FREEZE.json);
# runs the independent check (standard library only); prints the sha256 of every output file.  Default output directory: results/par_kcal/heldout/.
# run.json carries the time of the run: compare the sha256 of every other file when a second checkout re-runs this.
#
# Rehearsal on development stand-ins only (never a held-out number): PAR_KCAL_DRY=1 scripts/par_kcal_heldout.sh - - <dev_arm_volumes.csv> <out dir>
set -euo pipefail

if [ "$#" -lt 3 ] || [ "$#" -gt 4 ]; then
    echo "usage: $0 <freeze commit hash> <test_arm_volumes.csv> <dev_arm_volumes.csv> [<out dir>]" >&2
    exit 2
fi
FREEZE_COMMIT="$1"
TEST_ROWS="$2"
DEV_ROWS="$(realpath "$3")"
OUT=""
if [ "$#" -eq 4 ]; then
    OUT="$(realpath -m "$4")"
fi
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/pipeline"
PY="${PAR_KCAL_PY:-/home/nate/venvs/foodseg-cls/bin/python}"
DATA="${PAR_KCAL_DATA:-/home/nate/Thesis/data}"
if [ ! -x "$PY" ]; then
    echo "python not found: $PY (set PAR_KCAL_PY)" >&2
    exit 2
fi
mkdir -p "$ROOT/data"
for item in density fndds nutrition_local.csv; do
    if [ ! -e "$ROOT/data/$item" ]; then
        if [ ! -e "$DATA/$item" ]; then
            echo "missing data: $DATA/$item (set PAR_KCAL_DATA)" >&2
            exit 2
        fi
        ln -s "$DATA/$item" "$ROOT/data/$item"
        echo "linked data/$item -> $DATA/$item"
    fi
done
OUTDIR="${OUT:-$ROOT/results/par_kcal/heldout}"

if [ "${PAR_KCAL_DRY:-0}" = "1" ]; then
    echo "REHEARSAL on development stand-ins (PAR_KCAL_DRY=1): not the held-out scoring"
    args=(run --dry-run-dev --dev-rows "$DEV_ROWS" --out "$OUTDIR" --gates-out "$OUTDIR/dryrun_gates.json")
else
    TEST_ROWS="$(realpath "$TEST_ROWS")"
    "$PY" -m eval.par_kcal_heldout verify
    args=(run --event --freeze-commit "$FREEZE_COMMIT" --test-rows "$TEST_ROWS" --dev-rows "$DEV_ROWS")
    if [ -n "$OUT" ]; then
        args+=(--out "$OUT")
    fi
fi
"$PY" -m eval.par_kcal_heldout "${args[@]}"
"$PY" -I "$ROOT/results/par_kcal/scripts/k4_indep.py" --out "$OUTDIR" --root "$ROOT"
echo "sha256 of every output file in $OUTDIR (run.json carries the time and is not comparable):"
find "$OUTDIR" -maxdepth 1 -type f | LC_ALL=C sort | xargs sha256sum
