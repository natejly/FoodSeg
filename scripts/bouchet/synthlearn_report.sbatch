#!/bin/bash
#SBATCH --job-name=slrp
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# CHAIN STAGE 6: assemble final_run/RESULTS_TABLES.md from everything that exists (afterany: also runs if some stages failed; missing inputs are listed).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=${FR:-$R/final_run}
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=.
python -m eval.synthlearn_train report --run $FR
