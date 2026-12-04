#!/bin/bash
# MAIN/valrep: copy the small result files of the finished vrs_ pipeline runs (repeats rep2 / rep3; arms CAP and FROZEN1, automatic order and family M) from the cluster into this repo and print the accounting.
#   bash scripts/bouchet/vrs_fetch.sh [OUT=results/valrep/pipe]          (run from the repo root; the chain must have written $S/valrep/pipe/DONE)
# Copies (no npz, no masks, no lift files, no dumps): rep<R>/score_rows (rows_items.csv, rows_scenes.csv, crash_rows.csv: the frozen scorer's `rows`), rep<R>/kcal (the per-item calorie inputs of eval.valdev_kcal),
# rep<R>_m/score_rows and rep<R>_m/kcal (family M), rep<R>/check.json, RUN_MARKER, kcal_cache.json (the LLM-priced names), chain_jobs.txt, DONE; the sacct table of every chain job -> $OUT/jobs_sacct.tsv.
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/valrep/pipe
SSH=(ssh -o BatchMode=yes -o ControlMaster=no -o "ControlPath=$HOME/.ssh/cm/%r@%h:%p" bouchet)
OUT=${1:-results/valrep/pipe}; T=$(mktemp -d); mkdir -p "$OUT"
LIST=""; for R in 2 3; do LIST="$LIST rep$R/score_rows rep$R/kcal rep$R/check.json rep$R/RUN_MARKER rep$R/kcal_cache.json rep$R/kcal_cache_seed.sha256 rep${R}_m/score_rows rep${R}_m/kcal rep${R}_m/RUN_MARKER"; done
"${SSH[@]}" "cd $V && tar -c $LIST chain_jobs.txt DONE 2>/dev/null; true" | tar -x -C "$T" 2>/dev/null || true
cp -r "$T"/. "$OUT"/
"${SSH[@]}" "sacct -n -P -X -j \$(cat $V/ALL_JOBS) -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,AllocTRES" > "$OUT/jobs_sacct.tsv"
awk -F'|' '$8 ~ /gres\/gpu=/ {split($8,a,"gres/gpu="); n=a[2]+0; h+=n*$7/3600; c++} END{printf "GPU jobs %d, GPU-hours (GPUs x elapsed, sacct): %.2f\n", c, h}' "$OUT/jobs_sacct.tsv"
awk -F'|' '{s[$4]++} END{for (k in s) print k, s[k]}' "$OUT/jobs_sacct.tsv" | sort
head -1 "$OUT/DONE" 2>/dev/null || echo "no DONE marker yet"
for R in 2 3; do for D in rep$R rep${R}_m; do echo "$D: $(wc -l < "$OUT/$D/score_rows/rows_items.csv" 2>/dev/null || echo 0) item rows, crash rows $(( $(wc -l < "$OUT/$D/score_rows/crash_rows.csv" 2>/dev/null || echo 1) - 1 ))"; done; done
du -sh "$OUT"; rm -rf "$T"
