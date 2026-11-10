scans 105, closed-mesh and carved in both 97; plane-only fallbacks 55 (of 105); plane+feature 50
SIFT matches (plane+feature scans): min 47 / median 349 / max 5073; fallback scans: median 0 matches recorded
plane+feature: n=45 median bias before -5.1 -> after -16.6 %; median margin 5.4 -> 2.8 mm
plane-only: n=52 median bias before -10.3 -> after -30.1 %; median margin 5.9 -> 2.8 mm

Spearman of the per-scan bias change (pc - base, pp) with:
| variable | all carved (n=97) | plane+feature only (n=45) |
|---|---|---|
| margin after (mm) | +0.15 | +0.10 |
| margin change (after - before) | +0.61 | +0.74 |
| margin before (mm) | -0.62 | -0.74 |
| bias before (%) | -0.39 | -0.32 |
| SIFT matches | +0.15 | +0.22 |
| rms0 (mm) | -0.10 | -0.10 |
| rms1 (mm) | -0.04 | -0.04 |
| rms1 - rms0 (mm) | +0.11 | +0.11 |

Correction's own pose-error estimate (feature step residual, not GT): rms0 median 4.6 -> rms1 3.8 mm (rms1 < rms0 in 50/50 scans)
Margin before/after (median, carved both): 5.7 -> 2.8 mm; margin shrank in 97/97
Bias change pc - base: median -12.4 pp; worse by >5 pp in 66, better by >5 pp in 3

Worst 8 scans (largest bias drop):
| key | mode | matches | rms0 -> rms1 mm | margin mm before -> after | bias % before -> after |
|---|---|---|---|---|---|
| id-8-nature-valley-granola-bar-1g | plane_only | 0 | None -> None | 6.2 -> 2.8 | +10 -> -82 |
| id-88-chicken-wing-34g | plane_only | 15 | None -> None | 8.4 -> 2.8 | +9 -> -61 |
| id-37-costco-cucumber-sushi-roll-1-16g | plane_only | 0 | None -> None | 6.5 -> 2.8 | +18 -> -45 |
| id-81-crispy-pork-rib-23g | plane_only | 0 | None -> None | 7.7 -> 2.8 | +15 -> -42 |
| id-75-crispy-pork-rib-27g | plane_only | 0 | None -> None | 9.7 -> 2.8 | +8 -> -48 |
| id-90-chicken-wing-33g | plane_only | 15 | None -> None | 8.2 -> 2.8 | +15 -> -37 |
| id-70-chicken-leg-31g | plane_only | 0 | None -> None | 8.9 -> 2.8 | +18 -> -27 |
| id-93-chicken-wing-22g | plane_only | 0 | None -> None | 9.7 -> 2.8 | +6 -> -39 |
