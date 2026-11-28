#!/bin/bash
#SBATCH --job-name=sl_eval
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/sam3_lora/logs/%x-%A_%a.out
# SAM 3 LoRA benchmark harness, one script for both arms and both sets (PREREG sections 3-6, Amendments 2 and 4).
#   v5 (the held-out test set, reserved, one run after freeze) additionally needs FREEZE_MARKER=<FREEZE.json: {"commit","adapter_sha256"}> that matches this code COMMIT (and ADAPTER for lora), else the job aborts (PREREG Amendment 5).
#   ARM=stock|lora   SET=dev|v5|v6   STAGE=prov|dump|run|score   [ADAPTER=<adapter.pt> for lora]  [DEADLINE=<min>]  [LIMIT=<n scenes, run stage smoke>]
#   dump  (GPU, work-stealing array):  sbatch --array=0-3 --export=ALL,ARM=stock,SET=dev,STAGE=dump scripts/bouchet/sam3_lora_eval.sbatch
#   prov  (CPU):   sbatch -p day --gpus=0 --time=00:30:00 --export=ALL,ARM=stock,SET=dev,STAGE=prov ...
#   run   (CPU array, run_meal replay, merge none):  sbatch -p day --gpus=0 --cpus-per-task=2 --mem=16G --time=04:00:00 --array=0-15 --export=ALL,ARM=stock,SET=dev,STAGE=run ...
#   score (CPU):   sbatch -p day --gpus=0 --cpus-per-task=4 --mem=16G --time=04:00:00 --export=ALL,ARM=stock,SET=dev,STAGE=score ...   (paired: ARM=lora BASE=stock VS=lora STOCKR=<stock SROOT>/dev; the score line reads: --arm $BASE --vs $VS, i.e. VS minus BASE)
# Code is rsynced to $W/code: pipeline/, scripts/, data/density (run_meal needs bulk_density.csv) and a COMMIT file (git rev-parse HEAD); never sync.sh; the shared env is only read.  The v5 (test) set is for the one final run after freeze (PREREG section 5).
set -euo pipefail
ARM=${ARM:?}; SET=${SET:?}; STAGE=${STAGE:?}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/sam3_lora; CODE=$W/code
SROOT=${SROOT:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/sam3_lora}   # Task 4: one SROOT per eval commit / candidate (never reuse outputs across commits)
S=$SROOT/$ARM/$SET          # dump of this arm
R=$SROOT/$SET               # run_meal outputs, overlap files and scores of ALL arms of this SROOT (score pairs two arms under one --runs root)
# LOOK (reserved v5h) is set further down, only after the freeze marker validates
# v6 = results/seg_upgrade/splits/v6.txt (tag v6h), same reserved handling as v5
case $SET in dev) LIST=$W/splits/dev.txt; SETS=gtrain,gval,v3train,v3val; LOOK="";; v5) LIST=$W/splits/test.txt; SETS=$(cut -f1 $LIST | sort -u | paste -sd,); LOOK="";; v6) LIST=$W/splits/v6.txt; SETS=$(cut -f1 $LIST | sort -u | paste -sd,); LOOK="";; *) echo bad SET; exit 2;; esac
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
cd $CODE/pipeline; export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
mkdir -p $S/dump $R/runs $R/ov $R/out
echo "arm=$ARM set=$SET stage=$STAGE commit=$SAM3_LORA_COMMIT host=$(hostname) $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)"

# Provenance gate (PREREG Amendment 2): weights sha256 + package fingerprints MUST equal the registered values or the run aborts.
W_SHA=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
REC_SHA=60cf0976d5af3d470bcdc4a33152a66b10fe0f56966135daeb7b2ec3a7feb87d
TREE_SHA=76b45139f0792ed6ee734ec813987c0e533241742bdb8066f18cc57de87bff9a
PROV=$R/out/provenance_${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}.txt
if [ "$STAGE" = prov ] || [ "$STAGE" = dump ]; then
  SP=$(python -c "import site;print(site.getsitepackages()[0])")
  WF=$HF_HOME/hub/models--facebook--sam3/snapshots/3c879f39826c281e95690f02c7821c4de09afae7/sam3.pt
  got_w=$(sha256sum $WF | cut -d' ' -f1)
  got_rec=$(sha256sum $SP/sam3-0.1.4.dist-info/RECORD | cut -d' ' -f1)
  got_tree=$(cd $SP && find sam3 -name '*.py' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
  ver=$(python -c "import importlib.metadata as m;print(m.version('sam3'))")
  { echo "job=${SLURM_JOB_ID:-} host=$(hostname) env=$CONDA_PREFIX site=$SP version=$ver"; echo "weights $got_w (expect $W_SHA) $(stat -L -c %s $WF) bytes"
    echo "RECORD $got_rec (expect $REC_SHA)"; echo "tree $got_tree (expect $TREE_SHA) files=$(cd $SP && find sam3 -name '*.py' | wc -l)"; } | tee $PROV
  if [ "$got_w" != $W_SHA ] || [ "$got_rec" != $REC_SHA ] || [ "$got_tree" != $TREE_SHA ] || [ "$ver" != 0.1.4 ]; then echo "PROVENANCE MISMATCH, aborting"; exit 3; fi
  echo "provenance match"
fi
export SAM3_WEIGHTS_SHA256=$W_SHA

# v5 freeze gate (PREREG Amendment 5): no marker or a mismatching commit / adapter sha = abort; --look is passed only after this validates.
if [ "$SET" = v5 ] || [ "$SET" = v6 ]; then
  [ -n "${FREEZE_MARKER:-}" ] || { echo "SET=$SET needs FREEZE_MARKER, aborting"; exit 4; }
  python -m eval.sam3_lora.freeze --marker $FREEZE_MARKER --commit $SAM3_LORA_COMMIT --set $([ "$SET" = v6 ] && echo v6h || echo v5h) ${ADAPTER:+--adapter $ADAPTER} || { echo "FREEZE MARKER INVALID, aborting"; exit 4; }
  LOOK="--look"
fi

case $STAGE in
 prov) ;;
 dump) python -u -m eval.sam3_lora.dump --arm $ARM ${ADAPTER:+--adapter $ADAPTER} --out $S/dump --list $LIST --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-150};;
 run)  python -u -m eval.samlift_run --dump $S/dump --out $R/runs --list $LIST --variant $ARM --kw '{"merge":"none"}' --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-215} ${LIMIT:+--limit $LIMIT};;
 score)
   # STOCKR=<R of the stock SROOT> links that stock arm (runs + overlap files + 2D score) into this SROOT so one stock dump pairs with every candidate
   if [ -n "${STOCKR:-}" ]; then mkdir -p $R/runs $R/ov; ln -sfn $STOCKR/runs/stock $R/runs/stock; ln -sfn $STOCKR/ov/stock $R/ov/stock; fi
   python -u -m eval.samlift_freed overlap --strict --runs $R/runs --variant $ARM --list $LIST --out $R/ov/$ARM
   python -u -m eval.sam3_lora.score --runs $R/runs --ov $R/ov --list $LIST --sets $SETS --arm ${BASE:-$ARM} ${VS:+--vs $VS} ${FREEZE_MARKER:+--freeze $FREEZE_MARKER} --out $R/out/strict_${VS:-$ARM}.json
   python -u -m eval.samprompt_score --dump $S/dump --list $LIST --out $R/out/s2d_$ARM.json $LOOK
   python -u -m eval.samlift_report --runs $R/runs --variants $ARM --sets $SETS --strict --ov $R/ov --out $R/out/report_$ARM.md $LOOK;;
 *) echo bad STAGE; exit 2;;
esac
