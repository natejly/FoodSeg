#!/bin/bash
#SBATCH --job-name=tdsim
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/tdsim/logs/%x-%A_%a.out
# TrueDepth-vs-LiDAR stages (docs/TRUEDEPTH_SIM.md, scripts/bouchet/tdsim_README.md). Writes only under $P/tdsim and $S/tdsim. Env: CODE (deployed tree with COMMIT), STAGE:
#   qa       CPU      QA gate on $GEN/scans (synth.qa_gate), writes $S/tdsim/qa, $P/tdsim/scenes.txt (passing ids)
#   make     CPU array  VARIANTS="td,tdclean,lidclean" NSHARD=8 (array index = shard): eval.tdsim_make -> $VAR/<variant>/<scene>
#   lists    CPU      $P/tdsim/lists/<variant>.txt (lines "tdsim<TAB>scan dir"); "lidar" = $GEN/scans
#   dump     GPU      SAM 3 "single food item" dump on the LiDAR scan RGB (shared by every variant): $S/tdsim/dump/single_stock/tdsim/<scene>.npz
#            sbatch --partition=gpu_rtx6000,gpu_h100 --gpus=1 --cpus-per-task=6 --mem=48G --time=02:00:00
#   run      CPU array  VARIANT=td COND=sam|gt [POSES=arkit|auto] NSHARD=8: eval.tdsim_run -> $RUNS/<VARIANT>_<COND>/tdsim/<scene>.json   (work stealing, any array size)
#   (dense 96-view pose scenes: override GEN=$S/tdsim/gen96 VAR=$S/tdsim/var96 RUNS=$S/tdsim/runs96 LISTS=$P/tdsim/lists96 SCENES=$P/tdsim/scenes96.txt)
#   vmake / vrun  number-of-views study (eval.tdsim_views): see tdsim_README.md
#   score    CPU      ARMS=lidar_sam,td_sam,... BASE=lidar_sam OUTN=main: eval.tdsim_score -> $P/tdsim/results/$OUTN
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}
GEN=${GEN:-$S/tdsim/gen}; VAR=${VAR:-$S/tdsim/var}; RUNS=${RUNS:-$S/tdsim/runs}; DUMP=$S/tdsim/dump/single_stock
SCENES=${SCENES:-$P/tdsim/scenes.txt}; LISTS=${LISTS:-$P/tdsim/lists}; CKPT=$P/tdsim/stack_sam_v2.pkl
mkdir -p $P/tdsim/logs $LISTS $VAR $RUNS $P/tdsim/results
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda CUDA/12.8.0
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARD:-1}
st() { echo "$(date -Is) $*" >> $P/tdsim/STATUS.md; }
cd $CODE/pipeline
echo "stage=$STAGE code=$(cat $CODE/COMMIT) task=$T/$N host=$(hostname)"
case $STAGE in
 qa)
  source activate $P/envs/thesis
  python -m synth.qa_gate $GEN/scans --out $S/tdsim/qa --assets $P/mf3dplate/assets_mf3d.jsonl
  python -m synth.qa_gate --summarize-only --out $S/tdsim/qa || true
  sed 's#.*/##; s#\.json$##' $S/tdsim/qa/passed.txt | sort -u > $SCENES
  st "qa: $(wc -l < $SCENES) scenes pass -> $SCENES";;
 make)
  source activate $P/envs/thesis
  python -u -m eval.tdsim_make --gen $GEN --scenes $SCENES --out $VAR --variants ${VARIANTS:?} --shard $T/$N;;
 lists)
  for v in lidar ${VARIANTS:-td tdclean lidclean td_nopose}; do
    d=$VAR/$v; [ $v = lidar ] && d=$GEN/scans
    while read -r s; do printf 'tdsim\t%s/%s\n' $d $s; done < $SCENES > $LISTS/$v.txt
  done; ls $LISTS;;
 dump)
  source activate $P/envs/thesis
  export SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e PYTHONPATH=$PYTHONPATH:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
  mkdir -p $DUMP
  python -u -m eval.sam3_lora.dump --arm stock --generic single --out $DUMP --list $LISTS/lidar.txt --deadline-min 100
  st "dump done: $(ls $DUMP/tdsim/*.npz | wc -l) npz";;
 run)
  source activate $P/envs/thesis
  V=${VARIANT:?}; C=${COND:?};
  python -u -m eval.tdsim_run --list $LISTS/$V.txt --out $RUNS --variant ${V}_${C} --cond $C --dump $DUMP --poses ${POSES:-arkit} --seed $T --deadline-min ${DEADLINE:-330};;
 score)
  source activate $P/envs/thesis
  python -u -m eval.tdsim_score --runs $RUNS --set tdsim --arms ${ARMS:?} --base ${BASE:?} --unpaired "${UNPAIRED:-}" --ckpt $CKPT --out $P/tdsim/results/${OUTN:-main};;
 vmake)       # number-of-views study: subsets of dense scenes (override GEN/VAR/SCENES to the dense set), NSHARD array
  source activate $P/envs/thesis
  python -u -m eval.tdsim_views --gen $GEN --scenes $SCENES --out $VAR --shard $T/$N;;
 vrun)        # one process PER SCENE (so max_rss_mb in the result is per scene); VARIANT, COND=gt, POSES
  source activate $P/envs/thesis
  V=${VARIANT:?}; mkdir -p $LISTS
  while read -r s; do printf 'tdsim\t%s/%s/%s\n' $VAR $V $s; done < $SCENES > $LISTS/$V.txt
  for i in $(seq 1 200); do
    out=$(python -u -m eval.tdsim_run --list $LISTS/$V.txt --out $RUNS --variant ${V}_${COND:-gt} --cond ${COND:-gt} --poses ${POSES:-arkit} --seed $T --limit 1 2>&1 | grep -E "^tdsim .* (ok|ERROR)" || true)
    [ -z "$out" ] && break; echo "$out"
  done;;
 *) echo bad STAGE; exit 2;;
esac
