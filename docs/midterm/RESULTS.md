# Results (midterm draft)

All numbers below were read from the cited file or cluster log. `LOGS` = `/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/` and `CL` = `/nfs/roberts/project/cpsc4900/cpsc4900_njl36/` on Bouchet. Cluster-only files are noted as such. "Truth" for the real scans is `data/demo_truth.json`: kiwi 95 g / 90.5 mL, sweet potato 270 g / 252 mL, meal 365 g. The 270 g was confirmed by Nate on 2026-10-18; the Oct 17 report's 280 g / 375 g was an error.

## 1. VLM naming benchmark
Source: `CL/results/naming/<model>/<prompt>/<dataset>/summary.json` (cluster only; local copy has only `results/naming/side_examples/`). Matching is by bge-large embedding similarity at threshold 0.7, "items" variant. Nutrition5k = 507 test dishes (single overhead view). Mass-R = mass-weighted recall. Prompts: `base` = item list; `atomic` = decomposed items plus hidden ingredients (METHODS.md section 4).

### 1a. Nutrition5k, single view, tau 0.7
| Model | Prompt | P | R | F1 | Mass-R |
|---|---|---|---|---|---|
| Qwen3-VL-8B | base | 0.813 | 0.566 | 0.603 | 0.718 |
| Qwen3-VL-8B | atomic | 0.828 | 0.620 | 0.647 | 0.764 |
| Qwen3-VL-8B (JSON-schema constrained) | atomic | 0.824 | 0.618 | 0.645 | 0.760 |
| Qwen3-VL-32B-FP8 | base | 0.753 | 0.539 | 0.568 | 0.679 |
| Qwen3-VL-32B-FP8 | atomic | 0.715 | 0.627 | 0.610 | 0.756 |
| Gemini 3 Flash (preview) | base | 0.830 | 0.598 | 0.631 | 0.770 |
| Gemini 3 Flash (preview) | atomic | 0.806 | 0.660 | 0.662 | 0.820 |
| gpt-6-luna | base | 0.757 | 0.530 | 0.566 | 0.664 |
| gpt-6-luna | atomic | 0.764 | 0.602 | 0.614 | 0.719 |
| gpt-6.1-sol | base | 0.761 | 0.558 | 0.584 | 0.715 |
| gpt-6.1-sol | atomic | 0.807 | 0.657 | 0.660 | 0.814 |

Reading: `atomic` raises F1 for all models (+0.03 to +0.08 at tau 0.7: Qwen-8B +0.04, Qwen-32B +0.04, Gemini +0.03, luna +0.05, sol +0.08). Best F1 is 0.66 (Gemini 3 Flash, gpt-6.1-sol). Adding hidden ingredients ("items+hidden") raises recall but lowers precision (for example Gemini atomic: P 0.643, R 0.781, F1 0.627). Parse failure rate is 0 to 0.2%.

### 1b. FoodSeg103, atomic prompt, tau 0.7 (2135 images)
| Model | P | R | F1 |
|---|---|---|---|
| Qwen3-VL-8B | 0.721 | 0.754 | 0.728 |
| Qwen3-VL-32B-FP8 | 0.657 | 0.741 | 0.685 |
| Gemini 3 Flash | 0.646 | 0.766 | 0.691 |
| gpt-6-luna | 0.717 | 0.771 | 0.732 |
| gpt-6.1-sol | 0.688 | 0.804 | 0.727 |

![The atomic prompt raises F1 for every model; prompt matters more than model choice.](figures/results_naming.png)
*The atomic prompt raises F1 for every model; prompt matters more than model choice.*


### 1c. Multi-view naming (overhead + 4 side frames), Nutrition5k, atomic, 474 dishes
Source: `CL/results/naming/multiview/<model>/atomic/n5k/summary.json`; single-view comparison on the same dishes from `.../<model>/atomic/n5k_sub/summary.json` where present.
| Model | Views | P | R | F1 | Mass-R |
|---|---|---|---|---|---|
| Qwen3-VL-8B | 1 | 0.828 | 0.631 | 0.656 | 0.773 |
| Qwen3-VL-8B | 5 | 0.864 | 0.657 | 0.685 | 0.818 |
| Gemini 3 Flash | 1 | 0.807 | 0.670 | 0.669 | 0.828 |
| Gemini 3 Flash | 5 | 0.799 | 0.685 | 0.673 | 0.849 |
| gpt-6.1-sol | 1 | 0.804 | 0.668 | 0.666 | 0.818 |
| gpt-6.1-sol | 5 | 0.816 | 0.722 | 0.709 | 0.871 |

![Extra side views help Qwen3-VL-8B and gpt-6.1-sol; Gemini barely changes (y-axis truncated at 0.5).](figures/results_naming_multiview.png)
*Extra side views help Qwen3-VL-8B and gpt-6.1-sol; Gemini barely changes (y-axis truncated at 0.5).*


Not measured: naming on real plates (the real scans used hand-typed names); naming latency/cost (the `cost` field in the summaries is empty). The Oct 17 report quotes predicted-kcal/g MAE of 0.38-0.50 against a true mean of 1.44; I did not find that field in the summary files, so it is unverified here.

### 1d. LaTeX writeup
```latex
\subsection{Vision-language naming}
% Source: RESULTS.md section 1a-1c. Cluster results; the local copy only holds examples. The predicted-kcal/g MAE in the Oct 17 report is unverified and not used.
I benchmarked five vision-language models on Nutrition5k (507 test dishes, single overhead view) and FoodSeg103 \citep{wu2021foodseg103} (2135 images). A predicted name counts as correct when its bge-large embedding similarity to a ground-truth item is at least 0.7. I report precision (P), recall (R), F1 and mass-weighted recall (Mass-R), which weights each ground-truth item by its mass. The base prompt asks for an item list. The atomic prompt asks the model to decompose composite dishes into short names, and it also returns a hidden-ingredient list. The numbers below score the item list only. Parse failures stay between 0 and 0.2\%.

\begin{table}[t]
\centering
\small
\caption{Nutrition5k naming, single view, threshold 0.7.}
\label{tab:naming-n5k}
\begin{tabular}{llcccc}
\toprule
Model & Prompt & P & R & F1 & Mass-R \\
\midrule
Qwen3-VL-8B & base & 0.813 & 0.566 & 0.603 & 0.718 \\
Qwen3-VL-8B & atomic & 0.828 & 0.620 & 0.647 & 0.764 \\
Qwen3-VL-32B-FP8 & base & 0.753 & 0.539 & 0.568 & 0.679 \\
Qwen3-VL-32B-FP8 & atomic & 0.715 & 0.627 & 0.610 & 0.756 \\
Gemini~3 Flash & base & 0.830 & 0.598 & 0.631 & 0.770 \\
Gemini~3 Flash & atomic & 0.806 & 0.660 & 0.662 & 0.820 \\
gpt-6-luna & base & 0.757 & 0.530 & 0.566 & 0.664 \\
gpt-6-luna & atomic & 0.764 & 0.602 & 0.614 & 0.719 \\
gpt-6.1-sol & base & 0.761 & 0.558 & 0.584 & 0.715 \\
gpt-6.1-sol & atomic & 0.807 & 0.657 & 0.660 & 0.814 \\
\bottomrule
\end{tabular}
\end{table}

The atomic prompt raised F1 for every model, by 0.03 to 0.08 (Qwen3-VL-8B +0.04, Qwen3-VL-32B-FP8 +0.04, Gemini~3 Flash +0.03, gpt-6-luna +0.05, gpt-6.1-sol +0.08), so the prompt mattered more than the model. The best F1 was 0.66 (Gemini~3 Flash and gpt-6.1-sol). Scoring the hidden list as well (items+hidden) raises recall and lowers precision; for Gemini~3 Flash it gave P 0.643, R 0.781 and F1 0.627. Constrained JSON-schema decoding barely changed Qwen3-VL-8B (F1 0.645 against 0.647). Qwen3-VL-8B is the model in the pipeline because it is open and runs locally, and its F1 is 0.647.

\begin{table}[t]
\centering
\small
\caption{FoodSeg103 naming, atomic prompt, threshold 0.7 (2135 images).}
\label{tab:naming-foodseg}
\begin{tabular}{lccc}
\toprule
Model & P & R & F1 \\
\midrule
Qwen3-VL-8B & 0.721 & 0.754 & 0.728 \\
Qwen3-VL-32B-FP8 & 0.657 & 0.741 & 0.685 \\
Gemini~3 Flash & 0.646 & 0.766 & 0.691 \\
gpt-6-luna & 0.717 & 0.771 & 0.732 \\
gpt-6.1-sol & 0.688 & 0.804 & 0.727 \\
\bottomrule
\end{tabular}
\end{table}

The ranking on FoodSeg103 differs from Nutrition5k. gpt-6-luna (0.732) and Qwen3-VL-8B (0.728) lead, gpt-6.1-sol follows at 0.727, and Gemini~3 Flash sits in the middle at 0.691.

\begin{table}[t]
\centering
\small
\caption{Single versus multiple views on Nutrition5k, atomic prompt, 474 dishes. Five views are the overhead frame plus four side frames.}
\label{tab:naming-mv}
\begin{tabular}{lccc}
\toprule
Model & Views & F1 & Mass-R \\
\midrule
Qwen3-VL-8B & 1 & 0.656 & 0.773 \\
Qwen3-VL-8B & 5 & 0.685 & 0.818 \\
Gemini~3 Flash & 1 & 0.669 & 0.828 \\
Gemini~3 Flash & 5 & 0.673 & 0.849 \\
gpt-6.1-sol & 1 & 0.666 & 0.818 \\
gpt-6.1-sol & 5 & 0.709 & 0.871 \\
\bottomrule
\end{tabular}
\end{table}

Side views help Qwen3-VL-8B and gpt-6.1-sol, and Gemini~3 Flash barely moves (Figure~\ref{fig:naming}, right). I did not measure naming on real plates, because the two real scans used hand-typed names. \todo{naming accuracy on real weighed meals once more scans exist}

\begin{figure}[t]
\centering
\begin{minipage}[b]{0.49\textwidth}\includegraphics[width=\textwidth]{figures/results_naming.png}\end{minipage}\hfill
\begin{minipage}[b]{0.49\textwidth}\includegraphics[width=\textwidth]{figures/results_naming_multiview.png}\end{minipage}
\caption{Naming benchmark. Left: effect of the prompt on F1. Right: single versus multiple views (y-axis truncated at 0.5).}
\label{fig:naming}
\end{figure}
```

## 2. Nutrition5k 2D regression baseline
Source: `results/n5k/phase3/metrics.json` (committed 81826e8), `docs/n5k_preregistration.md`, `results/n5k/README.md`, `EXPERIMENTS.md`. MAE as percent of the test mean, 507 official test dishes.

### 2a. Phase 3 (pre-registered, test evaluated once)
| System | mass % | kcal % | fat % | carb % | protein % | mean5 |
|---|---|---|---|---|---|---|
| Pre-registered 15-model equal-weight ensemble | 9.51 | 12.82 | 20.61 | 19.40 | 19.69 | 16.41 |
| Group A1 (ConvNeXt-XL log, 5 seeds) | 9.63 | 12.86 | 21.05 | 19.48 | 20.16 | 16.63 |
| Group A2 (ConvNeXt-L raw, 5 seeds) | 9.56 | 13.18 | 20.78 | 20.03 | 19.61 | 16.63 |
| Group B1 (ConvNeXt-XL 80 epochs, 5 seeds) | 9.62 | 12.83 | 20.64 | 19.21 | 19.87 | 16.43 |
| NuNet, published best (arXiv:2406.01938) | 8.72 | 12.80 | 19.67 | 18.66 | 18.42 | 15.65 |
| Nutrition5k paper baseline (arXiv:2103.03375) | 13.7 | 16.5 | - | - | - | - |

The ensemble is behind NuNet on every target; kcal is 0.02 points behind. NuNet's test set may differ slightly from `depth_test_ids`.

### 2b. Phase 1 (validation only; cited from `docs/progress_report_2026-10-17.md` 4.6, not re-read from the Phase 1 summaries)
Best ConvNeXt-XL (log loss): val mean5 12.08 at 40 epochs, 11.34 at 80 epochs. SigLIP2-L 14.43, DINOv3-L 15.03, ConvNeXt-XXL 16.18. Phase 2 trained 15 full-data models (3 configs x 5 seeds).

### 2c. Validation vs test gap
Source: `results/n5k/phase3/val_test_gap.md`. Validation mean5 11.19, test 16.41. The nearest-train capture-time gap has median 36 s for val and 255 s for test. Reweighting val to the test gap distribution gives 17.4 (5 bins) to 17.9 (3 bins), so at least 90% of the gap is sibling leakage.

![Pre-registered 15-model ensemble on the 507 official test dishes, behind NuNet on every target (left); validation is optimistic because sibling dishes leak across the random split (right).](figures/results_n5k_phases.png)
*Pre-registered 15-model ensemble on the 507 official test dishes, behind NuNet on every target (left); validation is optimistic because sibling dishes leak across the random split (right).*


### 2d. Earlier pre-registered 16-model average (rounds 1-14)
Source: `docs/progress_report_2026-10-20.md` 3(a) (from `results/n5k/README.md`): mass 9.0, kcal 13.1, fat 21.2, carb 19.7, protein 20.4 percent. Rounds 7-11 selected ensembles on test, so only this fixed-rule average is quoted.

## 3. Density fit on Nutrition5k
Source: `CL/results/n5k/density_fit/summary.md` (cluster only; job `n5kdens-29907960`). Test mass MAE, 507 dishes, overhead-frame volume; "true fractions" means the dish's true ingredient mass fractions are used (oracle on food identity).

| Estimator | true fractions | names + typical fractions |
|---|---|---|
| (a) one global density (0.467 g/mL) | 69.7 g / 35.1% | - |
| (b) USDA prior | 86.1 g / 43.4% | 93.8 g / 47.2% |
| (b2) USDA x one scalar (0.79) | 60.4 g / 30.4% | 62.8 g / 31.6% |
| (c) fitted per-ingredient density | **48.2 g / 24.3%** | 49.8 g / 25.1% |
| (d) repo `eval.density` (ridge to global) | 46.1 g / 23.2% | 48.5 g / 24.4% |

![Fitted per-ingredient densities roughly halve the mass error of the USDA prior on Nutrition5k; these are effective top-view densities and are not reused in the 3D pipeline.](figures/results_density_fit.png)
*Fitted per-ingredient densities roughly halve the mass error of the USDA prior on Nutrition5k; these are effective top-view densities and are not reused in the 3D pipeline.*


USDA bias: median fitted/USDA ingredient density 0.92 (p10-p90 0.58-1.19); the USDA prior predicts +27% mass (median, train). Fitted values are effective top-view densities, not material or bulk densities, so they should not be reused in the 3D envelope path.

## 4. Real scans: SAM 3 pipeline (`run_meal`)
Source: `results/real_meals/<scan>/result.json` (general whole-item fix), `result_default_density.json` (before), `docs/progress_report_2026-10-17.md` 4.3. Scans: 20261017_212836_scan (plate, 292 frames) and 20261017_213105_scan (paper towel, 207 frames). SAM 3 returned exactly two food instances per scan. Both scans have healthy ARKit tracking and use ARKit poses. `real_meal.sbatch` passes `--no-nutrition`, so these results have no kcal; kcal is in section 7.

| Scan | Item | Envelope mL | Solid est. mL (/1.28) | Density g/mL | Mass g | Truth g | Error |
|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 121.2 | 94.7 | 1.0 | 94.7 | 95 | -0.3% |
| 212836 | sweet potato | 287.4 | 224.5 | 1.1 | 247.0 | 270 | -8.5% |
| 213105 | sweet potato | 271.4 | 212.0 | 1.1 | 233.2 | 270 | -13.6% |
| 213105 | kiwi | 103.9 | 81.2 | 1.0 | 81.2 | 95 | -14.6% |

Totals: 341.7 g (212836, -6.4% vs 365 g) and 314.4 g (213105, -13.9%). Volume check against 90.5 mL (kiwi) and 252 mL (sweet potato): envelope volumes are +34% / +14% (212836) and +15% / +8% (213105); the /1.28 solid estimates are +5% / -11% and -10% / -16%.

Before the fix (pile density 0.613 g/mL, both items named "fruit"): total 250 g (212836) and 230 g (213105), about -32% and -37% vs 365 g; per-item masses 64-176 g (Oct 17 report 4.3). The envelope-to-solid ratio 1.28 comes from synthetic shapes and slightly over-corrects the sweet potatoes.

## 5. Real scans: SAM 3D mesh volumes
Source: `results/sam3d_real/<scan>/volumes.json` and `rows.json` (jobs `sam3d_real-29926504`, `sam3d_real_an-29926784/-29927020`). Truth: kiwi 90.5 mL, sweet potato 252 mL. 2-3 frames per item. Modes: `pm` = SAM 3D conditioned on the LiDAR pointmap; `mono` = SAM 3D's own MoGe depth. `raw` = ICP scale; `extent_matched` = mesh rescaled to the LiDAR extent. Median over frames; error vs truth volume.

| Scan | Item | TSDF envelope mL | pm raw | pm extent-matched | mono extent-matched |
|---|---|---|---|---|---|
| 212836 | kiwi | 121.2 | 129.6 (+43.2%) | 100.9 (+11.4%) | 105.4 (+16.5%) |
| 212836 | sweet potato | 287.4 | 289.2 (+14.8%) | 264.8 (+5.1%) | 239.2 (-5.1%) |
| 213105 | kiwi | 103.9 | 137.6 (+52.1%) | 84.3 (-6.9%) | 87.0 (-3.8%) |
| 213105 | sweet potato | 271.4 | 243.3 (-3.4%) | 265.7 (+5.5%) | 274.7 (+9.0%) |

Reading: the best mode (extent-matched) is within 3.8-16.5% of truth on all four items. The raw pointmap mode over-counts the kiwi by 43% and 52% because the mesh scale follows the pointmap and not the LiDAR extent; the raw mono mode has no usable scale (errors of order 10^4 %, for example 9659 mL for a 90.5 mL kiwi). Frame-to-frame spread of the median is 5-11% for `pm` and up to 61% for raw `mono`. TSDF envelope volumes are +8% to +34% over truth, so the SAM 3D extent-matched volumes are closer for the kiwis and similar for the sweet potatoes. Only 4 items in 2 scans: this is an anecdote, not a benchmark. Visuals: `results/sam3d_real/<scan>/fig_*.png`.

## 6. Nutrition5k ensemble on the real scans
Source: `results/real_alt/n5k/summary.json` (job 29917459, `real_n5k.sbatch`). 15-model Phase 2 ensemble, truth 365 g. The quoted camera height is 0.319 m (matched pixel scale); 0.359 m is a sensitivity check.

| Scan | cam_h m | Mass g | kcal | Error vs 365 g | Per-model SD g |
|---|---|---|---|---|---|
| 212836 (plate) | 0.319 | 172.3 | 251.1 | -52.8% | 9.5 |
| 212836 | 0.359 | 141.7 | 209.7 | -61.2% | 9.2 |
| 213105 (paper towel) | 0.319 | 142.0 | 247.9 | -61.1% | 10.1 |
| 213105 | 0.359 | 115.3 | 212.6 | -68.4% | 7.9 |

The error is a shared bias (per-model SD about 10 g), caused by the domain gap and a meal outside the training mass range. No kcal truth was computed for these scans.

## 7. End-to-end demo (job 29970341)
Source: `results/demo/<scan>/nutrition.{md,json}` (written by `pipeline/eval/demo_report.py`), job 29970341, both scans. Names came from the VLM (Qwen3-VL-8B-Instruct, `names_source: vlm`, 1.6-3.6 s per scan); nutrition from `data/nutrition_local.csv`. Errors below are computed here from those values and `data/demo_truth.json` (truth 270 g sweet potato, confirmed).

Truth kcal and macros (per-100 g rows from the CSV applied to the true masses, 95 g kiwi + 270 g sweet potato): kiwi 58 kcal (P 1.1, C 13.9, F 0.5); sweet potato 232 kcal (P 4.2, C 54.3, F 0.1); meal 290 kcal (P 5.3, C 68.2, F 0.6).

### 7a. Per item
| Scan | Item | Vol mL (truth) | SAM 3D pm mL | Mass g (truth) | Mass err | kcal (truth) | kcal err | P / C / F g |
|---|---|---|---|---|---|---|---|---|
| 212836 plate | kiwi | 122 (90.5), +35% | 101, +11% | 95 (95) | 0% | 58 (58) | 0% | 1.1 / 14.0 / 0.5 |
| 212836 plate | sweet potato | 288 (252), +14% | 265, +5% | 248 (270) | -8% | 213 (232) | -8% | 3.9 / 49.9 / 0.1 |
| 213105 paper towel | kiwi | 104 (90.5), +15% | 84, -7% | 81 (95) | -15% | 49 (58) | -15% | 0.9 / 11.9 / 0.4 |
| 213105 paper towel | sweet potato | 271 (252), +8% | 266, +6% | 233 (270) | -14% | 200 (232) | -14% | 3.7 / 46.9 / 0.1 |

![FoodScan vs weighed truth per item and per meal: meal mass is 6% low on the plate and 14% low on the paper towel, every error is an under-estimate, and the plate kiwi is exact (kcal follows mass).](figures/results_demo_vs_truth.png)
*FoodScan vs weighed truth per item and per meal: meal mass is 6% low on the plate and 14% low on the paper towel, every error is an under-estimate, and the plate kiwi is exact (kcal follows mass).*


### 7b. Meal totals against the Nutrition5k baseline
| Scan | Method | Mass g | Mass err vs 365 g | kcal | kcal err vs 290 | P / C / F g |
|---|---|---|---|---|---|---|
| 212836 | FoodScan (demo) | 343 | -6.0% | 271 | -6.6% | 5.0 / 63.8 / 0.6 |
| 212836 | Nutrition5k ensemble (0.319 m) | 172 | -52.9% | 251 | -13.5% | - |
| 213105 | FoodScan (demo) | 314 | -14.0% | 250 | -13.8% | 4.6 / 58.8 / 0.5 |
| 213105 | Nutrition5k ensemble (0.319 m) | 142 | -61.1% | 248 | -14.5% | - |

![Volumetric pipeline is 6% and 14% low on meal mass; the 2D Nutrition5k ensemble is 53% and 61% low on the same meals.](figures/results_demo_vs_baseline.png)
*Volumetric pipeline is 6% and 14% low on meal mass; the 2D Nutrition5k ensemble is 53% and 61% low on the same meals.*


Total volume 410 mL (212836) and 375 mL (213105) against 342.5 mL true (90.5 + 252).

Reading:
- Mass: the pipeline is 6% and 14% low; the Nutrition5k ensemble is 53% and 61% low (section 6). The pipeline's mass errors are all under-estimates, in the sweet potatoes and the 213105 kiwi; the 1.28 envelope-to-solid ratio, calibrated on synthetic shapes, is the likely cause (section 4) [inferred].
- kcal: both methods land 6-15% low. The Nutrition5k kcal is close although its mass is 53-61% low, so its kcal/mass relation is not the one in the USDA table; I did not investigate why, and its kcal accuracy here should not be read as skill.
- Name-to-nutrition step: with correct names, kcal error tracks mass error almost exactly (kcal error within 1 point of mass error per item), so the remaining error is volume and density, not the nutrition table.
- Macros: errors follow the same pattern as kcal (212836 totals -6% to -7%; 213105 -13% to -14% against the truth macros above).
- Volume: all four envelope volumes are above truth (+8% to +35%). SAM 3D `pm` extent-matched volumes are closer on all four items (kiwi +11% and -7% vs +35% and +15%; sweet potato +5% and +6% vs +14% and +8%), though the gain on 213105 sweet potato is 2 points. They are only a table column; the mass uses the TSDF envelope.
- Two scans, four items: an anecdote, not a benchmark. The 213105 paper-towel scan is worse for both items.
- Between runs: the earlier mass-only run (section 4) gave 341.7 g and 314.4 g; the demo gives 343 g and 314 g, so the VLM names and the corrected naming vote (CHALLENGES.md C9, C10) did not change masses beyond rounding.

TODO(final run): final job ID, per-stage timings (naming, SAM 3 run_meal, report) and hardware; the other worker may re-run the demo and add a combined summary figure, so re-check the numbers above against the final `results/demo/<scan>/nutrition.json`.

### 7b2. Error decomposition
| scan | item | vol err | mass err | density used | envelope ratio | effective g/mL | true g/mL |
|---|---|---|---|---|---|---|---|
| 212836 | kiwi | 122 vs 90.5 (+35%) | 95 vs 95 (0%) | 1.00 | 1.28 | 0.78 | 1.05 |
| 212836 | sweet potato | 288 vs 252 (+14%) | 248 vs 270 (-8%) | 1.10 | 1.28 | 0.86 | 1.07 |
| 213105 | kiwi | 104 vs 90.5 (+15%) | 81 vs 95 (-15%) | 1.00 | 1.28 | 0.78 | 1.05 |
| 213105 | sweet potato | 271 vs 252 (+8%) | 233 vs 270 (-14%) | 1.10 | 1.28 | 0.86 | 1.07 |

Effective g/mL is predicted mass / predicted (envelope) volume; true g/mL is truth g / truth mL. Density and ratio values were checked against `results/demo_meal/<scan>/result.json`.

The fixed 1.28 envelope ratio, calibrated on synthetic shapes, assumes the TSDF envelope overestimates volume by 28%. On the real scans it overestimates by 8-35% depending on item and scan, so the mass error tracks how far each scan's overestimate is from 28%. The density table contributes only about +/-5%. The 0% kiwi error on 212836 is a coincidence of +35% volume and the 1.28 correction.

### 7c. SAM 3D improvements study
`results/sam3d_real/improvements/` currently holds only `lit_review.md`; the expected `REPORT.md` does not exist yet, so no findings from it are included. TODO: summarise it here when it appears.

On a flat support (paper towel, scan 20261017_213105), SAM 3D SDF fusion (variant d: 12 extent-matched frames, mean signed-distance fusion; `results/sam3d_real/improvements/REPORT.md`) is within 3% of the true volume for both items: kiwi 88.2 vs 90.5 mL (-2.6%), sweet potato 252.3 vs 252 mL (+0.1%). On a plate (scan 20261017_212836) it overestimates the kiwi by 13.5% (102.7 mL). The fitted support plane is 9-16 mm off on the plate, and no method we tried fixes it yet (open problem). All of this is 4 item-scans, and the method choices were made while looking at these scans, so these numbers are optimistic until tested on held-out scans.

## 8. Other numbers cited elsewhere in the thesis (not rechecked here)
From `docs/progress_report_2026-10-20.md`, each citing its own result file: MetaFood3D 16-view carving 9.0% median volume error with 25.1% mass error against a 24.0% density floor; synthetic orbit vs one overhead frame 24% vs 48% item APE against the envelope (`results/rq1/envelope.md`); co-vote lift pooled instance mIoU 0.63 on 40 synthetic scans; USDA bulk density median USDA/real ratio 1.16 on 263 weighed assets (`results/mass_labels/summary.md`).
