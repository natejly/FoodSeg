#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --job-name=lowring_vol
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study (docs/LOW_RING.md): eval.lowring_run (= eval.surfbias_run with the spec-based GT poses at P / NP; GT masks, oracle names, learned correction OFF) on one shard of the scene list of every arm.
#   env: CODE (scripts/bouchet/lowring_deploy.sh), ARMS ("T0 T1 ..." = result tags), LISTS (dir with <tag>.txt: lines  <tag><TAB><scan dir>), OUT (default $S/lowring/out), RUNGS (default B,P,NP), NSH (shards = array size),
#        EXTRA (optional extra eval.lowring_run arguments for ALL tags of this submission, e.g. "--arm oracle_s" for the <arm>_so family or "--vote-frac 0" for <arm>_v2)
#   submit: export CODE=... ARMS="T0 T2" LISTS=$S/lowring/lists NSH=40; sbatch --array=0-39%10 --export=ALL scripts/bouchet/lowring_vol.sbatch
# Status goes to $S/lowring/STATUS.md (scratch; the project file quota is nearly full).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:?}; LISTS=${LISTS:?}; OUT=${OUT:-$S/lowring/out}; RUNGS=${RUNGS:-B,P,NP}; NSH=${NSH:?}; K=${SLURM_ARRAY_TASK_ID:-0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
rc=0; S0=$(date +%s)
for ARM in $ARMS; do
  python -u -m eval.lowring_run --list $LISTS/$ARM.txt --out $OUT --tag $ARM --rungs $RUNGS --shard $K --nshards $NSH ${EXTRA:-} || rc=$?
done
echo "$(date -Is) lowring_vol job ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS] rungs $RUNGS" >> $S/lowring/STATUS.md
exit $rc
