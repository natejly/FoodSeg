#!/bin/bash
#SBATCH --job-name=rlstage
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_rmlearn/logs/%x-%A_%a.out
# One stage of the run_meal-learned chain.   STAGE = check | table | select | freeze | score | safety | report      COND (select) = sam | gt
#   check  : leakage assertions (training pool: check_scenes; fresh set: heldout_check, provenance seed 3 / index >= 3000) -> exit 1 aborts every dependent job; writes lists/fresh.txt
#   table  : collect the stored run_meal results into tables (runs once: lock)          select: model selection etc. on the training pool, one condition
#   freeze : fit + freeze checkpoints (FROZEN.json, frozen.ok)                           score : each held-out set once (look log)
#   safety : single-item scans (MF3D / NV-3D) unchanged with the correction enabled      report: markdown tables
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RL=$P/resume_rmlearn; CODE=$RL/code; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
RUNS=${RUNS:-$S/rmlearn/runs}; O=${OUT_ROOT:-$RL/out}; COMMIT=$(head -1 $CODE/SNAPSHOT.txt | awk '{print $2}')
module load miniconda; source activate $P/envs/thesis
cd $CODE/pipeline; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline
mkdir -p $O
case "${STAGE:?}" in
  check)
    python -m synth_learn.check_scenes $S/synthlearn/main
    python -m synth_learn.heldout_check $S/rmlearn/fresh
    bash $CODE/scripts/bouchet/runmeal_learned_lists.sh fresh
    ;;
  table)
    mkdir $O/.table.lock || { echo "table already running / done"; exit 0; }
    python -m synth_learn.rm_pipeline table --runs $RUNS --out $O/tables ;;
  select)
    [ -d $O/tables/${COND:?} ] || { echo "no tables for $COND"; exit 0; }
    python -m synth_learn.rm_pipeline select --tables $O/tables --cond $COND --out $O/sel/sel_$COND ;;
  transfer)
    python -m synth_learn.rm_pipeline transfer --tables $O/tables --sel $O/sel --out $O/transfer ;;
  freeze)
    python -m synth_learn.rm_pipeline freeze --tables $O/tables --sel $O/sel --out $O/frozen --commit $COMMIT --conds ${CONDS:-sam,gt} ;;
  score)
    python -m synth_learn.rm_pipeline score --frozen $O/frozen --tables $O/tables --sets ${SETS:-fresh,v4test,v4novel} --out $O/score ;;
  safety)
    python -m synth_learn.rm_safety --ckpt $O/frozen/model_${PRIMARY:-sam}.pkl --out $O/safety ;;
  report)
    python -m synth_learn.rm_report --out $O ;;
esac
