# SAM 3D real-scan improvement harness

Evaluate any volume method on all (scan, item, frame) views and get per-item median, % error, per-frame spread, and MAPE.

## Add a method
```python
from common import evaluate, Item
def my_method(item: Item) -> dict:       # return {variant: {frame_id: mL}}  (or {variant: float} for one whole-item estimate)
    return {"v1": {f.id: my_volume(f, item) for f in item.frames}}
evaluate(my_method, "my_method", dataset="base")   # or "more"
```
`Item`: `.scan .name .truth_ml .truth_g .P` (fused LiDAR pts, world) `.n .d` (table plane, height = x@n+d) `.frames`.
`Frame`: `.rgb .mask .depth .K .T_cw`, `.cam_points() .world_points()` (masked depth back-projected), `.sam("pm"|"mono")`
(-> `.verts .faces .quat .trans .scale .local_vol .raw_ml .mesh`), `.sam_to_world(X, sam, conv)`, `.best_conv(...)`.
See `baseline.py` for a full example. Output: `results/sam3d_real_improve/<name>/{results.json,results.md}`.

## Run
Local (data mirrored in `data/sam3d_real/`, ~150 MB, gitignored): `~/.venvs/s3d/bin/python baseline.py [base|more] [name]`
(venv needs numpy scipy trimesh pillow; `python -m venv` + pip). Cluster (CPU is enough, thesis env, auto-detects paths):
`ssh bouchet; P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; cd $P/pipeline/eval/sam3d_real/improve; $P/envs/thesis/bin/python baseline.py more`
(use `srun -p day -c8 --mem=32G` or sbatch for the 'more' set; voxel-fill volume is ~1 s per mesh). Sync code with `rsync -a pipeline/eval/sam3d_real/improve bouchet:$P/pipeline/eval/sam3d_real/`.
Env overrides: `S3D_ROOT` (project root containing `data/`), `S3D_SCANS` (dir with `<scan>/lift.npz`).

## Data
- `data/sam3d_real/{views,sam3d_out}`: 3 frames/item (2 for scan 213105), SAM 3D pm+mono outputs. `data/sam3d_real_more/`: same layout, 12 evenly spaced frames/item (job `scripts/bouchet/sam3d_real_more.sbatch`).
- Raw scans (all RGB/depth/conf/masks/poses, 292 and 207 frames): cluster only, `~/scratch_cpsc4900/cpsc4900_njl36/real_alt/scans/<scan>/` (`rgb/*.jpg depth/*.f32 conf/*.u8 masks/*.png|json frames.jsonl lift.npz meta.json`). Local mirror has only `lift.npz`+`meta.json`.
- A view npz already holds the 960x720 rgb, item mask, LiDAR z-depth (NaN where conf<1), K, ARKit pose, table plane.

## Add a scan / item
1. Capture + lift on the cluster (`real_alt/scans/<scan>` with `lift.npz`, `masks/`), run `foodscan` to get `data/sam3d_real/<scan>.result.json`.
2. `build_views.py <scan_dir> <result.json> <out>/views --n N [--even --elev 15 80]`, then `run_sam3d.py` (see `sam3d_real*.sbatch`).
3. Add the scan id and `{item: {truth_ml, truth_g}}` to `scans.json`; rsync views/sam3d_out/lift.npz to the local mirror.
