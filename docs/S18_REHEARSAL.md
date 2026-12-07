# S18 rehearsal: the parallel session's two calorie lines on the volume of R0 and of T2(C1), on development rows

Status: **rehearsal done on development rows; sections 1 to 5 written.** Section 0 is the declaration exactly as committed before any line was run on a real row; section 0.8 lists what was decided or changed after it. Nothing here is a sealed result. The tables of sections 1, 2 and 4 are generated from `results/s18/` by `pipeline/eval/c2_s18_report.py`; the tables of the rows are built by `pipeline/eval/c2_s18_dev.py`; the lines are priced by `pipeline/eval/c2_s18.py`.

Sources: `results/s18/dev_fit/builder.json`, `results/s18/dev_all/builder.json`, `results/s18/fit/main/gates.json`, `results/s18/all/main/gates.json`, `results/s18/all/main/readout_plates.csv`, `results/s18/mutants.json`, `results/fullplates/kcal/readout5.json`, `results/fullplates/kcal/readout5_all.json`, `pipeline/eval/c2_s18.py`, `pipeline/eval/c2_s18_dev.py`, `pipeline/eval/c2_s18_report.py`, `docs/FULL_PLATES_KCAL.md`.

## 0. Declaration (worker S18 of planner MAIN, 2026-12-07 02:07 CST; written before any line was run on a real row)

### 0.1 What this is

A rehearsal, on development rows, of the sensitivity row S18 of the pre-registration draft `CONFIRM2_PREREG_V2.md` of the second sealed test (the planner's draft, outside git; sha256 `3d7631a05feae83e73d045bd050f9769d06ba20fb86dd30169f5d68a8e3c9f1b`). The row prices the volume of the project's best volume arm, T2(C1) (the blend of the plane and carve volumes with the thin-sheet cap), with the parallel session's two calorie lines (densities measured against the true volume) instead of the shipped densities, and does the same for the shipped volume R0. For calories this pairing has not been computed on plates before. The owner asked on 2026-12-07 to prioritise the benchmarks of the best arm; this rehearsal produces the numbers that belong to this pairing on development rows, and it tests the script `pipeline/eval/c2_s18.py` that will run S18 once on the second sealed set. It is a read-out: it registers nothing, labels nothing and decides nothing.

### 0.2 The specification, word for word

The specification is the item S18 of section 5 of the draft, copied here by a program from the draft with the sha256 above (the item runs from its bold title to the rule `---` that closes the section's text). The planner edited the draft at 01:57:54 CST on 2026-12-07, a few minutes after the worker first read the item (the draft had the sha256 `377358401a8d5c43a7912b740efb73f1f4e1d26899d663f0c535270d4abb7145` at that reading); the worker read the item again against the new hash and found its text unchanged (compared by reading: the first copy was not kept). The quote is of the version with the sha256 of 0.1.

> **S18, the parallel session's two calorie lines** (a registered descriptive row: everything below is fixed now, and no label and no flag depends on it).
>
> * *Frozen.* The commands `price --line v2` and `price --line loo --pack results/par_kcal/lines/pack_345.json` of `pipeline/eval/par_kcal_lines.py` at that session's commit f005ee1e83021d3da461ba381d86057d3d578a92; pack sha256 99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb; id table sha256 b09c5970af791844005d4fdd45c86ca8550d2793bc836ab03ec592e182cc5dce; that session's note on the volume input and the arithmetic of the lines, sha256 56a0586c05d42a2643f05643817c043f50b99c441bcfc3e26801c5549492c0cc. MAIN runs the commands after the run on the published rows; that session never reads a sealed row.
> * *Input*, per found item of arm FROZEN1 in root `main`: the chain's name of the row item; the object id (the `asset_id` of the scored ground-truth item; every scored item is one item of `gt.json` and has exactly one, M0); and a volume, which is the reported volume under R0 and under T2(C1), never the chain's mass volume (the lines' densities were measured against the true volume).
> * *Rows the command does not price* (rule `invalid name`: an empty name; rule `invalid volume`: an empty, non-finite or non-positive volume, which can occur because R0 is scored unfloored) are counted per line and volume, are exempt from the gates, and count in every read-out as mass 0 and calories 0 (item error 100).
> * *Read-outs*, for each line and each of the two volumes, mass first and then calories. (i) Items: the median absolute percentage error of the item's mass and of its calories, the truth being `mass_g` and `kcal` of the scored item (M0), over the found items that carry both and are not flagged `mass_suspect`; paired, by the difference of medians of 3.5, with (a) the chain's own mass and calories of the item (arm FROZEN1; these are also FROZEN-2's) and (b) for calories, path K under the same volume arm. (ii) Plates: the per-plate calorie error of M10 on its population, a found item taking the line's calories and a kept item that is no row keeping its value of path K under the same arm; paired with the chain's own value and with path K. (iii) Every read-out in four cells (the chain's gate path, carve or plane, by the line's rule, a table row or the shipped rule) with the item counts, and by the stratum of the item's object (column `stratum` of the id table: 33 objects in-sample, 102 held out until one scoring on 2026-12-06), with the item counts. (iv) The count of found items whose calories per gram differ between the chain and the line, and the paired comparison on all items and on the items where they agree. (v) A tally of the rule column against the true category (row of the true category, row of another category, shipped rule).
> * *Labels.* `v2`: "version 2 as frozen; where the name has no version-2 row it is the shipped rule in its carve-path form applied to the volume given, which equals the chain's own mass only where the chain priced that same volume". `loo`: "measured category density, leave-one-object-out: a new object of a known category, not a new family; an evaluation device, not a frozen version".
> * *Gates.* Before the run: every object id joins exactly against the id table, and `self-test` prints OK in the deployment. After the run and before any number of S18 is read: on the found items with rule `shipped rule`, gate path carve and kind not topping, the line fed with `v_stock` gives the chain's own mass of the item to 1e-6 relative (a failure is a wiring error in the name column, the units or the volume column, and is repaired without touching a definition); and every priced `loo` row's rule ends with the row's own object id left out.
> * *When.* S18 is computed after the run from the published rows, by a script that is hashed with the seal if it is ready then; otherwise the script is committed after the seal and the results document says so. Nothing above is left to choose in either case.
> * *Expectation of that session:* no resolvable difference per plate; a null says that names bound the gain. Its development evidence (single foods; `results/par_kcal/k0b/README.md` section 5 of that session's branch): with the shipped densities a volume closer to the truth can make the mass worse on the plane path, because the raw envelope's overshoot offsets the deficit of the bulk densities; the measured rows are the pairing that removes that deficit. The ranges `kcal_lo`, `kcal_hi` are density-only ranges: a descriptive count at most.

Nothing in this rehearsal changes, completes or reinterprets that text. Where the text leaves a choice open, the choice closest to its words is taken, marked in the code and in the status of the worker, and listed in section 5 of the finished document for the planner (not made silently).

### 0.3 Rows

* **Development rows of stage 5** (`docs/FULL_PLATES_KCAL.md`, `results/fullplates/kcal/`): per kept chain item of arm FROZEN1 the chain's name, kind, gate path, volumes (`v_stock`, `v_carve`, `v_plane`), mass and calories, and the arm volumes and path-K calories of stage 5. Roots: the validation plates under `iphone_v2` (`val`), the first sealed set under `iphone_v2` (`main`) and the first sealed set under the `lidar_v3b` nominal sensor model (`v3b_nom`; the same plate set under the other sensor model).
* **Truth and object ids** are not in the stage-5 tables. They are joined from committed tables by the keys (scene, ground-truth item): for the first sealed set the committed collect table of the naming study and `results/confirm/sealed/META.json` (its `mesh` is the `asset_id` of the scored ground-truth item, the join that `eval.frozen_score` checks against `gt.json`); for the validation plates `results/frozen/val/kcal_inputs.csv`. Which table gives which column, and how many items it covers per root, is reported in section 1 of the finished document, and a join that is not one-to-one stops the rehearsal.
* **The second sealed set is not opened.** Nothing of scenes s996000 to s997999, nothing of the held-out single-food test files is read.
* **HOLD families.** Stage 5 fixed an order: first the validation plates and the plates of the first sealed set that hold no item of a HOLD family (`docs/SIZE_POLICY.md` 0.4); then all plates of the first sealed set, labelled "items of the HOLD families enter". This rehearsal follows the same order and the same printing rule (per plate, per arm and per item only: no table by family, no row of a HOLD family printed). The second step is run only after the planner has confirmed it, because the standing rules say that nothing new is computed on rows of the HOLD families; the benchmark table of section 4 is comparable with the published per-plate calorie error of the first test only in that second step.
* **Uses of these rows.** The first sealed set was scored on 2026-12-04 and has been development data since. Stage 5's second order step is documented as the sixth use of these rows; the count up to this rehearsal is made from the documents and stated in section 5 of the finished document. This rehearsal is one more use. The rows are in-sample for the project in general, and the plates are simulated scans.

### 0.4 Nothing is tuned

No parameter, threshold, population, tolerance or rule of the lines or of the read-outs is fitted, selected or changed after a number has been seen. The tolerances are those of the specification (1e-6 relative for the wiring identity) or are fixed here before any run: bootstrap B = 10 000 and the first scorer's routines `boot1` and `boot2` of `pipeline/eval/frozen_score.py` with scenes as clusters; a "calories per gram differ" tolerance of 1e-6 relative (S18 (iv) does not name one).

### 0.5 The lines are frozen by hash

| item | value |
|---|---|
| commands | `price --line v2` and `price --line loo --pack results/par_kcal/lines/pack_345.json` of `pipeline/eval/par_kcal_lines.py` |
| commit of the parallel session | `f005ee1e83021d3da461ba381d86057d3d578a92` |
| pack sha256 | `99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb` |
| id table sha256 (`pack_ids_for_main.csv`, 345 objects: strata `dev_210`, `test_in_v2_33`, `test_heldout_102`) | `b09c5970af791844005d4fdd45c86ca8550d2793bc836ab03ec592e182cc5dce` |
| note on the volume input and the arithmetic of the lines (`lines_volume_input.md`) | `56a0586c05d42a2643f05643817c043f50b99c441bcfc3e26801c5549492c0cc` |

The code and the pack are exported from that commit with `git archive` into a scratch folder outside the repository and called by path in a clean interpreter (`python3 -I`, empty environment); nothing of the parallel session's tree is checked out, copied into this branch or committed. The script verifies the pack and the id table by hash before it runs, and `self-test` must print OK in the deployment.

### 0.6 Order of the rehearsal (fixed now)

1. Per root: the object ids of the found items are joined against the id table (every id must join exactly; the count of ids that do not is reported per root). `--line loo` is run on a root only if every id of its rows is in the id table (one unknown id makes the command refuse the whole call); otherwise only `v2` is run there and the document says so.
2. `self-test` of the export.
3. Before the wiring identity is evaluated, two counts that need no truth are printed per root over the found carve-path items: (i) the number whose stored kind differs from the kind that follows from the final name alone (the function the line uses, `infer_kind(name, None)`); (ii) the number whose stored mass volume over reported volume is 1.28 while the kind of the name is not `single`, or 1.0 while it is `single` (to 1e-6). The reason: the line takes the kind from the name alone, the chain's stored mass volume was built with the kind the item had at the volume stage, and where the two differ the factor 1.28 does not cancel and the identity fails for a reason that is not wiring.
4. The two lines are run on the volume of R0 (`v_stock`) and on the volume of T2(C1), on the found items.
5. **The wiring identity of the specification is evaluated first, and only its result is printed:** on the found items with rule `shipped rule`, gate path carve and kind not topping, the line fed with `v_stock` gives the chain's own mass to 1e-6 relative. Then the `loo` rule suffix gate. A failing gate stops the run; no read-out is looked at. If the counts of step 3 are not both 0, the identity is evaluated twice, as written and with the further condition that the kind behind the item's stored mass volume and price is the kind that follows from its name alone; the excluded items are listed with their kinds, and both results go to the planner, who decides the wording of the sealed text. The gate is never changed by the worker.
6. Only then the read-outs of the specification (items, plates, four cells, strata, calories per gram, the tally of the rule column), by the first scorer's routines.
7. The expectations of the parallel session for this rehearsal (a file that the worker does not read before the script, its tests and this declaration are committed; its sha256 is recorded before the first line is run on a real row) are compared with what came out and quoted in section 3 of the finished document, held or failed, without comment on the rest.

### 0.7 Known beforehand

* On validation plates the `v2` line is in-sample at object level (its rows were built from objects that include all 210 development objects), so `loo` is the line to read there. On the first sealed set's rows the 33-object stratum is in-sample for `v2` in the same way; the 102-object stratum was held out until one scoring on 2026-12-06. These cautions stand next to the numbers in every table.
* The expected shape of the answer, from the parallel session's own development evidence (the note quoted in the specification): with the shipped densities a volume closer to the truth can make the mass worse on the plane path, because the raw envelope's overshoot offsets the deficit of the bulk densities; the measured rows remove that deficit. This is background, not a prediction of this rehearsal.

### 0.8 After the declaration: decisions of the planner and one change of the script

Written after the rehearsal; nothing in sections 0.1 to 0.7 is edited.

1. **Decisions of the planner on the first worker's questions (binding).** The open choices of the script stand as listed in section 5, except choice 6, which the planner fixed: calories per gram "differ" means more than 1e-9 relative (the first version of the script had 1e-6; commit e88a24c0, with its test). The step on all plates of the first sealed set is confirmed as a read-out (nothing is fitted or selected); it is one more use of those rows and is counted in section 5. Order: the plates outside the held-out families first, then all plates. The id gate is not relaxed: every object id of the validation root joined the id table (section 1.3), so all three roots were rehearsed. The cautions of section 0.7 stand next to the numbers (sections 2 and 4).
2. **The specification text** is described in section 1.1.
3. **The expectations file.** Its sha256 was recorded before any line was run on a real row; the file was read only after the gates had passed and the read-outs were written; section 3 compares its numbered expectations one by one.
4. **The script was changed once after its gates had passed** (section 1.4): the first read-out attempt stopped in the tally of the rule column on a defect that the synthetic tests could not show. The change, its tests and a new deliberate defect are committed (be1a6a62), the gates were run again on the changed script into new directories, and every number below comes from that second run.

## 1. Identity and gates

### 1.1 The text and the script that were used

The specification is the S18 item of the pre-registration draft, quoted word for word in section 0.2. When the worker read the status file of version 3 of the pre-registration it said that the assembly was not finished, so the planner's rule for that case applied: the item of version 2 plus three decided changes (1e-9 relative for "differ", no change of the script after the gate and S18 computed once into a directory that must not exist, the script's sha256 logged before any table is read). Version 3 was finished afterwards. A word-level comparison made before any read-out was looked at shows that the S18 item of version 3 is the item of version 2 plus exactly those three changes (three changed segments, all insertions of text, no other difference), and that the item of version 2 is, word for word, the item quoted in section 0.2. So the text used and the text of version 3 agree. The sha256 of version 2 at that check is `83f9bcc2249391e8080a974f597b90f41d3963ad16f3cfa6cc740d0bb9463a98`; the sha256 of version 3 at that check is `6ae16fb62328cb60cd346d9355104fb082e333d866c3a711866d30ebcdfd314b`.

The script `pipeline/eval/c2_s18.py` was run in two versions: sha256 `3f11eb7741979088f833181fa711d3eca0b0b8f2444e3a827a9b8dc4187028af` (first attempt, section 1.4) and sha256 `06224016f3ca335aad6827852848fb691e649cc31444e5c66636f136153ad0f8` (every number below; it is the sha256 bound in every `gates.json`). The sha256 of the first version was logged in the worker's status file before any gate or read-out was run (after the builder, which prints only counts of joins and identity checks); that of the second version in the command that started its gates. Both are printed here; the entry that version 3 asks for in the coordination file is the planner's to make. The directories of S18 were created by the gates of the second run (the script itself does not refuse an existing directory; the run script refused it), and the read-outs were written into them once.

### 1.2 The development rows

One table of kept chain items and one table of plates per root and step, built by `pipeline/eval/c2_s18_dev.py` from the committed tables of stage 5 and the collect tables; the builder computes no error against the truth. Step 2 has no validation row: stage 5's tables of step 2 hold the first sealed set only, and the validation plates have no plate of a held-out family, so their rows are those of step 1.

<!-- block: builder -->
| step | root | kept items | found items | joined to a truth row | empty object id | plates | calorie population | found items with mass_suspect | collect row agrees: chain item / name | object id = mesh of META.json | largest relative difference to stage 5 | largest relative difference of true calories |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fit | val | 391 | 381 | 381 | 0 | 95 | 55 | 46 | 381 / 381 | not applicable | 2.7e-16 | 2.1519328258446144e-16 |
| fit | main | 168 | 149 | 149 | 0 | 42 | 27 | 22 | 149 / 149 | 149 of 149 | 2.2e-16 | 1.998023396142867e-16 |
| fit | v3b_nom | 172 | 146 | 146 | 0 | 42 | 27 | 22 | 84 / 110 | 146 of 146 | 2.6e-16 | 1.998023396142867e-16 |
| all | main | 1320 | 1207 | 1207 | 0 | 285 | 98 | 320 | 1207 / 1207 | 1207 of 1207 | 2.2e-16 | 2.451124951569562e-16 |
| all | v3b_nom | 1309 | 1203 | 1203 | 0 | 285 | 98 | 320 | 567 / 864 | 1203 of 1203 | 2.6e-16 | 2.451124951569562e-16 |
<!-- end: builder -->

The two agreement columns compare the chain item index and the final name that the collect row of arm FROZEN1 records with the kept item joined by (scene, ground-truth item). They agree for every found item of the validation plates and of the first sealed set under the iPhone model. Under the second sensor model they agree only in part, because the committed collect table belongs to the iPhone chain; the columns that matter there are the truth columns (object id, true mass, true calories, suspect flag), which are properties of the ground-truth item: the true calories of the collect table equal the kept table's on every found item, and the object id equals the mesh name of `results/confirm/sealed/META.json` on every found item. The builder's identity check against stage 5's committed tables (volumes of R0 and T2(C1), calories of R0 and of path K under T2(C1), per-plate totals) passes on every root.

### 1.3 The gates

The id join, the self-test, the two kind counts, the wiring identity and the `loo` rule suffix, in this order, before any read-out of the run was written. All gates passed on all five root-step combinations.

<!-- block: gates -->
| step | root | found items | ids joined | distinct ids | self-test | carve-path found items | (i) stored kind differs from kind of the name | (ii) factor 1.28 against the name's kind | wiring identity `v2` as written | wiring identity `loo` as written | `loo` rule suffix | gates | script sha256 bound (first 12) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| fit | val | 381 | 381 | 26 | self-test OK | 285 | 0 | 0 | 189 items, 0 fail, max 4.25e-12 | 180 items, 0 fail, max 4.25e-12 | R0 381 priced, 0 fail; T2(C1) 381 priced, 0 fail | passed | 06224016f3ca |
| fit | main | 149 | 149 | 54 | self-test OK | 103 | 1 | 0 | 89 items, 0 fail, max 3.96e-12 | 73 items, 0 fail, max 3.07e-12 | R0 149 priced, 0 fail; T2(C1) 149 priced, 0 fail | passed | 06224016f3ca |
| fit | v3b_nom | 146 | 146 | 54 | self-test OK | 88 | 1 | 0 | 80 items, 0 fail, max 4.52e-12 | 67 items, 0 fail, max 4.52e-12 | R0 146 priced, 0 fail; T2(C1) 146 priced, 0 fail | passed | 06224016f3ca |
| all | main | 1207 | 1207 | 106 | self-test OK | 928 | 2 | 0 | 677 items, 0 fail, max 4.69e-12 | 559 items, 0 fail, max 4.69e-12 | R0 1204 priced, 0 fail; T2(C1) 1207 priced, 0 fail | passed | 06224016f3ca |
| all | v3b_nom | 1203 | 1203 | 106 | self-test OK | 856 | 2 | 0 | 634 items, 0 fail, max 4.52e-12 | 524 items, 0 fail, max 4.52e-12 | R0 1202 priced, 0 fail; T2(C1) 1203 priced, 0 fail | passed | 06224016f3ca |

The second evaluation of the wiring identity (the further condition: the kind behind the stored mass volume is the kind of the name), recorded next to the one that stops the run:

| step | root | line | population as written | population of the second evaluation | fail | largest relative difference | items excluded by the kind condition |
|---|---|---|---|---|---|---|---|
| fit | val | v2 | 189 | 189 | 0 | 4.254808810977707e-12 | none |
| fit | val | loo | 180 | 180 | 0 | 4.254808810977707e-12 | none |
| fit | main | v2 | 89 | 88 | 0 | 3.956987759102118e-12 | fried chicken chunks (main\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| fit | main | loo | 73 | 72 | 0 | 3.0715532341960638e-12 | fried chicken chunks (main\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| fit | v3b_nom | v2 | 80 | 79 | 0 | 4.52133211312703e-12 | fried chicken chunks (v3b_nom\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| fit | v3b_nom | loo | 67 | 66 | 0 | 4.52133211312703e-12 | fried chicken chunks (v3b_nom\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| all | main | v2 | 677 | 675 | 0 | 4.690962418861487e-12 | fried chicken chunks (main\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000); chicken leg (main\|s991496\|4: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| all | main | loo | 559 | 557 | 0 | 4.690962418861487e-12 | fried chicken chunks (main\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000); chicken leg (main\|s991496\|4: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| all | v3b_nom | v2 | 634 | 632 | 0 | 4.52133211312703e-12 | fried chicken chunks (v3b_nom\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000); chicken leg (v3b_nom\|s991496\|5: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
| all | v3b_nom | loo | 524 | 522 | 0 | 4.52133211312703e-12 | fried chicken chunks (v3b_nom\|s991461\|3: stored kind solid, kind of the name pile, mass volume / v_stock 1.000); chicken leg (v3b_nom\|s991496\|5: stored kind solid, kind of the name pile, mass volume / v_stock 1.000) |
<!-- end: gates -->

**For the planner.** Count (i), the stored kind against the kind that follows from the name alone, is 0 on the validation plates and not 0 on the first sealed set's rows (the items are in the second table above, with their stored kind and the kind of their name). Count (ii), the factor 1.28 (`SINGLE_RATIO`) against the name's kind, is 0 everywhere. Both evaluations of the wiring identity pass; the second one excludes the listed items and gives the same largest difference. For the listed items the stored mass volume over the reported volume is 1.0, the factor of the kinds other than single, for both kinds, so the identity holds either way. The gate that stops the run stayed the one as written; the wording of the sealed text is the planner's.

### 1.4 The first attempt and the change of the script

The gates passed on the first version of the script. The read-outs then stopped in the tally of the rule column on every root: "the rule names a row that the table does not hold" (the names `melons`, `chicken wings`, `biscuits`). The line's rule prints the `name` field of a table row, which is the plural, while the script's loader had keyed the rows by the table's key (`melon`, `chicken wing`, `biscuit`). The synthetic tests and the real-export tests of the first version did not show it because the real rows they used (apple, bread, rice) have a name equal to their key. The stop came before the item and plate read-outs of that attempt were written (three count tables had been written); no file of that attempt's read-outs was opened. The files of that attempt are kept outside the repository. The change (commit be1a6a62): rows are identified by name (every row has one, none twice), three new tests (one prices `melon`, `chicken wing` and `biscuit` through the real export and checks that every printed row resolves), and a new deliberate defect; the tests and deliberate defects are in `results/s18/mutants.json`. The gates were run again on the changed script into new directories with the same id join, kind counts and wiring identity as before; the read-outs were written after that.

## 2. The read-outs

Every error is a median of the absolute percentage error, in percent, with a 95 % interval by scenes as clusters (the first scorer's routines, `B_DEFAULT` draws). `line minus own` and `line minus path K` are the paired differences in points (negative = the line is better) with the interval and the p value of the first scorer's paired routine. Mass is first, then calories per item, then calories per plate, then calories per gram and the tally. The populations and cells follow the open choices of section 5 and the specification in section 0.2. In the tables of the plates "found items" counts the found items of the subset and "plates" the plates of the calorie population that the subset reaches.

### 2.1 validation plates (step 1)

<!-- block: ro_fit_val -->
Caution: on the validation plates the `v2` line is in-sample at object level (its rows were built from objects that include the development objects); `loo` is the line to read here.

**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):

| line | volume | n_found | n_invalid_name | n_invalid_volume | n_row | n_shipped_rule | n_priced_no_kcal |
|---|---|---|---|---|---|---|---|
| v2 | R0 | 381 | 0 | 0 | 134 | 247 | 0 |
| v2 | T2C1 | 381 | 0 | 0 | 134 | 247 | 0 |
| loo | R0 | 381 | 0 | 0 | 143 | 238 | 0 |
| loo | T2C1 | 381 | 0 | 0 | 143 | 238 | 0 |

**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):

| line | volume | subset | n_found | n_readout_population |
|---|---|---|---|---|
| v2 | R0 | all | 381 | 335 |
| v2 | R0 | cell:carve\|row | 96 | 90 |
| v2 | R0 | cell:carve\|shipped rule | 189 | 159 |
| v2 | R0 | cell:plane\|row | 38 | 38 |
| v2 | R0 | cell:plane\|shipped rule | 58 | 48 |
| v2 | R0 | cell:not priced | 0 | 0 |
| v2 | R0 | stratum:dev_210 | 381 | 335 |
| v2 | T2C1 | all | 381 | 335 |
| v2 | T2C1 | cell:carve\|row | 96 | 90 |
| v2 | T2C1 | cell:carve\|shipped rule | 189 | 159 |
| v2 | T2C1 | cell:plane\|row | 38 | 38 |
| v2 | T2C1 | cell:plane\|shipped rule | 58 | 48 |
| v2 | T2C1 | cell:not priced | 0 | 0 |
| v2 | T2C1 | stratum:dev_210 | 381 | 335 |
| loo | R0 | all | 381 | 335 |
| loo | R0 | cell:carve\|row | 105 | 99 |
| loo | R0 | cell:carve\|shipped rule | 180 | 150 |
| loo | R0 | cell:plane\|row | 38 | 38 |
| loo | R0 | cell:plane\|shipped rule | 58 | 48 |
| loo | R0 | cell:not priced | 0 | 0 |
| loo | R0 | stratum:dev_210 | 381 | 335 |
| loo | T2C1 | all | 381 | 335 |
| loo | T2C1 | cell:carve\|row | 105 | 99 |
| loo | T2C1 | cell:carve\|shipped rule | 180 | 150 |
| loo | T2C1 | cell:plane\|row | 38 | 38 |
| loo | T2C1 | cell:plane\|shipped rule | 58 | 48 |
| loo | T2C1 | cell:not priced | 0 | 0 |
| loo | T2C1 | stratum:dev_210 | 381 | 335 |

**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 335 | 95 | 20.0 [17.4, 22.5] | 20.0 [18.0, 22.4] | - | -0.0 [-2.0, +1.6], p = 0.848 | - |
| v2 | R0 | cell:carve\|row | 90 | 61 | 9.1 [7.7, 10.5] | 10.2 [8.7, 15.0] | - | -1.1 [-5.6, +0.6], p = 0.232 | - |
| v2 | R0 | cell:carve\|shipped rule | 159 | 69 | 27.1 [22.4, 30.6] | 27.1 [22.4, 30.6] | - | +0.0 [-0.0, +0.0], p = 0.815 | - |
| v2 | R0 | cell:plane\|row | 38 | 18 | 12.3 [10.5, 15.1] | 19.3 [15.2, 21.3] | - | -7.1 [-8.5, -4.1], p = 0.001 | - |
| v2 | R0 | cell:plane\|shipped rule | 48 | 23 | 30.8 [26.4, 38.1] | 22.5 [18.1, 27.7] | - | +8.3 [+4.0, +13.6], p = 0.002 | - |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | R0 | stratum:dev_210 | 335 | 95 | 20.0 [17.4, 22.5] | 20.0 [18.0, 22.4] | - | -0.0 [-2.0, +1.6], p = 0.848 | - |
| v2 | R0 | cpg:agree | 335 | 95 | 20.0 [17.4, 22.5] | 20.0 [18.0, 22.4] | - | -0.0 [-2.0, +1.6], p = 0.848 | - |
| v2 | T2C1 | all | 335 | 95 | 21.0 [18.8, 24.9] | 20.0 [18.0, 22.4] | - | +1.0 [-0.5, +3.4], p = 0.149 | - |
| v2 | T2C1 | cell:carve\|row | 90 | 61 | 9.1 [6.7, 10.5] | 10.2 [8.7, 15.0] | - | -1.1 [-6.0, +1.0], p = 0.339 | - |
| v2 | T2C1 | cell:carve\|shipped rule | 159 | 69 | 30.7 [26.7, 34.2] | 27.1 [22.4, 30.6] | - | +3.7 [+1.4, +6.3], p = 0.001 | - |
| v2 | T2C1 | cell:plane\|row | 38 | 18 | 8.9 [5.6, 10.7] | 19.3 [15.2, 21.3] | - | -10.5 [-13.6, -6.5], p = 0.001 | - |
| v2 | T2C1 | cell:plane\|shipped rule | 48 | 23 | 29.0 [23.8, 36.0] | 22.5 [18.1, 27.7] | - | +6.5 [+3.0, +10.1], p = 0.001 | - |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | T2C1 | stratum:dev_210 | 335 | 95 | 21.0 [18.8, 24.9] | 20.0 [18.0, 22.4] | - | +1.0 [-0.5, +3.4], p = 0.149 | - |
| v2 | T2C1 | cpg:agree | 335 | 95 | 21.0 [18.8, 24.9] | 20.0 [18.0, 22.4] | - | +1.0 [-0.5, +3.4], p = 0.149 | - |
| loo | R0 | all | 335 | 95 | 20.3 [17.3, 22.7] | 20.0 [18.0, 22.4] | - | +0.3 [-1.7, +1.9], p = 0.811 | - |
| loo | R0 | cell:carve\|row | 99 | 64 | 9.6 [8.1, 12.2] | 12.3 [9.1, 16.0] | - | -2.7 [-6.6, +0.6], p = 0.176 | - |
| loo | R0 | cell:carve\|shipped rule | 150 | 66 | 24.7 [20.3, 30.1] | 24.7 [20.3, 30.1] | - | +0.0 [-0.0, +0.0], p = 0.744 | - |
| loo | R0 | cell:plane\|row | 38 | 18 | 12.1 [10.0, 15.0] | 19.3 [15.2, 21.3] | - | -7.3 [-8.7, -4.1], p = 0.001 | - |
| loo | R0 | cell:plane\|shipped rule | 48 | 23 | 30.8 [26.4, 38.1] | 22.5 [18.1, 27.7] | - | +8.3 [+4.0, +13.6], p = 0.002 | - |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | R0 | stratum:dev_210 | 335 | 95 | 20.3 [17.3, 22.7] | 20.0 [18.0, 22.4] | - | +0.3 [-1.7, +1.9], p = 0.811 | - |
| loo | R0 | cpg:agree | 335 | 95 | 20.3 [17.3, 22.7] | 20.0 [18.0, 22.4] | - | +0.3 [-1.7, +1.9], p = 0.811 | - |
| loo | T2C1 | all | 335 | 95 | 21.1 [19.1, 24.9] | 20.0 [18.0, 22.4] | - | +1.1 [-0.4, +3.5], p = 0.118 | - |
| loo | T2C1 | cell:carve\|row | 99 | 64 | 9.5 [7.2, 12.2] | 12.3 [9.1, 16.0] | - | -2.8 [-6.9, +0.9], p = 0.173 | - |
| loo | T2C1 | cell:carve\|shipped rule | 150 | 66 | 29.9 [25.9, 33.2] | 24.7 [20.3, 30.1] | - | +5.1 [+1.9, +6.8], p = 0.000 | - |
| loo | T2C1 | cell:plane\|row | 38 | 18 | 9.3 [5.4, 10.6] | 19.3 [15.2, 21.3] | - | -10.1 [-13.8, -6.5], p = 0.001 | - |
| loo | T2C1 | cell:plane\|shipped rule | 48 | 23 | 29.0 [23.8, 36.0] | 22.5 [18.1, 27.7] | - | +6.5 [+3.0, +10.1], p = 0.001 | - |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | T2C1 | stratum:dev_210 | 335 | 95 | 21.1 [19.1, 24.9] | 20.0 [18.0, 22.4] | - | +1.1 [-0.4, +3.5], p = 0.118 | - |
| loo | T2C1 | cpg:agree | 335 | 95 | 21.1 [19.1, 24.9] | 20.0 [18.0, 22.4] | - | +1.1 [-0.4, +3.5], p = 0.118 | - |

**Calories per item, median absolute error in percent** (`readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 335 | 95 | 28.6 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -2.1 [-6.7, +1.2], p = 0.142 | -2.1 [-6.7, +1.2], p = 0.142 |
| v2 | R0 | cell:carve\|row | 90 | 61 | 9.9 [7.6, 12.2] | 15.3 [10.6, 21.5] | 15.3 [10.6, 21.5] | -5.4 [-10.9, -1.4], p = 0.002 | -5.4 [-10.9, -1.4], p = 0.002 |
| v2 | R0 | cell:carve\|shipped rule | 159 | 69 | 56.0 [41.8, 61.3] | 56.0 [41.8, 61.3] | 56.0 [41.8, 61.3] | -0.0 [-0.0, +0.0], p = 0.888 | -0.0 [-0.0, +0.0], p = 0.888 |
| v2 | R0 | cell:plane\|row | 38 | 18 | 16.1 [12.0, 19.1] | 23.1 [18.7, 25.0] | 23.1 [18.7, 25.0] | -7.0 [-8.1, -3.0], p = 0.004 | -7.0 [-8.1, -3.0], p = 0.004 |
| v2 | R0 | cell:plane\|shipped rule | 48 | 23 | 57.9 [43.2, 67.6] | 56.6 [43.6, 68.3] | 56.6 [43.6, 68.3] | +1.3 [-8.9, +9.7], p = 0.581 | +1.3 [-8.9, +9.7], p = 0.581 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:dev_210 | 335 | 95 | 28.6 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -2.1 [-6.7, +1.2], p = 0.142 | -2.1 [-6.7, +1.2], p = 0.142 |
| v2 | R0 | cpg:agree | 335 | 95 | 28.6 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -2.1 [-6.7, +1.2], p = 0.142 | -2.1 [-6.7, +1.2], p = 0.142 |
| v2 | T2C1 | all | 335 | 95 | 28.4 [22.7, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.2 [-5.7, +2.2], p = 0.472 | -4.3 [-6.9, -0.0], p = 0.048 |
| v2 | T2C1 | cell:carve\|row | 90 | 61 | 11.2 [9.4, 13.7] | 15.3 [10.6, 21.5] | 16.7 [13.8, 24.7] | -4.1 [-8.7, +0.5], p = 0.095 | -5.5 [-12.1, -2.4], p = 0.000 |
| v2 | T2C1 | cell:carve\|shipped rule | 159 | 69 | 57.2 [40.2, 63.1] | 56.0 [41.8, 61.3] | 57.2 [40.2, 63.1] | +1.1 [-4.0, +4.5], p = 0.383 | -0.0 [-0.0, +0.0], p = 0.903 |
| v2 | T2C1 | cell:plane\|row | 38 | 18 | 10.9 [7.5, 14.2] | 23.1 [18.7, 25.0] | 16.6 [13.3, 18.6] | -12.2 [-14.7, -7.3], p = 0.001 | -5.7 [-8.6, -1.9], p = 0.001 |
| v2 | T2C1 | cell:plane\|shipped rule | 48 | 23 | 59.5 [46.3, 66.9] | 56.6 [43.6, 68.3] | 56.3 [42.3, 65.9] | +2.8 [-6.1, +9.4], p = 0.404 | +3.2 [-5.3, +9.5], p = 0.327 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:dev_210 | 335 | 95 | 28.4 [22.7, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.2 [-5.7, +2.2], p = 0.472 | -4.3 [-6.9, -0.0], p = 0.048 |
| v2 | T2C1 | cpg:agree | 335 | 95 | 28.4 [22.7, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.2 [-5.7, +2.2], p = 0.472 | -4.3 [-6.9, -0.0], p = 0.048 |
| loo | R0 | all | 335 | 95 | 27.5 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -3.1 [-6.6, +1.2], p = 0.137 | -3.1 [-6.6, +1.2], p = 0.137 |
| loo | R0 | cell:carve\|row | 99 | 64 | 10.3 [8.1, 12.0] | 13.2 [10.0, 18.0] | 13.2 [10.0, 18.0] | -2.9 [-8.4, -0.4], p = 0.025 | -2.9 [-8.4, -0.4], p = 0.025 |
| loo | R0 | cell:carve\|shipped rule | 150 | 66 | 58.4 [47.8, 61.7] | 58.4 [47.8, 61.7] | 58.4 [47.8, 61.7] | +0.0 [-0.0, +0.0], p = 0.823 | +0.0 [-0.0, +0.0], p = 0.823 |
| loo | R0 | cell:plane\|row | 38 | 18 | 16.2 [12.0, 19.2] | 23.1 [18.7, 25.0] | 23.1 [18.7, 25.0] | -6.9 [-8.2, -3.1], p = 0.004 | -6.9 [-8.2, -3.1], p = 0.004 |
| loo | R0 | cell:plane\|shipped rule | 48 | 23 | 57.9 [43.2, 67.6] | 56.6 [43.6, 68.3] | 56.6 [43.6, 68.3] | +1.3 [-8.9, +9.7], p = 0.581 | +1.3 [-8.9, +9.7], p = 0.581 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:dev_210 | 335 | 95 | 27.5 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -3.1 [-6.6, +1.2], p = 0.137 | -3.1 [-6.6, +1.2], p = 0.137 |
| loo | R0 | cpg:agree | 335 | 95 | 27.5 [22.1, 37.7] | 30.7 [25.0, 37.7] | 30.7 [25.0, 37.7] | -3.1 [-6.6, +1.2], p = 0.137 | -3.1 [-6.6, +1.2], p = 0.137 |
| loo | T2C1 | all | 335 | 95 | 28.2 [22.4, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.5 [-5.9, +1.8], p = 0.375 | -4.6 [-7.1, -0.0], p = 0.043 |
| loo | T2C1 | cell:carve\|row | 99 | 64 | 11.1 [9.1, 13.2] | 13.2 [10.0, 18.0] | 17.0 [13.9, 22.3] | -2.1 [-7.4, +0.9], p = 0.146 | -5.9 [-10.4, -2.9], p = 0.000 |
| loo | T2C1 | cell:carve\|shipped rule | 150 | 66 | 60.1 [50.2, 64.0] | 58.4 [47.8, 61.7] | 60.1 [50.2, 64.0] | +1.7 [-1.8, +4.4], p = 0.270 | -0.0 [-0.0, +0.0], p = 0.949 |
| loo | T2C1 | cell:plane\|row | 38 | 18 | 10.7 [7.3, 14.5] | 23.1 [18.7, 25.0] | 16.6 [13.3, 18.6] | -12.4 [-14.8, -6.9], p = 0.001 | -5.9 [-8.7, -1.5], p = 0.002 |
| loo | T2C1 | cell:plane\|shipped rule | 48 | 23 | 59.5 [46.3, 66.9] | 56.6 [43.6, 68.3] | 56.3 [42.3, 65.9] | +2.8 [-6.1, +9.4], p = 0.404 | +3.2 [-5.3, +9.5], p = 0.327 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:dev_210 | 335 | 95 | 28.2 [22.4, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.5 [-5.9, +1.8], p = 0.375 | -4.6 [-7.1, -0.0], p = 0.043 |
| loo | T2C1 | cpg:agree | 335 | 95 | 28.2 [22.4, 37.4] | 30.7 [25.0, 37.7] | 32.8 [27.3, 38.0] | -2.5 [-5.9, +1.8], p = 0.375 | -4.6 [-7.1, -0.0], p = 0.043 |

**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):

| line | volume | subset | found items | plates | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 381 | 55 | 25.2 [21.6, 34.4] | 26.3 [22.7, 32.4] | 26.3 [22.7, 32.4] | -1.1 [-5.9, +2.5], p = 0.636 | -1.1 [-5.9, +2.5], p = 0.636 |
| v2 | R0 | cell:carve\|row | 96 | 34 | 25.5 [21.6, 35.2] | 26.2 [22.0, 35.5] | 26.2 [22.0, 35.5] | -0.7 [-4.4, +2.8], p = 0.399 | -0.7 [-4.4, +2.8], p = 0.399 |
| v2 | R0 | cell:carve\|shipped rule | 189 | 40 | 26.2 [22.7, 36.2] | 26.2 [22.7, 36.2] | 26.2 [22.7, 36.2] | +0.0 [-0.0, +0.0], p = 0.865 | +0.0 [-0.0, +0.0], p = 0.865 |
| v2 | R0 | cell:plane\|row | 38 | 13 | 19.2 [16.2, 31.9] | 22.7 [13.6, 32.1] | 22.7 [13.6, 32.1] | -3.5 [-5.1, +4.4], p = 0.193 | -3.5 [-5.1, +4.4], p = 0.193 |
| v2 | R0 | cell:plane\|shipped rule | 58 | 15 | 27.2 [14.7, 53.4] | 26.4 [19.6, 45.8] | 26.4 [19.6, 45.8] | +0.9 [-13.1, +8.0], p = 0.783 | +0.9 [-13.1, +8.0], p = 0.783 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:dev_210 | 381 | 55 | 25.2 [21.6, 34.4] | 26.3 [22.7, 32.4] | 26.3 [22.7, 32.4] | -1.1 [-5.9, +2.5], p = 0.636 | -1.1 [-5.9, +2.5], p = 0.636 |
| v2 | T2C1 | all | 381 | 55 | 26.6 [21.0, 32.5] | 26.3 [22.7, 32.4] | 29.3 [20.6, 33.5] | +0.3 [-5.0, +3.9], p = 0.860 | -2.7 [-6.7, +1.6], p = 0.352 |
| v2 | T2C1 | cell:carve\|row | 96 | 34 | 28.3 [21.7, 37.4] | 26.2 [22.0, 35.5] | 29.4 [21.4, 38.7] | +2.1 [-3.8, +5.4], p = 0.513 | -1.1 [-1.8, +1.1], p = 0.302 |
| v2 | T2C1 | cell:carve\|shipped rule | 189 | 40 | 29.4 [21.0, 40.3] | 26.2 [22.7, 36.2] | 29.4 [21.0, 40.3] | +3.2 [-4.5, +6.0], p = 0.540 | -0.0 [-0.0, +0.0], p = 0.903 |
| v2 | T2C1 | cell:plane\|row | 38 | 13 | 23.1 [13.8, 31.0] | 22.7 [13.6, 32.1] | 18.3 [14.4, 33.5] | +0.4 [-9.0, +7.3], p = 0.753 | +4.8 [-5.5, +6.8], p = 0.936 |
| v2 | T2C1 | cell:plane\|shipped rule | 58 | 15 | 23.5 [19.3, 51.9] | 26.4 [19.6, 45.8] | 26.4 [16.1, 42.6] | -2.9 [-11.2, +5.8], p = 0.582 | -2.9 [-13.4, +9.1], p = 0.984 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:dev_210 | 381 | 55 | 26.6 [21.0, 32.5] | 26.3 [22.7, 32.4] | 29.3 [20.6, 33.5] | +0.3 [-5.0, +3.9], p = 0.860 | -2.7 [-6.7, +1.6], p = 0.352 |
| loo | R0 | all | 381 | 55 | 25.8 [21.3, 34.8] | 26.3 [22.7, 32.4] | 26.3 [22.7, 32.4] | -0.5 [-5.5, +2.7], p = 0.649 | -0.5 [-5.5, +2.7], p = 0.649 |
| loo | R0 | cell:carve\|row | 105 | 36 | 25.9 [21.7, 35.4] | 26.2 [23.3, 35.5] | 26.2 [23.3, 35.5] | -0.3 [-3.8, +2.9], p = 0.687 | -0.3 [-3.8, +2.9], p = 0.687 |
| loo | R0 | cell:carve\|shipped rule | 180 | 40 | 26.2 [22.7, 36.2] | 26.2 [22.7, 36.2] | 26.2 [22.7, 36.2] | +0.0 [-0.0, +0.0], p = 0.825 | +0.0 [-0.0, +0.0], p = 0.825 |
| loo | R0 | cell:plane\|row | 38 | 13 | 19.2 [16.1, 31.8] | 22.7 [13.6, 32.1] | 22.7 [13.6, 32.1] | -3.5 [-5.1, +4.4], p = 0.193 | -3.5 [-5.1, +4.4], p = 0.193 |
| loo | R0 | cell:plane\|shipped rule | 58 | 15 | 27.2 [14.7, 53.4] | 26.4 [19.6, 45.8] | 26.4 [19.6, 45.8] | +0.9 [-13.1, +8.0], p = 0.783 | +0.9 [-13.1, +8.0], p = 0.783 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:dev_210 | 381 | 55 | 25.8 [21.3, 34.8] | 26.3 [22.7, 32.4] | 26.3 [22.7, 32.4] | -0.5 [-5.5, +2.7], p = 0.649 | -0.5 [-5.5, +2.7], p = 0.649 |
| loo | T2C1 | all | 381 | 55 | 26.6 [21.0, 32.5] | 26.3 [22.7, 32.4] | 29.3 [20.6, 33.5] | +0.3 [-5.0, +3.8], p = 0.838 | -2.7 [-6.7, +1.6], p = 0.371 |
| loo | T2C1 | cell:carve\|row | 105 | 36 | 28.1 [21.8, 37.1] | 26.2 [23.3, 35.5] | 29.4 [21.4, 38.7] | +1.9 [-3.9, +5.1], p = 0.554 | -1.2 [-2.2, +1.5], p = 0.311 |
| loo | T2C1 | cell:carve\|shipped rule | 180 | 40 | 29.4 [21.0, 40.3] | 26.2 [22.7, 36.2] | 29.4 [21.0, 40.3] | +3.2 [-4.5, +6.0], p = 0.540 | -0.0 [-0.0, +0.0], p = 0.904 |
| loo | T2C1 | cell:plane\|row | 38 | 13 | 22.9 [13.7, 31.2] | 22.7 [13.6, 32.1] | 18.3 [14.4, 33.5] | +0.2 [-9.2, +7.4], p = 0.753 | +4.6 [-5.5, +6.8], p = 0.936 |
| loo | T2C1 | cell:plane\|shipped rule | 58 | 15 | 23.5 [19.3, 51.9] | 26.4 [19.6, 45.8] | 26.4 [16.1, 42.6] | -2.9 [-11.2, +5.8], p = 0.582 | -2.9 [-13.4, +9.1], p = 0.984 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:dev_210 | 381 | 55 | 26.6 [21.0, 32.5] | 26.3 [22.7, 32.4] | 29.3 [20.6, 33.5] | +0.3 [-5.0, +3.8], p = 0.838 | -2.7 [-6.7, +1.6], p = 0.371 |

**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):

| line | volume | subset | n_found | n_priced | n_comparable | n_differ | n_agree |
|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 381 | 381 | 381 | 0 | 381 |
| v2 | R0 | cell:carve\|row | 96 | 96 | 96 | 0 | 96 |
| v2 | R0 | cell:carve\|shipped rule | 189 | 189 | 189 | 0 | 189 |
| v2 | R0 | cell:plane\|row | 38 | 38 | 38 | 0 | 38 |
| v2 | R0 | cell:plane\|shipped rule | 58 | 58 | 58 | 0 | 58 |
| v2 | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | R0 | stratum:dev_210 | 381 | 381 | 381 | 0 | 381 |
| v2 | T2C1 | all | 381 | 381 | 381 | 0 | 381 |
| v2 | T2C1 | cell:carve\|row | 96 | 96 | 96 | 0 | 96 |
| v2 | T2C1 | cell:carve\|shipped rule | 189 | 189 | 189 | 0 | 189 |
| v2 | T2C1 | cell:plane\|row | 38 | 38 | 38 | 0 | 38 |
| v2 | T2C1 | cell:plane\|shipped rule | 58 | 58 | 58 | 0 | 58 |
| v2 | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | T2C1 | stratum:dev_210 | 381 | 381 | 381 | 0 | 381 |
| loo | R0 | all | 381 | 381 | 381 | 0 | 381 |
| loo | R0 | cell:carve\|row | 105 | 105 | 105 | 0 | 105 |
| loo | R0 | cell:carve\|shipped rule | 180 | 180 | 180 | 0 | 180 |
| loo | R0 | cell:plane\|row | 38 | 38 | 38 | 0 | 38 |
| loo | R0 | cell:plane\|shipped rule | 58 | 58 | 58 | 0 | 58 |
| loo | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | R0 | stratum:dev_210 | 381 | 381 | 381 | 0 | 381 |
| loo | T2C1 | all | 381 | 381 | 381 | 0 | 381 |
| loo | T2C1 | cell:carve\|row | 105 | 105 | 105 | 0 | 105 |
| loo | T2C1 | cell:carve\|shipped rule | 180 | 180 | 180 | 0 | 180 |
| loo | T2C1 | cell:plane\|row | 38 | 38 | 38 | 0 | 38 |
| loo | T2C1 | cell:plane\|shipped rule | 58 | 58 | 58 | 0 | 58 |
| loo | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | T2C1 | stratum:dev_210 | 381 | 381 | 381 | 0 | 381 |

**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):

| line | volume | stratum | row of the true category | row of another category | shipped rule | not priced |
|---|---|---|---|---|---|---|
| loo | R0 | all | 111 | 32 | 238 | 0 |
| loo | R0 | dev_210 | 111 | 32 | 238 | 0 |
| loo | T2C1 | all | 111 | 32 | 238 | 0 |
| loo | T2C1 | dev_210 | 111 | 32 | 238 | 0 |
| v2 | R0 | all | 111 | 23 | 247 | 0 |
| v2 | R0 | dev_210 | 111 | 23 | 247 | 0 |
| v2 | T2C1 | all | 111 | 23 | 247 | 0 |
| v2 | T2C1 | dev_210 | 111 | 23 | 247 | 0 |

<!-- end: ro_fit_val -->

### 2.2 first sealed set, iPhone model, plates outside the held-out families (step 1)

<!-- block: ro_fit_main -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):

| line | volume | n_found | n_invalid_name | n_invalid_volume | n_row | n_shipped_rule | n_priced_no_kcal |
|---|---|---|---|---|---|---|---|
| v2 | R0 | 149 | 0 | 0 | 20 | 129 | 0 |
| v2 | T2C1 | 149 | 0 | 0 | 20 | 129 | 0 |
| loo | R0 | 149 | 0 | 0 | 46 | 103 | 0 |
| loo | T2C1 | 149 | 0 | 0 | 46 | 103 | 0 |

**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):

| line | volume | subset | n_found | n_readout_population |
|---|---|---|---|---|
| v2 | R0 | all | 149 | 125 |
| v2 | R0 | cell:carve\|row | 14 | 6 |
| v2 | R0 | cell:carve\|shipped rule | 89 | 79 |
| v2 | R0 | cell:plane\|row | 6 | 4 |
| v2 | R0 | cell:plane\|shipped rule | 40 | 36 |
| v2 | R0 | cell:not priced | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 22 |
| v2 | R0 | stratum:test_heldout_102 | 113 | 103 |
| v2 | T2C1 | all | 149 | 125 |
| v2 | T2C1 | cell:carve\|row | 14 | 6 |
| v2 | T2C1 | cell:carve\|shipped rule | 89 | 79 |
| v2 | T2C1 | cell:plane\|row | 6 | 4 |
| v2 | T2C1 | cell:plane\|shipped rule | 40 | 36 |
| v2 | T2C1 | cell:not priced | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 22 |
| v2 | T2C1 | stratum:test_heldout_102 | 113 | 103 |
| loo | R0 | all | 149 | 125 |
| loo | R0 | cell:carve\|row | 30 | 22 |
| loo | R0 | cell:carve\|shipped rule | 73 | 63 |
| loo | R0 | cell:plane\|row | 16 | 13 |
| loo | R0 | cell:plane\|shipped rule | 30 | 27 |
| loo | R0 | cell:not priced | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 36 | 22 |
| loo | R0 | stratum:test_heldout_102 | 113 | 103 |
| loo | T2C1 | all | 149 | 125 |
| loo | T2C1 | cell:carve\|row | 30 | 22 |
| loo | T2C1 | cell:carve\|shipped rule | 73 | 63 |
| loo | T2C1 | cell:plane\|row | 16 | 13 |
| loo | T2C1 | cell:plane\|shipped rule | 30 | 27 |
| loo | T2C1 | cell:not priced | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 22 |
| loo | T2C1 | stratum:test_heldout_102 | 113 | 103 |

**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 125 | 42 | 29.6 [20.7, 37.7] | 27.7 [20.7, 34.3] | - | +1.9 [-2.6, +6.1], p = 0.388 | - |
| v2 | R0 | cell:carve\|row | 6 | 4 | 15.1 [10.6, 37.7] | 9.3 [5.5, 21.3] | - | +5.7 [-1.3, +28.9], p = 0.273 | - |
| v2 | R0 | cell:carve\|shipped rule | 79 | 29 | 30.9 [25.1, 39.8] | 30.9 [25.1, 39.8] | - | -0.0 [-0.0, +0.0], p = 0.674 | - |
| v2 | R0 | cell:plane\|row | 4 | 4 | 6.5 [1.8, 15.9] | 9.1 [3.0, 18.1] | - | -2.6 [-7.2, +2.2], p = 0.514 | - |
| v2 | R0 | cell:plane\|shipped rule | 36 | 13 | 37.4 [16.1, 45.1] | 31.5 [19.5, 38.4] | - | +5.9 [-12.2, +16.7], p = 0.539 | - |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | R0 | stratum:test_in_v2_33 | 22 | 16 | 14.6 [8.7, 25.7] | 16.2 [8.8, 27.5] | - | -1.5 [-10.9, +6.6], p = 0.803 | - |
| v2 | R0 | stratum:test_heldout_102 | 103 | 40 | 33.5 [25.6, 41.1] | 31.1 [25.1, 35.0] | - | +2.4 [-1.5, +7.5], p = 0.256 | - |
| v2 | R0 | cpg:agree | 119 | 42 | 27.8 [20.3, 37.3] | 26.8 [20.4, 33.5] | - | +1.0 [-2.7, +6.6], p = 0.407 | - |
| v2 | T2C1 | all | 125 | 42 | 29.4 [22.9, 35.4] | 27.7 [20.7, 34.3] | - | +1.7 [-4.3, +5.3], p = 0.842 | - |
| v2 | T2C1 | cell:carve\|row | 6 | 4 | 11.2 [0.4, 34.5] | 9.3 [5.5, 21.3] | - | +1.8 [-21.0, +25.7], p = 0.552 | - |
| v2 | T2C1 | cell:carve\|shipped rule | 79 | 29 | 29.8 [23.6, 40.4] | 30.9 [25.1, 39.8] | - | -1.1 [-6.0, +4.0], p = 0.744 | - |
| v2 | T2C1 | cell:plane\|row | 4 | 4 | 8.0 [2.4, 12.6] | 9.1 [3.0, 18.1] | - | -1.2 [-11.5, +9.6], p = 0.649 | - |
| v2 | T2C1 | cell:plane\|shipped rule | 36 | 13 | 35.2 [12.8, 44.1] | 31.5 [19.5, 38.4] | - | +3.7 [-8.4, +13.0], p = 0.510 | - |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 12.5 [8.2, 21.8] | 16.2 [8.8, 27.5] | - | -3.7 [-12.1, +4.6], p = 0.593 | - |
| v2 | T2C1 | stratum:test_heldout_102 | 103 | 40 | 32.0 [25.3, 40.1] | 31.1 [25.1, 35.0] | - | +0.9 [-4.4, +6.1], p = 0.801 | - |
| v2 | T2C1 | cpg:agree | 119 | 42 | 29.4 [23.2, 36.4] | 26.8 [20.4, 33.5] | - | +2.5 [-2.4, +6.3], p = 0.449 | - |
| loo | R0 | all | 125 | 42 | 29.6 [23.5, 39.0] | 27.7 [20.7, 34.3] | - | +1.9 [-2.6, +7.3], p = 0.394 | - |
| loo | R0 | cell:carve\|row | 22 | 14 | 26.8 [13.9, 44.7] | 24.9 [11.9, 39.8] | - | +1.9 [-7.2, +22.2], p = 0.465 | - |
| loo | R0 | cell:carve\|shipped rule | 63 | 29 | 30.4 [23.9, 39.6] | 30.4 [23.9, 39.6] | - | +0.0 [-0.0, +0.0], p = 0.608 | - |
| loo | R0 | cell:plane\|row | 13 | 10 | 21.7 [7.6, 120.2] | 18.1 [9.1, 38.4] | - | +3.6 [-18.7, +95.1], p = 0.737 | - |
| loo | R0 | cell:plane\|shipped rule | 27 | 12 | 34.2 [14.6, 46.3] | 31.0 [20.3, 35.0] | - | +3.2 [-12.5, +16.5], p = 0.497 | - |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | R0 | stratum:test_in_v2_33 | 22 | 16 | 11.8 [8.3, 25.7] | 16.2 [8.8, 27.5] | - | -4.4 [-12.4, +4.6], p = 0.646 | - |
| loo | R0 | stratum:test_heldout_102 | 103 | 40 | 33.6 [25.8, 42.1] | 31.1 [25.1, 35.0] | - | +2.5 [-1.6, +9.2], p = 0.227 | - |
| loo | R0 | cpg:agree | 119 | 42 | 27.8 [22.0, 41.1] | 26.8 [20.4, 33.5] | - | +1.0 [-2.8, +9.0], p = 0.408 | - |
| loo | T2C1 | all | 125 | 42 | 29.7 [22.9, 33.6] | 27.7 [20.7, 34.3] | - | +2.0 [-3.7, +5.6], p = 0.756 | - |
| loo | T2C1 | cell:carve\|row | 22 | 14 | 27.2 [18.0, 43.6] | 24.9 [11.9, 39.8] | - | +2.3 [-9.5, +18.7], p = 0.697 | - |
| loo | T2C1 | cell:carve\|shipped rule | 63 | 29 | 29.9 [24.6, 40.9] | 30.4 [23.9, 39.6] | - | -0.6 [-5.0, +6.4], p = 0.754 | - |
| loo | T2C1 | cell:plane\|row | 13 | 10 | 13.4 [4.7, 30.4] | 18.1 [9.1, 38.4] | - | -4.7 [-19.2, +1.5], p = 0.262 | - |
| loo | T2C1 | cell:plane\|shipped rule | 27 | 12 | 33.4 [12.5, 41.4] | 31.0 [20.3, 35.0] | - | +2.4 [-9.4, +12.4], p = 0.486 | - |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 15.6 [8.8, 21.7] | 16.2 [8.8, 27.5] | - | -0.5 [-9.9, +9.0], p = 0.971 | - |
| loo | T2C1 | stratum:test_heldout_102 | 103 | 40 | 32.0 [26.7, 40.1] | 31.1 [25.1, 35.0] | - | +0.9 [-3.7, +5.9], p = 0.763 | - |
| loo | T2C1 | cpg:agree | 119 | 42 | 29.7 [23.6, 36.2] | 26.8 [20.4, 33.5] | - | +2.9 [-1.9, +6.6], p = 0.340 | - |

**Calories per item, median absolute error in percent** (`readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 125 | 42 | 35.7 [25.1, 42.1] | 35.2 [26.4, 40.0] | 35.2 [26.4, 40.0] | +0.5 [-3.3, +4.1], p = 0.757 | +0.5 [-3.3, +4.1], p = 0.757 |
| v2 | R0 | cell:carve\|row | 6 | 4 | 9.2 [4.6, 20.1] | 11.2 [8.9, 31.8] | 11.2 [8.9, 31.8] | -2.0 [-27.3, +10.1], p = 0.744 | -2.0 [-27.3, +10.1], p = 0.744 |
| v2 | R0 | cell:carve\|shipped rule | 79 | 29 | 36.3 [25.1, 45.5] | 36.6 [25.4, 45.5] | 36.6 [25.4, 45.5] | -0.2 [-2.8, +0.9], p = 0.736 | -0.2 [-2.8, +0.9], p = 0.736 |
| v2 | R0 | cell:plane\|row | 4 | 4 | 31.9 [7.9, 43.6] | 33.1 [15.1, 45.2] | 33.1 [15.1, 45.2] | -1.2 [-7.2, -1.0], p = 0.000 | -1.2 [-7.2, -1.0], p = 0.000 |
| v2 | R0 | cell:plane\|shipped rule | 36 | 13 | 37.6 [16.9, 58.5] | 34.8 [24.3, 53.6] | 34.8 [24.3, 53.6] | +2.9 [-13.8, +14.1], p = 0.493 | +2.9 [-13.8, +14.1], p = 0.493 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 22 | 16 | 27.3 [14.3, 54.8] | 31.9 [19.7, 54.8] | 31.9 [19.7, 54.8] | -4.6 [-16.8, +0.7], p = 0.308 | -4.6 [-16.8, +0.7], p = 0.308 |
| v2 | R0 | stratum:test_heldout_102 | 103 | 40 | 36.6 [27.7, 42.5] | 35.7 [25.7, 41.5] | 35.7 [25.7, 41.5] | +0.8 [-2.4, +5.6], p = 0.406 | +0.8 [-2.4, +5.6], p = 0.406 |
| v2 | R0 | cpg:agree | 119 | 42 | 36.3 [25.1, 43.6] | 35.3 [27.2, 41.4] | 35.3 [27.2, 41.4] | +1.0 [-3.9, +5.3], p = 0.455 | +1.0 [-3.9, +5.3], p = 0.455 |
| v2 | T2C1 | all | 125 | 42 | 28.6 [23.6, 39.2] | 35.2 [26.4, 40.0] | 28.9 [25.3, 41.5] | -6.6 [-10.0, +0.9], p = 0.094 | -0.3 [-5.8, +5.0], p = 0.778 |
| v2 | T2C1 | cell:carve\|row | 6 | 4 | 9.9 [5.4, 13.0] | 11.2 [8.9, 31.8] | 22.6 [15.0, 43.3] | -1.3 [-18.8, +3.1], p = 0.277 | -12.7 [-30.3, -9.1], p = 0.000 |
| v2 | T2C1 | cell:carve\|shipped rule | 79 | 29 | 30.9 [24.1, 41.5] | 36.6 [25.4, 45.5] | 28.6 [22.4, 41.5] | -5.6 [-13.1, +0.9], p = 0.102 | +2.3 [-0.0, +4.5], p = 0.432 |
| v2 | T2C1 | cell:plane\|row | 4 | 4 | 28.0 [3.6, 41.3] | 33.1 [15.1, 45.2] | 29.3 [11.1, 42.9] | -5.1 [-11.5, -3.8], p = 0.000 | -1.3 [-7.5, -1.0], p = 0.000 |
| v2 | T2C1 | cell:plane\|shipped rule | 36 | 13 | 37.2 [18.8, 68.7] | 34.8 [24.3, 53.6] | 34.0 [26.5, 68.9] | +2.5 [-12.0, +26.2], p = 0.703 | +3.2 [-20.7, +24.4], p = 0.944 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 21.8 [9.9, 52.7] | 31.9 [19.7, 54.8] | 31.1 [19.0, 52.7] | -10.1 [-21.0, -1.4], p = 0.001 | -9.3 [-20.9, +0.0], p = 0.163 |
| v2 | T2C1 | stratum:test_heldout_102 | 103 | 40 | 30.9 [24.5, 40.4] | 35.7 [25.7, 41.5] | 28.2 [24.8, 43.0] | -4.8 [-10.4, +2.6], p = 0.267 | +2.7 [-7.0, +8.8], p = 0.831 |
| v2 | T2C1 | cpg:agree | 119 | 42 | 28.6 [23.6, 41.5] | 35.3 [27.2, 41.4] | 30.5 [25.7, 42.8] | -6.8 [-10.3, +3.3], p = 0.237 | -1.9 [-6.1, +6.8], p = 0.712 |
| loo | R0 | all | 125 | 42 | 36.6 [28.5, 43.3] | 35.2 [26.4, 40.0] | 35.2 [26.4, 40.0] | +1.4 [-1.8, +6.3], p = 0.225 | +1.4 [-1.8, +6.3], p = 0.225 |
| loo | R0 | cell:carve\|row | 22 | 14 | 20.4 [10.5, 47.0] | 26.1 [11.2, 39.8] | 26.1 [11.2, 39.8] | -5.7 [-20.8, +17.1], p = 0.641 | -5.7 [-20.8, +17.1], p = 0.641 |
| loo | R0 | cell:carve\|shipped rule | 63 | 29 | 36.6 [26.7, 47.6] | 36.6 [23.2, 47.6] | 36.6 [23.2, 47.6] | +0.0 [-0.0, +3.9], p = 0.737 | +0.0 [-0.0, +3.9], p = 0.737 |
| loo | R0 | cell:plane\|row | 13 | 10 | 47.6 [34.5, 109.1] | 35.2 [15.1, 45.2] | 35.2 [15.1, 45.2] | +12.4 [+3.5, +73.9], p = 0.002 | +12.4 [+3.5, +73.9], p = 0.002 |
| loo | R0 | cell:plane\|shipped rule | 27 | 12 | 32.6 [14.1, 65.4] | 34.2 [24.1, 53.6] | 34.2 [24.1, 53.6] | -1.6 [-20.5, +22.2], p = 0.765 | -1.6 [-20.5, +22.2], p = 0.765 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 22 | 16 | 26.2 [13.5, 54.8] | 31.9 [19.7, 54.8] | 31.9 [19.7, 54.8] | -5.7 [-17.8, +3.6], p = 0.729 | -5.7 [-17.8, +3.6], p = 0.729 |
| loo | R0 | stratum:test_heldout_102 | 103 | 40 | 37.7 [30.5, 44.5] | 35.7 [25.7, 41.5] | 35.7 [25.7, 41.5] | +2.0 [-1.0, +7.5], p = 0.121 | +2.0 [-1.0, +7.5], p = 0.121 |
| loo | R0 | cpg:agree | 119 | 42 | 37.7 [28.2, 46.5] | 35.3 [27.2, 41.4] | 35.3 [27.2, 41.4] | +2.4 [-1.3, +7.1], p = 0.114 | +2.4 [-1.3, +7.1], p = 0.114 |
| loo | T2C1 | all | 125 | 42 | 30.9 [24.5, 40.3] | 35.2 [26.4, 40.0] | 28.9 [25.3, 41.5] | -4.3 [-8.8, +2.2], p = 0.269 | +2.0 [-4.5, +7.6], p = 0.747 |
| loo | T2C1 | cell:carve\|row | 22 | 14 | 16.7 [9.4, 43.3] | 26.1 [11.2, 39.8] | 22.6 [10.7, 43.3] | -9.4 [-19.4, +12.6], p = 0.425 | -5.8 [-20.5, +17.2], p = 0.619 |
| loo | T2C1 | cell:carve\|shipped rule | 63 | 29 | 32.1 [24.7, 43.8] | 36.6 [23.2, 47.6] | 30.9 [24.2, 43.8] | -4.4 [-12.8, +3.7], p = 0.344 | +1.2 [-0.0, +7.7], p = 0.505 |
| loo | T2C1 | cell:plane\|row | 13 | 10 | 38.6 [22.5, 45.4] | 35.2 [15.1, 45.2] | 42.9 [11.6, 84.7] | +3.4 [-6.6, +23.5], p = 0.408 | -4.3 [-46.1, +21.7], p = 0.786 |
| loo | T2C1 | cell:plane\|shipped rule | 27 | 12 | 24.4 [12.3, 59.1] | 34.2 [24.1, 53.6] | 30.5 [25.3, 56.0] | -9.8 [-17.9, +12.0], p = 0.593 | -6.1 [-22.9, +22.3], p = 0.672 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 24.5 [12.9, 52.7] | 31.9 [19.7, 54.8] | 31.1 [19.0, 52.7] | -7.4 [-18.6, +1.0], p = 0.165 | -6.7 [-17.9, +3.8], p = 0.509 |
| loo | T2C1 | stratum:test_heldout_102 | 103 | 40 | 32.1 [24.7, 40.5] | 35.7 [25.7, 41.5] | 28.2 [24.8, 43.0] | -3.6 [-9.7, +3.9], p = 0.499 | +3.9 [-5.8, +10.7], p = 0.531 |
| loo | T2C1 | cpg:agree | 119 | 42 | 30.9 [24.5, 41.5] | 35.3 [27.2, 41.4] | 30.5 [25.7, 42.8] | -4.4 [-9.3, +3.5], p = 0.373 | +0.5 [-5.3, +8.9], p = 0.869 |

**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):

| line | volume | subset | found items | plates | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 149 | 27 | 23.2 [20.9, 33.8] | 23.8 [20.7, 32.9] | 23.8 [20.7, 32.9] | -0.6 [-5.9, +4.7], p = 0.971 | -0.6 [-5.9, +4.7], p = 0.971 |
| v2 | R0 | cell:carve\|row | 14 | 3 | 26.8 [7.4, 31.3] | 27.7 [6.4, 43.7] | 27.7 [6.4, 43.7] | -0.9 [-17.0, +3.7], p = 0.973 | -0.9 [-17.0, +3.7], p = 0.973 |
| v2 | R0 | cell:carve\|shipped rule | 89 | 19 | 22.9 [20.7, 34.9] | 22.9 [20.7, 34.9] | 22.9 [20.7, 34.9] | +0.0 [-0.0, +0.0], p = 0.814 | +0.0 [-0.0, +0.0], p = 0.814 |
| v2 | R0 | cell:plane\|row | 6 | 3 | 8.3 [7.0, 11.7] | 7.4 [4.6, 12.1] | 7.4 [4.6, 12.1] | +0.9 [-0.4, +3.7], p = 0.967 | +0.9 [-0.4, +3.7], p = 0.967 |
| v2 | R0 | cell:plane\|shipped rule | 40 | 8 | 24.0 [6.3, 44.2] | 25.2 [8.3, 32.9] | 25.2 [8.3, 32.9] | -1.2 [-13.3, +14.0], p = 0.767 | -1.2 [-13.3, +14.0], p = 0.767 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 10 | 21.9 [8.3, 31.3] | 22.6 [7.4, 28.9] | 22.6 [7.4, 28.9] | -0.7 [-12.3, +9.4], p = 0.977 | -0.7 [-12.3, +9.4], p = 0.977 |
| v2 | R0 | stratum:test_heldout_102 | 113 | 27 | 22.9 [20.7, 33.8] | 23.8 [20.7, 32.9] | 23.8 [20.7, 32.9] | -0.8 [-5.9, +2.0], p = 0.675 | -0.8 [-5.9, +2.0], p = 0.675 |
| v2 | T2C1 | all | 149 | 27 | 25.2 [15.6, 36.4] | 23.8 [20.7, 32.9] | 25.7 [18.4, 28.1] | +1.4 [-8.7, +7.4], p = 0.777 | -0.5 [-8.1, +8.3], p = 0.839 |
| v2 | T2C1 | cell:carve\|row | 14 | 3 | 6.8 [3.1, 38.0] | 27.7 [6.4, 43.7] | 4.0 [2.1, 52.1] | -20.8 [-20.8, -3.3], p = 0.000 | +2.8 [-14.1, +2.8], p = 0.514 |
| v2 | T2C1 | cell:carve\|shipped rule | 89 | 19 | 25.2 [14.5, 36.4] | 22.9 [20.7, 34.9] | 25.2 [14.5, 36.4] | +2.2 [-9.6, +8.3], p = 0.681 | -0.0 [-0.0, +0.0], p = 0.960 |
| v2 | T2C1 | cell:plane\|row | 6 | 3 | 12.9 [1.0, 18.0] | 7.4 [4.6, 12.1] | 9.0 [0.6, 18.4] | +5.5 [-6.4, +8.2], p = 0.514 | +3.9 [-0.4, +3.9], p = 0.519 |
| v2 | T2C1 | cell:plane\|shipped rule | 40 | 8 | 23.4 [11.6, 40.7] | 25.2 [8.3, 32.9] | 26.8 [9.5, 30.4] | -1.8 [-15.1, +17.4], p = 0.885 | -3.4 [-15.5, +12.1], p = 0.952 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 10 | 19.1 [6.8, 27.9] | 22.6 [7.4, 28.9] | 20.0 [4.0, 27.9] | -3.5 [-14.0, +10.6], p = 0.803 | -0.9 [-8.8, +6.8], p = 0.829 |
| v2 | T2C1 | stratum:test_heldout_102 | 113 | 27 | 25.2 [17.3, 36.4] | 23.8 [20.7, 32.9] | 25.7 [18.4, 28.1] | +1.4 [-8.2, +6.9], p = 0.846 | -0.5 [-5.0, +8.3], p = 0.574 |
| loo | R0 | all | 149 | 27 | 22.3 [11.7, 28.4] | 23.8 [20.7, 32.9] | 23.8 [20.7, 32.9] | -1.5 [-11.2, +0.1], p = 0.177 | -1.5 [-11.2, +0.1], p = 0.177 |
| loo | R0 | cell:carve\|row | 30 | 12 | 19.9 [8.4, 37.4] | 25.0 [16.0, 39.3] | 25.0 [16.0, 39.3] | -5.1 [-15.2, +5.1], p = 0.226 | -5.1 [-15.2, +5.1], p = 0.226 |
| loo | R0 | cell:carve\|shipped rule | 73 | 19 | 22.9 [20.7, 34.9] | 22.9 [20.7, 34.9] | 22.9 [20.7, 34.9] | +0.0 [-0.0, +0.0], p = 0.905 | +0.0 [-0.0, +0.0], p = 0.905 |
| loo | R0 | cell:plane\|row | 16 | 6 | 15.9 [10.5, 29.0] | 17.9 [6.0, 29.8] | 17.9 [6.0, 29.8] | -2.0 [-12.7, +5.9], p = 0.980 | -2.0 [-12.7, +5.9], p = 0.980 |
| loo | R0 | cell:plane\|shipped rule | 30 | 7 | 23.7 [8.8, 44.2] | 26.6 [12.1, 32.9] | 26.6 [12.1, 32.9] | -2.9 [-14.9, +11.8], p = 0.852 | -2.9 [-14.9, +11.8], p = 0.852 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 36 | 10 | 22.7 [8.5, 29.1] | 22.6 [7.4, 28.9] | 22.6 [7.4, 28.9] | +0.1 [-12.3, +11.0], p = 0.809 | +0.1 [-12.3, +11.0], p = 0.809 |
| loo | R0 | stratum:test_heldout_102 | 113 | 27 | 22.0 [16.7, 28.4] | 23.8 [20.7, 32.9] | 23.8 [20.7, 32.9] | -1.7 [-7.4, +0.0], p = 0.073 | -1.7 [-7.4, +0.0], p = 0.073 |
| loo | T2C1 | all | 149 | 27 | 24.2 [16.3, 32.2] | 23.8 [20.7, 32.9] | 25.7 [18.4, 28.1] | +0.4 [-8.7, +5.6], p = 0.867 | -1.5 [-7.4, +4.9], p = 0.861 |
| loo | T2C1 | cell:carve\|row | 30 | 12 | 24.7 [12.9, 34.5] | 25.0 [16.0, 39.3] | 24.5 [12.3, 44.2] | -0.3 [-10.3, +6.9], p = 0.971 | +0.2 [-9.7, +7.3], p = 0.892 |
| loo | T2C1 | cell:carve\|shipped rule | 73 | 19 | 25.2 [14.5, 36.4] | 22.9 [20.7, 34.9] | 25.2 [14.5, 36.4] | +2.2 [-9.6, +8.3], p = 0.681 | -0.0 [-0.0, +0.0], p = 0.961 |
| loo | T2C1 | cell:plane\|row | 16 | 6 | 17.7 [8.7, 27.8] | 17.9 [6.0, 29.8] | 22.3 [4.8, 28.9] | -0.2 [-4.3, +7.0], p = 0.867 | -4.6 [-6.0, +4.2], p = 0.454 |
| loo | T2C1 | cell:plane\|shipped rule | 30 | 7 | 28.7 [14.6, 40.7] | 26.6 [12.1, 32.9] | 27.5 [18.4, 30.4] | +2.1 [-15.4, +16.7], p = 0.764 | +1.2 [-15.7, +12.6], p = 0.740 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 10 | 19.1 [5.1, 27.9] | 22.6 [7.4, 28.9] | 20.0 [4.0, 27.9] | -3.5 [-14.8, +10.7], p = 0.804 | -0.9 [-8.8, +7.4], p = 0.829 |
| loo | T2C1 | stratum:test_heldout_102 | 113 | 27 | 24.7 [16.3, 32.2] | 23.8 [20.7, 32.9] | 25.7 [18.4, 28.1] | +1.0 [-8.2, +5.6], p = 0.816 | -1.0 [-6.3, +4.9], p = 0.889 |

**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):

| line | volume | subset | n_found | n_priced | n_comparable | n_differ | n_agree |
|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 149 | 149 | 149 | 8 | 141 |
| v2 | R0 | cell:carve\|row | 14 | 14 | 14 | 0 | 14 |
| v2 | R0 | cell:carve\|shipped rule | 89 | 89 | 89 | 5 | 84 |
| v2 | R0 | cell:plane\|row | 6 | 6 | 6 | 0 | 6 |
| v2 | R0 | cell:plane\|shipped rule | 40 | 40 | 40 | 3 | 37 |
| v2 | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| v2 | R0 | stratum:test_heldout_102 | 113 | 113 | 113 | 6 | 107 |
| v2 | T2C1 | all | 149 | 149 | 149 | 8 | 141 |
| v2 | T2C1 | cell:carve\|row | 14 | 14 | 14 | 0 | 14 |
| v2 | T2C1 | cell:carve\|shipped rule | 89 | 89 | 89 | 5 | 84 |
| v2 | T2C1 | cell:plane\|row | 6 | 6 | 6 | 0 | 6 |
| v2 | T2C1 | cell:plane\|shipped rule | 40 | 40 | 40 | 3 | 37 |
| v2 | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| v2 | T2C1 | stratum:test_heldout_102 | 113 | 113 | 113 | 6 | 107 |
| loo | R0 | all | 149 | 149 | 149 | 8 | 141 |
| loo | R0 | cell:carve\|row | 30 | 30 | 30 | 1 | 29 |
| loo | R0 | cell:carve\|shipped rule | 73 | 73 | 73 | 4 | 69 |
| loo | R0 | cell:plane\|row | 16 | 16 | 16 | 2 | 14 |
| loo | R0 | cell:plane\|shipped rule | 30 | 30 | 30 | 1 | 29 |
| loo | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| loo | R0 | stratum:test_heldout_102 | 113 | 113 | 113 | 6 | 107 |
| loo | T2C1 | all | 149 | 149 | 149 | 8 | 141 |
| loo | T2C1 | cell:carve\|row | 30 | 30 | 30 | 1 | 29 |
| loo | T2C1 | cell:carve\|shipped rule | 73 | 73 | 73 | 4 | 69 |
| loo | T2C1 | cell:plane\|row | 16 | 16 | 16 | 2 | 14 |
| loo | T2C1 | cell:plane\|shipped rule | 30 | 30 | 30 | 1 | 29 |
| loo | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| loo | T2C1 | stratum:test_heldout_102 | 113 | 113 | 113 | 6 | 107 |

**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):

| line | volume | stratum | row of the true category | row of another category | shipped rule | not priced |
|---|---|---|---|---|---|---|
| loo | R0 | all | 36 | 10 | 103 | 0 |
| loo | R0 | test_heldout_102 | 24 | 3 | 86 | 0 |
| loo | R0 | test_in_v2_33 | 12 | 7 | 17 | 0 |
| loo | T2C1 | all | 36 | 10 | 103 | 0 |
| loo | T2C1 | test_heldout_102 | 24 | 3 | 86 | 0 |
| loo | T2C1 | test_in_v2_33 | 12 | 7 | 17 | 0 |
| v2 | R0 | all | 15 | 5 | 129 | 0 |
| v2 | R0 | test_heldout_102 | 3 | 1 | 109 | 0 |
| v2 | R0 | test_in_v2_33 | 12 | 4 | 20 | 0 |
| v2 | T2C1 | all | 15 | 5 | 129 | 0 |
| v2 | T2C1 | test_heldout_102 | 3 | 1 | 109 | 0 |
| v2 | T2C1 | test_in_v2_33 | 12 | 4 | 20 | 0 |

<!-- end: ro_fit_main -->

### 2.3 first sealed set, second sensor model, plates outside the held-out families (step 1)

<!-- block: ro_fit_v3b_nom -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):

| line | volume | n_found | n_invalid_name | n_invalid_volume | n_row | n_shipped_rule | n_priced_no_kcal |
|---|---|---|---|---|---|---|---|
| v2 | R0 | 146 | 0 | 0 | 17 | 129 | 0 |
| v2 | T2C1 | 146 | 0 | 0 | 17 | 129 | 0 |
| loo | R0 | 146 | 0 | 0 | 41 | 105 | 0 |
| loo | T2C1 | 146 | 0 | 0 | 41 | 105 | 0 |

**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):

| line | volume | subset | n_found | n_readout_population |
|---|---|---|---|---|
| v2 | R0 | all | 146 | 122 |
| v2 | R0 | cell:carve\|row | 8 | 4 |
| v2 | R0 | cell:carve\|shipped rule | 80 | 69 |
| v2 | R0 | cell:plane\|row | 9 | 6 |
| v2 | R0 | cell:plane\|shipped rule | 49 | 43 |
| v2 | R0 | cell:not priced | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 22 |
| v2 | R0 | stratum:test_heldout_102 | 110 | 100 |
| v2 | T2C1 | all | 146 | 122 |
| v2 | T2C1 | cell:carve\|row | 8 | 4 |
| v2 | T2C1 | cell:carve\|shipped rule | 80 | 69 |
| v2 | T2C1 | cell:plane\|row | 9 | 6 |
| v2 | T2C1 | cell:plane\|shipped rule | 49 | 43 |
| v2 | T2C1 | cell:not priced | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 22 |
| v2 | T2C1 | stratum:test_heldout_102 | 110 | 100 |
| loo | R0 | all | 146 | 122 |
| loo | R0 | cell:carve\|row | 21 | 17 |
| loo | R0 | cell:carve\|shipped rule | 67 | 56 |
| loo | R0 | cell:plane\|row | 20 | 17 |
| loo | R0 | cell:plane\|shipped rule | 38 | 32 |
| loo | R0 | cell:not priced | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 36 | 22 |
| loo | R0 | stratum:test_heldout_102 | 110 | 100 |
| loo | T2C1 | all | 146 | 122 |
| loo | T2C1 | cell:carve\|row | 21 | 17 |
| loo | T2C1 | cell:carve\|shipped rule | 67 | 56 |
| loo | T2C1 | cell:plane\|row | 20 | 17 |
| loo | T2C1 | cell:plane\|shipped rule | 38 | 32 |
| loo | T2C1 | cell:not priced | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 22 |
| loo | T2C1 | stratum:test_heldout_102 | 110 | 100 |

**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 122 | 42 | 29.7 [23.5, 33.5] | 26.5 [19.8, 31.3] | - | +3.3 [-1.1, +7.1], p = 0.166 | - |
| v2 | R0 | cell:carve\|row | 4 | 3 | 26.4 [15.7, 32.4] | 10.5 [2.2, 19.3] | - | +15.9 [-3.5, +27.2], p = 0.075 | - |
| v2 | R0 | cell:carve\|shipped rule | 69 | 26 | 31.4 [24.2, 41.1] | 31.4 [24.2, 41.1] | - | +0.0 [-0.0, +0.0], p = 0.875 | - |
| v2 | R0 | cell:plane\|row | 6 | 5 | 6.5 [0.1, 17.4] | 4.5 [1.9, 18.5] | - | +2.0 [-4.1, +5.3], p = 0.218 | - |
| v2 | R0 | cell:plane\|shipped rule | 43 | 16 | 29.2 [17.3, 33.8] | 21.4 [19.3, 28.3] | - | +7.9 [-5.8, +13.9], p = 0.216 | - |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | R0 | stratum:test_in_v2_33 | 22 | 16 | 23.9 [6.8, 31.4] | 26.3 [18.5, 31.3] | - | -2.4 [-14.1, +6.7], p = 0.762 | - |
| v2 | R0 | stratum:test_heldout_102 | 100 | 40 | 30.7 [23.9, 34.9] | 26.5 [19.4, 32.2] | - | +4.2 [-0.3, +9.1], p = 0.093 | - |
| v2 | R0 | cpg:agree | 117 | 42 | 29.4 [23.5, 33.5] | 26.4 [19.6, 31.3] | - | +3.1 [-1.2, +7.4], p = 0.163 | - |
| v2 | T2C1 | all | 122 | 42 | 26.1 [21.4, 30.2] | 26.5 [19.8, 31.3] | - | -0.4 [-5.2, +4.2], p = 0.722 | - |
| v2 | T2C1 | cell:carve\|row | 4 | 3 | 16.5 [13.6, 26.2] | 10.5 [2.2, 19.3] | - | +6.0 [-2.8, +24.0], p = 0.364 | - |
| v2 | T2C1 | cell:carve\|shipped rule | 69 | 26 | 28.9 [21.6, 38.0] | 31.4 [24.2, 41.1] | - | -2.5 [-8.0, +1.1], p = 0.096 | - |
| v2 | T2C1 | cell:plane\|row | 6 | 5 | 8.7 [4.4, 26.2] | 4.5 [1.9, 18.5] | - | +4.2 [-9.8, +14.1], p = 0.691 | - |
| v2 | T2C1 | cell:plane\|shipped rule | 43 | 16 | 26.5 [17.9, 30.4] | 21.4 [19.3, 28.3] | - | +5.1 [-5.7, +10.6], p = 0.452 | - |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 23.1 [13.3, 32.7] | 26.3 [18.5, 31.3] | - | -3.2 [-14.0, +4.8], p = 0.418 | - |
| v2 | T2C1 | stratum:test_heldout_102 | 100 | 40 | 26.3 [21.7, 30.4] | 26.5 [19.4, 32.2] | - | -0.2 [-5.4, +5.6], p = 0.887 | - |
| v2 | T2C1 | cpg:agree | 117 | 42 | 25.1 [20.3, 30.0] | 26.4 [19.6, 31.3] | - | -1.3 [-5.8, +4.3], p = 0.634 | - |
| loo | R0 | all | 122 | 42 | 29.6 [23.8, 35.0] | 26.5 [19.8, 31.3] | - | +3.2 [-1.1, +8.1], p = 0.146 | - |
| loo | R0 | cell:carve\|row | 17 | 11 | 35.9 [21.9, 78.7] | 31.2 [16.2, 45.2] | - | +4.7 [-8.3, +38.3], p = 0.309 | - |
| loo | R0 | cell:carve\|shipped rule | 56 | 26 | 31.3 [23.7, 44.4] | 31.3 [23.7, 44.4] | - | +0.0 [-0.0, +0.0], p = 0.941 | - |
| loo | R0 | cell:plane\|row | 17 | 12 | 19.9 [10.5, 64.7] | 18.5 [7.5, 26.8] | - | +1.5 [-9.2, +44.8], p = 0.705 | - |
| loo | R0 | cell:plane\|shipped rule | 32 | 15 | 28.9 [14.9, 36.2] | 20.4 [16.1, 30.7] | - | +8.5 [-7.2, +14.1], p = 0.253 | - |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | R0 | stratum:test_in_v2_33 | 22 | 16 | 23.9 [11.0, 38.4] | 26.3 [18.5, 31.3] | - | -2.4 [-15.2, +7.2], p = 0.775 | - |
| loo | R0 | stratum:test_heldout_102 | 100 | 40 | 30.7 [25.7, 37.2] | 26.5 [19.4, 32.2] | - | +4.2 [-0.0, +10.2], p = 0.069 | - |
| loo | R0 | cpg:agree | 117 | 42 | 30.1 [23.9, 35.9] | 26.4 [19.6, 31.3] | - | +3.7 [-0.6, +8.6], p = 0.092 | - |
| loo | T2C1 | all | 122 | 42 | 25.0 [20.6, 30.0] | 26.5 [19.8, 31.3] | - | -1.5 [-6.4, +4.0], p = 0.603 | - |
| loo | T2C1 | cell:carve\|row | 17 | 11 | 28.9 [17.2, 43.2] | 31.2 [16.2, 45.2] | - | -2.3 [-11.2, +15.5], p = 0.736 | - |
| loo | T2C1 | cell:carve\|shipped rule | 56 | 26 | 28.7 [20.3, 38.2] | 31.3 [23.7, 44.4] | - | -2.6 [-7.9, +2.1], p = 0.163 | - |
| loo | T2C1 | cell:plane\|row | 17 | 12 | 15.1 [6.6, 25.4] | 18.5 [7.5, 26.8] | - | -3.4 [-13.2, +8.4], p = 0.831 | - |
| loo | T2C1 | cell:plane\|shipped rule | 32 | 15 | 25.8 [17.9, 30.4] | 20.4 [16.1, 30.7] | - | +5.4 [-7.9, +10.8], p = 0.442 | - |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 18.9 [15.1, 35.0] | 26.3 [18.5, 31.3] | - | -7.3 [-13.0, +4.8], p = 0.243 | - |
| loo | T2C1 | stratum:test_heldout_102 | 100 | 40 | 25.7 [22.0, 30.5] | 26.5 [19.4, 32.2] | - | -0.7 [-6.2, +5.8], p = 0.849 | - |
| loo | T2C1 | cpg:agree | 117 | 42 | 24.9 [20.6, 30.2] | 26.4 [19.6, 31.3] | - | -1.4 [-6.5, +4.5], p = 0.628 | - |

**Calories per item, median absolute error in percent** (`readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 122 | 42 | 33.0 [24.2, 37.7] | 33.6 [26.7, 38.7] | 33.6 [26.7, 38.7] | -0.6 [-5.7, +2.4], p = 0.551 | -0.6 [-5.7, +2.4], p = 0.551 |
| v2 | R0 | cell:carve\|row | 4 | 3 | 14.0 [13.2, 14.7] | 26.0 [17.0, 31.5] | 26.0 [17.0, 31.5] | -12.0 [-18.2, -3.8], p = 0.000 | -12.0 [-18.2, -3.8], p = 0.000 |
| v2 | R0 | cell:carve\|shipped rule | 69 | 26 | 36.6 [30.5, 45.2] | 36.7 [30.3, 45.2] | 36.7 [30.3, 45.2] | -0.1 [-2.8, +2.5], p = 0.794 | -0.1 [-2.8, +2.5], p = 0.794 |
| v2 | R0 | cell:plane\|row | 6 | 5 | 13.8 [4.1, 42.7] | 18.8 [3.2, 45.4] | 18.8 [3.2, 45.4] | -5.0 [-8.6, +3.0], p = 0.109 | -5.0 [-8.6, +3.0], p = 0.109 |
| v2 | R0 | cell:plane\|shipped rule | 43 | 16 | 29.8 [22.2, 45.6] | 32.5 [13.3, 42.4] | 32.5 [13.3, 42.4] | -2.7 [-12.0, +14.3], p = 0.856 | -2.7 [-12.0, +14.3], p = 0.856 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 22 | 16 | 23.4 [14.6, 49.3] | 32.5 [20.4, 50.5] | 32.5 [20.4, 50.5] | -9.1 [-16.2, -0.0], p = 0.026 | -9.1 [-16.2, -0.0], p = 0.026 |
| v2 | R0 | stratum:test_heldout_102 | 100 | 40 | 33.7 [28.4, 39.7] | 33.9 [25.2, 39.7] | 33.9 [25.2, 39.7] | -0.1 [-4.4, +5.5], p = 0.971 | -0.1 [-4.4, +5.5], p = 0.971 |
| v2 | R0 | cpg:agree | 117 | 42 | 33.1 [24.2, 39.7] | 33.9 [28.0, 39.9] | 33.9 [28.0, 39.9] | -0.8 [-6.2, +1.9], p = 0.358 | -0.8 [-6.2, +1.9], p = 0.358 |
| v2 | T2C1 | all | 122 | 42 | 27.4 [22.4, 38.1] | 33.6 [26.7, 38.7] | 34.3 [24.5, 40.8] | -6.2 [-9.1, +2.3], p = 0.190 | -6.9 [-10.1, +0.5], p = 0.100 |
| v2 | T2C1 | cell:carve\|row | 4 | 3 | 12.3 [1.6, 15.5] | 26.0 [17.0, 31.5] | 25.8 [18.0, 35.8] | -13.7 [-23.6, -3.3], p = 0.000 | -13.5 [-34.3, -2.9], p = 0.000 |
| v2 | T2C1 | cell:carve\|shipped rule | 69 | 26 | 33.9 [24.3, 43.3] | 36.7 [30.3, 45.2] | 33.9 [24.2, 43.3] | -2.8 [-9.7, +3.2], p = 0.461 | +0.0 [-1.8, +7.1], p = 0.786 |
| v2 | T2C1 | cell:plane\|row | 6 | 5 | 13.3 [11.1, 38.8] | 18.8 [3.2, 45.4] | 19.8 [1.2, 41.8] | -5.5 [-9.4, +7.9], p = 0.386 | -6.5 [-9.2, +9.9], p = 0.109 |
| v2 | T2C1 | cell:plane\|shipped rule | 43 | 16 | 28.8 [21.8, 46.2] | 32.5 [13.3, 42.4] | 39.6 [24.1, 54.2] | -3.7 [-10.9, +12.5], p = 0.905 | -10.8 [-21.4, +4.7], p = 0.185 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 21.8 [13.0, 38.8] | 32.5 [20.4, 50.5] | 32.9 [18.9, 42.7] | -10.7 [-16.8, -5.1], p = 0.003 | -11.1 [-19.0, -0.7], p = 0.023 |
| v2 | T2C1 | stratum:test_heldout_102 | 100 | 40 | 29.5 [24.2, 40.5] | 33.9 [25.2, 39.7] | 35.1 [24.5, 42.1] | -4.4 [-9.2, +4.1], p = 0.587 | -5.7 [-9.6, +3.8], p = 0.465 |
| v2 | T2C1 | cpg:agree | 117 | 42 | 27.6 [22.9, 40.4] | 33.9 [28.0, 39.9] | 35.8 [25.2, 42.7] | -6.3 [-9.4, +2.7], p = 0.214 | -8.3 [-11.4, +0.0], p = 0.062 |
| loo | R0 | all | 122 | 42 | 33.7 [26.9, 40.1] | 33.6 [26.7, 38.7] | 33.6 [26.7, 38.7] | +0.1 [-4.4, +5.9], p = 0.815 | +0.1 [-4.4, +5.9], p = 0.815 |
| loo | R0 | cell:carve\|row | 17 | 11 | 33.2 [17.8, 76.1] | 31.4 [18.7, 45.2] | 31.4 [18.7, 45.2] | +1.7 [-11.8, +38.3], p = 0.953 | +1.7 [-11.8, +38.3], p = 0.953 |
| loo | R0 | cell:carve\|shipped rule | 56 | 26 | 36.2 [30.0, 45.7] | 36.2 [30.0, 45.7] | 36.2 [30.0, 45.7] | -0.0 [-3.2, +3.0], p = 0.900 | -0.0 [-3.2, +3.0], p = 0.900 |
| loo | R0 | cell:plane\|row | 17 | 12 | 35.8 [14.2, 64.7] | 19.7 [11.2, 38.3] | 19.7 [11.2, 38.3] | +16.1 [-5.2, +41.4], p = 0.174 | +16.1 [-5.2, +41.4], p = 0.174 |
| loo | R0 | cell:plane\|shipped rule | 32 | 15 | 28.4 [21.2, 51.5] | 34.3 [13.3, 56.4] | 34.3 [13.3, 56.4] | -5.8 [-19.0, +13.1], p = 0.551 | -5.8 [-19.0, +13.1], p = 0.551 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 22 | 16 | 24.9 [16.5, 49.3] | 32.5 [20.4, 50.5] | 32.5 [20.4, 50.5] | -7.6 [-12.1, +1.3], p = 0.167 | -7.6 [-12.1, +1.3], p = 0.167 |
| loo | R0 | stratum:test_heldout_102 | 100 | 40 | 34.5 [29.8, 44.0] | 33.9 [25.2, 39.7] | 33.9 [25.2, 39.7] | +0.7 [-3.6, +8.9], p = 0.588 | +0.7 [-3.6, +8.9], p = 0.588 |
| loo | R0 | cpg:agree | 117 | 42 | 33.9 [26.9, 44.8] | 33.9 [28.0, 39.9] | 33.9 [28.0, 39.9] | +0.0 [-4.8, +6.3], p = 0.962 | +0.0 [-4.8, +6.3], p = 0.962 |
| loo | T2C1 | all | 122 | 42 | 29.5 [23.1, 39.6] | 33.6 [26.7, 38.7] | 34.3 [24.5, 40.8] | -4.1 [-8.9, +3.0], p = 0.268 | -4.8 [-9.9, +2.3], p = 0.215 |
| loo | T2C1 | cell:carve\|row | 17 | 11 | 23.4 [9.6, 43.2] | 31.4 [18.7, 45.2] | 26.8 [17.6, 87.0] | -8.0 [-15.6, +11.8], p = 0.404 | -3.4 [-45.7, +16.4], p = 0.789 |
| loo | T2C1 | cell:carve\|shipped rule | 56 | 26 | 34.3 [24.3, 43.3] | 36.2 [30.0, 45.7] | 34.3 [24.2, 43.3] | -1.9 [-8.9, +3.5], p = 0.637 | +0.0 [-2.0, +6.9], p = 0.801 |
| loo | T2C1 | cell:plane\|row | 17 | 12 | 21.4 [11.5, 43.1] | 19.7 [11.2, 38.3] | 24.1 [12.5, 69.5] | +1.7 [-14.0, +20.5], p = 0.737 | -2.7 [-32.9, +17.7], p = 0.817 |
| loo | T2C1 | cell:plane\|shipped rule | 32 | 15 | 28.2 [21.7, 52.0] | 34.3 [13.3, 56.4] | 39.7 [22.5, 54.1] | -6.1 [-14.9, +10.6], p = 0.432 | -11.5 [-22.3, +6.4], p = 0.219 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 22 | 16 | 22.5 [14.8, 42.7] | 32.5 [20.4, 50.5] | 32.9 [18.9, 42.7] | -10.0 [-16.8, -1.9], p = 0.023 | -10.4 [-17.8, +3.1], p = 0.354 |
| loo | T2C1 | stratum:test_heldout_102 | 100 | 40 | 31.7 [23.8, 41.1] | 33.9 [25.2, 39.7] | 35.1 [24.5, 42.1] | -2.2 [-9.0, +5.2], p = 0.711 | -3.5 [-9.6, +5.1], p = 0.597 |
| loo | T2C1 | cpg:agree | 117 | 42 | 30.1 [23.2, 40.7] | 33.9 [28.0, 39.9] | 35.8 [25.2, 42.7] | -3.8 [-9.1, +2.9], p = 0.265 | -5.7 [-11.2, +1.0], p = 0.112 |

**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):

| line | volume | subset | found items | plates | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 146 | 27 | 20.4 [12.4, 23.9] | 21.8 [12.0, 32.2] | 21.8 [12.0, 32.2] | -1.4 [-9.6, +6.4], p = 0.487 | -1.4 [-9.6, +6.4], p = 0.487 |
| v2 | R0 | cell:carve\|row | 8 | 2 | 21.2 [20.4, 22.0] | 31.0 [23.0, 39.0] | 31.0 [23.0, 39.0] | -9.8 [-18.6, -1.0], p = 0.000 | -9.8 [-18.6, -1.0], p = 0.000 |
| v2 | R0 | cell:carve\|shipped rule | 80 | 17 | 23.0 [17.0, 35.6] | 23.0 [17.0, 35.6] | 23.0 [17.0, 35.6] | +0.0 [-0.0, +0.0], p = 0.750 | +0.0 [-0.0, +0.0], p = 0.750 |
| v2 | R0 | cell:plane\|row | 9 | 4 | 12.8 [2.0, 19.8] | 9.9 [2.5, 22.5] | 9.9 [2.5, 22.5] | +2.8 [-2.7, +4.8], p = 0.394 | +2.8 [-2.7, +4.8], p = 0.394 |
| v2 | R0 | cell:plane\|shipped rule | 49 | 10 | 14.1 [6.6, 31.6] | 12.1 [6.3, 33.2] | 12.1 [6.3, 33.2] | +2.0 [-15.0, +12.0], p = 0.970 | +2.0 [-15.0, +12.0], p = 0.970 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 10 | 20.8 [15.7, 27.3] | 22.7 [13.6, 32.2] | 22.7 [13.6, 32.2] | -1.9 [-10.3, +4.8], p = 0.270 | -1.9 [-10.3, +4.8], p = 0.270 |
| v2 | R0 | stratum:test_heldout_102 | 110 | 27 | 20.4 [12.0, 24.0] | 21.8 [12.0, 32.2] | 21.8 [12.0, 32.2] | -1.4 [-8.2, +6.8], p = 0.908 | -1.4 [-8.2, +6.8], p = 0.908 |
| v2 | T2C1 | all | 146 | 27 | 19.3 [14.2, 24.7] | 21.8 [12.0, 32.2] | 20.5 [14.0, 36.6] | -2.5 [-8.3, +4.6], p = 0.417 | -1.2 [-11.9, +4.0], p = 0.705 |
| v2 | T2C1 | cell:carve\|row | 8 | 2 | 25.8 [20.3, 31.4] | 31.0 [23.0, 39.0] | 34.3 [21.2, 47.4] | -5.2 [-7.6, -2.7], p = 0.000 | -8.4 [-16.0, -0.9], p = 0.000 |
| v2 | T2C1 | cell:carve\|shipped rule | 80 | 17 | 21.1 [14.2, 41.4] | 23.0 [17.0, 35.6] | 21.1 [14.2, 41.4] | -1.9 [-11.7, +12.6], p = 0.645 | +0.0 [-0.0, +0.0], p = 0.854 |
| v2 | T2C1 | cell:plane\|row | 9 | 4 | 19.0 [3.9, 26.0] | 9.9 [2.5, 22.5] | 16.0 [4.5, 28.9] | +9.1 [+1.4, +9.8], p = 0.000 | +3.0 [-2.8, +5.0], p = 0.394 |
| v2 | T2C1 | cell:plane\|shipped rule | 49 | 10 | 16.3 [7.7, 32.8] | 12.1 [6.3, 33.2] | 16.0 [6.4, 40.4] | +4.2 [-12.0, +10.6], p = 0.784 | +0.2 [-20.2, +11.4], p = 0.889 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 10 | 20.7 [14.6, 24.7] | 22.7 [13.6, 32.2] | 19.7 [13.9, 30.8] | -2.1 [-9.7, +6.7], p = 0.470 | +1.0 [-7.2, +5.0], p = 0.563 |
| v2 | T2C1 | stratum:test_heldout_102 | 110 | 27 | 20.5 [14.2, 31.4] | 21.8 [12.0, 32.2] | 20.5 [14.0, 36.6] | -1.2 [-7.5, +7.0], p = 0.575 | +0.0 [-7.8, +4.5], p = 0.818 |
| loo | R0 | all | 146 | 27 | 17.0 [12.4, 21.8] | 21.8 [12.0, 32.2] | 21.8 [12.0, 32.2] | -4.8 [-10.9, +4.4], p = 0.179 | -4.8 [-10.9, +4.4], p = 0.179 |
| loo | R0 | cell:carve\|row | 21 | 9 | 19.0 [9.5, 58.9] | 24.0 [5.2, 39.0] | 24.0 [5.2, 39.0] | -5.0 [-16.8, +19.9], p = 0.342 | -5.0 [-16.8, +19.9], p = 0.342 |
| loo | R0 | cell:carve\|shipped rule | 67 | 17 | 23.0 [17.0, 35.6] | 23.0 [17.0, 35.6] | 23.0 [17.0, 35.6] | +0.0 [-0.0, +0.0], p = 0.501 | +0.0 [-0.0, +0.0], p = 0.501 |
| loo | R0 | cell:plane\|row | 20 | 8 | 11.8 [5.0, 27.2] | 10.1 [4.4, 22.5] | 10.1 [4.4, 22.5] | +1.7 [-11.4, +16.7], p = 0.790 | +1.7 [-11.4, +16.7], p = 0.790 |
| loo | R0 | cell:plane\|shipped rule | 38 | 9 | 15.1 [3.4, 43.3] | 13.6 [4.4, 52.8] | 13.6 [4.4, 52.8] | +1.5 [-17.2, +12.3], p = 1.000 | +1.5 [-17.2, +12.3], p = 1.000 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 36 | 10 | 20.2 [16.4, 27.3] | 22.7 [13.6, 32.2] | 22.7 [13.6, 32.2] | -2.6 [-10.5, +5.0], p = 0.255 | -2.6 [-10.5, +5.0], p = 0.255 |
| loo | R0 | stratum:test_heldout_102 | 110 | 27 | 19.0 [13.2, 26.9] | 21.8 [12.0, 32.2] | 21.8 [12.0, 32.2] | -2.8 [-8.0, +5.1], p = 0.550 | -2.8 [-8.0, +5.1], p = 0.550 |
| loo | T2C1 | all | 146 | 27 | 18.8 [14.0, 30.2] | 21.8 [12.0, 32.2] | 20.5 [14.0, 36.6] | -3.0 [-7.8, +5.2], p = 0.432 | -1.8 [-10.2, +3.8], p = 0.552 |
| loo | T2C1 | cell:carve\|row | 21 | 9 | 30.2 [14.7, 40.6] | 24.0 [5.2, 39.0] | 21.2 [6.3, 47.4] | +6.2 [-6.6, +9.4], p = 0.900 | +9.0 [-12.6, +9.5], p = 0.828 |
| loo | T2C1 | cell:carve\|shipped rule | 67 | 17 | 21.1 [14.2, 41.4] | 23.0 [17.0, 35.6] | 21.1 [14.2, 41.4] | -1.9 [-11.7, +12.6], p = 0.645 | +0.0 [-0.0, +0.0], p = 0.721 |
| loo | T2C1 | cell:plane\|row | 20 | 8 | 9.2 [1.4, 23.6] | 10.1 [4.4, 22.5] | 10.4 [4.5, 28.9] | -0.9 [-6.7, +7.2], p = 0.585 | -1.2 [-11.4, +3.0], p = 0.358 |
| loo | T2C1 | cell:plane\|shipped rule | 38 | 9 | 21.0 [5.8, 48.8] | 13.6 [4.4, 52.8] | 18.4 [4.5, 49.8] | +7.4 [-10.1, +11.4], p = 0.825 | +2.6 [-18.2, +13.9], p = 0.923 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 10 | 20.5 [14.2, 24.0] | 22.7 [13.6, 32.2] | 19.7 [13.9, 30.8] | -2.2 [-9.8, +7.8], p = 0.491 | +0.8 [-6.8, +5.2], p = 0.586 |
| loo | T2C1 | stratum:test_heldout_102 | 110 | 27 | 19.0 [14.0, 30.6] | 21.8 [12.0, 32.2] | 20.5 [14.0, 36.6] | -2.8 [-7.8, +6.2], p = 0.635 | -1.6 [-8.1, +5.5], p = 0.849 |

**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):

| line | volume | subset | n_found | n_priced | n_comparable | n_differ | n_agree |
|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 146 | 146 | 146 | 6 | 140 |
| v2 | R0 | cell:carve\|row | 8 | 8 | 8 | 0 | 8 |
| v2 | R0 | cell:carve\|shipped rule | 80 | 80 | 80 | 5 | 75 |
| v2 | R0 | cell:plane\|row | 9 | 9 | 9 | 0 | 9 |
| v2 | R0 | cell:plane\|shipped rule | 49 | 49 | 49 | 1 | 48 |
| v2 | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| v2 | R0 | stratum:test_heldout_102 | 110 | 110 | 110 | 4 | 106 |
| v2 | T2C1 | all | 146 | 146 | 146 | 6 | 140 |
| v2 | T2C1 | cell:carve\|row | 8 | 8 | 8 | 0 | 8 |
| v2 | T2C1 | cell:carve\|shipped rule | 80 | 80 | 80 | 5 | 75 |
| v2 | T2C1 | cell:plane\|row | 9 | 9 | 9 | 0 | 9 |
| v2 | T2C1 | cell:plane\|shipped rule | 49 | 49 | 49 | 1 | 48 |
| v2 | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| v2 | T2C1 | stratum:test_heldout_102 | 110 | 110 | 110 | 4 | 106 |
| loo | R0 | all | 146 | 146 | 146 | 6 | 140 |
| loo | R0 | cell:carve\|row | 21 | 21 | 21 | 1 | 20 |
| loo | R0 | cell:carve\|shipped rule | 67 | 67 | 67 | 4 | 63 |
| loo | R0 | cell:plane\|row | 20 | 20 | 20 | 1 | 19 |
| loo | R0 | cell:plane\|shipped rule | 38 | 38 | 38 | 0 | 38 |
| loo | R0 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| loo | R0 | stratum:test_heldout_102 | 110 | 110 | 110 | 4 | 106 |
| loo | T2C1 | all | 146 | 146 | 146 | 6 | 140 |
| loo | T2C1 | cell:carve\|row | 21 | 21 | 21 | 1 | 20 |
| loo | T2C1 | cell:carve\|shipped rule | 67 | 67 | 67 | 4 | 63 |
| loo | T2C1 | cell:plane\|row | 20 | 20 | 20 | 1 | 19 |
| loo | T2C1 | cell:plane\|shipped rule | 38 | 38 | 38 | 0 | 38 |
| loo | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 36 | 36 | 36 | 2 | 34 |
| loo | T2C1 | stratum:test_heldout_102 | 110 | 110 | 110 | 4 | 106 |

**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):

| line | volume | stratum | row of the true category | row of another category | shipped rule | not priced |
|---|---|---|---|---|---|---|
| loo | R0 | all | 32 | 9 | 105 | 0 |
| loo | R0 | test_heldout_102 | 22 | 4 | 84 | 0 |
| loo | R0 | test_in_v2_33 | 10 | 5 | 21 | 0 |
| loo | T2C1 | all | 32 | 9 | 105 | 0 |
| loo | T2C1 | test_heldout_102 | 22 | 4 | 84 | 0 |
| loo | T2C1 | test_in_v2_33 | 10 | 5 | 21 | 0 |
| v2 | R0 | all | 12 | 5 | 129 | 0 |
| v2 | R0 | test_heldout_102 | 2 | 1 | 107 | 0 |
| v2 | R0 | test_in_v2_33 | 10 | 4 | 22 | 0 |
| v2 | T2C1 | all | 12 | 5 | 129 | 0 |
| v2 | T2C1 | test_heldout_102 | 2 | 1 | 107 | 0 |
| v2 | T2C1 | test_in_v2_33 | 10 | 4 | 22 | 0 |

<!-- end: ro_fit_v3b_nom -->

### 2.4 first sealed set, iPhone model, all plates (step 2)

<!-- block: ro_all_main -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):

| line | volume | n_found | n_invalid_name | n_invalid_volume | n_row | n_shipped_rule | n_priced_no_kcal |
|---|---|---|---|---|---|---|---|
| v2 | R0 | 1207 | 0 | 3 | 320 | 884 | 0 |
| v2 | T2C1 | 1207 | 0 | 0 | 322 | 885 | 0 |
| loo | R0 | 1207 | 0 | 3 | 487 | 717 | 0 |
| loo | T2C1 | 1207 | 0 | 0 | 489 | 718 | 0 |

**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):

| line | volume | subset | n_found | n_readout_population |
|---|---|---|---|---|
| v2 | R0 | all | 1207 | 880 |
| v2 | R0 | cell:carve\|row | 248 | 135 |
| v2 | R0 | cell:carve\|shipped rule | 677 | 533 |
| v2 | R0 | cell:plane\|row | 72 | 39 |
| v2 | R0 | cell:plane\|shipped rule | 207 | 171 |
| v2 | R0 | cell:not priced | 3 | 2 |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 177 |
| v2 | R0 | stratum:test_heldout_102 | 815 | 703 |
| v2 | T2C1 | all | 1207 | 880 |
| v2 | T2C1 | cell:carve\|row | 250 | 136 |
| v2 | T2C1 | cell:carve\|shipped rule | 678 | 534 |
| v2 | T2C1 | cell:plane\|row | 72 | 39 |
| v2 | T2C1 | cell:plane\|shipped rule | 207 | 171 |
| v2 | T2C1 | cell:not priced | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 177 |
| v2 | T2C1 | stratum:test_heldout_102 | 815 | 703 |
| loo | R0 | all | 1207 | 880 |
| loo | R0 | cell:carve\|row | 366 | 250 |
| loo | R0 | cell:carve\|shipped rule | 559 | 418 |
| loo | R0 | cell:plane\|row | 121 | 85 |
| loo | R0 | cell:plane\|shipped rule | 158 | 125 |
| loo | R0 | cell:not priced | 3 | 2 |
| loo | R0 | stratum:test_in_v2_33 | 392 | 177 |
| loo | R0 | stratum:test_heldout_102 | 815 | 703 |
| loo | T2C1 | all | 1207 | 880 |
| loo | T2C1 | cell:carve\|row | 368 | 251 |
| loo | T2C1 | cell:carve\|shipped rule | 560 | 419 |
| loo | T2C1 | cell:plane\|row | 121 | 85 |
| loo | T2C1 | cell:plane\|shipped rule | 158 | 125 |
| loo | T2C1 | cell:not priced | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 177 |
| loo | T2C1 | stratum:test_heldout_102 | 815 | 703 |

**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 880 | 278 | 30.5 [28.2, 33.3] | 29.0 [26.4, 31.2] | - | +1.5 [+0.0, +3.5], p = 0.050 | - |
| v2 | R0 | cell:carve\|row | 135 | 96 | 18.7 [15.3, 23.1] | 18.8 [12.4, 25.0] | - | -0.1 [-6.3, +7.0], p = 0.961 | - |
| v2 | R0 | cell:carve\|shipped rule | 533 | 200 | 31.4 [28.4, 33.8] | 31.4 [28.4, 33.8] | - | -0.0 [-0.0, +0.0], p = 0.714 | - |
| v2 | R0 | cell:plane\|row | 39 | 28 | 31.7 [15.5, 47.4] | 21.0 [14.2, 42.7] | - | +10.7 [-3.9, +22.7], p = 0.166 | - |
| v2 | R0 | cell:plane\|shipped rule | 171 | 57 | 36.2 [31.2, 41.0] | 29.4 [23.9, 32.7] | - | +6.9 [+3.3, +11.0], p = 0.002 | - |
| v2 | R0 | cell:not priced | 2 | 2 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | - | +0.0 [+0.0, +0.0], p = 1.000 | - |
| v2 | R0 | stratum:test_in_v2_33 | 177 | 122 | 23.8 [18.7, 29.3] | 23.1 [19.9, 30.1] | - | +0.7 [-6.9, +5.4], p = 0.909 | - |
| v2 | R0 | stratum:test_heldout_102 | 703 | 259 | 31.9 [29.3, 35.0] | 29.8 [27.7, 32.3] | - | +2.1 [+0.6, +4.1], p = 0.003 | - |
| v2 | R0 | cpg:agree | 851 | 278 | 30.4 [28.0, 33.0] | 28.5 [26.0, 30.8] | - | +1.9 [+0.1, +3.7], p = 0.038 | - |
| v2 | T2C1 | all | 880 | 278 | 30.3 [28.6, 32.4] | 29.0 [26.4, 31.2] | - | +1.3 [-0.7, +3.5], p = 0.200 | - |
| v2 | T2C1 | cell:carve\|row | 136 | 97 | 21.1 [15.4, 25.1] | 18.9 [12.4, 25.1] | - | +2.2 [-5.3, +8.8], p = 0.714 | - |
| v2 | T2C1 | cell:carve\|shipped rule | 534 | 200 | 31.7 [29.0, 33.9] | 31.5 [28.4, 33.8] | - | +0.2 [-2.3, +2.3], p = 0.912 | - |
| v2 | T2C1 | cell:plane\|row | 39 | 28 | 35.2 [14.9, 48.4] | 21.0 [14.2, 42.7] | - | +14.2 [-3.4, +24.8], p = 0.156 | - |
| v2 | T2C1 | cell:plane\|shipped rule | 171 | 57 | 35.5 [29.7, 41.2] | 29.4 [23.9, 32.7] | - | +6.2 [+1.7, +10.2], p = 0.003 | - |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 23.9 [18.8, 28.4] | 23.1 [19.9, 30.1] | - | +0.8 [-6.7, +5.4], p = 0.966 | - |
| v2 | T2C1 | stratum:test_heldout_102 | 703 | 259 | 32.1 [29.6, 34.4] | 29.8 [27.7, 32.3] | - | +2.3 [-0.2, +4.1], p = 0.070 | - |
| v2 | T2C1 | cpg:agree | 851 | 278 | 30.2 [28.6, 32.5] | 28.5 [26.0, 30.8] | - | +1.7 [-0.4, +3.8], p = 0.121 | - |
| loo | R0 | all | 880 | 278 | 30.1 [27.4, 33.3] | 29.0 [26.4, 31.2] | - | +1.2 [-0.6, +3.5], p = 0.164 | - |
| loo | R0 | cell:carve\|row | 250 | 156 | 21.9 [18.2, 25.7] | 24.8 [21.0, 27.8] | - | -2.9 [-6.7, +2.0], p = 0.244 | - |
| loo | R0 | cell:carve\|shipped rule | 418 | 189 | 31.8 [28.8, 34.9] | 31.8 [28.8, 34.9] | - | -0.0 [-0.0, +0.0], p = 0.718 | - |
| loo | R0 | cell:plane\|row | 85 | 51 | 26.3 [19.5, 41.1] | 22.8 [18.0, 29.6] | - | +3.4 [-2.1, +16.1], p = 0.197 | - |
| loo | R0 | cell:plane\|shipped rule | 125 | 50 | 38.8 [33.0, 43.7] | 32.0 [25.7, 37.1] | - | +6.7 [+1.8, +10.6], p = 0.007 | - |
| loo | R0 | cell:not priced | 2 | 2 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | - | +0.0 [+0.0, +0.0], p = 1.000 | - |
| loo | R0 | stratum:test_in_v2_33 | 177 | 122 | 23.8 [19.3, 30.6] | 23.1 [19.9, 30.1] | - | +0.7 [-6.4, +5.5], p = 0.942 | - |
| loo | R0 | stratum:test_heldout_102 | 703 | 259 | 31.7 [28.7, 34.3] | 29.8 [27.7, 32.3] | - | +1.9 [-0.1, +3.9], p = 0.064 | - |
| loo | R0 | cpg:agree | 851 | 278 | 30.0 [27.3, 33.1] | 28.5 [26.0, 30.8] | - | +1.4 [-0.6, +3.7], p = 0.137 | - |
| loo | T2C1 | all | 880 | 278 | 28.9 [26.8, 31.2] | 29.0 [26.4, 31.2] | - | -0.0 [-2.0, +2.3], p = 0.861 | - |
| loo | T2C1 | cell:carve\|row | 251 | 157 | 19.6 [16.0, 23.6] | 24.9 [21.0, 27.8] | - | -5.3 [-9.4, +0.1], p = 0.058 | - |
| loo | T2C1 | cell:carve\|shipped rule | 419 | 189 | 32.3 [29.6, 34.6] | 31.8 [28.9, 35.0] | - | +0.4 [-2.5, +2.5], p = 0.862 | - |
| loo | T2C1 | cell:plane\|row | 85 | 51 | 22.7 [15.8, 34.4] | 22.8 [18.0, 29.6] | - | -0.1 [-6.5, +11.3], p = 0.943 | - |
| loo | T2C1 | cell:plane\|shipped rule | 125 | 50 | 37.8 [30.2, 42.3] | 32.0 [25.7, 37.1] | - | +5.8 [+0.9, +8.4], p = 0.016 | - |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 23.3 [18.8, 30.2] | 23.1 [19.9, 30.1] | - | +0.2 [-6.5, +6.0], p = 0.978 | - |
| loo | T2C1 | stratum:test_heldout_102 | 703 | 259 | 29.9 [28.4, 32.4] | 29.8 [27.7, 32.3] | - | +0.1 [-2.0, +2.3], p = 0.881 | - |
| loo | T2C1 | cpg:agree | 851 | 278 | 28.9 [26.8, 31.2] | 28.5 [26.0, 30.8] | - | +0.4 [-1.7, +2.7], p = 0.626 | - |

**Calories per item, median absolute error in percent** (`readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 880 | 278 | 38.5 [35.7, 42.1] | 38.4 [35.5, 41.9] | 38.4 [35.5, 41.9] | +0.1 [-1.7, +2.3], p = 0.704 | +0.1 [-1.7, +2.3], p = 0.704 |
| v2 | R0 | cell:carve\|row | 135 | 96 | 44.1 [25.1, 60.6] | 35.7 [23.2, 53.8] | 35.7 [23.2, 53.8] | +8.3 [-7.6, +20.8], p = 0.442 | +8.3 [-7.6, +20.8], p = 0.442 |
| v2 | R0 | cell:carve\|shipped rule | 533 | 200 | 39.2 [35.2, 42.5] | 39.8 [35.6, 42.5] | 39.8 [35.6, 42.5] | -0.6 [-1.9, +0.5], p = 0.435 | -0.6 [-1.9, +0.5], p = 0.435 |
| v2 | R0 | cell:plane\|row | 39 | 28 | 57.3 [35.4, 67.9] | 54.0 [35.3, 71.2] | 54.0 [35.3, 71.2] | +3.3 [-13.5, +11.4], p = 0.762 | +3.3 [-13.5, +11.4], p = 0.762 |
| v2 | R0 | cell:plane\|shipped rule | 171 | 57 | 36.0 [30.6, 40.5] | 35.3 [26.6, 40.4] | 35.3 [26.6, 40.4] | +0.6 [-4.7, +6.9], p = 0.774 | +0.6 [-4.7, +6.9], p = 0.774 |
| v2 | R0 | cell:not priced | 2 | 2 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | +0.0 [+0.0, +0.0], p = 1.000 | +0.0 [+0.0, +0.0], p = 1.000 |
| v2 | R0 | stratum:test_in_v2_33 | 177 | 122 | 39.8 [32.3, 48.8] | 39.8 [33.7, 50.0] | 39.8 [33.7, 50.0] | +0.0 [-5.4, +4.7], p = 0.967 | +0.0 [-5.4, +4.7], p = 0.967 |
| v2 | R0 | stratum:test_heldout_102 | 703 | 259 | 38.4 [35.4, 41.9] | 37.9 [35.2, 41.8] | 37.9 [35.2, 41.8] | +0.5 [-1.9, +2.5], p = 0.696 | +0.5 [-1.9, +2.5], p = 0.696 |
| v2 | R0 | cpg:agree | 851 | 278 | 39.7 [36.0, 42.7] | 39.0 [35.6, 42.3] | 39.0 [35.6, 42.3] | +0.7 [-1.4, +2.5], p = 0.520 | +0.7 [-1.4, +2.5], p = 0.520 |
| v2 | T2C1 | all | 880 | 278 | 37.4 [33.4, 41.1] | 38.4 [35.5, 41.9] | 37.8 [34.4, 42.6] | -1.0 [-3.8, +1.3], p = 0.338 | -0.4 [-3.3, +1.6], p = 0.555 |
| v2 | T2C1 | cell:carve\|row | 136 | 97 | 40.4 [24.8, 60.2] | 36.5 [23.2, 53.8] | 39.6 [27.9, 55.4] | +3.9 [-8.1, +18.8], p = 0.680 | +0.8 [-11.0, +16.7], p = 0.880 |
| v2 | T2C1 | cell:carve\|shipped rule | 534 | 200 | 37.1 [32.6, 41.1] | 39.9 [35.7, 42.6] | 36.6 [32.5, 40.6] | -2.9 [-6.0, +0.2], p = 0.063 | +0.4 [-1.0, +1.4], p = 0.776 |
| v2 | T2C1 | cell:plane\|row | 39 | 28 | 57.2 [34.0, 67.1] | 54.0 [35.3, 71.2] | 51.6 [33.8, 71.7] | +3.3 [-13.5, +10.0], p = 0.734 | +5.6 [-13.3, +12.4], p = 0.829 |
| v2 | T2C1 | cell:plane\|shipped rule | 171 | 57 | 35.4 [29.9, 42.3] | 35.3 [26.6, 40.4] | 40.8 [30.6, 48.2] | +0.0 [-4.3, +6.4], p = 0.754 | -5.5 [-11.4, +4.2], p = 0.396 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 38.3 [30.7, 44.2] | 39.8 [33.7, 50.0] | 40.8 [34.7, 46.3] | -1.5 [-9.4, +3.2], p = 0.562 | -2.5 [-6.1, +1.8], p = 0.352 |
| v2 | T2C1 | stratum:test_heldout_102 | 703 | 259 | 37.0 [32.8, 41.3] | 37.9 [35.2, 41.8] | 37.2 [32.7, 42.6] | -0.8 [-4.5, +1.6], p = 0.346 | -0.1 [-3.2, +2.5], p = 0.937 |
| v2 | T2C1 | cpg:agree | 851 | 278 | 37.5 [33.5, 42.4] | 39.0 [35.6, 42.3] | 38.2 [35.1, 43.3] | -1.5 [-3.9, +1.4], p = 0.334 | -0.7 [-3.7, +1.3], p = 0.401 |
| loo | R0 | all | 880 | 278 | 39.4 [36.0, 42.6] | 38.4 [35.5, 41.9] | 38.4 [35.5, 41.9] | +1.0 [-1.3, +3.4], p = 0.359 | +1.0 [-1.3, +3.4], p = 0.359 |
| loo | R0 | cell:carve\|row | 250 | 156 | 36.1 [25.0, 48.4] | 35.1 [29.9, 40.9] | 35.1 [29.9, 40.9] | +1.0 [-8.0, +9.9], p = 0.902 | +1.0 [-8.0, +9.9], p = 0.902 |
| loo | R0 | cell:carve\|shipped rule | 418 | 189 | 41.8 [36.5, 46.1] | 41.7 [36.5, 46.1] | 41.7 [36.5, 46.1] | +0.1 [-1.3, +0.9], p = 0.865 | +0.1 [-1.3, +0.9], p = 0.865 |
| loo | R0 | cell:plane\|row | 85 | 51 | 38.8 [28.2, 55.7] | 33.7 [26.0, 40.1] | 33.7 [26.0, 40.1] | +5.1 [-4.8, +19.0], p = 0.421 | +5.1 [-4.8, +19.0], p = 0.421 |
| loo | R0 | cell:plane\|shipped rule | 125 | 50 | 37.8 [31.0, 45.8] | 40.7 [32.2, 48.0] | 40.7 [32.2, 48.0] | -2.9 [-9.6, +3.9], p = 0.420 | -2.9 [-9.6, +3.9], p = 0.420 |
| loo | R0 | cell:not priced | 2 | 2 | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | +0.0 [+0.0, +0.0], p = 1.000 | +0.0 [+0.0, +0.0], p = 1.000 |
| loo | R0 | stratum:test_in_v2_33 | 177 | 122 | 42.0 [33.5, 49.7] | 39.8 [33.7, 50.0] | 39.8 [33.7, 50.0] | +2.2 [-4.8, +5.9], p = 0.706 | +2.2 [-4.8, +5.9], p = 0.706 |
| loo | R0 | stratum:test_heldout_102 | 703 | 259 | 38.8 [35.1, 42.6] | 37.9 [35.2, 41.8] | 37.9 [35.2, 41.8] | +0.9 [-1.8, +3.6], p = 0.489 | +0.9 [-1.8, +3.6], p = 0.489 |
| loo | R0 | cpg:agree | 851 | 278 | 40.0 [36.3, 43.2] | 39.0 [35.6, 42.3] | 39.0 [35.6, 42.3] | +1.0 [-1.3, +3.4], p = 0.366 | +1.0 [-1.3, +3.4], p = 0.366 |
| loo | T2C1 | all | 880 | 278 | 35.9 [32.1, 39.1] | 38.4 [35.5, 41.9] | 37.8 [34.4, 42.6] | -2.5 [-5.5, -0.1], p = 0.044 | -1.9 [-5.2, +0.3], p = 0.091 |
| loo | T2C1 | cell:carve\|row | 251 | 157 | 28.8 [23.1, 37.0] | 35.2 [29.7, 40.9] | 34.7 [27.0, 43.3] | -6.4 [-11.0, -0.2], p = 0.046 | -5.9 [-11.6, +1.4], p = 0.137 |
| loo | T2C1 | cell:carve\|shipped rule | 419 | 189 | 38.1 [33.2, 43.7] | 41.8 [36.5, 46.2] | 38.2 [33.2, 43.3] | -3.7 [-6.3, +0.3], p = 0.071 | -0.1 [-0.9, +1.4], p = 0.761 |
| loo | T2C1 | cell:plane\|row | 85 | 51 | 31.0 [22.2, 41.6] | 33.7 [26.0, 40.1] | 49.4 [29.7, 58.3] | -2.7 [-9.1, +7.3], p = 0.789 | -18.4 [-25.5, +1.8], p = 0.081 |
| loo | T2C1 | cell:plane\|shipped rule | 125 | 50 | 39.4 [30.5, 46.4] | 40.7 [32.2, 48.0] | 42.2 [30.8, 48.7] | -1.3 [-7.3, +4.3], p = 0.609 | -2.8 [-10.3, +6.6], p = 0.578 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 39.0 [31.0, 44.5] | 39.8 [33.7, 50.0] | 40.8 [34.7, 46.3] | -0.8 [-8.7, +3.9], p = 0.722 | -1.8 [-6.0, +2.5], p = 0.545 |
| loo | T2C1 | stratum:test_heldout_102 | 703 | 259 | 34.5 [31.0, 38.8] | 37.9 [35.2, 41.8] | 37.2 [32.7, 42.6] | -3.4 [-6.7, -0.4], p = 0.025 | -2.7 [-5.7, +0.5], p = 0.124 |
| loo | T2C1 | cpg:agree | 851 | 278 | 35.7 [31.6, 39.2] | 39.0 [35.6, 42.3] | 38.2 [35.1, 43.3] | -3.3 [-6.0, -0.4], p = 0.018 | -2.5 [-6.1, -0.2], p = 0.029 |

**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):

| line | volume | subset | found items | plates | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 1207 | 98 | 23.1 [20.7, 28.9] | 23.3 [20.7, 28.6] | 23.3 [20.7, 28.6] | -0.3 [-3.0, +2.8], p = 0.875 | -0.3 [-3.0, +2.8], p = 0.875 |
| v2 | R0 | cell:carve\|row | 248 | 32 | 27.5 [15.4, 32.7] | 28.4 [17.3, 32.3] | 28.4 [17.3, 32.3] | -1.0 [-7.0, +1.9], p = 0.570 | -1.0 [-7.0, +1.9], p = 0.570 |
| v2 | R0 | cell:carve\|shipped rule | 677 | 75 | 26.3 [20.7, 31.2] | 26.3 [20.9, 31.2] | 26.3 [20.9, 31.2] | +0.0 [-1.1, +0.0], p = 0.904 | +0.0 [-1.1, +0.0], p = 0.904 |
| v2 | R0 | cell:plane\|row | 72 | 12 | 12.3 [9.8, 21.2] | 13.7 [9.7, 23.1] | 13.7 [9.7, 23.1] | -1.3 [-2.5, +0.3], p = 0.087 | -1.3 [-2.5, +0.3], p = 0.087 |
| v2 | R0 | cell:plane\|shipped rule | 207 | 23 | 23.2 [20.5, 32.8] | 21.2 [12.0, 32.4] | 21.2 [12.0, 32.4] | +2.0 [-3.4, +11.5], p = 0.345 | +2.0 [-3.4, +11.5], p = 0.345 |
| v2 | R0 | cell:not priced | 3 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 43 | 21.8 [14.1, 28.3] | 22.3 [13.9, 27.7] | 22.3 [13.9, 27.7] | -0.5 [-4.6, +6.6], p = 0.767 | -0.5 [-4.6, +6.6], p = 0.767 |
| v2 | R0 | stratum:test_heldout_102 | 815 | 98 | 23.0 [20.5, 28.7] | 23.3 [20.7, 28.6] | 23.3 [20.7, 28.6] | -0.4 [-3.2, +2.8], p = 0.958 | -0.4 [-3.2, +2.8], p = 0.958 |
| v2 | T2C1 | all | 1207 | 98 | 23.8 [19.4, 27.8] | 23.3 [20.7, 28.6] | 23.2 [18.5, 26.7] | +0.5 [-4.5, +3.3], p = 0.908 | +0.7 [-1.7, +3.4], p = 0.575 |
| v2 | T2C1 | cell:carve\|row | 250 | 32 | 24.5 [17.2, 35.1] | 28.4 [17.3, 32.3] | 25.2 [17.9, 35.3] | -3.9 [-9.8, +4.6], p = 0.636 | -0.8 [-8.8, +0.8], p = 0.564 |
| v2 | T2C1 | cell:carve\|shipped rule | 678 | 75 | 24.0 [20.8, 28.0] | 26.3 [20.9, 31.2] | 24.0 [20.3, 28.0] | -2.2 [-5.9, +2.9], p = 0.645 | -0.0 [-0.0, +0.8], p = 0.703 |
| v2 | T2C1 | cell:plane\|row | 72 | 12 | 14.1 [5.6, 17.7] | 13.7 [9.7, 23.1] | 12.4 [7.0, 19.9] | +0.4 [-7.6, +4.0], p = 0.475 | +1.7 [-2.6, +3.9], p = 0.710 |
| v2 | T2C1 | cell:plane\|shipped rule | 207 | 23 | 25.5 [16.0, 29.4] | 21.2 [12.0, 32.4] | 16.3 [9.1, 27.5] | +4.3 [-6.4, +13.9], p = 0.312 | +9.2 [-4.2, +12.8], p = 0.208 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 43 | 21.6 [16.8, 25.6] | 22.3 [13.9, 27.7] | 21.6 [17.9, 25.9] | -0.6 [-6.4, +7.7], p = 0.844 | -0.0 [-4.3, +2.9], p = 0.577 |
| v2 | T2C1 | stratum:test_heldout_102 | 815 | 98 | 24.1 [19.5, 26.7] | 23.3 [20.7, 28.6] | 23.2 [18.5, 26.7] | +0.7 [-4.4, +3.2], p = 0.959 | +0.9 [-1.3, +3.3], p = 0.438 |
| loo | R0 | all | 1207 | 98 | 22.9 [17.9, 28.2] | 23.3 [20.7, 28.6] | 23.3 [20.7, 28.6] | -0.5 [-4.4, +2.9], p = 0.673 | -0.5 [-4.4, +2.9], p = 0.673 |
| loo | R0 | cell:carve\|row | 366 | 59 | 24.7 [16.1, 32.2] | 27.0 [20.9, 31.4] | 27.0 [20.9, 31.4] | -2.3 [-7.1, +1.8], p = 0.372 | -2.3 [-7.1, +1.8], p = 0.372 |
| loo | R0 | cell:carve\|shipped rule | 559 | 71 | 27.0 [20.9, 31.9] | 27.0 [21.0, 31.9] | 27.0 [21.0, 31.9] | -0.0 [-1.0, +0.0], p = 0.806 | -0.0 [-1.0, +0.0], p = 0.806 |
| loo | R0 | cell:plane\|row | 121 | 19 | 17.9 [12.5, 23.2] | 13.7 [8.2, 24.9] | 13.7 [8.2, 24.9] | +4.2 [-7.2, +7.5], p = 0.785 | +4.2 [-7.2, +7.5], p = 0.785 |
| loo | R0 | cell:plane\|shipped rule | 158 | 18 | 22.8 [15.9, 32.9] | 22.5 [12.8, 32.7] | 22.5 [12.8, 32.7] | +0.3 [-7.6, +8.5], p = 0.744 | +0.3 [-7.6, +8.5], p = 0.744 |
| loo | R0 | cell:not priced | 3 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 392 | 43 | 22.2 [13.9, 28.3] | 22.3 [13.9, 27.7] | 22.3 [13.9, 27.7] | -0.0 [-5.2, +6.5], p = 0.839 | -0.0 [-5.2, +6.5], p = 0.839 |
| loo | R0 | stratum:test_heldout_102 | 815 | 98 | 22.6 [19.4, 28.5] | 23.3 [20.7, 28.6] | 23.3 [20.7, 28.6] | -0.8 [-4.2, +3.0], p = 0.648 | -0.8 [-4.2, +3.0], p = 0.648 |
| loo | T2C1 | all | 1207 | 98 | 22.7 [18.9, 26.3] | 23.3 [20.7, 28.6] | 23.2 [18.5, 26.7] | -0.7 [-4.6, +1.9], p = 0.638 | -0.5 [-2.9, +2.8], p = 0.962 |
| loo | T2C1 | cell:carve\|row | 368 | 59 | 24.3 [18.4, 31.0] | 27.0 [20.9, 31.4] | 24.5 [18.8, 29.7] | -2.7 [-6.7, +1.8], p = 0.201 | -0.3 [-4.8, +3.8], p = 0.971 |
| loo | T2C1 | cell:carve\|shipped rule | 560 | 71 | 24.2 [21.6, 29.5] | 27.0 [21.0, 31.9] | 24.2 [20.8, 29.5] | -2.8 [-6.3, +3.0], p = 0.563 | +0.0 [-0.0, +0.6], p = 0.944 |
| loo | T2C1 | cell:plane\|row | 121 | 19 | 14.5 [10.2, 22.3] | 13.7 [8.2, 24.9] | 15.8 [9.0, 26.1] | +0.8 [-6.4, +4.3], p = 0.570 | -1.3 [-4.0, +3.9], p = 0.830 |
| loo | T2C1 | cell:plane\|shipped rule | 158 | 18 | 24.1 [12.6, 33.8] | 22.5 [12.8, 32.7] | 19.9 [14.7, 29.2] | +1.5 [-8.3, +10.6], p = 0.880 | +4.2 [-9.3, +11.6], p = 0.661 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 43 | 21.6 [16.8, 25.6] | 22.3 [13.9, 27.7] | 21.6 [17.9, 25.9] | -0.6 [-6.3, +7.7], p = 0.874 | -0.0 [-4.0, +3.1], p = 0.581 |
| loo | T2C1 | stratum:test_heldout_102 | 815 | 98 | 22.5 [18.9, 27.2] | 23.3 [20.7, 28.6] | 23.2 [18.5, 26.7] | -0.8 [-4.4, +2.3], p = 0.705 | -0.6 [-2.5, +3.0], p = 0.849 |

**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):

| line | volume | subset | n_found | n_priced | n_comparable | n_differ | n_agree |
|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 1207 | 1204 | 1204 | 36 | 1168 |
| v2 | R0 | cell:carve\|row | 248 | 248 | 248 | 0 | 248 |
| v2 | R0 | cell:carve\|shipped rule | 677 | 677 | 677 | 27 | 650 |
| v2 | R0 | cell:plane\|row | 72 | 72 | 72 | 0 | 72 |
| v2 | R0 | cell:plane\|shipped rule | 207 | 207 | 207 | 9 | 198 |
| v2 | R0 | cell:not priced | 3 | 0 | 0 | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 389 | 389 | 10 | 379 |
| v2 | R0 | stratum:test_heldout_102 | 815 | 815 | 815 | 26 | 789 |
| v2 | T2C1 | all | 1207 | 1207 | 1204 | 36 | 1168 |
| v2 | T2C1 | cell:carve\|row | 250 | 250 | 248 | 0 | 248 |
| v2 | T2C1 | cell:carve\|shipped rule | 678 | 678 | 677 | 27 | 650 |
| v2 | T2C1 | cell:plane\|row | 72 | 72 | 72 | 0 | 72 |
| v2 | T2C1 | cell:plane\|shipped rule | 207 | 207 | 207 | 9 | 198 |
| v2 | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 392 | 389 | 10 | 379 |
| v2 | T2C1 | stratum:test_heldout_102 | 815 | 815 | 815 | 26 | 789 |
| loo | R0 | all | 1207 | 1204 | 1204 | 36 | 1168 |
| loo | R0 | cell:carve\|row | 366 | 366 | 366 | 8 | 358 |
| loo | R0 | cell:carve\|shipped rule | 559 | 559 | 559 | 19 | 540 |
| loo | R0 | cell:plane\|row | 121 | 121 | 121 | 5 | 116 |
| loo | R0 | cell:plane\|shipped rule | 158 | 158 | 158 | 4 | 154 |
| loo | R0 | cell:not priced | 3 | 0 | 0 | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 392 | 389 | 389 | 10 | 379 |
| loo | R0 | stratum:test_heldout_102 | 815 | 815 | 815 | 26 | 789 |
| loo | T2C1 | all | 1207 | 1207 | 1204 | 36 | 1168 |
| loo | T2C1 | cell:carve\|row | 368 | 368 | 366 | 8 | 358 |
| loo | T2C1 | cell:carve\|shipped rule | 560 | 560 | 559 | 19 | 540 |
| loo | T2C1 | cell:plane\|row | 121 | 121 | 121 | 5 | 116 |
| loo | T2C1 | cell:plane\|shipped rule | 158 | 158 | 158 | 4 | 154 |
| loo | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 392 | 389 | 10 | 379 |
| loo | T2C1 | stratum:test_heldout_102 | 815 | 815 | 815 | 26 | 789 |

**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):

| line | volume | stratum | row of the true category | row of another category | shipped rule | not priced |
|---|---|---|---|---|---|---|
| loo | R0 | all | 342 | 145 | 717 | 3 |
| loo | R0 | test_heldout_102 | 207 | 88 | 520 | 0 |
| loo | R0 | test_in_v2_33 | 135 | 57 | 197 | 3 |
| loo | T2C1 | all | 343 | 146 | 718 | 0 |
| loo | T2C1 | test_heldout_102 | 207 | 88 | 520 | 0 |
| loo | T2C1 | test_in_v2_33 | 136 | 58 | 198 | 0 |
| v2 | R0 | all | 204 | 116 | 884 | 3 |
| v2 | R0 | test_heldout_102 | 69 | 72 | 674 | 0 |
| v2 | R0 | test_in_v2_33 | 135 | 44 | 210 | 3 |
| v2 | T2C1 | all | 205 | 117 | 885 | 0 |
| v2 | T2C1 | test_heldout_102 | 69 | 72 | 674 | 0 |
| v2 | T2C1 | test_in_v2_33 | 136 | 45 | 211 | 0 |

<!-- end: ro_all_main -->

### 2.5 first sealed set, second sensor model, all plates (step 2)

<!-- block: ro_all_v3b_nom -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

**Rows the lines do not price, by line and volume** (`readout_unpriced.csv`):

| line | volume | n_found | n_invalid_name | n_invalid_volume | n_row | n_shipped_rule | n_priced_no_kcal |
|---|---|---|---|---|---|---|---|
| v2 | R0 | 1203 | 0 | 1 | 306 | 896 | 0 |
| v2 | T2C1 | 1203 | 0 | 0 | 307 | 896 | 0 |
| loo | R0 | 1203 | 0 | 1 | 465 | 737 | 0 |
| loo | T2C1 | 1203 | 0 | 0 | 466 | 737 | 0 |

**Counts of every cell and stratum** (`readout_counts.csv`; the read-out population is the found items with both truths finite and above 0 and no suspect mass):

| line | volume | subset | n_found | n_readout_population |
|---|---|---|---|---|
| v2 | R0 | all | 1203 | 876 |
| v2 | R0 | cell:carve\|row | 221 | 118 |
| v2 | R0 | cell:carve\|shipped rule | 634 | 502 |
| v2 | R0 | cell:plane\|row | 85 | 47 |
| v2 | R0 | cell:plane\|shipped rule | 262 | 209 |
| v2 | R0 | cell:not priced | 1 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 177 |
| v2 | R0 | stratum:test_heldout_102 | 811 | 699 |
| v2 | T2C1 | all | 1203 | 876 |
| v2 | T2C1 | cell:carve\|row | 222 | 118 |
| v2 | T2C1 | cell:carve\|shipped rule | 634 | 502 |
| v2 | T2C1 | cell:plane\|row | 85 | 47 |
| v2 | T2C1 | cell:plane\|shipped rule | 262 | 209 |
| v2 | T2C1 | cell:not priced | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 177 |
| v2 | T2C1 | stratum:test_heldout_102 | 811 | 699 |
| loo | R0 | all | 1203 | 876 |
| loo | R0 | cell:carve\|row | 331 | 225 |
| loo | R0 | cell:carve\|shipped rule | 524 | 395 |
| loo | R0 | cell:plane\|row | 134 | 95 |
| loo | R0 | cell:plane\|shipped rule | 213 | 161 |
| loo | R0 | cell:not priced | 1 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 392 | 177 |
| loo | R0 | stratum:test_heldout_102 | 811 | 699 |
| loo | T2C1 | all | 1203 | 876 |
| loo | T2C1 | cell:carve\|row | 332 | 225 |
| loo | T2C1 | cell:carve\|shipped rule | 524 | 395 |
| loo | T2C1 | cell:plane\|row | 134 | 95 |
| loo | T2C1 | cell:plane\|shipped rule | 213 | 161 |
| loo | T2C1 | cell:not priced | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 177 |
| loo | T2C1 | stratum:test_heldout_102 | 811 | 699 |

**Mass per item, median absolute error in percent** (95 % interval by scenes as clusters; `line minus own` is the paired difference to the chain's own mass; `readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 876 | 278 | 30.1 [28.1, 31.5] | 30.4 [27.1, 32.0] | - | -0.3 [-1.5, +1.9], p = 0.840 | - |
| v2 | R0 | cell:carve\|row | 118 | 86 | 28.6 [22.7, 36.2] | 33.2 [24.1, 40.2] | - | -4.6 [-12.8, +5.6], p = 0.369 | - |
| v2 | R0 | cell:carve\|shipped rule | 502 | 188 | 31.0 [28.1, 32.9] | 31.0 [28.1, 32.9] | - | +0.0 [-0.0, +0.0], p = 0.725 | - |
| v2 | R0 | cell:plane\|row | 47 | 34 | 27.2 [17.4, 39.8] | 22.5 [13.6, 32.5] | - | +4.8 [-9.0, +16.7], p = 0.576 | - |
| v2 | R0 | cell:plane\|shipped rule | 209 | 70 | 29.4 [26.6, 31.1] | 25.8 [22.8, 32.6] | - | +3.5 [-3.4, +6.3], p = 0.326 | - |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | R0 | stratum:test_in_v2_33 | 177 | 122 | 26.5 [22.0, 30.6] | 30.6 [24.1, 32.5] | - | -4.1 [-8.1, +1.6], p = 0.156 | - |
| v2 | R0 | stratum:test_heldout_102 | 699 | 258 | 30.8 [29.2, 32.5] | 30.1 [26.8, 32.7] | - | +0.7 [-1.1, +3.0], p = 0.443 | - |
| v2 | R0 | cpg:agree | 854 | 278 | 30.0 [27.9, 31.5] | 30.1 [26.8, 31.8] | - | -0.2 [-1.4, +2.1], p = 0.978 | - |
| v2 | T2C1 | all | 876 | 278 | 28.8 [26.8, 30.3] | 30.4 [27.1, 32.0] | - | -1.6 [-3.3, +0.8], p = 0.168 | - |
| v2 | T2C1 | cell:carve\|row | 118 | 86 | 24.5 [18.2, 29.0] | 33.2 [24.1, 40.2] | - | -8.7 [-17.2, +0.9], p = 0.093 | - |
| v2 | T2C1 | cell:carve\|shipped rule | 502 | 188 | 29.8 [27.1, 32.4] | 31.0 [28.1, 32.9] | - | -1.2 [-2.9, +1.1], p = 0.337 | - |
| v2 | T2C1 | cell:plane\|row | 47 | 34 | 29.1 [16.4, 43.3] | 22.5 [13.6, 32.5] | - | +6.6 [-8.6, +18.0], p = 0.580 | - |
| v2 | T2C1 | cell:plane\|shipped rule | 209 | 70 | 28.1 [26.4, 31.5] | 25.8 [22.8, 32.6] | - | +2.3 [-3.8, +5.3], p = 0.479 | - |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| v2 | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 25.3 [20.5, 28.7] | 30.6 [24.1, 32.5] | - | -5.3 [-9.3, +0.9], p = 0.092 | - |
| v2 | T2C1 | stratum:test_heldout_102 | 699 | 258 | 29.6 [27.4, 31.8] | 30.1 [26.8, 32.7] | - | -0.5 [-2.7, +2.1], p = 0.723 | - |
| v2 | T2C1 | cpg:agree | 854 | 278 | 28.4 [26.6, 30.1] | 30.1 [26.8, 31.8] | - | -1.8 [-3.4, +0.9], p = 0.194 | - |
| loo | R0 | all | 876 | 278 | 30.4 [28.4, 31.9] | 30.4 [27.1, 32.0] | - | +0.0 [-1.3, +2.2], p = 0.856 | - |
| loo | R0 | cell:carve\|row | 225 | 142 | 28.9 [23.6, 34.6] | 30.5 [24.7, 37.7] | - | -1.6 [-7.2, +5.6], p = 0.752 | - |
| loo | R0 | cell:carve\|shipped rule | 395 | 176 | 31.3 [28.5, 33.8] | 31.3 [28.5, 33.8] | - | -0.0 [-0.0, +0.0], p = 0.733 | - |
| loo | R0 | cell:plane\|row | 95 | 56 | 25.8 [19.7, 36.4] | 21.7 [18.5, 25.1] | - | +4.1 [-2.5, +15.0], p = 0.188 | - |
| loo | R0 | cell:plane\|shipped rule | 161 | 66 | 29.9 [26.8, 32.3] | 30.7 [23.7, 35.8] | - | -0.8 [-6.1, +5.7], p = 0.828 | - |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | R0 | stratum:test_in_v2_33 | 177 | 122 | 27.0 [20.9, 31.3] | 30.6 [24.1, 32.5] | - | -3.6 [-9.1, +2.1], p = 0.201 | - |
| loo | R0 | stratum:test_heldout_102 | 699 | 258 | 31.1 [29.2, 33.2] | 30.1 [26.8, 32.7] | - | +0.9 [-1.0, +3.3], p = 0.347 | - |
| loo | R0 | cpg:agree | 854 | 278 | 30.4 [28.2, 31.7] | 30.1 [26.8, 31.8] | - | +0.2 [-1.3, +2.5], p = 0.769 | - |
| loo | T2C1 | all | 876 | 278 | 27.7 [25.9, 29.3] | 30.4 [27.1, 32.0] | - | -2.6 [-4.3, -0.2], p = 0.035 | - |
| loo | T2C1 | cell:carve\|row | 225 | 142 | 23.0 [18.9, 27.4] | 30.5 [24.7, 37.7] | - | -7.5 [-15.0, -1.2], p = 0.015 | - |
| loo | T2C1 | cell:carve\|shipped rule | 395 | 176 | 30.1 [27.2, 33.6] | 31.3 [28.5, 33.8] | - | -1.1 [-3.2, +1.4], p = 0.348 | - |
| loo | T2C1 | cell:plane\|row | 95 | 56 | 21.9 [16.9, 30.1] | 21.7 [18.5, 25.1] | - | +0.2 [-4.8, +8.1], p = 0.966 | - |
| loo | T2C1 | cell:plane\|shipped rule | 161 | 66 | 28.4 [26.5, 32.4] | 30.7 [23.7, 35.8] | - | -2.3 [-6.5, +4.0], p = 0.506 | - |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - | - [-, -] | - |
| loo | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 25.0 [20.1, 28.7] | 30.6 [24.1, 32.5] | - | -5.6 [-10.1, +0.4], p = 0.074 | - |
| loo | T2C1 | stratum:test_heldout_102 | 699 | 258 | 28.2 [26.3, 30.5] | 30.1 [26.8, 32.7] | - | -2.0 [-4.0, +0.9], p = 0.193 | - |
| loo | T2C1 | cpg:agree | 854 | 278 | 27.4 [25.5, 29.2] | 30.1 [26.8, 31.8] | - | -2.7 [-4.4, -0.1], p = 0.044 | - |

**Calories per item, median absolute error in percent** (`readout_items.csv`):

| line | volume | subset | n | scenes | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 876 | 278 | 37.8 [33.9, 41.2] | 39.5 [35.9, 42.8] | 39.5 [35.9, 42.8] | -1.7 [-3.9, +0.2], p = 0.087 | -1.7 [-3.9, +0.2], p = 0.087 |
| v2 | R0 | cell:carve\|row | 118 | 86 | 51.3 [35.1, 64.0] | 56.0 [39.3, 68.1] | 56.0 [39.3, 68.1] | -4.7 [-14.9, +5.1], p = 0.224 | -4.7 [-14.9, +5.1], p = 0.224 |
| v2 | R0 | cell:carve\|shipped rule | 502 | 188 | 39.5 [35.1, 43.8] | 39.2 [34.9, 43.6] | 39.2 [34.9, 43.6] | +0.3 [-0.7, +1.3], p = 0.681 | +0.3 [-0.7, +1.3], p = 0.681 |
| v2 | R0 | cell:plane\|row | 47 | 34 | 53.6 [23.0, 67.2] | 45.4 [28.9, 61.0] | 45.4 [28.9, 61.0] | +8.2 [-16.4, +19.3], p = 0.916 | +8.2 [-16.4, +19.3], p = 0.916 |
| v2 | R0 | cell:plane\|shipped rule | 209 | 70 | 29.5 [23.5, 34.5] | 32.9 [27.0, 39.7] | 32.9 [27.0, 39.7] | -3.4 [-9.8, +2.0], p = 0.159 | -3.4 [-9.8, +2.0], p = 0.159 |
| v2 | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 177 | 122 | 48.4 [34.7, 53.6] | 50.9 [42.8, 63.8] | 50.9 [42.8, 63.8] | -2.5 [-11.6, -0.1], p = 0.023 | -2.5 [-11.6, -0.1], p = 0.023 |
| v2 | R0 | stratum:test_heldout_102 | 699 | 258 | 36.1 [32.2, 39.7] | 37.1 [33.2, 40.2] | 37.1 [33.2, 40.2] | -1.1 [-3.1, +1.4], p = 0.535 | -1.1 [-3.1, +1.4], p = 0.535 |
| v2 | R0 | cpg:agree | 854 | 278 | 38.7 [34.5, 42.4] | 40.3 [37.0, 43.5] | 40.3 [37.0, 43.5] | -1.6 [-4.1, +0.0], p = 0.051 | -1.6 [-4.1, +0.0], p = 0.051 |
| v2 | T2C1 | all | 876 | 278 | 35.5 [31.7, 39.3] | 39.5 [35.9, 42.8] | 39.0 [35.7, 42.1] | -4.0 [-6.6, -0.9], p = 0.005 | -3.5 [-5.9, -1.0], p = 0.002 |
| v2 | T2C1 | cell:carve\|row | 118 | 86 | 43.5 [23.4, 60.3] | 56.0 [39.3, 68.1] | 50.1 [35.8, 64.7] | -12.5 [-27.3, +0.4], p = 0.058 | -6.6 [-18.5, +6.4], p = 0.244 |
| v2 | T2C1 | cell:carve\|shipped rule | 502 | 188 | 37.4 [32.4, 41.3] | 39.2 [34.9, 43.6] | 37.3 [32.2, 41.3] | -1.8 [-5.3, +0.4], p = 0.097 | +0.1 [-0.6, +1.6], p = 0.537 |
| v2 | T2C1 | cell:plane\|row | 47 | 34 | 51.9 [21.8, 66.2] | 45.4 [28.9, 61.0] | 47.0 [26.8, 58.2] | +6.5 [-13.0, +17.6], p = 0.997 | +4.9 [-15.8, +17.4], p = 0.926 |
| v2 | T2C1 | cell:plane\|shipped rule | 209 | 70 | 30.3 [24.3, 37.2] | 32.9 [27.0, 39.7] | 39.8 [33.8, 48.9] | -2.6 [-8.3, +2.5], p = 0.276 | -9.5 [-15.9, -3.7], p = 0.002 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 41.8 [32.5, 53.3] | 50.9 [42.8, 63.8] | 47.0 [40.0, 60.2] | -9.1 [-16.2, -1.4], p = 0.013 | -5.2 [-12.0, +0.5], p = 0.071 |
| v2 | T2C1 | stratum:test_heldout_102 | 699 | 258 | 34.1 [30.9, 38.4] | 37.1 [33.2, 40.2] | 36.8 [32.5, 40.4] | -3.0 [-5.5, +0.0], p = 0.054 | -2.6 [-5.2, -0.1], p = 0.032 |
| v2 | T2C1 | cpg:agree | 854 | 278 | 36.9 [32.3, 40.5] | 40.3 [37.0, 43.5] | 39.8 [36.7, 43.5] | -3.3 [-6.8, -1.0], p = 0.007 | -2.9 [-6.0, -1.0], p = 0.002 |
| loo | R0 | all | 876 | 278 | 38.1 [34.3, 42.4] | 39.5 [35.9, 42.8] | 39.5 [35.9, 42.8] | -1.4 [-4.0, +1.3], p = 0.349 | -1.4 [-4.0, +1.3], p = 0.349 |
| loo | R0 | cell:carve\|row | 225 | 142 | 44.6 [33.6, 52.1] | 45.5 [37.4, 53.2] | 45.5 [37.4, 53.2] | -0.9 [-8.7, +4.9], p = 0.672 | -0.9 [-8.7, +4.9], p = 0.672 |
| loo | R0 | cell:carve\|shipped rule | 395 | 176 | 39.7 [34.4, 43.9] | 39.3 [34.2, 43.9] | 39.3 [34.2, 43.9] | +0.4 [-0.4, +1.3], p = 0.480 | +0.4 [-0.4, +1.3], p = 0.480 |
| loo | R0 | cell:plane\|row | 95 | 56 | 31.9 [25.0, 49.3] | 28.2 [22.5, 36.3] | 28.2 [22.5, 36.3] | +3.7 [-3.5, +19.2], p = 0.430 | +3.7 [-3.5, +19.2], p = 0.430 |
| loo | R0 | cell:plane\|shipped rule | 161 | 66 | 31.0 [24.3, 40.0] | 38.6 [32.8, 47.2] | 38.6 [32.8, 47.2] | -7.6 [-15.3, +0.5], p = 0.060 | -7.6 [-15.3, +0.5], p = 0.060 |
| loo | R0 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 177 | 122 | 46.7 [36.9, 52.6] | 50.9 [42.8, 63.8] | 50.9 [42.8, 63.8] | -4.2 [-12.2, -1.0], p = 0.018 | -4.2 [-12.2, -1.0], p = 0.018 |
| loo | R0 | stratum:test_heldout_102 | 699 | 258 | 36.1 [32.2, 41.0] | 37.1 [33.2, 40.2] | 37.1 [33.2, 40.2] | -1.1 [-3.4, +2.4], p = 0.710 | -1.1 [-3.4, +2.4], p = 0.710 |
| loo | R0 | cpg:agree | 854 | 278 | 39.2 [34.5, 43.0] | 40.3 [37.0, 43.5] | 40.3 [37.0, 43.5] | -1.1 [-4.1, +1.3], p = 0.346 | -1.1 [-4.1, +1.3], p = 0.346 |
| loo | T2C1 | all | 876 | 278 | 34.4 [30.9, 38.1] | 39.5 [35.9, 42.8] | 39.0 [35.7, 42.1] | -5.1 [-8.0, -2.1], p = 0.000 | -4.6 [-7.4, -1.9], p = 0.000 |
| loo | T2C1 | cell:carve\|row | 225 | 142 | 36.3 [26.4, 43.5] | 45.5 [37.4, 53.2] | 42.5 [34.4, 59.0] | -9.1 [-17.9, -3.1], p = 0.003 | -6.1 [-19.9, -1.1], p = 0.022 |
| loo | T2C1 | cell:carve\|shipped rule | 395 | 176 | 37.4 [31.5, 41.7] | 39.3 [34.2, 43.9] | 37.2 [30.9, 41.7] | -1.9 [-5.9, +0.3], p = 0.080 | +0.2 [-0.0, +1.8], p = 0.457 |
| loo | T2C1 | cell:plane\|row | 95 | 56 | 23.0 [20.1, 39.9] | 28.2 [22.5, 36.3] | 35.5 [26.4, 51.5] | -5.2 [-8.3, +9.1], p = 0.457 | -12.5 [-24.4, -1.0], p = 0.031 |
| loo | T2C1 | cell:plane\|shipped rule | 161 | 66 | 31.7 [25.3, 41.2] | 38.6 [32.8, 47.2] | 40.5 [36.5, 51.1] | -6.8 [-12.8, -0.3], p = 0.040 | -8.8 [-17.0, -2.5], p = 0.017 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 177 | 122 | 42.0 [32.3, 52.4] | 50.9 [42.8, 63.8] | 47.0 [40.0, 60.2] | -8.8 [-17.1, -2.1], p = 0.008 | -4.9 [-12.7, +0.3], p = 0.059 |
| loo | T2C1 | stratum:test_heldout_102 | 699 | 258 | 32.6 [28.9, 37.2] | 37.1 [33.2, 40.2] | 36.8 [32.5, 40.4] | -4.5 [-7.1, -0.8], p = 0.008 | -4.1 [-7.1, -1.0], p = 0.005 |
| loo | T2C1 | cpg:agree | 854 | 278 | 34.9 [31.1, 38.6] | 40.3 [37.0, 43.5] | 39.8 [36.7, 43.5] | -5.4 [-8.3, -2.3], p = 0.000 | -5.0 [-7.7, -2.1], p = 0.000 |

**Calories per plate, median absolute error in percent over the calorie-population plates** (the line is applied to the found items of the subset, the other kept items stay at path K; `readout_plates.csv`):

| line | volume | subset | found items | plates | line: median error % | chain's own | path K | line minus own | line minus path K |
|---|---|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 1203 | 98 | 19.4 [16.3, 23.3] | 20.3 [16.6, 24.6] | 20.3 [16.6, 24.6] | -0.8 [-4.3, +2.6], p = 0.696 | -0.8 [-4.3, +2.6], p = 0.696 |
| v2 | R0 | cell:carve\|row | 221 | 28 | 18.9 [8.7, 29.4] | 19.2 [10.4, 33.5] | 19.2 [10.4, 33.5] | -0.3 [-8.2, +0.3], p = 0.528 | -0.3 [-8.2, +0.3], p = 0.528 |
| v2 | R0 | cell:carve\|shipped rule | 634 | 71 | 21.8 [17.0, 30.4] | 21.8 [17.0, 29.1] | 21.8 [17.0, 29.1] | -0.0 [-0.0, +3.8], p = 0.815 | -0.0 [-0.0, +3.8], p = 0.815 |
| v2 | R0 | cell:plane\|row | 85 | 14 | 14.9 [4.3, 19.8] | 13.7 [5.6, 20.9] | 13.7 [5.6, 20.9] | +1.3 [-2.2, +3.8], p = 0.983 | +1.3 [-2.2, +3.8], p = 0.983 |
| v2 | R0 | cell:plane\|shipped rule | 262 | 27 | 15.9 [12.4, 23.3] | 16.3 [8.6, 26.7] | 16.3 [8.6, 26.7] | -0.4 [-10.8, +8.7], p = 0.978 | -0.4 [-10.8, +8.7], p = 0.978 |
| v2 | R0 | cell:not priced | 1 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 43 | 17.5 [12.9, 23.9] | 17.3 [13.6, 24.6] | 17.3 [13.6, 24.6] | +0.2 [-5.1, +3.0], p = 0.888 | +0.2 [-5.1, +3.0], p = 0.888 |
| v2 | R0 | stratum:test_heldout_102 | 811 | 98 | 20.2 [16.6, 23.9] | 20.3 [16.6, 24.6] | 20.3 [16.6, 24.6] | -0.1 [-3.7, +2.9], p = 0.833 | -0.1 [-3.7, +2.9], p = 0.833 |
| v2 | T2C1 | all | 1203 | 98 | 19.0 [16.0, 23.4] | 20.3 [16.6, 24.6] | 19.1 [15.2, 24.7] | -1.2 [-4.4, +2.6], p = 0.750 | -0.1 [-3.9, +2.4], p = 0.734 |
| v2 | T2C1 | cell:carve\|row | 222 | 28 | 18.9 [9.2, 31.0] | 19.2 [10.4, 33.5] | 19.8 [10.9, 31.1] | -0.3 [-9.1, +6.9], p = 0.777 | -0.8 [-3.3, +0.3], p = 0.528 |
| v2 | T2C1 | cell:carve\|shipped rule | 634 | 71 | 21.1 [16.6, 26.1] | 21.8 [17.0, 29.1] | 21.1 [16.6, 25.2] | -0.7 [-5.2, +3.8], p = 0.895 | +0.0 [-0.9, +1.2], p = 0.913 |
| v2 | T2C1 | cell:plane\|row | 85 | 14 | 11.8 [3.9, 25.1] | 13.7 [5.6, 20.9] | 12.2 [4.5, 23.6] | -1.9 [-5.5, +8.5], p = 0.957 | -0.4 [-1.0, +5.0], p = 0.922 |
| v2 | T2C1 | cell:plane\|shipped rule | 262 | 27 | 16.8 [12.5, 21.1] | 16.3 [8.6, 26.7] | 13.7 [7.1, 31.7] | +0.6 [-8.0, +7.5], p = 0.741 | +3.1 [-13.7, +9.4], p = 0.652 |
| v2 | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 43 | 17.6 [11.7, 24.4] | 17.3 [13.6, 24.6] | 17.7 [11.5, 26.1] | +0.3 [-7.1, +5.8], p = 0.647 | -0.1 [-2.4, +3.8], p = 0.890 |
| v2 | T2C1 | stratum:test_heldout_102 | 811 | 98 | 18.6 [15.7, 24.0] | 20.3 [16.6, 24.6] | 19.1 [15.2, 24.7] | -1.6 [-4.5, +2.7], p = 0.710 | -0.5 [-4.0, +2.3], p = 0.652 |
| loo | R0 | all | 1203 | 98 | 18.3 [15.7, 22.3] | 20.3 [16.6, 24.6] | 20.3 [16.6, 24.6] | -2.0 [-5.2, +1.6], p = 0.354 | -2.0 [-5.2, +1.6], p = 0.354 |
| loo | R0 | cell:carve\|row | 331 | 54 | 18.1 [11.9, 31.9] | 21.9 [14.5, 31.6] | 21.9 [14.5, 31.6] | -3.8 [-8.1, +2.8], p = 0.395 | -3.8 [-8.1, +2.8], p = 0.395 |
| loo | R0 | cell:carve\|shipped rule | 524 | 65 | 21.8 [16.8, 29.1] | 21.8 [16.8, 29.1] | 21.8 [16.8, 29.1] | -0.0 [-0.0, +0.0], p = 0.756 | -0.0 [-0.0, +0.0], p = 0.756 |
| loo | R0 | cell:plane\|row | 134 | 22 | 17.0 [6.4, 23.9] | 12.1 [6.7, 20.9] | 12.1 [6.7, 20.9] | +4.9 [-4.9, +11.0], p = 0.444 | +4.9 [-4.9, +11.0], p = 0.444 |
| loo | R0 | cell:plane\|shipped rule | 213 | 24 | 15.8 [11.0, 25.2] | 18.2 [9.6, 27.9] | 18.2 [9.6, 27.9] | -2.5 [-11.6, +7.6], p = 0.751 | -2.5 [-11.6, +7.6], p = 0.751 |
| loo | R0 | cell:not priced | 1 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | R0 | stratum:test_in_v2_33 | 392 | 43 | 17.5 [14.8, 23.9] | 17.3 [13.6, 24.6] | 17.3 [13.6, 24.6] | +0.2 [-5.3, +3.0], p = 0.900 | +0.2 [-5.3, +3.0], p = 0.900 |
| loo | R0 | stratum:test_heldout_102 | 811 | 98 | 18.9 [16.6, 23.9] | 20.3 [16.6, 24.6] | 20.3 [16.6, 24.6] | -1.3 [-4.5, +2.6], p = 0.613 | -1.3 [-4.5, +2.6], p = 0.613 |
| loo | T2C1 | all | 1203 | 98 | 18.9 [15.1, 24.0] | 20.3 [16.6, 24.6] | 19.1 [15.2, 24.7] | -1.4 [-4.7, +3.0], p = 0.679 | -0.2 [-4.0, +2.9], p = 0.715 |
| loo | T2C1 | cell:carve\|row | 332 | 54 | 21.3 [13.2, 30.3] | 21.9 [14.5, 31.6] | 21.1 [15.3, 27.3] | -0.7 [-6.0, +4.5], p = 0.613 | +0.1 [-4.9, +5.1], p = 0.801 |
| loo | T2C1 | cell:carve\|shipped rule | 524 | 65 | 20.5 [15.4, 26.1] | 21.8 [16.8, 29.1] | 20.5 [15.2, 26.1] | -1.2 [-5.5, +3.8], p = 0.731 | +0.0 [-1.1, +0.0], p = 0.705 |
| loo | T2C1 | cell:plane\|row | 134 | 22 | 11.4 [5.2, 23.6] | 12.1 [6.7, 20.9] | 10.4 [4.7, 24.5] | -0.7 [-4.7, +9.6], p = 0.905 | +1.0 [-5.8, +9.3], p = 0.636 |
| loo | T2C1 | cell:plane\|shipped rule | 213 | 24 | 20.8 [6.2, 25.3] | 18.2 [9.6, 27.9] | 18.1 [7.1, 33.0] | +2.6 [-7.9, +7.9], p = 0.823 | +2.8 [-11.8, +11.0], p = 0.999 |
| loo | T2C1 | cell:not priced | 0 | 0 | - [-, -] | - [-, -] | - [-, -] | - [-, -] | - [-, -] |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 43 | 17.8 [11.6, 24.0] | 17.3 [13.6, 24.6] | 17.7 [11.5, 26.1] | +0.5 [-7.1, +5.2], p = 0.794 | +0.1 [-2.4, +4.1], p = 0.886 |
| loo | T2C1 | stratum:test_heldout_102 | 811 | 98 | 19.8 [15.0, 24.7] | 20.3 [16.6, 24.6] | 19.1 [15.2, 24.7] | -0.5 [-4.7, +3.6], p = 0.819 | +0.7 [-3.7, +3.5], p = 0.849 |

**Calories per gram, the line against the chain's own** (`readout_cpg.csv`):

| line | volume | subset | n_found | n_priced | n_comparable | n_differ | n_agree |
|---|---|---|---|---|---|---|---|
| v2 | R0 | all | 1203 | 1202 | 1202 | 32 | 1170 |
| v2 | R0 | cell:carve\|row | 221 | 221 | 221 | 0 | 221 |
| v2 | R0 | cell:carve\|shipped rule | 634 | 634 | 634 | 23 | 611 |
| v2 | R0 | cell:plane\|row | 85 | 85 | 85 | 0 | 85 |
| v2 | R0 | cell:plane\|shipped rule | 262 | 262 | 262 | 9 | 253 |
| v2 | R0 | cell:not priced | 1 | 0 | 0 | 0 | 0 |
| v2 | R0 | stratum:test_in_v2_33 | 392 | 391 | 391 | 9 | 382 |
| v2 | R0 | stratum:test_heldout_102 | 811 | 811 | 811 | 23 | 788 |
| v2 | T2C1 | all | 1203 | 1203 | 1202 | 32 | 1170 |
| v2 | T2C1 | cell:carve\|row | 222 | 222 | 221 | 0 | 221 |
| v2 | T2C1 | cell:carve\|shipped rule | 634 | 634 | 634 | 23 | 611 |
| v2 | T2C1 | cell:plane\|row | 85 | 85 | 85 | 0 | 85 |
| v2 | T2C1 | cell:plane\|shipped rule | 262 | 262 | 262 | 9 | 253 |
| v2 | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| v2 | T2C1 | stratum:test_in_v2_33 | 392 | 392 | 391 | 9 | 382 |
| v2 | T2C1 | stratum:test_heldout_102 | 811 | 811 | 811 | 23 | 788 |
| loo | R0 | all | 1203 | 1202 | 1202 | 32 | 1170 |
| loo | R0 | cell:carve\|row | 331 | 331 | 331 | 7 | 324 |
| loo | R0 | cell:carve\|shipped rule | 524 | 524 | 524 | 16 | 508 |
| loo | R0 | cell:plane\|row | 134 | 134 | 134 | 2 | 132 |
| loo | R0 | cell:plane\|shipped rule | 213 | 213 | 213 | 7 | 206 |
| loo | R0 | cell:not priced | 1 | 0 | 0 | 0 | 0 |
| loo | R0 | stratum:test_in_v2_33 | 392 | 391 | 391 | 9 | 382 |
| loo | R0 | stratum:test_heldout_102 | 811 | 811 | 811 | 23 | 788 |
| loo | T2C1 | all | 1203 | 1203 | 1202 | 32 | 1170 |
| loo | T2C1 | cell:carve\|row | 332 | 332 | 331 | 7 | 324 |
| loo | T2C1 | cell:carve\|shipped rule | 524 | 524 | 524 | 16 | 508 |
| loo | T2C1 | cell:plane\|row | 134 | 134 | 134 | 2 | 132 |
| loo | T2C1 | cell:plane\|shipped rule | 213 | 213 | 213 | 7 | 206 |
| loo | T2C1 | cell:not priced | 0 | 0 | 0 | 0 | 0 |
| loo | T2C1 | stratum:test_in_v2_33 | 392 | 392 | 391 | 9 | 382 |
| loo | T2C1 | stratum:test_heldout_102 | 811 | 811 | 811 | 23 | 788 |

**Tally of the rule column against the true category** (`readout_tally.csv`; the detail by row is `readout_tally_detail.csv`):

| line | volume | stratum | row of the true category | row of another category | shipped rule | not priced |
|---|---|---|---|---|---|---|
| loo | R0 | all | 332 | 133 | 737 | 1 |
| loo | R0 | test_heldout_102 | 203 | 81 | 527 | 0 |
| loo | R0 | test_in_v2_33 | 129 | 52 | 210 | 1 |
| loo | T2C1 | all | 333 | 133 | 737 | 0 |
| loo | T2C1 | test_heldout_102 | 203 | 81 | 527 | 0 |
| loo | T2C1 | test_in_v2_33 | 130 | 52 | 210 | 0 |
| v2 | R0 | all | 197 | 109 | 896 | 1 |
| v2 | R0 | test_heldout_102 | 68 | 66 | 677 | 0 |
| v2 | R0 | test_in_v2_33 | 129 | 43 | 219 | 1 |
| v2 | T2C1 | all | 198 | 109 | 896 | 0 |
| v2 | T2C1 | test_heldout_102 | 68 | 66 | 677 | 0 |
| v2 | T2C1 | test_in_v2_33 | 130 | 43 | 219 | 0 |

<!-- end: ro_all_v3b_nom -->

## 3. The parallel session's expectations against what came out

The file is the parallel session's `s18_dev_expectations.md` (outside this repository), sha256 `02288268d08aa1ae8254f545b8b089df48d1262269c3eb047972202cd0f3356d`, recorded before the first line was run on a real row and checked again before this section was generated. Rules of this section, fixed before any verdict was looked at: a statement is **held** only if its condition holds on every root and step to which it applies (the cells show each combination); one failing combination makes it **failed**; "includes 0" is tested on the exact interval, not on the printed one; "both lines" is `v2` and `loo`; the bulk-rule kinds are every stored kind other than single; for the mass ratios and the error changes of E4b and E4c, which are not read-outs of the specification, the ratio is the line's mass over the chain's mass per found item with a chain mass above 0, on R0's volume, and the error change is the median error of the line minus the median error of the chain's own mass on the read-out population; where the file leaves a reading open the stricter one is used and written in the cell; E10 has no expectation. The table is generated by `pipeline/eval/c2_s18_report.py` from the files of `results/s18/`.

<!-- block: expectations -->
Held: E2, E4a, E9. Failed: E1, E3a, E3b, E3c, E4, E4b, E4c, E5, E6a, E6b, E7, E8. No expectation: E10.

| id | read-out | expectation (quoted from the file) | what came out, per root and step | held or failed |
|---|---|---|---|---|
| E1 | identity gate (rule shipped rule, gate path carve, kind not topping, volume `v_stock`) | no item beyond 1e-6 relative, on both sets, PROVIDED the chain's stored kind of the item is the kind that follows from its name alone (see the note under the table); the count of found items whose stored kind differs from the name's kind: 0 (70 %) | fit val: held: 0 items beyond 1e-6; stored kind differs from the kind of the name on 0<br>fit main: FAILED: 0 items beyond 1e-6; stored kind differs from the kind of the name on 1<br>fit v3b_nom: FAILED: 0 items beyond 1e-6; stored kind differs from the kind of the name on 1<br>all main: FAILED: 0 items beyond 1e-6; stored kind differs from the kind of the name on 2<br>all v3b_nom: FAILED: 0 items beyond 1e-6; stored kind differs from the kind of the name on 2 | **failed** (held on 1 of 5 root-step combinations) |
| E2 | rows not priced | `invalid volume` only under R0's volume and under 2 % of the found items; none under T2(C1) (floored at 1 mL); `invalid name` none | fit val: held: v2 R0: invalid volume 0 (0.00 %), invalid name 0; v2 T2C1: invalid volume 0 (0.00 %), invalid name 0; loo R0: invalid volume 0 (0.00 %), invalid name 0; loo T2C1: invalid volume 0 (0.00 %), invalid name 0<br>fit main: held: v2 R0: invalid volume 0 (0.00 %), invalid name 0; v2 T2C1: invalid volume 0 (0.00 %), invalid name 0; loo R0: invalid volume 0 (0.00 %), invalid name 0; loo T2C1: invalid volume 0 (0.00 %), invalid name 0<br>fit v3b_nom: held: v2 R0: invalid volume 0 (0.00 %), invalid name 0; v2 T2C1: invalid volume 0 (0.00 %), invalid name 0; loo R0: invalid volume 0 (0.00 %), invalid name 0; loo T2C1: invalid volume 0 (0.00 %), invalid name 0<br>all main: held: v2 R0: invalid volume 3 (0.25 %), invalid name 0; v2 T2C1: invalid volume 0 (0.00 %), invalid name 0; loo R0: invalid volume 3 (0.25 %), invalid name 0; loo T2C1: invalid volume 0 (0.00 %), invalid name 0<br>all v3b_nom: held: v2 R0: invalid volume 1 (0.08 %), invalid name 0; v2 T2C1: invalid volume 0 (0.00 %), invalid name 0; loo R0: invalid volume 1 (0.08 %), invalid name 0; loo T2C1: invalid volume 0 (0.00 %), invalid name 0 | **held** (held on 5 of 5 root-step combinations) |
| E3a | rule tally, `loo`, validation plates | true category's row 20 to 30 % of the priced found items; another category's row 20 to 32 %; shipped rule 43 to 55 % | fit val: FAILED: loo R0: true 29.1 %, other 8.4 %, shipped 62.5 % of 381 priced; loo T2C1: true 29.1 %, other 8.4 %, shipped 62.5 % of 381 priced | **failed** (held on 0 of 1 root-step combinations) |
| E3b | rule tally, `loo`, first sealed set's rows | true category's row 12 to 28 %; shipped rule 45 to 65 % | fit main: FAILED: loo R0: true 24.2 %, other 6.7 %, shipped 69.1 % of 149 priced; loo T2C1: true 24.2 %, other 6.7 %, shipped 69.1 % of 149 priced<br>fit v3b_nom: FAILED: loo R0: true 21.9 %, other 6.2 %, shipped 71.9 % of 146 priced; loo T2C1: true 21.9 %, other 6.2 %, shipped 71.9 % of 146 priced<br>all main: FAILED: loo R0: true 28.4 %, other 12.0 %, shipped 59.6 % of 1204 priced; loo T2C1: true 28.4 %, other 12.1 %, shipped 59.5 % of 1207 priced<br>all v3b_nom: held: loo R0: true 27.6 %, other 11.1 %, shipped 61.3 % of 1202 priced; loo T2C1: true 27.7 %, other 11.1 %, shipped 61.3 % of 1203 priced | **failed** (held on 1 of 4 root-step combinations) |
| E3c | rule tally, `v2` | validation: true category's row at most 5 points below `loo`'s; first sealed set's rows: true category's row 5 to 15 %, shipped rule 55 to 75 % (about 40 % of the 135 objects have a row of their own category in version 2: the 33 in-sample objects and 21 of the 97 scored held-out ones) | fit val: held: R0: true-category share v2 29.1 %, loo 29.1 %; T2C1: true-category share v2 29.1 %, loo 29.1 %<br>fit main: FAILED: v2 R0: true 10.1 %, other 3.4 %, shipped 86.6 % of 149 priced; v2 T2C1: true 10.1 %, other 3.4 %, shipped 86.6 % of 149 priced<br>fit v3b_nom: FAILED: v2 R0: true 8.2 %, other 3.4 %, shipped 88.4 % of 146 priced; v2 T2C1: true 8.2 %, other 3.4 %, shipped 88.4 % of 146 priced<br>all main: FAILED: v2 R0: true 16.9 %, other 9.6 %, shipped 73.4 % of 1204 priced; v2 T2C1: true 17.0 %, other 9.7 %, shipped 73.3 % of 1207 priced<br>all v3b_nom: FAILED: v2 R0: true 16.4 %, other 9.1 %, shipped 74.5 % of 1202 priced; v2 T2C1: true 16.5 %, other 9.1 %, shipped 74.5 % of 1203 priced | **failed** (held on 1 of 5 root-step combinations) |
| E4 | item mass under R0's volume, line minus the chain's own | between -2 and +4, includes 0, both lines, both sets | fit val: held: v2 -0.03 [-2.00, +1.64]; loo +0.31 [-1.68, +1.95]<br>fit main: held: v2 +1.93 [-2.58, +6.14]; loo +1.93 [-2.62, +7.31]<br>fit v3b_nom: held: v2 +3.28 [-1.12, +7.09]; loo +3.17 [-1.14, +8.07]<br>all main: FAILED: v2 +1.54 [+0.00, +3.50]; loo +1.18 [-0.62, +3.51]<br>all v3b_nom: held: v2 -0.29 [-1.50, +1.89]; loo +0.03 [-1.29, +2.21] | **failed** (held on 4 of 5 root-step combinations) |
| E4a | cell carve x shipped rule, R0's volume | exactly 0.0 (the identity) | fit val: held: v2 +1.1e-10; loo +1e-10<br>fit main: held: v2 -5.1e-11; loo +1.4e-10<br>fit v3b_nom: held: v2 +2.5e-11; loo +5.6e-11<br>all main: held: v2 -3.2e-11; loo -5.3e-11<br>all v3b_nom: held: v2 +1.8e-10; loo -2.8e-10 | **held** (held on 5 of 5 root-step combinations) |
| E4b | cell plane x shipped rule, R0's volume | mass ratio line / chain: median 0.78 to 0.85 for the bulk-rule kinds (1 / 1.227), 1.00 to 1.08 for kind single (1.28 / 1.227); the cell's item error worse for the bulk-rule kinds (0 to +10), better for kind single (-10 to -5) where the cell has items | fit val: FAILED: v2 plane\|shipped rule bulk: n 54, ratio 0.833, error change +9.3 (n 45); loo plane\|shipped rule bulk: n 54, ratio 0.833, error change +9.3 (n 45); v2 plane\|shipped rule single: n 4, ratio 1.096, error change -7.7 (n 3); loo plane\|shipped rule single: n 4, ratio 1.096, error change -7.7 (n 3)<br>fit main: held: v2 plane\|shipped rule bulk: n 40, ratio 0.818, error change +5.9 (n 36); loo plane\|shipped rule bulk: n 30, ratio 0.823, error change +3.2 (n 27)<br>fit v3b_nom: held: v2 plane\|shipped rule bulk: n 49, ratio 0.832, error change +7.9 (n 43); loo plane\|shipped rule bulk: n 38, ratio 0.836, error change +8.5 (n 32)<br>all main: held: v2 plane\|shipped rule bulk: n 204, ratio 0.821, error change +6.9 (n 171); loo plane\|shipped rule bulk: n 155, ratio 0.821, error change +6.7 (n 125); v2 plane\|shipped rule single: n 3, ratio 1.048, error change not available (no item with a usable truth); loo plane\|shipped rule single: n 3, ratio 1.048, error change not available (no item with a usable truth)<br>all v3b_nom: FAILED: v2 plane\|shipped rule bulk: n 257, ratio 0.834, error change +3.5 (n 209); loo plane\|shipped rule bulk: n 208, ratio 0.834, error change -0.8 (n 161); v2 plane\|shipped rule single: n 5, ratio 1.067, error change not available (no item with a usable truth); loo plane\|shipped rule single: n 5, ratio 1.067, error change not available (no item with a usable truth) | **failed** (held on 3 of 5 root-step combinations) |
| E4c | row cells (either path) | mass ratio line / chain: median 1.10 to 1.30 for the bulk-rule kinds on the carve path, 0.95 to 1.05 for kind single | fit val: FAILED: v2 carve\|row bulk: n 33, ratio 1.286; loo carve\|row bulk: n 42, ratio 1.279; v2 carve\|row single: n 63, ratio 1.009; loo carve\|row single: n 63, ratio 1.009; v2 plane\|row single: n 28, ratio 1.086; loo plane\|row single: n 28, ratio 1.088<br>fit main: FAILED: v2 carve\|row bulk: n 8, ratio 1.113; loo carve\|row bulk: n 24, ratio 1.030; v2 carve\|row single: n 6, ratio 0.992; loo carve\|row single: n 6, ratio 0.994; v2 plane\|row single: n 2, ratio 1.093; loo plane\|row single: n 2, ratio 1.092<br>fit v3b_nom: FAILED: v2 carve\|row bulk: n 3, ratio 1.266; loo carve\|row bulk: n 16, ratio 1.464; v2 carve\|row single: n 5, ratio 0.992; loo carve\|row single: n 5, ratio 0.994; v2 plane\|row single: n 2, ratio 1.100; loo plane\|row single: n 2, ratio 1.100<br>all main: FAILED: v2 carve\|row bulk: n 188, ratio 1.550; loo carve\|row bulk: n 306, ratio 1.355; v2 carve\|row single: n 60, ratio 0.992; loo carve\|row single: n 60, ratio 0.996; v2 plane\|row single: n 16, ratio 1.060; loo plane\|row single: n 16, ratio 1.060<br>all v3b_nom: FAILED: v2 carve\|row bulk: n 165, ratio 1.550; loo carve\|row bulk: n 275, ratio 1.355; v2 carve\|row single: n 56, ratio 0.992; loo carve\|row single: n 56, ratio 0.996; v2 plane\|row single: n 15, ratio 1.062; loo plane\|row single: n 15, ratio 1.062 | **failed** (held on 0 of 5 root-step combinations) |
| E5 | item mass under T2(C1)'s volume, line minus the chain's own | between -5 and +1; includes 0; point estimate negative for `loo` (60 %) | fit val: FAILED: v2 +1.00 [-0.51, +3.43]; loo +1.08 [-0.41, +3.52]<br>fit main: FAILED: v2 +1.71 [-4.34, +5.35]; loo +2.03 [-3.69, +5.59]<br>fit v3b_nom: held: v2 -0.36 [-5.22, +4.21]; loo -1.46 [-6.42, +4.04]<br>all main: FAILED: v2 +1.32 [-0.68, +3.50]; loo -0.03 [-2.01, +2.32]<br>all v3b_nom: FAILED: v2 -1.62 [-3.27, +0.75]; loo -2.65 [-4.30, -0.22] | **failed** (held on 1 of 5 root-step combinations) |
| E6a | calories per plate under R0's volume, line minus the chain's own | between -2 and +4, includes 0 | fit val: held: v2 -1.12 [-5.94, +2.46]; loo -0.48 [-5.47, +2.65]<br>fit main: held: v2 -0.57 [-5.92, +4.72]; loo -1.50 [-11.21, +0.11]<br>fit v3b_nom: FAILED: v2 -1.39 [-9.60, +6.40]; loo -4.76 [-10.85, +4.36]<br>all main: held: v2 -0.25 [-3.02, +2.84]; loo -0.46 [-4.42, +2.88]<br>all v3b_nom: held: v2 -0.84 [-4.34, +2.61]; loo -2.00 [-5.16, +1.56] | **failed** (held on 4 of 5 root-step combinations) |
| E6b | calories per plate under T2(C1)'s volume, line minus path K | between -4 and +1, includes 0 ("no resolvable difference per plate"); level on the first sealed set's root `main` between 19 and 24.5 | fit val: held: v2 -2.75 [-6.70, +1.58]; loo -2.69 [-6.65, +1.62]<br>fit main: FAILED: v2 -0.54 [-8.11, +8.28]; loo -1.54 [-7.45, +4.89]; level v2 25.2, loo 24.2<br>fit v3b_nom: held: v2 -1.24 [-11.89, +3.96]; loo -1.75 [-10.18, +3.80]<br>all main: held: v2 +0.67 [-1.75, +3.35]; loo -0.50 [-2.85, +2.81]; level v2 23.8, loo 22.7<br>all v3b_nom: held: v2 -0.06 [-3.88, +2.40]; loo -0.21 [-4.04, +2.88] | **failed** (held on 4 of 5 root-step combinations) |
| E7 | sign of the interaction | (line minus path K) under T2(C1) is lower than (line minus chain) under R0, per plate and per item, for `loo` | fit val: held: plates: loo under T2(C1) minus path K -2.7, under R0 minus own -0.5; items: loo under T2(C1) minus path K -4.6, under R0 minus own -3.1<br>fit main: FAILED: plates: loo under T2(C1) minus path K -1.5, under R0 minus own -1.5; items: loo under T2(C1) minus path K +2.0, under R0 minus own +1.4<br>fit v3b_nom: FAILED: plates: loo under T2(C1) minus path K -1.8, under R0 minus own -4.8; items: loo under T2(C1) minus path K -4.8, under R0 minus own +0.1<br>all main: held: plates: loo under T2(C1) minus path K -0.5, under R0 minus own -0.5; items: loo under T2(C1) minus path K -1.9, under R0 minus own +1.0<br>all v3b_nom: FAILED: plates: loo under T2(C1) minus path K -0.2, under R0 minus own -2.0; items: loo under T2(C1) minus path K -4.6, under R0 minus own -1.4 | **failed** (held on 2 of 5 root-step combinations) |
| E8 | `v2` against `loo` | validation: within 2 points of each other on every read-out; first sealed set's rows: `v2`'s differences nearer 0 than `loo`'s because it changes fewer items | fit val: held: 6 of 6 read-outs; mass R0: \|v2 - loo\| 0.3; mass T2C1: \|v2 - loo\| 0.1; kcal R0: \|v2 - loo\| 1.0; kcal T2C1: \|v2 - loo\| 0.3; plate_kcal R0: \|v2 - loo\| 0.6; plate_kcal T2C1: \|v2 - loo\| 0.1<br>fit main: FAILED: 5 of 6 read-outs; mass R0: \|v2 diff\| 1.9, \|loo diff\| 1.9; mass T2C1: \|v2 diff\| 1.7, \|loo diff\| 2.0; kcal R0: \|v2 diff\| 0.5, \|loo diff\| 1.4; kcal T2C1: \|v2 diff\| 0.3, \|loo diff\| 2.0; plate_kcal R0: \|v2 diff\| 0.6, \|loo diff\| 1.5; plate_kcal T2C1: \|v2 diff\| 0.5, \|loo diff\| 1.5<br>fit v3b_nom: FAILED: 3 of 6 read-outs; mass R0: \|v2 diff\| 3.3, \|loo diff\| 3.2; mass T2C1: \|v2 diff\| 0.4, \|loo diff\| 1.5; kcal R0: \|v2 diff\| 0.6, \|loo diff\| 0.1; kcal T2C1: \|v2 diff\| 6.9, \|loo diff\| 4.8; plate_kcal R0: \|v2 diff\| 1.4, \|loo diff\| 4.8; plate_kcal T2C1: \|v2 diff\| 1.2, \|loo diff\| 1.8<br>all main: FAILED: 3 of 6 read-outs; mass R0: \|v2 diff\| 1.5, \|loo diff\| 1.2; mass T2C1: \|v2 diff\| 1.3, \|loo diff\| 0.0; kcal R0: \|v2 diff\| 0.1, \|loo diff\| 1.0; kcal T2C1: \|v2 diff\| 0.4, \|loo diff\| 1.9; plate_kcal R0: \|v2 diff\| 0.3, \|loo diff\| 0.5; plate_kcal T2C1: \|v2 diff\| 0.7, \|loo diff\| 0.5<br>all v3b_nom: FAILED: 4 of 6 read-outs; mass R0: \|v2 diff\| 0.3, \|loo diff\| 0.0; mass T2C1: \|v2 diff\| 1.6, \|loo diff\| 2.6; kcal R0: \|v2 diff\| 1.7, \|loo diff\| 1.4; kcal T2C1: \|v2 diff\| 3.5, \|loo diff\| 4.6; plate_kcal R0: \|v2 diff\| 0.8, \|loo diff\| 2.0; plate_kcal T2C1: \|v2 diff\| 0.1, \|loo diff\| 0.2 | **failed** (held on 1 of 5 root-step combinations) |
| E9 | strata, first sealed set's rows, `v2` | of the items priced by a table row, the larger part belongs to the 33 in-sample objects | fit main: held: R0: 16 of 20 row-priced items in the 33-object stratum; T2C1: 16 of 20 row-priced items in the 33-object stratum<br>fit v3b_nom: held: R0: 14 of 17 row-priced items in the 33-object stratum; T2C1: 14 of 17 row-priced items in the 33-object stratum<br>all main: held: R0: 179 of 320 row-priced items in the 33-object stratum; T2C1: 181 of 322 row-priced items in the 33-object stratum<br>all v3b_nom: held: R0: 172 of 306 row-priced items in the 33-object stratum; T2C1: 173 of 307 row-priced items in the 33-object stratum | **held** (held on 4 of 4 root-step combinations) |
| E10 | calories per gram, chain against line | no expectation (never compared on plates) | no expectation; the numbers are in sections 2 and 4 | no expectation |
<!-- end: expectations -->

## 4. The table for the benchmark sheet

Per-plate calorie error on the calorie population, for the chain's own calories, path K with T2(C1), the `v2` line on R0's volume and on T2(C1)'s volume, the `loo` line on T2(C1)'s volume, and path E quoted from stage 5. Rows (a) to (e) are the S18 read-outs (`readout_plates.csv`); row (f) is quoted from stage 5's committed read-out (`results/fullplates/kcal/readout5_all.json` for step 2, `results/fullplates/kcal/readout5.json` for step 1). The first table is the one to copy. On the first sealed set's rows row (a) is the published first-scorer number and path K the stage-5 number.

### 4.1 first sealed set, iPhone model, all plates (step 2)

<!-- block: tab_all_main -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

| calories per plate | median absolute error % [95 % interval] | plates |
|---|---|---|
| (a) the chain's own calories | 23.3 [20.7, 28.6] | 98 |
| (b) path K with T2(C1) | 23.2 [18.5, 26.7] | 98 |
| (c) `v2` line on R0's volume | 23.1 [20.7, 28.9] | 98 |
| (d) `v2` line on T2(C1)'s volume | 23.8 [19.4, 27.8] | 98 |
| (e) `loo` line on T2(C1)'s volume | 22.7 [18.9, 26.3] | 98 |
| (f) path E (exact calories per mL), quoted from stage 5 | 7.0 [5.8, 8.2] | 98 |
| (extra) `loo` line on R0's volume | 22.9 [17.9, 28.2] | 98 |

Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.3 [-3.0, +2.8], p = 0.875; v2 T2C1: +0.7 [-1.7, +3.4], p = 0.575; loo R0: -0.5 [-4.4, +2.9], p = 0.673; loo T2C1: -0.5 [-2.9, +2.8], p = 0.962. Intervals that exclude 0: 0 of 4.

Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by +3.27e-11 points and path K with T2(C1) by -4.50e-11 points (the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values (+0.0e+00 and +0.0e+00).
<!-- end: tab_all_main -->

### 4.2 first sealed set, second sensor model, all plates (step 2)

<!-- block: tab_all_v3b_nom -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

| calories per plate | median absolute error % [95 % interval] | plates |
|---|---|---|
| (a) the chain's own calories | 20.3 [16.6, 24.6] | 98 |
| (b) path K with T2(C1) | 19.1 [15.2, 24.7] | 98 |
| (c) `v2` line on R0's volume | 19.4 [16.3, 23.3] | 98 |
| (d) `v2` line on T2(C1)'s volume | 19.0 [16.0, 23.4] | 98 |
| (e) `loo` line on T2(C1)'s volume | 18.9 [15.1, 24.0] | 98 |
| (f) path E (exact calories per mL), quoted from stage 5 | 8.3 [6.2, 9.7] | 98 |
| (extra) `loo` line on R0's volume | 18.3 [15.7, 22.3] | 98 |

Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.8 [-4.3, +2.6], p = 0.696; v2 T2C1: -0.1 [-3.9, +2.4], p = 0.734; loo R0: -2.0 [-5.2, +1.6], p = 0.354; loo T2C1: -0.2 [-4.0, +2.9], p = 0.715. Intervals that exclude 0: 0 of 4.

Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by +1.70e-11 points and path K with T2(C1) by +3.69e-12 points (the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values (+0.0e+00 and +0.0e+00).
<!-- end: tab_all_v3b_nom -->

### 4.3 first sealed set, iPhone model, plates outside the held-out families (step 1)

<!-- block: tab_fit_main -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

| calories per plate | median absolute error % [95 % interval] | plates |
|---|---|---|
| (a) the chain's own calories | 23.8 [20.7, 32.9] | 27 |
| (b) path K with T2(C1) | 25.7 [18.4, 28.1] | 27 |
| (c) `v2` line on R0's volume | 23.2 [20.9, 33.8] | 27 |
| (d) `v2` line on T2(C1)'s volume | 25.2 [15.6, 36.4] | 27 |
| (e) `loo` line on T2(C1)'s volume | 24.2 [16.3, 32.2] | 27 |
| (f) path E (exact calories per mL), quoted from stage 5 | 7.1 [4.6, 11.8] | 27 |
| (extra) `loo` line on R0's volume | 22.3 [11.7, 28.4] | 27 |

Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -0.6 [-5.9, +4.7], p = 0.971; v2 T2C1: -0.5 [-8.1, +8.3], p = 0.839; loo R0: -1.5 [-11.2, +0.1], p = 0.177; loo T2C1: -1.5 [-7.4, +4.9], p = 0.861. Intervals that exclude 0: 0 of 4.

Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by +2.07e-11 points and path K with T2(C1) by +1.69e-11 points (the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values (+0.0e+00 and +0.0e+00).
<!-- end: tab_fit_main -->

### 4.4 first sealed set, second sensor model, plates outside the held-out families (step 1)

<!-- block: tab_fit_v3b_nom -->
Caution: on the first sealed set's rows the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring on 2026-12-06 (read `loo` for the 33).

| calories per plate | median absolute error % [95 % interval] | plates |
|---|---|---|
| (a) the chain's own calories | 21.8 [12.0, 32.2] | 27 |
| (b) path K with T2(C1) | 20.5 [14.0, 36.6] | 27 |
| (c) `v2` line on R0's volume | 20.4 [12.4, 23.9] | 27 |
| (d) `v2` line on T2(C1)'s volume | 19.3 [14.2, 24.7] | 27 |
| (e) `loo` line on T2(C1)'s volume | 18.8 [14.0, 30.2] | 27 |
| (f) path E (exact calories per mL), quoted from stage 5 | 13.0 [8.2, 21.0] | 27 |
| (extra) `loo` line on R0's volume | 17.0 [12.4, 21.8] | 27 |

Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -1.4 [-9.6, +6.4], p = 0.487; v2 T2C1: -1.2 [-11.9, +4.0], p = 0.705; loo R0: -4.8 [-10.9, +4.4], p = 0.179; loo T2C1: -1.8 [-10.2, +3.8], p = 0.552. Intervals that exclude 0: 0 of 4.

Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by +2.85e-11 points and path K with T2(C1) by -8.69e-12 points (the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values (+0.0e+00 and +0.0e+00).
<!-- end: tab_fit_v3b_nom -->

### 4.5 validation plates (step 1)

<!-- block: tab_fit_val -->
Caution: on the validation plates the `v2` line is in-sample at object level (its rows were built from objects that include the development objects); `loo` is the line to read here.

| calories per plate | median absolute error % [95 % interval] | plates |
|---|---|---|
| (a) the chain's own calories | 26.3 [22.7, 32.4] | 55 |
| (b) path K with T2(C1) | 29.3 [20.6, 33.5] | 55 |
| (c) `v2` line on R0's volume | 25.2 [21.6, 34.4] | 55 |
| (d) `v2` line on T2(C1)'s volume | 26.6 [21.0, 32.5] | 55 |
| (e) `loo` line on T2(C1)'s volume | 26.6 [21.0, 32.5] | 55 |
| (f) path E (exact calories per mL), quoted from stage 5 | 4.7 [3.8, 6.5] | 55 |
| (extra) `loo` line on R0's volume | 25.8 [21.3, 34.8] | 55 |

Paired differences on these plates (line minus the chain's own calories on R0's volume, line minus path K on T2(C1)'s volume), v2 R0: -1.1 [-5.9, +2.5], p = 0.636; v2 T2C1: -2.7 [-6.7, +1.6], p = 0.352; loo R0: -0.5 [-5.5, +2.7], p = 0.649; loo T2C1: -2.7 [-6.7, +1.6], p = 0.371. Intervals that exclude 0: 0 of 4.

Cross-check against stage 5's committed medians (path K, same plates): the chain's own calories differ by +1.07e-11 points and path K with T2(C1) by -5.15e-12 points (the intervals use different bootstrap draws, the medians do not); the two lines give the same own and path-K values (+0.0e+00 and +0.0e+00).
<!-- end: tab_fit_val -->

## 5. Limits and the choices the specification leaves open

* **Development rows, not a test.** The first sealed set was scored on the day of its test and has been development data since. `docs/FULL_PLATES_KCAL.md` labels stage 5's second order step the sixth use of these rows; no other document I searched labels a later use. Step 2 of this rehearsal reads the same rows once more (a read-out of two frozen lines and two frozen volumes; nothing is fitted or selected), which is the seventh use by that count. The validation plates are development rows of the project.
* **In-sample objects.** On the validation plates the `v2` line is in-sample at object level, so `loo` is the line to read there. On the first sealed set the stratum of 33 objects is in-sample for `v2`; the stratum of 102 objects was held out until one scoring. The strata of the tables follow the id table, not the name.
* **Simulated scans.** The rows are simulated scans of dataset objects; the real weighed session of the project was cancelled. Nothing here says how the lines behave on real food.
* **Names.** The names are the chain's own names; no oracle name is used, so the table says what the better volume gives with the names the chain finds. Path E (row (f)) is quoted, not recomputed.
* **The interpretation rules of section 3** are the worker's; the cells show every combination so that a reader can apply another rule.
* **What was not checked.** The generator of this document's tables has no unit test of its own; its two cross-checks (the script's own and path-K plate medians against stage 5's committed medians, and the equality of those values between the two lines) are printed under each table of section 4. The deliberate defects of the script do not include a defect of the report generator. The builder's agreement columns for the second sensor model are partial for the reason given in section 1.2.
* **Open choices of the specification (the script's `OPEN_CHOICES`, written into every `gates.json`; choice 6 was decided by the planner).** Besides these: the item says "root main" and "published rows", the rehearsal uses development rows of three roots built from stage 5 and the collect tables; the T2(C1) volume and path K are stage 5's committed functions, not re-implemented; the validation plates were rehearsed because their ids all joined.

<!-- block: choices -->
1. Population of the item read-outs: 'found items that carry both' = true mass and true calories both finite and above 0 (an error is undefined at 0, as in stage 5), not flagged mass_suspect; the plate flag kcal_pop is NOT required for items.
2. An absent value of the chain (mass or calories empty or not finite) counts 0 (M10: 'kcal None counts 0'); path K under R0 is the chain's own calories.
3. A priced row whose line calories are empty (the lookup has no value) takes calories 0 in every read-out and is counted (n_priced_no_kcal); the specification names only invalid name and invalid volume as rows that count 0.
4. Plate read-outs in cells and strata: the line is applied to the found items of the cell only, every other kept item keeps its value of path K; the population is the kcal_pop plates with at least one found item in the cell; 'all' is the whole kcal_pop population.
5. A fifth bucket 'not priced' (rows without a rule of a table row or the shipped rule) lies beside the four cells so that the item counts add up.
6. (iv): calories per gram differ where |c_line - c_chain| > 1e-9 max(|c_line|, |c_chain|); items without a chain mass above 0, a chain calorie value or a priced row are neither 'differ' nor 'agree'; the paired comparison on the agreeing items is the line's calorie error minus (a) the chain's own and (b) path K, as in (i). The tolerance 1e-9 relative is the planner's decision of 2026-12-07 (the first version of this script had 1e-6).
7. (v): the tally covers all found items (not only the read-out population), per line and volume; the row's category is the `category` of the row in the table the line used (the version-2 table for v2, the pack's full table for loo), compared exactly with the `category` of the item's object in the id table. Rows are identified by the `name` field that the rule prints (`melons` is the name of the table key `melon`); the first attempt of the rehearsal, which keyed them by the table key, stopped on the first plural name.
8. The wiring identity is evaluated on each line's own run fed with v_stock; `shipped rule|table:...` of loo counts as rule `shipped rule`; the difference is measured relative to the chain's own mass, inclusive at 1e-6; a non-finite chain mass in the population fails; a population of 0 items stops the run (the identity could not be evaluated).
9. 'Kind not topping' and 'gate path carve' are the item's stored kind and stored gate path (the chain's).
10. Bootstrap: B = 10 000, statistic np.median, clusters = scenes (a plate is a scene), a = the line, b = the comparator (point = median(line) - median(comparator)); in a cell or a stratum the scenes drawn are those that hold at least one item of it.
11. The id-join gate covers found items only (kept items that are no row have no object id and are never given to the lines).
12. `price --line v2` is run without --aliases (the commands of the item have none).
13. `loo` is run on a root only if every object id of its found items is in the id table (one unknown id makes the command refuse the whole call).
14. The chain's own plate value is the sum of the chain's calories over ALL kept items of the plate (M10, the published per-plate value); a missed item adds 0 to the plate's sum and its calories to T.
15. In the plate read-out a found item that the command does not price takes calories 0 (the item's rule: count as calories 0).
16. The planner's second evaluation of the wiring identity (with the kind behind the stored mass volume equal to the kind of the name) is recorded beside the gate as written; the gate that stops the run is the one as written.
17. (iv) and (v) in the cells and strata: the counts of calories-per-gram differences and agreements are given for all items, per cell and per stratum; the tally of the rule column is given for all found items and per stratum (the cells are defined by the rule, so the tally is not split by cell).
<!-- end: choices -->
