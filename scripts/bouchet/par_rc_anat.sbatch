#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=12G
#SBATCH --time=01:00:00
#SBATCH --nice=2000
#SBATCH --job-name=par_rc_anat
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/rc/logs/%x-%A_%a.out
# Stage 2a of track PAR/recon (docs/RECON_ANATOMY.md): the anatomy of the short extents.  CPU only, no GPU, no SAM 3D run.  Array task K takes the scenes [K::NSH] of the sorted scene list of the T0 cells file
# (NSH = 46 gives one DEV scene per task) and, for each, the declared cells (GT masks at rungs B and NP, the chain's masks at rung B; sensors ip and v3b), through MAIN's code path imported from the deployed copy
# of MAIN's commit 505ec6de ($MAIN, `pipeline` only; the deploy script scripts/bouchet/par_rc_deploy.sh).  One JSON per cell under $OUT/cells/<celltag>/<scene>.json (a finished cell is skipped, so a task can be
# resubmitted), failures under $OUT/_errors.  Reads, read-only: $S/s3deasy/{stock, views} (DEV) and the DEV scene folders named in the cells file.  Writes only under $S/par/rc.
#   env (export, then --export=ALL; comma lists break --export=a=b,...):  CODE (deployed code dir with par_rc_anatomy.py and COMMIT);  MAIN (deployed MAIN tree);
#        optional:  OUT (default $S/par/rc/out; must be under $S/par/rc);  CELLS (default $S/par/rc/inputs/cells_stock_T0.tsv);  NSH (default 46)
#   exit: 0 ok | 1 a cell failed (see $OUT/_errors) | 3 refused | 4 leak guard stopped the task
#   status line: $S/par/rc/STATUS.md;  logs: $S/par/rc/logs
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MAIN=${MAIN:?}; OUT=${OUT:-$S/par/rc/out}; CELLS=${CELLS:-$S/par/rc/inputs/cells_stock_T0.tsv}; NSH=${NSH:-46}
K=${SLURM_ARRAY_TASK_ID:-0}; JID=${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-0}}
case "$OUT" in "$S"/par/rc/*) ;; *) echo "REFUSED: OUT=$OUT is not under $S/par/rc"; exit 3 ;; esac
[ -s "$CELLS" ] && [ -s "$CODE/par_rc_anatomy.py" ] && [ -s "$CODE/COMMIT" ] && [ -d "$MAIN/pipeline" ] || { echo "REFUSED: missing CELLS=$CELLS, CODE=$CODE or MAIN=$MAIN"; exit 3; }
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=$MAIN/pipeline
mkdir -p $OUT $S/par/rc/logs
cd $MAIN/pipeline
S0=$(date +%s)
python -u $CODE/par_rc_anatomy.py run --cells $CELLS --stock $S/s3deasy/stock --views $S/s3deasy/views --out $OUT --shard $K/$NSH --code-commit-file $CODE/COMMIT < /dev/null
rc=$?
echo "$(date -Is) par_rc_anat job ${SLURM_JOB_NAME:-par_rc_anat}/${JID}_${K} shard $K/$NSH out $OUT code $(cat $CODE/COMMIT) rc=$rc wall $(( $(date +%s) - S0 ))s" >> $S/par/rc/STATUS.md
exit $rc
