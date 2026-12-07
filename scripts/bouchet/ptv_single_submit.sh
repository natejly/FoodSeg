#!/bin/bash
# Submit the development three-volume replay (eval.plates_threevol; CPU only) on the SINGLE-FOOD DEVELOPMENT scenes of the pipeline benchmark (docs/MF3D_SINGLE.md section 3; chain root $S/mf3d/arms/main, set `easy`)
# through the existing scripts/bouchet/ptv.sbatch.  A wrapper: it computes nothing and changes no computation.  ptv_submit.sh has fixed tags for the plate roots (ARM=FROZEN1, CAP=T2) and is not edited; this script gives
# ptv.sbatch the single-food root, the arm, its capture and an EXPLICIT list of scene ids.  ONLY the 51 development scenes: the list is results/mf3d/arms/dev_sids.txt of this repository (51 ids; an id outside it, and any id of
# the range s996000-s997999, is refused before anything is sent), and on the cluster the chain root's own list ROOT/lists/<cap>.txt must hold exactly those 51 scenes (compared before anything is submitted).  The 28 held-out
# single-food objects are never named, listed or read.  Nothing runs on the login node but shell and sbatch.
#   bash scripts/bouchet/ptv_single_submit.sh CODE_DIR ARM smoke|full [NSHARD] [DEPENDENCY]
#     ARM      BASE (T0, shipped chain) | CAP (T2, shipped) | SEG (T0, frozen chain) | FROZEN1 (T2, frozen chain): the four arms eval.plates_threevol covers (NAM8, GTM_*, ORN_* it does not)
#     smoke    the scenes of env SMOKE_SCENES (default "s998027 s998046": the plane-path scene of FROZEN1 and the one of BASE, so both identity branches run), array of 2 tasks
#     full     the 51 development scenes, array of 17 tasks (3 cells each); NSHARD overrides the array size
#     env      MEM (12G), TL (02:00:00), CPUS (2) set the task size
# TAG = single_<arm in lower case> (full) | smoke_single_<arm in lower case> (smoke).  Output below $S/fullplates/tv/<TAG> only (created here); the chain root is only READ.  Job ids go to $S/fullplates/JOBS.txt.
# Prints one line: the two job ids.  Make no call when ~/.ssh/cm is empty (only the owner can log in again): the script then stops with exit 4 before any call.
set -euo pipefail
CODE=${1:?code dir (a tree deployed by ptv_deploy.sh)}; ARM=${2:?BASE|CAP|SEG|FROZEN1}; MODE=${3:?smoke|full}; NS=${4:-}; DEP=${5:-}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
ROOT=$S/mf3d/arms/main; VARIANT=iphone_v2; POSES=arkit
case "$ARM" in
  BASE|SEG)     CAPT=T0 ;;
  CAP|FROZEN1)  CAPT=T2 ;;
  *) echo "ARM must be BASE, CAP, SEG or FROZEN1 (the arms of eval.plates_threevol)" >&2; exit 2 ;;
esac
case "$MODE" in smoke|full) ;; *) echo "MODE must be smoke or full" >&2; exit 2 ;; esac
DEVLIST=$REPO/results/mf3d/arms/dev_sids.txt
mapfile -t DEV < <(grep -v '^[[:space:]]*$' "$DEVLIST")
[ "${#DEV[@]}" -eq 51 ] || { echo "$DEVLIST must hold exactly the 51 development scenes (it holds ${#DEV[@]})" >&2; exit 2; }
for s in "${DEV[@]}"; do [[ $s =~ ^s998[0-9]{3}$ ]] || { echo "REFUSED: $s is not a single-food scene id" >&2; exit 2; }; done
if [ "$MODE" = smoke ]; then
  read -r -a IDS <<< "${SMOKE_SCENES:-s998027 s998046}"; : "${NS:=2}"
  for s in "${IDS[@]}"; do
    [[ $s =~ ^s[0-9]{6}$ ]] || { echo "REFUSED: $s is not a scene id" >&2; exit 2; }
    printf '%s\n' "${DEV[@]}" | grep -qx "$s" || { echo "REFUSED: $s is not one of the 51 development scenes of $DEVLIST" >&2; exit 2; }
  done
else
  IDS=("${DEV[@]}"); : "${NS:=17}"
fi
{ [[ $NS =~ ^[0-9]+$ ]] && [ "$NS" -ge 1 ] && [ "$NS" -le "${#IDS[@]}" ]; } || { echo "NSHARD must be an integer from 1 to ${#IDS[@]}" >&2; exit 2; }
LOWER=$(echo "$ARM" | tr 'A-Z' 'a-z'); TAG=single_$LOWER; [ "$MODE" = smoke ] && TAG=smoke_single_$LOWER
MEM=${MEM:-12G}; TL=${TL:-02:00:00}; CPUS=${CPUS:-2}; TV=$S/fullplates/tv/$TAG; SCENES=$TV/scenes.txt
[ "$(ls "$HOME/.ssh/cm" 2>/dev/null | wc -l)" -gt 0 ] || { echo "no ssh socket in ~/.ssh/cm: no call made (only the owner can log in again)" >&2; exit 4; }
DEPARG=""; [ -n "$DEP" ] && DEPARG="--dependency=$DEP"
REST="TAG=$TAG,ROOT=$ROOT,SCENES=$SCENES,VARIANT=$VARIANT,NSHARD=$NS,ARM=$ARM,CAP=$CAPT,POSES=$POSES"
COMMON="CODE=$CODE,$REST"
$SSH bouchet "set -e; mkdir -p $S/fullplates/logs $TV; printf '%s\n' ${DEV[*]} | sort > $TV/dev_sids_sorted.txt; printf '%s\n' ${IDS[*]} > $SCENES; test -s $SCENES; test -s $ROOT/lists/$CAPT.txt; test -s $CODE/COMMIT; test -s $CODE/scripts/bouchet/ptv.sbatch
cut -f2 $ROOT/lists/$CAPT.txt | xargs -n1 basename | sort | cmp -s - $TV/dev_sids_sorted.txt || { echo \"the chain's list $ROOT/lists/$CAPT.txt is not exactly the 51 development scenes\" >&2; exit 3; }
if [ -e $TV/CODE_COMMIT ] && [ \"\$(cat $TV/CODE_COMMIT)\" != \"\$(cat $CODE/COMMIT)\" ]; then echo \"$TV holds the code state \$(cat $TV/CODE_COMMIT), not \$(cat $CODE/COMMIT): use a fresh output root\" >&2; exit 3; fi
RUNJ=\$(sbatch --parsable --export=ALL,$COMMON,KIND=run --array=0-$((NS - 1)) --job-name=ptv_run_$TAG --cpus-per-task=$CPUS --mem=$MEM --time=$TL $DEPARG $CODE/scripts/bouchet/ptv.sbatch)
COLJ=\$(sbatch --parsable --export=ALL,$COMMON,KIND=collect,RUN_JOB=\$RUNJ --dependency=afterany:\$RUNJ --job-name=ptv_col_$TAG --cpus-per-task=1 --mem=4G --time=00:30:00 $CODE/scripts/bouchet/ptv.sbatch)
echo \"\$(date -Is) tag=$TAG mode=$MODE arm=$ARM cap=$CAPT scenes=${#IDS[@]} code=\$(cat $CODE/COMMIT) nshard=$NS run=\$RUNJ collect=\$COLJ\" >> $S/fullplates/JOBS.txt
echo \"tag $TAG: run array \$RUNJ (0-$((NS - 1))), collector \$COLJ\""
