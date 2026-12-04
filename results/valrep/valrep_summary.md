# VAL repeat captures: lists and counts

scene = one of the listed validation plate scenes (existing T2 capture valid); repeat k passes iff every gate of eval.valrep.qa_rep passes; valid T2 captures of a scene = 1 (the existing one) + passing repeats

* scenes: 95; repeats rendered per scene: 2 (rep2, rep3); failed repeats: 4 ({'e2_only': 4})
* scenes with 3 valid T2 captures (the existing one + both repeats): **92**; with at least 2: **94**; distribution of the number of valid captures: {'1': 1, '2': 2, '3': 92}

* rep2: 93 pass; classes {'e2_only': 2, 'pass': 93}
* rep3: 93 pass; classes {'e2_only': 2, 'pass': 93}

## Failures (repeat, class, reason)

* s992220 rep3: e2_only: qa_gate: synth.qa_gate on the repeat scan: ['E2_near_plane']
* s993213 rep2: e2_only: qa_gate: synth.qa_gate on the repeat scan: ['E2_near_plane']
* s993213 rep3: e2_only: qa_gate: synth.qa_gate on the repeat scan: ['E2_near_plane']
* s993225 rep2: e2_only: qa_gate: synth.qa_gate on the repeat scan: ['E2_near_plane']

## How the repeats differ from the existing T2 captures (per-repeat quantiles over the scenes)

* n_repeats: 190
* start_azimuth_offset_abs_deg: {'n': 190, 'min': 0.558, 'p25': 31.814, 'median': 78.75, 'p75': 139.064, 'max': 179.672}
* path_diff_after_derotation_pos_mm_median: {'n': 190, 'min': 17.912, 'p25': 24.829, 'median': 28.156, 'p75': 32.377, 'max': 43.664}
* path_diff_after_derotation_view_dir_deg_median: {'n': 190, 'min': 3.207, 'p25': 4.164, 'median': 4.555, 'p75': 5.029, 'max': 6.721}
* drift_trans_diff_mm_median: {'n': 190, 'min': 4.141, 'p25': 11.749, 'median': 17.113, 'p75': 23.162, 'max': 55.51}
* drift_rot_diff_deg_median: {'n': 190, 'min': 0.633, 'p25': 1.954, 'median': 3.458, 'p75': 4.939, 'max': 12.559}
* drift_trans_mm_median_repeat: {'n': 190, 'min': 1.356, 'p25': 7.33, 'median': 11.077, 'p75': 16.83, 'max': 36.792}
* drift_trans_mm_median_existing_t2: {'n': 190, 'min': 1.788, 'p25': 7.643, 'median': 11.343, 'p75': 16.486, 'max': 44.196}
* drift_rot_deg_median_repeat: {'n': 190, 'min': 0.36, 'p25': 1.457, 'median': 2.376, 'p75': 3.562, 'max': 11.011}
* drift_rot_deg_median_existing_t2: {'n': 190, 'min': 0.493, 'p25': 1.501, 'median': 2.403, 'p75': 3.672, 'max': 7.331}
* luminance_ratio_rep_over_t2: {'n': 190, 'min': 0.944, 'p25': 0.99, 'median': 0.999, 'p75': 1.007, 'max': 1.044}
* resid_std_conf2_mm_median_repeat: {'n': 190, 'min': 1.685, 'p25': 2.207, 'median': 2.532, 'p75': 3.157, 'max': 72.655}
* resid_std_conf2_mm_median_existing_t2: {'n': 190, 'min': 1.673, 'p25': 2.196, 'median': 2.507, 'p75': 3.212, 'max': 72.937}
* low_conf_share_repeat: {'n': 190, 'min': 0.009, 'p25': 0.01, 'median': 0.036, 'p75': 0.043, 'max': 0.062}
* low_conf_share_existing_t2: {'n': 190, 'min': 0.009, 'p25': 0.01, 'median': 0.034, 'p75': 0.042, 'max': 0.06}
