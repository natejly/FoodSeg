# Data attribution and licences

This repository is non-commercial research code and results of a senior thesis. It contains no mesh file, texture, photograph or depth map of any third-party dataset. It does contain tables (CSV, JSON, Markdown) with values that come from, or were computed from, third-party data, a small number of figures that this project rendered from simulated scenes, and three small point-cloud files (see MetaFood3D). This file says which, from where, and under which licence.

## MetaFood3D (CC BY-NC 4.0)

- Source: Yuhao Chen, Fengqing Zhu and co-authors, "MetaFood3D: 3D Food Dataset with Nutrition Values", arXiv:2409.01966 (2024), https://arxiv.org/abs/2409.01966 (full author list there). Dataset page (Purdue University): https://lorenz.ecn.purdue.edu/~food3d/
- Licence: Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0), https://creativecommons.org/licenses/by-nc/4.0/
- What is here: per-object values in result tables: object identifier and category name, the volume of its mesh, the weight and energy values of the dataset's nutrition sheet, and numbers computed from them, for example under `results/mf3d/`, `results/metafood3d/`, `results/voldial/`, `results/s3deasy/` and `results/s3dfit/`. Also figures (plots, contact sheets, overlays) rendered by this project from simulated scenes that contain processed MetaFood3D meshes, and three point-cloud files (`results/metafood3d/e2e/diag/overlay/*.npz`) that hold, for three objects, a point sample of the reference geometry and this project's fused reconstruction.
- Changes made: meshes were cleaned, scaled and placed in simulated scenes (`docs/synthetic_data.md`, `docs/MF3D_SINGLE.md`); volumes were computed from the processed meshes. The tables are selections and derived quantities, not the dataset.
- Terms: these tables, figures and point-cloud files are shared under CC BY-NC 4.0 for non-commercial use, with this attribution. The code of the repository is not covered by that licence.

## MADiMa '23 food volume dataset (CC BY-NC 4.0, research only)

- Source: "A Comparative Analysis of Sensor-, Geometry-, and Neural-Based Methods for Food Volume Estimation", Abdur Rahman, Papathanail, Brigato, Mougiakakou, 8th International Workshop on Multimedia Assisted Dietary Management (MADiMa '23), doi 10.1145/3607828.3617794. Data: Hugging Face `lubnaa25/Madima23`, copyright 2023 University of Bern, ARTORG Center for Biomedical Engineering Research (Lubnaa Abdur Rahman, Ioannis Papathanail, Lorenzo Brigato, Stavroula Mougiakakou).
- Licence: CC BY-NC 4.0, https://creativecommons.org/licenses/by-nc/4.0/ ; non-commercial research use only (commercial use needs a separate agreement with the University of Bern).
- What is here: this project's per-item volume estimates and their percentage errors against the dataset's reference volumes, and summary numbers (`results/madima/`), plus two derived plots. No image, mesh, depth map or spreadsheet of the dataset is included.

## Open-licence assets (Poly Haven, Google Scanned Objects, ambientCG)

Sources and licences: `docs/OPEN_ASSETS.md`. No asset file is in the repository; simulated renders that use them appear as figures only.

## Other public datasets

Other public datasets (for example Nutrition5k, NutritionVerse-3D, Foodkit/VolE) were also used for evaluation or in simulation. Their sources and licences, as read by the project, are in `results/DATASETS_SURVEY.md`.

## Model outputs

No SAM 3D mesh and no SAM 3 mask of third-party or simulated data is stored here: only numbers computed from them, and figures that display them. SAM 3 masks of the project's own scans (`results/realcheck/raw/masks_root/`) are stored as JSON.

A rights holder who thinks something here should not be public can open an issue on this repository (https://github.com/natejly/FoodSeg/issues).
