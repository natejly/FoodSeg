# NAMER2 identity checks: set dev (docs/NAMER2.md 0.7)

Overall: **FAIL**.  Made by `pipeline/eval/namer2_price.py identity` (Python 3.10.12) from the collector tables and the published scorer output of the set; FROZEN1 (T2), L1b, kcal fallback in cache-only mode.

| check | what | result | counts |
|---|---|---|---|
| (a) | exact and price of re-matched pred_name = rows_items.csv | **PASS** | 66 scored rows (66 found), 0 mismatches, 0 only in the collector table, 0 only in the published file |
| (b) | full-plate value = published tot_k_ape (1e-9); median and 95 % interval = summary.json | **PASS** | 21 kcal-population plates (21 published), 0 over tolerance, max |diff| 2.220446049250313e-14; max |diff| of median and interval to summary.json 1.07e-14; FIT value of the 21 plates without a HOLD row differs from the published value on 0 |
| (c) | price_row(row, own pred_name) = pred_kcal | **FAIL** | 68 rows with a pred_kcal (scored 66, fragment 0, extra 2): 65 from a table row, 3 from the cached fallback (1 of them equal to the last digit); 2 failing (2 of them by one unit in the last place); 2 rows without a pred_kcal (0 of them priced by the re-price) |
| (d) | O2 against ORN_T2 (report) | REPORT | 59 comparable of 66 found FROZEN1 rows (66 have a found ORN_T2 row, 7 of those with a different volume); 59 agree to 1e-6, 0 disagree, 0 need the fallback |

## (a)

0 of 66 rows differ.


## (b)

Plates 21; B = 10000; plates with FIT rows 21, with HOLD rows 0.

* median [95 % interval] from the collector rows through the scorer's functions: 21.797053 [5.700853, 31.533573]
* the same from the published tot_k_ape: 21.797053 [5.700853, 31.533573]
* summary.json absolute.FROZEN1.per_plate_kcal_ape: 21.797053 [5.700853, 31.533573]


## (c)

2 failing rows of 68.  Rows priced from a table row: relative difference < 1e-9; rows priced from the cached fallback: equal.

* s902016 gid 1 scored: `potstickers` pred_kcal 42.222557464239536 re-priced 42.22255746423953 (relative difference 1.6828510124283578e-16, ulp only True; stored provenance llm_ingredients, re-price llm_ingredients, kind pieces -> pieces, carve True)
* s902016 gid 2 scored: `potstickers` pred_kcal 50.62211448144298 re-priced 50.62211448144297 (relative difference 1.403621209897446e-16, ulp only True; stored provenance llm_ingredients, re-price llm_ingredients, kind pieces -> pieces, carve True)

2 of the 2 failing rows differ from the stored value by one unit in the last place and are priced from the cached fallback.  The mass-weighted mean of the ingredient table values in `foodscan.kcal_fallback` is computed with the builtin `sum()`, which sums floats with compensation from Python 3.12 on; the collector ran in the cluster's Python 3.12, this check ran in Python 3.10.12.  Status if such rows are tolerated: **PASS** (the stop rule as written, equality, is not met).

## (d) O2 = price_row(row, true_name) against ORN_T2 (rows with an equal pred_volume_ml)

* FROZEN1 found rows 66; with a found ORN_T2 row 66; different volume (masks differ) 7; ORN_T2 row without kcal 0; true name needs the fallback 0
* comparable 59; agree to 1e-6 relative 59 (1.0000); disagree 0
* of the disagreeing rows: ORN_T2's own name is not the true name 0, equal to the true name 0; rows where the kind changes between FROZEN1's name and the true name: agree 7, disagree 0
* of the disagreeing rows, priced under the name ORN_T2 itself gave the item they reproduce its kcal: 0 of 0


## Carve / plane rule

* rows with a predicted item 70, of them without a mass (envelope volume <= 0) 2; decided carve 38, plane 30; plane rows whose mass volume equals their envelope 30
* against the carve flag of the published rows_scenes.csv: the published file has no carve_used column (older scorer file): not available


## Names without a table row and without a cached answer (need the cluster fallback job)

none

## Settings and inputs

* matching L1b; fallback auto, cache only; NAMING_MODEL `Qwen/Qwen3-VL-8B-Instruct`; cache `/home/nate/data/foodseg_main/namer2/caches/kcal_cache_all.json` (29 entries, sha256 2ed3ec1476457ab5); shipped seed cache present False; OPENAI_BASE_URL set False
* kcal_inputs: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/dev/kcal_inputs.csv` (sha256 65308ce200c5eaea)
* kcal_scenes: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/dev/kcal_scenes.csv` (sha256 bd1447350dc31154)
* rows_items: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/dev/rows_items.csv` (sha256 1f4c6d92cd6b2992)
* rows_scenes: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/dev/rows_scenes.csv` (sha256 a230404a0bd9bc32)
* summary: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/dev/summary.json` (sha256 4a410cf428204e1c)
