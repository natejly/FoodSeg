#!/bin/bash
# The path tests and the leave-one-object-out endpoint Q2x of track PAR/kcal (docs/KCAL_STAGE.md amendments A5.1 and A5.2), next to the ONE scoring of A5 (scripts/par_kcal_heldout2.sh, unchanged).
#
#   scripts/par_kcal_heldout2x.sh dry243 [<out dir>]                   the scorer's code path on the 243 objects of version 2's universe (path test, not a result);
#                                                                      default output: results/par_kcal/heldout2/dryrun243/
#   scripts/par_kcal_heldout2x.sh gates <dry243|loo-dry> [<dir>] [<scratch dir>]
#                                                                      the gates of a dry mode (batch commands, independent recomputation and a changed copy, second run, ledger, status table,
#                                                                      verify commands) -> <dir>/gates.json and <dir>/evidence/
# Added by the part of this file that belongs to the endpoint Q2x:
#   scripts/par_kcal_heldout2x.sh loo-dry [<out dir>]                  Q2x on the 243 development objects, training = the 243 (path test, not a result); default output: .../loo_dry243/
#   scripts/par_kcal_heldout2x.sh score <commit hash> [<out dir>]      REAL (once, needs results/par_kcal/heldout2/GO.txt): first the declared scoring of A5 (scripts/par_kcal_heldout2.sh score <commit>,
#                                                                      unchanged), then, only if that succeeded, the endpoint Q2x into results/par_kcal/heldout2/loo/ under the same GO.txt and the same commit.
# <commit hash>: the commit that holds the scorer, both runners, the id list, this module and the independent checks (logged in COORDINATION.md before the run).
# Same environment handling as scripts/par_kcal_heldout2.sh: PYTHONPATH = root and root/pipeline; python of $PAR_KCAL_PY (default /home/nate/venvs/foodseg-cls/bin/python); the gitignored data/ tables are
# linked from ${PAR_KCAL_DATA:-/home/nate/Thesis/data} when missing; at most 2 BLAS threads.
set -euo pipefail

USAGE="usage: $0 dry243 [<out dir>] | $0 gates <dry243|loo-dry> [<dir>] [<scratch dir>] | $0 loo-dry [<out dir>] | $0 score <commit hash> [<out dir>]"
if [ "$#" -lt 1 ]; then
    echo "$USAGE" >&2
    exit 2
fi
MODE="$1"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT:$ROOT/pipeline"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-2}" OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-2}"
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

case "$MODE" in
    dry243)
        if [ "$#" -gt 2 ]; then echo "$USAGE" >&2; exit 2; fi
        OUT=""
        if [ "$#" -eq 2 ]; then OUT="$(realpath -m "$2")"; fi
        "$PY" -m eval.par_kcal_heldout verify || exit 2
        "$PY" -m eval.par_kcal_v2 verify || exit 2
        args=(dry243)
        if [ -n "$OUT" ]; then args+=(--out "$OUT"); fi
        "$PY" -m eval.par_kcal_heldout2x "${args[@]}"
        OUTDIR="${OUT:-$ROOT/results/par_kcal/heldout2/dryrun243}"
        "$PY" -I "$ROOT/results/par_kcal/scripts/k9_indep.py" --dir "$OUTDIR" --root "$ROOT"      # independent recomputation (standard library only) of the point statistics
        echo "sha256 of every output file in $OUTDIR (SHA256SUMS.txt):"
        cat "$OUTDIR/SHA256SUMS.txt"
        ;;
    gates)
        if [ "$#" -lt 2 ] || [ "$#" -gt 4 ]; then echo "$USAGE" >&2; exit 2; fi
        GMODE="$2"
        args=(gates --mode "$GMODE")
        if [ "$#" -ge 3 ]; then args+=(--dir "$(realpath -m "$3")"); fi
        if [ "$#" -ge 4 ]; then args+=(--scratch "$(realpath -m "$4")"); fi
        "$PY" -m eval.par_kcal_heldout2x "${args[@]}"
        ;;
    *)
        echo "$USAGE" >&2
        exit 2
        ;;
esac
