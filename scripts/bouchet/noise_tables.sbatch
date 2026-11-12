#!/bin/bash
#SBATCH --job-name=nztab
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/logs/%x-%j.out
# builds $RN/final_tables.md after all final jobs (submitted with --dependency=afterany:...)
bash /nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_noise/code/scripts/bouchet/noise_final_tables.sh
