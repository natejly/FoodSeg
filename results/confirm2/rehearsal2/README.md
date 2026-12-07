# Rehearsal 2: the arm scorer against the independent recomputation, on development rows (record of milestone 1, PARTIAL, written 2026-12-07 05:25 CST)

STATE: layouts built, both programs run at small size (B = 200, 2 further seeds, family companion 2000 draws; used only to learn the structures and fill the mappings), the mappings filled, `compare` and
`compare-rows` run at small size. The FULL-SIZE runs (B = 10 000, 100 further seeds, 1 000 000 draws) are started as four systemd user units behind `flock /tmp/main_heavy.lock` (r2_arms_A, r2_arms_B,
r2_rec_A, r2_rec_B) and a fifth unit (r2_finish) compares and summarizes when they end. THEIR NUMBERS (counts, wall time, peak memory) ARE NOT IN THIS FILE YET; the next worker fills them from
`finish_summary.txt` (work folder, outside the repository). Every number below is labelled with its size.

## Use of development rows
Only development rows were read: the first sealed set (roots main and v3b_nom, its chain rows under results/confirm/, its replay rows under results/fullplates/stage2/), the validation plates with their two repeat
captures (results/frozen/val, results/valrep/pipe/rep2 and rep3, replay rows of stage2 and stage2r). The first sealed set is development data since its scoring; this rehearsal is one more use of its rows,
INCLUDING those of the 11 held-out families (the hold list results/frozen2/hold_families.txt is given to both programs so that S4 and the strata run). Nothing is fitted or selected here. Nothing of the second sealed set was opened.

## Layouts (built by build_layouts.py from committed files, the local run tree of root main of the first sealed set and the validation run tarball; no program was changed)
* A: roots main and v3b_nom. Run JSON of main = the local copy of the first sealed set's run tree (4 arms x 285 scenes; its hash does NOT equal the committed rows.sha256, so the layout carries its own rows.sha256 over the
  tree it holds); run JSON of v3b_nom SYNTHESIZED from the replay rows (id, name, kind, volume_pipeline_ml = volume_ml = v_stock, footprint, height): for that root the stage-1 comparison of the non-row kept items is vacuous and its calories are empty.
* B: roots main (= the validation plates), rep2, rep3. Run JSON of main from the validation tarball, of rep2 and rep3 synthesized. The three captures do not hold the same plates (95, 93, 93), and `score` REFUSES then ("the captures do not hold the
  same scored items", printed after D5, exit 1, nothing written): the roots are therefore restricted to the 92 plates valid in all three (results/valrep/val_plates_3valid.txt; `scene_list` + `restrict` in the scorer's roots file, `scene_list` in the recomputation's).
  The committed summary.json covers all plates, so the three point estimates that stage 1 reads (absolute.FROZEN1 median_ape, median_signed_found, per_scan_volume_ape) were recomputed from the restricted rows and written into the copies; WITHOUT that both programs
  gave NOT TESTED for all three roots (an accidental planted case: R0 median differs, no failed plate; the two programs agreed on the differences, 0.30081899291595 / 0.03369278107435 / 0.13650329619835). Consequence: the replication rows R1 to R5 of layout B are not comparable
  (the scorer reads the committed 95-plate summary of root main, the recomputation recomputes on 92 plates): a layout artifact, not a difference.
* records: tv.sha256 by eval.c2_threevol.write_record over the copied rows.csv and manifest.json (byte-identical copies, no sealed_mode block: `--allow-development-replay`); stage 1 PASSED for every root of both layouts (smoke runs).

## Mapping files (committed)
* `map_A_small.json`, `map_B_small.json`: the recomputation's name -> path in summary_arms.json, written by `make_mapping.py` (rules by name pattern, a rule fires only if the scorer's path exists; a name without a rule is null and is listed in `unm_A_small.json`, `unm_B_small.json`).
  The full-size mappings have the same rules (finish.sh regenerates them as map_A.json, map_B.json).  Mapped at small size: layout A 1004 of 2433 names, layout B 698 of 3956.
* `rowmap.json`: the 31 columns of the joined rows (key scene, gid): 23 mapped, 8 empty (err_R0, err_CV, err_C2, err_C1, err_T2R0, err_T2C1, err_T2C2: the scorer's joined rows hold no per-arm error column; fb_reason: no counterpart).
* NOT mapped, by group (exact names in the unm_ files): the strata `mesh_in_old_pool.old_pool/other` of S6 (the scorer has one label, "scenes without an old-pool mesh"; which of the two it is cannot be told), D-rows of S8's plate strata, B_eff, n_scenes_part and skipped of every row other than D4, S9 and S14, the first test's
  GTM / ORN arms (the scorer has no absolute estimate for them), the scorer-side vocabulary of stage 1 (PASSED / FALLBACK against PASS / PROCEED), the lists of failed ids, calories (neither side compares D8, D8e, S17 here), non-main roots' S-rows (the scorer's sensitivity rows are those of root main).

## Small-size comparison (B = 200; NOT the registered size; point estimates and counts are independent of B, interval ends and p-values below are not)
* Layout A: compared 1004 (equal 821, different 183, unmapped 1429). Of the 183: 139 are the recomputation's chain-arm quantities against the first scorer's published summary at B = 10 000 (interval ends at B = 200: a small-size artifact, to be re-read at full size), 26 interval ends, 18 others (below).
* Layout B: compared 698 (equal 655, different 43, unmapped 3258). Of the 43: 20 interval ends, 23 others (below).
* Joined rows (compare-rows, layout A, 1209 rows per root, key scene and gid, 23 columns): ALL equal except the column `gate`: 2 cells of main and 6 cells of v3b_nom, exactly the items that were missed (no replay row): recomputation empty, scorer the plate's gate path. Volumes under R0, CV, C2, C1, T2R0, T2C1, T2C2, the fallback flag and both changed flags: equal in every cell.

### Differences with a decision at small size (the first three do not depend on B)
1. S7 (root main, layout A): "plane chosen" stratum n = 279 (recomputation) against 281 (scorer), D1 point 1.72417 against 1.71303; the carve stratum agrees. Cause: the two missed items lie on plane plates; the scorer counts them in their plate's stratum, the recomputation (no replay row, no gate path) drops them. Text, section 5, row S7 of CONFIRM2_PREREG_V6.md (line 204): "by the chain's gate path (carve chosen, plane chosen)": a plate-level or an item-level path; TWO READINGS OF THE TEXT. Deciding development numbers (committed, counts items with a replay row): results/fullplates/stage2/strata2_path.csv unit FIT_main, arm R0: carve 522, plane 173; hold2_path.csv unit HOLD_main: carve 406, plane 108; root main together: carve 928, plane 281 (the recomputation's strata: carve 928 and plane 279 are the whole-root counts of the small run; the scorer's: 928 and 281). The development number agrees with the scorer (281).
2. `compare-rows` of the recomputation CRASHES when a differing cell's example holds NaN (ValueError: Out of range float values are not JSON compliant: nan; reproduced: the `gate` difference of the missed items). DEFECT OF THE RECOMPUTATION (c2_recompute.py, compare_rows: examples are re-loaded with json.loads and the report is dumped with allow_nan=False). Work-around used here: prep_rows.py writes copies with the empty cells as '<none>' / -1.
3. HA5 label on layout A (no repeat root listed): recomputation "NOT COMPUTED (the three captures ...)", scorer "NOT TESTED"; capture recommendation None against False. The registered words are NOT TESTED (8.4: no replay of rep2 or rep3 -> HA5 NOT TESTED with p = 1; the next worker quotes the sentence): DEFECT OF THE RECOMPUTATION (wording), classification to be confirmed against 8.4.
4. Layout B: HA3 p = 1.0 (recomputation) against None (scorer, whose p_used is the 1 inside the Holm family): a mapping detail (map p_raw to p_used when p is None), not a difference of value. `test.ship.blocked_by` and the ship decision differ only in WORDING ("F2 of T2C1" against "flag 2 of T2(C1) (cannot ...)", "NOT DECIDED (FROZEN-1 stays)" against "not decided"): vocabulary of two programs, same decision.
5. median_r0_absdiff 1.2e-14 (recomputation) against 0.0 (scorer): rounding; the comparison tolerance (relative 1e-9 of a number that is zero) flags it: a tool artifact, neither program is wrong.
6. Layout A, R2 to R5 p-values and layout B, R1 to R5: the scorer takes the replication rows from the published first-scorer summary of root main (B = 10 000), the recomputation recomputes them at B = 200: small-size artifact in A (re-read at full size); layout artifact in B (see above).
7. H1-F B: 2000 (recomputation, my small parameter) against 20 000 (scorer: 100 x B): artifact of the small run.

## Times and memory
Full-size `score` per layout: PENDING (files time_score_A.txt, time_score_B.txt in the work folder, /usr/bin/time -v inside the flock; also time_identity_*, time_rec_*). Stage 1 (identity) alone, smoke run: 0.6 s and 92 MB for layout A, 0.6 s and 83 MB for layout B.

## Files
build_layouts.py (builds both layouts), run_unit.sh (one unit: arms = identity + score + tables, rec = compute), make_mapping.py, prep_rows.py, rowmap.json, finish.sh and finish_summary.py (wait for the units, then map, compare, compare rows, summarize), build_report.json, map_*_small.json, unm_*_small.json.
