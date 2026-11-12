#!/bin/bash
#SBATCH --job-name=v5strV
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthv5/logs/%x-%A_%a.out
# Full-pipeline volume run (eval.mf3d_e2e_run mode A, oracle names, GT masks, --volume auto) on one stress scan root, own snapshot ($PROJ/resume_synthv5/code).
# Same as resume_noise/noise_vol.sbatch.   SC = scan root, OUT = out/<OUT>, RKW = pose-refine kwargs JSON (empty = built-in default),
# KEYSFILE (comma list, empty = all), NSHARDS = array size; shrink: --export=ALL,FOODSCAN_GRAVITY_GATE_MODE=shrink
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_synthv5; CODEROOT=$ROOT/code; CODE=$CODEROOT/pipeline
SCR=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/stress
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$CODEROOT:$CODE
O=$ROOT/stress_out/${OUT:?}
R=(); [ -n "${RKW:-}" ] && R=(--pose-refine --pose-refine-kw "$RKW")
K=(); [ -n "${KEYSFILE:-}" ] && K=(--keys "$(cat $KEYSFILE)")
echo "scans ${SC:?} out $O rkw ${RKW:-} gate ${FOODSCAN_GRAVITY_GATE_MODE:-hard}"
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto "${R[@]}" "${K[@]}" --view-root $SCR/views/${OUT//\//_} --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
