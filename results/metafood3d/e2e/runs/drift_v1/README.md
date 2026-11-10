# drift_v1: pose drift in the MF3D sim (robustness measurement; no refinement enabled by default)

Drift model: `pipeline/eval/mf3d_drift.py` (poses only, depth/RGB/masks are the exact-pose renders). Random walk, 1.2 mm + 0.10 deg per step per axis
(heavy 3.0 mm + 0.30 deg), jitter 1.2 mm / 0.1 deg, frame 0 exact, same draws across conditions. `python -m eval.mf3d_drift --calibrate` (26 frames):

| cond | mean-frame offset p50/p90 mm | end offset p50 mm | inter-frame p50 mm | end rot p50 deg |
|---|---|---|---|---|
| real | 5.2 / 8.4 | 9.4 | 3.2 | 0.80 |
| heavy | 13.0 / 20.8 | 23.1 | 5.3 | 2.35 |
targets: nvsynth 5 / 10, 9.5, 3.5, 0.6 deg; real ARKit first-vs-last 0.4-2.1 cm, jitter 1.1-1.9 mm.

Subset: 112 watertight non-bowl objects (max 2 per category, 72 categories; dev = even alphabetical categories 55 objects, test = odd 57), `keys.txt`, `split.json`.
Run A (oracle name + GT masks), orbit, `--volume auto` and `carve`: `base.md`, `base.csv` (cluster raw JSONs in raw/base). Scripts: `scripts/bouchet/mf3d_drift_A.sbatch`, `eval/mf3d_drift_report.py`.

Baseline (current pipeline, ARKit poses), bias / APE median / APE mean %, `auto` reported volume:
see base.md. Summary: none dev +7.9/7.9/14.9, test +7.8/7.8/13.2; real dev +2.6/9.5/13.5, test +1.9/8.8/13.3; heavy dev -6.3/22.1/27.9, test +1.9/16.1/29.0.
Plane closing is not hurt (APE 21 -> 17 -> 19). Carving erodes under drift (forced carve heavy: bias -14/-7, APE 22/18). The auto gate falls back to plane at heavy
(sigma estimate > 8 mm) in 36/55 dev scans, 3/55 at realistic drift. Realistic drift costs about +1.5 pp median APE; heavy +14 pp (dev).

Fix attempt (dev, 11 objects, forced carve; foodscan/depth_odometry.py `anchor_to_table`, `align_in_plane`, `correct_drift`; Scan(poses="anchor"), opt-in):
| | real | heavy |
|---|---|---|
| no fix | -1.1 / 9.4 | -24.9 / 26.1 |
| table plane anchor only | -8.7 / 14.0 | -33.4 / 33.4 |
| plane anchor + in-plane object ICP | -2.1 / 7.5 | -29.0 / 29.0 |
(no drift: +6.2 / 6.2). Plane anchoring fixes height/tilt (y rms 4.6 -> 0.6 mm heavy) but makes carving erode MORE: the carving margin follows
depth_noise_sigma, which was inflating with drift (5.9 mm) and hiding in-plane misregistration; anchoring shrinks sigma to ~2 mm while in-plane error (8 mm
heavy) remains. Object ICP in-plane recovers only part of it (centre rms 9.5 -> 8.3 mm heavy) - weakly constrained on blobs. Not default; consistent
with nvsynth (refinement hurts, drift ~1 % of loss). Test: tests/test_pose_drift.py. Real-scan check not run (default unchanged).
