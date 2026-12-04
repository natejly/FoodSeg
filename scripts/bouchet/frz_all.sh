#!/bin/bash
# THE COMMAND (docs/FROZEN_CONFIG.md "CONFIRM_CMD"): run every arm of FROZEN-1 on every scene of a scene list and score them, as one dependency chain.
#   bash scripts/bouchet/frz_all.sh CODE ROOT LISTDIR [SEAL.json]
#     CODE     deployed code dir ($S/frozen/code_<sha8>, scripts/bouchet/frz_deploy.sh)
#     ROOT     output root (must not hold a RUN_MARKER; the marker is created atomically here: one run per root)
#     LISTDIR  directory with T0.txt (stock scans) and T2.txt (T2 scans): lines  <set><TAB><scan dir>, the same scenes in the same order
#     SEAL.json optional: {"files": {path: sha256}} (python -m eval.frozen_config hashes > SEAL.json at sealing); the chain starts only if every hash agrees (afterok on the check job)
# Chain (ONE wait: the last job is the scorer; each job depends on the previous one with afterany so one failed cell does not cancel the rest; a failed cell is a crash row):
#   verify -> prep (CPU array; GT-mask arms GTM_*) -> gpu a (8B namer, SAM 3 dump) -> lift-a + bundle + BASE / CAP (CPU array) -> gpu b (A5, pass-B dump) -> SEG / FROZEN1 / NAM8 / ORN_* (CPU array)
#   -> gpu kfb (kcal fallback LLM) -> score (eval.frozen_score all)
# Per-scene limit: eval.frozen_config.SCENE_LIMIT_S (CPU cell 3600 s, GPU scan 7200 s); a time-out is a pipeline failure.
# env: NSH (array size, default 14)  PARTS ("T0,T2")  SCORE_ARGS (extra arguments of frozen_score all, e.g. "--meta META.json --seal-rows rows.sha256")
set -euo pipefail
CODE=${1:?CODE}; ROOT=${2:?ROOT}; LISTDIR=${3:?LISTDIR}; SEAL=${4:-}
NSH=${NSH:-14}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p "$ROOT/lists" "$S/frozen/logs"
( set -o noclobber; echo "$(date -Is) $USER code=$CODE" > "$ROOT/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }
cp "$LISTDIR/T0.txt" "$LISTDIR/T2.txt" "$ROOT/lists/"
export CODE ROOT NSH
SB="sbatch --parsable --export=ALL"
VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; "
if [ -n "$SEAL" ]; then VER_CMD+="python -m eval.frozen_config verify $SEAL"; else VER_CMD+="python -m eval.frozen_config hashes > $ROOT/hashes_at_start.json"; fi
j0=$($SB --job-name=frz_verify --account=cpsc4900 --partition=day --time=00:20:00 --output=$S/frozen/logs/%x-%j.out --wrap "$VER_CMD")
j1=$(STAGES="prep run" ARMS="GTM_T0,GTM_T2" $SB --dependency=afterok:$j0 --array=0-$((NSH-1)) --job-name=frz_prep $CODE/scripts/bouchet/frz_cpu.sbatch)
j2=$(MODE=a $SB --dependency=afterany:$j1 --job-name=frz_gpu_a $CODE/scripts/bouchet/frz_gpu.sbatch)
j3=$(STAGES="lift-a bundle run" ARMS="BASE,CAP" $SB --dependency=afterany:$j2 --array=0-$((NSH-1)) --job-name=frz_mid $CODE/scripts/bouchet/frz_cpu.sbatch)
j4=$(MODE=b $SB --dependency=afterany:$j3 --job-name=frz_gpu_b $CODE/scripts/bouchet/frz_gpu.sbatch)
j5=$(STAGES="run" ARMS="SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" $SB --dependency=afterany:$j4 --array=0-$((NSH-1)) --job-name=frz_fin $CODE/scripts/bouchet/frz_cpu.sbatch)
j6=$(MODE=kfb ARMS="BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2" $SB --dependency=afterany:$j5 --job-name=frz_kfb $CODE/scripts/bouchet/frz_gpu.sbatch)
j7=$(SCORE_ARGS="${SCORE_ARGS:-}" $SB --dependency=afterany:$j6 --job-name=frz_score $CODE/scripts/bouchet/frz_score.sbatch)
echo "chain: verify $j0 prep $j1 gpu_a $j2 mid $j3 gpu_b $j4 fin $j5 kfb $j6 score $j7 (last job = scorer: wait for $j7)" | tee -a $S/frozen/STATUS.md
echo $j7 > $ROOT/LAST_JOB
