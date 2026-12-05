#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --job-name=c2_plan
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/seal2/logs/%x-%j.out
# CONFIRM-2 plan (docs/CONFIRM2_CAPTURE.md section 1): the planner of the first sealed set, unchanged, run once more for a NEW plate set (tools.seal2_plan): plan.json / queue.jsonl / copies of the inputs / disjointness.json into $OUT/plan.
# CPU only, a few minutes.  Reads (never writes) the first set's inputs under $S/nightgen2/inputs and $S/nightgen2/plan.  env: CODE, OUT ($S/seal2), N_PER_RECIPE (150), TARGET (260)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:-$S/seal2}
case "$OUT" in $S/seal2|$S/seal2/*) ;; *) echo "REFUSED: OUT must be under $S/seal2"; exit 2;; esac
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
echo "code $(cat $CODE/COMMIT) $(date -Is)"
[ -e $OUT/plan/queue.jsonl ] && { echo "REFUSED: $OUT/plan/queue.jsonl exists (the plan is made once; move the directory away on purpose)"; exit 3; }
[ -n "${POST_ONLY:-}" ] || [ -z "$(ls -A $OUT/plan 2>/dev/null)" ] || { echo "REFUSED: $OUT/plan is not empty (set POST_ONLY=1 to finish a run that was stopped in its last step)"; exit 3; }
python -m tools.seal2_plan --out-dir $OUT/plan --pool $S/poolwide/v2/pool_v2_index.jsonl --split $S/nightgen2/inputs/SPLIT_v2b.json --split-v1 $S/nightgen2/inputs/SPLIT_v1.json --cache $S/nightgen2/inputs/prep_cache.json \
  --families $S/nightgen2/plan/families.json --assets $S/nightgen2/plan/assets_confirm.jsonl --n-per-recipe ${N_PER_RECIPE:-150} --target ${TARGET:-270} ${SKIP_PLATEABILITY:+--skip-plateability} ${POST_ONLY:+--post-only} \
  --used-queues $S/nightgen2/plan/queue.jsonl $S/poolwide/nightgen_v2/queue.jsonl $P/nightgen/queue.jsonl $P/nightgen/queue_v2.jsonl \
  --used-manifests $S/nightgen2/manifest.jsonl $P/nightgen/manifest.jsonl \
  --used-ids $OUT/plan_inputs/ids_in_use_scratch.txt $S/nightgen2/plan/plan.json $S/poolwide/nightgen_v2/plan.json $P/nightgen/plan.json
rc=$?
echo "plan rc=$rc"; ls -la $OUT/plan; sha256sum $OUT/plan/plan.json $OUT/plan/queue.jsonl $OUT/plan/assets_confirm.jsonl $S/nightgen2/plan/assets_confirm.jsonl
exit $rc
