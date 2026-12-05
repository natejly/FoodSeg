#!/bin/bash
# MF3D ARMS (track MAIN/mf3d-arms): copy the small result files of the finished mfa_ run from the cluster into this repo and print the accounting.  One ssh for the tables, one for the run JSONs, one for the job accounting.
#   bash scripts/bouchet/mfa_fetch.sh [OUT=results/mf3d/arms]          (run from the repo root; the chain must have written $S/mf3d/arms/DONE)
# Copies (no npz, no masks, no lift files, no dumps; the same layout as results/frozen/val so that eval.valdev_table / eval.valdev_kcal work on OUT unchanged): main/score (rows_items.csv, rows_scenes.csv, crash_rows.csv,
# summary.json, summary.md), main/kcal (kcal_inputs.csv, kcal_scenes.csv, a5_instances.csv, a5_candidates.csv, collect_check.json), main/check.json -> preflight_check.json, hashes_at_start.json, RUN_MARKER, kcal_cache.json (the
# LLM-priced names), main/lists, meta/META.json, lists_check.json, dev_sids.txt, verify.txt, chain_jobs.txt, DONE (and FAILED when present), STATUS.log -> status_log.txt; the run JSONs of every arm (no npz, no masks)
# -> runs_json.tar.gz; the sacct table of every chain job -> jobs_sacct.tsv.  SEVERAL of these files carry the sheet weight / kcal TRUTH (kcal_inputs.csv, kcal_scenes.csv, rows_items.csv, rows_scenes.csv, summary.*): see
# /home/nate/data/foodseg_main/mf3d/STATUS_arms.md; the per-item table for PAR (eval.mfa_items) carries none.
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/mf3d/arms
SSH=(ssh -o BatchMode=yes -o ControlMaster=no -o "ControlPath=$HOME/.ssh/cm/%r@%h:%p" bouchet)
OUT=${1:-results/mf3d/arms}; T=$(mktemp -d); mkdir -p "$OUT"
"${SSH[@]}" "cd $V && tar -c main/score main/kcal main/check.json main/hashes_at_start.json main/RUN_MARKER main/kcal_cache.json main/lists lists_check.json dev_sids.txt verify.txt meta/META.json chain_jobs.txt STATUS.log DONE FAILED 2>/dev/null; true" | tar -x -C "$T" 2>/dev/null || true
cp "$T"/main/score/{rows_items.csv,rows_scenes.csv,crash_rows.csv,summary.json,summary.md} "$OUT"/
cp "$T"/main/kcal/* "$OUT"/
cp "$T"/main/check.json "$OUT/preflight_check.json" 2>/dev/null || true
for f in hashes_at_start.json RUN_MARKER kcal_cache.json; do cp "$T/main/$f" "$OUT"/ 2>/dev/null || true; done
mkdir -p "$OUT/lists"; cp "$T"/main/lists/* "$OUT/lists/" 2>/dev/null || true
cp "$T"/meta/META.json "$OUT/META.json" 2>/dev/null || true
for f in lists_check.json dev_sids.txt verify.txt chain_jobs.txt DONE FAILED; do cp "$T/$f" "$OUT"/ 2>/dev/null || true; done
cp "$T"/STATUS.log "$OUT/status_log.txt" 2>/dev/null || true
"${SSH[@]}" "cd $V/main && find runs -maxdepth 3 -name '*.json' ! -name '*.lift.json' | sort | tar -czf - -T -" > "$OUT/runs_json.tar.gz"
"${SSH[@]}" "sacct -n -P -X -j \$(cat $V/ALL_JOBS) -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES,NodeList" > "$OUT/jobs_sacct.tsv"
awk -F'|' '$8 ~ /gres\/gpu=/ {split($8,a,"gres/gpu="); n=a[2]+0; h+=n*$7/3600; c++} END{printf "GPU jobs %d, GPU-hours (GPUs x elapsed, sacct): %.2f\n", c, h}' "$OUT/jobs_sacct.tsv"
awk -F'|' '{s[$4]++} END{for (k in s) print k, s[k]}' "$OUT/jobs_sacct.tsv" | sort
grep -o 'gpu NVIDIA[^|]*' "$OUT/status_log.txt" 2>/dev/null | sort | uniq -c || true
head -1 "$OUT/DONE" 2>/dev/null || echo "no DONE marker yet"
echo "item rows: $(( $(wc -l < "$OUT/rows_items.csv") - 1 )), crash rows: $(( $(wc -l < "$OUT/crash_rows.csv") - 1 ))"
rm -rf "$T"; du -sh "$OUT"
