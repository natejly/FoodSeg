#!/bin/bash
# Submit the size-policy runs (docs/SIZE_POLICY.md section 0.10).  RUN ON THE CLUSTER LOGIN NODE (it only builds lists and submits Slurm jobs; no python):
#   ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet 'bash <CODE>/scripts/bouchet/szp_submit.sh <CODE> [GROUPS]'
#     GROUPS  letters of the sets (default ACD; B = the train development set, only once $S/traincap/ctl/DONE exists).
#     env     NTASK (production array size, default 40), NOPRE=1 (no pre-flight and gate: production uses the existing $ROOT/out/ENTRY), REAL=1 (also run the four real cells),
#             ROOT (default $S/sizepolicy), NICE (default 1000)
# Layout under ROOT: lists/ (cells files), preflight/{meal,main}/<celltag>/ (pre-flight cell JSONs), out/<celltag>/<scene>.json (production cell JSONs), out/ENTRY (the entry the gate chose),
# out/preflight/identity_*.json (gate reports), out/DONE_<GROUPS> | out/INCOMPLETE_<GROUPS> (marker), real/, logs/, STATUS.log, JOBS.txt, seal_verify.txt.
# Chain (every job name starts with szp_):  szp_pre (array, 6 tasks: identity pre-flight, both entries, --force-all)  ->  szp_gate (grades both entries against the published GTM arms, writes out/ENTRY or fails;
# also runs `frozen_config verify` on the deployment)  ->  szp_run (array, NTASK work-stealing workers over cells_<GROUPS>.tsv; afterok on the gate with --kill-on-invalid-dep: cancelled when the gate fails)
# ->  szp_done (afterany: writes the marker).  szp_real (2 tasks) + szp_realchk run the real cells independently of the chain.  Job ids are appended to ROOT/JOBS.txt.
set -euo pipefail
CODE=${1:?CODE}; GRP=${2:-ACD}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
ROOT=${ROOT:-$S/sizepolicy}; OUT=$ROOT/out; NTASK=${NTASK:-40}; NICE=${NICE:-1000}
mkdir -p $ROOT/logs $OUT $ROOT/lists $ROOT/work; touch $ROOT/STATUS.log
SB=$CODE/scripts/bouchet
bash $SB/szp_cells.sh $CODE $ROOT "$GRP"
CELLS=$ROOT/lists/cells_$GRP.tsv
# a single-letter group: szp_cells.sh has already written cells_<G>.tsv, which IS $CELLS (truncating it and cat-ing it onto itself left it empty and submitted an empty array);
# only a group of several letters is assembled from the per-letter files into its own file
if [ "${#GRP}" -gt 1 ]; then
  : > $CELLS
  for G in $(echo "$GRP" | fold -w1); do cat $ROOT/lists/cells_$G.tsv >> $CELLS; done
fi
[ -s "$CELLS" ] || { echo "FATAL: the production cells file $CELLS is empty: nothing is submitted" >&2; exit 1; }
echo "production cells: $(wc -l < $CELLS) in $CELLS"
export CODE OUT
PREJ=""; GATEJ=""
if echo "$GRP" | grep -q A && [ "${NOPRE:-0}" != 1 ]; then
  rm -rf $ROOT/preflight $OUT/ENTRY $OUT/preflight; mkdir -p $ROOT/preflight
  PREJ=$( export CELLS=$ROOT/lists/cells_pre.tsv NSH=6 PRE=$ROOT/preflight; sbatch --parsable --export=ALL --array=0-5 --job-name=szp_pre --nice=500 $SB/szp_pre.sbatch )
  GATEJ=$( export CMD="python -u -m eval.szp_identity preflight --pre $ROOT/preflight --out $OUT --cells $ROOT/lists/cells_pre.tsv --rows $CODE/results/confirm/main/rows_items.csv --scenes $CODE/results/confirm/main/rows_scenes.csv > $ROOT/preflight/gate.log 2>&1; RCG=\$?; python -u -m eval.frozen_config verify $CODE/results/confirm/sealed/SEAL.json > $ROOT/seal_verify.txt 2>&1; exit \$RCG"
           sbatch --parsable --export=ALL --dependency=afterok:$PREJ --kill-on-invalid-dep=yes --job-name=szp_gate --nice=500 $SB/szp_job.sbatch )
  echo "pre-flight $PREJ, gate $GATEJ"
fi
DEP=""; [ -n "$GATEJ" ] && DEP="--dependency=afterok:$GATEJ --kill-on-invalid-dep=yes"
RUNJ=$( export CELLS ENTRY=auto; sbatch --parsable --export=ALL --array=0-$((NTASK-1)) --job-name=szp_run --nice=$NICE $DEP $SB/szp_cpu.sbatch )
DONEJ=$( export CMD="python -u -m eval.szp_collect --root $OUT --lists $CELLS --mark $GRP"; sbatch --parsable --export=ALL --dependency=afterany:$RUNJ --job-name=szp_done --nice=500 $SB/szp_job.sbatch )
echo "production $RUNJ (array 0-$((NTASK-1))), done marker job $DONEJ -> $OUT/DONE_$GRP"
REALJ=""; REALC=""
if [ "${REAL:-0}" = 1 ]; then
  mkdir -p $ROOT/real
  REALJ=$( export CMD='SC=$(echo "20261017_212836_scan 20261017_213105_scan" | cut -d" " -f$((SLURM_ARRAY_TASK_ID+1))); python -u -m eval.szp_real run --scan '$P'/geom_real/scans/$SC --masks-from '$P'/geom_real/masks --out '$ROOT'/real --work '$ROOT'/work/real_$SC'
           sbatch --parsable --export=ALL --array=0-1 --job-name=szp_real --nice=500 $SB/szp_job.sbatch )
  REALC=$( export CMD="python -u -m eval.szp_real check --runs $ROOT/real --cells $CODE/results/corrfit_real/real_cells.csv > $ROOT/real/check.json 2>&1"
           sbatch --parsable --export=ALL --dependency=afterany:$REALJ --job-name=szp_realchk --nice=500 $SB/szp_job.sbatch )
  echo "real cells $REALJ, check $REALC"
fi
echo "$(date -Is) groups=$GRP code=$(cat $CODE/COMMIT) pre=$PREJ gate=$GATEJ run=$RUNJ done=$DONEJ real=$REALJ realchk=$REALC" >> $ROOT/JOBS.txt
