# NAMER2 identity checks: set val (docs/NAMER2.md 0.7)

Overall: **PASS**.  Made by `pipeline/eval/namer2_price.py identity` (Python 3.10.12) from the collector tables and the published scorer output of the set; FROZEN1 (T2), L1b, kcal fallback in cache-only mode.

| check | what | result | counts |
|---|---|---|---|
| (a) | exact and price of re-matched pred_name = rows_items.csv | **PASS** | 381 scored rows (381 found), 0 mismatches, 0 only in the collector table, 0 only in the published file |
| (b) | full-plate value = published tot_k_ape (1e-9); median and 95 % interval = summary.json | **PASS** | 55 kcal-population plates (55 published), 0 over tolerance, max |diff| 4.263256414560601e-14; max |diff| of median and interval to summary.json 0; FIT value of the 55 plates without a HOLD row differs from the published value on 0 |
| (c) | price_row(row, own pred_name) = pred_kcal | **PASS** | 388 rows with a pred_kcal (scored 381, fragment 0, extra 7): 388 from a table row, 0 from the cached fallback (0 of them equal to the last digit, 0 differ in the last digit and pass at relative 1e-12: amendment A1); 0 failing; 3 rows without a pred_kcal (0 of them priced by the re-price) |
| (d) | O2 against ORN_T2 (report) | REPORT | 376 comparable of 381 found FROZEN1 rows (381 have a found ORN_T2 row, 5 of those with a different volume); 368 agree to 1e-6, 8 disagree, 0 need the fallback |

## (a)

0 of 381 rows differ.


## (b)

Plates 55; B = 10000; plates with FIT rows 55, with HOLD rows 0.

* median [95 % interval] from the collector rows through the scorer's functions: 26.286537 [22.676506, 32.425011]
* the same from the published tot_k_ape: 26.286537 [22.676506, 32.425011]
* summary.json absolute.FROZEN1.per_plate_kcal_ape: 26.286537 [22.676506, 32.425011]


## (c)

0 failing rows of 388.  Rows priced from a table row: relative difference < 1e-9; rows priced from the cached fallback: relative difference < 1e-12 (amendment A1 of docs/NAMER2.md; the rule as first written was equality).


## (d) O2 = price_row(row, true_name) against ORN_T2 (rows with an equal pred_volume_ml)

* FROZEN1 found rows 381; with a found ORN_T2 row 381; different volume (masks differ) 5; ORN_T2 row without kcal 0; true name needs the fallback 0
* comparable 376; agree to 1e-6 relative 368 (0.9787); disagree 8
* of the disagreeing rows: ORN_T2's own name is not the true name 8, equal to the true name 0; rows where the kind changes between FROZEN1's name and the true name: agree 54, disagree 0
* of the disagreeing rows, priced under the name ORN_T2 itself gave the item they reproduce its kcal: 8 of 8

* s992202 gid 1: true `tomato slice`, FROZEN1 `tomato slice`, ORN_T2 `tomato`; ORN_T2 kcal 2.80726, O2 2.1363256197536966, reproduced under the ORN name True; kinds F1 pieces / ORN single / O2 pieces; carve True
* s992202 gid 2: true `tomato`, FROZEN1 `nectarine`, ORN_T2 `tomato slice`; ORN_T2 kcal 11.1033, O2 14.590374479600417, reproduced under the ORN name True; kinds F1 single / ORN pieces / O2 single; carve True
* s992228 gid 3: true `tomato`, FROZEN1 `mango`, ORN_T2 `tomato slice`; ORN_T2 kcal 9.50101, O2 9.753830710856205, reproduced under the ORN name True; kinds F1 single / ORN pieces / O2 single; carve False
* s992228 gid 5: true `tomato slice`, FROZEN1 `tomato slice`, ORN_T2 `tomato`; ORN_T2 kcal 3.52625, O2 3.43484944284694, reproduced under the ORN name True; kinds F1 pieces / ORN single / O2 pieces; carve False
* s993200 gid 1: true `tomato slice`, FROZEN1 `sliced tomato`, ORN_T2 `tomato`; ORN_T2 kcal 3.13375, O2 3.0525218356547827, reproduced under the ORN name True; kinds F1 pieces / ORN single / O2 pieces; carve False
* s993200 gid 3: true `tomato`, FROZEN1 `mango`, ORN_T2 `tomato slice`; ORN_T2 kcal 9.74444, O2 10.003733340902231, reproduced under the ORN name True; kinds F1 single / ORN pieces / O2 single; carve False
* s993212 gid 4: true `tomato`, FROZEN1 `orange`, ORN_T2 `tomato slice`; ORN_T2 kcal 9.81893, O2 12.902670520978324, reproduced under the ORN name True; kinds F1 single / ORN pieces / O2 single; carve True
* s993212 gid 5: true `tomato slice`, FROZEN1 `tomato slice`, ORN_T2 `tomato`; ORN_T2 kcal 2.80581, O2 2.135220852782742, reproduced under the ORN name True; kinds F1 pieces / ORN single / O2 pieces; carve True

## Carve / plane rule

* rows with a predicted item 391, of them without a mass (envelope volume <= 0) 3; decided carve 286, plane 102; plane rows whose mass volume equals their envelope 102
* against the carve flag of the published rows_scenes.csv: 388 of 388 rows agree (1.0000); carve decided in a scene without carving 0, plane decided in a carved scene 0


## Names without a table row and without a cached answer (need the cluster fallback job)

none

## Settings and inputs

* matching L1b; fallback auto, cache only; NAMING_MODEL `Qwen/Qwen3-VL-8B-Instruct`; cache `/home/nate/data/foodseg_main/namer2/caches/kcal_cache_all.json` (77 entries, sha256 a8d9e8c52e1ea438); shipped seed cache present False; OPENAI_BASE_URL set False
* CPython 3.10.12; `foodscan.kcal_fallback.sum` = the CPython 3.12 float sum of `eval.namer2_sum312` (amendment A4): True
* kcal_inputs: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/val/kcal_inputs.csv` (sha256 45292108b050a6ec)
* kcal_scenes: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/val/kcal_scenes.csv` (sha256 88b8bbf9eacb006c)
* rows_items: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/val/rows_items.csv` (sha256 3985a242d0e061d8)
* rows_scenes: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/val/rows_scenes.csv` (sha256 6a09cee28ee123bd)
* summary: `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/frozen/val/summary.json` (sha256 ea7fb47e69e11504)
