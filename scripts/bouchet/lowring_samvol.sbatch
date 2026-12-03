#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --job-name=lowring_samvol
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%A_%a.out
# Low-ring study secondary (docs/LOW_RING.md section 0.8): the SAM-mask replay of run_meal (eval.volseg_run --masks sam, rung B, learned correction OFF, arm C1: covote linker, merge none, columns) on the SAM 3 dumps of each arm.
#   env: CODE, ARMS, LISTS (dir with <arm>_sam.txt), DUMPS (dump root: <arm>/segbench/<scene>.npz), OUT (default $S/lowring/vol_sam), NSH (shards = array size)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:?}; LISTS=${LISTS:?}; DUMPS=${DUMPS:?}; OUT=${OUT:-$S/lowring/vol_sam}; NSH=${NSH:?}; K=${SLURM_ARRAY_TASK_ID:-0}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
rc=0; S0=$(date +%s)
for ARM in $ARMS; do
  python -u -m eval.volseg_run --list $LISTS/${ARM}_sam.txt --out $OUT --rungs B --masks sam --dump $DUMPS/$ARM --tag sam_$ARM --shard $K --nshards $NSH || rc=$?
done
echo "$(date -Is) lowring_samvol job ${SLURM_JOB_ID:-}_${K} rc=$rc wall $(( $(date +%s) - S0 ))s arms [$ARMS]" >> $S/lowring/STATUS.md
exit $rc
