# Calorie fallback (LLM ingredient breakdown)

Code: `pipeline/foodscan/kcal_fallback.py` (in `FINGERPRINT_SKIP`; name -> per-100 g nutrition only, no geometry or mass),
wired in `pipeline/foodscan/main.py` (`_nutrition_fallback`, `_price`, `SETTINGS["kcal_fallback"]`, `--no-kcal-fallback`).
Measurement script: `pipeline/tools/kcalfb_measure.py` (names: `pipeline/tools/kcalfb_names.py`). Tests: `pipeline/tests/test_kcal_fallback.py`.

## What it does and when it triggers
Only for an item that has a mass but whose name the nutrition table (`nutrition.local_per100g`: `nutrition_local.csv`, then FNDDS) cannot price.
A name that matches is never touched. Chain: (1) table; (2) the LLM lists the food's ingredients as served with mass fractions, each ingredient is matched
with the same table matcher (head-noun check, one repair round for unmatched ingredients), kcal/100 g = mass-weighted mean; (3) flagged generic median
(`generic_per100g`, ~143 kcal/100 g). The LLM is the naming stage's OpenAI-compatible endpoint (`OPENAI_BASE_URL`, `NAMING_MODEL`); only the name text is sent.
No endpoint, timeout, malformed JSON, fractions that do not sum to ~1 (or ~100), under 80 % of the mass matched, kcal outside 5-900 per 100 g: step 3, never an exception.
Mass and density are not changed by the fallback (kcal = per-100 g x the item's own `mass_g`).

result.json (additive): per item `nutrition_provenance` (`kind`: table | llm_ingredients | generic | gpt | none; for `llm_ingredients` the ingredients, fractions,
matched rows, model, prompt version, cache hit), `nutrition_per_100g`, a `nutrition:` warning; top level `nutrition_summary`
(`items_by_kind`, `totals_incomplete`, `totals_approximate`). An LLM- or generic-priced item does not make the run `partial`; `totals_approximate` is true instead.

## Root cause of the orzo / farro class of misses
Data, not the matcher threshold: the bundled FNDDS table (5624 rows) has no row for orzo, farro, polenta, risotto, ramen, thyme, rosemary, oregano, shallot,
tempeh, tatsoi, tomatillo, ... and the matcher has no alias for them (`local_per100g("orzo")` is None at L1b and L4; "bulgur" and "couscous" do have rows).
`nutrition_local.csv` has 21 rows. Density is a separate lookup: orzo gets a cooked-couscous density (0.664 g/mL, from the density table), farro falls to the
"global median of table" density (0.651 g/mL, confidence 0.2), so mass is produced and only the kcal is missing.
Second, independent cause found while reading the results: `data/` is gitignored except `data/density`, so a `git archive` deploy
(`$P/head_0fc66377`) has no `data/fndds` and no `nutrition_local.csv`. Measured on that deploy: 6/6 name sets have 100 % of names and items unmatched
(`cov_headdeploy.json`), i.e. every item gets no kcal, and the fallback cannot help (its ingredient matching and the generic median need the same table).
Any cluster deploy must copy `data/fndds` and `data/nutrition_local.csv` next to the code.

## Measured coverage (names with no table match, L1b, with the nutrition data; `$S/kcalfb/cov_with.json`)
| name set | names unmatched | items unmatched |
|---|---|---|
| synthetic held-out (120 scenes) | 7/32 | 74/356 (20.8 %) |
| synthetic dev | 3/87 | 11/556 (2.0 %) |
| synthetic pool | 3/90 | 68/2748 (2.5 %) |
| synthetic all | 10/122 | 142/3104 (4.6 %) |
| Nutrition5k vocabulary / used names | 22/552 / 13/250 | 1173/28679 (4.1 %) / 1242/28455 (4.4 %) |

After the fallback every one of those names gets a number (0 names of kind `none` in all four runs), split between the LLM breakdown and the generic median
(28 unmatched distinct names: 10 synthetic, 21 Nutrition5k, 3 in both; `fill.json` of each run):
| run (model, prompt) | synthetic names LLM / items LLM | N5k names LLM / items LLM |
|---|---|---|
| v1, Qwen3-VL-8B | 8/10, 100/142 | 9/21, 180/1132 |
| v1, Qwen3-VL-32B-FP8 | 10/10, 142/142 | 11/21, 135/1132 |
| v2, 8B (shipped prompt) | 10/10, 142/142 | 15/21, 593/1132 |
| v2, 32B-FP8 | 7/10, 111/142 | 17/21, 625/1132 |
The names left on the generic median under v2-8B: capers, oregano, rosemary, tatsoi, tempeh, thyme (herbs and rare vegetables the table also lacks).
No reference exists for these names; their accuracy is not measured.

## Measured accuracy (proxy: leave-one-name-out on names the table prices)
For 300 names that DO match (sampled from 603), the whole-name row is hidden, the chain is run, kcal/100 g is compared with the hidden row. The reference is
the table row (agreement with FNDDS, not truth). 95 % CIs: name-level bootstrap, 2000 resamples (not scene-clustered). Prompt v2 was written after seeing
the seed-0 sample, so the **seed-1 sample of names disjoint from seed 0** is the uncontaminated one. Median absolute percentage error (APE) of kcal/100 g:
| run | accepted LLM breakdowns: n, median APE [CI], within 20 % | whole chain (rejected -> generic): n, median APE [CI] | generic median alone, same names |
|---|---|---|---|
| v2 8B, seed 1 (clean) | 218, 0.302 [0.235, 0.340], 39 % | 298, 0.374 [0.327, 0.453] | 298, 0.553 [0.521, 0.609] |
| v2 32B, seed 1 (clean) | 204, 0.272 [0.215, 0.339], 42 % | 298, 0.397 [0.318, 0.460] | 298, 0.553 [0.521, 0.609] |
| v2 8B, seed 0 | 219, 0.259 [0.216, 0.324], 40 % | 299, 0.373 [0.308, 0.455] | 299, 0.611 [0.577, 0.653] |
| v2 32B, seed 0 | 214, 0.235 [0.175, 0.298], 46 % | 299, 0.378 [0.297, 0.460] | 299, 0.611 [0.577, 0.653] |
| v1 8B, seed 0 | 130, 0.263 [0.195, 0.372], 42 % | 299, 0.521 [0.459, 0.591] | 299, 0.611 [0.577, 0.653] |
| v1 32B, seed 0 | 130, 0.207 [0.145, 0.259], 48 % | 299, 0.491 [0.446, 0.560] | 299, 0.611 [0.577, 0.653] |
Reading: the LLM breakdown halves the error of the generic median (0.55-0.61 -> 0.27-0.30) where it is accepted; 8B and 32B are not distinguishable (CIs overlap
everywhere); v2 raises acceptance from 44 % (v1) to 68-73 % and cuts the whole-chain error 0.49-0.52 -> 0.37-0.40. For scale, a direct table match against
Nutrition5k's own kcal/100 g has median APE 0.104 [0.071, 0.135] (n=256) versus 0.357 [0.267, 0.446] for the 8B chain and 0.413 [0.312, 0.471] for 32B.
Caveats: about 25 % of the rejections in v2 runs are test artifacts (an ingredient matches the hidden row itself; `self_hit`); names with table rows are
commoner foods than orzo or tzatziki; single-ingredient (synonym) and composite answers have similar error (medians 0.21-0.29 vs 0.26-0.30).
Offline replay of the 8B v2 cache on the seed-1 sample (local, no LLM) reproduces the cluster run for 298 of 300 names (the two that differ, carrot cake and mousse,
changed with the review fixes below).

## Known limits
- Ingredient matching can land on a wrong row that shares only the head word: v2-8B "cooked cactus pad" -> "Pad Thai, NFS" (154 kcal/100 g; nopales are ~22), "all-purpose flour" ->
  "Tortilla, flour", "cooked cornmeal" -> "Cornmeal beverage", "grilled mahi mahi fillet" (32B) -> "Chicken fillet, breaded", "cooked crab meat" -> "Meat, NFS". The head-noun
  check removes state-word matches (cooked farro -> "Cereal, cooked, NFS") but not these. A stricter coverage rule is untested.
- Dry vs cooked: the prompt asks for cooked weights and the matched rows seen in the logs are cooked/as-eaten values; some ("Chickpeas, NFS" 211 kcal/100 g, "Fish, NFS" 238) look high
  for plain cooked food. Not audited row by row.
- The generic median (143 kcal/100 g) is what an unresolved name gets when the LLM is unavailable or rejected; median APE 0.55-0.61 on the test names. It is flagged
  (`kind: generic`, warning, `totals_approximate`) but the item has a number, the run status stays `ok`.
- The hidden-row proxy does not measure real unknown foods (no ground truth for orzo, farro, tzatziki, ...). No end-to-end calorie error on scans was measured.
- Without an endpoint and without a cached answer there is no LLM step. `data/density/kcal_fallback_cache.json` (the optional shipped seed, `SHIPPED_CACHE`) does not exist in the
  repo; the answers behind the numbers above are in `$S/kcalfb/v*_*/cache.json` on Bouchet.
- After the first connection failure the endpoint is not retried in that process.

## Review fixes (this commit)
Fractions given as percentages (sum ~100) are accepted instead of rejected; the head-noun check ignores a trailing state word ("pasta, cooked");
`nutrition_summary` derives the kind for stored results without provenance (it called every priced item of a pre-fallback result.json "none", i.e. totals incomplete);
docstring no longer claims a shipped cache / results README that do not exist. Live pipeline fingerprint unchanged: `ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb`.

## End-to-end check actually run
`main.recompute` on a stored plated result (`s008000`, pre-fallback schema) with `rename_fusion` off and the real FNDDS table, offline, using the cached real Qwen3-VL-8B v2 answers:
renaming the item to orzo gives 335 kcal (212 g x 158 kcal/100 g, `llm_ingredients`, ingredient "cooked pasta"), farro 260 kcal (133.6 kcal/100 g, rice + barley), thyme 116 kcal
(generic, flagged) versus kcal None and status `failed` with `--no-kcal-fallback`. A full `main.run` on a scan was not repeated.

## Rerun
```
# unit tests (local, no torch):  cd pipeline && /tmp/foodseg-venv/bin/python -m pytest tests/test_kcal_fallback.py tests/test_main_path.py
# cluster: data/fndds + data/nutrition_local.csv must be next to the code (they are not in git)
python tools/kcalfb_names.py collect --out names.json
python tools/kcalfb_names.py coverage --names names.json --data DATA --out cov.json
# with a vLLM server (OPENAI_BASE_URL, NAMING_MODEL) and KCAL_FALLBACK_CACHE=out/cache.json:
python tools/kcalfb_measure.py fill --names names.json --data DATA --out fill.json
python tools/kcalfb_measure.py accuracy --names names.json --data DATA --out acc.json --n 300 --seed 1 --holdout-of 0
```
Slurm template: `$P/kcalfb/llm.sbatch` (env MODEL, TAG, CODE). Results: `$S/kcalfb/{cov_*.json,v1_q8b,v1_q32b,v2_q8b,v2_q32b}`.
Switch off: `--no-kcal-fallback` or `SETTINGS["kcal_fallback"] = False`.
