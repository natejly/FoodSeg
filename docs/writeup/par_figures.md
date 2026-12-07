# List of figures of the density, calorie and reconstruction chapters

Every chart under `docs/writeup/figures/par_*` (nine charts, each as a vector `.pdf` and a 300 dpi `.png`), with a caption that can be read alone, its evidence label, the files its numbers come from and the command that regenerates it. All are charts of this project's own numbers, drawn by two committed scripts from committed result files; no render, mesh or photo is shown. Everything plotted is simulated (renders of scanned food meshes with a simulated LiDAR and simulated pose drift, truth from the data sheet of each dataset object or from the mesh); no chart holds a number from the two weighed real scans. Labels: **sealed test** (declared before the data were read, scored once), **development** (looked at before), **exploratory** (made after a look, no rule declared before). Colours are used the same way in the charts of one chapter: one colour per method.

**How to regenerate.** From the repository root, with matplotlib available (the tables and checks of the scripts need only the standard library):

```
python pipeline/tools/writeup_par_kcal.py --figures      # F1 to F4: docs/writeup/figures/par_kcal_*.pdf and .png
python pipeline/tools/writeup_par_recon.py --charts      # F5 to F9: docs/writeup/figures/par_recon_*.pdf and .png
python pipeline/tools/writeup_par_recon.py --write       # the numbers behind F5 to F9: docs/writeup/tables/par_recon_fig_<name>.csv
python pipeline/tools/writeup_par_kcal.py --check        # exit 1 if a chart file is missing
python pipeline/tools/writeup_par_recon.py --check       # exit 1 if a chart file is missing
```

The density chapter's charts read the result files directly; the reconstruction chapter's charts are drawn from the figure data that `--write` puts next to the tables.

## Density and calories (`docs/writeup/par_calories.md`)

### F1. Mass error of three density methods in the second held-out scoring

Files: `docs/writeup/figures/par_kcal_mass_error_second.pdf` and `.png` (chart 1 of the density chapter). Median absolute error of the mass, in percent of the sheet weight, at the true volume and the true name, for 96 mass-ok objects in 23 food families of the second held-out scoring, and for two parts of them: 21 objects in 8 families whose food has a row in density table version 2, and 75 objects in 16 families whose food has none. Blue is the shipped density rule, orange version 2 of the density table as frozen, green the leave-one-object-out row; version 2 equals the shipped rule where a food has no row and is not drawn there. Dots are medians; whiskers are 95 % percentile bootstrap intervals over whole food families, 10000 resamples. Label: sealed test (the leave-one-object-out row is cross-fitted inside the 102 objects). Source: `results/par_kcal/heldout2/loo/cells.csv`.

### F2. The same comparison by the kind of food

Files: `docs/writeup/figures/par_kcal_mass_error_kind.pdf` and `.png` (chart 2). The same three methods and the same error, split by the kind the shipped rule gives the food: pieces (60 objects, 15 families), pile (9 objects, 3 families), single whole items (7 objects, 3 families) and solid (20 objects, 2 families). A filled marker is a cell with at least 5 families; an open marker is a cell with fewer, where the interval is not meaningful, and the axis label says so. Whiskers as in F1. Label: sealed test (cross-fitted). Source: `results/par_kcal/heldout2/loo/cells.csv`.

### F3. Share of objects inside the stated 80 % range

Files: `docs/writeup/figures/par_kcal_coverage_second.pdf` and `.png` (chart 3). The share of mass-ok objects whose sheet weight lies inside the stated 80 % mass range, in percent, for all objects, for foods with a row in version 2 and for foods without a row, against the nominal 80 % (dashed line). Pink is version 1 as frozen and orange version 2 as frozen (both on the mass-ok objects of part one, 97 in all), green the leave-one-object-out row (the 96 objects of part two). Whiskers are 95 % percentile bootstrap intervals over whole food families, 10000 resamples; the nominal 80 % lies inside every whisker, at the upper end for the points of all objects. Label: sealed test. Sources: `results/par_kcal/heldout2/coverage.csv` and `results/par_kcal/heldout2/loo/coverage.csv`.

### F4. Where the pipeline's names land in the density table

Files: `docs/writeup/figures/par_kcal_names_landing.pdf` and `.png` (chart 4). For every item that the pipeline named, whether the name, looked up by spelling alone in the version 2 table, reaches the row of the true food (blue), the row of another food (orange-red) or no row (grey), as a share of the names in percent. Left panel: the older development plates, 48 names per run (240 for the five runs together); right panel: the validation plates, 381 names per run (1905 together); one bar for each of reference runs 1 to 4, for frozen configuration 1 and for the five runs together. The bars are counts turned into shares and carry no interval; the five runs are counted together and are not independent. Label: development. Source: `results/par_kcal/vocab/check_v0/summary.json`.

## Reconstruction (`docs/writeup/par_reconstruction.md`)

### F5. The ladder of methods at shipped poses with true masks

Files: `docs/writeup/figures/par_recon_ladder.pdf` and `.png`; figure data `docs/writeup/tables/par_recon_fig_ladder.csv`. The score of each of 11 methods on the 46 single-food development items in 21 food categories: the larger of the two simulated sensor models' median absolute percentage errors of the volume, with true masks and shipped poses (the primary context). Dots are scores, whiskers 95 % percentile bootstrap intervals over the 21 food categories, 10000 resamples, seed 20261206. The dashed, dotted and dash-dotted vertical lines mark plane closing, the blend and the ceiling (the envelope times the item's true fullness ratio, which uses the true shape); the scan envelope alone, 41.6 [35.3, 51.7], is off the scale and is written next to an arrow. Label: development (the methods were declared before the data were read; the 46 items had been looked at before). Source: `results/par_recon/r3/cells.csv`.

### F6. The key methods in three contexts

Files: `docs/writeup/figures/par_recon_contexts.pdf` and `.png`; figure data `docs/writeup/tables/par_recon_fig_contexts.csv`. Score (percent) of plane closing, the blend, the envelope times one constant fullness ratio, the envelope times SAM 3D's fullness ratio and the ceiling, in three contexts: true masks at shipped poses, the pipeline's masks at shipped poses, and true masks at true poses with clean depth (where the two sensor models give the same rows). Same 46 items, same score and same whiskers as F5. The constant-ratio method scores better at shipped poses than at true poses with clean depth, a cancellation of errors that the chapter explains. Label: development. Source: `results/par_recon/r3/cells.csv`.

### F7. The true fullness ratio by food category, with SAM 3D's ratio

Files: `docs/writeup/figures/par_recon_fullness.pdf` and `.png`; figure data `docs/writeup/tables/par_recon_fig_fullness.csv`. For each of the 21 food categories, the true fullness ratio (volume divided by the volume under the top surface; black circles) and SAM 3D's ratio for the same category (green squares), with a grey line between them; iPhone LiDAR model, true masks, shipped poses. Each point is the median over the category's items; there are no intervals. The ratios run from about 0.45 (asparagus) to about 0.76 (pork chop), and SAM 3D's differs from the true one in both directions. Label: development (descriptive). Source: `results/par_recon/r3/cells.csv`.

### F8. Layer thickness of space carving and plane closing by item size

Files: `docs/writeup/figures/par_recon_layers.pdf` and `.png`; figure data `docs/writeup/tables/par_recon_fig_layers.csv`. The layer (volume minus true volume, divided by the footprint area, in millimetres) of space carving (left panel, grey) and of plane closing (right panel, blue) for five size bands of the true volume; marker shape gives the condition (circle: shipped poses with the iPhone LiDAR model; square: shipped poses with the second sensor model; triangle: true poses and clean depth). Markers are medians and the bars run from the first to the third quartile of the items of the band; they are not bootstrap intervals. An open marker is a band with fewer than 4 items. True masks. Label: exploratory (made after the scoring of the declared methods had started; it feeds no method). Source: `results/par_recon/r3/layers_items.csv`.

### F9. The height deficit in its three terms

Files: `docs/writeup/figures/par_recon_deficit.pdf` and `.png`; figure data `docs/writeup/tables/par_recon_fig_deficit.csv`. The scan-side height deficit (the item's true height minus the height measured from the scan) split into its three terms that add up for every item: the top (true top minus the highest scan point; light grey), the percentile rule (the highest point minus its 99th percentile; mid grey), the base (the raised item plane above the true base; dark grey), and the total (white), in millimetres, for shipped poses with the iPhone LiDAR model, shipped poses with the second sensor model, and true poses with clean depth. Bars are medians over the 46 items; whiskers are 95 % percentile bootstrap intervals over the 21 food categories, 10000 resamples, seed 20261206. Medians of terms do not add up to the median of the sum. Label: development (descriptive; nothing is scored). Source: `results/par_recon/r2a/tables.json`.

## Not recorded

- Whether the bytes of the `.pdf` and `.png` files are identical when the charts are drawn again with another matplotlib version or other fonts: not recorded; the scripts fix the metadata and the resolution, and `--check` tests that the files exist and that the generated tables are unchanged, not that the pictures are.
- The chart files `par_kcal_*.pdf` match the `.gitignore` pattern for pdf files and were added to the repository by force, as the density chapter's commit message records.

## Sources

- `docs/writeup/par_calories.md` (commit `996fc22f`)
- `docs/writeup/par_reconstruction.md` (commit `a8de8f60`)
- `pipeline/tools/writeup_par_kcal.py` (commit `996fc22f`)
- `pipeline/tools/writeup_par_recon.py` (commit `a8de8f60`)
- `docs/writeup/tables/par_recon_fig_ladder.csv` (commit `a8de8f60`)
- `docs/writeup/tables/par_recon_fig_contexts.csv` (commit `a8de8f60`)
- `docs/writeup/tables/par_recon_fig_fullness.csv` (commit `a8de8f60`)
- `docs/writeup/tables/par_recon_fig_layers.csv` (commit `a8de8f60`)
- `docs/writeup/tables/par_recon_fig_deficit.csv` (commit `a8de8f60`)
- `results/par_kcal/heldout2/loo/cells.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/coverage.csv` (commit `58eb7b2b`)
- `results/par_kcal/heldout2/loo/coverage.csv` (commit `58eb7b2b`)
- `results/par_kcal/vocab/check_v0/summary.json` (commit `9a8ec1c6`)
- `results/par_recon/r3/cells.csv` (commit `e6469b44`)
- `results/par_recon/r3/layers_items.csv` (commit `74e6305f`)
- `results/par_recon/r2a/tables.json` (commit `0d848874`)
