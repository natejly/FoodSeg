# Support / dish surface under the food: diagnosis, arms, results

Status: 2026-12-02/03, written in stages. Section 0 (pre-declaration) was committed BEFORE any arm was scored on volume; later sections are filled in as results come in. CPU only. Synthetic MetaFood3D plated scenes only (no real dish scans with ground truth exist). Code: `pipeline/eval/dishfit_{gt,run,diag,agg,arms,...}.py`, tests `pipeline/tests/test_dishfit_*.py`, cluster scripts `scripts/bouchet/dishfit_*`. Cluster: `P/dishfit/` (STATUS.md, code, logs), `S/dishfit/out/` (run JSONs, dumps). Nothing in `pipeline/foodscan/` is edited: the alternative surfaces enter through `run_meal`'s own python-only `dish_fn` hook; foodscan fingerprint is checked in every run JSON (`pipeline_version`).

## 0. Pre-declaration (frozen before any volume scoring of the arms)

Data. DEV = the 40 scenes of `$P/volseg/lists/all.txt` (pilot s901000-s901011 + crowded s902xxx with scene number N % 4 in (0,1); 12 sparse + 28 crowded; GT instance masks, oracle names, merge none, adopted pipeline with the learned correction OFF as the primary variable `raw`; ON = `corr` secondary), 25 of them with a SAM 3 "single food item" dump (`$S/volseg/dump`) for the SAM-mask arms. TEST = scenes with N % 4 in (2,3) (29 scenes with SAM dumps in `$P/segbench/dump`), run once with the frozen arm. Rungs: B = shipped sensing, P = GT poses, NP = GT poses + noise-free depth (as `docs/VOLUME_ORACLE_LABELS.md`).

Metric. `eval.volseg_score` strict per-item median APE, per-name total, per-scan total, scene-clustered bootstrap CIs (seed 0), paired differences vs the adopted stock pipeline (same scenes, same units); strata plate / bowl, thin / thick items; plus the dish-surface height error itself (below). N is printed with every number.

Ground truth used only for evaluation and for the two oracle arms: the label-254 dish points of `gt/points.npz`, registered to the fused cloud by trimmed ICP (`dishfit_gt.register`; registration residual is reported), reduced to the top envelope (`GtDish`).

Arms (all use observed data only; every arm is handed to `run_meal(dish_fn=...)`, which uses it as the CURVED support (prism, footprint, carve floor), with the stock `dish_surface` as fallback whose reason is logged):

* `stock`  the shipped handling (control). `stockc` = the stock fit handed through the hook, i.e. always curved (plates lose the flat-median step): controls the hook itself.
* `oracle` true inner dish surface (ceiling, analysis only); `oracle_s` = the same shape vertically matched to the cloud's own visible dish surface (median offset over visible non-food dish points), which removes the registration / sensor offset and keeps only the shape knowledge.
* a (`a_pXX`) surface of revolution, non-parametric: axis = robust circle fit to the rim ring (97th percentile height, 4 mm band, 4-of-12 sector arc), radial bins of 3 mm of the visible non-food dish points (>= 4 mm from food), per-bin percentile XX of heights (DEV grid {30, 40, 50, 60, 70}, default 40), weighted isotonic (non-decreasing) regression, flat core inside the first observed bin, rim height beyond the rim radius.
* b (`b_pXX`) parametric families fitted to the same binned profile with the rim as anchor: power law (the stock form, free floor and exponent), spherical cap (floor free), flat well + raised rim (floor, well radius, wall exponent); selection by mean absolute bin residual + 0.3 mm per parameter.
* c (`c_pXX`) symmetry completion: the observed (isotonic) radial profile wherever bins exist, the selected family only inside the first observed bin, joined continuously (non-parametric rotation of the observed dish about the axis; smoothness = monotone profile).
* d bowl-specific: the arms a/b/c on every dish whose rim is >= 30 mm and fall back to the stock fit when no rim arc is visible; partial arcs (>= 4 of 12 sectors) are accepted (stock needs a closed rim circle and >= 100 wall points); the surface (not the table or the rim plane) is always the integration floor (this is what the curved hook does).
* e thin foods: base arm plus a per-item vertical offset delta_i = shrunk (n / (n + 300)) median of (ring height - base surface) over non-food points 3-12 mm outside the item and >= 4 mm from other food (clipped to +-4 mm), applied under item i only if the item's median height above the base surface is below T (DEV grid {8, 12, 16, 20} mm; the arm is declared the winner only if it also does no harm on the thick items). No thickness prior from ground truth.
* f robustness: every arm under rung B and under rung NP (GT poses + clean depth); realism test: arm a/b with the axis moved by 1 and 2 mm (`_dx1`, `_dx2`).

Selection rule (DEV only, then frozen in this file before TEST): the arm with the lowest per-item strict median APE under rung B with `raw`, whose paired change vs stock has a CI upper bound below 0 on DEV, else "no arm adopted" and the best arm is still run once on TEST and reported as such. All tuning grids above are the only ones tried; anything else is reported as post hoc. Development note, stated for honesty: while building the arms I looked at the offline dish-height error of a/b/c against the true dish on the DEV dumps of rung B (not at volume), which is how the axis rule (4-of-12 arc) and the percentile grid were set.

## 1. Step 1: diagnosis of the support surface (DEV, GT masks, oracle names, 40 scenes, 122 scored items; learned correction off)

Files: `eval.dishfit_diag` + `eval.dishfit_agg` (error maps and shares), `eval.volseg_score` (volumes); run JSONs `$S/dishfit/out/gt_{stock,oracle,oracle_s,stockc}/<rung>/segbench/*.json`, dumps `$S/dishfit/out/dump/gt/<rung>/`; rendered reports `$P/dishfit/rep/`. The stock volumes reproduce the volseg run bit for bit (item volume of s901000 110.497 mL in both; fingerprint `ff8cacd5...`). "Error" of the support = the support the pipeline integrates against under the item's plan footprint (curved bowl model pointwise, plate band fit as its flat median, ring / table fallback as run_meal does) minus the true inner dish surface (GT label 254, registered to the fused cloud by trimmed ICP; registration residual median 1.8 mm rung B, 1.3 mm rung P, 0.8 mm rung NP, so errors below ~1 mm are not resolved).

### 1a. Frame: three separate things (rung B, 40 scenes, median [CI])
| | rung B | rung P (GT poses) | rung NP |
|---|---|---|---|
| true up vs the frame's gravity axis (ARKit +Y), deg | 2.0 [1.7, 2.3] | 0.3 | 0.0 |
| fitted plane normal vs true up, used plane (after the 2 deg gate), deg | 1.8 [0.7, 2.2] | 0.3 | 0.0 |
| same plane fit with the gate disabled, deg | 0.6 [0.4, 0.9] | 0.3 | 0.0 |
| height of the used plane vs the true table at the dish centre, abs mm | 0.8 [0.4, 1.8] | 0.5 | 0.1 |
| gravity fallback fires | 50 % (20 of 40) | 0 % | 0 % |

The gravity fallback fires because the refined frame's own up axis is wrong (2.0 deg median), not because the table fit is wrong: the ungated fit is 0.6 deg from the true table, the gated (= used) plane 1.8 deg. The plane HEIGHT at the dish centre is within 1 mm in the median; the outliers are what matter (scene s902005: the fitted plane is 38 mm above the true table, the support estimate and both items are destroyed, -96 % / -76 %). Dish heights are measured relative to the used plane and the item tops relative to the same plane, so a tilted or offset plane reparametrises both; the dish error below is therefore plane independent in the sense that it is the error in the pipeline's own frame.

### 1b. How many mm is the support off, and where (rung B; positive = support too high = volume too low)
| stratum | n items | signed mean mm | mean abs mm | p90 abs mm | dV from the support error / GT volume, abs median % |
|---|---|---|---|---|---|
| all | 121 | 1.7 [1.0, 2.4] | 2.4 [1.8, 3.2] | 4.1 [3.2, 5.3] | 13.5 [9.4, 17.6] |
| plate | 66 | 1.4 [0.9, 1.9] | 1.7 [1.3, 1.9] | 2.9 | 8.7 [5.6, 13.5] |
| bowl | 55 | 2.8 [-0.7, 3.3] | 3.6 [3.0, 5.0] | 6.3 | 19.2 [12.1, 21.2] |
| bowl, stock revolution model (20 items) | | 3.3 [2.9, 5.7] | 3.3 | 5.8 | 19.0 |
| bowl, stock declined (band fit or ring / table fallback, 35 items) | | 0.1 [-2.1, 2.9] | 3.7 | 6.9 | 19.2 |
| footprint on the base (>= 80 % base) / touching the wall (> 20 %) | 92 / 29 | 1.7 / 1.5 | 2.3 / 3.7 | 3.7 / 6.4 | 13.1 / 17.1 |
| dish cover < 30 % (dish mostly visible) / 30-60 % | 42 / 79 | 2.9 / 1.5 | 3.2 / 1.8 | | 17.1 / 11.9 |
With GT poses (P) the same table reads: all 2.1 mm abs (plates 1.4, bowls 3.2), with GT poses and clean depth (NP) 1.4 mm abs (plates 0.9, bowls 2.7, the stock revolution bowl model +2.6 mm too high). Rim / wall / base: only 29 of 121 footprints touch the wall zone and none the rim; the items sit on the base, where the plate error is 1-2 mm and the bowl error 3-4 mm (the stock bowl model extrapolates a floor of 3-12 mm from the wall under the food, true floors are 9-10 mm in these bowls, so it is ~3 mm high); wall footprints are worse (3.7 mm abs).
A support error of 1 mm over a 30 cm2 item is 3 mL, i.e. 10 % of a 30 mL item: the analytic volume change `dV = -footprint x mean error` is 13.5 % of the item volume in the median (plates 8.7 %, bowls 19.2 %).

### 1c. Share of the volume error that the support height error explains (rung B, analytic and by oracle re-run)
Analytic (`eval.dishfit_agg`): corr(E, dV) = 0.66, slope of the volume error on dV 1.20, 1 - Var(E - dV)/Var(E) = 0.43 for all items (plates 0.10, bowls 0.51); NP: corr 0.77, 0.45 (plates 0.01, bowls 0.50). So the support error explains roughly half of the VARIANCE of the per-item volume error in bowls and almost none in plates (the plate error is dominated by other terms). But removing it analytically does not lower the median APE (16.6 -> 19.4, paired +2.8 [-2.9, +10.4]) because its sign is mostly "support too high", which cancels a pipeline over-estimate (signed item bias +12 %).
Oracle re-runs, the volume stage unchanged, only the support surface replaced (strict per-item median APE, scene-clustered 95 % CI, paired change vs stock, N = 122 items in 40 scenes):
| rung | stock | TRUE dish (`oracle`) | true shape, vertically matched to the cloud's own dish (`oracle_s`) | stock handed through the hook (`stockc`) |
|---|---|---|---|---|
| B shipped sensing | 16.7 [12.6, 22.6] | 20.3 [14.6, 28.5], +3.5 [-2.0, +10.8] | 14.5 [11.9, 18.3], -2.2 [-5.5, +1.4] | 16.5, -0.2 [-2.3, +1.1] |
| P GT poses | 10.9 [9.2, 16.7] | 16.5 [12.5, 24.2], +9.4 [+4.9, +16.5] | 11.4 [7.8, 15.9], +0.5 | n/a |
| NP GT poses + clean depth | 7.1 [5.3, 9.4] | 7.8 [5.2, 11.4], +0.7 [-2.2, +4.2] | 7.1 [4.4, 9.6], 0.0 | 7.0, -0.1 [-0.9, +0.1] |
Per-name total / per-scan total at B: stock 16.1 / 12.9, true dish 20.5 / 18.3, oracle_s 14.2 / 13.3 (paired per-name -1.9 [-4.8, +2.2], per-scan +0.4 [-8.5, +3.9]).
**The ceiling of this whole track is small and not significant: -2.2 [-5.5, +1.4] points at B (oracle_s), 0.0 at NP; the literally TRUE dish makes things worse** (+3.5 at B, +9.4 [+4.9, +16.5] at P, item bias +12 -> +18 %). The reason is the same one the pose study found for the true table plane: the carve / shell stack is calibrated against the SENSED surfaces, whose dish sits 1.5 mm (median, range -2.5 to +5.6 mm per scene) above the true one, and the stock "support slightly too high" (+1.7 mm) cancels the carve's positive bias (+12 % at B, +3 % at NP). Replace the support by the true one and the over-estimate is exposed. Only the shape knowledge (oracle_s) can help, and it helps by 2 points at most; nothing about the dish is the main remaining error: with GT poses and clean depth (NP, 7.1 %) the true dish does not move it.
Is the remaining error mostly dish surface? No. Ladder at B: 16.7 (stock) -> 14.5 (perfect dish shape) ; GT poses + clean depth 7.1. The sensing terms (poses + depth) are worth 9.6 points, perfect dish shape 2.2 [-5.5, +1.4].
### 1d. Worst foods (B, per GT name, dev items only; the full table is `$P/dishfit/rep/D1_names_B.md`; N small)
pizza and waffle are not in the 40 DEV scenes with GT masks (pizza: s901007 only, 1 item; waffle none): the single pizza item reads +116 % with the support 5.8 mm too LOW (bowl, stock band fit): dV is +58 %, i.e. about half of its error is the dish. Gyoza (13 items) 38.6 % median: true dish 42.7 / oracle_s 38.2, no support effect (bias +31 % comes from elsewhere). Chicken nugget (13) 24.0 -> oracle_s 15.4 [8.6, 25.6] (paired -8.6 [-16.7, +7.6]); tofu (5) 11.1 -> 9.8; cauliflower 27.7 -> 22.2; chicken wings 27.4 -> 16.6 (paired -10.8 [-10.8, -0.2], n = 3); broccoli 22.6 -> 19.3; muffin 17.3 -> 13.5. With the true dish (not sensor matched) nugget, tofu, crab cake and melons get 7-37 points WORSE. Thin items (observed height <= 15 mm, n = 5 only): oracle_s -2.1 [-11.6, +4.6]. The "1-2 mm of hidden dish dominates thin foods" premise is true for the analytic dV (3-4 mm over a 24 mL tofu = -34 % volume) but the pipeline's own offsets cancel against it, which the oracle runs show.

## 2. DEV arms (rung B, GT masks, 40 scenes, 122 items, strict per-item median APE, learned correction off; change vs stock paired, scene-clustered 95 % CI)

| arm | per-item | change vs stock | plate | bowl | item bias |
|---|---|---|---|---|---|
| stock | 16.7 [12.6, 22.6] | ref | 13.6 | 20.2 | +12.0 |
| a_p30 / a_p40 / a_p50 / a_p60 / a_p70 | 16.7 / 16.0 / 14.8 / 14.0 / **13.8** [11.1, 19.6] | -0.1 / -0.7 / -1.9 / -2.7 / **-2.9 [-5.2, +0.1]** | 13.2 (all, stock plate fit) | 18.2 / 17.4 / 17.1 / 16.5 / 16.5 | 12.0 ... 9.6 |
| b_p30 / ... / b_p70 | 17.4 / 17.1 / 16.6 / 15.1 / 14.8 | +0.6 / +0.3 / -0.2 / -1.7 / -1.9 [-4.7, +0.9] | 13.2 | 22.9 ... 17.4 | 12.1 ... 10.2 |
| c_p30 | 16.7 | -0.1 [-2.8, +2.2] | | | |
| e: a_p70 + thin offsets, T = 8 / 12 / 16 / 20 mm | 13.8 / 14.4 / 14.1 / 13.8 | -2.9 / -2.3 / -2.7 / -2.9 | 13.2 / 13.5 / 12.8 / 12.6 | 16.5 / 16.5 / 16.7 / 17.0 | 9.6 / 9.6 / 9.8 / 8.7 |
| stockc (stock through the hook) | 16.5 | -0.2 [-2.3, +1.1] | | | |
| oracle_s (true shape, sensor matched) | 14.5 | -2.2 [-5.5, +1.4] | 12.7 | 18.0 | +10.2 |
| POST HOC global support offset on the stock fit: -2 / -1 / +1 / +2 mm | 24.4 / 18.8 / 15.2 / **12.5** [9.8, 17.0] | +7.6 / +2.0 / -1.5 / **-4.2 [-8.6, -0.8]** | 11.2 (+2) | 13.7 (+2) | +21.6 / +16.0 / +5.1 / -0.2 |
(full tables with per-name, per-scan and strata: `$P/dishfit/rep/A*`; the +3, +4 mm, p80 / p90, axis perturbation and NP runs are post hoc / robustness and reported in section 4.)

Reading. (i) The best PRE-DECLARED arm on DEV is `a_p70` (surface of revolution, isotonic profile, percentile 70): -2.9 [-5.2, +0.1], upper bound above 0, so by the pre-declared rule NOTHING is adopted; it is the arm that is run once on TEST. The percentile trend is monotone (30 ... 70) and ends at the grid boundary; a higher percentile raises the support, i.e. it works by shifting the support up, not by a better shape (the plate arm is identical for all a / b / c rows because plates fall back to the stock band fit: no clean circular rim, and the plate rim is superelliptic in the simulator). (ii) The family selection (b) and the symmetry completion (c) do not beat the non-parametric isotonic profile (a): c with p30 is stock; b is 1.0 point behind a at p70. (iii) The thin-food offset (e) changes nothing significant over a_p70 (plates 13.2 -> 12.6 at T = 20 mm; bowls 16.5 -> 17.0), so it is not adopted. (iv) A GLOBAL +2 mm on the stock support is the only DEV change with a CI excluding 0 (-4.2 [-8.6, -0.8]) and removes the item bias (+12.0 -> -0.2): it is a bias calibration of the carve stack through the support height (the pipeline over-estimates by 12 % on these renders, the true dish exposes it), post hoc, not a better dish. It would be wrong on data where the pipeline does not over-estimate: the SAM replay of the end-to-end baseline has a signed item median of -2.0 % (docs/KCAL_E2E_BASELINE.md) and the learned correction is trained to remove this bias.

## 3. FROZEN before TEST (written 2026-12-03, before any TEST scene was run)
* Pre-declared candidate: `a_p70` (exact name for `eval.dishfit_arms.make_arm`; code at the commit that introduces this section).
* Post hoc candidate, labelled as such: `s_off2` (stock band / revolution fit raised by 2 mm).
* Controls on TEST: `stock`, `oracle_s` (ceiling). TEST scenes: N % 4 in (2, 3), 29 scenes (`$P/heat/lists/test_single.txt`), GT masks with oracle names (rung B, raw), and SAM 3 masks with the TEST dump `$P/segbench/dump/single_stock` (rung B, raw). Each arm is run once; no re-tuning afterwards.
