# Region identity (amendment A5): rehearsal sample session (two real scans)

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


### Share of the scan rows within 3, 5 and 10 % (P2), registered matcher on the compared scans / region identity (difference: region minus registered, in percentage points)

| pipeline / order | scan rows | within 3 % | within 5 % | within 10 % |
|---|---|---|---|---|
| frozen / automatic | 2 / 2 | 0 % / 0 % (+0 points) | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) |
| frozen / masks-first | 2 / 2 | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) |
| shipped / automatic | 2 / 2 | 0 % / 0 % (+0 points) | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) |
| shipped / masks-first | 2 / 2 | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) | 50 % / 50 % (+0 points) |
