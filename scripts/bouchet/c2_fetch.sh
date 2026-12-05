#!/bin/bash
# CONFIRM-2: copy the SMALL result files (lists, summaries, plan, run records: about 1-3 MB; numbers and scene ids only, NO scan, NO image) from the cluster into results/confirm2cap/ (run from the repo root of the worktree; one ssh call per file,
# the one ssh form of CLAUDE.md; while a cluster_wait.sh runs put `flock /tmp/cluster_wait_ssh.lock` in front of the whole command).   bash scripts/bouchet/c2_fetch.sh
set -euo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
D=results/confirm2cap
mkdir -p $D/lists $D/plan $D/run
get() { local src=$1 dst=$2; if $SSH bouchet "test -f $src" 2>/dev/null; then $SSH bouchet "cat $src" > $D/$dst; echo "fetched $dst ($(wc -c < $D/$dst) bytes)"; else echo "missing $src"; fi; }
for f in confirm2_t2_both.txt confirm2_rep2_ok.txt confirm2_rep3_ok.txt confirm2_plates_all4.txt confirm2_plates_primary.txt confirm2_failures.tsv confirm2_plan_order.tsv confirm2cap_summary.json confirm2cap_summary.md \
         confirm2_e2only_T2.txt confirm2_e2only_T2.json confirm2_e2only_rep2.txt confirm2_e2only_rep2.json confirm2_e2only_rep3.txt confirm2_e2only_rep3.json meta_join_check_T2.json meta_join_check_rep2.json meta_join_check_rep3.json readiness.json FINAL_OK; do
  get $S/seal2/lists/$f lists/$f; done
for f in plan.json queue.jsonl plateonly_stats.json id_map.json plateability.json seal2_plan_meta.json disjointness.json; do get $S/seal2/plan/$f plan/$f; done
get $S/seal2/state/render_times.tsv run/render_times.tsv
get $S/seal2/ctl/ctl.log run/ctl.log
get $S/seal2/ctl/DONE run/DONE.txt
get $S/seal2/ng/STATUS.md run/ng_STATUS.md
$SSH bouchet "sacct -n -P -X --name=c2_gen,c2_render,c2_ctl,c2_fin,c2_plan,c2_smoke -S 2026-12-04 -o JobID,JobName,Partition,State,Elapsed,NodeList" > $D/run/gpu_jobs_sacct.tsv; echo "fetched run/gpu_jobs_sacct.tsv"
$SSH bouchet 'for f in '$S'/seal2/ng/state/gen/s99[67]*.json; do [ -f "$f" ] && { cat $f; echo; }; done' > $D/run/gen_attempts.jsonl; echo "fetched run/gen_attempts.jsonl"
$SSH bouchet 'for d in '$S'/seal2/code_*; do echo "$d $(cat $d/COMMIT 2>/dev/null)"; cat $d/SEAL_VERIFY.txt 2>/dev/null | tail -n 2; done' > $D/run/code_dirs.txt; echo "fetched run/code_dirs.txt"
