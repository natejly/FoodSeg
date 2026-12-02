#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/segbench/logs/%x-%j.out
# One stage of the segbench chain (submitted by segb_chain.sh with partition/time/array options). env: STAGE=gen|regen|qa|finalize|dump|final, CODE, [ROUND, GAP, NTASKS]
# Every stage is idempotent and appends timestamped lines to $SB/STATUS.md. Scenes: s902000-s902044 crowded (mixed/duplicates/lookalike), s902045-s902059 sparse.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SB=$P/segbench; SC=$S/segbench; CODE=${CODE:?}; STAGE=${STAGE:?}; R=${ROUND:-0}; K=${SLURM_ARRAY_TASK_ID:-0}
GAP=${GAP:-0.1 0.4}; ASSETS=$P/mf3dplate/assets_mf3d.jsonl; PLAN=$CODE/scripts/bouchet/segbench/plan.json
NIDS=60; ID0=902000
mkdir -p $SB/logs $SB/state $SC/scans
st() { echo "$(date -Is) [$STAGE r$R k$K j${SLURM_JOB_ID:-}] $*" >> $SB/STATUS.md; echo "$*"; }
trap 'st "exit rc=$?"' EXIT
module load miniconda CUDA/12.8.0
export PYTHONPATH=$CODE/pipeline:$CODE/pipeline/eval/sam3d_test OMP_NUM_THREADS=2
FIN="python $CODE/scripts/bouchet/segb_finalize.py"

gen_one() {   # id seed
  local id=$1 seed=$2 lay=crowded
  [ "$id" -ge 902045 ] && lay=sparse
  [ -f $SC/scans/s$id/gt.json ] && { st "s$id exists, skip"; return 0; }
  rm -rf $SC/scans/s$id.tmp
  st "gen s$id seed $seed layout $lay gap '$GAP'"
  OUT=$SC SLURM_ARRAY_TASK_ID=0 SEED=$seed IDS=$id LAYOUT=$lay GAP="$GAP" CODE=$CODE bash $CODE/scripts/bouchet/segb_gen.sbatch
  if [ -f $SC/scans/s$id/gt.json ]; then st "s$id done"; else st "s$id FAILED to generate"; fi
}

case $STAGE in
gen)
  gen_one $((ID0 + K)) 902;;
regen)
  F=$SB/state/failing_$((R-1)).txt; [ -f $F ] || { st "no $F, nothing to do"; exit 0; }
  mapfile -t L < $F; NT=${NTASKS:-15}; n=0
  for ((i=K; i<${#L[@]}; i+=NT)); do
    sid=${L[$i]}; id=${sid#s}; [ -f $SB/state/regen_${sid}_r$R.done ] && continue
    if [ -d $SC/scans/$sid ]; then mkdir -p $SC/scans_rejected; rm -rf $SC/scans_rejected/${sid}_r$R; mv $SC/scans/$sid $SC/scans_rejected/${sid}_r$R; fi
    rm -rf $SC/scans/$sid.tmp
    seed=$((902 + 1000*R)); gen_one $id $seed
    echo "{\"seed\": $seed, \"round\": $R, \"gap\": \"$GAP\"}" > $SB/state/attempt_$sid.json
    touch $SB/state/regen_${sid}_r$R.done; n=$((n+1))
  done
  st "regenerated $n of ${#L[@]} failing ids (task share)";;
qa)
  cd $CODE/pipeline; source activate $P/envs/thesis
  dirs=$(for d in $SC/scans/s*/; do [ -f $d/gt.json ] && echo ${d%/}; done)
  st "qa gate on $(echo $dirs | wc -w) scenes"
  mkdir -p $SC/qa; python -m synth.qa_gate $dirs --out $SC/qa --assets $ASSETS --sheet
  $FIN failing --scans $SC/scans --qa $SC/qa --n $NIDS --id0 $ID0 --out $SB/state/failing_$R.txt
  st "round $R: $(wc -l < $SB/state/failing_$R.txt) not passing";;
finalize)
  cd $CODE/pipeline; source activate $P/envs/thesis
  $FIN list --scans $SC/scans --qa $SC/qa --n $NIDS --id0 $ID0 --out $SB/scenes.txt
  if [ -s $SB/scenes.txt ]; then
    $FIN attempts --state $SB/state --out $SB/state/attempts.json
    python $CODE/scripts/bouchet/segb_manifest.py --plan $PLAN --scenes $SC/scans --qa $SC/qa --out $SB/manifest.json --attempts $SB/state/attempts.json --ids $(cat $SB/scenes.txt)
  fi
  $FIN summary --scans $SC/scans --qa $SC/qa --manifest $SB/manifest.json --scenes $SB/scenes.txt --plan $PLAN --n $NIDS --id0 $ID0 --out $SB/qa_summary.md --pics $SB/pics
  st "finalized: $(wc -l < $SB/scenes.txt) scenes in scenes.txt";;
dump)
  [ -s $SB/scenes.txt ] || { st "no scenes.txt"; exit 1; }
  GEN=$([ $((K % 2)) = 0 ] && echo food || echo single)
  source activate $P/envs/thesis
  export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
  export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e
  export PYTHONPATH=$CODE:$CODE/pipeline:$CODE/pipeline/eval/sam3d_test:$CODE/pipeline/eval/sam3d_real/improve
  mkdir -p $SB/dump; LIST=$SB/dump/list.txt
  while read -r s; do printf 'segbench\t%s\n' $SC/scans/$s; done < $SB/scenes.txt > $LIST.$K && mv $LIST.$K $LIST
  cd $CODE/pipeline; nvidia-smi --query-gpu=name --format=csv,noheader || true
  st "dump $GEN stock over $(wc -l < $LIST) scenes"
  python -u -m eval.sam3_lora.dump --arm stock --generic $GEN --out $SB/dump/${GEN}_stock --list $LIST --seed $K --deadline-min 100
  st "dump $GEN task done: $(ls $SB/dump/${GEN}_stock/segbench/*.npz 2>/dev/null | wc -l) npz";;
final)
  source activate $P/envs/thesis
  miss=""; for s in $(cat $SB/scenes.txt); do for g in food single; do [ -f $SB/dump/${g}_stock/segbench/$s.npz ] || miss="$miss ${g}:$s"; done; done
  $FIN readme --out $SB/README.md --code $CODE --gap "$GAP" --missing "$miss" --scenes $SB/scenes.txt
  if [ -z "$miss" ] && [ -s $SB/scenes.txt ]; then rm -f $SB/FAILED; touch $SB/DONE; st "DONE: $(wc -l < $SB/scenes.txt) scenes, all dumps present"
  else echo "missing dumps:$miss (scenes: $(wc -l < $SB/scenes.txt))" > $SB/FAILED; st "FAILED: missing dumps:$miss"; fi;;
*) echo bad stage; exit 2;;
esac
