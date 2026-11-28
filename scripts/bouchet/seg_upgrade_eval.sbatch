#!/bin/bash
#SBATCH --job-name=su_eval
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_rtx6000
#SBATCH --gpus=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/seg_upgrade/logs/%x-%A_%a.out
# Main-path segmentation upgrade harness (docs/superpowers/plans/2026-11-27-seg-upgrade.md), built on scripts/bouchet/sam3_lora_eval.sbatch.
#   One deployed code tree ($CODE, `git archive` of ONE commit + COMMIT file) does every stage; one output root per commit: $SROOT=<scratch>/seg_upgrade/<COMMIT[:8]>.
#   SET=dev|<other lists>  (this script only knows dev: the 174-scene LoRA-track split; v6 stages are Task 3)
#   STAGE=prov                                  provenance gate (CPU ok)
#   STAGE=dump  GEN=food|single ARM=stock|lora [ADAPTER=..]   GPU: SAM dump -> $SROOT/dump/${GEN}_${ARM}   (GEN=food: plain "food" prompt, the main path; single: "single food item")
#   STAGE=combine NAME=<grid name> PARAMS='{"min_frac":..,"min_px":..,"iou_same":..}'   CPU: stock+lora dumps (GEN=single) -> $SROOT/dump/split_$NAME
#   STAGE=run   VARIANT=<name> DUMP=<dump dir name under $SROOT/dump> KW='<json>'   CPU array: run_meal replay -> $SROOT/dev/runs/$VARIANT   (ARMCFG=C1 takes DUMP and KW from eval.seg_upgrade.arms)
#   STAGE=ov    VARIANT=<name>                  CPU: strict overlap files -> $SROOT/dev/ov/$VARIANT
#   STAGE=compare REF=<variant> ARM=<variant>   CPU: eval.seg_upgrade.compare -> $SROOT/dev/out/cmp_${ARM}_vs_${REF}.json
set -euo pipefail
STAGE=${STAGE:?}; SET=${SET:-dev}
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; W=$PROJ/seg_upgrade; LORA=$PROJ/sam3_lora
CODE=${CODE:?CODE=<deployed code dir>}
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seg_upgrade
export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
SROOT=${SROOT_OVERRIDE:-$SCR/${SAM3_LORA_COMMIT:0:8}}      # SROOT_OVERRIDE / LISTF: smoke tests on a short list only
# SET=v6: the sealed v6h set (list = $W/splits/v6.txt, copied there from results/seg_upgrade/splits/v6.txt at deploy). EVERY v6 stage needs FREEZE_MARKER (checked below, exit 4).
# SET=v5 is spent (PREREG of the LoRA track, Amendment 10) and is not supported by this script.
case $SET in dev) LIST=$LORA/splits/dev.txt; SETS=gtrain,gval,v3train,v3val;; v6) LIST=$W/splits/v6.txt; SETS=v6h;; v5) echo "v5 is spent, not supported by this script"; exit 2;; *) echo bad SET; exit 2;; esac
LIST=${LISTF:-$LIST}
ADAPTER_FROZEN=$LORA/frozen/adapter_r4_4ep_step4500.pt
export HF_HOME=$PROJ/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0; source activate $PROJ/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
cd $CODE/pipeline; export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
# v6 freeze gate: the marker must validate (set v6h, commit == deployed COMMIT) before ANY v6 stage runs; where the stage loads or uses the adapter it must also match the adapter file's sha256.
# Stock-only stages check the commit and set only. Nothing below passes --freeze to a scorer unless this gate passed.
FREEZE_ARG=""
if [ "$SET" = v6 ]; then
  [ -n "${FREEZE_MARKER:-}" ] || { echo "SET=v6 needs FREEZE_MARKER, aborting"; exit 4; }
  # no smoke-test overrides on the sealed set. CODE cannot be blocked (a fresh tree is needed); the freeze check below requires marker commit == $CODE/COMMIT (SAM3_LORA_COMMIT), so a stale or wrong tree aborts.
  [ -z "${LISTF:-}${SROOT_OVERRIDE:-}${LIMIT:-}" ] || { echo "v6 runs take no overrides (LISTF / SROOT_OVERRIDE / LIMIT), aborting"; exit 4; }
  [ -f "$CODE/COMMIT" ] || { echo "no $CODE/COMMIT, aborting"; exit 4; }
  USES_ADAPTER=0
  case "$STAGE:${ARM:-}:${DUMP:-}:${VARIANT:-}:${REF:-}:${ARMCFG:-}" in dump:lora:*|combine:*|*:*:*_lora*:*|*:*:split_*:*|*C3*|*C4*|*g[0-9][0-9]*) USES_ADAPTER=1;; esac
  python -m eval.sam3_lora.freeze --set v6h --marker $FREEZE_MARKER --commit $SAM3_LORA_COMMIT $([ $USES_ADAPTER = 1 ] && echo --adapter ${ADAPTER:-$ADAPTER_FROZEN}) || { echo "FREEZE MARKER INVALID, aborting"; exit 4; }
  FREEZE_ARG="--freeze $FREEZE_MARKER"
fi
R=$SROOT/$SET; mkdir -p $R/runs $R/ov $R/out $SROOT/dump
echo "stage=$STAGE commit=$SAM3_LORA_COMMIT host=$(hostname) $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -1)"
if [ -n "${ARMCFG:-}" ]; then
  read GENK SRC <<< "$(python -m eval.seg_upgrade.arms $ARMCFG dump)"; DUMP=${DUMP:-${GENK}_${SRC}}; KW=${KW:-$(python -m eval.seg_upgrade.arms $ARMCFG kw)}; VARIANT=${VARIANT:-$ARMCFG}
fi
W_SHA=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
REC_SHA=60cf0976d5af3d470bcdc4a33152a66b10fe0f56966135daeb7b2ec3a7feb87d
TREE_SHA=76b45139f0792ed6ee734ec813987c0e533241742bdb8066f18cc57de87bff9a
if [ "$STAGE" = prov ] || [ "$STAGE" = dump ]; then
  SP=$(python -c "import site;print(site.getsitepackages()[0])")
  WF=$HF_HOME/hub/models--facebook--sam3/snapshots/3c879f39826c281e95690f02c7821c4de09afae7/sam3.pt
  got_w=$(sha256sum $WF | cut -d' ' -f1); got_rec=$(sha256sum $SP/sam3-0.1.4.dist-info/RECORD | cut -d' ' -f1)
  got_tree=$(cd $SP && find sam3 -name '*.py' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
  ver=$(python -c "import importlib.metadata as m;print(m.version('sam3'))")
  { echo "job=${SLURM_JOB_ID:-} host=$(hostname) version=$ver"; echo "weights $got_w (expect $W_SHA)"; echo "RECORD $got_rec (expect $REC_SHA)"; echo "tree $got_tree (expect $TREE_SHA)"; } | tee $R/out/provenance_${SLURM_JOB_ID:-0}_${SLURM_ARRAY_TASK_ID:-0}.txt
  if [ "$got_w" != $W_SHA ] || [ "$got_rec" != $REC_SHA ] || [ "$got_tree" != $TREE_SHA ] || [ "$ver" != 0.1.4 ]; then echo "PROVENANCE MISMATCH, aborting"; exit 3; fi
fi
export SAM3_WEIGHTS_SHA256=$W_SHA
case $STAGE in
 prov) ;;
 dump) GEN=${GEN:?}; ARM=${ARM:?}; AD=""
       if [ "$ARM" = lora ]; then AD="--adapter ${ADAPTER:-$ADAPTER_FROZEN}"; fi
       python -u -m eval.sam3_lora.dump --arm $ARM --generic $GEN $AD --out $SROOT/dump/${GEN}_${ARM} --list $LIST --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-150};;
 combine) python -u -m eval.seg_upgrade.combine_dump --stock $SROOT/dump/single_stock --lora $SROOT/dump/single_lora --out $SROOT/dump/split_${NAME:?} --list $LIST --params "${PARAMS:?}" --seed ${SLURM_ARRAY_TASK_ID:-0};;
 run) python -u -m eval.samlift_run --dump $SROOT/dump/${DUMP:?} --out $R/runs --list $LIST --variant ${VARIANT:?} --kw "${KW:?}" --seed ${SLURM_ARRAY_TASK_ID:-0} --deadline-min ${DEADLINE:-215} ${LIMIT:+--limit $LIMIT};;
 ov) python -u -m eval.samlift_freed overlap --strict --runs $R/runs --variant ${VARIANT:?} --list $LIST --out $R/ov/$VARIANT;;
 compare) python -u -m eval.seg_upgrade.compare --ref ${REF:?} --arm ${ARM:?} --list $LIST --sets $SETS $FREEZE_ARG --runs $R/runs --ov $R/ov --out $R/out/cmp_${ARM}_vs_${REF}.json;;
 *) echo bad STAGE; exit 2;;
esac
