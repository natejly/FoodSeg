# Literature review: estimating food mass from a 3D scan better than "volume x table bulk density"

Desk research, 2026-11-30. No experiments run, no project data sent anywhere (only public-topic search queries). Evidence tags: **[R]** = I read the page or paper text; **[S]** = only a search-result snippet, verify before quoting; **[K]** = my own background knowledge, not checked this session. Repo numbers come from `results/mass_model/RESULTS.md`, `results/error_budget/MASS_BUDGET.md`, `results/food_matching/DENSITY_TABLE.md`, `results/n5k/README.md`.

## 0. Bottom line

1. **Our ~14 % median APE (perfect name, perfect volume, table density) is not far from what published systems get, but the comparison is loose.** Published numbers are mostly mean-absolute-error / mean-ground-truth ("PMAE") on in-domain splits of one rig. Best published Nutrition5k dish mass is 10.6-13.7 % PMAE with a learned depth model trained on thousands of dishes. An iPhone X structured-light app got 14.0 % mean relative error on weight, 48 meals / 128 items. Our deployed item-level median is 19-20 % and dish-level 18-26 %, so we are at 1.5-2x the best published in-domain numbers and about level with the one volume-times-density phone study. See section 1.
2. **I found no published method that predicts within-category density better than a lookup table.** Published volume-to-mass systems use a density table. Learned systems regress mass or kcal directly from RGB(-D). The 2026 portion-estimation survey says density "varies widely even within one food category" and that visual-only methods struggle with it. It offers only MLLM text context and database mapping as remedies [R].
3. **Our own floors say what is still available.** A perfect per-category entry (peer mean, 2 peers) gives 10.0 % median at oracle volume and name. The table gives 14.2 %. So better tables or names can recover at most about 4 points of median. Below 10 % needs a cue about the individual instance: a weighed example, a packing cue, or a state cue.
4. **The cheapest honest test is a leave-one-out "weigh once" study on data we already have.** It uses the same oof rows, costs one day, and has the largest plausible gain.

## 1. What published systems achieve (mass or weight error)

Metric caveat. PMAE = MAE / mean ground truth over the test set (DPF-Nutrition's definition [R]). It weights large dishes more and is usually lower than a per-item median APE, so it is not the same as our metric.

| system | data | input | mass / weight error | tag |
|---|---|---|---|---|
| Nutrition5k baselines (Thames et al., CVPR 2021, arXiv 2103.03375) | ~3.5k overhead dishes, scale-measured mass, test = 10 % | RGB direct | 40.4 g, 18.8 % | [R] |
| same | same | RGB-D, depth as 4th channel | 40.7 g, 18.9 % | [R] |
| same | same | **depth "volume scalar"** (predicted volume, learned scale) | **29.4 g, 13.7 %** | [R] |
| same | same | predict-the-mean baseline | 124.6 g, 58.5 % | [R] |
| Swin-Nutrition (Shao 2022), RGB-D Nutrition (Shao 2023), DPF-Nutrition (Han 2023, Foods 12(23):4293, arXiv 2310.11702) | Nutrition5k | monocular / RGB-D | 13.7 / 10.8 / **10.6 %** PMAE | [R] via ar5iv table |
| Geometry-Enhanced Portion Estimation for MLLMs (arXiv 2607.16514) | N5k, NV-Real, FPB | image-only | N5k 36.6 g vs 40.4 g in original; NV-Real 68.6 g vs 115.9 g; FPB per-food 43.6 g vs 90.95 g | [S] |
| Volumetric food quantification on a depth-sensing phone (JMIR mHealth 2020;8(3):e15294) | 48 meals, 128 items, iPhone X structured light, reference by scale | volume x density | 35.1 g, **14.0 %** mean relative abs error (SD 12.2) | [S] |
| Zero-shot MLLMs (Coburn et al., arXiv 2507.07048), ACETADA 806 images | dietitian-verified weights | RGB + optional metadata | Gemini 2.5 Pro 25.8 % MAPE, GPT-4o 33.4 %, GPT-4.1 40.6 %, Claude 3.7 42.8 %, open models 41.6-90.0 %. Metadata cuts MAE about 53 g on average | [R] |
| GPT-4V dietary assessment (arXiv 2312.08592) | meal images | RGB | 54.6 g MAE vs 43.6 g for humans | [S] |
| ChatGPT / Claude / Gemini portion study (PMC12513282) | meal images | RGB | weight MAPE 36.3 / 37.3 / 64-110 % | [S] |
| Food Portion Benchmark (arXiv, ISSAI) | 14,083 images, 138 classes, lab-weighed | YOLOv12 regression | 90.95 g per food | [S] |
| MetaFood3D portion experiments (arXiv 2409.01966v2), 216 test images | MF3D | MPF3D etc. | volume MAPE 41-96 %, energy MAPE 68-130 % | [R] |
| Human estimates, as quoted by the volume papers | | | mean error above 20 % | [S] |

Our numbers for comparison (`RESULTS.md`, `MASS_BUDGET.md`, `n5k/README.md`): table-only 14.2 % at oracle volume and name; 19.3 % at pipeline volume; 19.9 % deployed (VLM names); dish mass 22.7 / 25.7 % (C1 volumes), 18.4 % with learned volume correction and oracle names. Our overhead Nutrition5k replication without a learned scale is 25.8 % (mask area + ingredient fractions) against the published learned 13.7 %.

What this says.

- Published low errors (10-14 %) come from regressors trained in-domain on thousands of dishes with a fixed rig. arXiv 2610.29025 ("Single-Image Food Mass Estimators Do Not Transfer Their Gram Scale Across Datasets") reports that a DINOv2 model fine-tuned on Nutrition5k gets 24.8 g in-domain but does not beat zero-shot Qwen3-VL-32B on three external datasets, ranks portions on unseen foods no better than a pixel count, and that random N5k splits overstate accuracy because the same plate is shot repeatedly [R, abstract]. Its remedy: training on, or even one labelled photo of, the target food cut external error 38-65 % (one photo of the same food: 28.3 g).
- Our setting is a different, harder one (arbitrary home scans, 101+ categories, no in-domain training), so 14 % at perfect volume and name is competitive, and 19-20 % deployed is within a factor of 1.5-2 of in-domain published numbers. I would not claim "state of the art"; I would claim "no published volume-times-density pipeline reports better, and no published method shows a within-category density gain".
- Foundation-model portion estimates (25-65 % MAPE) are much worse than our pipeline.

## 2. How the volume-to-mass step is done in the literature

- **Density table**: FAO/INFOODS density database v2 (we already tried: not adopted, `DENSITY_TABLE.md`), USDA SR / FNDDS gram-per-household-measure values, AUSNUT. ECUSTFD (Liang & Li, arXiv 1705.07632) computes a per-class density from its own measured volume and mass and uses mass = density x volume [R, snippet of paper table, apple 0.78 g/cm3] . The VolETA / VolE / VolTex / two-view work all stop at volume. A 2018 comparison of volume vs weight based nutrient estimates (PubMed 30060455) and a UW thesis on SR28 portion weights [S] report that volume-derived weights differ significantly from lab-prepared weights in 76 % of trials (white rice about 8.7 g per serving low).
- **Learned density from images**: very little. The Nutrition5k paper's related work notes Ando et al. learn per-item density from smartphone depth volume, "limited in density data, three food items" [S]. N5k itself learns a **scale** (volume scalar) rather than a density table, which is the strongest published volume-based mass number (13.7 %).
- **MLLM density refinement**: the 2026 survey (arXiv 2602.05078) cites Coburn et al. 2025 for MLLM text context refining density, but I could not find a numeric result; the paper I found under that name (2507.07048) is a portion benchmark, not a density method [R]. Treat as unsupported.
- **Direct regression**: N5k / DPF-Nutrition / Swin-Nutrition (above). Per-ingredient mass is available in N5k but no volume.

## 3. Within-category spread: what exists

I did not find any food paper that estimates porosity or packing from geometry or texture and validates it against measured bulk density. Closest hits:

- **LiDAR smooths over granular food**: the 2026 survey notes rice, nuts and similar granular items are smoothed into a solid, the "convex hull" effect, so void space is counted as solid [R]. This means a TSDF-vs-hull gap measures inter-piece gaps only for pieces large relative to depth resolution (fruit pieces, nuggets), not for rice or mashed items.
- **Image porosity in food science**: 2D void area fraction from cut surfaces, calibrated against pycnometry (bakery patent US 6201885; bread / pogacsa image analysis PMC8834173; apple slice drying, Dalhousie thesis, 6.45 % relative error for bulk volume) [S]. These need cross sections or lab setup; none is a phone-scan method.
- **Packing physics**: random close packing of monodisperse spheres is about 0.64 and loose packing about 0.55-0.60 [K, not searched]. That range (about 15 %) is the same size as our unexplained spread, but I found no food application, and pieces are not spheres. Low priority.
- **Our own evidence**: `MASS_BUDGET.md` s.2a and s.4 found compact whole-produce pieces at d_true 0.85-1.0 while the table holds cup-of-chunks 0.60-0.70, `pieces` d_true/d_used 1.05-1.08, `pile` 1.14-1.25 with a heavy upper tail (fried rice +52 %, tuna salad +47 %). `BULK_KIND_SCALE["pile"] = 1.25` lowered held-out median 21.5 -> 19.5 but raised the mean 30.9 -> 32.5, so any fix must be conditional, not a constant. A packing cue was named and never evaluated. In `mass_model` the shape features (aspect, compactness, hidden/carved, envelope/carved) did not help (ridge S3 shape-only was worse than the table, +5.5 [+0.7, +10.0]), so a plain "fullness" feature is not a safe bet.
- **Food state** (cooked, mashed, chunky, leafy): varies density by factors of 2-4 across table rows (`DENSITY_TABLE.md`, ice cream, cornbread, leafy greens 0.09-0.30 g/mL), so it is partly handled by the name-to-row step. The remaining within-row spread is what the learned models could not predict.

## 4. Datasets

| dataset | pairs | size | what we can do | license / access | tag |
|---|---|---|---|---|---|
| **MetaFood3D** (Chen et al., arXiv 2409.01966v2) | weight per object, mesh, RGB-D, masks, food code; no stated volume for scanned objects (volume given only for generated ones, from Blender) | v2 text: 743 objects, 131 categories (v1: 637 / 108); we use 290-299 with a sheet `Volume` | already our benchmark; ask whether the other ~450 objects have usable weight and watertight meshes (we stored no meshes locally) to enlarge the 290 | hosted at lorenz.ecn.purdue.edu/~food3d/, paper states no licence in the text I read | [R] |
| **ECUSTFD** (arXiv 1705.07632) | per-image **volume (drainage) and mass**, top + side view, calibration reference | 2,978 images, 19 foods | measures real within-class density spread with many repeats; test weigh-once and the peer-mean floor. Volumes are drainage-measured and a secondary source calls them less reliable than mass; mostly whole fruit, plus bread, doughnut, mooncake, sachima | public on GitHub / DOI 10.57702/lu87nf50; licence not checked | [S] |
| **Nutrition5k** | scale mass per ingredient and dish, overhead RGB-D for ~3.5k dishes, video | ~5k dishes, 250+ ingredients | dish-level test of any mass change; fit ingredient effective densities (already in `n5k_density_fit.py`). No true volume, so cannot measure density | repo README records the public GCS bucket as CC BY 4.0; the paper text I read gave no licence | [R] |
| NutritionVerse-3D (arXiv 2304.05619) | weight + scan | 105 | **not useful for density**: volume in our copy is mass / an assumed class density (`MASS_BUDGET.md` s.1) | Kaggle | [R] |
| NutritionVerse-Real (arXiv 2401.08598) | ingredient weights, iPhone 13 Pro Max | 889 images, 251 dishes, 45 foods | 2D mass tests | open access | [S] |
| SimpleFood45 (arXiv 2404.12257) | image + volume + weight + energy | 45 foods | small paired volume / weight set, 2D images | not checked | [S] |
| Food Portion Benchmark (ISSAI) | lab-weighed mass, no volume | 14,083 images, 138 classes, Central Asian foods | mass only, hidden test labels | Hugging Face `issai/Food_Portion_Benchmark` | [S] |
| ACETADA (in arXiv 2507.07048) | dietitian-verified weights | 806 images | foundation-model comparison | "slated for release" | [R] |
| FAO/INFOODS density v2, USDA SR Legacy / FNDDS portion weights, AUSNUT 2023 | density or g per household measure | 534 FAO numeric entries | table sources; FAO tried, SR / FNDDS volume-measure rows not yet mined | public | repo + [K] |
| **Own collection** | weighed scan + water-displacement volume (sealed bag) for 5-10 repeats of each of ~20 foods | cheap | the only way to measure within-category spread under OUR scan pipeline and test weigh-once end to end. A dedicated volume-and-density instrument exists for gold standard (VD meter, Public Health Nutrition 2020) [S] | | |

Best for our purposes: MetaFood3D (only dataset with scan + weight + category repeats), ECUSTFD (volume + mass repeats per class), and an own small displacement set. Nutrition5k tests dish-level mass but cannot measure density.

## 5. Ranked approaches (expected gain per unit of effort)

All gains are against the 14.2 % oracle-name, oracle-volume median unless stated. They are my estimates from the cited evidence, not measurements. Any test uses MetaFood3D grouped CV by category, category bootstrap, a pre-registration, and a sealed set (the held-out half / a fresh v-series) opened once.

### 1. Weigh once: category-level calibration of the table by one measured example (shrinkage / hierarchical prior)

- **Idea**: user weighs (or the app is told the mass of) one instance of a food; update that food's density as a precision-weighted blend of the table and the observation (empirical Bayes on ln density). Optionally learn the shrinkage weight from the pooled within-category sd (0.21-0.31 on ln density, `MASS_BUDGET.md`).
- **Evidence**: our own peer-mean floor, 10.0 % median with 2 peers vs 14.2 % table (`RESULTS.md`; 9.8-10.4 % in `MASS_BUDGET.md`); 62 % of table-error variance is between-category (fixable by a better entry for this user's version of the food). Literature: arXiv 2610.29025 reports one labelled photo of the same food cuts external error by large factors (28.3 g) [R, abstract]. No dietary paper tests personalised density directly (searched: none found).
- **Expected gain**: 1 peer, realistically 11-12 % median at oracle (limited by noise in the single observation and GT noise in MF3D); about 10 % at 2 peers. Dish level gains less because only repeated foods benefit.
- **Need**: no new code beyond an offline script over `oof_rows.csv`; for the product, a "weigh once" UI step. ECUSTFD for an independent set.
- **Honest test**: leave-one-object-out inside MF3D categories (k = 1 and 2 peers, peers drawn from different objects of the same category; bootstrap over categories), versus the table and versus the S0 / category-mean floors. Repeat on ECUSTFD (many repeats). Report the cost to the user (weighing events). Pre-register the shrinkage rule before looking.
- **Risk**: MF3D objects of one category were probably prepared in one session, so peers are more alike than a user's next meal; 2-3 objects per category give a noisy floor. GT noise (8 objects with impossible densities) inflates both arms. It only helps repeated foods. Rank-1 because it is cheap and its upper bound is already measured.

### 2. Packing-conditioned density for pieces and piles (scan cue gates which density applies)

- **Idea**: pass the carved-volume / hull-of-footprint fill ratio (`hull_feat.fullness`, hidden/carved) to `estimate_mass`. For `pieces`, laid-out pieces use material density x fill, heaps use the cup density; for `pile`, scale by fill instead of the constant 1.25 that hurt the mean.
- **Evidence**: `MASS_BUDGET.md` s.2a and s.4 (produce pieces d_true 0.85-1.0 vs table 0.60-0.70; pile 1.14-1.25 with heavy tail); the +30-40 % bias on pieces / pile the budget names; survey warning that LiDAR cannot resolve voids in granular items [R] (so use it only where pieces are resolvable). No external benchmark exists.
- **Expected gain**: -1 to -2 points of median overall (the affected kinds are a minority), larger on pieces. Not established; the generic shape features in `mass_model` gave none.
- **Need**: small feature already in the pipeline; a gate rule fitted by grouped CV; no GPU.
- **Test**: add the fill cue as a single interaction (kind x fill) in the GBM / ridge residual on D at oracle names and volumes; require the category-bootstrap CI of the median difference to exclude 0 on MF3D, then confirm on a sealed v-series set. Report mean as well as median, because the constant version failed on the mean.
- **Risk**: medium-high. Fill ratio is confounded with the segmentation and carve quality; the earlier null suggests the signal is weak.

### 3. More and better measured density rows, with multi-source averaging

- **Idea**: mine USDA SR Legacy / FNDDS household-measure weights that carry a volume unit (cup, tbsp, fl oz) for prepared foods in the audit's D1 proxy class (corn dog, taco, falafel, gyoza, pancake, waffle, doughnut, sandwich...), plus AUSNUT and the Nutrition5k-fitted ingredient densities (`n5k_density_fit.py`) as a secondary prior; average sources when they exist instead of picking one.
- **Evidence**: 62 % of table error is between-category bias; the FAO attempt covered only 15 of 285 N5k and 2-4 MF3D names and was not adopted (TEST +1.2 [0.0, +3.8]); a FNDDS portion fetch was never done (`DENSITY_TABLE.md`). UW thesis: SR28 volume-derived weights differ from lab weights in 76 % of trials (white rice 8.7 g low) [S], so averaging independent sources should reduce idiosyncratic error. USDA values are cup densities, matching our as-served convention better than FAO.
- **Expected gain**: -1 to -2 points at oracle names. Ceiling is the 10 % peer floor (about 4 points).
- **Need**: data wrangling plus a pre-registered mapping; no compute.
- **Test**: write the mapping from food names, not from MF3D categories; freeze before TUNE; score once on TEST with a category bootstrap. Keep the contamination guard the FAO run used.
- **Risk**: coverage is the problem (FAO moved 2 MF3D names). Matching mistakes cost points (cinnamon roll, `DENSITY_TABLE.md`). Selection of which rows to add comes from the benchmark.

### 4. Cheap tail and scale calibration (global ln-scale shrink, GBM on residual for the mean)

- **Evidence (repo)**: intercept-only S0 moved oracle M median 19.3 -> 17.5 (-1.8, CI not excluding 0); post-hoc mean APE of M fell 2-5 points with ridge / GBM (e.g. oracle GBM -4.2 [-7.6, -1.1], F1 GBM -5.1 [-9.5, -0.8]) with no median gain. N5k's strongest published baseline is a learned scalar on volume (13.7 % vs 18.8 % direct) [R], i.e. a calibrated scale beats a raw regression.
- **Expected gain**: median -0 to -2, mean -2 to -5. Effort: tiny; the GBM arm needs a pickled model and the pre-registered rule was not met for a switch.
- **Test**: pre-register mean APE and p90 as co-primary; MF3D grouped CV; sealed set once. Also report on N5k test (dish mass with fitted per-ingredient densities) because a global scale learned on MF3D should transfer, which arXiv 2610.29025 says is exactly the thing that fails across datasets.
- **Risk**: scale learned on MF3D may not transfer; the gain is a distribution shrink, not new information.

### 5. Visual state attributes and crop embeddings as density-residual cues (not numeric VLM guesses)

- **Idea**: have the VLM answer closed questions (loose vs packed, fluffy vs dense, wet vs dry, cooked vs raw, chunky vs mashed) or use a frozen image embedding (DINOv2 / CLIP crop) as features for a small residual model on ln density, instead of asking the VLM for g/mL.
- **Evidence**: numeric VLM guesses were much worse and copy the table when shown candidates (task statement; `mass_model` S5 +guesses only helped D with GBM and oracle names, 13.6 vs 14.2, n.s.). Survey s.IV-C: MLLM with text context ("dense", "low-carb") proposed for density refinement, no number [R]. Zero-shot MLLM mass errors 25-65 % (section 1). arXiv 2610.29025: image regressors do not transfer across datasets [R].
- **Expected gain**: 0 to -1.5 median; speculative.
- **Need**: GPU for embeddings (a few hours on the cluster), 290 crops, the existing grouped-CV harness.
- **Test**: add embedding PCA or attribute answers to the S4 ridge / GBM; out-of-fold by category; ablate against S0. Stop if the CI includes 0 as before.
- **Risk**: high. 290 objects and 101 categories cannot support a high-dimensional feature; the ablations already show added features raise the median.

### Considered and not recommended now

- **Porosity from the gap between the envelope / visual hull and the fitted surface**: `envelope/carved` and `hidden/carved` are already in the feature set and did not help; LiDAR smooths granular items [R]; use only inside approach 2 for resolvable pieces.
- **Physics / packing models**: random packing fractions explain a 0.55-0.64 range for spheres [K], but food pieces are not spheres, and I found no food validation. Would need shape priors per food.
- **Direct mass or kcal regression from RGB(-D)**: best published 10.6-13.7 % PMAE needs in-domain training on thousands of dishes and does not transfer [R]. Our N5k replication has the machinery (`results/n5k/`), so a "volume scalar" fit as a baseline is cheap, but it does not address within-category density.
- **Foundation-model portion estimation (GPT-4V/4o, Claude, Gemini, Qwen)**: 25-65 % MAPE zero-shot, better with metadata (about 53 g MAE reduction) and still far above our pipeline; the Nutrients 2025 volume-aware fine-tuning paper (Tanabe & Yanai) reports improvement on Nutrition5k with LoRA but I could not read numbers. Not a density source.
- **Mean humans / dietitians**: error above 20 % is the usual benchmark to beat [S]; we are already below it at item level.

## 6. Suggested order

1. Weigh-once leave-one-out on MF3D oof rows and ECUSTFD (days, analysis only). It decides whether a calibration UI is worth building.
2. Packing-fill gate, preregistered, on MF3D then a sealed set.
3. USDA household-measure + multi-source table, after the weigh-once result tells us how much between-category bias remains.
4. Fold approach 4 into whichever of 1-3 ships; report mean and p90 beside the median.
5. Skip approach 5 unless 1-3 leave a visible residual.

Data worth getting first: ECUSTFD (public repeats of volume + mass), the rest of MetaFood3D if weights and watertight meshes exist for the objects we do not use, and a small own displacement-and-scale set under our scan pipeline.

## 7. Not verified / gaps

- JMIR mHealth 2020 (iPhone X), PMC12513282, 2607.16514, FPB figures, SimpleFood45 and ECUSTFD details are search snippets; PMC pages were blocked by a browser check when I tried to fetch them.
- I could not extract text from the PDFs of 2610.29025 and 2607.16514 (compressed streams); the 2610.29025 abstract was read via the arXiv abstract page and summarised, not quoted.
- Licences: only the Nutrition5k bucket licence (from our own README) is stated; check MetaFood3D, ECUSTFD, SimpleFood45 and ACETADA terms before using them in anything shared.
- Coburn et al. 2025 "MLLM density" cited by the survey: not found as a density paper.
- Random-packing numbers are from memory.

## Sources

- Nutrition5k, Thames et al., CVPR 2021: https://arxiv.org/abs/2103.03375 (table read via https://ar5iv.labs.arxiv.org/html/2103.03375)
- DPF-Nutrition, Han et al., Foods 2023: https://arxiv.org/abs/2310.11702 , https://ar5iv.labs.arxiv.org/html/2310.11702
- MetaFood3D: https://arxiv.org/abs/2409.01966 , https://arxiv.org/html/2409.01966v2
- MetaFood CVPR 2024 3D reconstruction challenge: https://arxiv.org/abs/2407.09285
- Food Portion Estimation: From Pixels to Calories (survey): https://arxiv.org/abs/2602.05078
- Single-Image Food Mass Estimators Do Not Transfer Their Gram Scale Across Datasets: https://arxiv.org/abs/2610.29025
- Geometry-Enhanced Portion Estimation for Multimodal LLMs: https://arxiv.org/abs/2607.16514
- Evaluating LMMs for Nutrition Analysis (ACETADA): https://arxiv.org/abs/2507.07048
- Dietary Assessment with Multimodal ChatGPT: https://arxiv.org/abs/2312.08592
- ChatGPT / Claude / Gemini nutrient estimation: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12513282/
- Reasoning-Driven Food Energy Estimation via MLLMs (Tanabe & Yanai): https://www.mdpi.com/2072-6643/17/7/1128
- ECUSTFD, Liang & Li: https://arxiv.org/abs/1705.07632
- NutritionVerse-3D: https://arxiv.org/abs/2304.05619 ; NutritionVerse-Real: https://arxiv.org/abs/2401.08598
- SimpleFood45: https://arxiv.org/abs/2404.12257
- Food Portion Benchmark: https://huggingface.co/datasets/issai/Food_Portion_Benchmark
- Volumetric food quantification on a depth-sensing smartphone, JMIR mHealth 2020: https://mhealth.jmir.org/2020/3/e15294
- VolE: https://arxiv.org/abs/2505.10205 ; VolETA: https://arxiv.org/abs/2407.01717
- Two-view 3D reconstruction for food volume (Dehais et al.): https://arxiv.org/abs/1701.03330
- Volume vs weight nutrient estimates: https://pubmed.ncbi.nlm.nih.gov/30060455/
- Im2Calories, Meyers et al., ICCV 2015: https://openaccess.thecvf.com/content_iccv_2015/papers/Meyers_Im2Calories_Towards_an_ICCV_2015_paper.pdf
- Volume and density instrument (VD meter), Public Health Nutrition 2020: https://resolve.cambridge.org/core/services/aop-cambridge-core/content/view/BC079A557B46A93287BB3822025A78CD/S136898002000275Xa.pdf/an-automatic-electronic-instrument-for-accurate-measurements-of-food-volume-and-density.pdf
- Image porosity in bread: https://pmc.ncbi.nlm.nih.gov/articles/PMC8834173
