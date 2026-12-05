#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=c2_smoke
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out
# CONFIRM-2 CPU SMOKE TEST (docs/CONFIRM2_CAPTURE.md section 5; no GPU).  What cannot be rehearsed without a render is rehearsed on two planned scenes (the first recipe-v1 and the first recipe-v2 line of the queue) with a CPU-only,
# tiny-sample stock generation (the worker's exact command with --spp 2; no CUDA: the physics falls back from MPM to Bullet) into $S/seal2/smoke (NOT the real tree; deleted at the end, its numbers go to $S/seal2/smoke_report):
#   1. the generator takes the planned scenes of the new plan.json / assets file / collision cache (the planner's output is a valid input of the unchanged generator),
#   2. the capture wrapper: manifest rows -> job table rows -> the claim-time checks of capture 1 and of the repeats on the REAL stock scan (the repeat's sensor-replay check must pass),
#   3. CPU replays (synth.batch --settle-only) of capture 1 and of both repeats through the real code path (the sampler replay, every equality check of lowring_batch, the repeat replacements of eval.valrep), then the camera-path gates.
# The smoke scenes carry real CONFIRM-2 ids with a tiny spp: they are never data; nobody opens them.  No image is looked at.   env: CODE, SPP (2)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=$S/seal2/smoke; ND=$OUT/ng; GEN=$ND/gen; PLAN=$S/seal2/plan; QUEUE=$PLAN/queue.jsonl; REP=$S/seal2/smoke_report; SPP=${SPP:-2}
COLL=$S/poolwide/collision_v2; REJ=$S/poolwide/v2/asset_rejects_v2.json
mkdir -p $GEN $OUT/logs $REP; : > $ND/manifest.jsonl
export C2_OUT=$OUT C2_ND=$ND C2_PLAN=$PLAN
module load miniconda
source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline; cd $CODE/pipeline
echo "code $(cat $CODE/COMMIT) smoke root $OUT $(date -Is)"
SIDS=""
for rec in v1 v2; do
  line=$(grep "\"recipe\": \"$rec\"" $QUEUE | head -1)
  sid=$(echo "$line" | sed -E 's/.*"sid": "(s[0-9]+)".*/\1/'); IFS=' ' read -r split layout seed set <<< "$(echo "$line" | sed -E 's/.*"split": "([a-z]+)", "set": "([a-z]+)".*"layout": "([a-z]+)", "seed": ([0-9]+).*/\1 \3 \4 \2/')"
  id=${sid#s}; SIDS="$SIDS $sid"
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm 0.1 0.4"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  RECIPE=""; [ $rec = v2 ] && RECIPE=v2
  export TMPDIR=/tmp/c2_smoke_${SLURM_JOB_ID:-0}_$sid; mkdir -p $TMPDIR
  t1=$(date +%s)
  timeout 150m python -m synth.batch --assets $PLAN/assets_$set.jsonl --root $GEN --n 1 --start $id --seed $seed --spp $SPP --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $COLL --online-dir $P/data/datasets/online --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $REJ \
    --mesh-plan $PLAN/plan.json $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 ${RECIPE:+--recipe $RECIPE} > $OUT/logs/gen_$sid.log 2>&1
  echo "generate $sid ($rec, $layout, seed $seed): rc=$? secs=$(( $(date +%s) - t1 )) gt.json=$([ -f $GEN/scans/$sid/gt.json ] && echo yes || echo NO)"
  rm -rf $TMPDIR
done
# manifest rows (what the finisher would write for an accepted scene; only the fields the capture wrapper reads)
python - $QUEUE $GEN $ND/manifest.jsonl $SIDS <<'PY'
import json, sys
queue, gen, out, sids = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
q = {json.loads(l)["sid"]: json.loads(l) for l in open(queue) if l.strip()}
with open(out, "w") as f:
    for sid in sids:
        try:
            gt = json.load(open(f"{gen}/scans/{sid}/gt.json"))
        except FileNotFoundError:
            print("NO gt.json for", sid); continue
        l = q[sid]
        f.write(json.dumps({"scene": sid, "attempt": 0, "status": "accepted", "set": "confirm", "dish": "plate", "container": {"kind": (gt.get("container") or {}).get("kind")}, "layout": l["layout"],
                            "seed_arg": int((gt.get("provenance") or {})["seed"]), "gap_mm": "0.1 0.4" if l["layout"] == "crowded" else None, "recipe_requested": l["recipe"], "recipe": l["recipe"],
                            "gen": {"rc": 0}, "qa": {"status": "pass", "failed": [], "warned": []}, "items": []}) + "\n")
print("manifest rows written")
PY
source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline
# 2. snapshot, rows, claims on the real stock scans
python -m eval.seal2cap snapshot --src $ND/manifest.jsonl --dst $OUT/manifest_c2.jsonl
python -m eval.seal2cap rows --manifest $OUT/manifest_c2.jsonl --queue $QUEUE | cut -f1-3,8-12
NCL=0
for k in 1 2 3 4 5 6 7; do
  R=$(python -m eval.seal2cap claim --manifest $OUT/manifest_c2.jsonl --out $OUT --arms "T2 rep2 rep3" --job smoke --queue $QUEUE) && { NCL=$((NCL+1)); echo "claimed: $(echo "$R" | cut -f1,13)"; } || { echo "claim $k: nothing left"; break; }
done
echo "claims: $NCL (expected 6); dead markers: $(ls $OUT/state/dead 2>/dev/null | tr '\n' ' ')"
for f in $OUT/state/dead/*.json; do [ -f "$f" ] && cat $f; done
rm -rf $OUT/state
# 3. CPU replays of the three captures + the camera gates
STAGE=dry CODE=$CODE OUT=$OUT ND=$ND PLAN=$PLAN MANIFEST=$OUT/manifest_c2.jsonl LIVE_MANIFEST=$ND/manifest.jsonl QUEUE=$QUEUE bash $CODE/scripts/bouchet/c2_cpu.sbatch
STAGE=drycheck CODE=$CODE OUT=$OUT ND=$ND PLAN=$PLAN MANIFEST=$OUT/manifest_c2.jsonl LIVE_MANIFEST=$ND/manifest.jsonl QUEUE=$QUEUE bash $CODE/scripts/bouchet/c2_cpu.sbatch
cat $OUT/dry/summary_0.tsv
cp $OUT/dry/summary_0.tsv $OUT/dry/drycheck.json $REP/ 2>/dev/null
for sid in $SIDS; do for a in T2 rep2 rep3; do tail -n 3 $OUT/dry/log_${a}_$sid.txt 2>/dev/null | cut -c1-200 | sed "s/^/$a $sid: /"; done; done | tee $REP/dry_log_tails.txt
echo "SMOKE DONE $(date -Is): report in $REP; the smoke root $OUT is deleted"
rm -rf $OUT
