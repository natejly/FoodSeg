#!/bin/bash
#SBATCH -J oa_e2e
#SBATCH -p day
#SBATCH -c 8
#SBATCH --mem=32G
#SBATCH -t 05:00:00
#SBATCH --nice=300
#SBATCH -o /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/openassets/logs/e2e_%j.log
# End-to-end check of the open pools through the real generator, CPU only, in a PRIVATE code copy ($S/openassets/code);
# the nightgen code and queue are not touched. A: settle-only (spec + MPM) with scanned dishes, mesh-only and default hard
# preset; B: one low-res CPU render of a mesh-only scene on an open dish.
set -u
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
OA=$S/openassets
CODE=${CODE_DIR:-$OA/code}
cd $CODE/pipeline
PY=$P/envs/synth/bin/python
E=${E:-$OA/e2e}
mkdir -p $E
BASE=$P/mf3dplate/assets_mf3d.jsonl      # read-only: the MetaFood3D watertight pool (open foods are added to it)
COMMON="--assets $BASE --physics bullet --preset hard --open-index $OA/index/assets_open.jsonl --asset-pool polyhaven_food --dish-pool gso,polyhaven --collision-cache $OA/collision --blender $P/blender/blender-4.2.1-linux-x64 --seed 5"
STEPS=${STEPS:-"A1 A2 B"}
has() { [[ " $STEPS " == *" $1 "* ]]; }
has A1 && {
echo "=== A1 mesh-only, scanned dish p=1, settle-only"
$PY -m synth.batch $COMMON --root $E/mesh_settle --mesh-only --mesh-real-dish-p 1 --mesh-items 2 3 --n 8 --settle-only 2>&1 | tail -40
}
has A2 && {
echo "=== A2 default hard preset, scanned dishes in the pool, settle-only"
$PY -m synth.batch $COMMON --root $E/hard_settle --n 6 --settle-only 2>&1 | tail -30
}
has B && {
echo "=== B one CPU render, mesh-only on a scanned dish"
$PY -m synth.batch $COMMON --hdri-pool polyhaven --table-pool polyhaven,ambientcg --root $E/mesh_render --mesh-only --mesh-real-dish-p 1 --mesh-items 2 3 --n 2 --start 0 --views 4 --res-scale 0.4 --spp 16 --noise-profile iphone_v2 2>&1 | tail -40
}
echo "- $(date -Is) e2e job $SLURM_JOB_ID finished" >> $OA/STATUS.md
