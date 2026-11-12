#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_v4/logs/%x-%A_%a.out
# KIND=gt: rungs R2,R2n,R2m on GT masks; KIND=sam: R2,R2m on SAM 3 masks (sam_v4).  Bulk output on scratch; this shard removes its own per-scene work dirs afterwards.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_v4; REPO=$ROOT/code; O=$HOME/scratch_cpsc4900/cpsc4900_njl36/resume_v4_out/${KIND:?}
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
mapfile -t SC < <(ls -d $P/data/synth/nvpilot_v4_test/test/scans/s* | grep -v '\.tmp$' | awk -v n=25 -v t=${SLURM_ARRAY_TASK_ID} 'NR%n==t')
if [ "$KIND" = gt ]; then X="--rungs R2,R2n,R2m"; else X="--sam-masks $P/resume_synthstack/out/sam_v4/scans --sam-rungs R2,R2m"; fi
python -u -m eval.final_synth_run "${SC[@]}" --out $O $X || true
for s in "${SC[@]}"; do rm -rf $O/scans/$(basename $s); done
