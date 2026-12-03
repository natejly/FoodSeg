#!/bin/bash
#SBATCH --job-name=ng2_cpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --nice=0
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/nightgen2/logs/%x-%j.out
# nightgen2 CPU steps (synth env): STAGE=placeable | plan.  env CODE (code dir)
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; I=$S/nightgen2/inputs; V=$S/poolwide/v2
module load miniconda; source activate $P/envs/synth
export PYTHONPATH=$CODE/pipeline NG2_PREP_WORKERS=8
cd $CODE/pipeline
run_placeable() { python -m eval.poolwide_ng2_plan placeable --pool $V/pool_v2_index.jsonl --texstats $V/texture_stats_v2.json --rejects $V/asset_rejects_v2.json --out $I/placeable.json --cache $I/prep_cache.json; }
run_split() { python -m eval.poolwide_ng2_plan split --pool $V/pool_v2_index.jsonl --split-v2 $V/SPLIT_v2.json --split-v1 $I/SPLIT_v1.json --placeable $I/placeable.json --out $I/SPLIT_v2b.json; }
run_plan() { python -m eval.poolwide_ng2_plan plan --pool $V/pool_v2_index.jsonl --split $I/SPLIT_v2b.json --split-v1 $I/SPLIT_v1.json --texstats $V/texture_stats_v2.json \
         --rejects $V/asset_rejects_v2.json --out-dir $S/nightgen2/plan --cache $I/prep_cache.json ${PLAN_ARGS:-}; }
case $STAGE in
 all) run_placeable; run_split; run_plan;;
 split) run_split;;
 placeable) run_placeable;;
 plan) run_plan;;
 *) echo bad stage; exit 2;;
esac
echo DONE
