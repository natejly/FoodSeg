#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --nice=2000
#SBATCH --job-name=par_sz_pre
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/sz/logs/%x-%j.out
# Posereal size supplement, pre-flight (docs/POSE_REALISTIC.md amendment A6 items 2, 5 and 6): ONE task, no GPU (plan: about 0.3 task-hours, --time 01:00:00).  `eval.par_size pre`:
#   1. the lists the sealed run and the validation chain read ($S/frozen/confirm/sealed/lists/main/{T0,T2}.txt, $S/valdev/lists/{T0,T2}.txt) are checked against their pinned sha256, scan roots and id hashes (285 and 95 scenes);
#   2. the link farm $OUT/orig/<capture>/{scans,specs}/<scene> (symbolic links to the true scan and spec directories; all or nothing for both sets; inputs stay read-only);
#   3. gate G1 on every scan of both captures of both sets (760 scans) through `par_posereal.check_scan` unchanged: the generator reproduces the exported poses to 1e-9, kappa 0 equals the spec GT, frame counts,
#      per-frame files, O14 (a spec recipe with `rot` or `traj` fails the scan); a scene with a failing scan is listed and left out in both captures; when MORE THAN 5 % of the scenes of a set fail, that set is not run;
#   4. the run lists $OUT/lists/{S285,V95,D21}.run.txt and $OUT/lists/S285.c0.run.txt (the arrays read nothing else; a set that is not run gets no list).
# Exit 0 = every set that is not stopped runs (a set that fails G1 on more than 5 % of its scenes is NOT run, A6 item 6: it gets no run list, `pre/NOT_RUN.txt` names it and the status line says not_run=...; the tasks
# of its arrays then fail with exit 2 while the other arrays run); 2 = a pin or a list does not hold; 4 = the link farm failed (nothing linked); 5 = NO set is left to run (both fail G1 on more than 5 %).  A non-zero exit
# stops the afterok chain (--kill-on-invalid-dep).  Records: $OUT/pre/{pre_sz,farm_sz,g1_sz}.json (g1_sz.json is read by the aggregation).  Writes only under $OUT (default $S/par/sz).
#   env (export, then --export=ALL): CODE (scripts/bouchet/par_deploy.sh); optional OUT (default $S/par/sz); RECIPE_POLICY (default strict = A6 as declared; v1only is NOT in A6: it takes the scenes with a rot / traj
#        recipe out of scope before the 5 % rule and needs an amendment first)
#   submit: scripts/bouchet/par_sz_chain.sh submits it (first job of the chain; --after ID makes it wait afterany for that job)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:-$S/par/sz}
JID=${SLURM_JOB_ID:-}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
mkdir -p $OUT/lists $OUT/orig $OUT/pre $OUT/gates $OUT/out $OUT/work $OUT/logs
S0=$(date +%s)
python -u -m eval.par_size pre --out $OUT --s-root $S --p-root $P --recipe-policy "${RECIPE_POLICY:-strict}" < /dev/null
rc=$?
NR=$(tr '\n' ',' < $OUT/pre/NOT_RUN.txt 2>/dev/null)
echo "$(date -Is) par_sz job par_sz_pre/${JID} pre-flight rc=$rc ${NR:+not_run=$NR }wall $(( $(date +%s) - S0 ))s out $OUT (pre/pre_sz.json, pre/g1_sz.json, lists/*.run.txt)" >> $OUT/STATUS.md
exit $rc
