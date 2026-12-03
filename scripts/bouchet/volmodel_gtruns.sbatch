#!/bin/bash
#SBATCH --job-name=volmodel_gt
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volmodel/logs/%x-%A_%a.out
# run_meal on GT instance masks (merge none, oracle names; the same call as the stack's run_gt stage) for the held-out sets used by the volume-model study:
# MetaFood3D plated pilot (12), segbench QA-passing scenes (57, qa/passed.txt), synthetic v8 (150).  CPU, work-stealing over the list.  Export CODE (deployed tree).
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
OUT=$S/volmodel/gtruns; mkdir -p $OUT
LIST=$OUT/list.txt
if [ ! -f $LIST ]; then
  { for i in $(seq 901000 901011); do printf 'pilot\t%s/mf3dplate/pilot_v2/scans/s%s\n' $S $i; done
    while read d; do printf 'segbench\t%s\n' $d; done < $S/segbench/qa/passed.txt
    for d in $S/synthv8/heldout/scans/*; do printf 'v8\t%s\n' $d; done; } > $LIST.tmp && mv $LIST.tmp $LIST
fi
cd $CODE/pipeline
python -u -m eval.runmeal_learned_run --cond gt --out $OUT --list $LIST --kw '{"merge":"none"}' --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min 220
