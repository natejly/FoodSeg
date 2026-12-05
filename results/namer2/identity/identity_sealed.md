# NAMER2 identity checks: set sealed (docs/NAMER2.md 0.7)

Overall: **PASS**.  Made by `pipeline/eval/namer2_price.py identity` (Python 3.10.12) from the collector tables and the published scorer output of the set; FROZEN1 (T2), L1b, kcal fallback in cache-only mode.

| check | what | result | counts |
|---|---|---|---|
| (a) | exact and price of re-matched pred_name = rows_items.csv | **PASS** | 1209 scored rows (1207 found), 0 mismatches, 0 only in the collector table, 0 only in the published file |
| (b) | full-plate value = published tot_k_ape (1e-9); median and 95 % interval = summary.json | **PASS** | 98 kcal-population plates (98 published), 0 over tolerance, max |diff| 4.263256414560601e-14; max |diff| of median and interval to summary.json 2.49e-14; FIT value of the 27 plates without a HOLD row differs from the published value on 0 |
| (c) | price_row(row, own pred_name) = pred_kcal | **PASS** | 1309 rows with a pred_kcal (scored 1207, fragment 0, extra 102): 1273 from a table row, 36 from the cached fallback (27 of them equal to the last digit, 9 differ in the last digit and pass at relative 1e-12: amendment A1); 0 failing; 11 rows without a pred_kcal (0 of them priced by the re-price) |
| (d) | O2 against ORN_T2 (report) | REPORT | 1053 comparable of 1207 found FROZEN1 rows (1207 have a found ORN_T2 row, 154 of those with a different volume); 997 agree to 1e-6, 56 disagree, 0 need the fallback |

## (a)

0 of 1209 rows differ.


## (b)

Plates 98; B = 10000; plates with FIT rows 91, with HOLD rows 71.

* median [95 % interval] from the collector rows through the scorer's functions: 23.349851 [20.723260, 28.630398]
* the same from the published tot_k_ape: 23.349851 [20.723260, 28.630398]
* summary.json absolute.FROZEN1.per_plate_kcal_ape: 23.349851 [20.723260, 28.630398]


## (c)

0 failing rows of 1309.  Rows priced from a table row: relative difference < 1e-9; rows priced from the cached fallback: relative difference < 1e-12 (amendment A1 of docs/NAMER2.md; the rule as first written was equality).


9 rows priced from the cached fallback differ from the stored value in the last digit and pass under amendment A1 (relative difference below 1e-12):

* s990031 gid 3 scored: `potstickers` pred_kcal 36.80682505100088 re-priced 36.80682505100087 (relative difference 1.93e-16)
* s990439 gid 2 scored: `potstickers` pred_kcal 43.43748222167677 re-priced 43.43748222167676 (relative difference 1.64e-16)
* s990439 gid 3 scored: `potstickers` pred_kcal 33.82366299113834 re-priced 33.823662991138335 (relative difference 2.1e-16)
* s990444 gid 1 scored: `potstickers` pred_kcal 30.102513832748844 re-priced 30.10251383274884 (relative difference 1.18e-16)
* s990456 gid 3 scored: `potstickers` pred_kcal 38.8502222867581 re-priced 38.85022228675809 (relative difference 1.83e-16)
* s990499 gid 3 scored: `potstickers` pred_kcal 58.67779451102781 re-priced 58.677794511027805 (relative difference 1.21e-16)
* s991408 gid 3 scored: `potstickers` pred_kcal 42.147882863620914 re-priced 42.14788286362091 (relative difference 1.69e-16)
* s991435 gid 4 scored: `potstickers` pred_kcal 29.31346353126177 re-priced 29.313463531261768 (relative difference 1.21e-16)
* s991467 gid 2 scored: `potstickers` pred_kcal 31.806185474010952 re-priced 31.80618547401095 (relative difference 1.12e-16)

The mass-weighted mean of the ingredient table values in `foodscan.kcal_fallback` is computed with the builtin `sum()`, which sums floats with compensation from Python 3.12 on; the collector ran in the cluster's Python 3.12, this check ran in Python 3.10.12.  Status under the rule as first written (equality): **FAIL**.

## (d) O2 = price_row(row, true_name) against ORN_T2 (rows with an equal pred_volume_ml)

* FROZEN1 found rows 1207; with a found ORN_T2 row 1207; different volume (masks differ) 154; ORN_T2 row without kcal 0; true name needs the fallback 0
* comparable 1053; agree to 1e-6 relative 997 (0.9468); disagree 56
* of the disagreeing rows: ORN_T2's own name is not the true name 56, equal to the true name 0; rows where the kind changes between FROZEN1's name and the true name: agree 357, disagree 23
* of the disagreeing rows, priced under the name ORN_T2 itself gave the item they reproduce its kcal: 56 of 56

* s990016 gid 2: true `cabbage`, FROZEN1 `pie slice`, ORN_T2 `peanut butter and jelly sandwiches`; ORN_T2 kcal 98.5251, O2 8.373311424659686, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990016 gid 3: true `peanut butter and jelly sandwiches`, FROZEN1 `bread slice`, ORN_T2 `cabbage`; ORN_T2 kcal 17.8977, O2 210.59493328583264, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990023 gid 6: true `fried mushrooms`, FROZEN1 `fritter`, ORN_T2 `asparagus`; ORN_T2 kcal 1.61028, O2 10.020342983814665, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990071 gid 2: true `chicken nugget`, FROZEN1 `guacamole`, ORN_T2 `gyoza`; ORN_T2 kcal 35.3928, O2 51.49380300110816, reproduced under the ORN name True; kinds F1 puree / ORN pieces / O2 solid; carve False
* s990071 gid 3: true `gyoza`, FROZEN1 `dumpling`, ORN_T2 `chicken nugget`; ORN_T2 kcal 59.1523, O2 40.656583558563085, reproduced under the ORN name True; kinds F1 pieces / ORN solid / O2 pieces; carve False
* s990206 gid 5: true `fried mushrooms`, FROZEN1 `bean(seed)`, ORN_T2 `gyoza`; ORN_T2 kcal 35.9665, O2 15.14632267831739, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve True
* s990206 gid 6: true `gyoza`, FROZEN1 `crisp`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 16.6365, O2 39.50505287614414, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve True
* s990400 gid 1: true `gyoza`, FROZEN1 `potstickers`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 27.3209, O2 64.87629528922844, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990400 gid 2: true `fried mushrooms`, FROZEN1 `fritter`, ORN_T2 `gyoza`; ORN_T2 kcal 34.3223, O2 14.453920330848112, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990403 gid 2: true `bell pepper`, FROZEN1 `pistachio`, ORN_T2 `edamame`; ORN_T2 kcal 26.4381, O2 3.8718458017127673, reproduced under the ORN name True; kinds F1 pile / ORN pile / O2 pieces; carve True
* s990403 gid 4: true `edamame`, FROZEN1 `dill pickle`, ORN_T2 `bell pepper`; ORN_T2 kcal 0.690408, O2 4.714300077598768, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pile; carve True
* s990408 gid 3: true `gyoza`, FROZEN1 `dumpling`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 14.0954, O2 33.47098572315237, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990408 gid 4: true `fried mushrooms`, FROZEN1 `fritter`, ORN_T2 `gyoza`; ORN_T2 kcal 20.1024, O2 8.465564530259362, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990410 gid 1: true `gyoza`, FROZEN1 `dumpling`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 14.5618, O2 34.578520713690956, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve False
* s990410 gid 3: true `fried mushrooms`, FROZEN1 `animal fat or drippings`, ORN_T2 `gyoza`; ORN_T2 kcal 28.7864, O2 12.122613676964505, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve False
* s990412 gid 1: true `chicken wings`, FROZEN1 `chicken nugget`, ORN_T2 `chicken nugget`; ORN_T2 kcal 167.754, O2 160.6502327715198, reproduced under the ORN name True; kinds F1 solid / ORN solid / O2 solid; carve True
* s990412 gid 2: true `chicken nugget`, FROZEN1 `fritter`, ORN_T2 `chicken wings`; ORN_T2 kcal 58.7677, O2 61.366322066941706, reproduced under the ORN name True; kinds F1 pieces / ORN solid / O2 solid; carve True
* s990426 gid 4: true `gyoza`, FROZEN1 `shrimp`, ORN_T2 `edamame`; ORN_T2 kcal 30.7483, O2 50.69703461736434, reproduced under the ORN name True; kinds F1 pieces / ORN pile / O2 pieces; carve True
* s990426 gid 7: true `edamame`, FROZEN1 `cucumber`, ORN_T2 `gyoza`; ORN_T2 kcal 12.3805, O2 7.508928521278789, reproduced under the ORN name True; kinds F1 single / ORN pieces / O2 pile; carve True
* s990428 gid 1: true `green bean`, FROZEN1 `snow peas`, ORN_T2 `cucumber`; ORN_T2 kcal 1.03005, O2 1.4387037603768413, reproduced under the ORN name True; kinds F1 pieces / ORN single / O2 pieces; carve False
* s990439 gid 1: true `gyoza`, FROZEN1 `crisp`, ORN_T2 `shrimp`; ORN_T2 kcal 15.102, O2 29.834603218232072, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve True
* s990439 gid 5: true `shrimp`, FROZEN1 `gyoza`, ORN_T2 `gyoza`; ORN_T2 kcal 29.3469, O2 14.855124658056717, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s990442 gid 3: true `cereal bars`, FROZEN1 `cookie bar`, ORN_T2 `sushi`; ORN_T2 kcal 51.6771, O2 140.64273955322244, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pile; carve False
* s990442 gid 4: true `sushi`, FROZEN1 `tempura`, ORN_T2 `cereal bars`; ORN_T2 kcal 62.6329, O2 23.013533644635665, reproduced under the ORN name True; kinds F1 pieces / ORN pile / O2 pieces; carve False
* s990458 gid 1: true `gyoza`, FROZEN1 `dumpling`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 26.3858, O2 62.65581244575603, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve False
* s990458 gid 4: true `fried mushrooms`, FROZEN1 `pakora`, ORN_T2 `gyoza`; ORN_T2 kcal 24.6148, O2 10.365863952001055, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve False
* s990470 gid 3: true `fried mushrooms`, FROZEN1 `pakora`, ORN_T2 `gyoza`; ORN_T2 kcal 19.4576, O2 8.194035059618516, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve False
* s990470 gid 5: true `gyoza`, FROZEN1 `dumplings`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 18.238, O2 43.30811718452263, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve False
* s990476 gid 1: true `chicken tender`, FROZEN1 `chicken tenders`, ORN_T2 `chicken nugget`; ORN_T2 kcal 116.696, O2 103.01139879359394, reproduced under the ORN name True; kinds F1 solid / ORN solid / O2 solid; carve True
* s990476 gid 2: true `chicken nugget`, FROZEN1 `chicken nuggets`, ORN_T2 `chicken tender`; ORN_T2 kcal 51.7062, O2 58.57492171218506, reproduced under the ORN name True; kinds F1 solid / ORN solid / O2 solid; carve True
* s990488 gid 1: true `fried mushrooms`, FROZEN1 `gyoza`, ORN_T2 `gyoza`; ORN_T2 kcal 37.1291, O2 15.6359255646083, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve False
* s990488 gid 2: true `gyoza`, FROZEN1 `fritter`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 24.658, O2 58.55291878104002, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve False
* s990504 gid 2: true `chicken tender`, FROZEN1 `fried cauliflower`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 27.3143, O2 83.30165215912938, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 solid; carve True
* s990504 gid 3: true `fried mushrooms`, FROZEN1 `sweet potato baked`, ORN_T2 `chicken tender`; ORN_T2 kcal 24.2946, O2 7.96611634721883, reproduced under the ORN name True; kinds F1 pieces / ORN solid / O2 pieces; carve True
* s991007 gid 1: true `chicken nugget`, FROZEN1 `chicken nugget`, ORN_T2 `chicken tender`; ORN_T2 kcal 59.8915, O2 67.84754939860774, reproduced under the ORN name True; kinds F1 solid / ORN solid / O2 solid; carve True
* s991007 gid 2: true `chicken tender`, FROZEN1 `vegetable tempura`, ORN_T2 `chicken nugget`; ORN_T2 kcal 120.508, O2 106.37646199735231, reproduced under the ORN name True; kinds F1 pieces / ORN solid / O2 solid; carve True
* s991056 gid 1: true `fried mushrooms`, FROZEN1 `gyoza`, ORN_T2 `gyoza`; ORN_T2 kcal 22.6239, O2 9.527454907914146, reproduced under the ORN name True; kinds F1 pieces / ORN pieces / O2 pieces; carve True
* s991056 gid 2: true `gyoza`, FROZEN1 `livers`, ORN_T2 `fried mushrooms`; ORN_T2 kcal 17.5128, O2 41.58600881924246, reproduced under the ORN name True; kinds F1 pile / ORN pieces / O2 pieces; carve True
* s991401 gid 1: true `gyoza`, FROZEN1 `dumpling`, ORN_T2 `cereal bars`; ORN_T2 kcal 62.528, O2 40.14575757380856, reproduced under the ORN name True; kinds F1 pieces / ORN pile / O2 pieces; carve True
* s991401 gid 3: true `cereal bars`, FROZEN1 `granola bar`, ORN_T2 `gyoza`; ORN_T2 kcal 43.524, O2 67.78963766054324, reproduced under the ORN name True; kinds F1 solid / ORN pieces / O2 pile; carve True

## Carve / plane rule

* rows with a predicted item 1320, of them without a mass (envelope volume <= 0) 11; decided carve 994, plane 315; plane rows whose mass volume equals their envelope 315
* against the carve flag of the published rows_scenes.csv: 1309 of 1309 rows agree (1.0000); carve decided in a scene without carving 0, plane decided in a carved scene 0


## Names without a table row and without a cached answer (need the cluster fallback job)

none

## Settings and inputs

* matching L1b; fallback auto, cache only; NAMING_MODEL `Qwen/Qwen3-VL-8B-Instruct`; cache `/home/nate/data/foodseg_main/namer2/caches/kcal_cache_all.json` (29 entries, sha256 2ed3ec1476457ab5); shipped seed cache present False; OPENAI_BASE_URL set False
* kcal_inputs: `/home/nate/data/foodseg_main/namer2/collect/sealed/kcal_inputs.csv` (sha256 11603263b7133672)
* kcal_scenes: `/home/nate/data/foodseg_main/namer2/collect/sealed/kcal_scenes.csv` (sha256 ca71516c3dbdfd79)
* rows_items: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/confirm/main/rows_items.csv` (sha256 7b1d207840b53166)
* rows_scenes: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/confirm/main/rows_scenes.csv` (sha256 2280a5071d893f68)
* summary: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/confirm/main/summary.json` (sha256 5ac46ba3dcf92504)
