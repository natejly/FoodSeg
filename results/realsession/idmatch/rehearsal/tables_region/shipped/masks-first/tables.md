# Real-session tables (rehearsal sample session (two real scans), shipped pipeline, masks-first order, REGION IDENTITY (A5))

Valid food items (volume truth usable): 2 on 1 plates; pre-registered minimum for the primary claim: 20 items on 10 plates -> **BELOW THE MINIMUM: every number below is exploratory**.
Scans without a runner result: 0; runner errors: 0; items the pipeline did not find: 0.

## S0. Per scan and item (layout of docs/REAL_CHECK.md T2; learned correction OFF = FROZEN-1, ON shown for the aside)

| scan | plate | mode | item | status | truth mL | volume mL | err % | volume ON mL | err ON % | truth g | mass g | err % | mass ON g | err ON % | kcal err % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261017_212836_scan | P01 | guided1 | kiwi | ok | 90.5 | 100.6 | +11.2 | n/a | n/a | 95.0 | 100.6 | +5.9 | n/a | n/a | +5.9 |
| 20261017_212836_scan | P01 | guided1 | sweet potato | ok | 252.0 | 259.5 | +3.0 | n/a | n/a | 270.0 | 285.4 | +5.7 | n/a | n/a | +5.7 |
| 20261017_213105_scan | P01 | free1 | kiwi | ok | 90.5 | 90.3 | -0.3 | n/a | n/a | 95.0 | 90.3 | -5.0 | n/a | n/a | -5.0 |
| 20261017_213105_scan | P01 | free1 | sweet potato | ok | 252.0 | 249.2 | -1.1 | n/a | n/a | 270.0 | 274.1 | +1.5 | n/a | n/a | +1.5 |

## P1. PRIMARY: signed volume error of FROZEN-1 against the displacement volume (guided scans)

Mean signed error over 2 items on 1 plates (item-level = mean of the item's valid guided scans), plate-clustered 95 % CI (cluster-robust t, the decision interval): **+7.1 [CI withheld: 1 plate] %**; plate bootstrap CI (repo standard, under-covers with few plates): +7.1 [CI withheld: 1 plate] %.  Displacement procedure check (calibration object): NOT RUN.  Claim 'within +-5 %': **NOT ESTIMABLE (fewer than 2 plates)**.  (Below the minimum number of valid items: this is not the pre-registered claim.)
Sensitivity: items the pipeline did not find counted as -100 %: +7.1 [CI withheld: 1 plate]; piles excluded: +7.1 [CI withheld: 1 plate].

### P1 by claim band (amendment A1: one interval, two bands, the same rule)

95 % decision interval (cluster-robust t): **+7.1 [CI withheld: 1 plate] %**; procedure check: NOT RUN.  Below the minimum number of valid items: neither is the pre-registered claim, no verdict stands.

| role | claim | verdict |
|---|---|---|
| PRIMARY | mean signed volume bias within +-5 % | NOT ESTIMABLE (fewer than 2 plates) |
| SECONDARY | mean signed volume bias within +-3 % | NOT ESTIMABLE (fewer than 2 plates) |

## P2. PRIMARY: absolute volume error

Scan level (guided, n = 2): median 7.1 [CI withheld: 1 plate] %, mean 7.1 [CI withheld: 1 plate] %; item level median 7.1 [CI withheld: 1 plate] %; share within 3 / 5 / 10 %: 50 % / 50 % / 50 %.

### Strata by shape class (descriptive, no CI)

| shape | items | mean signed % | mean abs % |
|---|---|---|---|
| round | 2 | +7.1 | 7.1 |

## S1. Guided vs free (paired, same items)

2 items on 1 plates.  Mean absolute error free minus guided (positive = free is worse): -6.4 [CI withheld: 1 plate] points; signed free minus guided: -7.8 [CI withheld: 1 plate] points.  Guided mean |err| 7.1 %, free 0.7 %.  free = steep orbit only, guide hidden; guided = steep orbit + low ring with the guide: the contrast is the whole capture package.

## S2. Mass and kcal against the weighed mass (guided, learned correction OFF)

Mass: n = 2 items, mean signed +5.8 [CI withheld: 1 plate] %, median |err| 5.8 [CI withheld: 1 plate] %.  kcal: n = 2, mean signed +5.8 [CI withheld: 1 plate] %, median |err| 5.8 [CI withheld: 1 plate] %.  mass error is against the weighed mass (mean of before and after); kcal error against weighed mass x kcal_per_100g of the sheet.

## S3. Naming accuracy

2 items, exact normalised name or alias: 100 %.

## S4. Repeatability between the guided scans

0 items with at least 2 valid guided scans; median CV n/a %, mean CV n/a %, largest range / mean n/a %.  Reference: frame-subset CV about 1 % and between-scan SD about 5 %: results/realcheck/sizing.json (2 scans, 4 items).

## S5. ASIDE: learned correction ON vs OFF

the runner did not report the ON value

## Controls and calibration

Empty-plate controls: 0 valid scans (0 without a runner result), 0 with a false item (0 false items, volumes [] mL).  Calibration object: 0 valid scans, signed error [] %; displacement vs geometry [] %.

