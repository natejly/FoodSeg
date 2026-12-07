#!/bin/bash
# The ONE scoring of the frozen versions 1 and 2 of track PAR/kcal on the 102 held-out pool meshes that this track has never read (docs/KCAL_STAGE.md amendment A5),
# and its rehearsal on development stand-ins.
#
#   scripts/par_kcal_heldout2.sh score <commit hash> [<out dir>]     REAL scoring (once).  Refuses (exit status 2) unless results/par_kcal/heldout2/GO.txt exists, which the
#                                                                    planner writes with the owner's words and the time.  Default output: results/par_kcal/heldout2/
#   scripts/par_kcal_heldout2.sh dry-run [<out dir>]                 the same code path on the 59 stand-ins of heldout_ids.json (path test, not a result).
#                                                                    Default output: results/par_kcal/heldout2/dryrun/
#
# <commit hash>: the commit that holds the scorer, this runner, the id list and amendment A5 (logged in COORDINATION.md before the run); the scorer checks that it is HEAD or an
# ancestor of HEAD and that those files are unchanged in the working tree.
# What it does: finds the repository root from its own location; sets PYTHONPATH to the root and root/pipeline; uses the python of $PAR_KCAL_PY (default
# /home/nate/venvs/foodseg-cls/bin/python); links the gitignored data/ tables (density, fndds, nutrition_local.csv) from ${PAR_KCAL_DATA:-/home/nate/Thesis/data} when missing;
# verifies FREEZE.json (version 1) and FREEZE_V2.json (version 2) against the files and stops with status 2 if a hashed file differs; runs the scorer; prints the sha256 of every
# output file (SHA256SUMS.txt, written by the scorer: every file, run.json included, carries no clock, so a re-run on another checkout can be compared hash by hash).
set -euo pipefail

if [ "$#" -lt 1 ] || [ "$#" -gt 3 ]; then
    echo "usage: $0 score <commit hash> [<out dir>] | $0 dry-run [<out dir>]" >&2
    exit 2
fi
MODE="$1"
COMMIT=""
OUT=""
case "$MODE" in
    score)
        if [ "$#" -lt 2 ]; then
            echo "usage: $0 score <commit hash> [<out dir>]" >&2
            exit 2
        fi
        COMMIT="$2"
        if [ "$#" -eq 3 ]; then OUT="$(realpath -m "$3")"; fi
        ;;
    dry-run)
        if [ "$#" -ge 2 ]; then OUT="$(realpath -m "$2")"; fi
        ;;
    *)
        echo "usage: $0 score <commit hash> [<out dir>] | $0 dry-run [<out dir>]" >&2
        exit 2
        ;;
esac
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/pipeline"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-2}" OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-2}"      # a local run uses at most 2 threads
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

"$PY" -m eval.par_kcal_heldout verify || exit 2
"$PY" -m eval.par_kcal_v2 verify || exit 2

args=("$MODE")
if [ "$MODE" = "score" ]; then
    args+=(--commit "$COMMIT")
fi
if [ -n "$OUT" ]; then
    args+=(--out "$OUT")
fi
"$PY" -m eval.par_kcal_heldout2 "${args[@]}"
if [ "$MODE" = "score" ]; then
    OUTDIR="${OUT:-$ROOT/results/par_kcal/heldout2}"
else
    OUTDIR="${OUT:-$ROOT/results/par_kcal/heldout2/dryrun}"
fi
"$PY" -I "$ROOT/results/par_kcal/scripts/k9_indep.py" --dir "$OUTDIR" --root "$ROOT"      # independent recomputation (standard library only) of the point statistics
echo "sha256 of every output file in $OUTDIR (SHA256SUMS.txt):"
cat "$OUTDIR/SHA256SUMS.txt"
