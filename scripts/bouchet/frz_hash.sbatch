#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --job-name=frz_hash
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/logs/%x-%j.out
# sha256 of the model weights / vocabulary / server versions that define FROZEN-1 (docs/FROZEN_CONFIG.md section 5); output $S/frozen/model_hashes.txt
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
H=$P/checkpoints/hf_cache/hub; O=$S/frozen/model_hashes.txt
{
echo "# $(date -Is)"
for f in $(ls $H/models--facebook--sam3/snapshots/*/* $H/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/*/*.safetensors $H/models--Qwen--Qwen3-VL-8B-Instruct/snapshots/*/*.json $S/name3d/models/minicpmv46/*.safetensors $S/name3d/models/minicpmv46/*.json $S/name3d/models/siglip2_so400m/*.safetensors $S/name3d/models/siglip2_so400m/*.json $S/name3d/b0/vocab.json 2>/dev/null); do
  [ -f "$(readlink -f $f)" ] && echo "$(sha256sum $(readlink -f $f) | cut -d' ' -f1)  $f"
done
echo "# versions"
source $P/envs/vlm/bin/activate; python -c "import vllm, transformers, torch; print('vlm env: vllm', vllm.__version__, 'transformers', transformers.__version__, 'torch', torch.__version__)" 2>&1 | tail -1
deactivate 2>/dev/null; module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; python -c "import transformers, torch, sam3; print('thesis env: transformers', transformers.__version__, 'torch', torch.__version__, 'sam3', getattr(sam3,'__version__','?'))" 2>&1 | tail -1
} > $O 2>&1
echo "$(date -Is) frz_hash done -> $O" >> $S/frozen/STATUS.md
