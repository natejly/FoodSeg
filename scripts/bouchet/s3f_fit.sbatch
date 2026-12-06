#!/bin/bash
#SBATCH --job-name=s3f_fit
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/stage2/logs/%x-%A_%a.out
# One task of an array of stage 2 of track MAIN/s3dfit (docs/S3D_FIT.md A3.1: CPU tasks on the cluster, in the environment that computed section 1), ONE core, single-threaded BLAS.  Env (set by s3f_fit_submit.sh,
# --export=ALL): CODE (a tree deployed by s3f_fit_deploy.sh), KIND, NSHARD (the array size), EXTRA (optional, appended to the command: the selectors --only TAGS / --scenes a,b / --limit N), LIST (tests, mutants: a file with one
# item per line).  KIND:
#   gate    tools.s3f_smoke --gate-rel 1e-9 on shard IDX/NSHARD of the 92 (scene, mask source) groups of the 276 DEV cells: E0 for every cell, E0i for every eighth, against the committed stage-1a values (A3.1 (a));
#           exit 3 = the gate is closed: the fit array has `--dependency=afterok` on this array, so the batch stops
#   vsil    eval.s3f_vsil run (the V_sil oracle cells), shard IDX/NSHARD of the 92 groups        q6   eval.s3f_q6 run, shard IDX/NSHARD of the 46 scenes
#   fits    eval.s3f_fitrun run (TRUE x FIT and SAM x FIT on the 276 DEV cells with results/s3dfit/stage2/fit_specs.json, stage 2b ONLY, after the freeze commit), shard IDX/NSHARD of the 92 groups
#   tests   pytest on the file in line IDX+1 of LIST                                             mutants   tools.s3f_mutants --only <ids in line IDX+1 of LIST> (a part file of $O/mut)
# Input root = $S (the cluster paths of the cells files are read as they are); every output below $S/s3dfit/stage2/<kind>.  The job exit code is the command's.
#   sbatch --export=ALL --array=0-91 --job-name=s3f_gate $CODE/scripts/bouchet/s3f_fit.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; KIND=${KIND:?}; N=${NSHARD:?}; IDX=${SLURM_ARRAY_TASK_ID:?}; EXTRA=${EXTRA:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
# `$P/envs/thesis` has no scikit-image (the marching cubes of the true mesh in TRUE x FIT, eval.s3f_core.true_mesh, needs it): scikit-image 0.25.2 and its missing dependencies lazy_loader, imageio, tifffile were unpacked from their wheels
# into $S/s3dfit/stage2/pylib (a copy of the stage-1c worker's $S/s3dfit/synth_cl/pylib; nothing else is in it, so no package of the environment is shadowed); it comes LAST on the path
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/pipeline:$CODE:$S/s3dfit/stage2/pylib
O=$S/s3dfit/stage2
mkdir -p $O/$KIND; cd $CODE || exit 2
CELLS=results/s3dfit/stage2/cells_dev_fit.tsv; CELLS_T0=results/s3deasy/inputs/cells_stock_T0.tsv
case "$KIND" in
  gate)    CMD="python -u -m tools.s3f_smoke --cells $CELLS --root $S --out $O/gate --workers 1 --shard $IDX/$N --gate-rel 1e-9 --committed results/s3deasy/item_rows.csv --extent-rows results/s3dfit/ceil/extent_rows.csv $EXTRA" ;;
  vsil)    CMD="python -u -m eval.s3f_vsil run --cells $CELLS_T0 --root $S --out $O/vsil --workers 1 --shard $IDX/$N $EXTRA" ;;
  q6)      CMD="python -u -m eval.s3f_q6 run --cells $CELLS_T0 --root $S --out $O/q6 --workers 1 --shard $IDX/$N $EXTRA" ;;
  fits)    CMD="python -u -m eval.s3f_fitrun run --cells $CELLS --root $S --out $O/fits --specs results/s3dfit/stage2/fit_specs.json --workers 1 --shard $IDX/$N $EXTRA" ;;
  tests)   F=$(sed -n "$((IDX + 1))p" "${LIST:?}"); CMD="python -m pytest -q -p no:cacheprovider $F" ;;
  mutants) IDS=$(sed -n "$((IDX + 1))p" "${LIST:?}"); CMD="python -u -m tools.s3f_mutants --only $IDS --out $O/mut/part_$IDX.json" ;;
  *) echo "unknown KIND $KIND"; exit 2 ;;
esac
echo "$(date -Is) s3f_fit start kind $KIND task $IDX/$N host $(hostname) job ${SLURM_JOB_ID}_${IDX} code $(cat $CODE/COMMIT) python $(python -c 'import sys; print(sys.version.split()[0])') mem ${SLURM_MEM_PER_NODE:-?}M"
echo "cmd: $CMD"
S0=$(date +%s)
eval "$CMD"
RC=$?
echo "$(date -Is) s3f_fit end kind $KIND task $IDX/$N job ${SLURM_JOB_ID}_${IDX} rc=$RC wall $(( $(date +%s) - S0 ))s" | tee -a $O/STATUS.log
exit $RC
