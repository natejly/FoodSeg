#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --nice=2000
#SBATCH --job-name=par_sz_pre
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/par/sz/logs/%x-%j.out
# Posereal size supplement, pre-flight (docs/POSE_REALISTIC.md amendments A6 items 2, 5 and 6 and A7 item 2): ONE task, no GPU (plan: about 0.3 task-hours, --time 01:00:00).  `eval.par_size pre`:
#   1. the lists the sealed run and the validation chain read ($S/frozen/confirm/sealed/lists/main/{T0,T2}.txt, $S/valdev/lists/{T0,T2}.txt) are checked against their pinned sha256, scan roots and id hashes (285 and 95 scenes);
#   2. the link farm $OUT/orig/<capture>/{scans,specs}/<scene> (symbolic links to the true scan and spec directories; all or nothing for both sets; inputs stay read-only);
#   3. gate G1 on every scan of both captures of both sets (760 scans) through `par_posereal.check_scan` unchanged: the generator reproduces the exported poses to 1e-9, kappa 0 equals the spec GT, frame counts,
#      per-frame files, O14 (a spec recipe with `rot` or `traj` fails the scan); every failure is recorded with its LEG (stock, kappa0, frames, recipe, files, inputs) per scene in pre/g1_sz.json and pre/scenes_sz.tsv;
#   4. A7: RF only on the recipe-v1 scenes that pass every leg; G and C0 on every scene whose numeric legs pass, v1 and v2 alike; the 5 % rule per set, condition and recipe stratum (a stratum with more than 5 %
#      failing scenes is not run under that condition, the other stratum still is); the fallback criteria for G on the v2 stratum when its stock-regeneration leg fails as a whole;
#   5. the run lists $OUT/lists/{S285,V95}.{RF,G}.run.txt, $OUT/lists/S285.C0.run.txt (the 16 pinned scenes), $OUT/lists/D21.run.txt, and $OUT/lists/{S285,V95}.G.fallback.txt in the fallback regime (the arrays read nothing
#      else; a condition or stratum that is not run gets no scene on its list).
# Exit 0 = every stratum that is not stopped runs (a stratum that fails the 5 % rule is NOT run under that condition: `pre/NOT_RUN.txt` names it and the status line says not_run=...; the tasks of an array whose
# list does not exist fail with exit 2 while the other arrays run); 2 = a pin or a list does not hold; 4 = the link farm failed (nothing linked); 5 = no RF or G list is left to run at all.  A non-zero exit stops the
# afterok chain (--kill-on-invalid-dep).  Records: $OUT/pre/{pre_sz,farm_sz,g1_sz}.json (g1_sz.json is read by the aggregation) and pre/scenes_sz.tsv.  Writes only under $OUT (default $S/par/sz).
#   env (export, then --export=ALL): CODE (scripts/bouchet/par_deploy.sh); optional OUT (default $S/par/sz)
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
python -u -m eval.par_size pre --out $OUT --s-root $S --p-root $P < /dev/null
rc=$?
NR=$(tr '\n' ',' < $OUT/pre/NOT_RUN.txt 2>/dev/null)
echo "$(date -Is) par_sz job par_sz_pre/${JID} pre-flight rc=$rc ${NR:+not_run=$NR }wall $(( $(date +%s) - S0 ))s out $OUT (pre/pre_sz.json, pre/g1_sz.json, pre/scenes_sz.tsv, lists/*.run.txt)" >> $OUT/STATUS.md
exit $rc
