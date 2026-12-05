#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=mf3_smoke
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/logs/%x-%j.out
# MF3D EASY-single CPU SMOKE TEST (no GPU; model: c2_smoke.sbatch / poolwide_smoke_cpu.sbatch).  What cannot be rehearsed without a GPU is rehearsed on TWO planned scenes (env SMOKE_SIDS = "<first MetaFood3D
# scene> <first open-licence scene>", ids of rows.tsv) with the REAL plan / assets / collision links / recipe: a CPU-only low-sample generation (the nightgen2 worker's command via `mf3cap cmd --spp $SPP`; no CUDA: the
# physics falls back from MPM to Bullet, which is expected here) into $ROOT/smoke/gen; the stock check (exactly one item, plate, seed, recipe flags rot + traj, scale 1.0, the planned asset); the T2 and T6 replays with
# --settle-only (the sampler replay and EVERY equality check of lowring_batch run, nothing is rendered); then `python -m synth.qa_gate` on the stock scans.  One line per scene: items found, scale, plate size, recipe
# flags, whether each replay passed, the T6 camera-path verdict `hemi=` (mf3cap.check_hemi_path on the composed T6 spec; informational, it never fails the smoke), the gate verdict.  Exit 1 on any failure (outputs kept);
# on success of both scenes its own outputs ($ROOT/smoke) are deleted.  Nobody opens these scans for anything but the checks.
# A low-sample / Bullet scene can fail the QA gate for reasons that say nothing about the pipeline (c2_smoke.sbatch notes it): SMOKE_GATE_STRICT=0 reports the gate verdict without failing the job.
#   env: CODE (deployed code dir), SMOKE_SIDS (2 ids), MF3_ROOT (default $S/mf3d), SPP (8), SMOKE_GATE_STRICT (1), MF3_LOCAL=1 + MF3_PYTHON (local tests)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=${MF3_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
CODE=${CODE:?}; SMOKE_SIDS=${SMOKE_SIDS:?}; ROOT=${MF3_ROOT:-$S/mf3d}; PY=${MF3_PYTHON:-python}; SPP=${SPP:-8}; STRICT=${SMOKE_GATE_STRICT:-1}
case "$ROOT" in $S/mf3d*) ;; *) echo "REFUSED: ROOT must be under $S/mf3d (got $ROOT)"; exit 2;; esac
OUT=$ROOT/smoke; LOGS=$ROOT/logs; ROWS=$ROOT/plan/rows.tsv
mkdir -p "$OUT" "$LOGS"
use_env() { [ "${MF3_LOCAL:-0}" = 1 ] && return 0; source activate $P/envs/$1; }
[ "${MF3_LOCAL:-0}" = 1 ] || module load miniconda
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline || exit 2
echo "mf3_smoke: code $(cut -c1-8 $CODE/COMMIT 2>/dev/null) scenes '$SMOKE_SIDS' spp $SPP out $OUT $(date -Is)"
mf3() { $PY -m eval.mf3cap "$@"; }
NBAD=0; N=0
for SID in $SMOKE_SIDS; do
  N=$((N + 1))
  case "$SID" in s998[0-9][0-9][0-9]) ;; *) echo "REFUSED: $SID is not an EASY scene id"; exit 2;; esac
  rm -rf "$OUT/gen/specs/$SID" "$OUT/gen/raw/$SID" "$OUT/gen/scans/$SID" "$OUT/gen/scans/$SID.tmp" "$OUT/gen/failed/$SID.log" "$OUT/T2/specs/$SID" "$OUT/T6/specs/$SID" "$OUT/T2/failed/$SID.log" "$OUT/T6/failed/$SID.log" "$OUT/qa_gate/$SID.json"
  use_env synth
  ARGS=(); mapfile -d '' ARGS < <(mf3 cmd --row "$ROWS" --sid "$SID" --arm T0 --attempt 0 --out "$OUT" --code "$CODE" --spp "$SPP")
  if [ "${#ARGS[@]}" -eq 0 ]; then echo "$SID FAIL: mf3cap cmd refused the row"; NBAD=$((NBAD + 1)); continue; fi
  export TMPDIR=/tmp/mf3_smoke_${SLURM_JOB_ID:-0}_$SID; mkdir -p "$TMPDIR"
  T1=$(date +%s)
  timeout 170m $PY -m synth.batch "${ARGS[@]}" > "$LOGS/smoke_gen_$SID.log" 2>&1; RC=$?
  echo "generate $SID: rc=$RC secs=$(( $(date +%s) - T1 )) gt.json=$([ -f "$OUT/gen/scans/$SID/gt.json" ] && echo yes || echo NO)"
  rm -rf "$TMPDIR"
  if [ ! -f "$OUT/gen/scans/$SID/gt.json" ]; then echo "$SID FAIL: no stock scan ($(tail -n 1 "$LOGS/smoke_gen_$SID.log" | cut -c1-200))"; NBAD=$((NBAD + 1)); continue; fi
  BAD=0
  mf3 check-stock --sid "$SID" --attempt 0 --out "$OUT" --rows "$ROWS" --no-physics-check || BAD=1
  for ARM in T2 T6; do
    ARGS=(); mapfile -d '' ARGS < <(mf3 cmd --row "$ROWS" --sid "$SID" --arm $ARM --attempt 0 --out "$OUT" --code "$CODE" --settle-only)
    if [ "${#ARGS[@]}" -eq 0 ]; then echo "$SID $ARM: mf3cap cmd refused"; continue; fi
    timeout 40m $PY -m synth.batch "${ARGS[@]}" > "$LOGS/smoke_${ARM}_$SID.log" 2>&1
    echo "replay $ARM $SID (--settle-only): rc=$? spec=$([ -f "$OUT/$ARM/specs/$SID/spec.json" ] && echo yes || echo NO) failure_log=$([ -f "$OUT/$ARM/failed/$SID.log" ] && echo YES || echo no)"
  done
  use_env thesis
  $PY -m synth.qa_gate "$OUT/gen/scans/$SID" --out "$OUT/qa_gate" --assets "$ROOT/plan/assets_easy.jsonl" > "$LOGS/smoke_gate_$SID.log" 2>&1
  tail -n 1 "$LOGS/smoke_gate_$SID.log"
  GW=""; [ "$STRICT" = 1 ] || GW="--gate-warn-only"
  mf3 smoke-line --sid "$SID" --out "$OUT" --gate-dir "$OUT/qa_gate" $GW || BAD=1
  NBAD=$((NBAD + BAD))
done
if [ "$N" -ge 1 ] && [ "$NBAD" -eq 0 ]; then
  echo "SMOKE OK $(date -Is): $N scenes; the smoke trees $OUT are deleted"
  rm -rf "$OUT"
  exit 0
fi
echo "SMOKE FAILED $(date -Is): $NBAD of $N scenes failed; outputs kept in $OUT, logs in $LOGS/smoke_*"
exit 1
