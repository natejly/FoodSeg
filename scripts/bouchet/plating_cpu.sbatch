#!/bin/bash
#SBATCH --job-name=plating_cpu
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=20G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating/logs/%x-%A_%a.out
# CPU stages of the plating benchmark (docs/PLATING.md), selected by STAGE; env: CODE (deployed tree), STAGE, ARM (tidy|natural, stages qa / metrics / vol), PLAN.
#   qa       exact-mesh QA gate incl. the opt-in plating checks (QA_PLATING=1) on one arm's scans
#   metrics  synth.plating_metrics on one arm's specs (contact graph, support, tilt, visible fraction, penetration)
#   lists    pair lists (all pairs generated / pairs that pass QA in both arms) for the volume run
#   gtinfo   eval.volseg_gtinfo over both arms' scans
#   vol      eval.volseg_run, the adopted pipeline with GT masks (learned correction OFF, rung B), one arm, sharded by the array task
#   volsam   eval.volseg_run with SAM 3 masks (C1 dump from plating_sam.sbatch, merge none), one arm, sharded; tag sam_<arm>
#   analyze  eval.plating_analyze (tables + report.md); TAG=sam_ analyses the SAM-mask runs
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; ARM=${ARM:-}; PLAN=${PLAN:-$S/plating/plan}; W=$S/plating
module load miniconda >/dev/null 2>&1
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
cd $CODE/pipeline
S0=$(date +%s)
case $STAGE in
  qa)
    source activate $P/envs/synth; export PYTHONPATH=$W/pylibs:$CODE:$CODE/pipeline QA_PLATING=1 PLATING_MESH_CACHE=$W/cache/meshes
    python -u -m synth.qa_gate $W/gen_$ARM/scans --out $W/qa_$ARM --assets $PLAN/assets_all.jsonl --workers 4 ;;
  metrics)
    source activate $P/envs/synth; export PYTHONPATH=$W/pylibs:$CODE:$CODE/pipeline
    mkdir -p $W/metrics; rm -f $W/metrics/$ARM.jsonl
    python -u -m synth.plating_metrics --scenes $(ls -d $W/gen_$ARM/specs/s98* ) --out $W/metrics/$ARM.jsonl --mesh-cache $W/cache/meshes ;;
  lists)
    source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline
    mkdir -p $W/lists
    python - <<PY
import json, os
W = "$W"; PLAN = "$PLAN"; ARMS = os.environ.get("ARMS", "tidy natural").split()
rows = [l.rstrip("\n").split("\t") for l in open(f"{PLAN}/pairs.tsv") if l.strip()]
def ok(arm, sid): return os.path.exists(f"{W}/gen_{arm}/scans/{sid}/gt.json")
def qa(arm, sid):
    p = f"{W}/qa_{arm}/{sid}.json"
    return os.path.exists(p) and json.load(open(p)).get("status") == "pass"
for name, f in (("all", lambda s: all(ok(a, s) for a in ARMS)), ("qa", lambda s: all(ok(a, s) and qa(a, s) for a in ARMS))):
    keep = [r for r in rows if f(r[0])]
    open(f"{W}/lists/pairs_{name}.tsv", "w").write("".join("\t".join(r) + "\n" for r in keep))
    for arm in ARMS:
        open(f"{W}/lists/{arm}_{name}.txt", "w").write("".join(f"{arm}\t{W}/gen_{arm}/scans/{r[0]}\n" for r in keep))
    print(name, len(keep), "pairs")
PY
    ;;
  gtinfo)
    source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline
    for a in ${ARMS:-tidy natural}; do cat $W/lists/${a}_${SET:-all}.txt; done > $W/lists/both_${SET:-all}.txt
    python -u -m eval.volseg_gtinfo --list $W/lists/both_${SET:-all}.txt --out $W/gtinfo_${SET:-all}.json ;;
  vol)
    source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline
    SH=""; [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"
    python -u -m eval.volseg_run --list $W/lists/${ARM}_${SET:-all}.txt --out $W/vol --rungs B --masks gt --tag $ARM $SH ;;
  volsam)
    source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline
    SH=""; [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"
    python -u -m eval.volseg_run --list $W/lists/${ARM}_${SET:-all}.txt --out $W/vol --rungs B --masks sam --dump $W/sam_dump --tag sam_$ARM $SH ;;
  analyze)
    source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline
    python -u -m eval.plating_analyze --runs $W/vol --gtinfo $W/gtinfo_${SET:-all}.json --metrics $W/metrics --pairs $W/lists/pairs_${SET:-all}.tsv \
      --tidy-root $W/gen_tidy --natural-root $W/gen_${PLATED:-natural} --plated ${PLATED:-natural} ${TAG:+--tag-prefix $TAG} --out $W/report_${TAG:-}${SET:-all}_${PLATED:-natural} ;;
  *) echo "unknown STAGE $STAGE"; exit 2 ;;
esac
RC=$?
echo "$(date -Is) plating_cpu $STAGE ${ARM:-} job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$RC wall $(( $(date +%s) - S0 ))s code=$(cut -c1-8 $CODE/COMMIT)" >> $P/plating/STATUS.md
