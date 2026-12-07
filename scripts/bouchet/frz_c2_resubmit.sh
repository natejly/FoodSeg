#!/bin/bash
# frz_c2_resubmit.sh: the SECOND SUBMISSION OF ONE ROOT (pre-registration 8.3, version 4).  A root whose FIRST job (the verification of the seal) refused may be submitted once more, with the same code and the same seal, if the cause
# lies outside the sealed files.  RUN ON THE CLUSTER (login node: bash, awk, sed, sha256sum, sbatch, sacct, squeue, scontrol, scancel; no python), ONLY after the decision is logged in COORDINATION.md:
#   RESUBMIT_LOG='<header of the COORDINATION.md entry: the root, the refusal, the cause found outside the sealed files>' bash <CODE>/scripts/bouchet/frz_c2_resubmit.sh <CODE> <SEALDIR> <ROOT>
#   env: CONFIG=real (default) | rehearsal   BASE S (as the launcher)   DRYRUN=1 (every check, then prints the plan; changes nothing)
# WHY A SCRIPT OF ITS OWN.  frz_all.sh makes the second job of a chain wait `afterok` for the first (the verification) and every later job `afterany` for the one before: a refused verification leaves the rest of that root's chain PENDING
# for ever, and the root's replay, the arm scorer and the marker job of the launch wait behind it.  The launcher refuses every existing output directory and marker (one run per root); this script is the one logged way past them.
# IT REFUSES (exit 2, nothing changed) unless: RESUBMIT_LOG begins with a date; the launch is recorded (LAUNCH.json, launch.log); the seal, the code dir and the launcher are those of that launch and the code dir still matches SEAL2 and the
#   810 files of the first seal (sha256sum -c: so the cause is not in the sealed files); the root is a chain root of the launcher's table; this root was not submitted once more before (<BASE>/<ROOT>.RESUBMITTED); no arm scorer ran
#   (no ARMS.ONCE, RUN_DONE or arms); the scheduler's record shows the root's first job FAILED with a non-zero exit code, every other job of the root (and of a root that waits for it) PENDING or CANCELLED and never started (elapsed
#   00:00:00, no node), and the arm scorer and the marker job PENDING.
# IT DOES, in this order (nothing is deleted): takes <BASE>/<ROOT>.RESUBMITTED (noclobber: one second submission per root); moves the first attempt's root directory and replay directory/marker into <BASE>/resubmitted; submits the root's chain
#   (frz_all.sh, as the launcher) and its replay (frz_c2_tv_submit.sh) with no gate to wait for; re-points the arm scorer and the marker job (and a root that waits for this one) to the new jobs (scontrol update ... Dependency=) BEFORE
#   anything is cancelled, so that nothing fires early; then cancels what is left of the first attempt (found through the dependency field).  A failure before the re-pointing cancels the new jobs, puts the first attempt back and
#   releases the right (nothing of the old launch was changed).  Record: <BASE>/RESUBMIT_<ROOT>.json.
set -euo pipefail
CODE=${1:?CODE}; SEALDIR=${2:?SEALDIR}; R=${3:?ROOT}
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CONFIG=${CONFIG:-real}; DRYRUN=${DRYRUN:-0}
case "$CONFIG" in
  real)      BASE=${BASE:-$S/frozen2/c2};           TABLE=ROOTS_REAL;;
  rehearsal) BASE=${BASE:-$S/frozen2/rehearsal/c2}; TABLE=ROOTS_REHEARSAL;;
  *) echo "REFUSED: CONFIG must be real | rehearsal"; exit 2;;
esac
TVB=$(dirname "$BASE")/tv
die() { echo "REFUSED: $*" >&2; exit 2; }
for v in FROM SCORE_ARGS NOORACLE AFTER ARMSET ROOTNAME VARIANT CAPS JOBPFX NSH CPU_TIME GPUA_TIME GPUB_TIME KFB_TIME TV_BASE TV_LOGS RERUN RERUN_JOB RERUN_LOG ARMS_RERUN ARMS_RERUN_JOB ARMS_RERUN_LOG; do
  [ -z "${!v+x}" ] || die "the environment variable $v is set: the second submission takes none of the frz_all.sh variables or of the replay's and the arm scorer's re-run variables (they change what a chain does)"
done
[[ "${RESUBMIT_LOG:-}" =~ ^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9]\  ]] || die "the second submission of a root needs RESUBMIT_LOG='<header of the COORDINATION.md entry that logged the decision: the root, the refusal, the cause found outside the sealed files>' (it begins with the entry's date, 'YYYY-MM-DD HH:MM ...')"
CODE=$(readlink -f "$CODE"); SEALDIR=$(readlink -f "$SEALDIR"); SEAL=$SEALDIR/SEAL2.json
[ "$(readlink -f "$0")" = "$CODE/scripts/bouchet/frz_c2_resubmit.sh" ] || die "this script is not the copy inside $CODE"
LJ=$BASE/LAUNCH.json; LL=$BASE/launch.log
[ -s "$LJ" ] && [ -s "$LL" ] || die "no launch is recorded in $BASE (LAUNCH.json and launch.log are needed)"
jget() { sed -n "s/.*\"$1\": \"\([^\"]*\)\".*/\1/p" "$LJ" | head -n 1; }
sha_of() { sha256sum "$1" | cut -d' ' -f1; }
[ "$(jget seal_sha256)" = "$(sha_of "$SEAL")" ] && [ "$(jget code)" = "$CODE" ] && [ "$(jget launcher_sha256)" = "$(sha_of "$CODE/scripts/bouchet/frz_c2_confirm.sh")" ] || die "another seal, code dir or launcher than the launch used: the second submission is only for the same code and the same seal"
(cd "$SEALDIR" && sha256sum -c --quiet SEAL2.json.sha256 >/dev/null 2>&1) || die "SEAL2.json does not hash to SEAL2.json.sha256"
(cd "$CODE" && sha256sum -c --quiet "$SEALDIR/SEAL2.files.sha256" >/dev/null 2>&1) || die "the code dir differs from the files of SEAL2 (sha256sum -c): the cause is not outside the sealed files"
(cd "$CODE" && sha256sum -c --quiet SEAL1_HASHES.txt >/dev/null 2>&1) || die "the code dir differs from the 810 files of the CONFIRM-1 seal (sha256sum -c): the cause is not outside the sealed files"
row_of() { awk -v t="$TABLE" -v r="$1" '$0 ~ "^" t "=\\(" { on = 1; next } on && /^\)/ { on = 0 } on { s = $0; gsub(/^ *"|" *$/, "", s); split(s, f, "|"); if (f[1] == "chain" && f[2] == r) { print s; exit } }' "$CODE/scripts/bouchet/frz_c2_confirm.sh"; }
ROW=$(row_of "$R"); [ -n "$ROW" ] || die "$R is not a chain root of the $CONFIG table of the launcher"
IFS='|' read -r kind name listdir sealrel armset variant rootname caps nsh after replay pfx optional <<< "$ROW"
[ ! -e "$BASE/$R.RESUBMITTED" ] || die "$BASE/$R.RESUBMITTED exists: the root $R was submitted once more already, and no third submission is allowed (8.3)"
for x in ARMS.ONCE ARMS.ONCE.STAGE2 RUN_DONE arms; do [ ! -e "$BASE/$x" ] || die "$BASE/$x exists: the arm scorer or the marker job has run, so no root can be submitted once more"; done
chain_line() { awk -v root="$BASE/$1" '/^chain: verify / && index($0, " root " root " armset ") { print; exit }' "$LL"; }
ids_of() { sed 's/ (last job.*//; s/^chain: //' | tr ' ' '\n' | grep -E '^[0-9]+$' | awk '!seen[$0]++' | tr '\n' ' ' || true; }
CHAIN=$(chain_line "$R"); [ -n "$CHAIN" ] || die "launch.log holds no chain line for the root $R"
V=$(echo "$CHAIN" | sed -n 's/^chain: verify \([0-9]*\) .*/\1/p'); OLDIDS=$(echo "$CHAIN" | ids_of); OLDLAST=$(cat "$BASE/$R/LAST_JOB")
SEC=""                                                  # the roots that wait for this one (the table's `after` column): their first jobs are re-pointed, their chains stay
FOLLOW=""
for other in $(awk -v t="$TABLE" '$0 ~ "^" t "=\\(" { on = 1; next } on && /^\)/ { on = 0 } on { s = $0; gsub(/^ *"|" *$/, "", s); split(s, f, "|"); if (f[1] == "chain") print f[2] }' "$CODE/scripts/bouchet/frz_c2_confirm.sh"); do
  [ "$(row_of "$other" | cut -d'|' -f10)" = "$R" ] || continue
  oc=$(chain_line "$other"); [ -n "$oc" ] || continue
  FOLLOW="$FOLLOW $other"; SEC="$SEC $(echo "$oc" | sed -n 's/^chain: verify \([0-9]*\) .*/\1/p')"
done
ARMSLINE=$(sed -n 's/^ *"arms last \([0-9]*\) after \([0-9:]*\)".*/\1 \2/p' "$LJ" | head -n 1); ARMS=${ARMSLINE%% *}; ARMSDEP=${ARMSLINE#* }
MARK=$(jget marker); OLDCOL=$(sed -n "s/^ *\"replay $R last \([0-9]*\) after .*/\1/p" "$LJ" | head -n 1)
# ---- the scheduler's record
SA=$(sacct -X -n -P -j "$(echo $OLDIDS $SEC | tr ' ' ',')" -o JobID,State,ExitCode,Elapsed,NodeList 2>/dev/null) && [ -n "$SA" ] || die "sacct cannot read the jobs of the root $R: no evidence, no second submission"
echo "$SA" | awk -F'|' -v v="$V" '$1 == v && $2 ~ /^FAILED/ && $3 != "0:0" { ok = 1 } END { exit ok ? 0 : 1 }' || die "the first job $V of the root $R is not FAILED with a non-zero exit code in the scheduler's record: only a root whose verification refused is submitted once more"
BAD=$(echo "$SA" | awk -F'|' -v v="$V" '$1 != v && !($2 ~ /^(PENDING|CANCELLED)/ && $4 == "00:00:00" && $5 ~ /^None/) { printf "%s(%s) ", $1, $2 }')
[ -z "$BAD" ] || die "jobs behind the first job of $R have started or are in another state ($BAD): no second submission"
# ---- WHICH VERIFICATION REFUSED (version 6).  The first job runs `eval.frozen_seal verify` of SEAL2.json: one `SEAL MISMATCH:` line per difference, a file by its path.  A file named in the CONFIRM-1 record (SEAL1_HASHES.txt, SEAL1_ABSENT.txt:
#      the 810 files of the first test's seal) is a mismatch of THAT verification; anything else (another file, META.json, a list, the scene digest) is one of SEAL2's own.  The log is the first job's: $S/frozen/logs/<prefix>_verify-<job>.out.
VLOG="$S/frozen/logs/${pfx}_verify-$V.out"
WHICH="not determinable: the first job's log $VLOG is missing"
if [ -f "$VLOG" ]; then
  read -r NN N1 N2 < <(awk -v l1="$CODE/SEAL1_HASHES.txt" -v l2="$CODE/SEAL1_ABSENT.txt" '
    BEGIN { while ((getline ln < l1) > 0) { split(ln, a, "  "); first[a[2]] = 1 } while ((getline ln < l2) > 0) first[ln] = 1 }
    /^SEAL MISMATCH: / { s = $0; sub(/^SEAL MISMATCH: /, "", s); p = ""
      if (s ~ /^FILE /) { p = s; sub(/^FILE /, "", p); sub(/: .*/, "", p) } else if (s ~ /^UNSEALED FILE /) { p = s; sub(/^UNSEALED FILE /, "", p) }
      nn++; if (p != "" && (p in first)) n1++; else n2++ }
    END { print nn + 0, n1 + 0, n2 + 0 }' "$VLOG")
  if [ "$NN" = 0 ]; then WHICH="not determinable: the first job's log $VLOG shows no SEAL MISMATCH line (it may have failed for another reason)"
  elif [ "$N2" = 0 ]; then WHICH="the verification of the CONFIRM-1 seal's 810 files refused ($N1 lines of $VLOG)"
  elif [ "$N1" = 0 ]; then WHICH="the verification of SEAL2 refused ($N2 lines of $VLOG: its own files, META.json, lists or scene digest)"
  else WHICH="BOTH verifications refused: the CONFIRM-1 seal's 810 files ($N1 lines) and SEAL2 ($N2 lines of $VLOG)"; fi
fi
if [ -n "$ARMS$MARK" ]; then
  SB=$(sacct -X -n -P -j "$(echo $ARMS $MARK | tr ' ' ',')" -o JobID,State 2>/dev/null) && [ -n "$SB" ] || die "sacct cannot read the arm scorer and the marker job"
  [ -z "$(echo "$SB" | awk -F'|' '$2 !~ /^PENDING/ { print $1 }')" ] || die "the arm scorer or the marker job is not PENDING: they cannot be pointed at the new jobs"
fi
dependents_of() {   # $1 = seed ids (space separated), $2 = ids that are never listed or followed
  squeue -h -u "$USER" -o '%i|%j|%T|%E' 2>/dev/null | awk -F'|' -v seeds="$1" -v skip=" $2 " '
    { split($1, a, "_"); id[NR] = a[1]; dep[NR] = $4 }
    END { n = split(seeds, s, " "); for (k = 1; k <= n; k++) found[s[k]] = 1; changed = 1
          while (changed) { changed = 0
            for (i = 1; i <= NR; i++) { if ((id[i] in found) || index(skip, " " id[i] " ")) continue
              m = split(dep[i], t, /[^0-9]+/)
              for (j = 1; j <= m; j++) if (t[j] != "" && (t[j] in found)) { found[id[i]] = 1; changed = 1; break } } }
          for (i = 1; i <= NR; i++) if ((id[i] in found) && index(skip, " " id[i] " ") == 0) print id[i] }'
}
KEEP="$ARMS $MARK $SEC"
echo "second submission of the root $R (logged: $RESUBMIT_LOG): first job $V FAILED ($WHICH); chain $(echo $OLDIDS); replay collector ${OLDCOL:--}; arm scorer ${ARMS:--}, marker $MARK; roots that wait for it:${FOLLOW:- none}"
if [ "$DRYRUN" = 1 ]; then echo "PLAN (DRYRUN: nothing changed): move $BASE/$R and the replay directory and marker of $R into $BASE/resubmitted; submit the chain and the replay of $R again with the same code and seal; point the arm scorer ${ARMS:--}, the marker job $MARK and the first jobs of$([ -n "$FOLLOW" ] && echo "$FOLLOW" || echo " no other root") at the new jobs; then cancel the rest of the first attempt"; exit 0; fi
# ---- the second submission
( set -o noclobber; echo "$(date -Is) $USER old_verify=$V log=$RESUBMIT_LOG" > "$BASE/$R.RESUBMITTED" ) 2>/dev/null || die "$BASE/$R.RESUBMITTED appeared meanwhile: of two second submissions only one is allowed"
mkdir -p "$BASE/resubmitted/tv"
MOVED=(); NEWIDS=""
move_aside() { mv "$1" "$2" || fail_resubmit "cannot move $1 aside"; MOVED+=("$1|$2"); }
fail_resubmit() {
  echo "FATAL: $*" >&2
  SW=$(squeue -h -u "$USER" -o '%i %j' 2>/dev/null | awk -v p="${pfx}_" -v old=" $OLDIDS $OLDCOL " 'index($2, p) == 1 { split($1, a, "_"); if (index(old, " " a[1] " ") == 0) print a[1] }' | tr '\n' ' ' || true)
  ALLN=$(echo "$NEWIDS $SW" | tr ' ' '\n' | grep -E '^[0-9]+$' | sort -u | tr '\n' ' ' || true)
  if [ -n "${ALLN// /}" ]; then scancel $ALLN 2>/dev/null || true; fi
  [ ! -e "$BASE/$R" ] || mv "$BASE/$R" "$BASE/resubmitted/$R.failed_second_attempt" 2>/dev/null || true
  for ((i = ${#MOVED[@]} - 1; i >= 0; i--)); do mv "${MOVED[$i]#*|}" "${MOVED[$i]%%|*}" 2>/dev/null || true; done
  rm -f "$BASE/$R.RESUBMITTED"; rmdir "$BASE/resubmitted/tv" "$BASE/resubmitted" 2>/dev/null || true
  echo "the first attempt of $R was put back and nothing of the old launch was changed (new jobs cancelled: ${ALLN:-none})" >&2
  exit 1
}
move_aside "$BASE/$R" "$BASE/resubmitted/$R.attempt1"
for t in "$TVB/$R" "$TVB/$R.ONCE"; do if [ -e "$t" ]; then move_aside "$t" "$BASE/resubmitted/tv/${t##*/}.attempt1"; fi; done
if [ -d "$BASE/.shim" ]; then export C2_REAL_SBATCH; C2_REAL_SBATCH=$(command -v sbatch); export C2_GPU_PART=$(jget gpu_part) C2_SHIM_LOG=$BASE/gpu_pin.log PATH="$BASE/.shim:$PATH"; fi
DEP=""; [ "$after" = "-" ] || DEP=$(sed -n "s/^ *\"chain $after last \([0-9]*\) .*/\1/p" "$LJ" | head -n 1)
envs=(AFTER="$DEP" ARMSET="$armset" VARIANT="$variant" CAPS="$caps" JOBPFX="$pfx")
[ -z "$rootname" ] || envs+=(ROOTNAME="$rootname")
[ "$nsh" = "-" ] || envs+=(NSH="$nsh")
out=""
out=$(env "${envs[@]}" bash "$CODE/scripts/bouchet/frz_all.sh" "$CODE" "$BASE/$R" "$SEALDIR/$listdir" "$SEALDIR/$sealrel") || { NEWIDS=$(echo "$out" | ids_of); fail_resubmit "frz_all.sh failed for the root $R"; }
echo "$out" | tee -a "$LL"
NEWIDS=$(echo "$out" | ids_of); NL=$(cat "$BASE/$R/LAST_JOB"); NC=""
[[ $NL =~ ^[0-9]+$ ]] || fail_resubmit "no LAST_JOB for the root $R"
if [ -n "$OLDCOL" ]; then
  tvout=""
  tvout=$(bash "$CODE/scripts/bouchet/frz_c2_tv_submit.sh" "$CODE" "$BASE/$R" "$R" "$SEAL" "$NL") || { echo "$tvout" >> "$LL"; fail_resubmit "the replay submission failed for the root $R"; }
  echo "$tvout" >> "$LL"; NC=$(echo "$tvout" | tail -n 1)
  [[ $NC =~ ^[0-9]+$ ]] || fail_resubmit "the replay submission of $R did not end with a job id (got '$NC')"
  NEWIDS="$NEWIDS $NC"
fi
# ---- point the dependents at the new jobs BEFORE anything is cancelled
newlist() { echo "$1" | tr ':' '\n' | awk -v ol="$OLDLAST" -v oc="$OLDCOL" -v nl="$NL" -v nc="$NC" '$0 == ol { print nl; next } oc != "" && $0 == oc { print nc; next } { print }' | paste -sd: -; }
if [ -n "$ARMS" ]; then
  ADEP=$(newlist "$ARMSDEP")
  scontrol update JobId="$ARMS" Dependency="afterany:$ADEP" || fail_resubmit "the arm scorer $ARMS could not be pointed at the new jobs"
  scontrol update JobId="$MARK" Dependency="afterany:$ADEP:$ARMS" || fail_resubmit "the marker job $MARK could not be pointed at the new jobs (the arm scorer already waits for them)"
fi
for f in $SEC; do scontrol update JobId="$f" Dependency="afterany:$NL" || fail_resubmit "the first job $f of a root that waits for $R could not be pointed at the new last job"; done
# ---- what is left of the first attempt
OLDCLOSE=$(dependents_of "$OLDIDS $OLDCOL" "$KEEP $NEWIDS" | tr '\n' ' ' || true)
if [ -n "${OLDCLOSE// /}" ]; then scancel $OLDCLOSE 2>/dev/null || true; fi
{ echo "{"; echo " \"root\": \"$R\", \"log\": \"${RESUBMIT_LOG//\"/}\", \"refused_verification\": \"${WHICH//\"/}\", \"time\": \"$(date -Is)\", \"old_verify\": \"$V\", \"old_jobs\": \"$(echo $OLDIDS $OLDCOL)\", \"new_jobs\": \"$(echo $NEWIDS)\","
  echo " \"new_last\": \"$NL\", \"arm_scorer\": \"${ARMS:-}\", \"marker\": \"$MARK\", \"arm_dependency\": \"${ADEP:-}\", \"repointed_roots\": \"$(echo $FOLLOW)\", \"cancelled\": \"$(echo $OLDCLOSE)\", \"first_attempt\": \"$BASE/resubmitted\""; echo "}"; } > "$BASE/RESUBMIT_$R.json"
echo "the root $R was submitted once more (new jobs: $(echo $NEWIDS)); the arm scorer ${ARMS:--} and the marker job $MARK wait for them; the rest of the first attempt is cancelled ($(echo $OLDCLOSE)); the first attempt is kept in $BASE/resubmitted; record $BASE/RESUBMIT_$R.json"
