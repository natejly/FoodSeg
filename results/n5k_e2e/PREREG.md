# Nutrition5k end-to-end plated calorie benchmark: pre-registration

2026-11-30, branch nov-checkpoint. Written and committed before any arm is scored. Code `pipeline/eval/n5k_e2e.py`.
Goal behind the goal: an honest, non-circular number for "dish-level kcal error of the zero-shot pipeline on real plated food", and a decomposition of where the error comes from.

## Data

Nutrition5k (CC BY 4.0), Bouchet only (`~/project_cpsc4900/cpsc4900_njl36/datasets/Nutrition5k`). The overhead RGB-D download needed no fix this session: it had already completed on 2026-10-17 (`imagery/realsense_overhead`, 3,490 dish dirs, 3.0 GB, 3,489 with both `rgb.png` and `depth_raw.png`; the memory note about a failed download is stale). The gsutil destination bug (`n5k_overhead` branch in `scripts/bouchet/download_datasets.sbatch`) therefore is not exercised again. Only the overhead frames and `metadata/` are used; side-angle videos (179 GB, also already on the cluster) are not touched.

Ground truth: `dish_metadata_cafe*.csv`: scale-measured dish mass (g), dish kcal (summed from per-ingredient weights x ingredient kcal/g, so it is the dataset's reference, not calorimetry), ingredient list with per-ingredient grams and kcal.

## Splits (frozen)

Grouped by dish id (one overhead frame per dish id; N5k has no repeated frames).
- TEST = N5k's own `depth_test_ids` (507 dishes, all with overhead RGB-D). List `test_ids.txt`, sha256 `6f7ef81c7225b514da6e4652e2d1584d83111cc84091591b43854541bd56487e`.
- TUNE = 100 dishes drawn with `numpy.random.default_rng(20261130)` from N5k's `depth_train_ids` (2,755 with overhead data). `tune_ids.txt`, sha256 `4571fc62402e35702522e49ad56804e29098fbb1a8c3ae280030db222e44cd5f`. Disjoint from TEST.
- TEST-G = first 250 of a seeded permutation of TEST (same rng stream), `test_g_ids.txt`, sha256 `3ac0651f976a10ddcf8f69c2343b0848db1e5dc00c28f55078b76df625088825`. The GPT arms (B1, B2) are scored on TEST-G for cost reasons (see Budget); B0 and the oracle arms are scored on all 507 and on TEST-G. If budget remains after TEST-G the GPT arms are extended to the other 257 dishes and reported separately.
- Zero-shot: nothing is trained or fitted on N5k. TUNE exists to find adapter bugs and for the sanity check against the literature; no pipeline constant (thresholds, density table, matching level, SAM prompts) is changed on TUNE.

## Arms

All arms: one overhead RGB-D frame, same masks machinery, same volume and mass rules; they differ only in the names (and, for B2, kcal/g).

| arm | names | kcal/g |
|---|---|---|
| **B0** (current zero-shot pipeline, single frame) | Qwen3-VL-8B via `foodscan.naming.name_scan` (the main path's naming call, one view, vLLM) | L1 lookup (`matching` L1, `local_per100g`) |
| **B1** | gpt-6.2-sol on the frame (gpt_naming plated prompt adapted to an overhead dish, detail high, effort medium) | L1 |
| **B2** | as B1 | gpt_assist (`foodscan.gpt_assist.assist`, gpt-6.2-sol; kcal/g and macros only, L1 fallback), one crop per item, the 5 largest items per dish (the rest use L1) |

Oracle / diagnostic arms (use N5k labels; not deployable; they isolate stages):
- **O-N**: names = the dish's true N5k ingredient names (largest true mass first, at most 12 as SAM prompts), all else as B0. Isolates naming (and its effect on masks, density kind and kcal/g).
- **O-mass** (per arm): dish mass := true dish mass; kcal = true mass x the arm's own mass-weighted kcal/g. Remaining error = kcal/g error (naming and the nutrition table).
- **O-kcalg** (per arm): arm's predicted mass x the dish's true kcal/g (true kcal / true mass). Remaining error = mass error (volume, density, mask).
- Combined: O-N + O-mass gives the kcal/g floor with correct names; O-N + O-kcalg gives the mass floor with correct names.

## Pipeline adapted to one overhead frame (all fixed before TUNE is looked at)

- Depth: `depth_raw.png`, 1e-4 m per unit (the README; a few 2019-04 dishes stored in mm are detected by their median, as `eval.nutrition5k.load_depth_m`). N5k publishes no intrinsics. They are derived from the N5k paper's own statement (camera-to-plane 35.9 cm, 5.957e-3 cm^2 per pixel there): f = 465 px, principal point at the image centre, 640x480 (`eval.nutrition5k.F_PX`). Residual intrinsic error is a scale error on volume of order 1-2 %, not assessed further.
- Segmentation (`foodscan.segment`, SAM 3 image model, stock weights): the C1 config. The generic concept is asked as "single food item" at 0.3, name prompts (simplified, <= 12) at their usual thresholds, container (plate, bowl, cup) and clutter classes at 0.3 competing with food by score + prior, `refine_frame` split/naming, `name_generic`, merge none (no same-name merging). Instances under 150 px (about 1 cm^2) are dropped. An instance without name evidence is "food" (generic density and kcal/g, as the pipeline).
- Plane: `fit_support_plane` (seeded `volume.ransac_plane` inside) on a ring 5-25 px outside the union of all food masks, camera looking straight down (`eval.nutrition5k.ring_plane`).
- Volume V1 (PRIMARY, as specified): per item, `volume.height_map_volume` of its eroded-mask points with 0 < height < 15 cm above the plane. This is an envelope volume: it includes the hidden underside, as the orbit pipeline's envelope does.
- Volume V2 (SECONDARY, reported for every arm, flagged as N5k-rig-specific geometry): the earlier `eval.nutrition5k` "container" rule, bowls (rim > 80 mm above the counter) use food height above a fitted bowl surface, plates and off-scale dishes keep V1. Its constants come from the 2026-10 N5k train CV, so it is not a clean zero-shot component; it answers "how much does container-aware volume matter on a single frame".
- Mass: `density_table.estimate_mass(name, kind from name, volume_ml, footprint_cm2, height_mm)` (kind rules + bulk density table); kcal = mass x L1 `local_per100g` (generic fallback for "food"). Per dish: sum over priced items. An item with volume <= 0 is a detection failure and carries no mass (the pipeline's rule).
- Not applied (orbit-specific, single frame cannot): TSDF fusion, carving, multi-view merge, pose refinement, the learned volume correction (`stack_sam_v2.pkl`, trained on orbit run_meal output).

## Endpoints

Primary: dish-level kcal APE, |pred - gt| / gt per dish, median and mean over dishes, B0 on TEST (507). Also reported: dish mass APE; the literature's metric, MAE / mean(GT) (reported for mass and kcal; literature mass numbers are 10.6-18.8 % for in-domain trained models, N5k original 29.4 g / 13.7 %); fraction within 10 % and 20 %; bias (sum pred / sum gt - 1). 95 % CIs: dish-cluster bootstrap, 2000 draws, seed 0; arm comparisons are paired.

Failure convention: a dish with no priced item predicts 0 kcal (APE 100 %) and is counted in the main numbers; the table also gives n_failed and the statistics on non-failed dishes.

Decision language: B1 (B2) "improves" on B0 (B1) only if the paired bootstrap 95 % CI of the difference in mean kcal APE excludes 0; the median difference is reported alongside. No arm is selected on TEST.

## Sanity check (TUNE) and run order

1. TUNE (100): all arms through the harness, then check that O-kcalg dish mass MAE / mean lies in a believable range against the literature (a trained in-domain model gets 11-19 %; a zero-shot density-table pipeline is expected to be worse, the earlier results/n5k README had 43-50 % for plane volume and 26-37 % with oracle names). A number far outside (for example below 10 %, or above 80 %) is treated as a harness bug to hunt before TEST; adapter fixes are allowed before TEST and each is listed in RESULTS.md. Threshold and constant changes are not.
2. TEST once for B0 and O-N (and V2 variants, computed in the same pass). B1 / B2 on TUNE then TEST-G once.

## Budget

OpenAI: gpt-6.2-sol only (never astra or healthcare, `gpt_assist.check_model`), user consented for this research benchmark, public dataset images, key from `.env` on the laptop (the key stored on the cluster has expired); frames and item crops are exported on the cluster as small JPEGs, sent from the laptop, and deleted locally afterwards. Cap $25 at assumed prices of $10 / $40 per MTok in / out (true prices unknown; the same assumption as results/gpt_naming), counted from the API's reported token usage; the assist stops itself at $22. GPU: at most 2 GPU-hours in total (TUNE job + TEST job, SAM 3 + vLLM Qwen3-VL-8B); the user said the track budget is exhausted but to do what is needed. Both reported in RESULTS.md.

## What this will not show (stated in advance)

One overhead RGB-D frame from a fixed rig, not the iPhone orbit scan the product uses; the N5k cafeteria domain (trays, bowls on a scale, three-ish items); volume is an envelope (hidden undersides and bowl interiors are guesses); intrinsics derived from the paper; ground-truth kcal is table-derived; no ground-truth masks exist so mask error is not separated from volume error; the pipeline's bowl handling (container templates) is orbit-side and absent here.

## Amendments (before TEST was run)

1. TUNE run showed the GPT assist costs about $0.020 per item (assumed prices; 132 items, $2.69) and a dish has about 4.5 items, which would put B2 on TEST-G near $23 on top of $7.7 already spent on names. B2 on TEST-G therefore prices only the 3 largest items per dish (the rest use L1). TUNE B2 was run on the first 30 TUNE dishes with 5 items per dish.
2. GPT names (B1) were produced for TUNE and TEST-G only ($4.54 assumed); B1/B2 are not run on the other 257 TEST dishes.
3. Adapter fix (no constant changed): the harness imported open3d at module top, which the vLLM env lacks; made lazy. First TUNE GPU job (35278829) died on it after 1:28.
TUNE sanity check: B0 dish mass MAE/mean 37.5 %, median kcal APE 52.5 % on 100 dishes: inside the believable range (not below 10 %, not above 80 %; earlier plane-volume numbers on N5k were 43-50 % mass). No bug found, so no other change.
4. Scoring: one TEST dish (`dish_1557861216`, also in TEST-G) has ground-truth kcal 0, so its APE is undefined; it is excluded from every arm and listed in the score files (TEST n = 506, TEST-G n = 249). B1 and B2 exist only for TEST-G dishes, so they are scored there only; B0 / O-N are reported on both TEST (506) and TEST-G (249).
