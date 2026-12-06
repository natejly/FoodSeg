#!/bin/bash
#SBATCH --job-name=s3f_syn
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=08:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/synth_cl/logs/%x-%A_%a.out
# One task of the synthetic sweep of track MAIN/s3dfit (docs/S3D_FIT_METHODS.md 3.8): the scene (family, seed) on line (array index + 1) of $TASKS, computed by the committed code with ONE core into its OWN folder
# $S/s3dfit/synth_cl/$BLOCK/<family>_<seed>/ (the sweep writes parts/<family>_<seed>.csv and, at its end, rows_$BLOCK.csv there).  Env (set by s3f_syn_submit.sh, --export=ALL): CODE (a tree deployed by s3f_syn_deploy.sh),
# BLOCK (A or B), TASKS (the tsv of tools.s3dfit_synth_tasks).  The task writes the marker DONE (one line: rc, lines, bytes, sha256 of the part, wall time) in its folder when the part is complete, FAILED otherwise: a scene lost to an
# exception (the sweep then writes a part of one row) is a FAILED task (rc 9), never a DONE one.  Nothing here reads a value of a part: only line count, byte count and a checksum.
#   sbatch --export=ALL --array=0-69 --job-name=s3f_syn_A $CODE/scripts/bouchet/s3f_syn.sbatch
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; BLOCK=${BLOCK:?}; TASKS=${TASKS:?}; IDX=${SLURM_ARRAY_TASK_ID:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
# the environment $P/envs/thesis has no scikit-image (the sweep's marching cubes needs it; 1st attempt 2026-12-06 16:40 CST failed at once on the import): scikit-image 0.25.2 (the version of this machine) and its
# missing dependencies lazy_loader, imageio, tifffile were unpacked from their wheels into $S/s3dfit/synth_cl/pylib (nothing else is in it: no package of the environment is shadowed)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/pipeline:$S/s3dfit/synth_cl/pylib
read -r FAM SEED < <(sed -n "$((IDX + 1))p" "$TASKS")
if [ -z "${FAM:-}" ] || [ -z "${SEED:-}" ]; then echo "no line $((IDX + 1)) in $TASKS"; exit 2; fi
OUT=$S/s3dfit/synth_cl/$BLOCK/${FAM}_${SEED}
rm -rf "$OUT"; mkdir -p "$OUT"; cd $CODE/pipeline || exit 2
echo "$(date -Is) s3f_syn start block $BLOCK task $IDX = $FAM seed $SEED host $(hostname) job ${SLURM_JOB_ID}_${IDX} code $(cat $CODE/COMMIT) mem ${SLURM_MEM_PER_NODE:-?}M cpus ${SLURM_CPUS_ON_NODE:-?}"
python - <<'PY' || { echo "import check failed"; echo "rc=3 import check failed $(date -Is)" > "$OUT/FAILED"; exit 3; }
import sys
import numpy, scipy, trimesh, pandas, skimage
from eval import s3dfit_synth, s3dfit_fit
import eval.s3deasy_fit, eval.splat_s3d.s3d_icp
print("imports ok: python", sys.version.split()[0], "numpy", numpy.__version__, "scipy", scipy.__version__, "trimesh", trimesh.__version__, "pandas", pandas.__version__, "skimage", skimage.__version__, flush=True)
PY
S0=$(date +%s)
python -u -m eval.s3dfit_synth sweep --block "$BLOCK" --only "$FAM" --seeds "$SEED" --workers 1 --out "$OUT"
RC=$?
PART=$OUT/parts/${FAM}_${SEED}.csv
WALL=$(( $(date +%s) - S0 ))
if [ $RC -eq 0 ] && [ -s "$PART" ]; then
  LINES=$(wc -l < "$PART"); BYTES=$(stat -c %s "$PART"); SHA=$(sha256sum "$PART" | cut -d' ' -f1)
  if [ "$LINES" -lt 100 ]; then RC=9; echo "scene lost: the part has only $LINES lines"; fi
else
  [ $RC -eq 0 ] && RC=8
fi
if [ $RC -eq 0 ]; then
  echo "rc=0 lines=$LINES bytes=$BYTES sha256=$SHA wall_s=$WALL end=$(date -Is) host=$(hostname)" > "$OUT/DONE.tmp" && mv "$OUT/DONE.tmp" "$OUT/DONE"
else
  echo "rc=$RC wall_s=$WALL end=$(date -Is) host=$(hostname)" > "$OUT/FAILED"
fi
echo "$(date -Is) s3f_syn end block $BLOCK $FAM seed $SEED job ${SLURM_JOB_ID}_${IDX} rc=$RC wall ${WALL}s" | tee -a $S/s3dfit/synth_cl/STATUS.log
exit $RC
