# SAM 3D on the real plated pipeline (run_meal), strict per-item: documented NEGATIVE (2026-11-30)

Pre-registration `PREREG.md` (+ deviation record at its end), tune tables `tune_tables.md`, frozen choice `FROZEN_S.json` (committed before any TEST row was scored), test tables `test_tables.md`, features `features/`. Synthetic plated dev scenes only; v5/v6/v7 not used. Code: `pipeline/eval/sam3d_plated_{prep,fit,score}.py`, `scripts/bouchet/sam3d_plated.sbatch`; cluster `$PROJ/resume_s3dplated` (code_5b541247 prep, code_3259dab3 GPU/fit/score, COMMIT files).

## Setup actually run
* **167 of 174 dev scenes** (first 167 of the sha1 hash order; GPU-budget deviation recorded in the prereg before the GPU run), 84 TUNE / 83 TEST by the prereg hash split. Strict scored items: TUNE 257, TEST 264 per arm. The stack agent's STACK_PREREG/FROZEN_STACK did not exist, so the split is my own and adoption is judged against S0 (run_meal B), not against C1 + learned correction.
* GT-mask arm: up to 3 SAM 3D `pm` views per item (S1 = largest-mask view, S1c = median of 3). SAM-mask arm (C1 masks): **1 view per item**, so there is no consensus there (its "cons" = the single view).
* S0 here: TUNE GT 24.9 / SAM 33.6, TEST GT 27.3 / SAM 30.3 (167-scene subsets; LADDER's 25.5 / 31.3 are on all 174 scenes).
* GPU: smoke 0.67 h + GT arm 4 shards 1.68 h + SAM arm 2 shards 0.96 h = **about 3.3 GPU-h** (cap 4). 5.12 s per view, 29 s model load. 413 smoke views were reused. Coverage: 514 of 517 GT-arm items, 610 of 660 SAM-arm items got a SAM 3D volume (the rest keep S0).

## Arm table (median strict per-item APE [scene-clustered 95 % CI]; change vs S0 paired; dish = median per-scene dish-total APE)
Selection on TUNE (GT masks): S1 over {flat, table clip} x {single, cons} -> **table clip, 3-view consensus**; S2 over alpha {0.5, 1.0} x weights {single, cons} -> **single-view weights, alpha 0.5**. (Table clip beat the dish-raised flat clip by 1.2; all four S1 candidates were 36.9-39.0 on TUNE.)

| arm | split / masks | S0 | S1 (midterm method, consensus, table clip) | S2 (allocation, alpha 0.5) |
|---|---|---|---|---|
| per-item | TUNE, GT | 24.9 [20.8, 29.0] | 36.9 [32.4, 42.2], +12.0 [+5.7, +18.2] | 27.1 [24.2, 31.2], +2.2 [-0.9, +5.5] |
| per-item | TUNE, SAM | 33.6 [27.4, 39.4] | 42.7 [36.2, 47.5], +9.1 [+1.6, +16.6] | 32.9 [29.4, 38.9], -0.7 [-4.4, +4.7] |
| per-item | **TEST, GT** | 27.3 [23.1, 32.5] | 39.1 [31.7, 44.9], **+11.8 [+4.9, +18.6]** | 30.9 [23.6, 35.9], +3.6 [-1.1, +7.4] |
| per-item | **TEST, SAM** | 30.3 [25.6, 36.3] | 41.7 [35.3, 48.4], **+11.4 [+5.4, +18.1]** | 31.8 [25.3, 37.2], +1.5 [-2.5, +5.7] |
| dish total | TEST, GT | 18.3 | 22.9 | 18.3 (unchanged by construction) |
| dish total | TEST, SAM | 15.1 | 26.1 | 15.1 |

Strata on TEST GT (S0 -> S1): bowl 31.0 -> 52.7, plate 24.1 -> 29.5, stacked 33.0 -> 39.7, touching 45.9 -> 50.7, isolated 20.6 -> 38.3, small 55.8 -> 56.6. SAM 3D is worse in every stratum, most for bowls and isolated items. Per-item % under 10 %: S0 21 / S1 15 (GT, TEST).

## Does S2 help allocation? No.
Mean absolute share error inside GT touching groups (pp, 238 members TEST GT): S0 9.0, S1-weights 8.9, S2 8.7; TUNE 9.3 / 9.8 / 9.4. Differences of 0.1-0.5 pp are noise, and the per-item APE of S2 is not better than S0 (TEST GT +3.6 [-1.1, +7.4]; SAM +1.5 [-2.5, +5.7]). Full replacement of the split (alpha 1.0) is clearly worse on TUNE (+9.7 [+4.6, +14.8]). SAM 3D volumes are too noisy per item (the 1-view and 3-view versions were the same on TUNE) to carry the allocation that the GT partition would (LADDER: -6 pp oracle). The dish total is preserved exactly by construction.

## Against the midterm and earlier claims
* Midterm: 3.8-16.5 % on 4 real single items vs 8-35 % for the envelope. Here, on plated multi-item scenes under run_meal, the same method is **27 to 30 % points worse than nothing but 12 pp worse than the shipped carve** (39 % vs 27 %), and worse than carve in every stratum. The midterm result does not transfer: it was 4 items, isolated, on a real table, with the plane as the only support; here items touch (SAM 3D sees a mask with neighbours), sit on plates and bowls (the clip surface is approximate) and many are small or piled.
* Consistent with the earlier synthetic verdicts: extent-scaled SAM 3D worse than the envelope on nvpilot (49 vs 41), fused worse than carve + frac (MF3D, NV-3D), SAM 3D partition not better than nearest-surface, 3-view consensus 17.2 vs learned 14.4.
* Consensus helps a little (S1c vs S1 single, TUNE flat 38.1 vs 39.0; table 36.9 vs 38.4), not enough.

## S3 features
`results/sam3d_plated/features/features_gt.csv` (517 items) and `features_sam.csv` (660 items): per kept item the SAM 3D volumes (single / consensus, flat / table clip), ratios to the carve volume `s0_ml`, view count and spread, group id/size, SAM share vs run_meal share, ICP residual, extent scale, dish dz, TUNE/TEST flag (my split; keyed by set + scene so the stack agent can regroup) and `target_ml` (GT, for evaluation only, not a feature). Not tested inside the learned correction here (that stack did not exist). Given S1 is 12 pp worse by itself, I expect little from the ratio feature, but that is untested; note SAM-arm coverage is 1 view per item and 167 scenes.

## Verdict
**Not adopted, documented negative.** S1 (midterm method) is significantly worse than run_meal B on TEST in both mask arms (+11.8 and +11.4, CIs exclude 0 on the wrong side). S2 (allocation) does not improve per-item APE or the share error (CIs include 0). S4 (underside fill for stacked/bowl items) was not run: S1's error is not an underside problem (it is worst for isolated items and bowls), so the premise for S4 was not met. Caveats: 167 of 174 scenes; single view in the SAM arm; flat table/raised clip rather than the curved dish; build_views uses raw ARKit poses and relies on ICP; the stack-agent comparison was impossible, so the S3 features remain the only open route.
