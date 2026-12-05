# Blind second scorer for the CONFIRM pre-registration (track PAR / blindscore)

Status: finished on 2026-12-04, before the sealed scoring. Everything below comes from files in this repository (paths given) or from commands whose output is quoted from them.

**Result in one paragraph.** `pipeline/eval/par_blindscore.py` is a second implementation of the scoring of `docs/CONFIRM_PREREG.md`, written from the registered text and the column layout of the published rows only (numpy, pandas, standard library; it shares no code with the official scorer). It was frozen by commit `aa714ed811a77b71ada266b038b0783cec955576` before any official number of `results/frozen/dev/summary.*` was opened. Against the official DEV summary it reproduces **939 of 939** compared numbers, labels and flags with absolute difference 0 (EXACT 939, MC 0, DIFFERENT 0; the interval ends and p-values come out bit for bit, so the official bootstrap draws the same resamples). The frozen code itself gave EXACT 925, MC 0, DIFFERENT 1 and left the S4 rows uncomputed; both gaps were readings of the text where the literal reading was not my frozen default (case (b) twice, section 5), fixed in a new commit after the freeze. No bug of the scorer was found by the comparison (case (a): none); no official number lacks a reading of the text (case (c): none).

**Second rehearsal, validation rows (section 10).** The same scorer (one reader extension before the freeze: the `refine_mode` vocabulary of B15) on the 95 plate scenes of the validation rows (development data, not a test result; rows of commit `a8683386` of the other branch), frozen in commit `9805fb6163237be2ad79ae9a6bbd0c18d600c1bf` before the official validation summary was opened. Against that summary: **EXACT 1214, MC 0, DIFFERENT 0** (1185 numbers and 29 labels / flags, every leaf of the official summary compared, largest absolute difference 0, the family-clustered intervals of B2 included). Cases (a), (b), (c): none. The validation rows decide none of the readings that DEV left open (the percentile definition, A01, A09 and A10 among them); they exercise on real rows, for the first time, the manifest rows S3 (seen), S4 (with flags), S6 (v2), S8 and S11, the family-clustered intervals and the extra volume share, and all of them agree.

**Sealed rows (section 11).** The same scorer scored the 285 plate scenes of the sealed CONFIRM run (1209 scored GT items), frozen in commit `a6d4d3d28fd2d609eef17ffc50debf754965e6aa` (2026-12-04 20:11:29 -06:00) before any official summary of `results/confirm` was opened. Against the official main summary: **EXACT 1227, MC 0, DIFFERENT 0** (1198 numbers and 29 labels / flags, every leaf compared, largest absolute difference 1.56e-17, the bootstrap draws the same resamples). The published S1 / S2 / S9 tables: EXACT 65, DIFFERENT 2 (the interval ends of the S9 difference: the text fixes no draw order for two disjoint scene sets, case (b)). The exploratory E2-only root (S10): EXACT 1221, DIFFERENT 6, all in the arm NAM8 and all A09 (clusters of found-only statistics; case (b), and case (a) for the four ratio leaves where my committed switch was incomplete, fixed after the freeze with the frozen outputs kept); EXACT 1227 with the switch. The sealed rows decide A03 (the official 90th percentile is the linear one, in all 9 arms), A26 and, on the E2-only root, A09, and they confirm A04 and A25; no alternative reading of any switch changes a hypothesis label, a harm flag or the ship decision. The masks-first rows (family M) were not published: pending.

## 1. What was built

| file | what |
|---|---|
| `pipeline/eval/par_blindscore.py` | the scorer: `python pipeline/eval/par_blindscore.py --rows <dir> --out <dir> [--seed N] [switches]` |
| `pipeline/tests/test_par_blindscore.py` | 84 tests on small synthetic lists with hand-worked answers (82 at the DEV freeze) |
| `pipeline/eval/par_blindscore_compare.py` | `compare` (official `summary.json` against `blind.json`, writes `compare.md`) and `mc` (the 20-seed bound of the bootstrap noise); written after the freeze |
| `pipeline/tests/test_par_blindscore_compare.py` | 7 tests of the compare tool (3 at the DEV freeze): the committed DEV and validation comparisons are replayed, 15 negative controls for the keys new in the validation summary, the leaf coverage |
| `results/par_blindscore/dev/` | `blind.json`, `blind.md`, `compare.md`, `mc_spread.json`, `compare_frozen_commit_aa714ed8.md`, `switch_vs_official.md`, `mutation_test.txt` |
| `results/par_blindscore/val/` | the validation rows (section 10): `blind.json`, `blind.md`, `mc_spread.json`, `compare.md`, `official_summary.json`, `switch_vs_official.md`, `stress_paths.txt`, `mutation_test.txt`, `m_rows/` |
| `results/par_blindscore/scripts/` | `switch_vs_official.py`, `mutation_test.py`, `stress_val_rows.py` (the evidence scripts); for the sealed rows `switch_table.py`, `switch_fragment.py`, `compare_published_tables.py`, `s9_draw_check.py`, `a09_ratio_check.py`, `register_checks_no_switch.py`, `records_equal.py` (section 11) |
| `results/par_blindscore/sealed/`, `sealed_e2only/`, `sealed_e2only_a09/` | the sealed rows (section 11): `blind.json`, `blind.md`, `mc_spread.json`, `input_sha256.txt`, `input_provenance.txt` (the freeze), `compare.md`, `compare_published_tables.md`, `s9_draw_check.txt`, `switch_table.md`, `switch_changes.csv`, `register_checks_no_switch.txt`, `par_section.md` (the fragment for the results document) |

Input: a row directory with `rows_items.csv` (or `items.csv`), `rows_scenes.csv` and optionally `crash_rows.csv` (section 3.8). Output: `blind.json` (`meta`, `summary`, and `records`, the flat list `{quantity_id, section, arm_or_contrast, subset, statistic, value, ci_low, ci_high, n_scenes, n_items}` plus `note`, `p_boot`, `diagnostic`) and `blind.md` (hypothesis table, harm criteria, what ships, data checks, every record as a table row, the ambiguity register). 504 records on the DEV rows (501 at the freeze), 561 on the validation rows.

What it computes (section of the text): the per-arm volume, naming and calorie metrics of 3.2 to 3.6 for every arm (median strict APE with its interval, median signed error of found items and over all items, missed share per scene and per item, extras per scene, share of APE <= 10, mean capped APE, 90th percentile, per-scan volume APE, RNRI exact and price, naming accuracy among found, per-plate kcal APE and signed, per-item kcal APE, crashed scenes, runtime); the paired contrasts C1 to C7 and the interaction C8 (difference of medians on the common units, paired item differences, shares improved / worse); the intervals of 3.5 (scene-clustered percentile bootstrap, B = 10 000, a fresh `default_rng(seed)` per statistic, one `integers(0, n, (B, n))` draw, clusters in sorted order, the same draw for both arms) and the family-clustered intervals of B2; H1 to H5 with the labels of 7.1 / 7.2, the p-value of 3.5 and the Holm family of 4.2 / B9.3 (an untestable hypothesis enters with p = 1); the harm criteria of 7.3; the ship rule of 7.4; N and UNDERPOWERED (6.4); crash rows, absent cells and status handling (8.4, B9); the sensitivity rows S1 to S9 and S11 of section 5 (S1 / S2 and S9 from extra row directories, S10 and family M by running the tool on their roots with `--exploratory`); the decision-agreement rows of B15 with `--m-rows`; the extra volume share of B9.2.

Derived per-item values are recomputed from primitive columns (APE and signed error from `V_hat`, `V_g`, `found`; the `exact` flag from the two names with the four-step `norm_name` of M9; `k_ape`; the convex flag; the kcal population; missed share; `n_scored`); numbers are parsed exactly (Python `float`). The published derived columns are cross-checked and every disagreement is listed under "Data checks". Columns trusted because the rows hold no primitive for them: the per-scan totals `tot_v_*`, `tot_k_*` (they contain extras and absorbed fragments; cross-checked where no extra or fragment exists, 163 of 189 DEV cells, agreement to 2.2e-14), `extras`, `absorbed`, `n_items`, the `price` flag (needs the density / nutrition tables; only closed under "exact implies price"), `status`, `runtime_s`, `kcal_ok`, `any_mass_suspect`, `mass_suspect`, the manifest columns (`family`, `family_fresh`, `mesh_in_old_pool`, `recipe`, `volume_source`, `identity_exact`) and the convexity value itself.

## 2. Blindness record

Opened before the freeze (all allowed): `docs/CONFIRM_PREREG.md` (in full, appendix B included), and `results/frozen/dev/rows_items.csv`, `rows_scenes.csv`, `items.csv`, `crash_rows.csv` (data only). `items.csv` is byte-identical to `rows_items.csv`; `crash_rows.csv` holds only its header (no crash row on DEV). Names only, no content: the listings of `scripts/`, `pipeline/` and `pipeline/tests`, and existence tests for `pipeline/eval/__init__.py`, `conftest.py`, `pytest.ini`, `pyproject.toml`. `scripts/famm_seal_check.py` was executed as prescribed and never read. Not opened at any time: any `pipeline/eval/frozen_*.py`, `famm_*.py`, `valdev_*.py`, their tests, `docs/FROZEN_AUDIT.md`, `results/frozen/audit/`, `docs/FROZEN_CONFIG.md` (the arm names are in the row files and in 2.1), `results/confirm/`; the knowledge graph was not used. A reviewer subagent was given only the specification, my two files and the first 15 lines of two DEV row files, and no shell.

Opened after the freeze (step 3): `results/frozen/dev/summary.md` and `summary.json`.

Two disclosures. (1) Appendix B6 of the specification quotes DEV numbers of the official dry run (H1 -3.31 [-9.27, +1.84], C2 -3.84 [-9.93, +0.61], C3 -0.50 [-3.11, +2.07], median of paired item differences -1.93, 59 % better / 41 % worse, half-width 5.56). I read them while reading the text, before writing code; no line of the scorer was fitted to them, and the frozen scorer reproduces all of them (`compare_frozen_commit_aa714ed8.md`). (2) Before the freeze I ran the scorer on the DEV rows for crash testing only and read the table of data checks (published derived columns against my recomputation) and not one estimate; the checks `exact`, `price_ge_exact` and `price_closure` were hidden from that print so that no reading of the text was settled by the published flags.

## 3. Commits

| commit | content |
|---|---|
| `aa714ed811a77b71ada266b038b0783cec955576` | **freeze**: `par_blindscore.py` and `test_par_blindscore.py` |
| `b8aa926c6fd723b42a8aa7053ce1247523d8fb94` | after the freeze: A16 and A28 become switches with the literal reading as default (case (b)); tests follow |
| `b2ddd6970a2f15f94d7e4c9019e244292027544a` | compare tool and its tests, `results/par_blindscore/`, this document |
| `8d7899a3166f5bb2e4e4fffabe9a77e8e8ad4f76` | this document: what the keys of the official summary say about the readings |
| `f6a2748e1905558f5a51e154378c78ca719f47d8` | this table |
| `2fb09bc9e9049af8b1cfd523cb1d0b16cdbd7cc0` | validation rows, before the freeze: B15 reads the `refine_mode` vocabulary of the rows (one function, two tests) |
| `9805fb6163237be2ad79ae9a6bbd0c18d600c1bf` | **freeze for the validation rows**: `results/par_blindscore/val/{blind.json, blind.md, mc_spread.json}` and `val/m_rows/` |
| `2ee7a64afe8433738c9a0d0dc45e2d235eebec56` | validation comparison: `val/compare.md`, `val/official_summary.json`, `val/switch_vs_official.md`; compare tool maps the keys new since DEV |
| `c4ca384a6051d26ab7b9be4ec6e8fcaa44b12fe7` | stress test on perturbed validation rows (`val/stress_paths.txt`), mutation test of 107 mutants (`val/mutation_test.txt`) |
| `9c7af55cdea80f536190971ed313068103720940` | compare tool states its leaf coverage (S7 `n_scenes` compared), validation comparison regenerated (EXACT 1214), DEV re-run (EXACT 940), `val/mc_spread.json` regenerated, `scripts/family_order_check.py` and `val/family_order_check.txt` |
| the commit that adds section 10 | this document (a commit cannot name its own hash) |
| `a6d4d3d28fd2d609eef17ffc50debf754965e6aa` | **freeze for the sealed rows**: `results/par_blindscore/sealed/{blind.json, blind.md, mc_spread.json, input_sha256.txt, input_provenance.txt}` and `sealed_e2only/{blind.json, blind.md}` |
| `978f758dee183b7daedf7bee90d703bd9bf57820` | after the sealed freeze: comparison files, A09 switch completed for ratio statistics (case (a); default outputs unchanged), evidence scripts, 92 tests |
| the commit that adds section 11 | the switch table, the fragment `par_section.md`, this section, `c9_records` with switches (a commit cannot name its own hash) |

Git identity: the session has none; commits were made with `-c user.name=natejly -c user.email=141955513+natejly@users.noreply.github.com` (the identity of the other commits of this branch), no attribution line.

## 4. Comparison with the official DEV summary (step 4)

`python pipeline/eval/par_blindscore.py --rows results/frozen/dev --out results/par_blindscore/dev`, then `par_blindscore_compare.py mc` (seeds 0..20) and `compare`; the result is `results/par_blindscore/dev/compare.md` (every quantity: official | blind | absolute difference | verdict).

| run | EXACT | MC | DIFFERENT | official quantities not computed |
|---|---|---|---|---|
| final scorer (commit b8aa926c), `compare.md` | 939 | 0 | 0 | 2 (S3 fresh / seen: empty in the official summary, no manifest on DEV) |
| frozen scorer (commit aa714ed8), `compare_frozen_commit_aa714ed8.md` | 925 | 0 | 1 (C4 share_worse) | 5 (the two S3 rows and the three S4 rows) |

939 = 910 numbers (points, interval ends, p-values, Holm p-values, n's, medians of paired differences, shares) + 29 labels, flags and booleans (H1 to H5, H3b, six harm criteria for FROZEN1 / CAP / SEG, ships, UNDERPOWERED). EXACT means `|official - blind| <= 1e-9 max(1, |official|)`; the largest difference among the EXACT numbers is 0. MC would mean a difference within the spread (max - min) of the same blind value over the 21 seeds 0..20; that spread has median 0.007 and maximum 10.1 over 732 interval ends, so agreement to 1e-9 of every interval end and p-value means the same resamples. The compare tool was checked with a negative control (a point off by 0.001, a wrong label, an interval end moved by 5, a wrong ship: 4 DIFFERENT) and with the seed-1 output as the "blind" side (760 EXACT, 179 MC, 0 DIFFERENT).

Note added with section 10: the figures of sections 4 and 5 (939 compared leaves, 215 blind-only records) are those of the compare tool at commit b2ddd697. The tool now also compares the `n_scenes` leaf at the top of the S7 node (the validation review found it handled but not compared) and states a leaf coverage, so a re-run of the DEV comparison gives EXACT 940, MC 0, DIFFERENT 0 and 218 blind-only records (the three family-clustered records of C9 are new); `dev/compare.md` and `dev/switch_vs_official.md` were regenerated, every verdict is unchanged.

Official quantities not computed: only the two empty S3 rows (the official summary holds `{}`: DEV has no `family_fresh`). The official summary also holds the contrast C9 = NAM8 - BASE, which section 2.2 does not register; the compare tool computes it with the frozen engine (`--rows`) and it is EXACT too. Blind quantities the official summary lacks: 215 records, listed by section and statistic at the end of `compare.md` (among them the signed-error contrasts on found items, the missed share per item for contrasts, the per-scan mean and the kcal mean, the exact-level estimates of H3a / H4, the family-clustered intervals of B2, the S7 signed median and mean, the decision labels and the data checks).

## 5. The differences, classified (step 5)

* **(a) bug in my code: none found by the comparison.** One bug was found before the freeze, by fuzzing against a naive recomputation: the default float parser of pandas (`read_csv`, `to_numeric`) misreads the last bit of about one number in five (checked on 200 000 random numbers), which turned mathematically equal medians into unequal ones and changed the tie counts of the bootstrap p-values; the scorer parses with `float()` since the freeze (A23). The compare tool had one mapping error (the official `n` of scene-level statistics is the number of scenes, not items), fixed in the tool.
* **(b) the text allows two readings, the literal one reproduces the official number: two cases.**
  1. *A16, C4 `share_worse` (section 3.5).* Sentence: "the shares of items improved / worse". Readings: strict floating point comparison of the two APEs (literal), or treat a difference of at most 1e-9 as a tie (my frozen default, a robustness choice the text does not contain). The item s901008 / 2 of the contrast FROZEN1 - CAP has an APE difference of +6.4e-13; strict counts it as worse (14 of 66 = 0.2121, official), tolerant as tied (13 of 66 = 0.1970, frozen blind). Fix: `--tie-tolerance` (default 0 = strict; 1e-9 gives the old behaviour), applied to the improved / worse / tied shares and to "APE <= 10".
  2. *A28, S4 (section 5, B9.5).* Sentence: "scenes with no item whose manifest `mesh_in_old_pool` is true". Readings: an unset flag is not true, so a scene qualifies (literal; the official DEV summary computes S4 on all 21 scenes, equal to the primary rows), or a scene qualifies only when all its items carry the flag false (my frozen default: S4 skipped on DEV). Fix: `--s4-unknown not_true|exclude`, default `not_true`.
  Both defaults were flipped after seeing the official number; each flip rests on a reading of the quoted sentence, and each original default is still reachable by its switch.
* **(c) an official number that follows from no reading: none.**

What the shape of the official summary says about other readings (its keys, not its numbers): per-scan volume APE and per-plate kcal APE are medians with intervals (A02), the runtime is a median (A12), the contrasts report the signed error over all items with missed = -100 and not the found-only one (A08, reading (b); the blind scorer reports both and the found-only one has no official counterpart), the missed share of a contrast is the scene mean (A01) while the arm table also holds the item share, and the contrast list has a ninth entry C9 = NAM8 - BASE.

What the alternative readings do on DEV (`switch_vs_official.md`, produced by `results/par_blindscore/scripts/switch_vs_official.py`: each switch run on the DEV rows and compared with the official summary):

| alternative reading | EXACT | MC | DIFFERENT | not reproduced |
|---|---|---|---|---|
| default (reference) | 939 | 0 | 0 | |
| A16 `--tie-tolerance 1e-9` | 938 | 0 | 1 | C4 share_worse |
| A04 `--rnri-basis scenes` | 848 | 22 | 69 | RNRI exact / price of every arm and contrast: the official share is pooled over items |
| A03 `--pct-method lower` / `higher` / `nearest` | 930 | 0 | 9 | p90 of the nine arms: the official 90th percentile is linear (or midpoint, see section 8: at 66 items they coincide) |
| A25 `--subset-clusters all_scenes` | 934 | 4 | 1 | S5 concave n_scenes (21 against 18): the official clusters are the scenes holding a subset item |
| A28 `--s4-unknown exclude` | 926 | 0 | 0 | S4 not computed (13 official numbers without counterpart) |
| A03 `midpoint`, A05 `--name-norm collapse`, `--exact-source published`, A06 `--label-precedence not_supported`, A09 `--found-only-clusters nonempty`, A10 `--item-kcal-scope kcal_pop`, A11 `--mass-suspect-source items`, A23 `--item-values published`, A01 `--missed-share-basis items` | 939 | 0 | 0 | none: DEV cannot decide these readings |

## 6. Ambiguity register

The register is part of every output (`meta.ambiguities` in `blind.json`, last section of `blind.md`, full quotes and both readings). Compact form:

| id | section | ambiguity | default | switch |
|---|---|---|---|---|
| A01 | 3.1 M2, 3.6, 7.3(4) | missed share: mean over scenes (the wording of 7.3) or pooled over items | mean over scenes; both reported | `--missed-share-basis` |
| A02 | 3.6, M7, M10 | per-scan volume APE and per-plate kcal APE across scenes: median or mean | median (H5 is on medians); both reported | - |
| A03 | 3.6 | "90th percentile": linear interpolation or another quantile definition | linear (numpy default) | `--pct-method` |
| A04 | 3.3 M9, 3.5 | RNRI: pooled share over items or mean of per-scene shares | pooled over items | `--rnri-basis` |
| A05 | 3.3 M9 | `norm_name` details (blank collapsing, punctuation set); exact flag recomputed or published | literal, recomputed | `--name-norm`, `--exact-source` |
| A06 | 7.1 | U < 0 and L > -2.0 can both hold: which label wins | SUPPORTED | `--label-precedence` |
| A07 | 7.2 H4 | "SUPPORTED WITH CAVEAT" only on a price-level SUPPORTED, exact interval = unadjusted CI with U < 0 | as stated | - |
| A08 | 3.5, M6 | signed-error contrast: common found units, all items (missed = -100), or each arm's own found items | common found units; the other two reported | - |
| A09 | 3.5 | clusters of found-only statistics: all scenes or scenes holding a unit | all scenes | `--found-only-clusters` |
| A10 | 3.4 | per-item kcal APE scope: non-suspect items of all scenes or of the kcal population | all non-suspect items | `--item-kcal-scope` |
| A11 | 3.4 | `any_mass_suspect`: published scene column or OR of the item flags | published | `--mass-suspect-source` |
| A12 | 3.6 | runtime per scene: mean or median | both reported | - |
| A13 | 5 S9 | two disjoint scene sets compared: unpaired, independent resampling | unpaired | - |
| A14 | 5 S1 / S2 | scene missing one arm in the variant root | left out, not a crash row | - |
| A15 | 6.4, 7.1 | NOT SUPPORTED becomes INCONCLUSIVE when N < 100: for H1 only | H1 | - |
| A16 | 3.5, 3.6 | strict float comparisons or 1e-9 ties (improved / worse / "<= 10") | strict (changed after the freeze) | `--tie-tolerance` |
| A17 | 7.4 | "lower point estimate of median strict APE": absolute medians (same order as the deltas) | absolute medians | - |
| A18 | 3.5, B2 | draw convention of the bootstrap (one `integers(0, n, (B, n))` draw per statistic, sorted clusters, the same draw for both arms) | as stated; confirmed by DEV | `--seed` |
| A19 | 3.1 M2, 8.4 | crash cell: extras 0, per-scan APE 100 and -100, absent cell = crash | as stated | - |
| A20 | 3.3 M9 | `price` flag trusted and closed under "exact implies price" | closed | - |
| A21 | B15 | decision agreement of family M: string equality, "accepted" = contains "accept" or begins with "refine" (the validation rows publish `refine` / `refused`), 2 % of volume | as stated | `--m-rows` |
| A22 | B9.2 | extra volume share: published column, else derived where no fragment was absorbed | published, else derived | - |
| A23 | 3.7 (4) | per-item values recomputed (exact parse) or the published columns read | recomputed | `--item-values` |
| A24 | 3.1 M0, M2 | an item without a row in a cell that is no crash cell: missed (listed under checks) or an assertion | missed | - |
| A25 | 3.5, 5 | clusters of an item-level subset row: scenes holding a subset item or every scene | scenes with items; confirmed by DEV | `--subset-clusters` |
| A26 | 3.5, 3.6 | median of an even count: mean of the two middle values or the lower one | mean | - |
| A27 | B2, B9.2 | items with an empty family form one cluster; the extra share of a crash cell is undefined | as stated | - |
| A28 | 5 S4, B9.5 | unset `mesh_in_old_pool`: "not true" (the scene qualifies) or excluded | not true (changed after the freeze) | `--s4-unknown` |

Which readings the DEV rows (section 5) and the validation rows (section 10.5) decide, and which stay open: 10.5 and 10.8. Changes since the DEV freeze: the text of A21 names the `refine_mode` vocabulary of the validation rows (`refine` / `refused`, 10.3); A22 is decided (published column, 10.5).

## 7. How good is the check itself

* Tests: 84 + 5 = 89, all passing (82 + 3 at the DEV freeze; section 10 added two tests of the `refine_mode` vocabulary and two of the validation comparison; `python -I -W error -m pytest -q pipeline/tests/test_par_blindscore.py pipeline/tests/test_par_blindscore_compare.py -p no:cacheprovider`). The hand-worked list "HAND" (6 scenes, 12 items, V_g = 100) contains a crash row (FROZEN1 / s3), a scene with a single item (s2), a tie at the median (BASE: 20 and 20), an arm with a missing item (CAP / s6 / 2), a missed item inside a live cell, plural / case / hyphen names, an item exactly on the convexity cut 0.8411, a mass-suspect scene and a scene that is not `kcal_ok`; expected values for every registered quantity, contrast, sensitivity row (S3 to S8, S11) and switch were derived by hand from the text.
* The bootstrap engine is vectorised; it equals a naive loop with the same generator exactly (medians, bit for bit; means, quantiles and ratios to 1e-12), at sizes up to 285 clusters, with empty clusters and heavy ties. Ten randomized small lists per run (one scene upwards, crash cells, missed items, coarse volumes) are checked against plain loops over the published columns (point estimates, interval ends, p-values); 80 further random lists in scratch scripts gave 0 mismatches.
* Mutation test (`results/par_blindscore/scripts/mutation_test.py`, `results/par_blindscore/dev/mutation_test.txt`): 104 deliberate bugs (thresholds, strictness of inequalities, p-value formula, Holm, labels, harm and ship rules, sign of contrasts, subset masks, crash handling, switches) were applied one at a time to a copy of the scorer; the tests kill 100; the 4 survivors are equivalent mutants (an absent cell already has status `pipeline_failure`; an `infra_rerun_ok` cell is never `pipeline_failure`; `found` is applied again after the price closure; a floating point APE is never exactly 10.0). The survivors of the first rounds (SEG kcal tolerance, crash-cell extras, capped mean, family cluster order, absorbed fragments in the `n_items` check, H4 caveat, component-rule boundaries, harm criteria wired through `score_root`, sign classes, exact column of the hypothesis table) were closed with new tests before the freeze; the last round (tie tolerance, S4) closed its three survivors in commit b8aa926c. Rerun on the final scorer for the validation rows (`results/par_blindscore/val/mutation_test.txt`): 107 mutants (three new ones for the `refine_mode` vocabulary), 103 killed, the same four equivalent survivors.
* A blind reviewer (a fresh agent that saw only the text and my files) found no place where the code contradicts the text; its findings (unlisted choices A24 to A27, error instead of silent fallback for a missing `price` column or both mass-suspect sources and for non-finite published values in live cells, exit status 3 for failed secondary rows, sign notes of B2 and B19.7, diagnostic tags for GTM / ORN rows, an exploratory flag for B12 roots, the exact level next to price in the hypothesis table) were applied before the freeze.
* The published derived columns of the DEV rows are reproduced from the primitives: `ape`, `signed`, `k_ape` bit for bit (max difference 0, 594 rows), `exact` flags 594 of 594, `convex` 66 of 66, `kcal_pop`, `n_scored`, `missed_share` and `n_items` (found + absorbed + extras) in all 189 cells, `tot_v_sgn` and `tot_k_sgn` to 2.2e-14 in the 163 cells with no extra and no fragment, price implied by exact in all 417 exact rows.
* Speed: a synthetic list of the sealed size (285 scenes, 9 arms, about 1140 items) takes about 10 s at B = 10 000 (the sealed list has 1209 items).

## 8. What the DEV comparison cannot tell, and residual risks

* Readings DEV cannot decide (table in section 5): A01, A05 (both switches), A06, A09, A10, A11, A23. If a sealed number differs, try these switches first. The 90th percentile cannot separate linear interpolation from the midpoint definition at 66 items (virtual index (66 - 1) x 0.9 = 58.5), and at 381 items (the validation rows) it cannot separate any two definitions (virtual index (381 - 1) x 0.9 = 342.0, an integer: linear, lower, higher, nearest and midpoint all return the 342nd order statistic); at 1209 items it can ((1209 - 1) x 0.9 = 1087.2).
* Paths exercised on synthetic data only, never on a real row directory: crash rows and absent cells, missed items, the manifest columns (S3, S4 with flags, S8, S11), variant roots (S1, S2), the S9 root, family M (B15), `--exploratory`, the family intervals with real family names. The sealed rows will be the first real test of these. Status after the validation rows (section 10.8): the manifest columns (S3 seen, S4 with flags, S6, S8, S11), the family intervals with real family names, family M (B15) and `--exploratory` have run on real rows; crash rows, absent cells, missed items, variant roots and the S9 root have not (section 10.7 runs them at scale on perturbed copies of real rows).
* Trusted columns (section 1), in particular the per-scan totals and the `price` flag; the `crash_rows.csv` log is cross-checked against `status` but its log paths are not read.
* Not implemented: verification of `rows.sha256` / `SEAL.json` and of the scene-list hash (the scorer reads published CSVs, not run JSONs); the S9 trigger (more than 5 % of accepted scenes absent for T2 failure needs `confirmcap_summary.json`); the identity of `lidar_params` for S1 / S2 (the variant directories are taken to hold only qualifying scenes, A14).
* The layout of the validation rows was seen on 2026-12-04 (section 10.3; until section 10 was written this bullet said it had not been seen). The tool needs the columns of 3.8 and is tolerant of missing optional ones (it stops with a message when `price` is missing, when neither `mass_suspect` nor `any_mass_suspect` exists, when a live cell lacks its per-scan numbers).
* Published-row observation (not a scorer problem): in the DEV cell CAP / s902036 the per-scan volume (tot_v_sgn) implies a kept volume of 159.9925 mL, 0.0735 mL below the sum of the three row volumes (160.066 mL) although the cell has one extra item; an extra cannot have a negative volume, so one volume field used by the per-scan total differs from `V_hat` by a few hundredths of a percent. The check `leftover_v` of `blind.md` lists it; nothing else of the 189 cells is off.

## 9. Commands for another row directory

From the work directory, python of the project venv (`/home/nate/venvs/foodseg-cls/bin/python`), `nice -n 10`:

```
# 1. score a root (validation rows first, then the sealed rows); <ROWS> holds rows_items.csv, rows_scenes.csv, crash_rows.csv
python pipeline/eval/par_blindscore.py --rows <ROWS> --out results/par_blindscore/<name>
#    sealed main root with the sensor variants (S1 / S2), the S9 root and the masks-first root (B15), when they exist:
python pipeline/eval/par_blindscore.py --rows <ROWS_MAIN> --variant-rows <ROWS_V3B_NOM> --variant-rows <ROWS_V3B_HIGH> \
    --s9-rows <ROWS_S9> --m-rows <ROWS_FAMILY_M> --out results/par_blindscore/<name>
#    exploratory roots (S10 e2only, family M scored alone): labels are not printed
python pipeline/eval/par_blindscore.py --rows <ROWS_E2ONLY> --exploratory --label S10_e2only --out results/par_blindscore/<name>_e2only
# 2. the bound of the bootstrap noise (21 seeds, at most 8 processes), then the comparison with the official summary
python pipeline/eval/par_blindscore_compare.py mc --rows <ROWS> --out results/par_blindscore/<name> --work <scratch dir>
python pipeline/eval/par_blindscore_compare.py compare --official <ROWS>/summary.json --blind results/par_blindscore/<name>/blind.json \
    --mc results/par_blindscore/<name>/mc_spread.json --rows <ROWS> --set-name <DEV|VAL|SEALED> --out results/par_blindscore/<name>/compare.md
```

Exit status: 0 done, 2 an assertion failed (nothing scored, no metric printed; `--force` continues and lists the failures), 3 done but a secondary block (section 5 rows, B15) failed (outputs written). `compare` lists every key of the official summary that it has no mapping for ("official quantities not computed") instead of skipping it; the sealed official summary may hold sensitivity keys (S1, S2, S9, S10, the `family_status` counts of S3) that `SENS_MAP` in the compare tool does not know: extend the map. Nothing is dropped silently: `compare.md` states the number of leaves of the official summary, of compared rows and of listed ones, and the difference must be 0. Switches (all in `--help`): `--missed-share-basis`, `--pct-method`, `--rnri-basis`, `--name-norm`, `--exact-source`, `--label-precedence`, `--found-only-clusters`, `--item-kcal-scope`, `--mass-suspect-source`, `--item-values`, `--subset-clusters`, `--tie-tolerance`, `--s4-unknown`, `--no-family`, `--no-sensitivity`, `--boot`, `--seed`.

Reproduce this document's DEV run: `python pipeline/eval/par_blindscore.py --rows results/frozen/dev --out results/par_blindscore/dev`; `python pipeline/eval/par_blindscore_compare.py mc --rows results/frozen/dev --out results/par_blindscore/dev --work <scratch>`; `python pipeline/eval/par_blindscore_compare.py compare --official results/frozen/dev/summary.json --blind results/par_blindscore/dev/blind.json --mc results/par_blindscore/dev/mc_spread.json --rows results/frozen/dev --out results/par_blindscore/dev/compare.md`. The scorer hash recorded in `blind.json` (`meta.script_sha256`) is that of commit b8aa926c. The validation run (section 10) has its own hash, `e2403e7753ea2ce21ed2c7ab654e38edef7ff431e2081e432223436a46c64d5e` (scorer commit 2fb09bc9); the sealed run is to be scored with the scorer of the current head, whose hash is printed in the first lines of `blind.md`.

## 10. Validation rows (2026-12-04)

Second rehearsal before the sealed rows, on **development data**: the 95 validation plate scenes (381 scored GT items, 9 arms, five food families); not a test result. Everything below comes from files in this repository (paths given) or from commands whose output is quoted from them. The rows are those of `results/frozen/val` at commit `a8683386` of the other session's branch; they are not in this work tree (export in 10.2).

### 10.1 Result

* **Freeze: commit `9805fb6163237be2ad79ae9a6bbd0c18d600c1bf`**: `results/par_blindscore/val/{blind.json, blind.md, mc_spread.json}` and `val/m_rows/` (the masks-first rows scored alone). Committed defaults (scorer commit `2fb09bc9`, `meta.script_sha256` `e2403e7753ea2ce2...`), main root with `--m-rows`; written and committed before `summary.json` of the validation set was extracted from the archive.
* **Main root: EXACT 1214, MC 0, DIFFERENT 0** against `results/par_blindscore/val/official_summary.json` (byte copy of `results/frozen/val/summary.json`, sha256 `ea7fb47e69e115042a594567975ac54e330c89e261f431f377cee72171d3e51c`); table in `results/par_blindscore/val/compare.md`. 1185 numbers and 29 labels / flags / booleans, which are all 1214 leaves of the official summary (`B`, `arms` and the prose list `mismatches` left out); the largest absolute difference among the EXACT numbers is 0 (interval ends and p-values come out bit for bit); over 774 interval ends the spread of the blind value across 21 seeds has median 0.0157 and maximum 3.05, so the agreement means the same resamples. Official quantities not computed: one node without a leaf (`S3_fresh_families` is `{}` in the official summary: no fresh family among the validation scenes). Blind quantities without an official counterpart: 215 records (list at the end of `compare.md`).
* **Masks-first rows (`famm/m_rows`, 1524 item rows, 380 scene rows): no official number was compared.** `summary.json` holds none, and the other official files of `results/frozen/val` (among them `famm/famm_dev.*`) were not opened: the instructions of this step name the official summary only. What was checked: the published derived columns of these rows equal the blind recomputation from the primitives (`val/m_rows/blind.md`, data checks: `ape`, `signed`, `k_ape` 1524 of 1524 bit for bit, `exact` 1524 of 1524, `missed_share`, `kcal_pop`, `n_scored`, `n_items`, `leftover_*`, `extra_vol_share` in 380 of 380 cells, `tot_v_sgn` / `tot_k_sgn` to 4.4e-14 in the 328 cells without extras; no check with a disagreement), and the decision-agreement rows of B15 are in `val/blind.md`.
* **Cases (a) none, (b) none, (c) none**: no quantity differed. The only change of the scorer before the freeze was a reader extension (10.3), not a correction.
* **Decided and open readings: 10.5. Untested before the sealed rows: 10.8. Commands for the sealed rows: 10.9.**

### 10.2 Inputs and blindness record

* Export, from the work directory: `git archive --output=/home/nate/data/foodseg_par/blindscore/val_a8683386.tar a8683386 results/frozen/val` (the other branch was not touched). Before the freeze only six members were extracted: `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv` and the same three under `famm/m_rows/`; `summary.json` and `summary.md` after the freeze commit. sha256: `rows_items.csv` `3985a242d0e061d8...`, `rows_scenes.csv` `6a09cee28ee123bd...`, `crash_rows.csv` `ff029a7b2593b9f8...`; masks-first `rows_items.csv` `3a81f117817fe6005...`, `rows_scenes.csv` `084fba5997e2394...` (the first three are also in `meta.input_files` of `val/blind.json`).
* Opened before the freeze (all allowed): `docs/BLIND_SCORE.md`, `docs/CONFIRM_PREREG.md` (in full), the six row files (data only: headers, counts, value sets, the static columns across arms and roots, the `refine_mode` column against the published gains), `results/frozen/dev/rows_items.csv` and `rows_scenes.csv` (data only, for the layout comparison), the files of this track (scorer, compare tool, tests, scripts, `results/par_blindscore/`, my scratch notes `STATUS.md` and `OPENED_FILES.txt`), and the names and sizes of the files of `results/frozen/val` (`git ls-tree -r -l a8683386 -- results/frozen/val`; content not read).
* Opened after the freeze: `results/frozen/val/summary.json` and `summary.md`, and `results/frozen/dev/summary.json` (key paths only, to see which keys the validation summary added).
* Not opened at any time: any `pipeline/eval/frozen_*.py`, `famm_*.py`, `valdev_*.py`, their tests, `pipeline/tools/audit_recompute.py`, `docs/FROZEN_AUDIT.md`, `results/frozen/audit/`, `docs/FROZEN_CONFIG.md`, `docs/VAL_DEV_TABLE.md`, `results/confirm/`; the knowledge graph was not used. Also not opened, by choice: everything else under `results/frozen/val` (`famm/famm_dev.*`, `tables.*`, `recompute.*`, `kcal_*`, `a5_*`, `jobs_sacct.tsv`, `runs_json.tar.gz`, ...).

### 10.3 Layout of the validation rows (step 1)

| | DEV rows | validation rows |
|---|---|---|
| `rows_items.csv` | 25 columns, 594 rows | 26 columns: the DEV columns in the same order plus `identity_exact` (last); 3429 rows = 9 arms x 381 items |
| `rows_scenes.csv` | 19 columns, 189 cells | 24 columns: the DEV columns in the same order plus `extra_vol_share`, `refine_mode`, `refine_gain_all`, `refine_gain_obj`, `carve_used`; 855 cells = 9 arms x 95 scenes |
| masks-first root | - | the same 26 / 24 columns, arms BASE, CAP, SEG, FROZEN1, the same 95 scenes (1524 item rows, 380 cells); the static columns (truth, family, manifest) equal the main rows in every row |
| content | no crash cell, no missed item | `found` = 1 in all 3429 rows, status `ok` in all 855 cells, `crash_rows.csv` header only; `variant` iphone_v2; `family_fresh` false everywhere (five families: Falafel 95 items, Kiwi 91, Tomato+Tomato_slice 88, Crab cake 78, Yeast_bread 29); `mesh_in_old_pool` true for 86 items in 58 scenes (37 scenes, 140 items without); `identity_exact` false for 64 items in 15 scenes; `volume_source` mesh_weld for 22 items in 6 scenes; recipe v1 50 scenes / 197 items, v2 45 / 184; convex 315 items, concave 66 |

All the row files have CRLF line ends (the default of the `csv` writer of Python's standard library; `crash_rows.csv` has the header `arm,scene,status,failure_reason,log`). The layout fits: the table reader of the scorer (`build_tables`) read both roots unchanged, and every data check of 3.8 passed except two entries that concern one cell (10.6). **One extension, before the freeze (commit `2fb09bc9`).** The `refine_mode` column of B15 holds exactly two values, `refine` (831 cells of the main rows, 372 of the masks-first rows) and `refused` (24 and 8). The text of B15 says "accepted", "refused" and "none" and names no column values; A21 read "accepted" as a value containing the word "accept"; on these rows that would have counted no scene as accepted in exactly one order. New function `refine_accepted` (a value containing "accept" or beginning with "refine" is accepted; "refused", "none" and empty are not), the A21 text of the register and two tests (`test_refine_accepted_vocabulary`, `test_family_m_decision_agreement_with_the_vocabulary_of_the_validation_rows`); the change is confined to the B15 decision-agreement block (the predicate, its use, the note of one record and the A21 text of the register); no formula of a registered metric changed. B14 describes the automatic order as accepting a refinement at a held-out gain of at least 0.30: that rule fits 846 of the 855 cells of the main rows on `refine_gain_all` (826 of 831 `refine` cells at or above 0.30, 20 of 24 `refused` cells below); in the masks-first rows all 8 `refused` cells have `refine_gain_all` >= 0.43 and `refine_gain_obj` >= 0.47, so there the mapping rests on the words, not on a gain.

### 10.4 The comparison (step 3)

The compare tool lists every official key it cannot map instead of skipping it; the validation summary has these keys that the DEV summary did not, and the tool was extended for each (nothing else was unmapped, except the empty `S3_fresh_families`):

* `absolute.<arm>.median_ape_family_clustered` (B2, 9 arms), `absolute.<arm>.extra_volume_share_mean` (B9.2, 9 arms);
* `contrasts.<C>.{median_ape, rnri_exact, rnri_price}_family_clustered` for C1 to C7 and C9 (node `n`, `n_scenes` = number of family clusters, `point`, `lo`, `hi`, `p`); the blind side of C9 (not registered) is computed with the frozen engine, the family-clustered records of C9 added to that computation;
* `hypotheses.H1 / H2 / H3a / H4 .family_clustered` and `hypotheses.H3b.upper_family_clustered`, compared with the family-clustered record of C1, C6, C3 (price), C7 (price) and C3 (median APE, upper end);
* sensitivity keys `S3_seen_families` (now filled), `S4_scenes_without_an_old_pool_mesh` (the DEV summary called it `S4_no_mesh_in_old_pool`; both names stay mapped), `S6_recipe_v2`, `S8_volume_source_mesh_repaired_meshfix`, `S8_volume_source_mesh_weld`, `S11_identity_bit_exact_scenes`, `S11_identity_roundoff_only_scenes`.

Composition of the 1214 compared quantities: 187 family-clustered, 9 extra volume share, 143 sensitivity rows (91 of them under keys new or renamed since DEV), 360 other absolute estimates, 460 other contrast quantities (C1 to C9), 55 hypothesis / harm / ships entries. `--set-name` names the row set in the title of `compare.md`. Tests (`pipeline/tests/test_par_blindscore_compare.py`): the committed comparison replays all EXACT (without C9, which needs the row files: 1139 rows and the 75 C9 leaves listed as not computed), the leaf coverage is 0 on the DEV and on the validation summary, and 15 negative controls (one blind record moved at a time, no allowance for bootstrap noise) show that each new key family is compared with the intended record and that a wrong value is caught, hypotheses and contrasts together.

**Leaf coverage and a regenerated noise bound (commit named in section 3).** The fact-check of this section found that the tool listed every key it could not map but treated the `n_scenes` leaf at the top of the S7 node as handled without comparing it, and listed only four of the six leaves of a contrast node without a blind record. Both are fixed: that leaf is compared (EXACT, 21 on DEV, 95 here), a node without a blind record lists its `n` and `n_scenes` too, and `compare.md` now states the number of leaves of the official summary, of compared rows and of listed ones, whose difference must be 0 (validation 1214 - 1214 - 0, DEV 940 - 940 - 0; two tests). The 21-seed bound `val/mc_spread.json` was regenerated with the tool that also computes the family-clustered records of C9 (395 quantities, 774 interval ends; the 392 entries of the file in the freeze commit are identical); `val/blind.json` and `val/blind.md` of the freeze are untouched and the head scorer reproduces them record for record (same `script_sha256`). `val/compare.md` and `val/switch_vs_official.md` were regenerated (1214 compared leaves, same verdicts).

### 10.5 What the validation rows decide

`val/switch_vs_official.md` (from `results/par_blindscore/scripts/switch_vs_official.py --rows <val> --official <summary.json> --mc val/mc_spread.json --set-name VAL`): every alternative reading run on the validation rows and compared with the official summary.

| alternative reading | EXACT | MC | DIFFERENT | after the validation rows |
|---|---|---|---|---|
| default (reference) | 1214 | 0 | 0 | |
| A04 `--rnri-basis scenes` | 1121 | 16 | 77 | decided on DEV, confirmed: RNRI is a share pooled over items |
| A25 `--subset-clusters all_scenes` | 1209 | 4 | 1 | decided on DEV, confirmed: S5 concave `n_scenes` is the number of scenes holding a subset item |
| A03 `--pct-method` lower / higher / nearest / midpoint | 1214 | 0 | 0 | **open between linear and midpoint only, and the validation rows do not separate them**: at 381 items the virtual index is (381 - 1) x 0.9 = 342.0, so all five definitions return the order statistic at 0-based position 342 (the 343rd smallest; the official p90 of every arm is that value); DEV had excluded lower, higher and nearest by a run, and by arithmetic on the positions it excludes the other numpy definitions as well (at 66 items only linear and midpoint give 58.5; at 381 items the five interpolating ones give 341.9 to 342.8, inverted_cdf, averaged_inverted_cdf and closest_observation give 342.0). At 1209 items the positions are linear 1087.2, midpoint 1087.5, higher 1088, and lower and nearest 1087 (those two coincide at 66, 381 and 1209 items) |
| A01 `--missed-share-basis items` | 1214 | 0 | 0 | **open**: no missed item in any arm (`found` = 1 in 3429 of 3429 rows), both bases give 0 |
| A09 `--found-only-clusters nonempty` | 1214 | 0 | 0 | **open**: every item is found, every scene holds a unit |
| A10 `--item-kcal-scope kcal_pop` | 1214 | 0 | 0 | **open, and not decidable by a comparison with this kind of summary**: the official summary (DEV and validation) reports no per-item kcal statistic (`kcal_item_ape_*` are among the 215 blind-only records) |
| A16 `--tie-tolerance 1e-9` | 1214 | 0 | 0 | decided on DEV (strict); no near tie on these rows |
| A28 `--s4-unknown exclude` | 1214 | 0 | 0 | decided on DEV; the flags are all set here (S4 = 37 scenes, 140 items, as the official row) |
| A05 `--name-norm collapse`, `--exact-source published`; A06; A11; A23 | 1214 | 0 | 0 | **open**: no difference on these rows (the published `exact` flag equals the literal recomputation in 3429 of 3429 rows) |

Decided or confirmed by the validation rows without a switch of their own:

* **A22 (extra volume share), consistent; the published value is used as it stands.** The official `extra_volume_share_mean` of ORN_T0 equals the mean of the published `extra_vol_share` over the 95 cells, including the negative share of ORN_T0 / s992225 (10.6), and not that mean after clipping the share at 0 (`results/par_blindscore/val/official_summary.json`, key `absolute.ORN_T0.extra_volume_share_mean`, against the 95 published values of `rows_scenes.csv`: the clipped mean is larger by 3.5e-5). That excludes a clip of the published value; it does not separate the published share from the share derived without a clip (they agree to 5e-16 in all 855 cells). The derived fallback of the scorer (used only where the column is absent, as on DEV) does clip the share to [0, 1], a robustness choice that is not in the text of B9.2; with the column present it changes nothing but the data-check entry `extra_vol_share` for that one cell.
* **A18 (draw convention), confirmed on a new object**: the family-clustered bootstraps (B2, 5 clusters in sorted order of the family name, one `integers(0, 5, (B, 5))` draw per statistic, the same draw for both arms, p-value formula of 3.5) agree to the last bit in all 187 compared rows (90 distinct interval ends and p-values that depend on the draws; the rest are points and counts). `results/par_blindscore/scripts/family_order_check.py` (output `val/family_order_check.txt`) numbers the five clusters in every one of the 120 possible orders and counts how many of the 90 draw-dependent official values each reproduces: the sorted order reproduces all 90, the best other order 62 (median over the other orders 52), so the sorted order is the only one consistent with the official numbers. The five names sort the same way case-sensitively and case-insensitively, so the comparator itself stays untested (10.8).
* **A15 (INCONCLUSIVE below N = 100 for H1 only), consistent**: N = 95, the official H2 and H4 labels are NOT SHOWN, not INCONCLUSIVE, and H1 SUPPORTED stands.
* **A26 (median of an even count = mean of the two middle values), confirmed**: medians over 22 (S8 welded), 64 (S11 round-off), 66 (S5 concave), 140 (S4) and 184 (S6 v2) items agree to the last bit; the other reading (the lower middle value) would differ unless the two middle values coincide.
* **The subset definitions of section 5 and B9.5, exercised on real rows for the first time and agreeing**: S3 seen (item level, all 381 items), S4 with the flag set (scene level, 37 scenes and all their 140 items), S6 v2 (45 scenes), S8 (scene level: 89 scenes / 359 items with a repaired-mesh item, 6 scenes / 22 items welded only), S11 (scene level by `identity_exact`: 80 scenes / 317 items bit exact, 15 / 64 round-off only).
* Untouched by these rows and still open: A06, A07 (H4 is NOT SHOWN), A17 (FROZEN1 ships by the first row of 7.4). A02, A08 and A12 stay as decided on DEV (the official summary reports the per-scan and per-plate estimates as medians, the runtime as a median, and the contrasts carry the signed error over all items).

### 10.6 Observations on the published rows (not scorer problems)

* **ORN_T0 / s992225**: one extra item, but the per-scan volume (`tot_v_sgn`) implies a kept volume 0.551 mL below the sum of the row volumes (the published `extra_vol_share` is -0.00334): the same kind of observation as the DEV cell CAP / s902036 (section 8), with 0.551 mL instead of 0.0735 mL; the entries `leftover_v` and `extra_vol_share` of the data checks in `val/blind.md` list it, no other of the 855 cells is off. An extra cannot have a negative volume, so a volume used by the per-scan total differs from `V_hat` of a row in that ORN_T0 cell.
* No absorbed fragment in any cell (`absorbed` = 0 in 855 of 855), 53 cells with extras (BASE 18, CAP 25, FROZEN1 2, NAM8 2, ORN_T0 2, ORN_T2 3, SEG 1, GTM none).
* Masks-first rows scored alone (exploratory, `val/m_rows/blind.md`, no official counterpart; blind numbers only): H1 (FROZEN1 - BASE) -1.90 [-3.71, -0.08], its family-clustered interval [-7.11, +0.78] disagrees about the sign (flagged by B2); CAP against BASE carries the extras-per-scene harm flag. B15 (`val/blind.md`): the `refine_mode` differs between the automatic and the masks-first order in 5 / 6 / 5 / 6 of 95 scenes (BASE / CAP / SEG / FROZEN1), `carve_used` in 1 scene per arm, and 92 / 117 / 90 / 121 of 381 items change their volume by more than 2 %.

### 10.7 The paths that no real row set exercises, run at scale on perturbed rows

The validation rows hold no crash cell, no missed item, no variant root and no S9 root, and the layout of such rows in the official files is unknown (the writer is the `csv` module, so an empty value is the likeliest form of a missing estimate; zeros or the word `None` cannot be excluded). `results/par_blindscore/scripts/stress_val_rows.py` builds from the 95 real scenes (output `val/stress_paths.txt`): a main root with 7 crash cells (status `pipeline_failure`), 247 missed items, one live cell with every item missed and one cell absent from the rows, the published per-scene columns re-derived so that the rows stay consistent; the missed rows written in three ways (blank fields, zeros, the string `None`) and the crash totals once left blank; two sensor-variant roots (volumes scaled, arms BASE and FROZEN1, 2 scenes missing in both arms and 3 missing for FROZEN1) and an S9 root (BASE alone, 20 other scenes). Result: 81 point estimates per perturbed root (nine statistics for each of the nine arms: median strict APE, missed share by item and by scene, crashed scenes, extras per scene, per-scan volume APE, RNRI exact and price, per-plate kcal APE) equal a plain numpy computation made from the perturbation itself (difference 0), the three writers give 493 identical records, the crash cells are 8 (7 + the absent one) and the data checks flag nothing new, S1, S2 and S9 agree with numpy (including the iphone_v2 numbers of the same scenes and the scenes left out under A14). This shows that the code agrees with an independent computation (the author's own model of the text, B = 400) on realistic sizes and with three plausible writers of a missed row; it says nothing about the official numbers for such rows. The mutation test was rerun (107 mutants, 103 killed, `val/mutation_test.txt`).

### 10.8 What remains untested before the sealed rows

* Crash cells, absent cells and missed items on official rows (their layout is unseen; 10.7 covers three writers). The sealed rows will probably hold missed items, which makes A01 and A09 decidable for the first time (A10 only if a summary reports per-item kcal statistics) and the missed-item handling of M2 / M3 (A19, A24) comparable.
* The sensor-variant roots (S1, S2: `variant` column `v3b_nom` / `v3b_high`, arms BASE and FROZEN1; A14) and the S9 root (A13), synthetic only; the S9 trigger (more than 5 % of the accepted scenes) is not implemented.
* The readings that no row set so far separates: A03 (percentile: only linear against midpoint is left, the sealed rows separate them, positions 1087.2 and 1087.5), A01, A05, A06, A07, A09, A10, A11, A17, A23, A27 (an empty family: none here); A16 and A28 were decided on DEV and nothing in the validation rows contradicts them. If a sealed number differs, try these switches first (`--help`); the register is part of every output.
* S3 with fresh families (the 952 items of the sealed list; here the fresh row is empty), the `family_status` counts, and the comparator that orders the family clusters: `sorted()` of the names is the only one of the 120 orders of the five validation clusters that reproduces the official numbers (`val/family_order_check.txt`), but five capitalised names cannot tell `sorted()` from a casefolded or natural order.
* S10 (the E2-only root, `--exploratory`), run only on the masks-first rows, not on a real E2-only root; the official numbers of the masks-first family (B15), not compared.
* Not implemented, as before: `rows.sha256` / `SEAL.json` verification, the `lidar_params` identity of the variant roots.

### 10.9 Commands for the sealed rows

From the work directory, with the project venv python at `nice -n 10`. **Order matters**: score and commit before the official summary is opened. Export only the row files of each root, never the whole directory (the summary sits next to them; B8.6: scorer output of a root is published under `results/confirm/<root>/`, roots `main`, `v3b_nom`, `v3b_high`, `e2only`, `s9` as in B5, plus the masks-first root of B15):

```
R=/home/nate/data/foodseg_par/blindscore/sealed          # scratch, one directory per root: main v3b_nom v3b_high e2only s9 famm_m
mkdir -p $R/<root>                                         # then, per root (for the masks-first root use the directory where its rows are published; B15 names none):
git archive --output=$R/<root>.tar <commit> results/confirm/<root>/rows_items.csv results/confirm/<root>/rows_scenes.csv results/confirm/<root>/crash_rows.csv
tar -xf $R/<root>.tar -C $R/<root> --strip-components=3 results/confirm/<root>/rows_items.csv results/confirm/<root>/rows_scenes.csv results/confirm/<root>/crash_rows.csv
# 1. blind run of every root (main root with the variants, S9 and the masks-first rows; labels of the exploratory roots are not printed)
python pipeline/eval/par_blindscore.py --rows $R/main --variant-rows $R/v3b_nom --variant-rows $R/v3b_high --s9-rows $R/s9 \
    --m-rows $R/famm_m --out results/par_blindscore/sealed
python pipeline/eval/par_blindscore.py --rows $R/e2only --exploratory --label S10_e2only --out results/par_blindscore/sealed_e2only
python pipeline/eval/par_blindscore.py --rows $R/famm_m --exploratory --label masks_first_M --out results/par_blindscore/sealed_m
# 2. the bound of the bootstrap noise of the main root
python pipeline/eval/par_blindscore_compare.py mc --rows $R/main --out results/par_blindscore/sealed --work $R/mc_work
# 3. FREEZE: python3 scripts/famm_seal_check.py <paths>; git add <paths>; git commit -- <paths> (blind.json and blind.md of the three outputs, mc_spread.json of the main root); note the hash
# 4. only now extract summary.json of the main root, and compare
git archive --output=$R/summary.tar <commit> results/confirm/main/summary.json ; tar -xf $R/summary.tar -C $R/main --strip-components=3 results/confirm/main/summary.json
python pipeline/eval/par_blindscore_compare.py compare --official $R/main/summary.json --blind results/par_blindscore/sealed/blind.json \
    --mc results/par_blindscore/sealed/mc_spread.json --rows $R/main --set-name SEALED --out results/par_blindscore/sealed/compare.md
```

Exit status 2 means a data assertion failed and nothing was scored (read the message; `--force` continues and lists the failures; do not use it for the freeze without saying so). The compare tool lists official keys it does not know (sealed S1 / S2 / S9 / S10 keys among them) and states its leaf coverage; extend `SENS_MAP` / `ABS_MAP` and say which. Labels are compared as strings (7.2 spells the H4 label "SUPPORTED WITH CAVEAT (exact reverses)", as the scorer does). For each DIFFERENT: re-read the text, try the switches of the register (`val/switch_vs_official.md` shows how to run all of them against a summary), classify (a) bug of the blind code, (b) two readings (state both and which reproduces the official number), (c) no reading, and never change code to match a number without a reading of the text.

## 11. Sealed rows (2026-12-04)

### 11.1 Result

The rows are those of the sealed CONFIRM run, published in commit `8e9187b6` of the branch `worktree-state-of-work-and-fixes` (roots main, v3b_nom, v3b_high, e2only, s9). The main root has 285 plate scenes and 1209 scored GT items (N >= 100). The scorer was the one of the validation freeze, byte for byte (sha256 `e2403e7753ea2ce21ed2c7ab654e38edef7ff431e2081e432223436a46c64d5e`, commit `2fb09bc9`), with the committed defaults. Its output was frozen in commit `a6d4d3d28fd2d609eef17ffc50debf754965e6aa` (committed 2026-12-04T20:11:29-06:00 = 2026-12-05 02:11:29 UTC; the official main summary was exported after this commit). The official main summary matches on every leaf: **EXACT 1227, MC 0, DIFFERENT 0**, leaf coverage 1227 - 1227 - 0 = 0. The labels H1, H2, H3a, H4, H5 SUPPORTED, H3b NO HARM, no harm flag, ship FROZEN1, are the sealed scorer's and the official ones. No alternative reading of the register changes any of them. The two sets of DIFFERENT values are in the S9 row of the published table (2 leaves) and in the exploratory E2-only root (6 leaves); both are draw or cluster conventions that the text leaves open (11.5). The masks-first rows (family M) were not published: not run (11.9).

### 11.2 Inputs and blindness record

Exported with `git archive --output=<tar> 8e9187b6 <explicit file paths>`, file by file: `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv` of the five roots (15 files) and `rows.sha256` of main, v3b_nom, v3b_high, e2only (the s9 root publishes none). Each `rows.sha256` holds one line, the digest of the directory `runs/` (the per-scene run records, not read by the scorer); none lists a row file, so the row files cannot be checked against it. They are identified by their git blob ids: `git hash-object` of the exported files equals `git rev-parse 8e9187b6:<path>` for 15 of 15 (`results/par_blindscore/sealed/input_provenance.txt`), and `input_sha256.txt` holds the sha256 of every exported file (the main root's three equal `meta.input_files` of `blind.json`). `crash_rows.csv` holds only its header line in every root (the same blob): no crash cell was published. Sizes: main 10881 item rows and 2565 scene rows (285 scenes x 9 arms), v3b_nom and v3b_high 2418 item rows and 570 scene rows each (285 scenes x 2 arms), e2only 819 and 198 (22 scenes x 9 arms), s9 95 and 23 (23 scenes, BASE).

Opened before the freeze (allowed): `docs/CONFIRM_PREREG.md` (read earlier; searched again for S9, resampling and the draw convention after the freeze), the row files above, `rows.sha256`, and my own code, tests and documents (`STATUS.md`, this document, the scorer, the compare tool). Not opened before the freeze: any `summary.json` or `summary.md`, `results/confirm/variants`, `results/confirm/s9_report`, `results/confirm/recompute_main`, `results/confirm/accounting.md`, `results/confirm/post_run_jobs`, `docs/CONFIRM_RESULTS.md`, `docs/CONFIRM_ANATOMY.md`, `/home/nate/Thesis/COORDINATION.md`, anything under `/home/nate/data/foodseg_main/`. Never opened: `pipeline/eval/frozen_score.py`, its tests, any audit or recomputation code or output of the other session. The names `accounting.md`, `post_run_jobs`, `recompute_main` and `seal_check` appeared in a `git ls-tree` listing of `results/confirm` made after the freeze; no content of them was read.

Opened after the freeze (names listed with `git ls-tree` first): `results/confirm/main/summary.json` (sha256 `5ac46ba3dcf92504f4bd6c1257b8f03f523de4103ad58c1a9af15cddcf17c428`) and the `summary.json` of v3b_nom, v3b_high, s9 and e2only (commit `8e9187b6`); `results/confirm/variants/variants.json`, `variants.md`, `results/confirm/s9_report/s9.json`, `s9.md` (tip `7d74837c5855aaf6f7d0058c579db84513fe7a9c` of the other branch; the two directories do not exist in `8e9187b6`). The `summary.md` files, `kcal_cache.json`, `RUN_MARKER` and `hashes_at_start.json` were not opened.

### 11.3 What was run

```
S=/home/nate/data/foodseg_par/blindscore; R=$S/sealed
bash $S/run_py.sh blind --rows $R/main --variant-rows $R/v3b_nom --variant-rows $R/v3b_high --s9-rows $R/s9 --out results/par_blindscore/sealed   # 543 records, no --m-rows
bash $S/run_py.sh blind --rows $R/e2only --exploratory --label S10_e2only --out results/par_blindscore/sealed_e2only                              # 528 records
bash $S/run_py.sh compare mc --rows $R/main --out results/par_blindscore/sealed --work $R/mc_work                                                  # seeds 0..20, 398 quantities with an interval end or a p-value
# FREEZE (seal check, explicit paths): a6d4d3d2
bash $S/run_py.sh compare compare --official $R/main/summary.json --blind results/par_blindscore/sealed/blind.json --mc results/par_blindscore/sealed/mc_spread.json --rows $R/main --set-name SEALED --out results/par_blindscore/sealed/compare.md
bash $S/run_py.sh compare compare --official <e2only summary.json> --blind results/par_blindscore/sealed_e2only/blind.json --rows $R/e2only --set-name S10_E2ONLY --out results/par_blindscore/sealed_e2only/compare.md
bash $S/run_py.sh script results/par_blindscore/scripts/compare_published_tables.py --blind results/par_blindscore/sealed/blind.json --variants <variants.json> --s9 <s9.json> --out results/par_blindscore/sealed/compare_published_tables.md
bash $S/run_py.sh script results/par_blindscore/scripts/switch_table.py <scratch> --rows $R/main --variant-rows $R/v3b_nom --variant-rows $R/v3b_high --s9-rows $R/s9 --official $R/main/summary.json --mc results/par_blindscore/sealed/mc_spread.json --set-name SEALED --workers 6
```

The compare tool maps every key of the main summary; no official key was unknown, so nothing had to be added to `SENS_MAP` or `ABS_MAP`. The official summaries of the other roots and the published tables are not read by `compare` (two-arm roots stop it with a missing `H3b`; the tables are not summaries), so the S1 / S2 / S9 rows are compared by `scripts/compare_published_tables.py` (leaf coverage 67 - 67 - 0 = 0). The official summaries of v3b_nom (349 leaves), v3b_high (349) and s9 (53) were not compared leaf by leaf. `switch_table.py` replaces `switch_vs_official.py` for the sealed rows (it lists the default and the alternative value of every changed leaf, and whether each is EXACT, MC or DIFFERENT against the official value). `c9_records` of the compare tool takes the switches of the scorer so that C9 follows an alternative reading (default unchanged). Tests: 92 (85 scorer + 7 compare), all pass. The mutation test was not rerun.

### 11.4 The comparison

| set | official file | EXACT | MC (n/a: no 21-seed bound for that set) | DIFFERENT | leaves | compared | listed | gap |
|---|---|---|---|---|---|---|---|---|
| main root | `main/summary.json` | 1227 | 0 | 0 | 1227 | 1227 | 0 | 0 |
| S1, S2, S9 (published tables) | `variants.json`, `s9.json` | 65 | n/a | 2 | 67 | 67 | 0 | 0 |
| S10 e2only, committed defaults | `e2only/summary.json` | 1221 | n/a | 6 | 1227 | 1227 | 0 | 0 |
| S10 e2only, `--found-only-clusters nonempty`, scorer of `978f758d` | `e2only/summary.json` | 1227 | n/a | 0 | 1227 | 1227 | 0 | 0 |

Main root: 1198 numbers (1198 EXACT) and 29 labels / flags (29 EXACT); the largest absolute difference among the EXACT numbers is 1.56e-17; over 780 interval ends the 21-seed spread has median 0.0612 and maximum 2.6, so agreement to 1e-9 means the same resamples. The E2-only labels (H1 INCONCLUSIVE, H2 / H4 / H5 NOT SHOWN, H3a SUPPORTED, H3b HARM POSSIBLE, ship BASE) are EXACT although `--exploratory` prints none: the labels are in `blind.json`.

### 11.5 Classification of the DIFFERENT values

None in the main root. Eight leaves elsewhere:

| leaf | official | sealed scorer | class |
|---|---|---|---|
| S9 difference (excluded minus included) low, high | -3.752149084463203, 8.139182670652488 | -3.8600074176038177, 7.847957714832204 | (b) |
| e2only NAM8 `median_signed_found` low, high | 3.740568230734076, 23.379540989300672 | 2.8902287616112576, 23.260324282713075 | (b) |
| e2only NAM8 `name_acc_found_exact` low, high | 0.0967741935483871, 0.25555555555555554 | 0.0970873786407767, 0.25316455696202533 | (b), (a) |
| e2only NAM8 `name_acc_found_price` low, high | 0.12790079168728352, 0.30928448699067246 | 0.13131313131313133, 0.3076923076923077 | (b), (a) |

**S9 (A13), case (b).** Point estimate and the two single-set intervals are EXACT. Section 5 of the text: BASE on the excluded scenes is "compared (median APE, CI)" with BASE on the included scenes; section 3.5 fixes a fresh `default_rng(0)` for each statistic and says nothing about two disjoint sets. `scripts/s9_draw_check.py` (output `sealed/s9_draw_check.txt`) tries seven draw orders with the engine of the scorer. The committed one (one generator, the S9 set first, then the included set, as two matrices) gives [-3.8600, 7.8480]; one generator with the included set first gives [-3.8456, 7.7532]; a fresh generator per set (the draws of the two single-arm intervals) gives [-3.8834, 7.9584]; per replicate the S9 set then the included set gives [-3.7646, 7.8725]; seeds 0 and 1, and 1 and 0, give [-3.8601, 7.8751] and [-3.5899, 8.1475]. **Per replicate, the included set first, then the S9 set, from one generator gives [-3.752149084463203, 8.139182670652488]: the official ends, difference 0.** The committed scorer was not changed for this (a reading of the text, not a bug). The 21-seed spread of the committed order is [-3.949, -3.619] and [7.640, 9.184] (sd 0.093 and 0.33): the official ends are 0.19 and 0.28 sd from its mean, so the two orders estimate the same interval.

**E2-only NAM8 (A09), cases (b) and (a).** NAM8 is the only (arm, scene) cell of the five sealed roots with no found item (89 of 91 found, one scene with both items missed; `scripts/found_by_scene.py`, output `sealed/found_by_scene.txt`, `sealed_e2only/a09_ratio_check.txt`). A09: clusters of a found-only statistic are all scenes (default) or the scenes that hold a unit. The point estimates are EXACT; only the interval ends differ. With `--found-only-clusters nonempty` the two `median_signed_found` ends become EXACT: the official follows the reading "scenes holding a unit" (b). The four ratio ends did not move: in the committed code the switch decided the cluster set from the finite per-item values, and a missed item enters the ratio statistic as a unit with denominator 0, so the empty scene stayed a cluster. That is a bug of the switch (a): the unit of a ratio over found items is a found item. Fixed in commit `978f758d` (`compute`: for a ratio statistic a unit needs a positive denominator; one new test with a plain numpy loop); the frozen outputs stay as committed, the default outputs of the main and e2only roots are unchanged by the fix (`records` and `summary` equal, 543 and 528 records; only `meta.script_sha256` differs: `039116d3975fd8f7baf2518ae6d21fa3964ad1a9a7110b21bc2442076b8c755b`). `scripts/a09_ratio_check.py` (plain pandas and numpy, no scorer code) gives, for the 21 scenes that hold a found item, the four official ends with difference 0, and for all 22 scenes the committed values. With fix and switch the e2only root is EXACT on 1227 of 1227 (`sealed_e2only_a09/compare.md`). The main root has no empty cell, so A09 changes none of its official leaves.

### 11.6 Switch table (every alternative reading that has a switch)

`switch_table.py` ran the committed scorer (head `978f758d`) 17 times on the main root with the variant roots and S9: once with the defaults (its records equal the frozen `blind.json`) and once for each alternative. Per alternative it lists every leaf of the official main summary that changes, with the default and the alternative value and whether each equals the official one (`sealed/switch_table.md`, `switch_changes.csv`). In every changed leaf the default equals the official value.

| register | alternative | official leaves changed | label, harm flag or ship changes | other blind quantities changed | the sealed rows say |
|---|---|---|---|---|---|
| A01 | `--missed-share-basis items` | 0 | no | 0 | not decidable |
| A03 | `--pct-method lower` | 9 | no | 13 | official = linear |
| A03 | `--pct-method higher` | 9 | no | 12 | official = linear |
| A03 | `--pct-method nearest` | 9 | no | 10 | official = linear |
| A03 | `--pct-method midpoint` | 9 | no | 10 | official = linear |
| A04 | `--rnri-basis scenes` | 103 | no | 14 | official = pooled over items (confirms DEV) |
| A05 | `--name-norm collapse` | 0 | no | 0 | not decidable |
| A05 | `--exact-source published` | 0 | no | 0 | not decidable |
| A06 | `--label-precedence not_supported` | 0 | no | 0 | not decidable |
| A09 | `--found-only-clusters nonempty` | 0 | no | 33 | main root not decidable; E2-only root: official = scenes holding a unit |
| A10 | `--item-kcal-scope kcal_pop` | 0 | no | 54 | not decidable (the official summary has no per-item kcal row) |
| A11 | `--mass-suspect-source items` | 0 | no | 0 | not decidable |
| A16 | `--tie-tolerance 1e-9` | 0 | no | 0 | not decidable |
| A23 | `--item-values published` | 0 | no | 0 | not decidable |
| A25 | `--subset-clusters all_scenes` | 22 | no | 0 | official = scenes with items (confirms DEV) |
| A28 | `--s4-unknown exclude` | 0 | no | 0 | not decidable |

**A03, reported explicitly.** The 1209 items put the 90th percentile at the virtual position 1087.2 (linear) or 1087.5 (midpoint). The sealed rows separate the definitions: for each of the 9 arms the official `p90_ape` equals the linear value and differs from lower, higher, nearest and midpoint (BASE: official 100.0482164; lower 100, higher 100.2410818, nearest 100, midpoint 100.1205409; the other arms in the table). The alternative changes the 90th percentile leaves only (9 official leaves and the same statistic in the blind-only subset rows); no label, harm flag or ship decision depends on it. A03 is decided: linear (numpy default).

**Verdict line.** In none of the 16 runs does a hypothesis label (H1 to H5, H3b), a harm flag or criterion (FROZEN1, CAP, SEG) or the ship decision (FROZEN1) change. Under A04 the point estimates and intervals of H3a (0.2060 to 0.2227) and H4 (0.1191 to 0.1314) change and stay SUPPORTED.

Entries without a switch (one line each; the same table is in `par_section.md`): A02 median (official median, EXACT); A07 not decidable (H4 exact-level interval [0.017, 0.077] has L > 0); A08 official reports the all-items signed contrast (EXACT); A12 official runtime is the median (EXACT); A13 see 11.5; A14 not decidable (no scene lacks an arm); A15 consistent with "for H1 only" (E2-only root, N = 22: H1 INCONCLUSIVE, H2 / H4 / H5 NOT SHOWN); A17 not decidable (ship by the H1 rule); A18 confirmed (all interval ends EXACT); A19 not decidable (no crash cell); A20 not decidable (0 of 10881 rows closed); A21 pending; A22 consistent with the published column (EXACT; 11 cells differ from the share implied by `tot_v_sgn`, largest 0.00376); A24 not decidable (0 of 10881 absent rows); A26 decided, mean of the two middle values (five arms with an even found count and different middle values, e.g. BASE 21.2460 and 21.3067, official = 21.2763; `register_checks_no_switch.txt`); A27 not decidable (no empty family, no crash cell).

### 11.7 Observations on the published rows (not scorer problems)

* The data checks of `blind.md`: every published derived column is reproduced (`ape`, `signed`, `k_ape`, `exact`, `convex`, `kcal_pop`, `n_scored`, `missed_share`, `n_items`, 0 disagreements; `tot_v_sgn` and `tot_k_sgn` to 7.1e-14 and 1.1e-13), except two checks that list the same kind of cells: `leftover_v` (the volume implied for extras and absorbed fragments by the per-scan total is negative; 11 of 2565 cells, largest 1.14 mL) and `extra_vol_share` (the published share differs from the share implied by the per-scan total; 11 cells, largest 0.00376). The DEV rows had one such cell (0.0735 mL, section 8), the validation rows one (0.551 mL, section 10.6).
* NAM8 in the E2-only root has one scene with both items missed (the only cell of the five roots without a found item).
* Missed items exist in the main root (found items per arm: 1207 to 1209 of 1209); none of the 10881 scored items lacks a row.

### 11.8 What the sealed rows cannot say

Not decidable on these rows (no number or label changes under the alternative): A01, A05 (both switches), A06, A07, A10, A11, A14, A16, A17, A19, A20, A23, A24, A27, A28, A09 on the main root. Not tested: the S9 trigger (more than 5 % of accepted scenes absent for a T2 failure; needs `confirmcap_summary.json`), `lidar_params` identity of the variant roots, the official summaries of v3b_nom, v3b_high and s9 leaf by leaf, the seeds other than 0 of the official run.

### 11.9 Pending: the masks-first rows (family M, B15)

Not published at the time of this run; not run, not looked for. When they are published at `<path>` in commit `<commit>`: export the three row files only (as in 11.2) into `$R/famm_m`, then

```
bash $S/run_py.sh blind --rows $R/main --variant-rows $R/v3b_nom --variant-rows $R/v3b_high --s9-rows $R/s9 --m-rows $R/famm_m --out results/par_blindscore/sealed_with_m
bash $S/run_py.sh script results/par_blindscore/scripts/records_equal.py results/par_blindscore/sealed/blind.json results/par_blindscore/sealed_with_m/blind.json   # all records but the B15 rows equal the frozen ones
bash $S/run_py.sh blind --rows $R/famm_m --exploratory --label masks_first_M --out results/par_blindscore/sealed_m
```

then `python3 scripts/famm_seal_check.py <paths>` and a commit of the two outputs starting `blindscore: FREEZE for the masks-first rows` before any official number of family M is opened; only after that open the official decision-agreement numbers and compare (the validation rows' `val/m_rows` show the layout; A21 is the entry at stake).
