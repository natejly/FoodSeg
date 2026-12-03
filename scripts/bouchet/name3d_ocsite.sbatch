#!/bin/bash
#SBATCH --job-name=name3d_ocsite
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/name3d/logs/%x-%j.out
# name3d: isolated pure-python install of open_clip + timm (no dependencies, no torch) into $S/name3d/envs/oc_site, put on PYTHONPATH only by the scripts that need it.  CPU.
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
T=$S/name3d/envs/oc_site; mkdir -p $T
source $P/envs/vlm/bin/activate
pip install --no-deps --target $T open_clip_torch timm ftfy regex wcwidth 2>&1 | tail -5
PYTHONPATH=$T python -c "import open_clip, timm; print('open_clip', open_clip.__version__, 'timm', timm.__version__); print([m for m in open_clip.list_models() if 'MobileCLIP2' in m or 'EVA02-E-14-plus' in m])"
python -c "import torch; print('torch', torch.__version__)"
PYTHONPATH=$T python - <<'PY'
import timm
for n in ("eva02_tiny_patch14_224", "eva02_small_patch14_224", "eva02_base_patch14_448", "eva02_large_patch14_448"):
    m = timm.create_model(n, pretrained=False)
    print(n, sum(p.numel() for p in m.parameters()) / 1e6, "M params; has blocks/pos_drop/norm/fc_norm:", all(hasattr(m, a) for a in ("blocks", "pos_drop", "norm", "fc_norm")))
PY
echo "$(date -Is) ocsite done" | tee -a $S/name3d/STATUS.md
