#!/bin/bash
#SBATCH --job-name=v7run
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/v7/logs/%x-%A_%a.out
# v7h confirmatory run of the frozen plated stack (results/v7/V7_PREREG.md "v7 run plan"). One deployed tree $CODE (git archive of 8764833e + data/ + COMMIT + stack_sam.pkl + the v7 files).
#   Env: CODE, MARKER (freeze marker, set v7h, commit == $CODE/COMMIT, adapter_sha256 == sha256 of $CODE/stack_sam.pkl), STAGE:
#   dump  GEN=food|single   GPU (sbatch --partition=gpu_rtx6000 --gpus=1 --time=00:30:00): SAM 3 stock dump -> $SR/dump/${GEN}_stock
#   run   ARM=A0|A1         CPU array: run_meal replay (eval.samlift_run, kw from eval.seg_upgrade.arms C0|C1) -> $SR/runs/$ARM
#   score                   CPU: eval.v7_score -> $SR/out
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; SCRATCH=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; MARKER=${MARKER:?}; STAGE=${STAGE:?}
COMMIT=$(cat $CODE/COMMIT); SR=$SCRATCH/v7run/${COMMIT:0:8}; LIST=$P/v7/list_v7.txt; CKPT=$CODE/stack_sam.pkl
export SAM3_LORA_COMMIT=$COMMIT HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
# freeze gate: marker valid (set v7h, commit, checkpoint sha) before ANY stage touches v7h
[ "$(sha256sum $LIST | cut -d' ' -f1)" = 88ad2930e997932f4c839e4476cbe9fd2e7fe3cbf87aee550c5bc933e0c2b5c4 ] || { echo "v7 list sha mismatch"; exit 4; }
python -m eval.sam3_lora.freeze --set v7h --marker $MARKER --commit $COMMIT --adapter $CKPT || { echo "FREEZE MARKER INVALID, aborting"; exit 4; }
mkdir -p $SR/dump $SR/runs $SR/out
echo "stage=$STAGE commit=$COMMIT host=$(hostname) task=${SLURM_ARRAY_TASK_ID:-0} $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)"
case $STAGE in
 dump)
  GEN=${GEN:?}; W_SHA=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
  got=$(sha256sum $HF_HOME/hub/models--facebook--sam3/snapshots/3c879f39826c281e95690f02c7821c4de09afae7/sam3.pt | cut -d' ' -f1)
  [ "$got" = $W_SHA ] || { echo "SAM 3 weights sha mismatch $got"; exit 3; }
  export SAM3_WEIGHTS_SHA256=$W_SHA
  python -u -m eval.sam3_lora.dump --arm stock --generic $GEN --out $SR/dump/${GEN}_stock --list $LIST --seed 0 --deadline-min ${DEADLINE:-26};;
 run)
  ARM=${ARM:?}; CFG=$([ $ARM = A0 ] && echo C0 || echo C1); read GENK SRC <<< "$(python -m eval.seg_upgrade.arms $CFG dump)"
  python -u -m eval.samlift_run --dump $SR/dump/${GENK}_${SRC} --out $SR/runs --list $LIST --variant $ARM --kw "$(python -m eval.seg_upgrade.arms $CFG kw)" --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min 215;;
 score)
  python -u -m eval.v7_score --ckpt $CKPT --runs $SR/runs --a0 A0 --a1 A1 --list $LIST --sets v7h --out $SR/out;;
 *) echo bad STAGE; exit 2;;
esac
