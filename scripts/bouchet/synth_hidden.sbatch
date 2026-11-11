#!/bin/bash
#SBATCH --job-name=sh_hid
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_synth/logs/%x-%A_%a.out
# run_meal --amodal-fill on single-item sets, own copy resume_synth (never sync.sh).  SET = mf3d | nv ; TAG = on | off ; MODE = single | repro
#   for t in off on; do sbatch --array=0-3 --export=ALL,SET=mf3d,TAG=$t,NSHARDS=4 scripts/bouchet/synth_hidden.sbatch; done
#   sbatch --export=ALL,MODE=repro scripts/bouchet/synth_hidden.sbatch
set -euo pipefail
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/resume_synth; CODE=$ROOT/pipeline; CK=$PROJ/data/amodal_v3/run3b/model.pt
module load miniconda; source activate $PROJ/envs/thesis
cd $CODE; export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONPATH=$ROOT:$CODE
if [ "${MODE:-single}" = repro ]; then
  python -u -m eval.synth_hidden_repro $CK $ROOT/amodal_v4/B2_test $PROJ/data/synth/nvpilot_v4_test/test $ROOT/amodal_v4/heldout_v4_test.md.rows_test.json $ROOT/amodal_v4/repro_v4.json
  exit 0
fi
case ${SET:?} in
  mf3d) SC=$PROJ/data/metafood3d/e2e_scans; KEYS="--keys $PROJ/resume_carve/out/keys_mf3d.txt";;
  nv)   SC=$PROJ/data/nv3d_e2e/scans; KEYS="";;
esac
python -u -m eval.synth_hidden_single run $SC $ROOT/out/$SET ${TAG:?} --ckpt $CK $KEYS --view-root $ROOT/out/$SET/views --shard ${SLURM_ARRAY_TASK_ID:-0} --nshards ${NSHARDS:-1}
