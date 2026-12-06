# Deliberate-defect run on `pipeline/eval/realsession_support.py` (amendment A9)

**80 of 80 mutants caught** by `pipeline/tests/test_realsession_support.py` (a mutant is caught when a test fails on it). Written by `python -m tools.realsession_a9_mutants`; the unmutated module passes through the same mechanism (baseline: pass). The repository file is never modified: each mutant is loaded in place of the module by a pytest plugin.

| id | area | defect | caught | first failing test |
|---|---|---|---|---|
| M01 | units | the fit's floor in metres instead of millimetres | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M02 | units | the fit's floor with the wrong factor (1e2) | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M03 | minimum test | the minimum flag inverted | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M04 | minimum test | one-sided: every base at or below the floor is flagged | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M05 | minimum test | tolerance of 0.1 mm instead of 1e-6 | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M06 | minimum test | no base counts as at the minimum | yes | test_minimum_flag_is_the_fits_floor_and_nothing_else |
| M07 | kinds of base | a dish lift of exactly 1 mm builds a flat base | yes | test_the_kinds_of_base_and_which_ones_the_shift_reaches |
| M08 | kinds of base | a ring lift of 0 builds a ring plane | yes | test_the_kinds_of_base_and_which_ones_the_shift_reaches |
| M09 | kinds of base | curved and flat swapped | yes | test_the_kinds_of_base_and_which_ones_the_shift_reaches |
| M10 | kinds of base | a curved surface counts as reached by the shift | yes | test_the_kinds_of_base_and_which_ones_the_shift_reaches |
| M11 | kinds of base | a fused plane counts as reached by the shift | yes | test_the_kinds_of_base_and_which_ones_the_shift_reaches |
| M12 | slope | sign of the slope (per mm lowered instead of raised) | yes | test_slope_from_the_plus_minus_one_millimetre_runs_and_its_sign |
| M13 | slope | denominator h instead of 2h | yes | test_slope_from_the_plus_minus_one_millimetre_runs_and_its_sign |
| M14 | slope | denominator 2 whatever h | yes | test_slope_from_the_plus_minus_one_millimetre_runs_and_its_sign |
| M15 | slope | percent without the factor 100 | yes | test_slope_from_the_plus_minus_one_millimetre_runs_and_its_sign |
| M16 | support error | support error with the sign of the shift | yes | test_measured_support_shift_is_measured_minus_base_used_and_puts_the_base_at_the_measured_height |
| M17 | measured shift | shift = base - measured (the wrong direction) | yes | test_measured_support_shift_is_measured_minus_base_used_and_puts_the_base_at_the_measured_height |
| M18 | measured shift | shift rounded to 0.1 mm | yes | test_measured_support_shift_is_measured_minus_base_used_and_puts_the_base_at_the_measured_height |
| M19 | measured shift | a shift of -0.0 is not normalised | yes | test_measured_support_shift_is_measured_minus_base_used_and_puts_the_base_at_the_measured_height |
| M20 | distance | distance in metres instead of millimetres | yes | test_distance_is_the_horizontal_part_of_the_vector_in_mm |
| M21 | distance | the part along the normal is not removed | yes | test_distance_is_the_horizontal_part_of_the_vector_in_mm |
| M22 | distance | the normal is not normalised | yes | test_distance_is_the_horizontal_part_of_the_vector_in_mm |
| M23 | file name | a shift tag without its sign | yes | test_shift_zero_is_the_identity |
| M24 | file name | a shift tag of -0.000 | yes | test_shift_zero_is_the_identity |
| M25 | identity gate | relative tolerance 1e-2 | yes | test_shift_zero_is_the_identity |
| M26 | identity gate | E1 of the row against the carve of the re-run | yes | test_shift_zero_is_the_identity |
| M27 | identity gate | the envelope of the row against the carve of the re-run | yes | test_shift_zero_is_the_identity |
| M28 | identity gate | a cell passes when ANY item reproduces its row | yes | test_a_failing_identity_gate_stops_the_cell_and_an_exception_is_an_error_record |
| M29 | identity gate | a failing gate does not stop the cell | yes | test_a_failing_identity_gate_stops_the_cell_and_an_exception_is_an_error_record |
| M30 | item lookup | an item is looked up by an id that differs | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M31 | plate_floor.csv | 100 mm is rejected | yes | test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line |
| M32 | plate_floor.csv | 0 mm is rejected | yes | test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line |
| M33 | plate_floor.csv | no upper limit | yes | test_plate_floor_non_numeric_or_out_of_range_value_is_a_clear_message[100.5] |
| M34 | plate_floor.csv | a negative value is accepted | yes | test_plate_floor_non_numeric_or_out_of_range_value_is_a_clear_message[-1] |
| M35 | plate_floor.csv | an exponent is accepted as a number | yes | test_plate_floor_non_numeric_or_out_of_range_value_is_a_clear_message[1e1] |
| M36 | plate_floor.csv | an unknown plate id is accepted | yes | test_plate_floor_unknown_plate_id_names_the_line_the_id_and_the_known_plates |
| M37 | plate_floor.csv | the plate id is matched without regard to case | yes | test_plate_floor_unknown_plate_id_names_the_line_the_id_and_the_known_plates |
| M38 | plate_floor.csv | a duplicate plate id is accepted | yes | test_plate_floor_other_faults_each_have_a_message |
| M39 | plate_floor.csv | any two-field first line is a header | yes | test_plate_floor_other_faults_each_have_a_message |
| M40 | plate_floor.csv | a line with more than two fields is accepted | yes | test_plate_floor_other_faults_each_have_a_message |
| M41 | plate_floor.csv | the plates without a line are the plates with a line | yes | test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line |
| M42 | plate_floor.csv | a missing file is an error of the command | yes | test_plate_floor_missing_file_is_a_clear_message_and_find_returns_none |
| M43 | plate_floor.csv | a byte-order mark is not skipped | yes | test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line |
| M44 | plate_floor.csv | a comment line is read as data | yes | test_plate_floor_file_parses_comments_blank_lines_bom_and_lists_plates_without_a_line |
| M45 | shifts of a cell | measured shift computed as base - measured | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M46 | shifts of a cell | no run at +1 mm | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M47 | shifts of a cell | the plate lookup uses the scan folder | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M48 | resume | a finished run is run again | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M49 | resume | an error record is always run again | yes | test_an_error_record_is_kept_on_a_second_call_and_replaced_only_with_retry_errors |
| M50 | guard | the guard accepts fewer planes than items | yes | test_run_record_guard_needs_the_shift_to_have_been_applied_exactly_once_per_shiftable_item |
| M51 | guard | the guard accepts more planes than items | yes | test_run_record_guard_counts_the_items_whose_base_the_shift_reaches |
| M52 | table | the slope of E1 from the carve volumes and of E2 from the plane volumes | yes | test_tables_without_plate_floor_print_a_to_d_alone |
| M53 | table | the runs at -1 and +1 mm swapped | yes | test_tables_without_plate_floor_print_a_to_d_alone |
| M54 | table | E1s and E2s swapped | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M55 | table | the plate lookup of the table uses the scan folder | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M56 | table | the measured shift computed as base - measured | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M57 | table | the support error with the wrong sign | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M58 | table | the minimum flag inverted in the table | yes | test_tables_without_plate_floor_print_a_to_d_alone |
| M59 | table | the floor is active only above 5 mm | yes | test_the_floor_is_active_from_exactly_five_millimetres_of_band_median_and_a_ring_base_at_five_is_flagged |
| M60 | table | the slope in % of the truth taken against E1 | yes | test_tables_without_plate_floor_print_a_to_d_alone |
| M61 | table | the slope of E2 in % of its own volume taken against E1 | yes | test_tables_without_plate_floor_print_a_to_d_alone |
| M62 | table | the errors of E1s to E4s against the shipped volume instead of the truth | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M63 | table | the A8 tables of the two row sets exchanged | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M64 | table | the substituted rows keep the old E1 error | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M65 | expectation | E1s within 50 % instead of 5 % | yes | test_expectation_groups_rows_by_their_own_flag_and_applies_the_5_percent_and_above_zero_tests |
| M66 | expectation | E2s 'high' means below 0 | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M67 | expectation | E1 'low' means above 0 | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M68 | expectation | the 'at the floor' group takes the rows that are not at the floor | yes | test_tables_with_plate_floor_reuse_the_a8_functions_and_move_the_base_to_the_measured_height |
| M69 | table | the median of the slope range is the upper middle element | yes | test_the_median_of_the_slope_range_is_the_median_for_an_even_number_of_items |
| M70 | cells | every cell is a guided (FROZEN1) cell | yes | test_masks_list_names_the_saved_mask_folders_of_the_scored_cells |
| M71 | cells | the automatic order is read | yes | test_cell_runner_runs_shift_zero_first_then_pm1_then_the_measured_shifts_and_is_resumable |
| M72 | command line | the session's default reference is the density | yes | test_cli_table_default_reference_is_displacement_and_masks_list_names_the_masks_of_scored_cells |
| M73 | command line | a shard takes the cells from its number on, not every nth | yes | test_cli_run_takes_every_nth_cell_for_a_shard_and_reports_the_counts |
| M74 | command line | the default plate_floor.csv is looked for next to scans.csv | yes | test_cli_without_plate_floor_csv_says_so_in_one_line_and_prints_a_to_d |
| M75 | command line | a faulty plate_floor.csv does not stop the command | yes | test_cli_a_faulty_plate_floor_csv_stops_run_and_table_with_a_message_and_runs_nothing[plate_id,mm\nP99,3\n-2-`P99` |
| M76 | command line | masks-list names the folder without the root/ prefix | yes | test_masks_list_names_the_saved_mask_folders_of_the_scored_cells |
| M77 | staging | the staged masks are linked from the wrong arm folder | yes | test_stage_root_copies_the_result_file_links_the_masks_and_names_what_is_missing |
| M78 | captures | the orbit centre is not restored after the run | yes | test_capture_support_adds_the_centroid_and_the_orbit_centre_and_restores |
| M79 | captures | the centroid is the maximum of the points | yes | test_capture_support_adds_the_centroid_and_the_orbit_centre_and_restores |
| M80 | captures | the orbit centre is the camera aim of the wrong call | yes | test_capture_support_adds_the_centroid_and_the_orbit_centre_and_restores |

Not mutated: `rerun_masks_first_shifted` (it calls the pipeline; the rehearsal runs exercise it and the identity gate compares their shift-0 results with the committed readout) and the formatting-only strings of the tables.
