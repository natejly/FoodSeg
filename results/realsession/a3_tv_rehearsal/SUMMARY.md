# Real session: sample_session2

**REHEARSAL: not the registered session.** The sheets are the SAMPLE sheets (handbook-density volumes, not displacement; neither scan used the guide); the A2 / A3 gates were not applied; no verdict below is a result.

Sheets: 2 food items on 1 plates, 2 valid for volume; 2 scans (2 valid); sheet warnings 11, errors 0.
Amendment A3: **primary pipeline = FROZEN1** (frozen pipeline, P1 read on the **guided** scans), **primary order = masks-first**; the same pipeline in the other order is the registered sensitivity analysis (no claim), every other row is descriptive.

## P1 by pipeline and stage order (cluster-robust t decision interval, plates as clusters; amendment A1 bands)

| pipeline (arm on guided / free scans) | order | role | items | plates | mean signed volume error, % [95 % CI] | PRIMARY (+-5 %) | SECONDARY (+-3 %) | procedure check |
|---|---|---|---|---|---|---|---|---|
| frozen (FROZEN1 / SEG) | automatic | sensitivity (A3) | 2 | 1 | +8.2 [CI withheld: 1 plate] | NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) | NOT RUN |
| frozen (FROZEN1 / SEG) | masks-first | **PRIMARY** | 2 | 1 | +7.1 [CI withheld: 1 plate] | NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) | NOT RUN |
| shipped (CAP / BASE) | automatic | descriptive | 2 | 1 | +8.2 [CI withheld: 1 plate] | NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) | NOT RUN |
| shipped (CAP / BASE) | masks-first | descriptive | 2 | 1 | +7.1 [CI withheld: 1 plate] | NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) | NOT RUN |

Full tables (S0-S5, P2, controls, calibration) of every combination: `tables/<pipeline>/<order>/tables.md` (and `tables_all.md` when `parts.csv` was given).

## Per scan and item, every combination (volumes in mL, pipeline items as found)

| scan | mode | frozen, automatic | frozen, masks-first | shipped, automatic | shipped, masks-first |
|---|---|---|---|---|---|
| 20261017_212836_scan | guided | sweet potato: 262.2 mL, 288.4 g, 248.0 kcal; mango: 101.7 mL, 101.7 g, 61.0 kcal | sweet potato: 259.5 mL, 285.4 g, 245.5 kcal; mango: 100.6 mL, 100.6 g, 60.4 kcal | sweet potato: 262.2 mL, 288.4 g, 248.0 kcal; kiwi: 101.7 mL, 101.7 g, 62.0 kcal | sweet potato: 259.5 mL, 285.4 g, 245.5 kcal; kiwi: 100.6 mL, 100.6 g, 61.4 kcal |
| 20261017_213105_scan | free | sweet potato: 224.3 mL, 246.7 g, 212.2 kcal; mango: 78.6 mL, 78.6 g, 47.1 kcal | sweet potato: 249.2 mL, 274.1 g, 235.7 kcal; mango: 90.3 mL, 90.3 g, 54.2 kcal | sweet potato: 224.3 mL, 246.7 g, 212.2 kcal; kiwi: 78.6 mL, 78.6 g, 47.9 kcal | sweet potato: 249.2 mL, 274.1 g, 235.7 kcal; kiwi: 90.3 mL, 90.3 g, 55.1 kcal |

## Failed scans: 0 row(s)

No scan failed: every valid scan has a usable result in every pipeline and stage order.

Decision log read: `/home/nate/Thesis/COORDINATION.md`.

Per-scan log: `per_scan_log.md` / `.csv` (frames, coverage summary, guided or free, refinement accepted or refused, estimator, names, volume, mass, kcal in every combination); items of every combination: `per_item_all.csv`.

## Three-volume readout (amendment A3 point 6; secondary, descriptive, no claim)

`THREE_VOLUMES.md` and `three_volumes.csv`: shipped gate, forced carving and plane closing for every item of the frozen pipeline in both stage orders (8 rows, 8 with all three volumes and the identity check passed); every row that has not says why in its `status`.
