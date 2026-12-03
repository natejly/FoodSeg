#!/bin/bash
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=/nfs/roberts/project/cpsc4900/cpsc4900_njl36/volseg/logs/%x-%j.out
# geom_refine variants on the baseline SAM C1 lift of the volume ladder (RUNS = $O/sam/B/segbench) -> $O/segs/<variant>/<scene>.seg.npz.  env: CODE O
# Variants (declared before scoring; all pilot+DEV only; frozen config = G0, from $P/segbench/methods/geom/STATUS.md):
#   G0 frozen count+complete+boundary, total count mode, watershed;  G1 same with split=concave;  G2 complete only;  G3 count only;  G4 count+complete (no boundary)
set -uo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; O=${O:?}
module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis
export OMP_NUM_THREADS=1 PYTHONPATH=$CODE:$CODE/pipeline
cd $CODE/pipeline
python - <<PY
import json
a=json.load(open("$P/segbench/pilot/manifest.json")); b=json.load(open("$P/segbench/methods/geom/dev_manifest.json"))
a["scenes"].update(b["scenes"]); json.dump(a,open("$P/volseg/manifest.json","w"))
print(len(a["scenes"]))
PY
cut -f2 $P/volseg/lists/c1.txt | xargs -n1 basename > $P/volseg/lists/c1_scenes.txt
RUNS=${RUNS:-$O/sam/B/segbench}; OUTSEG=${OUTSEG:-$O/segs}; VARS=${VARS:-"G0 G1 G2 G3 G4"}   # NP cloud: RUNS=$O/samL/NP/segbench OUTSEG=$O/segsNP VARS=G0
G0='{"stages":["count","complete","boundary"],"split":"watershed","count_mode":"total","complete":{"radius_mm":6,"above_mm":3}}'
declare -A V
V[G0]="$G0"
V[G1]='{"stages":["count","complete","boundary"],"split":"concave","count_mode":"total","complete":{"radius_mm":6,"above_mm":3}}'
V[G2]='{"stages":["complete"],"complete":{"radius_mm":6,"above_mm":3}}'
V[G3]='{"stages":["count"],"split":"watershed","count_mode":"total"}'
V[G4]='{"stages":["count","complete"],"split":"watershed","count_mode":"total","complete":{"radius_mm":6,"above_mm":3}}'
for n in $VARS; do
  python -m eval.segmethods.geom_refine --runs $RUNS --manifest $P/volseg/manifest.json --scenes $P/volseg/lists/c1_scenes.txt --out $OUTSEG/$n --kw "${V[$n]}" > $OUTSEG-$n.log 2>&1
  echo "$(date -Is) geom variant $n done: $(ls $OUTSEG/$n/*.seg.npz 2>/dev/null | wc -l) scenes" >> $P/volseg/STATUS.md
done
