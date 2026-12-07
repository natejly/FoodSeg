#!/bin/bash
# THE ONE COMMAND of the CONFIRM-2 test (confirm2/DESIGN_DECISIONS.md section 4, confirm2/DESIGN_chain.md).  RUN ON THE CLUSTER (login node: bash, awk, sha256sum, sbatch; no python).  Issued ONCE after the seal:
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p <cluster> 'bash <CODE>/scripts/bouchet/frz_c2_confirm.sh <CODE> <SEALDIR>'
#     CODE     the deployed code dir of the SEALED commit (scripts/bouchet/frz_c2_deploy.sh); this script must be the copy inside it
#     SEALDIR  the directory written by `python -m eval.c2_seal seal` (scripts/bouchet/frz_c2_seal.sh): SEAL2.json, META.json, SEAL2.flat, SEAL2.files.sha256, lists/<root>/{T0,T2}.txt, s9seal/
# THE SEAL IS THE AUTHORITY.  A DO_NOT_SCORE marker in the capture directory is enforced by no runner, no scorer and not by this script; what protects the data is the seal, the one-run rules below and the monitoring protocol.
# What it does, in this order of dependency (every chain is scripts/bouchet/frz_all.sh WITH the seal argument, unchanged):
#   0. refuses unless every pre-flight check passes (nothing is submitted before): the seal files and the code dir against the flat records of the seal (sha256sum, no python), the CONFIRM-1 seal's 810 files, the lists and
#      META.json, the commit, no output directory / replay directory (<dir of BASE>/tv/<root> of every root with a replay: the replay refuses an existing one, and it must be found before the first submission, not in the middle of it) /
#      RUN_MARKER / earlier launch, the scratch purge date, no stray FROZEN-1 or replay environment variable, the GPU partition (sbatch --test-only);
#   1. a HELD no-op gate job: every chain depends on it and it is released only after EVERYTHING is submitted (a failed submission cancels all: nothing has run on a scan);
#   2. one frz_all.sh chain per root of the table below; the GPU jobs are pinned to $GPU_PART by the sbatch shim (scripts/bouchet/frz_c2_sbatch_shim.sh, first in PATH while the chains are submitted: frz_all.sh calls sbatch by name);
#   3. the three-volume replay per root with replay=1, after the root's last job:  bash $CODE/scripts/bouchet/frz_c2_tv_submit.sh <CODE> <ROOT_DIR> <ROOT_NAME> <SEAL2.json> <AFTER_JOBID>  (last stdout line = its last job id);
#   4. the arm scorer, ONE job, after every root's scorer and every collector:  sbatch --parsable --dependency=afterany:<ids> $CODE/scripts/bouchet/frz_c2_arms.sbatch  with the environment CODE, BASE, SEAL (the script must source frz_c2_once.sh and take $BASE/ARMS.ONCE: a pre-flight refusal otherwise);
#   5. the marker job (RUN_DONE: states, partitions and nodes of every job), after everything.
# env: CONFIG=real (default) | rehearsal   DRYRUN=1 (pre-flight checks, then PRINTS the job graph; creates and submits nothing)   HOOKS=all (default) | none (no replay, no arm scorer: the rehearsal)
#      BASE (output base; default $S/frozen2/c2, rehearsal $S/frozen2/rehearsal/c2)   GPU_PART (default gpu_h200; none or empty = no pin)   S (scratch root)   PURGE_DEADLINE (default 2027-01-02; none = no check)
# The roots are DATA (the tables below): one more line is one more root (kind chain) or one more job (kind extra: a command that prints a job id as its last line, run after the named root).
set -euo pipefail
CODE=${1:?CODE}; SEALDIR=${2:?SEALDIR}
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CONFIG=${CONFIG:-real}; DRYRUN=${DRYRUN:-0}; HOOKS=${HOOKS:-all}

# ---- THE TABLES.  kind chain:  chain|name|listdir (under SEALDIR)|seal (under SEALDIR)|armset|variant|rootname|caps|nsh|after|replay|jobprefix|optional
#        after = - (independent) or the name of a root whose last job it waits for (afterany);  nsh = - (the frz_all.sh default, 56) or the array size;  replay = 1: the three-volume replay runs on this root;
#        optional = 1: the root is skipped when the seal holds none.   kind extra:  extra|name|after root|command (WRITE THE LINE IN SINGLE QUOTES; the command prints a job id as its last line; $CODE $BASE $SEAL are substituted, $C2_AFTER = the root's last job)
ROOTS_REAL=(
  "chain|main|lists/main|SEAL2.json|all|iphone_v2||T0,T2|-|-|1|fz2m|0"
  "chain|rep2|lists/rep2|SEAL2.json|variant|iphone_v2|rep2|T0,T2|-|-|1|fz2r2|0"
  "chain|rep3|lists/rep3|SEAL2.json|variant|iphone_v2|rep3|T0,T2|-|-|1|fz2r3|0"
  "chain|v3b_nom|lists/v3b_nom|SEAL2.json|variant|v3b_nom||T0,T2|-|-|1|fz2vn|0"
  "chain|v3b_high|lists/v3b_high|SEAL2.json|variant|v3b_high||T0,T2|-|-|1|fz2vh|0"
  "chain|s9|s9seal/lists/main|s9seal/SEAL2_S9.json|base|iphone_v2||T0|-|main|0|fz2s9|0"
)
ROOTS_REHEARSAL=(
  "chain|main|lists/main|SEAL2.json|all|iphone_v2||T0,T2|8|-|1|fr2m|0"
  "chain|rep2|lists/rep2|SEAL2.json|variant|iphone_v2|rep2|T0,T2|8|-|1|fr2r2|0"
  "chain|rep3|lists/rep3|SEAL2.json|variant|iphone_v2|rep3|T0,T2|8|-|1|fr2r3|0"
)
case "$CONFIG" in
  real)      ROOTS=("${ROOTS_REAL[@]}");      BASE=${BASE:-$S/frozen2/c2};           PFX=fz2; PURGE_DEADLINE=${PURGE_DEADLINE:-2027-01-02};;
  rehearsal) ROOTS=("${ROOTS_REHEARSAL[@]}"); BASE=${BASE:-$S/frozen2/rehearsal/c2}; PFX=fr2; PURGE_DEADLINE=${PURGE_DEADLINE:-none};;
  *) echo "REFUSED: CONFIG must be real | rehearsal"; exit 2;;
esac
GPU_PART=${GPU_PART-gpu_h200}
case "$HOOKS" in all|none) ;; *) echo "REFUSED: HOOKS must be all | none"; exit 2;; esac
LOGS=$S/frozen2/logs
TVB=$(dirname "$BASE")/tv       # where frz_c2_tv_submit.sh writes (its default TV_BASE = <dir of the sealed base>/tv; TV_BASE itself is refused below)
die() { echo "REFUSED: $*" >&2; exit 2; }
echo "CONFIRM-2 launcher (config $CONFIG, hooks $HOOKS, dryrun $DRYRUN): THE SEAL IS THE AUTHORITY; the DO_NOT_SCORE marker of the capture directory is enforced by no code."

# ---- pre-flight (read-only; every failure refuses before anything is submitted)
for v in FROM SCORE_ARGS NOORACLE AFTER ARMSET ROOTNAME VARIANT CAPS JOBPFX NSH CPU_TIME GPUA_TIME GPUB_TIME KFB_TIME TV_BASE TV_LOGS RERUN RERUN_JOB RERUN_LOG ARMS_RERUN ARMS_RERUN_JOB ARMS_RERUN_LOG; do
  [ -z "${!v+x}" ] || die "the environment variable $v is set: the one command takes none of the frz_all.sh variables (they change what a chain does) and none of the replay variables TV_BASE, TV_LOGS, RERUN, RERUN_JOB, RERUN_LOG or the arm scorer's ARMS_RERUN, ARMS_RERUN_JOB, ARMS_RERUN_LOG (they change where the replay writes, whether it refuses an existing directory and whether anything is re-run: the launcher never starts a re-run, only a person does, after a logged decision, 8.4)"
done
for p in "$CODE" "$SEALDIR" "$BASE"; do
  case "$p" in *frozen/confirm*|*confirmcap*|*seal2*|*confirm2*) die "the path $p contains a substring the guards of the sealed trees refuse (frozen/confirm, confirmcap, seal2, confirm2)";; esac
done
CODE=$(readlink -f "$CODE"); SEALDIR=$(readlink -f "$SEALDIR"); SEAL=$SEALDIR/SEAL2.json
[ "$(readlink -f "$0")" = "$CODE/scripts/bouchet/frz_c2_confirm.sh" ] || die "this script is not the copy inside $CODE (run $CODE/scripts/bouchet/frz_c2_confirm.sh)"
need() { [ -e "$1" ] || die "$1 is missing"; [ "${2:-}" = empty_ok ] || [ -s "$1" ] || die "$1 is empty"; }
for f in SEAL2.json META.json SEAL2.flat SEAL2.files.sha256 SEAL2.json.sha256; do need "$SEALDIR/$f"; done
need "$SEALDIR/SEAL2.absent" empty_ok
FLAT=$SEALDIR/SEAL2.flat
flat() { awk -v k="$1" '{ v = $NF; $NF = ""; sub(/[ \t]+$/, ""); if ($0 == k) { print v; exit } }' "$FLAT"; }
sha_of() { sha256sum "$1" | cut -d' ' -f1; }
[ "$(flat schema)" = "c2_seal/1" ] || die "SEAL2.flat has an unknown schema"
for r in $(awk '$1 == "list" && $3 == "T0" && NF == 4 { print $2 }' "$FLAT"); do
  case " main rep2 rep3 v3b_nom v3b_high s9 " in *" $r "*) ;; *) die "the seal holds a root $r that is not one of the registered roots (main rep2 rep3 v3b_nom v3b_high s9): its scenes are not part of this test and no list or job may name them (2.1, 8.4)";; esac
done
CODE_COMMIT=$(cat "$CODE/COMMIT" 2>/dev/null || true); SEAL_COMMIT=$(flat commit)
[ -n "$CODE_COMMIT" ] && [ "${SEAL_COMMIT#"$CODE_COMMIT"}" != "$SEAL_COMMIT" ] || die "the code dir holds commit '$CODE_COMMIT', the seal is for '$SEAL_COMMIT'"
(cd "$SEALDIR" && sha256sum -c --quiet SEAL2.json.sha256 >/dev/null 2>&1) || die "SEAL2.json does not hash to SEAL2.json.sha256"
(cd "$CODE" && sha256sum -c --quiet "$SEALDIR/SEAL2.files.sha256" >/dev/null 2>&1) || die "the code dir differs from the files of SEAL2 (sha256sum -c)"
while read -r p; do [ -z "$p" ] || [ ! -e "$CODE/$p" ] || die "$p exists in the code dir but the seal records it as absent"; done < "$SEALDIR/SEAL2.absent"
[ "$(sha_of "$SEALDIR/META.json")" = "$(flat meta_sha256)" ] || die "META.json does not hash to the sealed value"
need "$CODE/SEAL1_HASHES.txt"; need "$CODE/SEAL1_ABSENT.txt" empty_ok; need "$CODE/DEPLOY_VERIFY.txt"
(cd "$CODE" && sha256sum -c --quiet SEAL1_HASHES.txt >/dev/null 2>&1) || die "the code dir differs from the 810 files of the CONFIRM-1 seal (sha256sum -c)"
while read -r p; do [ -z "$p" ] || [ ! -e "$CODE/$p" ] || die "$p exists in the code dir but the CONFIRM-1 seal records it as absent"; done < "$CODE/SEAL1_ABSENT.txt"
[ $(( $(wc -l < "$CODE/SEAL1_HASHES.txt") + $(wc -l < "$CODE/SEAL1_ABSENT.txt") )) = 810 ] || die "the CONFIRM-1 record does not hold 810 files"
grep -q "seal verified (810 files)" "$CODE/DEPLOY_VERIFY.txt" || die "$CODE/DEPLOY_VERIFY.txt does not say 'seal verified (810 files)'"
need "$CODE/SEAL2_VERIFY.txt"
grep -q "seal2 verified" "$CODE/SEAL2_VERIFY.txt" || die "$CODE/SEAL2_VERIFY.txt does not say 'seal2 verified' (VERIFY_SEAL2=1 bash scripts/bouchet/frz_c2_deploy.sh <commit> <sealdir>)"
RUN_ROOTS=()
for line in "${ROOTS[@]}"; do
  IFS='|' read -r kind name listdir sealrel armset variant rootname caps nsh after replay pfx optional <<< "$line"
  [ "$kind" = chain ] || continue
  case "$sealrel" in SEAL2.json) key="list $name";; *) key="s9seal list main";; esac
  if [ -z "$(flat "$key T0")" ]; then
    [ "$optional" = 1 ] || die "the seal holds no root $name"
    echo "skip root $name: the seal holds no such root"; continue
  fi
  for c in T0 T2; do
    need "$SEALDIR/$listdir/$c.txt"
    [ "$(sha_of "$SEALDIR/$listdir/$c.txt")" = "$(flat "$key $c")" ] || die "$SEALDIR/$listdir/$c.txt does not hash to the sealed list $name/$c"
  done
  if [ "$sealrel" != SEAL2.json ]; then
    [ "$(sha_of "$SEALDIR/$sealrel")" = "$(flat s9seal_sha256)" ] || die "$sealrel does not hash to the value in SEAL2.flat"
    [ "$(sha_of "$SEALDIR/$(dirname "$(dirname "$listdir")")/META.json")" = "$(flat s9seal_meta_sha256)" ] || die "the companion META.json does not hash to the sealed value"
  fi
  [ ! -e "$BASE/$name" ] || die "the output directory $BASE/$name exists (one run per root)"
  if [ "$replay" = 1 ] && [ "$HOOKS" = all ]; then
    [ ! -e "$TVB/$name" ] || die "the replay directory $TVB/$name exists (frz_c2_tv_submit.sh writes there and refuses an existing directory: one run per root; found here, before the first submission, instead of in the middle of it)"
    [ ! -e "$TVB/$name.ONCE" ] || die "the replay marker $TVB/$name.ONCE exists: a replay of the root $name was started before, and no second replay of a root is allowed (8.4); the marker is beside the directory so that deleting the directory does not free the root (frz_c2_once.sh)"
  fi
  RUN_ROOTS+=("$line")
done
[ "${#RUN_ROOTS[@]}" -gt 0 ] || die "no root to run"
for x in arms ARMS.ONCE RUN_DONE LAUNCH.begin LAUNCH.json LAUNCH_FAILED; do [ ! -e "$BASE/$x" ] || die "$BASE/$x exists (one launch only; a failed launch is for the planner to clear)"; done
if [ "$PURGE_DEADLINE" != none ]; then
  TODAY=${C2_TODAY:-$(date +%F)}
  [ "$TODAY" \< "$PURGE_DEADLINE" ] || die "today ($TODAY) is on or after $PURGE_DEADLINE: the scans on scratch reach the purge age"
fi
for f in frz_all.sh frz_cpu.sbatch frz_gpu.sbatch frz_score.sbatch frz_c2_sbatch_shim.sh frz_c2_done.sh; do [ -f "$CODE/scripts/bouchet/$f" ] || die "$CODE/scripts/bouchet/$f is missing"; done
if [ "$HOOKS" = all ]; then
  for f in frz_c2_tv_submit.sh frz_c2_arms.sbatch frz_c2_once.sh; do [ -f "$CODE/scripts/bouchet/$f" ] || die "$CODE/scripts/bouchet/$f is missing"; done
  grep -q 'frz_c2_once.sh' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" && grep -q 'ARMS.ONCE' "$CODE/scripts/bouchet/frz_c2_arms.sbatch" || die "frz_c2_arms.sbatch does not use frz_c2_once.sh and the marker ARMS.ONCE: the arm scorer must take $BASE/ARMS.ONCE before it scores (a second scoring of these plates is impossible once it exists) and follow the re-run rule of that file (8.4)"
fi
PIN=0; if [ -n "$GPU_PART" ] && [ "$GPU_PART" != none ]; then PIN=1; fi
if [ "$DRYRUN" != 1 ]; then
  command -v sbatch >/dev/null || die "sbatch not found"
  command -v scontrol >/dev/null || die "scontrol not found"
  if [ "$PIN" = 1 ]; then
    sbatch --test-only --partition="$GPU_PART" --gpus=1 --account=cpsc4900 --cpus-per-task=6 --mem=80G --time=10:00:00 --wrap true >/dev/null 2>&1 || die "sbatch --test-only refuses the GPU partition $GPU_PART with the limits of frz_gpu.sbatch"
  fi
fi

# ---- the graph
SUBMITTED=""; IDS=""; JOBLINES=()
declare -A LAST
fail_launch() {
  echo "FATAL: $*" >&2
  if [ "$DRYRUN" != 1 ]; then
    # Cancel every job of this launch EXCEPT the gate: a cancelled gate counts as ended for `afterany`, so cancelling it first (or leaving a chain job that nobody listed, such as the part of a chain whose frz_all.sh failed
    # half way) would start the dependents.  The gate stays HELD on purpose; with no job left behind it it is harmless.  The sweep finds jobs by the launch's job-name prefix.
    SWEEP=$(squeue -h -u "$USER" -o '%i %j' 2>/dev/null | awk -v p="$PFX" -v g="${PFX}_gate" 'index($2, p) == 1 && $2 != g { split($1, a, "_"); print a[1] }' | sort -u | tr '\n' ' ' || true)
    KNOWN=""; for j in $SUBMITTED; do [ "$j" = "${GATE:-}" ] || KNOWN="$KNOWN $j"; done
    ALLC=$(echo "$KNOWN $SWEEP" | tr ' ' '\n' | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ' || true)
    if [ -n "$ALLC" ]; then scancel $ALLC 2>/dev/null || true; fi
    { echo "$(date -Is) $*"; echo "cancelled: $ALLC"; echo "gate ${GATE:-none} left held on purpose"; } > "$BASE/LAUNCH_FAILED"
    echo "cancelled the jobs of this launch ($ALLC); the gate ${GATE:-none} was never released and stays HELD (cancel it only after nothing depends on it), so nothing ran on a scan; RUN_MARKERs and output directories are left for the planner" >&2
  fi
  exit 1
}
chain_ids() { sed -n 's/^chain: \(.*\) (last job.*$/\1/p' | tr ' ' '\n' | grep -E '^[0-9]+$' | awk '!seen[$0]++' | tr '\n' ' ' || true; }     # a skipped stage repeats the id before it
N=0
sym() { N=$((N + 1)); printf 'J%02d' "$N"; }
echo "seal: $SEAL (sha256 $(sha_of "$SEAL")); code $CODE (commit $SEAL_COMMIT); base $BASE; gpu pin: $([ "$PIN" = 1 ] && echo "$GPU_PART" || echo off)"
if [ "$DRYRUN" = 1 ]; then
  echo "== JOB GRAPH (DRYRUN: nothing is created or submitted; J.. are symbolic ids, X.last = the last job of root X) =="
  GATE=$(sym); echo "gate      $GATE held no-op job ${PFX}_gate; every chain depends on it; released after the last submission"
else
  mkdir -p "$BASE" "$LOGS"
  ( set -o noclobber; echo "$(date -Is) $USER code=$CODE seal=$SEAL" > "$BASE/LAUNCH.begin" ) 2>/dev/null || die "$BASE/LAUNCH.begin exists (a launch is under way or was made)"
  GATE=$(sbatch --parsable --hold --job-name=${PFX}_gate --account=cpsc4900 --partition=day --time=00:05:00 --cpus-per-task=1 --mem=1G --output=$LOGS/%x-%j.out --wrap "true") || fail_launch "the gate job could not be submitted"
  SUBMITTED="$GATE"
  echo "gate $GATE held (released by this script after the last submission: scontrol release $GATE)"
  if [ "$PIN" = 1 ]; then
    SHIM=$BASE/.shim; mkdir -p "$SHIM"; ln -sfn "$CODE/scripts/bouchet/frz_c2_sbatch_shim.sh" "$SHIM/sbatch"
    ORIG_PATH=$PATH; C2_REAL_SBATCH=$(command -v sbatch); export C2_REAL_SBATCH C2_GPU_PART=$GPU_PART C2_SHIM_LOG=$BASE/gpu_pin.log
    export PATH="$SHIM:$PATH"
  fi
fi
for line in "${RUN_ROOTS[@]}"; do
  IFS='|' read -r kind name listdir sealrel armset variant rootname caps nsh after replay pfx optional <<< "$line"
  if [ "$DRYRUN" = 1 ]; then
    dep=$GATE; [ "$after" = "-" ] || dep="$GATE:$after.last"
    echo "chain     $name armset=$armset variant=$variant rootname=${rootname:--} caps=$caps nsh=$nsh lists=$SEALDIR/$listdir seal=$SEALDIR/$sealrel root=$BASE/$name jobprefix=$pfx after=$dep"
    LAST[$name]="$name.last"
    continue
  fi
  dep=$GATE; [ "$after" = "-" ] || dep="$GATE:${LAST[$after]:?the root $after is not run before $name}"
  envs=(AFTER="$dep" ARMSET="$armset" VARIANT="$variant" CAPS="$caps" JOBPFX="$pfx")
  [ -z "$rootname" ] || envs+=(ROOTNAME="$rootname")
  [ "$nsh" = "-" ] || envs+=(NSH="$nsh")
  out=""
  out=$(env "${envs[@]}" bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$BASE/$name" "$SEALDIR/$listdir" "$SEALDIR/$sealrel") || { SUBMITTED="$SUBMITTED $(echo "$out" | chain_ids)"; fail_launch "frz_all.sh failed for the root $name"; }
  echo "$out" | tee -a "$BASE/launch.log"
  SUBMITTED="$SUBMITTED $(echo "$out" | chain_ids)"
  LAST[$name]=$(cat "$BASE/$name/LAST_JOB")
  [[ ${LAST[$name]} =~ ^[0-9]+$ ]] || fail_launch "no LAST_JOB for the root $name"
  IDS="$IDS:${LAST[$name]}"
  JOBLINES+=("chain $name last ${LAST[$name]} after $dep armset $armset")
done
if [ "$DRYRUN" != 1 ] && [ "$PIN" = 1 ]; then PATH=$ORIG_PATH; fi
DRYIDS=""
for line in "${RUN_ROOTS[@]}"; do
  IFS='|' read -r kind name listdir sealrel armset variant rootname caps nsh after replay pfx optional <<< "$line"
  DRYIDS="$DRYIDS${DRYIDS:+,}$name.last"
  [ "$replay" = 1 ] && [ "$HOOKS" = all ] || continue
  if [ "$DRYRUN" = 1 ]; then
    echo "replay    $name after=$name.last: bash $CODE/scripts/bouchet/frz_c2_tv_submit.sh $CODE $BASE/$name $name $SEAL $name.last"
    DRYIDS="$DRYIDS,tv_$name.last"
    continue
  fi
  tvout=""
  tvout=$(bash "$CODE/scripts/bouchet/frz_c2_tv_submit.sh" "$CODE" "$BASE/$name" "$name" "$SEAL" "${LAST[$name]}") || { echo "$tvout" >> "$BASE/launch.log"; fail_launch "the replay submission failed for the root $name"; }
  echo "$tvout" >> "$BASE/launch.log"
  tvid=$(echo "$tvout" | tail -n 1)
  [[ $tvid =~ ^[0-9]+$ ]] || fail_launch "the replay submission of $name did not end with a job id (got '$tvid')"
  SUBMITTED="$SUBMITTED $tvid"; IDS="$IDS:$tvid"
  JOBLINES+=("replay $name last $tvid after ${LAST[$name]}")
done
for line in "${ROOTS[@]}"; do
  IFS='|' read -r kind name xafter xcmd <<< "$line"
  [ "$kind" = extra ] || continue
  [ -n "${LAST[$xafter]:-}" ] || continue
  cmd=${xcmd//\$CODE/$CODE}; cmd=${cmd//\$BASE/$BASE}; cmd=${cmd//\$SEAL/$SEAL}
  if [ "$DRYRUN" = 1 ]; then echo "extra     $name after=$xafter.last: $cmd"; DRYIDS="$DRYIDS,$name"; continue; fi
  exout=""
  exout=$(C2_AFTER="${LAST[$xafter]}" bash -c "$cmd") || fail_launch "the extra job $name failed to submit"
  exid=$(echo "$exout" | tail -n 1)
  [[ $exid =~ ^[0-9]+$ ]] || fail_launch "the extra job $name did not end with a job id (got '$exid')"
  SUBMITTED="$SUBMITTED $exid"; IDS="$IDS:$exid"; JOBLINES+=("extra $name last $exid after ${LAST[$xafter]}")
done
if [ "$HOOKS" = all ]; then
  if [ "$DRYRUN" = 1 ]; then
    echo "arms      after=afterany:$DRYIDS: sbatch --parsable --dependency=afterany:<ids> $CODE/scripts/bouchet/frz_c2_arms.sbatch  env CODE=$CODE BASE=$BASE SEAL=$SEAL"
    DRYIDS="$DRYIDS,arms"
  else
    ARMS=$(CODE=$CODE BASE=$BASE SEAL=$SEAL sbatch --parsable --dependency=afterany:${IDS#:} "$CODE/scripts/bouchet/frz_c2_arms.sbatch") || fail_launch "the arm scorer could not be submitted"
    SUBMITTED="$SUBMITTED $ARMS"; JOBLINES+=("arms last $ARMS after ${IDS#:}"); IDS="$IDS:$ARMS"
  fi
fi
if [ "$DRYRUN" = 1 ]; then
  echo "marker    ${PFX}_done after=afterany:$DRYIDS: writes $BASE/RUN_DONE (states, partitions, nodes of every job)"
  echo "release   $GATE after the last submission"
  echo "== END OF GRAPH (DRYRUN: nothing was created or submitted) =="
  exit 0
fi
MARK=$(sbatch --parsable --dependency=afterany:${IDS#:} --job-name=${PFX}_done --account=cpsc4900 --partition=day --time=00:20:00 --cpus-per-task=1 --mem=2G --output=$LOGS/%x-%j.out --wrap "bash $CODE/scripts/bouchet/frz_c2_done.sh $BASE $(echo $SUBMITTED | tr ' ' ',')") || fail_launch "the marker job could not be submitted"
SUBMITTED="$SUBMITTED $MARK"
{
  echo "{"
  echo " \"launched\": \"$(date -Is)\", \"config\": \"$CONFIG\", \"hooks\": \"$HOOKS\", \"code\": \"$CODE\", \"sealdir\": \"$SEALDIR\", \"base\": \"$BASE\", \"seal_sha256\": \"$(sha_of "$SEAL")\","
  echo " \"launcher_sha256\": \"$(sha_of "$0")\", \"gpu_part\": \"$([ "$PIN" = 1 ] && echo "$GPU_PART" || echo none)\", \"gate\": \"$GATE\", \"marker\": \"$MARK\", \"all_jobs\": \"$(echo $SUBMITTED)\","
  echo " \"jobs\": ["
  for i in "${!JOBLINES[@]}"; do echo "  \"${JOBLINES[$i]}\"$([ "$i" -lt $(( ${#JOBLINES[@]} - 1 )) ] && echo ,)"; done
  echo " ]"
  echo "}"
} > "$BASE/LAUNCH.json"
echo "${IDS#:}:$MARK" | tr ':' ' ' > "$BASE/LAST_JOBS"
scontrol release "$GATE" || { echo "FATAL: scontrol release $GATE failed: the jobs stay HELD (nothing ran); release it by hand: scontrol release $GATE" >&2; exit 1; }
echo "confirm chains submitted under $BASE (gate $GATE released, marker job $MARK writes $BASE/RUN_DONE); job ids in $BASE/LAUNCH.json; ONE wait: bash scripts/tools/cluster_wait.sh --marker $BASE/RUN_DONE --prefix $PFX"
