#!/bin/bash
#SBATCH --job-name=part_reg
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_partition/logs/%x-%A_%a.out
# Single-item regression for --partition: the final no-flag run_meal on the single-item sets, with --partition columns (PC) or nearest (PN); PN must be bit-identical to PC.
#   SET = mf3d (MF3D, KEYS = the 63 held-out keys) | nvc (NV-3D clean, 99) | nvd (NV-3D drifted, 99)     CFG = PC | PN     NSHARDS = array size     KEYS = comma list (empty = all)
# Out: out/reg/$SET/$CFG/A/orbit/<key>.json (eval.mf3d_e2e_run).  Compare with: python -m eval.partition_report reg out/reg/$SET/PC out/reg/$SET/PN
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_partition; CODEDIR=$ROOT/code/pipeline
module load miniconda; source activate $PROJ/envs/thesis
cd $CODEDIR; export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$ROOT/code:$CODEDIR
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARDS:-1}
case ${SET:?} in
  mf3d) SC=$PROJ/data/metafood3d/e2e_scans;;
  nvc)  SC=$PROJ/data/nv3d_e2e/scans;;
  nvd)  SC=$PROJ/data/nv3d_e2e/scans_dd;;
esac
case ${CFG:?} in PC) PART=columns;; PN) PART=nearest;; esac
O=$ROOT/out/reg/$SET/$CFG
K=(); [ -n "${KEYS:-}" ] && K=(--keys "$KEYS")
python -u -m eval.mf3d_e2e_run $SC $O A --variants orbit --volume auto --partition $PART "${K[@]}" --view-root $ROOT/out/reg/$SET/views_$CFG --shard $T --nshards $N
