# Real-session tables (SAMPLE one-plate session built from data/demo_truth.json (handbook-density volumes, NOT displacement), results = results/realcheck/tables_runs.csv)

Valid food items (volume truth usable): 2 on 1 plates; pre-registered minimum for the primary claim: 20 items on 10 plates -> **BELOW THE MINIMUM: every number below is exploratory**.
Scans without a runner result: 0; runner errors: 0; items the pipeline did not find: 0.

## S0. Per scan and item (layout of docs/REAL_CHECK.md T2; learned correction OFF = FROZEN-1, ON shown for the aside)

| scan | plate | mode | item | status | truth mL | volume mL | err % | volume ON mL | err ON % | truth g | mass g | err % | mass ON g | err ON % | kcal err % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided1 | kiwi | ok | 90.5 | 98.8 | +9.2 | 66.9 | -26.1 | 95.0 | 98.8 | +4.0 | 66.9 | -29.6 | +4.0 |
| 20261017_212836_scan | P01 | guided1 | sweet potato | ok | 252.0 | 258.0 | +2.4 | 175.0 | -30.6 | 270.0 | 283.8 | +5.1 | 192.5 | -28.7 | +5.1 |
| 20261017_213105_scan | P01 | guided2 | kiwi | ok | 90.5 | 90.0 | -0.5 | 70.2 | -22.4 | 95.0 | 90.0 | -5.2 | 70.2 | -26.1 | -5.2 |
| 20261017_213105_scan | P01 | guided2 | sweet potato | ok | 252.0 | 248.7 | -1.3 | 199.5 | -20.8 | 270.0 | 273.6 | +1.3 | 219.5 | -18.7 | +1.3 |

## P1. PRIMARY: signed volume error of FROZEN-1 against the displacement volume (guided scans)

Mean signed error over 2 items on 1 plates (item-level = mean of the item's valid guided scans), plate-clustered 95 % CI (cluster-robust t, the decision interval): **+2.4 [CI withheld: 1 plate] %**; plate bootstrap CI (repo standard, under-covers with few plates): +2.4 [CI withheld: 1 plate] %.  Displacement procedure check (calibration object): NOT RUN.  Claim 'within +-5 %': **NOT ESTIMABLE (fewer than 2 plates)**.  (Below the minimum number of valid items: this is not the pre-registered claim.)
Sensitivity: items the pipeline did not find counted as -100 %: +2.4 [CI withheld: 1 plate]; piles excluded: +2.4 [CI withheld: 1 plate].

### P1 by claim band (amendment A1: one interval, two bands, the same rule)

95 % decision interval (cluster-robust t): **+2.4 [CI withheld: 1 plate] %**; procedure check: NOT RUN.  Below the minimum number of valid items: neither is the pre-registered claim, no verdict stands.

| role | claim | verdict |
|---|---|---|
| PRIMARY | mean signed volume bias within +-5 % | NOT ESTIMABLE (fewer than 2 plates) |
| SECONDARY | mean signed volume bias within +-3 % | NOT ESTIMABLE (fewer than 2 plates) |

## P2. PRIMARY: absolute volume error

Scan level (guided, n = 4): median 1.8 [CI withheld: 1 plate] %, mean 3.3 [CI withheld: 1 plate] %; item level median 2.4 [CI withheld: 1 plate] %; share within 3 / 5 / 10 %: 75 % / 75 % / 100 %.

### Strata by shape class (descriptive, no CI)

| shape | items | mean signed % | mean abs % |
|---|---|---|---|
| round | 2 | +2.4 | 2.4 |

## S1. Guided vs free (paired, same items)

no item has both a valid guided and a valid free scan.

## S2. Mass and kcal against the weighed mass (guided, learned correction OFF)

Mass: n = 2 items, mean signed +1.3 [CI withheld: 1 plate] %, median |err| 1.9 [CI withheld: 1 plate] %.  kcal: n = 2, mean signed +1.3 [CI withheld: 1 plate] %, median |err| 1.9 [CI withheld: 1 plate] %.  mass error is against the weighed mass (mean of before and after); kcal error against weighed mass x kcal_per_100g of the sheet.

## S3. Naming accuracy

NOT AVAILABLE: the runner was given the true item names (oracle names); naming accuracy needs an end-to-end run without them

## S4. Repeatability between the guided scans

2 items with at least 2 valid guided scans; median CV 4.6 [CI withheld: 1 plate] %, mean CV 4.6 [CI withheld: 1 plate] %, largest range / mean 9.3 %.  Reference: frame-subset CV about 1 % and between-scan SD about 5 %: results/realcheck/sizing.json (2 scans, 4 items).

## S5. ASIDE (not part of FROZEN-1): learned correction ON vs OFF

2 items: mean absolute error ON minus OFF +21.6 [CI withheld: 1 plate] points; mean signed error ON -25.0 [CI withheld: 1 plate] %.

## Controls and calibration

Empty-plate controls: 0 valid scans (0 without a runner result), 0 with a false item (0 false items, volumes [] mL).  Calibration object: 0 valid scans, signed error [] %; displacement vs geometry [] %.


## Check against docs/REAL_CHECK.md table T2

4 of 4 scan-item rows compared (volume and mass, learned correction OFF and ON): **MATCH**.
