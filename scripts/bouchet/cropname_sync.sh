#!/bin/bash
# Local helper: push the crop bundle and code for the crop-naming study to the cluster (docs/CROP_NAMING.md).
#   scripts/bouchet/cropname_sync.sh BUNDLE_DIR      (BUNDLE_DIR = ~/cropname_data/bundle, built by eval.cropname_crops / cropname_vocab)
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
HERE=$(cd "$(dirname "$0")/../.." && pwd)
rsync -a -e "$SSH" "$1"/ bouchet:$S/cropname/bundle/
$SSH bouchet "mkdir -p $P/cropname/code/eval $P/cropname/code/scripts/bouchet $P/cropname/logs"
rsync -a -e "$SSH" $HERE/pipeline/eval/cropname_arms.py $HERE/pipeline/eval/cropname_run.py bouchet:$P/cropname/code/eval/
rsync -a -e "$SSH" $HERE/scripts/bouchet/cropname_gpu.sbatch bouchet:$P/cropname/code/scripts/bouchet/
$SSH bouchet "touch $P/cropname/code/eval/__init__.py"
