#!/bin/bash
#SBATCH --job-name=sam3d_real_an
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=1:00:00
#SBATCH --mail-type=END,FAIL
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%j.out
# CPU analysis of the SAM 3D outputs (the analysis half of sam3d_real.sbatch, re-runnable without the GPU).
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=$HOME/scratch_cpsc4900/cpsc4900_njl36/real_alt/scans
for s in 20261017_213105_scan 20261017_212836_scan; do
  PYTHONPATH=$P/pipeline:$P/pipeline/eval/sam3d_test $P/envs/thesis/bin/python $P/pipeline/eval/sam3d_real/analyze_real.py \
    $S/$s $P/data/sam3d_real/views $P/data/sam3d_real/sam3d_out $P/results/sam3d_real/$s
done
