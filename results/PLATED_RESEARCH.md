# Plated multi-item volume: literature, released systems, and a ranked plan grounded in our error budget

Written 2026-11-11 on branch `resume-precrash`. Desk research only: web pages and local result files, no code changes, no cluster access. Every external number below was read from the cited page unless it is marked (memory) or (snippet only). Section 5 lists what I could not verify. Our own numbers are quoted from `results/BEST_RESULTS.md`, `results/error_budget/PLATED_RUNMEAL.md`, `results/amodal_scene/README.md`, `results/error_budget/MASS_BUDGET.md`, `results/error_budget/PARTITION.md`, `results/DATASETS_SURVEY.md` and `results/n5k/README.md`.

## 0. Short answer

- Nobody in the literature I could verify reaches 5% per item on real plated multi-item meals. The best verified per-item volume figures are: 21% MAPE in the 2025 MetaFood multi-food challenge (monocular images, plates and utensils as the only scale cue), 11% to 19% in the 2024 MetaFood challenge (single items, checkerboard, many frames), 19% mean relative volume error in goFOOD (234 items, 80 meals, credit-card reference). The 1% to 3% figures (VolE, VolETA on easy scenes) are for one food object per scene.
- Dish-level mass is where learned systems do well: Nutrition5k models reach 9% to 14% mass error per dish from an overhead RGB-D frame, against 41% (nutritionists) and 53% (non-nutritionists) for people on the same task. That is a closed-domain interpolation result (one cafeteria, one rig), not per-item geometry.
- Our numbers are in line with the field. The harness learned model (14.7% per item, simulated) sits at the good end of what is published for per-item volume on plated food. The real `run_meal` at 39.3% is the outlier, and the measured gap is mostly the dish and oracle inputs, not a missing algorithm.
- The literature does not offer a method for the term our ceiling run says dominates (8.6% with ground-truth shapes at ground-truth pose). Most of the segmentation, amodal and shape-prior literature attacks terms we have measured as small. I rank those low or drop them.
- Recommendation on the target (section 4): report dish-total volume and mass, and per-food-class volume on the dish, as the headline plated claims; keep per-item volume as a diagnostic with the definition caveats stated. Claim roughly 15% to 20% on dish-total mass on real plates only after a real-plate validation set exists.

## 1. State of the art versus our numbers

### 1.1 Table (Q1)

"Per item" and "per dish" are as reported by the source. Sensing: S = single RGB, M = multi-view RGB, D = depth (RGB-D or LiDAR). Source URLs are in section 2.

| System / benchmark | Year | Sensing | Scenes | Per-item volume error | Per-dish error | What it relies on |
|---|---|---|---|---|---|---|
| Nutrition5k direct regression (RGB-D) | 2021 | S + D, overhead | 5,006 real cafeteria dishes | not measured (no per-item volume) | mass 18.9%, kcal 16.5% to 18.8% (RGB-D channel), volume-scalar variant mass 13.7%, kcal 16.5% | learned regression on a closed domain; volume scalar from depth helps |
| Nutrition5k human baseline | 2021 | eyes | same dishes | n/a | mass error 41% (nutritionists), 53% (non-nutritionists) | n/a |
| NuNet, DPF-Nutrition, DINOv2/ConvNeXt on Nutrition5k | 2024 | S + D, overhead | same | n/a | mass 8.7% (NuNet), 10.6% (DPF); ours 9.0% (ensemble) and 14.9% (DINOv2 head) | learned image features; geometry adds under 1 point (our `results/n5k`) |
| goFOOD | 2020 | M (2 views or stereo) | 80 meals (MADiMa db), 20 fast-food meals | volume MARE 19% over 234 items (previous GoCARB: 22.6%) | median energy error 75 kcal; carbohydrate 7.2 g median vs 27 g for dietitians (MADiMa), dietitians better on fast food | credit-card reference for single-camera phones, gravity sensor, trained food classes with portion priors |
| goFOOD single image (Nutrients 2023) | 2023 | S | 50 participants | n/a | comparable to dietitians (snippet only) | learned portion priors |
| DietSensor | 2020 | D (mobile 3D scan) | small study | n/a | mean absolute error 33% (24-hour recall 73%, MyFitnessPal 51%) | scanning of individual items; reviewer notes simple test cases (snippet only) |
| Herzig et al., depth-sensing iPhone X app | 2020 | D (structured light) | broad range of foods | "highly accurate" volume (snippet only) | energy about 12.7% relative absolute error (snippet only) | scanning each food; cooked meals slightly worse |
| Hospital tray RGB-D (Walser et al.) | 2019 | D | 660 before/after RGB-D pairs | n/a | about 15% on nutrient intake per food type (snippet only) | before/after plate weights, tray, RGB-D, trained segmentation |
| Four-camera tray pilot (Nutrients) | recent | M | exploratory | n/a | about 40 g, about 10% of tray weight (snippet only) | fixed cameras |
| MetaFood 2024 challenge, VolETA (rank 1) | 2024 | M or S + D frames | 20 scenes, mostly single items | MAPE 10.97 (their table; sum or mean not stated) | n/a | checkerboard scale, depth to refine scale, NeuS2 or One-2-3-45 |
| MetaFood 2024, ININ-VIAUN | 2024 | M or S | same | mean about 12.7%: easy 13.7, medium 4.8, hard 19.2 (my averages of their table) | n/a | COLMAP, NeRF2Mesh, checkerboard |
| VolE | 2025 | M (ARKit poses) | 21 Foodkit items, 13 MTF scenes | MAPE 1.22% (Foodkit), 3.08% or 2.22% (MTF; the paper gives both) | n/a | AR camera poses for scale, one object per scene, no plated multi-food |
| MetaFood 2025 challenge, best (MDMS) | 2026 paper | S, monocular | 10 multi-food scenes, 24 objects | MAPE 0.21 (0.31 and 0.46 for the other two method families; GPT-5.2 0.34) | n/a | Hunyuan3D, Depth Pro metric depth, plate and utensil size priors, k-means to split items |
| 3D object scaling (Vinod et al.) | 2024 | S | SimpleFood45, Nutrition5k subset | volume MAPE 14.0% | energy 17.7% (SimpleFood45) | checkerboard, per-food 3D template |
| Size Matters | 2026 | S | MetaFood3D, OmniObject3D | MAPE 35.8% (MetaFood3D), 86% (OmniObject3D) | n/a | One-2-3-45 plus learned scale, no reference |
| PortionNet | 2025 | S (point-cloud distillation) | MetaFood3D, SimpleFood45 | volume 17.4% (MetaFood3D), 23.5% (SimpleFood45) | energy 15.4%, 12.2% | learned; no independent replication |
| Bowl power-law model (ruler method) | 2024 | S + paper ruler | 7 real bowls | bowl volume error 3.1% to 26.9% | n/a | printed ruler inside the bowl, so a marker; rejected by the project |
| This project, single items | 2026 | D, orbit | simulated scans of real meshes | 2% to 4% (8% with drift and 5 mm noise) | n/a | LiDAR scale, carving, pose refinement |
| This project, real `run_meal` on synthetic plated scenes, v4 | 2026 | D, orbit | 175 items | 39.3% median | scene total about 19% | no oracles except masks and names |
| This project, harness with learned model, v4 | 2026 | D, orbit (GT masks, GT dish) | 177 items | 14.7% [11.8, 18.5] | total bias 0.8% | 101 features, 2,435 training items |
| This project, ceiling with GT shapes at GT pose | 2026 | D, orbit | v3 dev, 75 items | 8.6% (stacked 13% to 17%) | total 0.992 of GT | not a method, a bound |

### 1.2 What is realistic on real plated meals, according to the literature

- Per item volume on real plated, touching, stacked food: 15% to 25% median is where the verified systems land (goFOOD 19% with a reference card, MetaFood 2025 21% without depth, PortionNet 17% on single objects). Anything under 10% per item has been shown only for isolated objects with a reference or with many frames.
- Per dish: learned regression of mass from the dish image reaches 9% to 14% on Nutrition5k. Human estimators are at 41% to 53% on the same dishes, and 24-hour recall under-reports energy by about 15% to 20% against biomarkers (snippet only, section 2.4). So a 15% to 20% dish-level claim beats people by a wide margin and is in line with published systems.
- What the best performers rely on: (a) dish-level targets rather than per-item geometry (Nutrition5k, goFOOD carbohydrate); (b) a known scale object or known plate and utensil sizes (MetaFood, goFOOD, 3D scaling); (c) learned class priors for portion and density (goFOOD, PortionNet); (d) many frames of one object on a clean surface (VolE, VolETA); (e) before/after capture and weighed ground truth in hospital trays. None of them recovers the hidden base of piled food from geometry alone. The 2026 review (Vinod and Zhu) states that visual systems underestimate piles and lists amodal completion as future work, so it is not established for food.
- Our ground-truth-shape ceiling (8.6%) is a stricter bound than anything in these papers, because we score per item against generator ground truth with perfect segmentation and shape. That is a reason to be wary of comparing our per-item numbers to published ones: most published "per-item" figures are on single objects.

## 2. Findings per question

### Q1 Published accuracy on plated meals

Sources and what I read:
- Nutrition5k (Thames et al., CVPR 2021): https://arxiv.org/html/2103.03375v2. Table 3 on the test set: RGB-D direct prediction 47.6 kcal / 18.8% and 40.7 g / 18.9% mass; RGB-only 70.6 kcal / 26.1% and 40.4 g / 18.8%; volume-scalar 41.3 kcal / 16.5% and 29.4 g / 13.7%. Human baselines: non-nutritionists 53%, nutritionists 41% average percent error in total mass. The paper reports no per-item volume.
- NuNet 8.72% mass and DPF-Nutrition 10.6% come from our `results/n5k/README.md` (itself marked "check the papers before quoting"); I did not re-open those papers.
- MetaFood 2024 challenge report: https://arxiv.org/html/2407.09285v1 and https://arxiv.org/pdf/2407.09285. VolETA ranked first, with a MAPE of 10.973 in its table; ININ-VIAUN second; FoodRiddle best mesh. All used a checkerboard for scale; VolETA uses depth to refine scale. The scenes are mostly single food objects with 8 easy, 7 medium and 5 hard tiers (hard is single image). VolETA code: https://github.com/GCVCG/VolETA-MetaFood (licence not read). Paper: https://arxiv.org/html/2407.01717v1.
- MetaFood 2025 multi-food: https://arxiv.org/html/2602.13041v1. Best volume MAPE 0.21 (MDMS), 0.31 (SGPS), 0.46 (PSHS), GPT-5.2 volume-only 0.34. MDMS: joint scene mesh from Hunyuan3D, Depth Pro for metric depth, coarse-to-fine 6D alignment, global scale from web-crawled plate and utensil sizes, objects split by k-means in 3D. No occlusion technique is described. Per-food errors range from 1% (PB&J, toast) to 46% (grilled salmon) for MDMS, with outliers above 100% for other methods. No code link found.
- goFOOD: https://pmc.ncbi.nlm.nih.gov/articles/PMC7436102/. Medians and MARE as in the table. Needs a credit-card-sized reference with a single camera. Source is the developers' own study.
- Hospital tray RGB-D: https://arxiv.org/pdf/1906.02990 (I could not extract the PDF text; the 15% figure is from a search snippet). Follow-up listings: https://pmc.ncbi.nlm.nih.gov/articles/PMC8706142 (not opened).
- DietSensor: https://pmc.ncbi.nlm.nih.gov/articles/PMC7349497 (33% / 51% / 73% from a snippet).
- Herzig et al. 2020: https://mhealth.jmir.org/2020/3/e15294 (page returned empty; figures from a snippet). It used an iPhone X structured-light sensor, not LiDAR.
- Madima 2023 comparative analysis (sensor, geometry, neural volume estimation, iPhone 14 Pro LiDAR): dataset https://huggingface.co/datasets/lubnaa25/Madima23; I could not read its results table.
- Im2Calories (ICCV 2015): https://openaccess.thecvf.com/content_iccv_2015/papers/Meyers_Im2Calories_Towards_an_ICCV_2015_paper.pdf. Depth and volume results were described as preliminary; I did not extract a percent error.
- ECUSTFD: https://ar5iv.labs.arxiv.org/html/1705.07632 (old RGB, coin reference; not re-read for this report).
- No peer-reviewed 2024 to 2025 study reporting iPhone LiDAR volume error on mixed plated meals turned up in my searches. The 2026 review (https://arxiv.org/html/2602.05078) says only that mobile LiDAR resolution is often insufficient and that granular foods are smoothed into a convex hull, with no numbers.

What this means for us: the field has no per-item plated benchmark with LiDAR. Our synthetic benchmark plus 4 real items is more than most; the gap is real-plate ground truth. The comparison we can defend is dish-level (Nutrition5k, goFOOD, human baselines), not per item.

### Q2 Segmentation and separation of touching or stacked food

Our data: SAM 3 masks versus GT masks make no difference (43.9% against 44.6%); GT per-point labels did not help; not merging cost -4 pp (not significant); mis-assignment between items with GT shapes is 0.2% (median |partition error| 0.2% against pile error 8.5%); rule c (nearest visible surface) gets 12.4%, matching the learned model. Eleven of 14 unmatched v4 items are same-name touching merges. Visible-region segmentation is not the bottleneck, so every method below that only improves it gets ranked low.

| Method | Input | Code and weights, licence | Would replace | Addresses a measured term? |
|---|---|---|---|---|
| OpenMask3D | fused point cloud `.ply` plus posed RGB-D, SAM | MIT code (https://github.com/OpenMask3D/openmask3d); two Mask3D checkpoints on Google Drive, weights licence not stated; ScanNet200-trained | per-point label voting in `labels.py` | No. Scene-scale model, trained on rooms; our items are 1 to 10 cm. Visible segmentation only. |
| Mask3D | point cloud or mesh | https://github.com/cvg/Mask3D (licence not confirmed here; I believe MIT, memory), ScanNet200 checkpoint | same | No, same reason |
| SAI3D | point cloud, posed images, SAM | https://github.com/yd-yin/SAI3D (licence not confirmed), training-free, superpoint merging with SAM | merge step in `labels.py` | Possibly the same-name touching merge (11 of 14 unmatched) but only if it splits what SAM 3 fragments merge; unproven on food. Cheap to try. |
| SAMPro3D, Segment3D, SAM3D-lift | similar | not opened; links not verified | | Same class as above |
| Gaussian Grouping | multi-view images, SAM masks, video tracker for consistent ids | Apache-2.0 (https://github.com/lkeab/gaussian-grouping) | would need a 3DGS reconstruction per scan; replaces fusion and labels | Gives multi-view-consistent instance ids, which could split same-name touching items; but we measure merge cost at about 4 pp (not significant) and 3DGS gives no metric advantage over LiDAR TSDF |
| SAGA, Feature 3DGS | similar | not opened | | same |
| pix2gestalt | one image plus modal mask | weights on Hugging Face `cvlab/pix2gestalt-weights`; code licence not named on the page; needs 22 to 28 GB VRAM for the demo (https://github.com/cvlab-columbia/pix2gestalt) | would add a hidden-region image per item | Produces an RGB completion, not a metric hidden volume. Our SAM 3D test (even GT shape in the hidden zone gives no gain over one-number footprint correction; ceiling bound 8.6%) says shape information in the hidden region is not the term. Drop. |
| AISFormer, C2F-Seg, amodal SAM variants | one image | not opened | | 2D amodal masks help occlusion order, not volume. Drop. |
| SAM 3 (already used) | image or video, text prompt | SAM License (https://github.com/facebookresearch/sam3), tracking built in, SAM 3.1 adds multi-object tracking | already in `segment.py` | Already used; video tracker could give instance ids that persist across frames and so reduce fragmentation, but fragmentation is not measured as a loss |
| FoodSAM, FoodSeg103 methods | image | not opened | naming and masks | Naming quality (69% correct; wrong name costs median 29% of mass) matters more than mask quality for mass, but that is a recognition problem, not segmentation |

What this means for us: nothing here attacks the pile budget (8.5% of item volume with GT shapes). The one candidate worth a test is a training-free 3D split of merged same-name items (SAI3D, or SAM 3 tracking ids), and only because "per class on the dish" reporting (section 4) removes the need for it. I rank it as a footnote inside proposal 3, not a proposal.

### Q3 Containers

- The only quantitative hidden-floor results I found for containers need a marker. The power-law bowl model z = (r/R)^q H fitted to a paper ruler in the bowl reports simulated errors mostly under 1% and real-bowl volume errors of 3.1% to 26.9%, and notes poor fit for trapezoid bowls and deep plates (https://pmc.ncbi.nlm.nih.gov/articles/PMC11435675/). It is the same functional form as our `dish_surface.revolution_surface` (z = f + (H - f)(r/R)^q), which is a useful independent confirmation of the form but not of our fit, since we fit it to visible wall pixels only.
- Rim-ellipse estimation from single RGB images exists (https://arxiv.org/pdf/2405.07121), useful for scale and tilt, not needed with LiDAR.
- A learned approach predicting rim diameter, base diameter and height from two images and storing results in a reusable bowl database was found in a search snippet; I did not verify the source or accuracy.
- MetaFood 2025 winners use plate and utensil size priors from the web for global scale (https://arxiv.org/html/2602.13041v1); we get metric scale from LiDAR, so this does not help us.
- Nutrition5k, our own single-frame run: bowl surface fit fixed bowls (37.9% to 27.3%) but a fitted dish surface was worse than the ring plane on plates (`results/n5k/README.md`).
- "Empty container first" or before/after is used in hospital tray work (160 to 660 before/after pairs) but I found no accuracy figure for the hidden floor itself.

Our measured container situation: with the GT dish support, bowls go from 62% to 26% and v3 scene totals from 45% to 14%; the revolution-surface fix brought v3 final to 22.9% to 23.8% (harness with all oracles: 16.3%) but v4 only to 39.3%, with plates (40%) and stacked items (47%) unchanged. The remaining dish term is therefore plausibly at most about 7 pp on v3 and unknown on v4. Priors are synthetic (f = 6 mm, q = 3), never tested on a real bowl scan.

What this means for us: a template or retrieval database is the literature's answer, but it needs measured real dishes; the cheap real-world step is to scan 5 to 10 real bowls and plates empty (no marker) and check the fitted profile against the empty scan. That is also the cleanest test of the dish term.

### Q4 Piles, liquids, sauces, small and leafy foods

- Dietary assessment systems mostly estimate portion as bulk (hull or cup) volume with a class bulk density, because cup-based reference tables (USDA household measures) define density that way. Our `MASS_BUDGET.md` measures the same thing: carved volume of a pile is the hull including air between pieces, and pile density rule d_true / d_used is 1.14 to 1.25 with a heavy upward tail.
- The 2026 review flags the convex-hull effect for granular food and mobile LiDAR smoothing (https://arxiv.org/html/2602.05078). A validation guide listed in search results (https://zenodo.org/records/19365861, snippet only) says amorphous foods, liquids and condiments show consistently higher errors.
- Our benchmark's leafy GT is the solid cloth volume, 11.3 times below the envelope the scan measures. Mass uses the bulk rule (envelope times bulk density), so for mass the right comparison is envelope, not solid. Reporting vs envelope moved the harness median from 23.9% to 22.6% (`BEST_RESULTS.md` section 4) and the learned model's leafy error from 969% to 29.8%.
- For fries, salad and rice, per-instance volume is not a physical quantity: items touch, merge and overlap. Per-class volume on the dish and mass are well defined. For sauces, a thin layer rule (footprint times about 8 mm) is already opt-in; it helped sauces on v4 (86.6% to 62.5%) but not significantly overall.
- Acceptable error references: Nutrition5k human baselines 41% (nutritionists) and 53% (non-nutritionists) on dish mass; biomarker studies find 24-hour recalls under-report energy by about 15% to 20% and ASA24 by 15% to 17% (https://pmc.ncbi.nlm.nih.gov/articles/PMC4841923, https://core.ac.uk/download/249017006.pdf; snippet only, full text not read); a children's review reports portion errors over 100% for some foods after training. I did not find a clean dietitian per-item percent error (Pennington searches returned only study descriptions). So a defensible target for a measurement tool is "clearly better than visual estimate, near the noise of the density table": 15% to 20% per dish mass.

What this means for us: stop treating per-instance volume of piles, leaves and sauces as the target. Define pile volume as envelope (bulk) and compare with envelope; report per class on the dish; for mass, the 14% density-table error at oracle volume and name already exceeds any volume gain that remains.

### Q5 Learned alternatives and Bayesian fusion

- Direct regression works at dish level on a closed domain: our DINOv2 head 14.9% mass and ConvNeXt ensembles 9.0% (`results/n5k/README.md`), with geometry-only features at 32% and geometry adding under 1 point to image features. So image appearance carries class-specific thickness and density that depth geometry does not.
- Physical plus learned fusion: PortionNet distils point-cloud geometry into an RGB model (17.4% volume on MetaFood3D, no independent replication; https://arxiv.org/html/2512.22304v1); a preprint PC2FoodNet combines physics volume with direct prediction and adds temperature scaling, conformal sets and heteroscedastic uncertainty to flag cases for review (https://www.preprints.org/manuscript/202608.2273; snippet only, not read).
- Our own learned model is already this kind of fusion (correction on top of the carve, 14.7% [11.8, 18.5] on v4 harness) and the evidence on its limits is solid: learning curve predicts about 14.5% with 2x data and 12.6% with 10x; features of near-identical items differ in true volume by about 8% to 10% (5.6% among the closest fifth); a 3D CNN is 2 to 3 points better on validation but not deployed; it makes single items worse if ungated.
- I found no source for Bayesian shrinkage toward class-typical portions with measurement uncertainty in food volume. This would be our own construction (log-normal class prior times log-normal measurement). The mean APE of the harness learned model falls from 116% to 26% already, which indicates the tails are dominated by small items and leaves, exactly where a class prior would help.
- Sim-to-real: the only transfer test in the literature I know of is single-item LiDAR noise (our verification: drift plus realistic noise gives 8.0% to 8.5% on single items). Our learned model has never seen real depth.

What this means for us: the highest-value learned step is to train on what `run_meal` actually outputs (SAM 3 masks, estimated dish, predicted names), not on harness oracles, then shrink toward class priors and flag uncertain items.

### Q6 Capture and sensor-side changes

- Before/after: the hospital tray RGB-D work uses before/after pairs with weighed plates (https://arxiv.org/pdf/1906.02990). A 2024 Sensors paper differences space volume from pre and post depth images (listing at https://doaj.org/article/c57d0dcbfdc2499296025753d763cf28; accuracy not read). A Pennington SmartIntake pilot (https://clinicaltrials.gov/study/NCT02790502) uses photos before and after eating; no numbers in the registry. Differencing cancels the dish floor, the bulk-versus-solid definition and part of the carve bias, because the same terms appear in both scans. This is the one capture change I can argue from first principles that needs no marker.
- Extra low-elevation views: ruled out by our test (+9.8 pp alone; -1.1 pp n.s. together). Reason it could differ: none found; the hidden base of a pile is not visible from any elevation.
- Spreading items or utensil manipulation: no quantitative source found. It would convert stacked items into isolated ones, where the harness already gets 5.4% to 7.8%, but it changes the user task.
- Known everyday reference: LiDAR already gives metric scale; plate and utensil size priors (MetaFood 2025) are redundant here.
- LiDAR depth enhancement: Prompt Depth Anything (https://github.com/DepthAnything/PromptDA, paper https://arxiv.org/abs/2412.14015) takes an RGB image plus the 192x256 ARKit LiDAR depth and returns metric depth at the image resolution, claims state of the art on ARKitScenes and ScanNet++ (numbers not read), Apache-2.0 code, 340M and 25M checkpoints, plus a "Small-Transparent" checkpoint trained with an iPhone LiDAR simulation; weights licence not stated on the page. It targets our measured sensor problems (1 to 2 pixel edge bleed, 5 mm correlated noise, 256x192 upsampling). Untested on food and on close range 30 to 50 cm; its edge accuracy on glossy or translucent food is unknown. 
- Monocular metric depth as a replacement: Depth Pro (Apple licence not named on the page; https://github.com/apple/ml-depth-pro), MoGe-2 (code MIT, weights licence not stated; https://github.com/microsoft/MoGe), Depth Anything 3 (code Apache-2.0; DA3METRIC-LARGE and BASE and SMALL are Apache-2.0, the large and giant relative models are CC BY-NC; https://github.com/ByteDance-Seed/Depth-Anything-3). With LiDAR present these are only useful as a prompt (PromptDA-style) or edge prior; their metric scale is worse than LiDAR at 40 cm.
- Neural surface or 3DGS versus TSDF: used by food-volume challenge winners (NeuS2 in VolETA, 2DGS in FoodRiddle, and VolE) for single objects with many frames. Our single-item error is 2% to 4% with TSDF and carving, so this is solved for our setting; thin or porous items are not helped by either.

What this means for us: before/after is the capture change with real leverage on plated meals, but it changes the product claim (intake rather than portion). Sensor-side enhancement is worth one cheap test because the floor decomposition is unknown.

### Q7 Other recent work on small items, bowls, sauces, same-name touching instances

- Small items: the 2026 review notes granular and small items are smoothed by LiDAR (https://arxiv.org/html/2602.05078). Our small items are 89% error, mostly sauces, draped pieces and items whose GT is far below the envelope. No method addresses this beyond class priors.
- Bowls: only the ruler-based and database approaches above.
- Sauces: no volume method found; thin-layer rules are our own.
- Touching same-name instances: MetaFood 2025 splits objects with k-means in 3D after joint reconstruction (https://arxiv.org/html/2602.13041v1); Gaussian Grouping and SAM 3 tracking give consistent ids. None is evaluated on touching same-class food.
- Hunyuan3D and One-2-3-45 are the single-image shape backbones in the 2024 and 2025 challenges. These are the same class as SAM 3D, which we have measured as unhelpful.

## 3. THE PLAN

Ranked by expected value. Measured headroom is from our own results; where our data say a term is small, the proposal is low or dropped. Type tags: MEAS = fixes measurement of visible food; CONT = fixes container; HID = fixes hidden volume; TGT = changes the target or metric; CAP = changes capture; ROB = improves robustness.

Validation common to all: develop on v3 dev and the single-item regression sets (NV-3D clean 99, MF3D held-out 63, drifted and 5 mm noise sets, 4 real items). v4 is no longer pristine (it shares 7 of 10 meshes with v3 test and was used in gap diagnostics). For final claims generate a fresh held-out set before looking at any model: seed 3, scene indices 3000 and up (already reserved in `synth_learn/PROTOCOL.md`), TEST_POOL meshes plus genuinely unseen assets. Candidate new assets: the unused MetaFood3D objects (637 to 743 objects, 290 usable with weights in our pipeline, so several hundred are unused if their meshes are usable; unverified) and the per-item `.obj` meshes of the Madima23 plastic meals (https://huggingface.co/datasets/lubnaa25/Madima23, Apache-2.0 on the card, gated). Freeze code and checkpoint hashes first, score once, count looks. The real validation set (20 plates, about 60 items, empty plate scanned first, water displacement and weights, held out from all tuning) is in `results/DATASETS_SURVEY.md` section 4; every real-world claim in this plan depends on it.

| # | Proposal | Type | Targeted term and headroom | Expected gain | Cost |
|---|---|---|---|---|---|
| 1 | Train the learned correction on `run_meal` outputs, not harness oracles | HID, ROB | run_meal 39.3% vs harness learned 14.7% on v4 | v4 run_meal 39% to 20% to 28% | 4 to 6 days, 15 to 25 CPU-hours on cluster, +1 s per scan |
| 2 | Decompose the 8.6% ceiling, then act (PromptDA depth, voxel pitch, pose) | MEAS | ceiling 8.6% (stacked 13% to 17%); single items 8% under noise plus drift | diagnostic: 0 pp; action: 0 to 3 pp | 2 days diagnostic, 3 days action, 5 to 10 GPU-hours |
| 3 | Change reported targets: dish total, per-class on dish, envelope for piles and leaves, mass | TGT | scene total 19% vs per-item 39%; leaf definition 11x; merges 11 of 14 unmatched | removes artefactual error; 39% to about 20% reported without any new algorithm | 1 to 2 days |
| 4 | Dish model: wall-guarded revolution fit plus empty-dish template check on real bowls and plates | CONT | bowls 48%; v3 dish gain was 12.9 pp; v4 only 6.1 pp | 2 to 6 pp on bowls and plates (v4 run_meal), 0 elsewhere | 3 to 5 days plus 1 day to scan dishes |
| 5 | Before/after (empty-dish or leftovers) differencing capture | CAP | dish floor, definition and shell biases cancel | per-item intake error plausibly 5 to 10 pp lower on bowls; unknown | 4 days software, needs real captures |
| 6 | Uncertainty and selective prediction (flag small, topping, leaf, merged, buried items) | ROB | v4 subsets: small 89%, toppings 89%, stacked 46%, large 11% | median error on kept items 14.7% to about 11% to 12%, with 25% to 35% flagged | 2 to 3 days |
| 7 | Class-prior shrinkage for small items, toppings, leaves | HID, TGT | small and toppings 89%; learned model worse on toppings (28.5% to 42.8%) | toppings 43% to 25% to 35%; no effect on large items | 2 to 3 days |
| 8 | 3D CNN item model on the voxel grid in place of the gradient boosting | HID | validation 14.5% vs 17.3% | 1 to 3 pp harness; lower after proposal 1 | 4 to 6 days, 20 to 40 GPU-hours |

### Proposal 1. Train the learned correction on real `run_meal` outputs (HID, ROB)

- Term and headroom: run_meal on v4 is 39.3% per item, scene total 19.1%, while the harness learned model is 14.7%. Attribution (v3): dish dominant; with the dish fixed, the harness terms together account for most of the rest (a, b1, c, d, e, f together take 36.7% to 16.3%). With the dish fixed, the frozen amodal fill already takes v4 39.3% to 28.8%. Plated-item gap in real mode is larger than any other measured term, and none of it needs new science.
- Build: a feature extractor that runs on the real `run_meal` carve state per item (SAM 3 masks lifted by votes, estimated dish surface, names from the namer, own poses and view policy) and writes the same 101 feature columns the harness produces (`pipeline/synth_learn`). Hook: after `carved()` / `item_volume_result` in `foodscan/run_meal.py`, behind a flag like `--learned-volume model.pkl`, with the contact gate that leaves single items untouched (ungated it makes MF3D 7.8% against 3.4%). Regenerate training rows by running `run_meal` on the existing 726 train scenes (about 63 s per scan, so about 13 CPU-hours on the cluster). Train both with GT names and with predicted names to stop name-as-oracle leakage.
- Data and code: all in repo; no external weights.
- Expected gain: v4 run_meal 39.3% moves toward 20% to 28%. The justification: the amodal-fill effect in run_meal (39.3% to 28.8%), plus the learned model beating the geometric stack by 9 points in the harness, minus whatever the real masks, dish and names lose (SAM 3 versus GT masks was 0 pp; dish residual up to about 7 pp). Honest range with transfer risk: 18% to 30%; a null result is possible if run_meal features are too noisy.
- Cost: 4 to 6 engineering days, 15 to 25 CPU-hours, negligible GPU, about +1 s per scan.
- Risks: still simulator-only (sensor too clean: 2 mm white against 5 mm correlated); learned on 46% procedural kinds. Never applied to real plated data. Keep opt-in until the real plate set exists.
- Validation: dev v3 dev only for design; one-shot on the fresh seed-3 set; paired scene-clustered bootstrap versus the no-flag run; run the single-item regression sets to prove no change; real 4 items must be bit-identical (no contact).

### Proposal 2. Decompose the 8.6% ceiling, then spend on whichever term it names (MEAS)

- Term and headroom: GT shape at GT pose still scores 8.6%, even though the scene total is 0.992 of GT and partition error is 0.2%. The pile error (8.5% of item volume) is the carve survivor set against the item's GT shape; the cause is listed as under investigation. This is the largest unexplained term and caps everything else in the budget.
- Build, diagnostic first: rerun the GT-shape ceiling (`pipeline/eval/amodalscene_ceiling.py`) on the same 75 items with (a) noise-free depth, (b) true poses, (c) 1 mm and 3 mm voxels, (d) GT volume defined as envelope for piles. One factor at a time, same items, paired bootstrap. Output: which factor moves 8.6%.
- Action if sensor-bound: add an optional depth preprocessing stage ahead of `foodscan/fuse.py` using Prompt Depth Anything (Apache-2.0 code, Large 340M or Small 25M; https://github.com/DepthAnything/PromptDA) to produce sharp, metric depth from RGB plus the 192x256 LiDAR map. Check the weights licence on Hugging Face before use (not stated on the page).
- Data: no training for the diagnostic; PromptDA runs zero-shot. Single-item and 5 mm sets already exist; the simulated sensor in `mf3d_to_scan.py` is too clean for PromptDA to show a gain, so test on the 4 real items and on Madima23 iPhone 14 Pro LiDAR frames (gated; 20 meals) and compare to ARKitScenes-fitted noise. A simulated test would be circular.
- Expected gain: diagnostic 0 pp by itself. Action: 0 to 3 pp on single items under noise (8.0% to 8.5% currently; target near the 4.9% noise-only number) and 0 to 2 pp on plated items. If the diagnostic says the floor is the GT definition or voxel pitch, the action is a constant change worth up to several pp for free.
- Cost: 2 days diagnostic, 3 days integration, 5 to 10 GPU-hours, PromptDA inference per frame about 0.1 to 0.5 s on a modern GPU (guess, not measured).
- Risks: PromptDA may over-smooth thin or translucent food; its training data are room scenes and synthetic LiDAR; a bad prior can bias volume by a millimetre across a whole surface, which at plate scale is several mL.
- Validation: single-item regression sets clean, drifted, 5 mm, real 4 items; no tuning on plated v4.

### Proposal 3. Change the reported target (TGT)

- Term and headroom: per-item run_meal 39.3% against scene total about 19%; leafy GT is 11.3x below the envelope (the harness leaf row is 969% until scored against the envelope); 11 of 14 unmatched v4 items are same-name merges; the 8.6% ceiling means a per-item 5% claim cannot be reached by any method with this capture.
- Build: reporting code only. Add to the evaluation harness and `run_meal` JSON: dish-total volume, per-food-class volume on the dish (sum of items sharing a name or kind), and for leaf, pile and sauce kinds the envelope as the scored quantity; keep per-item as a diagnostic. Pair with density mass (`carved_mass_volume`) so mass is the end quantity. Optional: a training-free 3D split of merged same-name items (SAI3D or SAM 3 tracking ids) only if per-item reporting is kept.
- Data: none. Code: `pipeline/eval/plated_report.py`, `final_stats.py`.
- Expected gain: reported v4 plated error falls from 39% (per item) toward the scene-total figure of about 19%, and per-class lies between. This is a definition change, not an accuracy improvement, and must be labelled as such.
- Cost: 1 to 2 days.
- Risks: looks like moving the goalposts. Mitigate by reporting both, and by anchoring the new target in literature (dish-level mass in Nutrition5k, goFOOD).
- Validation: same synthetic splits; confirm per-class aggregation on the fresh set; verify the identity that per-class sums equal scene total minus unclaimed.

### Proposal 4. Dish model: guarded revolution fit and a real empty-dish check (CONT)

- Term and headroom: with the GT dish, bowls go 62% to 26% (-36 pp) and v3 scene total 45% to 14%. The revolution surface recovered part of this on v3 (36.7% to 23.8%) but v4 only moved 45.4% to 39.3% (plates 41.6% to 40.3% unchanged). Plate floors are not recovered (GT dish does not help plates in v3 but hurts stacked: 28.5% to 38.4%).
- Build: (a) keep `REV_NEED_WALL = True` and the visible-band gate on the floor clip (already in repo, analysis of the last runs pending); (b) add a template-retrieval step in `foodscan/dish_surface.py` that matches rim radius, rim height and visible wall profile to a small database of measured dishes (the synthetic dinnerware and the real dishes scanned empty), falling back to the power-law fit; (c) report a dish confidence so the learned model can use it as a feature. Real data: scan 5 to 10 real bowls and plates empty (no marker, same orbit) and compare the fitted floor with the empty scan; those become the template database.
- Data and licence: own scans; no external model. The bowl power law (https://pmc.ncbi.nlm.nih.gov/articles/PMC11435675/) supports the form; its authors report poor fit on trapezoid and deep-plate shapes.
- Expected gain: 2 to 6 pp on bowls and plates in v4 run_meal (the residual dish term is bounded above by the v3 harness gap of about 7 pp; v4 unknown), and a real-bowl check that validates or kills the 6 mm and q = 3 priors. Smaller if proposal 1 absorbs it.
- Cost: 3 to 5 days, 1 day to scan dishes, no GPU.
- Risks: priors came from synthetic dinnerware; a deep plate or shallow pasta bowl near the 30 mm rim threshold will be misclassified.
- Validation: dish-support error against GT under items on v3 dev; regression sets (the wall guard keeps MF3D and NV-3D bit-identical, 0 of 551 scans differ); real bowls scanned empty and with water at known depth (a measured volume, no marker).

### Proposal 5. Before/after differencing (CAP)

- Term and headroom: the dish floor, the bulk-versus-solid definition for piles, and carve and shell biases appear in both scans of the same dish and cancel in the difference. This does not reduce the ceiling for a single plate (8.6% at GT shape), because the pile error is item-specific; it reduces systematic error. Magnitude is unknown.
- Build: `foodscan/run_meal.py` gets a `--before` option: run the pipeline on two scans of the same dish, register the dish rim and table, and report per-class volume difference. Registration of two orbits of the same dish uses the existing fusion and ICP on the dish.
- Data: needs real paired scans (eating or removing items), measured by weight. No synthetic test exists; the generator would need a removal step (cheap: drop an item from the scene and re-render).
- Expected gain: unknown; plausible 5 to 10 pp on per-item intake for bowls where the floor was the main error. I do not have a cited accuracy for this approach with LiDAR (the hospital RGB-D tray results are about 15% per food type with weighed plates).
- Cost: 4 days software plus capture; the synthetic removal test is 2 days.
- Risks: changes the product (intake, not plate content); plate may move between scans.
- Validation: synthetic removal on a fresh set, then the 20-plate real set.

### Proposal 6. Uncertainty and selective prediction (ROB)

- Term and headroom: errors are heterogeneous: v4 large items 11%, mid-size 11%, isolated non-leaf 5.4%, small 28%, toppings 43% even after learning, stacked 16%, a long tail. Per-item ambiguity is 8% to 10% (similar features, different volume).
- Build: quantile or residual models alongside the learned model (gradient boosting with quantile loss, or a conformal wrapper calibrated on the validation fold; PC2FoodNet reports this combination, https://www.preprints.org/manuscript/202608.2273, not read). Output an interval and a flag in the `run_meal` JSON; flag items with small volume, topping or leaf kind, merged label, buried status, low dish confidence.
- Data: the 2,435 training items plus validation fold; no external weights.
- Expected gain: median on retained items falls from 14.7% to about 11% to 12% with 25% to 35% flagged (extrapolated from subset medians, not measured). Coverage of an honest 80% interval is the deliverable, not the median.
- Cost: 2 to 3 days.
- Risks: interval coverage in simulation will not transfer to real depth noise.
- Validation: coverage on v3 val and on the fresh set; report coverage and flag rate, not only error.

### Proposal 7. Class-prior shrinkage for small items, toppings and leaves (HID, TGT)

- Term and headroom: small items 89%, toppings and sauces 89% (run_meal); learned model on toppings 28.5% to 42.8% (worse). Absolute volumes are small (median 11 to 34 mL), so the effect on dish-total mass is small. Per-item median is where it shows.
- Build: log-normal class prior on volume per kind (training scenes, or portion data from Nutrition5k ingredient grams and the Food Portion Benchmark, https://huggingface.co/datasets/issai/Food_Portion_Benchmark, CC BY-NC 4.0), combined with the geometric estimate and its measured variance (`hull_excess` residual spread). Hook: final step before mass in `foodscan/density_table.py` or a new `foodscan/prior.py`.
- Expected gain: toppings 43% to 25% to 35%, small items 28% to 20% to 25% in the harness (rough, from shrinking toward the class median; not verified). No effect on large items.
- Cost: 2 to 3 days.
- Risks: shrinkage biases toward the typical portion, which defeats the point of measuring; use only above a measurement-uncertainty threshold.
- Validation: held-out categories (v4 novel is category-disjoint), and a check that large items are unchanged.

### Proposal 8. 3D CNN item model (HID)

- Term and headroom: a 3D CNN on the item grid scored 14.5% against 17.3% for gradient boosting on validation (out-of-fold 14.1% against 15.9%); the learning curve gives 12.6% with 10x data. Expect 2 to 3 points, not ten.
- Build: extend the frozen-model loader in `pipeline/synth_learn` to non-tabular models; deploy behind the same contact gate; train on proposal 1's real-pipeline rows.
- Cost: 4 to 6 days, 20 to 40 GPU-hours. Gain 1 to 3 pp harness, probably less after proposal 1. Risk: more overfitting to the simulator.
- Validation: as proposal 1.

### Dropped or ranked below the cut, with reasons

- SAM 3D or Hunyuan3D or pix2gestalt as hidden-shape or amodal priors: even GT shapes in the hidden zone bound at 8.6%, and SAM 3D shapes are worse than the shape-free rule on stacked items (19.5% against 14.3%). What would be different this time: nothing I found; the new literature (MetaFood 2025 winners) uses the same backbones for single objects.
- Mask3D, OpenMask3D, Segment3D, Gaussian Grouping, SAGA as segmentation replacements: visible segmentation is not the bottleneck (SAM 3 versus GT masks 0 pp; GT labels no help).
- Low-elevation views: measured worse.
- Nearest-visible-surface partition as a headline fix: already implemented; matches the learned model in the harness, but made the one real touching pair worse (kiwi 11.5% to 28.2%, n = 1); its staged evaluation is still running.
- NeuS2, 2DGS, 3DGS in place of TSDF: single items are 2% to 4%.
- Monocular metric depth (Depth Pro, MoGe-2, DA3 metric) as depth replacement: LiDAR is metric already.
- Fiducial markers: rejected by the project, though the ruler bowl method and every checkerboard method in the literature depend on them.

## 4. Should the target change?

Yes, partly. Evidence:
- Even with ground-truth shapes at ground-truth poses, per-item error is 8.6%, and 13% to 17% for stacked items; the learned model's own ambiguity floor is about 8% to 10% (3.4% to 4.7% extrapolated to identical features). A per-item 5% claim on plated meals is not reachable with this capture, and no published system claims it.
- Scene total is right on average (0.992 of GT in the ceiling run; 0.8% bias in the harness) and about 19% in run_meal on v4 (14.9% with amodal fill); the error is in splitting the pile between items, which is the least meaningful quantity for a person.
- Leafy greens, sauces and piles have no unique per-item solid volume (11.3x gap for leaves). For mass, bulk rules apply.
- Mass error is dominated by the density table (14% median at oracle volume and name; 57% to 55% of mass variance) and naming (69% correct; wrong name median 29% mass error), while volume is 4% to 8% of variance for single items. Plated-meal volume of 15% to 20% matters, but only up to the density floor.

Recommended reporting for plated meals:

| Quantity | Report as | Defensible claim now | Condition |
|---|---|---|---|
| Per-item volume | diagnostic, sub-grouped (isolated, stacked, bowl) | harness (oracle masks and dish): about 15% median with the learned model [11.8, 18.5]; isolated items about 5% to 8%; run_meal: 39.3% (28% to 30% with amodal fill), never claim 5% | synthetic only; state benchmark limits (v4 not pristine) |
| Per food class on the dish (envelope for piles and leaves, solid for rigid) | headline for plated food | not yet measured; expected between per-item and dish-total error | measure on fresh set |
| Dish-total volume | headline | about 19% in run_meal v4, 0.8% bias and about 12% to 15% in the harness | synthetic only |
| Dish-total mass | headline | not measured; bounded below by the 14% density floor and by naming; a defensible real claim is 15% to 25% | needs the 20-plate real set |
| Energy | secondary | follows mass; FNDDS lookup floor 2.6% at correct name, kcal error today about 25% to 30% median (MF3D) | needs naming improvements |

Literature comparison: Nutrition5k human mass baselines 41% and 53%; learned overhead RGB-D models 9% to 14%; goFOOD carbohydrate median 7.2 g and volume MARE 19%; hospital tray about 15% per food type; MetaFood 2025 per-item 21%. A dish-level mass claim of 15% to 25% on real plates would beat human visual estimation by about 20 points and sit within the published band; a per-item claim under 20% on real plated food would be on the frontier and should be framed as such. Keep the single-item claim (under 5% on clean and drifted simulated single items; real data n = 4, not a claim) separate.

## 5. What could not be verified

- Hospital tray (Walser et al., 15%): PDF text could not be extracted; figure from a search snippet. Same for the Nutrients four-camera pilot (about 40 g, about 10%), the Mask R-CNN plus Depth Anything V2 result (10.5%), and Sensors 2024 pre/post depth intake accuracy.
- Herzig et al. 2020 and DietSensor: figures from search snippets only; DietSensor's sensor type was not confirmed (not LiDAR).
- goFOOD single-image 2023 results: summary only.
- NuNet 8.72% and DPF-Nutrition 10.6%: taken from our `results/n5k/README.md`, not re-opened.
- Madima 2023 comparative results (LiDAR MAPE): not found; dataset gated.
- Im2Calories depth and volume percent error: not extracted.
- Biomarker under-reporting figures (OPEN 16% to 20%, IDATA 15% to 17%): from search snippets; full texts not read.
- Dietitian per-item portion error: no clean figure found.
- MetaFood 2024 VolETA ranking: the paper's own table says first; the MAPE of 10.973 has unclear aggregation (table notes). Per-tier ININ-VIAUN averages are my sums of their Table 6, whose unit labels look wrong.
- MetaFood 2025: no code found; winning team names not in the paper text I saw.
- Licences not confirmed: Mask3D, SAI3D, SAMPro3D, Segment3D, pix2gestalt code, VolETA repo, Depth Pro, MoGe weights, PromptDA weights, Size Matters repo. Confirmed from pages: OpenMask3D MIT, Gaussian Grouping Apache-2.0, PromptDA code Apache-2.0, MoGe code MIT, DA3 code Apache-2.0 with per-checkpoint weights as listed, SAM 3 under the SAM License.
- OpenMask3D, Gaussian Grouping and pix2gestalt input details beyond the page text; Gaussian Grouping tracker role not confirmed.
- Prompt Depth Anything: benchmark numbers, edge quality on food, and runtime were not read.
- PortionNet (17.4% volume): single paper, no replication; PC2FoodNet: abstract-level snippet only.
- The learned bowl database paper (rim, base, height): seen only as a snippet.
- All our own expected-gain ranges in section 3 are my estimates from our subset tables, not measurements. Proposals 5 and 7 have no measured support yet.
- Whether unused MetaFood3D objects are usable as fresh assets (watertightness, weights) was not checked.
