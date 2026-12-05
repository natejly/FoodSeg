#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --job-name=mfa_prep0
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/mf3d/arms/logs/%x-%j.out
# MF3D ARMS (track MAIN/mf3d-arms): the preparation job, CPU only, run BEFORE mfa_all.sh from the deployed code (env CODE = the output of mfa_deploy.sh):
#   1. $V/sealed_files.json = {"files": SEAL.json["files"]} (the 810 sealed hashes, read from the deployed copy of results/confirm/sealed/SEAL.json) and `python -m eval.frozen_config verify` of the WHOLE deployment against it
#      (output $V/verify.txt; a mismatch makes this job fail);
#   2. the DEV lists T0.txt / T2.txt (set name `easy`), dev_sids.txt, META.json and the dry checks lists_check.json (python -m eval.mfa_prep all): 51 DEV scenes in 22 categories, both captures present with their frame
#      counts, the state/done markers and recipe flags, GT object = split object, no scene of a TEST category in any list or in META, the scan directories exist; exit 1 when a check fails.
# Writes only under $S/mf3d/arms (lists/, meta/, dev_sids.txt, lists_check.json, sealed_files.json, verify.txt); it reads lists/all (79 lines each), the done markers and, for DEV scenes only, gt.json and the frame directories.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; V=$S/mf3d/arms
CODE=${CODE:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline
mkdir -p $V/lists $V/meta $V/logs
python -m eval.mfa_prep sealed --seal $CODE/results/confirm/sealed/SEAL.json --out $V/sealed_files.json
python -m eval.frozen_config verify $V/sealed_files.json | tee $V/verify.txt
python -m eval.mfa_prep all --split $CODE/results/voldial/easy_split_v2.tsv --objects $CODE/results/mf3d/easy_objects.tsv --all-t0 $S/mf3d/lists/all/T0.txt --all-t2 $S/mf3d/lists/all/T2.txt \
  --scan-root $S/mf3d --state-dir $S/mf3d/state/done --out-dir $V
echo "$(date -Is) mfa_prep0 ${SLURM_JOB_ID:-} done code $(cat $CODE/COMMIT 2>/dev/null)" >> $V/STATUS.log
