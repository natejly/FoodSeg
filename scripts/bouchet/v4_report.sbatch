#!/bin/bash
#SBATCH --job-name=v4_report
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_v4/logs/%x-%j.out
# Tables for the v4 single look; written to $ROOT/tables/*.md.  Then removes leftover scans dirs and archives the per-scene JSONs under the project dir.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_v4; REPO=$ROOT/code; O=$HOME/scratch_cpsc4900/cpsc4900_njl36/resume_v4_out; T=$ROOT/tables
module load miniconda; source activate $P/envs/thesis
cd $REPO/pipeline; export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONPATH=$REPO:$REPO/pipeline; mkdir -p $T
python -m eval.partition_report synth $O/gt v4 > $T/partition_report.md 2>&1
python -m eval.merge_report $O/gt v4 R2,R2n,R2m > $T/merge_report_gt.md 2>&1
python -m eval.merge_report $O/sam v4 R2sam,R2msam > $T/merge_report_sam.md 2>&1
for k in gt sam; do
  if [ $k = gt ]; then V=R2,R2n,R2m; R=R2; else V=R2sam,R2msam; R=R2sam; fi
  python -m eval.plated_report $O/$k v4 --variants $V --ref $R --subsets > $T/plated_$k.md 2>&1
  python -m eval.plated_report $O/$k v4 --variants $V --ref $R --subsets --unmatched100 > $T/plated_${k}_u100.md 2>&1
done
rm -rf $O/gt/scans $O/sam/scans
tar czf $ROOT/v4_results.tgz -C $O gt sam
ls $O/gt/R2 | wc -l > $T/counts.txt; ls $O/gt/R2n $O/gt/R2m $O/sam/R2sam $O/sam/R2msam | grep -c json >> $T/counts.txt
