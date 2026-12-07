#!/bin/bash
#SBATCH --job-name=s3f2_fit
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/stage2/logs_run2/%x-%A_%a.out
# One task of an array of RUN 2 of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md amendment A4, stage 2d): the DEV fits SAM x FIT with the corrected single-wall shape input of E0i, R7 and R8
# (results/s3dfit/stage2/shape_input.json), in the environment that computed section 1 (A3.1).  A copy of s3f_fit.sbatch (run 1) with its OWN output and log folders: nothing is ever written below run 1's folders
# ($S/s3dfit/stage2/{fits,logs,gate,tests,mut,STATUS.log}).  ONE core, single-threaded BLAS.  Env (set by s3f_fit2_submit.sh, --export=ALL): CODE (a tree deployed by s3f_fit2_deploy.sh), KIND, NSHARD (the array size),
# EXTRA (optional, appended to the runner's command: --only TAGS / --scenes a,b / --limit N), LIST (tests, mutants: a file with one item per line).  KIND and where it writes (all below $S/s3dfit/stage2):
#   gate     tools.s3f_smoke --gate-rel 1e-9 on shard IDX/NSHARD of the 92 (scene, mask source) groups: E0 for every cell, E0i for every eighth, against the committed stage-1a values (A3.1 (a), gate (e) of A4);
#            -> gate_run2; exit 3 = the gate is closed (the fit array has `--dependency=afterok`, so the batch stops)
#   fits     eval.s3f_fitrun run --no-truefit (SAM x FIT only) with the corrected shape input, shard IDX/NSHARD of the 92 groups -> fits_run2
#   tests    pytest on the file in line IDX+1 of LIST (-> tests_run2/list.txt; the logs are in logs_run2)       mutants   tools.s3f_mutants --only <ids in line IDX+1 of LIST> -> mut_run2/part_IDX.json
# Input root = $S (the cluster paths of the cells files are read as they are).  The job exit code is the command's.  Run 2 does not run TRUE x FIT: its rows of run 1 stand (A4 item 5).
#   sbatch --export=ALL --array=0-91 --job-name=s3f2_gate $CODE/scripts/bouchet/s3f_fit2.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; KIND=${KIND:?}; N=${NSHARD:?}; IDX=${SLURM_ARRAY_TASK_ID:?}; EXTRA=${EXTRA:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
# `$P/envs/thesis` has no scikit-image (the marching cubes of the corrected shape input and of the true mesh need it): the overlay of stage 2b (scikit-image 0.25.2 and its missing dependencies) is on the path, LAST
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/pipeline:$CODE:$S/s3dfit/stage2/pylib
O=$S/s3dfit/stage2
case "$KIND" in
  gate)    OUT=$O/gate_run2 ;;
  fits)    OUT=$O/fits_run2 ;;
  tests)   OUT=$O/tests_run2 ;;
  mutants) OUT=$O/mut_run2 ;;
  *) echo "unknown KIND $KIND (gate | fits | tests | mutants)"; exit 2 ;;
esac
# the guards against run 1's folders: every output folder of this script ends in _run2 (a run-1 name is refused), and the runner itself refuses a folder that holds a cell file without the shape-input tag
case "$OUT" in *_run2) ;; *) echo "refusing: output folder $OUT is not a run-2 folder"; exit 2 ;; esac
mkdir -p "$OUT" "$O/logs_run2"; cd "$CODE" || exit 2
CELLS=results/s3dfit/stage2/cells_dev_fit.tsv
case "$KIND" in
  gate)    CMD="python -u -m tools.s3f_smoke --cells $CELLS --root $S --out $OUT --workers 1 --shard $IDX/$N --gate-rel 1e-9 --committed results/s3deasy/item_rows.csv --extent-rows results/s3dfit/ceil/extent_rows.csv $EXTRA" ;;
  fits)    CMD="python -u -m eval.s3f_fitrun run --cells $CELLS --root $S --out $OUT --specs results/s3dfit/stage2/fit_specs.json --shape-input results/s3dfit/stage2/shape_input.json --no-truefit --workers 1 --shard $IDX/$N $EXTRA" ;;
  tests)   F=$(sed -n "$((IDX + 1))p" "${LIST:?}"); CMD="python -m pytest -q -p no:cacheprovider $F" ;;
  mutants) IDS=$(sed -n "$((IDX + 1))p" "${LIST:?}"); CMD="python -u -m tools.s3f_mutants --only $IDS --out $OUT/part_$IDX.json" ;;
esac
echo "$(date -Is) s3f2_fit start kind $KIND task $IDX/$N host $(hostname) job ${SLURM_JOB_ID}_${IDX} code $(cat $CODE/COMMIT) python $(python -c 'import sys; print(sys.version.split()[0])') mem ${SLURM_MEM_PER_NODE:-?}M out $OUT"
echo "cmd: $CMD"
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) s3f2_fit end kind $KIND task $IDX/$N job ${SLURM_JOB_ID}_${IDX} rc=$RC wall $(( $(date +%s) - S0 ))s" | tee -a $O/STATUS_run2.log
exit $RC
