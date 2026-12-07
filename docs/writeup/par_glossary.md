# Glossary of the density, calorie, reconstruction and earlier-study files

Every reader's name used in the `par_*` files, with the internal label in the sources (given once in the files so that rows and documents can be found), one line of meaning and the place where the name is defined. "Chapter" below means a track file of the kit: the density and calorie chapter `docs/writeup/par_calories.md` and the reconstruction chapter `docs/writeup/par_reconstruction.md`; the earlier studies are in `docs/writeup/par_other_studies.md`. Names that come from the other part of the kit are taken from its specification (outside the repository) and from the documents of the tracks; where a definition is not in a document of this branch, the entry says so. The last section lists names that the two chapters use differently or twice.

## Evidence labels and statistical words

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| sealed test | | pre-registered (declared before the data were read) and scored once | both chapters, first section; kit specification, section 3 |
| development | | the plates or objects had been looked at before; selection may have used them | both chapters, first section |
| exploratory | | made after a look at results, with no rule declared beforehand | both chapters, first section |
| family-clustered bootstrap | | 95 % percentile bootstrap that resamples whole food families, 10000 resamples, seed 20261205 | density chapter 2.3; `docs/KCAL_STAGE.md` 0.3 |
| category-clustered bootstrap | | 95 % percentile bootstrap that resamples the 21 food categories, 10000 resamples, seed 20261206 | reconstruction chapter, "The score and the interval"; `docs/RECON_EXTENT.md` 0.6 |
| scene-clustered bootstrap | | percentile bootstrap that resamples whole scenes, 2000 resamples, seed 0 | `docs/POSE_REALISTIC.md` section 4 |
| median error | APE, median APE | median over objects (or items) of 100 times the absolute value of (estimate divided by truth, minus 1) | `docs/KCAL_STAGE.md` 0.4 |
| score | | in the reconstruction chapter, the larger of the two sensor models' median errors over the items | reconstruction chapter, "The score and the interval"; `docs/RECON_MOMENT.md` D8 |
| BETTER, WORSE, DISAGREE, NO RESOLVABLE DIFFERENCE | | density chapter's words for a paired comparison: BETTER if the interval of the difference of medians lies below 0 and the median of the per-object differences is negative; WORSE the mirror image; DISAGREE if the two estimates have opposite signs | density chapter 2.3 |
| better, worse, no difference | | reconstruction chapter's words: the interval of the paired difference lies below 0, above 0, or includes 0 | reconstruction chapter, "The score and the interval" |
| holds | | a reconstruction method holds if its score is at most plane closing's and its paired difference to the blend is not worse, with true masks and with the pipeline's masks | reconstruction chapter, "What was fixed before the data were read"; `docs/RECON_MOMENT.md` 0.7 |
| MOST, PARTIAL, LITTLE, INCONCLUSIVE | | pose study's labels for the share of an error that the matched pose model removes | `docs/POSE_REALISTIC.md` section 5 |
| GONE, PERSISTS, PARTLY | | pose study's status of the loss of complete coverage against the low ring under a pose condition | `docs/POSE_REALISTIC.md` section 5 |
| PERSISTS, WITHIN 10 %, REVERSED; PLANE BETTER, CARVE BETTER | | size study's words for the carving over-estimate and for the paired difference of plane closing and carving | `docs/POSE_REALISTIC.md` A6 item 8 and section 12.10 |
| EXACT, MC, DIFFERENT | | blind scoring: equal within 1e-9, within the spread over 21 bootstrap seeds, or different | `docs/BLIND_SCORE.md` section 4 |
| HOLDS, HOLDS_PLATES_DIFFER, OVERSTATED, WRONG, WITHDRAWN, SUPERSEDED, UNTRACEABLE | | the seven verdicts of the claims audit | `results/par_claims/README.md` |
| PENDING | | a slot for a result whose file does not exist yet | kit specification, section 7 |
| not recorded | | the documents do not say | kit specification, section 3 |

## Data and sets

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| dataset objects, the pool | POOL | the 345 scanned food objects in 75 categories of the food-mesh dataset, with closed meshes and densities of 0.25 to 1.3 g/mL only | `docs/KCAL_STAGE.md` 0.3 |
| true volume | | the closed-mesh volume of the dataset object (reconstruction chapter: the mesh volume of the item) | density chapter 2.1 |
| true name | | the dataset's category name | density chapter 2.1 |
| the pipeline's name | | the name the pipeline's recognition stage gave the item | density chapter 2.1 |
| food category | | a dataset category (75 in the pool, 21 in the single-food development set) | density chapter 2.1; reconstruction chapter |
| food family | | related categories grouped (five chicken categories form one family); a category outside the merge map is its own family; the unit of the density bootstrap | density chapter 2.1; `docs/KCAL_STAGE.md` 0.3 |
| mass-ok objects | | objects whose pool record does not carry the density audit flag `cat_density` | `docs/KCAL_STAGE.md` 7.1 |
| primary line | | in the density chapter, the objects without a suspect weight (166 of 184 development objects) | density chapter 2.1 |
| older development plates | D (21) | 21 plate scenes first used for development; "D21" in the pose study | kit specification, section 4; `docs/POSE_REALISTIC.md` |
| validation plates | C (95) | 95 plate scenes that pass both captures (50 recipe-v1, 45 recipe-v2); "V95" in the pose study | kit specification, section 4; `docs/POSE_REALISTIC.md` A6 |
| train development plates | B (118) | named in the kit specification; not used in these files | kit specification, section 4 |
| first sealed set | A, CONFIRM-1 | 285 plate scenes scored once in the sealed run (142 recipe-v1, 143 recipe-v2; 1209 scored items); development data since it was scored; "S285" in the pose study | kit specification, section 4; `docs/POSE_REALISTIC.md` A6 |
| second sealed set | CONFIRM-2 | 200 primary plates, not scored yet | kit specification, section 4 |
| single-food development set | EASY-single DEV | 46 scenes with one food item each, 21 categories; the reconstruction chapter's data | reconstruction chapter, "Data and what is simulated"; `docs/RECON_EXTENT.md` 0.4 |
| single-food test categories | TEST (11) | 11 categories (avocado, bagel, baked potato, bell pepper, cabbage, cauliflower, chicken wings, egg, lychee, shrimp, tomato) never used to fit or select | `docs/KCAL_STAGE.md` 0.3 |
| first held-out scoring | | 46 objects of the 11 test categories, density table version 1 frozen first, scored once | density chapter 2.2; `docs/KCAL_STAGE.md` section 5 |
| second held-out scoring | | 102 pool meshes never read before, one run; notes A5, A5.1, A5.2 | density chapter 2.2; `docs/KCAL_STAGE.md` section 9 |
| census by name | | the count, before the run, of the 102 objects by whether their category has a row in a frozen table | density chapter 3.4; `docs/KCAL_STAGE.md` A5.2 |
| weighed real session | | the planned weighing of real food objects; it did not take place | `docs/KCAL_SESSION.md` |

## Sensing, capture and pose

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| standard capture | T0 | the stock capture, 24 frames | kit specification, section 4; `docs/POSE_REALISTIC.md` section 3 |
| low-ring capture | T2 | the stock capture plus 8 low frames, 32 frames; the capture that ships | `docs/POSE_REALISTIC.md` section 3 |
| complete-coverage capture and its subset | T6, T6s | 64 frames and its 48-frame subset | `docs/POSE_REALISTIC.md` section 0 |
| iPhone LiDAR model | `iphone_v2`, ip | the simulated depth-sensor model of the phone | reconstruction chapter, "Data and what is simulated" |
| second sensor model | `lidar_v3b`, v3b | a second simulated sensor model calibrated to two real scans, with low, nominal and high bias levels | reconstruction chapter; kit specification, section 4; `results/par_claims/SUMMARY.md` (study lidarsim) |
| shipped poses | rung B | the camera poses the pipeline estimates from the capture itself, with the sensor's depth noise and the shipped refinement | reconstruction chapter; `docs/POSE_REALISTIC.md` 1.4 |
| true poses | rung P | the true camera poses with noisy depth, refinement off | `docs/POSE_REALISTIC.md` 1.4 |
| true poses and clean depth | rung NP | the true camera poses and noise-free depth | reconstruction chapter; `docs/POSE_REALISTIC.md` 1.4 |
| pose ladder | B, P, NP | shipped poses, true poses, true poses and clean depth | kit specification, section 4 |
| true masks, the pipeline's masks | gt, sam ("the chain's") | the true instance masks, or the masks of the pipeline's own segmentation stage | reconstruction chapter, "Data and what is simulated" |
| pose refinement | | the pipeline's own pose-graph refinement; it accepts a result only if held-out pair gains pass and no frame moves more than 0.05 m or 8 degrees | `docs/POSE_REALISTIC.md` 1.4 |
| simulator's own poses | C0 | the poses exported by the simulator, with its per-frame drift | `docs/POSE_REALISTIC.md` section 0 |
| true poses through the same path | G | true poses through the shipped path; the floor no pose model can undercut | `docs/POSE_REALISTIC.md` section 0 |
| matched pose model | RF | the simulator's drift with rotation steps halved, translation steps kept, drift independent of the number of frames and a gravity anchor | `docs/POSE_REALISTIC.md` 2.1 |
| matched model with drift growing with time | RT | the same with the stock law of drift against capture time | `docs/POSE_REALISTIC.md` 2.1 and 2.3 |
| gravity anchor | | re-levelling of the whole pose set by the true up direction | `docs/POSE_REALISTIC.md` 2.1 |
| pose-attributable error | Gap_A | median error under the simulator's poses minus the median error under true poses | `docs/POSE_REALISTIC.md` section 5 |
| recipe-v1 and recipe-v2 scenes | | the two scene recipes of the first sealed set | `docs/POSE_REALISTIC.md` A6 |
| learned volume correction | | a learned model that corrects the volume; switched off in the frozen configuration | `docs/POSE_REALISTIC.md` section 3; `docs/TEST_TRIAGE.md` |

## The pipeline's volume estimates

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| space carving | CV | volume carved from the scan's points | kit specification, section 4 |
| plane closing | C2 | the visible top surface closed down to the plate, less an allowance for the hidden space | reconstruction chapter, "The question"; kit specification, section 4 |
| the blend, blended volume | C1 | 0.75 plane closing and 0.25 carving, in log volume | kit specification, section 4; density chapter 2.4 |
| shipped gate | R0, `stock` | space carving when the scan's own noise estimate allows it, plane closing otherwise; `stock` in the reconstruction rows; defined by the main evaluation track, whose study document is not on this branch | reconstruction chapter, ladder table; kit specification, section 4 |
| forced carve | | space carving applied to every item, whatever the gate chooses | `docs/POSE_REALISTIC.md` A2 and section 12 |
| frozen configuration 1 | FROZEN-1 | the configuration scored once on the first sealed set | kit specification, section 4 |
| reference runs 1 to 4 | BASE, SEG, CAP, NAM8 | four reference runs of the volume stage on the 51 development items | density chapter, caption of the pipeline-lines table |
| the pipeline as it runs | | the pipeline's own mass and kcal as it computes them | density chapter 3.3 |

## Density and calories

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| shipped density rule | S | density looked up by the food's name in the built-in table (cup densities for piece-type foods; whole items use the material density) | density chapter 2.4; `docs/KCAL_STAGE.md` 0.2 and 0.6 |
| shipped kind | | how the shipped rule treats a food: pieces, pile, single (whole items), solid, puree | density chapter 2.4 |
| measured density row | | the density of a food category measured on dataset objects (sheet weight over mesh volume), shrunk towards the shipped rule's value by the number of objects | density chapter 2.4 |
| shrunk measured row | Dsh | the measured row in the form of versions 1 and 2 | `docs/KCAL_STAGE.md` 3.1 |
| density table version 1 | F1 | frozen at commit `56eeedee`: 36 measured rows from the 166 primary (184 in all) development objects | density chapter 2.4 |
| density table version 2 | F2 | frozen at commit `c0c9754d`: 55 rows from 243 development objects, built after the first held-out scoring had been seen | density chapter 2.4 |
| leave-one-object-out row | L, Q2x, line `loo` | for one object, the row the frozen recipe builds from all other pool objects; stands for a new object of a food that has measured objects | density chapter 2.4; `docs/KCAL_STAGE.md` A5.2 |
| the full table | | the recipe applied to all 345 pool objects, so every pool object is in-sample for it | density chapter 2.4 |
| leave-one-family-out | | each family in turn is left out when a rule is fitted and scored | `docs/KCAL_STAGE.md` 0.3 and 0.6 |
| name-only density rules | K, Mk, Mg, C0, C1a, C1k, C1g, Bsc, Gsc, Sk, Sg, W, Bsm | the 13 rules that use the food's name and nothing of the object (one constant, medians by kind or food group, composition-based densities with air factors, mixtures with the shipped rule, a whole-piece rule) | `docs/KCAL_STAGE.md` 0.6 and amendment A2 |
| reference rule that knows the food | F | the mean density of the other objects of the same food; the floor for a rule that knows only the name; not usable without the food | `docs/KCAL_STAGE.md` 0.5 |
| stated 80 % range, half-width | | a range around a price, split-conformal on the log error, fitted on development objects; the half-width is its size | density chapter 3.3 |
| re-pricing | | mass = reported volume times density; kcal = mass times kcal per 100 g, divided by 100 | `docs/KCAL_STAGE.md` 0.1 |
| shipped energy lookup | E0 | kcal per 100 g looked up by name in the pipeline's own nutrition tables | density chapter 2.4 |
| nutrition-database-only lookup | E1 | the lookup that uses the nutrition database alone | density chapter 2.4 |
| row status of a name | R12, R2, R0 | a row in both versions, in version 2 only, or in neither | `docs/KCAL_STAGE.md` A5 item 3 |
| vocabulary map | `aliases_v0` | a blind list of 249 aliases for 64 rows of the table; dropped by its own rule | density chapter 3.5; `results/par_kcal/vocab/README.md` |
| describing-words step | step (c) | the step of the name lookup that matches describing words; dropped by its own rule | density chapter 5; `docs/KCAL_STAGE.md` 8.2 |
| the two descriptive lines | | version 2 as frozen (with version 1 next to it) and the measured category density by leave-one-object-out, delivered for the second sealed set | density chapter 3.6; `docs/KCAL_STAGE.md` A5.2 |

## Reconstruction

| reader's name | internal label | meaning | where defined |
|---|---|---|---|
| SAM 3D | | a model that proposes a complete 3D mesh of an object from one photo and its mask; the mesh has no trustworthy metric size | reconstruction chapter, "The question" |
| extent matching | S_ext | the midterm's step that sizes a SAM 3D mesh by the scan's height and long extent | reconstruction chapter, "Names used in this chapter" |
| signed-distance fusion | S_fuse | the midterm's fusion of the extent-matched meshes of up to 12 views | reconstruction chapter, "Names used in this chapter" |
| scan's envelope, envelope volume | P_env, V_env | the volume between the plate plane and the upper envelope of the item's scan points: footprint area times mean height | reconstruction chapter; `docs/RECON_MOMENT.md` 0.2 and D2 |
| fullness ratio | rho | a shape's volume divided by its own envelope volume (1 for a block, 0.8 for a sphere on a plane) | `docs/RECON_MOMENT.md` 0.2 |
| envelope times SAM 3D's fullness ratio | P_rho (primary), P_rho0 (SAM 3D's own rotation) | the declared primary method, with the mesh stood on its resting facet; and the same with the mesh as SAM 3D rotates it | `docs/RECON_MOMENT.md` D5 |
| envelope times one constant ratio | P_envk | the envelope times one constant fullness ratio per sensor model | `docs/RECON_MOMENT.md` D5 |
| the ceiling | PO_rho | the envelope times the item's true fullness ratio; uses the true shape, so it is not a method | `docs/RECON_MOMENT.md` D5 |
| extent formula with one statistic | P_ext, P_ext3 | the midterm's formula with one statistic on both sides, and with height, long and short extent | `docs/RECON_MOMENT.md` D5 |
| blend of the envelope method with carving | PB075 | 0.75 envelope times SAM 3D's fullness plus 0.25 carving | `docs/RECON_MOMENT.md` D5 |
| height repair | suffix _d | a constant repair of the scan's envelope height in millimetres | `docs/RECON_MOMENT.md` A3.1 |
| category fullness | P_rhoc, P_rhoc_d, PBc075 | the envelope times a fullness ratio measured on the other items of the same category, its height-repaired form and its blend with carving; added after the look | `docs/RECON_MOMENT.md` A3.6 |
| fusion variants | PF0, PF1, PF_med, PF_maj, PF_lev, P_rho_f | the midterm fusion with its raw voxel count, a de-dilated count, the median and majority rules over the views, levelled and moment-scaled meshes, and the envelope times the fused shape's fullness | `docs/RECON_MOMENT.md` D7 |
| levelling | LEV | standing a mesh on its own resting facet | `docs/RECON_MOMENT.md` D4 |
| oracle placement | `aligned` (SAM aligned, SAM8 aligned) | the main evaluation track's placement of a SAM 3D mesh fitted with the help of the true shape (eight parameters; 6.8 with one scale and 2.5 with a vertical stretch added); its study document is not on this branch | `docs/RECON_MOMENT.md` 0.1 and 0.2; `docs/RECON_EXTENT.md` 0.2 |
| layer thickness | | (volume minus true volume) divided by the footprint area, in millimetres | reconstruction chapter, "The layer table" |
| stage 1, 2a, 3 | | arithmetic on existing rows; the anatomy of the short scan-side extents; envelope and fullness | `docs/RECON_EXTENT.md`, `docs/RECON_ANATOMY.md`, `docs/RECON_MOMENT.md` |
| contexts 1 to 3 | C1, C2, C3 (this track's own) | true masks at shipped poses (primary); the pipeline's masks at shipped poses; true masks at true poses and clean depth | reconstruction chapter, "Data and what is simulated" |
| envelope operators | pairs a to d | block maximum on the whole mesh sample, on the visible part, cell maximum, cell mean | reconstruction chapter, Table 7; `docs/RECON_MOMENT.md` D3 and A3.4 |

## Names that the two chapters use differently or twice

- **C1, C2, C3.** In the density chapter and the kit specification C1 is the blended volume and C2 plane closing; in the reconstruction chapter C1, C2 and C3 are three contexts (the reconstruction chapter says so itself, the density chapter does not). The files of the kit use "the blend", "plane closing" and "context 1 to 3".
- **Blend.** Three different blends occur: the pipeline's blend (0.75 plane closing, 0.25 carving), the blend of the envelope method with carving (PB075) and the calibrated midterm methods blended 0.75 with plane closing.
- **Development.** An evidence label, and also part of the name of objects and sets (development objects, the single-food development set, older development plates). A sealed set that has been scored is development data afterwards.
- **Category and family.** The density chapter's bootstrap unit is the food family; the reconstruction chapter's is the food category (21 categories).
- **Held out.** In the density chapter, objects never read before a scoring; in the reconstruction chapter, "held-out category" is the category left out of a fit (leave-one-category-out).
- **Primary.** In the density chapter, the primary line is the objects without a suspect weight; in the reconstruction chapter, the primary method and the primary context are the ones declared first.
- **Frozen.** Density table versions 1 and 2 are each frozen at a commit; frozen configuration 1 is another frozen object, the pipeline configuration of the first sealed run.
- **Stage.** The density track's document has stages and sections of its own; the reconstruction track's stages 1, 2a and 3 are different things; "the density stage" of the pipeline is a further meaning.
- **Reference.** "Reference run" (density chapter) is one of four reference runs of the volume stage; "reference rows" and "reference lines" (reconstruction chapter) are rows of the main evaluation track used as baselines.
- **Version.** Version 1 and 2 of the density table, "recipe v1 and v2" scenes of the first sealed set, and the sensor model `iphone_v2` are unrelated.
- **Oracle.** Oracle placement (a placement fitted with the true shape) and oracle names (true names given to a stage) both mean "uses the truth".

## Sources

- `docs/writeup/par_calories.md` (commit `996fc22f`)
- `docs/writeup/par_reconstruction.md` (commit `a8de8f60`)
- `docs/KCAL_STAGE.md` (commit `6a7a9984`)
- `docs/KCAL_SESSION.md` (commit `17fcdfc3`)
- `docs/RECON_EXTENT.md` (commit `791e4b6e`)
- `docs/RECON_ANATOMY.md` (commit `0d848874`)
- `docs/RECON_MOMENT.md` (commit `674f4ff8`)
- `docs/POSE_REALISTIC.md` (commit `bb01155a`)
- `docs/BLIND_SCORE.md` (commit `912a268a`)
- `docs/TEST_TRIAGE.md` (commit `cc448220`)
- `docs/INDEX.md` (commit `d7470cd5`)
- `results/par_claims/README.md` (commit `5aad7c01`)
- `results/par_claims/SUMMARY.md` (commit `d7470cd5`)
- `results/par_kcal/vocab/README.md` (commit `0cffecff`)
