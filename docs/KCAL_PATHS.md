# Paths from "scan volume + food identity" to calories: pre-registered comparison

Status at registration (2026-12-02): everything in sections 1-9 was written **before any TEST score** of this study. TUNE was used to build and debug the harness (the P1 reproduction check and the first TUNE tables exist); no TEST kcal number of any new path had been computed. Sections after "Results" are appended after the runs, never edited in place; a later change to sections 1-9 is a dated amendment at the bottom.

Code: `pipeline/tools/kcalpath_tables.py` (tables), `pipeline/eval/kcalpath_core.py` (paths), `pipeline/eval/kcalpath_run.py` (bed 1), `pipeline/tools/kcalpath_llm.py` + `pipeline/eval/kcalpath_p6.py` (P6 LLM agent, cache, ledger), `pipeline/eval/kcalpath_plated.py` (bed 2), `pipeline/eval/kcalpath_n5k.py` (bed 3). Tests `pipeline/tests/test_kcalpath_*.py`. Nothing in `pipeline/foodscan/` was edited (imports only).

## 1. Question
The pipeline measures a volume V per item and a food identity (VLM name). Which route from (V, name) to kilocalories is best, and does the answer change for a discrete item, a pile, a mixed dish, a plated scan? The adopted chain (P1) multiplies V by a bulk (or material) density from one table and by kcal/100 g from another table. Alternatives change where the physical assumptions enter.

## 2. Test beds and truth
1. **MF3D single items** (290 objects; TUNE 139 / TEST 151, `results/food_matching/{tune,test}_keys.txt`). Truth: sheet weight, sheet volume, sheet kcal, FNDDS code. Evaluated at the **pipeline volume** (stored carved volume, `e1.load`) and at the **ground-truth volume** (sheet volume). Names: stored Qwen3-VL-8B top-1 ("VLM") and the category name ("oracle").
2. **Plated MF3D scenes** (12 pilot + 57 crowded, `$P/kcalgoal/truth.json`: 223 items / 69 scenes) priced offline from another agent's stored end-to-end run (`$S/kcalgoal/e2e`). Reported only when those runs exist (see Results).
3. **Nutrition5k text/composition** (150 TUNE + 400 TEST dishes, rule of `eval.food_matching_vlm.prep`: dishes with >= 2 ingredients, sorted ids, crc32 parity). Truth: dish kcal / dish mass. Used for weighted ingredient combinations (kcal/g only; no density truth).

**Leakage, stated up front.** (i) The density hand table and the L1b matcher were shaped on MF3D dev categories (38 of 101 categories alias-shaped, `results/food_matching/alias_shaped_categories.txt`). (ii) MF3D kcal truth is the dataset's own FNDDS code applied to the weight (sheet kcal/100 g equals the FNDDS row within 1.8 %), so kcal/100 g error is retrieval agreement with that code, and kcal/mL, unit-portion and portion-prior values built from the SAME FNDDS code are circular for names that resolve to it. (iii) MF3D TEST has been scored by E1, E1b, naming, matching, semantic, agentic_food, hybrid and the density agent: it is a **reused held-out**, not a clean test. (iv) The LLM may have seen MF3D. Mitigations: all selection on TUNE, the configuration frozen and committed before TEST (`results/kcalpath/FROZEN.json`), TEST scored once (a lock file refuses a second run), paired deltas against P1, category-clustered bootstrap CIs. No truth value enters any prompt.

## 3. Definitions common to all paths
- kcal APE = 100 |pred / truth - 1|. **Primary metric: median kcal APE per item at the pipeline volume with VLM names (the deployed condition, unfiltered, the published convention), bed 1, paired against P1; bed 2: median per-scan total kcal APE.** Co-primary diagnostic: the same at ground-truth volume (items with sheet w/V outside 0.2-1.6 g/mL dropped: MASS_BUDGET filter). Secondary: mass APE, kcal/100 g APE (bed 3), coverage, range calibration, per-stratum medians.
- CIs: 2000-resample bootstrap clustered by food category (bed 1), by scene (bed 2), by dish (bed 3, one dish = one cluster). Paired deltas = difference of medians on the same items, clustered paired bootstrap (`kcalpath_core.paired_diff`). N is printed with every number; "not measured" otherwise.
- **Strict match** (explicit, applied to the NAME the path is given): kcal-strict = the matched FNDDS entry exists, is not an L4 composite, every content word of the query (after part-word stripping, alias folding, shape words removed) is in the entry's description, and a query preparation state (raw/cooked family) agrees with the entry; density-strict = the density table match method is exact, synonym or contain (not fuzzy, kind median or global median). **Strict = kcal-strict AND density-strict.** The non-strict share is reported for every name set.
- Strata (hand list fixed before scoring, from the ORACLE name so it does not depend on a path): discrete (kind single/pieces), pile (pile/solid/leaf), fluid/puree, mixed dish (oracle name contains soup, stew, salad, casserole, lasagna, mac, nachos, pasta mixed dishes, burrito, sandwich, pizza, quesadilla, taco, sushi, fried rice, omelet, pie, meatloaf, chili, curry, stir fry, dumpling, gyoza).
- Effective volume `vol_eff`: exactly what `estimate_mass` multiplies by its density: envelope volume (carved x 1.28 for kind single) for bulk-rule kinds, envelope / ratio for solid-rule kinds. All paths use the same `vol_eff`, so they differ only in the conversion.

## 4. Paths
- **P1 chain (adopted).** mass = vol_eff x density(name, kind rules, `BULK_KIND_SCALE`, thin-layer rule); kcal = mass x kcal/100 g(name) (`nutrition.local_per100g`). Reproduces TEST kcal APE 27.1 / mass 19.6 (checked).
- **P2 direct energy density.** kcal = vol_eff x kcal/mL(code). Table `kcal_per_ml.csv` built by `tools/kcalpath_tables.py`: source `fndds_cup` = FNDDS cup / fl oz / tbsp portion-weight density of the SAME food code (4,133 foods, `data/density/fndds_cup_density.csv`) x FNDDS kcal/100 g; secondary `ausnut` (3,587 rows) and `fao` (413 rows): density x kcal of the FNDDS food the source NAME matches (L1b top-1), kept only when `strict`=1 (name words all in the entry) = 639 and 316 rows. One match instead of two. Applies only when the name is kcal-strict, has a table row, and the item is not a thin layer; otherwise P1 is used and the fallback is counted ("coverage"). Variant `P2alt`: sources tried in order fndds_cup, ausnut, fao.
- **P3 per-name aggregation.** Sum pipeline volume per food name, price the sum (same-food merges and splits are free); and an **energy-weighted error view**: a boundary error between foods i and j costs |misplaced volume| x |e_i - e_j| (kcal/mL), reported as share of the scan's true kcal. Single items: identical to P1 by construction (stated, not measured as a gain). Plated: bed 2.
- **P4 top-down.** total food volume on the plate x mixture energy density, mixture e = sum_i f_i e_i with volume fractions f_i: (a) from pipeline per-item volumes, (b) visible surface-area shares, (c) equal shares, (d) oracle fractions (true volume shares; upper bound). Plated only (identical to P2 on a single item).
- **P5 unit/count.** For a kcal-strict name whose FNDDS code has a unit portion (small / medium / large / slice / piece / egg / ..., `fndds_portions.csv`, class `unit`; "medium" preferred, else the median per-unit weight) and a discrete kind (single, pieces): mass = unit_g^(1-a) x (P1 mass)^a, count = 1 for an MF3D single item. a = 0 is count x portion weight, a = 1 is P1; a in {0, .25, .5, .75} is the size-scaling exponent (the volume ratio to the reference unit, with reference volume = unit_g / P1 density, makes a = 1 identical to P1). Otherwise falls back to P1 (counted). Which foods qualify is listed in Results.
- **P6 composite construction when there is no strict match** (LLM, section 7). Returns bulk density, kcal/100 g, kcal/mL and ranges from a weighted combination of table foods. Mass vs volume weighting: kcal/100 g mixes by mass; bulk density and kcal/mL mix by volume; conversion: with mass fractions m_i, density = 1 / sum(m_i/d_i) (harmonic), kcal/100 g = sum m_i k_i; with volume fractions v_i, density = sum v_i d_i, kcal/mL = sum v_i d_i k_i / 100 (unit tests in `test_kcalpath_p6.py`). Variants: `p6_nonstrict` (only when the harness strict flag is false), `p6_always`, `p6_composite` (only names containing a mixed-dish word of section 3). Replaces density, kcal/100 g and kcal/mL of the item; P5 is not applied to P6 items.
- **P7 portion-prior fusion.** Prior centre mu = median weight of one unit portion of the matched code, else median weight of its cup-class portions of 0.5-2 cups; applies to kcal-strict names with a prior. ln m' = (1 - lam) ln m + lam mu, applied only when |ln m - mu| > tau. Grid lam in {0.1, .2, .3, .5}, tau in {0, 0.7, 1.2}.
- **P8 learned direct mass** (volmodel): described, not built. `$P/volmodel/` is another agent's work in progress; a learned mass from geometry + name is out of scope until its records are final.

## 5. Grid (frozen) and selection rule
Bed 1: names {VLM, oracle} x volume {pipeline, GT} x conversion {P1, P2, P5} x prior {off, on (lam, tau selected)} x matching {L1b only, p6_nonstrict, p6_always, p6_composite}; aggregation {per-item, per-name, top-down} collapses for single items (reported as identical); plus P2alt, and ensembles: ENS2 = median(P1, P2), ENS3 = median(P1, P2, P5), ENS3+P7. P5 exponent `a` and P7 (lam, tau) are chosen on TUNE by the lowest (median + mean)/2 of kcal APE with VLM names at the pipeline volume (ties: smaller value); one (lam, tau) for all conversions (lowest summed score). The **best single path and best combination on TUNE** are chosen by the same score among the arms above that exist for VLM names / pipeline volume; they are then read off TEST (all arms are scored on TEST once and reported; the TUNE choice is flagged). Plated and N5k grids are in Results sections. A P6 variant enters the choice only if its model, effort and prompt are frozen before TEST.

## 6. Uncertainty
(a) Disagreement: spread = (max - min) / median of the estimates of P1, P2, P5; Spearman with APE, AUC for flagging the top-quartile error of P1, coverage of the interval [min, max]. (b) Strictness as a signal: median APE strict vs non-strict. (c) Split-conformal range: half-width in |ln(pred/truth)| at the 80th percentile of TUNE, separately for strict and non-strict items; coverage measured on TEST. (d) P6's own low/high (union of the table-corner interval and the model's stated range): coverage of the truth, coverage by width tercile.

## 7. P6 LLM agent: backends, isolation, cost
- Input: the food NAME only (per unique name; optional crops arm). Tools executed locally by the harness against the sanitized tables `/tmp/densagent_run/data` (no MF3D sheet, no shell, no filesystem): search_nutrition, nutrition, search_density, density_stats, kinds, search_kcal_per_ml (`/tmp/kcalpath/kcal_per_ml.csv`). Structured JSON answer (schema `ANSWER_SCHEMA`): components with FNDDS code, density source / row, kcal/mL row, weight, weight basis (mass/volume), composite density / kcal/100 g / kcal/mL with low/high, strict_match, table_row_unchanged, confidence. The numbers used are the **table values of the cited rows** (`resolve`); the model's own estimates are stored beside them, unresolved citations are counted.
- Backends (cache of every request / response under `/tmp/kcalpath/llm_cache/`, key = sha256 of the canonical request, so a replay needs no key or network; `--offline` raises on a miss). **Primary: OpenAI Responses API** (`OpenAIResponsesBackend`), models restricted as in `foodscan.gpt_assist` (no astra, no -healthcare); `gpt-6.1-terra` (the model of the earlier agentic study, comparable with the stored GPT answers) with reasoning effort `medium`; one cheap model (`gpt-6-luna`) on the pilot. The API fixes sampling for reasoning models (no temperature is sent; effort is the variance control; recorded). Built and unused: Anthropic backend (`claude-opus-5-5`, no key); OpenAI-compatible and Qwen3-VL on the cluster (`scripts/bouchet/kcalpath_p6_qwen.sbatch`, prepared, GPU slot not requested).
- Prices (OpenAI standard tier, short context, https://developers.openai.com/api/docs/pricing, fetched 2026-12-02, USD per 1M tokens in / cached in / out): gpt-6.1-terra 1.00 / 0.05 / 5.00; gpt-6.2-sol 2.00 / 0.10 / 10.00; gpt-6-luna 0.10 / 0.01 / 0.50. Cost per call = usage fields x these prices (`/tmp/kcalpath/llm_cache/ledger.jsonl`, `/tmp/kcalpath/spend.json`); hard cap 75 USD enforced before every request.
- The key is read at runtime from `/home/nate/Desktop/openai.env` into process memory only; never printed, cached, committed or sent to the cluster. Prompts contain no personal data, no path, no project name.
- A Claude-agent arm (coordinator-run) uses packets under `/tmp/densagent_run/runs/P6_*/` in the `docs/DENSITY_AGENT.md` format (see Results for path and count).

## 8. Reproduce
```
cd pipeline   # venv /tmp/foodseg-venv; PYTHONPATH=.
python -I tools/kcalpath_tables.py build --fndds-dir /tmp/kcalpath/dl_fndds/x/FoodData_Central_survey_food_csv_2022-10-28 --out /tmp/kcalpath   # download command in the script docstring
python -m eval.kcalpath_p6 run --names /tmp/kcalpath/names/tune_vlm.txt --model gpt-6.1-terra --out /tmp/kcalpath/p6/tune_vlm.jsonl   # needs the key; --offline replays the cache
python -m eval.kcalpath_run tune --p6 /tmp/kcalpath/p6/tune_vlm.jsonl /tmp/kcalpath/p6/tune_oracle.jsonl
python -m eval.kcalpath_run freeze       # commit results/kcalpath/FROZEN.json before TEST
python -m eval.kcalpath_run test --p6 ...      # once
python -m pytest -q tests/test_kcalpath_*.py
```

## 9. Out of scope / not claimed
Real photographs, real scans, real foods without an FNDDS code; P8; a clean held-out (none exists locally); calibration claims beyond the stated splits.

## Amendment 1 (2026-12-02, written after the final TUNE run and BEFORE any TEST score of this study)
1. **P6 on solid-rule kinds.** The first TUNE look at P6 (replacing density by the composite's heap density for every item) damaged discrete items (median kcal APE 15.8 -> 36.5 on "single" kinds) because a cup / heap density is the wrong quantity for a solid body priced by its volume. For kinds whose pipeline rule is `solid` (one whole item, topping) P6 now supplies only kcal/100 g and the table's material-density mass is kept (`used = P1+P6k`); bulk-rule kinds take density, kcal/100 g and kcal/mL from the composite as registered. Chosen on TUNE (it is a design fix, not a tuned parameter).
2. **Table bug fixed before the final TUNE run.** `kcalpath_tables.classify` read "1/2 cup" as amount 1; fixed (regex order) and covered by a test; portions and kcal/mL tables rebuilt (counts unchanged: 22,709 portion rows, 4,133 / 3,587 / 413 kcal/mL rows).
3. **P5 grid boundary.** The TUNE score falls monotonically with the exponent (a = 0: 97.1, .25: 71.5, .5: 56.6, .75: 50.0 versus P1 = a of 1); the selected a = 0.75 is the grid edge, i.e. unit portions never beat measured mass on TUNE. Not extended (a = 1 is P1).
4. **Selected parameters** (TUNE, `results/kcalpath/FROZEN.json`): alpha 0.75, lam 0.1, tau 0.0. "Best single path" = lowest TUNE score among {P1, P2, P2alt, P5} with L1b matching and no prior; "best combination" = lowest among every other arm (priors, ensembles, P6 variants) with VLM names at the pipeline volume. Result on TUNE: best single = P1 (no alternative conversion beats the adopted chain), best combination = P2 + p6_composite + prior (score 45.8 vs 47.7 for P1). Both are read off TEST once.
5. **P6 frozen:** gpt-6.1-terra (Responses API), reasoning effort medium, prompt `name_only`, system + schema hash 045c5d20d1f9c5c3, one answer per unique name, no retries (the 8 cache files that an earlier redaction bug had corrupted were deleted and re-asked: a harness fix, not a prompt change). TUNE cost: 104 unique names, 0.60 USD (5.6 tool calls per name). The cheap model gpt-6-luna on the same 104 names: 104/104 valid, 0.10 USD, kcal/100 g and density identical to terra's for the median name (both pick the same table rows); decision: terra stays primary for comparability, luna is a reported sensitivity run.
6. **Comparators added** (rows in the tables): stored GPT-agent answers (`GPTstored`, agentic_food v2, pick policy, VLM names) priced at both volumes; the stored plated run's own totals (`STORED`, which include the existing kcal fallback) on bed 2. The kcal fallback itself is not run on bed 1: its cached breakdowns cover synthetic and N5k names only (`docs/KCAL_FALLBACK.md`), so a bed-1 comparison is "not measured".
7. **Bed 2 pricing.** The stored run applied a learned scene correction after the volume stage; it is folded into each item's volume (v x stored mass / P1 mass) so that P1 reproduces the stored mass exactly; P5 is per instance only (a per-name P5 has no count).
8. **Bed 3** arms are fixed in `kcalpath_n5k.py` (no tuned parameter): EQ, TRUEM, NOISY, PRIOR, EQ_STRICT, WRONGBASIS, P6 (dish string -> composite, same frozen prompt). TUNE is looked at once, TEST once.


## Results (appended 2026-12-02 after the runs; sections above unchanged except Amendment 1)

Files: `results/kcalpath/{TUNE,TEST,PLATED,N5K_TUNE,N5K_TEST}.md` (every arm; the per-item JSONs are regenerated by the commands in section 8 and are not committed), `FROZEN.json`, `test_lock.json`. All numbers below come from those files. TEST of bed 1 and bed 3 was scored once each; MF3D TEST is a reused held-out (section 2), so none of this is a clean confirmation.

### Answer in six lines
1. **No alternative conversion beats the adopted chain P1 on MF3D single items.** TEST, VLM names, pipeline volume: P1 27.1 % median kcal APE [19.7, 34.5]; P2 27.5 (+0.4 [-5.6, +6.8]); P5 29.3 (+2.1 [-1.9, +7.8]); P1+P7 28.0 (+0.8 [-4.2, +6.5]). On TUNE the best single path was P1 itself; the TUNE best combination (P2 + P6 on mixed-dish names + P7) is 29.8 on TEST, +2.6 [-3.3, +10.4] versus P1 (not confirmed).
2. **The only direction with a hint is a cheap two-path median (ENS2 = median(P1, P2))**: TEST 25.6 (-1.6 [-5.3, +2.7]) and mass 17.3 vs 19.6 (-2.2 [-4.2, +3.5]), CI includes 0, TUNE -0.6 [-3.4, +2.4]: same sign on both splits, not significant.
3. **P6 (LLM composite construction) does not help where it is applied by the registered rule on single items** (VLM names, TEST: non-strict only +4.1 [-2.2, +14.0], always +4.1 [-3.6, +15.9]; oracle names non-strict only -2.0 [-8.4, +1.1]). It helps in the controlled conditions where the name is right and the volume is true (plated, true volumes, oracle names: -4.7 [-7.8, -0.2], 35 scenes) and on text-only Nutrition5k dishes (15.5 vs 18.4 % equal-weight, -2.9 [-5.9, +0.7], 400 dishes). The model calls itself a strict match on 92 % of names (103 of 112 on TEST) and decomposes only 2 of 112; the harness strict flag (section 3) says 46 % of VLM-named items (28 % of oracle-named) are non-strict.
4. **Plated scans (35 scenes so far): conversion changes are small next to name and allocation errors.** Per-scan total error is 41.4 % with VLM names, 26.0 % with oracle names, 11.3 % with oracle names and GT masks; none of P2, P3, P5, P7, P6 moves the VLM-name total outside noise. P3 (per-name merge) is identical to per-item to the decimal because same-name items are priced linearly. The informative number is P4d: with oracle names and the true volume shares of the foods, the SAM-mask run's total error falls from 26.0 to 9.4 % (-16.6 [-24.1, +1.2]): most of that scene error is allocation of volume between foods, not total volume or density.
5. **Disagreement between paths does not flag errors** (Spearman of spread vs error -0.07 TEST VLM/pipeline, AUC for the top-quartile P1 errors 0.42); the min-max range of three paths covers the truth in 14 % of items. A TUNE-calibrated conformal 80 % range, split by the strict flag, covers 80.1 % on TEST (VLM names, pipeline volume), 88.4 % at GT volume, 77.5 % oracle names: calibrated but wide (half-width 0.63-0.68 in log kcal, a factor 1.9-2.0).
6. **Cost of strictness.** Strict matches (kcal-strict and density-strict) exist for 54 % of TEST items with VLM names (82 of 151), 72 % with oracle names; the strict flag barely predicts error on TEST (P1 median APE strict 26.0 vs non-strict 29.0, VLM names).

### Test bed 1: MF3D single items

### TEST (151, reused held-out, scored once): median kcal APE % [95% CI] (paired delta vs P1 [CI])

| path | VLM names, pipeline vol | VLM names, GT vol | oracle names, pipeline vol | oracle names, GT vol |
|---|---|---|---|---|
| P1 chain (adopted) | 27.1 [19.7, 34.5] | 23.2 [16.9, 33.0] | 23.0 [19.1, 31.4] | 17.8 [13.0, 26.3] |
| P2 direct kcal/mL | 27.5 [20.6, 34.2] (+0.4 [-5.6, +6.8]) | 26.3 [19.9, 35.8] (+3.0 [-3.8, +9.9]) | 26.5 [21.0, 32.2] (+3.5 [-2.8, +8.0]) | 24.0 [19.6, 30.9] (+6.1 [-0.0, +12.2]) |
| P2alt (+AUSNUT/FAO) | 27.5 [20.6, 34.2] (+0.4 [-5.6, +6.8]) | 26.3 [19.9, 35.8] (+3.0 [-3.8, +9.9]) | 26.5 [21.0, 32.2] (+3.5 [-2.8, +8.0]) | 24.0 [19.6, 30.9] (+6.1 [-0.0, +12.2]) |
| P5 unit/count (a=.75) | 29.3 [20.5, 35.6] (+2.1 [-1.9, +7.8]) | 26.8 [17.9, 34.8] (+3.6 [-1.5, +8.0]) | 26.3 [19.7, 32.7] (+3.3 [-3.8, +7.8]) | 22.2 [17.1, 30.2] (+4.4 [-1.8, +10.0]) |
| P1 + P7 prior | 28.0 [19.6, 35.2] (+0.8 [-4.2, +6.5]) | 28.6 [20.2, 33.9] (+5.4 [-0.4, +10.2]) | 24.3 [19.5, 29.8] (+1.3 [-3.2, +3.9]) | 22.1 [16.7, 28.9] (+4.3 [-0.2, +8.2]) |
| P2 + P7 | 30.7 [23.7, 35.2] (+3.6 [-2.9, +10.8]) | 32.3 [22.6, 37.1] (+9.1 [-0.3, +15.2]) | 28.0 [22.4, 33.5] (+4.9 [-1.7, +10.4]) | 27.8 [22.0, 33.6] (+10.0 [+1.5, +16.1]) |
| P1 + P6 non-strict only | 31.2 [23.2, 41.3] (+4.1 [-2.2, +14.0]) | 27.9 [19.9, 40.2] (+4.7 [-1.4, +14.9]) | 21.0 [13.9, 26.9] (-2.0 [-8.4, +1.1]) | 15.9 [11.1, 20.8] (-1.9 [-7.5, +0.5]) |
| P1 + P6 always | 31.2 [24.2, 40.7] (+4.1 [-3.6, +15.9]) | 31.9 [24.4, 41.4] (+8.7 [-1.4, +18.8]) | 26.0 [20.6, 32.9] (+3.0 [-6.1, +10.1]) | 24.8 [19.9, 32.0] (+7.0 [-2.2, +14.4]) |
| P1 + P6 mixed-dish names | 27.1 [19.7, 34.5] (+0.0 [-2.2, +2.7]) | 24.2 [17.6, 32.9] (+1.0 [-1.8, +5.6]) | 24.4 [19.6, 34.3] (+1.4 [-1.2, +5.2]) | 22.4 [14.9, 30.2] (+4.6 [+0.0, +8.5]) |
| P2 + P6 mixed-dish + P7 (TUNE best combination) | 29.8 [23.7, 35.0] (+2.6 [-3.3, +10.4]) | 32.0 [22.6, 37.1] (+8.8 [-0.3, +15.5]) | 28.0 [23.0, 33.5] (+4.9 [-1.7, +10.4]) | 27.9 [22.3, 33.6] (+10.1 [+2.2, +16.5]) |
| ENS2 = median(P1,P2) | 25.6 [17.8, 34.7] (-1.6 [-5.3, +2.7]) | 22.5 [16.6, 32.9] (-0.7 [-5.2, +2.7]) | 23.0 [19.0, 30.0] (+0.0 [-4.0, +2.5]) | 19.3 [15.6, 26.0] (+1.5 [-2.8, +5.5]) |
| ENS3 = median(P1,P2,P5) | 27.1 [19.9, 32.6] (-0.0 [-3.7, +4.6]) | 23.8 [17.5, 30.6] (+0.5 [-2.5, +4.8]) | 23.3 [19.5, 29.9] (+0.2 [-4.4, +4.8]) | 19.3 [15.2, 27.7] (+1.5 [-1.6, +5.5]) |
| ENS3 + P7 | 26.8 [19.5, 35.0] (-0.3 [-6.2, +7.2]) | 28.0 [20.1, 34.0] (+4.8 [-1.7, +10.8]) | 24.0 [19.1, 30.8] (+1.0 [-5.2, +5.7]) | 23.3 [17.8, 29.5] (+5.5 [-0.5, +10.2]) |
| stored GPT-agent answers (VLM names only) | 31.7 [21.7, 39.7] (+4.6 [-5.6, +13.9]) | 27.5 [20.8, 35.1] (+4.3 [-5.2, +13.0]) | - | - |

n per column: vlm|pipe: 151, vlm|gt: 146, oracle|pipe: 151, oracle|gt: 146

strata (median kcal APE, P1, VLM names, pipeline vol): discrete 22.1, fluid/puree 32.9, mixed dish 35.5, pile 25.6; sizes {'discrete': 79, 'fluid/puree': 12, 'mixed dish': 21, 'pile': 39}

per-stratum median kcal APE, VLM names, pipeline volume:

| path | discrete | fluid/puree | mixed dish | pile |
|---|---|---|---|---|
| P1 chain (adopted) | 22.1 | 32.9 | 35.5 | 25.6 |
| P2 direct kcal/mL | 25.8 | 32.8 | 39.2 | 20.2 |
| P2alt (+AUSNUT/FAO) | 25.8 | 32.8 | 39.2 | 20.2 |
| P5 unit/count (a=.75) | 28.6 | 32.9 | 39.2 | 25.6 |
| P1 + P7 prior | 25.8 | 27.0 | 39.2 | 28.0 |
| P2 + P7 | 26.0 | 27.0 | 38.7 | 29.3 |
| P1 + P6 non-strict only | 27.1 | 39.3 | 39.2 | 31.4 |
| P1 + P6 always | 27.5 | 25.6 | 40.6 | 32.2 |
| P1 + P6 mixed-dish names | 21.7 | 32.9 | 38.6 | 25.6 |
| P2 + P6 mixed-dish + P7 (TUNE best combination) | 25.9 | 27.0 | 39.2 | 29.3 |
| ENS2 = median(P1,P2) | 21.7 | 32.9 | 35.7 | 25.1 |
| ENS3 = median(P1,P2,P5) | 22.8 | 32.9 | 35.5 | 25.6 |
| ENS3 + P7 | 25.8 | 27.0 | 39.2 | 28.0 |

### TUNE (139, development): median kcal APE % [95% CI] (paired delta vs P1 [CI])

| path | VLM names, pipeline vol | VLM names, GT vol | oracle names, pipeline vol | oracle names, GT vol |
|---|---|---|---|---|
| P1 chain (adopted) | 29.8 [24.8, 35.1] | 31.0 [21.5, 37.9] | 26.1 [17.5, 30.4] | 21.5 [15.8, 28.1] |
| P2 direct kcal/mL | 31.1 [24.4, 37.7] (+1.3 [-3.2, +4.4]) | 31.2 [22.2, 38.1] (+0.2 [-3.1, +5.3]) | 26.8 [20.0, 32.3] (+0.6 [-3.0, +7.4]) | 25.4 [17.1, 31.3] (+3.9 [-0.1, +8.1]) |
| P2alt (+AUSNUT/FAO) | 31.8 [25.2, 37.9] (+2.0 [-2.4, +6.0]) | 31.0 [21.1, 38.1] (+0.0 [-4.9, +4.5]) | 26.9 [20.6, 32.5] (+0.7 [-2.3, +8.8]) | 25.2 [16.8, 31.2] (+3.8 [-1.0, +7.8]) |
| P5 unit/count (a=.75) | 31.1 [21.2, 37.8] (+1.3 [-4.9, +5.6]) | 31.4 [20.8, 39.4] (+0.4 [-5.4, +6.6]) | 27.6 [18.3, 32.3] (+1.4 [-4.3, +7.6]) | 22.3 [16.9, 31.6] (+0.8 [-4.1, +8.1]) |
| P1 + P7 prior | 30.5 [23.6, 34.8] (+0.7 [-3.7, +2.7]) | 31.1 [21.3, 36.9] (+0.1 [-4.1, +4.0]) | 22.5 [17.5, 28.8] (-3.6 [-7.2, +2.1]) | 19.8 [16.1, 28.8] (-1.7 [-4.7, +3.7]) |
| P2 + P7 | 29.1 [23.5, 34.6] (-0.8 [-5.6, +2.7]) | 30.7 [22.1, 36.6] (-0.3 [-4.9, +4.6]) | 26.4 [18.5, 31.9] (+0.2 [-6.7, +7.2]) | 26.3 [18.9, 30.8] (+4.9 [-0.6, +9.2]) |
| P1 + P6 non-strict only | 31.0 [25.4, 44.5] (+1.2 [-4.5, +10.7]) | 32.0 [25.5, 38.7] (+1.0 [-5.3, +10.7]) | 28.9 [21.9, 32.1] (+2.7 [-0.7, +10.1]) | 25.4 [20.4, 31.2] (+3.9 [-0.1, +9.9]) |
| P1 + P6 always | 31.0 [23.1, 43.5] (+1.2 [-6.0, +12.0]) | 32.3 [26.8, 38.5] (+1.3 [-5.1, +12.4]) | 28.8 [22.8, 34.9] (+2.7 [-2.3, +12.7]) | 28.2 [23.6, 36.9] (+6.8 [+1.6, +15.1]) |
| P1 + P6 mixed-dish names | 29.1 [23.5, 37.8] (-0.8 [-2.7, +3.1]) | 31.6 [23.1, 39.3] (+0.5 [-2.9, +5.8]) | 26.1 [19.3, 31.1] (+0.0 [-3.1, +5.5]) | 23.4 [16.1, 31.0] (+1.9 [-0.8, +5.3]) |
| P2 + P6 mixed-dish + P7 (TUNE best combination) | 28.0 [21.3, 34.6] (-1.8 [-7.4, +1.7]) | 31.1 [23.7, 38.1] (+0.1 [-4.7, +4.8]) | 23.3 [18.2, 29.6] (-2.8 [-7.6, +4.9]) | 25.0 [17.5, 29.5] (+3.6 [-1.3, +7.6]) |
| ENS2 = median(P1,P2) | 29.2 [22.8, 36.8] (-0.6 [-3.4, +2.4]) | 31.0 [21.4, 37.7] (+0.0 [-3.8, +3.5]) | 26.1 [18.8, 30.9] (+0.0 [-3.3, +4.5]) | 25.0 [16.1, 31.0] (+3.6 [-1.2, +6.7]) |
| ENS3 = median(P1,P2,P5) | 30.7 [24.0, 35.3] (+0.9 [-2.0, +2.6]) | 31.2 [21.4, 38.6] (+0.2 [-2.6, +4.4]) | 26.1 [18.4, 30.7] (+0.0 [-2.0, +3.1]) | 21.4 [16.9, 29.1] (-0.1 [-2.5, +3.0]) |
| ENS3 + P7 | 30.5 [23.5, 35.4] (+0.7 [-4.0, +3.5]) | 31.2 [21.1, 37.7] (+0.2 [-4.3, +5.6]) | 23.3 [17.7, 29.6] (-2.8 [-6.6, +3.9]) | 20.8 [16.8, 29.2] (-0.7 [-4.3, +6.0]) |
| stored GPT-agent answers (VLM names only) | 23.4 [19.9, 28.5] (-6.4 [-11.8, -0.1]) | 23.3 [19.4, 29.5] (-7.7 [-14.7, +1.4]) | - | - |

n per column: vlm|pipe: 139, vlm|gt: 136, oracle|pipe: 139, oracle|gt: 136

strata (median kcal APE, P1, VLM names, pipeline vol): discrete 15.8, fluid/puree 29.6, mixed dish 34.6, pile 39.4; sizes {'discrete': 59, 'fluid/puree': 9, 'mixed dish': 39, 'pile': 32}

per-stratum median kcal APE, VLM names, pipeline volume:

| path | discrete | fluid/puree | mixed dish | pile |
|---|---|---|---|---|
| P1 chain (adopted) | 15.8 | 29.6 | 34.6 | 39.4 |
| P2 direct kcal/mL | 15.8 | 32.7 | 44.6 | 39.6 |
| P2alt (+AUSNUT/FAO) | 15.8 | 32.7 | 45.4 | 39.6 |
| P5 unit/count (a=.75) | 11.1 | 29.6 | 35.3 | 39.4 |
| P1 + P7 prior | 14.8 | 37.2 | 31.6 | 39.3 |
| P2 + P7 | 14.5 | 36.6 | 34.8 | 35.7 |
| P1 + P6 non-strict only | 26.9 | 26.6 | 46.9 | 44.9 |
| P1 + P6 always | 28.9 | 28.8 | 28.0 | 43.9 |
| P1 + P6 mixed-dish names | 15.8 | 24.0 | 45.4 | 44.2 |
| P2 + P6 mixed-dish + P7 (TUNE best combination) | 14.5 | 28.1 | 34.6 | 37.4 |
| ENS2 = median(P1,P2) | 14.5 | 29.2 | 34.8 | 37.8 |
| ENS3 = median(P1,P2,P5) | 14.5 | 29.6 | 34.8 | 39.4 |
| ENS3 + P7 | 14.5 | 37.2 | 34.6 | 39.3 |


Names: TUNE 139 / TEST 151 objects; GT-volume columns drop the 5 items with sheet w/V outside 0.2-1.6. Selected on TUNE: P5 exponent 0.75 (grid edge: lower exponents are monotonically worse, so unit portions never beat measured mass), P7 lam 0.1 tau 0.0. Fallbacks are reported in the per-item JSON (`used`): on TEST with VLM names P2 applied to 79 of 151 items (the rest fell back to P1), P5 to 56, P7 prior existed for 100. The stored GPT-agent comparator reproduces the published 31.7 % on TEST (registered pick policy).

**Coverage: what each path costs** (names pooled over the 290 objects of TUNE+TEST; strict = kcal-strict and density-strict):

names=vlm, all 290 objects (TUNE+TEST pooled): kcal-strict 168, density-strict 210, strict 143, non-strict 147; P2 table (fndds_cup, strict name) 113, P5 qualifies 94, P7 prior 163
| stratum | n | strict | P2 table | P5 unit | P7 prior |
|---|---|---|---|---|---|
| discrete | 138 | 67 | 49 | 64 | 69 |
| fluid/puree | 21 | 9 | 10 | 4 | 11 |
| mixed dish | 60 | 35 | 25 | 23 | 39 |
| pile | 71 | 32 | 29 | 3 | 44 |

names=oracle, all 290 objects (TUNE+TEST pooled): kcal-strict 208, density-strict 272, strict 196, non-strict 94; P2 table (fndds_cup, strict name) 146, P5 qualifies 112, P7 prior 202
| stratum | n | strict | P2 table | P5 unit | P7 prior |
|---|---|---|---|---|---|
| discrete | 138 | 88 | 53 | 85 | 88 |
| fluid/puree | 21 | 18 | 18 | 0 | 18 |
| mixed dish | 60 | 42 | 39 | 27 | 51 |
| pile | 71 | 48 | 36 | 0 | 45 |

P5-qualifying oracle names (name, unit g, portion description): asparagus (10 g, 1 piece) x2; bacon (8 g, 1 medium slice (yield after co) x3; bagel (69 g, 1 miniature) x3; biscuits (45 g, 1 biscuit) x3; brownies (50 g, 1 medium) x3; burrito (220 g, 1 small/regular) x3; cabbage (900 g, 1 head) x3; cake (200 g, 1 piece/slice, any size) x3; cauliflower (13 g, 1 piece) x3; cinnamon roll (90 g, 1 medium) x3; cookies (30 g, 1 medium) x3; corn dog (88 g, 1 cocktail/miniature) x3; crab cake (85 g, 1 cake or patty) x3; croissant (57 g, 1 medium croissant) x3; doughnut (45 g, 1 stick/twist) x3; falafel (17 g, 1 patty) x3; frankfurter sandwich (102 g, 1 sandwich) x3; french toast (65 g, 1 slice, any size) x3; hashbrown (55 g, 1 patty) x3; mango (25 g, 1 slice/chunk) x3; melons (562 g, 1 medium wedge/slice) x3; muffin (130 g, 1 medium) x3; onion (82 g, 1 whole) x3; pancake (50 g, 1 medium pancake) x3; papaya (185 g, 1 fruit) x3; peach (85 g, 1 fruit) x3; peanut butter and jelly sandwiches (84 g, 1 sandwich) x3; pie (250 g, 1 mini/small slice) x3; pineapple (480 g, 1 fruit) x3; pizza (450 g, 1 piece, medium pizza) x3; quesadilla (52 g, 1 half circle) x3; sandwich (145 g, 1 regular) x3; sausages (28 g, 1 slice) x3; shrimp (10 g, 1 small/medium shrimp) x1; sushi (30 g, 1 piece) x3; taco (105 g, 1 large) x3; tofu (120 g, 1 piece (2-1/2" x 2-3/4" x 1")) x2; tortilla (28 g, 1 medium) x2; waffle (75 g, 1 medium waffle) x3

The P5 list shows why unit portions do not help: FNDDS "1 piece" / "1 medium" weights are heterogeneous (cabbage 900 g per head, cauliflower 13 g per piece, bagel 69 g miniature) and a count of 1 object is not a count of pieces in an MF3D crop; the matched unit is picked by a fixed rule, not by the item's size. P2's AUSNUT / FAO sources add no strict rows for these names (P2alt = P2).

**Uncertainty (TEST).** Spearman(spread, P1 APE) -0.11 (VLM, pipeline), -0.15 (VLM, GT), -0.05 / -0.09 (oracle); AUC for flagging the top-quartile P1 error 0.42 / 0.39 / 0.47 / 0.46 (below 0.5 = spread is slightly anti-informative); [min, max] of P1/P2/P5 covers the truth in 14 / 15 / 17 / 18 % of items with median relative width 3-8 %; conformal 80 % ranges from TUNE cover 80.1 / 88.4 / 77.5 / 78.8 %. P6's own stated range was not scored for coverage (not measured).

### Test bed 2: plated MF3D scenes (offline re-pricing of the kcalgoal run)

Per-scan total kcal APE %, median [95% CI, scene bootstrap, 2000 resamples] and paired delta vs P1 per item in the same condition; 35 scenes finished in all three arms (16 dev-numbered / 19 test-numbered; nothing is tuned on bed 2).

| path | VLM names, SAM masks | oracle names, SAM masks | oracle names, GT masks | oracle names, true volumes |
|---|---|---|---|---|
| P1 per item (adopted) | 41.4 [31.4, 50.9] | 26.0 [12.5, 32.4] | 11.3 [5.6, 28.0] | 14.4 [9.2, 18.9] |
| P3 P1 per name | 41.4 [31.4, 50.9] (+0.0 [-0.0, +0.0]) | 26.0 [12.5, 32.4] (+0.0 [-0.0, +0.0]) | 11.3 [5.6, 28.0] (+0.0 [-0.0, +0.0]) | 14.4 [9.2, 18.9] (+0.0 [+0.0, +0.0]) |
| P2 per item | 44.2 [25.6, 50.8] (+2.8 [-8.4, +6.9]) | 24.3 [9.8, 33.4] (-1.7 [-13.0, +3.5]) | 12.8 [7.3, 28.8] (+1.6 [-5.0, +7.9]) | 14.9 [11.9, 19.4] (+0.5 [+0.0, +5.8]) |
| P5 unit/count | 34.4 [22.7, 50.9] (-7.0 [-18.6, +9.0]) | 27.8 [13.4, 39.7] (+1.8 [-8.1, +18.9]) | 14.9 [7.5, 25.2] (+3.6 [-11.4, +13.9]) | 11.1 [7.6, 17.9] (-3.3 [-8.9, +4.3]) |
| P1 + P7 | 36.5 [22.6, 47.8] (-4.9 [-12.4, +3.3]) | 22.4 [13.5, 33.9] (-3.6 [-8.8, +7.3]) | 15.2 [8.7, 21.7] (+3.9 [-7.3, +8.0]) | 14.6 [9.2, 20.5] (+0.2 [-3.3, +4.2]) |
| P2 + P7 | 34.4 [23.1, 53.8] (-7.0 [-13.9, +3.9]) | 20.4 [13.4, 32.5] (-5.6 [-11.9, +5.7]) | 15.6 [9.9, 22.8] (+4.4 [-6.4, +8.3]) | 15.1 [9.5, 21.5] (+0.7 [-1.7, +6.4]) |
| P1 + P6 non-strict | 41.4 [30.9, 48.1] (+0.0 [-11.8, +6.8]) | 27.7 [14.8, 32.4] (+1.7 [+0.0, +5.4]) | 16.2 [6.7, 28.0] (+5.0 [-7.5, +13.8]) | 9.7 [7.2, 14.4] (-4.7 [-7.8, -0.2]) |
| P1 + P6 always | 39.9 [30.6, 47.8] (-1.5 [-11.8, +6.7]) | 20.0 [11.3, 31.1] (-6.0 [-14.8, +6.5]) | 24.5 [15.5, 31.1] (+13.2 [+0.7, +19.5]) | 21.3 [11.8, 26.5] (+6.9 [-1.8, +11.9]) |
| P1 + P6 mixed-dish | 41.4 [31.4, 50.9] (+0.0 [+0.0, +1.1]) | 26.0 [12.5, 32.4] (+0.0 [+0.0, +1.1]) | 17.2 [5.8, 28.7] (+5.9 [-3.2, +17.4]) | 12.1 [8.1, 18.6] (-2.3 [-5.2, +2.0]) |
| P4a top-down, pipeline fractions | 41.4 [31.4, 50.9] (+0.0 [-0.0, +0.0]) | 26.0 [12.5, 32.4] (+0.0 [-0.0, +0.0]) | 11.3 [5.6, 28.0] (+0.0 [-0.0, +0.0]) | 14.4 [9.2, 18.9] (+0.0 [-0.0, +0.0]) |
| P4b top-down, lifted-point shares | 41.4 [32.4, 48.8] (+0.0 [-5.6, +4.4]) | 24.8 [11.2, 35.1] (-1.2 [-10.2, +5.2]) | 11.4 [9.1, 24.5] (+0.1 [-9.8, +7.3]) | n/a |
| P4c top-down, equal shares | 39.4 [29.9, 49.4] (-1.9 [-11.4, +5.3]) | 24.4 [7.6, 32.4] (-1.6 [-13.4, +8.9]) | 16.3 [8.8, 30.0] (+5.1 [-5.7, +17.7]) | 16.6 [12.2, 26.6] (+2.2 [-2.4, +14.5]) |
| P4d top-down, oracle fractions | n/a | 9.4 [6.2, 28.9] (-16.6 [-24.1, +1.2]) | 13.8 [6.8, 28.8] (+2.5 [-8.9, +5.4]) | 14.4 [9.2, 18.9] (+0.0 [-0.0, +0.0]) |
| stored run total (incl. existing kcal fallback) | 40.9 [30.0, 48.9] (-0.5 [-10.8, +5.7]) | 26.0 [12.5, 32.4] (+0.0 [-0.0, +0.0]) | 15.2 [6.7, 28.0] (+4.0 [-7.0, +15.8]) | n/a |

**Incomplete input.** The end-to-end run was still going on the cluster (jobs `kcal_full1/2`, 35-37 of 69 scenes per arm) when this was scored; only scenes finished in all three arms enter (35). Rerun when it finishes: fetch `runs/` and `truth.json` again (section 8) and run `kcalpath_plated run`; the per-scan CIs will shrink and the table is then final. The re-pricer reproduces the stored mass exactly and the stored kcal within 1 % for 86 of 105 (scene, arm) pairs (the rest differ by the stored run's LLM kcal fallback, shown as the STORED row). The energy-weighted view (oracle names, volume only, share of true scan kcal): SAM masks gross 61 %, net 22 %, pure misallocation 18 %, cancellation fraction median 0.35; GT masks gross 14 %, net 12 %, misallocation 2.9 %.

### Test bed 3: Nutrition5k text (dish kcal/g, median APE [dish bootstrap])

TEST (400 dishes, scored once):

| arm | n | median [CI] | mean | delta vs EQ [CI] |
|---|---|---|---|---|
| EQ | 400 | 18.4 [16.2, 20.9] | 61.8 | +0.0 [+0.0, +0.0] |
| TRUEM | 400 | 7.3 [6.5, 8.4] | 34.9 | -11.0 [-13.3, -8.9] |
| NOISY | 400 | 11.5 [10.1, 13.6] | 41.6 | -6.8 [-9.2, -4.3] |
| PRIOR | 392 | 26.9 [23.1, 31.3] | 81.6 | +8.5 [+5.2, +12.8] |
| EQ_STRICT | 392 | 35.0 [32.1, 41.3] | 84.0 | +16.6 [+13.8, +22.2] |
| WRONGBASIS | 400 | 9.4 [8.2, 11.0] | 37.2 | -8.9 [-11.3, -6.4] |
| P6 | 400 | 15.5 [13.1, 18.3] | 53.5 | -2.9 [-5.9, +0.7] |
share of resolved ingredients that are kcal-strict: mean 0.66; dishes with all ingredients strict 0.27
P6 composites available for 400 of 400 dishes

TUNE (150 dishes, looked at once before TEST):

| EQ | 150 | 18.9 [15.8, 20.9] | 30.3 | +0.0 [+0.0, +0.0] |
| TRUEM | 150 | 10.8 [9.1, 12.5] | 21.3 | -8.1 [-10.1, -5.1] |
| EQ_STRICT | 148 | 37.2 [29.5, 51.1] | 58.3 | +18.1 [+11.5, +31.6] |
| P6 | 150 | 15.7 [14.1, 19.5] | 24.9 | -3.2 [-5.2, +1.0] |

Reading: true masses halve the error (7.3 vs 18.4); mixing on the wrong basis (true masses read as volume fractions) costs 2 points (9.4 vs 7.3); simulated noisy masses sit between (11.5); a prior-weight (FNDDS portion weight) is worse than equal weights (+8.5 [+5.2, +12.8]); dropping non-strict ingredients is much worse (+16.6); the LLM composite from the ingredient list alone gains 2.9 points over equal weights, CI touching 0.

### P6: how often it triggers, what it costs, what the model does
Harness trigger (non-strict, VLM names): 46 % of TEST items (56 % of TUNE); oracle names 28 % (37 %); mixed-dish names 20 of 151 items. The model returns 1 component for 110 of 112 TEST names and says strict_match for 103; 11 cited rows could not be resolved in the tables (the model's own numbers were then used and the component flagged). Median |P6 kcal/100 g / L1b kcal/100 g - 1| on non-strict items: 0.01 (VLM names, TEST), 0.12 (oracle). gpt-6.1-terra, effort medium: TUNE 104 names 0.60 USD, TEST 112 names 0.60 USD, 5.1-5.6 tool calls per name; gpt-6-luna on the 104 TUNE names 0.10 USD with the same table rows for the median name. Spend including the pilot, plated names, 422 N5k dish strings and the 8 re-asked corrupted cache entries: **4.85 USD of the 75 USD cap** (ledger `/tmp/kcalpath/llm_cache/ledger.jsonl`, `spend.json`; the pilot projection was about 0.006 USD per unique name, so TUNE + TEST + plated + N5k were far below the cap and no stop was needed). A Claude-agent arm is prepared, not run: **202 packets** (every unique TUNE + TEST VLM and oracle name) under `/tmp/densagent_run/runs/P6_names/all/<id>/task.md` (id map `/tmp/densagent_private/kcalpath_p6_ids.json`, built by `pipeline/tools/kcalpath_packets.py build`; run each with `scripts/densagent_sandbox.sh P6_names all <id> <agent>`; ingest with `kcalpath_packets.py ingest --out F` and score with `kcalpath_run ... --p6 F`).

### Which path wins where
- **Discrete items (79 TEST objects):** P1 22.1 %, P1 + P6 on mixed-dish names 21.7, ENS2 21.7; P5 (unit portion) 28.6 and P7 25.8 are worse. The material-density rule for whole items is hard to beat with table portions.
- **Piles (39):** P2 20.2 vs P1 25.6 (the one stratum where direct kcal/mL looks better; n = 39, CI not computed per stratum, TUNE did not show it: TUNE pile P2 39.6 vs P1 39.4).
- **Mixed dishes (21) and fluids/purees (12):** no path is consistently better; stratum medians move by 3-6 points either way with n of 12-21.
- **Plated scans:** names and volume allocation dominate; the conversion path matters at the 2-5 point level (P7 and P5 point estimates are lower with VLM names but the CIs span -19 to +9).
- **Mixed dishes in text (N5k):** weights matter far more than anything else (true masses 7.3 %); an LLM composite helps a little over equal weights.

### Exact rerun commands
Section 8 plus: `python -m eval.kcalpath_plated run --p6 TUNE_P6 TEST_P6 PLATED_P6` (fetch the kcalgoal data first: `ssh ... 'cd $S/kcalgoal/e2e && tar cf - runs --exclude=*.png --exclude=*.jpg'` into `/tmp/kcalpath/kcalgoal_data/` plus `cat $P/kcalgoal/truth.json > truth.json`), `python -m eval.kcalpath_n5k names` then `... run --split tune|test --p6 FILE`. P6 inputs are `/tmp/kcalpath/names/*.txt` (unique names; regenerated by the snippets in `/tmp/kcalpath/STATUS.md` history) and `/tmp/kcalpath/run_shards.sh MODEL PREFIX TAG` (8 parallel shards); with the cache `/tmp/kcalpath/llm_cache` every P6 file replays offline with `--offline`.

### Unverified / not measured
- The reused TEST split: a positive path would need a fresh split; no path was positive. The tables and matcher were shaped on MF3D dev categories and the MF3D kcal truth is the FNDDS row of the true code, so P2 / P5 / P7 values built from the same code are favoured for oracle names (and still did not win).
- Bed 2 is a partial run (35 of 69 scenes); the STORED comparator includes the existing kcal fallback, which is not isolated; the stored run's learned scene correction is folded into volumes (mass reproduced exactly, kcal not for 19 of 105 pairs).
- P6: single answer per name at one effort with a sampling-fixed reasoning model (no repeats measured); P6 crops arm, P6 stated-range coverage, the Qwen3-VL arm (prepared in `scripts/bouchet/kcalpath_p6_qwen.sbatch`, GPU not requested) and the Claude-agent arm (packets only) are not measured; vLLM tool calling for Qwen3-VL is untested; the Anthropic backend is mock-tested only (no key). The luna model was run on TUNE only.
- P8 (learned direct mass) not built. P4b uses lifted-point counts as the proxy for visible surface area (not a mesh area); P5 count = 1 per instance (no count from the scan); the strata list is hand-made from oracle names.
- Bed 1 uses stored volumes from oracle-mask (cfg F) carving; end-to-end on real scans is untested.
