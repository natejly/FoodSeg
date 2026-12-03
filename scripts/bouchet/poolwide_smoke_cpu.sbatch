#!/bin/bash
#SBATCH --job-name=poolwide_smokecpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH #SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/poolwide/logs/%x-%j.out
# CPU variant (no CUDA: the generator falls back from MPM to Bullet; fewer views / samples) of poolwide_smoke.sbatch.
# poolwide smoke test: generate N_PER scenes from each of test / val / train of the pool-v2 plan with the nightgen recipe (same flags as nightgen_worker.sbatch),
# then the QA gate.  env CODE (code dir), PLAN (dir with assets_<split>.jsonl, plan.json, queue.jsonl), COLL (collision cache), REJ (asset_rejects json), POOL (index jsonl), N_PER (default 2)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; PLAN=${PLAN:?}; COLL=${COLL:?}; REJ=${REJ:?}; POOL=${POOL:?}; N_PER=${N_PER:-2}
OUT=$S/poolwide/smoke_cpu; GEN=$OUT/gen; QA=$OUT/qa; mkdir -p $GEN $QA $OUT/logs
module load miniconda
source activate $P/envs/synth
cd $CODE/pipeline
SIDS=""
for sp in test val train; do
  SIDS="$SIDS $(grep "\"split\": \"$sp\"" $PLAN/queue.jsonl | head -$N_PER | sed -E 's/.*"sid": "(s[0-9]+)".*"split": "([a-z]+)".*"layout": "([a-z]+)".*"seed": ([0-9]+).*/\1:\2:\3:\4/')"
done
echo "scenes: $SIDS"
GAP="0.1 0.4"
for item in $SIDS; do
  IFS=: read -r sid split layout seed <<< "$item"; id=${sid#s}
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm $GAP"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  export TMPDIR=/tmp/pw_smoke_${SLURM_JOB_ID}_$sid; mkdir -p $TMPDIR
  t1=$(date +%s)
  timeout 45m python -m synth.batch --assets $PLAN/assets_$split.jsonl --root $GEN --n 1 --start $id --seed $seed --spp ${SPP:-32} --views ${VIEWS:-6} --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $COLL --online-dir $P/data/datasets/online --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $REJ \
    --mesh-plan $PLAN/plan.json $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 > $OUT/logs/gen_$sid.log 2>&1
  echo "$sid $split $layout rc=$? secs=$(( $(date +%s) - t1 )) gt=$([ -f $GEN/scans/$sid/gt.json ] && echo yes || echo no)"
  rm -rf $TMPDIR
done
source activate $P/envs/thesis
export PYTHONPATH=$CODE/pipeline
dirs=""; for item in $SIDS; do dirs="$dirs $GEN/scans/${item%%:*}"; done
python -m synth.qa_gate $dirs --out $QA --assets $POOL > $OUT/logs/qa.log 2>&1
tail -n 30 $OUT/logs/qa.log
echo DONE
