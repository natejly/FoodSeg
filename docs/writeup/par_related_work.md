# Related work for the density and calorie track and the reconstruction track

This file names the standard works behind the two tracks. For each work it says what the work is and how the tracks relate to it: used by the tracks, different from them, or a possible point of comparison. All works are in `par_references.bib` and are cited here by their keys, in backticks.

How the references were checked. Every entry of the `.bib` file was checked against a page that was fetched: an arXiv abstract page, a DOI registry record, a publisher's or author's page, or the document itself. The note field of each entry names the page. What this file says about a work comes from that page, mostly from the abstract or the official description. It does not rest on the full text. Where a work is described by its title only, the text says so. Statements about the project name the repository file they come from.

What the evidence is. All results of the two tracks come from simulated scenes (renders of scanned food meshes with a simulated LiDAR and simulated pose drift), apart from two weighed real scans of two foods. No cited work was re-run for this file, and no number of this project is compared with a number of a cited work.

The `.bib` file has 47 entries: food datasets 7, density and nutrient tables 8, volume from depth or several views 5, single-image 3D reconstruction and related food work 6, food portion and volume estimation 5, statistics 16.

## 1. The food mesh dataset and other food data with 3D shape or measured volume

### 1.1 MetaFood3D, the dataset both tracks are built on

`chen2024metafood3d` describes MetaFood3D as 743 scanned and labelled 3D food objects in 131 categories (abstract of the paper's second version). The abstract lists nutrition information, weight and food codes linked to a nutrition database, and it lists textured meshes, RGB-D videos and segmentation masks. Both tracks use the dataset as their source of truth. The volume of an object's mesh is the true volume, and the weight and energy on the dataset's sheet give the true density and the true energy density (`docs/KCAL_STAGE.md`, section 0.3). The density track works on 345 of its objects in 75 categories (same section). The reconstruction track works on 46 single-food scenes built from its meshes (`docs/RECON_MOMENT.md`, section 0.4). Both tracks take the scanned volumes as given; no check of them against measured volumes is recorded here. The dataset's licence and the attribution for data in the repository are in `docs/DATA_ATTRIBUTION.md`.

### 1.2 Other datasets with weights or volumes

`thames2021nutrition5k` introduces 5k real food dishes with video streams, depth images, component weights and nutrition annotations, together with a baseline that uses depth (abstract). The repository ran an overhead RGB-D baseline on it earlier (`results/n5k/README.md`); neither track uses it. `tai2023nutritionverse3d` presents 105 3D food models with weight, food name and nutritional value (abstract). The repository's dataset survey notes that the volumes of these models follow from weight and an assumed density (`results/DATASETS_SURVEY.md`, not re-checked against the paper), which would make the set unsuitable for testing densities. `abdurrahman2023madima` compares sensor-, geometry- and neural-based methods for food volume estimation. Its data card describes plastic and real meals recorded by several sensors, with ground-truth volumes. The repository uses it as an external check of volume estimates (`docs/DATA_ATTRIBUTION.md`); neither track uses it.

### 1.3 Data for evaluation and for the sensor model

`haroon2026vole` estimates food volume from images and camera positions captured in free motion on phones with augmented-reality support, and its abstract introduces a new food dataset. A dataset record with the same title and abstract is registered on figshare (`haroon2026voledata`). The repository's notice lists this dataset, under the name Foodkit/VolE, among public data used for evaluation or in simulation (`docs/DATA_ATTRIBUTION.md`). `baruch2021arkitscenes` is an RGB-D dataset captured with the LiDAR of iPads and iPhones, with depth maps from a laser scanner (abstract). It is the public validation data of the repository's LiDAR simulation (`docs/LIDAR_SIM_V3.md`). The calibrated variant of that simulation (`lidar_v3b`) is the second sensor model of the reconstruction track, so that track rests on ARKitScenes indirectly.

## 2. Food density and nutrient tables

### 2.1 Density tables and the density problem

The FAO/INFOODS Density Database Version 2.0 (`charrondiere2012infoodsdensity`) was prepared as a tool to convert volume into weight and the other way round. Its introduction says that it holds 638 food entries in 20 food groups from 11 sources, collected from the literature, national food composition tables and measurements by the authors. The repository's built-in density table cites it to confirm the density of liquids and for a few rows, and an opt-in file of 15 rows is built from it (`data/density/sources.md`). The density track differs in kind. Its measured rows come from dataset objects, as sheet weight divided by mesh volume, and are pulled towards the built-in rule (section 6.2); they do not come from a published table. `stumbo2011density` is the closest paper to the problem the track studies. Its abstract says that estimating food weight from food volume needs the density of the food, and it discusses USDA food tables for foods documented by camera images and default density values. The repository's notes record that several FAO values used for table rows originate from this paper (`data/density/sources.md`).

### 2.2 Other sources of the built-in density table

Most rows of the built-in table come from cup weights in USDA SR Legacy (`haytowitz2019srlegacy`; the repository used the April 2018 release, which the download page of `usda_fdc` lists as the latest). A smaller group of rows comes from the food measures of AUSNUT 2023 (`fsanz2023ausnut`). The repository's notes say that many AUSNUT densities are one value per class of food, and they flag the rows built from such values as estimates (`data/density/sources.md`). The same notes caution that a USDA cup weight is a reasonable stand-in for a pile of food on a plate and not an exact one.

### 2.3 Nutrient tables

The nutrient reference is the USDA Food and Nutrient Database for Dietary Studies (FNDDS), release 2019-2020 (`usda2022fndds`). The page of the USDA's Food Surveys Research Group applies it to the NHANES 2019-2020 survey data and asks users to cite it with the year 2022. The repository holds energy per 100 g for 5,624 foods from this release (`data/fndds/sources.md`). Its own check found that the dataset sheet's energy values agree with these values within 1 % for 98.6 % of the 621 sheet rows that have a code in the table, and for 82.8 % under the 2024 release (same file). The sheet energies therefore rest on the 2019-2020 release. FoodData Central (`usda_fdc`; described in `fukagawa2022fdc`) is the USDA system that distributes FNDDS, SR Legacy and three further data types, according to that paper's abstract. `ahuja2013usda` gives background on the USDA food and nutrient databases. In the density and calorie track the shipped energy lookup (the pipeline's own table, E0) is the main line, and an FNDDS-only lookup (E1) is a labelled secondary (`docs/KCAL_STAGE.md`, amendment A4, item 8).

## 3. Volume from depth or several views

### 3.1 Space carving and the visual hull

`kutulakos2000spacecarving` considers the shape of an unknown scene from photographs taken at known viewpoints. Its abstract proves that one shape, the photo hull, can be computed directly from the photographs and contains every shape consistent with them, and it gives an algorithm called space carving. The keywords of the paper include shape from silhouettes and visual hull. `laurentini1994visualhull` is the standard reference for the visual hull of silhouette images; it is described here by its title only, because no abstract was available. The pipeline's own volume estimate called space carving (CV) is part of the shipped pipeline that both tracks take as given. The reconstruction track uses it as a baseline and mixes it into one arm, the envelope estimate blended with carving (PB075). Whether the pipeline's carving follows the photo-consistency method of the 2000 paper or a depth-based variant is not recorded in the files this note was written from.

### 3.2 Signed-distance fusion of range images

`curless1996volumetric` builds a surface model from groups of aligned range images. Its abstract describes a volumetric representation that is a cumulative weighted signed distance function, and lists the properties the authors want, among them incremental updating and robustness to outliers. It is the standard reference for fusing range data in a signed-distance field (SDF). The midterm's SDF fusion step (S_fuse) combines the meshes that SAM 3D produced for several views of one item in a signed-distance grid (`docs/RECON_EXTENT.md`, section 0.1). The reconstruction track examined that step and several repaired versions of it. The paper is the idea behind the step, and the track did not re-implement the paper. The input also differs: range images in the paper, generated meshes here.

### 3.3 Real-time dense fusion with a depth camera

`newcombe2011kinectfusion` fuses the depth data streamed from a Kinect sensor into one global implicit surface model in real time. It tracks the sensor by aligning each live depth frame to that model with a coarse-to-fine iterative closest point step (abstract). `niessner2013voxelhashing` is a later online system for large scenes, built on a spatial hashing structure that fuses live depth maps into one model (abstract). The tracks differ from both. Camera poses come from the scan (the shipped poses, or the true poses in the pose ladder) and are not tracked by the fusion. The density track does no fusion. These works are the reference point if the thesis discusses what a phone scan could do beyond the pipeline's own fusion.

## 4. Single-image 3D reconstruction as a shape prior

### 4.1 SAM 3D

`samteam2025sam3d` describes SAM 3D as a generative model for visually grounded 3D object reconstruction that predicts geometry, texture and layout from a single image (abstract). Meta's page calls the suite SAM 3D, made of SAM 3D Objects and SAM 3D Body, and says the object model reconstructs masked objects from a single image. The SAM 3D Objects repository names this paper as the one to cite and states the SAM License as its licence. The project calls the model SAM 3D Objects (`docs/model_survey.md`). The reconstruction track takes the SAM 3D mesh of an item as given and asks what to do with it. The questions are how to give it a metric scale (the midterm's extent step, S_ext), how to fuse several views, and, in the track's third stage, how to use only one dimensionless number of the mesh, its fullness (the share of the space under its top surface that is food), together with the scan's own envelope (the envelope-times-fullness arm, P_rho; `docs/RECON_MOMENT.md`, section 0.2). The mesh is a generated shape for the hidden sides and not a measurement, and the track scores it against the true meshes of the dataset.

### 4.2 Segmentation: SAM 3

`carion2025sam3` presents SAM 3, which detects, segments and tracks objects in images and videos from concept prompts such as short noun phrases (abstract). The repository's segmentation stage is documented as SAM 3 / 3.1 text-prompted masks (`README.md`). The reconstruction track scores its arms with true masks and with the pipeline's own masks, so the effect of the segmentation stage on the volume can be read from the difference. Neither track did work on SAM 3 itself.

### 4.3 Several views in a generator

`li2026mvsam3d` is a preprint that adds multi-view fusion and physical plausibility to layout-aware 3D generation such as SAM 3D. According to its abstract it needs no training and fuses the views inside the generator's latent space, weighting each view by how reliable its observation is. This is a different route to the same aim as the midterm's fusion of finished meshes. It could be compared with that fusion on the same scenes; neither track ran it.

### 4.4 Food work with generated meshes and a scale from context

`almughrabi2026perbite` segments with SAM 3, generates a dimensionless food mesh with Hunyuan3D or SAM 3D, takes the metric scale from the plate diameter, removes the plate and integrates the volume of the cleaned mesh (abstract). It reports a state-level volume error of 33.87 % (mean absolute percentage error) on 17 before-and-after pairs. `chen2026implicitscale` is a benchmark for volume estimation from single monocular images of multi-food scenes, where the scale has to come from plates and utensils; its best method reaches 0.21 mean absolute percentage error in volume (abstract). `he2024metafood` reports a 2024 challenge on volume-accurate 3D models from 2D images with a checkerboard as size reference. The reconstruction track sets the scale from a depth scan instead. It therefore asks a different question, and its numbers cannot be put next to these: the data and the scoring differ.

## 5. Food portion and volume estimation from images or depth

### 5.1 Learned and multi-view systems

`myers2015im2calories` recognises the contents of a meal from a single image and predicts nutritional content such as calories (abstract). `dehais2017twoview` builds a dense 3D model from two images of a dish taken with mobile devices and extracts item volumes, with an average error below 10 % on 77 real dishes of known volume (abstract). `herzig2020snaq` tests a smartphone app that combines a depth sensor (an iPhone X with structured light) with computer vision to estimate meal macronutrients by volumetry (abstract). `lo2020review` reviews image-based food classification and volume estimation; its abstract motivates visual dietary assessment by the weaknesses of the 24-hour recall, and the review is an entry point to the wider field.

### 5.2 Single-image portion estimation and the density step

`ma2025mfp3d` estimates volume and energy from one image. It generates a 3D point cloud, extracts features from the point cloud and the image, and regresses the portion (abstract). It is a learned single-image method and differs from this project's chain, which uses a scan, geometry and tables. A comparison would need the same objects and the same scoring. The project's chain turns a volume into energy in two explicit steps: mass is volume times density, and energy is mass times energy per 100 g. The density track's question, how far a density chosen by food name can be trusted, therefore applies to any volume method above that reports a mass or an energy through a density. `stumbo2011density` discusses the same step for camera-based dietary records.

## 6. Statistics the tracks use

### 6.1 The bootstrap and its clustered form

The bootstrap (`efron1979bootstrap`) estimates the sampling distribution of a statistic by resampling the observed sample, and `efron1993introduction` is the standard textbook. Both tracks report percentile intervals from 10,000 resamples that draw whole groups of related items and not single items. The density track resamples whole food families, with a 95 % level (`docs/KCAL_STAGE.md`, section 0.3). The reconstruction track's scoring resamples whole categories (`docs/RECON_MOMENT.md`, item D8). The pipeline lines of the density track resample plates (`docs/KCAL_SESSION.md`). The clustered form is the subject of `field2007bootstrapping`, whose abstract discusses bootstraps for clustered data from one-way arrays and the criteria for a successful bootstrap. `cameron2008bootstrap` is a caution for few clusters: its abstract says that standard asymptotic tests can over-reject with five to thirty clusters, and it proposes bootstrap-based improvements for regression inference. Some of the groups are few: in the density track some food kinds have only two or three families (`docs/KCAL_STAGE.md`, section 9). The percentile intervals here are of medians and means, so that paper's results do not carry over without a check. No simulation of the coverage of these intervals is recorded in the files this note was written from.

### 6.2 Shrinkage

A shrinkage estimator pulls an estimate that rests on little data towards a steadier value. The classic example is the James-Stein estimator (`james1992estimation`, a reprint of the 1961 paper), and `efron1973stein` presents Stein's rule from an empirical Bayes point of view (title only; no abstract was available). A measured density row of the density track is an estimate of this kind. For a food category with n measured objects, the row is the shipped rule's density multiplied by exp(w m). Here m is the mean log ratio of true to shipped density over the category's objects, and w = n t2 / (n t2 + s2) is a weight that grows with n. The variance t2 between families and the variance s2 within families come from a one-way random-effects estimate (`docs/KCAL_STAGE.md`, section 2.3). The weight has the form of an empirical-Bayes shrinkage weight. `gelman2007data` is a textbook on regression and multilevel models (abstract). This note read only titles and abstracts, so it does not say which result of these works applies to the track's recipe. The track compares the shrunk row with the unshrunk row on its own data (`docs/KCAL_STAGE.md`, section 2.5).

### 6.3 Cross-validation and cross-fitting

Cross-validation (`stone1974cross`) judges a prediction rule by fitting it on part of the data and predicting the rest; the abstract applies a generalised cross-validation criterion to the choice and assessment of predictions. `arlot2010survey` surveys cross-validation procedures for model selection and gives guidelines for choosing one by the features of the problem (abstract). The density track leaves out one object to judge a new object of a known food, and one family to judge a new food (`docs/KCAL_STAGE.md`, sections 0.6 and 3.3). `roberts2017cv` says in its abstract that ordinary random cross-validation ignores dependence structures such as hierarchical ones and then underestimates predictive error. That is the reason to leave out whole families when the claim is about a new food. The word cross-fitting appears in the density track's second held-out scoring for the leave-one-object-out part (`docs/KCAL_STAGE.md`, amendment A5.2, and section 9). It comes from `chernozhukov2018double`, whose abstract names the K-fold sample splitting used to avoid overfitting as cross-fitting. The track uses the word for the plain idea of fitting on other objects and does not use that paper's estimator.

### 6.4 Pre-registration and sealed test sets

Pre-registration means writing down the research questions and the analysis plan before the outcomes are seen. `nosek2018prereg` argues in its abstract that this keeps predictions apart from postdictions. `simmons2011false` shows that flexibility in data collection, analysis and reporting raises false-positive rates, and it proposes a remedy based on disclosure (abstract). `dwork2015reusable` addresses a held-out set that is used more than once: its abstract says that data analysis is adaptive in practice and shows how a holdout set can be reused many times safely. Both tracks write dated declarations with a commit before the data are read (`docs/KCAL_STAGE.md`, section 0; `docs/RECON_MOMENT.md`, section 0). The second density scoring was declared and logged before its 102 held-out objects were read, and it was scored once (`docs/KCAL_STAGE.md`, amendment A5). A declaration in a repository is a time-stamped record and not an entry in a public registry. No deposit at a public registry is recorded.

### 6.5 Prediction ranges

Conformal prediction builds prediction intervals with a coverage guarantee that does not depend on a distributional model. `lei2018conformal` presents a framework for distribution-free predictive inference in regression; its abstract analyses full and split conformal inference and states finite-sample marginal coverage. `angelopoulos2023conformal` is a hands-on introduction to conformal prediction and distribution-free uncertainty quantification (abstract). The density track declares its per-item ranges for mass and energy as split-conformal with 80 % nominal coverage, computed from leave-one-family-out log errors, and it then measures their coverage on held-out families (`docs/KCAL_STAGE.md`, section 0.7). The guarantee is about coverage on average over new items. The coverage measured on held-out families is therefore reported next to the nominal level.

## 7. Not verified

### 7.1 Works that could not be checked and are not in the `.bib` file

- James and Stein, "Estimation with Quadratic Loss", the original 1961 paper in the proceedings of the Fourth Berkeley Symposium on Mathematical Statistics and Probability. Tried: the Project Euclid chapter page (no text returned), its PDF (the site answered with a bot-protection page, which was not bypassed), zbMATH Open (HTTP 403) and a web search (several pages give volume 1, pages 361 to 379, but none is an official page that could be fetched). The `.bib` file holds the 1992 reprint (`james1992estimation`), which was checked in the DOI registry.
- The name Foodkit. The pages fetched for `haroon2026vole` and `haroon2026voledata` do not use it; the name is the repository's (`docs/DATA_ATTRIBUTION.md`).
- Not attempted: TRELLIS and Hunyuan3D (named in `docs/model_survey.md` and `docs/synthetic_data.md` as other single-image 3D generators); SimpleFood45, ECUSTFD and the Food Portion Benchmark (surveyed in `results/DATASETS_SURVEY.md`, not used by either track); the handbook sources of the built-in density table (Rahman 2009, Choi and Okos 1986, Katz and Labuza 1981; `data/density/sources.md`); NuNet and Prompt Depth Anything (named in the midterm's list `docs/midterm/thesis/refs.bib`, outside the six groups). That midterm list marks several author lists as unchecked and was not used as a source; the works it shares with this file (SAM 3, SAM 3D, MetaFood3D, MFP3D, VolE) were checked again from fetched pages.

### 7.2 Entries that were checked only in part

- Several publishers refused automated access or returned no text: ACM, IEEE, Springer, Oxford University Press, Taylor and Francis, Science, SAGE, Wiley, PubMed (cookie wall), the Computer Vision Foundation's site, JMIR and Project Euclid. For these works the DOI registry record served as the page, with Europe PMC as a second record where the work is indexed there. The abstracts used above are the ones the registry or Europe PMC holds. `laurentini1994visualhull` and `efron1973stein` had no abstract on any fetched page, and `efron1993introduction` is a book; they are described by title only.
- `charrondiere2012infoodsdensity`: the pages of the FAO repository answered HTTP 403. The PDF was read at the FAO document address that the FAO/INFOODS page links for Version 2 (title page, copyright page and introduction).
- `chen2024metafood3d`: the dataset's own page has an expired certificate and was not fetched. The licence stated in `docs/DATA_ATTRIBUTION.md` (CC BY-NC 4.0) was therefore not read from that page.

### 7.3 Pages that disagreed, and which one the entry follows

- `newcombe2011kinectfusion`: the DOI record lists Fitzgibbon second and spells Kohli as "Kohi". The first page of the paper and the Microsoft Research page list Fitzgibbon last and spell Kohli correctly. The entry follows the paper.
- `stone1974cross`: the DOI record gives pages 111 to 133 (without the discussion); the first page of the JSTOR copy gives 111 to 147. The entry follows JSTOR.
- `baruch2021arkitscenes`: the arXiv page and the NeurIPS 2021 page (Datasets and Benchmarks Track) list the same eleven authors in a slightly different order. The entry follows arXiv.
- `haroon2026voledata` and `haroon2026vole`: the dataset record spells the second author "Al Mughrabi", the journal record "AlMughrabi". Each entry follows its own record.
- `gelman2007data`: the record dates the online edition 2006, and its abstract says first published in 2007. The entry says 2007.
- `efron1993introduction`: the Springer record gives 1993 and the record of the Chapman and Hall/CRC reissue gives 1994. The entry follows the Springer record.
- Preprint and journal titles differ in `chernozhukov2018double` and `angelopoulos2023conformal`, and in capital letters only in `lei2018conformal` and `haroon2026vole`. The entries use the journal title and say what the preprint's title is.
- The repository's note on the FAO database (`data/density/sources.md`) gives a repository address that ends in ap805e. The FAO/INFOODS page links the Version 2 PDF under ap815e, which is the document that was read. The ap805e address could not be opened (HTTP 403), so it is not known whether it is the same document.

## 8. Open questions

1. Which version to cite when a work exists as a preprint and as a published paper. The `.bib` file cites the published version when a DOI record exists and gives the arXiv number as `eprint`.
2. SAM 3D: the arXiv paper has a second version (2 June 2026). Which release the midterm's runs used is not recorded in the files this note was written from.
3. Whether the pipeline's space carving follows the photo-consistency method of `kutulakos2000spacecarving` or a depth-based variant. The methods file of the kit should say.
4. Which FAO document the repository's density note means (ap805e or ap815e, section 7.3).
5. Whether the coverage of the percentile bootstrap with few families was checked by simulation (section 6.1). If not, the thesis should state it as a limit.
6. The licence of MetaFood3D (CC BY-NC 4.0) is taken from the repository's notice and not from the dataset's page (section 7.2).
7. SR Legacy can be cited by its data record (`haytowitz2019srlegacy`, year 2019 in the DOI registry) or by the April 2018 FoodData Central download that the project used. The entry's note gives both pages.
8. The note field of every entry carries the verification record. A bibliography style that prints notes will print it; rename the field before the final build.
9. Other chapters of the thesis may cite the same works, for example for sensors and segmentation. If the same work then appears under two keys in two `.bib` files, merge the keys.
10. No deposit of the pre-registered analyses at a public registry is recorded (section 6.4). Whether to deposit one is the owner's decision.
