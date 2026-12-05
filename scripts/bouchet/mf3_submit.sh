#!/bin/bash
# MF3D EASY-single: submit the chain.  LOGIN-NODE bash only (NO python); run it on the cluster (through the allowed ssh form) from the deployed code dir:
#   bash $CODE/scripts/bouchet/mf3_submit.sh $CODE            (CODE = $S/mf3d/code_<sha8>, printed by mf3_deploy.sh)
# Steps: mf3_prep.sh (layout, plan files, collision links)  ->  mf3_smoke (CPU, 2 scenes)  ->  array mf3_scene (one task per scene, --dependency=afterok:<smoke> --kill-on-invalid-dep=yes, throttle THROTTLE)  ->  mf3_final
# (--dependency=afterany:<array>; lists + ctl/DONE).  Variables are exported and passed with `sbatch --export=ALL` (comma lists in --export silently truncate).
#   SMOKE=0        skip the smoke (the array then has no dependency)
#   SIDS="s998000 s998001"   canary: an array of exactly those ids (the final job then judges only them and writes no FINAL_OK)
#   THROTTLE=12    array concurrency (GPUs in use)
#   DRY=1          print every command, submit nothing (prep is not run either)
#   SMOKE_SIDS     the two smoke ids; default: the first MetaFood3D scene and the first open-licence scene of the plan (read from assets_easy.jsonl, line k = line k of ids.txt)
set -uo pipefail
CODE=${1:-${CODE:?usage: mf3_submit.sh <codedir>}}
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
ROOT=${MF3_ROOT:-$S/mf3d}
SMOKE=${SMOKE:-1}; THROTTLE=${THROTTLE:-12}; DRY=${DRY:-0}; SIDS=${SIDS:-}
fail() { echo "REFUSED: $*" >&2; exit 1; }
[ -d "$CODE/scripts/bouchet" ] || fail "$CODE is not a deployed code dir"
for f in mf3_scene.sbatch mf3_final.sbatch mf3_smoke.sbatch mf3_prep.sh; do [ -f "$CODE/scripts/bouchet/$f" ] || fail "$CODE/scripts/bouchet/$f missing"; done
case "$THROTTLE" in ''|*[!0-9]*) fail "THROTTLE must be a number";; esac
run() { if [ "$DRY" = 1 ]; then echo "DRY: $*"; else "$@"; fi; }
lines() { grep -c '' "$1"; }
# plan files: the deployed copy before prep, $ROOT/plan afterwards
PLAN=$CODE/results/mf3d/plan; [ -s "$ROOT/plan/ids.txt" ] && PLAN=$ROOT/plan
if [ ! -s "$PLAN/ids.txt" ] || [ ! -s "$PLAN/assets_easy.jsonl" ]; then
  if [ "$DRY" = 1 ]; then PLAN=""; else fail "no plan files under $CODE/results/mf3d/plan"; fi
fi
for s in $SIDS; do case "$s" in s998[0-9][0-9][0-9]) ;; *) fail "$s is not an EASY scene id (s998000-s998999)";; esac; done
NTASK=0
if [ -n "$SIDS" ]; then NTASK=$(printf '%s\n' $SIDS | grep -c ''); elif [ -n "$PLAN" ]; then NTASK=$(lines "$PLAN/ids.txt"); fi
if [ "$NTASK" -lt 1 ] && [ "$DRY" != 1 ]; then fail "no scene to run"; fi
# the two smoke scenes
if [ -z "${SMOKE_SIDS:-}" ] && [ "$SMOKE" = 1 ]; then
  if [ -n "$PLAN" ] && [ "$(lines "$PLAN/assets_easy.jsonl")" = "$(lines "$PLAN/ids.txt")" ]; then
    LM=$(grep -n -m1 -E '"id": ?"metafood3d_' "$PLAN/assets_easy.jsonl" | cut -d: -f1)
    LO=$(grep -n -m1 -v -E '"id": ?"metafood3d_' "$PLAN/assets_easy.jsonl" | cut -d: -f1)
    SM=""; SO=""
    [ -n "$LM" ] && SM=$(sed -n "${LM}p" "$PLAN/ids.txt")
    [ -n "$LO" ] && SO=$(sed -n "${LO}p" "$PLAN/ids.txt")
    SMOKE_SIDS="$SM $SO"; SMOKE_SIDS=$(echo $SMOKE_SIDS)
    [ -n "$SMOKE_SIDS" ] || fail "cannot pick the smoke scenes: set SMOKE_SIDS"
    [ -n "$SO" ] || echo "NOTE: the plan holds no open-licence scene: the smoke runs the MetaFood3D scene only" >&2
  elif [ "$DRY" = 1 ]; then
    SMOKE_SIDS="<first-metafood3d-scene> <first-open-licence-scene>"
  else
    fail "assets_easy.jsonl and ids.txt differ in length: set SMOKE_SIDS to two scene ids"
  fi
fi
export CODE MF3_ROOT=$ROOT SIDS SMOKE_SIDS="${SMOKE_SIDS:-}"
echo "code $CODE | root $ROOT | scenes $NTASK${SIDS:+ (canary: $SIDS)} | throttle $THROTTLE | smoke $SMOKE${SMOKE_SIDS:+ ($SMOKE_SIDS)} | dry $DRY"
run bash "$CODE/scripts/bouchet/mf3_prep.sh" "$CODE" || fail "mf3_prep.sh failed"
# stale markers of an earlier submission would end the wait at once
run rm -f "$ROOT/ctl/DONE" "$ROOT/FAILED" "$ROOT/lists/FINAL_OK"
sub() {   # sub NAME sbatch-args...: sbatch --parsable; in a dry run print the command and return a placeholder job id
  local name=$1; shift
  if [ "$DRY" = 1 ]; then echo "DRY: sbatch --parsable $*" >&2; echo "<${name}_job>"; else sbatch --parsable "$@"; fi
}
SMOKE_J=""
if [ "$SMOKE" = 1 ]; then
  SMOKE_J=$(sub smoke --export=ALL "$CODE/scripts/bouchet/mf3_smoke.sbatch") || fail "sbatch of the smoke failed"
fi
LAST=$((NTASK > 0 ? NTASK - 1 : 0))
# --kill-on-invalid-dep=yes: a smoke that fails makes the afterok dependency impossible; Slurm then CANCELS the pending array (instead of leaving it pending as DependencyNeverSatisfied), the final job
# (afterany:<array>) runs and writes an INCOMPLETE ctl/DONE, so the wait ends by itself
ARR_J=$(sub array --export=ALL "--array=0-$LAST%$THROTTLE" ${SMOKE_J:+--dependency=afterok:$SMOKE_J --kill-on-invalid-dep=yes} "$CODE/scripts/bouchet/mf3_scene.sbatch") || fail "sbatch of the array failed"
FIN_J=$(sub final --export=ALL --dependency=afterany:$ARR_J "$CODE/scripts/bouchet/mf3_final.sbatch") || fail "sbatch of the final job failed"
echo "smoke job: ${SMOKE_J:-none}"
echo "array job: $ARR_J ($NTASK tasks, throttle $THROTTLE)"
echo "final job: $FIN_J"
echo "wait:  bash scripts/tools/cluster_wait.sh --prefix mf3_ --marker \"$ROOT/ctl/DONE\" --fail-marker \"$ROOT/FAILED\""
echo "after it: read the first word of $ROOT/ctl/DONE (COMPLETE = every scene has a done or dead marker); lists in $ROOT/lists (summary.json, FINAL_OK); progress without python: ls $ROOT/state/done | wc -l ; ls $ROOT/state/dead | wc -l"
