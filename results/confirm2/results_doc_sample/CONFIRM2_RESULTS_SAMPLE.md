SAMPLE on made-up rows: this document was generated from the synthetic layout of the arm scorer's tests; no number and no label in it is a result of the second sealed test.

# Results: one scoring of the frozen configuration FROZEN-2 on the second sealed plate set (CONFIRM-2)

Written by `pipeline/tools/c2_results_doc.py` from the files listed in the last section, following the pre-registration `CONFIRM2_PREREG_V6.md` (sha256 cb2e3fc09b1e24c427d56362487d00208d6265af64271eeb66b7dd6aab86c141). Every number and every label below is read from those files, and `check` verifies that. The arm scorer wrote its tables at 2026-12-07 04:03:14 CST (schema c2_arms/1).

## Summary

H1 is **SUPPORTED** on N = 36 plates (84 scored items): D1, the median item error of FROZEN-2 minus that of FROZEN-1, is -15.16 [-87.53, -8.74]; families as units: [-15.16, 0.00], H1-F: **NOT SHOWN-F**.
On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-87.53, -8.74]). Whether it carries over to food families outside these 27 is not shown: with families as the unit the interval is [-15.16, 0.00] and does not lie wholly below 0.
The two intervals disagree about 0 (U = -8.74, U_F = 0.00): the interval with scenes as the unit lies wholly below 0; the interval with families as the unit includes 0.
Flags (section 7.3): T2(C1): none raised; C1: none raised; C2: none raised.
Ship decision (section 7.4): row 1 of the ship table applies: FROZEN-2 (the chain with T2(C1)) ships for the foods of this study. No statement about other foods rests on this run.
Every label in this section carries the sentence: new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18).

## 1. Primary hypothesis H1 and its companion H1-F (sections 4.1, 7.1, 7.1b)

| id | contrast | point [interval] | p | label |
|---|---|---|---|---|
| H1 | D1 | -15.16 [-87.53, -8.74] | 0.0100 | **SUPPORTED**; families as units: [-15.16, 0.00], H1-F: **NOT SHOWN-F** |

On new plates of the 135 food meshes of the first sealed set the change lowers the median item error ([-87.53, -8.74]). Whether it carries over to food families outside these 27 is not shown: with families as the unit the interval is [-15.16, 0.00] and does not lie wholly below 0.
The two intervals disagree about 0 (U = -8.74, U_F = 0.00): the interval with scenes as the unit lies wholly below 0; the interval with families as the unit includes 0.

> the two intervals disagree about 0 when exactly one of U < 0 and U_F < 0 holds.

Every label in this section carries the sentence: new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18).

## 2. The other hypotheses and the Holm thresholds (sections 4.1, 7.2)

| id | contrast | point [interval] | p | adjusted p | Holm rank, threshold | label |
|---|---|---|---|---|---|---|
| HA1 | D2 | 8.24 [-0.02, 10.88] | 0.8458 | 1.0000 | 5 of 5, 0.0500 | **NOT SHOWN** |
| HA2 | D3 | 10.97 [0.00, 12.52] | 0.8060 | 1.0000 | 4 of 5, 0.0250 | **NOT SHOWN** |
| HA3 | D4 | -885.96 [-954.47, -800.15] | 0.0100 | 0.0498 | 1 of 5, 0.0100 | **SUPPORTED** |
| HA4 | D5 | -32.38 [-54.13, -10.88] | 0.0100 | 0.0498 | 2 of 5, 0.0125 | **SUPPORTED** |
| HA5 | D6 | -2.18 [-4.93, -0.25] | 0.0398 | 0.1194 | 3 of 5, 0.0167 | **NOT SHOWN** |
| R6 | D9 | -1.81 [-8.00, 0.00] | 0.7960 | none | none | **NOT SHOWN** |

* HA1 (D2): the blend alone is better than the shipped volume
* HA2 (D3): plane closing alone is better than the shipped volume
* HA3 (D4): the cap lowers the error of the items it changes
* HA4 (D5): FROZEN-2 has a lower per-plate total volume error
* HA5 (D6): three captures are better than one, for FROZEN-2's volume
* R6 (D9): three captures are better than one, for FROZEN-1 (docs/VAL_REPEAT.md 8.2)

HA3 holds 27 changed found items from 27 scenes; at least 20 items from at least 8 scenes are needed to test it (section 4.1).

### The Holm family of section 4.1 in the order of the procedure

| id | rank | p used | adjusted p | threshold | adjusted p below alpha | point estimate | label |
|---|---|---|---|---|---|---|---|
| HA3 | 1 | 0.0100 | 0.0498 | 0.0100 | yes | -885.96 | **SUPPORTED** |
| HA4 | 2 | 0.0100 | 0.0498 | 0.0125 | yes | -32.38 | **SUPPORTED** |
| HA5 | 3 | 0.0398 | 0.1194 | 0.0167 | no | -2.18 | **NOT SHOWN** |
| HA2 | 4 | 0.8060 | 1.0000 | 0.0250 | no | 10.97 | **NOT SHOWN** |
| HA1 | 5 | 0.8458 | 1.0000 | 0.0500 | no | 8.24 | **NOT SHOWN** |

### Replication of the first test (section 7.2)

| id | first test | point [interval] | first test: point [interval] | difference, this test minus the first test | label | first test label | label comparison | word |
|---|---|---|---|---|---|---|---|---|
| R1 | FH1 | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |
| R2 | FH2 | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |
| R3 | FH3a | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |
| R4 | FH4 | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |
| R5 | FH5 | -4.00 [-6.00, -2.00] | -5.00 [-7.00, -3.00] | 1.00 [-1.83, 3.83], SE 1.44 | **SUPPORTED** | **SUPPORTED** | **SAME LABEL** | **REPLICATED** |

> R1 to R5: the first test's label rules. Next to each label of R1 to R5 the report prints SAME LABEL or DIFFERENT LABEL; the first test's estimate and interval beside this test's; and the difference (this test minus the first test) with a 95 % interval, SE_diff = sqrt(SE1² + SE2²), SE = half-width/1.96 of each scene bootstrap. REPLICATED is written if and only if the labels are the same and the interval of the difference includes 0. NOT REPLICATED is written if and only if the labels differ and that interval excludes 0. Otherwise: 'LABELS DIFFER, ESTIMATES CONSISTENT' or 'SAME LABEL, ESTIMATES DIFFER'. None of these words says anything about foods other than the 135 meshes.
> R6, the replication of a development result: SUPPORTED if U < 0, NOT SHOWN otherwise.

The Holm thresholds above are the ones applied to the labels (section 4.1). The label of record of every hypothesis is the one at seed 0; S16 changes no label.

Every label in this section carries the sentence: new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18).

## 3. Flags (section 7.3)

| flag | what | T2(C1) | C1 | C2 |
|---|---|---|---|---|
| 1 | F1: median strict item error, root main | -15.16 [-87.53, -8.74]: not raised | 8.24 [-0.02, 10.88]: not raised | 10.97 [0.00, 12.52]: not raised |
| 2 | F2: the same, root v3b_nom | -12.62 [-87.07, -5.87]: not raised | 5.40 [0.00, 9.83]: not raised | 10.27 [0.00, 13.68]: not raised |
| 3 | F3: the same on the large items by true volume, root main | -5.51 [-11.03, 0.00]: not raised | -5.51 [-11.03, 0.00]: not raised | -5.22 [-10.44, 0.00]: not raised |
| 4 | F4: median per-plate total volume error, root main | -32.38 [-54.13, -10.88]: not raised | -4.54 [-8.16, 10.01]: not raised | -3.58 [-8.97, 10.69]: not raised |
| 5 | flag 5: changed items worse than without the cap, root main | 0 of 27 changed items worse than without the cap (share 0.000, limit 0.250): not raised | not defined (arm without the cap) | not defined (arm without the cap) |

A flag that cannot be evaluated because rows are missing counts as raised (section 7.4).

## 4. What ships (section 7.4)

The ship table of the pre-registration, quoted:

> | H1 | flags of T2(C1) | HA3 | ships |
> |---|---|---|---|
> | SUPPORTED | none raised, every flag evaluated | not REVERSED. NOT TESTED and NOT SHOWN count as not REVERSED. | **FROZEN-2** (the chain with T2(C1)) |
> | SUPPORTED | at least one raised or not evaluated, or HA3 REVERSED | | the component rule |
> | NOT SUPPORTED or INCONCLUSIVE | any | any | the component rule |
> | NOT TESTED (8.4) | | | nothing is decided by this test; FROZEN-1 stays the system and the thesis says "not decided" |

Row 1 of the ship table applies. H1 is **SUPPORTED**; families as units: [-15.16, 0.00], H1-F: **NOT SHOWN-F**. Flags of T2(C1): none raised. HA3 is **SUPPORTED**.
FROZEN-2 (the chain with T2(C1)) ships for the foods of this study. No statement about other foods rests on this run.

> "Ships" means: the configuration that the thesis names as its final system for the foods of this study. No statement about other foods rests on this run.

Three captures: not recommended on this evidence. HA5 is **NOT SHOWN**; the interval of D6t for T2(C1) is -2.24 [-5.78, 2.23].

Whatever ships, its calories are those of FROZEN-1 (2.3). The thesis states this next to the volume result, with the read-outs S17 and S18 (what-if tables: what each volume arm gives with prices that match the reported volume).
S17 and S18 are what-if tables; they give no ship status.

> S17 and S18 are no input to 7.1 to 7.4, and no configuration with a density line or a price table is named as shipped on their strength.
> No configuration outside the rows of this table is named as the final system on the strength of this run, whatever D7, S17, S18, S19 or any other exploratory row shows; an arm that such a row favours is a candidate for a later registered test.

Every label in this section carries the sentence: new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18).

## 5. What the result may be called (section 7.5), quoted

> Only the labels of this section, with N, the interval and the flags, may be used for a claim that FROZEN-2 or one of its parts improves on FROZEN-1. Every such claim, and every label of this test (NOT SUPPORTED and the R rows included), carries the sentence: new plates and captures of the same 135 food meshes as the first sealed set; all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18). No threshold, label, population or comparator may be changed after the arm scorer has run.

## 6. Roots and stage 1 (section 3.7)

| root | role | replay | stage 1 | plates | failed plates | limits (pass, fallback) | words |
|---|---|---|---|---|---|---|---|
| main | main | yes | passed | 36 | 0 | 0, 3 |  |
| v3b_nom | sensor_nom | yes | passed | 36 | 0 | 0, 3 |  |
| v3b_high | sensor_high | yes | passed | 36 | 0 | 0, 3 |  |
| rep2 | rep2 | yes | passed | 36 | 0 | 0, 3 |  |
| rep3 | rep3 | yes | passed | 36 | 0 | 0, 3 |  |


## 7. Deviations from the pre-registration (section 8.4)

> Any deviation from this text is listed in `docs/CONFIRM2_RESULTS.md` with the reason; the labels are computed as pre-registered regardless.

No deviation is recorded in the inputs: the arm scorer lists none and no deviations file was given.

## 8. Independent recomputation (section 8.2 item 6)

The independent recomputation compared its own quantities with those of the arm scorer's tables. Equal: 120; different: 0; the scorer's file has no such quantity: 0; no counterpart in its mapping, so compared with nothing: 3; exit code 0.

No quantity differs and none is missing in the scorer's file.

A difference in this list changes no label, flag or ship decision by itself. A scorer bug exists only where the rule of section 3.7, quoted here, declares it; no declaration of a scorer bug is among the inputs, so the first printed table is the result.

> A scorer bug is a place where the printed table differs (in route (a): by more than 1e-9 relative for a number, at all for a count, a label, a flag or the ship decision) from a quantity defined in sections 2 to 5 and 7. It may be declared only (a) by the independent recomputation of 8.2 item 6 (`pipeline/tools/c2_recompute.py`), whose code is committed and hashed in `SEAL2.json` before the seal, is run in the rehearsal P1 and compares every published quantity whatever its value, or (b) by the parallel session in `COORDINATION.md`, quoting the row and the definition, before any corrected number exists.
> A difference between the recomputation and a quantity computed by a module named in the precedence paragraph of 1.2 is no scorer bug when that module, called on the inputs that sections 2 to 5 and 7 define, gives the printed value: it is then listed as a deviation of the recomputation. If the arm scorer feeds the module other inputs, it is a scorer bug.

> The first table that the arm scorer prints is the result of this test. The one exception is the case this paragraph defines: a declared bug whose corrected table differs; then the quoted table is chosen by the rule below.

## Notes on the inputs

* The arm scorer printed its own wording of the fixed sentence of section 7.1b; the document uses the wording of the pre-registration.

## 9. Limits of this run (section 9 of the pre-registration, quoted)

> * Simulated plates: renders of scanned food meshes, a simulated LiDAR, simulated pose drift. No real meal is in this test. The two weighed real scans of the project do not support the blend over the shipped volume.
> * The foods are those of the first sealed set (1.3). A SUPPORTED label says that the change helps on new plates of these foods; it does not say that it helps on other foods. In development the evidence that the gain of the blend with the cap carries to other food families is at the edge when families are the clusters (1.4). The only evidence from families on which no number of the volume arms was fitted is the HOLD stratum (development: 13.87 against 18.49 and 15.29 against 19.80; row S4 here). How these families were read, word for word as in the sentence of 7.5: all 27 families were read in development; for 11 of them no number of the volume arms was fitted; they were read in six declared uses (in one, development stage 4, as a pass/fail gate that took part in selecting among arms, 1.3) and in further reads (the independent re-derivations, the benchmark sheet and the rehearsal of S18).
> * The cap acts through the chain's name. In development it acted almost only on one food (tortilla chips) and harmed the few items that the chain misnamed into the class. Its class has five names.
> * One chain, one segmentation, one naming. The masks are the chain's; with true masks the arms differ less.
> * The consensus over three captures identifies the same item across captures through the ground truth; a deployed system would have to match items across captures itself. A missed item counts 0 in the median of three, so part of a SUPPORTED HA5 or R6 is recall, not volume accuracy.
> * This test changes no calorie. The chain prices its own mass volume with a density table that belongs to that volume; a reported volume that is closer to the truth does not reach the calories. The read-outs S17 and S18 are what-if tables, not a pipeline: a calorie step calibrated to the new volume is future work.
> * The forced carve of the replay runs outside the domain in which the chain's gate allows carving.

## 10. Threats to validity (section 10 of the pre-registration, quoted)

> 1. **The test set's foods were development data.** The blend was judged on the first set's plates and the cap was invented for its chips. A reader may call the cap a patch for one mesh family. Answer available from this run: the count and the change of the changed items that are not chips (S19) and the HOLD stratum (S4). HA3 and HA1 say how the cap and the blend act on new plates of the same foods; they do not show that the cap is more than a patch for the chip meshes.
> 2. **The development rule did not support the blend alone**, and supported the blend with the cap by 0.048 point with 16 family units as clusters; at other seeds of the bootstrap that condition holds 84 times in 100, and without any one of 8 of the 16 family units it fails (1.4). The sealed test uses scenes as clusters, as the first test did. Family-clustered intervals are printed for D2, D3, D6 and D9 (S3), and for D1 by its registered companion (7.1b), whose fixed sentences say what it means when the two intervals agree and when they disagree.
> 3. **The class of the cap was changed after its prior table had been read** (before any volume). The arm with the class as first declared changed almost nothing in development and is not part of this test.
> 4. **Several families of hypotheses.** One primary; five secondaries under Holm; six replication rows with their own structure. A reader should weigh the secondaries accordingly; nothing outside the tables of section 4 carries a label, except the companion labels of 7.1b, which decide nothing. A change can ship by three routes; the chance of shipping one by error is bounded by 0.025 + 0.05 = 0.075 by the union bound (4.2). Twelve hypotheses carry a label, in five error-control groups: H1; HA1 to HA5; R1; R2 to R5; R6. Pooled sentences such as "N of 12 were supported" are not written.
> 5. **Same generator, same sensor models as development.** Agreement with development is expected and proves no realism.
> 6. **The replay is new code in a sealed run.** It is rehearsed (P1), its identity flags are checked against the scorer's published volumes (3.7), and an item it cannot serve falls back to the shipped volume, which sets the difference of those items to 0; with medians this can move D1 either way; S13 and S7 show how much, and the plates concerned are at most 10 % of a root.
> 7. **GPU type and model servers.** The SAM 3 output differs between GPU types. The launcher asks for one GPU partition for every GPU job of the chain (named in the sealing record); the partition and node of every job are recorded in the accounting table, and a job that ran elsewhere is listed as a deviation. Each root prices names with its own cache, starting empty.
> 8. **Twenty of 273 accepted scenes (7.3 %) fail a capture gate and are outside the list.** Row S9 compares the shipped pipeline on them and on the 200.
> 9. **The planner knows the development numbers of every arm** (1.4) and wrote the expectations from them. The thresholds of section 7 are conventions of the first test or of the development stages, not fitted to these numbers. The 8 scenes of HA3 and the limits of 3.7 were chosen at version 3, on 2026-12-07, before any sealed row existed.
> 10. **The Python environments were not recorded by the first seal.** This test records them at sealing and checks them, with the weights, before any root starts (8.3). A change of an environment between the first test and this one cannot be shown, which matters for the replication rows R1 to R5; the weights are shown to be those the first seal recorded.

## 11. Files read

| role | file | sha256 |
|---|---|---|
| summary_arms.json (first printed table) | summary_arms.json | 57456e7320ee23e2feca4e49735a9cdb41ade09b5e0fb0da15abea903f7be173 |
| comparison report of the independent recomputation | compare_report.json | f5567400fcd7978db03a4669f81b6434f68737878add6128d5dfa1255943b4f3 |
| summary_arms.md (first printed table) | summary_arms.md | 96baa407c0aa999a2fc1b3bc46eed9aa76f1d528c5df221c0a813334417494e0 |
| pre-registration text | CONFIRM2_PREREG_V6.md | cb2e3fc09b1e24c427d56362487d00208d6265af64271eeb66b7dd6aab86c141 |
| generator | c2_results_doc.py | 6693dafc600daf5c19a0a141c22daec5fac4c174d669c8441524779939c33a8e |

The arm scorer's seal record: sha256 46fd095404e0f8898cf5440561bd3859d47de2344730a0226d2ff6fc8dad8564, commit abc123def456.

## 12. Absolute estimates (section 3.6)

> For every arm of 2.1 and 2.2, every root, and the consensus arms: median strict error with interval, median signed error of found items with interval, missed share, share of items within 10 % and within 20 %, mean error, 90th percentile, per-plate total volume error, and for the chain arms everything the first test listed (names, calories, extras, crashes, run time). The interval of the median signed error of found items is computed as the first scorer computes it for the chain arms (its routine for the absolute estimates), on the same rows, for every arm. For the mean error, here and in S15, both are printed: the mean capped at 100 per item, which is the first test's, and the uncapped mean, which is the development stages'.

### Root main (role main)

| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates | per-plate median_ape | per-plate median_signed | per-plate mean_ape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (FROZEN-1) | 84 | 70 | 36 | 29.57 [24.06, 100.00] | 18.21 [8.80, 23.89] | 0.17 | 0.20 | 0.35 | 55.91 | 312.19 | 945.90 | 36 | 48.19 [26.70, 66.53] | 42.93 | 54.52 |
| CV | 84 | 70 | 36 | 43.47 [23.37, 100.00] | 16.45 [6.67, 23.53] | 0.17 | 0.19 | 0.37 | 56.57 | 313.84 | 981.56 | 36 | 50.63 [28.75, 69.61] | 45.32 | 54.66 |
| C1 | 84 | 70 | 36 | 37.80 [25.64, 100.00] | 15.62 [6.83, 21.01] | 0.17 | 0.17 | 0.38 | 56.46 | 316.05 | 963.17 | 36 | 43.65 [32.33, 71.73] | 39.48 | 55.96 |
| C2 | 84 | 70 | 36 | 40.53 [26.43, 100.00] | 14.91 [9.02, 22.44] | 0.17 | 0.18 | 0.36 | 57.09 | 318.14 | 949.09 | 36 | 44.61 [33.63, 75.29] | 41.38 | 56.76 |
| T2(C1) (FROZEN-2) | 84 | 70 | 36 | 14.40 [12.27, 16.66] | -2.11 [-8.63, 3.26] | 0.17 | 0.35 | 0.68 | 27.76 | 27.76 | 100.00 | 36 | 15.81 [12.10, 18.11] | 1.86 | 20.09 |
| T2(C2) | 84 | 70 | 36 | 13.73 [11.66, 17.77] | -1.70 [-8.86, 4.58] | 0.17 | 0.36 | 0.65 | 28.39 | 28.39 | 100.00 | 36 | 15.89 [13.04, 21.51] | -0.53 | 20.99 |
| T2(R0) | 84 | 70 | 36 | 13.54 [10.78, 18.32] | -2.79 [-7.25, 2.90] | 0.17 | 0.38 | 0.64 | 27.21 | 27.21 | 100.00 | 36 | 13.07 [9.40, 21.58] | 3.56 | 19.64 |

### Root v3b_nom (role sensor_nom)

| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates | per-plate median_ape | per-plate median_signed | per-plate mean_ape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (FROZEN-1) | 84 | 70 | 36 | 26.59 [20.01, 100.00] | 14.04 [3.26, 19.45] | 0.17 | 0.23 | 0.42 | 55.24 | 311.52 | 945.90 | 36 | 51.18 [25.63, 73.39] | 48.33 | 53.19 |
| CV | 84 | 70 | 36 | 35.23 [21.54, 100.00] | 12.09 [1.11, 22.06] | 0.17 | 0.19 | 0.39 | 55.59 | 305.22 | 919.32 | 36 | 46.07 [29.29, 58.95] | 44.24 | 50.71 |
| C1 | 84 | 70 | 36 | 31.99 [23.23, 100.00] | 13.22 [6.71, 22.36] | 0.17 | 0.17 | 0.37 | 56.38 | 305.31 | 938.42 | 36 | 44.66 [28.15, 71.43] | 42.64 | 52.70 |
| C2 | 84 | 70 | 36 | 36.86 [27.08, 100.00] | 15.24 [3.41, 28.09] | 0.17 | 0.15 | 0.36 | 56.98 | 306.48 | 914.29 | 36 | 44.98 [26.55, 70.69] | 43.96 | 53.88 |
| T2(C1) (FROZEN-2) | 84 | 70 | 36 | 13.98 [12.27, 17.73] | -3.79 [-8.61, 4.06] | 0.17 | 0.35 | 0.67 | 27.68 | 27.68 | 100.00 | 36 | 16.56 [8.47, 21.83] | -1.54 | 19.17 |
| T2(C2) | 84 | 70 | 36 | 14.54 [13.30, 17.10] | -4.19 [-8.37, 2.09] | 0.17 | 0.33 | 0.65 | 28.28 | 28.28 | 100.00 | 36 | 17.69 [10.51, 24.08] | -2.75 | 20.53 |
| T2(R0) | 84 | 70 | 36 | 13.51 [10.26, 15.18] | -4.02 [-7.08, 2.85] | 0.17 | 0.40 | 0.71 | 26.54 | 26.54 | 100.00 | 36 | 16.86 [9.34, 23.05] | 1.91 | 18.91 |

### Root v3b_high (role sensor_high)

| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates | per-plate median_ape | per-plate median_signed | per-plate mean_ape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (FROZEN-1) | 84 | 70 | 36 | 29.91 [26.31, 100.00] | 14.75 [3.81, 27.92] | 0.17 | 0.17 | 0.33 | 56.48 | 312.76 | 945.90 | 36 | 47.59 [27.93, 67.32] | 46.28 | 54.70 |
| CV | 84 | 70 | 36 | 41.89 [32.75, 100.00] | 14.55 [0.04, 40.44] | 0.17 | 0.18 | 0.36 | 57.72 | 312.65 | 977.73 | 36 | 49.44 [26.30, 71.08] | 47.04 | 57.22 |
| C1 | 84 | 70 | 36 | 44.72 [22.44, 100.00] | 17.28 [4.05, 34.15] | 0.17 | 0.14 | 0.36 | 57.10 | 317.78 | 965.06 | 36 | 57.52 [29.56, 76.80] | 51.44 | 59.73 |
| C2 | 84 | 70 | 36 | 45.90 [23.88, 100.00] | 20.13 [9.40, 32.55] | 0.17 | 0.13 | 0.32 | 57.51 | 321.24 | 986.55 | 36 | 57.92 [27.89, 80.95] | 53.48 | 61.16 |
| T2(C1) (FROZEN-2) | 84 | 70 | 36 | 14.99 [13.09, 18.72] | -4.20 [-8.37, 2.94] | 0.17 | 0.32 | 0.65 | 28.40 | 28.40 | 100.00 | 36 | 16.74 [8.94, 24.24] | 4.14 | 23.31 |
| T2(C2) | 84 | 70 | 36 | 15.36 [13.15, 19.05] | -2.77 [-8.16, 2.95] | 0.17 | 0.31 | 0.62 | 28.81 | 28.81 | 100.00 | 36 | 17.12 [9.59, 28.38] | 3.22 | 24.06 |
| T2(R0) | 84 | 70 | 36 | 14.35 [12.19, 19.32] | -3.97 [-8.58, 2.85] | 0.17 | 0.35 | 0.63 | 27.78 | 27.78 | 100.00 | 36 | 15.87 [9.19, 23.15] | 1.44 | 20.30 |

### Root rep2 (role rep2)

| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates | per-plate median_ape | per-plate median_signed | per-plate mean_ape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (FROZEN-1) | 84 | 70 | 36 | 28.79 [27.29, 100.00] | 20.56 [2.31, 25.73] | 0.17 | 0.15 | 0.27 | 57.37 | 313.66 | 945.90 | 36 | 51.24 [30.98, 73.13] | 48.89 | 52.18 |
| CV | 84 | 70 | 36 | 41.60 [28.45, 100.00] | 16.41 [1.71, 25.20] | 0.17 | 0.18 | 0.35 | 57.35 | 305.14 | 939.40 | 36 | 52.64 [30.37, 69.66] | 48.11 | 50.38 |
| C1 | 84 | 70 | 36 | 38.59 [30.25, 100.00] | 18.78 [-0.97, 31.13] | 0.17 | 0.15 | 0.31 | 57.91 | 309.99 | 939.09 | 36 | 53.22 [31.10, 72.37] | 48.62 | 52.21 |
| C2 | 84 | 70 | 36 | 43.98 [32.14, 100.00] | 19.91 [2.03, 35.31] | 0.17 | 0.15 | 0.27 | 58.76 | 313.44 | 969.05 | 36 | 55.23 [31.39, 70.62] | 51.65 | 53.40 |
| T2(C1) (FROZEN-2) | 84 | 70 | 36 | 16.42 [12.27, 19.87] | -4.69 [-11.04, -1.08] | 0.17 | 0.33 | 0.61 | 29.20 | 29.20 | 100.00 | 36 | 12.85 [9.09, 16.54] | 4.60 | 19.16 |
| T2(C2) | 84 | 70 | 36 | 15.91 [12.27, 21.27] | -5.36 [-11.02, 0.76] | 0.17 | 0.33 | 0.57 | 30.06 | 30.06 | 100.00 | 36 | 12.64 [9.12, 16.21] | 3.21 | 19.96 |
| T2(R0) | 84 | 70 | 36 | 17.64 [13.15, 21.55] | -4.34 [-10.23, 1.89] | 0.17 | 0.33 | 0.57 | 28.67 | 28.67 | 100.00 | 36 | 13.35 [7.71, 22.44] | -0.34 | 18.54 |

### Root rep3 (role rep3)

| arm | scored items | found items | scenes | median_ape | median_signed_found | missed_share | share_le_10 | share_le_20 | mean_ape_cap100 | mean_ape (uncapped) | p90_ape | plates | per-plate median_ape | per-plate median_signed | per-plate mean_ape |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R0 (FROZEN-1) | 84 | 70 | 36 | 28.18 [23.11, 100.00] | 15.30 [4.83, 23.95] | 0.17 | 0.24 | 0.37 | 55.29 | 311.57 | 945.90 | 36 | 47.73 [28.39, 72.11] | 42.39 | 54.57 |
| CV | 84 | 70 | 36 | 41.90 [24.52, 100.00] | 14.56 [6.00, 34.69] | 0.17 | 0.17 | 0.37 | 57.06 | 324.44 | 1034.38 | 36 | 49.56 [35.56, 67.40] | 46.59 | 56.51 |
| C1 | 84 | 70 | 36 | 33.91 [23.32, 100.00] | 14.48 [7.84, 22.95] | 0.17 | 0.19 | 0.35 | 56.18 | 308.86 | 924.49 | 36 | 43.79 [30.87, 73.71] | 40.89 | 55.87 |
| C2 | 84 | 70 | 36 | 39.14 [25.72, 100.00] | 15.33 [6.76, 26.88] | 0.17 | 0.14 | 0.36 | 56.97 | 305.90 | 916.59 | 36 | 43.48 [31.70, 79.64] | 40.75 | 56.36 |
| T2(C1) (FROZEN-2) | 84 | 70 | 36 | 14.30 [11.19, 16.35] | -3.50 [-8.17, 2.90] | 0.17 | 0.37 | 0.64 | 27.48 | 27.48 | 100.00 | 36 | 20.81 [12.96, 25.46] | 2.16 | 21.56 |
| T2(C2) | 84 | 70 | 36 | 14.10 [12.60, 18.91] | -2.17 [-8.56, 3.83] | 0.17 | 0.32 | 0.65 | 28.27 | 28.27 | 100.00 | 36 | 21.36 [11.73, 28.12] | 3.88 | 22.53 |
| T2(R0) | 84 | 70 | 36 | 13.47 [9.45, 17.21] | -1.94 [-6.75, 2.37] | 0.17 | 0.42 | 0.67 | 26.59 | 26.59 | 100.00 | 36 | 17.23 [11.40, 24.54] | 3.24 | 20.60 |


The first scorers' summaries (names, calories, extras, crashes, run time of the chain arms) were not given to the generator: the chain's own figures are not in the inputs.

## 13. Contrasts of the arm scorer (sections 3.5 and 4.1)

| id | what | items | scenes | point [interval] | p | other quantities |
|---|---|---|---|---|---|---|
| D1 | T2(C1) - R0, median item error, all scored items | 84 | 36 | -15.16 [-87.53, -8.74] | 0.0100 | median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| D2 | C1 - R0, median item error | 84 | 36 | 8.24 [-0.02, 10.88] | 0.8458 | median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| D3 | C2 - R0, median item error | 84 | 36 | 10.97 [0.00, 12.52] | 0.8060 | median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| D4 | T2(C1) - C1, median item error, the found items whose volume the cap changes | 27 | 36 | -885.96 [-954.47, -800.15] | 0.0100 | B 200; B_eff 200; skipped 0; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -885.96; share_improved 1.00; share_worse 0.00; diagnostic_changed_items_only -885.96 [-952.66, -794.77]; n 27; n_scenes 27; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame changed_items_only; median_of_item_diffs -885.96; share_improved 1.00; share_worse 0.00 |
| D5 | T2(C1) - R0, median per-plate total volume error (M7) | 36 | 36 | -32.38 [-54.13, -10.88] | 0.0100 | none |
| D6 | consensus of T2(C1) over three captures - T2(C1) of capture 1, median item error | 84 | 36 | -2.18 [-4.93, -0.25] | 0.0398 | median_of_item_diffs 0.00; share_improved 0.21; share_worse 0.11 |
| D7 | T2(C2) - T2(C1), median item error (two-sided, descriptive) | 84 | 36 | -0.68 [-2.19, 1.16] | 0.6965 | median_of_item_diffs 0.00; share_improved 0.19; share_worse 0.32 |
| D9 | consensus of R0 over three captures - R0 of capture 1 (docs/VAL_REPEAT.md 8.2) | 84 | 36 | -1.81 [-8.00, 0.00] | 0.7960 | median_of_item_diffs 0.00; share_improved 0.20; share_worse 0.10 |
| D6t | consensus of the plate totals of T2(C1) (median of the three plate totals) - plate total of T2(C1) at capture 1, median per-plate total volume error (7.4) | 36 | 36 | -2.24 [-5.78, 2.23] | 0.4478 | fallback_note  |
| D6t_R0 | the same for X = R0 (the shipped volume): consensus plate total - plate total at capture 1 (7.4) | 36 | 36 | 7.67 [-7.47, 11.47] | 0.5672 | none |
| D8 | T2(C1) - R0, median per-plate calorie error, path K (descriptive) | 35 | not computed | -69.88 [-101.00, -43.17] | none | median_ape_arm 31.53; median_ape_R0 101.42; source eval.fullplates_kcal.plate_stats (descriptive, its own draws and seed) |
| D8e | T2(C1) - R0, median per-plate calorie error, path E (descriptive) | 35 | not computed | -23.27 [-44.19, -6.60] | none | median_ape_arm 15.55; median_ape_R0 38.82; source eval.fullplates_kcal.plate_stats (descriptive, its own draws and seed) |
| D8_nom | the same as D8 under lidar_v3b nominal (root v3b_nom; descriptive) | 35 | not computed | -75.52 [-92.27, -46.61] | none | median_ape_arm 31.46; median_ape_R0 106.98; source eval.fullplates_kcal.plate_stats (descriptive, its own draws and seed) |
| D8e_nom | the same as D8e under lidar_v3b nominal (root v3b_nom; descriptive) | 35 | not computed | -27.72 [-49.81, -2.49] | none | median_ape_arm 15.85; median_ape_R0 43.57; source eval.fullplates_kcal.plate_stats (descriptive, its own draws and seed) |

## 14. Sensitivity rows (section 5)

> Pre-specified sensitivity rows (all exploratory: unadjusted intervals, no labels except H1-F of 7.1b, which decides nothing; none enters section 7 except where 7.3 names it)

### S1

> | S1, S2 | D1 to D5 and the absolute estimates under lidar_v3b nominal (root `v3b_nom`) and high (`v3b_high`) |

The arm scorer's description: D1 to D5 and the absolute estimates under lidar_v3b nominal.

| quantity | value |
|---|---|
| n_items | 84 |
| n_scenes | 36 |
| absolute / R0 / n_items | 84 |
| absolute / R0 / n_scenes | 36 |
| absolute / R0 / n_found | 70 |
| absolute / R0 / median_ape | 26.59 [20.01, 100.00] |
| absolute / R0 / median_signed_found | 14.04 [3.26, 19.45] |
| absolute / R0 / missed_share | 0.17 |
| absolute / R0 / share_le_10 | 0.23 |
| absolute / R0 / share_le_20 | 0.42 |
| absolute / R0 / mean_ape | 311.52 |
| absolute / R0 / mean_ape_cap100 | 55.24 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / C2 / n_items | 84 |
| absolute / C2 / n_scenes | 36 |
| absolute / C2 / n_found | 70 |
| absolute / C2 / median_ape | 36.86 [27.08, 100.00] |
| absolute / C2 / median_signed_found | 15.24 [3.41, 28.09] |
| absolute / C2 / missed_share | 0.17 |
| absolute / C2 / share_le_10 | 0.15 |
| absolute / C2 / share_le_20 | 0.36 |
| absolute / C2 / mean_ape | 306.48 |
| absolute / C2 / mean_ape_cap100 | 56.98 |
| absolute / C2 / p90_ape | 914.29 |
| absolute / C1 / n_items | 84 |
| absolute / C1 / n_scenes | 36 |
| absolute / C1 / n_found | 70 |
| absolute / C1 / median_ape | 31.99 [23.23, 100.00] |
| absolute / C1 / median_signed_found | 13.22 [6.71, 22.36] |
| absolute / C1 / missed_share | 0.17 |
| absolute / C1 / share_le_10 | 0.17 |
| absolute / C1 / share_le_20 | 0.37 |
| absolute / C1 / mean_ape | 305.31 |
| absolute / C1 / mean_ape_cap100 | 56.38 |
| absolute / C1 / p90_ape | 938.42 |
| absolute / T2_C1 / n_items | 84 |
| absolute / T2_C1 / n_scenes | 36 |
| absolute / T2_C1 / n_found | 70 |
| absolute / T2_C1 / median_ape | 13.98 [12.27, 17.73] |
| absolute / T2_C1 / median_signed_found | -3.79 [-8.61, 4.06] |
| absolute / T2_C1 / missed_share | 0.17 |
| absolute / T2_C1 / share_le_10 | 0.35 |
| absolute / T2_C1 / share_le_20 | 0.67 |
| absolute / T2_C1 / mean_ape | 27.68 |
| absolute / T2_C1 / mean_ape_cap100 | 27.68 |
| absolute / T2_C1 / p90_ape | 100.00 |
| D1 | -12.62 [-87.07, -5.87]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -0.73; share_improved 0.54; share_worse 0.30 |
| D2 | 5.40 [0.00, 9.83]; n 84; n_scenes 36; p 0.8159; median_of_item_diffs 0.00; share_improved 0.39; share_worse 0.44 |
| D3 | 10.27 [0.00, 13.68]; n 84; n_scenes 36; p 0.7960; median_of_item_diffs 0.00; share_improved 0.39; share_worse 0.44 |
| D4 | -866.06 [-929.92, -738.64]; n 27; n_scenes 36; B 200; B_eff 200; skipped 0; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -869.93; share_improved 1.00; share_worse 0.00 |
| D5 | -34.62 [-57.44, -12.22]; n 36; n_scenes 36; p 0.0100 |
| absolute_plates / R0 / n_plates | 36 |
| absolute_plates / R0 / median_ape | 51.18 [25.63, 73.39] |
| absolute_plates / R0 / median_signed | 48.33 |
| absolute_plates / R0 / mean_ape | 53.19 |
| absolute_plates / C2 / n_plates | 36 |
| absolute_plates / C2 / median_ape | 44.98 [26.55, 70.69] |
| absolute_plates / C2 / median_signed | 43.96 |
| absolute_plates / C2 / mean_ape | 53.88 |
| absolute_plates / C1 / n_plates | 36 |
| absolute_plates / C1 / median_ape | 44.66 [28.15, 71.43] |
| absolute_plates / C1 / median_signed | 42.64 |
| absolute_plates / C1 / mean_ape | 52.70 |
| absolute_plates / T2_C1 / n_plates | 36 |
| absolute_plates / T2_C1 / median_ape | 16.56 [8.47, 21.83] |
| absolute_plates / T2_C1 / median_signed | -1.54 |
| absolute_plates / T2_C1 / mean_ape | 19.17 |

### S2

> | S1, S2 | D1 to D5 and the absolute estimates under lidar_v3b nominal (root `v3b_nom`) and high (`v3b_high`) |

The arm scorer's description: the same under lidar_v3b high.

| quantity | value |
|---|---|
| n_items | 84 |
| n_scenes | 36 |
| absolute / R0 / n_items | 84 |
| absolute / R0 / n_scenes | 36 |
| absolute / R0 / n_found | 70 |
| absolute / R0 / median_ape | 29.91 [26.31, 100.00] |
| absolute / R0 / median_signed_found | 14.75 [3.81, 27.92] |
| absolute / R0 / missed_share | 0.17 |
| absolute / R0 / share_le_10 | 0.17 |
| absolute / R0 / share_le_20 | 0.33 |
| absolute / R0 / mean_ape | 312.76 |
| absolute / R0 / mean_ape_cap100 | 56.48 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / C2 / n_items | 84 |
| absolute / C2 / n_scenes | 36 |
| absolute / C2 / n_found | 70 |
| absolute / C2 / median_ape | 45.90 [23.88, 100.00] |
| absolute / C2 / median_signed_found | 20.13 [9.40, 32.55] |
| absolute / C2 / missed_share | 0.17 |
| absolute / C2 / share_le_10 | 0.13 |
| absolute / C2 / share_le_20 | 0.32 |
| absolute / C2 / mean_ape | 321.24 |
| absolute / C2 / mean_ape_cap100 | 57.51 |
| absolute / C2 / p90_ape | 986.55 |
| absolute / C1 / n_items | 84 |
| absolute / C1 / n_scenes | 36 |
| absolute / C1 / n_found | 70 |
| absolute / C1 / median_ape | 44.72 [22.44, 100.00] |
| absolute / C1 / median_signed_found | 17.28 [4.05, 34.15] |
| absolute / C1 / missed_share | 0.17 |
| absolute / C1 / share_le_10 | 0.14 |
| absolute / C1 / share_le_20 | 0.36 |
| absolute / C1 / mean_ape | 317.78 |
| absolute / C1 / mean_ape_cap100 | 57.10 |
| absolute / C1 / p90_ape | 965.06 |
| absolute / T2_C1 / n_items | 84 |
| absolute / T2_C1 / n_scenes | 36 |
| absolute / T2_C1 / n_found | 70 |
| absolute / T2_C1 / median_ape | 14.99 [13.09, 18.72] |
| absolute / T2_C1 / median_signed_found | -4.20 [-8.37, 2.94] |
| absolute / T2_C1 / missed_share | 0.17 |
| absolute / T2_C1 / share_le_10 | 0.32 |
| absolute / T2_C1 / share_le_20 | 0.65 |
| absolute / T2_C1 / mean_ape | 28.40 |
| absolute / T2_C1 / mean_ape_cap100 | 28.40 |
| absolute / T2_C1 / p90_ape | 100.00 |
| D1 | -14.92 [-86.35, -10.03]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -2.50; share_improved 0.56; share_worse 0.27 |
| D2 | 14.81 [-4.00, 18.23]; n 84; n_scenes 36; p 1.0000; median_of_item_diffs 0.00; share_improved 0.35; share_worse 0.49 |
| D3 | 15.99 [-3.37, 20.88]; n 84; n_scenes 36; p 1.0000; median_of_item_diffs 0.04; share_improved 0.33; share_worse 0.50 |
| D4 | -868.41 [-960.54, -832.40]; n 27; n_scenes 36; B 200; B_eff 200; skipped 0; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -873.47; share_improved 1.00; share_worse 0.00 |
| D5 | -30.85 [-50.92, -9.91]; n 36; n_scenes 36; p 0.0100 |
| absolute_plates / R0 / n_plates | 36 |
| absolute_plates / R0 / median_ape | 47.59 [27.93, 67.32] |
| absolute_plates / R0 / median_signed | 46.28 |
| absolute_plates / R0 / mean_ape | 54.70 |
| absolute_plates / C2 / n_plates | 36 |
| absolute_plates / C2 / median_ape | 57.92 [27.89, 80.95] |
| absolute_plates / C2 / median_signed | 53.48 |
| absolute_plates / C2 / mean_ape | 61.16 |
| absolute_plates / C1 / n_plates | 36 |
| absolute_plates / C1 / median_ape | 57.52 [29.56, 76.80] |
| absolute_plates / C1 / median_signed | 51.44 |
| absolute_plates / C1 / mean_ape | 59.73 |
| absolute_plates / T2_C1 / n_plates | 36 |
| absolute_plates / T2_C1 / median_ape | 16.74 [8.94, 24.24] |
| absolute_plates / T2_C1 / median_signed | 4.14 |
| absolute_plates / T2_C1 / mean_ape | 23.31 |

### S3

> | S3 | D1 is not repeated here (its family interval is that of 7.1b); D2, D3, D6 and D9 with the families that hold at least one scored item (at most 27) as clusters, B = 10 000, seed as 3.5; D4 and D5 get none |

The arm scorer's description: D2, D3, D6 and D9 with family-clustered intervals (D1 is H1-F; none for D4 and D5).

| quantity | value |
|---|---|
| B | 200 |
| D4 / defined | no |
| D4 / reason | S3 gives none for D4 and D5 (5) |
| D5 / defined | no |
| D5 / reason | S3 gives none for D4 and D5 (5) |
| D2 | 8.24 [0.00, 8.24]; n 84; n_scenes 2; p 0.6468; n_clusters 2 |
| D3 | 10.97 [0.00, 10.97]; n 84; n_scenes 2; p 0.6468; n_clusters 2 |
| D6 | -2.18 [-2.45, 0.00]; n 84; n_scenes 2; p 0.6468; n_clusters 2 |
| D9 | -1.81 [-4.05, 0.00]; n 84; n_scenes 2; p 0.6468; n_clusters 2 |

### S4

> | S4 | D1 to D3 separately for the 11 HOLD families and for the 16 other family units |

The arm scorer's description: D1 to D3 for the HOLD families and for the other family units.

| quantity | value |
|---|---|
| HOLD families / n_items | 21 |
| HOLD families / n_scenes | 18 |
| HOLD families / median_ape / R0 | 100.00 [28.83, 100.00] |
| HOLD families / median_ape / C2 | 100.00 [27.55, 100.00] |
| HOLD families / median_ape / C1 | 100.00 [25.67, 100.00] |
| HOLD families / median_ape / T2_C1 | 100.00 [25.67, 100.00] |
| HOLD families / D1 | 0.00 [-3.13, 0.00]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.14; share_worse 0.24 |
| HOLD families / D2 | 0.00 [-3.13, 0.00]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.14; share_worse 0.24 |
| HOLD families / D3 | 0.00 [-1.20, 0.86]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.10; share_worse 0.29 |
| other family units / n_items | 63 |
| other family units / n_scenes | 36 |
| other family units / median_ape / R0 | 25.85 [21.38, 29.83] |
| other family units / median_ape / C2 | 32.29 [22.13, 42.35] |
| other family units / median_ape / C1 | 30.40 [18.97, 40.71] |
| other family units / median_ape / T2_C1 | 11.89 [8.69, 13.98] |
| other family units / D1 | -13.96 [-20.73, -9.49]; n 63; n_scenes 36; p 0.0100; median_of_item_diffs -7.47; share_improved 0.70; share_worse 0.29 |
| other family units / D2 | 4.55 [-3.04, 10.88]; n 63; n_scenes 36; p 0.2090; median_of_item_diffs 1.53; share_improved 0.46; share_worse 0.52 |
| other family units / D3 | 6.44 [-0.57, 12.52]; n 63; n_scenes 36; p 0.1393; median_of_item_diffs 2.19; share_improved 0.46; share_worse 0.52 |

### S5

> | S5 | by true volume band (below 10 mL, 10 to 20, 20 to 80, 80 and above) |

The arm scorer's description: by true volume band.

| quantity | value |
|---|---|
| below 10 mL / n_items | 27 |
| below 10 mL / n_scenes | 27 |
| below 10 mL / median_ape / R0 | 859.00 [813.01, 952.97] |
| below 10 mL / median_ape / C2 | 900.23 [804.96, 923.51] |
| below 10 mL / median_ape / C1 | 895.13 [807.71, 961.44] |
| below 10 mL / median_ape / T2_C1 | 9.16 [8.58, 13.15] |
| below 10 mL / D1 | -849.84 [-943.80, -799.51]; n 27; n_scenes 27; p 0.0100; median_of_item_diffs -854.90; share_improved 1.00; share_worse 0.00 |
| below 10 mL / D2 | 36.13 [-79.84, 97.12]; n 27; n_scenes 27; p 0.5970; median_of_item_diffs 14.06; share_improved 0.44; share_worse 0.56 |
| below 10 mL / D3 | 41.24 [-75.43, 97.70]; n 27; n_scenes 27; p 0.5174; median_of_item_diffs 24.27; share_improved 0.41; share_worse 0.59 |
| 10 to 20 mL / n_items | 0 |
| 10 to 20 mL / n_scenes | 0 |
| 20 to 80 mL / n_items | 55 |
| 20 to 80 mL / n_scenes | 36 |
| 20 to 80 mL / median_ape / R0 | 18.54 [13.54, 22.66] |
| 20 to 80 mL / median_ape / C2 | 19.23 [14.09, 23.49] |
| 20 to 80 mL / median_ape / C1 | 17.47 [15.33, 23.16] |
| 20 to 80 mL / median_ape / T2_C1 | 17.47 [15.33, 23.16] |
| 20 to 80 mL / D1 | -1.07 [-4.05, 2.83]; n 55; n_scenes 36; p 0.3483; median_of_item_diffs 0.00; share_improved 0.35; share_worse 0.42 |
| 20 to 80 mL / D2 | -1.07 [-4.05, 2.83]; n 55; n_scenes 36; p 0.3483; median_of_item_diffs 0.00; share_improved 0.35; share_worse 0.42 |
| 20 to 80 mL / D3 | 0.69 [-4.04, 4.85]; n 55; n_scenes 36; p 0.8856; median_of_item_diffs 0.00; share_improved 0.35; share_worse 0.42 |
| 80 mL and above / n_items | 2 |
| 80 mL and above / n_scenes | 2 |
| 80 mL and above / median_ape / R0 | 56.33 [12.66, 100.00] |
| 80 mL and above / median_ape / C2 | 51.11 [2.22, 100.00] |
| 80 mL and above / median_ape / C1 | 50.82 [1.64, 100.00] |
| 80 mL and above / median_ape / T2_C1 | 50.82 [1.64, 100.00] |
| 80 mL and above / D1 | -5.51 [-11.03, 0.00]; n 2; n_scenes 2; p 0.4378; median_of_item_diffs -5.51; share_improved 0.50; share_worse 0.00 |
| 80 mL and above / D2 | -5.51 [-11.03, 0.00]; n 2; n_scenes 2; p 0.4378; median_of_item_diffs -5.51; share_improved 0.50; share_worse 0.00 |
| 80 mL and above / D3 | -5.22 [-10.44, 0.00]; n 2; n_scenes 2; p 0.4378; median_of_item_diffs -5.22; share_improved 0.50; share_worse 0.00 |

### S6

> | S6 | by fresh and seen family, by old-pool mesh, by convexity (cut 0.8411) and by recipe (v1, v2), as the first test's S3 to S6 |

The arm scorer's description: by recipe, old-pool mesh, family freshness, convexity (first test S3 to S6).

| quantity | value |
|---|---|
| fresh families / n_items | 63 |
| fresh families / n_scenes | 36 |
| fresh families / median_ape / R0 | 25.85 [21.38, 29.83] |
| fresh families / median_ape / C2 | 32.29 [22.13, 42.35] |
| fresh families / median_ape / C1 | 30.40 [18.97, 40.71] |
| fresh families / median_ape / T2_C1 | 11.89 [8.69, 13.98] |
| fresh families / D1 | -13.96 [-20.73, -9.49]; n 63; n_scenes 36; p 0.0100; median_of_item_diffs -7.47; share_improved 0.70; share_worse 0.29 |
| fresh families / D2 | 4.55 [-3.04, 10.88]; n 63; n_scenes 36; p 0.2090; median_of_item_diffs 1.53; share_improved 0.46; share_worse 0.52 |
| fresh families / D3 | 6.44 [-0.57, 12.52]; n 63; n_scenes 36; p 0.1393; median_of_item_diffs 2.19; share_improved 0.46; share_worse 0.52 |
| seen families / n_items | 21 |
| seen families / n_scenes | 18 |
| seen families / median_ape / R0 | 100.00 [28.83, 100.00] |
| seen families / median_ape / C2 | 100.00 [27.55, 100.00] |
| seen families / median_ape / C1 | 100.00 [25.67, 100.00] |
| seen families / median_ape / T2_C1 | 100.00 [25.67, 100.00] |
| seen families / D1 | 0.00 [-3.13, 0.00]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.14; share_worse 0.24 |
| seen families / D2 | 0.00 [-3.13, 0.00]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.14; share_worse 0.24 |
| seen families / D3 | 0.00 [-1.20, 0.86]; n 21; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.10; share_worse 0.29 |
| scenes without an old-pool mesh / n_items | 84 |
| scenes without an old-pool mesh / n_scenes | 36 |
| scenes without an old-pool mesh / median_ape / R0 | 29.57 [24.06, 100.00] |
| scenes without an old-pool mesh / median_ape / C2 | 40.53 [26.43, 100.00] |
| scenes without an old-pool mesh / median_ape / C1 | 37.80 [25.64, 100.00] |
| scenes without an old-pool mesh / median_ape / T2_C1 | 14.40 [12.27, 16.66] |
| scenes without an old-pool mesh / D1 | -15.16 [-87.53, -8.74]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| scenes without an old-pool mesh / D2 | 8.24 [-0.02, 10.88]; n 84; n_scenes 36; p 0.8458; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| scenes without an old-pool mesh / D3 | 10.97 [0.00, 12.52]; n 84; n_scenes 36; p 0.8060; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| convex items / n_items | 84 |
| convex items / n_scenes | 36 |
| convex items / median_ape / R0 | 29.57 [24.06, 100.00] |
| convex items / median_ape / C2 | 40.53 [26.43, 100.00] |
| convex items / median_ape / C1 | 37.80 [25.64, 100.00] |
| convex items / median_ape / T2_C1 | 14.40 [12.27, 16.66] |
| convex items / D1 | -15.16 [-87.53, -8.74]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| convex items / D2 | 8.24 [-0.02, 10.88]; n 84; n_scenes 36; p 0.8458; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| convex items / D3 | 10.97 [0.00, 12.52]; n 84; n_scenes 36; p 0.8060; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| concave items / n_items | 0 |
| concave items / n_scenes | 0 |
| recipe v1 / n_items | 84 |
| recipe v1 / n_scenes | 36 |
| recipe v1 / median_ape / R0 | 29.57 [24.06, 100.00] |
| recipe v1 / median_ape / C2 | 40.53 [26.43, 100.00] |
| recipe v1 / median_ape / C1 | 37.80 [25.64, 100.00] |
| recipe v1 / median_ape / T2_C1 | 14.40 [12.27, 16.66] |
| recipe v1 / D1 | -15.16 [-87.53, -8.74]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| recipe v1 / D2 | 8.24 [-0.02, 10.88]; n 84; n_scenes 36; p 0.8458; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| recipe v1 / D3 | 10.97 [0.00, 12.52]; n 84; n_scenes 36; p 0.8060; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |

### S7

> | S7 | by the chain's gate path (carve chosen, plane chosen) |

The arm scorer's description: by the chain's gate path.

| quantity | value |
|---|---|
| carve chosen / n_items | 40 |
| carve chosen / n_scenes | 17 |
| carve chosen / median_ape / R0 | 24.36 [18.41, 29.83] |
| carve chosen / median_ape / C2 | 27.57 [20.84, 42.35] |
| carve chosen / median_ape / C1 | 25.67 [17.75, 40.71] |
| carve chosen / median_ape / T2_C1 | 16.05 [10.44, 17.75] |
| carve chosen / D1 | -8.31 [-16.72, -3.36]; n 40; n_scenes 17; p 0.0199; median_of_item_diffs 0.00; share_improved 0.47; share_worse 0.38 |
| carve chosen / D2 | 1.31 [-1.61, 10.88]; n 40; n_scenes 17; p 0.4179; median_of_item_diffs 2.08; share_improved 0.33; share_worse 0.53 |
| carve chosen / D3 | 3.21 [-1.05, 12.52]; n 40; n_scenes 17; p 0.1791; median_of_item_diffs 1.26; share_improved 0.33; share_worse 0.53 |
| plane chosen / n_items | 42 |
| plane chosen / n_scenes | 18 |
| plane chosen / median_ape / R0 | 100.00 [100.00, 100.00] |
| plane chosen / median_ape / C2 | 100.00 [100.00, 100.00] |
| plane chosen / median_ape / C1 | 100.00 [100.00, 100.00] |
| plane chosen / median_ape / T2_C1 | 13.14 [10.64, 14.67] |
| plane chosen / D1 | -86.86 [-89.36, -85.33]; n 42; n_scenes 18; p 0.0100; median_of_item_diffs -6.52; share_improved 0.67; share_worse 0.19 |
| plane chosen / D2 | 0.00 [0.00, 0.00]; n 42; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.45; share_worse 0.40 |
| plane chosen / D3 | 0.00 [0.00, 0.00]; n 42; n_scenes 18; p 1.0000; median_of_item_diffs 0.00; share_improved 0.43; share_worse 0.43 |

### S8

> | S8 | plates with and without a missed item; extras per plate and their share of the volume, per arm |

The arm scorer's description: plates with and without a missed item; extras and their share of the volume.

| quantity | value |
|---|---|
| plates with a missed item / n_plates | 13 |
| plates with a missed item / absolute_plates / R0 / n_plates | 13 |
| plates with a missed item / absolute_plates / R0 / median_ape | 25.17 [17.40, 36.02] |
| plates with a missed item / absolute_plates / R0 / median_signed | 22.60 |
| plates with a missed item / absolute_plates / R0 / mean_ape | 30.26 |
| plates with a missed item / absolute_plates / C2 / n_plates | 13 |
| plates with a missed item / absolute_plates / C2 / median_ape | 29.07 [15.85, 38.87] |
| plates with a missed item / absolute_plates / C2 / median_signed | 28.74 |
| plates with a missed item / absolute_plates / C2 / mean_ape | 32.61 |
| plates with a missed item / absolute_plates / C1 / n_plates | 13 |
| plates with a missed item / absolute_plates / C1 / median_ape | 28.96 [13.65, 37.18] |
| plates with a missed item / absolute_plates / C1 / median_signed | 26.77 |
| plates with a missed item / absolute_plates / C1 / mean_ape | 31.83 |
| plates with a missed item / absolute_plates / T2_C1 / n_plates | 13 |
| plates with a missed item / absolute_plates / T2_C1 / median_ape | 13.69 [12.10, 31.06] |
| plates with a missed item / absolute_plates / T2_C1 / median_signed | -13.69 |
| plates with a missed item / absolute_plates / T2_C1 / mean_ape | 23.55 |
| plates with a missed item / D5 | -11.48 [-23.21, 8.45]; n 13; n_scenes 13; p 0.1990 |
| plates with a missed item / extras_per_plate_chain | 0.92 |
| plates with a missed item / absorbed_per_plate_chain | 0.00 |
| plates without a missed item / n_plates | 23 |
| plates without a missed item / absolute_plates / R0 / n_plates | 23 |
| plates without a missed item / absolute_plates / R0 / median_ape | 68.29 [57.61, 90.05] |
| plates without a missed item / absolute_plates / R0 / median_signed | 68.29 |
| plates without a missed item / absolute_plates / R0 / mean_ape | 68.23 |
| plates without a missed item / absolute_plates / C2 / n_plates | 23 |
| plates without a missed item / absolute_plates / C2 / median_ape | 70.83 [56.06, 83.14] |
| plates without a missed item / absolute_plates / C2 / median_signed | 70.83 |
| plates without a missed item / absolute_plates / C2 / mean_ape | 70.40 |
| plates without a missed item / absolute_plates / C1 / n_plates | 23 |
| plates without a missed item / absolute_plates / C1 / median_ape | 68.91 [55.17, 85.37] |
| plates without a missed item / absolute_plates / C1 / median_signed | 68.91 |
| plates without a missed item / absolute_plates / C1 / mean_ape | 69.59 |
| plates without a missed item / absolute_plates / T2_C1 / n_plates | 23 |
| plates without a missed item / absolute_plates / T2_C1 / median_ape | 16.79 [11.09, 21.48] |
| plates without a missed item / absolute_plates / T2_C1 / median_signed | 16.79 |
| plates without a missed item / absolute_plates / T2_C1 / mean_ape | 18.13 |
| plates without a missed item / D5 | -51.50 [-73.25, -39.62]; n 23; n_scenes 23; p 0.0100 |
| plates without a missed item / extras_per_plate_chain | 1.00 |
| plates without a missed item / absorbed_per_plate_chain | 0.00 |
| non_row_volume_share_by_arm / R0 / mean_share_of_plate_volume | 0.09 |
| non_row_volume_share_by_arm / R0 / pooled_share | 0.09 |
| non_row_volume_share_by_arm / CV / mean_share_of_plate_volume | 0.10 |
| non_row_volume_share_by_arm / CV / pooled_share | 0.10 |
| non_row_volume_share_by_arm / C2 / mean_share_of_plate_volume | 0.11 |
| non_row_volume_share_by_arm / C2 / pooled_share | 0.10 |
| non_row_volume_share_by_arm / C1 / mean_share_of_plate_volume | 0.11 |
| non_row_volume_share_by_arm / C1 / pooled_share | 0.10 |
| non_row_volume_share_by_arm / T2_C1 / mean_share_of_plate_volume | 0.16 |
| non_row_volume_share_by_arm / T2_C1 / pooled_share | 0.14 |
| non_row_volume_share_by_arm / T2_C2 / mean_share_of_plate_volume | 0.16 |
| non_row_volume_share_by_arm / T2_C2 / pooled_share | 0.14 |
| non_row_volume_share_by_arm / T2_R0 / mean_share_of_plate_volume | 0.14 |
| non_row_volume_share_by_arm / T2_R0 / pooled_share | 0.12 |
| chain_extras / extras_total | 35 |
| chain_extras / absorbed_total | 0 |
| chain_extras / plates | 36 |
| chain_extras / plates_with_an_extra | 35 |

### S9

> | S9 | selection check: BASE on the 20 accepted scenes outside the all-four list against BASE on the 200 (root `s9`); one generator `default_rng(0)`; replicate by replicate, first the draw of the 200 scenes of the list, then the draw of the 20 scenes of `s9` |

The arm scorer's description: selection check: BASE on the accepted scenes outside the all-four list.

| quantity | value |
|---|---|
| status | not run: no root with the role s9 |

### S10

> | S10 | not used |

S10 is not used.

### S11

> | S11 | D1 to D5 on repeat capture 2 and on repeat capture 3 as single captures |

#### S11_rep2

The arm scorer's description: D1 to D5 on repeat capture 2 as a single capture.

| quantity | value |
|---|---|
| n_items | 84 |
| n_scenes | 36 |
| absolute / R0 / n_items | 84 |
| absolute / R0 / n_scenes | 36 |
| absolute / R0 / n_found | 70 |
| absolute / R0 / median_ape | 28.79 [27.29, 100.00] |
| absolute / R0 / median_signed_found | 20.56 [2.31, 25.73] |
| absolute / R0 / missed_share | 0.17 |
| absolute / R0 / share_le_10 | 0.15 |
| absolute / R0 / share_le_20 | 0.27 |
| absolute / R0 / mean_ape | 313.66 |
| absolute / R0 / mean_ape_cap100 | 57.37 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / C2 / n_items | 84 |
| absolute / C2 / n_scenes | 36 |
| absolute / C2 / n_found | 70 |
| absolute / C2 / median_ape | 43.98 [32.14, 100.00] |
| absolute / C2 / median_signed_found | 19.91 [2.03, 35.31] |
| absolute / C2 / missed_share | 0.17 |
| absolute / C2 / share_le_10 | 0.15 |
| absolute / C2 / share_le_20 | 0.27 |
| absolute / C2 / mean_ape | 313.44 |
| absolute / C2 / mean_ape_cap100 | 58.76 |
| absolute / C2 / p90_ape | 969.05 |
| absolute / C1 / n_items | 84 |
| absolute / C1 / n_scenes | 36 |
| absolute / C1 / n_found | 70 |
| absolute / C1 / median_ape | 38.59 [30.25, 100.00] |
| absolute / C1 / median_signed_found | 18.78 [-0.97, 31.13] |
| absolute / C1 / missed_share | 0.17 |
| absolute / C1 / share_le_10 | 0.15 |
| absolute / C1 / share_le_20 | 0.31 |
| absolute / C1 / mean_ape | 309.99 |
| absolute / C1 / mean_ape_cap100 | 57.91 |
| absolute / C1 / p90_ape | 939.09 |
| absolute / T2_C1 / n_items | 84 |
| absolute / T2_C1 / n_scenes | 36 |
| absolute / T2_C1 / n_found | 70 |
| absolute / T2_C1 / median_ape | 16.42 [12.27, 19.87] |
| absolute / T2_C1 / median_signed_found | -4.69 [-11.04, -1.08] |
| absolute / T2_C1 / missed_share | 0.17 |
| absolute / T2_C1 / share_le_10 | 0.33 |
| absolute / T2_C1 / share_le_20 | 0.61 |
| absolute / T2_C1 / mean_ape | 29.20 |
| absolute / T2_C1 / mean_ape_cap100 | 29.20 |
| absolute / T2_C1 / p90_ape | 100.00 |
| D1 | -12.37 [-87.26, -9.06]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -2.09; share_improved 0.56; share_worse 0.27 |
| D2 | 9.79 [0.00, 10.28]; n 84; n_scenes 36; p 0.7960; median_of_item_diffs 0.00; share_improved 0.40; share_worse 0.43 |
| D3 | 15.19 [0.00, 17.47]; n 84; n_scenes 36; p 0.7960; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| D4 | -882.20 [-932.33, -828.50]; n 27; n_scenes 36; B 200; B_eff 200; skipped 0; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -882.85; share_improved 1.00; share_worse 0.00 |
| D5 | -38.39 [-61.04, -17.45]; n 36; n_scenes 36; p 0.0100 |
| absolute_plates / R0 / n_plates | 36 |
| absolute_plates / R0 / median_ape | 51.24 [30.98, 73.13] |
| absolute_plates / R0 / median_signed | 48.89 |
| absolute_plates / R0 / mean_ape | 52.18 |
| absolute_plates / C2 / n_plates | 36 |
| absolute_plates / C2 / median_ape | 55.23 [31.39, 70.62] |
| absolute_plates / C2 / median_signed | 51.65 |
| absolute_plates / C2 / mean_ape | 53.40 |
| absolute_plates / C1 / n_plates | 36 |
| absolute_plates / C1 / median_ape | 53.22 [31.10, 72.37] |
| absolute_plates / C1 / median_signed | 48.62 |
| absolute_plates / C1 / mean_ape | 52.21 |
| absolute_plates / T2_C1 / n_plates | 36 |
| absolute_plates / T2_C1 / median_ape | 12.85 [9.09, 16.54] |
| absolute_plates / T2_C1 / median_signed | 4.60 |
| absolute_plates / T2_C1 / mean_ape | 19.16 |

#### S11_rep3

The arm scorer's description: D1 to D5 on repeat capture 3 as a single capture.

| quantity | value |
|---|---|
| n_items | 84 |
| n_scenes | 36 |
| absolute / R0 / n_items | 84 |
| absolute / R0 / n_scenes | 36 |
| absolute / R0 / n_found | 70 |
| absolute / R0 / median_ape | 28.18 [23.11, 100.00] |
| absolute / R0 / median_signed_found | 15.30 [4.83, 23.95] |
| absolute / R0 / missed_share | 0.17 |
| absolute / R0 / share_le_10 | 0.24 |
| absolute / R0 / share_le_20 | 0.37 |
| absolute / R0 / mean_ape | 311.57 |
| absolute / R0 / mean_ape_cap100 | 55.29 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / C2 / n_items | 84 |
| absolute / C2 / n_scenes | 36 |
| absolute / C2 / n_found | 70 |
| absolute / C2 / median_ape | 39.14 [25.72, 100.00] |
| absolute / C2 / median_signed_found | 15.33 [6.76, 26.88] |
| absolute / C2 / missed_share | 0.17 |
| absolute / C2 / share_le_10 | 0.14 |
| absolute / C2 / share_le_20 | 0.36 |
| absolute / C2 / mean_ape | 305.90 |
| absolute / C2 / mean_ape_cap100 | 56.97 |
| absolute / C2 / p90_ape | 916.59 |
| absolute / C1 / n_items | 84 |
| absolute / C1 / n_scenes | 36 |
| absolute / C1 / n_found | 70 |
| absolute / C1 / median_ape | 33.91 [23.32, 100.00] |
| absolute / C1 / median_signed_found | 14.48 [7.84, 22.95] |
| absolute / C1 / missed_share | 0.17 |
| absolute / C1 / share_le_10 | 0.19 |
| absolute / C1 / share_le_20 | 0.35 |
| absolute / C1 / mean_ape | 308.86 |
| absolute / C1 / mean_ape_cap100 | 56.18 |
| absolute / C1 / p90_ape | 924.49 |
| absolute / T2_C1 / n_items | 84 |
| absolute / T2_C1 / n_scenes | 36 |
| absolute / T2_C1 / n_found | 70 |
| absolute / T2_C1 / median_ape | 14.30 [11.19, 16.35] |
| absolute / T2_C1 / median_signed_found | -3.50 [-8.17, 2.90] |
| absolute / T2_C1 / missed_share | 0.17 |
| absolute / T2_C1 / share_le_10 | 0.37 |
| absolute / T2_C1 / share_le_20 | 0.64 |
| absolute / T2_C1 / mean_ape | 27.48 |
| absolute / T2_C1 / mean_ape_cap100 | 27.48 |
| absolute / T2_C1 / p90_ape | 100.00 |
| D1 | -13.88 [-87.41, -6.93]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -0.15; share_improved 0.50; share_worse 0.33 |
| D2 | 5.74 [-1.04, 9.17]; n 84; n_scenes 36; p 0.8955; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| D3 | 10.96 [-0.10, 13.56]; n 84; n_scenes 36; p 0.8557; median_of_item_diffs 0.00; share_improved 0.35; share_worse 0.49 |
| D4 | -847.74 [-918.89, -778.70]; n 27; n_scenes 36; B 200; B_eff 200; skipped 0; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -851.61; share_improved 1.00; share_worse 0.00 |
| D5 | -26.92 [-51.51, -7.73]; n 36; n_scenes 36; p 0.0100 |
| absolute_plates / R0 / n_plates | 36 |
| absolute_plates / R0 / median_ape | 47.73 [28.39, 72.11] |
| absolute_plates / R0 / median_signed | 42.39 |
| absolute_plates / R0 / mean_ape | 54.57 |
| absolute_plates / C2 / n_plates | 36 |
| absolute_plates / C2 / median_ape | 43.48 [31.70, 79.64] |
| absolute_plates / C2 / median_signed | 40.75 |
| absolute_plates / C2 / mean_ape | 56.36 |
| absolute_plates / C1 / n_plates | 36 |
| absolute_plates / C1 / median_ape | 43.79 [30.87, 73.71] |
| absolute_plates / C1 / median_signed | 40.89 |
| absolute_plates / C1 / mean_ape | 55.87 |
| absolute_plates / T2_C1 / n_plates | 36 |
| absolute_plates / T2_C1 / median_ape | 20.81 [12.96, 25.46] |
| absolute_plates / T2_C1 / median_signed | 2.16 |
| absolute_plates / T2_C1 / mean_ape | 21.56 |

### S12

> | S12 | consensus for every arm, consensus of two captures, spread between captures (the descriptive rows of `docs/VAL_REPEAT.md` 8.4) |

The arm scorer's description: consensus of every arm, of two captures, spread between captures.

| quantity | value |
|---|---|
| median_of_three / R0 / median_ape | 27.75 [20.71, 100.00] |
| median_of_three / R0 / median_signed_consensus_found | 12.49 [3.28, 19.37] |
| median_of_three / R0 / paired_vs_capture_1 | -1.81 [-8.00, 0.00]; n 84; n_scenes 36; p 0.7960 |
| median_of_three / R0 / mean_ape | 310.54 |
| median_of_three / R0 / share_le_10 | 0.29 |
| median_of_three / R0 / share_le_20 | 0.42 |
| median_of_three / R0 / p90_ape | 945.90 |
| median_of_three / R0 / n_items | 84 |
| median_of_three / CV / median_ape | 24.46 [18.68, 100.00] |
| median_of_three / CV / median_signed_consensus_found | 10.68 [5.72, 18.95] |
| median_of_three / CV / paired_vs_capture_1 | -19.02 [-25.15, 0.00]; n 84; n_scenes 36; p 0.8159 |
| median_of_three / CV / mean_ape | 314.45 |
| median_of_three / CV / share_le_10 | 0.21 |
| median_of_three / CV / share_le_20 | 0.46 |
| median_of_three / CV / p90_ape | 956.33 |
| median_of_three / CV / n_items | 84 |
| median_of_three / C2 / median_ape | 30.51 [20.95, 100.00] |
| median_of_three / C2 / median_signed_consensus_found | 8.67 [3.33, 14.51] |
| median_of_three / C2 / paired_vs_capture_1 | -10.03 [-14.20, 0.00]; n 84; n_scenes 36; p 0.8159 |
| median_of_three / C2 / mean_ape | 311.40 |
| median_of_three / C2 / share_le_10 | 0.25 |
| median_of_three / C2 / share_le_20 | 0.42 |
| median_of_three / C2 / p90_ape | 918.83 |
| median_of_three / C2 / n_items | 84 |
| median_of_three / C1 / median_ape | 28.02 [20.35, 100.00] |
| median_of_three / C1 / median_signed_consensus_found | 8.66 [3.01, 12.53] |
| median_of_three / C1 / paired_vs_capture_1 | -9.78 [-13.94, 0.00]; n 84; n_scenes 36; p 0.8259 |
| median_of_three / C1 / mean_ape | 308.11 |
| median_of_three / C1 / share_le_10 | 0.24 |
| median_of_three / C1 / share_le_20 | 0.42 |
| median_of_three / C1 / p90_ape | 927.81 |
| median_of_three / C1 / n_items | 84 |
| median_of_three / T2_C1 / median_ape | 12.22 [9.15, 14.30] |
| median_of_three / T2_C1 / median_signed_consensus_found | -3.57 [-8.37, 0.79] |
| median_of_three / T2_C1 / paired_vs_capture_1 | -2.18 [-4.93, -0.25]; n 84; n_scenes 36; p 0.0398 |
| median_of_three / T2_C1 / mean_ape | 25.89 |
| median_of_three / T2_C1 / share_le_10 | 0.42 |
| median_of_three / T2_C1 / share_le_20 | 0.71 |
| median_of_three / T2_C1 / p90_ape | 100.00 |
| median_of_three / T2_C1 / n_items | 84 |
| median_of_three / T2_C2 / median_ape | 11.40 [9.15, 14.42] |
| median_of_three / T2_C2 / median_signed_consensus_found | -6.60 [-8.92, 0.48] |
| median_of_three / T2_C2 / paired_vs_capture_1 | -2.33 [-5.48, -0.25]; n 84; n_scenes 36; p 0.0398 |
| median_of_three / T2_C2 / mean_ape | 26.31 |
| median_of_three / T2_C2 / share_le_10 | 0.43 |
| median_of_three / T2_C2 / share_le_20 | 0.71 |
| median_of_three / T2_C2 / p90_ape | 100.00 |
| median_of_three / T2_C2 / n_items | 84 |
| median_of_three / T2_R0 / median_ape | 11.62 [8.77, 14.42] |
| median_of_three / T2_R0 / median_signed_consensus_found | -3.55 [-6.31, 1.13] |
| median_of_three / T2_R0 / paired_vs_capture_1 | -1.93 [-5.67, 0.00]; n 84; n_scenes 36; p 0.0796 |
| median_of_three / T2_R0 / mean_ape | 25.55 |
| median_of_three / T2_R0 / share_le_10 | 0.46 |
| median_of_three / T2_R0 / share_le_20 | 0.71 |
| median_of_three / T2_R0 / p90_ape | 100.00 |
| median_of_three / T2_R0 / n_items | 84 |
| mean_of_three / R0 / median_ape | 21.33 [13.70, 100.00] |
| mean_of_three / R0 / median_signed_consensus_found | 8.76 [3.97, 11.34] |
| mean_of_three / R0 / paired_vs_capture_1 | -8.24 [-14.89, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_three / R0 / mean_ape | 309.33 |
| mean_of_three / R0 / share_le_10 | 0.32 |
| mean_of_three / R0 / share_le_20 | 0.49 |
| mean_of_three / R0 / p90_ape | 945.90 |
| mean_of_three / R0 / n_items | 84 |
| mean_of_three / C2 / median_ape | 22.52 [16.41, 100.00] |
| mean_of_three / C2 / median_signed_consensus_found | 7.23 [2.65, 15.72] |
| mean_of_three / C2 / paired_vs_capture_1 | -18.01 [-21.73, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_three / C2 / mean_ape | 308.34 |
| mean_of_three / C2 / share_le_10 | 0.36 |
| mean_of_three / C2 / share_le_20 | 0.48 |
| mean_of_three / C2 / p90_ape | 901.92 |
| mean_of_three / C2 / n_items | 84 |
| mean_of_three / C1 / median_ape | 20.87 [15.24, 100.00] |
| mean_of_three / C1 / median_signed_consensus_found | 6.78 [3.01, 13.68] |
| mean_of_three / C1 / paired_vs_capture_1 | -16.93 [-20.10, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_three / C1 / mean_ape | 308.14 |
| mean_of_three / C1 / share_le_10 | 0.32 |
| mean_of_three / C1 / share_le_20 | 0.46 |
| mean_of_three / C1 / p90_ape | 928.75 |
| mean_of_three / C1 / n_items | 84 |
| mean_of_three / T2_C1 / median_ape | 10.16 [8.58, 13.20] |
| mean_of_three / T2_C1 / median_signed_consensus_found | -3.30 [-7.70, 1.07] |
| mean_of_three / T2_C1 / paired_vs_capture_1 | -4.25 [-6.42, -1.05]; n 84; n_scenes 36; p 0.0100 |
| mean_of_three / T2_C1 / mean_ape | 24.65 |
| mean_of_three / T2_C1 / share_le_10 | 0.50 |
| mean_of_three / T2_C1 / share_le_20 | 0.76 |
| mean_of_three / T2_C1 / p90_ape | 100.00 |
| mean_of_three / T2_C1 / n_items | 84 |
| mean_of_two_1_2 / R0 / median_ape | 26.74 [17.75, 100.00] |
| mean_of_two_1_2 / R0 / median_signed_consensus_found | 13.74 [2.13, 19.13] |
| mean_of_two_1_2 / R0 / paired_vs_capture_1 | -2.83 [-8.69, 0.00]; n 84; n_scenes 36; p 0.8060 |
| mean_of_two_1_2 / R0 / mean_ape | 310.85 |
| mean_of_two_1_2 / R0 / share_le_10 | 0.25 |
| mean_of_two_1_2 / R0 / share_le_20 | 0.43 |
| mean_of_two_1_2 / R0 / p90_ape | 945.90 |
| mean_of_two_1_2 / R0 / n_items | 84 |
| mean_of_two_1_2 / C2 / median_ape | 34.75 [18.87, 100.00] |
| mean_of_two_1_2 / C2 / median_signed_consensus_found | 10.20 [2.81, 19.59] |
| mean_of_two_1_2 / C2 / paired_vs_capture_1 | -5.78 [-17.91, 1.72]; n 84; n_scenes 36; p 0.9154 |
| mean_of_two_1_2 / C2 / mean_ape | 312.81 |
| mean_of_two_1_2 / C2 / share_le_10 | 0.23 |
| mean_of_two_1_2 / C2 / share_le_20 | 0.44 |
| mean_of_two_1_2 / C2 / p90_ape | 938.91 |
| mean_of_two_1_2 / C2 / n_items | 84 |
| mean_of_two_1_2 / C1 / median_ape | 31.05 [19.16, 100.00] |
| mean_of_two_1_2 / C1 / median_signed_consensus_found | 9.78 [2.66, 17.60] |
| mean_of_two_1_2 / C1 / paired_vs_capture_1 | -6.75 [-11.37, 0.66]; n 84; n_scenes 36; p 0.9453 |
| mean_of_two_1_2 / C1 / mean_ape | 310.78 |
| mean_of_two_1_2 / C1 / share_le_10 | 0.21 |
| mean_of_two_1_2 / C1 / share_le_20 | 0.45 |
| mean_of_two_1_2 / C1 / p90_ape | 947.11 |
| mean_of_two_1_2 / C1 / n_items | 84 |
| mean_of_two_1_2 / T2_C1 / median_ape | 12.62 [10.58, 14.45] |
| mean_of_two_1_2 / T2_C1 / median_signed_consensus_found | -4.10 [-8.73, 2.66] |
| mean_of_two_1_2 / T2_C1 / paired_vs_capture_1 | -1.78 [-4.21, 0.09]; n 84; n_scenes 36; p 0.1493 |
| mean_of_two_1_2 / T2_C1 / mean_ape | 26.24 |
| mean_of_two_1_2 / T2_C1 / share_le_10 | 0.39 |
| mean_of_two_1_2 / T2_C1 / share_le_20 | 0.75 |
| mean_of_two_1_2 / T2_C1 / p90_ape | 100.00 |
| mean_of_two_1_2 / T2_C1 / n_items | 84 |
| mean_of_two_1_3 / R0 / median_ape | 24.52 [12.19, 100.00] |
| mean_of_two_1_3 / R0 / median_signed_consensus_found | 8.86 [3.86, 12.51] |
| mean_of_two_1_3 / R0 / paired_vs_capture_1 | -5.04 [-12.19, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_two_1_3 / R0 / mean_ape | 309.06 |
| mean_of_two_1_3 / R0 / share_le_10 | 0.39 |
| mean_of_two_1_3 / R0 / share_le_20 | 0.49 |
| mean_of_two_1_3 / R0 / p90_ape | 945.90 |
| mean_of_two_1_3 / R0 / n_items | 84 |
| mean_of_two_1_3 / C2 / median_ape | 24.10 [15.23, 100.00] |
| mean_of_two_1_3 / C2 / median_signed_consensus_found | 11.58 [6.00, 14.55] |
| mean_of_two_1_3 / C2 / paired_vs_capture_1 | -16.44 [-17.01, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_two_1_3 / C2 / mean_ape | 309.16 |
| mean_of_two_1_3 / C2 / share_le_10 | 0.24 |
| mean_of_two_1_3 / C2 / share_le_20 | 0.48 |
| mean_of_two_1_3 / C2 / p90_ape | 918.17 |
| mean_of_two_1_3 / C2 / n_items | 84 |
| mean_of_two_1_3 / C1 / median_ape | 24.19 [15.80, 100.00] |
| mean_of_two_1_3 / C1 / median_signed_consensus_found | 9.10 [7.09, 12.67] |
| mean_of_two_1_3 / C1 / paired_vs_capture_1 | -13.62 [-15.92, 0.00]; n 84; n_scenes 36; p 0.7960 |
| mean_of_two_1_3 / C1 / mean_ape | 309.80 |
| mean_of_two_1_3 / C1 / share_le_10 | 0.32 |
| mean_of_two_1_3 / C1 / share_le_20 | 0.48 |
| mean_of_two_1_3 / C1 / p90_ape | 942.31 |
| mean_of_two_1_3 / C1 / n_items | 84 |
| mean_of_two_1_3 / T2_C1 / median_ape | 10.73 [8.73, 12.93] |
| mean_of_two_1_3 / T2_C1 / median_signed_consensus_found | -3.53 [-7.47, 2.97] |
| mean_of_two_1_3 / T2_C1 / paired_vs_capture_1 | -3.67 [-6.65, -0.77]; n 84; n_scenes 36; p 0.0100 |
| mean_of_two_1_3 / T2_C1 / mean_ape | 24.97 |
| mean_of_two_1_3 / T2_C1 / share_le_10 | 0.50 |
| mean_of_two_1_3 / T2_C1 / share_le_20 | 0.77 |
| mean_of_two_1_3 / T2_C1 / p90_ape | 100.00 |
| mean_of_two_1_3 / T2_C1 / n_items | 84 |
| spread / R0 / all_items / n | 84 |
| spread / R0 / all_items / sd_pct_median | 3.76 |
| spread / R0 / all_items / sd_pct_rms | 12.38 |
| spread / R0 / all_items / sd_pct_mean | 8.14 |
| spread / R0 / all_items / range_pct_median | 7.02 |
| spread / R0 / all_items / sd_ml_median | 2.21 |
| spread / R0 / all_items / sd_ml_rms | 7.20 |
| spread / R0 / all_items / sd_pct_quantiles / p50 | 3.76 |
| spread / R0 / all_items / sd_pct_quantiles / p75 | 15.97 |
| spread / R0 / all_items / sd_pct_quantiles / p90 | 23.32 |
| spread / R0 / all_items / sd_pct_quantiles / p95 | 24.47 |
| spread / R0 / all_items / sd_pct_quantiles / max | 27.18 |
| spread / R0 / all_items / n_sd_pct_over / 10 | 33 |
| spread / R0 / all_items / n_sd_pct_over / 20 | 14 |
| spread / R0 / all_items / n_sd_pct_over / 30 | 0 |
| spread / R0 / all_items / n_sd_pct_over / 50 | 0 |
| spread / R0 / all_items / top5pct_variance_share | 0.26 |
| spread / R0 / found_in_all_three / n | 70 |
| spread / R0 / found_in_all_three / sd_pct_median | 8.18 |
| spread / R0 / found_in_all_three / sd_pct_rms | 13.56 |
| spread / R0 / found_in_all_three / sd_pct_mean | 9.77 |
| spread / R0 / found_in_all_three / range_pct_median | 15.60 |
| spread / R0 / found_in_all_three / sd_ml_median | 4.80 |
| spread / R0 / found_in_all_three / sd_ml_rms | 7.89 |
| spread / R0 / found_in_all_three / sd_pct_quantiles / p50 | 8.18 |
| spread / R0 / found_in_all_three / sd_pct_quantiles / p75 | 17.20 |
| spread / R0 / found_in_all_three / sd_pct_quantiles / p90 | 23.79 |
| spread / R0 / found_in_all_three / sd_pct_quantiles / p95 | 24.74 |
| spread / R0 / found_in_all_three / sd_pct_quantiles / max | 27.18 |
| spread / R0 / found_in_all_three / n_sd_pct_over / 10 | 33 |
| spread / R0 / found_in_all_three / n_sd_pct_over / 20 | 14 |
| spread / R0 / found_in_all_three / n_sd_pct_over / 30 | 0 |
| spread / R0 / found_in_all_three / n_sd_pct_over / 50 | 0 |
| spread / R0 / found_in_all_three / top5pct_variance_share | 0.21 |
| spread / CV / all_items / n | 84 |
| spread / CV / all_items / sd_pct_median | 19.63 |
| spread / CV / all_items / sd_pct_rms | 66.85 |
| spread / CV / all_items / sd_pct_mean | 41.84 |
| spread / CV / all_items / range_pct_median | 38.50 |
| spread / CV / all_items / sd_ml_median | 5.25 |
| spread / CV / all_items / sd_ml_rms | 8.13 |
| spread / CV / all_items / sd_pct_quantiles / p50 | 19.63 |
| spread / CV / all_items / sd_pct_quantiles / p75 | 61.91 |
| spread / CV / all_items / sd_pct_quantiles / p90 | 128.12 |
| spread / CV / all_items / sd_pct_quantiles / p95 | 160.74 |
| spread / CV / all_items / sd_pct_quantiles / max | 199.02 |
| spread / CV / all_items / n_sd_pct_over / 10 | 59 |
| spread / CV / all_items / n_sd_pct_over / 20 | 42 |
| spread / CV / all_items / n_sd_pct_over / 30 | 28 |
| spread / CV / all_items / n_sd_pct_over / 50 | 23 |
| spread / CV / all_items / top5pct_variance_share | 0.40 |
| spread / CV / found_in_all_three / n | 70 |
| spread / CV / found_in_all_three / sd_pct_median | 24.35 |
| spread / CV / found_in_all_three / sd_pct_rms | 73.23 |
| spread / CV / found_in_all_three / sd_pct_mean | 50.21 |
| spread / CV / found_in_all_three / range_pct_median | 46.21 |
| spread / CV / found_in_all_three / sd_ml_median | 6.54 |
| spread / CV / found_in_all_three / sd_ml_rms | 8.91 |
| spread / CV / found_in_all_three / sd_pct_quantiles / p50 | 24.35 |
| spread / CV / found_in_all_three / sd_pct_quantiles / p75 | 71.35 |
| spread / CV / found_in_all_three / sd_pct_quantiles / p90 | 156.76 |
| spread / CV / found_in_all_three / sd_pct_quantiles / p95 | 162.41 |
| spread / CV / found_in_all_three / sd_pct_quantiles / max | 199.02 |
| spread / CV / found_in_all_three / n_sd_pct_over / 10 | 59 |
| spread / CV / found_in_all_three / n_sd_pct_over / 20 | 42 |
| spread / CV / found_in_all_three / n_sd_pct_over / 30 | 28 |
| spread / CV / found_in_all_three / n_sd_pct_over / 50 | 23 |
| spread / CV / found_in_all_three / top5pct_variance_share | 0.33 |
| spread / C2 / all_items / n | 84 |
| spread / C2 / all_items / sd_pct_median | 23.62 |
| spread / C2 / all_items / sd_pct_rms | 65.36 |
| spread / C2 / all_items / sd_pct_mean | 43.34 |
| spread / C2 / all_items / range_pct_median | 45.35 |
| spread / C2 / all_items / sd_ml_median | 6.03 |
| spread / C2 / all_items / sd_ml_rms | 9.35 |
| spread / C2 / all_items / sd_pct_quantiles / p50 | 23.62 |
| spread / C2 / all_items / sd_pct_quantiles / p75 | 63.94 |
| spread / C2 / all_items / sd_pct_quantiles / p90 | 123.77 |
| spread / C2 / all_items / sd_pct_quantiles / p95 | 140.85 |
| spread / C2 / all_items / sd_pct_quantiles / max | 190.43 |
| spread / C2 / all_items / n_sd_pct_over / 10 | 64 |
| spread / C2 / all_items / n_sd_pct_over / 20 | 48 |
| spread / C2 / all_items / n_sd_pct_over / 30 | 29 |
| spread / C2 / all_items / n_sd_pct_over / 50 | 24 |
| spread / C2 / all_items / top5pct_variance_share | 0.40 |
| spread / C2 / found_in_all_three / n | 70 |
| spread / C2 / found_in_all_three / sd_pct_median | 26.23 |
| spread / C2 / found_in_all_three / sd_pct_rms | 71.60 |
| spread / C2 / found_in_all_three / sd_pct_mean | 52.01 |
| spread / C2 / found_in_all_three / range_pct_median | 51.18 |
| spread / C2 / found_in_all_three / sd_ml_median | 7.90 |
| spread / C2 / found_in_all_three / sd_ml_rms | 10.24 |
| spread / C2 / found_in_all_three / sd_pct_quantiles / p50 | 26.23 |
| spread / C2 / found_in_all_three / sd_pct_quantiles / p75 | 83.24 |
| spread / C2 / found_in_all_three / sd_pct_quantiles / p90 | 127.31 |
| spread / C2 / found_in_all_three / sd_pct_quantiles / p95 | 152.34 |
| spread / C2 / found_in_all_three / sd_pct_quantiles / max | 190.43 |
| spread / C2 / found_in_all_three / n_sd_pct_over / 10 | 64 |
| spread / C2 / found_in_all_three / n_sd_pct_over / 20 | 48 |
| spread / C2 / found_in_all_three / n_sd_pct_over / 30 | 29 |
| spread / C2 / found_in_all_three / n_sd_pct_over / 50 | 24 |
| spread / C2 / found_in_all_three / top5pct_variance_share | 0.34 |
| spread / C1 / all_items / n | 84 |
| spread / C1 / all_items / sd_pct_median | 19.79 |
| spread / C1 / all_items / sd_pct_rms | 51.71 |
| spread / C1 / all_items / sd_pct_mean | 34.81 |
| spread / C1 / all_items / range_pct_median | 38.63 |
| spread / C1 / all_items / sd_ml_median | 4.98 |
| spread / C1 / all_items / sd_ml_rms | 8.27 |
| spread / C1 / all_items / sd_pct_quantiles / p50 | 19.79 |
| spread / C1 / all_items / sd_pct_quantiles / p75 | 54.87 |
| spread / C1 / all_items / sd_pct_quantiles / p90 | 87.25 |
| spread / C1 / all_items / sd_pct_quantiles / p95 | 121.98 |
| spread / C1 / all_items / sd_pct_quantiles / max | 183.45 |
| spread / C1 / all_items / n_sd_pct_over / 10 | 64 |
| spread / C1 / all_items / n_sd_pct_over / 20 | 41 |
| spread / C1 / all_items / n_sd_pct_over / 30 | 25 |
| spread / C1 / all_items / n_sd_pct_over / 50 | 22 |
| spread / C1 / all_items / top5pct_variance_share | 0.44 |
| spread / C1 / found_in_all_three / n | 70 |
| spread / C1 / found_in_all_three / sd_pct_median | 24.12 |
| spread / C1 / found_in_all_three / sd_pct_rms | 56.65 |
| spread / C1 / found_in_all_three / sd_pct_mean | 41.77 |
| spread / C1 / found_in_all_three / range_pct_median | 44.18 |
| spread / C1 / found_in_all_three / sd_ml_median | 6.41 |
| spread / C1 / found_in_all_three / sd_ml_rms | 9.06 |
| spread / C1 / found_in_all_three / sd_pct_quantiles / p50 | 24.12 |
| spread / C1 / found_in_all_three / sd_pct_quantiles / p75 | 64.35 |
| spread / C1 / found_in_all_three / sd_pct_quantiles / p90 | 95.43 |
| spread / C1 / found_in_all_three / sd_pct_quantiles / p95 | 124.63 |
| spread / C1 / found_in_all_three / sd_pct_quantiles / max | 183.45 |
| spread / C1 / found_in_all_three / n_sd_pct_over / 10 | 64 |
| spread / C1 / found_in_all_three / n_sd_pct_over / 20 | 41 |
| spread / C1 / found_in_all_three / n_sd_pct_over / 30 | 25 |
| spread / C1 / found_in_all_three / n_sd_pct_over / 50 | 22 |
| spread / C1 / found_in_all_three / top5pct_variance_share | 0.37 |
| spread / T2_C1 / all_items / n | 84 |
| spread / T2_C1 / all_items / sd_pct_median | 6.06 |
| spread / T2_C1 / all_items / sd_pct_rms | 13.64 |
| spread / T2_C1 / all_items / sd_pct_mean | 9.17 |
| spread / T2_C1 / all_items / range_pct_median | 11.27 |
| spread / T2_C1 / all_items / sd_ml_median | 2.90 |
| spread / T2_C1 / all_items / sd_ml_rms | 7.97 |
| spread / T2_C1 / all_items / sd_pct_quantiles / p50 | 6.06 |
| spread / T2_C1 / all_items / sd_pct_quantiles / p75 | 17.66 |
| spread / T2_C1 / all_items / sd_pct_quantiles / p90 | 24.40 |
| spread / T2_C1 / all_items / sd_pct_quantiles / p95 | 26.48 |
| spread / T2_C1 / all_items / sd_pct_quantiles / max | 29.79 |
| spread / T2_C1 / all_items / n_sd_pct_over / 10 | 37 |
| spread / T2_C1 / all_items / n_sd_pct_over / 20 | 15 |
| spread / T2_C1 / all_items / n_sd_pct_over / 30 | 0 |
| spread / T2_C1 / all_items / n_sd_pct_over / 50 | 0 |
| spread / T2_C1 / all_items / top5pct_variance_share | 0.25 |
| spread / T2_C1 / found_in_all_three / n | 70 |
| spread / T2_C1 / found_in_all_three / sd_pct_median | 11.31 |
| spread / T2_C1 / found_in_all_three / sd_pct_rms | 14.94 |
| spread / T2_C1 / found_in_all_three / sd_pct_mean | 11.01 |
| spread / T2_C1 / found_in_all_three / range_pct_median | 21.71 |
| spread / T2_C1 / found_in_all_three / sd_ml_median | 5.80 |
| spread / T2_C1 / found_in_all_three / sd_ml_rms | 8.73 |
| spread / T2_C1 / found_in_all_three / sd_pct_quantiles / p50 | 11.31 |
| spread / T2_C1 / found_in_all_three / sd_pct_quantiles / p75 | 19.28 |
| spread / T2_C1 / found_in_all_three / sd_pct_quantiles / p90 | 24.55 |
| spread / T2_C1 / found_in_all_three / sd_pct_quantiles / p95 | 26.69 |
| spread / T2_C1 / found_in_all_three / sd_pct_quantiles / max | 29.79 |
| spread / T2_C1 / found_in_all_three / n_sd_pct_over / 10 | 37 |
| spread / T2_C1 / found_in_all_three / n_sd_pct_over / 20 | 15 |
| spread / T2_C1 / found_in_all_three / n_sd_pct_over / 30 | 0 |
| spread / T2_C1 / found_in_all_three / n_sd_pct_over / 50 | 0 |
| spread / T2_C1 / found_in_all_three / top5pct_variance_share | 0.21 |
| spread / T2_C2 / all_items / n | 84 |
| spread / T2_C2 / all_items / sd_pct_median | 5.49 |
| spread / T2_C2 / all_items / sd_pct_rms | 15.19 |
| spread / T2_C2 / all_items / sd_pct_mean | 10.18 |
| spread / T2_C2 / all_items / range_pct_median | 10.49 |
| spread / T2_C2 / all_items / sd_ml_median | 2.89 |
| spread / T2_C2 / all_items / sd_ml_rms | 8.92 |
| spread / T2_C2 / all_items / sd_pct_quantiles / p50 | 5.49 |
| spread / T2_C2 / all_items / sd_pct_quantiles / p75 | 19.97 |
| spread / T2_C2 / all_items / sd_pct_quantiles / p90 | 26.26 |
| spread / T2_C2 / all_items / sd_pct_quantiles / p95 | 29.63 |
| spread / T2_C2 / all_items / sd_pct_quantiles / max | 33.94 |
| spread / T2_C2 / all_items / n_sd_pct_over / 10 | 37 |
| spread / T2_C2 / all_items / n_sd_pct_over / 20 | 21 |
| spread / T2_C2 / all_items / n_sd_pct_over / 30 | 4 |
| spread / T2_C2 / all_items / n_sd_pct_over / 50 | 0 |
| spread / T2_C2 / all_items / top5pct_variance_share | 0.26 |
| spread / T2_C2 / found_in_all_three / n | 70 |
| spread / T2_C2 / found_in_all_three / sd_pct_median | 11.95 |
| spread / T2_C2 / found_in_all_three / sd_pct_rms | 16.64 |
| spread / T2_C2 / found_in_all_three / sd_pct_mean | 12.21 |
| spread / T2_C2 / found_in_all_three / range_pct_median | 22.33 |
| spread / T2_C2 / found_in_all_three / sd_ml_median | 6.23 |
| spread / T2_C2 / found_in_all_three / sd_ml_rms | 9.77 |
| spread / T2_C2 / found_in_all_three / sd_pct_quantiles / p50 | 11.95 |
| spread / T2_C2 / found_in_all_three / sd_pct_quantiles / p75 | 21.72 |
| spread / T2_C2 / found_in_all_three / sd_pct_quantiles / p90 | 29.04 |
| spread / T2_C2 / found_in_all_three / sd_pct_quantiles / p95 | 29.95 |
| spread / T2_C2 / found_in_all_three / sd_pct_quantiles / max | 33.94 |
| spread / T2_C2 / found_in_all_three / n_sd_pct_over / 10 | 37 |
| spread / T2_C2 / found_in_all_three / n_sd_pct_over / 20 | 21 |
| spread / T2_C2 / found_in_all_three / n_sd_pct_over / 30 | 4 |
| spread / T2_C2 / found_in_all_three / n_sd_pct_over / 50 | 0 |
| spread / T2_C2 / found_in_all_three / top5pct_variance_share | 0.21 |
| spread / T2_R0 / all_items / n | 84 |
| spread / T2_R0 / all_items / sd_pct_median | 3.76 |
| spread / T2_R0 / all_items / sd_pct_rms | 12.38 |
| spread / T2_R0 / all_items / sd_pct_mean | 8.14 |
| spread / T2_R0 / all_items / range_pct_median | 7.02 |
| spread / T2_R0 / all_items / sd_ml_median | 2.21 |
| spread / T2_R0 / all_items / sd_ml_rms | 7.20 |
| spread / T2_R0 / all_items / sd_pct_quantiles / p50 | 3.76 |
| spread / T2_R0 / all_items / sd_pct_quantiles / p75 | 15.97 |
| spread / T2_R0 / all_items / sd_pct_quantiles / p90 | 23.32 |
| spread / T2_R0 / all_items / sd_pct_quantiles / p95 | 24.47 |
| spread / T2_R0 / all_items / sd_pct_quantiles / max | 27.18 |
| spread / T2_R0 / all_items / n_sd_pct_over / 10 | 33 |
| spread / T2_R0 / all_items / n_sd_pct_over / 20 | 14 |
| spread / T2_R0 / all_items / n_sd_pct_over / 30 | 0 |
| spread / T2_R0 / all_items / n_sd_pct_over / 50 | 0 |
| spread / T2_R0 / all_items / top5pct_variance_share | 0.26 |
| spread / T2_R0 / found_in_all_three / n | 70 |
| spread / T2_R0 / found_in_all_three / sd_pct_median | 8.18 |
| spread / T2_R0 / found_in_all_three / sd_pct_rms | 13.56 |
| spread / T2_R0 / found_in_all_three / sd_pct_mean | 9.77 |
| spread / T2_R0 / found_in_all_three / range_pct_median | 15.60 |
| spread / T2_R0 / found_in_all_three / sd_ml_median | 4.80 |
| spread / T2_R0 / found_in_all_three / sd_ml_rms | 7.89 |
| spread / T2_R0 / found_in_all_three / sd_pct_quantiles / p50 | 8.18 |
| spread / T2_R0 / found_in_all_three / sd_pct_quantiles / p75 | 17.20 |
| spread / T2_R0 / found_in_all_three / sd_pct_quantiles / p90 | 23.79 |
| spread / T2_R0 / found_in_all_three / sd_pct_quantiles / p95 | 24.74 |
| spread / T2_R0 / found_in_all_three / sd_pct_quantiles / max | 27.18 |
| spread / T2_R0 / found_in_all_three / n_sd_pct_over / 10 | 33 |
| spread / T2_R0 / found_in_all_three / n_sd_pct_over / 20 | 14 |
| spread / T2_R0 / found_in_all_three / n_sd_pct_over / 30 | 0 |
| spread / T2_R0 / found_in_all_three / n_sd_pct_over / 50 | 0 |
| spread / T2_R0 / found_in_all_three / top5pct_variance_share | 0.21 |

### S12b

> | S12b | D6 and D9 for the items found in all three captures |

The arm scorer's description: D6 and D9 for the items found in all three captures.

| quantity | value |
|---|---|
| D6 | -2.36 [-4.01, 0.00]; n 70; n_scenes 35; p 0.0697; n_items_found_in_all_three 70; n_items 84 |
| D9 | -3.00 [-10.35, -0.09]; n 70; n_scenes 35; p 0.0498; n_items_found_in_all_three 70; n_items 84 |

### S13

> | S13 | the analysis without the plates on which the fallback of 2.2 was used |

The arm scorer's description: D1 to D5 without the plates on which the fallback was used.

| quantity | value |
|---|---|
| n_items | 84 |
| n_scenes | 36 |
| absolute / R0 / n_items | 84 |
| absolute / R0 / n_scenes | 36 |
| absolute / R0 / n_found | 70 |
| absolute / R0 / median_ape | 29.57 [24.06, 100.00] |
| absolute / R0 / median_signed_found | 18.21 [8.80, 23.89] |
| absolute / R0 / missed_share | 0.17 |
| absolute / R0 / share_le_10 | 0.20 |
| absolute / R0 / share_le_20 | 0.35 |
| absolute / R0 / mean_ape | 312.19 |
| absolute / R0 / mean_ape_cap100 | 55.91 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / C2 / n_items | 84 |
| absolute / C2 / n_scenes | 36 |
| absolute / C2 / n_found | 70 |
| absolute / C2 / median_ape | 40.53 [26.43, 100.00] |
| absolute / C2 / median_signed_found | 14.91 [9.02, 22.44] |
| absolute / C2 / missed_share | 0.17 |
| absolute / C2 / share_le_10 | 0.18 |
| absolute / C2 / share_le_20 | 0.36 |
| absolute / C2 / mean_ape | 318.14 |
| absolute / C2 / mean_ape_cap100 | 57.09 |
| absolute / C2 / p90_ape | 949.09 |
| absolute / C1 / n_items | 84 |
| absolute / C1 / n_scenes | 36 |
| absolute / C1 / n_found | 70 |
| absolute / C1 / median_ape | 37.80 [25.64, 100.00] |
| absolute / C1 / median_signed_found | 15.62 [6.83, 21.01] |
| absolute / C1 / missed_share | 0.17 |
| absolute / C1 / share_le_10 | 0.17 |
| absolute / C1 / share_le_20 | 0.38 |
| absolute / C1 / mean_ape | 316.05 |
| absolute / C1 / mean_ape_cap100 | 56.46 |
| absolute / C1 / p90_ape | 963.17 |
| absolute / T2_C1 / n_items | 84 |
| absolute / T2_C1 / n_scenes | 36 |
| absolute / T2_C1 / n_found | 70 |
| absolute / T2_C1 / median_ape | 14.40 [12.27, 16.66] |
| absolute / T2_C1 / median_signed_found | -2.11 [-8.63, 3.26] |
| absolute / T2_C1 / missed_share | 0.17 |
| absolute / T2_C1 / share_le_10 | 0.35 |
| absolute / T2_C1 / share_le_20 | 0.68 |
| absolute / T2_C1 / mean_ape | 27.76 |
| absolute / T2_C1 / mean_ape_cap100 | 27.76 |
| absolute / T2_C1 / p90_ape | 100.00 |
| D1 | -15.16 [-87.53, -8.74]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| D2 | 8.24 [-0.02, 10.88]; n 84; n_scenes 36; p 0.8458; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| D3 | 10.97 [0.00, 12.52]; n 84; n_scenes 36; p 0.8060; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| D4 | -885.96 [-954.47, -800.15]; n 27; n_scenes 36; B 200; B_eff 200; skipped 0; p 0.0100; n_changed_found 27; n_changed_scenes 27; frame all_scenes; median_of_item_diffs -885.96; share_improved 1.00; share_worse 0.00 |
| D5 | -32.38 [-54.13, -10.88]; n 36; n_scenes 36; p 0.0100 |
| absolute_plates / R0 / n_plates | 36 |
| absolute_plates / R0 / median_ape | 48.19 [26.70, 66.53] |
| absolute_plates / R0 / median_signed | 42.93 |
| absolute_plates / R0 / mean_ape | 54.52 |
| absolute_plates / C2 / n_plates | 36 |
| absolute_plates / C2 / median_ape | 44.61 [33.63, 75.29] |
| absolute_plates / C2 / median_signed | 41.38 |
| absolute_plates / C2 / mean_ape | 56.76 |
| absolute_plates / C1 / n_plates | 36 |
| absolute_plates / C1 / median_ape | 43.65 [32.33, 71.73] |
| absolute_plates / C1 / median_signed | 39.48 |
| absolute_plates / C1 / mean_ape | 55.96 |
| absolute_plates / T2_C1 / n_plates | 36 |
| absolute_plates / T2_C1 / median_ape | 15.81 [12.10, 18.11] |
| absolute_plates / T2_C1 / median_signed | 1.86 |
| absolute_plates / T2_C1 / mean_ape | 20.09 |
| plates_left_out | none |

### S14

> | S14 | run-to-run floor: BASE on the identical stock scans in the roots `main`, `rep2`, `rep3` |

The arm scorer's description: run-to-run floor: BASE on the identical stock scans of main, rep2, rep3.

| quantity | value |
|---|---|
| absolute / main | 35.52 [27.44, 100.00]; n_items 84 |
| absolute / rep2 | 34.50 [27.54, 100.00]; n_items 84 |
| absolute / rep3 | 34.31 [23.49, 100.00]; n_items 84 |
| paired / rep2 - main | -1.02 [-5.22, 2.80]; n 84; n_scenes 36; p 1.0000; share_identical_V_hat 0.49 |
| paired / rep3 - main | -1.21 [-7.46, 3.13]; n 84; n_scenes 36; p 1.0000; share_identical_V_hat 0.49 |
| paired / rep3 - rep2 | -0.19 [-7.90, 4.92]; n 84; n_scenes 36; p 1.0000; share_identical_V_hat 0.49 |

### S15

> | S15 | mean error, 90th percentile, share within 10 and 20 %, for D1 to D3 |

The arm scorer's description: mean error, 90th percentile, shares within 10 and 20 % for D1 to D3.

| quantity | value |
|---|---|
| absolute / R0 / share_le_10 | 0.20 |
| absolute / R0 / share_le_20 | 0.35 |
| absolute / R0 / mean_ape | 312.19 |
| absolute / R0 / mean_ape_cap100 | 55.91 |
| absolute / R0 / p90_ape | 945.90 |
| absolute / CV / share_le_10 | 0.19 |
| absolute / CV / share_le_20 | 0.37 |
| absolute / CV / mean_ape | 313.84 |
| absolute / CV / mean_ape_cap100 | 56.57 |
| absolute / CV / p90_ape | 981.56 |
| absolute / C2 / share_le_10 | 0.18 |
| absolute / C2 / share_le_20 | 0.36 |
| absolute / C2 / mean_ape | 318.14 |
| absolute / C2 / mean_ape_cap100 | 57.09 |
| absolute / C2 / p90_ape | 949.09 |
| absolute / C1 / share_le_10 | 0.17 |
| absolute / C1 / share_le_20 | 0.38 |
| absolute / C1 / mean_ape | 316.05 |
| absolute / C1 / mean_ape_cap100 | 56.46 |
| absolute / C1 / p90_ape | 963.17 |
| absolute / T2_C1 / share_le_10 | 0.35 |
| absolute / T2_C1 / share_le_20 | 0.68 |
| absolute / T2_C1 / mean_ape | 27.76 |
| absolute / T2_C1 / mean_ape_cap100 | 27.76 |
| absolute / T2_C1 / p90_ape | 100.00 |
| absolute / T2_C2 / share_le_10 | 0.36 |
| absolute / T2_C2 / share_le_20 | 0.65 |
| absolute / T2_C2 / mean_ape | 28.39 |
| absolute / T2_C2 / mean_ape_cap100 | 28.39 |
| absolute / T2_C2 / p90_ape | 100.00 |
| absolute / T2_R0 / share_le_10 | 0.38 |
| absolute / T2_R0 / share_le_20 | 0.64 |
| absolute / T2_R0 / mean_ape | 27.21 |
| absolute / T2_R0 / mean_ape_cap100 | 27.21 |
| absolute / T2_R0 / p90_ape | 100.00 |
| paired / D1 / mean | -284.43 [-336.29, -229.91]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| paired / D1 / p90 | -845.90 [-952.39, -739.61]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| paired / D1 / share_le_10 | 0.14 [0.02, 0.26]; n 84; n_scenes 36; p 0.0398; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| paired / D1 / share_le_20 | 0.33 [0.26, 0.43]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -1.87; share_improved 0.56; share_worse 0.27 |
| paired / D2 / mean | 3.86 [-4.05, 14.41]; n 84; n_scenes 36; p 0.3881; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| paired / D2 / p90 | 17.27 [-46.76, 90.33]; n 84; n_scenes 36; p 0.4279; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| paired / D2 / share_le_10 | -0.04 [-0.13, 0.07]; n 84; n_scenes 36; p 0.6269; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| paired / D2 / share_le_20 | 0.04 [0.00, 0.09]; n 84; n_scenes 36; p 0.1791; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| paired / D3 / mean | 5.95 [-4.11, 17.84]; n 84; n_scenes 36; p 0.2687; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| paired / D3 / p90 | 3.19 [-62.66, 107.59]; n 84; n_scenes 36; p 0.6866; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| paired / D3 / share_le_10 | -0.02 [-0.13, 0.09]; n 84; n_scenes 36; p 0.7861; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |
| paired / D3 / share_le_20 | 0.01 [-0.06, 0.09]; n 84; n_scenes 36; p 0.8159; median_of_item_diffs 0.00; share_improved 0.37; share_worse 0.46 |

### S16

> | S16 | the registered intervals at 100 further seeds (count that exclude 0, range of the ends) |

The arm scorer's description: the registered intervals at 100 further seeds.

| quantity | value |
|---|---|
| seeds | 20270001, 20270002, 2 |
| label_of_record | seed 0 (the registered run); S16 changes no label (5) |
| contrasts / D1 / n_seeds | 2 |
| contrasts / D1 / n_exclude_0 | 2 |
| contrasts / D1 / n_upper_below_0 | 2 |
| contrasts / D1 / lo_range | -87.30, -87.27 |
| contrasts / D1 / hi_range | -8.96, -8.72 |
| contrasts / D1 / registered_interval | -15.16 [-87.53, -8.74] |
| contrasts / D2 / n_seeds | 2 |
| contrasts / D2 / n_exclude_0 | 0 |
| contrasts / D2 / n_upper_below_0 | 0 |
| contrasts / D2 / lo_range | -1.50, -0.94 |
| contrasts / D2 / hi_range | 10.88, 10.88 |
| contrasts / D2 / registered_interval | 8.24 [-0.02, 10.88] |
| contrasts / D3 / n_seeds | 2 |
| contrasts / D3 / n_exclude_0 | 0 |
| contrasts / D3 / n_upper_below_0 | 0 |
| contrasts / D3 / lo_range | 0.00, 0.00 |
| contrasts / D3 / hi_range | 12.52, 12.52 |
| contrasts / D3 / registered_interval | 10.97 [0.00, 12.52] |
| contrasts / D4 / n_seeds | 2 |
| contrasts / D4 / n_exclude_0 | 2 |
| contrasts / D4 / n_upper_below_0 | 2 |
| contrasts / D4 / lo_range | -952.82, -940.56 |
| contrasts / D4 / hi_range | -796.04, -795.39 |
| contrasts / D4 / registered_interval | -885.96 [-954.47, -800.15] |
| contrasts / D5 / n_seeds | 2 |
| contrasts / D5 / n_exclude_0 | 2 |
| contrasts / D5 / n_upper_below_0 | 2 |
| contrasts / D5 / lo_range | -53.42, -51.92 |
| contrasts / D5 / hi_range | -12.69, -12.58 |
| contrasts / D5 / registered_interval | -32.38 [-54.13, -10.88] |
| contrasts / D6 / n_seeds | 2 |
| contrasts / D6 / n_exclude_0 | 2 |
| contrasts / D6 / n_upper_below_0 | 2 |
| contrasts / D6 / lo_range | -4.90, -4.40 |
| contrasts / D6 / hi_range | -0.40, -0.20 |
| contrasts / D6 / registered_interval | -2.18 [-4.93, -0.25] |
| contrasts / D9 / n_seeds | 2 |
| contrasts / D9 / n_exclude_0 | 0 |
| contrasts / D9 / n_upper_below_0 | 0 |
| contrasts / D9 / lo_range | -7.78, -7.08 |
| contrasts / D9 / hi_range | 0.00, 0.00 |
| contrasts / D9 / registered_interval | -1.81 [-8.00, 0.00] |

### S17

> | S17 | calories by volume arm, descriptive: D8 (path K) and D8e (path E) for C1, C2, T2(C1), T2(C2); the calorie terms of `docs/CONFIRM_ANATOMY.md` section 4 per arm; the conversion factor (mass volume over reported volume) by gate path; the number of names priced differently between roots |

The arm scorer's description: calories by volume arm: D8, D8e, calorie terms, conversion factor by gate path, names priced differently.

| quantity | value |
|---|---|
| readouts / main / n_plates_pop | 35 |
| readouts / main / thin_cap_items_pop / T2_C1 | 27 |
| readouts / main / thin_cap_items_pop / T2_C2 | 27 |
| readouts / main / plates / K / R0 / n_plates | 35 |
| readouts / main / plates / K / R0 / median_ape | 101.42 |
| readouts / main / plates / K / R0 / lo | 79.15 |
| readouts / main / plates / K / R0 / hi | 125.80 |
| readouts / main / plates / K / R0 / signed_median | 101.42 |
| readouts / main / plates / K / R0 / mean_ape | 113.31 |
| readouts / main / plates / K / R0 / share_within | 0.00 |
| readouts / main / plates / K / C1 / n_plates | 35 |
| readouts / main / plates / K / C1 / median_ape | 99.20 |
| readouts / main / plates / K / C1 / lo | 77.58 |
| readouts / main / plates / K / C1 / hi | 123.23 |
| readouts / main / plates / K / C1 / signed_median | 99.20 |
| readouts / main / plates / K / C1 / mean_ape | 115.03 |
| readouts / main / plates / K / C1 / share_within | 0.00 |
| readouts / main / plates / K / C1 / diff_R0 / diff | -2.22 |
| readouts / main / plates / K / C1 / diff_R0 / lo | -13.18 |
| readouts / main / plates / K / C1 / diff_R0 / hi | 14.17 |
| readouts / main / plates / K / C2 / n_plates | 35 |
| readouts / main / plates / K / C2 / median_ape | 102.46 |
| readouts / main / plates / K / C2 / lo | 83.63 |
| readouts / main / plates / K / C2 / hi | 121.35 |
| readouts / main / plates / K / C2 / signed_median | 102.46 |
| readouts / main / plates / K / C2 / mean_ape | 115.83 |
| readouts / main / plates / K / C2 / share_within | 0.00 |
| readouts / main / plates / K / C2 / diff_R0 / diff | 1.05 |
| readouts / main / plates / K / C2 / diff_R0 / lo | -11.57 |
| readouts / main / plates / K / C2 / diff_R0 / hi | 13.48 |
| readouts / main / plates / K / T2_C1 / n_plates | 35 |
| readouts / main / plates / K / T2_C1 / median_ape | 31.53 |
| readouts / main / plates / K / T2_C1 / lo | 20.33 |
| readouts / main / plates / K / T2_C1 / hi | 37.08 |
| readouts / main / plates / K / T2_C1 / signed_median | -31.53 |
| readouts / main / plates / K / T2_C1 / mean_ape | 30.58 |
| readouts / main / plates / K / T2_C1 / share_within | 34.29 |
| readouts / main / plates / K / T2_C1 / diff_R0 / diff | -69.88 |
| readouts / main / plates / K / T2_C1 / diff_R0 / lo | -101.00 |
| readouts / main / plates / K / T2_C1 / diff_R0 / hi | -43.17 |
| readouts / main / plates / K / T2_C2 / n_plates | 35 |
| readouts / main / plates / K / T2_C2 / median_ape | 31.88 |
| readouts / main / plates / K / T2_C2 / lo | 19.93 |
| readouts / main / plates / K / T2_C2 / hi | 37.39 |
| readouts / main / plates / K / T2_C2 / signed_median | -31.88 |
| readouts / main / plates / K / T2_C2 / mean_ape | 30.57 |
| readouts / main / plates / K / T2_C2 / share_within | 37.14 |
| readouts / main / plates / K / T2_C2 / diff_R0 / diff | -69.53 |
| readouts / main / plates / K / T2_C2 / diff_R0 / lo | -101.03 |
| readouts / main / plates / K / T2_C2 / diff_R0 / hi | -44.21 |
| readouts / main / plates / E / R0 / n_plates | 35 |
| readouts / main / plates / E / R0 / median_ape | 38.82 |
| readouts / main / plates / E / R0 / lo | 22.16 |
| readouts / main / plates / E / R0 / hi | 57.09 |
| readouts / main / plates / E / R0 / signed_median | 38.82 |
| readouts / main / plates / E / R0 / mean_ape | 46.84 |
| readouts / main / plates / E / R0 / share_within | 28.57 |
| readouts / main / plates / E / C1 / n_plates | 35 |
| readouts / main / plates / E / C1 / median_ape | 32.92 |
| readouts / main / plates / E / C1 / lo | 25.80 |
| readouts / main / plates / E / C1 / hi | 56.18 |
| readouts / main / plates / E / C1 / signed_median | 32.92 |
| readouts / main / plates / E / C1 / mean_ape | 47.54 |
| readouts / main / plates / E / C1 / share_within | 28.57 |
| readouts / main / plates / E / C1 / diff_R0 / diff | -5.90 |
| readouts / main / plates / E / C1 / diff_R0 / lo | -11.15 |
| readouts / main / plates / E / C1 / diff_R0 / hi | 6.42 |
| readouts / main / plates / E / C2 / n_plates | 35 |
| readouts / main / plates / E / C2 / median_ape | 36.41 |
| readouts / main / plates / E / C2 / lo | 27.86 |
| readouts / main / plates / E / C2 / hi | 61.32 |
| readouts / main / plates / E / C2 / signed_median | 36.41 |
| readouts / main / plates / E / C2 / mean_ape | 48.21 |
| readouts / main / plates / E / C2 / share_within | 28.57 |
| readouts / main / plates / E / C2 / diff_R0 / diff | -2.41 |
| readouts / main / plates / E / C2 / diff_R0 / lo | -14.70 |
| readouts / main / plates / E / C2 / diff_R0 / hi | 7.22 |
| readouts / main / plates / E / T2_C1 / n_plates | 35 |
| readouts / main / plates / E / T2_C1 / median_ape | 15.55 |
| readouts / main / plates / E / T2_C1 / lo | 9.95 |
| readouts / main / plates / E / T2_C1 / hi | 19.88 |
| readouts / main / plates / E / T2_C1 / signed_median | -6.38 |
| readouts / main / plates / E / T2_C1 / mean_ape | 17.00 |
| readouts / main / plates / E / T2_C1 / share_within | 68.57 |
| readouts / main / plates / E / T2_C1 / diff_R0 / diff | -23.27 |
| readouts / main / plates / E / T2_C1 / diff_R0 / lo | -44.19 |
| readouts / main / plates / E / T2_C1 / diff_R0 / hi | -6.60 |
| readouts / main / plates / E / T2_C2 / n_plates | 35 |
| readouts / main / plates / E / T2_C2 / median_ape | 17.07 |
| readouts / main / plates / E / T2_C2 / lo | 11.25 |
| readouts / main / plates / E / T2_C2 / hi | 22.47 |
| readouts / main / plates / E / T2_C2 / signed_median | -7.53 |
| readouts / main / plates / E / T2_C2 / mean_ape | 17.96 |
| readouts / main / plates / E / T2_C2 / share_within | 62.86 |
| readouts / main / plates / E / T2_C2 / diff_R0 / diff | -21.75 |
| readouts / main / plates / E / T2_C2 / diff_R0 / lo | -41.72 |
| readouts / main / plates / E / T2_C2 / diff_R0 / hi | -5.69 |
| readouts / main / terms / K / R0 / V / median | 48.42 |
| readouts / main / terms / K / R0 / V / lo | 41.77 |
| readouts / main / terms / K / R0 / V / hi | 54.99 |
| readouts / main / terms / K / R0 / V / mean | 47.04 |
| readouts / main / terms / K / R0 / R / median | -20.98 |
| readouts / main / terms / K / R0 / R / lo | -24.33 |
| readouts / main / terms / K / R0 / R / hi | -18.18 |
| readouts / main / terms / K / R0 / R / mean | -26.54 |
| readouts / main / terms / K / R0 / R_exact / median | -20.98 |
| readouts / main / terms / K / R0 / R_exact / lo | -24.33 |
| readouts / main / terms / K / R0 / R_exact / hi | -18.18 |
| readouts / main / terms / K / R0 / R_exact / mean | -26.54 |
| readouts / main / terms / K / R0 / R_other / median | 0.00 |
| readouts / main / terms / K / R0 / R_other / lo | 0.00 |
| readouts / main / terms / K / R0 / R_other / hi | 0.00 |
| readouts / main / terms / K / R0 / R_other / mean | 0.00 |
| readouts / main / terms / K / R0 / X / median | 78.18 |
| readouts / main / terms / K / R0 / X / lo | 68.14 |
| readouts / main / terms / K / R0 / X / hi | 90.81 |
| readouts / main / terms / K / R0 / X / mean | 70.26 |
| readouts / main / terms / K / R0 / M / median | 0.00 |
| readouts / main / terms / K / R0 / M / lo | -0.37 |
| readouts / main / terms / K / R0 / M / hi | 0.00 |
| readouts / main / terms / K / R0 / M / mean | -9.56 |
| readouts / main / terms / K / R0 / E / median | 6.78 |
| readouts / main / terms / K / R0 / E / lo | 6.05 |
| readouts / main / terms / K / R0 / E / hi | 7.43 |
| readouts / main / terms / K / R0 / E / mean | 6.94 |
| readouts / main / terms / K / R0 / e / median | 101.42 |
| readouts / main / terms / K / R0 / e / lo | 79.15 |
| readouts / main / terms / K / R0 / e / hi | 125.80 |
| readouts / main / terms / K / R0 / e / mean | 88.15 |
| readouts / main / terms / K / R0 / closure_max_abs | 0.00 |
| readouts / main / terms / K / R0 / undefined_r | 0 |
| readouts / main / terms / K / CV / V / median | 46.00 |
| readouts / main / terms / K / CV / V / lo | 39.06 |
| readouts / main / terms / K / CV / V / hi | 52.74 |
| readouts / main / terms / K / CV / V / mean | 46.49 |
| readouts / main / terms / K / CV / R / median | -20.98 |
| readouts / main / terms / K / CV / R / lo | -24.33 |
| readouts / main / terms / K / CV / R / hi | -18.18 |
| readouts / main / terms / K / CV / R / mean | -26.54 |
| readouts / main / terms / K / CV / R_exact / median | -20.98 |
| readouts / main / terms / K / CV / R_exact / lo | -24.33 |
| readouts / main / terms / K / CV / R_exact / hi | -18.18 |
| readouts / main / terms / K / CV / R_exact / mean | -26.54 |
| readouts / main / terms / K / CV / R_other / median | 0.00 |
| readouts / main / terms / K / CV / R_other / lo | 0.00 |
| readouts / main / terms / K / CV / R_other / hi | 0.00 |
| readouts / main / terms / K / CV / R_other / mean | 0.00 |
| readouts / main / terms / K / CV / X / median | 80.55 |
| readouts / main / terms / K / CV / X / lo | 68.45 |
| readouts / main / terms / K / CV / X / hi | 90.09 |
| readouts / main / terms / K / CV / X / mean | 70.74 |
| readouts / main / terms / K / CV / M / median | 0.00 |
| readouts / main / terms / K / CV / M / lo | -0.37 |
| readouts / main / terms / K / CV / M / hi | 0.00 |
| readouts / main / terms / K / CV / M / mean | -9.56 |
| readouts / main / terms / K / CV / E / median | 7.46 |
| readouts / main / terms / K / CV / E / lo | 6.66 |
| readouts / main / terms / K / CV / E / hi | 8.17 |
| readouts / main / terms / K / CV / E / mean | 7.64 |
| readouts / main / terms / K / CV / e / median | 102.89 |
| readouts / main / terms / K / CV / e / lo | 77.50 |
| readouts / main / terms / K / CV / e / hi | 129.36 |
| readouts / main / terms / K / CV / e / mean | 88.77 |
| readouts / main / terms / K / CV / closure_max_abs | 0.00 |
| readouts / main / terms / K / CV / undefined_r | 0 |
| readouts / main / terms / K / C2 / V / median | 49.41 |
| readouts / main / terms / K / C2 / V / lo | 38.96 |
| readouts / main / terms / K / C2 / V / hi | 57.32 |
| readouts / main / terms / K / C2 / V / mean | 46.24 |
| readouts / main / terms / K / C2 / R / median | -20.98 |
| readouts / main / terms / K / C2 / R / lo | -24.33 |
| readouts / main / terms / K / C2 / R / hi | -18.18 |
| readouts / main / terms / K / C2 / R / mean | -26.54 |
| readouts / main / terms / K / C2 / R_exact / median | -20.98 |
| readouts / main / terms / K / C2 / R_exact / lo | -24.33 |
| readouts / main / terms / K / C2 / R_exact / hi | -18.18 |
| readouts / main / terms / K / C2 / R_exact / mean | -26.54 |
| readouts / main / terms / K / C2 / R_other / median | 0.00 |
| readouts / main / terms / K / C2 / R_other / lo | 0.00 |
| readouts / main / terms / K / C2 / R_other / hi | 0.00 |
| readouts / main / terms / K / C2 / R_other / mean | 0.00 |
| readouts / main / terms / K / C2 / X / median | 81.12 |
| readouts / main / terms / K / C2 / X / lo | 68.17 |
| readouts / main / terms / K / C2 / X / hi | 89.28 |
| readouts / main / terms / K / C2 / X / mean | 72.28 |
| readouts / main / terms / K / C2 / M / median | 0.00 |
| readouts / main / terms / K / C2 / M / lo | -0.37 |
| readouts / main / terms / K / C2 / M / hi | 0.00 |
| readouts / main / terms / K / C2 / M / mean | -9.56 |
| readouts / main / terms / K / C2 / E / median | 8.13 |
| readouts / main / terms / K / C2 / E / lo | 7.27 |
| readouts / main / terms / K / C2 / E / hi | 8.92 |
| readouts / main / terms / K / C2 / E / mean | 8.33 |
| readouts / main / terms / K / C2 / e / median | 102.46 |
| readouts / main / terms / K / C2 / e / lo | 83.63 |
| readouts / main / terms / K / C2 / e / hi | 121.35 |
| readouts / main / terms / K / C2 / e / mean | 90.76 |
| readouts / main / terms / K / C2 / closure_max_abs | 0.00 |
| readouts / main / terms / K / C2 / undefined_r | 0 |
| readouts / main / terms / K / C1 / V / median | 48.57 |
| readouts / main / terms / K / C1 / V / lo | 41.74 |
| readouts / main / terms / K / C1 / V / hi | 52.81 |
| readouts / main / terms / K / C1 / V / mean | 46.01 |
| readouts / main / terms / K / C1 / R / median | -20.98 |
| readouts / main / terms / K / C1 / R / lo | -24.33 |
| readouts / main / terms / K / C1 / R / hi | -18.18 |
| readouts / main / terms / K / C1 / R / mean | -26.54 |
| readouts / main / terms / K / C1 / R_exact / median | -20.98 |
| readouts / main / terms / K / C1 / R_exact / lo | -24.33 |
| readouts / main / terms / K / C1 / R_exact / hi | -18.18 |
| readouts / main / terms / K / C1 / R_exact / mean | -26.54 |
| readouts / main / terms / K / C1 / R_other / median | 0.00 |
| readouts / main / terms / K / C1 / R_other / lo | 0.00 |
| readouts / main / terms / K / C1 / R_other / hi | 0.00 |
| readouts / main / terms / K / C1 / R_other / mean | 0.00 |
| readouts / main / terms / K / C1 / X / median | 81.05 |
| readouts / main / terms / K / C1 / X / lo | 66.86 |
| readouts / main / terms / K / C1 / X / hi | 88.06 |
| readouts / main / terms / K / C1 / X / mean | 71.86 |
| readouts / main / terms / K / C1 / M / median | 0.00 |
| readouts / main / terms / K / C1 / M / lo | -0.37 |
| readouts / main / terms / K / C1 / M / hi | 0.00 |
| readouts / main / terms / K / C1 / M / mean | -9.56 |
| readouts / main / terms / K / C1 / E / median | 7.96 |
| readouts / main / terms / K / C1 / E / lo | 7.11 |
| readouts / main / terms / K / C1 / E / hi | 8.72 |
| readouts / main / terms / K / C1 / E / mean | 8.15 |
| readouts / main / terms / K / C1 / e / median | 99.20 |
| readouts / main / terms / K / C1 / e / lo | 77.58 |
| readouts / main / terms / K / C1 / e / hi | 123.23 |
| readouts / main / terms / K / C1 / e / mean | 89.93 |
| readouts / main / terms / K / C1 / closure_max_abs | 0.00 |
| readouts / main / terms / K / C1 / undefined_r | 0 |
| readouts / main / terms / K / T2_C1 / V / median | 1.87 |
| readouts / main / terms / K / T2_C1 / V / lo | -10.15 |
| readouts / main / terms / K / T2_C1 / V / hi | 2.72 |
| readouts / main / terms / K / T2_C1 / V / mean | -1.79 |
| readouts / main / terms / K / T2_C1 / R / median | -20.98 |
| readouts / main / terms / K / T2_C1 / R / lo | -24.33 |
| readouts / main / terms / K / T2_C1 / R / hi | -18.18 |
| readouts / main / terms / K / T2_C1 / R / mean | -26.54 |
| readouts / main / terms / K / T2_C1 / R_exact / median | -20.98 |
| readouts / main / terms / K / T2_C1 / R_exact / lo | -24.33 |
| readouts / main / terms / K / T2_C1 / R_exact / hi | -18.18 |
| readouts / main / terms / K / T2_C1 / R_exact / mean | -26.54 |
| readouts / main / terms / K / T2_C1 / R_other / median | 0.00 |
| readouts / main / terms / K / T2_C1 / R_other / lo | 0.00 |
| readouts / main / terms / K / T2_C1 / R_other / hi | 0.00 |
| readouts / main / terms / K / T2_C1 / R_other / mean | 0.00 |
| readouts / main / terms / K / T2_C1 / X / median | -0.27 |
| readouts / main / terms / K / T2_C1 / X / lo | -1.59 |
| readouts / main / terms / K / T2_C1 / X / hi | 2.96 |
| readouts / main / terms / K / T2_C1 / X / mean | 0.15 |
| readouts / main / terms / K / T2_C1 / M / median | 0.00 |
| readouts / main / terms / K / T2_C1 / M / lo | -0.37 |
| readouts / main / terms / K / T2_C1 / M / hi | 0.00 |
| readouts / main / terms / K / T2_C1 / M / mean | -9.56 |
| readouts / main / terms / K / T2_C1 / E / median | 7.96 |
| readouts / main / terms / K / T2_C1 / E / lo | 7.11 |
| readouts / main / terms / K / T2_C1 / E / hi | 8.72 |
| readouts / main / terms / K / T2_C1 / E / mean | 8.15 |
| readouts / main / terms / K / T2_C1 / e / median | -31.53 |
| readouts / main / terms / K / T2_C1 / e / lo | -37.08 |
| readouts / main / terms / K / T2_C1 / e / hi | -20.33 |
| readouts / main / terms / K / T2_C1 / e / mean | -29.58 |
| readouts / main / terms / K / T2_C1 / closure_max_abs | 0.00 |
| readouts / main / terms / K / T2_C1 / undefined_r | 0 |
| readouts / main / terms / K / T2_C2 / V / median | 1.09 |
| readouts / main / terms / K / T2_C2 / V / lo | -8.32 |
| readouts / main / terms / K / T2_C2 / V / hi | 3.79 |
| readouts / main / terms / K / T2_C2 / V / mean | -1.85 |
| readouts / main / terms / K / T2_C2 / R / median | -20.98 |
| readouts / main / terms / K / T2_C2 / R / lo | -24.33 |
| readouts / main / terms / K / T2_C2 / R / hi | -18.18 |
| readouts / main / terms / K / T2_C2 / R / mean | -26.54 |
| readouts / main / terms / K / T2_C2 / R_exact / median | -20.98 |
| readouts / main / terms / K / T2_C2 / R_exact / lo | -24.33 |
| readouts / main / terms / K / T2_C2 / R_exact / hi | -18.18 |
| readouts / main / terms / K / T2_C2 / R_exact / mean | -26.54 |
| readouts / main / terms / K / T2_C2 / R_other / median | 0.00 |
| readouts / main / terms / K / T2_C2 / R_other / lo | 0.00 |
| readouts / main / terms / K / T2_C2 / R_other / hi | 0.00 |
| readouts / main / terms / K / T2_C2 / R_other / mean | 0.00 |
| readouts / main / terms / K / T2_C2 / X / median | -0.62 |
| readouts / main / terms / K / T2_C2 / X / lo | -2.20 |
| readouts / main / terms / K / T2_C2 / X / hi | 3.37 |
| readouts / main / terms / K / T2_C2 / X / mean | 0.14 |
| readouts / main / terms / K / T2_C2 / M / median | 0.00 |
| readouts / main / terms / K / T2_C2 / M / lo | -0.37 |
| readouts / main / terms / K / T2_C2 / M / hi | 0.00 |
| readouts / main / terms / K / T2_C2 / M / mean | -9.56 |
| readouts / main / terms / K / T2_C2 / E / median | 8.13 |
| readouts / main / terms / K / T2_C2 / E / lo | 7.27 |
| readouts / main / terms / K / T2_C2 / E / hi | 8.92 |
| readouts / main / terms / K / T2_C2 / E / mean | 8.33 |
| readouts / main / terms / K / T2_C2 / e / median | -31.88 |
| readouts / main / terms / K / T2_C2 / e / lo | -37.39 |
| readouts / main / terms / K / T2_C2 / e / hi | -19.93 |
| readouts / main / terms / K / T2_C2 / e / mean | -29.48 |
| readouts / main / terms / K / T2_C2 / closure_max_abs | 0.00 |
| readouts / main / terms / K / T2_C2 / undefined_r | 0 |
| readouts / main / terms / E / R0 / V / median | 48.42 |
| readouts / main / terms / E / R0 / V / lo | 41.77 |
| readouts / main / terms / E / R0 / V / hi | 54.99 |
| readouts / main / terms / E / R0 / V / mean | 47.04 |
| readouts / main / terms / E / R0 / R / median | 0.00 |
| readouts / main / terms / E / R0 / R / lo | 0.00 |
| readouts / main / terms / E / R0 / R / hi | 0.00 |
| readouts / main / terms / E / R0 / R / mean | 0.00 |
| readouts / main / terms / E / R0 / R_exact / median | 0.00 |
| readouts / main / terms / E / R0 / R_exact / lo | 0.00 |
| readouts / main / terms / E / R0 / R_exact / hi | 0.00 |
| readouts / main / terms / E / R0 / R_exact / mean | 0.00 |
| readouts / main / terms / E / R0 / R_other / median | 0.00 |
| readouts / main / terms / E / R0 / R_other / lo | 0.00 |
| readouts / main / terms / E / R0 / R_other / hi | 0.00 |
| readouts / main / terms / E / R0 / R_other / mean | 0.00 |
| readouts / main / terms / E / R0 / X / median | 0.00 |
| readouts / main / terms / E / R0 / X / lo | 0.00 |
| readouts / main / terms / E / R0 / X / hi | 0.00 |
| readouts / main / terms / E / R0 / X / mean | 0.00 |
| readouts / main / terms / E / R0 / M / median | 0.00 |
| readouts / main / terms / E / R0 / M / lo | -0.37 |
| readouts / main / terms / E / R0 / M / hi | 0.00 |
| readouts / main / terms / E / R0 / M / mean | -9.56 |
| readouts / main / terms / E / R0 / E / median | 6.78 |
| readouts / main / terms / E / R0 / E / lo | 6.05 |
| readouts / main / terms / E / R0 / E / hi | 7.43 |
| readouts / main / terms / E / R0 / E / mean | 6.94 |
| readouts / main / terms / E / R0 / e / median | 38.82 |
| readouts / main / terms / E / R0 / e / lo | 22.16 |
| readouts / main / terms / E / R0 / e / hi | 57.09 |
| readouts / main / terms / E / R0 / e / mean | 44.43 |
| readouts / main / terms / E / R0 / closure_max_abs | 0.00 |
| readouts / main / terms / E / R0 / undefined_r | 0 |
| readouts / main / terms / E / CV / V / median | 46.00 |
| readouts / main / terms / E / CV / V / lo | 39.06 |
| readouts / main / terms / E / CV / V / hi | 52.74 |
| readouts / main / terms / E / CV / V / mean | 46.49 |
| readouts / main / terms / E / CV / R / median | 0.00 |
| readouts / main / terms / E / CV / R / lo | 0.00 |
| readouts / main / terms / E / CV / R / hi | 0.00 |
| readouts / main / terms / E / CV / R / mean | 0.00 |
| readouts / main / terms / E / CV / R_exact / median | 0.00 |
| readouts / main / terms / E / CV / R_exact / lo | 0.00 |
| readouts / main / terms / E / CV / R_exact / hi | 0.00 |
| readouts / main / terms / E / CV / R_exact / mean | 0.00 |
| readouts / main / terms / E / CV / R_other / median | 0.00 |
| readouts / main / terms / E / CV / R_other / lo | 0.00 |
| readouts / main / terms / E / CV / R_other / hi | 0.00 |
| readouts / main / terms / E / CV / R_other / mean | 0.00 |
| readouts / main / terms / E / CV / X / median | 0.00 |
| readouts / main / terms / E / CV / X / lo | 0.00 |
| readouts / main / terms / E / CV / X / hi | 0.00 |
| readouts / main / terms / E / CV / X / mean | 0.00 |
| readouts / main / terms / E / CV / M / median | 0.00 |
| readouts / main / terms / E / CV / M / lo | -0.37 |
| readouts / main / terms / E / CV / M / hi | 0.00 |
| readouts / main / terms / E / CV / M / mean | -9.56 |
| readouts / main / terms / E / CV / E / median | 7.46 |
| readouts / main / terms / E / CV / E / lo | 6.66 |
| readouts / main / terms / E / CV / E / hi | 8.17 |
| readouts / main / terms / E / CV / E / mean | 7.64 |
| readouts / main / terms / E / CV / e / median | 40.43 |
| readouts / main / terms / E / CV / e / lo | 22.12 |
| readouts / main / terms / E / CV / e / hi | 54.72 |
| readouts / main / terms / E / CV / e / mean | 44.57 |
| readouts / main / terms / E / CV / closure_max_abs | 0.00 |
| readouts / main / terms / E / CV / undefined_r | 0 |
| readouts / main / terms / E / C2 / V / median | 49.41 |
| readouts / main / terms / E / C2 / V / lo | 38.96 |
| readouts / main / terms / E / C2 / V / hi | 57.32 |
| readouts / main / terms / E / C2 / V / mean | 46.24 |
| readouts / main / terms / E / C2 / R / median | 0.00 |
| readouts / main / terms / E / C2 / R / lo | 0.00 |
| readouts / main / terms / E / C2 / R / hi | 0.00 |
| readouts / main / terms / E / C2 / R / mean | 0.00 |
| readouts / main / terms / E / C2 / R_exact / median | 0.00 |
| readouts / main / terms / E / C2 / R_exact / lo | 0.00 |
| readouts / main / terms / E / C2 / R_exact / hi | 0.00 |
| readouts / main / terms / E / C2 / R_exact / mean | 0.00 |
| readouts / main / terms / E / C2 / R_other / median | 0.00 |
| readouts / main / terms / E / C2 / R_other / lo | 0.00 |
| readouts / main / terms / E / C2 / R_other / hi | 0.00 |
| readouts / main / terms / E / C2 / R_other / mean | 0.00 |
| readouts / main / terms / E / C2 / X / median | 0.00 |
| readouts / main / terms / E / C2 / X / lo | 0.00 |
| readouts / main / terms / E / C2 / X / hi | 0.00 |
| readouts / main / terms / E / C2 / X / mean | 0.00 |
| readouts / main / terms / E / C2 / M / median | 0.00 |
| readouts / main / terms / E / C2 / M / lo | -0.37 |
| readouts / main / terms / E / C2 / M / hi | 0.00 |
| readouts / main / terms / E / C2 / M / mean | -9.56 |
| readouts / main / terms / E / C2 / E / median | 8.13 |
| readouts / main / terms / E / C2 / E / lo | 7.27 |
| readouts / main / terms / E / C2 / E / hi | 8.92 |
| readouts / main / terms / E / C2 / E / mean | 8.33 |
| readouts / main / terms / E / C2 / e / median | 36.41 |
| readouts / main / terms / E / C2 / e / lo | 27.86 |
| readouts / main / terms / E / C2 / e / hi | 61.32 |
| readouts / main / terms / E / C2 / e / mean | 45.02 |
| readouts / main / terms / E / C2 / closure_max_abs | 0.00 |
| readouts / main / terms / E / C2 / undefined_r | 0 |
| readouts / main / terms / E / C1 / V / median | 48.57 |
| readouts / main / terms / E / C1 / V / lo | 41.74 |
| readouts / main / terms / E / C1 / V / hi | 52.81 |
| readouts / main / terms / E / C1 / V / mean | 46.01 |
| readouts / main / terms / E / C1 / R / median | 0.00 |
| readouts / main / terms / E / C1 / R / lo | 0.00 |
| readouts / main / terms / E / C1 / R / hi | 0.00 |
| readouts / main / terms / E / C1 / R / mean | 0.00 |
| readouts / main / terms / E / C1 / R_exact / median | 0.00 |
| readouts / main / terms / E / C1 / R_exact / lo | 0.00 |
| readouts / main / terms / E / C1 / R_exact / hi | 0.00 |
| readouts / main / terms / E / C1 / R_exact / mean | 0.00 |
| readouts / main / terms / E / C1 / R_other / median | 0.00 |
| readouts / main / terms / E / C1 / R_other / lo | 0.00 |
| readouts / main / terms / E / C1 / R_other / hi | 0.00 |
| readouts / main / terms / E / C1 / R_other / mean | 0.00 |
| readouts / main / terms / E / C1 / X / median | 0.00 |
| readouts / main / terms / E / C1 / X / lo | 0.00 |
| readouts / main / terms / E / C1 / X / hi | 0.00 |
| readouts / main / terms / E / C1 / X / mean | 0.00 |
| readouts / main / terms / E / C1 / M / median | 0.00 |
| readouts / main / terms / E / C1 / M / lo | -0.37 |
| readouts / main / terms / E / C1 / M / hi | 0.00 |
| readouts / main / terms / E / C1 / M / mean | -9.56 |
| readouts / main / terms / E / C1 / E / median | 7.96 |
| readouts / main / terms / E / C1 / E / lo | 7.11 |
| readouts / main / terms / E / C1 / E / hi | 8.72 |
| readouts / main / terms / E / C1 / E / mean | 8.15 |
| readouts / main / terms / E / C1 / e / median | 32.92 |
| readouts / main / terms / E / C1 / e / lo | 25.80 |
| readouts / main / terms / E / C1 / e / hi | 56.18 |
| readouts / main / terms / E / C1 / e / mean | 44.61 |
| readouts / main / terms / E / C1 / closure_max_abs | 0.00 |
| readouts / main / terms / E / C1 / undefined_r | 0 |
| readouts / main / terms / E / T2_C1 / V / median | 1.87 |
| readouts / main / terms / E / T2_C1 / V / lo | -10.15 |
| readouts / main / terms / E / T2_C1 / V / hi | 2.72 |
| readouts / main / terms / E / T2_C1 / V / mean | -1.79 |
| readouts / main / terms / E / T2_C1 / R / median | 0.00 |
| readouts / main / terms / E / T2_C1 / R / lo | 0.00 |
| readouts / main / terms / E / T2_C1 / R / hi | 0.00 |
| readouts / main / terms / E / T2_C1 / R / mean | 0.00 |
| readouts / main / terms / E / T2_C1 / R_exact / median | 0.00 |
| readouts / main / terms / E / T2_C1 / R_exact / lo | 0.00 |
| readouts / main / terms / E / T2_C1 / R_exact / hi | 0.00 |
| readouts / main / terms / E / T2_C1 / R_exact / mean | 0.00 |
| readouts / main / terms / E / T2_C1 / R_other / median | 0.00 |
| readouts / main / terms / E / T2_C1 / R_other / lo | 0.00 |
| readouts / main / terms / E / T2_C1 / R_other / hi | 0.00 |
| readouts / main / terms / E / T2_C1 / R_other / mean | 0.00 |
| readouts / main / terms / E / T2_C1 / X / median | 0.00 |
| readouts / main / terms / E / T2_C1 / X / lo | 0.00 |
| readouts / main / terms / E / T2_C1 / X / hi | 0.00 |
| readouts / main / terms / E / T2_C1 / X / mean | 0.00 |
| readouts / main / terms / E / T2_C1 / M / median | 0.00 |
| readouts / main / terms / E / T2_C1 / M / lo | -0.37 |
| readouts / main / terms / E / T2_C1 / M / hi | 0.00 |
| readouts / main / terms / E / T2_C1 / M / mean | -9.56 |
| readouts / main / terms / E / T2_C1 / E / median | 7.96 |
| readouts / main / terms / E / T2_C1 / E / lo | 7.11 |
| readouts / main / terms / E / T2_C1 / E / hi | 8.72 |
| readouts / main / terms / E / T2_C1 / E / mean | 8.15 |
| readouts / main / terms / E / T2_C1 / e / median | -6.38 |
| readouts / main / terms / E / T2_C1 / e / lo | -11.68 |
| readouts / main / terms / E / T2_C1 / e / hi | 7.48 |
| readouts / main / terms / E / T2_C1 / e / mean | -3.20 |
| readouts / main / terms / E / T2_C1 / closure_max_abs | 0.00 |
| readouts / main / terms / E / T2_C1 / undefined_r | 0 |
| readouts / main / terms / E / T2_C2 / V / median | 1.09 |
| readouts / main / terms / E / T2_C2 / V / lo | -8.32 |
| readouts / main / terms / E / T2_C2 / V / hi | 3.79 |
| readouts / main / terms / E / T2_C2 / V / mean | -1.85 |
| readouts / main / terms / E / T2_C2 / R / median | 0.00 |
| readouts / main / terms / E / T2_C2 / R / lo | 0.00 |
| readouts / main / terms / E / T2_C2 / R / hi | 0.00 |
| readouts / main / terms / E / T2_C2 / R / mean | 0.00 |
| readouts / main / terms / E / T2_C2 / R_exact / median | 0.00 |
| readouts / main / terms / E / T2_C2 / R_exact / lo | 0.00 |
| readouts / main / terms / E / T2_C2 / R_exact / hi | 0.00 |
| readouts / main / terms / E / T2_C2 / R_exact / mean | 0.00 |
| readouts / main / terms / E / T2_C2 / R_other / median | 0.00 |
| readouts / main / terms / E / T2_C2 / R_other / lo | 0.00 |
| readouts / main / terms / E / T2_C2 / R_other / hi | 0.00 |
| readouts / main / terms / E / T2_C2 / R_other / mean | 0.00 |
| readouts / main / terms / E / T2_C2 / X / median | 0.00 |
| readouts / main / terms / E / T2_C2 / X / lo | 0.00 |
| readouts / main / terms / E / T2_C2 / X / hi | 0.00 |
| readouts / main / terms / E / T2_C2 / X / mean | 0.00 |
| readouts / main / terms / E / T2_C2 / M / median | 0.00 |
| readouts / main / terms / E / T2_C2 / M / lo | -0.37 |
| readouts / main / terms / E / T2_C2 / M / hi | 0.00 |
| readouts / main / terms / E / T2_C2 / M / mean | -9.56 |
| readouts / main / terms / E / T2_C2 / E / median | 8.13 |
| readouts / main / terms / E / T2_C2 / E / lo | 7.27 |
| readouts / main / terms / E / T2_C2 / E / hi | 8.92 |
| readouts / main / terms / E / T2_C2 / E / mean | 8.33 |
| readouts / main / terms / E / T2_C2 / e / median | -7.53 |
| readouts / main / terms / E / T2_C2 / e / lo | -15.08 |
| readouts / main / terms / E / T2_C2 / e / hi | 7.09 |
| readouts / main / terms / E / T2_C2 / e / mean | -3.07 |
| readouts / main / terms / E / T2_C2 / closure_max_abs | 0.00 |
| readouts / main / terms / E / T2_C2 / undefined_r | 0 |
| readouts / main / special_cases_pop / K / R0 / n_items | 105 |
| readouts / main / special_cases_pop / K / R0 / absent | 0 |
| readouts / main / special_cases_pop / K / R0 / median_rule | 0 |
| readouts / main / special_cases_pop / K / R0 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / R0 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / K / CV / n_items | 105 |
| readouts / main / special_cases_pop / K / CV / absent | 0 |
| readouts / main / special_cases_pop / K / CV / median_rule | 0 |
| readouts / main / special_cases_pop / K / CV / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / CV / vx_not_positive | 0 |
| readouts / main / special_cases_pop / K / C2 / n_items | 105 |
| readouts / main / special_cases_pop / K / C2 / absent | 0 |
| readouts / main / special_cases_pop / K / C2 / median_rule | 0 |
| readouts / main / special_cases_pop / K / C2 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / C2 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / K / C1 / n_items | 105 |
| readouts / main / special_cases_pop / K / C1 / absent | 0 |
| readouts / main / special_cases_pop / K / C1 / median_rule | 0 |
| readouts / main / special_cases_pop / K / C1 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / C1 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / K / T2_C1 / n_items | 105 |
| readouts / main / special_cases_pop / K / T2_C1 / absent | 0 |
| readouts / main / special_cases_pop / K / T2_C1 / median_rule | 0 |
| readouts / main / special_cases_pop / K / T2_C1 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / T2_C1 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / K / T2_C2 / n_items | 105 |
| readouts / main / special_cases_pop / K / T2_C2 / absent | 0 |
| readouts / main / special_cases_pop / K / T2_C2 / median_rule | 0 |
| readouts / main / special_cases_pop / K / T2_C2 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / K / T2_C2 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / R0 / n_items | 105 |
| readouts / main / special_cases_pop / E / R0 / absent | 0 |
| readouts / main / special_cases_pop / E / R0 / median_rule | 0 |
| readouts / main / special_cases_pop / E / R0 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / R0 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / CV / n_items | 105 |
| readouts / main / special_cases_pop / E / CV / absent | 0 |
| readouts / main / special_cases_pop / E / CV / median_rule | 0 |
| readouts / main / special_cases_pop / E / CV / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / CV / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / C2 / n_items | 105 |
| readouts / main / special_cases_pop / E / C2 / absent | 0 |
| readouts / main / special_cases_pop / E / C2 / median_rule | 0 |
| readouts / main / special_cases_pop / E / C2 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / C2 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / C1 / n_items | 105 |
| readouts / main / special_cases_pop / E / C1 / absent | 0 |
| readouts / main / special_cases_pop / E / C1 / median_rule | 0 |
| readouts / main / special_cases_pop / E / C1 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / C1 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / T2_C1 / n_items | 105 |
| readouts / main / special_cases_pop / E / T2_C1 / absent | 0 |
| readouts / main / special_cases_pop / E / T2_C1 / median_rule | 0 |
| readouts / main / special_cases_pop / E / T2_C1 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / T2_C1 / vx_not_positive | 0 |
| readouts / main / special_cases_pop / E / T2_C2 / n_items | 105 |
| readouts / main / special_cases_pop / E / T2_C2 / absent | 0 |
| readouts / main / special_cases_pop / E / T2_C2 / median_rule | 0 |
| readouts / main / special_cases_pop / E / T2_C2 / median_rule_no_name | 0 |
| readouts / main / special_cases_pop / E / T2_C2 / vx_not_positive | 0 |
| readouts / sensor_nom / n_plates_pop | 35 |
| readouts / sensor_nom / thin_cap_items_pop / T2_C1 | 27 |
| readouts / sensor_nom / thin_cap_items_pop / T2_C2 | 27 |
| readouts / sensor_nom / plates / K / R0 / n_plates | 35 |
| readouts / sensor_nom / plates / K / R0 / median_ape | 106.98 |
| readouts / sensor_nom / plates / K / R0 / lo | 82.08 |
| readouts / sensor_nom / plates / K / R0 / hi | 118.57 |
| readouts / sensor_nom / plates / K / R0 / signed_median | 106.98 |
| readouts / sensor_nom / plates / K / R0 / mean_ape | 113.67 |
| readouts / sensor_nom / plates / K / R0 / share_within | 0.00 |
| readouts / sensor_nom / plates / K / C1 / n_plates | 35 |
| readouts / sensor_nom / plates / K / C1 / median_ape | 96.79 |
| readouts / sensor_nom / plates / K / C1 / lo | 82.15 |
| readouts / sensor_nom / plates / K / C1 / hi | 113.09 |
| readouts / sensor_nom / plates / K / C1 / signed_median | 96.79 |
| readouts / sensor_nom / plates / K / C1 / mean_ape | 110.45 |
| readouts / sensor_nom / plates / K / C1 / share_within | 0.00 |
| readouts / sensor_nom / plates / K / C1 / diff_R0 / diff | -10.19 |
| readouts / sensor_nom / plates / K / C1 / diff_R0 / lo | -22.24 |
| readouts / sensor_nom / plates / K / C1 / diff_R0 / hi | 4.13 |
| readouts / sensor_nom / plates / K / C2 / n_plates | 35 |
| readouts / sensor_nom / plates / K / C2 / median_ape | 92.00 |
| readouts / sensor_nom / plates / K / C2 / lo | 72.66 |
| readouts / sensor_nom / plates / K / C2 / hi | 115.54 |
| readouts / sensor_nom / plates / K / C2 / signed_median | 92.00 |
| readouts / sensor_nom / plates / K / C2 / mean_ape | 111.46 |
| readouts / sensor_nom / plates / K / C2 / share_within | 0.00 |
| readouts / sensor_nom / plates / K / C2 / diff_R0 / diff | -14.98 |
| readouts / sensor_nom / plates / K / C2 / diff_R0 / lo | -25.71 |
| readouts / sensor_nom / plates / K / C2 / diff_R0 / hi | 6.74 |
| readouts / sensor_nom / plates / K / T2_C1 / n_plates | 35 |
| readouts / sensor_nom / plates / K / T2_C1 / median_ape | 31.46 |
| readouts / sensor_nom / plates / K / T2_C1 / lo | 23.26 |
| readouts / sensor_nom / plates / K / T2_C1 / hi | 37.98 |
| readouts / sensor_nom / plates / K / T2_C1 / signed_median | -31.46 |
| readouts / sensor_nom / plates / K / T2_C1 / mean_ape | 31.17 |
| readouts / sensor_nom / plates / K / T2_C1 / share_within | 34.29 |
| readouts / sensor_nom / plates / K / T2_C1 / diff_R0 / diff | -75.52 |
| readouts / sensor_nom / plates / K / T2_C1 / diff_R0 / lo | -92.27 |
| readouts / sensor_nom / plates / K / T2_C1 / diff_R0 / hi | -46.61 |
| readouts / sensor_nom / plates / K / T2_C2 / n_plates | 35 |
| readouts / sensor_nom / plates / K / T2_C2 / median_ape | 33.14 |
| readouts / sensor_nom / plates / K / T2_C2 / lo | 23.15 |
| readouts / sensor_nom / plates / K / T2_C2 / hi | 38.91 |
| readouts / sensor_nom / plates / K / T2_C2 / signed_median | -33.14 |
| readouts / sensor_nom / plates / K / T2_C2 / mean_ape | 31.33 |
| readouts / sensor_nom / plates / K / T2_C2 / share_within | 34.29 |
| readouts / sensor_nom / plates / K / T2_C2 / diff_R0 / diff | -73.84 |
| readouts / sensor_nom / plates / K / T2_C2 / diff_R0 / lo | -94.61 |
| readouts / sensor_nom / plates / K / T2_C2 / diff_R0 / hi | -46.19 |
| readouts / sensor_nom / plates / E / R0 / n_plates | 35 |
| readouts / sensor_nom / plates / E / R0 / median_ape | 43.57 |
| readouts / sensor_nom / plates / E / R0 / lo | 21.04 |
| readouts / sensor_nom / plates / E / R0 / hi | 64.32 |
| readouts / sensor_nom / plates / E / R0 / signed_median | 43.57 |
| readouts / sensor_nom / plates / E / R0 / mean_ape | 45.85 |
| readouts / sensor_nom / plates / E / R0 / share_within | 31.43 |
| readouts / sensor_nom / plates / E / C1 / n_plates | 35 |
| readouts / sensor_nom / plates / E / C1 / median_ape | 35.71 |
| readouts / sensor_nom / plates / E / C1 / lo | 22.86 |
| readouts / sensor_nom / plates / E / C1 / hi | 49.69 |
| readouts / sensor_nom / plates / E / C1 / signed_median | 35.71 |
| readouts / sensor_nom / plates / E / C1 / mean_ape | 44.45 |
| readouts / sensor_nom / plates / E / C1 / share_within | 31.43 |
| readouts / sensor_nom / plates / E / C1 / diff_R0 / diff | -7.86 |
| readouts / sensor_nom / plates / E / C1 / diff_R0 / lo | -16.43 |
| readouts / sensor_nom / plates / E / C1 / diff_R0 / hi | 2.82 |
| readouts / sensor_nom / plates / E / C2 / n_plates | 35 |
| readouts / sensor_nom / plates / E / C2 / median_ape | 35.91 |
| readouts / sensor_nom / plates / E / C2 / lo | 21.92 |
| readouts / sensor_nom / plates / E / C2 / hi | 49.78 |
| readouts / sensor_nom / plates / E / C2 / signed_median | 35.91 |
| readouts / sensor_nom / plates / E / C2 / mean_ape | 45.51 |
| readouts / sensor_nom / plates / E / C2 / share_within | 31.43 |
| readouts / sensor_nom / plates / E / C2 / diff_R0 / diff | -7.66 |
| readouts / sensor_nom / plates / E / C2 / diff_R0 / lo | -19.49 |
| readouts / sensor_nom / plates / E / C2 / diff_R0 / hi | 4.37 |
| readouts / sensor_nom / plates / E / T2_C1 / n_plates | 35 |
| readouts / sensor_nom / plates / E / T2_C1 / median_ape | 15.85 |
| readouts / sensor_nom / plates / E / T2_C1 / lo | 9.46 |
| readouts / sensor_nom / plates / E / T2_C1 / hi | 23.42 |
| readouts / sensor_nom / plates / E / T2_C1 / signed_median | -8.43 |
| readouts / sensor_nom / plates / E / T2_C1 / mean_ape | 17.18 |
| readouts / sensor_nom / plates / E / T2_C1 / share_within | 62.86 |
| readouts / sensor_nom / plates / E / T2_C1 / diff_R0 / diff | -27.72 |
| readouts / sensor_nom / plates / E / T2_C1 / diff_R0 / lo | -49.81 |
| readouts / sensor_nom / plates / E / T2_C1 / diff_R0 / hi | -2.49 |
| readouts / sensor_nom / plates / E / T2_C2 / n_plates | 35 |
| readouts / sensor_nom / plates / E / T2_C2 / median_ape | 16.85 |
| readouts / sensor_nom / plates / E / T2_C2 / lo | 10.89 |
| readouts / sensor_nom / plates / E / T2_C2 / hi | 21.92 |
| readouts / sensor_nom / plates / E / T2_C2 / signed_median | -8.14 |
| readouts / sensor_nom / plates / E / T2_C2 / mean_ape | 18.12 |
| readouts / sensor_nom / plates / E / T2_C2 / share_within | 57.14 |
| readouts / sensor_nom / plates / E / T2_C2 / diff_R0 / diff | -26.72 |
| readouts / sensor_nom / plates / E / T2_C2 / diff_R0 / lo | -47.47 |
| readouts / sensor_nom / plates / E / T2_C2 / diff_R0 / hi | -0.56 |
| readouts / sensor_nom / terms / K / R0 / V / median | 48.16 |
| readouts / sensor_nom / terms / K / R0 / V / lo | 39.13 |
| readouts / sensor_nom / terms / K / R0 / V / hi | 59.53 |
| readouts / sensor_nom / terms / K / R0 / V / mean | 45.01 |
| readouts / sensor_nom / terms / K / R0 / R / median | -20.98 |
| readouts / sensor_nom / terms / K / R0 / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / R0 / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / R0 / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / R0 / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / R0 / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / R0 / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / R0 / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / R0 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / R0 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / R0 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / R0 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / R0 / X / median | 79.66 |
| readouts / sensor_nom / terms / K / R0 / X / lo | 67.28 |
| readouts / sensor_nom / terms / K / R0 / X / hi | 88.71 |
| readouts / sensor_nom / terms / K / R0 / X / mean | 71.60 |
| readouts / sensor_nom / terms / K / R0 / M / median | 0.00 |
| readouts / sensor_nom / terms / K / R0 / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / R0 / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / R0 / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / R0 / E / median | 6.78 |
| readouts / sensor_nom / terms / K / R0 / E / lo | 6.05 |
| readouts / sensor_nom / terms / K / R0 / E / hi | 7.43 |
| readouts / sensor_nom / terms / K / R0 / E / mean | 6.94 |
| readouts / sensor_nom / terms / K / R0 / e / median | 106.98 |
| readouts / sensor_nom / terms / K / R0 / e / lo | 82.08 |
| readouts / sensor_nom / terms / K / R0 / e / hi | 118.57 |
| readouts / sensor_nom / terms / K / R0 / e / mean | 87.45 |
| readouts / sensor_nom / terms / K / R0 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / R0 / undefined_r | 0 |
| readouts / sensor_nom / terms / K / CV / V / median | 43.55 |
| readouts / sensor_nom / terms / K / CV / V / lo | 36.45 |
| readouts / sensor_nom / terms / K / CV / V / hi | 51.29 |
| readouts / sensor_nom / terms / K / CV / V / mean | 41.66 |
| readouts / sensor_nom / terms / K / CV / R / median | -20.98 |
| readouts / sensor_nom / terms / K / CV / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / CV / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / CV / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / CV / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / CV / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / CV / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / CV / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / CV / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / CV / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / CV / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / CV / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / CV / X / median | 77.52 |
| readouts / sensor_nom / terms / K / CV / X / lo | 66.47 |
| readouts / sensor_nom / terms / K / CV / X / hi | 85.13 |
| readouts / sensor_nom / terms / K / CV / X / mean | 69.56 |
| readouts / sensor_nom / terms / K / CV / M / median | 0.00 |
| readouts / sensor_nom / terms / K / CV / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / CV / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / CV / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / CV / E / median | 7.46 |
| readouts / sensor_nom / terms / K / CV / E / lo | 6.66 |
| readouts / sensor_nom / terms / K / CV / E / hi | 8.17 |
| readouts / sensor_nom / terms / K / CV / E / mean | 7.64 |
| readouts / sensor_nom / terms / K / CV / e / median | 92.34 |
| readouts / sensor_nom / terms / K / CV / e / lo | 83.63 |
| readouts / sensor_nom / terms / K / CV / e / hi | 124.07 |
| readouts / sensor_nom / terms / K / CV / e / mean | 82.76 |
| readouts / sensor_nom / terms / K / CV / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / CV / undefined_r | 0 |
| readouts / sensor_nom / terms / K / C2 / V / median | 42.18 |
| readouts / sensor_nom / terms / K / C2 / V / lo | 29.02 |
| readouts / sensor_nom / terms / K / C2 / V / hi | 60.00 |
| readouts / sensor_nom / terms / K / C2 / V / mean | 42.71 |
| readouts / sensor_nom / terms / K / C2 / R / median | -20.98 |
| readouts / sensor_nom / terms / K / C2 / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / C2 / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / C2 / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / C2 / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / C2 / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / C2 / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / C2 / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / C2 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / C2 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / C2 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / C2 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / C2 / X / median | 71.74 |
| readouts / sensor_nom / terms / K / C2 / X / lo | 66.44 |
| readouts / sensor_nom / terms / K / C2 / X / hi | 86.77 |
| readouts / sensor_nom / terms / K / C2 / X / mean | 70.70 |
| readouts / sensor_nom / terms / K / C2 / M / median | 0.00 |
| readouts / sensor_nom / terms / K / C2 / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / C2 / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / C2 / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / C2 / E / median | 8.13 |
| readouts / sensor_nom / terms / K / C2 / E / lo | 7.27 |
| readouts / sensor_nom / terms / K / C2 / E / hi | 8.92 |
| readouts / sensor_nom / terms / K / C2 / E / mean | 8.33 |
| readouts / sensor_nom / terms / K / C2 / e / median | 92.00 |
| readouts / sensor_nom / terms / K / C2 / e / lo | 72.66 |
| readouts / sensor_nom / terms / K / C2 / e / hi | 115.54 |
| readouts / sensor_nom / terms / K / C2 / e / mean | 85.65 |
| readouts / sensor_nom / terms / K / C2 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / C2 / undefined_r | 0 |
| readouts / sensor_nom / terms / K / C1 / V / median | 45.32 |
| readouts / sensor_nom / terms / K / C1 / V / lo | 31.60 |
| readouts / sensor_nom / terms / K / C1 / V / hi | 56.44 |
| readouts / sensor_nom / terms / K / C1 / V / mean | 42.16 |
| readouts / sensor_nom / terms / K / C1 / R / median | -20.98 |
| readouts / sensor_nom / terms / K / C1 / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / C1 / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / C1 / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / C1 / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / C1 / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / C1 / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / C1 / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / C1 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / C1 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / C1 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / C1 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / C1 / X / median | 72.50 |
| readouts / sensor_nom / terms / K / C1 / X / lo | 67.22 |
| readouts / sensor_nom / terms / K / C1 / X / hi | 85.51 |
| readouts / sensor_nom / terms / K / C1 / X / mean | 70.34 |
| readouts / sensor_nom / terms / K / C1 / M / median | 0.00 |
| readouts / sensor_nom / terms / K / C1 / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / C1 / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / C1 / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / C1 / E / median | 7.96 |
| readouts / sensor_nom / terms / K / C1 / E / lo | 7.11 |
| readouts / sensor_nom / terms / K / C1 / E / hi | 8.72 |
| readouts / sensor_nom / terms / K / C1 / E / mean | 8.15 |
| readouts / sensor_nom / terms / K / C1 / e / median | 96.79 |
| readouts / sensor_nom / terms / K / C1 / e / lo | 82.15 |
| readouts / sensor_nom / terms / K / C1 / e / hi | 113.09 |
| readouts / sensor_nom / terms / K / C1 / e / mean | 84.56 |
| readouts / sensor_nom / terms / K / C1 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / C1 / undefined_r | 0 |
| readouts / sensor_nom / terms / K / T2_C1 / V / median | -4.04 |
| readouts / sensor_nom / terms / K / T2_C1 / V / lo | -11.74 |
| readouts / sensor_nom / terms / K / T2_C1 / V / hi | 3.81 |
| readouts / sensor_nom / terms / K / T2_C1 / V / mean | -3.82 |
| readouts / sensor_nom / terms / K / T2_C1 / R / median | -20.98 |
| readouts / sensor_nom / terms / K / T2_C1 / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / T2_C1 / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / T2_C1 / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / T2_C1 / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / T2_C1 / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / T2_C1 / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / T2_C1 / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / T2_C1 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / X / median | 0.98 |
| readouts / sensor_nom / terms / K / T2_C1 / X / lo | -1.72 |
| readouts / sensor_nom / terms / K / T2_C1 / X / hi | 4.08 |
| readouts / sensor_nom / terms / K / T2_C1 / X / mean | 1.38 |
| readouts / sensor_nom / terms / K / T2_C1 / M / median | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / T2_C1 / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / T2_C1 / E / median | 7.96 |
| readouts / sensor_nom / terms / K / T2_C1 / E / lo | 7.11 |
| readouts / sensor_nom / terms / K / T2_C1 / E / hi | 8.72 |
| readouts / sensor_nom / terms / K / T2_C1 / E / mean | 8.15 |
| readouts / sensor_nom / terms / K / T2_C1 / e / median | -31.46 |
| readouts / sensor_nom / terms / K / T2_C1 / e / lo | -37.98 |
| readouts / sensor_nom / terms / K / T2_C1 / e / hi | -23.26 |
| readouts / sensor_nom / terms / K / T2_C1 / e / mean | -30.39 |
| readouts / sensor_nom / terms / K / T2_C1 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / T2_C1 / undefined_r | 0 |
| readouts / sensor_nom / terms / K / T2_C2 / V / median | -2.88 |
| readouts / sensor_nom / terms / K / T2_C2 / V / lo | -12.40 |
| readouts / sensor_nom / terms / K / T2_C2 / V / hi | 2.25 |
| readouts / sensor_nom / terms / K / T2_C2 / V / mean | -3.57 |
| readouts / sensor_nom / terms / K / T2_C2 / R / median | -20.98 |
| readouts / sensor_nom / terms / K / T2_C2 / R / lo | -24.33 |
| readouts / sensor_nom / terms / K / T2_C2 / R / hi | -18.18 |
| readouts / sensor_nom / terms / K / T2_C2 / R / mean | -26.54 |
| readouts / sensor_nom / terms / K / T2_C2 / R_exact / median | -20.98 |
| readouts / sensor_nom / terms / K / T2_C2 / R_exact / lo | -24.33 |
| readouts / sensor_nom / terms / K / T2_C2 / R_exact / hi | -18.18 |
| readouts / sensor_nom / terms / K / T2_C2 / R_exact / mean | -26.54 |
| readouts / sensor_nom / terms / K / T2_C2 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / X / median | 1.30 |
| readouts / sensor_nom / terms / K / T2_C2 / X / lo | -1.91 |
| readouts / sensor_nom / terms / K / T2_C2 / X / hi | 3.64 |
| readouts / sensor_nom / terms / K / T2_C2 / X / mean | 1.28 |
| readouts / sensor_nom / terms / K / T2_C2 / M / median | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / M / lo | -0.37 |
| readouts / sensor_nom / terms / K / T2_C2 / M / hi | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / M / mean | -9.56 |
| readouts / sensor_nom / terms / K / T2_C2 / E / median | 8.13 |
| readouts / sensor_nom / terms / K / T2_C2 / E / lo | 7.27 |
| readouts / sensor_nom / terms / K / T2_C2 / E / hi | 8.92 |
| readouts / sensor_nom / terms / K / T2_C2 / E / mean | 8.33 |
| readouts / sensor_nom / terms / K / T2_C2 / e / median | -33.14 |
| readouts / sensor_nom / terms / K / T2_C2 / e / lo | -38.91 |
| readouts / sensor_nom / terms / K / T2_C2 / e / hi | -23.15 |
| readouts / sensor_nom / terms / K / T2_C2 / e / mean | -30.05 |
| readouts / sensor_nom / terms / K / T2_C2 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / K / T2_C2 / undefined_r | 0 |
| readouts / sensor_nom / terms / E / R0 / V / median | 48.16 |
| readouts / sensor_nom / terms / E / R0 / V / lo | 39.13 |
| readouts / sensor_nom / terms / E / R0 / V / hi | 59.53 |
| readouts / sensor_nom / terms / E / R0 / V / mean | 45.01 |
| readouts / sensor_nom / terms / E / R0 / R / median | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / R0 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / R0 / X / median | 0.00 |
| readouts / sensor_nom / terms / E / R0 / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / R0 / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / R0 / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / R0 / M / median | 0.00 |
| readouts / sensor_nom / terms / E / R0 / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / R0 / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / R0 / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / R0 / E / median | 6.78 |
| readouts / sensor_nom / terms / E / R0 / E / lo | 6.05 |
| readouts / sensor_nom / terms / E / R0 / E / hi | 7.43 |
| readouts / sensor_nom / terms / E / R0 / E / mean | 6.94 |
| readouts / sensor_nom / terms / E / R0 / e / median | 43.57 |
| readouts / sensor_nom / terms / E / R0 / e / lo | 21.04 |
| readouts / sensor_nom / terms / E / R0 / e / hi | 64.32 |
| readouts / sensor_nom / terms / E / R0 / e / mean | 42.39 |
| readouts / sensor_nom / terms / E / R0 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / R0 / undefined_r | 0 |
| readouts / sensor_nom / terms / E / CV / V / median | 43.55 |
| readouts / sensor_nom / terms / E / CV / V / lo | 36.45 |
| readouts / sensor_nom / terms / E / CV / V / hi | 51.29 |
| readouts / sensor_nom / terms / E / CV / V / mean | 41.66 |
| readouts / sensor_nom / terms / E / CV / R / median | 0.00 |
| readouts / sensor_nom / terms / E / CV / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / CV / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / CV / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / CV / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / CV / X / median | 0.00 |
| readouts / sensor_nom / terms / E / CV / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / CV / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / CV / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / CV / M / median | 0.00 |
| readouts / sensor_nom / terms / E / CV / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / CV / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / CV / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / CV / E / median | 7.46 |
| readouts / sensor_nom / terms / E / CV / E / lo | 6.66 |
| readouts / sensor_nom / terms / E / CV / E / hi | 8.17 |
| readouts / sensor_nom / terms / E / CV / E / mean | 7.64 |
| readouts / sensor_nom / terms / E / CV / e / median | 38.27 |
| readouts / sensor_nom / terms / E / CV / e / lo | 20.67 |
| readouts / sensor_nom / terms / E / CV / e / hi | 50.33 |
| readouts / sensor_nom / terms / E / CV / e / mean | 39.74 |
| readouts / sensor_nom / terms / E / CV / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / CV / undefined_r | 0 |
| readouts / sensor_nom / terms / E / C2 / V / median | 42.18 |
| readouts / sensor_nom / terms / E / C2 / V / lo | 29.02 |
| readouts / sensor_nom / terms / E / C2 / V / hi | 60.00 |
| readouts / sensor_nom / terms / E / C2 / V / mean | 42.71 |
| readouts / sensor_nom / terms / E / C2 / R / median | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / C2 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / C2 / X / median | 0.00 |
| readouts / sensor_nom / terms / E / C2 / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / C2 / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / C2 / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / C2 / M / median | 0.00 |
| readouts / sensor_nom / terms / E / C2 / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / C2 / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / C2 / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / C2 / E / median | 8.13 |
| readouts / sensor_nom / terms / E / C2 / E / lo | 7.27 |
| readouts / sensor_nom / terms / E / C2 / E / hi | 8.92 |
| readouts / sensor_nom / terms / E / C2 / E / mean | 8.33 |
| readouts / sensor_nom / terms / E / C2 / e / median | 35.91 |
| readouts / sensor_nom / terms / E / C2 / e / lo | 20.44 |
| readouts / sensor_nom / terms / E / C2 / e / hi | 49.78 |
| readouts / sensor_nom / terms / E / C2 / e / mean | 41.49 |
| readouts / sensor_nom / terms / E / C2 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / C2 / undefined_r | 0 |
| readouts / sensor_nom / terms / E / C1 / V / median | 45.32 |
| readouts / sensor_nom / terms / E / C1 / V / lo | 31.60 |
| readouts / sensor_nom / terms / E / C1 / V / hi | 56.44 |
| readouts / sensor_nom / terms / E / C1 / V / mean | 42.16 |
| readouts / sensor_nom / terms / E / C1 / R / median | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / C1 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / C1 / X / median | 0.00 |
| readouts / sensor_nom / terms / E / C1 / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / C1 / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / C1 / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / C1 / M / median | 0.00 |
| readouts / sensor_nom / terms / E / C1 / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / C1 / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / C1 / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / C1 / E / median | 7.96 |
| readouts / sensor_nom / terms / E / C1 / E / lo | 7.11 |
| readouts / sensor_nom / terms / E / C1 / E / hi | 8.72 |
| readouts / sensor_nom / terms / E / C1 / E / mean | 8.15 |
| readouts / sensor_nom / terms / E / C1 / e / median | 35.71 |
| readouts / sensor_nom / terms / E / C1 / e / lo | 21.07 |
| readouts / sensor_nom / terms / E / C1 / e / hi | 49.69 |
| readouts / sensor_nom / terms / E / C1 / e / mean | 40.75 |
| readouts / sensor_nom / terms / E / C1 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / C1 / undefined_r | 0 |
| readouts / sensor_nom / terms / E / T2_C1 / V / median | -4.04 |
| readouts / sensor_nom / terms / E / T2_C1 / V / lo | -11.74 |
| readouts / sensor_nom / terms / E / T2_C1 / V / hi | 3.81 |
| readouts / sensor_nom / terms / E / T2_C1 / V / mean | -3.82 |
| readouts / sensor_nom / terms / E / T2_C1 / R / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / X / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / M / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / T2_C1 / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / T2_C1 / E / median | 7.96 |
| readouts / sensor_nom / terms / E / T2_C1 / E / lo | 7.11 |
| readouts / sensor_nom / terms / E / T2_C1 / E / hi | 8.72 |
| readouts / sensor_nom / terms / E / T2_C1 / E / mean | 8.15 |
| readouts / sensor_nom / terms / E / T2_C1 / e / median | -8.43 |
| readouts / sensor_nom / terms / E / T2_C1 / e / lo | -17.65 |
| readouts / sensor_nom / terms / E / T2_C1 / e / hi | 1.75 |
| readouts / sensor_nom / terms / E / T2_C1 / e / mean | -5.22 |
| readouts / sensor_nom / terms / E / T2_C1 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / T2_C1 / undefined_r | 0 |
| readouts / sensor_nom / terms / E / T2_C2 / V / median | -2.88 |
| readouts / sensor_nom / terms / E / T2_C2 / V / lo | -12.40 |
| readouts / sensor_nom / terms / E / T2_C2 / V / hi | 2.25 |
| readouts / sensor_nom / terms / E / T2_C2 / V / mean | -3.57 |
| readouts / sensor_nom / terms / E / T2_C2 / R / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_exact / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_exact / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_exact / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_exact / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_other / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_other / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_other / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / R_other / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / X / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / X / lo | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / X / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / X / mean | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / M / median | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / M / lo | -0.37 |
| readouts / sensor_nom / terms / E / T2_C2 / M / hi | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / M / mean | -9.56 |
| readouts / sensor_nom / terms / E / T2_C2 / E / median | 8.13 |
| readouts / sensor_nom / terms / E / T2_C2 / E / lo | 7.27 |
| readouts / sensor_nom / terms / E / T2_C2 / E / hi | 8.92 |
| readouts / sensor_nom / terms / E / T2_C2 / E / mean | 8.33 |
| readouts / sensor_nom / terms / E / T2_C2 / e / median | -8.14 |
| readouts / sensor_nom / terms / E / T2_C2 / e / lo | -16.52 |
| readouts / sensor_nom / terms / E / T2_C2 / e / hi | 4.50 |
| readouts / sensor_nom / terms / E / T2_C2 / e / mean | -4.79 |
| readouts / sensor_nom / terms / E / T2_C2 / closure_max_abs | 0.00 |
| readouts / sensor_nom / terms / E / T2_C2 / undefined_r | 0 |
| readouts / sensor_nom / special_cases_pop / K / R0 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / R0 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / R0 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / R0 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / R0 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / K / CV / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / CV / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / CV / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / CV / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / CV / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / K / C2 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / C2 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / C2 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / C2 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / C2 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / K / C1 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / C1 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / C1 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / C1 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / C1 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C1 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / T2_C1 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C1 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C1 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C1 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C2 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / K / T2_C2 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C2 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C2 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / K / T2_C2 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / R0 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / R0 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / R0 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / R0 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / R0 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / CV / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / CV / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / CV / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / CV / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / CV / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / C2 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / C2 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / C2 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / C2 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / C2 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / C1 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / C1 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / C1 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / C1 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / C1 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C1 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / T2_C1 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C1 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C1 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C1 / vx_not_positive | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C2 / n_items | 105 |
| readouts / sensor_nom / special_cases_pop / E / T2_C2 / absent | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C2 / median_rule | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C2 / median_rule_no_name | 0 |
| readouts / sensor_nom / special_cases_pop / E / T2_C2 / vx_not_positive | 0 |
| conversion_factor_by_gate_path / main / carve / n | 51 |
| conversion_factor_by_gate_path / main / carve / median | 1.10 |
| conversion_factor_by_gate_path / main / plane / n | 54 |
| conversion_factor_by_gate_path / main / plane / median | 1.10 |
| conversion_factor_by_gate_path / sensor_nom / carve / n | 51 |
| conversion_factor_by_gate_path / sensor_nom / carve / median | 1.10 |
| conversion_factor_by_gate_path / sensor_nom / plane / n | 54 |
| conversion_factor_by_gate_path / sensor_nom / plane / median | 1.10 |
| conversion_factor_by_gate_path / sensor_high / carve / n | 51 |
| conversion_factor_by_gate_path / sensor_high / carve / median | 1.10 |
| conversion_factor_by_gate_path / sensor_high / plane / n | 54 |
| conversion_factor_by_gate_path / sensor_high / plane / median | 1.10 |
| conversion_factor_by_gate_path / rep2 / carve / n | 51 |
| conversion_factor_by_gate_path / rep2 / carve / median | 1.10 |
| conversion_factor_by_gate_path / rep2 / plane / n | 54 |
| conversion_factor_by_gate_path / rep2 / plane / median | 1.10 |
| conversion_factor_by_gate_path / rep3 / carve / n | 51 |
| conversion_factor_by_gate_path / rep3 / carve / median | 1.10 |
| conversion_factor_by_gate_path / rep3 / plane / n | 54 |
| conversion_factor_by_gate_path / rep3 / plane / median | 1.10 |
| names_priced_differently_between_roots / count | 0 |
| names_priced_differently_between_roots / names | none |
| names_priced_differently_between_roots / names_compared | 4 |
| names_priced_differently_between_roots / roots | main, rep2, rep3, sensor_high, sensor_nom |

S17 and S18 are what-if tables; they give no ship status.

> S17 and S18 are no input to 7.1 to 7.4, and no configuration with a density line or a price table is named as shipped on their strength.

### S18

> | S18 | the two calorie lines of the parallel session (below) |

S18 is not in the arm scorer's tables: another script computes it after the run, from the published rows (section 5, S18).

> S18 is computed after the run from the published rows by the script hashed in the seal, once, into a directory that must not exist.

S17 and S18 are what-if tables; they give no ship status.

### S19

> | S19 | CV, T2(C2), the cap on the shipped volume T2(R0); the changed items by truth (chips, not chips), names outside the table |

The arm scorer's description: CV, T2(C2), T2(R0); the changed items by truth; names outside the table.

| quantity | value |
|---|---|
| absolute / CV / n_items | 84 |
| absolute / CV / n_scenes | 36 |
| absolute / CV / n_found | 70 |
| absolute / CV / median_ape | 43.47 [23.37, 100.00] |
| absolute / CV / median_signed_found | 16.45 [6.67, 23.53] |
| absolute / CV / missed_share | 0.17 |
| absolute / CV / share_le_10 | 0.19 |
| absolute / CV / share_le_20 | 0.37 |
| absolute / CV / mean_ape | 313.84 |
| absolute / CV / mean_ape_cap100 | 56.57 |
| absolute / CV / p90_ape | 981.56 |
| absolute / CV / plates / n_plates | 36 |
| absolute / CV / plates / median_ape | 50.63 [28.75, 69.61] |
| absolute / CV / plates / median_signed | 45.32 |
| absolute / CV / plates / mean_ape | 54.66 |
| absolute / T2_C2 / n_items | 84 |
| absolute / T2_C2 / n_scenes | 36 |
| absolute / T2_C2 / n_found | 70 |
| absolute / T2_C2 / median_ape | 13.73 [11.66, 17.77] |
| absolute / T2_C2 / median_signed_found | -1.70 [-8.86, 4.58] |
| absolute / T2_C2 / missed_share | 0.17 |
| absolute / T2_C2 / share_le_10 | 0.36 |
| absolute / T2_C2 / share_le_20 | 0.65 |
| absolute / T2_C2 / mean_ape | 28.39 |
| absolute / T2_C2 / mean_ape_cap100 | 28.39 |
| absolute / T2_C2 / p90_ape | 100.00 |
| absolute / T2_C2 / plates / n_plates | 36 |
| absolute / T2_C2 / plates / median_ape | 15.89 [13.04, 21.51] |
| absolute / T2_C2 / plates / median_signed | -0.53 |
| absolute / T2_C2 / plates / mean_ape | 20.99 |
| absolute / T2_R0 / n_items | 84 |
| absolute / T2_R0 / n_scenes | 36 |
| absolute / T2_R0 / n_found | 70 |
| absolute / T2_R0 / median_ape | 13.54 [10.78, 18.32] |
| absolute / T2_R0 / median_signed_found | -2.79 [-7.25, 2.90] |
| absolute / T2_R0 / missed_share | 0.17 |
| absolute / T2_R0 / share_le_10 | 0.38 |
| absolute / T2_R0 / share_le_20 | 0.64 |
| absolute / T2_R0 / mean_ape | 27.21 |
| absolute / T2_R0 / mean_ape_cap100 | 27.21 |
| absolute / T2_R0 / p90_ape | 100.00 |
| absolute / T2_R0 / plates / n_plates | 36 |
| absolute / T2_R0 / plates / median_ape | 13.07 [9.40, 21.58] |
| absolute / T2_R0 / plates / median_signed | 3.56 |
| absolute / T2_R0 / plates / mean_ape | 19.64 |
| paired_vs_R0 / CV | 13.91 [-2.23, 20.03]; n 84; n_scenes 36; p 0.9751; median_of_item_diffs 0.00; share_improved 0.38; share_worse 0.45 |
| paired_vs_R0 / T2_C2 | -15.84 [-87.73, -9.79]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs -2.49; share_improved 0.56; share_worse 0.27 |
| paired_vs_R0 / T2_R0 | -16.02 [-87.74, -10.22]; n 84; n_scenes 36; p 0.0100; median_of_item_diffs 0.00; share_improved 0.32; share_worse 0.00 |
| changed_by_truth / T2_C1 / changed_found | 27 |
| changed_by_truth / T2_C1 / chips_by_truth | 27 |
| changed_by_truth / T2_C1 / not_chips_by_truth | 0 |
| changed_by_truth / T2_C1 / not_chips | none |
| changed_by_truth / T2_C1 / median_ape_before | 895.13 |
| changed_by_truth / T2_C1 / median_ape_after | 9.16 |
| changed_by_truth / T2_C2 / changed_found | 27 |
| changed_by_truth / T2_C2 / chips_by_truth | 27 |
| changed_by_truth / T2_C2 / not_chips_by_truth | 0 |
| changed_by_truth / T2_C2 / not_chips | none |
| changed_by_truth / T2_C2 / median_ape_before | 900.23 |
| changed_by_truth / T2_C2 / median_ape_after | 9.16 |
| changed_by_truth / T2_R0 / changed_found | 27 |
| changed_by_truth / T2_R0 / chips_by_truth | 27 |
| changed_by_truth / T2_R0 / not_chips_by_truth | 0 |
| changed_by_truth / T2_R0 / not_chips | none |
| changed_by_truth / T2_R0 / median_ape_before | 859.00 |
| changed_by_truth / T2_R0 / median_ape_after | 9.16 |
| names_outside_table_kept_items / gravy | 35 |
| names_outside_table_kept_items / rice | 35 |
| names_outside_table_kept_items / soup | 8 |
| names_outside_table_found_items / rice | 35 |
| names_outside_table_found_items / soup | 8 |
| forced_carve_fell_back / kept_rows | 0 |
| forced_carve_fell_back / found_items | 0 |


## 15. Readings of the arm scorer, where the text is silent

The arm scorer prints these readings of the pre-registration where it is silent; they stand here word for word, in the scorer's own words (the generator does not check their content; `check` compares them with the input).

```text
1. Fallback (2.2, 3.7): the unit is the kept chain item.  A kept item is SERVED when its replay row exists, passes the row identity verdict (the collector's identity_pass, or for an amendment-A1 row the stage-2 verdict of docs/FULL_PLATES_CHAIN.md 1.3) and its v_stock equals R0, the published volume (V_hat of a row item; the run file's volume of a kept item that is no row), to 1e-6 relative.  A found item that is not served takes the published V_hat in every arm.  A plate whose replay row count equals the chain's published n_items but whose total of v_stock differs from the published tot_v_ape (1e-6 relative) is a failed plate: none of its items is served.  The total of a plate under an arm is the sum of the arm's volume over its served kept items plus, when at least one kept item of the plate is not served, the published R0 total minus the v_stock of the served items (so that an item that is not served contributes its v_stock in every arm).  A plate with at least one item that is not served is a fallback plate (row S13 leaves these plates out); the bands of 3.7 decide what happens to a root (reading 13).
2. Crashed cell: a plate with status pipeline_failure has no kept item and no replay row; every scored item is missed (volume 0, error 100) in every arm and the plate total is 0 (error 100); it passes stage 1.
3. D4 (3.5, DECISIONS_3 item 1): all scenes of the root are resampled with the generator and seed of boot2 (default_rng(0)), the two medians are taken over the changed items the replicate holds, a replicate that holds none is skipped and counted, interval and p-value use the B_eff replicates that were not skipped.  The changed items are defined by the computation: found items for which the three conditions of the cap hold and A t / 10 < V_C1 (DECISIONS_3 item 2).  boot2 unchanged on the changed items alone is reported next to it as `diagnostic_changed_items_only` (not used for the label).
4. S3 (version 4) gives family-clustered intervals for D2, D3, D6 and D9 only, B as the scene bootstrap, with the draws of frozen_score.boot2 and the family of each scored item as the cluster label (the clusters are the families that hold at least one scored item); D1 is not repeated (H1-F is its family form) and D4 and D5 are reported as not defined there (D5: a plate holds items of several families).
5. Flag 3 population: scored items of root main with true volume >= 80 mL (an item at exactly 80 mL is in).  Flag 5: an item is more than 10 points worse when APE(arm) - APE(arm without the cap) > 10 + 1e-9; the flag holds when the share of such items among the changed found items is above 0.25 + 1e-9 (stage 4's comparisons); with fewer than 20 changed found items it does not apply and is not raised (reading 20).
6. Labels: H1 SUPPORTED has precedence over NOT SUPPORTED when both conditions hold; no N < 100 rule (N is fixed at 200 and printed).  HA1 to HA5: REVERSED needs adjusted p < 0.05 and a point estimate above 0; a point estimate of exactly 0 is NOT SHOWN.  HA3 below 20 changed found items or from fewer than 8 scenes: NOT TESTED (reading 24), p = 1 in the Holm family of five, its descriptive interval is still printed.
7. REPLICATED / NOT REPLICATED compares the label of R1 to R5 (the unchanged scorer's labels on root main) with the first test's label after removing the sentence 'below the 1-point threshold ...' from both.
8. Mean error is reported both unbounded (mean_ape, as the development tables) and capped at 100 (mean_ape_cap100, as the first scorer's absolute table); shares within 10 and 20 % are inclusive.
9. Bands of S5: below 10, 10 to 20, 20 to 80, 80 and above (true volume, an edge goes to the upper band).  S6 uses the subsets of the first test's S3 to S6 (fresh / seen families, scenes without an old-pool mesh, convex / concave, recipe v1 / v2).  S8 counts every kept item that is no row as an extra (the chain's own extras and absorbed fragments are reported separately from rows_scenes).
10. S16: the 100 seeds 20270001 to 20270100 of the development stages, the registered intervals D1 to D6 and D9, a seeded copy of boot2 (tested equal to boot2 at seed 0); reported: how many intervals exclude 0, how many have an upper end below 0, the range of the two ends.
11. The consensus (2.2) of an item is the median of its volume under the arm over the three captures (a missed item 0, a crashed cell 0); of a plate total the median of the three plate totals; an item is identified across captures by (scene, gid) and its truth must be identical.  Two-capture consensus (S12) is the mean of captures 1 and 2 and of 1 and 3 (docs/VAL_REPEAT.md 8.4 (b)).
12. Missing roots (8.4, DECISIONS_3 item 5) come from the roots file, which is the launcher's record: a root of the roles main, sensor_nom, sensor_high, rep2, rep3 that is listed without a replay is a root whose replay was not completed.  main without a replay: `score` refuses.  sensor_nom without a replay: flag 2 counts as raised for every arm and S1 is reported as missing.  rep2 or rep3 without a replay (or not listed): HA5 is NOT TESTED with p = 1 in its Holm family, three captures are not recommended, D6 and the consensus rows that need them are reported as missing; R6 needs only R0 of the three chain runs and is NOT TESTED if one of the three chain runs is not listed.
13. Stage 1 (3.7, DECISIONS_5 item 8): `identity` writes one record per root that has a replay with the status PASSED (at most floor(0.02 n) failed plates and the median of R0 equal), FALLBACK (more than floor(0.02 n) and at most floor(0.10 n) failed plates, median equal: the root proceeds with the fallback) or NOT TESTED (more than floor(0.10 n) failed plates, or the median of R0 differs); the limits are integers (2 n // 100 and 10 n // 100).  `score` reads the records and applies the status itself: there is no --accept-fallback.  A NOT TESTED root is carried like a root without a replay (R0 = the published volumes): its arithmetic arms and everything that reads them are NOT TESTED or missing with the effects of 8.4.  `identity` never overwrites a record.  The one optional repair is declared by --repair-record (commit, sha256 of the repaired c2_arms.py, cause, failing plate ids, line of the text): stage 1 then runs again for every root into a NEW directory and `score` requires the same record.  `identity` logs the status and ids only (no volume, name or error); the record file holds the recomputed and the published median of R0 because the comparison needs both.  Exit code of `identity`: 0 every root PASSED, 2 a root is FALLBACK or NOT TESTED, 1 refused.
14. Capture recommendation (7.4, DECISIONS_5 item 11): three captures are recommended iff, for the arm that ships, the consensus lowers the median item error (HA5 SUPPORTED when FROZEN-2 ships, R6 SUPPORTED when FROZEN-1 ships; for C1 and C2 no test is registered and none is recommended) and the interval of D6t for that arm (X = T2(C1), X = R0; the consensus plate total minus the plate total of capture 1, median per-plate total volume error) does not lie wholly above 0 (lo > 0 does not hold).  D6t not available (a capture missing or NOT TESTED) or nothing decided (H1 NOT TESTED): not recommended.  D6p of the earlier draft is D6t.
15. S12: the median signed error of a consensus is taken over the items found in at least 2 of 3 captures (1 of 2 for a two-capture mean), i.e. where the consensus volume is positive.
16. The calorie read-outs D8, D8e and S17 are eval.fullplates_kcal.score_cell on a cell (ArmCell) that takes the arm scorer's own volumes (amendment A1, the fallback of 2.2) instead of the development convention of Cell.__init__; the kept items are those of the run JSON (runs/FROZEN1) joined with the replay's rows; a kept item that has no replay row or is not served takes its v_stock (published volume) in every arm.  S17's conversion factor is mass_volume_ml / v_stock by gate path (median); names priced differently between roots = names whose set of per-100-g calorie values (nutrition_per_100g.kcal of the run JSON) differs between two roots.
17. The joined rows carry asset_id and true_mass_g only when the roots file's scene list names the scan directories (`set<TAB>scan dir` lines): they are read from gt.json with the unchanged scorer's load_gt; otherwise the columns are empty.  Calories of path K per arm are given for the six arms of eval.fullplates_kcal (R0, CV, C2, C1, T2_C1, T2_C2).
18. sealed_mode.exit (DECISIONS_5): the replay's manifest field is read before any replay row is read (verify-rows, identity, score); a code other than 0 (or no code), or a sealed_mode block without the exit decision, refuses the root; a manifest without any sealed_mode block (a development replay) is not refused, and the identity record says that the field is absent.
19. No root e2only exists in the second test (2.1): the role is gone, S10 is not used (5).
20. Section 7.3 and 3.5: flag 3 (F3) takes its interval from the all-scenes frame (boot2_all_scenes: all scenes of root main resampled with default_rng(0), medians over the items of 80 mL and above the resample holds, empty resamples skipped and counted, interval and p from the B' draws not skipped); flags 1, 2 and 4 are boot2 on all items or plates.  A flag whose interval is not finite counts as raised (cannot be evaluated, 7.4).  Flag 5 applies with at least 20 changed found items (MIN_CHANGED) and is then raised when more than 25 % of them are more than 10 points worse; the count, the share and the items are in the record.
21. H1-F (7.1b): B = 100 x the registered B of the scene bootstrap (1 000 000 at B = 10 000; fewer at the smaller B of the tests), default_rng(0) created afresh, one rng.integers(0, 27, 27) draw of clusters per replicate taken 4096 replicates at a time (the same stream as one call per replicate: tested equal to the plain algorithm), percentiles 2.5 and 97.5, p from all B replicates; the clusters are the values of the column `family` of root main's scored items.  The summary carries L_F, U_F, the label SUPPORTED-F / NOT SHOWN-F, the line 'families as units: ...' and the fixed sentence of the pair (hypotheses.H1.h1f and .pair).
22. Replication rows (7.2): the first test's estimate and interval are the published summary's (first_test file, read as data); SE = half-width / 1.96; the 95 % interval of the difference is point +- 1.96 SE_diff and 'includes 0' is inclusive.  A row whose estimate or interval is missing on either side prints the label comparison only (no word).  The labels of R1 to R5 are compared after removing the 1-point sentence.
23. `label` is the bare label (the rules compare it); `label_printed` is the label followed by 'with k plates on the fallback' when a root it reads proceeds with the fallback (k = its failed plates; several roots: each named); H1, HA1 to HA4 and flags 1, 3, 4 and 5 read main, flag 2 reads v3b_nom, HA5 reads main, rep2 and rep3; R6 reads R0 only and carries no note.
24. HA3 is tested only with at least 20 changed found items from at least 8 distinct scenes (n_changed_scenes counts the scenes of the changed found items), otherwise NOT TESTED with p = 1 in the family of five; an item on the fallback is not a changed item (the change is defined on served rows); the Holm rank and threshold alpha / (5 - rank + 1) of each member are in its record.
25. R0 (decision 1 of the planner, version 4): R0 is the scorer's published volume: V_hat for a row item, and for a kept item that is no row the run file's volume_pipeline_ml (else volume_ml: M4).  The replay's v_stock is compared with it in stage 1 (1e-6 relative; also for kept items that are no rows) and used for nothing else; a kept item that is not served takes R0 in every arm.  The plate total of R0 is the sum of R0 over the served kept items plus the published total minus that sum on a fallback plate.  The median of R0 is recomputed from the published volumes before any fallback.  `identity` and `score` refuse a root without run JSON; a replay row whose kept item is not in the run JSON is refused.  On the development rows (no run table in the unit tests) a non-row item's v_stock stands in and every number is bitwise the earlier one.
26. `run` (decision 2 of the planner, version 4): stage 1 for every root that has a replay into --identity-out; if every root PASSED outright stage 2 follows in the same command; otherwise it stops after stage 1 (exit 2, nothing of any arm printed) and stage 2 is the person's second command `score` (after the optional repair, with `identity --repair-record` into a new directory when it was repaired).  The registered fixed sentence of 7.1b for a family interval that does not lie wholly below 0 is printed with 'includes 0' or 'does not lie wholly below 0' (the clause of version 3 was 'includes 0'); align it with version 4's words.
27. S12b: D6 and D9 on the items found in all three captures (found_all of the consensus table), the first scorer's boot2 on the rows of that stratum.  S13 is computed for main (D1 to D5 without its fallback plates, also when there are none), for every other root with k > 0 plates on the fallback (its suite without them) and for D6 and D9 without the plates that fell back in any capture; it decides nothing.
28. D6t of X = R0 needs the arms of rep2 and rep3 scored and only the run of main (8.4: D6t is NOT TESTED with a repeat capture that is NOT TESTED; main NOT TESTED does not remove it, decision 6 of the planner); D8, D8e and S17 are also computed for v3b_nom (contrasts D8_nom, D8e_nom; KCAL_SCORE_ROLES).  A plate of rows_scenes.csv without a scored ground-truth item is not counted among the plates (2.4) and its replay rows are dropped; the ids are in facts.plates_without_scored_item.
29. Main NOT TESTED (stage 1, 8.4): every flag, also F2 which reads v3b_nom, is NOT TESTED and counts as raised; H1-F is NOT TESTED with H1; R1 to R5 (the unchanged scorer's labels), R6 (R0 of the chain's runs) and D9 are still printed.  A root with a replay that is missing from the roots file or listed without a replay is not a stage-1 case: main without a replay is still refused (reading 12).  'with 1 plates on the fallback' is the literal wording of 3.7 for k = 1.
```
