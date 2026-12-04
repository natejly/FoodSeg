#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --job-name=rmask_misc
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realmask/logs/%x-%A_%a.out
# MAIN/realmask: raw-detection comparison of the dumps (eval.rmask_dumpcmp), one scan per array task.  env: CODE  ROOT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ROOT=${ROOT:?}
SC=(20261017_212836_scan 20261017_213105_scan); SCAN=${SC[$SLURM_ARRAY_TASK_ID]}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
python -u -m eval.rmask_dumpcmp --scan $SCAN --new $ROOT/dump2/$SCAN.npz --old $S/frozen/real/dump/R/$SCAN.npz --out $ROOT/dumpcmp/$SCAN.json
