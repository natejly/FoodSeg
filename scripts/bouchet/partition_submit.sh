#!/bin/bash
# ONE command launches the whole --partition evaluation except v4.  From the repo root on the laptop, once `ssh bouchet` works (Duo ControlMaster up):
#     bash scripts/bouchet/partition_submit.sh                 (DRY=1: rsync -n and print the remote step, change nothing)
# Step 1 (laptop): rsync pipeline/ scripts/ data/density + the small csv/json of data/ + results/error_budget/synth/items.csv to $PROJ/resume_partition/code/ (own copy; never
#   sync.sh, never the cluster's pipeline/).  Step 2 (login node, `... remote`): sbatch
#   (ii) synth v3 dev (val, 30 scenes): columns array, then the nearest array chained with aftercorr (same shard, same scene dirs);
#   (iii) regression with the flag on AND off (PC / PN), all after the nearest synth array succeeded: MF3D held-out 63, NV-3D clean 99, NV-3D drifted 99.
# Job ids -> $ROOT/jobs.txt.  v4 is NOT submitted here: partition_v4.sh (explicit, one shot).
# Remote-only dry run (no cluster needed):  DRY=1 ROOT_DRY=/tmp/part_dry bash scripts/bouchet/partition_submit.sh remote
PROJ=${PROJ:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; ROOT=${ROOT:-$PROJ/resume_partition}
set -euo pipefail
if [ "${1:-}" != remote ]; then
  cd "$(dirname "$0")/../.."
  RS=(rsync -az --exclude=.venv --exclude=__pycache__ --exclude=.pytest_cache --exclude='*.pyc'); [ -n "${DRY:-}" ] && RS+=(-n -v)
  D=$ROOT/code
  [ -n "${DRY:-}" ] || ssh -o BatchMode=yes bouchet "mkdir -p $D/data $D/results/error_budget/synth $ROOT/logs $ROOT/out"
  "${RS[@]}" pipeline scripts bouchet:$D/
  "${RS[@]}" data/density bouchet:$D/data/
  "${RS[@]}" --include='*.csv' --include='*.json' --exclude='*' --exclude='*/' data/ bouchet:$D/data/
  "${RS[@]}" results/error_budget/synth/items.csv bouchet:$D/results/error_budget/synth/
  if [ -n "${DRY:-}" ]; then echo "would run: ssh bouchet bash $D/scripts/bouchet/partition_submit.sh remote"; else ssh -o BatchMode=yes bouchet "bash $D/scripts/bouchet/partition_submit.sh remote"; fi
  exit 0
fi
S=${S:-$ROOT/code/scripts/bouchet}
if [ -n "${DRY:-}" ]; then ROOT=${ROOT_DRY:-/tmp/part_dry}; fi
mkdir -p $ROOT/logs $ROOT/out; : >> $ROOT/jobs.txt
HELD=$(cat $PROJ/resume_default/keys_mf3d_heldout.txt 2>/dev/null || true)
if [ -z "$HELD" ]; then [ -n "${DRY:-}" ] && HELD=held_keys_placeholder || { echo "missing $PROJ/resume_default/keys_mf3d_heldout.txt"; exit 1; }; fi
sb() {   # sbatch args; prints the job id (env vars come from the caller as a prefix, never via --export=VAR=..., so KEYS commas survive)
  if [ -n "${DRY:-}" ]; then echo "sbatch $*" >&2; echo DRY; else sbatch --parsable "$@"; fi
}
log() { echo "$*" | tee -a $ROOT/jobs.txt; }
a=$(DS=v3 RUNGS=R2 NSHARDS=10 sb -J part_v3_col --array=0-9 --export=ALL $S/partition_synth.sbatch); log synth_v3_dev columns $a
b=$(DS=v3 RUNGS=R2n NSHARDS=10 sb -J part_v3_near --array=0-9 --dependency=aftercorr:$a --export=ALL $S/partition_synth.sbatch); log synth_v3_dev nearest $b
reg() {  # SET CFG KEYS NSHARDS
  local id; id=$(SET=$1 CFG=$2 KEYS="$3" NSHARDS=$4 sb -J part_reg_$1_$2 --array=0-$(($4-1)) --dependency=afterok:$b --export=ALL $S/partition_reg.sbatch); log reg_$1 $2 $id
}
for c in PC PN; do
  reg mf3d $c "$HELD" 4
  reg nvc  $c ""      8
  reg nvd  $c ""      8
done
echo "submitted; when finished (login node, from $ROOT/code/pipeline, conda env thesis):"
echo "  python -m eval.partition_report synth $ROOT/out/synth_v3 v3 > $ROOT/out/report_v3_dev.md"
echo "  for s in mf3d nvc nvd; do python -m eval.partition_report reg $ROOT/out/reg/\$s/PC $ROOT/out/reg/\$s/PN; done"
