#!/bin/bash
#SBATCH --job-name=nd_dump
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/%x-%A.out
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; G=$P/resume_gate; SC=$P/data/nv3d_e2e/${SCANSET:-scans_dd}/orbit; O=$G/dump/${TAG:?}
module load miniconda; source activate $P/envs/thesis
cd $G/pipeline; export PYTHONPATH=$G/pipeline; mkdir -p $O
for k in $KEYS; do
  for r in 1 2 3; do
    OMP_NUM_THREADS=${THR:-4} MKL_NUM_THREADS=${THR:-4} OPENBLAS_NUM_THREADS=${THR:-4} python -u -m eval.nondet_dump $SC/$k $O/$k.r$r.npz > $O/$k.r$r.log 2>&1
  done
  echo == $k; python -m eval.nondet_dump --diff $O/$k.r1.npz $O/$k.r2.npz; echo -- r1 vs r3; python -m eval.nondet_dump --diff $O/$k.r1.npz $O/$k.r3.npz
done
