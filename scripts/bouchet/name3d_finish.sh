#!/bin/bash
# Local post-processing of the last name3d chain (nightgen-val check, arm E, Madima23 report-only): fetch, score, write tables.  Output goes to files; only tails are printed.
#   scripts/bouchet/name3d_finish.sh        (run from the worktree root, CLS venv python)
set -uo pipefail
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; W=/home/nate/data/foodseg_main/name3d; HERE=$(cd "$(dirname "$0")/../.." && pwd)
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
PY=/home/nate/venvs/foodseg-cls/bin/python; export PYTHONPATH=$HERE/pipeline
for d in ng_grid embed_ng E_grid embed_E madima_grid embed_madima; do
  mkdir -p $W/out/$d; rsync -a -e "$SSH" --exclude='calls.jsonl' --exclude='latency_calls.jsonl' bouchet:$S/name3d/out/$d/ $W/out/$d/ 2>/dev/null
done
rsync -a -e "$SSH" bouchet:$S/name3d/ng/truth.json $W/ng_truth.json 2>/dev/null; rsync -a -e "$SSH" bouchet:$S/name3d/madima/truth_madima.json $W/madima_truth.json 2>/dev/null
cd $HERE/pipeline; mkdir -p $W/score/ng $W/score/E $W/score/madima
G=$W/out
if [ -f $G/ng_grid/q8/ng/names.json ]; then
  nice -n 15 $PY -m eval.name3d_score --truth $W/ng_truth.json --split ng --out $W/score/ng --names q8=$G/ng_grid/q8/ng/names.json --retrieval siglip2_so400m=$G/embed_ng/retrieval_siglip2_so400m.json --cands q8=$G/ng_grid/q8/ng/cands.json --boot 2000 > $W/score/ng.log 2>&1
  $PY -m eval.name3d_small_report --score $W/score/ng/score_ng.json --out $W/score/ng/ng_table.md --title "Nightgen validation scenes (second, larger DEV-like check; GT instances; category-disjoint from the nightgen train split)" > /dev/null 2>&1
fi
EN=""; for m in q8 q4 mcpm; do [ -f $G/E_grid/$m/dev/names.json ] && EN="$EN $m=$G/E_grid/$m/dev/names.json"; done
if [ -n "$EN" ]; then
  nice -n 15 $PY -m eval.name3d_score --data /home/nate/cropname_data --split dev --out $W/score/E --names $EN --retrieval siglip2_so400m=$G/embed_E/retrieval_siglip2_so400m.json --boot 2000 > $W/score/E.log 2>&1
  $PY -m eval.name3d_e_report --raw $W/score/final_dev/score_dev.json --e $W/score/E/score_dev.json --out $W/score/E > /dev/null 2>&1
fi
MN=""; for m in q8 q4 q2 q35 mcpm; do [ -f $G/madima_grid/$m/madima/names.json ] && MN="$MN $m=$G/madima_grid/$m/madima/names.json"; done
MC=""; for m in q8 q4 q2 q35 mcpm; do [ -f $G/madima_grid/$m/madima/cands.json ] && MC="$MC $m=$G/madima_grid/$m/madima/cands.json"; done
if [ -n "$MN" ]; then
  nice -n 15 $PY -m eval.name3d_score --truth $W/madima_truth.json --split madima --out $W/score/madima --names $MN --retrieval siglip2_so400m=$G/embed_madima/retrieval_siglip2_so400m.json uni3d=$G/embed_madima/retrieval_uni3d.json --cands $MC --boot 2000 > $W/score/madima.log 2>&1
  $PY -m eval.name3d_small_report --score $W/score/madima/score_madima.json --out $W/score/madima/madima_table.md --title "Madima23 real-food bundle (REALVAL track; one real frame per scene; report-only)" > /dev/null 2>&1
fi
echo "finish done $(date -Is)"; ls $W/score/ng $W/score/E $W/score/madima 2>/dev/null | head -20
