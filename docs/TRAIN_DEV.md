# TRAIN development set: train-split plate scenes, stock capture + low-ring (T2) capture, for the food-name chooser work

Status: section 1 (the plan) written 2026-12-04 by track MAIN/traindev BEFORE any train scene was generated; sections 2-5 are filled when the chains have run (see `/home/nate/data/foodseg_main/traindev/STATUS.md`
for what is running and what a fresh agent does next). Plates only (owner's rule). Simulated scans only (BlenderProc renders of MetaFood3D meshes, LiDAR profile `iphone_v2`; sensor variants `lidar_v3b` nominal and high).
The train split of the food pool is the largest (176 meshes, 35 categories, 34 families) and had never been generated. The next piece of work (a better food-name chooser and user questions, to cut calorie error) needs a
development set with MANY different foods; the validation set (docs/VAL_CAPTURE.md) has 95 scenes but only five families. Generation only here: no pipeline arm is run on these scenes, no accuracy number exists.
These scenes are a DEVELOPMENT set (not sealed). The sealed CONFIRM test is untouched: no file of `results/confirm/sealed/SEAL.json` is edited (checked with `scripts/famm_seal_check.py` before every commit), nothing under `$S/frozen/confirm`,
`$S/confirmcap` or any CONFIRM scene is read or written, the CONFIRM and validation targets of the generation chain are unchanged (closed at their accepted counts).

## 1. Plan (written before generation)

**Target.** 150 accepted train-split plate scenes, chosen for FOOD DIVERSITY, not volume, each with both captures (stock 24 views = the nightgen2 scan; T2 = the same settled scene with 8 extra low-ring frames, 32 frames; docs/LOW_RING.md),
each in two sensor variants (`v3b_nom`, `v3b_high`; docs/LIDAR_SIM_V3.md). The chain accepts scenes until 150 are accepted; scenes in flight at that moment finish and are kept, so the final count can be a few above 150
(the achieved family table is computed from the manifest at the end, section 4).

**What the plan offers.** The 340 planned, unstarted train plate scenes (`results/poolwide/ng2/plateonly/`: s994200-s994369 recipe v1, s995200-s995369 recipe v2; strata mixed / duplicates / lookalike / sparse, 42-43 per recipe and stratum;
`docs/POOL_WIDENING.md` section 10) use 99 of the 176 train meshes (the plate rule `mesh_place.eligible`) and 29 of the 34 train families (1400 items). The other five cannot enter a plate scene under the unchanged placement rules:
Banana (0 of 7 meshes plate-eligible, `results/poolwide/ng2/placeable.json`), Tortilla (0 of 2), Lasagna and Pasta_mixed_dishes (volume above the plate limit, `plateonly/plateability.json`), Omelet (1 of 7 eligible, never drawn in the 340).
29 families is therefore the most the plan can give; no rule was loosened and nothing was re-planned. In the planned queue order (3 train : 1 val after the CONFIRM lines, v1 / v2 alternating) the FIRST 150 train lines already contain all
29 families, but very unevenly: 601 items, Melons 9.0 %, Strawberry 8.8 %, Tofu 8.8 %, Egg 7.3 %, 12 families with at least 20 items, 11 families below 10 items (Bagel 1 item, Pizza 2, Mango 2, Pancake 3, Lobster 3, Pie 3), effective number of families
(exp of the entropy of the item shares) 20.8.

**Rule (plan metadata only; `pipeline/tools/traindev_select.py`, tests `pipeline/tests/test_traindev_select.py`).** Choose 150 of the 340 planned scenes such that (1) 75 are recipe v1 and 75 recipe v2; (2) every recipe x stratum cell has 18 or 19 scenes (the strata keep their 25 % shares);
(3) NO FAMILY has more than 5 % of the items of the chosen scenes (the even share of 29 families is 3.4 %); (4) among those, maximise sum over families of ln(1 + items of the family) plus 0.02 per distinct mesh used. The logarithm is concave, so an item of a rare family
counts more than an item of a frequent one: the optimum gives every family as much as the plan offers up to the cap and takes the surplus from the families the plan draws most. It is solved exactly (mixed-integer program, scipy / HiGHS, status "optimal", gap 1e-6;
checked with the same tool: a cap of 4.5 % is infeasible for this plan (HiGHS: infeasible), 4.8 % is feasible; 5 % is the round value just above). Queue order = the 150 chosen scenes first (the 8 cells in a fixed rotation so that any prefix has both recipes and all strata; inside a cell the scene that keeps every
family's progress closest to the overall progress; all 29 families are present after the first 30 scenes), then the 190 others as a RESERVE that replaces QA rejects, dead scenes and the scenes in flight when the target is reached (same rotation, largest marginal gain first).
Only the order of the train lines of the live queue changes; every line is kept byte for byte (`scripts/bouchet/ng2_trainstart.sh` checks that the new queue is a permutation). `results/traindev/selection.json` holds the choice with its statistics; `python -m tools.traindev_select verify` recomputes them without the solver.

**Result of the rule** (150 scenes, 540 items, 29 families, 92 distinct meshes; largest family share 5.0 % (13 families sit exactly at the cap), smallest family 4 items, effective number of families 25.3 against 20.8, families below 10 items 7 against 11,
families with at least 20 items 16 against 12; items per scene 3.6 against 4.0 (the cap removes crowded scenes of the frequent families); recipes 75 / 75; strata 38 duplicates, 38 lookalike, 38 mixed, 36 sparse). The six families the plan can place in only 4-7 scenes
(Bagel 4, Pizza 6, Pancake 6, Lobster 6, Pie 7, Mango 7 scenes in all 340) keep 4-6 items each; the only fresh train family (Corn dog: no mesh of it was in the old 51-mesh pool) has 15 items.

| family | fresh | items (chosen 150) | share | scenes | meshes | items, first 150 of the planned queue order | share | items in all 340 planned scenes |
|---|---|---|---|---|---|---|---|---|
| Broccoli | no | 27 | 5.0 % | 21 | 5 | 39 | 6.5 % | 112 |
| Carrot | no | 27 | 5.0 % | 21 | 3 | 28 | 4.7 % | 61 |
| Cauliflower | no | 27 | 5.0 % | 25 | 4 | 38 | 6.3 % | 86 |
| Cinnamon_Roll | no | 27 | 5.0 % | 21 | 3 | 23 | 3.8 % | 65 |
| Cookies | no | 27 | 5.0 % | 18 | 5 | 29 | 4.8 % | 70 |
| Egg | no | 27 | 5.0 % | 21 | 3 | 44 | 7.3 % | 105 |
| Melons | no | 27 | 5.0 % | 21 | 6 | 54 | 9.0 % | 118 |
| Muffin | no | 27 | 5.0 % | 24 | 4 | 38 | 6.3 % | 88 |
| Onion | no | 27 | 5.0 % | 22 | 4 | 19 | 3.2 % | 52 |
| Salmon_Grill | no | 27 | 5.0 % | 23 | 4 | 19 | 3.2 % | 53 |
| Sausages | no | 27 | 5.0 % | 24 | 3 | 28 | 4.7 % | 75 |
| Strawberry | no | 27 | 5.0 % | 26 | 3 | 53 | 8.8 % | 107 |
| Tofu | no | 27 | 5.0 % | 24 | 4 | 53 | 8.8 % | 112 |
| Meatloaf | no | 25 | 4.6 % | 18 | 5 | 26 | 4.3 % | 53 |
| Apple | no | 23 | 4.3 % | 23 | 5 | 18 | 3.0 % | 42 |
| Cake | no | 22 | 4.1 % | 22 | 2 | 15 | 2.5 % | 27 |
| Baked_Potato+Sweet Potato | no | 16 | 3.0 % | 15 | 5 | 13 | 2.2 % | 25 |
| Corn dog | yes | 15 | 2.8 % | 15 | 2 | 13 | 2.2 % | 28 |
| Burger | no | 13 | 2.4 % | 13 | 1 | 9 | 1.5 % | 20 |
| Doughnut | no | 13 | 2.4 % | 13 | 3 | 8 | 1.3 % | 20 |
| Breaded_Fish | no | 12 | 2.2 % | 12 | 4 | 7 | 1.2 % | 17 |
| Waffle | no | 11 | 2.0 % | 11 | 2 | 8 | 1.3 % | 15 |
| Croissant | no | 9 | 1.7 % | 9 | 2 | 5 | 0.8 % | 13 |
| Pie | no | 6 | 1.1 % | 6 | 3 | 3 | 0.5 % | 7 |
| Lobster | no | 5 | 0.9 % | 5 | 1 | 3 | 0.5 % | 6 |
| Mango | no | 5 | 0.9 % | 5 | 1 | 2 | 0.3 % | 7 |
| Pancake | no | 5 | 0.9 % | 5 | 2 | 3 | 0.5 % | 6 |
| Pizza | no | 5 | 0.9 % | 5 | 2 | 2 | 0.3 % | 6 |
| Bagel | no | 4 | 0.7 % | 4 | 1 | 1 | 0.2 % | 4 |
| **total** | | **540** | | | 92 | 601 | | 1400 |

(`fresh` = no mesh of the family was in the old 51-mesh pool; columns 3-6 are the chosen 150 scenes; columns 7-8 the first 150 train lines of the planned queue order; the last column all 340 planned scenes. Source: `results/traindev/family_table_plan.md`.)

**Disjointness from CONFIRM and validation (checked from `results/poolwide/v2/SPLIT_v2.json`, script output `results/traindev/split_check.json`).** The split has train 176 meshes / 35 categories / 34 families, val 34 / 7 / 6, held-out (`test`, the CONFIRM pool) 135 / 33 / 27.
Train, val and held-out are pairwise disjoint at the level of meshes, categories and families (all 9 intersections empty; merged families such as Tomato+Tomato_slice are one unit). Every item of every one of the 340 planned scenes is a mesh of the train split and of a train family
(0 exceptions); the generator's own train asset file (`plan/assets_train.jsonl`, 176 ids) contains train meshes only; none of the 29 chosen families is a held-out family (0 of 27) or a family of the val split (0 of 6); the five families of the validation SCENES
(Crab cake, Falafel, Kiwi, Tomato+Tomato_slice, Yeast_bread; `results/valcap/valcap_summary.json`) are all val-split families and none of them is a train family. So the train families are disjoint from the held-out families used by CONFIRM and from the five validation families.

**Budget and space.** About 12 GPU-minutes per generated scene and about 13 per low-ring render (the planning figures of the brief): 150 scenes plus the in-flight overshoot and a few retries, roughly 165 generations and 165 renders, about 69 GPU-hours of the 90 GPU-hour budget;
the capture controller refuses to render, and stops the generation, when the measured total reaches the cap (section 3). Scratch (measured 2026-12-04 15:00 EST: group scratch 1,091 of 10,240 GiB used, 9.0 TiB free; the seven existing trees hold about 204 GiB):
per scene the generation keeps about 25 MB of scan, 15 MB of the nominal variant and about 270 MB of raw render frames (26 files); the capture adds about 34 MB (T2 scan), 2 x 15-33 MB of variants and about 360 MB of T2 raw frames until the variants exist.
For about 165 scenes that is about 50 GB from the generation (of which about 44 GB raw frames) and about 11 GB from the capture, plus 59 GB of T2 raw frames if they are kept: the run adds 60-120 GB, about 1 % of the quota. Raw frames can be dropped once the variants exist
(they are only needed to build another sensor variant without a re-render); the plan keeps them, the commands to drop them are in the STATUS file.

## 2. Generation (to be filled)

## 3. Capture (to be filled)

## 4. Results (to be filled after both chains have finished)

## 5. Not verified / limits (to be filled)
