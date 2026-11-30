# Food-matching pre-registration (name -> FNDDS entry, kcal/g and bulk density)

Written 2026-11-30 on branch `nov-checkpoint`, committed BEFORE any matching change or any VLM arm is run. v5, v6, v7 are not used. This file includes the two coordinator amendments of the same day (VLM arms V1-V3, composition arms V4-V5); they are part of the pre-registration, not post hoc additions. Code: `pipeline/eval/food_matching.py` (benchmark, committed with this file). The only source change committed with it is `nutrition.fndds_ranked` (top-k of the existing lexical scorer, top-1 identical to `_fndds_per100g`; tests pass).

Reference numbers of the UNCHANGED matcher (V0 = L0, printed by `python -m eval.food_matching score v0 --split tune|test`), so no later number can be tuned against them:

| split | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| TUNE | oracle | 132 | 26.5 | 50.0 | 2.7 / 13.0 | 16.8 / 23.1 |
| TUNE | VLM | 132 | 22.7 | 28.8 | 19.4 / 51.4 | 20.1 / 28.6 |
| TEST | oracle | 147 | 40.8 | 59.9 | 2.4 / 13.1 | 12.9 / 20.3 |
| TEST | VLM | 147 | 29.9 | 42.2 | 12.1 / 28.3 | 14.7 / 23.8 |

(TEST oracle top-1 40.8 and VLM 29.9 reproduce E1b's held-out H0 numbers.)

## 1. Benchmarks (truth that is not our table)

- **(a) MF3D FNDDS-code retrieval.** Each object's `gt.json["fndds"]` is the target (objects whose code is absent from the local FNDDS table, 11 of 290, are dropped). Top-1 and top-5 exact code accuracy; kcal/100 g APE of the retrieved entry vs the target code's. For oracle names (the pipeline's category string) and stored VLM names (Qwen3-VL-8B crop-vote, `runs/naming_v2/.../crop_vote/names/orbit`). A generic name (`naming.GENERIC`) counts as no retrieval (top-1/5 miss; kcal from `generic_per100g`), as the main path does. This measures matching, not calories; many MF3D codes are one of several equally defensible entries (e.g. "Apple, raw"), so absolute top-1 is bounded well below 100.
- **(b) MF3D bulk density.** `estimate_mass(name, V_gt)` through the CURRENT mass rules (kind inference, `BULK_KIND_SCALE`, envelope ratio, via `eval.mass_budget.mass_for`) vs measured `weight_g`; density APE = |m / w - 1| at the sheet volume (the oracle-volume floor of MASS_BUDGET). Objects with measured w / V outside [0.2, 1.6] g/mL (MASS_BUDGET GT-noise filter) are excluded from density metrics only. Non-circular: weight and volume are measured.
- **(c) Nutrition5k.** Metadata copied from Bouchet (dish row = id, total kcal, total mass, ...; the first commit of `n5k_dishes.json` had the kcal and mass columns swapped, found when the TUNE dish APE came out at 70 %, fixed before any TEST scoring; the VLM runs only used ingredient lists so they are unaffected) (`dish_metadata_cafe1/2.csv`, `ingredients_metadata.csv`, 2.3 MB, small files only; `data/` is git-ignored, the compact derived files are committed). (c1) ingredient name -> kcal/g: N5k `ingredients_metadata.csv` cal/g (USDA SR derived; our FNDDS 2019-2020 table is a different table, so the truth is independent of the matched entry but not of USDA) vs the matcher's kcal/100 g / 100; groups = hash parity of the ingredient head noun (last token), TUNE even / TEST odd. (c2) composite dishes: true dish kcal/g = total kcal / total mass from the dish metadata (per-ingredient mass and kcal given). Imagery is unavailable, so only text-only arms run on it (section 4). Dish split: hash of dish id parity, TUNE even / TEST odd; dishes with >= 2 ingredients, at most 400 per half (first by sorted id, fixed now).
- **(d) Plated dev GT.** Not available locally (scene `gt.json` is cluster-only, DESIGN.md s.1); deferred, listed in RESULTS as not done.

## 2. Split, reuse and circularity (flagged)

TEST = E1's held-out category half (`results/user_hints/e1_heldout_keys.txt`, 151 objects, 52 categories, 147 after dropping missing codes); TUNE = the other 139 non-bowl objects (= E1b dev, 132 after the drop). Key lists: `results/food_matching/tune_keys.txt`, `test_keys.txt`. Flags: (1) the density synonyms and `_FNDDS_ALIASES` were written while looking at MF3D (docs/density.md, data/density/sources.md record MF3D-driven proxy rows: corn dog / falafel / taco / gyoza -> burrito, pancake / waffle / french toast -> cornbread, pudding -> yogurt, mango / papaya -> peaches, ...); (2) this held-out half was already scored in E1, E1b, MASS_BUDGET-related work and the naming studies, so TEST is no longer a clean confirmation; (3) the VLM naming prompts and the namer were selected on the even-category half = TUNE. **Sensitivity analysis (reported next to every TEST number):** drop the 38 categories whose oracle name hits a proxy synonym (a density synonym row sharing no token with the name) or a `_FNDDS_ALIASES` key, listed in `alias_shaped_categories.txt`; computed on the unchanged code and frozen now. A gain that exists only in those 38 categories is not evidence for the method.

## 3. Lookup arms (priority 1)

L0 = current code. L1 = clear-bug fixes only (proxy-synonym and fuzzy false positives, French fry vs toast, generic-mixture rows, raw/cooked and plural handling) with unit tests. L2 = L1 + a better lexical scorer (token-weighted + character n-gram, own code, no new dependency; sentence-transformers / transformers are NOT installed in the local env and no embedding model is cached, so true semantic retrieval is not available offline here and no external API is used; stated as a limit). L3 = L2 + consistent raw/cooked and solid/envelope handling. L4 = L3 + composite-dish fallback (fraction-weighted ingredient kcal/g) where the name is a known composite. Each is opt-in until adopted.

**Pick rule on TUNE (fixed now):** among L1..L4, maximise TUNE top-1 with VLM names; a candidate whose TUNE density APE median is worse than L0 by more than 0.5 points, or whose TUNE kcal/100 g APE median is worse by more than 1 point, is excluded; ties go to the simpler arm. Then score TEST once.

**Adoption rule (TEST, paired cluster bootstrap by category, 2000 resamples, 95 % CI of the difference vs L0):** adopt only if top-1 (VLM names) and density APE (VLM names, difference of medians) both do not worsen significantly and at least one improves with a CI excluding 0; no regression in the main-path tests (`tests/test_main_path.py`, `test_name_fusion.py`, `test_density_table.py`, `test_fndds_density.py`, `test_mass_step.py`, full laptop suite, server tests from the repo root). Oracle-name and sensitivity (38 categories removed) numbers are reported, not gating. Adoption means a `SETTINGS["matching"]` switch in `foodscan/main.py` set to the winner; a VLM arm adopted must keep the lookup as anchor and fallback when the VLM is unavailable. Downstream: MF3D end-to-end mass and kcal APE with stored volumes (E1 `H0` conventions), before vs after.

## 4. VLM arms (amendments 1 and 2, 2026-11-30)

All use the cluster's vLLM, Qwen3-VL-8B-Instruct, served as in `scripts/bouchet/mf3d_naming_signals.sbatch` (fresh code dir with a COMMIT file, never `sync.sh`; polled by job id at >= 10 min with `sacct`; no `pgrep` loops). Combined GPU cap for all VLM arms: 1.5 h (`gpu_devel` if the default queue pends). Priority order if time is short: bug fixes + improved lookup, V2, V4 on N5k, V5, V1 and V3. An arm that does not run is listed as not run, not dropped.

Crops: the E1 naming crops (`naming.crop_view` of the stored boxes, 3 views per object, orbit). **Leakage rule:** prompts contain the item crop, the name under test (oracle name only in the oracle condition; stored VLM name otherwise) and retrieved table rows. No MF3D category, FNDDS code, weight, volume, kcal or measured density enters any prompt; the candidate rows are retrieved from the name alone, and are shown with their values (kcal/100 g, g/mL, description), in a fixed random order so rank is not leaked.

| Arm | Definition |
|---|---|
| V0 | lookup baseline = L0, and the improved lookup picked in section 3 |
| V1 | VLM direct: crop + name -> JSON {bulk_density_g_ml, kcal_per_g}. No table. FNDDS top-1 is not defined for V1 (reported n/a); kcal/100 g APE vs the target code's, density APE vs measured |
| V2 | retrieval-augmented: top-5 FNDDS rows (names -> `fndds_ranked`) and top-5 density rows (`DensityTable` scores) with values; the VLM returns {pick: index or null, adjusted kcal_per_g / density with a one-line reason}. Logged: pick, value, reason. Metrics on the chosen entry (code retrieval) and on the final values |
| V3 | V2 + a simulated user description from the frozen E1 simulator at MED noise (`eval/user_hints/e1.py`, name channel `draw_name`, same seeds), fused with F1 (`name_fusion.lookup_name`: the typed name replaces the VLM name for retrieval only if it resolves to FNDDS rows) |
| V4 | composition: the VLM classifies the item homogeneous or composite; homogeneous -> V2; composite -> components with mass fractions, each through V2 retrieval + pick; kcal/g = sum f_i k_i, density = harmonic mass-weighted (1 / sum f_i / d_i). Logged: components, fractions, rows |
| V5 | V4 + up to 2 questions to the simulated user, asked only when the model's confidence is low or the candidate kcal/g spread (max/min of the top-3) exceeds 1.5. Question types: what is in it, fried/baked/raw, pick of the top-3 candidates; answers from GT by the frozen E1 noise model, fused with F1. Report kcal/g error vs number of questions |

N5k composite test (V4, V5, text only; truth = total kcal / total mass): three input conditions, (i) ingredient names only, the model estimates fractions, (ii) names plus noisy masses (lognormal sigma 0.34, the E1 portion sigma), (iii) the full description (names + exact masses; this bounds composition arithmetic + retrieval from fraction error). Also reported: the homogeneous/composite call vs ingredient count (>= 2 composite), and a lookup-only reference C0 (equal weights over ingredient lookups) and C* (true masses, lookup values) which splits retrieval error from fraction error.

**Calibration check (all VLM arms):** share of adjustments where the adjusted value is further from truth (|log ratio|) than the candidate it adjusted; with its bootstrap CI.

**Selection:** the VLM arm configuration (prompt variant, k) is fixed to one prompt written before running; no prompt iteration on TEST. A selection on TUNE is allowed only between prompt wordings 1 and 2 (both frozen in the committed script before running); TEST is run once. Adoption of a VLM arm uses the same rule as section 3 (against the picked lookup), with the lookup as anchor and fallback.

## 5. Not claimed in advance

MF3D kcal truth is weight x the dataset's own FNDDS code, so kcal APE here is retrieval; the 38 alias-shaped categories and the used held-out half limit the strength of any TEST claim; semantic embeddings are not tested (not installed).
