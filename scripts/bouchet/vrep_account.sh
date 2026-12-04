#!/bin/bash
# VAL repeat captures: GPU-hour and scratch account (run ON the login node, bash only; docs/VAL_REPEAT.md section 3):
#   ssh ... 'bash $S/valrep/code_<sha8>/scripts/bouchet/vrep_account.sh'
# Writes $S/valrep/render_jobs_sacct.tsv (one line per render array task: id, name, partition, state, elapsed, node, GPU) and prints
#   * GPU-hours = the sum of the elapsed time of the vrep_render tasks (sacct) and, next to it, the sum of the per-render seconds of state/render_times.tsv,
#   * the render count, the median / min / max seconds per render, the GPU type split, the failed / dead pairs,
#   * the scratch used by the captures (scans, raw frames) and the free space of the group scratch.
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
OUT=${OUT:-$S/valrep}
sacct -n -P -X --name=vrep_render -S 2026-12-04T00:00:00 -o JobID,JobName,Partition,State,ExitCode,Elapsed,NodeList,AllocTRES > $OUT/render_jobs_sacct.tsv
awk -F'|' '{split($6,t,":"); s+=t[1]*3600+t[2]*60+t[3]; n++} END{printf "render array tasks: %d, elapsed %.2f GPU-h (sacct)\n", n, s/3600}' $OUT/render_jobs_sacct.tsv
sort -t"$(printf '\t')" -k4,4n $OUT/state/render_times.tsv | awk -F'\t' '{s+=$4; n++; a[n]=$4; g[$6]++} END{printf "renders: %d, %.2f GPU-h by render seconds, median %d s, min %d s, max %d s\n", n, s/3600, a[int((n+1)/2)], a[1], a[n]; for(k in g) printf "  gpu %s: %d renders\n", k, g[k]}'
echo "renders with rc != 0: $(awk -F'\t' '$3!=0' $OUT/state/render_times.tsv | wc -l); dead pairs: $(ls $OUT/state/dead 2>/dev/null | wc -l)"
for d in rep2/scans rep2/raw rep3/scans rep3/raw; do echo "du $d: $(du -sh $OUT/$d 2>/dev/null | cut -f1)"; done
echo "total valrep tree: $(du -sh $OUT 2>/dev/null | cut -f1)"
df -h $S | tail -1
