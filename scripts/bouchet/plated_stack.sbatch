#!/bin/bash
#SBATCH --job-name=pstack
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/stack/logs/%x-%j_%a.out
# Plated stack (results/plated_volume/STACK_PREREG.md). Env: CODE (dir under $P/stack, git archive of the pre-registered commit + COMMIT file; never sync.sh), STAGE:
#   dump     GPU (sbatch --partition=gpu_rtx6000 --gpus=1 --time=03:00:00 --array=0-3): SAM 3 "single food item" dump of the pool -> $SCR/dump/single_stock (dev dumps are linked in first)
#   run_sam  CPU array: run_meal replay of the dump, arm C1 (merge none) -> $SCR/runs/sam
#   run_gt   CPU array: run_meal on GT instance masks, merge none -> $SCR/runs/gt
#   smoke    GPU, 3 scenes: LIVE run_meal(generic_prompt="single food item") vs the replay result
#   split | overlap | tune | rule | test | final   CPU, one task each (see the stages below; tune/test/final use synth_learn.rm_pipeline)
#   v2 (timing-free retrain, results/plated_volume/ADOPTED_STACK.md): OUT=$SCR/out_v2 OLD_OUT=$SCR/out; STAGE=prep (links the frozen split + runs_tune), then tune / final (parallel), then rule / test.
#   tune and final stamp the training runs with this tree's foodscan fingerprint (--pipeline-version; the runs themselves are from the earlier commit, features verified bit-identical).
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/stack; SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/stack
REPO=$ROOT/${CODE:?}; COMMIT=$(cat $REPO/COMMIT); STAGE=${STAGE:?}
mkdir -p $SCR/{dump,runs,out} $ROOT/logs
module load miniconda CUDA/12.8.0; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$REPO:$REPO/pipeline HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
cd $REPO/pipeline
LIST=$SCR/pool.txt; T=${SLURM_ARRAY_TASK_ID:-0}; OUT=${OUT:-$SCR/out}; mkdir -p $OUT
if [ ! -f $LIST ]; then cat $P/sam3_lora/splits/{train,val,dev}.txt | sort -u > $LIST; fi
PV=$(python -c "from synth_learn.rm_features import pipeline_fingerprint as f; print(f())")
echo "stage=$STAGE pipeline_version=$PV commit=$COMMIT host=$(hostname) task=$T"
C1KW='{"seg_mode":"image","linker":"covote","merge":"none","partition":"columns"}'
case $STAGE in
 dump)
  W_SHA=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
  SP=$(python -c "import site;print(site.getsitepackages()[0])")
  got=$(sha256sum $HF_HOME/hub/models--facebook--sam3/snapshots/3c879f39826c281e95690f02c7821c4de09afae7/sam3.pt | cut -d' ' -f1)
  [ "$got" = $W_SHA ] || { echo "SAM 3 weights sha mismatch $got"; exit 3; }
  export SAM3_WEIGHTS_SHA256=$W_SHA SAM3_LORA_COMMIT=$COMMIT
  D=$SCR/dump/single_stock; mkdir -p $D
  for s in gtrain gval v3train v3val; do mkdir -p $D/$s; for f in $P/seg_upgrade/d98b8a25/dump/single_stock/$s/*.npz; do [ -e "$f" ] && ln -sf $f $D/$s/ || true; done; done 2>/dev/null || true
  python -u -m eval.sam3_lora.dump --arm stock --generic single --out $D --list $LIST --seed $T --deadline-min ${DEADLINE:-160};;
 run_sam)
  python -u -m eval.samlift_run --dump $SCR/dump/single_stock --out $SCR/runs --list $LIST --variant sam --kw "$C1KW" --seed $T --deadline-min ${DEADLINE:-330};;
 run_gt)
  python -u -m eval.runmeal_learned_run --cond gt --out $SCR/runs --list $LIST --kw '{"merge":"none"}' --seed $T --deadline-min ${DEADLINE:-330};;
 smoke)
  python -u -m eval.stack_smoke --list $LIST --dump $SCR/dump/single_stock --replay $SCR/runs/sam --out $OUT/smoke.json --n 3;;
 split)   python -u -m synth_learn.stack_split split --runs $SCR/runs --out $OUT;;
 overlap) python -u -m synth_learn.stack_split overlap --runs $SCR/runs --out $OUT/overlap.json;;
 prep)    cp -a ${OLD_OUT:?}/split.json ${OLD_OUT}/runs_tune $OUT/; ls $OUT;;
 tune)    python -u -m synth_learn.rm_pipeline retrain --runs $OUT/runs_tune --out $OUT/tune --commit $COMMIT --pipeline-version $PV --conds sam,gt --n-train-lists $(python -c "import json;print(json.load(open('$OUT/split.json'))['n_tune'])");;
 rule)    python -u -m synth_learn.stack_split rule --sel $OUT/tune/sel --out $OUT/decision.json;;
 test)    python -u -m synth_learn.rm_pipeline score --frozen $OUT/tune/frozen --tables $OUT/tune/tables --sets fresh --conds sam,gt --primary sam --out $OUT/test;;
 final)   python -u -m synth_learn.rm_pipeline retrain --runs $SCR/runs --out $OUT/final --commit $COMMIT --pipeline-version $PV --conds sam,gt --n-train-lists 820;;
 *) echo bad STAGE; exit 2;;
esac
