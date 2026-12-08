# DENSITY_NEXT: closing part of the density explanation on the validation plates

**Status: DEVELOPMENT.** This is a further read of the validation rows after S18 (the validation plates were already looked at in `docs/S18_REHEARSAL.md` section 4.5 and `docs/FULL_PLATES_KCAL.md`). It is not a test, it fits nothing, and no number here is a confirmatory result. No sealed row is read.

## 0. Declaration (written before the script `pipeline/tools/density_next.py` was run)

**Question.** The chain's per-plate calorie error on the 55 validation plates is 26.3 %; exact calories per mL (path E) is quoted at 4.7 % [3.8, 6.5] (`docs/FULL_PLATES_KCAL.md`, `docs/S18_REHEARSAL.md` 4.5 row f). The two measured density lines (v2, loo) land at 25-27 % and no paired difference excludes 0 (4.5). About 62.5 % of priced validation items fall through to the shipped bulk-density rule and 29.1 % hit the true category's row. On the plane path the measured line prices the reported volume while the chain prices its own mass volume (the raw envelope), and that cell's item mass error is about 9 points worse. The study recomputes part of this explanation from committed rows and tests exactly one pre-declared correction.

**Population.** Validation calorie plates, root `fit/val` (`results/s18/dev_fit/val/plates.csv`, `kcal_pop == 1` and `T > 0`).
**Identity gate.** The chain's own median per-plate calorie error on the plates kept must equal 26.2865367619 within 1e-6 absolute (`results/s18/fit/val/readout_plates.csv`, row `v2,R0,all,plate_kcal,own`). If that population cannot be recovered the study stops and writes the failure; no other population is substituted.

**Arms** (all descriptive, no new fitted parameter):

- **CHAIN**: the chain's own kcal.
- **D-plane** (the one correction): only items whose `loo` rule on R0 is the shipped rule AND whose `gate_path` is `plane` have their calories rescaled by `mass_volume_ml / vol_R0` (the volume the chain already prices). Every other item keeps the chain's kcal.
- **D-row**: items the `loo` line priced with a table row (rule starts with `row:`) take the `loo` line's kcal at R0's volume; shipped-rule items keep the chain. An upper bound on "hitting a measured row", not a method.
- **D-dens**: a found item with `true_mass_g > 0` and chain `mass_g > 0` takes chain kcal * `true_mass_g` / `mass_g` (exact mass, the chain's own kcal per gram). An upper bound on density given the chain's nutrition.

**Metric.** Median over plates of 100 |sum kcal_hat / sum true_kcal - 1|; missed and unpriced items are handled exactly as the chain's own plate total already does (the chain's plate total is the baseline: a kept item without a value counts 0, `T` is the true calories of all scored items). Scene-clustered percentile bootstrap, B = 10 000, `numpy.random.default_rng(0)` created afresh for each statistic, 2.5 and 97.5 percentiles. The paired difference is the median of (arm - CHAIN) on the same plates, both resampled jointly. Also printed, on the found items of those plates: the share on the shipped rule, the share on a table row (the rule text names the row used; the true category is in the id table, which this study does not read, so true row vs other row cannot be told and only row vs shipped rule is reported), and the count of plane items on the shipped rule.

**Single-shot rule.** No second arm is invented after the numbers are seen. If D-plane's interval includes 0, that is the result.

**Data read:** `results/s18/dev_fit/val/items.csv`, `plates.csv`; `results/s18/fit/val/priced_loo_R0.csv`, `priced_v2_R0.csv`, `readout_plates.csv`, `gates.json`; `docs/S18_REHEARSAL.md` 4.5 and the wiring notes of `pipeline/eval/c2_s18.py` (read only). **Not read:** scenes s996000-s997999, `results/confirm2`, mirror_seal2, `results/voldial/test*`, the spare CONFIRM-2 scenes, the second sealed set, the first sealed set's item rows (`results/s18/fit/main`, `all/main`, `dev_fit/main`).

Two implementation choices fixed here (they only decide edge cases): an item with `vol_R0` or `mass_volume_ml` not above 0 would keep the chain's kcal under D-plane; `v2` priced file is read only for the identity cross-reference and the hash check (no arm uses it).

## 1. Results

Command (from `pipeline/`): `python -m tools.density_next` (about 3 s); `python -m tools.density_next --check` rebuilds the identity median only. Output: `results/density_next/summary.json`, `summary.md`. Test: `pytest tests/test_density_next.py` (4 passed).

**Identity gate: passed.** The chain's own median per-plate error on the 55 kept plates is 26.2865367619 (difference to the committed value 1.07e-11; the committed `readout_plates.csv` row agrees). The sha256 of `items.csv`, `priced_loo_R0.csv` and `priced_v2_R0.csv` equal those in `gates.json`.

Median per-plate calorie error, 55 validation plates, % [95 % scene-clustered percentile interval, B = 10 000]; difference = median(arm) - median(CHAIN) on the same plates, paired.

| arm | median % [95 % CI] | mean % | difference to CHAIN, points [95 % CI] |
|---|---|---|---|
| CHAIN | 26.29 [22.68, 32.43] | 30.36 | - |
| D-plane (the one correction) | 26.29 [23.43, 35.48] | 30.29 | +0.00 [-4.53, +4.76] |
| D-row (upper bound) | 25.81 [21.30, 32.40] | 29.84 | -0.48 [-4.53, +1.76] |
| D-dens (upper bound) | 22.54 [11.60, 26.28] | 22.11 | -3.74 [-15.88, +1.23] |

All three paired intervals include 0. **D-plane's interval includes 0, and that is the result.**

On the 226 found items of these 55 plates: 135 (59.7 %) priced by the shipped rule, 91 (40.3 %) by a table row of the `loo` line, none by another rule. Whether a row is the true category's row cannot be told from these files (the rule names the row used; the true category is in the id table, not read), so only row vs shipped rule is reported; the 62.5 % and 29.1 % of the question are not recomputed here (different population: priced items of the whole validation file and the true category's row). Plane items on the shipped rule: 31 of 63 plane items; D-plane rescaled exactly those 31.

### What the four arms say about the gap from 26.3 % toward 4.7 %

- **The plane-volume mismatch is not what holds the plate median at 26 %.** D-plane moves the calories of 31 items by `mass_volume_ml / vol_R0` and the plate median does not move at all (difference +0.00, i.e. the median plate's error is unchanged; the mean changes by 0.07 points). Its interval is as wide as the chain's own. It is a statement about the plate median on 55 plates: it does not say the item-level mass error of the plane cell is not 9 points worse, which this study does not recompute.
- **Hitting a measured row is worth little on plates.** Even with the `loo` line's kcal on all 91 row items, the median moves by -0.48 points [-4.53, +1.76], the same size as the committed `loo` R0 difference in 4.5 (-0.5 [-5.5, +2.7]; the arm here changes row items only, so the interval is not that one).
- **Exact mass would help, but not to 4.7 %.** D-dens (the chain's kcal per gram times the true mass) lowers the median by -3.74 points [-15.88, +1.23] to 22.5 %, mean 30.4 to 22.1. The interval includes 0. So given the chain's own kcal per gram, an exact mass for every found item leaves a median plate error near 22 %, far from 4.7 %. What is left is not mass given the chain's own kcal per gram. Candidates (not tested here, and no arm here separates them) are the kcal per gram of the name the chain chose, the missed items (the chain's plate total counts them 0, `T` does not) and the name itself.
- **Which 4.7 is that?** In `docs/FULL_PLATES_KCAL.md` section 3.2 the path-E median 4.7 [3.8, 6.5] is the C1 / T2(C1) volume arm; path E on R0's volume, the volume used by every arm here, is 7.5 [4.7, 9.3] in the same table. The gap from 26.3 % is to 7.5 % at R0's volume (path E needs the true calories per mL, which this study does not recompute).
- Taken together: the three corrections that touch only how mass or the row is chosen (D-plane, D-row, D-dens) do not on these 55 plates close the gap in a way the paired intervals can distinguish from 0. The largest point movement, D-dens, is an oracle upper bound, not a method.

### The next experiment I did NOT run

A **packing multiplier per kind** (one scalar per item kind that multiplies the volume-to-mass conversion, i.e. a bulk-density correction for how pieces, piles and solids pack in the reported envelope), fitted by **leave-one-category-out on the single-food TUNE split only** (the density-agent TUNE split, `results/food_matching/tune_keys.txt`), and never on these 55 plates. Each category's multiplier would be predicted from the other categories' single-food TUNE items, the held-out category scored with it, and the fit frozen before any validation plate is read again; the 55 validation plates (already looked at here and in S18) could then be used only as a development check, and a confirmatory read would need plates not yet used. Status: not started. This study did not fit anything and does not support or reject that experiment.
