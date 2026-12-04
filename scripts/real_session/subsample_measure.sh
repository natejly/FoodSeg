#!/bin/bash
# Track MAIN/realsub: the frame-subsampling measurement of docs/REAL_SUBSAMPLE.md on the two existing real scans, through the session chain (scripts/bouchet/rs_chain.sh) unchanged.
#   bash scripts/real_session/subsample_measure.sh WORKDIR --stage prepare|derive|chain|fetch [--commit SHA] [--id ID] [--ns 48,96,128] [--phases 3] [--gpu-shards 2] [--gpu-partition gpu_h200]
# Stages (each is safe to run again):
#   prepare  LOCAL: the variants (one folder per scan x N x phase, the same module and rule as the session's --subsample) into WORKDIR/variants, the manifest of every file, the plan for the chain (the 18 variants
#            plus the two all-frame scans, as one guided and one free series, exactly as rehearsal 2 read the two scans), the lists
#   derive   CLUSTER: lists copied, the committed code deployed (scripts/bouchet/rs_deploy.sh), job rsub_derive derives the same variants on the cluster from the rehearsal's uploaded copy of the scans (the 1.4 GB do
#            not cross the 0.75 MB/s link) and copies the two scans whole next to them for the all-frame reference run; prints the job id (wait for it with scripts/tools/cluster_wait.sh --jobs ID)
#   chain    CLUSTER: refuses unless the manifest the cluster wrote equals the local manifest byte for byte (sha256 and size of every file of every variant), then submits ONE session chain under the job
#            prefix rsub_ with every SAM 3 job pinned to one GPU type (rs_chain.sh JOB_PREFIX / GPU_PARTITION); prints the job ids (last job = the collector, which writes fetch/DONE)
#   fetch    the collector's small files, one tar stream, into WORKDIR/fetch
# Only the sanctioned ssh form is used, one short call at a time (RS_SSH overrides it for tests); rsync / tar go over it, one stream at a time.
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
S=${RS_REMOTE_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
export PYTHONPATH="$REPO/pipeline:${PYTHONPATH:-}"
read -ra SSH_CMD <<< "${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}"
RSYNC_E="${SSH_CMD[*]}"
rssh() { timeout "${RS_SSH_TIMEOUT:-180}" "${SSH_CMD[@]}" bouchet "$@"; }
[ $# -ge 1 ] || { sed -n '2,16p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 64; }
W=$(readlink -f -m "$1"); shift
STAGE=""; COMMIT=HEAD; ID=realsub_m1; NS=48,96,128; PHASES=3; SHARDS=2; GPUPART=gpu_h200
REAL2=${RS_REAL2:-/home/nate/Thesis/lidarsim_data/real2}
S1=20261017_212836_scan; S2=20261017_213105_scan                      # the plate scan (292 frames, guided series: FROZEN1 / CAP), the towel scan (207 frames, free series: SEG / BASE)
while [ $# -gt 0 ]; do
  case $1 in
    --stage) STAGE=$2; shift 2;; --commit) COMMIT=$2; shift 2;; --id) ID=$2; shift 2;; --ns) NS=$2; shift 2;; --phases) PHASES=$2; shift 2;;
    --gpu-shards) SHARDS=$2; shift 2;; --gpu-partition) GPUPART=$2; shift 2;;
    *) echo "unknown option $1"; exit 64;;
  esac
done
case $STAGE in prepare|derive|chain|fetch) ;; *) echo "give --stage prepare|derive|chain|fetch"; exit 64;; esac
REMOTE=$S/realready/sessions/$ID
mkdir -p "$W"
LOG=$W/measure.log
log() { printf '%s %s\n' "$(date '+%F %T %Z')" "$*" | tee -a "$LOG"; }
DRV() { python3 -m eval.realsession_driver "$@"; }
SUB() { python3 -m eval.realsession_subsample "$@"; }
need_cluster() { rssh true 2>"$W/ssh_test.txt" || { log "STOP: the cluster does not answer on the sanctioned ssh form ($(head -c 200 "$W/ssh_test.txt")). Test once, report, do not loop."; exit 7; }; }

if [ "$STAGE" = prepare ]; then
  log "prepare: variants of $S1 and $S2, N in $NS, $PHASES phases, under $W/variants"
  ( cd "$REPO/pipeline" && SUB variants --scans "$REAL2/$S1" "$REAL2/$S2" --ns "$NS" --phases "$PHASES" --out "$W/variants" --index "$W/variants_index.json" ) | tail -3 | tee -a "$LOG"
  ( cd "$REPO/pipeline" && SUB manifest --dir "$W/variants" --out "$W/manifest_local.txt" )
  log "manifest_local.txt: $(wc -l < "$W/manifest_local.txt") files"
  rm -rf "$W/planroot"; mkdir -p "$W/planroot"
  for d in "$W"/variants/*/; do ln -s "$d" "$W/planroot/$(basename "$d")"; done
  ln -s "$REAL2/$S1" "$W/planroot/$S1"; ln -s "$REAL2/$S2" "$W/planroot/$S2"
  python3 - "$W" "$S1" "$S2" <<'PY'
import json, sys
w, s1, s2 = sys.argv[1:4]
idx = json.load(open(f"{w}/variants_index.json"))
mode = lambda scan: "guided" if scan == s1 else "free"
scans = [{"scan_folder": v["folder"], "plate_id": "P01", "mode": mode(v["scan"]), "valid": True, "invalid_reasons": []} for v in idx]
scans += [{"scan_folder": s, "plate_id": "P01", "mode": mode(s), "valid": True, "invalid_reasons": []} for s in (s1, s2)]
json.dump({"scans": scans}, open(f"{w}/validated.json", "w"), indent=1)
print(len(scans), "scans in the plan")
PY
  DRV plan --validated "$W/validated.json" --scans-root "$W/planroot" --out "$W/plan" --id "$ID" --remote-session "$REMOTE" --gpu-shards "$SHARDS" | tee -a "$LOG"
  [ "${PIPESTATUS[0]}" -eq 0 ] || { log "plan failed"; exit 64; }
  cat "$W/plan/plan.env" | tee -a "$LOG"
  exit 0
fi

if [ "$STAGE" = derive ]; then
  [ -f "$W/plan/plan.env" ] || { echo "run --stage prepare first"; exit 64; }
  need_cluster
  rssh "mkdir -p $REMOTE/scans $REMOTE/root/lists $REMOTE/fetch $S/realready/logs" || { log "STOP: cannot create $REMOTE"; exit 7; }
  rsync -a --timeout=120 -e "$RSYNC_E" "$W/plan/lists/" "bouchet:$REMOTE/root/lists/" || { log "STOP: lists not copied"; exit 7; }
  CODE=$(cd "$REPO" && bash scripts/bouchet/rs_deploy.sh "$COMMIT" | tail -1)
  [ -n "$CODE" ] || { log "STOP: deploy failed"; exit 7; }
  echo "$CODE" > "$W/code_dir"; log "code: $CODE"
  SRC=$S/realready/sessions/sample_session2/scans
  DJ=$(rssh "CODE=$CODE OUT=$REMOTE/scans SCANS='$SRC/$S1 $SRC/$S2' NS=$NS PHASES=$PHASES MANIFEST=$REMOTE/derive_manifest.txt INDEX=$REMOTE/derive_index.json COPY_ALL='$SRC/$S1 $SRC/$S2' sbatch --parsable --export=ALL $CODE/scripts/bouchet/rsub_derive.sbatch") || { log "STOP: derive job not submitted"; exit 7; }
  echo "$DJ" > "$W/derive_job"; log "derive job $DJ submitted (wait: bash scripts/tools/cluster_wait.sh --jobs $DJ --marker $REMOTE/derive_manifest.txt --max-minutes 100)"
  exit 0
fi

if [ "$STAGE" = chain ]; then
  need_cluster
  [ -f "$W/code_dir" ] || { echo "run --stage derive first"; exit 64; }
  CODE=$(cat "$W/code_dir")
  rssh "test -s $REMOTE/derive_manifest.txt" || { log "STOP: the derive job has not written its manifest yet"; exit 8; }
  rssh "cat $REMOTE/derive_manifest.txt" | grep -F '__n' | sort -k3 > "$W/manifest_remote.txt"
  sort -k3 "$W/manifest_local.txt" > "$W/manifest_local.sorted"
  if ! cmp -s "$W/manifest_local.sorted" "$W/manifest_remote.txt"; then
    log "STOP: the variants the cluster derived differ from the local ones ($(diff "$W/manifest_local.sorted" "$W/manifest_remote.txt" | grep -c '^[<>]') differing manifest lines: diff $W/manifest_local.sorted $W/manifest_remote.txt). The chain is NOT submitted."; exit 9
  fi
  log "manifest check: the cluster's $(wc -l < "$W/manifest_remote.txt") derived files equal the local ones byte for byte (sha256 and size)"
  rssh "test -d $REMOTE/scans/$S1/rgb && test -d $REMOTE/scans/$S2/rgb" || { log "STOP: the all-frame scans are not in $REMOTE/scans"; exit 8; }
  . "$W/plan/plan.env"
  mkdir -p "$W/chain"
  OUTLINE=$(rssh "JOB_PREFIX=rsub_ GPU_PARTITION=$GPUPART GPUA_TIME=$GPUA_TIME GPUB_TIME=$GPUB_TIME KFB_TIME=$KFB_TIME CPU_TIME=$CPU_TIME CPU_MEM=${CPU_MEM_OVERRIDE:-16G} RETRY_ERRORS=0 bash $CODE/scripts/bouchet/rs_chain.sh $CODE $REMOTE $CAPS $NSH" 2>&1) || { log "STOP: chain submission failed: $OUTLINE"; exit 7; }
  echo "$OUTLINE" | tee -a "$LOG" > "$W/chain/jobs.txt"
  rssh "cat $REMOTE/LAST_JOB" > "$W/chain/last_job"
  date '+%F %T %Z' > "$W/chain/submitted_at"
  log "chain submitted; last job $(cat "$W/chain/last_job"); wait: bash scripts/tools/cluster_wait.sh --jobs $(cat "$W/chain/last_job") --marker $REMOTE/fetch/DONE --ignore-fail --max-minutes 110"
  exit 0
fi

if [ "$STAGE" = fetch ]; then
  need_cluster
  rssh "test -f $REMOTE/fetch/DONE" || { log "STOP: no DONE marker yet"; exit 8; }
  rm -rf "$W/fetch"; mkdir -p "$W/fetch"
  rssh "cd $REMOTE/fetch && tar -c ." | tar -x -C "$W/fetch" || { log "STOP: fetch failed"; exit 7; }
  rssh "cd $REMOTE && tar -c submissions.log derive_index.json derive_manifest.txt 2>/dev/null" | tar -x -C "$W/fetch" 2>/dev/null || true
  log "fetched: $(du -sk "$W/fetch" | cut -f1) kB into $W/fetch"
  exit 0
fi
