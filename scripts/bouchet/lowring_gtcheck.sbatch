#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:40:00
#SBATCH --job-name=lowring_gtcheck
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lowring/logs/%x-%j.out
# Low-ring study GT-pose gate (docs/LOW_RING.md 0.6.3): spec-based GT vs the harness reconstruction for every scan of the arms in $ARMS (max translation m / rotation deg, exported drift).  env: CODE, ARMS, ARMROOT, OUT
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; ARMS=${ARMS:?}; ARMROOT=${ARMROOT:-$S/lowring/arms}; OUT=${OUT:-$S/lowring/gtcheck}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; mkdir -p $OUT
for ARM in $ARMS; do
  python -m eval.lowring_run --check $(ls -d $ARMROOT/$ARM/scans/s9* | while read d; do [ -f $d/gt.json ] && echo $d; done) > $OUT/$ARM.json; echo "$ARM rc=$?"
done
