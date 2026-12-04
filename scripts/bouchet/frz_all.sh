#!/bin/bash
# ONE ROOT of the confirm command (docs/FROZEN_CONFIG.md "CONFIRM_CMD"; the whole command is scripts/bouchet/frz_confirm.sh = this script once per sensor root): run the arms of FROZEN-1 on every scene of a
# scene list and score them, as one dependency chain.
#   bash scripts/bouchet/frz_all.sh CODE ROOT LISTDIR [SEAL.json]
#     CODE     deployed code dir ($S/frozen/code_<sha8>, scripts/bouchet/frz_deploy.sh)
#     ROOT     output root (must not hold a RUN_MARKER; the marker is created atomically here: one run per root)
#     LISTDIR  directory with T0.txt (stock scans) and T2.txt (T2 scans): lines  <set><TAB><scan dir>, the same scenes in the same order
#     SEAL.json optional (the sealed run): `python -m eval.frozen_seal verify` is the first job (every hash of the seal, the lists, META.json) and the chain starts only if it passes (afterok);
#              the scorer then gets --meta <seal dir>/META.json --seal SEAL.json (it re-verifies the seal, writes rows.sha256 before it reads a row, and refuses to score a partial arm set)
# Chain (ONE wait: the last job is the scorer; each job depends on the previous one with afterany so one failed cell does not cancel the rest; a failed cell is a crash row, never a skipped scene):
#   verify -> prep (CPU array; GT-mask arms GTM_*) -> gpu a (8B namer, SAM 3 dump) -> lift-a + bundle + BASE / CAP (CPU array) -> gpu b (A5, pass-B dump) -> SEG / FROZEN1 / NAM8 / ORN_* (CPU array)
#   -> gpu kfb (kcal fallback LLM) -> score (eval.frozen_score all)
# Per-scene limit: eval.frozen_config.SCENE_LIMIT_S (CPU cell 3600 s, GPU scan 7200 s); a time-out is a pipeline failure.  Job wall limits are sized for 300 scenes (docs/FROZEN_AUDIT.md section 6).
# env: NSH (array size, default 56: 300 scenes x 2 captures x 9 arms ~ 5 CPU-days in the fin stage alone)  ARMSET (all | variant: BASE + FROZEN1 only, no GTM / ORN, no oracle prompts = the sensor variants S1 / S2 | base: BASE only, stock scans: S9)
#      AFTER (job id this chain waits for, afterany: used by frz_confirm.sh to run the roots one after the other)  CAPS ("T0,T2")  VARIANT (sensor tag for the scorer, default iphone_v2)
#      ROOTNAME (which sealed list this root is, for the scorer's seal check: main | v3b_nom | v3b_high | e2only; default from VARIANT)  JOBPFX (Slurm job-name prefix, default frz; the audit rehearsal uses aud)  SCORE_ARGS (extra arguments of frozen_score all)  CPU_TIME GPUA_TIME GPUB_TIME KFB_TIME (wall limits)  FROM (DEV only: resume a chain whose first stages are done)
set -euo pipefail
CODE=${1:?CODE}; ROOT=${2:?ROOT}; LISTDIR=${3:?LISTDIR}; SEAL=${4:-}
NSH=${NSH:-56}; JOBPFX=${JOBPFX:-frz}; ARMSET=${ARMSET:-all}; export CAPS=${CAPS:-T0,T2}; VARIANT=${VARIANT:-iphone_v2}
CPU_TIME=${CPU_TIME:-12:00:00}; GPUA_TIME=${GPUA_TIME:-10:00:00}; GPUB_TIME=${GPUB_TIME:-06:00:00}; KFB_TIME=${KFB_TIME:-04:00:00}
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
mkdir -p "$ROOT/lists" "$S/frozen/logs"
case $ARMSET in
  all)     PREP_STAGES="prep run"; PREP_ARMS="GTM_T0,GTM_T2"; MID_ARMS="BASE,CAP"; FIN_ARMS="SEG,FROZEN1,NAM8,ORN_T0,ORN_T2"; KFB_ARMS="BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2"; SC_ARMS="";;
  variant) PREP_STAGES="prep"; PREP_ARMS="BASE"; MID_ARMS="BASE"; FIN_ARMS="FROZEN1"; KFB_ARMS="BASE,FROZEN1"; SC_ARMS="--arms BASE,FROZEN1"; export NOORACLE=1;;
  base)    PREP_STAGES="prep"; PREP_ARMS="BASE"; MID_ARMS="BASE"; FIN_ARMS=""; KFB_ARMS="BASE"; SC_ARMS="--arms BASE"; export NOORACLE=1;;
  *) echo "FATAL: ARMSET must be all | variant | base"; exit 1;;
esac
FROM=${FROM:-verify}      # DEV only: resume a chain whose first stages are done (verify prep gpu_a mid gpu_b fin kfb score); the sealed run uses the default (everything, marker created)
if [ "$FROM" = verify ]; then
  ( set -o noclobber; echo "$(date -Is) $USER code=$CODE armset=$ARMSET variant=$VARIANT" > "$ROOT/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }
  cp "$LISTDIR/T0.txt" "$LISTDIR/T2.txt" "$ROOT/lists/"
else
  echo "RESUME from $FROM at $(date -Is) code=$CODE" >> "$ROOT/RUN_MARKER"
fi
export CODE ROOT NSH
SB="sbatch --parsable --export=ALL"
VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; "
SCORE_EXTRA=""
if [ -n "$SEAL" ]; then
  SEALDIR=$(dirname "$(readlink -f "$SEAL")")
  VER_CMD+="python -m eval.frozen_seal verify $SEAL --code $CODE --lists-dir $SEALDIR/lists --meta $SEALDIR/META.json"
  SCORE_EXTRA="--meta $SEALDIR/META.json --seal $SEAL --variant $VARIANT ${ROOTNAME:+--root-name $ROOTNAME}"
else
  VER_CMD+="python -m eval.frozen_config hashes > $ROOT/hashes_at_start.json"
  SCORE_EXTRA="--variant $VARIANT"
fi
ORDER="verify prep gpu_a mid gpu_b fin kfb score"
inc() { local f=0; for x in $ORDER; do [ "$x" = "$FROM" ] && f=1; [ "$x" = "$1" ] && { echo $f; return; }; done; }
dep() { [ -n "${PREV:-}" ] && echo "--dependency=$1:$PREV" || echo ""; }
PREV="${AFTER:-}"; DEPK=afterany
if [ "$(inc verify)" = 1 ]; then PREV=$($SB $(dep afterany) --job-name=${JOBPFX}_verify --account=cpsc4900 --partition=day --time=00:30:00 --output=$S/frozen/logs/%x-%j.out --wrap "$VER_CMD"); j0=$PREV; DEPK=afterok; else j0=-; fi
if [ "$(inc prep)" = 1 ]; then PREV=$(STAGES="$PREP_STAGES" ARMS="$PREP_ARMS" $SB $(dep $DEPK) --array=0-$((NSH-1)) --time=$CPU_TIME --job-name=${JOBPFX}_prep $CODE/scripts/bouchet/frz_cpu.sbatch); DEPK=afterany; fi; j1=$PREV
if [ "$(inc gpu_a)" = 1 ]; then PREV=$(MODE=a $SB $(dep $DEPK) --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_a $CODE/scripts/bouchet/frz_gpu.sbatch); DEPK=afterany; fi; j2=$PREV
if [ "$(inc mid)" = 1 ]; then PREV=$(STAGES="lift-a bundle run" ARMS="$MID_ARMS" $SB $(dep $DEPK) --array=0-$((NSH-1)) --time=$CPU_TIME --job-name=${JOBPFX}_mid $CODE/scripts/bouchet/frz_cpu.sbatch); DEPK=afterany; fi; j3=$PREV
if [ "$(inc gpu_b)" = 1 ] && [ "$ARMSET" != base ]; then PREV=$(MODE=b $SB $(dep $DEPK) --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_b $CODE/scripts/bouchet/frz_gpu.sbatch); DEPK=afterany; fi; j4=$PREV
if [ "$(inc fin)" = 1 ] && [ -n "$FIN_ARMS" ]; then PREV=$(STAGES="run" ARMS="$FIN_ARMS" $SB $(dep $DEPK) --array=0-$((NSH-1)) --time=$CPU_TIME --job-name=${JOBPFX}_fin $CODE/scripts/bouchet/frz_cpu.sbatch); DEPK=afterany; fi; j5=$PREV
if [ "$(inc kfb)" = 1 ]; then PREV=$(MODE=kfb ARMS="$KFB_ARMS" $SB $(dep $DEPK) --time=$KFB_TIME --job-name=${JOBPFX}_kfb $CODE/scripts/bouchet/frz_gpu.sbatch); DEPK=afterany; fi; j6=$PREV
if [ "$(inc score)" = 1 ]; then PREV=$(SCORE_ARGS="$SC_ARMS $SCORE_EXTRA ${SCORE_ARGS:-}" $SB $(dep $DEPK) --job-name=${JOBPFX}_score $CODE/scripts/bouchet/frz_score.sbatch); fi; j7=$PREV
echo "chain: verify $j0 prep $j1 gpu_a $j2 mid $j3 gpu_b $j4 fin $j5 kfb $j6 score $j7 (last job = scorer: wait for $j7) root $ROOT armset $ARMSET" | tee -a $S/frozen/STATUS.md
echo $j7 > $ROOT/LAST_JOB
for g in "$j6" "$j4" "$j2"; do [ -n "$g" ] && [ "$g" != "-" ] && { echo "$g" > $ROOT/LAST_GPU_JOB; break; }; done
