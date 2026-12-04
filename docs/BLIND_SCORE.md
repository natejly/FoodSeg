# Blind second scorer for the CONFIRM pre-registration (track PAR / blindscore)

Status: finished on 2026-12-04, before the sealed scoring. Everything below comes from files in this repository (paths given) or from commands whose output is quoted from them.

**Result in one paragraph.** `pipeline/eval/par_blindscore.py` is a second implementation of the scoring of `docs/CONFIRM_PREREG.md`, written from the registered text and the column layout of the published rows only (numpy, pandas, standard library; it shares no code with the official scorer). It was frozen by commit `aa714ed811a77b71ada266b038b0783cec955576` before any official number of `results/frozen/dev/summary.*` was opened. Against the official DEV summary it reproduces **939 of 939** compared numbers, labels and flags with absolute difference 0 (EXACT 939, MC 0, DIFFERENT 0; the interval ends and p-values come out bit for bit, so the official bootstrap draws the same resamples). The frozen code itself gave EXACT 925, MC 0, DIFFERENT 1 and left the S4 rows uncomputed; both gaps were readings of the text where the literal reading was not my frozen default (case (b) twice, section 5), fixed in a new commit after the freeze. No bug of the scorer was found by the comparison (case (a): none); no official number lacks a reading of the text (case (c): none).

## 1. What was built

| file | what |
|---|---|
| `pipeline/eval/par_blindscore.py` | the scorer: `python pipeline/eval/par_blindscore.py --rows <dir> --out <dir> [--seed N] [switches]` |
| `pipeline/tests/test_par_blindscore.py` | 82 tests on small synthetic lists with hand-worked answers |
| `pipeline/eval/par_blindscore_compare.py` | `compare` (official `summary.json` against `blind.json`, writes `compare.md`) and `mc` (the 20-seed bound of the bootstrap noise); written after the freeze |
| `pipeline/tests/test_par_blindscore_compare.py` | 3 tests of the compare tool, one of them replays the committed DEV comparison |
| `results/par_blindscore/dev/` | `blind.json`, `blind.md`, `compare.md`, `mc_spread.json`, `compare_frozen_commit_aa714ed8.md`, `switch_vs_official.md`, `mutation_test.txt` |
| `results/par_blindscore/scripts/` | `switch_vs_official.py`, `mutation_test.py` (the two evidence scripts) |

Input: a row directory with `rows_items.csv` (or `items.csv`), `rows_scenes.csv` and optionally `crash_rows.csv` (section 3.8). Output: `blind.json` (`meta`, `summary`, and `records`, the flat list `{quantity_id, section, arm_or_contrast, subset, statistic, value, ci_low, ci_high, n_scenes, n_items}` plus `note`, `p_boot`, `diagnostic`) and `blind.md` (hypothesis table, harm criteria, what ships, data checks, every record as a table row, the ambiguity register). 504 records on the DEV rows (501 at the freeze).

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
| the commit that adds this line | this table (a commit cannot name its own hash) |

Git identity: the session has none; commits were made with `-c user.name=natejly -c user.email=141955513+natejly@users.noreply.github.com` (the identity of the other commits of this branch), no attribution line.

## 4. Comparison with the official DEV summary (step 4)

`python pipeline/eval/par_blindscore.py --rows results/frozen/dev --out results/par_blindscore/dev`, then `par_blindscore_compare.py mc` (seeds 0..20) and `compare`; the result is `results/par_blindscore/dev/compare.md` (every quantity: official | blind | absolute difference | verdict).

| run | EXACT | MC | DIFFERENT | official quantities not computed |
|---|---|---|---|---|
| final scorer (commit b8aa926c), `compare.md` | 939 | 0 | 0 | 2 (S3 fresh / seen: empty in the official summary, no manifest on DEV) |
| frozen scorer (commit aa714ed8), `compare_frozen_commit_aa714ed8.md` | 925 | 0 | 1 (C4 share_worse) | 5 (the two S3 rows and the three S4 rows) |

939 = 910 numbers (points, interval ends, p-values, Holm p-values, n's, medians of paired differences, shares) + 29 labels, flags and booleans (H1 to H5, H3b, six harm criteria for FROZEN1 / CAP / SEG, ships, UNDERPOWERED). EXACT means `|official - blind| <= 1e-9 max(1, |official|)`; the largest difference among the EXACT numbers is 0. MC would mean a difference within the spread (max - min) of the same blind value over the 21 seeds 0..20; that spread has median 0.007 and maximum 10.1 over 732 interval ends, so agreement to 1e-9 of every interval end and p-value means the same resamples. The compare tool was checked with a negative control (a point off by 0.001, a wrong label, an interval end moved by 5, a wrong ship: 4 DIFFERENT) and with the seed-1 output as the "blind" side (760 EXACT, 179 MC, 0 DIFFERENT).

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
| A21 | B15 | decision agreement of family M: string equality, "accept" substring, 2 % of volume | as stated | `--m-rows` |
| A22 | B9.2 | extra volume share: published column, else derived where no fragment was absorbed | published, else derived | - |
| A23 | 3.7 (4) | per-item values recomputed (exact parse) or the published columns read | recomputed | `--item-values` |
| A24 | 3.1 M0, M2 | an item without a row in a cell that is no crash cell: missed (listed under checks) or an assertion | missed | - |
| A25 | 3.5, 5 | clusters of an item-level subset row: scenes holding a subset item or every scene | scenes with items; confirmed by DEV | `--subset-clusters` |
| A26 | 3.5, 3.6 | median of an even count: mean of the two middle values or the lower one | mean | - |
| A27 | B2, B9.2 | items with an empty family form one cluster; the extra share of a crash cell is undefined | as stated | - |
| A28 | 5 S4, B9.5 | unset `mesh_in_old_pool`: "not true" (the scene qualifies) or excluded | not true (changed after the freeze) | `--s4-unknown` |

## 7. How good is the check itself

* Tests: 82 + 3, all passing (`python -I -W error -m pytest -q pipeline/tests/test_par_blindscore.py pipeline/tests/test_par_blindscore_compare.py -p no:cacheprovider`). The hand-worked list "HAND" (6 scenes, 12 items, V_g = 100) contains a crash row (FROZEN1 / s3), a scene with a single item (s2), a tie at the median (BASE: 20 and 20), an arm with a missing item (CAP / s6 / 2), a missed item inside a live cell, plural / case / hyphen names, an item exactly on the convexity cut 0.8411, a mass-suspect scene and a scene that is not `kcal_ok`; expected values for every registered quantity, contrast, sensitivity row (S3 to S8, S11) and switch were derived by hand from the text.
* The bootstrap engine is vectorised; it equals a naive loop with the same generator exactly (medians, bit for bit; means, quantiles and ratios to 1e-12), at sizes up to 285 clusters, with empty clusters and heavy ties. Ten randomized small lists per run (one scene upwards, crash cells, missed items, coarse volumes) are checked against plain loops over the published columns (point estimates, interval ends, p-values); 80 further random lists in scratch scripts gave 0 mismatches.
* Mutation test (`results/par_blindscore/scripts/mutation_test.py`, `results/par_blindscore/dev/mutation_test.txt`): 104 deliberate bugs (thresholds, strictness of inequalities, p-value formula, Holm, labels, harm and ship rules, sign of contrasts, subset masks, crash handling, switches) were applied one at a time to a copy of the scorer; the tests kill 100; the 4 survivors are equivalent mutants (an absent cell already has status `pipeline_failure`; an `infra_rerun_ok` cell is never `pipeline_failure`; `found` is applied again after the price closure; a floating point APE is never exactly 10.0). The survivors of the first rounds (SEG kcal tolerance, crash-cell extras, capped mean, family cluster order, absorbed fragments in the `n_items` check, H4 caveat, component-rule boundaries, harm criteria wired through `score_root`, sign classes, exact column of the hypothesis table) were closed with new tests before the freeze; the last round (tie tolerance, S4) closed its three survivors in commit b8aa926c.
* A blind reviewer (a fresh agent that saw only the text and my files) found no place where the code contradicts the text; its findings (unlisted choices A24 to A27, error instead of silent fallback for a missing `price` column or both mass-suspect sources and for non-finite published values in live cells, exit status 3 for failed secondary rows, sign notes of B2 and B19.7, diagnostic tags for GTM / ORN rows, an exploratory flag for B12 roots, the exact level next to price in the hypothesis table) were applied before the freeze.
* The published derived columns of the DEV rows are reproduced from the primitives: `ape`, `signed`, `k_ape` bit for bit (max difference 0, 594 rows), `exact` flags 594 of 594, `convex` 66 of 66, `kcal_pop`, `n_scored`, `missed_share` and `n_items` (found + absorbed + extras) in all 189 cells, `tot_v_sgn` and `tot_k_sgn` to 2.2e-14 in the 163 cells with no extra and no fragment, price implied by exact in all 417 exact rows.
* Speed: a synthetic list of the sealed size (285 scenes, 9 arms, about 1140 items) takes about 10 s at B = 10 000.

## 8. What the DEV comparison cannot tell, and residual risks

* Readings DEV cannot decide (table in section 5): A01, A05 (both switches), A06, A09, A10, A11, A23. If a sealed number differs, try these switches first. The 90th percentile cannot separate linear interpolation from the midpoint definition at 66 items (virtual index (66 - 1) x 0.9 = 58.5); at 1209 items it can ((1209 - 1) x 0.9 = 1087.2).
* Paths exercised on synthetic data only, never on a real row directory: crash rows and absent cells, missed items, the manifest columns (S3, S4 with flags, S8, S11), variant roots (S1, S2), the S9 root, family M (B15), `--exploratory`, the family intervals with real family names. The sealed rows will be the first real test of these.
* Trusted columns (section 1), in particular the per-scan totals and the `price` flag; the `crash_rows.csv` log is cross-checked against `status` but its log paths are not read.
* Not implemented: verification of `rows.sha256` / `SEAL.json` and of the scene-list hash (the scorer reads published CSVs, not run JSONs); the S9 trigger (more than 5 % of accepted scenes absent for T2 failure needs `confirmcap_summary.json`); the identity of `lidar_params` for S1 / S2 (the variant directories are taken to hold only qualifying scenes, A14).
* The layout of the validation rows (`valdev`) was not seen; the tool needs the columns of 3.8 and is tolerant of missing optional ones (it stops with a message when `price` is missing, when neither `mass_suspect` nor `any_mass_suspect` exists, when a live cell lacks its per-scan numbers).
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
    --mc results/par_blindscore/<name>/mc_spread.json --rows <ROWS> --out results/par_blindscore/<name>/compare.md
```

Exit status: 0 done, 2 an assertion failed (nothing scored, no metric printed; `--force` continues and lists the failures), 3 done but a secondary block (section 5 rows, B15) failed (outputs written). `compare` lists every key of the official summary that it has no mapping for ("official quantities not computed") instead of skipping it; the sealed official summary may hold sensitivity keys (S1, S2, S8, S9, S10, S11) that `SENS_MAP` in the compare tool does not know: extend the map, nothing is dropped silently. Switches (all in `--help`): `--missed-share-basis`, `--pct-method`, `--rnri-basis`, `--name-norm`, `--exact-source`, `--label-precedence`, `--found-only-clusters`, `--item-kcal-scope`, `--mass-suspect-source`, `--item-values`, `--subset-clusters`, `--tie-tolerance`, `--s4-unknown`, `--no-family`, `--no-sensitivity`, `--boot`, `--seed`.

Reproduce this document's DEV run: `python pipeline/eval/par_blindscore.py --rows results/frozen/dev --out results/par_blindscore/dev`; `python pipeline/eval/par_blindscore_compare.py mc --rows results/frozen/dev --out results/par_blindscore/dev --work <scratch>`; `python pipeline/eval/par_blindscore_compare.py compare --official results/frozen/dev/summary.json --blind results/par_blindscore/dev/blind.json --mc results/par_blindscore/dev/mc_spread.json --rows results/frozen/dev --out results/par_blindscore/dev/compare.md`. The scorer hash recorded in `blind.json` (`meta.script_sha256`) is that of commit b8aa926c.
