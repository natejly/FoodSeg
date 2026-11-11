#!/bin/bash
#SBATCH --job-name=ssmoke
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=00:40:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthstack/logs/%x-%j.out
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_synthstack
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
S=$P/data/synth/nvpilot_v4_test/test/scans/s001003
python -u -m eval.synthstack_run $S --out $REPO/out/smoke_drift --ckpt $P/data/amodal_v3/run3b/model.pt
python -u -m eval.synthstack_run $S --out $REPO/out/smoke_refine --ckpt $P/data/amodal_v3/run3b/model.pt --refine '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
