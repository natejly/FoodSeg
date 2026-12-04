#!/usr/bin/env python
"""PAR/claims audit of `realscans` (docs/REAL_CHECK.md, docs/REAL_MASKS.md): build results/par_claims/realscans.json and
results/par_claims/realscans.md from the claim records below.

Every quote is checked to be a verbatim substring of the cited line of the cited document (the script stops otherwise).
All numbers in the records come from files opened or produced by the scripts realscans_01..04 (outputs in
results/par_claims/realscans_recompute/) or from the committed files named in each record.

Run: /home/nate/venvs/foodseg-cls/bin/python -I results/par_claims/scripts/realscans_build_claims.py
"""
import collections
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = os.path.join(ROOT, 'results', 'par_claims')
RC = 'docs/REAL_CHECK.md'
RM = 'docs/REAL_MASKS.md'
S1 = 'results/par_claims/scripts/realscans_01_realcheck_recompute.py'
S2 = 'results/par_claims/scripts/realscans_02_realmask_recompute.py'
S3 = 'results/par_claims/scripts/realscans_03_crosschecks.py'
S4 = 'results/par_claims/scripts/realscans_04_derived.py'

claims = []


def add(**kw):
    claims.append(kw)


# ------------------------------------------------------------------------------------------------ REAL_CHECK
add(doc=RC, line=5,
    quote='The volume truth in `data/demo_truth.json` (90.5 mL, 252 mL) is the weighed mass divided by a handbook density (1.0, 1.1 g/mL); it is **not** a measured volume (no water displacement was done).',
    numbers='Truth volumes 90.5 mL (kiwi, 95 g) and 252 mL (sweet potato, 270 g), said to be mass / handbook density (1.0, 1.1 g/mL); every error percentage of both documents is against these two volumes.',
    source_file='results/frozen/real/real_table.json (vol_true, mass_true; committed); data/demo_truth.json (git-ignored, exists only in /home/nate/Thesis/data/, not in the state-of-work-and-fixes worktree); derivation stated in results/error_budget/README.md:15',
    source_key='rows[].vol_true and rows[].mass_true; demo_truth.json[scan][item].volume_ml / mass_g',
    value_in_file="kiwi 90.5 mL / 95 g, sweet potato 252 mL / 270 g (both scans). results/error_budget/README.md:15: 'GT volumes are not measured (they equal mass / handbook density: 95 g/1.05, 270 g/1.0714)'",
    recomputed=dict(value='Implied density = mass / volume: kiwi 95 / 90.5 = 1.050, sweet potato 270 / 252 = 1.071 g/mL. Mass / (1.0, 1.1) would be 95.0 and 245.5 mL. The masks-first raw volumes against those are +4.0 / +5.1 / -5.2 / +1.3 % (median abs 4.6 %) instead of +9.2 / +2.4 / -0.5 / -1.3 % (median abs 1.8 %).', script=S4),
    plates_only='n/a (a statement about the truth values of both scans). Plate scan: raw volumes +9.2 / +2.4 % against the file truth, +4.0 / +5.1 % against mass / (1.0, 1.1).',
    later_fate="Repeated in docs/BAYES_FUSION.md:94. results/error_budget/README.md:15 gives the matching derivation (95 g / 1.05, 270 g / 1.0714) and says the volumes are not measured; results/error_budget/MASS_BUDGET.md:12 calls the same volumes 'displacement, implied density 1.05 / 1.07'. The repository therefore does not settle whether a displacement was done; no primary record was found. Not corrected in docs/REAL_CHECK.md.",
    verdict='WRONG',
    reason='The file says otherwise: 95 g / 90.5 mL = 1.050 and 270 g / 252 mL = 1.071 g/mL. 1.0 and 1.1 g/mL are the pipeline whole-item material densities (tables_runs.csv, column density), not the density behind the truth volumes. The choice matters: with the densities the sentence names, the same raw volumes are +4.0 / +5.1 / -5.2 / +1.3 %.',
    proposed_banner='Correction: the truth volumes 90.5 / 252 mL equal mass / 1.050 and mass / 1.071 g/mL (results/error_budget/README.md:15), not mass / (1.0, 1.1); whether they were derived or measured is to be confirmed by the owner before a thesis states it.')

add(doc=RC, line=14,
    quote='On the weighed items it lowers every volume to 21-31 % below truth (N = 4 scan-item pairs; raw pipeline volumes are -1.3 to +9.2 % off).',
    numbers='Learned correction (stack_sam_v2) ON: -26.1 / -30.6 / -22.4 / -20.8 % (plate kiwi, plate sweet potato, towel kiwi, towel sweet potato); OFF: +9.2 / +2.4 / -0.5 / -1.3 %. N = 4 scan-item pairs, masks-first order (stored SAM 3 masks, oracle names).',
    source_file='results/realcheck/tables.json; results/realcheck/tables_runs.csv',
    source_key="tables.json T2['<scan>|<item>'].raw / .corr; tables_runs.csv rows tag=base, n=all, columns raw, corr",
    value_in_file='raw 98.801 / 257.998 / 90.047 / 248.742 mL; corrected 66.920 / 174.992 / 70.249 / 199.519 mL (plate kiwi, plate sweet potato, towel kiwi, towel sweet potato)',
    recomputed=dict(value='Errors against 90.5 / 252 mL: corrected -26.06 / -30.56 / -22.38 / -20.83 % (range 20.8-30.6 %); corrected volume lower than raw in 140 of 140 run rows; corrected / raw at all frames 0.68 / 0.68 / 0.80 / 0.78; tables.json T2 equals tables_runs.csv (max difference 0.0 mL).', script=S1 + ' ; ' + S3),
    plates_only='Plate scan, N = 2 items: corrected -26.1 / -30.6 % (26-31 %, not 21-31 %); raw +9.2 / +2.4 %.',
    later_fate='Not withdrawn and acted on: FROZEN-1 runs with the correction OFF (docs/FROZEN_CONFIG.md section 9 cites this table; results/frozen/real_runs/runs/*/real/*.json: volume_ml equals volume_pipeline_ml). The shipped plated stack would switch it ON (docs/REAL_MASKS.md 1.2). COORDINATION.md L334 (corrfit): it hurts with SAM masks (DEV-25, 14.8 -> 17.9) and helps with GT masks (DEV-40, 16.6 -> 13.4), so the sign is specific to this input; REAL_CHECK itself lists the general question as not concluded (line 313).',
    verdict='HOLDS',
    reason='Traces exactly. The direction is the same in all four pairs, but the four are two scans of one meal, not four samples. The corrected output also depends strongly on frame count (plate kiwi 86.5 mL at 12 frames, 66.9 mL at all frames: tables_runs.csv). Order: masks-first.',
    proposed_banner=None)

add(doc=RC, line=14,
    quote='Median absolute volume error 1.8 % raw vs 24.2 % corrected (N = 4).',
    numbers='Median absolute volume error 1.8 % raw (mean 3.3 %) and 24.2 % corrected (mean 25.0 %), N = 4 scan-item pairs (2 plate, 2 paper towel), masks-first order.',
    source_file='results/realcheck/tables.json; results/realcheck/tables_runs.csv; truth results/frozen/real/real_table.json',
    source_key='tables.json T2 raw / corr; tables_runs.csv base n=all',
    value_in_file='raw errors +9.172 / +2.380 / -0.500 / -1.293 %; corrected -26.055 / -30.559 / -22.376 / -20.826 %',
    recomputed=dict(value='median |raw error| = (1.293 + 2.380) / 2 = 1.836 (a median of four is the mean of the middle two), mean 3.336; corrected median 24.216, mean 24.954. Plate scan only (N = 2): raw 5.776 %, corrected 28.307 %. Towel scan only: raw 0.896 %. Automatic order, same four cells (results/frozen/real/real_table.json, BASE): +12.34 / +4.03 / -13.19 / -10.99 %, median abs 11.66 %, plate only 8.19 %. Against mass / (1.0, 1.1) (see claim C01) the masks-first median is 4.56 %.', script=S1 + ' ; ' + S4),
    plates_only='Plate scan, N = 2 items: raw median abs 5.8 % (+9.2, +2.4); corrected 28.3 %. The 1.8 % is carried by the paper-towel scan (0.9 %).',
    later_fate="COORDINATION.md L984-986 (2026-12-03 23:06 CST MAIN): 'The 1.8 % median of REAL_CHECK holds for the stored masks only.' The automatic chain (run_meal segment=True, what FROZEN-1 does) gives median abs 11.7 % on the same four cells (results/frozen/real/real_table.md; docs/REAL_MASKS.md 3.1). Neither is stated in docs/REAL_CHECK.md.",
    verdict='HOLDS_PLATES_DIFFER',
    reason='True as computed (mixed set, N = 4, masks-first). On the one real plate it is 5.8 % (N = 2), and the paper-towel scan is not a plate. The value is also order dependent (automatic chain 11.7 %).',
    proposed_banner='1.8 % is the masks-first value over four cells (one plate scan, one paper-towel scan); on the plate scan alone it is 5.8 % (N = 2 items), and the automatic chain gives 11.7 % on the same cells (docs/REAL_MASKS.md, results/frozen/real/real_table.md).')

add(doc=RC, line=71,
    quote='the adopted pipeline with the learned correction OFF is within 1.3 % of the handbook-density volume for three of four items and +9.2 % for the kiwi on the plate',
    numbers='Raw volume errors +9.2 / +2.4 / -0.5 / -1.3 %; the sentence says three of four items are within 1.3 % (also in the bottom line, line 23: "within 1.3 % (3 of 4)").',
    source_file='results/realcheck/tables.json; results/realcheck/tables_runs.csv; results/realcheck/sizing.json (signed_err_pct)',
    source_key='tables.json T2 raw; sizing.json signed_err_pct',
    value_in_file='signed_err_pct 9.172, 2.380, -1.293, -0.500 (plate kiwi, plate sweet potato, towel items)',
    recomputed=dict(value='|error| <= 1.3 %: 2 of 4 (the two towel items); <= 2.4 %: 3 of 4. The plate sweet potato is 257.998 mL against 252 mL = +2.38 %.', script=S1),
    plates_only='Plate scan: +9.2 / +2.4 % (0 of 2 items within 1.3 %).',
    later_fate='Not corrected in the document. In the automatic order the four items are +12.3 / +4.0 / -13.2 / -11.0 % (results/frozen/real/real_table.md).',
    verdict='WRONG',
    reason='The file says otherwise: three of four items are within 2.4 %, only two of four within 1.3 %. The plate sweet potato is +2.4 %.',
    proposed_banner='Correction: three of four items are within 2.4 % (two of four within 1.3 %), the plate kiwi is +9.2 %; masks-first order, N = 4 cells from 2 scans.')

add(doc=RC, line=23,
    quote='The real error budget is the support lift (4-11 mm) and the halo, and the shipped default already handles it',
    numbers='Support lift 4-11 mm (quoted from REAL_AND_DEFAULTS.md; row 3 of section 0 re-measures it: local ring 8.5 / 10.2 mm plate and 4.4 / 5.3 mm towel, shipped flat lift 6.3 / 5.4 and 5.0 / 5.0 mm); no halo figure; shipped default within 1.3 % (3 of 4) and 9.2 % of truth (see claim C04). Masks-first order.',
    source_file='results/realcheck/gravity.json (ring lift); results/realcheck/tables_runs.csv (dish_dz_mm; tag maskev = support_local + halo_fix + mask_carve); docs/STATE_OF_WORK.md:112 (the quoted 4-11 mm)',
    source_key='gravity.json[].sets.refined.items.<item>.ring_const_mm_above_used, ring_status; tables_runs.csv dish_dz_mm (base, n=all), maskev vs base',
    value_in_file="ring (refined): plate kiwi 8.476 (status 'fallback:views disagree 2.2 mm'), plate sweet potato 10.158 ('fallback:ring spread 4.7 mm'), towel kiwi 4.379 ('ok'), towel sweet potato 5.326 ('ok'); dish_dz_mm 6.270 / 5.447 (plate), 5.000 / 5.000 (towel); maskev vs base mean -3.495 % over 12 rows; the word 'halo' occurs once in the document (this line)",
    recomputed=dict(value='Lift values read and compared; support-plane maxima of section 0 row 2: gravity-plane offset <= 1.212 mm (raw) / 0.476 mm (refined), rim-normal shift <= 1.689 mm (raw, N = 2) / 0.427 mm (refined, N = 4); 1.2 mm x 33.0 cm2 = 3.97 mL = 4.0 % of the plate kiwi. maskev vs base on the 8 frame-matched rows (see claim C11): mean -3.306 %, SD 1.580; plate scan only (4 rows) mean -3.035 %. Automatic order on the same cells: +12.3 / +4.0 / -13.2 / -11.0 %.', script=S1 + ' ; ' + S4),
    plates_only='Plate scan, N = 2 items: ring 8.5 / 10.2 mm (both estimates carry status fallback, i.e. the pipeline rejected them), flat lift 6.3 / 5.4 mm (inside the quoted 4-11 mm); maskev -3.0 % mean over 4 matched rows; automatic order +12.3 / +4.0 %.',
    later_fate="The 'shipped default' of this sentence is the masks-first order. docs/REAL_MASKS.md (2026-12-04) shows the automatic order, which is what the pipeline ships, gives plate +12.3 / +4.0 % and towel -13.2 / -11.0 % (refinement refused on the towel scan). COORDINATION.md L984-986 says the REAL_CHECK figures hold for stored masks only. COORDINATION.md L771 (Madima23, single view) finds a flat ring plane 5.8 mm above the item base on a dish, same order as the lift here.",
    verdict='OVERSTATED',
    reason="The lift is measured (values trace; on the plate scan the ring estimates carry status 'fallback', so the applied lift is the flat step 6.3 / 5.4 mm). But no error budget was measured on the real scans: the halo is never measured in the text, the only trace is the maskev ablation (a bundle of three switches), and 'the shipped default already handles it' is true only for the masks-first order, contradicted for the automatic order a day later.",
    proposed_banner='Masks-first order only, N = 4 cells; no error budget was measured on the real scans; the automatic chain gives +12 / +4 % (plate) and -13 / -11 % (towel) (docs/REAL_MASKS.md).')

add(doc=RC, line=11,
    quote='The gate fired in 0 of 70 pipeline runs (N = 70 runs: 34 base, 36 variants; the 6 `noup` runs have no gate).',
    numbers='Fused table normal vs ARKit +Y 0.18 / 0.28 deg refined and 0.79 / 0.35 deg raw (plate / towel); 2-degree gate fired in 0 of 70 runs; third scan (stored fused cloud) 0.69-0.74 deg. Masks-first order.',
    source_file='results/realcheck/gravity.json; results/realcheck/tables_runs.csv; results/realcheck/plytilt.json',
    source_key='gravity.json[].sets.{raw,refined}.fit_tilt_deg and gate_fallback_fires; tables_runs.csv columns fallback, tilt_deg (140 rows = 70 runs); plytilt.json coarse.tilt_deg, low_band.tilt_deg',
    value_in_file='fit_tilt_deg plate 0.787 raw / 0.184 refined, towel 0.351 / 0.282; fallback False in 140 of 140 rows; plytilt 0.744 (25,105 inliers) and 0.688 (25,292 inliers), 96,609 points',
    recomputed=dict(value='70 runs, gate fired 0, 6 noup runs without a gate; tilt 0.120-0.400 deg (34 base runs), 0.142-0.374 (nosl, maskev, dish_a_p70, dish_s), 0.351-0.905 (norefine). Plate scan only: 35 runs, 0 fired, 3 without a gate. Over the 128 path-runs of results/realmask/cells (both stage orders, both scans) the plane tilt is 0.146-0.787 deg, none >= 2 deg.', script=S1 + ' ; ' + S3),
    plates_only='N = 1 plate scan: fused normal 0.18 deg refined / 0.79 raw, per-frame median 0.32 / 0.81; gate fired in 0 of 35 plate runs (32 with a gate).',
    later_fate='Consistent with later work (docs/POSE_DEPTH_REFINE.md and docs/POSE_REALISTIC.md quote 0.79 / 0.18 and 0.35 / 0.28). COORDINATION.md L138-142 states the 2 deg is a simulator artefact; L923-924 corrects that the simulator pose ROTATION inconsistency is about twice the real one (translation matches, ratio 1.13). With COLMAP free poses the gate does fire on the plate scan (2 of 2 subsets, 2.87-2.93 deg; see claim C08).',
    verdict='HOLDS',
    reason='Traces to files. The 70 runs are not 70 samples: effective N is 2 scans of one meal and one device, tables assumed level; the document states these limits (section 0 row 1, caveats (i)-(iii)).',
    proposed_banner=None)

add(doc=RC, line=15,
    quote='Plate scan: the arm declined ("no clean rim circle") and fell back to the stock fit, volumes -0.7 / -0.5 % vs base (N = 1 run each). Towel scan: the arm **fitted a rim to a paper towel** (rim height 17.9 mm, radius 70 mm, MAD 3.0 mm, 8 of 12 sectors) and lowered the volumes by 7.8 / 6.3 % (N = 1 run each; 10.2 / 6.8 % at 48 frames, N = 2).',
    numbers='Dish-fit arm a_p70 vs base: plate scan -0.7 / -0.5 % (all frames; arm declined); towel scan -7.8 / -6.3 % (all frames), -10.2 / -6.8 % (48 frames, N = 2); hook control dish_s on the plate -0.7 / -0.5 %. Masks-first order.',
    source_file='results/realcheck/tables_runs.csv (tags dish_a_p70, dish_s, base); rim parameters: /tmp/rc/out/dish_a_p70/*.json arm_info (uncommitted)',
    source_key='tables_runs.csv rows tag=dish_a_p70 / dish_s vs base, same scan, item, n, phase; arm_info.rim_h_mm, rim_r_mm, rim_mad_mm, arc, fallback',
    value_in_file='dish_a_p70 all frames: plate 98.1 / 256.8 mL (base 98.8 / 258.0), towel 83.0 / 233.0 mL (base 90.0 / 248.7)',
    recomputed=dict(value='deltas vs base: plate all frames -0.7 / -0.5 %; towel all frames -7.8 / -6.3 %; towel 48 frames (2 phases) -10.2 / -6.8 % = mean of phase 0 (same frames as base) -8.9 / -7.1 % and phase 1 (different frames from the base run, claim C11) -11.5 / -6.6 %; dish_s equals dish_a_p70 on the plate scan to 0.0 mL. Rim parameters in /tmp/rc/out/dish_a_p70/20261017_213105_scan__nall_p0.json (not committed, volatile local copy): rim_h 17.94 mm, rim_r 70.34 mm, rim_mad 3.01 mm, arc 8, 25 bins; plate: fallback axis:no clean rim circle (R 68 mm, mad 11.0 mm, arc 12/12).', script=S1),
    plates_only='Same: on the only plate the arm declined (0 of 1 plate scans fitted) and equals the hook control, so the -0.7 / -0.5 % is the hook (curved form of the stock fit), not the arm.',
    later_fate='No later correction. docs/DISH_SURFACE.md (simulated, TEST 29 scenes): a_p70 plates 10.3 -> 9.9 % (n = 57 items, "no change"), bowls 22.1 -> 12.7 %; on DEV nothing was adopted by the pre-declared rule; plates fall back to the stock fit in simulation too (no clean circular rim). The rim parameters exist only in /tmp/rc, not in either worktree.',
    verdict='HOLDS',
    reason='The volume deltas trace to the committed rows (the 48-frame figures average a frame-matched and an unmatched phase, claim C11; the all-frame figures are matched); the rim details (17.9 mm, 70 mm, MAD 3.0 mm, 8 sectors) are in no committed file but match the uncommitted raw run JSONs in /tmp/rc. N = 1 run per cell; the arm creating a dish on a towel is a statement about a non-plate scan.',
    proposed_banner=None)

add(doc=RC, line=16,
    quote='The arms move volume by -1.3 to +4.2 % (kiwi) and -0.8 to +1.6 % (sweet potato) vs the shipped refinement (N = 1 subset of 48 frames per scan; run-to-run CV about 1 %).',
    numbers='Pose / depth arms a_icp, e_dn, b_pg, g1 vs shipped refinement R0: kiwi -1.3 ... +4.2 %, sweet potato -0.8 ... +1.6 % (N = 1 subset of 48 frames per scan); ICP translation 3.29 -> 1.43 and 2.58 -> 0.94 mm; SfM (line 17): gate fired 2 of 2 plate subsets, volumes +9-12 %. Masks-first order.',
    source_file='results/realcheck/posearms/20261017_{212836,213105}_scan__n48_p0.json; results/realcheck/sfm48/*.json',
    source_key='arms.<arm>.items[].volume_pipeline_ml; arms.<arm>.consist.summary.icp_t_mm_median; variants.<variant>.plane.gravity_fallback, items[].volume_pipeline_ml',
    value_in_file='R0 kiwi / sweet potato 98.131 / 261.675 (plate), 91.4 / 249.9 (towel); E (no refinement) 89.9 / 223.6 and 79.9 / 226.9; ICP t median E 3.289 -> R0 1.432 mm (plate)',
    recomputed=dict(value='arm deltas vs R0: kiwi -1.325 ... +4.239 %, sweet potato -0.809 ... +1.649 % (all four extremes are plate-scan values); ICP translation reduction E -> R0 56.5 % (plate) and 63.4 % (towel) from unrounded medians (document: 57-64 %); SfM: 32 variant runs, gate fired in 4 (plate scan, free centres and ls, both phases), 48 of 48 frames registered in all four SfM runs; plate gate-fired volumes +8.2 ... +12.9 % vs the base run of the same subset; non-gate volumes at phase 0: N = 28 (document line 238: N = 24), range -5.5 ... +2.9 % of R0.', script=S1),
    plates_only='Plate scan: arm deltas kiwi -1.3 ... +4.2 %, sweet potato -0.8 ... +1.6 % (N = 1 subset, 4 arms; the extremes are plate values). SfM gate fired on the plate scan only (2 of 2 subsets), 0 of 2 on the towel scan.',
    later_fate='FROZEN-1 keeps the shipped refinement (docs/FROZEN_CONFIG.md section 9 cites REAL_CHECK 3(c)). COORDINATION.md L148 and docs/POSE_DEPTH_REFINE.md agree (no arm lowers volume error). Reproducibility: results/realcheck/posefix_md5.txt records the arm modules; at HEAD posefix_arm_dn.py (md5 78ba9c10) and posefix_arm_icp.py (d1db461b) differ. The recorded dn version (a59deda2) is commit 4a5525d9 (Open3D ray_cast TSDF, changed at 9d456c23); the recorded icp version (08ba3cdf) is in no commit, so the a_icp and e_dn rows cannot be regenerated from HEAD.',
    verdict='HOLDS',
    reason="Numbers trace (T7 and T8 rebuilt from the posearms and sfm48 JSON files). Small slips: 'N = 24 non-gate variant volumes' is 28; 'centre-aligned 0.9-3.2 mm' is phase 0 only (phase 1 reaches 3.4 mm); 57-64 % is 56.5 / 63.4 % unrounded. 'No detectable benefit or harm' is a statement about power at N = 4 volumes, not about equivalence.",
    proposed_banner=None)

add(doc=RC, line=18,
    quote='the mean of a subset sits 4.0 % (12 frames), 2.8 % (24), 0.8 % (48), 1.1 % (96) from the full-frame run (median over N = 4 scan-item pairs)',
    numbers='Median over 4 scan-item pairs of |subset mean - full-frame run| 4.0 / 2.8 / 0.8 / 1.1 % at 12 / 24 / 48 / 96 frames; CV over 4 grid phases 0.1-3.0 / 0.5-1.4 / 0.4-1.5 % at 12 / 48 / 96 frames; related text: 48 frames reproduce the full-frame volume within 1 % (lines 242, 333). Masks-first order.',
    source_file='results/realcheck/tables.json; results/realcheck/tables_runs.csv',
    source_key='tables.json T3[n].cv, .dev; tables_runs.csv base rows n=12,24,48,96 (4 phases) and n=all',
    value_in_file='T3 dev at 12 frames +5.09 / +5.90 / +2.94 / +1.80 %; at 48 frames +1.38 / +1.06 / +0.49 / +0.01 %; at 96 frames +1.88 / +1.92 / -0.34 / -0.31 %',
    recomputed=dict(value='pooled medians 4.016 / 2.785 / 0.776 / 1.108 % (all four pairs, equal to the document); CV ranges 0.14-3.03, 0.47-1.37, 0.40-1.47 %. Plate scan only (N = 2 pairs): 5.50 / 4.16 / 1.22 / 1.90 %; CV median 2.20 / 1.24 / 0.92 / 1.43 %. At 48 frames the plate deviations are +1.38 and +1.06 %, so two of four pairs are not within 1 %.', script=S1 + ' ; ' + S3),
    plates_only='Plate scan, N = 2 items: 5.5 / 4.2 / 1.2 / 1.9 % at 12 / 24 / 48 / 96 frames; the 48-frame values are +1.4 / +1.1 %, not within 1 %, and 96 frames is no better than 48.',
    later_fate='docs/REAL_MASKS.md 3.3 (c) finds the same upward drift for every 2nd / 4th frame (stored path +0.2 ... +2.6 %, live path -0.2 ... +3.1 %). Not corrected in the document. The reference (full-frame run, N = 1) shares frames with every subset (96 of 292 = 33 % and 96 of 207 = 46 % of frames), so closeness to it is partly mechanical and is not accuracy.',
    verdict='HOLDS_PLATES_DIFFER',
    reason='The four-pair medians are exact. On the plate scan alone the deviations are 5.5 / 4.2 / 1.2 / 1.9 %, which breaks the sentence "48 evenly spaced frames reproduce the full-frame volume within 1 %" (lines 242, 333) for both plate items.',
    proposed_banner='Medians over 4 pairs (2 plate, 2 towel); on the plate scan alone the 48-frame subsets are +1.4 / +1.1 % from the full-frame run and 96 frames gives 1.9 %.')

add(doc=RC, line=128,
    quote='Between-scan SD estimate (|difference| / sqrt 2, RMS over the two items) = 5.0 % (N = 2 differences, so itself very uncertain): this, not the 1 % phase CV, is the run-to-run precision a validation must be sized from (section 6).',
    numbers='Plate-vs-towel differences 9.3 % (kiwi) and 3.7 % (sweet potato) at all frames; between-scan SD 5.0 %; signed-error SD 4.8 % (N = 4); sizing table 6 / 13 / 25 / 90 items for CI half-width 5 / 3 / 2 / 1 %. Masks-first order.',
    source_file='results/realcheck/sizing.json; results/realcheck/tables.json (T4)',
    source_key='sizing.json between_scan_diff_pct, between_scan_sd_pct, signed_err_sd, n_for_mean_bias_ci',
    value_in_file='between_scan_diff_pct 9.270 / 3.653; between_scan_sd_pct 4.982; signed_err_sd 4.758; n_for_mean_bias_ci 6 / 13 / 25 / 90 (s) and 11 / 25 / 52 / 199 (1.5 s)',
    recomputed=dict(value='Both SDs and the whole sizing table reproduced (t-based, equal to the file). Same four cells in the automatic order: signed-error SD 12.2 % (mean -2.0 %), plate-vs-towel differences 25.6 / 15.6 %, between-scan SD 15.0 %. Plate scan alone: signed-error SD from 2 values 4.8 % (not an estimate).', script=S1 + ' ; ' + S4),
    plates_only='n/a: a between-scan SD needs two plate scans; the only pair is plate vs paper towel.',
    later_fate='docs/REAL_SESSION.md:11 takes its sizing from sizing.json and section 6 (SD 4.8 %, between-scan 5.0 %, frame CV about 1 %). docs/REAL_MASKS.md shows the plate / towel contrast is mostly the refinement decision of the automatic order (ratio plate / towel 1.29 / 1.16 automatic against 1.10 / 1.04 masks-first). docs/REAL_SESSION_PREREG.md point 6 leaves the primary order open.',
    verdict='OVERSTATED',
    reason='The arithmetic is exact, but the two scans differ in support, orbit, distance and elevation, so the 5.0 % is not repeat noise (the document itself says it cannot tell, section 5 item 9); it rests on N = 2 differences; and it depends on the stage order: the same cells in the automatic order give 12.2 % and 15.0 %.',
    proposed_banner='N = 2 plate-vs-paper-towel differences in the masks-first order; not a repeat-scan precision (in the automatic order the same cells give 12.2 % and 15.0 %).')

add(doc=RC, line=320,
    quote='paired SD of variant-minus-base deltas 2.8 % (mean of the `maskev` and `dish_a_p70` SDs, 12 matched runs each)',
    numbers='Variant-minus-base deltas "at the same frames, same phases" (T5 caption, line 376; "N = 12 matched runs", lines 160, 170, 320): noup / nosl mean -0.13 %, SD 0.70 %; dish_s -0.54 %, SD 0.75 %; paired SD used for sizing 2.8 % (mean of maskev 1.62 and dish_a_p70 4.00). Masks-first order.',
    source_file='results/realcheck/tables_runs.csv; pipeline/eval/realcheck_run.py (subset_positions); docs/REAL_CHECK.md section 7 commands (base --phases 4, variants --phases 2); raw run JSON /tmp/rc/out/{base,nosl}/*__n48_p1.json frame_indices (uncommitted, volatile)',
    source_key='tables_runs.csv rows by (tag, scan, name, n, phase); subset_positions: pos = floor((arange(n) + phase / phases) * N / n); sizing.json paired_sd_used_pct, paired_delta_pct',
    value_in_file='sizing.json paired_sd_used_pct 2.811; paired_delta_pct maskev sd 1.623, dish_a_p70 sd 3.999, nosl and noup sd 0.698 (n = 12 each). Frame indices at 48 frames, phase 1: plate base [1, 7, 13, 19, 25, ...] against nosl [3, 9, 15, 21, 27, ...]; towel base [1, 5, 9, 14, 18, ...] against nosl [2, 6, 10, 15, 19, ...]; phase 0 identical in both',
    recomputed=dict(value='Frame-matched rows only (phase 0 at 48 frames + all frames: 8 rows per tag): nosl and noup deltas are exactly 0.0 mL (SD 0); every nonzero nosl / noup delta is a phase-1 row (4 rows: mean -0.38 %, SD 1.29, max abs 2.25 %). Matched dish_s mean -0.34 %, SD 0.38; maskev mean -3.31 %, SD 1.58; dish_a_p70 mean -4.10 %, SD 3.73; paired SD (mean of maskev and dish_a_p70) 2.66 % instead of 2.81 %. Towel scan, dish arm at 48 frames: phase 0 (matched) -8.9 / -7.1 %, phase 1 (different frames) -11.5 / -6.6 %; the document -10.2 / -6.8 % is their mean.', script=S1),
    plates_only='Plate scan, frame-matched rows (4 per tag): nosl and noup 0.0; dish_s and dish_a_p70 -0.68 % (SD 0.14); maskev -3.04 % (SD 2.26).',
    later_fate='Not corrected in the document. docs/REAL_SESSION.md:11 lists the signed-error SD, the between-scan SD and the frame CV as its sizing inputs, not this paired SD; the paired-difference rows of the sizing table (5 / 9 / 18 / 64 items) and hypotheses H3-H5 of section 6 use 2.8 %.',
    verdict='WRONG',
    reason='The files say otherwise for 4 of the 12 rows per tag: variants were run with --phases 2 and the base with --phases 4, so phase 1 selects different frames (half-step against quarter-step shift). On the matched rows nosl and noup are exactly 0.0 (re-runs are deterministic), so the quoted SD 0.70 % is frame-subset noise, not an effect. The caption and "12 matched runs" hold for 8 rows; the paired SD becomes 2.66 % instead of 2.81 %; and it is an SD of arm effects (a dish arm on a towel, maskev), not of noise.',
    proposed_banner='Variant-minus-base deltas at 48 frames, phase 1, compare different frame subsets (variants ran with --phases 2, base with --phases 4); on the frame-matched rows nosl and noup are 0.0 mL and the paired SD is 2.66 %.')

add(doc=RC, line=21,
    quote='Real naming is **perfect on these two foods**, far above the render numbers, but N = 4 items of 2 very common, visually distinct foods on a plain plate, so it says only that the renders are a harder naming test than this meal, not that real naming is solved.',
    numbers='Qwen3-VL-8B on the real photos: scan-level namer 4 of 4 items (2 runs), run_meal footprint-crop path 24 of 24 item answers (12 runs), frozen per-instance crops open 4 of 4, closed a30 2 of 4 strict (kiwi named kiwifruit).',
    source_file='results/realcheck/naming_summary.json; results/realcheck/naming_scan_level.json',
    source_key='scan_level.N0 / RM; instance["crops_dim:O-dim-j"] / ["crops_dim:C-dim-a30"].rows',
    value_in_file="N0 4/4 (2 runs), RM 24/24 (12 runs), O-dim-j 4/4, C-dim-a30 2/4 (rows: kiwi -> 'kiwifruit' in both scans)",
    recomputed=None,
    plates_only='Plate scan, N = 2 items: N0 2 of 2, RM 12 of 12, open crops 2 of 2, closed a30 1 of 2 (kiwi -> kiwifruit).',
    later_fate="FROZEN-1 adopted the A5 naming (MiniCPM-V + SigLIP 2), not these Qwen3-VL-8B arms: on the same two scans A5 names the kiwi 'mango' in both (name exact 0 of 1 for the kiwi, price-equivalent) and the sweet potato right; BASE (Qwen3-VL-8B) names all four right (results/frozen/real/real_table.md; COORDINATION.md L976). The row's 'adopted scan-level namer' is therefore no longer the adopted namer.",
    verdict='HOLDS',
    reason='The counts trace and the sentence is hedged to N = 4 items of two foods on one meal. The quoted render figures exist (docs/KCAL_E2E_BASELINE.md:106, docs/CROP_NAMING.md:78-79). What it does not say is that the later adopted naming gets the kiwi wrong on both scans.',
    proposed_banner="Qwen3-VL-8B arms only; FROZEN-1's adopted A5 naming calls the kiwi 'mango' on both scans (results/frozen/real/real_table.md).")

# ------------------------------------------------------------------------------------------------ REAL_MASKS
add(doc=RM, line=7,
    quote="**The masks are not the cause.** The stored masks are reproduced pixel for pixel by today's SAM 3 with the original prompts (290 / 292 and 206 / 207 frames identical, at most 2 pixels differing)",
    numbers='Stored vs live masks: mean IoU 0.997 / 0.998 (plate), 0.997 / 0.999 (towel), area ratio 1.001-1.003; twenty mask cells move the four volumes by at most 1.8 % (live path 0.2-0.4 %); one pixel of erosion or dilation at most 0.7 %.',
    source_file='results/realmask/cells/*.json (54 files); results/realmask/overlay_live_vs_stored_*_info.json; results/realmask/dumpcmp/*.json; results/realmask/factor_table_compact.md',
    source_key='cells/<cell>__<scan>.json mask_metrics, vp_stored / vp_live items[].volume_ml; overlay info mean_iou, frames[].iou; dumpcmp repro',
    value_in_file='N_Ff_name (original prompts, today) matched IoU 1.0000 (1 - 1.2e-7) and area 1.0000, volumes equal g1; O_live IoU 0.997 / 0.998, 0.997 / 0.999, worst frame 0.996 (plate, frame 289) and 0.992 (towel, frame 93); dump repro max |dtop| 0.0005',
    recomputed=dict(value='Largest move of the 20 mask cells (12 N_ cells + 8 O_ cells): 1.851 % at the stored path (generic phrase food -> single food item, plate kiwi), 0.405 % at the live path; erosion / dilation at most 0.596 / 0.529 %; frame subsets +0.20 ... +2.61 % (stored path), -0.24 ... +3.13 % (live path). All 2 x 2 and cell volumes reproduce the document.', script=S2),
    plates_only='Same conclusion on the plate scan alone: mask cells move plate volumes by at most 1.85 % (stored path) and 0.41 % (live path).',
    later_fate="docs/FAMILY_M.md re-ran the live and masks-first chains with the arm's own masks (results/famm/real/famm_real.md): the volumes equal the live-masks columns here (automatic rows reproduce results/frozen/real to 0.0 mL). Not in any committed file: the per-frame counts '290 / 292 and 206 / 207 identical', 'at most 2 pixels' and the mean score 0.9648052894905822 (only the mean IoU 0.9999999 is committed; cluster $S/realmask/r1; not in the state-of-work-and-fixes worktree either).",
    verdict='HOLDS',
    reason="The mask-cell and volume numbers trace and recompute. 'Per-frame IoU 0.997-0.999 ... in all frames' is the range of per-item mean IoUs; the worst frame is 0.992 (towel, frame 93). The identical-frame counts are the one part without a committed file.",
    proposed_banner=None)

add(doc=RM, line=8,
    quote='On the **towel scan the same refinement has gain 0.268 (< 0.30) and is refused**: the raw ARKit poses are fused and the carved volume is 10-13 % lower (78.6 / 224.3 mL, which is exactly the REAL_CHECK T5 `norefine` result of the same scan)',
    numbers='Stage order of the automatic chain: towel scan refinement refused (gain 0.268 < 0.30), volumes 78.6 / 224.3 mL (-13.2 / -11.0 %); masks first: accepted (0.271, food 0.313), 90.0-90.3 / 248.7-249.2 mL (-0.5 ... -1.3 %); plate scan accepted either way (0.53). Automatic order = live path; masks-first = stored path.',
    source_file='results/realmask/refine_decision_real.json; results/realmask/cells/{STORED,O_live}__*.json; results/frozen/real_runs/runs/BASE/real/*.json; results/famm/real/famm_real.md; results/realcheck/tables_runs.csv (norefine)',
    source_key='refine_decision_real.json BASE/<scan>.refine.{mode,gain_all,gain_obj} and STM_R/<scan>; cells vp_live / vp_stored / vp_sl_off / vp_rf_off; run JSON support.pose_correct.refine.mask_note, support.mask_evidence',
    value_in_file="towel live: gain_all 0.268, gain_obj 0.371, refused, mask_note 'no masks: refined without the silhouette term / object rule', mask_evidence support_local false (skipped no masks); masks first 0.271 / food 0.313 / sil 0.465 accepted. Volumes towel: live 78.566 / 224.314, stored masks + stored path 90.047 / 248.742, live masks + stored path 90.263 / 249.174; plate: 101.668 / 262.153 (live), 98.801 / 257.998 (stored masks, stored path)",
    recomputed=dict(value='2 x 2 reproduced to the third decimal (towel -13.19 / -11.00 % live, -0.50 / -1.29 % stored; plate +12.34 / +4.03 and +9.17 / +2.38 %; ratios 1.292 / 1.164 and 1.097 / 1.037). sl_off equals stored and rf_off equals live to 0.0 mL in all 16 cell x scan x item checks; towel live path equals T5 norefine within 0.034 mL; footprint -6.0 % and height -1.0 mm without refinement as stated. Path effect on the plate scan, masks held fixed: +1.0 ... +2.8 %. Refined (masks first) is closer to truth than unrefined for 3 of 4 items (plate kiwi: 9.2 % against 7.2 %).', script=S2 + ' ; ' + S3),
    plates_only='On the one real plate the order changes volumes by +1.0 to +2.8 % (automatic +12.3 / +4.0 %, masks first +9.2 / +2.4 %; refinement accepted both ways, gains 0.533 / 0.531). The 10-13 % effect exists only on the paper-towel scan (not a plate). Plate: refined closer to truth for 1 of 2 items (mean |error| 5.8 against 7.8 % unrefined).',
    later_fate='Second implementation agrees: docs/FAMILY_M.md (results/famm/real/famm_real.md) towel -13.2 / -11.0 -> -0.3 / -1.1 %, plate +12.3 / +4.0 -> +11.2 / +3.0 %, same gains. Decided: docs/CONFIRM_PREREG.md B14 (planner, 2026-12-04, no CONFIRM data) keeps the automatic order as built and runs family M (B15) as sensitivity; open: docs/REAL_SESSION_PREREG.md point 6 / amendment A3 (primary order for the real session). docs/REAL_MASKS.md section 7 still reads as options for the planner. Sealed-run effect of the order: sealed, not audited.',
    verdict='HOLDS_PLATES_DIFFER',
    reason='Mechanism and numbers trace and were reproduced by a second implementation. But the headline effect (11-13 % low, ratios 1.29 / 1.16) lives on the paper-towel scan only: one scan whose gain sits 0.03 below the threshold; on the one real plate the order effect is 1-3 %. Gain 0.268 against 0.30 is a single threshold crossing on N = 1 scan.',
    proposed_banner='On the paper-towel scan only (-13 / -11 %); on the one real plate the automatic order is +1.0 to +2.8 % above masks-first. Decision: docs/CONFIRM_PREREG.md B14.')

add(doc=RM, line=11,
    quote='with GT masks held fixed, the live path moves the median DEV item volume by -1.1 % (stock) / -1.6 % (T2), the median signed error from +10.6 to +5.7 % (stock) and from +2.0 to -0.2 % (T2), and flips the refinement decision in 2 of 21 stock scenes (items -68 ... +5 %)',
    numbers='21 DEV plate scenes, 66 plate items per capture, GT masks, learned correction OFF: live vs masks-first median item volume change -1.09 % (stock T0) / -1.58 % (low-ring T2); median signed error +10.57 -> +5.69 % (T0), +2.05 -> -0.25 % (T2); decision flips s901010, s902008 (T0), none (T2); support_local changes none of 132 items.',
    source_file='results/realmask/dev_vp_summary.json (inputs results/realmask/dev_vp/*.json, dev_vp2/*.json; truth results/frozen/dev/items.csv)',
    source_key='T0 / T2 .stored / .live / .sl_off / .rf_off .signed_median, .ape_median, .rel_change_median, .rel_change_min / max, .decision_differs_from_stored',
    value_in_file='T0 stored 10.567, live 5.686 (APE 13.617 -> 12.741), rel_change median -1.094, min -67.854, max +5.194, differs [s901010, s902008]; T2 stored 2.046, live -0.250 (APE 11.336 -> 10.199), median -1.580; sl_off rel_change 0.0 in all 66 items per capture',
    recomputed=None,
    plates_only='Same: DEV plate scenes only (21 scenes, 66 plate items per capture).',
    later_fate='Taken into docs/CONFIRM_PREREG.md B14 and docs/FROZEN_CONFIG.md (stage-order row); docs/FAMILY_M.md reruns it with each arm own masks on the same 21 scenes (FROZEN1 - BASE -3.3 vs -2.9). Not in any committed file: the count that every live DEV arm run JSON carries the skip note "no masks" (21 of 21 per arm, 0 of 21 GTM; grep on $S/frozen/dev/runs on the cluster; docs/REAL_MASKS.md 3.2). Sealed-run consequences: sealed, not audited.',
    verdict='HOLDS',
    reason='All figures read directly from dev_vp_summary.json; the -68 % extreme is the s901010 flip seen in the other direction (docs/FAMILY_M.md line 108: +29 ... +210 %). Development set, nothing tuned; masks are identical by construction, so this is a path test, not a mask test.',
    proposed_banner=None)

# ------------------------------------------------------------------------------------------------ checks
doc_lines = {}
for d in (RC, RM):
    with open(os.path.join(ROOT, d)) as f:
        doc_lines[d] = f.read().split('\n')
bad = []
for c in claims:
    line = doc_lines[c['doc']][c['line'] - 1]
    if c['quote'] not in line:
        bad.append((c['doc'], c['line'], c['quote'][:70]))
if bad:
    print('QUOTE NOT FOUND:', bad)
    sys.exit(1)

STUDY = 'realscans'
for i, c in enumerate(claims, 1):
    c['id'] = f'{STUDY}-C{i:02d}'
ORDER = ['id', 'doc', 'line', 'quote', 'numbers', 'source_file', 'source_key', 'value_in_file', 'recomputed', 'plates_only',
         'later_fate', 'verdict', 'reason', 'proposed_banner']
claims = [{k: c[k] for k in ORDER} for c in claims]

ONE_LINE = ('Real scans (one plate, one paper towel; 4 items): masks-first volumes +9.2/+2.4 % plate, -0.5/-1.3 % towel; '
            'automatic order -13/-11 % on the towel. Descriptive; truth densities misstated.')
assert len(ONE_LINE.split()) <= 30, len(ONE_LINE.split())
audit = dict(study=STUDY, docs=[RC, RM], status='report-only', one_line=ONE_LINE, claims=claims)
with open(os.path.join(OUT, f'{STUDY}.json'), 'w') as f:
    json.dump(audit, f, indent=1, ensure_ascii=False)
    f.write('\n')

# ------------------------------------------------------------------------------------------------ markdown
cnt = collections.Counter(c['verdict'] for c in claims)


def esc(s):
    if s is None:
        return ''
    return str(s).replace('|', '\\|').replace('\n', ' ')


def rec(c):
    r = c['recomputed']
    if not r:
        return 'not recomputed (read from the committed file)'
    return f"{r['value']} [script: {r['script']}]"


lines = []
lines.append('# realscans claims audit (docs/REAL_CHECK.md, docs/REAL_MASKS.md)')
lines.append('')
lines.append('1. Status: **report-only**. Two real iPad scans of one meal (kiwi 95 g, sweet potato 270 g): one on a white plate, one on a paper towel (not a plate); four item measurements, truth volumes 90.5 / 252 mL. REAL_CHECK is a descriptive check, REAL_MASKS a diagnosis of why the automatic chain and the masks-first chain disagree on them.')
lines.append(f"2. Counts over {len(claims)} claims: " + ', '.join(f'{k} {cnt[k]}' for k in ('HOLDS', 'HOLDS_PLATES_DIFFER', 'OVERSTATED', 'WRONG', 'WITHDRAWN', 'SUPERSEDED', 'UNTRACEABLE') if cnt[k]) + '. Evidence traced to committed files and rebuilt: tables.json and the 140 rows of tables_runs.csv (T2-T5), gravity.json (T6), posearms and sfm48 JSON (T7, T8), sizing, naming and heat JSON, the 54 cell files, refine_decision_real.json and dev_vp_summary.json of realmask, results/frozen/real and results/famm/real; every numeric cell of the REAL_CHECK tables T2-T9 (1,033 cells: 1,031 equal after rounding, 2 within one unit of the last digit, 0 differ; realscans_05) and of the REAL_MASKS tables 3.1-3.4, 4 and 5 (851 cells, all equal; realscans_06) was rebuilt from the committed files (scripts realscans_01..06; the quote of every claim is checked against the document line by the builder).')
lines.append('3. Numbers are mostly right; the problems are the truth derivation (REAL_CHECK line 5 says mass / (1.0, 1.1 g/mL), the file implies 1.050 and 1.071 g/mL), one wrong reading (three of four items are within 2.4 %, not 1.3 %), the ablation table T5 (its phase-1 rows compare different frame subsets, so "same frames" and "12 matched runs" hold for 8 rows), and scope: only one of the two scans is a plate. The headline 1.8 % median absolute error is 5.8 % on the plate scan (N = 2 items) and 11.7 % in the automatic order; the stage-order effect of REAL_MASKS (-13 / -11 %) exists on the paper-towel scan only, on the plate the order moves volumes by +1.0 to +2.8 %.')
lines.append('4. Errors a thesis would copy: realscans-C01 (truth densities, also in docs/BAYES_FUSION.md:94), realscans-C04 and the second half of the bottom line at REAL_CHECK line 23 (within 1.3 %, 3 of 4), realscans-C11 (T5 "matched runs", SD 0.70 % of nosl / noup and the 2.8 % paired SD), realscans-C05 (error budget and halo not measured), realscans-C10 (5.0 % between-scan SD is not repeat noise and is order dependent), realscans-C03 / C09 (medians over a plate and a towel scan).')
lines.append('5. Later fate not carried in the documents: REAL_CHECK has no pointer to REAL_MASKS (COORDINATION.md L984-986: the 1.8 % holds for stored masks only; CONFIRM_PREREG B14 decided to keep the automatic order, REAL_SESSION_PREREG point 6 leaves the real-session order open); FROZEN-1 names the kiwi "mango" on both scans. Not committed: truth file (git-ignored), dish-arm rim parameters (/tmp/rc only), identical-frame counts, DEV "no masks" counts. Sealed, not audited: any effect of the stage order on the sealed set (REAL_MASKS line 171).')
lines.append('')
lines.append('## Claims')
lines.append('')
lines.append('| id | doc:line | claim (quote) | verdict | evidence in files / recomputed | plates only | later fate | reason | proposed banner |')
lines.append('|---|---|---|---|---|---|---|---|---|')
for c in claims:
    ev = f"{c['source_file']} :: {c['source_key']} :: {c['value_in_file']}  CHECKED / RECOMPUTED: {rec(c)}"
    lines.append('| ' + ' | '.join([
        c['id'], f"{c['doc']}:{c['line']}", esc(c['quote']), f"**{c['verdict']}**", esc(ev), esc(c['plates_only']),
        esc(c['later_fate']), esc(c['reason']), esc(c['proposed_banner'])]) + ' |')
lines.append('')
lines.append('## Pipeline order of the numbers')
lines.append('')
lines.append('| numbers | order that produced them |')
lines.append('|---|---|')
lines.append('| REAL_CHECK T2-T5, T7, T8 and the appendix (volumes, frame subsets, arms, ablations, SfM, mass, kcal) | masks first: `run_meal(masks_dir=<stored SAM 3 masks>, poses="arkit", merge="name", volume="auto")` with oracle names kiwi / sweet potato, pose refinement on its object rule, support_local ON, `dish_surface=flat`; learned correction applied in the same call (raw = volume_pipeline_ml, corrected = volume_ml) (pipeline/eval/realcheck_run.py) |')
lines.append('| REAL_CHECK T6 (gravity) | the same fused cloud and refinement with the stored masks; per-frame plane fits on every frame; raw ARKit poses vs refined |')
lines.append('| REAL_CHECK T9 and naming (3e, 3f) | SAM 3 on 48 frames per scan and Qwen3-VL-8B naming; independent of the volume order |')
lines.append('| REAL_MASKS "stored path" (= gate g1 = REAL_CHECK T2) | masks first, as above |')
lines.append('| REAL_MASKS "live path" (= BASE and FROZEN-1 of results/frozen/real) | automatic: `run_meal.run(segment=True)` refines and fuses before SAM 3, depth-only accept rule (gain >= 0.30), support_local skipped; learned correction OFF in the frozen arms |')
lines.append('| REAL_MASKS section 5 (DEV) | 21 DEV plate scenes, GT masks, correction OFF; stored vs live path as above |')
lines.append('')
lines.append('## N and median check (real scans are few)')
lines.append('')
lines.append('- N = 4 scan-item pairs are 2 scans of one meal (2 items each); one scan is a plate (212836: 292 frames, 2 items), one a paper towel (213105: 207 frames). Plate-only N is 2 items from 1 scan.')
lines.append('- "Median" over 4 values (1.8, 24.2 % in T2; 0.86 bulk-table ratio; the pooled T3 columns) is the mean of the middle two; plate-only it is the mean of 2 values.')
lines.append('- "70 runs" (gate), "N = 12 matched runs" (T5 pooled deltas) are rows of 2 scans x 2 items x phases, not independent samples: 12 rows = 6 runs x 2 items, of which only 8 rows (phase 0 and all frames) are frame-matched (claim C11). Plate only: 35 runs (32 with a gate), 4 matched rows per variant.')
lines.append('- REAL_MASKS "twenty mask cells" = 12 N_ cells + 8 O_ cells (the two reference cells, the two frame-stride cells and the two morphology cells are counted separately); every cell is two scans x two items.')
lines.append('- REAL_MASKS DEV numbers are medians over 66 plate items in 21 scenes per capture (plates only, not clustered).')
lines.append('')
with open(os.path.join(OUT, f'{STUDY}.md'), 'w') as f:
    f.write('\n'.join(lines) + '\n')
print('written', os.path.join(OUT, f'{STUDY}.json'), os.path.join(OUT, f'{STUDY}.md'), dict(cnt))
