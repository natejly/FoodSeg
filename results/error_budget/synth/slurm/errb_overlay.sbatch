#!/bin/bash
#SBATCH --job-name=errb_ov
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A.out
# overlay PNGs of worst items (default roots); figs in $P/resume_diag/synth/figs
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; REPO=$P/resume_diag; OUT=$REPO/synth/figs
export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve OMP_NUM_THREADS=2
cd $REPO/pipeline
PY=$P/envs/thesis/bin/python
$PY -m eval.errbudget_synth_overlay $P/data/sam3d_synth_v3_C_off $P/data/synth/nvpilot_v3 $OUT s000273:1 s000270:1 s000255:1 s000265:2 s000253:1 s000287:2
$PY -m eval.errbudget_synth_overlay $P/data/gate_synth_v4_off $P/data/synth/nvpilot_v4_test/test/scans $OUT s001012:5 s001011:1 s001037:2 s001033:3 s001028:8
