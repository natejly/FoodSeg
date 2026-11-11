#!/bin/bash
#SBATCH -A cpsc4900
#SBATCH -p day
#SBATCH -c 2
#SBATCH --mem=16G
#SBATCH -t 01:00:00
#SBATCH -o /home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/resume_s3dfuse/logs/gtcheck_%j.out
module load miniconda; source activate /home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/envs/thesis
P=/home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36
R=$P/resume_s3dfuse
export PYTHONPATH=$R/code/pipeline
cd $R/code/pipeline
python -m eval.s3dfuse_gtmesh index $R/gtmesh
python - <<'PY' > $R/gtmesh/check_keys.txt
import json
i = json.load(open("/home/cpsc4900_njl36/project_cpsc4900/cpsc4900_njl36/resume_s3dfuse/gtmesh/mf3d_index.json"))
w = [k for k, v in i.items() if v["watertight"]]; n = [k for k, v in i.items() if not v["watertight"]]
print(" ".join(w[::max(1, len(w) // 5)][:5] + n[::max(1, len(n) // 5)][:5]))
PY
python -m eval.s3dfuse_gtcheck $R/gtmesh mf3d $(cat $R/gtmesh/check_keys.txt) --lift-tpl "$P/data/sam3d_mf3d/scans/{key}/lift.npz"
python -m eval.s3dfuse_gtcheck $R/gtmesh nv3d id-1-salad-chicken-strip-7g id-11-red-apple-145g id-100-steak-153g id-105-stack-of-tofu-4pc-96g id-104-chocolate-granola-bar-35g --lift-tpl "$P/data/nv3d_e2e/sam3d_orbit/scans/{key}/lift.npz"
