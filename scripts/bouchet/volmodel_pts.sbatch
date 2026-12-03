#!/bin/bash
#SBATCH --job-name=volmodel_pts
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --array=0-7
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volmodel/logs/%x-%A_%a.out
# Per-item height-field features + point sets (eval.volmodel_pts) for the pool, v7h and the MetaFood3D pilot.  Export CODE (deployed tree) before sbatch --export=ALL.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
module load miniconda; source activate $P/envs/thesis
OUT=$S/volmodel/pts; mkdir -p $OUT
cd $CODE/pipeline
N=8; I=$SLURM_ARRAY_TASK_ID
for set in v3train v3val gtrain gval; do
  PYTHONPATH=. python -m eval.volmodel_pts --runs $S/stack/runs/sam/$set --label $set --out $OUT --shard $I --nshards $N
done
PYTHONPATH=. python -m eval.volmodel_pts --runs $S/headrun_c1a97dab/runs/A1/v7h --label v7h --out $OUT --shard $I --nshards $N
PYTHONPATH=. python -m eval.volmodel_pts --runs $S/segbench/pilot/runs/C1/segbench --label pilot --out $OUT --shard $I --nshards $N
