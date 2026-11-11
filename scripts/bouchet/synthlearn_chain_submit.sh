#!/bin/bash
# Submit the ENTIRE remaining learned-estimator chain as dependent Slurm jobs (survives session drops).  Run on the cluster:  bash $R/code_model/synthlearn_chain_submit.sh [--test-only]
# All outputs under $R/final_run/.  Held-out sets are touched only by stage 5 (frozen model, one look each, marker files).
#   1  slc1 x2   final extraction + merge + leakage check (afterany generation arrays | deadline --begin=now+DEADLINE_MIN; mkdir lock => runs once)
#   2  slf       selection / tab / learning curve / kNN floor / calibration (NOFREEZE)                       afterok:1
#   3  slt cnn   CNN stage, primary spec only (GPU)                                                           afterok:2
#   3b slfz      CNN decision rule + FREEZE ONE model                                                         afterok:2 and afterany:3
#   5  slsa      score test_v4 / test_v3test / test_v4novel (+ no-class) and single_mf3d / single_nv3d      afterok:3b
#   4a sllow     low-elevation re-render of the finished train blocks (resume)                               afterany: generation arrays, old low array
#   4b sllx      low-elevation features (feats/low_train)                                                     afterany:4a
#   4c sllc      low-elevation comparison, train pool only                                                    afterany:4b and afterok:2
#   6  slrp      RESULTS_TABLES.md                                                                            afterany:5,4c
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=$R/final_run; C=$R/code_model
GEN_IDS="${GEN_IDS:-32966852 32966853 32966854 32967194 32965968}"; OLD_LOW=${OLD_LOW:-32968521}; DEADLINE_MIN=${DEADLINE_MIN:-100}
TO=""; [ "${1:-}" = "--test-only" ] && TO="--test-only"
export TRAIN="$R/feats/train $R/feats/gen_train" VAL="$R/feats/val $R/feats/gen_val" OUT=$FR FR
mkdir -p $FR $R/logs
cd $C
live=""; for j in $GEN_IDS; do [ -n "$(squeue -h -j $j 2>/dev/null)" ] && live="$live:$j"; done
lowlive="$live"; for j in $OLD_LOW; do [ -n "$(squeue -h -j $j 2>/dev/null)" ] && lowlive="$lowlive:$j"; done   # the old low-render array must not overlap the resume
GENDEP=""; [ -n "$live" ] && [ -z "$TO" ] && GENDEP="--dependency=afterany$live"
LOWDEP=""; [ -n "$lowlive" ] && [ -z "$TO" ] && LOWDEP="--dependency=afterany$lowlive"
[ -n "$live" ] && echo "live generation / low jobs to wait for:$live" || echo "no live generation jobs: stage 1 starts immediately"
KD="--kill-on-invalid-dep=yes"
dep() { [ -n "$TO" ] || echo "--dependency=$1"; }
sb() { sbatch --parsable $TO $KD "$@" | cut -d';' -f1; }
if [ -n "$TO" ]; then echo "(test-only: validating each submission; dependencies on not-yet-existing jobs are replaced by none)"; fi
A1=$(sb ${GENDEP} synthlearn_chain_extract.sbatch)
A2=$(sb --begin=now+${DEADLINE_MIN}minutes synthlearn_chain_extract.sbatch)
echo "stage1 A1(afterany gen)=$A1 A2(deadline +${DEADLINE_MIN}min)=$A2"
S2=$(sb $(dep "afterok:$A1?afterok:$A2") --export=ALL,NOFREEZE=1 synthlearn_final.sbatch)
S3=$(sb $(dep "afterok:$S2") --partition=gpu_rtx6000,gpu_b200 --gres=gpu:1 --time=03:00:00 --export=ALL,STAGES=cnn synthlearn_train.sbatch)
S4=$(sb $(dep "afterok:$S2,afterany:$S3")  synthlearn_freeze.sbatch)
S5=$(sb $(dep "afterok:$S4")  synthlearn_score_all.sbatch)
L1=$(sb ${LOWDEP} --partition=gpu --gpus=1 --array=0-5 $R/scripts/synthlearn_lowelev.sbatch)
L2=$(sb $(dep "afterany:$L1")  --array=0-5 synthlearn_low_extract.sbatch)
L3=$(sb $(dep "afterany:$L2,afterok:$S2")  synthlearn_low_analysis.sbatch)
S6=$(sb $(dep "afterany:$S5:$L3")  synthlearn_report.sbatch)
echo "CHAIN: stage1=$A1/$A2 final=$S2 cnn=$S3 freeze=$S4 score=$S5 | low_render=$L1 low_extract=$L2 low_analysis=$L3 | report=$S6" | { [ -n "$TO" ] && cat || tee $FR/CHAIN_JOBS.txt; }
