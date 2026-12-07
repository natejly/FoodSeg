# Figures of the writeup kit

This file lists the figures of the kit, with the script and the command that regenerates each one. Two kinds of figure are kept apart because they have different licences:

* **Process images** (renders, depth maps, masks and reconstructions of example scenes; section "Process images" below). They show scanned food meshes of the MetaFood3D dataset (CC BY-NC 4.0) or the owner's own real scans. **They are not in this repository**: the scripts are here, the images are in the owner's kit folder `process_images/` outside the repository (see `LICENCE_NOTE.md` there).
* **Charts** of this project's own numbers (`figures/`, made from committed result files). PENDING: the charts section is added by another part of the kit; nothing is listed for it here yet.

## Process images

Stage 1 of the process images (the images that need only a scan folder, plus the intermediates script). The images that need the recomputed intermediates of the pipeline (fused surface, labels on 3-D points, volume estimators, thin sheet, naming table, reconstructions of the real scans) are listed at the end as PENDING with the data they will use.

### What every process image is, and is not

* Every image except the real-scan ones shows a **simulated scan**: a BlenderProc render of scanned food meshes (RGB, true masks, clean depth) with a **simulated** iPhone LiDAR (depth, confidence) and a simulated drift of the camera poses. None of it is a photograph of a real meal or a measurement of a real sensor. The only real data of the project are the two weighed real scans (P10).
* The true camera poses are not stored with a scan. They are regenerated from the scan's `gt.json` (the drift is a seeded random walk), with the repository's `eval.sam3d_synth_drift.gt_poses`. For the standard capture this equals the camera path of the generator's spec to 1e-12 m (checked); the first 24 frames of a low-ring capture are identical to the standard capture (checked, exported poses bit-equal). For the 8 low frames the same function continues the same random walk; the check that the regenerated pose is the true one is made on a low-ring scan by the labelled-points panel of P9 (below).
* Colours: the colour of an item is the same in every panel and every image (a colour-blind-safe set of six: orange, sky blue, green, blue, vermillion, reddish purple; checked with the palette validator of the dataviz skill, all-pairs: lightness band, chroma floor and normal-vision floor pass; the worst colour-blind pair, purple against green, is in the 6 to 8 band, which is legal only with a second code, so every mask panel also carries outlines and item numbers). The plate is grey. Depth maps use `viridis` (near = dark) with a colour bar in metres; signed differences use a blue, light grey, vermillion scale with a colour bar in millimetres; the confidence channel uses three steps of one hue.
* File format: PNG at 300 dpi; the diagrams of P1 and P3 are also written as PDF (their picture panels are raster inside the PDF).

### Scenes used and why

| id | set | what | used for |
|---|---|---|---|
| s992220 | validation plates (development data), layout crowded, stratum mixed, recipe v1 | 5 items: crab cake, falafel, kiwi, tomato slice, tomato; a grey-green plate | P1, P2, P3, P5, P9 (layers); PENDING P4, P5 (3-D), P6, P8. Chosen for variety of shapes on one plate and because the chain names 2 of its 5 items correctly (kiwi, tomato slice), which makes the naming table (P8) informative |
| s992213 | validation plates, crowded, stratum duplicates, recipe v1 | 6 items: four falafel, yeast bread, kiwi (same food several times, touching) | P5 (second example, standard capture) |
| s993243 | validation plates, sparse, recipe v2 | 3 items: kiwi, falafel, crab cake | PENDING (a sparse layout for P5 / P6 if wanted); fetched |
| s990448 | first sealed set (development data since it was scored), recipe v1 | 3 items: shrimp, cabbage, tortilla chips (the chip: true volume 3.3 mL, estimated 14.8 mL by the stage-3 table of `results/fullplates/stage3/rows_slim3.csv.gz`, cell `A_T0_ip`) | PENDING P7 (thin sheet). Its items belong to no held-out family |
| 16 plates | validation plates | the first and the last scene id of each of the eight (layout, stratum, recipe) groups of `results/valcap/val_plates_both.txt` (layout and stratum from `results/valcap/scene_table.tsv`): s992201, s992249, s993201, s993249, s992202, s992250, s993206, s993246, s992200, s992248, s993200, s993252, s992203, s992251, s993207, s993251 | P9 (gallery) |
| 21 single-food scenes | development single-food set (46 scenes, 21 families) | the first scene of each food family, as named in the scene's `gt.json` (case variants merged) | P9 (single foods) |
| 2 real scans | the owner's | kiwi (95 g) and sweet potato (270 g) on a white plate (`20261017_212836`, 292 frames) and on a paper towel (`20261017_213105`, 207 frames), iPad rear LiDAR; weights and volumes in `docs/REAL_CHECK.md` | P10 |

No scene of the second sealed set (ids s996000 to s997999) and no held-out single-food test object was opened. The scene ids are dataset ids; no per-scene content of any sealed set is shown.

### How to run (environment)

The scripts need numpy, Pillow and matplotlib; `writeup_img_pose.py`, `writeup_img_common.poses_true` and `writeup_img_intermediates.py` also import the repository's `eval` package, and the intermediates script needs open3d (the repository's fusion). Used here: Python 3.10, numpy 1.26, matplotlib 3.5, open3d 0.20, with `PYTHONPATH=pipeline:pipeline/tools:.` (run from the repository root). `<std>` is a standard-capture scan folder, `<t2>` a low-ring scan folder, `<var_nom>` / `<var_high>` the same scan under the second sensor model (depth and confidence only), `<runs>` the per-run folders `<arm>/<set>/<scene>.{json,masks}` of the pipeline runs on the validation plates. The inputs are copies of scan folders of the university cluster, kept outside the repository.

### Images

**P1: capture** (`p1_capture_s992220_T2.png`, `.pdf`; 6.5 x 6.3 in)
* Shows: (a) four RGB frames of the standard capture (three of the ring, one from above) and four of the eight frames added by the low-ring capture, each with its viewing elevation; (b) the camera positions of all 32 frames seen from above, with a tick along each optical axis and the capture order as a grey line, and (c) from the side, with each ray going to the plate centre. Ring frames 0-19 are 48-59 degrees above the table, the four from above 75-86 degrees, the low ring 15-23 degrees; camera distance 0.29-0.35 m (these numbers are printed by the script for this scan).
* Is not: a photograph; the positions are the true render poses, not the drifting exported ones (P3); the plate is drawn as a circle of its radius although the plate of this scene is a rounded square.
* Command: `python3 pipeline/tools/writeup_img_capture.py --scan <t2>/s992220 --out <out>/p1_capture_s992220_T2`
* Source scene: s992220. Licence: renders of MetaFood3D meshes (CC BY-NC 4.0), table texture and lighting from Poly Haven (CC0); not in the repository.

**P2a: sensor simulation, one frame** (`p2_sensor_s992220_f6_frame.png`)
* Shows frame 6 of the standard capture: the clean rendered depth, the simulated LiDAR depth at its native 256 x 192 resolution, their difference (simulated minus clean, millimetres, clipped at 10 mm) and the confidence channel (0 low, 1 medium, 2 high), for the iPhone LiDAR model (top row), and for the second sensor model at its nominal and at its high setting (rows 2 and 3). The same depth scale is used for the clean and the simulated map. Numbers of this frame (printed by the script): iPhone model, median difference -0.07 mm, 95th percentile of the absolute difference 4.4 mm, confidence high 96.5 %, medium 2.8 %, low 0.7 %; second model nominal +0.93 mm, 10.0 mm, 99.0 % high; second model high +3.31 mm, 12.4 mm, 99.0 % high.
* Is not: a real sensor. The isolated bright pixels of the second model's depth are simulated outliers. The difference maps show edge effects (dark and light rims at item and plate edges), a smooth bias field and noise.
* Command: `python3 pipeline/tools/writeup_img_sensor.py --scan <std>/s992220 --frame 6 --out <out>/p2_sensor_s992220_f6 --variant "second sensor model, nominal=<var_nom>/s992220" --variant "second sensor model, high=<var_high>/s992220"`
* Source scene: s992220. Licence as P1.

**P2b: sensor simulation, edge crops** (`p2_sensor_s992220_f6_edge.png`)
* Shows a 36 x 26 pixel window of the depth image at the strongest depth step on an item boundary (chosen automatically): the RGB window, the clean depth, and the three simulated depths with one colour scale, and below them the depth along one image row for the four sources (the clean step is sharp, the simulated edges are softened and shifted by one to three pixels).
* Is not: a statement about every edge; it is one edge of one frame.
* Command: same call as P2a (the script writes both images).
* Source scene: s992220. Licence as P1.

**P3: pose drift** (`p3_pose_drift_s992220_T2.png`, `.pdf`)
* Shows, for the low-ring capture of s992220 (32 frames): the exported (drifting) camera path against the true one (top view and height), and the per-frame position and rotation error. Exported poses against the true ones, frame 0 as the anchor: position error median 26.8 mm, maximum 56.2 mm; rotation median 2.9, maximum 5.6 degrees. After the best rigid motion of the whole scan (which does not change a scan's shape): median 10.0 mm and 2.0 degrees. After the pipeline's own pose refinement (same measure): median 0.8 mm (maximum 2.9) and 0.23 degrees (maximum 0.84). The refinement uses depth consistency only (no mask, no true pose); its own hold-out depth residual falls from 5.4 to 2.0 mm (the validation run's record of the same scan says 5.4 to 2.0 mm).
* Is not: a result about the whole validation set (one scan). The refined poses are not stored by the runs: they were recomputed for this figure with the repository's own refinement (`writeup_img_intermediates.py`, `--refine-masks none`), in a software environment that differs from the cluster's. The same script on the standard capture of s992220 with the true masks reproduces the cluster's stored volumes of that scene (arm GTM_T0) for all five items to 0.01 mL, which shows that the recomputation is faithful in this environment; the refined poses of the low-ring run themselves could not be compared with a cluster copy because none is stored.
* Commands: `python3 pipeline/tools/writeup_img_intermediates.py --scan <t2>/s992220 --out <work>/s992220_T2 --masks gt --poses shipped --refine-masks none` then `python3 pipeline/tools/writeup_img_pose.py --scan <t2>/s992220 --run <runs>/FROZEN1/val/s992220.json --refined <work>/s992220_T2/intermediates.npz --out <out>/p3_pose_drift_s992220_T2`
* Source scene: s992220. Licence: derived from MetaFood3D (poses and depth of a render of its meshes); not in the repository.

**P5 (2-D part): segmentation** (`p5_masks_s992220_FROZEN1.png`, `p5_masks_s992213_SEG.png`)
* Shows, per frame: the RGB frame, the true instance masks of the renderer, and the masks of the chain's SAM 3 stage (the per-view masks the pipeline lifts to 3-D, after the filter that keeps the best detections per name and the linking of instances across views), with the item colour of the true item each chain mask was matched to (the matching is the scorer's own: `gid` and `row_item` of `results/frozen/val/rows_items.csv`). First image: s992220, low-ring capture, the run of the full chain (frames 0, 10, 21 and 27; mean IoU per frame 0.97, 0.98, 0.98 and 0.77; in frame 27, a low view, the kiwi (item 3) is almost hidden behind the tomato and is not segmented: IoU 0). Second image: s992213, standard capture, the run with the chain's segmentation on the standard scan (frames 0, 9 and 21; per-item IoU 0.95-0.99).
* Is not: a score. IoU is computed on the 960 x 720 grid on which the masks are stored, against the true mask reduced by nearest neighbour, for the items present in either mask. Frames were chosen to show ring, top and low views, not selected for their masks.
* Commands: `python3 pipeline/tools/writeup_img_masks.py --scan <t2>/s992220 --masks <runs>/FROZEN1/val/s992220.masks --run <runs>/FROZEN1/val/s992220.json --rows-items results/frozen/val/rows_items.csv --arm FROZEN1 --scene s992220 --frames 0,10,21,27 --out <out>/p5_masks_s992220_FROZEN1` and the same with `<std>/s992213`, `<runs>/SEG/val/s992213.*`, `--arm SEG --frames 0,9,21`.
* Source scenes: s992220, s992213. Licence: masks over renders of MetaFood3D meshes; SAM 3 masks of simulated data; not in the repository.

**P9: dataset**
* `p9_gallery_val16.png`: frame 6 of the standard capture of 16 validation plates (scene ids in "Scenes used"), captioned with the number of items and the layout, stratum and recipe the generator drew them from. Shows the variety of plates, tables, lighting and food mixes. Is not: a sample of the sealed sets; it is the validation set, which is development data. Command: `python3 pipeline/tools/writeup_img_dataset.py gallery --root <std root> --list <list.tsv> --frame 6 --out <out>/p9_gallery_val16` (the list has columns layout, stratum, recipe, scene).
* `p9_gt_layers_s992220_f6.png`: for one frame, the layers the generator writes next to the RGB: instance masks (with item numbers), plate mask, clean depth (metres), the labelled ground-truth surface points seen from this frame (items in colour, plate grey, table light), and the scene's items with true volume, mass and energy. Check printed by the script: the depth of the labelled points seen with the true pose differs from the clean depth by a median 0.39 mm, with the exported (drifting) pose of the same frame by 5.65 mm; this confirms that the labelled points are in the frame of the true poses and that the regenerated true pose is right for this frame. The hidden underside of each item (written separately) is not drawn. Command: `python3 pipeline/tools/writeup_img_dataset.py layers --scan <std>/s992220 --frame 6 --out <out>/p9_gt_layers_s992220_f6`.
* `p9_single_food_families.png`: one single-food scene per food family (21 families of the 46 development scenes), cropped around the item. The panels `lemon` and `lime` come from Poly Haven scans (CC0), all the others from MetaFood3D. Command: `python3 pipeline/tools/writeup_img_dataset.py single --root <single-food scan root> --frame 0 --out <out>/p9_single_food_families`.
* Source scenes: as listed. Licence: MetaFood3D renders (CC BY-NC 4.0) except the two Poly Haven panels (CC0); not in the repository.

**P10: real scans, frames** (`p10_real_scans_frames.png`)
* Shows, for each of the two weighed real scans, four RGB frames spread over the capture (at 8, 36, 64 and 92 percent of the frames) and the LiDAR depth and confidence of the middle frame. The depth is measured by the iPad's LiDAR (a real sensor); the confidence is almost entirely "high" in these frames.
* Is not: the reconstruction (PENDING, below).
* Command: `python3 pipeline/tools/writeup_img_real.py --scan "real scan A, plate=<dir>" --scan "real scan B, paper towel=<dir>" --out <out>/p10_real_scans_frames`
* Source: the owner's two scans (own data, no dataset licence, kept outside the repository).

### PENDING process images (stage 2)

Each is listed with the intermediate it uses. They are recomputed by `pipeline/tools/writeup_img_intermediates.py` (written and tested in stage 1: run on s992220 with the true masks it reproduces the cluster's stored volumes of the same scene for all five items to 0.01 mL), then rendered.

| id | image | uses |
|---|---|---|
| P4 | the fused surface of s992220 from three viewpoints, coloured by RGB | `mesh_v`, `mesh_f`, `mesh_rgb` of the intermediates |
| P5 (3-D) | the per-item labels on the fused 3-D points, same item colours | `pcd_xyz`, `lift_label` |
| P6 | for two items (tomato, kiwi): the item's points and the support plane, the plane-closing height map, the carved volume with its margin, one cross-section with the true shape | `item*_pts`, `plane_n`, `plane_d`, `carve*_X`, `carve*_keep_final`, `summary.json`; true shape from `gt/points.npz` and `gt/underside.npz` |
| P7 | cross-section through a tortilla chip (s990448): true section against the estimated envelope, the air under the chip | same intermediates on s990448; true section from `gt/points.npz` label 3 and `gt/underside.npz` `hidden_3`, `contact_3` |
| P8 | table image for s992220: item crop, chain name, true name, volume, energy | run record `<runs>/FROZEN1/val/s992220.json`, `results/frozen/val/rows_items.csv` |
| P10 (reconstructions) | fused surface of the two real scans | the intermediates script on the real scans (not yet tried) |
