#!/bin/bash
#SBATCH --job-name=amsc_septr
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_amodal2/logs/%x-%j.out
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_amodal2; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/amodal2
module load miniconda; source activate $P/envs/thesis
export PYTHONPATH=$ROOT/snap:$ROOT/code/pipeline:$ROOT/snap/pipeline OMP_NUM_THREADS=8
cd $ROOT/code/pipeline
python -u eval/amodalscene_sep_train.py --train $S/prep_v3train $S/prep_gentrain --val $S/prep_v3val $S/prep_genval --out $S/sep.pkl --log $ROOT/sep_train.json
