#!/bin/bash
# MAIN/traindev: copy the small result files of the finished tfz_ run from the cluster into this repo and print the accounting.  One ssh for the tables, one for the job accounting.
#   bash scripts/bouchet/tfz_fetch.sh [OUT=results/frozen/train]          (run from the repo root)
# Copies (no npz, no masks, no lift files): main/score (rows_items.csv, rows_scenes.csv, crash_rows.csv, summary.json, summary.md), main/kcal and m/kcal (the per-item calorie inputs),
# m/score_rows (family M rows), main/check.json, hashes_at_start.json, the kcal-cache seed hash, chain job ids, the DONE marker, the status log; the sacct table of every chain job -> $OUT/jobs_sacct.tsv.
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/trainfz
SSH=(ssh -o BatchMode=yes -o ControlMaster=no -o "ControlPath=$HOME/.ssh/cm/%r@%h:%p" bouchet)
OUT=${1:-results/frozen/train}; T=$(mktemp -d); mkdir -p "$OUT/famm/m_rows" "$OUT/kcal_main" "$OUT/kcal_m"
"${SSH[@]}" "cd $V && tar -c main/score main/kcal main/check.json main/hashes_at_start.json main/RUN_MARKER main/kcal_cache_seed.sha256 m/score_rows m/kcal m/RUN_MARKER chain_jobs.txt DONE STATUS.log 2>/dev/null; true" | tar -x -C "$T" 2>/dev/null || true
cp "$T"/main/score/{rows_items.csv,rows_scenes.csv,crash_rows.csv,summary.json,summary.md} "$OUT"/
cp "$T"/main/kcal/* "$OUT/kcal_main/"; cp "$T"/m/kcal/* "$OUT/kcal_m/" 2>/dev/null || true
cp "$T"/m/score_rows/{rows_items.csv,rows_scenes.csv,crash_rows.csv} "$OUT/famm/m_rows/" 2>/dev/null || true
cp "$T"/main/check.json "$OUT/preflight_check.json" 2>/dev/null || true
cp "$T"/main/kcal_cache_seed.sha256 "$OUT/kcal_cache_seed.sha256" 2>/dev/null || true
cp "$T"/chain_jobs.txt "$T"/DONE "$T"/STATUS.log "$OUT"/ 2>/dev/null || true
"${SSH[@]}" "sacct -n -P -X -j \$(cat $V/ALL_JOBS) -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES" > "$OUT/jobs_sacct.tsv"
awk -F'|' '$8 ~ /gres\/gpu=/ {split($8,a,"gres/gpu="); n=a[2]+0; h+=n*$7/3600; c++} END{printf "GPU jobs %d, GPU-hours (GPUs x elapsed, sacct): %.2f (budget 20)\n", c, h}' "$OUT/jobs_sacct.tsv"
awk -F'|' '{s[$4]++} END{for (k in s) print k, s[k]}' "$OUT/jobs_sacct.tsv" | sort
head -1 "$OUT/DONE" 2>/dev/null
rm -rf "$T"; ls -la "$OUT" | head -30
