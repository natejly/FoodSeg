# NAMER2: HOLD tables (families not used for fitting)

Made by `pipeline/eval/namer2_score.py hold` from the arms' output files and the collector tables of the sets (docs/NAMER2.md 0.2, 0.6, 0.8). Scored once, after selection.json was committed unchanged; N0, the oracles and the selected arm. These rows were never used for a choice.

Intervals: 95 % percentile bootstrap, B = 10000, numpy default_rng(20261205), cluster = a plate (set, scene), the same draws for every arm with the same plate set, so every difference is paired. Plates: the kcal-population plates with HOLD rows (families not used for fitting); a plate is covered by an arm when all its scored rows have an answer, and each arm is compared with N0 on the plates it covers. A plate value is the scorer's per-plate calorie APE (percent) of the rows in play; the HOLD rows are dropped from both totals in the FIT value and are the only rows in the HOLD value.

| set | plates with rows | kcal-population plates | scored items | identity checks (a, b, c) | kcal_inputs.csv (sha256, 16 hex) |
|---|---|---|---|---|---|
| S-HOLD | 243 | 71 | 514 | PASS, PASS, PASS (c under amendment A1: PASS) | 11603263b7133672 |

Selection (committed selection.json): n0_stays; arm scored here: none (N0 stays) (N0 stays: only N0 and the oracles are scored).
The judged level needs verdicts for the HOLD pairs: `judge_pairs_hold.tsv` from `prepare` after selection.json exists.

How a row takes an arm's name (docs/NAMER2.md 0.2): no answer for its instance (no record, none, bad, error) -> N0's name; the arm's name equals A5's choice at the exact level -> N0's name; the arm's name equals N0's at the exact level -> N0's name (never re-priced); otherwise the arm's name, priced by the pipeline's own code on the row's own volume. O1 / O1p choose from the pooled top-10 with the truth known (exact / price level, same row rule); O2 prices every row under its true name.

| arm | what it is |
|---|---|
| N0 | FROZEN-1 as shipped (no change) |
| O1 | oracle: perfect chooser over the top-10, exact level (never selectable) |
| O1p | oracle: perfect chooser over the top-10, price level (never selectable) |
| O2 | oracle: every row priced under its true name (never selectable) |

## A. Per-plate calorie APE (percent), median with its interval

| arm | S-HOLD |
|---|---|
| N0 | 33.6 [23.6, 43.3] (n 71) |
| O1 | 23.6 [18.3, 35.7] (n 71) |
| O1p | 22.2 [16.5, 33.6] (n 71) |
| O2 | 21.2 [14.5, 24.5] (n 71) |

## B. Paired difference to N0 (percentage points of per-plate APE; arm minus N0, medians over the same plates; negative is better)

| arm | S-HOLD: diff [interval] (n) |
|---|---|
| O1 | -10.0 [-17.2, +0.0] (n 71) |
| O1p | -11.5 [-19.7, -1.2] (n 71) |
| O2 | -12.4 [-23.5, -4.2] (n 71) |

## B2. Secondary (docs/NAMER2.md 0.6): signed per-plate calorie error (percent of the true plate total, positive = the plate total is over-estimated), median with its interval

| arm | S-HOLD |
|---|---|
| N0 | +0.1 [-10.4, +16.3] (n 71) |
| O1 | -5.5 [-11.5, +6.4] (n 71) |
| O1p | -7.2 [-11.5, +3.7] (n 71) |
| O2 | -3.3 [-10.1, +8.3] (n 71) |

## B3. Secondary (docs/NAMER2.md 0.6): mean per-plate calorie APE (percent), with its interval

| arm | S-HOLD |
|---|---|
| N0 | 39.8 [32.8, 47.4] (n 71) |
| O1 | 32.6 [26.2, 39.9] (n 71) |
| O1p | 31.5 [25.1, 38.8] (n 71) |
| O2 | 24.8 [20.7, 29.1] (n 71) |

## B4. Paired differences to N0 of the two secondaries (arm minus N0 over the same plates, plates resampled together; percentage points)

Signed median:

| arm | S-HOLD |
|---|---|
| O1 | -5.6 [-21.7, +6.1] (n 71) |
| O1p | -7.3 [-24.4, +4.1] (n 71) |
| O2 | -3.4 [-20.4, +13.0] (n 71) |

Mean APE:

| arm | S-HOLD |
|---|---|
| O1 | -7.2 [-12.7, -2.2] (n 71) |
| O1p | -8.4 [-14.0, -3.2] (n 71) |
| O2 | -15.0 [-22.9, -8.0] (n 71) |

## C. Name levels on the scored items of the covered plates (percent of items; a missed item is wrong at every level)

exact and price: `cropname_core.match_level` of the row's name against the true name (the scorer's registered levels). both judges: exact OR (J1 ok AND J2 ok), `namer2_judge.levels` on the committed verdicts.

**Judge verdicts missing**: O1p: 2 pair(s); the judged level of those arms is n/a. Judge them first (`python3 -I pipeline/eval/namer2_judge.py judge --names <NM2>/scored/judge_pairs_hold.tsv --max-usd X`), then score again.

### S-HOLD

| arm | items | exact | price | both judges |
|---|---|---|---|---|
| N0 | 514 | 35.0 [31.0, 39.1] | 51.8 [47.5, 56.1] | 55.6 [51.2, 60.3] |
| O1 | 514 | 71.8 [67.5, 75.8] | 74.9 [70.8, 78.7] | 76.3 [72.2, 80.0] |
| O1p | 514 | 71.8 [67.5, 75.8] | 86.6 [83.3, 89.6] | n/a |
| O2 | 514 | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] |

## C2. Paired difference to N0 in name levels (percentage points; arm minus N0 over the same items, cluster = plate)

### S-HOLD

| arm | items | exact | price | both judges |
|---|---|---|---|---|
| O1 | 514 | +36.8 [+32.5, +41.1] | +23.2 [+19.4, +27.1] | +20.6 [+16.9, +24.5] |
| O1p | 514 | +36.8 [+32.5, +41.1] | +34.8 [+30.8, +38.9] | n/a |
| O2 | 514 | +64.8 [+60.7, +68.8] | +48.1 [+43.7, +52.4] | +44.2 [+39.5, +48.6] |

## D. Counts (rows with an instance to name; plates; the arms' own output files)

| arm | rows to name | rows covered | plates covered / with rows | kcal plates covered / all | ok | none | bad | error | agrees with A5 | changed vs N0 |
|---|---|---|---|---|---|---|---|---|---|---|
| O1 | 513 | 513 | 243 / 243 | 71 / 71 | 0 | 0 | 0 | 0 | 0 | 189 |
| O1p | 513 | 513 | 243 / 243 | 71 / 71 | 0 | 0 | 0 | 0 | 0 | 249 |
| O2 | 513 | 513 | 243 / 243 | 71 / 71 | 0 | 0 | 0 | 0 | 0 | 333 |

Changed rows by the level of the name (N0's name against the arm's name):

| arm | changed | price: wrong -> right | price: right -> wrong | exact: wrong -> right | exact: right -> wrong |
|---|---|---|---|---|---|
| O1 | 189 | 119 | 0 | 189 | 0 |
| O1p | 249 | 179 | 0 | 189 | 0 |
| O2 | 333 | 247 | 0 | 333 | 0 |

Tokens and spend, from the arms' output files of these sets (last record per instance; every record of the file, FIT and HOLD instances alike):

| arm | files | records | prompt tokens | completion tokens | USD |
|---|---|---|---|---|---|
