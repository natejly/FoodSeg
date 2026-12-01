# N5k dish-mass lever: results

2026-12-01, branch nov-checkpoint. Pre-registration `MASS_PREREG.md` (committed before any TUNE scoring; one amendment, made after a 5-dish masses-only smoke run and before any APE). Code `pipeline/eval/n5k_mass.py`, `n5k_mass_report.py`. Raw per-dish output `mass/tune_mass_raw.json`, TUNE report `mass/tune_report.json`. CPU only, stored SAM 3 output (arm B0), no GPU, no OpenAI, nothing fit on N5k.

## Verdict

**None of the geometry-only mass arms (union volume, mask cleanup, container check, or combinations) improved dish kcal on TUNE by the pre-registered 2 points, so no arm was adopted and TEST was NOT re-scored (the pick is "no arm"; the B0 TEST number of 46.9 % stands; TEST was scored once, for B0, before this work).** The best TUNE candidate gained 1.6 points of median kcal APE (52.5 to 50.9), within noise (paired CI of the mean includes 0). The hypothesis "overlapping and nested masks double count volume" is not supported: it cannot occur in the stored data (disjoint label maps), and computing the union once changes volume by +2.6 %, in the wrong direction. The mass lever (26 points with true mass) is not a segmentation-bookkeeping problem; it sits in the single-view envelope volume and density, which this stage does not touch.

## What the stored data could test
The stored SAM output is the label map after `refine_frame` (one label per pixel), not the raw overlapping instance masks. Pixels cannot belong to two items, and all item volumes use one ring plane, so B0 cannot double count by overlap. Raw-mask NMS/containment dedupe would need new SAM inference (GPU, out of scope); it is implemented on label maps as "nested-fragment merge". Hence the overlap hypothesis could only be tested through the union-vs-sum ratio below.

Union-vs-sum diagnostic (TUNE, 100 dishes): V_union / sum of per-item volumes = 1.026 mean (median 1.023, p10 1.004, p90 1.048). The union is slightly larger, not smaller: B0's per-item 3x3 erosion and per-item grid lose about 2.6 % at internal item boundaries. The union therefore removes a small under-count, not an over-count.

## TUNE table (100 dishes, B0 names, kcal APE %, medians unless noted)

| arm | kcal APE median | kcal APE mean | within 10 % | mass APE median | mass APE mean | mass bias % | O-mass (true mass x own kcal/g) | O-kcalg (own mass x true kcal/g = mass APE) | items/dish | zero-vol items | unnamed mass % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M0 (B0) | 52.5 | 73.3 | 13 | 31.9 | 48.5 | +10.6 | 31.6 | 31.9 | 20.8 | 103 | 15.6 |
| M1 union volume | 53.3 | 75.5 | 14 | 33.7 | 49.7 | +13.2 | 31.1 | 33.7 | 20.8 | 74 | 15.7 |
| M2 (best of 18: T=300 px, nested X=0.8, no unnamed merge) | 50.9 | 74.0 | 14 | 30.9 | 48.3 | +9.8 | 31.6 | 30.9 | 17.5 | 6 | 16.7 |
| M3 = M1 + M2 | 54.1 | 75.9 | 15 | 33.3 | 49.3 | +12.1 | 31.5 | 33.3 | 17.5 | 5 | 16.8 |
| M4 container check | 51.0 | 71.5 | 12 | 30.7 | 46.1 | +8.9 | 32.6 | 30.7 | 20.8 | 119 | 15.6 |
| M5 = M3 + M4 | 51.9 | 73.4 | 15 | 30.3 | 46.8 | +10.3 | 31.4 | 30.3 | 17.5 | 17 | 17.0 |

Mass MAE / mean and the within-10 % mass rate are in `mass/tune_report.json`. All 18 M2 configs: median kcal APE 50.9 to 58.3, mass APE median 30.1 to 33.6 (`mass/tune_report.json`, key `all`); the unnamed-fragment merge (U on) cuts unnamed mass from about 16 % to about 6 % but makes median kcal worse in every matched pair (+0.6 to +4.2 points; likely because the generic unnamed price is not worse on average than the neighbour's price, an inference, not measured). Pick rule: lowest TUNE median kcal among M1, M2*, M3*, M4, M5*: M2* (50.9), gain over M0 1.6 < 2, so "no arm".

Paired TUNE bootstrap, arm minus M0 (kcal APE mean [95 % CI]; median): M1 +2.1 [+1.1, +3.2], +0.9; M2* +0.6 [-1.6, +3.0], -1.6; M3* +2.6 [+0.3, +5.0], +1.6; M4 -1.9 [-3.8, -0.3], -1.5; M5* +0.1 [-3.0, +3.0], -0.6. Only M4's mean CI excludes 0 on the good side (-1.9 points) and M1/M3 are significantly worse; M4's effect is too small to adopt (pre-registered threshold 2 points on the median: -1.5), and TEST was not re-scored for it. It is a candidate for a future registered test, not a finding.

## What each arm did
- **M1 union volume**: items sum exactly to the union by pixel ownership; volume +2.6 %, mass bias +10.6 to +13.2 %, kcal slightly worse. fewer zero-volume items (74 vs 103), a bookkeeping change (ownership shares replace the per-item grid), no mass effect.
- **M2 cleanup**: dropping tiny and zero-volume items removes 99 of 103 zero-volume items and about 3 items per dish with no effect on mass (they carry none). Nested-fragment and unnamed merges change what a piece is priced as, not the volume: no systematic gain.
- **M4 container check**: removes mask pixels lying on the fitted dish surface (rim, wall, bare plate); mass bias +10.6 to +8.9 %, kcal median -1.5. The rim-height-band criterion in the first draft removed about 90 % of the food (rim height is the 97th percentile of the dish including heaped food) and was dropped in Amendment 1.
- Items per dish 20.8 to 17.5 at best: cleanup reduces the item count, which was the visible symptom, without moving kcal.

## Non-zero-shot diagnostic (labelled; not an arm, nothing adoptable)
On TUNE B0 only: the median log mass ratio pred/true is +0.070 (a single global scale of 0.932 would be the N5k-fitted correction); applying it would take median kcal APE 52.5 to 48.0 and mass APE 31.9 to 28.3. That is the entire gain a calibrated global scale gives, and it is fit on N5k, so it is not allowed in any arm. The spread is the problem: the standard deviation of the log mass ratio is 0.57, and the correlation of log predicted and log true mass is 0.81. The error is dish-to-dish scatter, not bias.

## Distance from < 10 % and what remains
Unchanged by this stage (TEST, B0): median 46.9 %, true mass would give 20.8 %, true kcal/g 35.0 %, 14 % of dishes within 10 %. The best arm reaches nothing measurable toward < 10 %. Mass (26 points of lever) is not recoverable by mask bookkeeping on one frame; it needs the volume itself to be better (visible only top surface, hidden undersides and bowl interiors guessed, density by item name). Even with perfect mass about 20.8 % remains from kcal/g and composition, so < 10 % needs both.

## Mapping onto the iPhone orbit pipeline
No arm is clearly better on TEST (none scored, none beat the TUNE threshold), so no mapping is recommended and foodscan defaults are unchanged. For reference only: the orbit plated path carves per item on a fused TSDF mesh, where items are already disjoint after segmentation, so "union volume instead of per-item carve" would again only redistribute the same volume (here +2.6 % at internal boundaries); the item-count symptom does not predict kcal error.

## Limits
- Disjoint label maps only; raw overlapping masks and a real NMS test need new GPU SAM runs (not done). 
- TUNE is 100 dishes: CI half-widths on the paired kcal differences are about 2 to 9 points, so effects under about 3 points cannot be excluded or confirmed.
- M2 thresholds chosen from a stated 18-config grid on TUNE; the pick was still "no arm".
- TEST not re-scored for the new arms (rule: pick had < 2 points gain); the TEST B0 look was the only one.
