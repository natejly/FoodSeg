#!/bin/bash
#SBATCH --job-name=fl_dst
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --array=0-3
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_diag/floor/logs/%x-%A_%a.out
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$PROJ/resume_diag
module load miniconda; source activate $PROJ/envs/thesis
cd $R/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$PROJ/data/metafood3d/preview/pylib:$R:$R/pipeline
case ${SLURM_ARRAY_TASK_ID} in
  0) N=mf3d;  D=$PROJ/data/metafood3d/e2e_scans/orbit;;
  1) N=nv3d;  D=$PROJ/data/nv3d_e2e/scans/orbit;;
  2) N=synth_v3; D=$PROJ/data/sam3d_synth_v3/scans;;
  3) N=synth_v4; D=$PROJ/data/gate_synth_v4_off/scans;;
esac
LIST=$(ls -d $D/* | awk -v n=$(ls -d $D/* | wc -l) 'BEGIN{step=int(n/24); if(step<1)step=1} (NR-1)%step==0' | head -24)
python -u -m eval.errbudget_floor_depthstats $R/floor/depthstats_$N.json $LIST --stride 4
