#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:40:00
#SBATCH --job-name=rsub_derive
#SBATCH --nice=2000
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/logs/%x-%j.out
# Track MAIN/realsub: the frame-subsampling measurement set (docs/REAL_SUBSAMPLE.md) derived ON THE CLUSTER from the scans that are already there, so that the 1.4 GB of derived folders need not cross the
# 0.75 MB/s link.  The same module and the same rule as on this machine (pipeline/eval/realsession_subsample.py); the manifest (sha256 and size of every file) is written next to the folders so that
# the local copy of the same set can be compared byte for byte (scripts/real_session/subsample_measure.sh does that before the chain is allowed to start).  CPU only, no GPU, no network.
#   env: CODE (deployed code dir)  OUT (folder of derived scan folders, $SESSION/scans)  SCANS (space-separated source scan folders)  NS (e.g. 48,96,128)  PHASES (e.g. 3)  MANIFEST (output file)  INDEX (output file)
#        COPY_ALL (optional, space-separated scan folders copied whole into OUT AFTER the manifest: the all-frame scans of the measurement, so that the chain's reference run reads a private copy)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; OUT=${OUT:?}; SCANS=${SCANS:?}; NS=${NS:?}; PHASES=${PHASES:-3}; MANIFEST=${MANIFEST:?}; INDEX=${INDEX:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
S0=$(date +%s)
mkdir -p "$OUT"
# shellcheck disable=SC2086
python -u -m eval.realsession_subsample variants --scans $SCANS --ns "$NS" --phases "$PHASES" --out "$OUT" --index "$INDEX"
python -u -m eval.realsession_subsample manifest --dir "$OUT" --out "$MANIFEST"
for d in ${COPY_ALL:-}; do cp -r "$d" "$OUT/"; done
echo "rsub_derive done in $(( $(date +%s) - S0 )) s: $(wc -l < "$MANIFEST") files in the manifest, $(du -sm "$OUT" | cut -f1) MB under $OUT"
