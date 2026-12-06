# Deliberate-defect run on `pipeline/eval/realsession_silsam.py` and `realsession_silsam_run.py` (amendment A11)

**51 of 51 mutants caught** by `pipeline/tests/test_realsession_silsam.py` (a mutant is caught when a test fails on it). Written by `python -m tools.realsession_a11_check mutants`; the unmutated modules pass through the same mechanism (baseline). The repository files are never modified: each mutant is loaded in place of its module by a pytest plugin.

| id | module | area | defect | caught | first failing test | run |
|---|---|---|---|---|---|---|
| M01 | realsession_silsam.py | arms | the blend weight of C4, C5 and T1 is 0.5 | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p0 |
| M02 | realsession_silsam.py | arms | H5 is read from the `only` variant | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p1 |
| M03 | realsession_silsam.py | arms | H6 is read at d2m8 | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p2 |
| M04 | realsession_silsam.py | arms | S_mid divides by 3 | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p3 |
| M05 | realsession_silsam.py | arms | E5 blends H6 | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p4 |
| M06 | realsession_silsam.py | arms | T1 blends S_mid_old | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p5 |
| M07 | realsession_silsam.py | arms | S_mid and S_mid_old swapped | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p0 |
| M08 | realsession_silsam.py | arms | F and F_old swapped in the arms | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p1 |
| M09 | realsession_silsam.py | arms | E6 with the weight 0.25 on plane closing | yes | test_e5_e6_and_t1_are_the_frozen_blends_and_a_gap_is_not_filled | p2 |
| M10 | realsession_silsam.py | arms | S_ext and S_fuse swapped in the arms | yes | test_the_replay_of_the_midterms_cell_equals_fit_real_cell_and_the_midterms_thresholds_apply | p3 |
| M11 | realsession_silsam.py | items | the container and the clutter count as other items | yes | test_label_ids_of_an_item_with_merged_instances_and_the_other_items_of_a_plate | p4 |
| M12 | realsession_silsam.py | neighbour filter | a ring of 3 dilations instead of 6 | yes | test_the_neighbour_filter_is_the_expression_of_build_views | p5 |
| M13 | realsession_silsam.py | neighbour filter | a limit of 200 instead of 20 | yes | test_the_neighbour_filter_is_the_expression_of_build_views | p0 |
| M14 | realsession_silsam.py | neighbour filter | the ring includes the mask itself | yes | test_the_neighbour_filter_is_the_expression_of_build_views | p1 |
| M15 | realsession_silsam.py | hull frames | the floor of the valid frame is 150 px | yes | test_the_valid_frame_rule_is_the_midterms_with_its_floor | p2 |
| M16 | realsession_silsam.py | hull frames | the relative part of the valid frame is 0.5 | yes | test_the_valid_frame_rule_is_the_midterms_with_its_floor | p3 |
| M17 | realsession_silsam.py | hull frames | the valid frame takes the smaller of the floor and the relative part | yes | test_the_valid_frame_rule_is_the_midterms_with_its_floor | p4 |
| M18 | realsession_silsam.py | items | the merged raw labels of an item are not relabelled | yes | test_make_item_collects_every_raw_label_of_a_merged_item | p5 |
| M19 | realsession_silsam.py | items | the other items' points are every labelled point | yes | test_the_chain_path_of_the_hull_equals_the_midterms_cell_on_a_two_item_scan | p0 |
| M20 | realsession_silsam.py | hull frames | a frame without normal tracking is a hull frame | yes | test_the_hull_frames_need_normal_tracking_a_pose_a_camera_and_a_label_map | p1 |
| M21 | realsession_silsam.py | hull views | the other items' pixels are the item's own | yes | test_the_chain_path_of_the_hull_equals_the_midterms_cell_on_a_two_item_scan | p2 |
| M22 | realsession_silsam.py | hull | F is made without the depth rule of the later rule | yes | test_with_three_items_the_other_pixels_and_points_are_the_union_of_the_other_items | p3 |
| M23 | realsession_silsam.py | hull | F_old excludes the voxels under the other items' top | yes | test_with_three_items_the_other_pixels_and_points_are_the_union_of_the_other_items | p4 |
| M24 | realsession_silsam.py | hull | one valid frame is enough for a hull | yes | test_one_valid_frame_is_no_hull_and_a_handful_of_points_is_no_item | p5 |
| M25 | realsession_silsam.py | meshes | two usable meshes are enough (session threshold 2) | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p0 |
| M26 | realsession_silsam.py | items | 5 item points are enough for an item | yes | test_one_valid_frame_is_no_hull_and_a_handful_of_points_is_no_item | p1 |
| M27 | realsession_silsam.py | truth | the plan is never found to carry truth | yes | test_the_plan_lists_pipeline_ids_and_plate_heights_and_no_truth | p2 |
| M28 | realsession_silsam.py | plan | the measured height is looked up by the scan, not the plate | yes | test_the_plan_lists_pipeline_ids_and_plate_heights_and_no_truth | p3 |
| M29 | realsession_silsam.py | s variants | the shift is base - measured | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p4 |
| M30 | realsession_silsam.py | s variants | an item whose base the shift does not reach has an s variant | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p5 |
| M31 | realsession_silsam.py | s variants | the s variant reads the run at shift 0 | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p0 |
| M32 | realsession_silsam.py | s variants | the s variant reads the fits of shift 0 | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p1 |
| M33 | realsession_silsam.py | gate | a failed identity gate does not stop the rows of the cell | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p2 |
| M34 | realsession_silsam.py | statistics | the rows of a failed cell enter the tables | yes | test_the_new_summary_equals_summarize_a8_for_e1_to_e4_and_the_references_are_right | p3 |
| M35 | realsession_silsam.py | statistics | the reference E3 is E1 | yes | test_the_paired_difference_to_e3_and_the_automatic_order_is_not_read | p4 |
| M36 | realsession_silsam.py | statistics | the common-items block is the all-items block | yes | test_gaps_are_counted_and_the_common_items_block_uses_one_set_for_every_arm | p5 |
| M37 | realsession_silsam.py | statistics | the gaps count the rows that have a value | yes | test_gaps_are_counted_and_the_common_items_block_uses_one_set_for_every_arm | p0 |
| M38 | realsession_silsam.py | errors | the signed error is against the shipped gate's volume | yes | test_gaps_are_counted_and_the_common_items_block_uses_one_set_for_every_arm | p1 |
| M39 | realsession_silsam.py | meshes | an item with 2 usable meshes is not reported | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p2 |
| M40 | realsession_silsam.py | tables | the rows file holds every stage order | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | p3 |
| M41 | realsession_silsam.py | columns | the A8 error columns are not used for the base arms | yes | test_the_new_summary_equals_summarize_a8_for_e1_to_e4_and_the_references_are_right | p4 |
| M42 | realsession_silsam.py | statistics | the measured-support block reads the items without an s value | yes | test_the_table_of_a_synthetic_session_gate_s_variants_and_counted_gaps | m42_local |
| M43 | realsession_silsam_run.py | audit | a file under a gt folder is not refused | yes | test_the_read_audit_refuses_a_sheet_a_truth_file_and_a_gt_folder_and_counts_the_rest | p0 |
| M44 | realsession_silsam_run.py | audit | a file named like a truth file is not refused | yes | test_the_read_audit_refuses_a_sheet_a_truth_file_and_a_gt_folder_and_counts_the_rest | p1 |
| M45 | realsession_silsam_run.py | audit | plate_floor.csv is not a refused name | yes | test_the_read_audit_refuses_a_sheet_a_truth_file_and_a_gt_folder_and_counts_the_rest | p2 |
| M46 | realsession_silsam_run.py | run record | the other items of an item are its own labels | yes | test_a_run_record_carries_the_base_kind_the_plane_and_the_labels_of_every_item | p3 |
| M47 | realsession_silsam_run.py | run record | the base-shift guard always passes | yes | test_the_run_record_guard_fails_when_the_planes_built_differ_from_the_shiftable_items | p4 |
| M48 | realsession_silsam_run.py | collect | the lift and the poses are collected | yes | test_collect_copies_the_small_files_and_not_the_lift_the_poses_or_the_views | p5 |
| M49 | realsession_silsam_run.py | shifts | an item has no run at its measured shift | yes | test_the_planned_shifts_of_a_cell_follow_item_shift_and_the_item_shifts_list_the_base_run_first | p0 |
| M50 | realsession_silsam_run.py | replay | the replay of the midterm uses the session's thresholds | yes | test_the_replay_with_two_views_uses_the_midterms_thresholds_and_the_session_uses_three | p1 |
| M51 | realsession_silsam_run.py | shifts | the plan's measured height is ignored by the cell | yes | test_the_planned_shifts_of_a_cell_follow_item_shift_and_the_item_shifts_list_the_base_run_first | p2 |

Not mutated: `one_run` and `cell_task` (they call the pipeline: the rehearsal runs exercise them), `build_item_views` (it needs a scan folder with images: the rehearsal), the formatting-only strings of the tables.

Run record (written by hand from the logs, not by the tool): the rows of shards `p0` to `p5` come from the cluster job 35955436 (six CPU tasks, the test file at commit `8d3a4fbe`; baseline through the plugin: 24 passed in 195 s and 198 s): **50 of 51 caught, M42 survived**. M42's row here is the LOCAL niced re-run (`m42_local`, test file at commit `93f55a01`, which adds the assertion on the measured-support block; the baseline of the unmutated modules was not re-run for it: the test it adds passes on the unmutated modules, checked alone): caught. The first array of that job name (35955114) was cancelled before it ran a test. The modules under test are those of commit `e921bf8c` (unchanged since). This is the record of stage 1; any change of a module in stage 2 needs the run repeated (locally, niced, at most 4 workers: `python -m tools.realsession_a11_check mutants --jobs 3`).
