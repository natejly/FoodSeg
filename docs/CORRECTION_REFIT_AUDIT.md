# Audit of the correction refit study (corraudit)

Independent adversarial audit of `docs/CORRECTION_REFIT.md` (corrfit), 2026-12-03, MAIN/corraudit. CPU only, local; nothing new was fitted or selected on the
held-out split; the segbench TEST scenes were not used. Scripts `pipeline/eval/corrfit_audit_*.py`, outputs `results/corrfit_audit/`. Every number below comes
from a file in `results/corrfit/` (the study) or `results/corrfit_audit/` (this audit); the file is named next to it.

## Summary (what can be quoted)

1. Quotable, pre-registered: on held-out unseen categories (GT masks, oracle names) the rule-selected `small_gbm` gives mean / median per-item APE 17.2 / 15.1 % vs 24.7 / 20.7 % with no correction (d mean -7.5 pp; CI by scene [-9.8, -5.3], by category [-11.3, -3.2], by family [-9.4, -0.4]); a single global bias does the same (17.2 / 14.2).
2. The recipe refit's 9.7 % is not a clean estimate: it is the best of 6 model families looked at on held-out after the rule had picked another model, 99 % of its gain comes from two of the six held-out families (Gyoza 62 %), and its family-clustered CI vs none includes 0 (-14.9 [-21.4, +0.3]).
3. Across 27 train+val categories (leave-one-category-out, same hyper-parameters) the refit is no better than one global bias (mean 14.2 vs 15.3, d -1.1 [-3.1, +1.1]; median 12.0 vs 11.2, worse). It is also not clearly better than itself trained on permuted labels. `small_gbm` is the best model there (12.7 / 9.4; d vs global bias -2.6 [-3.6, -1.6]). Over all 36 categories, each predicted out of category: no correction 20.1 / 14.8, global bias 15.8 / 11.7, small_gbm 13.8 / 10.4, refit 13.9 / 12.0.
4. Caveats: synthetic renders, GT masks and oracle names only; `small_gbm`, `bias_kind`, `small_ridge` and `bias_dish` take GT generator labels (shape kind, container) as inputs, and half of small_gbm's edge over the global bias is those labels; true volume is almost fixed per mesh, so the held-out set has about 3 effective families; every correction shrinks categories that were already measured well (the refit hurts 9 of 27 categories, and elongated items by +3.7 pp).
5. One experiment would settle the model choice: a single pre-registered scoring on fresh unseen categories, at least 20 new families (poolwide meshes, same generator recipe). It would compare a global bias, small_gbm with predicted (not GT) kind and dish, and the recipe refit, with GT and SAM masks, using paired family-clustered CIs. A cheaper first step is to replay SAM masks on nightgen: the SAM 3 dumps for all 550 scenes already exist (Q7).

| question | verdict | one line |
|---|---|---|
| 1 feature leakage | WEAKENED | No input comes from GT volume or the target. But bias_kind, small_ridge, small_gbm and bias_dish use generator metadata (SPLIT.json shape kind, manifest container); names enter through a density-table kind; mask-quality features are idealised. |
| 2 split integrity | HOLDS | Categories, families, meshes, names and scenes are all disjoint, and no item is dropped. Held-out is 2 families for 84 % of its items (effective 2.8), and nugget_1 / nugget_2 are the same geometry. |
| 3 selection, multiplicity | BROKEN (for the refit headline) | The rule was fixed before any data (verified on the deployed snapshot) and picked small_gbm. 12 fitted model instances from 6 families were scored on held-out, so the refit's 9.7 is post hoc. |
| 4 27-category re-estimate | BROKEN (refit superiority) / HOLDS (a correction helps) | LOCO: refit ≈ global bias. small_gbm beats both. The negative control removes the gain. |
| 5 mean vs median | WEAKENED | Rankings change. With the median, the VAL rule picks bias_kind, and in LOCO the refit falls behind a global bias. Held-out puts the refit first by either metric. |
| 6 subgroups | HOLDS, and wider | Elongated 6.3 -> 13.5 reproduced. That subgroup is 1 mesh, 22 items. In LOCO elongated is +3.7 [+0.5, +6.4]; the refit hurts 9 of 27 categories; the global bias hurts bulky items. |
| 7 GT-mask dependence | NOT TESTABLE | There is no SAM-mask nightgen table. The dumps exist (550, compatible format). An old-scene proxy loses about 2 pp when training on GT masks and deploying on SAM masks. |
| 8 other | WEAKENED | The CI unit is too fine and ignores training-set variance. DEV-40 is mostly training categories. Three doc sentences are inaccurate. 30 numbers spot-checked: all others match. |

## 1. Feature leakage — WEAKENED

**Provenance.** Stage 1 runs `foodscan.run_meal` with GT instance masks and the oracle names (`eval/volseg_run.py:161-167`). run_meal is given only the masks and
`gt/masks/instances.json`, which holds only `name`, `concept_index`, `mean_score` = 1.0 and `gt`. There is no `kind` field, so no kind hint is passed (checked on s910000).
`gt.json` is copied into the work dir (`volseg_run.py:61-62`), but no geometry module reads it. The only GT-file readers in foodscan are `replay_lift.py` and
`boundary_refine.py`'s eval helpers; boundary refinement is off by default (`run_meal.py:362`). The target uses GT only through `rm_match.gt_items`
(`synth_learn/rm_match.py:24-29, 127-133`). No column of the 119 `f_` features is computed from GT volume, the GT mesh, its bounding box, the scale factor, or the target.

**Inputs per model** (the `f_` names are the 119 `corrfit_run.F_COLS`):

| model | inputs | GT / generator-derived inputs |
|---|---|---|
| none | none | - |
| bias_global | none (median of training y) | - |
| bias_kind | `kind` (`corrfit_fit.py:235-258`) | **`kind` = SPLIT.json `shape_kind` of the owned GT mesh** (`corrfit_collect.py:48`, `corrfit_run.py:140`). It is generator metadata, equal to SPLIT.json for 1585 of 1585 rows (`results/corrfit_audit/split.md`). |
| bias_dish | `dish` (`corrfit_fit.py:261`) | **`dish` = manifest `container.kind`** (`corrfit_run.py:141, 169`). The pipeline's own `s_ds_rev` flags only 92 of 269 bowl scenes as curved. |
| two_param | log geometric volume | - |
| small_ridge | 18 `SMALL_FEATURES` + `kind` dummies (`corrfit_fit.py:288-303, 350-354`) | `kind` |
| small_gbm (rule-selected) | 18 `SMALL_FEATURES` (`corrfit_fit.py:59-61`) + `kind` and `dish` one-hots (`corrfit_fit.py:386-392`) | `kind`, `dish` |
| frozen_recipe_refit | every non-constant `f_` column (`corrfit_fit.py:107-116, 429-442`); `name` is excluded and `use_name` is only a tag (`synth_learn/rm_model.py:25-35, 80-83`) | none directly |
| frozen_old | its own 119 columns | none directly |

**Availability at inference with predicted masks and names:**
* Geometry (volumes, carve, hidden, hull, footprint, heights, `d_*`, `hf_*`, `log_v_pipe`): yes, but degraded. With GT masks every boundary is perfect.
* Mask-quality columns: degraded. These are `label_margin`, `agree_fraction`, `s_lift_agree_fraction`, `crop_label_faces`, `n_points`, `s_mev_support_local`, `s_n_items` (the exact true item count under GT masks), and `s_n_dropped` and `mask_score`, which are constant at 0 and 1 here and are dropped from the refit. The refit depends on them: removing them raises LOCO mean APE by +0.8 [+0.1, +1.4] (`loco_pairs.md`).
* Name-derived columns: available from a namer, degraded by naming errors. These are `kind_*` (run_meal kind from the oracle name through `density_table.infer_kind`, `density_table.py:321-339`), `envelope_ratio`, `volume_solid_est_ml`, `mass_volume_ml` (`rm_features.py:25, 227`) and `x_n_same_name` (`rm_features.py:209`).
* Contact / coverage extras `x_*` from `lift.npz` with GT labels: degraded.
* Scene sensing `s_*`: yes.
* `kind` (SPLIT.json shape kind) and `dish` (manifest): **no**. They would need a classifier.

**Names and categories as inputs.** `name` and `category` are not model inputs. A name reaches the models only through the 4-level density-table kind
(pieces / single / solid / pile) and the constants that depend on it. That is how anything generalises to unseen names. The generator's 5-level shape kind
reaches only bias_kind, small_ridge and small_gbm. The SPLIT rule stratified the split by shape kind, so every held-out kind exists in training.

**How much the metadata matters** (LOCO on 27 categories, `loco_pairs.md`): small_gbm with `kind` and `dish` set to a constant gets 14.1 vs 12.7 (+1.4 [+0.3, +2.4]).
Its edge over a global bias falls from -2.6 to -1.2 [-2.2, -0.2]. Removing the name-derived columns does not hurt the refit (12.8, -1.4 [-3.2, +0.3]).

## 2. Split integrity — HOLDS (with a small effective sample)

`results/corrfit_audit/split.md` (`corrfit_audit_split.py`):
* Category, family, mesh, name and scene are all disjoint between train, val and held-out (0 shared values each). Every row's scene split equals its mesh's SPLIT.json split (1585 of 1585). Scene prefixes map one to one: s91/s95 train, s92/s96 val, s93/s97 held-out. No merged family straddles splits. The two local SPLIT.json copies agree on every mesh / split / kind.
* Items: 550 of 550 scenes ok; 1585 GT items, 1585 scored, 1585 kept, 0 unmatched, 0 orphans, 0 dropped (`main_scenes.csv`). The "1585 kept items" are every GT item of every accepted scene. The 1 mL floor removed none, so no filter depends on GT or on model output. In the local manifest sample (176 accepted scenes) the item counts equal the table's. The 16 rejections there are generator QA (`B1_item_item_depth`, `B1_item_item_overlap`) and happen before any volume run.
* Near-duplicate meshes (assets.jsonl: volume, extents, face count): no train/val mesh duplicates a held-out mesh. The nearest twin is Peach vs Apple (distance 0.35, typical 1.00; different meshes). But **Chicken_Nugget nugget_1 and nugget_2 have identical face counts (149328) and volumes equal to 7 significant digits (22.52415 mL)**, so they are the same geometry under two ids. This is inside held-out, so it is not leakage, but held-out has 10 distinct shapes, not 11. The check uses shape descriptors only (the OBJ files are on the cluster).
* Effective size: held-out items come 44 % from the Chicken family (4 categories, 5 meshes, 2 of them identical), 40 % from Gyoza (2 meshes), and 16 % from the other 4 families. The effective number of families is 2.77, and of categories 3.72. Within a mesh the true volume varies only by CV 0.056-0.098 (median 0.086, 29 meshes with at least 5 items; `split.md`), so items of one mesh are near-replicates of one object.
* Caveats outside nightgen: every one of the 56 assets carries the note "object also used to tune single-item (MF3D e2e) constants", so the geometric pipeline was tuned on these same objects. This affects "none" and all models alike. The segbench DEV-40 scenes reuse the same meshes: by name, 64 of 121 items are nightgen TRAIN categories, 21 VAL and 36 held-out. So B.5's DEV-40 row is not an unseen-category test.

## 3. Selection and multiplicity — rule HOLDS, refit headline BROKEN

* **Pre-declaration verified.** The code deployed at 2026-12-03 01:26:57 EST (`$S/corrfit/code/cccf2239`) predates every nightgen row: `$P/corrfit/STATUS.md` says stage 1 started at 01:29 EST, and the first tasks finished at 01:32 EST. That snapshot already contained `corrfit_fit.py` with the same model list, RECIPE hyper-parameters, `SMALL_FEATURES`, `TIE_TOL_PP` = 0.5 and `select_model`. Changes up to the committed version are in the conformal quantile, an edge case of the linear kind dummies, interval bookkeeping, and the **`pooled` recipe, which was added later**. The pre-declared analysis fitted v1 and v2 separately. `corrfit_cond.py` and `corrfit_extra.py` were not in that snapshot. Raw evidence, including the full diff: `results/corrfit_audit/cluster_checks.txt`.
* **What the rule picked** (`fit/*/report.md`, `corraudit heldout.md`). On VAL by mean per-item APE it picked small_gbm 9.66: v1 small_gbm, v2 bias_kind, pooled small_gbm.
* **Scored on held-out**: 12 fitted correction instances plus none and frozen_old. These are the v1 and v2 rule picks, 5 pooled TRAIN fits (bias_global, bias_kind, two_param, small_gbm, refit) and 5 TRAIN+VAL fits of the same families. Sources: `extra.py:84-107`; the cond scorer `corrfit_cond.py:58-62` (7 models x 4 sensing conditions on the v1 held-out rows); and interval and by-kind tables. bias_dish and small_ridge were never scored on held-out.
* **Was the refit defined beforehand?** Yes, as a candidate with fixed hyper-parameters (the stack_sam_v2 recipe, `corrfit_fit.py:56`). It was not tuned on held-out. But it was **not selected**. It is headlined because it won on held-out among 6 families, which is a winner's-curse quantity. `corrfit_extra.py` (which scores all models) was written after the rule's held-out numbers existed: "main fit done" was logged at 11:22 EST, extra was committed at 11:28 EST. The TRAIN+VAL refit that B.8 recommends was chosen with held-out in view, so its 12.9 is post hoc too.
* **Honest reading.**
  * Clean, pre-registered: pooled small_gbm 17.2 [15.9, 18.6] mean / 15.1 [13.4, 17.0] median vs none 24.7 / 20.7; v1 small_gbm 16.9 / 13.5; v2 bias_kind 18.1 / 14.7; frozen_old 20.3 / 16.4.
  * Descriptive, pre-planned in `corrfit_cond.py` but not decisive: refit on held-out v1 rows 9.2.
  * Post hoc: refit 9.7 (pooled), every TRAIN+VAL number including the refit's 12.9, the post hoc CV choice of bias_kind (19.4), the by-kind tables, and the interval coverages of the TRAIN+VAL fits.

## 4. 27-category re-estimate on TRAIN+VAL — refit superiority BROKEN; "a correction helps" HOLDS

`corrfit_audit_loco.py` uses leave-one-category-out on the 1246 TRAIN+VAL items (27 categories, 26 families, 425 scenes). Training rows from scenes that hold a
test-fold item are dropped, as in `corrfit_fit.grouped_folds`. Models and hyper-parameters are the corrfit registry's. Held-out rows are never read (an assert).
Bootstrap B = 2000. Results are in `results/corrfit_audit/loco.md` and `loco_pairs.md`. Leave-one-family-out gives the same numbers to 0.1 pp.

| model | mean [cat CI] | median [cat CI] | macro | d mean vs none [cat] | d mean vs global bias [cat] | d median vs global bias [cat] |
|---|---|---|---|---|---|---|
| none | 18.9 [13.9, 24.2] | 13.5 [10.1, 18.4] | 20.5 | | +3.6 [+1.3, +5.8] | +2.3 [+0.2, +5.4] |
| bias_global | 15.3 [12.0, 19.0] | 11.2 [9.4, 13.8] | 15.9 | -3.6 [-5.8, -1.3] | | |
| bias_kind | 13.8 [11.3, 16.7] | 10.2 [8.7, 12.3] | 14.5 | -5.1 [-8.6, -2.1] | -1.5 [-3.2, -0.0] | -1.0 [-2.2, +0.3] |
| bias_dish | 15.3 [12.2, 18.8] | 11.3 [10.0, 13.7] | 15.7 | -3.6 [-6.1, -0.9] | -0.0 [-0.3, +0.3] | +0.1 [-0.4, +0.8] |
| two_param | 15.5 [12.3, 19.1] | 11.8 [9.9, 14.8] | 15.9 | -3.4 [-6.0, -0.4] | +0.2 [-0.7, +1.3] | +0.7 [-0.6, +2.5] |
| small_ridge | 13.9 [10.8, 17.6] | 11.0 [8.5, 14.3] | 18.1 | -5.0 [-7.9, -1.5] | -1.4 [-2.8, +0.7] | -0.2 [-1.9, +1.9] |
| **small_gbm** | **12.7 [9.7, 16.1]** | **9.4 [7.5, 12.2]** | 14.1 | **-6.2 [-9.1, -3.0]** | **-2.6 [-3.6, -1.6]** | -1.7 [-2.9, -0.3] |
| **frozen_recipe_refit** | **14.2 [11.3, 17.5]** | **12.0 [9.7, 15.2]** | 16.4 | -4.7 [-8.3, -0.9] | **-1.1 [-3.1, +1.1]** | **+0.9 [-1.5, +4.2]** |
| frozen_old (not refit) | 15.7 [12.9, 19.0] | 12.8 [10.8, 15.2] | 18.0 | -3.2 [-6.8, +0.6] | +0.4 [-1.5, +2.4] | +1.6 [-0.2, +3.8] |

* Refit minus small_gbm: +1.5 [-0.1, +3.4] mean, +2.6 [-0.2, +5.7] median, +2.3 [+0.1, +4.3] macro.
* Negative controls, seed-averaged over 3 seeds (`loco_pairs.md`):
  * Permuting the training y globally removes small_gbm's gain: 15.3, same as the global bias, +2.6 [+1.7, +3.3] vs itself. The refit's error rises to 15.9. So no leakage reaches the evaluation.
  * Shuffling the test-fold feature rows costs small_gbm +3.2 and the refit +5.2 (19.4, worse than no correction). The predictions do depend on each item's own features.
  * However, the refit trained on true labels is only marginally better than on globally permuted labels (+1.7 [-0.1, +3.4]). With labels **permuted within each scene** the refit does as well or better (13.5 vs 14.2, -0.7 [-2.3, +0.8]). The item-level structure the refit learns does not transfer across categories; what transfers is scene-level. This contradicts reading the top permutation feature `d_hidden_frac` (measured on VAL, one 6-category draw) as transferable shape knowledge.
* Diagnostics (descriptive only, nothing selected): refit without absolute-size columns 12.8 (-1.4 [-2.6, -0.3] vs refit); refit without name-derived columns 12.8; refit without mask-quality columns 15.0 (+0.8).
* 36 categories, each predicted by a model that never saw it (LOCO on TRAIN+VAL plus the already-scored TRAIN+VAL fit on held-out, `pool36.md`):

  | model | mean / median |
  |---|---|
  | none | 20.1 / 14.8 |
  | bias_global | 15.8 / 11.7 |
  | bias_kind | 15.0 / 11.2 |
  | small_gbm | 13.8 / 10.4 (d vs global bias -2.0 [-3.3, -0.4]) |
  | frozen_recipe_refit | 13.9 / 12.0 (d vs global bias -1.9 [-3.7, +0.2] mean, +0.3 [-1.9, +3.0] median) |
  | frozen_old | 16.6 / 13.6 |

## 5. Mean vs median — WEAKENED

Every row with both metrics is in `heldout.md` (held-out), `loco.md` and `pool36.md`.

Held-out, TRAIN fit, scene CI (`heldout.md`):

| model | mean | median |
|---|---|---|
| none | 24.7 [22.2, 27.3] | 20.7 [17.0, 24.5] |
| bias_global | 17.2 | 14.2 |
| bias_kind | 19.1 | 14.4 |
| two_param | 18.5 | 16.2 |
| small_gbm | 17.2 | 15.1 |
| refit | 9.7 | 8.2 |
| frozen_old | 20.3 | 16.4 |

TRAIN+VAL fit:

| model | mean | median |
|---|---|---|
| bias_global | 17.7 | 14.1 |
| bias_kind | 19.4 | 14.9 |
| two_param | 18.4 | 15.8 |
| small_gbm | 18.0 | 14.0 |
| refit | 12.9 | 11.6 |

Ranking changes:
* Held-out: the refit is first by both metrics. small_gbm ties the global bias on the mean and falls behind bias_global and bias_kind on the median.
* VAL selection: the same pre-declared rule applied to the stored VAL medians selects **bias_kind** (8.66), because small_gbm's 8.28 does not beat it by more than 0.5 pp (`heldout.md`, from `fit/pooled/results.json`).
* LOCO: the refit is 4th of 9 by the mean but 7th by the median, behind even the global bias (11.2), bias_dish and two_param. small_gbm is first by both metrics.

## 6. Subgroups — HOLDS (reproduced) and broader than reported

* Reproduced: with the TRAIN+VAL refit, held-out elongated goes 6.3 -> 13.5 mean (5.0 -> 13.4 median); with the TRAIN fit, 6.3 -> 11.3. The subgroup is **one mesh** (Quickbread, 22 items, 22 scenes, 6.5 % of held-out). The refit's signed error is -11 to -13.5 %: it shrinks an item that was already measured well. Pork_Chop (1 item) is also worse. frozen_old hurts Peach (7.4 -> 21.2).
* Where the held-out gain comes from (`heldout.md`):
  * Refit, TRAIN fit: Gyoza 9.25 of the 14.94 pp (62 %), the Chicken family 5.54 pp (37 %). The 4 other families together contribute +0.16 pp.
  * Refit vs the global bias: Gyoza contributes 4.83 of the 7.5 pp (64 %) and the Chicken family 2.56 pp.
* LOCO strata (`loco.md`, category-clustered):
  * Elongated (4 categories, 47 items): refit +3.7 [+0.5, +6.4] vs none and +7.3 [+3.6, +9.5] vs the global bias; small_gbm -3.5 [-8.5, -0.9].
  * Bulky (6 categories, 111 items): global bias +2.7 [-0.2, +4.0], refit -0.5 [-3.1, +3.3], small_gbm +1.8 [-2.5, +5.3]. No model helps bulky items.
  * Piece (6 categories, 638 items): refit -1.4 [-5.3, +3.3], small_gbm -4.1 [-7.1, -1.1]. On held-out the single piece category (Gyoza) gave the refit -18 to -23 pp (TRAIN+VAL / TRAIN fit), which is not typical.
  * Floret is 2 categories; its CI is not meaningful.
  * Dish: both bowl and plate improve under every correction. No dish stratum is net harmed.
* Categories made worse than no correction (LOCO): refit 9 of 27, holding 346 of 1246 items (Muffin 10.0 -> 18.0, Egg, Tomato, Cake, Sausages, Meatloaf, Cinnamon_Roll, Croissant, Doughnut); small_gbm 7; global bias 6; frozen_old 12. The pattern is the same everywhere: categories whose geometric volume is already close (signed error near 0) get shrunk by 10-18 %.

## 7. Dependence on GT masks — NOT TESTABLE on nightgen

* `results/corrfit` has no SAM-mask nightgen table. The SAM-mask replay option (`corrfit_run.py --masks sam`, commit 8d37ad2a) was used only for the old sam3_lora scenes (`s3dsam_items.csv`, tag `_msam`).
* SAM 3 dumps for all 550 nightgen scenes do exist on the cluster: `$S/heat/ng/dump/ngen/*.npz`, 550 files, finished 2026-12-03 11:43 EST by heat. Their `index` has the same keys as the `single_stock` dumps that the corrfit SAM replay already reads: arm `stock`, generic prompt "single food item", the same SAM 3 weights sha, and oracle names among the prompts (checked on s910000 vs s002000; `results/corrfit_audit/cluster_checks.txt`).
* What is needed:
  1. `corrfit_run --paths --masks sam --dump $S/heat/ng/dump` with list lines `ngen<TAB><scan dir>` for the 550 scenes. This is CPU only: the GT-mask run of the same 550 scenes took 16 array tasks of about 28-29 min each (STATUS walls).
  2. Re-attach the split from `mesh_split`, because `--paths` sets split = `ext` (`corrfit_run.py:186-187`).
  3. Score under the strict rule: missed GT items count 100 %, and merges and orphans are handled. Today's table is matched items only.
  4. Pre-declare and compare, on held-out with SAM masks, GT-mask-trained models vs SAM-mask-retrained models vs none, with family-clustered CIs.
* Proxy (old scenes, not nightgen; `maskshift.md`): scene-grouped 5-fold, scored on SAM-mask rows of unseen scenes.

  | model | mean / median |
  |---|---|
  | none | 52.6 / 27.1 |
  | refit trained on GT-mask rows | 41.5 / 22.1 |
  | refit trained on SAM-mask rows | 39.2 / 21.3 |

  GT-trained minus SAM-trained: +2.3 [-2.1, +6.8] mean. This proxy is not category-disjoint and covers matched items only.

## 8. Other problems

* **CI unit** (WEAKENED). The study's CIs resample scenes, but the claim is about new categories, and items of one mesh are near-replicates. The refit's held-out d vs none, by cluster unit:

  | cluster unit | CI | width |
  |---|---|---|
  | scene | [-17.5, -12.5] | 5 pp |
  | category | [-20.9, -5.5] | 15 pp |
  | family | [-21.4, +0.3] | 22 pp, includes 0 |

  The global bias's family CI also includes 0 ([-10.2, +0.8]); small_gbm's does not ([-9.4, -0.4]). No CI includes training-set variance. Adding VAL's 6 categories moved the refit by +3.2 pp on the same held-out rows (9.7 -> 12.9).
* **Reuse of VAL.** VAL selected small_gbm. The recommended model is the refit, retrained on TRAIN+VAL, with its choice made after held-out was seen. Held-out is therefore spent for that choice, and VAL served both selection and training of the recommended model.
* **Doc vs files.** I spot-checked 30 numbers against `fit/*/report.md`, `fit/pooled/results.json`, `extra/extra.md`, `extra.json`, `cond/cond_pooled.md` and `frozen_check.txt`, and reproduced all held-out means of extra (a)/(b) to 0.01 pp by refitting the same models (`heldout.md`). Checked: B.1 counts and recipes (347 / 203); B.2 every cell, per-scan, per-name, signed and category bootstrap; B.3 small_gbm minus global bias (pooled / v1 / v2), two_param vs refit, variance explained, mean y by split; B.4 learning curves; B.5 DEV-40; B.6 all 20 cells; B.7 coverages; frozen_check. All match except:
  * B.2: the v1 and v2 rows mix two fits. The "selected" column comes from the recipe-specific fits (v1 small_gbm 16.9, v2 bias_kind 18.1); the refit column (9.2, 10.8) comes from the pooled fit (`extra.md`, recipe v1/v2 sections). The doc does not say this.
  * B.6: "the median of every model except the refit gets worse at NP" is wrong for two_param (9.4 -> 8.6, `cond_pooled.md`).
  * B.2 and B.8: "every in-domain refit beats no correction by at least 5 pp" and "per-scan by 7 to 13 pp" have three problems. bias_dish and small_ridge were never scored on held-out. bias_kind's per-scan delta is -6.4. With family clustering, bias_global (+0.8), bias_kind (+0.7) and two_param (+7.4) have CIs that reach above 0. In LOCO the gains of bias_global, two_param and bias_dish are 3.4-3.6 pp.
  * The doc's TEST-29 numbers were compared only to the stored `cond_pooled.md` text. Nothing was computed on TEST scenes.
* **Selection in the coordination log.** "Category-clustered bootstrap keeps refit/small_gbm/global-bias CIs off 0" is true for categories but not for families: refit [-21.4, +0.3], global bias [-10.2, +0.8].
* **Generalisation limits** (from the data, not the code). Nightgen true volumes are near-constant per mesh (CV median 0.086) and span 17.5-266.4 mL overall (`split.md`). Any correction partly learns this dataset's size prior. Removing absolute-size columns does not hurt the refit in LOCO (12.8), so this is not the main mechanism here, but real meals span a wider range.

## Reproduce

```
cd pipeline
OMP_NUM_THREADS=1 nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_heldout.py     # held-out reproduction (frozen models only)
OMP_NUM_THREADS=1 nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_loco.py --workers 5
nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_pairs.py
OMP_NUM_THREADS=1 nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_pool36.py
nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_split.py                          # reads local SPLIT.json / assets.jsonl / manifest copies
OMP_NUM_THREADS=1 nice -n 15 /tmp/cfvenv/bin/python eval/corrfit_audit_maskshift.py
```
Bootstrap seed 0, B = 2000. Negative-control seeds 1000-1002.
