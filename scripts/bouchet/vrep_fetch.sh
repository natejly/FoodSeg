#!/bin/bash
# VAL repeat captures: copy the small result files from the cluster into results/valrep/ (run from the repo root of the worktree; one ssh call per file, through the one ssh form of CLAUDE.md).
#   bash scripts/bouchet/vrep_fetch.sh
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
D=results/valrep
mkdir -p $D
get() { local src=$1 dst=$2; if $SSH bouchet "test -f $src" 2>/dev/null; then $SSH bouchet "cat $src" > $D/$dst; echo "fetched $dst ($(wc -c < $D/$dst) bytes)"; else echo "missing $src"; fi; }
for f in val_plates_rep2_ok.txt val_plates_rep3_ok.txt val_plates_3valid.txt val_plates_ge2valid.txt val_plates_rep_failed.tsv val_plates_rep2_e2only.txt val_plates_rep2_e2only.json val_plates_rep3_e2only.txt val_plates_rep3_e2only.json \
         valrep_summary.json valrep_summary.md scene_table.tsv val_plates_rep_e2_causes.json val_plates_rep_e2_causes.md readiness.json FINAL_OK; do get $S/valrep/lists/$f $f; done
get $S/valrep/dry/drycheck.json drycheck.json
get $S/valrep/valdir/report/validation.json validation.json
get $S/valrep/valdir/report/validation.md validation.md
get $S/valrep/state/render_times.tsv render_times.tsv
get $S/valrep/render_jobs_sacct.tsv render_jobs_sacct.tsv
