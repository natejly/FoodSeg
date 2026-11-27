#!/bin/bash
#SBATCH --job-name=s3drep
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/%x-%j.out
# Tables for MF3D (tunes the fusion knobs on the 62 dev watertight items), then NV-3D and the real scans with the frozen config. Numpy only.
set -eo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$P/resume_s3dfuse; CODE=$ROOT/code/pipeline
module load miniconda; source activate $P/envs/thesis
cd $CODE; export PYTHONPATH=$ROOT/code:$CODE
python -u -m eval.s3dfuse_report --rows $ROOT/out/${MF:-mf3d} --set mf3d --tune --out $ROOT/out/report_mf3d --shipped $P/data/sam3d_mf3d/rows_fix
python -u -m eval.s3dfuse_report --rows $ROOT/out/${NV:-nv3d} --set nv3d --config $ROOT/out/report_mf3d/config.json --out $ROOT/out/report_nv3d --title "NV-3D clean"
[ -d $ROOT/out/${REAL:-real_more30} ] && python -u -m eval.s3dfuse_report --rows $ROOT/out/${REAL:-real_more30} --set nv3d --config $ROOT/out/report_mf3d/config.json --out $ROOT/out/report_real --title "real scans (4 item-scans)"
echo done
