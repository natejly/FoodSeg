# QA gate summary

53 scenes: **45 pass**, 8 fail (pass rate 84.9 %); 21 scenes carry warnings.

## Per check

| check | pass | warn | fail | na | median | p90 | max |
|---|---|---|---|---|---|---|---|
| A1_files | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| A2_frames_jsonl | 53 | 0 | 0 | 0 | 1.11e-15 | 1.554e-15 | 1.998e-15 |
| A3_gt_json | 53 | 0 | 0 | 0 | 3 | 4 | 7 |
| A4_image_sizes | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| B1_item_item_depth | 49 | 1 | 3 | 0 | 0 | 0 | 14.55 |
| B1_item_item_overlap | 50 | 0 | 3 | 0 | 0 | 0.0003235 | 0.1235 |
| B2_item_container | 53 | 0 | 0 | 0 | 0 | 0.6316 | 0.9481 |
| B3_item_table | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| C1_floating | 53 | 0 | 0 | 0 | 0.3855 | 0.5747 | 0.9607 |
| C2_off_container | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| C3_over_rim | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| C4_stability | 52 | 0 | 1 | 0 | 0 | 0 | 16.96 |
| D1_volume_vs_asset | 53 | 0 | 0 | 0 | 1.098e-07 | 1.924e-07 | 3.955e-07 |
| D1b_volume_vs_points | 53 | 0 | 0 | 0 | 0.03364 | 0.09044 | 0.09908 |
| D2_volume_internal | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| D3_visible_in_amodal | 0 | 0 | 0 | 53 |  |  |  |
| D4_masks_vs_seg | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| D5_item_visibility | 53 | 0 | 0 | 0 | 24 | 24 | 24 |
| D6_item_footprint | 53 | 0 | 0 | 0 | 5.881e+04 | 7.715e+04 | 1.612e+05 |
| E1_container_in_frame | 53 | 0 | 0 | 0 | 1 | 1 | 1 |
| E2_near_plane | 53 | 0 | 0 | 0 | 0.1961 | 0.2605 | 0.2909 |
| E3_food_cut_by_border | 53 | 0 | 0 | 0 | 0 | 0.03333 | 0.2083 |
| E4_orbit_azimuth | 44 | 9 | 0 | 0 | 293.2 | 330.2 | 336.5 |
| F1_exposure | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| F2_depth_valid | 53 | 0 | 0 | 0 | 1 | 1 | 1 |
| F3_depth_vs_clean | 53 | 0 | 0 | 0 | 0.00158 | 0.002194 | 0.002981 |
| F4_magenta | 53 | 0 | 0 | 0 | 0 | 0 | 0 |
| F5_item_texture | 53 | 0 | 0 | 0 | 12.08 | 18.59 | 27.13 |
| F6_noise_fireflies | 53 | 0 | 0 | 0 | 0.2471 | 0.2471 | 0.4942 |
| F7_jpeg_size | 53 | 0 | 0 | 0 | 0.08762 | 0.1356 | 0.1523 |
| H1_item_colour | 49 | 4 | 0 | 0 | 13.6 | 26.86 | 90 |
| P1_mesh_penetration_mm | 39 | 7 | 7 | 0 | 0 | 3.408 | 14.91 |
| P2_rest_drift_mm | 53 | 0 | 0 | 0 | 0.04297 | 0.2041 | 0.6441 |
| P2_rest_rot_deg | 49 | 4 | 0 | 0 | 0.201 | 0.9202 | 3.031 |
| P3_floating_mm | 53 | 0 | 0 | 0 | 0.2925 | 0.4857 | 0.6625 |
| P4_plating_record | 53 | 0 | 0 | 0 | 0 | 0 | 0 |

## 8 worst scenes

| scene | failed checks | reasons |
|---|---|---|
| s980017 | 3 | B1_item_item_depth: worst pair 2 crab cake / 3 falafel: 13.0 mm; B1_item_item_overlap: worst pair 1 tomato slice / 2 crab cake: 3.26 mL = 10.6 % of the smaller; P1_mesh_penetration_mm: worst pair [1, 2]: 12.96 mm |
| s980010 | 3 | B1_item_item_depth: worst pair 1 crab cake / 2 falafel: 14.5 mm; B1_item_item_overlap: worst pair 1 crab cake / 2 falafel: 3.16 mL = 10.0 % of the smaller; P1_mesh_penetration_mm: worst pair [1, 2]: 13.92 mm |
| s980024 | 3 | B1_item_item_depth: worst pair 1 crab cake / 2 falafel: 14.5 mm; B1_item_item_overlap: worst pair 1 crab cake / 2 falafel: 3.34 mL = 12.3 % of the smaller; P1_mesh_penetration_mm: worst pair [1, 2]: 14.91 mm |
| s980021 | 1 | P1_mesh_penetration_mm: worst pair [2, 3]: 5.59 mm |
| s980025 | 1 | P1_mesh_penetration_mm: worst pair [2, 3]: 3.89 mm |
| s985020 | 1 | P1_mesh_penetration_mm: worst pair [1, 2]: 3.45 mm |
| s985026 | 1 | P1_mesh_penetration_mm: worst pair [1, 2]: 3.25 mm |
| s985027 | 1 | C4_stability: worst item 1 quickbread: CoM 17.0 mm outside its support (21 % of width); settle |

## Thresholds

| threshold | warn | fail / value | rationale |
|---|---|---|---|
| `vox_mm` |  | 2.0 | voxel pitch of the occupancy grids: ~ the 1.5-2 mm sample spacing (finer = holes) |
| `k_robust` |  | 10 | k-th largest sample instead of the max: ignores <= k-1 stray samples (noise, spikes) |
| `contact_tol_mm` |  | 4.0 | 'touching': sample spacing (2 mm) on both surfaces + 1-2 mm soft contact / settle slack |
| `max_samples` |  | 150000 | cap of points handed to a cKDTree / voxel grid (speed) |
| `B1_depth_mm` | 4.0 | 6.0 | penetration depth: voxel quantisation (+-2) + sample spacing (2) = ~4 mm noise floor; the mf3dplate validator flagged > 5 mm |
| `B1_overlap_frac` | 0.03 | 0.05 | overlap volume / smaller item volume; validator used 5 % as a problem |
| `B1_open_ratio` |  | 0.6 | solid-voxel volume / gt volume below this -> surface is open, interior unusable (skipped) |
| `B2_depth_mm` | 3.0 | 5.0 | normal depth below the container top surface; 2 mm height-field cell + 1-2 mm normal soft contact |
| `B3_table_mm` | 3.0 | 6.0 | below the table plane z=0; same as B2 (contact tolerance: 2 mm sample spacing + 1-2 mm soft contact) |
| `B3_base_mm` | 3.0 | 6.0 | below the container underside (item through the dish base); same as B2 |
| `hf_cell_mm` |  | 2.0 | height-field cell of the container: = sample spacing |
| `C1_gap_mm` | 6.0 | 12.0 | unsupported gap: 1.5x contact tol warns; > 12 mm is visibly airborne (validator: floating > 5 mm to dish and > 3 to items) |
| `C4_tip_mm` | 5.0 | 15.0 | CoM outside the support hull by this much (xy) |
| `C4_tip_rel` | 0.05 | 0.2 | ... relative to the item's horizontal width; warn/fail need BOTH mm and rel |
| `C4_min_support_pts` |  | 6 | fewer support samples: item considered unmeasurable for stability |
| `C2_centroid_margin_mm` |  | 0.0 | centroid beyond the outer rim edge by more than this -> fail (centre of food off the dish) |
| `C2_outside_share` | 0.25 | 0.5 | share of samples beyond the outer rim edge; a quarter hanging over is already odd |
| `C2_table_z_mm` |  | 4.0 | 'resting on the table': sample z below this (dish floor >= 4 mm, so inside-the-dish items never qualify) |
| `C2_table_off_margin_mm` |  | 3.0 | ... and farther than this beyond the outer rim edge |
| `C2_table_min_samples` |  | 50 | >= this many such samples (~ 2 cm^2 of table contact at 2 mm spacing) |
| `C3_excess_mm` | 15.0 | 30.0 | radial excess beyond the rim; plates may carry a stable overhang (real data: p90 14 mm, p99 32 mm) |
| `C3_share` | 0.25 | 0.4 | share of samples (volume proxy) beyond the rim (real data p99 0.37) |
| `C3_rim_margin_mm` |  | 2.0 | CoM above the bowl rim height + this and outside the inner rim edge |
| `D1_rel_err` | 0.02 | 0.05 | |gt / (asset x |det pose|) - 1|; validator flagged 2 % |
| `D1b_rel_err` | 0.3 |  | warn only: voxel solid volume vs gt volume (2 mm voxels bias thin items; open surfaces excluded) |
| `D2_scene_vol_tol` |  | 0.1 | = manifest.VOLUME_TOL |
| `D2_hull_slack` |  | 0.02 | hull_volume_ml >= volume_ml * (1 - slack) |
| `E1_margin` |  | 0.02 | fraction of the image size a container point may exceed the border and still count 'inside' |
| `E1_inside_frac` |  | 0.8 | a frame is 'mostly in view' when this share of container samples projects inside |
| `E1_frac_mostly` | 0.5 | 0.25 | fraction of frames mostly in view; plate touches the border in ~1/4 of frames by design |
| `E2_near_m` | 0.1 | 0.06 | min of noise-free gt depth_clean: camera within a few cm of visible geometry = near-plane clipping risk (real data p10 0.127, p50 0.154); LiDAR 0.18 m min range is the sensor model's dropouts, not a render defect |
| `E2_cam_warn_m` |  | 0.05 | camera-to-nearest-GT-sample distance below this warns at most (info otherwise) |
| `E3_outside_frac` |  | 0.005 | an item is 'cut' in a frame when more than this share of its samples is outside the image |
| `E3_cut_frame_frac` | 0.25 | 0.5 | fraction of frames with any cut item |
| `E4_range_deg` | 250.0 | 180.0 | covered azimuth range (generator sweeps 1.6-2.0 pi on 85 % of the frames) |
| `expected_frames_default` |  | 24 | generator's n_views when neither frames.jsonl nor meta.savedFrames says |
| `rot_err` | 0.0001 | 0.01 | max |R^T R - I| and |det R - 1| of the camera pose (float32 round-trip ~1e-6) |
| `pose_last_row_err` |  | 1e-06 | bottom row of a 4x4 transform must be [0,0,0,1] |
| `focal_over_width` |  | [0.35, 2.0] | fx / imageWidth plausible range (phone wide ~0.7-0.8, ultrawide 0.4) |
| `fx_fy_rel` |  | 0.02 | |fx - fy| / fx: square pixels |
| `principal_margin` |  | 0.0 | principal point must lie inside [margin, size - margin] px |
| `intrinsics_scale_rel` |  | 0.05 | intrinsics scale vs the first frame's (fx / W) must agree within 5 % |
| `depth_aspect_rel` |  | 0.01 | |depthW/depthH - W/H| / (W/H) |
| `ids_max` |  | 250 | item ids are 1..250 (252..254 reserved for table / clutter / container) |
| `min_px_frac` |  | 0.00014467592592592592 | an item counts as visible in a frame at >= 1.45e-4 of the image area (generator rule: 100 px at 960x720) |
| `visible_frames` | 6 | 3 | min over items of #frames visible; generator drops items < 3 |
| `footprint_median_frac` |  | 0.0003 | warn when an item's median (visible-frame) area is below 3e-4 of image (~2x the min footprint) |
| `amodal_dilate_px` |  | 2 | tolerance (full-res px) when testing visible subset of amodal (antialias / raster) |
| `amodal_outside_frac` | 0.01 | 0.05 | pooled fraction of an item's visible pixels outside its amodal mask |
| `amodal_min_vis_px` |  | 200 | items with fewer pooled visible px (full res) are not judged by D3 |
| `amodal_area_slack` |  | 0.98 | amodal area must be >= this * visible area (per frame) |
| `amodal_area_bad_frames` |  | 0 | more than this many frames with amodal < slack*visible -> warn |
| `mask_seg_mismatch_frac` | 0.0 | 1e-05 | masks must equal seg_ids with 253/254 zeroed: exact |
| `seg_extra_ids_allowed` |  | [252] | ids besides 0, items, 253, 254 allowed in seg_ids |
| `dark_mean` |  | 12.0 | frame mean luminance below this (of 255) = black frame |
| `dark_frac` |  | {'px_below': 4, 'frac': 0.5} | ... or > 50 % of pixels below 4 levels |
| `bright_mean` |  | 240.0 | frame mean above this = blown out |
| `bright_frac` |  | {'px_above': 250, 'frac': 0.4} | ... or > 40 % of pixels above 250 |
| `clipped_level_frac` |  | 0.25 | a frame "clips" when > 25 % of its pixels are < 4 or > 250 |
| `clipped_frames_frac` | 0.15 | 1.1 | warn when > 15 % of frames clip (fail only via black / blown frames) |
| `depth_valid_frac` | 0.7 | 0.3 | min over frames of share of finite & > 0 depth px (lower worse; real scenes see ~0.99) |
| `smooth_valid_frac` | 0.7 | 0.3 | same for smooth_depth |
| `depth_range_m` |  | [0.1, 3.0] | plausible scan distances (table-top capture 0.3-1 m) |
| `depth_out_of_range_frac` | 0.15 | 0.5 | share of valid px outside depth_range_m (real scenes: up to 7 %, camera sees past the table to the horizon) |
| `depth_clean_med_err_m` | 0.01 | 0.03 | max over frames of median |depth - depth_clean| (noise model: sigma ~1-3 mm + bias) |
| `depth_clean_gt5cm_frac` | 0.15 | 0.4 | max over frames of fraction of px with |err| > 5 cm (real max 5 %: edge smear / dropout fill) |
| `depth_clean_err_m` |  | 0.05 | the 5 cm of the line above |
| `depth_clean_overlap_frac` | 0.6 | 0.2 | min over frames share of px valid in both (lower worse) |
| `magenta_rgb` |  | {'rb_min': 150, 'g_over_rb': 0.3, 'rb_diff': 0.3} | magenta px: r,b >= 150, g <= 0.3*min(r,b), |r-b| <= 0.3*max(r,b) |
| `magenta_item_frac` |  | 0.05 | a frame is magenta for an item when > 5 % of the mask is magenta |
| `magenta_item_frames` | 1 | 3 | number of such frames (fail needs several, per spec) |
| `magenta_image_frac` | 0.02 | 0.1 | share of the whole image that is magenta (worst frame) |
| `magenta_min_mask_frac` |  | 0.0004 | masks smaller than this fraction of the image are not judged |
| `tex_min_item_frac` |  | 0.003 | items below 0.3 % of the image area in every frame are not textured-tested |
| `tex_blur_px` |  | 4.0 | sigma (px of the 1/4-scale image) of the low-frequency shading removed |
| `tex_erode_px` |  | 2 | px eroded off the mask (edges / background mixing) |
| `tex_std_levels` | 2.0 | 0.5 | band-passed colour std inside an item; lower worse (flat fill ~0, real items 7.9-36) |
| `tex_top_frames` |  | 3 | median over the item's N largest frames |
| `noise_central_crop` |  | 0.5 | central share (per side) of the frame used |
| `noise_frames` |  | 6 | frames measured at full resolution |
| `noise_sigma_levels` | 4.0 | 10.0 | Immerkaer sigma (levels), real scenes 0.4-0.5; phone model max noise_sigma ~8 before its own denoise |
| `firefly_levels` |  | 70 | isolated bright px above 3x3 median by this many levels |
| `firefly_frac` | 2e-05 | 0.0002 | share of crop pixels that are fireflies |
| `jpeg_median_ratio` |  | [0.3, 3.0] | per-frame size vs scene median (warn outside) |
| `jpeg_min_bytes_per_px` |  | 0.01 | 15 kB at 1920x1440 = 0.0054 B/px: below this the image is nearly empty (fail) |
| `jpeg_bytes_per_px` |  | [0.02, 0.5] | scene-median file size range, B/px (warn outside; check on real data) |
| `thumb_default` |  | [320, 240] |  |
| `colour_hue_shift_deg` |  | 30.0 |  |
| `colour_min_chroma_tex` |  | 8.0 |  |
| `colour_min_chroma_render` |  | 3.0 |  |
| `colour_top_frames` |  | 4 |  |
| `colour_min_px` |  | 400 |  |
| `colour_erode_px` |  | 2 |  |
| `colour_l_range` |  | [10.0, 95.0] |  |

Gate policy:

- `fail_statuses` = ['fail']
- `worst_n` = 10
- `sheet_statuses` = ['fail', 'warn']
