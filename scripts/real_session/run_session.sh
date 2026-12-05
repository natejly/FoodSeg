#!/bin/bash
# THE ONE COMMAND of a real capture session (track MAIN/realready; docs/REAL_SESSION_DAY.md):
#   bash scripts/real_session/run_session.sh SESSION_DIR [options]
# SESSION_DIR holds the filled sheets  items.csv  scans.csv  [plates.csv]  [parts.csv]  and the scan folders (in SESSION_DIR/scans/, or SESSION_DIR itself, or --scans-root).
# What it does, in order (each step skips what is already done, so the same command can be run again after any failure or interruption):
#   1 validate   the sheets (realsession_sheet validate); sheet ERRORS stop everything (exit 2), warnings are listed
#   2 plan       which valid scans to run, GPU shards, Slurm limits (eval.realsession_driver plan)
#   3 disk       free disk: local output disk, scan disk (information), cluster scratch (exit 3)
#   4 upload     scans -> the cluster, ONE rsync stream, one scan after the other (no smooth_depth/, no coverage_voxels.bin: the pipeline does not read them; zlib on the wire except for the JPEGs).
#                THE LINK IS THE BOTTLENECK: 0.58 MB/s measured on 2026-12-04 (docs/REAL_SESSION_RUN.md section 8), so start it DURING the session with --stage early-upload (below)
#   5 deploy     the committed code to $S/realready/code_<sha8> (scripts/bouchet/rs_deploy.sh)
#   6 submit     GATES, then the chain of scripts/bouchet/rs_chain.sh: BOTH pipelines (frozen: FROZEN1 on guided / SEG on free scans; shipped: CAP / BASE) on EVERY valid scan in BOTH stage orders
#                (automatic; masks-first = family M) as one dependency chain; amendment A3 names which of the four combinations is primary, the others are descriptive
#   7 wait       scripts/tools/cluster_wait.sh (or a once-a-minute check, at most 110 minutes per call, repeated) until the chain's last job has ended
#   8 fetch      the small result files of both orders, stage status, stage times, accounting: ONE tar stream
#   9 score      GATES again, then the registered scorer (realsession_bands flow, corrected adapter, eval.realsession_driver) for each pipeline x order on the REAL runner output: tables, per-scan log,
#                list of failed scans, SUMMARY.md
# REGION IDENTITY (amendment A5, track MAIN/idmatch; docs/REAL_SESSION_RUN.md section 12): ONE added sensitivity row in which the physical identity of every item is fixed by an annotated image region instead of by name and
#   volume.  The owner makes SESSION_DIR/regions.csv BEFORE this command submits the chain (python3 scripts/real_session/annotate_regions.py SESSION_DIR: one click per food and scan, images only).  This command copies it
#   with the sheets at submission (chain/submitted_sheets/regions.csv), fetches the reference-frame label maps of the annotated scans after the chain (step 8b, a few small PNG files over the same ssh form, and, for the runs in which
#   a food is missing under A5, their lift files of about 1 MB each: amendment A5.2; never blocking: a failure is said in SUMMARY.md) and scores the row after the registered tables (they are identical with and without it).  A regions.csv that appears or changes after submission is labelled POST HOC / refused.
#   --regions FILE           the annotation file (default SESSION_DIR/regions.csv)
# GATES (refusals, never silent; both are only READ here, this program never writes the log or the amendment):
#   * amendment A2: COORDINATION.md must hold a heading containing `REALSESSION-PART2-DECISION: RUN|NO` and BELOW it one containing `REALSESSION-PART1-SCORING-STARTS`
#     (checked before the first pipeline run on a part-1 scan, step 6, and before scoring, step 9)               -> exit 5
#   * amendment A3: the primary pipeline (what docs/CONFIRM_PREREG.md 7.4 ships) and the primary stage order are registered (`### A3` in docs/REAL_SESSION_PREREG.md with ONE `Primary pipeline:` line
#     and ONE `Primary order:` line, no draft placeholder left)                                                                                     -> exit 6
#   --rehearsal reports both gates and does not enforce them (the SAMPLE session of the rehearsal; the summary is labelled REHEARSAL).
# FRAME SUBSAMPLING (track MAIN/realsub; docs/REAL_SUBSAMPLE.md): the session's scans are 36-57 GB and the link is 0.75 MB/s, so before anything is uploaded each scan folder is replaced by a DERIVED folder of N frames chosen
#   evenly in time (first and last kept, deterministic; pipeline/eval/realsession_subsample.py).  Only the derived folders are uploaded; the full scans are only read (they stay on this machine: a thesis deliverable).  The
#   sheets are validated on the FULL scans (a scan needs at least 96 saved frames, whatever N is); the plan, the upload and the disk check use the derived folders; the per-scan log shows frames (full) and kept.
#   --subsample auto|all|N   auto (default) = the N of the registered amendment A3 clause `Frame handling: N = ...`, else all frames; an explicit value that differs from the registered clause is refused (exit 6) except with --rehearsal
#   --derived-root DIR       where the derived folders go (default SESSION/derived; they sit in DIR/n<N>/; free space is checked first, exit 3)
#   --allframe-check PLATE   the check the clause prescribes: this plate's scans at ALL frames through the same chain under the remote id <id>_allframe_<plate> and the output folder out_allframe_<plate>; it is fetched, not scored,
#                            and compared with the main run by scripts/real_session/subsample_report.py check
#   --only-plates P01,P02    plan (and, for --stage early-upload, upload) only the scans of these plates
#   --gpu-partition P        pin the SAM 3 jobs (stages a and b) to one GPU partition, e.g. gpu_h200: SAM 3 output differs slightly between GPU types (docs/REAL_SESSION_RUN.md section 7); default: the
#                            script's list gpu_rtx6000,gpu_h100,gpu_h200 (shortest queue, GPU type not controlled; gpu_markers.txt of the fetch records what ran where)
# Options:  --gpu-partition P  --subsample auto|all|N  --derived-root DIR  --allframe-check PLATE  --only-plates P01,..  --scans-root DIR  --out DIR (default SESSION_DIR/out)  --id ID (remote session id, default the folder name)  --stage all|validate|upload|early-upload|submit|wait|fetch|score
#           --stage early-upload: needs no sheets; copies every FINISHED scan folder under the scans root to the cluster (skipping the ones already there, resuming a partial one) and starts NO pipeline; run it
#           during the session, e.g. after each plate, so that less is left to copy after the last scan
#           --coordination FILE  --gpu-shards N  --commit SHA (default HEAD)  --retry-errors (infrastructure failures only: redo cells that ended as error rows; logged)
#           --prereg FILE (default docs/REAL_SESSION_PREREG.md; the file the A3 gate reads)  --rehearsal  --no-wait  --force-step STEP  --publish DIR (copy the tables, logs and lists, never scans or raw run files, to DIR when scoring is done)
# Exit codes: 0 done | 2 sheet errors | 3 disk | 5 A2 marker rule | 6 A3 not registered | 7 cluster not reachable | 8 chain did not finish / output missing | 9 sheets changed after the pipeline was submitted | 64 usage
# Only the sanctioned ssh form is used (RS_SSH overrides it for tests), one short call at a time; rsync and tar go over the same form, one stream at a time.
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
S=${RS_REMOTE_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
export PYTHONPATH="$REPO/pipeline:${PYTHONPATH:-}"
read -ra SSH_CMD <<< "${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}"
RSYNC_E="${SSH_CMD[*]}"
rssh() { timeout "${RS_SSH_TIMEOUT:-180}" "${SSH_CMD[@]}" bouchet "$@"; }

usage() { awk 'NR > 1 && /^#/ {print; next} NR > 1 {exit}' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 64; }
[ $# -ge 1 ] || usage
SESSION=$(readlink -f "$1"); shift
SCANS_ROOT=""; OUT=""; ID=""; STAGE=all; PREREG=""; COORD=/home/nate/Thesis/COORDINATION.md; SHARDS=""; COMMIT=HEAD; RETRY=0; REHEARSAL=0; NOWAIT=0; FORCE=""; PUBLISH=""
SUBSAMPLE=auto; DERIVED_BASE=""; ONLY_PLATES=""; CHECK_PLATE=""; GPU_PART=""; REGIONS_OPT=""
while [ $# -gt 0 ]; do
  case $1 in
    --scans-root) SCANS_ROOT=$(readlink -f "$2"); shift 2;;
    --out) OUT=$(readlink -f -m "$2"); shift 2;;
    --id) ID=$2; shift 2;;
    --stage) STAGE=$2; shift 2;;
    --coordination) COORD=$2; shift 2;;
    --prereg) PREREG=$2; shift 2;;
    --gpu-shards) SHARDS=$2; shift 2;;
    --commit) COMMIT=$2; shift 2;;
    --retry-errors) RETRY=1; shift;;
    --rehearsal) REHEARSAL=1; shift;;
    --no-wait) NOWAIT=1; shift;;
    --force-step) FORCE="$FORCE $2"; shift 2;;
    --publish) PUBLISH=$(readlink -f -m "$2"); shift 2;;
    --subsample) SUBSAMPLE=$2; shift 2;;
    --derived-root) DERIVED_BASE=$(readlink -f -m "$2"); shift 2;;
    --only-plates) ONLY_PLATES=$2; shift 2;;
    --allframe-check) CHECK_PLATE=$2; shift 2;;
    --gpu-partition) GPU_PART=$2; shift 2;;
    --regions) REGIONS_OPT=$(readlink -f -m "$2"); shift 2;;
    -h|--help) usage;;
    *) echo "unknown option $1"; usage;;
  esac
done
case $STAGE in all|validate|upload|early-upload|submit|wait|fetch|score) ;; *) echo "bad --stage $STAGE"; usage;; esac
[ -d "$SESSION" ] || { echo "no such session folder: $SESSION"; exit 64; }
CHK=""; if [ -n "$CHECK_PLATE" ]; then CHK=_allframe_$(echo "$CHECK_PLATE" | tr 'A-Z' 'a-z'); ONLY_PLATES=$CHECK_PLATE; SUBSAMPLE=all; fi      # the all-frame check of one plate: its own remote id and output folder
[ -n "$OUT" ] || OUT=$SESSION/out$CHK
[ -n "$ID" ] || ID=$(basename "$SESSION")$CHK
if [ -z "$SCANS_ROOT" ]; then if [ -d "$SESSION/scans" ]; then SCANS_ROOT=$SESSION/scans; else SCANS_ROOT=$SESSION; fi; fi
ITEMS=$SESSION/items.csv; SCANS=$SESSION/scans.csv; PLATES=$SESSION/plates.csv; PARTS=$SESSION/parts.csv; REGIONS=${REGIONS_OPT:-$SESSION/regions.csv}
if [ "$STAGE" != early-upload ]; then   # the early upload needs no sheets
  for f in "$ITEMS" "$SCANS"; do [ -f "$f" ] || { echo "missing sheet: $f (a session folder holds items.csv and scans.csv, optionally plates.csv and parts.csv)"; exit 64; }; done
fi
mkdir -p "$OUT/steps" "$OUT/chain"
LOG=$OUT/run_session.log
log() { printf '%s %s\n' "$(date '+%F %T %Z')" "$*" | tee -a "$LOG"; }
want() { [ "$STAGE" = all ] || [ "$STAGE" = "$1" ]; }
forced() { case " $FORCE " in *" $1 "*) return 0;; esac; return 1; }
PLATES_ARG=(); [ -f "$PLATES" ] && PLATES_ARG=(--plates "$PLATES")
PARTS_ARG=();  [ -f "$PARTS" ] && PARTS_ARG=(--parts "$PARTS")
REMOTE=$S/realready/sessions/$ID
DRV() { python3 -m eval.realsession_driver "$@"; }
sheets_hash() { cat "$ITEMS" "$SCANS" $([ -f "$PLATES" ] && echo "$PLATES") $([ -f "$PARTS" ] && echo "$PARTS") | sha256sum | cut -c1-16; }

log "run_session: session $SESSION  scans $SCANS_ROOT  out $OUT  id $ID  stage $STAGE  commit $COMMIT  rehearsal $REHEARSAL"

# frame handling: the registered clause (A3 `Frame handling: N = ...`) or the explicit --subsample; a conflict is a refusal (exit 6)
FN_ARGS=(--subsample "$SUBSAMPLE" --out "$OUT/frame_n.env")
[ -n "$PREREG" ] && FN_ARGS+=(--prereg "$PREREG")
[ -n "$CHECK_PLATE" ] && FN_ARGS+=(--check-run)
[ "$REHEARSAL" = 1 ] && FN_ARGS+=(--rehearsal)
DRV frame-n "${FN_ARGS[@]}" | tee -a "$LOG"
frc=${PIPESTATUS[0]}
[ "$frc" -eq 0 ] || { log "STOP: frame handling refused (exit $frc)"; exit "$frc"; }
# shellcheck disable=SC1090
. "$OUT/frame_n.env"
UPLOAD_ROOT=$SCANS_ROOT; DERIVED_ROOT=""; DELETE_ARG=()
if [ "$FRAME_N" != all ]; then DERIVED_ROOT=${DERIVED_BASE:-$SESSION/derived}/n$FRAME_N; UPLOAD_ROOT=$DERIVED_ROOT; DELETE_ARG=(--delete); fi
SUB() { python3 -m eval.realsession_subsample "$@"; }
# derive_step derive-session|derive-finished ARGS...: the derived folders (idempotent); exit 3 = not enough free disk, 1 = some scan could not be derived (it is then missing from the plan and listed as failed)
derive_step() {
  local rc
  SUB "$@" --out "$DERIVED_ROOT" --n "$FRAME_N" | tee -a "$LOG"
  rc=${PIPESTATUS[0]}
  [ "$rc" -eq 3 ] && { log "STOP: not enough free disk for the derived folders in $DERIVED_ROOT (the full scans stay where they are; free space or pass --derived-root on a bigger disk)"; exit 3; }
  [ "$rc" -eq 2 ] && { log "STOP: frame subsampling failed (see above)"; exit 2; }
  [ "$rc" -eq 1 ] && log "WARNING: some scans could not be derived (listed above); they are not uploaded and the plan lists them as skipped"
  return 0
}
# plate_ok FOLDER: with --only-plates, only folders of those plates (the scan-name convention ..._<plate lower>_<g|f><n>)
plate_ok() { [ -z "$ONLY_PLATES" ] && return 0; local pl; for pl in ${ONLY_PLATES//,/ }; do case "$1" in *_"$(echo "$pl" | tr 'A-Z' 'a-z')"_[gf][0-9]) return 0;; esac; done; return 1; }

need_cluster() {
  if ! rssh true 2>"$OUT/ssh_test.txt"; then log "STOP: the cluster does not answer on the sanctioned ssh form ($(head -c 200 "$OUT/ssh_test.txt")). The ssh control master is probably gone: renew it as described in docs/REAL_SESSION_DAY.md, test once, run the command again. Not retried."; exit 7; fi
}
# gate_check TAG: the two amendment gates (A2 marker rule, A3); refuses with the driver's exit code (5 / 6); --rehearsal only reports
gate_check() {
  local args=(--validated "$OUT/validated.json" --coordination "$COORD" --out "$OUT/gates_$1.json" "${PARTS_ARG[@]}") grc
  [ -n "$PREREG" ] && args+=(--prereg "$PREREG")
  [ "$REHEARSAL" = 1 ] && args+=(--rehearsal)
  DRV gates "${args[@]}" | tee -a "$LOG"
  grc=${PIPESTATUS[0]}
  [ "$grc" -eq 0 ] || { log "STOP: gate refused (exit $grc): the pipeline is not run, and part 1 is not scored, until the amendments are in the state the pre-registration requires"; exit "$grc"; }
}
# upload_one FOLDER: one rsync stream (zlib on the wire except for the JPEGs; the link is the bottleneck: measured 0.58 MB/s on 2026-12-04), skipped when the local folder is unchanged since its last upload
upload_one() {
  local folder=$1 marker sig t0 t1 bytes
  marker="$OUT/steps/upload/$folder.ok"
  sig=$(find -L "$UPLOAD_ROOT/$folder" -type f ! -path '*/smooth_depth/*' ! -name coverage_voxels.bin -printf '%s\n' | awk '{n++; b+=$1} END{print n":"b}')
  if [ -f "$marker" ] && [ "$(cut -d' ' -f1 "$marker")" = "$sig" ] && ! forced upload; then return 0; fi
  t0=$(date +%s)
  if rsync -az --skip-compress=jpg --partial --timeout=600 --exclude=smooth_depth --exclude=coverage_voxels.bin "${DELETE_ARG[@]}" -e "$RSYNC_E" "$UPLOAD_ROOT/$folder/" "bouchet:$REMOTE/scans/$folder/"; then
    t1=$(date +%s); bytes=${sig#*:}
    echo "$sig $bytes $((t1 - t0))" > "$marker"
    log "uploaded $folder: $((bytes / 1048576)) MB in $((t1 - t0)) s ($(awk -v b="$bytes" -v t="$((t1 - t0 + 1))" 'BEGIN{printf "%.2f", b/1048576/t}') MB/s)"
  else
    log "STOP: rsync of $folder failed (the command resumes it when run again)"; exit 7
  fi
}

# ---- early upload: every FINISHED scan folder under the scans root goes to the cluster, no sheets needed (run it during the session, e.g. after each plate; no pipeline is started)
if [ "$STAGE" = early-upload ]; then
  need_cluster
  rssh "mkdir -p $REMOTE/scans $REMOTE/root/lists $REMOTE/fetch" || { log "STOP: cannot create $REMOTE"; exit 7; }
  mkdir -p "$OUT/steps/upload"
  [ "$FRAME_N" != all ] && derive_step derive-finished --scans-root "$SCANS_ROOT"
  tot=0; n=0
  for d in "$SCANS_ROOT"/*/; do
    folder=$(basename "$d")
    [ -f "$d/meta.json" ] && grep -q '"savedFrames"' "$d/meta.json" || continue
    plate_ok "$folder" || continue
    [ -f "$UPLOAD_ROOT/$folder/meta.json" ] || { log "not uploaded: $folder (no derived folder for it; see the messages above)"; continue; }
    n=$((n + 1)); upload_one "$folder"
  done
  log "early upload: $n finished scan folder(s) under $SCANS_ROOT are on the cluster (no pipeline started)$([ "$FRAME_N" != all ] && echo "; frames per scan: $FRAME_N, derived folders in $DERIVED_ROOT")"
  exit 0
fi

# ---- 1 validate (always: cheap, and the sheets may have been corrected since the last call)
log "step 1 validate the sheets"
( cd "$REPO/pipeline" && python3 -m eval.realsession_sheet validate --items "$ITEMS" --scans "$SCANS" "${PLATES_ARG[@]}" --scans-root "$SCANS_ROOT" --out "$OUT/validated.json" ) > "$OUT/validate.txt" 2>&1
rc=$?
head -3 "$OUT/validate.txt" | tee -a "$LOG"
if [ $rc -eq 2 ]; then log "STOP: the sheets have errors; fix every error in $OUT/validate.txt (warnings are not errors) and run the command again"; grep -A12 '^ERRORS' "$OUT/validate.txt" | head -20; exit 2; fi
[ $rc -eq 1 ] && log "sheet validation: warnings only (listed in $OUT/validate.txt; do not edit a reading to silence one)"
# reference calories: the typed kcal_per_100g against the nutrition table at the pipeline's matching level (explicit, order independent: eval.realsession_kcal); informational, never stops the run
( cd "$REPO/pipeline" && python3 -m eval.realsession_kcal check --items "$ITEMS" --out "$OUT/kcal_check.txt" ) > "$OUT/kcal_check.log" 2>&1
grep -E "food items:" "$OUT/kcal_check.txt" 2>/dev/null | tee -a "$LOG" || head -2 "$OUT/kcal_check.log" | tee -a "$LOG"
NOW_HASH=$(sheets_hash)
if [ -f "$OUT/chain/submitted.sha" ] && [ "$(cat "$OUT/chain/submitted.sha")" != "$NOW_HASH" ] && ! forced sheets; then
  if want fetch || want score || want wait || [ "$STAGE" = all ]; then
    log "STOP: the sheets were changed after the pipeline was submitted (pre-registration: truth is fixed before the runner is run). The submitted copies are in $OUT/chain/submitted_sheets/; restore them or ask the planner."; exit 9
  fi
fi
[ "$STAGE" = validate ] && { log "validate done"; exit 0; }

# ---- 1b frame subsampling (before the plan, which reads the size of what will be uploaded; the validation above used the FULL scans)
if [ "$FRAME_N" != all ]; then
  log "step 1b frame subsampling: N = $FRAME_N frames per scan, evenly in time, first and last kept; derived folders in $DERIVED_ROOT, the full scans in $SCANS_ROOT are only read"
  derive_step derive-session --validated "$OUT/validated.json" --scans-root "$SCANS_ROOT"
fi

# ---- 2 plan
log "step 2 plan"
PLAN_ARGS=(--validated "$OUT/validated.json" --scans-root "$UPLOAD_ROOT" --out "$OUT/plan" --id "$ID" --remote-session "$REMOTE")
[ -n "$SHARDS" ] && PLAN_ARGS+=(--gpu-shards "$SHARDS")
[ -n "$ONLY_PLATES" ] && PLAN_ARGS+=(--only-plates "$ONLY_PLATES")
DRV plan "${PLAN_ARGS[@]}" | tee -a "$LOG"
[ "${PIPESTATUS[0]}" -eq 0 ] || { log "plan failed"; exit 64; }
# shellcheck disable=SC1091
. "$OUT/plan/plan.env"
[ "$N_SCANS" -gt 0 ] || { log "STOP: no valid scan with a folder under $UPLOAD_ROOT"; exit 2; }

# ---- 3 disk + 4 upload
if want upload || want submit || [ "$STAGE" = all ]; then
  need_cluster
  log "step 3 free disk"
  FREE_KB=$(rssh "df -Pk $S | tail -1 | awk '{print \$4}'")
  DRV disk --out "$OUT" --scans-root "$UPLOAD_ROOT" --scans-bytes "$TOTAL_BYTES" --remote-free-kb "${FREE_KB:-0}" | tee -a "$LOG"
  [ "${PIPESTATUS[0]}" -eq 0 ] || { log "STOP: not enough free disk (see above)"; exit 3; }
fi
if want upload || [ "$STAGE" = all ] || want submit; then
  log "step 4 upload: $N_SCANS scans, $((TOTAL_BYTES / 1048576)) MB, one stream (about $(awk -v b="$TOTAL_BYTES" 'BEGIN{printf "%.1f", b/0.75e6/3600}') h at the measured 0.75 MB/s)$([ "$FRAME_N" != all ] && echo "; N = $FRAME_N frames per scan")"
  rssh "mkdir -p $REMOTE/scans $REMOTE/root/lists $REMOTE/fetch" || { log "STOP: cannot create $REMOTE"; exit 7; }
  mkdir -p "$OUT/steps/upload"
  while read -r folder; do
    [ -n "$folder" ] || continue
    upload_one "$folder"
  done < "$OUT/plan/upload_list.txt"
  rsync -a --timeout=120 -e "$RSYNC_E" "$OUT/plan/lists/" "bouchet:$REMOTE/root/lists/" || { log "STOP: lists not copied"; exit 7; }
  log "upload done"
fi
[ "$STAGE" = upload ] && exit 0

# ---- 5 deploy + 6 submit
if want submit || [ "$STAGE" = all ]; then
  log "step 6 gates (amendments A2 and A3)"
  gate_check submit
  log "step 5 deploy the committed code"
  if [ -z "${RS_DEPLOY:-}" ]; then
  DEP_PATHS="pipeline/eval/frozen_run.py pipeline/eval/frozen_gpu.py pipeline/eval/frozen_config.py pipeline/eval/frozen_a1.py pipeline/eval/famm_run.py pipeline/eval/realsession_remote.py pipeline/eval/realsession_driver.py pipeline/eval/realsession_threevol.py pipeline/eval/szp_run.py pipeline/eval/corrfit_dual_run.py scripts/bouchet/rs_chain.sh scripts/bouchet/rs_cpu.sbatch scripts/bouchet/rs_gpu.sbatch"
  for dp in $DEP_PATHS; do git -C "$REPO" cat-file -e "$COMMIT:$dp" 2>/dev/null || { log "STOP: $dp is not in commit $COMMIT (commit the session files first, or pass --commit)"; exit 64; }; done
  if ! git -C "$REPO" diff --quiet "$COMMIT" -- $DEP_PATHS; then log "STOP: files the chain runs differ between the working tree and $COMMIT (commit them, or pass --commit): $(git -C "$REPO" diff --name-only "$COMMIT" -- $DEP_PATHS | tr '\n' ' ')"; exit 64; fi
  CODE=$(cd "$REPO" && bash scripts/bouchet/rs_deploy.sh "$COMMIT" | tail -1)
  else CODE=$(bash "$RS_DEPLOY" "$COMMIT" | tail -1); fi
  [ -n "$CODE" ] || { log "STOP: deploy failed"; exit 7; }
  echo "$CODE" > "$OUT/chain/code_dir"; log "code: $CODE"
  # already submitted?
  if [ -f "$OUT/chain/last_job" ] && ! forced submit; then
    LAST=$(cat "$OUT/chain/last_job")
    if rssh "test -f $REMOTE/fetch/DONE" 2>/dev/null; then log "the chain finished earlier (DONE marker present): not submitted again"; SKIP_SUBMIT=1
    elif [ -n "$(rssh "squeue -h -j $LAST -o %T 2>/dev/null" | head -1)" ]; then log "the chain is still queued or running (last job $LAST): not submitted again"; SKIP_SUBMIT=1
    else log "the previous chain (last job $LAST) ended without a DONE marker: submitting again; every stage skips what exists"; fi
  fi
  if [ -z "${SKIP_SUBMIT:-}" ]; then
    if [ -f "$REGIONS" ]; then   # amendment A5: the annotation must exist BEFORE the chain is submitted (it is copied with the sheets below); this only reports, it never blocks
      log "A5 region annotation: $REGIONS (sha256 $(sha256sum "$REGIONS" | cut -c1-16)); it is copied with the sheets at submission"
      python3 -m eval.realsession_idmatch check --items "$ITEMS" --scans "$SCANS" "${PLATES_ARG[@]}" --scans-root "$SCANS_ROOT" --regions "$REGIONS" 2>&1 | head -12 | sed 's/^/    /' | tee -a "$LOG" || true
    else
      log "WARNING (A5): no $REGIONS: the added sensitivity row (region identity) will NOT be produced. Make it BEFORE the chain is submitted: python3 scripts/real_session/annotate_regions.py $SESSION (one click per food and scan, images only). The registered analysis does not need it."
    fi
    log "submit the chain: caps $CAPS, CPU arrays $NSH"
    OUTLINE=$(rssh "${GPU_PART:+GPU_PARTITION=$GPU_PART }GPUA_TIME=$GPUA_TIME GPUB_TIME=$GPUB_TIME KFB_TIME=$KFB_TIME CPU_TIME=$CPU_TIME CPU_MEM=$CPU_MEM RETRY_ERRORS=$RETRY bash $CODE/scripts/bouchet/rs_chain.sh $CODE $REMOTE $CAPS $NSH" 2>&1) || { log "STOP: chain submission failed: $OUTLINE"; exit 7; }
    echo "$OUTLINE" | tee -a "$LOG"
    LAST=$(rssh "cat $REMOTE/LAST_JOB")
    echo "$LAST" > "$OUT/chain/last_job"; echo "$OUTLINE" > "$OUT/chain/jobs.txt"
    sheets_hash > "$OUT/chain/submitted.sha"; date '+%F %T %Z' > "$OUT/chain/submitted_at"
    mkdir -p "$OUT/chain/submitted_sheets"; cp "$ITEMS" "$SCANS" $([ -f "$PLATES" ] && echo "$PLATES") $([ -f "$PARTS" ] && echo "$PARTS") "$OUT/chain/submitted_sheets/"
    if [ -f "$REGIONS" ]; then cp "$REGIONS" "$OUT/chain/submitted_sheets/regions.csv"; fi      # amendment A5: the annotation as it was when the pipeline was submitted
    [ "$RETRY" = 1 ] && log "RETRY_ERRORS=1: error cells are redone (infrastructure failure re-run; note the reason in the decision log)"
  fi
fi
[ "$STAGE" = submit ] && exit 0
[ "$NOWAIT" = 1 ] && { log "--no-wait: submitted; run the command again to wait for the chain, fetch and score"; exit 0; }

# a score-only call refuses BEFORE it waits for or fetches anything
[ "$STAGE" = score ] && { log "gates before scoring (amendments A2 and A3)"; gate_check score_first; }
# ---- 7 wait (not needed when only scoring and the results were fetched earlier)
if [ "$STAGE" = score ] && [ -f "$OUT/steps/fetch.done" ] && ! forced fetch; then :
elif want wait || [ "$STAGE" = all ] || want fetch || want score; then
  need_cluster
  LAST=$(cat "$OUT/chain/last_job" 2>/dev/null || true)
  [ -n "$LAST" ] || { log "STOP: no chain was submitted from this output folder (run without --stage, or --stage submit)"; exit 8; }
  if rssh "test -f $REMOTE/fetch/DONE" 2>/dev/null; then
    log "step 7 the chain has finished (DONE marker present)"
  else
    log "step 7 wait for job $LAST (and $REMOTE/fetch/DONE)"
    tries=0
    while true; do
      tries=$((tries + 1))
      if [ -z "${RS_NO_CLUSTER_WAIT:-}" ] && [ -x "$REPO/scripts/tools/cluster_wait.sh" ]; then
        bash "$REPO/scripts/tools/cluster_wait.sh" --jobs "$LAST" --marker "$REMOTE/fetch/DONE" --ignore-fail --max-minutes 110 --state-file "$OUT/wait.state" 2>&1 | tail -12 | tee -a "$LOG"
        wrc=${PIPESTATUS[0]}
      else
        wrc=4; end=$(( $(date +%s) + 110 * 60 ))
        while [ "$(date +%s)" -lt "$end" ]; do
          if rssh "test -f $REMOTE/fetch/DONE" 2>/dev/null; then wrc=0; break; fi
          [ -z "$(rssh "squeue -h -j $LAST -o %T 2>/dev/null" | head -1)" ] && { sleep "${RS_SETTLE_S:-20}"; rssh "test -f $REMOTE/fetch/DONE" 2>/dev/null && wrc=0 || wrc=2; break; }
          sleep "${RS_POLL_S:-60}"
        done
      fi
      case $wrc in
        0|2) break;;
        4) log "wait budget used up: waiting again (call $tries)"; [ $tries -ge 4 ] && { log "STOP: the chain is still running after $tries waits; run the command again later"; exit 8; };;
        3) log "STOP: the cluster stopped answering while waiting; renew the ssh control master (docs/REAL_SESSION_DAY.md) and run the command again"; exit 7;;
        *) log "wait ended with exit $wrc"; break;;
      esac
    done
    # a file a compute node wrote can take a minute to show on the login node (NFS cache; rehearsal 2: DONE written 15:37:09, still not seen at 15:37:27): look again before calling it missing
    seen=0; for _ in 1 2 3 4 5 6 7 8 9; do if rssh "test -f $REMOTE/fetch/DONE" 2>/dev/null; then seen=1; break; fi; sleep "${RS_SETTLE_S:-20}"; done
    [ "$seen" = 1 ] || { log "STOP: the chain's last job ended without the DONE marker (see $OUT/wait.state and the rs_* logs in $S/realready/logs); run the command again to resubmit what is missing"; exit 8; }
    log "the chain has finished"
  fi
fi
[ "$STAGE" = wait ] && exit 0

# ---- 8 fetch
if want fetch || [ "$STAGE" = all ] || want score; then
  if [ ! -f "$OUT/steps/fetch.done" ] || forced fetch || [ "$STAGE" = fetch ] || [ "$STAGE" = all ]; then
    need_cluster
    log "step 8 fetch (one tar stream)"
    rm -rf "$OUT/fetch"; mkdir -p "$OUT/fetch"
    if rssh "cd $REMOTE/fetch && tar -c ." | tar -x -C "$OUT/fetch"; then :; else log "STOP: fetch failed"; exit 7; fi
    rssh "cd $REMOTE && tar -c submissions.log root/STATUS.log 2>/dev/null" | tar -x -C "$OUT/fetch" 2>/dev/null || true
    [ -f "$OUT/fetch/DONE" ] || { log "STOP: no DONE marker in the fetched files"; exit 8; }
    date '+%F %T %Z' > "$OUT/steps/fetch.done"
    log "fetched: $(du -sk "$OUT/fetch" | cut -f1) kB"
  fi
fi
[ "$STAGE" = fetch ] && exit 0

# the all-frame check of one plate is fetched, not scored: its tables would be a 1-plate session
if [ -n "$CHECK_PLATE" ] && { want score || [ "$STAGE" = all ]; }; then
  log "all-frame check of plate $CHECK_PLATE: fetched into $OUT/fetch, not scored. Compare it with the main run: python3 scripts/real_session/subsample_report.py check --main MAIN_OUT/fetch --full $OUT/fetch --plate $CHECK_PLATE --out DIR"
  exit 0
fi
# ---- 8b the reference-frame label maps of the annotated scans (amendment A5): a few small PNG files, one tar stream over the same ssh form; then (A5.2) the lift files of the runs in which a food is missing under A5.  Never blocking: the registered analysis does not need them,
#      and a score-only run without the cluster door uses what is already in $OUT/refmasks (SUMMARY.md says which scans have no label map).
if { want score || [ "$STAGE" = all ]; } && [ -f "$REGIONS" ] && [ "$FRAME_N" != all ]; then
  log "step 8b (A5): skipped: the frames were subsampled to N = $FRAME_N (derived folders renumber the frames); the region row is defined for all frames (A3) and SUMMARY.md says so"
fi
if { want score || [ "$STAGE" = all ]; } && [ -f "$REGIONS" ] && [ "$FRAME_N" = all ]; then
  mkdir -p "$OUT/refmasks"
  # fetch_refs KIND WHAT TAG [extra refmask-list options]: the remote paths `refmask-list --kind KIND` names, one tar stream over the same ssh form, skipped when every file is here already.  Never blocking.
  fetch_refs() {
    local kind=$1 what=$2 tag=$3 list=$OUT/refmask_list_$1.txt missing=0 got=0 f why; shift 3
    if python3 -m eval.realsession_idmatch refmask-list --kind "$kind" "$@" --fetch "$OUT/fetch" --items "$ITEMS" --scans "$SCANS" "${PLATES_ARG[@]}" --scans-root "$SCANS_ROOT" --regions "$REGIONS" > "$list" 2> "$OUT/refmask_list_$kind.err"; then
      while IFS= read -r f; do if [ -f "$OUT/refmasks/$f" ]; then got=$((got + 1)); else missing=1; fi; done < "$list"
      if [ ! -s "$list" ]; then
        why="no annotated scan has a result file"; [ "$kind" = lifts ] && why="no annotated run has a label map in $OUT/refmasks together with a food missing under A5"
        log "step 8b ($tag): no $what to fetch (none is listed: $why)"
      elif [ "$missing" = 0 ]; then log "step 8b ($tag): the $(wc -l < "$list") $what are already in $OUT/refmasks"
      elif rssh "cd $REMOTE && tar -c --ignore-failed-read -T - 2>/dev/null" < "$list" 2>"$OUT/refmask_fetch_$kind.err" | tar -x -C "$OUT/refmasks" 2>>"$OUT/refmask_fetch_$kind.err"; then
        got=0; while IFS= read -r f; do [ -f "$OUT/refmasks/$f" ] && got=$((got + 1)); done < "$list"
        log "step 8b ($tag): fetched $got of $(wc -l < "$list") $what into $OUT/refmasks"
      else log "WARNING ($tag): the $what could not be fetched ($(head -c 160 "$OUT/refmask_fetch_$kind.err" 2>/dev/null)); the region row will say which scans have none"; fi
    else log "WARNING ($tag): could not list the $what to fetch ($(head -c 200 "$OUT/refmask_list_$kind.err")); the region row will say so"; fi
  }
  fetch_refs masks "reference-frame label maps" A5
  # amendment A5.2: the lift files (the items' 3-D points) of the runs in which a food is missing under A5, judged from the label maps just fetched; about 1 MB each
  fetch_refs lifts "lift files" A5.2 --refmasks "$OUT/refmasks"
fi
# ---- 9 score
if want score || [ "$STAGE" = all ]; then
  log "step 9 gates, then score every pipeline x stage order"
  gate_check score
  SCORE_ARGS=(--items "$ITEMS" --scans "$SCANS" "${PLATES_ARG[@]}" "${PARTS_ARG[@]}" --scans-root "$SCANS_ROOT" --fetch "$OUT/fetch" --out "$OUT/results" --plan "$OUT/plan/plan.json" --coordination "$COORD" --label "$ID"
              --regions "$REGIONS" --refmasks "$OUT/refmasks" --submitted-dir "$OUT/chain/submitted_sheets")
  if [ -n "${RS_TEST_BOOT:-}" ]; then   # TEST ONLY: fewer bootstrap draws for the tests of this script; the registered number is 10000 (RS.BOOT_B)
    SCORE_ARGS+=(--boot "$RS_TEST_BOOT"); log "WARNING: RS_TEST_BOOT=$RS_TEST_BOOT: the bootstrap uses $RS_TEST_BOOT draws instead of the registered 10000 (a test knob; never set it in a real session)"
  fi
  [ -n "$PREREG" ] && SCORE_ARGS+=(--prereg "$PREREG")
  [ "$REHEARSAL" = 1 ] && SCORE_ARGS+=(--rehearsal)
  [ -n "$DERIVED_ROOT" ] && SCORE_ARGS+=(--derived-root "$DERIVED_ROOT")
  DRV score "${SCORE_ARGS[@]}" 2>&1 | tee -a "$LOG"
  [ "${PIPESTATUS[0]}" -eq 0 ] || { log "STOP: scoring failed"; exit 8; }
  DRV cost --fetch "$OUT/fetch" --plan "$OUT/plan/plan.json" --out "$OUT/results/cost.json" > "$OUT/results/cost.txt" 2>&1 || true
  cp "$OUT/plan/plan.json" "$OUT/results/plan.json"; cp "$OUT/validate.txt" "$OUT/results/validate.txt"; [ -f "$OUT/kcal_check.txt" ] && cp "$OUT/kcal_check.txt" "$OUT/results/kcal_check.txt"
  [ -f "$OUT/fetch/stage_status.json" ] && cp "$OUT/fetch/stage_status.json" "$OUT/results/stage_status.json"
  DRV adapter-check --fetch "$OUT/fetch" --out "$OUT/results" 2>&1 | head -3 | tee -a "$LOG"
  if [ "$REHEARSAL" = 1 ]; then DRV reproduce --fetch "$OUT/fetch" --out "$OUT/results" 2>&1 | tail -30 | tee -a "$LOG"; fi
  if [ -n "$PUBLISH" ]; then mkdir -p "$PUBLISH"; cp -r "$OUT/results/." "$PUBLISH/"; log "tables copied to $PUBLISH (no scans, no raw run files)"; fi
  log "DONE: $OUT/results/SUMMARY.md  (every pipeline x order: tables/<frozen|shipped>/<automatic|masks-first>; per_scan_log.md; failed_scans.md)"
fi
exit 0
