#!/bin/bash
# Local runs of track MAIN/s3dfit stage 2 (the owner's rule of 14:15 CST: CPU-only work runs on this machine, not on the cluster).  Every cluster input is read from the READ-ONLY mirror below ONE root
# ($S3F_ROOT, default /home/nate/data/foodseg_main/mirror; see /home/nate/data/foodseg_main/s3dfit/DEV_INPUTS.txt); outputs go below $W (not under git).  Everything runs under nice, resumable.
#   bash scripts/s3f_run_local.sh q6    [extra args]     Q6, 368 cells of the cells file, 46 scenes as units        (WORKERS default 4)
#   bash scripts/s3f_run_local.sh vsil  [extra args]     the V_sil oracle cells, 276 cells in 92 groups             (WORKERS default 4)
#   bash scripts/s3f_run_local.sh fits  [extra args]     the DEV fits (stage 2b ONLY, after the methods freeze)     (WORKERS default 20)
#   bash scripts/s3f_run_local.sh gates | rows           the gates / the rows of the DEV fits                       (stage 2b)
#   bash scripts/s3f_run_local.sh q6-tables | vsil-rows | vsil-tables | prune                                         (stage 2a, after the runs)
#   bash scripts/s3f_run_local.sh gates-run2 | rows-run2   the gates / the rows of RUN 2 (docs/S3D_FIT.md A4, stage 2d), read from the fetched run-2 folders $W/fits_run2 (never run 1's $W/fits): `gates-run2` writes
#                                                          results/s3dfit/stage2/fit_gates_run2.json (exit code 6 = a gate of A4 is closed: tell the planner before anything is committed), `rows-run2` writes $W/run2_rows
# Extra args go to the module (--only TAGS, --scenes a,b, --limit N, --workers N, --nice N).  Run from the repository root.
# The pooled commands (q6, vsil, fits) run under `nice -n 10` and pass `--nice 0` to the module: its workers add `--nice` to the niceness they inherit, so the module's default of 10 would stack to 20 (= 19, a share
# of about 5 % instead of 13 % on the loaded machine of 2026-12-06).
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=pipeline:. OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
ROOT=${S3F_ROOT:-/home/nate/data/foodseg_main/mirror}
W=${S3F_OUT:-/home/nate/data/foodseg_main/s3dfit/stage2}
R=results/s3dfit/stage2
CELLS=results/s3deasy/inputs/cells_stock_T0.tsv
cmd=${1:?q6|vsil|fits|gates|rows|gates-run2|rows-run2|q6-tables|vsil-rows|vsil-tables|prune}; shift || true
case "$cmd" in
  q6)          exec nice -n 10 python3 -u -m eval.s3f_q6 run --cells $CELLS --root "$ROOT" --out "$W/q6" --workers "${WORKERS:-4}" --nice 0 "$@" ;;
  q6-tables)   exec python3 -u -m eval.s3f_q6 tables --out "$W/q6" --item-rows results/s3deasy/item_rows.csv --rows-out $R "$@" ;;
  vsil)        exec nice -n 10 python3 -u -m eval.s3f_vsil run --cells $CELLS --root "$ROOT" --out "$W/vsil" --workers "${WORKERS:-4}" --nice 0 "$@" ;;
  vsil-rows)   exec python3 -u -m eval.s3f_vsil rows --cells $CELLS --root "$ROOT" --out "$W/vsil" --item-rows results/s3deasy/item_rows.csv --rows-out $R "$@" ;;
  vsil-tables) exec python3 -u -m eval.s3f_vsil tables --rows-out $R --ceil results/s3dfit/ceil "$@" ;;
  prune)       exec python3 -u -m eval.s3f_vsil prune --rows-out $R --ceil results/s3dfit/ceil "$@" ;;
  fits)        exec nice -n 10 python3 -u -m eval.s3f_fitrun run --cells $R/cells_dev_fit.tsv --root "$ROOT" --out "$W/fits" --specs $R/fit_specs.json --workers "${WORKERS:-20}" --nice 0 "$@" ;;
  gates)       exec python3 -u -m eval.s3f_rows gates --cells $R/cells_dev_fit.tsv --root "$ROOT" --out "$W/fits" --rows-out $R "$@" ;;
  rows)        exec python3 -u -m eval.s3f_rows rows --cells $R/cells_dev_fit.tsv --root "$ROOT" --out "$W/fits" --rows-out $R "$@" ;;
  gates-run2)  exec python3 -u -m eval.s3f_gates2b --run2 --cells $R/cells_dev_fit.tsv --root "$ROOT" --out "$W/fits_run2" --rows-out $R --shape-input $R/shape_input.json --submitted "$W/logs_cluster_run2/run2_submitted_fits.json" --run1 "$W/fits" --gate-summary $R/gate_summary_run2.json --gates-name fit_gates_run2.json --label "RUN 2: SAM x FIT on the corrected single-wall shape input (A4)" "$@" ;;
  rows-run2)   exec python3 -u -m eval.s3f_rows rows --cells $R/cells_dev_fit.tsv --root "$ROOT" --out "$W/fits_run2" --rows-out "$W/run2_rows" "$@" ;;
  *) echo "unknown command $cmd" >&2; exit 2 ;;
esac
