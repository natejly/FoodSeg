# FoodSeg: progress at a glance

Branch `nov-checkpoint`, 2026-11-30. Photo scan in, per-item name, volume, mass and nutrition out. Every number below is copied from a write-up linked in section 7. Figures are made by [`progress_figs/make_figs.py`](progress_figs/make_figs.py) (matplotlib only). Almost everything is **synthetic or simulated**; see section 6 before quoting any of it.

## 1. TL;DR

- **Volume, single items, simulation:** median error 1.98 % on NV-3D (99 scans) and 3.18 % on MF3D held-out categories (63 scans), with ground-truth masks and the opt-in carve config. An independent re-run reproduced both (MF3D with a caveat: the CI of the improvement over default includes 0). Plated scenes are far from 5 %; real scans are not claimable.
- **Segmentation (plated, dev, 174 scenes):** the prompt change alone (C1) cuts strict median per-item volume error from 45.0 % to 31.3 %. The LoRA adapter everywhere (C3) reaches 27.9 %, own-item rate 95.3 % vs 59.2 % for the current main path (C0). Dev only; the confirmatory v6 test is running.
- **LoRA adapter on the held-out v5 set: not adopted.** Paired change +2.5 points, 95 % CI [-3.0, +5.8]. Masks improved (merged and missed items roughly halved); volume did not.
- **Where kcal error comes from:** a composed plated model gives 37.3 % median dish-kcal error (C1). Perfect segmentation would give 27.8 %; perfect density, naming and lookup would give 18.4 %. On single items, density explains 57 % of mass variance, naming 39 %, volume 4 %.
- **Naming is the weak link on plates:** under one judge, top-name accuracy is 47.9 % on MF3D single items and 14.6 % on plated single-item scenes (56.2 % if partial matches count).
- **Clarification layer (simulated users):** asking only where the pipeline is uncertain is not better than never asking (-1.12 points, CI [-5.92, +5.43]) but beats a random question (-4.75 [-7.72, -0.42]). Letting a typed name override the VLM hurts. **Adopted:** rename rule F1, which beats the override by -6.43 points [-11.92, -1.68].
- **Wrong-name detector:** AUROC 0.811 [0.718, 0.888] on MF3D held-out (baseline 0.739), but the pre-registered dev bar was missed (0.791 vs 0.832) and it does not transfer to plated scenes (0.575 [0.495, 0.645]).

## 2. Pipeline at a glance

```mermaid
flowchart LR
    scan["Phone scan<br/>RGB + LiDAR + poses"] --> name["1. Naming<br/>VLM (Qwen3-VL-8B)"]
    name --> seg["2. Segmentation<br/>SAM 3 (names are prompts)"]
    seg --> vol["3. Volume<br/>fuse, carve, hidden-volume term"]
    vol --> mass["4. Density / mass<br/>volume x density table"]
    mass --> nut["5. Nutrition<br/>FNDDS lookup, kcal"]
    ask["Clarification layer (new)<br/>ask user, fuse typed name (F1)"] -.->|"confirm or rename"| name
    ask -.->|"rename: lookup name"| mass
    classDef exp fill:#fff3d6,stroke:#E69F00;
    class ask exp;
```

| Stage | Experiments that act here | Result |
|---|---|---|
| Naming | wrong-name detector, plated naming, naming improvement (pending) | 3d, 3f |
| Segmentation | prompt/merge arms C0 to C3, hybrid grid, LoRA v5, v6 test (pending) | 3a, 3c |
| Volume | carve + hidden-volume config (sim < 5 %) | TL;DR 1 |
| Density / mass | error budget (density table 57 % of mass variance) | 3b |
| Nutrition | FNDDS lookup floor 2.6 % at oracle name and mass | 3b |
| Clarification | simulated hints E1, E1b, adopted F1 | 3e, 4 |

## 3. Headline figures

### a. Segmentation arms on dev

![segmentation arms](progress_figs/fig_a_segmentation.png)

C0 is the current main path (generic "food" prompt, merge by name). C1 uses the prompt "single food item" and no merge; C2 is C1 plus merge by name; C3 is C1 with the LoRA adapter on every prompt; the hybrid grid uses the adapter only as a splitter (12 settings). C1 vs C0 is -13.70 points [-22.57, -7.95], C3 vs C1 is -3.47 [-7.07, -0.55]. Dish-total volume error does not improve (C0 15.24 %, C1 16.39 %, C3 16.28 %). Dev is exploratory and flatters C3. Source: [table.md](seg_upgrade/head_d98b8a25/table.md), [DEV.md](seg_upgrade/DEV.md).

### b. Where the error comes from

![error budget](progress_figs/fig_b_error_budget.png)

Left: a model that composes the measured plated volume error with the MF3D density, naming and lookup error. It is a model, not a measurement. Dish-total kcal error is 37.3 % [28.9, 46.7]; making segmentation perfect saves about 9 points, making density, naming and lookup perfect saves about 19. Using plated naming accuracy instead of the MF3D marginal moves the estimate to 57.3 % per item and 40.4 % per dish (CIs overlap). Right: share of mass log-variance on 290 MF3D single items. Source: [STRATA.md](robustness/STRATA.md) section 5, [MASS_BUDGET.md](error_budget/MASS_BUDGET.md), [PLATED_NAMING_VALIDATE.md](user_hints/PLATED_NAMING_VALIDATE.md) section 4.

### c. Robustness: contact and item size

![robustness](progress_figs/fig_c_robustness.png)

Contact with a neighbour is the strongest driver of error: C1 median 51.0 % [43.1, 66.8] in the top tertile vs 21.4 % [18.8, 26.0] in the bottom. Small items (under 34 mL) are at 50.1 % for C1, and C0 sits at the 100 % cap there. C1's gain over C0 is concentrated in touching and small items; large items see no gain. Lighting, camera elevation and pose noise did not show a clear effect. Source: [STRATA.md](robustness/STRATA.md) sections 1 and 2.

### d. Naming accuracy: single items vs plated

![naming](progress_figs/fig_d_naming.png)

Same VLM, same prompt, same judge (Cohen kappa 0.907 against hand labels on 60 pairs). The plated deficit holds under the pre-registered strict rule (-0.333 [-0.444, -0.212] on single-item scenes) and shrinks when partial matches count. About 21 % of plated misses are label-vocabulary near misses ("toasted bread" for toast with jam), not recognition errors. Source: [PLATED_NAMING_VALIDATE.md](user_hints/PLATED_NAMING_VALIDATE.md) section 2, [PLATED_NAMING_RESULTS.md](user_hints/PLATED_NAMING_RESULTS.md).

### e. Clarification layer

![clarification](progress_figs/fig_e_clarification.png)

Left: median kcal error vs questions allowed, 151 MF3D held-out objects, simulated user at the medium noise level. Only the hindsight oracle (which picks the question after seeing the outcome) improves on never asking: 12.5 % at one question. Right: when the user types a name, the old override (F0) makes things worse (+5.31 points at MED, +12.46 at HIGH); the generic-word guard F1 removes most of that harm (-0.63 and +1.80, CIs include 0). Source: [E1_RESULTS.md](user_hints/E1_RESULTS.md), [E1B_RESULTS.md](user_hints/E1B_RESULTS.md), [ADOPTED_F1.md](user_hints/ADOPTED_F1.md).

### f. Wrong-name detector

![detector](progress_figs/fig_f_detector.png)

The new signals (repeated sampling and per-view agreement) add +0.060 AUROC over the baseline on MF3D dev (CI excludes 0) but miss the +0.10 bar fixed in advance. Held-out passes its own bar (0.811 vs 0.789) but that half has been used several times, so it is descriptive. On plated scenes the frozen detector is indistinguishable from chance and vote share alone is as good. Plated baseline bar is vote share, not B0. Source: [NAMING_RESULTS.md](user_hints/NAMING_RESULTS.md), [PLATED_NAMING_RESULTS.md](user_hints/PLATED_NAMING_RESULTS.md).

## 4. What has been adopted

**Rename fix F1** (app rename path, on by default, `SETTINGS["rename_fusion"] = False` restores the old behaviour). The shown name is always what the user typed. The name used for the density and FNDDS lookup keeps the VLM name when the typed word matches no FNDDS row (a generic word, a typo, "don't know"); otherwise the typed name is used.

| Evidence (MF3D held-out, simulated typed names) | Kcal points vs never asking |
|---|---|
| F0 override, MED noise | +5.31 [0.00, +12.80] |
| F0 override, HIGH noise | +12.46 [+6.15, +21.41] |
| F1 guard, MED noise | -0.63 [-5.37, +4.67] |
| F1 guard, HIGH noise | +1.80 [-2.81, +8.36] |
| F1 minus F0, held-out | -6.43 [-11.92, -1.68] |

The gain is mainly that F1 removes F0's harm; F1 vs never asking is not significant. Limits are in section 6. Source: [ADOPTED_F1.md](user_hints/ADOPTED_F1.md).

**Not adopted:** the SAM 3 LoRA adapter on v5 ([README](sam3_lora/README.md)); the learned wrong-name detector (criterion not met); ask-when-uncertain question selection (not distinguishable from never asking).

## 5. In progress (PENDING)

| Item | State | What is fixed | Result |
|---|---|---|---|
| **v6 confirmatory segmentation test** | PENDING. CAND = C3 frozen under the freeze rule as written. Arms C0, C1 and C3 are running on 150 fresh scenes (jobs in `seg_upgrade/v6/jobids.txt`). No v6 score has been looked at. | Test A (C1 vs C0), Test B (C3 vs C1), adoption rule, N = 150 | PENDING: verdict.json not yet produced |
| Expectation stated before any v6 number | On dev, Test A fails two conditions (extra items per scene +0.95 vs limit +0.25; dish-total median +1.15 vs limit +1.0), so the main path is expected to stay on C0 and Test B is descriptive. | [PREREG.md](seg_upgrade/PREREG.md) section 8 | PENDING |
| **Plated naming improvement** | PENDING. Pre-registered: 5 variants, TUNE/TEST split of the 174 dev scenes (87 / 87), GPU cap 1.0 h. No variant has been run. | [NAMING_IMPROVE_PREREG.md](user_hints/NAMING_IMPROVE_PREREG.md) | PENDING |
| **Settings grid** | PENDING. 32 configs, generalization-safe selection with a selection-optimism estimate. Pre-registered; no write-up yet. | [GRID_PREREG.md](grid/GRID_PREREG.md) | PENDING: GRID_RESULTS.md not written |

## 6. Honest caveats

| Caveat | Effect |
|---|---|
| Synthetic scenes and oracle names | All plated segmentation numbers use synthetic renders, ground-truth names and ARKit-style poses. Naming on plates was measured separately; the two have never been run together. |
| Circular ground truth | MF3D kcal is weight times the same FNDDS table the pipeline uses, so "retrieval accuracy" favours a matching lookup. Synthetic plated mass uses the generator's own density table. |
| Dev optimism | Dev shares assets with the adapter's training set (C3 is flattered); C1's prompt was chosen on a dev subset; about 35 strata were looked at with no multiplicity correction. |
| Held-out half reused | The MF3D held-out half was used by E1, E1b, the naming run and the F1 reproduction. Its intervals are optimistic. |
| Simulated users | Typed-name noise rates are assumed. The plated hint arm is close to circular (exact answers score 0 by construction) and is an upper bound. |
| Composed kcal is a model | It assumes volume and density errors are independent. On single items the independent composition came out about 3 points above the observed value. No weighed plated meal sits behind it. |
| Judge shares the namer's model family | The plated naming judge is Qwen3-VL-8B, the same model that produced the names. |
| Real data is thin | Real phone scans: 2.1-3.5 % over 4 items from one meal with handbook-density truth (not claimable); refinement degrades real scans by 10-24 % on 2 scans. No real weighed meals. |
| Medians hide tails | Under 5 % median is not under 5 % per scan: 51-79 % of scans are under 5 % ([VERIFY.md](error_budget/VERIFY.md)). |

## 7. Detailed write-ups

| Topic | File |
|---|---|
| Index of all results | [BEST_RESULTS.md](BEST_RESULTS.md) |
| Segmentation arms, dev | [seg_upgrade/DEV.md](seg_upgrade/DEV.md), [table.md](seg_upgrade/head_d98b8a25/table.md), [EXTRAS.md](seg_upgrade/EXTRAS.md) (what the extra items are; 95 % are same-name splits of a real item) |
| v6 test plan and set | [seg_upgrade/PREREG.md](seg_upgrade/PREREG.md), [seg_upgrade/V6.md](seg_upgrade/V6.md) |
| SAM 3 LoRA | [sam3_lora/README.md](sam3_lora/README.md) |
| Error drivers, composed kcal | [robustness/STRATA.md](robustness/STRATA.md), [robustness/AUDIT.md](robustness/AUDIT.md) |
| Volume < 5 % check, mass budget | [error_budget/VERIFY.md](error_budget/VERIFY.md), [error_budget/MASS_BUDGET.md](error_budget/MASS_BUDGET.md) |
| Hints and the curve | [user_hints/E1_RESULTS.md](user_hints/E1_RESULTS.md), [E1B_RESULTS.md](user_hints/E1B_RESULTS.md) |
| Adopted rename fix | [user_hints/ADOPTED_F1.md](user_hints/ADOPTED_F1.md) |
| Wrong-name detector | [user_hints/NAMING_RESULTS.md](user_hints/NAMING_RESULTS.md) |
| Plated naming | [PLATED_NAMING_RESULTS.md](user_hints/PLATED_NAMING_RESULTS.md), [PLATED_NAMING_VALIDATE.md](user_hints/PLATED_NAMING_VALIDATE.md) |
| Pending | [NAMING_IMPROVE_PREREG.md](user_hints/NAMING_IMPROVE_PREREG.md), [grid/GRID_PREREG.md](grid/GRID_PREREG.md) |

Regenerate figures: `python results/progress_figs/make_figs.py`.
