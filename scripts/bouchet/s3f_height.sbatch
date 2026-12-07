#!/bin/bash
#SBATCH --job-name=s3f_height
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/s3dfit/synth_cl/logs/%x-%A_%a.out
# One task of the HEIGHT READ-OUT run of track MAIN/s3dfit (docs/S3D_FIT_METHODS.md 4.4, stage 1f; adapted from s3f_syn.sbatch): the scene (family, seed) on line (array index + 1) of $TASKS (the 70 scenes of block A,
# results/s3dfit/synth/cluster_tasks_A.tsv), computed with ONE core by the committed tool tools/s3dfit_height_run.py (its own _h_task, the function that its `run` command maps over the scenes: the fits R1, R1s, R3f, R2, R2s of
# the TRUE shape in the 17 cells, start t5, pose level 0, with the columns h_m, L_m, h_true_m, L_true_m).  Synthetic data only.  Env (set by the submission, --export=ALL): CODE (a tree deployed by s3f_syn_deploy.sh), TASKS.
# The part goes to $S/s3dfit/synth_cl/height/parts/<family>_<seed>.csv (written by the tool through a temporary file and a rename; an existing part without a lost-scene row is kept), the marker DONE (one line: rc, rows,
# lines, bytes, sha256 of the part, wall time) or FAILED to $S/s3dfit/synth_cl/height/markers/<family>_<seed>.{DONE,FAILED}.  A scene lost to an exception (the tool then writes one row with fit == "task") is a FAILED task
# (rc 9), never a DONE one.  Nothing here reads a value of a part: only the row count of the fit column, the line count, the byte count and a checksum.
#   sbatch --export=ALL --array=0-69 --job-name=s3f_height $CODE/scripts/bouchet/s3f_height.sbatch        (a resubmission of one task: its index; finished parts are kept)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; TASKS=${TASKS:?}; IDX=${SLURM_ARRAY_TASK_ID:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
# the environment $P/envs/thesis has no scikit-image (the bench's marching cubes needs it): $S/s3dfit/synth_cl/pylib holds scikit-image 0.25.2 and its missing dependencies (as for the sweep, s3f_syn.sbatch)
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=$CODE/pipeline:$S/s3dfit/synth_cl/pylib
read -r FAM SEED < <(sed -n "$((IDX + 1))p" "$TASKS")
if [ -z "${FAM:-}" ] || [ -z "${SEED:-}" ]; then echo "no line $((IDX + 1)) in $TASKS"; exit 2; fi
OUT=$S/s3dfit/synth_cl/height; MK=$OUT/markers
mkdir -p "$OUT/parts" "$MK"; rm -f "$MK/${FAM}_${SEED}.DONE" "$MK/${FAM}_${SEED}.FAILED"; cd $CODE/pipeline || exit 2
echo "$(date -Is) s3f_height start task $IDX = $FAM seed $SEED host $(hostname) job ${SLURM_JOB_ID}_${IDX} code $(cat $CODE/COMMIT) mem ${SLURM_MEM_PER_NODE:-?}M cpus ${SLURM_CPUS_ON_NODE:-?}"
python - <<'PY' || { echo "import check failed"; echo "rc=3 import check failed $(date -Is)" > "$MK/${FAM}_${SEED}.FAILED"; exit 3; }
import sys
import numpy, scipy, trimesh, pandas, skimage
from eval import s3dfit_synth, s3dfit_fit
from tools import s3dfit_height_run
import eval.s3deasy_fit, eval.splat_s3d.s3d_icp
print("imports ok: python", sys.version.split()[0], "numpy", numpy.__version__, "scipy", scipy.__version__, "trimesh", trimesh.__version__, "pandas", pandas.__version__, "skimage", skimage.__version__, flush=True)
PY
S0=$(date +%s)
python -u - "$FAM" "$SEED" "$OUT" <<'PY'
import sys
import time
from pathlib import Path

import pandas as pd

from tools import s3dfit_height_run as H

fam, seed, out = sys.argv[1], int(sys.argv[2]), Path(sys.argv[3])
assert (fam, seed) in set(H.h_scenes(block="A")), f"{fam} seed {seed} is not a scene of block A"
part = out / "parts" / f"{fam}_{seed}.csv"
if part.exists() and not (pd.read_csv(part, usecols=["fit"]).fit == "task").any():
    print(f"the part of {fam} seed {seed} exists and has no lost-scene row: kept", flush=True)
else:
    t0 = time.time()
    n, f, s = H._h_task((fam, seed, part))
    print(f"scene {f} seed {s}: {n} rows in {time.time() - t0:.0f} s", flush=True)
lost = int((pd.read_csv(part, usecols=["fit"]).fit == "task").sum())
print(f"rows with fit == task (a lost scene): {lost}", flush=True)
sys.exit(9 if lost else 0)
PY
RC=$?
PART=$OUT/parts/${FAM}_${SEED}.csv
WALL=$(( $(date +%s) - S0 ))
if [ $RC -eq 0 ] && [ -s "$PART" ]; then
  LINES=$(wc -l < "$PART"); BYTES=$(stat -c %s "$PART"); SHA=$(sha256sum "$PART" | cut -d' ' -f1)
  if [ "$LINES" -lt 50 ]; then RC=9; echo "scene lost: the part has only $LINES lines"; fi
else
  [ $RC -eq 0 ] && RC=8
fi
if [ $RC -eq 0 ]; then
  echo "rc=0 rows=$((LINES - 1)) lines=$LINES bytes=$BYTES sha256=$SHA wall_s=$WALL end=$(date -Is) host=$(hostname)" > "$MK/${FAM}_${SEED}.DONE.tmp" && mv "$MK/${FAM}_${SEED}.DONE.tmp" "$MK/${FAM}_${SEED}.DONE"
else
  echo "rc=$RC wall_s=$WALL end=$(date -Is) host=$(hostname)" > "$MK/${FAM}_${SEED}.FAILED"
fi
echo "$(date -Is) s3f_height end $FAM seed $SEED job ${SLURM_JOB_ID}_${IDX} rc=$RC wall ${WALL}s" | tee -a $S/s3dfit/synth_cl/STATUS.log
exit $RC
