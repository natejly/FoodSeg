#!/bin/bash
# Submit the CPU job of the four real item-scan cells of track MAIN/s3deasy (docs/S3D_EASY.md 0.10.6): tools.s3deasy_real_cells fit on the midterm's stored SAM 3D meshes (NO GPU), for the 12-frame set and the 2-3 frame set,
# through scripts/bouchet/s3e_cpu.sbatch (partition day, --nice=500).  LOG THE JOB IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/s3e_real_submit.sh CODE_DIR [OUTDIR_NAME]       -> prints the job id; outputs $S/s3deasy/<OUTDIR_NAME>/cells_more.json and cells_base.json (default real)
# Then fetch (bash scripts/s3e_fetch.sh real '*.json') and run the report locally:
#   PYTHONPATH=pipeline:. python3 -m tools.s3deasy_real_cells report --more /home/nate/data/foodseg_main/s3deasy/real/cells_more.json --base /home/nate/data/foodseg_main/s3deasy/real/cells_base.json --out results/s3deasy/real
set -euo pipefail
CODE=${1:?code dir (bash scripts/bouchet/s3e_deploy_fit.sh prints it)}; OUT=${2:-real}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
CMD="python -u -m tools.s3deasy_real_cells fit --dataset more --views $P/data/sam3d_real_more/views --sam3d $P/data/sam3d_real_more/sam3d_out --scans $S/real_alt/scans --masks-root $P/geom_real/masks --lift-root $P/data/sam3d_real/scans --out $S/s3deasy/$OUT/cells_more.json && python -u -m tools.s3deasy_real_cells fit --dataset base --views $P/data/sam3d_real/views --sam3d $P/data/sam3d_real/sam3d_out --scans $S/real_alt/scans --masks-root $P/geom_real/masks --lift-root $P/data/sam3d_real/scans --out $S/s3deasy/$OUT/cells_base.json"
$SSH bouchet "export CODE=$CODE; export CMD='$CMD'; sbatch --parsable --export=ALL --job-name=s3e_real --mem=16G $CODE/scripts/bouchet/s3e_cpu.sbatch"
