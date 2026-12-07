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

The independent recomputation compared the quantities of the arm scorer's tables with its own. Equal: 120; different: 0; missing in the scorer's file: 0; not mapped: 3; exit code 0.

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
| generator | c2_results_doc.py | c6e5fed255af594d4ba60a6dcf692caaafa2afff811c154771230423376cfd9f |

The arm scorer's seal record: sha256 46fd095404e0f8898cf5440561bd3859d47de2344730a0226d2ff6fc8dad8564, commit abc123def456.
