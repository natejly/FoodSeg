#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=c2_smoke
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out
# CONFIRM-2 CPU SMOKE TEST (docs/CONFIRM2_CAPTURE.md section 3; no GPU).  What cannot be rehearsed without a GPU is rehearsed on the first two lines of the plan's queue (one recipe-v1 and one recipe-v2 scene) with a CPU-only, low-sample stock
# generation (the worker's exact command with --spp $SPP; no CUDA: the physics falls back from MPM to Bullet) into the DRY tag of the generation chain, $S/seal2/ng/smoke (NOT the real tree; deleted at the end, its numbers go to $S/seal2/smoke_report):
#   1. the unchanged generator takes the planned scenes of the new plan.json / assets file / collision cache,
#   2. the REAL finisher of the clone chain (c2_fin.sbatch with NG2_TAG=smoke, `sbatch` / `scancel` stubbed so that it cannot start anything) runs over them: QA gate, lidar_v3b nominal + high variants, manifest rows, lists, sets_done, FINAL report, with
#      the clone's config.env / plan / families / SPLIT_v1 paths,
#   3. the capture wrapper: manifest rows -> job table rows -> the claim-time checks of capture 1 and of the repeats on the REAL stock scan (the repeat's sensor-replay check must pass),
#   4. CPU replays (synth.batch --settle-only) of capture 1 and of both repeats through the real code path (the sampler replay, every equality check of lowring_batch, the repeat replacements of eval.valrep), then the camera-path gates.
# The smoke scenes carry real CONFIRM-2 ids with few samples: they are never data; nobody opens them.  No image is looked at.   env: CODE, SPP (8)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; PLAN=$S/seal2/plan; QUEUE=$PLAN/queue.jsonl; ND=$S/seal2/ng/smoke; GEN=$ND/gen; OUT=$S/seal2/smoke; REP=$S/seal2/smoke_report; SPP=${SPP:-8}
COLL=$S/poolwide/collision_v2; REJ=$S/poolwide/v2/asset_rejects_v2.json
mkdir -p $REP $OUT/logs $OUT/bin
export NG2_TAG=smoke
module load miniconda
source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline; cd $CODE/pipeline
echo "code $(cat $CODE/COMMIT) dry tag $ND $(date -Is)"
# 0. the clone chain's own init for a dry tag: config.env (dry settings) + a queue of the first 2 plan lines; targets 2 / 0 / 0
DRY_N=2 bash $CODE/scripts/bouchet/c2_ngctl.sh init $CODE > $OUT/logs/init.out 2>&1; bash $CODE/scripts/bouchet/c2_ngctl.sh targets 2 0 0 >> $OUT/logs/init.out 2>&1; tail -n 8 $OUT/logs/init.out
SIDS=""
while read -r line; do
  sid=$(echo "$line" | sed -E 's/.*"sid": "(s[0-9]+)".*/\1/'); rec=$(echo "$line" | sed -E 's/.*"recipe": "([a-z0-9]+)".*/\1/')
  read -r split layout seed set <<< "$(echo "$line" | sed -E 's/.*"split": "([a-z]+)", "set": "([a-z]+)".*"layout": "([a-z]+)", "seed": ([0-9]+).*/\1 \3 \4 \2/')"
  id=${sid#s}; SIDS="$SIDS $sid"
  if [ "$layout" = crowded ]; then LAY="--mesh-layout crowded --mesh-gap-mm 0.1 0.4"; else LAY="--mesh-margin-mm 7 --mesh-items 2 4"; fi
  RECIPE=""; [ "$rec" = v2 ] && RECIPE=v2
  export TMPDIR=/tmp/c2_smoke_${SLURM_JOB_ID:-0}_$sid; mkdir -p $TMPDIR
  t1=$(date +%s)
  timeout 170m python -m synth.batch --assets $PLAN/assets_$set.jsonl --root $GEN --n 1 --start $id --seed $seed --spp $SPP --views 24 --preset hard --physics mpm --mpm-time 2.0 \
    --collision-cache $COLL --online-dir $P/data/datasets/online --noise-profile iphone_v2 --mesh-only --mesh-dish alternate --mesh-scale 0.95 1.05 --asset-rejects $REJ \
    --mesh-plan $PLAN/plan.json $LAY --keep-raw --no-amodal --blender $P/blender/blender-4.2.1-linux-x64 ${RECIPE:+--recipe $RECIPE} > $OUT/logs/gen_$sid.log 2>&1
  rc=$?; t2=$(date +%s)
  echo "generate $sid ($rec, $layout, seed $seed): rc=$rc secs=$((t2-t1)) gt.json=$([ -f $GEN/scans/$sid/gt.json ] && echo yes || echo NO)"
  rm -rf $TMPDIR
  # what the worker leaves for the finisher
  mkdir -p $ND/state/claims/$sid.a0 $ND/state/gen $ND/state/ready
  echo "smoke $(date +%s)" > $ND/state/claims/$sid.a0/job
  echo "{\"sid\": \"$sid\", \"attempt\": 0, \"seed\": $seed, \"ok\": $([ -f $GEN/scans/$sid/gt.json ] && echo true || echo false), \"rc\": $rc, \"t_start\": $t1, \"t_end\": $t2, \"secs\": $((t2-t1)), \"job\": \"smoke\", \"slot\": 0, \"partition\": \"day\", \"host\": \"$(hostname)\", \"gpu\": \"none\", \"layout\": \"$layout\", \"set\": \"$set\", \"recipe\": \"${RECIPE:-v1}\", \"gap\": \"0.1 0.4\", \"commit\": \"$(cut -c1-8 $CODE/COMMIT)\"}" > $ND/state/gen/$sid.a0.json
  [ -f $GEN/scans/$sid/gt.json ] && touch $ND/state/ready/$sid.a0
done < <(head -2 $QUEUE)
# 2. the REAL finisher over the two scenes; sbatch / scancel are stubs (a rejected scene would otherwise make the watchdog start a GPU array)
printf '#!/bin/bash\necho "STUB sbatch $*" >> %s/logs/stub_calls.log\necho 9999999\n' $OUT > $OUT/bin/sbatch; printf '#!/bin/bash\necho "STUB scancel $*" >> %s/logs/stub_calls.log\n' $OUT > $OUT/bin/scancel; chmod +x $OUT/bin/*
( PATH=$OUT/bin:$PATH timeout 50m bash $CODE/scripts/bouchet/c2_fin.sbatch > $OUT/logs/fin.out 2>&1 ); echo "finisher rc=$?"
tail -n 12 $ND/STATUS.md | cut -c1-260
echo "--- manifest rows:"; python3 - $ND/manifest.jsonl <<'PY'
import json, sys
try:
    for l in open(sys.argv[1]):
        r = json.loads(l)
        print(r["scene"], r["status"], "attempt", r.get("attempt"), "dish", r.get("dish"), "variants", r.get("variants_present"), "items", len(r.get("items") or []), "families", r.get("families"))
except FileNotFoundError:
    print("NO manifest")
PY
ls $ND/var/*/ 2>/dev/null | head; cat $ND/sets_done 2>/dev/null | tr '\n' ' '; echo; ls $ND/lists $ND/report 2>/dev/null | head; cat $OUT/logs/stub_calls.log 2>/dev/null | head -5
cp $ND/manifest.jsonl $ND/STATUS.md $REP/ 2>/dev/null; cp $ND/state/gen/*.json $REP/ 2>/dev/null
# 3. + 4. the capture wrapper on the finisher's own manifest rows (accepted scenes); falls back to rows made from the scans when a scene was rejected by the gate at this sample count
source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline C2_OUT=$OUT C2_ND=$ND C2_PLAN=$PLAN
LIVE=$ND/manifest.jsonl; MAN=$OUT/manifest_c2.jsonl
python -m eval.seal2cap snapshot --src $LIVE --dst $MAN
if [ "$(python -m eval.seal2cap rows --manifest $MAN --queue $QUEUE | wc -l)" -lt 2 ]; then
  echo "NOTE: fewer than 2 accepted scenes in the dry manifest (QA gate at $SPP spp?): the capture checks use rows made from the stock scans"
  python - $QUEUE $GEN $LIVE.fallback $SIDS <<'PY'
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
PY
  LIVE=$LIVE.fallback; python -m eval.seal2cap snapshot --src $LIVE --dst $MAN
fi
python -m eval.seal2cap rows --manifest $MAN --queue $QUEUE | cut -f1-3,8-12
NCL=0
for k in 1 2 3 4 5 6 7; do
  R=$(python -m eval.seal2cap claim --manifest $MAN --out $OUT --arms "T2 rep2 rep3" --job smoke --queue $QUEUE) && { NCL=$((NCL+1)); echo "claimed: $(echo "$R" | cut -f1,13)"; } || { echo "claim $k: nothing left"; break; }
done
echo "claims: $NCL (expected 6); dead markers: $(ls $OUT/state/dead 2>/dev/null | tr '\n' ' ')"
for f in $OUT/state/dead/*.json; do [ -f "$f" ] && cat $f; done
rm -rf $OUT/state
STAGE=dry CODE=$CODE OUT=$OUT ND=$ND PLAN=$PLAN MANIFEST=$MAN LIVE_MANIFEST=$LIVE QUEUE=$QUEUE bash $CODE/scripts/bouchet/c2_cpu.sbatch
STAGE=drycheck CODE=$CODE OUT=$OUT ND=$ND PLAN=$PLAN MANIFEST=$MAN LIVE_MANIFEST=$LIVE QUEUE=$QUEUE bash $CODE/scripts/bouchet/c2_cpu.sbatch
cat $OUT/dry/summary_0.tsv
cp $OUT/dry/summary_0.tsv $OUT/dry/drycheck.json $REP/ 2>/dev/null
for sid in $SIDS; do for a in T2 rep2 rep3; do tail -n 3 $OUT/dry/log_${a}_$sid.txt 2>/dev/null | cut -c1-200 | sed "s/^/$a $sid: /"; done; done | tee $REP/dry_log_tails.txt
echo "SMOKE DONE $(date -Is): report in $REP; the smoke trees $OUT and $ND are deleted"
rm -rf $OUT $ND
