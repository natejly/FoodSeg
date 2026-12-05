#!/bin/bash
# MAIN/namer2: fetch the cluster jobs' outputs to the local data root (tar-free: small files, `cat` over the one ssh form of CLAUDE.md).
#   bash scripts/nm2_fetch_outputs.sh collect [SET]     the collector tables of nm2_collect (default sealed): kcal_inputs.csv kcal_scenes.csv a5_instances.csv collect_check.json -> NM2/collect/<set>/
#   bash scripts/nm2_fetch_outputs.sh open [OUTDIR]     the open arms' outputs X2 N1 X1 N5 x val dev sealed -> NM2/out/<arm>/<set>.jsonl   (OUTDIR default $S/namer2/out; DONE_open / FAILED_open are printed)
#   bash scripts/nm2_fetch_outputs.sh kfb               the kcal-fallback cache and report written by nm2_kfb -> NM2/caches/
set -euo pipefail
NM2=${NM2:-/home/nate/data/foodseg_main/namer2}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p bouchet"
case "${1:-}" in
  collect)
    s=${2:-sealed}; mkdir -p "$NM2/collect/$s"
    for f in kcal_inputs.csv kcal_scenes.csv a5_instances.csv collect_check.json; do $SSH "cat $S/namer2/collect/$s/$f" > "$NM2/collect/$s/$f"; done
    (cd "$NM2/collect/$s" && wc -l kcal_inputs.csv kcal_scenes.csv a5_instances.csv && sha256sum kcal_inputs.csv kcal_scenes.csv | cut -c1-16) ;;
  open)
    O=${2:-$S/namer2/out}
    $SSH "ls $O/DONE_open $O/FAILED_open 2>&1; cat $O/DONE_open $O/FAILED_open 2>/dev/null" | cut -c1-300 || true
    for arm in X2 N1 X1 N5; do for s in val dev sealed; do
      mkdir -p "$NM2/out/$arm"
      if $SSH "test -f $O/$arm/$s.jsonl"; then $SSH "cat $O/$arm/$s.jsonl" > "$NM2/out/$arm/$s.jsonl"; echo "$arm/$s: $(wc -l < "$NM2/out/$arm/$s.jsonl") records"; else echo "$arm/$s: not there yet"; fi
    done; done ;;
  kfb)
    mkdir -p "$NM2/caches"
    for f in kcal_cache_new.json kcal_cache_new.report.json; do $SSH "cat $S/namer2/kfb/$f" > "$NM2/caches/$f"; done; ls -la "$NM2/caches" ;;
  *) echo "usage: $0 collect [set] | open [outdir] | kfb" >&2; exit 64 ;;
esac
