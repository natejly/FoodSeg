#!/bin/bash
# THE REAL-SESSION CHAIN (track MAIN/realready): FROZEN-1 on every scan of a session in BOTH stage orders, as ONE dependency chain; the last job (rs_collect) writes $SESSION/fetch/DONE.
#   bash scripts/bouchet/rs_chain.sh CODE SESSION CAPS NSH      (login node: bash and sbatch only; CODE = scripts/bouchet/rs_deploy.sh output)
#     SESSION  $S/realready/sessions/<id>: scans/<folder>/ (uploaded), root/lists/<cap>.txt (one list per GPU shard, lines  real<TAB><scan dir>; written by scripts/real_session/run_session.sh)
#     CAPS     comma list of the shard tags, e.g. R00,R01 (one GPU job per tag and GPU stage)
#     NSH      size of the CPU arrays (stride over the concatenated lists)
# Chain (every job depends on the previous stage with afterany: a failed cell is a result row, never a skipped scan; later stages find a missing input and report it):
#   rs_prep (CPU array) -> rs_gpu_a (8B namer + SAM 3 dump; one GPU job per shard) -> rs_mid (CPU array: pass A, A5 bundle) -> rs_gpu_b (A5, pass-B dump; one per shard)
#   -> rs_run (CPU array: FROZEN1, automatic order) -> rs_mprep (copy for the masks-first root) -> rs_m (CPU array: FROZEN1, masks-first order = family M)
#   -> rs_tv (CPU array: the three-volume readout of amendment A3 point 6, frozen pipeline, both orders; reads the two roots, writes root_tv) and, in parallel, rs_kfb (one GPU job: kcal fallback of
#   both orders) -> rs_collect (CPU: result files, the readout files, stage status, stage times, accounting; DONE marker; it waits for BOTH, afterany: a failed readout never blocks the result)
# Every stage skips what exists, so submitting the chain again after a failure continues where it stopped (error rows stay unless RETRY_ERRORS=1: infrastructure failures only).
# Job names rs_*, --nice 2000 (behind the frz_ / fm_ / vfz_ jobs), partition day (CPU) and gpu_rtx6000,gpu_h100,gpu_h200 (one GPU per GPU job).  Prints the job ids; $SESSION/LAST_JOB holds the last one.
#   env: GPUA_TIME GPUB_TIME KFB_TIME CPU_TIME (Slurm wall limits, defaults 04:00:00 04:00:00 01:30:00 06:00:00)  CPU_MEM (memory of the whole-scan CPU arrays mid / run / m, default 32G: a cell's peak RSS
#   is about 22.6 MB per frame, the plan sets it from the longest scan)  RETRY_ERRORS  AFTER (job id the chain waits for)
#   JOB_PREFIX (default rs_: the job names are ${JOB_PREFIX}prep, ${JOB_PREFIX}gpu_a, ...; the track MAIN/realsub uses rsub_; the collector reads the logs of both prefixes)
#   GPU_PARTITION (default unset: the script's partition list gpu_rtx6000,gpu_h100,gpu_h200): pins the SAM 3 jobs (rs_gpu_a, rs_gpu_b) to ONE GPU type, e.g. gpu_h200, because SAM 3 output differs
#   slightly between GPU types (docs/REAL_SESSION_RUN.md section 7); the kcal-fallback job does not run SAM 3 and is not pinned
set -euo pipefail
CODE=${1:?CODE}; SESSION=$(readlink -f -m "${2:?SESSION}"); CAPS=${3:?CAPS}; NSH=${4:?NSH}
S=${RS_REMOTE_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
ROOT=$SESSION/root; M_ROOT=$SESSION/root_m; TV_ROOT=$SESSION/root_tv
GPUA_TIME=${GPUA_TIME:-04:00:00}; GPUB_TIME=${GPUB_TIME:-04:00:00}; KFB_TIME=${KFB_TIME:-01:30:00}; CPU_TIME=${CPU_TIME:-06:00:00}; CPU_MEM=${CPU_MEM:-32G}
case "$SESSION" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: SESSION $SESSION is inside a sealed tree"; exit 1;; esac
case "$SESSION" in "$S"/realready/*) ;; *) echo "FATAL: SESSION must be under $S/realready"; exit 1;; esac
for cap in ${CAPS//,/ }; do test -s "$ROOT/lists/$cap.txt" || { echo "FATAL: missing or empty list $ROOT/lists/$cap.txt"; exit 1; }; done
test -d "$CODE/pipeline" || { echo "FATAL: $CODE is not a deployed code dir"; exit 1; }
mkdir -p "$S/realready/logs" "$ROOT" "$SESSION/fetch"
rm -f "$SESSION/fetch/DONE"
echo "$(date -Is) $USER code=$CODE caps=$CAPS nsh=$NSH retry_errors=${RETRY_ERRORS:-0}" >> "$SESSION/submissions.log"
export CODE ROOT M_ROOT TV_ROOT CAPS NSH RETRY_ERRORS="${RETRY_ERRORS:-0}"
JP=${JOB_PREFIX:-rs_}
GPUPIN=""; [ -n "${GPU_PARTITION:-}" ] && GPUPIN="--partition=$GPU_PARTITION"
SB="sbatch --parsable --export=ALL --account=cpsc4900 --nice=2000"
dep() { [ -n "${1:-}" ] && echo "--dependency=afterany:$1" || echo ""; }
PREV="${AFTER:-}"
JIDS=""
note() { JIDS="${JIDS:+$JIDS,}$1"; }
J_PREP=$(STAGE=prep $SB $(dep "$PREV") --array=0-$((NSH-1)) --job-name=${JP}prep --time=$CPU_TIME "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_PREP"
J_A=""; for cap in ${CAPS//,/ }; do j=$(MODE=a CAPS=$cap $SB $(dep "$J_PREP") $GPUPIN --job-name=${JP}gpu_a --time=$GPUA_TIME "$CODE/scripts/bouchet/rs_gpu.sbatch"); J_A="${J_A:+$J_A:}$j"; note "$j"; done
J_MID=$(STAGE=mid $SB $(dep "$J_A") --array=0-$((NSH-1)) --job-name=${JP}mid --time=$CPU_TIME --mem=$CPU_MEM "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_MID"
J_B=""; for cap in ${CAPS//,/ }; do j=$(MODE=b CAPS=$cap $SB $(dep "$J_MID") $GPUPIN --job-name=${JP}gpu_b --time=$GPUB_TIME "$CODE/scripts/bouchet/rs_gpu.sbatch"); J_B="${J_B:+$J_B:}$j"; note "$j"; done
J_RUN=$(STAGE=run $SB $(dep "$J_B") --array=0-$((NSH-1)) --job-name=${JP}run --time=$CPU_TIME --mem=$CPU_MEM "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_RUN"
J_MPREP=$(STAGE=mprep $SB $(dep "$J_RUN") --cpus-per-task=1 --mem=4G --job-name=${JP}mprep --time=00:20:00 --output=$S/realready/logs/%x-%j.out "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_MPREP"
J_M=$(STAGE=m $SB $(dep "$J_MPREP") --array=0-$((NSH-1)) --job-name=${JP}m --time=$CPU_TIME --mem=$CPU_MEM "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_M"
J_TV=$(STAGE=tv $SB $(dep "$J_M") --array=0-$((NSH-1)) --job-name=${JP}tv --time=$CPU_TIME --mem=$CPU_MEM "$CODE/scripts/bouchet/rs_cpu.sbatch"); note "$J_TV"
J_KFB=$(MODE=kfb CAPS=$CAPS $SB $(dep "$J_M") --job-name=${JP}kfb --time=$KFB_TIME "$CODE/scripts/bouchet/rs_gpu.sbatch"); note "$J_KFB"
J_COL=$(STAGE=collect JOBS="$JIDS" $SB $(dep "$J_KFB:$J_TV") --cpus-per-task=1 --mem=8G --job-name=${JP}collect --time=00:30:00 --output=$S/realready/logs/%x-%j.out "$CODE/scripts/bouchet/rs_cpu.sbatch")
echo "$J_COL" > "$SESSION/LAST_JOB"
echo "$JIDS" > "$SESSION/CHAIN_JOBS"
LINE="chain: prep $J_PREP gpu_a $J_A mid $J_MID gpu_b $J_B run $J_RUN mprep $J_MPREP m $J_M tv $J_TV kfb $J_KFB collect $J_COL (wait for $J_COL or $SESSION/fetch/DONE) session $SESSION"
echo "$(date -Is) $LINE" >> "$SESSION/submissions.log"
echo "$LINE"
