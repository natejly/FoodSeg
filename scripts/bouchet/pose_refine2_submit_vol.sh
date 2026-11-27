#!/bin/bash
# usage: submit_vol.sh CFG KEYSFILE SCANS_ROOT "EXTRA"   (runs on the cluster login node)
cd ~/project_cpsc4900/cpsc4900_njl36/resume_pose2
P=~/project_cpsc4900/cpsc4900_njl36
CFG=$1 KEYS=$(cat $P/$2) SC=$P/$3 EXTRA="$4" NSHARDS=${NSHARDS:-8} sbatch --array=0-$((${NSHARDS:-8}-1)) --job-name=prf2_vol pose_refine2_vol.sbatch
