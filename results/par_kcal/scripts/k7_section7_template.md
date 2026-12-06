## 7. Version 2, developed after the look: density and ranges on the larger universe (stage K7a)

This section is version 2 of the re-pricing function, developed after the look (amendment A4). Version 1 (freeze commit `56eeedee`), its table, its ranges, its scorer and its results are not changed. Every number in this section is a development figure of version 2, after the look. The 243 objects of the larger universe are all development data of version 2. A figure of a protocol is cross-validated at best. The only clean tests of version 2 are data that this track has never read: the 102 other held-out pool meshes (MAIN's new sealed set) and the weighed real session.

### 7.1 What was run

**Commits.** Amendment A4 `e0781b2e`, appended verbatim before anything of version 2 was computed. Module, tests and scripts `d5b8e8a3`. Results `{{RESULTS_COMMIT}}`. This section, `doccheck_a.txt`, the files of gate GA4 and the final `gates_a.json` come in the commit after that, the last of the stage. Nothing under `pipeline/foodscan/` and no existing module was edited. The document checks of stages K5 and K6 are pinned to their own commits and are not changed.

**The universe U2.** The 184 development objects of the sanctioned loader and the 59 objects of `results/par_kcal/frozen/heldout_ids.json` (G1 27, G2 19, G3 13). That is 243 pool objects, and every one has a weight and a volume. The pool is read only through `read_pool_v2` of `pipeline/eval/par_kcal_v2.py`. It takes the ids to read and an allow-list of exactly these 243 ids, bound to a hard-coded sha256. Any other id is refused before anything is read. Every accepted request is logged. The records come from `read_pool_records` of the scorer of section 4, and the `audit_flags` of the same ids are read beside them. The 102 other held-out pool meshes are on no list and were never requested. The objects are built by the helpers of the frozen stages (`make_objects`, `prepare`). The names of the TEST categories are priced inside `heldout_guards_lifted`, which is restored on exit.

**The populations.** An object is mass-ok when its pool record does not carry the audit flag `cat_density`. Mass fits use mass-ok objects only: the table rows, the variance components and the 13 candidate estimators. Mass lines are printed for three populations. (a) The mass-ok objects, the primary line of version 2. (b) All weighed objects. (c) The objects without `mass_suspect`, the definition of sections 1 to 3. The objects of (c) train as part of (a). Kcal is unchanged: its primary line is the objects without `mass_suspect`. Table A1 gives the flags by origin.

**The families.** Families are those of the merge map of section 0.3, applied to the categories that are present in U2. Three families hold more than one category: chicken breast, thighs and wings; tomato and tomato slice; baked potato and sweet potato. `par_kcal_est.Fit` asserts one name per family. The fits therefore receive the family label in the place of the name. No estimator reads the name. A row of the table has one name, asserted for every category. The family of a class estimator takes the shipped kind and the food group of its first training object by id. The variance components t2 and s2 use the family as the group, as in version 1.

**The protocols.** NEW FOOD is leave-one-family-out. It scores S and the 13 estimators of section 0.6 and amendment A2 with the unchanged code of `par_kcal_est` (`run_protocol`, `make_cell`, `paired`, `apply_rule`). The selection rule of section 0.6 is applied unchanged to the mass-ok objects. SEEN FOOD is leave-one-object-out. It scores F, S, D(S) and Dsh(S). The intervals are the family bootstrap of section 0.3 (10000 resamples, `numpy.random.default_rng(20261205)`, a fresh generator per cell). The words are those of section 0.6.

**The table builder.** `build_table_v2(objects, exclude_ids=())` builds the Dsh(S) table from the mass-ok objects. It has the schema and the arithmetic of the builder of version 1. t2 and s2 are estimated again on the objects that build the table. `exclude_ids` removes objects before anything is fitted, for leave-one-object-out and leave-one-family-out pricing. The candidate table is `results/par_kcal/v2_candidate/table.json`, with its sha256 file.

**The ranges.** The six half-widths are built as in section 3. Source `row` takes the SEEN FOOD residuals (table built without the object) and source `shipped rule` the NEW FOOD residuals (table built without the family). Mass uses the mass-ok objects. Kcal uses the objects without `mass_suspect`. Cross-family coverage is computed at 50, 80 and 90 % nominal: the half-width of a family comes from the other families and is applied to that family. It is computed on the declared population and, in addition, on all weighed objects.

**Commands** (through the wrapper, from the worktree): `run_py.sh script results/par_kcal/scripts/k7_run_a.py` runs the gates and then the results, 16.9 seconds for the gates and 27.7 seconds for the results in the last run. `run_py.sh scripti results/par_kcal/scripts/k7_indep_a.py` is the independent check, and with `--tamper` the tamper test. `run_py.sh pytest pipeline/tests/test_par_kcal_v2.py` runs the tests. `run_py.sh scripti results/par_kcal/scripts/k7_gate_a4.py` merges gate GA4. `run_py.sh scripti results/par_kcal/scripts/k7_doccheck_a.py` checks this section.

### 7.2 Gates

All gates pass (`gates_a.json`, `all_pass` true). They were written before any result number of version 2 was read. The run stops at a failed gate.
- **GA1, the new code reproduces version 1.** The new code, restricted to the 184 development objects with the version-1 population (the 166 objects without `mass_suspect`) and the version-1 family labels, reproduces: 62 cells of stage K1 (NEW FOOD for S and the 13 estimators, SEEN FOOD for S, F, the 13 estimators, D(S) and Dsh(S), on the primary and the with-suspect lines), points and interval ends, largest absolute difference 0.0; 58 paired lines, points, interval ends and words, 0.0; the selection (X = S, 13 estimators compared, the same words); the 36 rows of `results/par_kcal/frozen/table.json` (n, geometric mean, S density, m, w and shrunk density), t2 and s2 and the object ids, 0.0; the six half-widths of `results/par_kcal/frozen/halfwidths.json` (n, k, h, and the h at 50 and 90 %), 0.0; and the 18 coverage lines of stage K3 (counts, shares, interval ends), 0.0.
- **GA2, the 59 objects.** For the 46 objects of G1 and G2 the mass of S at the true volume and the kcal values equal `results/par_kcal/heldout/h1_objects.csv`. The largest scaled difference is 4.7e-12, the rounding of the 12 digits of that file. The 13 objects of G3 agree the same way (4.1e-12). No name of the 59 has a row in the frozen table.
- **GA3, the allow-list.** 243 distinct ids were requested, and they are the allow-list (sha256 `1231da50...`). A request for another id raised PermissionError and was not logged. The split file lists 135 held-out pool meshes, 33 of them on the list. The 102 others were never passed to the reader. This was checked by the set difference of ids and split labels only.
- **GA4.** `run_py.sh mod par_kcal_heldout verify` passes: the 17 files of `FREEZE.json` are unchanged. `git diff` against commit `6915c694` shows no existing file changed except `docs/KCAL_STAGE.md`; every other line is an added file. The outputs are in `results/par_kcal/k7/ga4/`.
- **Extras.** The 184 records that the allow-list reader returns equal those of the sanctioned loader (14 fields, 0 differences). `mass_suspect` equals the union of `cat_density` and `atwater` for all 243 objects. The frozen pipeline fingerprint and data files match `FREEZE.json`. With the table built without the object's family, every mode equals S for every object. One audit flag with another name, `typo`, stands on one object, which also carries `cat_density`; it is not used.
- **Independent check.** `k7_indep_a.py` (standard library only) recomputes the relations of the object and prediction files, the SEEN FOOD predictions F, D(S) and Dsh(S) of every object by its own leave-one-object-out fit, every n, family count, median, mean, 90th percentile and median signed error of the cells, every paired point, count and word, the table of version 2 (keys by the frozen normaliser written again, n, geometric mean, S density, m, t2, s2, w, shrunk density, ids, sha256), the residuals, the six half-widths (also at 50 and 90 %), the coverage counts, the comparison with version 1, the flag counts and the selection words: 22319 checks, 0 mismatches (`indep_a.txt`). The tampered copy gives 33 mismatches (`indep_a_tamper.txt`). The bootstrap interval ends and the refits of the 13 candidate estimators are not recomputed.
- **Tests.** 16 passed (`pytest_a.txt`): the allow-list refuses, the guard is lifted and restored (also after an exception), the `mass_ok` logic in three flag formats, the table arithmetic by hand with a family of two categories, `exclude_ids`, identity with the builder of version 1 on a fixture when the population is the same, a table of version 2 priced by the unchanged function, the residual records, the half-widths and the coverage against brute-force loops, and a source guard.

### 7.3 Tables

All tables are copied from `results/par_kcal/k7/tables_a.md`. They are development figures of version 2, after the look.

{{TABLE:A1}}
{{TABLE:A1b}}
{{TABLE:A2}}
{{TABLE:A2b}}
{{TABLE:A2c}}
{{TABLE:A2s}}
{{TABLE:A3}}
{{TABLE:A3b}}
{{TABLE:A3c}}
{{TABLE:A3d}}
{{TABLE:A3e}}
{{TABLE:A4}}
{{TABLE:A4b}}
{{TABLE:A5}}
{{TABLE:A5b}}
{{TABLE:A5c}}
{{TABLE:A6}}
### 7.4 Reading

This is the reading of version 2, after the look. It is written in the order of amendment A4.

**What version 2 is.** It is the function of version 1 on more data. A name with a row gets the shrunk measured row, and every other name gets the shipped rule S. The data behind it changed in three ways: 243 objects in the place of 184, mass-ok objects in the place of objects without `mass_suspect`, and the families of the merge map applied to the categories of U2.

**The rows.** The table has 55 rows against 36 in version 1. 19 rows are new. They are asparagus, avocado, bagel, baked potato, bell pepper, cabbage, cauliflower, chicken breast, chicken thighs, chicken wings, corn stick, cucumber, edamame, egg, green bean, peach, pork chop, shrimp and tomato. The 36 rows that version 1 also had change by a median of 0.2 % and at most 1.3 %. The 19 new rows differ from the shipped density S by a median of 11.3 % and at most 70.4 %. The change is therefore in the new rows. Some of them move the density a long way: asparagus from 0.528 to 0.818, green bean from 0.528 to 0.900, cauliflower from 0.524 to 0.754, bell pepper from 0.630 to 0.813, corn stick from 0.630 to 0.884, chicken breast from 0.913 to 0.701 and bagel from 0.450 to 0.367. Four categories rest on one mass-ok object (cucumber, edamame, lasagna, peach); their weight is w = 0.641, and a SEEN FOOD price for such an object falls back to the shipped rule.

**New food.** Version 2 changes nothing for a food without a row. The selection rule returned X2 = S. None of the 13 estimators is BETTER than S. On the mass-ok objects 7 are WORSE, Sk is DISAGREE and 5 show no resolvable difference (Table A2s). The picture is the one of section 2. S has a median APE of 11.3 [8.5, 14.4] on the 226 mass-ok objects in 51 families. On all weighed objects it is 11.9 [9.3, 14.8], and on the objects without `mass_suspect` 10.5 [7.7, 13.2]. On the old universe the line was 10.6 [7.5, 13.9]. The difference is far inside the intervals. The foods of G1 and G2 are development data of version 2, so this figure is not a held-out figure; the held-out figure of version 1 stays in section 5.

**Seen food.** A measured row removes the bias of a food that has one. Dsh(S) has 6.4 [5.0, 9.0] against 11.3 [8.5, 14.4] for S on the mass-ok objects. The word is BETTER, and the difference of the medians is -4.9 [-7.2, -1.8]. D(S) has 5.7 [4.2, 8.7] and F has 5.9 [4.1, 8.4]. The line of version 1 was 6.1 [4.6, 10.0]. The shrunk row does not beat the unshrunk row at the median: Dsh(S) minus D(S) is 0.7 [-0.6, 2.2], word DISAGREE. The criterion of amendment A2 item 3 compares Dsh with S, and Dsh meets it. By shipped kind, the gain sits in the pieces (S 17.6, Dsh 10.0, BETTER) and the solid foods (S 10.5, Dsh 4.0, BETTER). Single items and piles show no resolvable difference, and puree is one family. By origin of the object, the development objects (11.2 to 6.2) and G2 (14.2 to 6.2) are BETTER. G1 reads DISAGREE (S 7.9, Dsh 9.1): for these foods the rows did not help, and the interval is wide with 26 objects in 10 families. G3 has 4 families and is not assessed.

**The planner's expectation of amendment A4 item 4.** It was: X2 = S again; NEW FOOD on U2 between 10 and 13 %; SEEN FOOD with Dsh between 5.5 and 8 %; about 54 rows. All four points were met: X2 = S, 11.3, 6.4 and 55 rows. The planner wrote the expectation after seeing sections 1 to 6, so meeting it is no test of version 2.

**The ranges.** The six half-widths, version 1 to version 2: mass for a name with a row 0.154 to 0.164, mass for the shipped rule 0.260 to 0.284, kcal E0 with a row 0.273 to 0.266, kcal E0 for the shipped rule 0.395 to 0.373, kcal E1 with a row 0.316 to 0.287, kcal E1 for the shipped rule 0.390 to 0.373. The mass ranges are a little wider and the kcal ranges a little narrower. Cross-family coverage on the declared population has every nominal level inside its interval in all 18 lines, and the shares at 80 % nominal run from 79.2 to 80.2 %. On all weighed objects the shares at 80 % are lower, 75.1 to 78.2 %, and the nominal level is still inside every interval. Adding the objects that the declared population leaves out lowers the shares, so those objects are covered less often than the rest. No held-out check of the ranges of version 2 exists.

**What the cross-validated figures can and cannot say.** They say how well each rule predicts a family or an object that its fit has not seen, inside U2. They cannot measure the choices that made version 2: the mass-ok population, the merge of families and the decision to build rows for all 243 objects were made after the look at the 59 objects of G1, G2 and G3. The intervals are family bootstraps. They cover the sampling of families, not the choice of the design, so they are narrower than the real uncertainty about data that version 2 has not seen. The origin lines are small samples: G1 has 26 objects in 10 families, G2 17 in 7, G3 13 in 4. Version 2 is claimed as a development result only. It is scored without further change by MAIN on the 102 never-read meshes and on the weighed real session.

### 7.5 What is not verified

- Everything in this section is development data, after the look. No held-out check of the table, the populations or the ranges of version 2 exists.
- The independent check does not refit the 13 candidate estimators and does not recompute the bootstrap interval ends. Their identity with stage K1 is shown by gate GA1 on the 184 objects. Their cells are recomputed from their predictions.
- Three families of U2 hold several categories. The shipped kind and the food group of such a family are those of its first training object by id. The variance components use the family as the group. As an extra that is not used, with the category as the group t2 is 0.0319, s2 is 0.0150 and w would run from 0.680 to 0.944.
- Four categories rest on one mass-ok object, and a row built from one object is only as good as that object. The SEEN FOOD residuals of such objects, priced by the shipped rule, stay in the residuals of source `row` as in version 1.
- The mass-ok definition looks at `cat_density` only. The flag `atwater` questions the sheet's kcal and not its weight, so objects that carry only `atwater` train the mass fits and stay out of the declared kcal population.
- Names: a name matches a row only by equality of the normalised strings. Name resolution, the pipeline as it runs with version 2 and the freeze of version 2 are stage K7b and are not done here.
- The kcal truth is the sheet kcal, which is the dataset's FNDDS table times the weight, so every kcal figure is agreement with that table. Kcal per 100 g is unchanged (E0 primary, E1 secondary).
- Gate GA4 was run on the commit before this section. The item files carry sheet weights and kcal of MetaFood3D objects. Check the licence terms before any push of this branch. Nothing was pushed.

