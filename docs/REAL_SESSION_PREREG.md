# Pre-registration: real capture session (plates, displacement volume)

Written 2026-12-03 (track MAIN/realkit), **before any new real scan exists**. The only real data so far are the two scans of `docs/REAL_CHECK.md` (kiwi, sweet potato, one meal, truth = weighed mass / handbook density, not a measured volume); they were looked at when the protocol was written, and nothing below is tuned to them except where a file is cited. Protocol: `docs/REAL_SESSION.md`. Code that produces every table below: `pipeline/eval/realsession_sheet.py` (validation, truth), `pipeline/eval/realsession_score.py` (tables), with the commit of this document; the sealing entry in `/home/nate/Thesis/COORDINATION.md` gives that commit. Anything computed that is not listed here is labelled **post hoc**; changes to this document are dated amendments at the end, never edits.

## 1. Question and claim

FROZEN-1 (the end-to-end plate configuration frozen by track MAIN/frozen, `docs/FROZEN_CONFIG.md`; **learned correction OFF**) run on real LiDAR scans of plated food: **what is its volume error against the water-displacement volume, and is its mean bias within +-3 %?** Secondary questions: guided vs free scans, mass and kcal against the weighed mass, naming, repeatability of three guided scans, and (labelled aside) learned correction ON vs OFF.

## 2. Data (what will exist)

12 food plates x 2 different foods (P01-P12; 24 items; at least 8 foods; shapes round / pile / thin / undercut), 2 empty-plate controls (E01, E02), 1 calibration plate with a rigid object of computed volume (C01). Per food and calibration plate: 3 guided scans (steep orbit + low ring, scanned until the app says "Surface covered", at most 90 s, phone re-lifted between repeats) and 1 free scan (steep orbit only, guide hidden); per control: 1 guided + 1 free; 56 scans in all. **Randomisation:** plate order and the slot of the free scan among each plate's scans are drawn with `random.Random(20261203)` (`realsession_sheet.session_order`, committed in `data/real_session/plates_template.csv`); the 12 food pairings are dealt onto the plate ids by shuffling cards. **Truth** is written by hand from the scale and the thermometer into the sheets before FROZEN-1 is run on any new scan; the runner is run once on all valid scans after `realsession_sheet validate` reports no errors; no number of the runner is looked at before that.

## 3. Estimands and primary analysis

For scan j of item i: `s_ij = 100 (V_pipeline - V_truth) / V_truth` (%), `V_truth` = mean of the three displacement readings converted to mL, `V_pipeline` = the matched item of the runner output with the learned correction OFF (FROZEN-1 has it off). **Arms:** guided scans are read from the FROZEN1 arm of the runner (low-ring capture, `eval.frozen_run`), free scans from the SEG arm (the same stack on a stock steep-orbit capture); `--arm-guided FROZEN1 --arm-free SEG`. **Matching** (`match_items`): by normalised name (alias list written before scanning) when the runner is given the true item names (oracle names, as `eval.realcheck_run`); for an end-to-end run, which is FROZEN-1 as frozen (its own namer), **hybrid**: a predicted name equal to the true name or an alias is a match, the items left over (name wrong or missing) are assigned one-to-one by volume within the plate, minimising the summed |log(V_pipeline / V_truth)| (so a naming error does not make an item disappear; the assignment is why the two foods of a plate should differ by at least 1.3x in volume, which the validator checks). **Item-level error** `e_i` = mean of `s_ij` over the item's valid guided scans in which the item was found. Clusters are PLATES.

* **P1 (primary): mean signed bias** = mean over the valid food items of `e_i`, with the plate-clustered 95 % confidence interval. Decision interval: cluster-robust (CR1) with t on G - 1 degrees of freedom (G = plates); companion: percentile bootstrap resampling plates (B = 10000, seed 20261203), the repo standard. The decision interval is the t one because the bootstrap under-covers with about a dozen plates (simulated coverage 0.89-0.93 vs 0.93-0.96 for t at 12 plates: `results/realsession/power_sim.json`, `coverage_bootstrap` / `coverage_of_true_bias`).
* **Rule for the claim "within +-3 %":** **confirmed** iff the whole 95 % decision interval lies inside (-3, +3) AND the displacement procedure check passed (below); **refuted** iff the whole interval lies on one side of the band (lower bound >= +3 or upper bound <= -3); otherwise **not decided**. The interval is always reported with the point estimate, whatever the verdict.
* **Procedure check (gate):** the calibration object's displacement volume must agree with its volume computed from measured dimensions within 2 % (`LIMITS["calibration_check_pct"]`: the geometry itself is uncertain by about 1 %, the claim is 3 %). If it fails, no verdict "confirmed" is allowed and every volume number is labelled "truth not validated". If there is no calibration object the gate is "NOT RUN" and said so.
* **P2 (primary): absolute error.** Median and mean of `|s_ij|` over the valid guided scan-item rows (scan level) and the median of `|e_i|` (item level), each with a plate-clustered bootstrap CI; share of scan rows within 3 / 5 / 10 %. No threshold is attached to P2.
* **Sensitivities of P1 (reported next to it):** (a) an item the pipeline did not find, or a scan without a result, counts as -100 % (failures are counted, never excluded); (b) piles excluded (the displacement truth of a pile is the solid volume with the air pressed out of the bag, the pipeline's envelope may include gaps); (c) strata by shape class (descriptive, no CI).

## 4. Secondary analyses

* **S1 guided vs free (paired, same items):** for each item with a valid free scan and at least one valid guided scan, `d_i = |s_free,i| - mean_j |s_guided,ij|`; mean `d_i` with the plate-clustered bootstrap CI (positive = free is worse); the same for the signed errors (free minus guided). **What it contrasts:** the whole capture package (guide + low ring + stop rule) against the usual steep orbit, not the guide alone; the position of the free scan among the four scans is randomised to balance learning.
* **S2 mass and kcal:** `mass_truth` = mean of the two weighings; mass error = `100 (M_pipeline - M_truth) / M_truth`; kcal error against `mass_truth x kcal_per_100g / 100` (only items with a label value); item-level mean over valid guided scans, clustered CI, median absolute error.
* **S3 naming accuracy:** over every item of every valid guided scan, the share whose predicted name equals the true name or an alias after normalisation (lower case, plural dropped); an item the pipeline missed or a scan it failed on is a miss; a pair matched only by the volume assignment is a miss. From an end-to-end run **without** oracle names; if only an oracle-name run exists the table says "not available".
* **S4 repeatability:** per item with at least 2 valid guided scans, CV = 100 SD / mean of the pipeline volumes; median and mean over items with clustered CI; the largest range / mean. Reference values (2 real scans, 4 items): frame-subset CV about 1 %, between-scan SD about 5 % (`results/realcheck/sizing.json`).
* **S5 aside (not part of FROZEN-1):** learned correction ON vs OFF: mean of `|s_on| - |s_off|` per item with the clustered CI, if the runner reports both. On the two earlier scans ON was 21-31 % low (`docs/REAL_CHECK.md` T2); this aside re-tests that on 24 items.
* **Controls and calibration:** false items on the empty plates (count and volume); the calibration object's signed error per guided scan; the procedure check.
* **Guide behaviour (descriptive):** per guided scan the stop reason (`covered` / `timeout` / `user`), time to "Surface covered", the covered percentage at the end, and the same quantities computed for the free scans (the engine runs silently), from `meta.json` (`coverage_reader.summary_row`). No claim about the stop rule's validity follows from these; they are the first real data for calibrating it.

## 5. Exclusion rules (fixed now; they use the sheets and `meta.json` only, never a pipeline result)

* **Item not scored for volume:** fewer than 3 displacement readings, no water temperature, readings differing by more than max(1 mL, 2 % of their mean) after the one allowed re-read (the re-read replaces the three, and is written in `notes`), a bag leak, mean volume under 20 mL (the kitchen scale reads 0.1 g; below 20 mL the holder blank and bubbles dominate), a reading not above the holder blank. **Not scored for mass / kcal:** mass before and after differing by more than 3 % (the mean of the two weighings, used as the truth, is then within 1.5 % of either), or a mass missing.
* **Scan not used:** marked invalid in the sheet for a physical event during it (plate or item moved, hand or shadow over the food, light change, phone covered or dropped, wrong plate / wrong mode), or `meta.json` records a tracking failure (runaway stop), fewer than 96 saved frames, no `savedFrames`, or a sensor other than rear LiDAR. A mismatch between the sheet's mode and `meta.json` `guideMode` is an error to be fixed, not an exclusion.
* **Never excluded:** a scan because its error is large, because "Surface covered" never appeared, or because the pipeline failed on it (counted as a failure, sensitivity P1a); an item because the pipeline missed it; an outlier by any statistical rule.
* The whole of section 5 is implemented in `realsession_sheet.validate_items` / `validate_scans` (limits in `LIMITS`) and tested (`pipeline/tests/test_realsession_sheet.py`).

## 6. Minimum number of valid items

The primary claim (P1 verdict) is evaluated only with **at least 20 valid food items on at least 10 plates**. Reason: with the t decision interval, 10 plates is the smallest design for which an unbiased pipeline with the best-case error spread would still be confirmed in at least 90 % of sessions (0.91 at 10 plates, 0.85 at 9; plate correlation 0.3; `results/realsession/power_sim.json`); below it the claim could not be confirmed even in the best case. Below the minimum the tables are still produced, every table is headed "BELOW THE MINIMUM: exploratory" and no verdict is stated. Items scored for volume that the pipeline misses still count in the denominator of the minimum (the minimum concerns truth, not detection).

## 7. What the session can and cannot support

**Simulated chance of deciding the claim** (`results/realsession/power_sim.json`: 12 plates x 2 items, plate correlation 0.3, errors normal, 1000 simulated sessions per cell; the error SDs come from `results/realcheck/sizing.json`: best case = between-scan SD 5.0 % / sqrt(3) = 2.9 % because each item averages 3 scans, measured spread 4.8 %, and 1.5x that, 7.1 %): chance of **confirming** / **refuting**, by true bias:

| error SD of the item mean | bias 0 % | 1 % | 2 % | 3 % | 4 % | expected CI half-width at bias 0 |
|---|---|---|---|---|---|---|
| 2.9 % (best case) | 0.96 / 0.00 | 0.77 / 0.00 | 0.27 / 0.00 | 0.02 / 0.03 | 0.00 / 0.27 | 1.5 % |
| 4.8 % (as measured on 4 pairs) | 0.40 / 0.00 | 0.29 / 0.00 | 0.11 / 0.00 | 0.03 / 0.03 | 0.00 / 0.13 | 2.4 % |
| 7.1 % (1.5x) | 0.05 / 0.00 | 0.04 / 0.00 | 0.03 / 0.00 | 0.01 / 0.02 | 0.00 / 0.08 | 3.7 % |

(Plate correlation 0 gives 0.99 / 0.58 / 0.12 at bias 0 and 12 plates; 9 plates and 10 plates are in the file.) **Reading:** this session can confirm "within +-3 %" only if FROZEN-1 is nearly unbiased (|bias| below about 1 %) AND its three-scan item error SD is below about 3 %; at the SD measured on the earlier four pairs it would confirm an unbiased pipeline in 4 of 10 sessions; it can refute the claim only for a bias of about 4 % or more (27 % of sessions even in the best case). The most likely verdict is **not decided**, and the main product is then the **interval estimate of the bias with a half-width of about 1.5-3.7 %** and the error distribution (P2), which is what a thesis can quote. These are simulations under assumptions (normal errors, SDs from 4 pairs of 2 scans), not predictions.

**Supports:** an interval estimate of FROZEN-1's signed and absolute volume error on 24 plated foods against a truth better than 1-2 % (if the procedure check passes); whether guided scans differ from the usual orbit on the same plates (a package contrast); the repeatability of the volume across three guided scans; mass and kcal error for the weighed items; whether the learned correction's failure on two items repeats (aside); the first real distribution of the coverage guide's percentages, stop times and stop reasons.

**Cannot support:** any claim about bowls, towels, trays, dishes other than plates; other phones or LiDAR generations (one phone); other lighting, tables or operators (one kitchen, one person); foods outside those chosen (at least 8 foods, not a sample of "food"); accuracy of the whole pipeline's naming unless an end-to-end run without oracle names exists (S3); that "Surface covered" means the scan is complete (the app does not know the unseen volume; docs/BAYES_FUSION.md); an effect of the guide alone (confounded with the low ring); a bias of the pipeline smaller than the displacement truth's own uncertainty (about 1-2 %); anything about piles' volume other than the solid-volume convention stated above; the up-direction (tilted table) question and the front TrueDepth mode (not in this session).

## 7a. Design options (owner decides before the session)

Added 2026-12-03, before any scan exists. **The registered design stays 12 plates x 2 foods with the +-3 % band, and the registered primary rule (section 3) stays as written, until the owner chooses otherwise; any change of design or band must be made, as a dated amendment (section 8), before the first scan.** This section only lays out the options. Source: `results/realsession/power_grid.{json,md}` (`python3 -m eval.realsession_score power --grid`, from `pipeline/`): the model of section 7 (plate correlation 0.3, normal errors, t decision interval, the same three error SDs), 4000 simulated sessions per cell (Monte Carlo SE at most 0.8 points); the full grid with bias 0-4 % and the refute chances is in the `.md`. Chance that an **unbiased** pipeline is confirmed:

| design (plates x items = items) | confirm at bias 0, band +-3 %, SD 2.9 / 4.8 / 7.1 % | confirm at bias 0, band +-5 %, SD 2.9 / 4.8 / 7.1 % | half-width at SD 4.8 % | scans | session time |
|---|---|---|---|---|---|
| 12 x 2 = 24 (registered) | 0.97 / 0.42 / 0.04 | 1.00 / 0.97 / 0.57 | 2.4 % | 56 | about 6.6 h |
| 18 x 2 = 36 | 1.00 / 0.75 / 0.17 | 1.00 / 1.00 / 0.87 | 1.9 % | 80 | about 9.1 h |
| 24 x 2 = 48 | 1.00 / 0.91 / 0.37 | 1.00 / 1.00 / 0.97 | 1.6 % | 104 | about 11.6 h |
| 36 x 2 = 72 | 1.00 / 0.99 / 0.73 | 1.00 / 1.00 / 1.00 | 1.3 % | 152 | about 16.6 h |
| 12 x 3 = 36 | 0.99 / 0.54 / 0.08 | 1.00 / 0.99 / 0.72 | 2.2 % | 56 | about 7.6 h |

Session time: 95 min fixed (30 setup, 20 transfer, 3 x 15 for E01, E02 and C01) plus 25 min per plate with 2 foods and 30 min with 3 (the components of `docs/REAL_SESSION.md` section 6; the extra 5 min for a third food, 4 min displacement and 1 min weighing and writing, is an assumption); scans = 4 per plate + 8 for the controls and the calibration plate (a third food on a plate adds no scan). The same components give 6.6 h for the registered design, above the "5-6 hours" headline of that section.

**Reading.** At the SD measured so far (4.8 %), the +-3 % band is confirmed for an unbiased pipeline in 42 % of sessions at 12 x 2, 75 % at 18 x 2 and 91 % at 24 x 2; a third food per plate (12 x 3, the same 36 items as 18 x 2) gives 54 %, because the plate effect is shared by the foods on a plate and extra plates help more than extra foods. The +-5 % band is confirmed in 97 % of sessions already at 12 x 2, but it is a weaker claim, not a cheaper way to the same one. A bigger session narrows the interval (half-width 2.4 % at 12 x 2, 1.6 % at 24 x 2) but does not make the +-3 % claim safe: a true bias of 2 % is confirmed in 12 % (12 x 2) and 24 % (24 x 2) of sessions at SD 4.8 %. A change of band also means amending section 1, the rule in section 3 and `PRIMARY_MARGIN_PCT` in `realsession_score.py`; a change of plate count also means regenerating the sheets and the randomised plate order (`realsession_sheet.DESIGN`, `data/real_session/plates_template.csv`). The minimum of section 6 (20 items on 10 plates) is unchanged and met by every design. The 12 x 2, +-3 % cells of the grid repeat section 7 within Monte Carlo error (section 7 used 1000 sessions per cell: 0.40 at SD 4.8 %, here 0.42; the first 1000 sessions of the 12 x 2 cells are the same sessions).

## 8. Amendments

(none yet; each amendment is dated, states what changed and why, and is committed before the data it concerns is looked at)

Editorial, 2026-12-03: section 7a (design options) and the `power --grid` option of `realsession_score.py` were added; the registered design, the primary rule and the scoring code path are unchanged (`power` without `--grid` writes the same `power_sim.json` as before).

## 9. Reproduce

```
cd pipeline
python3 -m eval.realsession_sheet validate --items ../data/real_session/items.csv --scans ../data/real_session/scans.csv --plates ../data/real_session/plates.csv --scans-root /home/nate/Thesis/data/scans --out /tmp/validated.json
python3 -m eval.realsession_score score --items ... --scans ... --plates ... --scans-root ... --results <frozen_run ROOT> --arm-guided FROZEN1 --arm-free SEG --out ../results/realsession/session1
python3 -m eval.realsession_score power --out ../results/realsession/power_sim.json     # the simulation of section 7
python3 -m eval.realsession_score power --grid --out ../results/realsession/power_grid.json     # the design options of section 7a (a few minutes)
python3 -m pytest -q tests/test_realsession_sheet.py tests/test_realsession_score.py      # 36 tests
```
Dry run on the two existing real scans as a one-plate SAMPLE (volumes are handbook-density quotients, not displacement; neither scan used the guide): `results/realsession/sample/tables.md`; its per-scan table equals T2 of `docs/REAL_CHECK.md` (4 of 4 rows, volume and mass, learned correction OFF and ON: "MATCH").
