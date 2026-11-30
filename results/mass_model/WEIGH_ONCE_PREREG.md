# "Weigh once" density calibration: pre-registration

Written and committed BEFORE any weigh-once number is computed. Code (written after this commit): `pipeline/eval/weigh_once.py`; outputs `results/mass_model/weigh_once_*.json|csv`. Origin: `LIT_REVIEW.md` s.5 approach 1. Frozen here; deviations go in a "Deviations" section of `WEIGH_ONCE.md`.

## Question

If a user has weighed k earlier portions of the same food (scale mass + the app's own volume of that scan), how much does using those observed densities, alone or blended with the table, cut mass APE for a new portion of that food? This feeds the clarification layer ("weigh it once and I'll remember"). Laptop, CPU, `OMP_NUM_THREADS=4`.

## Data and structure facts known before computing

- MF3D non-bowl objects, 290 (101 categories, `eval.food_matching.records("all")`), matching level L1. Categories hold at most 3 objects (91 with 3, 7 with 2, 3 with 1), so within MF3D **k = 1 and 2 are feasible, k = 3 is not** (it needs a category of at least 4). k = 3 is reported only on the external set. Categories with fewer than k other scored objects are dropped for that k (the table is scored on the same subset, so every comparison is paired on identical rows).
- Because peer sets are this small, peers are enumerated exactly (all C(n-1, k) combinations), not sampled; each (object, combination) is one row, rows pooled. On the external set (larger classes) combinations are sampled, 200 per object, `numpy.random.default_rng(20261130)`.

## Volumes and targets (reuses `mass_model.py` conventions, `oof_rows.csv` supplies the table prices)

- (i) **Measured volume**: target D. Volume = sheet volume V; truth density w / V; scored set = the 282 plausible objects (as the matching benchmark); peers are drawn from the same 282.
- (ii) **Pipeline's stored volume**: target M. Volume = stored F-run carved volume; truth density w / carved; scored set = all 290 (plausible-only 282 as sensitivity); peers from the same set. A peer's observed density uses ITS OWN pipeline volume, i.e. exactly what the app would store when the user weighs a scan, so pipeline volume bias is absorbed into the memory.
- Names: **oracle** (category string) and **VLM** (stored crop-vote name, generic words -> "food"). Table price t_i = `lm_tab - ln(volume)` from `oof_rows.csv` for that condition, target and key. F1 typed names are not run.
- **Memory keying**: the app stores a weighed portion under the name it priced. A peer's observation is usable for the target only if the two priced names are identical and not the generic "food". Peers are always real same-category objects (the user weighed the same real food earlier). Under oracle names every peer matches; under VLM names a mismatch means the memory misses and that peer is dropped; if none remain the estimate is the table. The number of usable peers `k_eff` is recorded. Not simulated: a wrong-food name collision (a different real food priced under the same name picks up this memory). It is a further source of harm and is listed as a limit.

## Estimators (all in ln density at the evaluation volume; mass = volume x exp(density), APE = |pred / w - 1|)

Notation for target i: table t_i; peers j in P (usable, |P| = k_eff): o_j = ln(w_j / vol_j), r_j = o_j - t_j (peer residual on the table at ITS volume and name), o-bar and r-bar their means.

- (a) **table only**: t_i.
- (b) **observed mean only**: o-bar (k_eff = 0 -> table).
- (c) **shrinkage (primary)**: (1 - lam) t_i + lam o-bar, lam = lam(k_eff) in {0, 0.05, ..., 1}.
- (d) **observed plus kind-rule-consistent adjustment**: t_i + r-bar (the peers' correction on the table applied to this object's table price, so the kind rule, envelope ratio and volume dependence of the table carry over; it is (c) in residual form with weight 1).
- (e) **shrunk residual (secondary)**: t_i + mu(k_eff) r-bar, mu on the same grid.

**Fitting lam and mu**: leave-one-category-out. For each held-out category, lam(k_eff) is the grid value minimising the mean |ln(pred / true mass)| over all simulated rows of the OTHER categories with that k_eff (k = 1 and 2 rows both contribute by their k_eff). The evaluated object's category never enters its own lam. Ten-fold category CV (seed 20261130) is a sensitivity. The loss is the mean absolute log error, as in `PREREG.md` of the mass model (a smooth proxy for APE). No tuning on the evaluated object, no other free parameter.

## Endpoints, comparisons, decision

- For each of {oracle, VLM} x {measured (D), pipeline (M)} x k in {1, 2}: median and mean APE of (a)-(e), and the paired difference (arm minus table) of the **median** with a 95 % category-cluster bootstrap CI (5,000 resamples of categories, seed 0), also the difference of means.
- **Primary endpoint**: (c), VLM names, pipeline volume (M), k = 1, median difference vs the table; the weigh-once helps the deployed chain only if the CI upper bound is below 0. The measured-volume oracle k = 1 cell is the best-case reference (also CI-judged); all other cells are reported with no further decision attached (no multiplicity correction; read them as a table).
- Guard: if the primary passes but the mean APE point estimate worsens, say so and do not recommend plugging it in.
- The plug-in sketch (item 4 of the task) is written only if the primary passes.
- Breakdown by kind (`infer_kind` of the priced name; solid / pile / piece(s) / topping / leaf / others as they occur), k = 1 and 2, (c) vs table; reported with n, flagged noisy when n < 15.

## Red team (written before the numbers, to be quantified, not argued)

1. **Peers are likelier alike than a user's real repeated meals.** MF3D objects of one category were probably scanned in one session or batch (same shop, same ripeness, same preparation), so within-category variation in MF3D understates meal-to-meal variation, which makes weigh-once look better than it will be. Quantify: (a) variance components of ln density (one-way ANOVA estimator, unbalanced) within vs between category, for D and M, with pooled within sd, between sd and ICC; (b) the table residual ln(true / table) the same way; (c) the same decomposition on ECUSTFD; (d) **pessimism sensitivity**: add independent N(0, s^2) noise to each peer's observed ln density (s = 0.15 and 0.30, roughly equal to and twice the within-category sd of 0.2-0.3 seen in `MASS_BUDGET.md`; 20 noise draws, fixed seeds), refit lam under the noisy version (LOCO), report the primary and best-case cells. Noise breaks the one-session likeness without a real second session. The sensitivity is a bound on direction, not a measurement of real repeats.
2. **Both arms see the same GT noise** (8 objects with impossible weight / volume; M scored on all 290 includes them; D excludes). Plausible-only M is a sensitivity.
3. 2-3 objects per category, so k = 2 uses nearly all of a category; with k = 1 the peer is one of 1-2 candidates. Fewer than the real distribution of repeated foods; category count (101) is the effective sample size and the CIs bootstrap categories.
4. The table was shaped on 35 alias categories (`alias_shaped_categories.txt`) which flatters the table's priors; sensitivity: score without them.
5. Selection: only categories already in MF3D and with names the table prices; the share of foods a real user repeats is unknown.

## External check: ECUSTFD (Liang & Li, arXiv 1705.07632)

Only the small public metadata file `density.xls` (46 KB; per-object drainage volume and weight; 19 classes) from https://github.com/Liang-yc/ECUSTFD-resized- is fetched (no images). Same estimators; truth density = w / drainage volume; table price from `eval.mass_budget.mass_for(name, volume, None, None)` with the English class name (kiwi for qiwi; mapped by the table's own alias rules, no tuning; classes with no table entry fall to the generic "food" price and are reported separately). k in {1, 2, 3}; classes with fewer than k + 1 objects dropped. Volumes are rounded to 10 mL in the file (coarse for small items: quantisation noise is in both arms and in the observations), the `mix` sheet duplicates single-class objects and is ignored, only oracle names, only measured-volume (no pipeline volume exists). Whole fruit dominates (13 of 19 classes), unrepresentative of MF3D's kinds; read as a check on the mechanism, not the app's food mix.

## Output

`WEIGH_ONCE.md` with tables by k, per-kind breakdown, spread decomposition, pessimism sensitivity, ECUSTFD, a "what this does NOT show" section, a BEST_RESULTS line, and (only if the primary passes) the plug-in sketch.
