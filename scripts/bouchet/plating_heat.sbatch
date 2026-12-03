#!/bin/bash
#SBATCH --job-name=plating_heat
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/plating/logs/%x-%A_%a.out
# Heatmap Part A (name assignment on kept SAM instances, eval.heat_name_report ng) on the matched set, one arm at a time.  The nightgen layout is rebuilt per arm under $S/plating/heat_<arm>/
# (out/sam/B/ngen -> the arm's SAM-mask volume runs, gtinfo.json re-keyed ngen:<scene>, lists val/test by scene id, manifest.json from the plan).  env: CODE, STAGE (setup|field|report), ARM.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}; ARM=${ARM:?}; W=$S/plating; H=$W/heat_$ARM
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT) PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
case $STAGE in
  setup)
    python - <<PY
import json, os
from pathlib import Path
W = Path("$W"); H = Path("$H"); ARM = "$ARM"
(H / "out/sam/B").mkdir(parents=True, exist_ok=True); (H / "lists").mkdir(exist_ok=True); (H / "field").mkdir(exist_ok=True)
link = H / "out/sam/B/ngen"
if not link.exists():
    link.symlink_to(W / f"vol/sam_{ARM}/B/{ARM}")
plan = json.load(open(W / "plan/plan.json"))["scenes"]
rows = [l.split("\t") for l in open(W / f"lists/{ARM}_sam.txt").read().splitlines() if l.strip()]
have = {Path(d).name for _, d in rows if (W / f"vol/sam_{ARM}/B/{ARM}/{Path(d).name}.json").exists()}
man = {s: {"items": [{"name": it["name"]} for it in plan[s]["items"]], "split": plan[s]["split"]} for s in have}
json.dump({"scenes": man}, open(H / "lists/manifest.json", "w"))
gi = json.load(open(W / "gtinfo_sam.json"))
json.dump({f"ngen:{k.split(':',1)[1]}": v for k, v in gi.items() if k.startswith(ARM + ":")}, open(H / "gtinfo.json", "w"))
for split in ("val", "test"):
    open(H / f"lists/{split}.txt", "w").write("".join(f"ngen\t{d}\n" for _, d in rows if Path(d).name in have and plan[Path(d).name]["split"] == split))
open(H / "lists/todo_field.txt", "w").write("".join(f"{ARM}\t{d}\n" for _, d in rows if Path(d).name in have))
print(ARM, len(have), "scenes")
PY
    ;;
  field)
    SH=""; [ -n "${SLURM_ARRAY_TASK_ID:-}" ] && SH="--shard $SLURM_ARRAY_TASK_ID --nshards ${SLURM_ARRAY_TASK_COUNT:-1}"
    python -u -m eval.heat_field --dump $W/sam_dump --list $H/lists/todo_field.txt --manifest $H/lists/manifest.json --lift-root $W/vol/sam_$ARM/B/$ARM --out $H/field --cache $H/cloud --validate --gtlab $SH ;;
  report)
    python -u -m eval.heat_name_report ng --ng $H --lists $H/lists --frozen $P/heat/ng/frozen.json --out $H/report ;;
esac
echo "$(date -Is) plating_heat $STAGE $ARM job ${SLURM_JOB_ID:-}_${SLURM_ARRAY_TASK_ID:-} rc=$?" >> $P/plating/STATUS.md
