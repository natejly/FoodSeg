# posecorr_v1: software pose drift correction in run_meal

Status: `foodscan/pose_correct.py` (plane step + SIFT 3-DOF bundle adjustment, plane-only fallback, views subsampled to <= 60 for the
feature step) is wired into `run_meal` behind `--pose-correct`. **Default stays OFF** (ship rule below not met). Cluster runs: own copy
`$PROJ/pipeline_posecorr`, jobs 32804790 (base), 32804791 (corr), 32804792 (synth); tables from `eval.posecorr_report`.

**Verdict.** (1) MF3D held-out: not worse beyond noise (pass). (2) Real scans: mixed, 4.6 % -> 4.5 % (no gain). (3) Synth v3: bias shrinks
-7.1 -> -4.0 % and 33 vs 16 items improve, but median APE is flat (16.9 -> 17.2) and both paired CIs include 0 (no clear improvement). Not all three pass, so default OFF.

## Real scans (local, `--volume auto --no-nutrition`, masks results/real_meals/<scan>/masks), GT kiwi 90.5 mL, sweet potato 252 mL
Both items are named "fruit" by the masks; matched by volume.
| scan | cond | sigma_hat mm | path | azimuth gap | kiwi mL (err) | sweet potato mL (err) | mean abs err |
|---|---|---|---|---|---|---|---|
| 212836 | off | 5.5 | carve | 200 deg | 90.7 (+0.2 %) | 278.3 (+10.4 %) | 5.3 % |
| 212836 | on | 1.6 | carve | 10 deg | 99.9 (+10.4 %) | 260.2 (+3.3 %) | 6.9 % |
| 213105 | off | 4.4 | carve | 162 deg | 86.6 (-4.3 %) | 243.3 (-3.5 %) | 3.9 % |
| 213105 | on | 3.9 | carve | 195 deg | 93.2 (+3.0 %) | 255.1 (+1.2 %) | 2.1 % |

Both scans: mode plane+feature (35k matches on 59 / 52 subset views). Pooled over the 4 items, mean abs err 4.6 % -> 4.5 %: no gain,
mixed per item (212836 kiwi got worse by 10 pp). nvsynth's 4.1 % -> 2.0 % was not reproduced on the combined code (their runs
reused integrated_v1 masks/names and predate the carve-shell correction, which lowers carved volumes ~0.7 mm shell).
Azimuth gap on 212836 jumps 200 -> 10 deg after correction (the gate no longer sits near 210 there); 213105 moves 162 -> 195 (now near the gate).

Runtime (laptop): pose_correct 47 s on 212836 (292 frames: plane step 33 s, features 14 s, view_step 5 -> 59 views) and 25 s on 213105
(207 frames); under the 60 s guideline. Whole run_meal solo: 213105 on = 42.6 s (cProfile) vs 29 s off; 212836 off 39 s. An earlier timing pair
(on 297 s / 208 s) was taken while other jobs ran on the same laptop and is not representative; 212836 "on" solo was not re-timed end to end.

## MF3D A orbit (oracle names + GT masks, `--volume auto`, watertight non-bowl scans; categories sorted alphabetically, odd = held-out)
Volume vs exact mesh volume, 10k paired bootstrap over scans of the change in |APE| (corrected - base).
| set | n | base APE med / mean / bias % | corrected APE med / mean / bias % | d median APE pp [95 % CI] | d mean APE pp [95 % CI] | better / worse by >2 pp |
|---|---|---|---|---|---|---|
| held-out | 63 | 4.9 / 9.1 / +1.0 | 4.9 / 9.0 / +0.1 | +0.06 [-0.94, +0.99] | -0.17 [-0.42, +0.07] | 3 / 3 |
| dev | 62 | 3.0 / 9.6 / +0.2 | 3.7 / 9.7 / -1.1 | +0.69 [-0.02, +1.27] | +0.09 [-0.20, +0.42] | 1 / 3 |
| all | 125 | 4.1 / 9.4 / +0.7 | 4.3 / 9.3 / -0.4 | +0.20 [-0.36, +1.00] | -0.04 [-0.23, +0.17] | 4 / 6 |
Held-out: plane+feature 48, plane-only fallback 15 (all 125: 95 / 30; fallback scans' median |APE| 4.3 both ways). Carve used 63/63 both; sigma_hat median 2.008 vs 2.011 mm; seconds per scan median 3.5 vs 5.0.
Clean-pose MF3D is unchanged: the correction has nothing to fix there (nvsynth saw 10.1 -> 9.7 on 299 scans incl. bowls; here the 125 non-bowl scans).

## Synth v3 val+test (50 scenes), non-stacked (stk < 0.10), non-leaf, gt > 1 mL, on dish; auto on combined code (carve shell + plane underside)
D = exported drifted poses, PC = pose_correct. Items: 60.
| set | n | D APE med / mean / bias % | PC APE med / mean / bias % | d median pp [95 % CI] | d mean pp [95 % CI] | better / worse by >2 pp |
|---|---|---|---|---|---|---|
| all items | 60 | 16.9 / 45.1 / -7.1 | 17.2 / 41.7 / -4.0 | +0.26 [-8.70, +4.27] | -3.42 [-9.01, +2.13] | 33 / 16 |
| carved in both | 59 | 17.1 / 45.6 / -6.4 | 17.5 / 42.3 / -3.9 | +0.41 [-9.38, +4.01] | -3.34 [-8.94, +2.19] | 32 / 16 |
All 60 items took plane+feature; carve gate pass D 59/60 vs PC 60/60; sigma_hat median 6.23 -> 3.35 mm; pose_correct 3.7 s median per scene.
Note: nvsynth's 30.2 -> 23.4 median APE is not reproduced; with our carve-shell correction (which already removes part of the -12 % bias) the baseline median here is 16.9 and the correction adds nothing at the median.

## Toy test
`pipeline/tests/test_pose_correct.py`: injected drift on a textured plane, aligned camera RMS error 4.9 -> 0.85 mm. `pytest tests`: 214 passed, 21 skipped.
