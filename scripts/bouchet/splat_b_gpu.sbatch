#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=gpu_h100
#SBATCH --gres=gpu:1
#SBATCH --nice=300
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/splat/logs/%x-%j.out
# splatfuse stage B GPU job: (1) splat renders (gsplat env): arm S24 scan dirs (24 original viewpoints, native resolution) and the 13 novel views; (2) SAM 3 (thesis env): the baseline-format dump on the S24
# renders (eval.samlift_dump, unchanged) and the novel-view lift for N13 and N3 (eval.splat_b_novel lift).  env: CODE, LIST (set<TAB>scan dir), optional SPL (production splat dir), OUTB.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; LIST=${LIST:?}; SPL=${SPL:-$S/splat/prod}; B=${OUTB:-$S/splat/b}; REF=$S/splat/refit; LIFT=$S/sp2/out/P0/B/segbench
mkdir -p $B
S0=$(date +%s)
(
  module load miniconda >/dev/null 2>&1; . $(conda info --base)/etc/profile.d/conda.sh; conda activate $S/gsr/envs/gs310
  export OMP_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline:$S/splat/pylibs TORCH_HOME=$S/splat/torch_home
  cd $CODE/pipeline; nvidia-smi -L | head -1
  python -u -m eval.splat_b_novel s24 --splats $SPL --lift-root $LIFT --list $LIST --refit-dir $REF --renders $B/renders
  python -u -m eval.splat_b_novel render --splats $SPL --lift-root $LIFT --list $LIST --refit-dir $REF --renders $B/renders --views n13
) || echo "phase 1 rc=$?"
awk -F'\t' -v B=$B '{n=split($2,a,"/"); print $1 "\t" B "/renders/s24/" a[n]}' $LIST > $B/s24list.txt
(
  module load miniconda CUDA/12.8.0 >/dev/null 2>&1; source activate $P/envs/thesis
  export HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 SAM3_LORA_COMMIT=$(cat $CODE/COMMIT)
  export SAM3_WEIGHTS_SHA256=9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e OMP_NUM_THREADS=2
  export PYTHONPATH=$CODE:$CODE/pipeline
  cd $CODE/pipeline
  python -u -m eval.samlift_dump --list $B/s24list.txt --out $B/dump_s24
  python -u -m eval.splat_b_novel lift --lift-root $LIFT --list $LIST --renders $B/renders --out $B/segs_n13
  python -u -m eval.splat_b_novel lift --lift-root $LIFT --list $LIST --renders $B/renders --use-views top,o45_0,o45_180 --out $B/segs_n3
) || echo "phase 2 rc=$?"
echo "$(date -Is) splat B gpu job ${SLURM_JOB_ID:-} wall $(( $(date +%s) - S0 ))s list=$LIST" >> $S/splat/STATUS_jobs.log
