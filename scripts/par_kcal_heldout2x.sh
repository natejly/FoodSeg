#!/bin/bash
# The path tests and the leave-one-object-out endpoint Q2x of track PAR/kcal (docs/KCAL_STAGE.md amendments A5.1 and A5.2), next to the ONE scoring of A5 (scripts/par_kcal_heldout2.sh, unchanged).
#
#   scripts/par_kcal_heldout2x.sh dry243 [<out dir>]                   the scorer's code path on the 243 objects of version 2's universe (path test, not a result);
#                                                                      default output: results/par_kcal/heldout2/dryrun243/
#   scripts/par_kcal_heldout2x.sh loo-dry [<out dir>]                  Q2x on the 243 development objects, training = the 243 (path test, not a result): reproduces the leave-one-out
#                                                                      columns of results/par_kcal/v2/resid_true_volume.csv and the rows of results/par_kcal/v2/table.json; then the
#                                                                      independent recomputation k9x_indep.py; default output: results/par_kcal/heldout2/loo_dry243/
#   scripts/par_kcal_heldout2x.sh gates <dry243|loo-dry> [<dir>] [<scratch dir>]
#                                                                      the gates of a dry mode (batch commands, independent recomputation and a changed copy, second run, ledger, status table,
#                                                                      verify commands, the reproductions of loo-dry) -> <dir>/gates.json and <dir>/evidence/
#   scripts/par_kcal_heldout2x.sh score <commit hash> [<out base>]     REAL (once, needs results/par_kcal/heldout2/GO.txt, which the planner writes), in this order:
#                                                                      1. the guards of Q2x only (no pool access, nothing written), so that a refusal of the new module cannot leave A5 done and Q2x refused;
#                                                                      2. the declared scoring of A5, unchanged: scripts/par_kcal_heldout2.sh score <commit> [<out base>]; the run stops here, with its exit status, if it fails;
#                                                                      3. the endpoint Q2x (par_kcal_heldout2x loo-score) into <out base>/loo/, under the same GO.txt and the same commit;
#                                                                      4. the independent recomputation results/par_kcal/scripts/k9x_indep.py on <out base>/loo/ (python -I, standard library only);
#                                                                      5. the sha256 of every output file.  Default <out base>: results/par_kcal/heldout2/ (the second run for the hash comparison: give a scratch directory).
#   scripts/par_kcal_heldout2x.sh loo-only <commit hash> [<out base>]  ONLY steps 3 to 5, and only when the A5 outputs already exist in <out base> (SHA256SUMS.txt): to repeat the endpoint after
#                                                                      a stop of step 3 that wrote no output (a ValueError of the table builder prints "stopped: ... no output written").
# <commit hash>: the commit that holds the scorer, both runners, the id list, this module and the independent checks (logged in COORDINATION.md before the run).
# Same environment handling as scripts/par_kcal_heldout2.sh: PYTHONPATH = root and root/pipeline; python of $PAR_KCAL_PY (default /home/nate/venvs/foodseg-cls/bin/python); the gitignored data/ tables are
# linked from ${PAR_KCAL_DATA:-/home/nate/Thesis/data} when missing; at most 2 BLAS threads.
set -euo pipefail

USAGE="usage: $0 dry243 [<out dir>] | $0 loo-dry [<out dir>] | $0 gates <dry243|loo-dry> [<dir>] [<scratch dir>] | $0 score <commit hash> [<out base>] | $0 loo-only <commit hash> [<out base>]"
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
    loo-dry)
        if [ "$#" -gt 2 ]; then echo "$USAGE" >&2; exit 2; fi
        OUT=""
        if [ "$#" -eq 2 ]; then OUT="$(realpath -m "$2")"; fi
        "$PY" -m eval.par_kcal_heldout verify || exit 2
        "$PY" -m eval.par_kcal_v2 verify || exit 2
        args=(loo-dry)
        if [ -n "$OUT" ]; then args+=(--out "$OUT"); fi
        "$PY" -m eval.par_kcal_heldout2x "${args[@]}"
        OUTDIR="${OUT:-$ROOT/results/par_kcal/heldout2/loo_dry243}"
        "$PY" -I "$ROOT/results/par_kcal/scripts/k9x_indep.py" --dir "$OUTDIR" --root "$ROOT"     # independent recomputation (standard library only): every leave-one-out table, cell, pair and coverage row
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
    score|loo-only)
        if [ "$#" -lt 2 ] || [ "$#" -gt 3 ]; then echo "$USAGE" >&2; exit 2; fi
        COMMIT="$2"
        BASE="$ROOT/results/par_kcal/heldout2"
        GIVEN=""
        if [ "$#" -eq 3 ]; then BASE="$(realpath -m "$3")"; GIVEN="$BASE"; fi
        LOODIR="$BASE/loo"
        "$PY" -m eval.par_kcal_heldout verify || exit 2
        "$PY" -m eval.par_kcal_v2 verify || exit 2
        if [ "$MODE" = "score" ]; then
            "$PY" -m eval.par_kcal_heldout2x loo-score --commit "$COMMIT" --preflight --out "$LOODIR" --a5-dir "$BASE" || exit 2        # 1. the guards of Q2x, before anything is scored
            if [ -n "$GIVEN" ]; then
                "$ROOT/scripts/par_kcal_heldout2.sh" score "$COMMIT" "$GIVEN"                                                          # 2. the declared scoring of A5, unchanged (stops this script if it fails)
            else
                "$ROOT/scripts/par_kcal_heldout2.sh" score "$COMMIT"
            fi
        elif [ ! -f "$BASE/SHA256SUMS.txt" ]; then
            echo "loo-only needs the outputs of the scoring of A5 in $BASE (SHA256SUMS.txt is missing)" >&2
            exit 2
        fi
        "$PY" -m eval.par_kcal_heldout2x loo-score --commit "$COMMIT" --out "$LOODIR" --a5-dir "$BASE"                                 # 3. the endpoint Q2x
        "$PY" -I "$ROOT/results/par_kcal/scripts/k9x_indep.py" --dir "$LOODIR" --root "$ROOT"                                           # 4. independent recomputation
        echo "sha256 of every output file in $LOODIR (SHA256SUMS.txt):"                                                               # 5.
        cat "$LOODIR/SHA256SUMS.txt"
        ;;
    *)
        echo "$USAGE" >&2
        exit 2
        ;;
esac
