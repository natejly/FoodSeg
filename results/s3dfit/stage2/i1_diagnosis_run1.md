# I1 diagnosis of run 1 (truth-free; `pipeline/tools/s3f_i1_diag.py`; every number is in `i1_diagnosis_run1.json`)
(a) 276 (cell, item) pairs; 214 above the tolerance 1e-06 mL absolute (77.5 %), 78 above 1e-5 mL; absolute difference median 3.79e-06 / p95 4.57e-05 / max 6.84e-05 mL; relative median 7.47e-08 / p95 2.92e-07 / max 4.84e-07; 76 to 80 % of the cells are above the tolerance in every group of sensor, rung and mask source.
(b) The stored per-view v_ext_ml are float64 (0 of 3306 are exactly float32 numbers); rounding them to float32 would move a cell's median by at most 6.83e-06 mL, the observed maximum is 6.84e-05 mL: float32 storage of the volumes is not the cause.
(c) Worst cell EASY_T0_ip_B_sam_stock / s998030: gate job S_ext_ml 214.75382982503734, published S_ext 214.7538298, fit job median E0 v_ext_ml 214.75376144026723. Gate job against published, all 276 cells: max 4.85e-08 mL = 4.5e-10 relative (0 above the tolerance); fit job against gate job: max 6.84e-05 mL = 4.8e-07 relative (214 above): the two jobs agree with the published value, the fit job's E0 volume is the one that differs.
(d) In the worst cell the extent scale (ext_scale_rel) is identical in the two jobs in all 12 views = True, hP / LP identical = True; the per-view volumes differ by -6.48e-07 ... +2.99e-07. The library's E0 volume is s_ext^3 |det A| V_local, the stock one s_ext^3 scale^3 V_local: the gap is |det A| / scale^3 - 1. SAM 3D stores its pose in float32 (|quat| - 1 up to 6.9e-08), so the determinant is not exactly scale^3.
For 8 of the 12 views of the worst cell the prediction |det(E0.A)| / (s_ext x scale)^3 - 1 equals the observed gap (|difference| <= 1e-12); the other 4 (views 000000, 000016, 000018, 000023) match in size (1e-7 to 8e-7) but not in value (view 0 even has the opposite sign) and were not traced further.
Nothing is edited: the gate record `fit_gates_run1.json` keeps ok_base False; no tolerance, row or library file is changed by this diagnosis. Inputs: the 276 cell files, the gate job's output, results/s3deasy/item_rows.csv (arm S_ext), and the scale / quat arrays of the worst cell's SAM 3D npz files; no truth, no arm comparison.

| view | gate E0 volume mL | fit E0 volume mL | observed gap (fit / gate - 1) | predicted gap (det) | same value | quat norm - 1 |
|---|---|---|---|---|---|---|
| 000000 | 285.03741038 | 285.03743390 | +8.250e-08 | -1.182e-07 | NO | +1.71e-08 |
| 000002 | 365.97117710 | 365.97112369 | -1.459e-07 | -1.459e-07 | yes | -1.47e-08 |
| 000004 | 299.77539651 | 299.77540475 | +2.748e-08 | +2.748e-08 | yes | +1.76e-08 |
| 000006 | 330.43545447 | 330.43544075 | -4.155e-08 | -4.155e-08 | yes | +5.38e-09 |
| 000008 | 221.93928474 | 221.93918511 | -4.489e-07 | -4.489e-07 | yes | -5.36e-08 |
| 000010 | 184.97143154 | 184.97140298 | -1.544e-07 | -1.544e-07 | yes | -2.66e-08 |
| 000012 | 144.80402995 | 144.80407103 | +2.837e-07 | +2.837e-07 | yes | +4.11e-08 |
| 000014 | 158.64691096 | 158.64689158 | -1.222e-07 | -1.222e-07 | yes | +3.89e-09 |
| 000016 | 114.87221687 | 114.87219374 | -2.013e-07 | -3.919e-07 | NO | -1.79e-08 |
| 000018 | 212.73981319 | 212.73967528 | -6.482e-07 | -8.316e-07 | NO | -6.92e-08 |
| 000020 | 216.76784646 | 216.76784760 | +5.244e-09 | +5.244e-09 | yes | +3.47e-09 |
| 000023 | 207.85614299 | 207.85620509 | +2.988e-07 | +1.097e-07 | NO | +3.61e-08 |
