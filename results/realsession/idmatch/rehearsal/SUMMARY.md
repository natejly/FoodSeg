# Real session: rehearsal sample session (two real scans)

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

## Items of non-positive volume (amendment A6)

No pipeline item has a volume that is not a positive finite number (a volume that is zero, negative, absent, NaN or infinite): the rule of A6 changed nothing in this session. `nonpositive_items.csv` is empty.

## Three-volume readout (amendment A3 point 6; secondary, descriptive, no claim)

**NOT PRODUCED:** the fetched folder has no `tv/` (stage `rs_tv` of the chain did not run or left no file). Nothing else of the session depends on it; the report says so.

## P1 under region identity (amendment A5; sensitivity, no claim)

Physical identity of every item fixed by an annotated image region (one click per food in one reference frame of the scan; no name, no volume), the registered flow otherwise unchanged. **Sensitivity (A5): no claim is attached; it neither rescues nor vetoes the primary verdict.** The registered numbers are in the table above and in `tables/`; here the registered matcher is recomputed on exactly the compared scans.

> **ORDER NOT VERIFIABLE:** the submission copy is not available: the order of annotation and pipeline run cannot be verified.

Annotation file `results/realsession/idmatch/regions_rehearsal.csv`, sha256 `99fa2d90f9377d11`: 2 scan(s) with a valid annotation, 0 refused.

| pipeline / order | role | scans left out | items (plates) | P1 registered, compared scans: mean signed %, [95 % CI] | P1 region identity | difference (region - registered) | PRIMARY (+-5 %), registered / region | SECONDARY (+-3 %), registered / region |
|---|---|---|---|---|---|---|---|---|
| frozen / automatic | sensitivity (A3) | 0 | 2 (1) / 2 (1) | +8.18 [CI withheld] | +8.18 [CI withheld] | +0.00 | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) |
| frozen / masks-first | PRIMARY | 0 | 2 (1) / 2 (1) | +7.08 [CI withheld] | +7.08 [CI withheld] | +0.00 | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) |
| shipped / automatic | descriptive | 0 | 2 (1) / 2 (1) | +8.18 [CI withheld] | +8.18 [CI withheld] | +0.00 | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) |
| shipped / masks-first | descriptive | 0 | 2 (1) / 2 (1) | +7.08 [CI withheld] | +7.08 [CI withheld] | +0.00 | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) | NOT ESTIMABLE (fewer than 2 plates) / NOT ESTIMABLE (fewer than 2 plates) |

| pipeline / order | P2 scan rows | scan median abs %: registered / region (difference) | scan mean abs %: registered / region (difference) | item median abs %: registered / region (difference) | P1 with misses as -100 %: registered / region (difference) |
|---|---|---|---|---|---|
| frozen / automatic | 2 / 2 | 8.18 / 8.18 (+0.00) | 8.18 / 8.18 (+0.00) | 8.18 / 8.18 (+0.00) | +8.18 / +8.18 (+0.00) |
| frozen / masks-first | 2 / 2 | 7.08 / 7.08 (+0.00) | 7.08 / 7.08 (+0.00) | 7.08 / 7.08 (+0.00) | +7.08 / +7.08 (+0.00) |
| shipped / automatic | 2 / 2 | 8.18 / 8.18 (+0.00) | 8.18 / 8.18 (+0.00) | 8.18 / 8.18 (+0.00) | +8.18 / +8.18 (+0.00) |
| shipped / masks-first | 2 / 2 | 7.08 / 7.08 (+0.00) | 7.08 / 7.08 (+0.00) | 7.08 / 7.08 (+0.00) | +7.08 / +7.08 (+0.00) |

| pipeline / order | mode | scans | foods | matched (by projection, A5.2) | missing (under A5, masks only) | still missing / ambiguous (A5.2) | merged items (mL) | extra items (mL) | cells whose item differs (swap / one-sided) | foods affected |
|---|---|---|---|---|---|---|---|---|---|---|
| frozen / automatic | guided | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| frozen / automatic | free | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| frozen / masks-first | guided | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| frozen / masks-first | free | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| shipped / automatic | guided | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| shipped / automatic | free | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| shipped / masks-first | guided | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |
| shipped / masks-first | free | 1 | 2 | 2 (0) | 0 | 0 / 0 | 0 (0.0) | 0 (0.0) | 0 (0 / 0) | 0 |

Cells, tables of every combination and the full report: `idmatch/cells.csv`, `idmatch/IDMATCH.md`, `tables_region/<pipeline>/<order>/tables.md`.
