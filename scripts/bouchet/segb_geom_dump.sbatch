#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --cpus-per-task=6
#SBATCH --gpus=1
#SBATCH --mem=32G
#SBATCH --time=01:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/methods/geom/logs/%x-%j.out
# geom: own SAM 3 dump on generated DEV scenes (read-only scans). env: CODE, LIST (tab list), OUT (dump root), GEN=single|food
# submit: sbatch --partition=gpu_devel,gpu_rtx6000,gpu_h100 --export=ALL segb_geom_dump.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; OUT=${OUT:?}; GEN=${GEN:-single}
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
cd $CODE/pipeline
S0=$(date +%s)
python -u -m eval.sam3_lora.dump --arm stock --generic $GEN --out $OUT --list $LIST --deadline-min 80
echo "$(date -Is) geom dump $GEN: $(ls $OUT/segbench/*.npz 2>/dev/null | wc -l) npz wall $(( $(date +%s) - S0 ))s" >> $P/segbench/methods/geom/STATUS.md
