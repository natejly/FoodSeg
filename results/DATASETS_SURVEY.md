# Datasets that could help FoodSeg: verified survey and integration plans

Written 2026-11-11 from primary sources (project pages, arXiv, GitHub/HF cards, figshare/GCS APIs). Nothing was downloaded beyond page text and JSON file listings. Every claim marked "(memory)" or "(unverified)" was not confirmed from a source I could open; section 5 lists them all.

Gap key. G1 real food with measured volume/mass, ideally multi-view or RGB-D, ideally plated. G2 realistic phone LiDAR noise (fit a sensor model). G3 more 3D food shapes with true geometry. G4 naming/recognition data. G5 density and portion-weight references. G6 real plated meals with per-item or per-dish nutrition truth.

## Headline

1. No public dataset gives what G1 really needs (real food, iPhone LiDAR orbit, measured per-item volume, plated). The nearest is **Madima23** (real iPhone 14 Pro LiDAR depth, 20 meals, 10 plastic replicas and 10 real, ground-truth meshes), but it has two views per meal at 40 and 60 cm, not an orbit, and its truth comes from a 360-degree photogrammetry reconstruction, not from a scale or water displacement.
2. For G2 the best public source is **ARKitScenes** (iPad Pro LiDAR depth paired with Faro laser depth), with **Madima23** as a close-range cross-check. Both are indirect: ARKitScenes is room-scale (1 to 4 m, my assumption, not checked) and Madima23 truth is a reconstruction.
3. A finding that removes a tempting route: the MetaFood3D "RGBD videos" were captured with the Record3D app on an iPhone, but this repo already found that their depth frames are colourised 8-bit JPEGs with no intrinsics (`results/metafood3d/README.md`). They are not metric depth. I found nothing in the paper or project page that says raw depth or poses are released (the paper says pose alignment to the scans was labour-intensive and gives no method). Do not plan on them.
4. A discrepancy to check with the user: the brief says Nutrition5k imagery download failed, but `results/n5k/README.md` documents a finished overhead RGB-D run (2,754 train + 507 test dishes, 1.9 GB of overhead `rgb.png` + `depth_raw.png`, 25.8 to 53.7 percent mass MAPE depending on estimator). I also confirmed today that the public GCS bucket answers (HTTP 200 on the 181.4 GB tarball header, and per-dish file listings work). So Nutrition5k is available, and a previous run exists in this worktree; only the cluster copy status is unknown to me.
5. Water-displacement truth exists openly for exactly one food set I could find, **Foodkit** (21 single items, CC BY 4.0, 9.4 GB), but it ships ARKit poses and images without depth, so it cannot be fed to a depth-carving pipeline as is.

## 1. Summary table

| Name | Year | Size | Modalities | Ground truth and how measured | Licence / access | Gaps | Verdict |
|---|---|---|---|---|---|---|---|
| Madima23 (HF `lubnaa25/Madima23`) | 2023 (HF updated 2025-02) | 20 meals, 1,026 files; download size not stated | iPhone 14 Pro LiDAR RGB + depth (`real_depth.npy`) + mask; RealSense D455 RGB-D; OnePlus 7 Pro stereo; single iPhone image; per-item GT `.obj` meshes | Volume in an xlsx; derived from 360-degree 3D reconstruction (ReCap files present), not from displacement | Apache-2.0 on the card; gated "auto" (accept terms on HF) | G1 (weak), G2 (close range) | **Use now** |
| ARKitScenes (Apple) | 2021 | 5,047 captures of 1,661 scenes; 3DOD part 623.4 GB; upsampling subset 2,257 captures of 841 scenes | iPad Pro LiDAR depth 256x192 + confidence, wide RGB, ARKit poses; Faro laser depth projected to 1920x1440 | Laser-scanner geometry (device truth) | Apple custom licence, non-commercial (read from LICENSE file); open download script | G2 | **Use now** (a few scenes) |
| ScanNet++ v2 | 2023 | 460 scenes, 3.7M iPhone frames | iPhone RGB-D, DSLR, sub-mm laser scans, poses | Laser scans | Terms of Use, account + application, personal token | G2 | Use later (fallback to ARKitScenes) |
| Nutrition5k | 2021 | 5,006 plates; 181.4 GB full; overhead RGB-D 1.9 GB | 4 side RGB videos; overhead RGB + RealSense depth (capped 0.4 m) | Per-dish mass, kcal, macros; per-ingredient mass; USDA nutrient values; weighing method not described on the GitHub page | CC BY 4.0; public GCS bucket (verified reachable) | G6, G4, G5 (ingredient grams) | **Use now** (already run once in this repo) |
| Foodkit (VolE) | 2025-26 | 21 items, about 20,600 images; 9.4 GB zip | Video frames, ARKit camera poses, masks; no depth | Volume: water displacement, 5 repeats, stated +-5 mL; mass: scale | CC BY 4.0, figshare open | G1 (no depth), G5 | Use later (density/volume table); cannot run pipeline |
| MetaFood3D (MF3D) | 2024 | 637 objects/108 categories (page, v1) or 743/131 (v2 paper) | Revopoint POP 2 meshes, Blender renders, Record3D RGBD videos, point clouds | Weight recorded at collection; sheet volume equals mesh volume (repo check) | CC BY-NC 4.0; request form | G3, G5 | Already in use; RGBD videos: skip |
| MetaFood 2025 multi-food (Kaggle) | 2025 | 10 scenes, 24 objects | Monocular images; no scale reference | Reference meshes from a high-precision 3D scanner; volume and Chamfer scoring | Kaggle competition; licence and test-GT release unverified | G3 (small) | Skip (no depth, tiny) |
| MetaFood 2024 challenge (MTF) | 2024 | 20 scenes (8 easy about 200 frames, 7 medium 30 images, 5 hard 1 image) | RGB, masks, depth images (source unstated), reference board | Volumes from scanned meshes | Via workshop site; open status unverified | G1 (weak) | Skip |
| NutritionVerse-Real | 2024 | 889 images, 251 dishes, 45 food types | RGB, human masks, dietary metadata; no depth listed | Each ingredient hand-weighed; nutrition from labels / Canada Nutrient File | Kaggle open; licence not read | G6, G4 | Use later |
| NutritionVerse-Synth | 2023 | 84,984 images, 7,082 scenes | Synthetic RGB, depth, masks | Synthetic; dietary values assigned | Kaggle | Synthetic only | Skip |
| NutritionVerse-3D | 2023 | 105 meshes | Meshes | Mass from scale; volume = mass / assumed density (your finding) | already used | G3 | Already in use |
| NutritionVerse-Thali | n/a | n/a | n/a | n/a | Not found in two searches | n/a | Not verified to exist |
| Food Portion Benchmark (FPB) | 2025 | 14,083 images, 138 classes, 12.2 GB | Top + four side views; RealSense D455 and smartphones; depth maps not confirmed | Each item weighed (S/M/L portions), weight in label files; no volume | CC BY-NC 4.0, HF, not gated; test labels hidden | G4, G5, G6 (weight only) | Use later |
| SimpleFood45 | 2024 | 513 images, 12 food types, 45 items | Galaxy S22 Ultra RGB, checkerboard; no GT depth | Volume from a Revopoint POP2 scan of each food; energy from FNDDS, weight method not stated | Purdue project page; link not fetched | G1 (RGB only) | Skip |
| ECUSTFD | 2017 | 2,978 images, 19 food types | iPhone 4s / 7 top + side photos with a 1-yuan coin | Mass: electronic scale; volume: drainage, authors say less reliable than mass | Download link not found by me | G1 (RGB only) | Skip |
| OmniObject3D | 2023 | 6,000 objects, 190 categories | Meshes, point clouds, renders, real videos | Professional scanner geometry; metric scale and food count unverified | OpenXLab; licence not stated | G3 | Use later, only if food count and scale check out |
| CO3Dv2 | 2021 | 5.5 TB full, 8.9 GB single-sequence subset | Multi-view video, poses, MVS point clouds | Reconstructed, probably not metric (memory) | CC BY-NC 4.0 for code; dataset terms unverified | none | Skip |
| Google Scanned Objects | 2022 | over 1,000 household items | Scanned meshes | Geometry only | Creative Commons | none (not food) | Skip |
| Objaverse / XL | 2022-23 | 800K+ models | Sketchfab meshes | None (no volume or mass); mixed per-object licences | CC per object | none | Skip |
| FoodSeg103/154 | 2021 | 9,490 images, 154 ingredient classes | RGB + pixel masks | Masks | Zip + GitHub; licence not stated | G4 (segmentation) | Already in use |
| Food2K, Food-101, ISIA-500, VireoFood-172, UECFoodPix | various | Food2K about 1M images, 2,000 classes | RGB + labels (UECFoodPix masks) | Labels | Not verified individually | G4 | Use later only if the naming model is retrained |
| FAO/INFOODS Density DB v2.0 | 2012 | Excel + user guide | Table | Compiled from literature, national tables, author measurements | FAO open access | G5 | Already in use |
| USDA FoodData Central (SR Legacy, FNDDS) | ongoing | n/a | Tables | Household-measure gram weights | Public domain (memory) | G5 | Already in use |
| AUSNUT | n/a | n/a | Tables | Not opened | Not verified | G5 | Use later if a gap shows |
| MyFoodRepo, FoodNExTDB, MealRec, Recipe1M | various | n/a | Mostly RGB images / recipes, no depth, no per-item measured volume | Not opened | not checked | Irrelevant to volume or LiDAR | Skip |

## 2. Per-dataset notes

### 2.1 Madima23 (best new find)
- URL used: https://huggingface.co/datasets/lubnaa25/Madima23 (card text blocked by HTTP 429 on the page and by gating on the raw README; I read the HF JSON API and file list instead, plus a web-search summary of the paper abstract).
- What it is. Companion data of Abdur Rahman, Papathanail, Brigato, Mougiakakou, "A Comparative Analysis of Sensor-, Geometry-, and Neural-Based Methods for Food Volume Estimation", MADiMa 2023 (DOI 10.1145/3607828.3617794; the ACM page returned 403, so the abstract came via search snippets). Card says Apache-2.0, copyright University of Bern ARTORG. Gated "auto".
- Structure (from the file list, 1,026 files). `Plastic Food/Meal00..09` and `Real Food/Meal10..19`. Each meal has sub-folders per sensor, each with `40` and `60` (distance in cm per the search summary; I did not see this stated on the card). LIDAR folders hold `image_1_original.png` (RGB), `image_1_original_depth.png`, `real_depth.npy`, `mask.png`, `details.txt`. Also INTELRS (RealSense D455) folders, `.json` files, `.rcm` files, and for the plastic meals per-item `*_GT_RECAP/*/*.obj` meshes (Meal00: MashedPotato, Tenderloin, a "Scaled" combined mesh). One `Volume GT Meals _ MADIMA2023.xlsx`.
- Ground truth. Abstract (via search) says GT volumes come from 360-degree views reconstructed in 3D. The presence of ReCap `.rcm` files suggests photogrammetry; I did not read the paper's methods. So volume is measured-by-reconstruction, with unknown error. For plastic foods the object is rigid and matte, so reconstruction is probably accurate; for real food, less so. Not water displacement. Not mass.
- Serves. G1 (weakly, 20 meals, plated), G2 (iPhone LiDAR vs a mesh at 40 and 60 cm, which is the right working distance for you; the 60 cm and 40 cm captures bracket your 30-50 cm orbit elevations).
- Cannot do. Only two views per meal (so carving gets one or two views; expect the pipeline to fall back to plane closing, which over-counts about 24 to 40 percent per your own results, so the dataset will mostly test plane closing plus the hidden-volume correction). Orbit behaviour, pose drift, and pose refinement cannot be tested. Plastic food has no density question. No per-item mass.
- Open question. Whether poses and intrinsics are included (`details.txt` content not seen; the gating blocked it).
- Integration effort. Small: write `pipeline/eval/madima_to_scan.py` that converts `real_depth.npy` + RGB + mask + intrinsics into the scan format (one or two frames, pose from `details.txt` or identity with plane fit), runs `run_meal --names` with the masks, and scores per-item volume against the xlsx (per meal) and per-item meshes (plastic meals). About 1 to 2 days. For G2 add an ICP of LiDAR points to the GT mesh to get residuals (extra 1 to 2 days; ICP error will be a floor on the estimated noise).
- Storage. 1,026 files, so file-count impact is negligible. Total GB not verified (PNG/npy/obj plus jpg, a guess is below a few GB).

### 2.2 ARKitScenes (Apple)
- URLs used: https://github.com/apple/ARKitScenes, https://raw.githubusercontent.com/apple/ARKitScenes/main/DATA.md, `.../depth_upsampling/README.md`, `.../LICENSE`, https://arxiv.org/abs/2111.08897.
- What it is. 5,047 captures of 1,661 scenes. Depth from the LiDAR of iPads/iPhones; high-resolution depth from a stationary laser scanner. The upsampling subset (2,257 captures, 841 scenes) pairs the 256x192 LiDAR depth and its confidence with a 1920x1440 depth image "projected from the mesh generated by Faro's laser scanners". PNG uint16 depth in millimetres, confidence uint8 (0 low to 2 high), `.traj` poses, `.pincam` intrinsics. The 3DOD set is listed at 623.4 GB; no size is given for the upsampling subset.
- Licence. Apple custom licence, non-commercial use only, modifications allowed (summary of the LICENSE file; not legal advice). Paper is CC BY 4.0, which is unrelated to the data licence. My memory of "CC BY-NC-ND" for the data is not supported by what I read; trust the LICENSE file.
- Gaps. G2. This is the only open source I found with real Apple LiDAR depth, confidence, poses and an independent laser reference at scale.
- Limits. Room scenes at 1 to 4 m (my assumption from the genre; not stated in what I read), not 0.3 to 0.5 m food scenes. It is an iPad Pro generation sensor, not necessarily your phone. Registration of the laser depth to the iPad frames is not described in the pages I read.
- Integration (G2 noise model). Download about 20 scenes of the upsampling subset with `download_data.py`. For each frame, resample the Faro depth to 256x192 (or upsample LiDAR to the high-res grid), form the residual `r = d_lidar - d_faro`, mask pixels with no laser return, then fit by range bin, by incidence angle, by distance to a depth discontinuity (edge halo), and by confidence level. Estimate the spatial autocorrelation with an empirical variogram and fit an AR / Gaussian-process noise field. Replace the 2 mm white noise in `pipeline/eval/mf3d_to_scan.py` with the fitted model and re-run the MF3D held-out set. Effort 3 to 5 days. Storage 10 to 30 GB, but the file count per scene is thousands of PNGs, so convert each scene to one `.npz` on scratch (not project storage) and keep only the fitted parameters.
- What it would let you claim. "The simulator's depth noise is calibrated against a laser reference" instead of "matches my 4-item real scans". It cannot validate behaviour at food distance without Madima23.

### 2.3 ScanNet++ v2
- URLs: https://scannetpp.mlsg.cit.tum.de/scannetpp/ , https://arxiv.org/abs/2308.11417.
- 460 scenes, 3.7M iPhone RGB-D frames (abstract does not say LiDAR; I believe iPhone 13 Pro LiDAR, memory), 33 MP DSLR, sub-millimetre laser scans. Access by account and application with a personal token; "ScanNet++ Terms of Use". Download size not stated.
- Same use as 2.2 but with a phone, and with sub-mm laser truth. Heavier (application, much larger raw data, per-scene registration). Use only if ARKitScenes residuals look inconsistent with your real-scan sigma of 5 mm.

### 2.4 Nutrition5k
- URLs: https://github.com/google-research-datasets/nutrition5k; GCS API listing and a HEAD on `https://storage.googleapis.com/nutrition5k_dataset/nutrition5k_dataset.tar.gz` (both worked today).
- 5,006 plates in cafeterias. Four side RGB videos (no depth) and overhead RGB + raw 16-bit RealSense depth (1 m = 10,000 units, capped at 0.4 m). GT: per-dish total mass, kcal, fat/protein/carb, and per-ingredient mass and macros, nutrient per gram from USDA. CC BY 4.0. The page does not say how mass was measured (I recall incremental weighing as ingredients were added; unverified).
- In this repo: `results/n5k/` already holds an overhead run. Best estimator there is mask-area-only with per-ingredient fractions at 25.8 percent mass MAPE, and a depth/volume estimator is worse (34 to 54 percent), because a single overhead frame plus plane closing over-counts.
- Serves G6 (per-dish kcal/mass truth on 5,006 real meals), G4 (ingredient names), partially G5 (ingredient grams give per-ingredient mass shares, not density).
- Cannot do. Real orbit scans, per-item volume (only dish mass), phone LiDAR (RealSense stereo depth at 0.4 m, different noise).
- What it would let you claim. A dish-level mass and kcal number on public data that anyone can reproduce, measured against a published baseline. Use it to show "the single overhead path vs published methods" only; it cannot support the orbit pipeline claims.
- Integration. Mostly done. Remaining: package the 507 test dishes as scan directories (one frame, identity pose) so the same `run_meal` entry point is scored, and add an `error_budget` row. 1 to 2 days. Overhead subset 1.9 GB on cluster scratch.

### 2.5 Foodkit (VolE)
- URLs: https://umairharon.github.io/VolE/ , https://arxiv.org/html/2505.10205v1 , figshare API for DOI 10.6084/m9.figshare.31158847 (read today), Sci Rep page https://www.nature.com/articles/s41598-026-38756-5 (blocked by a login redirect, not read).
- 21 food objects (apple, orange, avocado, lemon, donut, pear, samosa, apple pie, falafel, banana, chocolate cake, croissant, panettone, bread and others), 715 to 1,209 images per item, about 20,600 total. Phone running an ARKit app (model not named), 360-degree video, ARKit camera poses, masks from FoodMem. GT volume by water displacement repeated five times with a stated error of +-5 mL, mass on a scale. Figshare: CC BY 4.0, one zip of 9,401,102,652 bytes, published 2026-01-27.
- Depth. The authors call the framework depth-free, and the figshare description says it avoids depth sensors; no depth maps are described. I did not open the zip, so I cannot rule out depth files.
- Serves. A measured-volume plus measured-mass table of 21 items (a small G5 contribution: true bulk density of whole items, including bakery goods where you only have estimates). It also gives real ARKit poses with free-motion capture. It does not serve G1 directly because the pipeline needs depth.
- Caveat. A +-5 mL error on items of 50 to 300 mL is up to 10 percent, comparable to your target; it limits what a 3 to 5 percent claim can mean.
- Integration. (a) Density table: 1 hour, no download needed beyond the spreadsheet if one exists inside the zip. (b) Not usable by the depth pipeline without producing depth by photogrammetry, which would test a different pipeline. Storage 9.4 GB, tens of thousands of image files: extract to scratch, keep only metadata.

### 2.6 MetaFood3D and the MetaFood challenges
- URLs: https://lorenz.ecn.purdue.edu/~food3d/ (certificate expired; I read it with curl -k), https://arxiv.org/html/2409.01966v2, https://arxiv.org/html/2407.09285v1, https://arxiv.org/html/2602.13041v1.
- Dataset facts. Page: 637 objects, 108 categories; v2 paper: 743 objects, 131 categories, 220 food items (so your count of 290 usable with weight is a subset). Labels: Revopoint POP 2 turntable mesh, RGBD video standard and flipped, FNDDS code, energy/protein/carb/fat, weight (g), Blender renders with camera parameters, fiducial images. The paper does not list volume as a label. License CC BY-NC 4.0, request form.
- RGBD videos: Record3D iPhone app, two spirals ending overhead; phone model, LiDAR vs TrueDepth, frame rate, intrinsics and poses are not stated. Your repo found the delivered depth is colourised 8-bit with no intrinsics. Verdict: not metric. If you want to double check, a 10-minute look at one object folder is enough; I did not.
- MetaFood 2024 challenge (arXiv 2407.09285): 20 scenes in three tiers, GT volume from scanned meshes, camera/scanner not named, reference chessboard, data release status unverified. The "Physically Informed" title belongs to the 2024 edition only.
- MetaFood 2025 (arXiv 2602.13041, Kaggle `3d-reconstruction-from-monocular-multi-food-images`): 10 curated multi-food scenes, 24 objects drawn from MF3D, plates and utensils, scale references removed, reference scans for volume MAPE and Chamfer. Top MAPE 0.21. Kaggle data page rendered no content to me, so size, licence and test-GT availability are unverified. It has no depth, so it does not help the LiDAR pipeline.

### 2.7 NutritionVerse family
- URLs: https://arxiv.org/abs/2309.07704, https://arxiv.org/abs/2401.08598, Kaggle `nutritionverse/nutritionverse-real` (title only came back).
- Real: 889 images of 251 dishes, 45 food types, ingredients hand-weighed, nutrition from packaging or the Canada Nutrient File, human masks. RGB only as far as I can see. Good for G6 naming plus per-dish mass check on a VLM namer, no geometry.
- Synth: 84,984 renders from 7,082 scenes, with depth and masks, synthetic only.
- 3D: 105 meshes, already in use; volume is mass over an assumed class density (your finding). Thali: no source found.

### 2.8 Food Portion Benchmark (FPB, Kazakhstan, ISSAI)
- URLs: https://huggingface.co/datasets/issai/Food_Portion_Benchmark, https://arxiv.org/abs/2502.12524 (not read; listed on the card), HF API (cc-by-nc-4.0, not gated).
- 14,083 images, 138 classes, 12.2 GB; top-down and four side views from RealSense D455 and smartphones. Depth maps not confirmed (file names with "Depth" exist inside the RGB folder as jpg). Each item weighed, binned small/medium/large. Test labels hidden.
- Use. Portion-weight priors and naming for a region-specific cuisine; G5/G4 only. No volume, no LiDAR.

### 2.9 SimpleFood45 and ECUSTFD
- SimpleFood45 (https://arxiv.org/html/2404.12257v2; project page https://lorenz.ecn.purdue.edu/~gvinod/simplefood45/ not fetched). 513 images, 12 food types (45 items), Galaxy S22 Ultra, checkerboard reference. Volume is from a Revopoint scan of each food, so it is derived like MF3D. Energy comes from FNDDS using weight. No GT depth. Skip.
- ECUSTFD (https://ar5iv.labs.arxiv.org/html/1705.07632). 2,978 images, 19 food types, top and side photos with a one-yuan coin (25 mm), mass by scale, volume by drainage with a stated reliability limit. Old phones, RGB only, no repository link reachable by me (the GitHub URL I tried was 404). Skip.

### 2.10 Shape sources for G3
- OmniObject3D (https://omniobject3d.github.io/, https://arxiv.org/abs/2301.07525). 6,000 scanned objects, 190 categories, meshes + point clouds + videos. Food categories, metric scale and licence are unverified. No mass. A 1 hour check of the category list and one mesh's bounding box would settle whether it adds food shapes.
- CO3Dv2 (https://github.com/facebookresearch/co3d, https://arxiv.org/abs/2109.00512). 50 COCO categories, about 19,000 videos in v1; v2 about 2x sequences; 5.5 TB. The page did not list categories or the depth source. I believe the reconstructions are not metric (memory), so no volume truth. Skip.
- Google Scanned Objects (https://arxiv.org/abs/2204.11918) is household items, not food. Objaverse has food models of mixed quality and licence and no physical labels. Skip both.
- MF3D itself remains the only large real-scanned food mesh set with weights; the learned plated-volume model gets more shape variety more cheaply by using the existing 290 meshes in more arrangements than by adding Objaverse shapes of unknown scale.

### 2.11 Naming and density
- FoodSeg103/154 (https://xiongweiwu.github.io/foodseg103.html): 9,490 images, 154 ingredient classes; zip from SMU repository and GitHub `LARC-CMU-SMU/FoodSeg103-Benchmark-v1`; licence not stated. Food2K (about 1M images, 2,000 categories; a mirror lists 64 GB), Food-101, ISIA-500, VireoFood-172, UECFoodPix: not opened individually. These are recognition datasets with no scale or mass; they matter only if you retrain the namer. For the "wrong name costs 29 percent of mass" gap, the better test set is the plated, per-item-named data in Nutrition5k and NutritionVerse-Real.
- FAO/INFOODS Density Database v2.0 (https://openknowledge.fao.org/items/256c4538-66c3-4143-a937-da3cf6a74318): Excel and user guide; already in your `data/density/sources.md`. I did not re-verify the "638 foods" count.
- USDA FoodData Central: already used. AUSNUT: not opened.
- No public dataset I found measures the packing effect (whole produce vs cup of chunks, or plated heap vs measuring cup). That is a gap only your own measurements can fill (section 4).

## 3. Ranked recommendation

### Rank 1. Madima23 (G1 weak, G2 close range)
Steps. (1) Accept the HF gate and pull the dataset to cluster scratch (1,026 files). (2) Check `details.txt` for poses and intrinsics; if absent, derive intrinsics from the depth PNG size and assume a pinhole of the iPhone 14 Pro (state it). (3) Write the one-or-two-view loader and run `run_meal` with ground-truth masks and oracle names; score against the xlsx (10 real, 10 plastic meals) and, for the plastic meals, against per-item mesh volumes. (4) Register LiDAR points to the GT meshes (ICP with a scale-free rigid fit) on the 10 plastic meals and tabulate residual mean, sigma, autocorrelation length and edge-halo width at 40 and 60 cm.
Produces. First real-LiDAR volume error on more than the current 4 items, with an independent truth, and a close-range noise estimate to compare with 5 mm.
Claim enabled. "On public real iPhone LiDAR captures with independent reference geometry, the single-/two-view path has X percent median volume error." It cannot support the orbit claim or any mass claim.
Effort 3 to 5 days. Storage under a few GB, about 1,000 files.

### Rank 2. ARKitScenes upsampling subset (G2)
Steps in 2.2. Produces a fitted noise model (range-dependent sigma, correlation length, edge-halo width, confidence behaviour) and a re-run of the MF3D/NV-3D benchmarks under it, to replace the "drift plus 5 mm noise gives 8 percent" scenario with a measured one.
Claim enabled. "Simulator noise is fitted to laser-referenced LiDAR data, not hand-set." Cannot establish food-distance behaviour, so pair with Rank 1.
Effort 3 to 5 days. Storage 10 to 30 GB for about 20 scenes, converted to a few npz files; keep file count small.

### Rank 3. Nutrition5k overhead test split (G6, G4)
Steps. Package the 507 test dishes as one-frame scans, run the current default, report dish mass and kcal MAPE next to the published baselines, and add the naming-error decomposition (true ingredient names vs VLM names). Re-use `results/n5k/`.
Claim enabled. A reproducible dish-level number on 5,006-plate public data, labelled as an overhead single-view result.
Effort 1 to 3 days. Storage 1.9 GB (overhead) on scratch.

### Rank 4. Foodkit (G5 small, G1 only for depth-free methods)
Steps. Download the figshare zip to scratch, extract only the spreadsheet or metadata, add 21 measured (volume, mass) rows to a "measured density" check against your table for apple, orange, banana, bakery items. Do not plan a pipeline run unless the zip contains depth.
Claim enabled. A few measured whole-food densities from an independent source, with +-5 mL volume uncertainty stated.
Effort half a day to look; 9.4 GB transfer.

### Rank 5. Food Portion Benchmark (G4/G5/G6 weight only)
Steps. Use the label files for per-class weight distributions to set the portion prior and to test whether your density-times-volume mass matches measured item weights where a volume proxy exists. Skip if the thesis stays on Western cuisine.
Effort 1 to 2 days; 12.2 GB.

Not ranked but worth a one-hour check each: OmniObject3D food categories (G3), the raw contents of the MF3D RGBD video folder for one object (to confirm the depth is not metric).

## 4. What no existing dataset provides, and a minimal capture protocol

Not found anywhere I looked. (a) Real iPhone LiDAR orbit scans of food with per-item measured volume and mass. (b) Plated multi-item scenes with per-item volume truth. (c) Measured packing density for plated food (heap vs cup). (d) Close-range (30 to 50 cm) LiDAR noise against sub-millimetre truth for food-like surfaces (translucent, wet, glossy). (e) Repeated scans of the same plate to separate sensor noise from pose-drift error.

Minimal protocol (about 2 to 3 days of capture).
1. Sample size. 20 plates, 2 to 4 items each, so about 60 items. This gives a median error bootstrap interval of roughly +-2 to 3 points if the underlying spread is like your simulated tails (a rough estimate, not computed). Include 6 raw/whole items, 6 cooked pieces, 4 piled foods (rice, salad, pasta, chopped vegetables), 4 bakery items.
2. Per-item truth before plating. Mass on a 0.1 g scale. Volume by water displacement (Archimedes on a scale, item sealed in a thin film or vacuum bag, subtract the bag volume; resolution about 0.1 mL for items above 50 mL). For piles that cannot be sealed, record cup-fill volume and mass (pours into a graduated cylinder) to get a measured packing density, and photograph the pile.
3. Calibration objects. 5 known-geometry solids (sphere, cylinder, cube, a half-sphere cap, a tapered cup) with CAD volumes, ideally 3D-printed in PLA at food scale from MF3D meshes (volume then known to about 1 percent). Scan them on the same table, same orbit, on the same phone, 3 repeats each. They give the sensor noise and the full pipeline error with exact truth and are the cheapest way to separate sensor error from food optics. Note PLA is opaque, so subsurface scattering effects of food are not captured; add the real foods in step 2.
4. Per scan record. ARKit RGB, depth, confidence, poses, intrinsics (the app already does this), phone model and iOS version, lighting, plate type and whether on a towel, and a scan of the empty plate and empty table first (gives the dish surface truth). 3 scans per plate at different start points to measure repeatability. No fiducial markers (poses from software only, as decided).
5. Nutrition truth. Kcal derived from weight times the FNDDS or label value; state clearly it is derived, as in Nutrition5k and NutritionVerse-Real.
6. Held-out discipline. Fix the analysis plan and the code version before the first plate is scanned; hold out all 20 plates from any tuning.

## 5. Things I could not verify

- Madima23: the full dataset card (HTTP 429 on the page; README gated), the paper text and method (ACM 403), how the xlsx volumes were measured beyond "360-degree views reconstructed in 3D" from search snippets, whether intrinsics and poses are provided, the unit of the folders `40` and `60` (centimetres per the search summary only), total GB.
- MF3D: whether Record3D depth was LiDAR or TrueDepth, and whether any raw `.r3d` data, intrinsics or poses exist (not stated in the paper or page; this repo found colourised 8-bit depth). Object count discrepancy (637/108 on page vs 743/131 in v2) is as published.
- MetaFood 2024 and 2025: data release status, licence, test-set truth, Kaggle data page content (rendered empty).
- Nutrition5k: how dish masses were measured (the GitHub page does not say; the paper was not opened), whether the cluster copy exists.
- NutritionVerse-Real: licence (Kaggle page returned only the title), whether any depth exists. NutritionVerse-Thali: no source found.
- ECUSTFD: current download location (the GitHub URL I tried returned 404; TIB lists `ECUSTFD-resized` and a DOI, 10.57702/lu87nf50, not opened).
- SimpleFood45: that the download link works; how weight was measured.
- Foodkit: whether the 9.4 GB zip contains depth; Sci Rep page was not readable.
- ARKitScenes: the data licence beyond the LICENSE file summary (non-commercial); capture distances; how Faro depth is registered; download size of the upsampling subset; whether iPhone data exists (the abstract says iPads and iPhones).
- ScanNet++: that the iPhone depth is LiDAR (memory), download size.
- OmniObject3D: food categories, metric scale, licence. CO3D: category list (memory says it includes fruit, donut, cake, hot dog), depth origin, dataset licence. Google Scanned Objects: categories and exact licence. Objaverse: food count.
- FAO/INFOODS: "638 foods" and units (taken from your sources file); AUSNUT; USDA licence (memory: public domain); Food2K, ISIA-500, VireoFood-172, UECFoodPix, MyFoodRepo, FoodNExTDB, MealRec, Recipe1M: not opened; verdicts for those are judgement only.
- FPB: whether depth maps are included, and the full text of arXiv 2502.12524.
- The arXiv 2607.16514 (July 2026) paper on geometry-enhanced portion estimation for multimodal LLMs and the 2025 LiDARCalorieCam slides: seen only as search hits; the three benchmarks named in 2607.16514 and any released data are unknown.
