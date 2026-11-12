#!/bin/bash
# Learned correction (synth_learn.apply, frozen checkpoints resume_rmlearn/out/frozen) on the v5 held-out run_meal results.  Plain bash, login node (cheap).
#   applicability test: the default results of THIS snapshot (default_gt) -> must be refused (pipeline_version mismatch, exit 2); saved to report/learned_applicability.txt
#   applicable runs:    results of the snapshot the checkpoints were trained on (rml_default_{gt,sam}) -> heldout_runs/learned_{gt,sam}/v5h/<scene>.json
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthv5; O=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthv5/heldout_runs; CK=$P/resume_rmlearn/out/frozen
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
cd $R/code/pipeline; export PYTHONPATH=$PWD OMP_NUM_THREADS=2
f=$(ls $O/default_gt/gt/v5h/*.json | head -1)
{ echo "# applicability on the v5 snapshot (HEAD foodscan + volume.py gate_mode): $f"; python -m synth_learn.apply --ckpt $CK/model_gt.pkl $f --out /tmp/learned_refused_$$.json; echo "exit code $?"; } > $R/report/learned_applicability.txt 2>&1
rm -f /tmp/learned_refused_$$.json
for c in gt sam; do
  mkdir -p $O/learned_$c/v5h
  for f in $O/rml_default_$c/$c/v5h/*.json; do
    s=$(basename $f); [ -e $O/learned_$c/v5h/$s ] && continue
    python -m synth_learn.apply --ckpt $CK/model_$c.pkl $f --out $O/learned_$c/v5h/$s >> $R/report/learned_apply_$c.log 2>&1 || echo "FAIL $s" >> $R/report/learned_apply_$c.log
  done
done
