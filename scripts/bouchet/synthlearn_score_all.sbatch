#!/bin/bash
#SBATCH --job-name=slsa
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synthlearn/logs/%x-%j.out
# CHAIN STAGE 5: the ONLY held-out looks, all from the frozen model: test_v4, test_v3test, test_v4novel (primary + no-class ablation + geometric baselines, full tables),
# then single_mf3d, single_nv3d (ungated, contact-gated, flag-keep 0.7 rows in one look).  Each set has a marker; a re-run refuses (logged) unless FORCE=1 (a further counted look).
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; R=$P/resume_synthlearn; FR=${FR:-$R/final_run}; FZ=$FR/frozen; HO=$FR/heldout
[ -f $FZ/frozen.ok ] || { echo "no frozen.ok"; exit 2; }
module load miniconda; source activate $P/envs/thesis
cd $R/code_model/pipeline; export PYTHONPATH=. OMP_NUM_THREADS=8
mkdir -p $HO
python -u -m eval.synthlearn_train score-final --frozen $FZ --out $HO ${FORCE:+--force} --sets v4=$R/feats/test_v4 v3test=$R/feats/test_v3test v4novel=$R/feats/test_v4novel
for s in single_mf3d single_nv3d; do
  if python -m eval.synthlearn_train look --frozen $FZ --name $s --dir $R/feats/$s --out $HO ${FORCE:+--force}; then
    python -u -m eval.synthlearn_single_score --feats $R/feats/$s --ckpt $FZ/model.pkl --confirm-look --gate-contact --flag-keep 0.7 --B 10000 --out $HO/$s.json
  fi
done
echo "$(date) scoring done"
