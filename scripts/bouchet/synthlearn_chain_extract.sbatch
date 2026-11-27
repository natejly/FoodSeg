#!/bin/bash
#SBATCH --job-name=slc1
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=32
#SBATCH --mem=120G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# CHAIN STAGE 1: final extraction sweep of all finished generated scenes + merge gen_train / gen_val + leakage check + count-only logs.
# Submitted twice (afterany generation arrays, and --begin=now+100min as a deadline); a mkdir lock makes sure only ONE runs the work, the other waits for the
# marker and exits with the winner's status (downstream uses afterok:A?afterok:B).  Proceeds with whatever has finished (warns below 400 scenes).
# Aborts (exit 1, .failed_s1) on ANY asset-pool violation among the extracted scenes.  Never touches held-out scenes; held-out feature dirs are only COUNTED (rows).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=${FR:-$R/final_run}; REPO=$R/repo_fs
M=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/synthlearn/main
mkdir -p $FR $R/logs
if ! mkdir $FR/.lock_s1 2>/dev/null; then
  echo "stage 1 lock held by another job; waiting for its marker"
  for i in $(seq 1 720); do [ -f $FR/.done_s1 ] && exit 0; [ -f $FR/.failed_s1 ] && exit 1; sleep 30; done; exit 1
fi
trap '[ -f $FR/.done_s1 ] || touch $FR/.failed_s1' EXIT
module load miniconda; source activate $P/envs/thesis
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
N0=$(find $M/train/scans $M/val/scans -maxdepth 2 -name gt.json -not -path '*.tmp*' 2>/dev/null | wc -l)
echo "$(date) finished generated scenes at stage-1 start: $N0 (>=400 required for the 'use what exists' fallback; proceeding regardless, logged)"
for w in 0 1 2 3 4 5 6 7; do
  ( for it in $(seq 1 40); do
      out=$(MAXN=10 SLURM_ARRAY_TASK_ID=$((900 + w)) SLURM_ARRAY_JOB_ID=$SLURM_JOB_ID bash $R/scripts/synthlearn_gen_extract.sbatch 2>&1)
      echo "$out" | grep -E "^(train|val):" >> $FR/stage1_worker$w.log
      echo "$out" | grep -q "train: nothing to do" && echo "$out" | grep -q "val: nothing to do" && break
    done ) &
done
wait
for i in $(seq 1 80); do   # claims of other sweepers still extracting
  n=$(ls $R/feats/gen_train/.claim $R/feats/gen_val/.claim 2>/dev/null | grep -c '^s'); [ "$n" -eq 0 ] && break; echo "waiting for $n foreign claims"; sleep 30; done
cd $REPO/pipeline; export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
for f in train val; do python -m eval.synthlearn_extract --merge $R/feats/gen_$f || exit 1; done
cd $R/code_model/pipeline; export PYTHONPATH=.
python - $R/feats $M $FR <<'PY' | tee $FR/stage1_counts.txt
import glob, json, sys, os
import pandas as pd
from synth_learn.assets import TRAIN_ASSETS, VAL_ASSETS
feats, M, FR = sys.argv[1:]
viol = 0
for fold, pool in (("train", TRAIN_ASSETS), ("val", VAL_ASSETS)):
    d = f"{feats}/gen_{fold}"
    sids = sorted(os.path.basename(p)[:-4] for p in glob.glob(d + "/s*.csv"))
    nb = 0
    for s in sids:
        for it in json.load(open(f"{M}/{fold}/scans/{s}/gt.json"))["items"]:
            a = it.get("asset_id")
            if a is not None and a not in pool:
                nb += 1; print("VIOLATION", fold, s, a)
    viol += nb
    df = pd.read_csv(d + "/features.csv")
    ex = d + "/excluded.txt"
    print(f"gen_{fold}: scenes {df.scene_id.nunique()} rows {len(df)} harness_ok {int(df.harness_ok.sum())} violations {nb} excluded_scenes {len(open(ex).read().split()) if os.path.exists(ex) else 0}")
for n in ("train", "val", "test_v4", "test_v3test", "test_v4novel", "single_mf3d", "single_nv3d"):       # COUNT ONLY (rows), no metrics
    df = pd.read_csv(f"{feats}/{n}/features.csv", usecols=["scene_id", "harness_ok"])
    print(f"COUNT {n}: scenes {df.scene_id.nunique()} rows {len(df)} harness_ok {int(df.harness_ok.sum())}")
print("TOTAL_VIOLATIONS", viol)
sys.exit(1 if viol else 0)
PY
[ ${PIPESTATUS[0]} -eq 0 ] || { echo "ABORT: leakage violations"; exit 1; }
touch $FR/.done_s1; echo "$(date) stage 1 done"
