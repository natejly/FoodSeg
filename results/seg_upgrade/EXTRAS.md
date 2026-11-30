# Seg-upgrade: what the "extra items" of C1 are, and whether cheap CPU post-processing removes them (2026-11-30)

**Everything here is exploratory, on the 174 dev scenes.** Rules were chosen and scored on the same scenes, so every rule number carries selection optimism (about 18 rules and thresholds were tried, 4 are discussed). Nothing is frozen, PREREG.md / DEV.md / `verdict.py` / the freeze rule are untouched, v5 and v6 were not opened, pipeline defaults are unchanged. Code: `pipeline/eval/seg_upgrade/extras.py` (offline only, opt-in rule dicts, never imported by the pipeline), test `pipeline/tests/test_seg_upgrade_extras.py`. Raw outputs: `results/seg_upgrade/extras/extras_C1_diagnosis.json` (one record per extra item), `extras_rules_replay.json` (every compare JSON).

Data and method: the per-scene run JSONs and overlap files of the 06ff8224-tree pass (`cluster_pull_2026-11-29/dev06ff8224/{runs,ov}`), which agree with the HEAD pass to float equality (DEV.md cross-check). Those rows predate the `replay_commit` key, which the HEAD scorer demands, so the replay copies are stamped `replay_commit = "pulled-06ff8224-unstamped"` (a label, in the copies only). Check that the stamping changes nothing: C1 and C0 re-scored through `eval.seg_upgrade.compare` with all assertions reproduce DEV.md exactly (C1 31.34 [27.29, 36.06], own-item 88.2 %, 1.109 extras/scene, dish 16.39; C0 45.04, 59.2 %, 0.155, 15.24). Rules rewrite `items` (and `totals`, `dropped_items`) of a copy and then go through the unchanged scorer; for a dropped owner the GT items' status becomes "dropped" (the harness's own value), and for a merged-in fragment that owned a GT item the target takes over the GT item (harness blob convention), so own-item rate is recomputed honestly. Without that fix own-item stayed at 88.2 for every rule (first replay attempt; discarded).

## 1. What the extras are (C1, merge none: 193 extras = 1.109 per scene, in 66 of 174 scenes, at most 10 in one scene)

How "extra" is decided (`eval/sam3_lora/score.py::extra_items` -> `eval/samlift_report.item_rows`): a kept item (result `items`, after run_meal's own `min_item_points=50` drop and partition) with `gt_match.items[id].n_gt == 0`, i.e. no scored GT item matched to it; 54 of the 193 are the generic "food" name, the rest carry a prompt name. `extra_items_no_owner` (1.09) differs by only 4 items (they own an unscored GT item).

Buckets (first match wins; computed from the overlap files, which give for each item's lift points the GT food id under it within the match radius):
- **fragment**: >= 50 % of its points lie on a scored GT item that another kept item owns, and it has < 50 % of that owner's points;
- **duplicate**: same, but >= 50 % of the owner's points (a near-equal split of one GT item into two kept items);
- **background / non-food**: < 50 % of its points near any GT food point (plate rim, sauce not in GT, table);
- **gt_gap**: its top GT item is unscored (tiny GT item). The overlap data cannot tell real-but-unlabeled food from background (both have no GT food under them), so "real unlabeled food" is not separable here; it is bounded by background + gt_gap = 10 items, 0.1 % of volume.
- other: none.

| bucket | n | per scene | volume mL | % of extra volume | mean dish over-estimate it adds (pp of GT dish volume) | median dish-total APE if the bucket were removed |
|---|---|---|---|---|---|---|
| fragment of a real item | 126 | 0.724 | 623 | 40 | 1.60 | 15.39 |
| duplicate (near-equal split) | 57 | 0.328 | 901 | 57 | 2.99 | 15.97 |
| background / non-food | 6 | 0.034 | 37 | 2 | 0.07 | 16.45 |
| gt_gap (unscored GT item) | 4 | 0.023 | 7 | 0 | 0.02 | 16.39 |
| all extras | 193 | 1.109 | 1568 | 100 | 4.69 | 16.00 |

Name relation to the owner (the item whose GT it sits on): same prompt name 159 (fragment 100, duplicate 53, gt_gap 4, background 2), generic "food" 12, a different prompt name 19 (fragment 15, duplicate 3, background 1), background without owner 3. Only 10 of 193 (5 %) are not on a real, owned GT item: **95 % of extras are the pipeline splitting a real item into several same-name pieces** (merge none is why C1 wins on own-item, and why these survive).

Features (median [IQR]):

| bucket | share of dish volume % | volume mL | lift points | 3D extent mm (sqrt of bbox area in the plane) | footprint cm2 | SAM score | views per point (`nv_mean`) | contact_frac | owner among the touching items |
|---|---|---|---|---|---|---|---|---|---|
| fragment | 1.20 [0.31, 2.80] | 2.6 [1.0, 6.7] | 260 [134, 508] | 32.6 [22.5, 39.6] | 3.9 [2.4, 7.1] | 0.61 [0.47, 0.72] | 12.2 [8.0, 16.3] | 0.45 [0.26, 0.72] | 79 % |
| duplicate | 5.45 [2.76, 9.52] | 12.6 [6.7, 21.0] | 934 [684, 1198] | 48.2 [39.7, 56.8] | 11.8 [9.8, 16.9] | 0.68 [0.53, 0.77] | 15.8 [10.4, 20.7] | 0.15 [0.10, 0.30] | 60 % |
| background | 1.59 [0.79, 3.02] | 3.3 [2.5, 8.8] | 659 [528, 726] | 47.8 [43.8, 99.6] | 10.8 [6.9, 14.2] | 0.76 [0.61, 0.81] | 9.0 [7.5, 9.1] | 0.36 [0.00, 0.73] | 33 % |
| gt_gap | 0.55 [0.17, 1.11] | 1.8 [1.4, 2.3] | 372 [207, 539] | 22.8 [19.5, 27.3] | 3.1 [1.9, 5.1] | 0.45 [0.42, 0.52] | 15.4 [9.3, 21.7] | 0.14 [0.08, 0.21] | 0 % |
| all extras | 2.02 [0.70, 4.70] | 4.8 [1.6, 11.2] | 477 [200, 778] | 36.1 [25.3, 48.3] | 6.0 [2.9, 10.4] | 0.63 [0.49, 0.73] | 12.8 [8.8, 17.7] | 0.31 [0.15, 0.60] | 70 % |

Not available in the dumps and so not characterised: 2D mask size and the exact number of frames an item appears in (per-item masks / frame lists are in the SAM dump, scratch only). `nv_mean` (mean number of views per lift point, of 24 frames) is the closest stored proxy. Extras are not low-evidence: their SAM score (0.63) and views per point (12.8) are close to matched items (matched: 25th-50th percentile SAM score 0.74-0.85, views 10.4-13.6; 10th percentile 0.61 and 8.3), so score and view floors cannot separate them (section 3).

**The extras are not what makes C1's dish total worse.** Extra volume is 1568 mL = 2.6 % of the summed GT dish volume. C1's summed estimate is 55.2 L against 60.0 L GT (-8 %, mean signed dish error -1.9 %): the dish is under-, not over-estimated. Removing every extra with GT knowledge (row `oracle` below) moves the dish-total median APE only from 16.39 to 16.00, still 0.76 above C0's 15.24 (inside the +1.0 tolerance, but the gap to C0 is mostly not extras: 0.39 of 1.15 points). A rule that merges fragments leaves the dish total unchanged by construction.

## 2. What the pipeline already has

- `run_meal.min_item_points = 50` (default): items with < 50 lifted points are dropped before the scorer sees them (116 dropped items on C1 dev already); the extras here have a median 477 points, so it never fires on them.
- `merge` modes in `run_meal` (`labels.merge_contiguous`, on lifted points): `name` (= C0/C2, kills the C1 gain: own-item 62.9 %), `instance`, `samename`, `generic`, `instance+generic`. Only `none` and `name` were run on this dev set. `instance` (keep a touching same-name pair apart when no frame's mask covers both, `labels.pair_evidence`) is the existing mechanism aimed at exactly this fragment-vs-real-pair question; it acts on lifted points and mask evidence, so it needs a re-replay from the SAM dump (scratch, cluster), not the JSONs. Not run here.
- `results/mask_postproc/` (2D, before linking, all default off, 11 hard_v12 scans, not this track): B1 same-name 2D merge lowered inst mIoU (-0.041, merged items 6 -> 10; only 64 % of merges join the same GT id); B2 drops by frame score / area / compactness lowered mIoU for score >= 0.4 or compact >= 0.5 (-0.04 to -0.125). Same lesson as section 3: score-type floors hurt.
- Nothing item-level after the lift: no volume-share floor and no fragment merge on kept items exists. Section 3 prototypes those offline.

## 3. Post-processing rules replayed on dev (exploratory)

Rules act only on stored fields (`volume_ml`, `mask_score`, `extras.nv_mean / contact_frac / n_nbr / nbr_vol_ml`). The touching neighbours' ids are not stored, only `n_nbr` and their summed volume; `extras.neighbours` recovers the ids by exact subset-sum, unique for all 707 C1 dev items. No lift npz is needed, nothing was fetched.

Rules (opt-in dicts of `apply_rule`):
- **vf{p}** volume floor: drop items under p x dish volume (dish volume before the rule).
- **vt{p}** touching floor: the same, but only items with `contact_frac >= 0.1` (small items touching another item; an isolated small garnish stays).
- **mg{r}** fragment merge: an item with volume <= r x its target merges into its largest strictly bigger touching neighbour of the same name (generic "food" may join any named neighbour); contact_frac >= 0.1. Volume and mass are added: an approximation, a real merge would re-carve the union.
- **sc / nv** score floor (mask_score < s) and view floor (nv_mean < k).
- Suffix `_vf01` etc. = followed by that floor. `oracle` = GT ceiling (drops every item that owns no scored GT item), a diagnostic, not a rule.

Absolute (C1 = unmodified, C0 = main path; guard = extras/scene <= 0.405):

| arm / rule | definition | extras/scene | strict median APE [CI] | own-item % | dish-total median APE |
|---|---|---|---|---|---|
| C0 | main path | 0.155 | 45.04 [38.33, 55.47] | 59.2 | 15.24 |
| C1 | single food item, merge none | 1.109 | 31.34 [27.29, 36.06] | 88.2 | 16.39 |
| vf01 | `{vol_frac:0.01}` | 0.741 | 31.34 [27.29, 36.06] | 86.6 | 16.50 |
| vf02 | `{vol_frac:0.02}` | 0.569 | 31.89 [28.00, 36.52] | 84.6 | 16.50 |
| vf03 | `{vol_frac:0.03}` | 0.420 | 33.91 [30.06, 38.48] | 81.7 | 16.37 |
| vf05 | `{vol_frac:0.05}` | 0.253 | 35.82 [30.88, 41.48] | 75.9 | 17.23 |
| vt03 | `{vol_frac:0.03,touching:0.1}` | 0.489 | 32.18 [28.61, 37.05] | 83.3 | 15.88 |
| vt04 | `{vol_frac:0.04,touching:0.1}` | 0.431 | 33.14 [28.89, 37.57] | 81.2 | 15.80 |
| **vt05** | `{vol_frac:0.05,touching:0.1}` | **0.351** | 33.91 [29.93, 38.33] | 79.0 | 16.37 |
| vt08 | `{vol_frac:0.08,touching:0.1}` | 0.259 | 35.36 [30.84, 40.17] | 75.4 | 17.14 |
| vt05c3 | `{vol_frac:0.05,touching:0.3}` | 0.592 | 32.08 [28.61, 37.02] | 85.0 | 16.86 |
| mg05 | `{merge:{ratio:0.5,contact:0.1}}` | 0.408 | 35.03 [30.28, 40.23] | 72.1 | 16.39 |
| mg07 | `{merge:{ratio:0.7,contact:0.1}}` | 0.356 | 36.26 [30.88, 42.36] | 69.9 | 16.39 |
| mg10 | `{merge:{ratio:1.0,contact:0.1}}` | 0.293 | 39.36 [32.00, 48.20] | 66.8 | 16.39 |
| mg10c3 | `{merge:{ratio:1.0,contact:0.3}}` | 0.592 | 32.34 [27.80, 38.21] | 82.1 | 16.39 |
| mg05_vf01 | merge 0.5 then floor 1 % | 0.299 | 35.03 [30.28, 40.23] | 71.6 | 16.39 |
| mg05_vf02 | merge 0.5 then floor 2 % | 0.264 | 35.36 [30.61, 40.68] | 70.3 | 16.39 |
| mg07_vf01 | merge 0.7 then floor 1 % | 0.253 | 36.26 [30.88, 42.36] | 69.4 | 16.39 |
| mg05_vt03 | merge 0.5 then touching floor 3 % | 0.299 | 35.65 [30.80, 41.86] | 69.7 | 16.53 |
| sc50 | `{min_score:0.5}` | 0.822 | 31.73 [27.74, 36.32] | 85.5 | 16.00 |
| sc60 | `{min_score:0.6}` | 0.621 | 33.66 [29.21, 38.09] | 79.9 | 18.38 |
| nv08 | `{min_nv:8}` | 0.874 | 34.63 [30.46, 39.92] | 81.2 | 17.43 |
| oracle | GT-aware ceiling | 0.000 | 31.34 [27.29, 36.06] | 88.2 | 16.00 |

Paired (rule minus reference; negative strict-median / capped diff = rule better; own-item diff in fraction; CIs scene-clustered paired bootstrap, seed 0, 10,000; dish diff = point only):

| rule | vs C1: strict-median diff | vs C1: mean capped diff | vs C1: own-item diff | vs C1: extras/scene diff | vs C1: dish diff | vs C0: strict-median diff | vs C0: mean capped diff | vs C0: own-item diff | vs C0: extras/scene diff | vs C0: dish diff |
|---|---|---|---|---|---|---|---|---|---|---|
| C1 (for reference) | 0 | 0 | 0 | 0 | 0 | -13.70 [-22.57, -7.95] | -13.18 [-16.13, -10.24] | +0.29 [+0.23, +0.34] | +0.95 [+0.69, +1.25] | +1.15 |
| vf01 | +0.00 [+0.00, +0.00] | +0.29 [+0.08, +0.56] | -0.02 [-0.03, -0.01] | -0.37 [-0.51, -0.25] | +0.11 | -13.70 [-22.57, -7.95] | -12.89 [-15.83, -10.00] | +0.27 [+0.22, +0.33] | +0.59 [+0.40, +0.80] | +1.25 |
| vf02 | +0.56 [+0.00, +2.11] | +1.35 [+0.62, +2.19] | -0.04 [-0.06, -0.02] | -0.54 [-0.74, -0.37] | +0.11 | -13.14 [-21.82, -7.30] | -11.83 [-14.87, -8.88] | +0.25 [+0.20, +0.30] | +0.41 [+0.26, +0.59] | +1.25 |
| vf03 | +2.58 [+0.56, +4.60] | +3.19 [+1.93, +4.51] | -0.07 [-0.09, -0.04] | -0.69 [-0.92, -0.48] | -0.03 | -11.12 [-20.18, -5.60] | -9.98 [-13.21, -6.88] | +0.22 [+0.17, +0.28] | +0.26 [+0.15, +0.40] | +1.12 |
| vf05 | +4.49 [+1.17, +7.64] | +5.86 [+3.79, +8.20] | -0.12 [-0.16, -0.09] | -0.86 [-1.13, -0.61] | +0.84 | -9.21 [-18.28, -3.72] | -7.32 [-10.74, -4.01] | +0.17 [+0.12, +0.22] | +0.10 [+0.01, +0.20] | +1.98 |
| vt03 | +0.84 [+0.08, +2.96] | +1.98 [+1.09, +2.97] | -0.05 [-0.07, -0.03] | -0.62 [-0.83, -0.43] | -0.51 | -12.86 [-21.25, -6.65] | -11.20 [-14.31, -8.20] | +0.24 [+0.19, +0.29] | +0.33 [+0.21, +0.47] | +0.64 |
| vt04 | +1.80 [+0.28, +3.76] | +3.05 [+1.85, +4.32] | -0.07 [-0.09, -0.05] | -0.68 [-0.90, -0.47] | -0.60 | -11.90 [-20.67, -6.18] | -10.13 [-13.26, -7.15] | +0.22 [+0.17, +0.27] | +0.28 [+0.17, +0.39] | +0.55 |
| **vt05** | +2.58 [+0.47, +4.44] | +3.79 [+2.39, +5.28] | -0.09 [-0.12, -0.06] | -0.76 [-1.00, -0.54] | -0.03 | -11.12 [-20.17, -5.59] | -9.38 [-12.45, -6.41] | +0.20 [+0.15, +0.25] | +0.20 [+0.10, +0.30] | +1.12 |
| vt08 | +4.02 [+1.12, +6.40] | +5.64 [+3.88, +7.48] | -0.13 [-0.16, -0.10] | -0.85 [-1.11, -0.62] | +0.75 | -9.68 [-18.72, -4.36] | -7.54 [-10.71, -4.45] | +0.16 [+0.11, +0.21] | +0.10 [+0.02, +0.20] | +1.90 |
| vt05c3 | +0.74 [+0.03, +2.80] | +1.33 [+0.54, +2.28] | -0.03 [-0.05, -0.02] | -0.52 [-0.71, -0.35] | +0.47 | -12.96 [-21.53, -6.70] | -11.85 [-14.88, -8.87] | +0.26 [+0.21, +0.31] | +0.44 [+0.28, +0.61] | +1.62 |
| mg05 | +3.69 [+0.67, +6.47] | +4.99 [+3.21, +6.84] | -0.16 [-0.21, -0.12] | -0.70 [-0.93, -0.50] | -0.00 | -10.01 [-18.98, -4.82] | -8.19 [-11.28, -5.07] | +0.13 [+0.08, +0.18] | +0.25 [+0.14, +0.37] | +1.15 |
| mg07 | +4.93 [+0.97, +8.79] | +6.21 [+4.15, +8.35] | -0.18 [-0.23, -0.13] | -0.75 [-0.99, -0.54] | -0.00 | -8.77 [-17.36, -3.62] | -6.97 [-10.06, -3.91] | +0.11 [+0.06, +0.16] | +0.20 [+0.11, +0.30] | +1.15 |
| mg10 | +8.02 [+3.07, +13.30] | +8.46 [+5.98, +10.98] | -0.21 [-0.27, -0.16] | -0.82 [-1.08, -0.59] | -0.00 | -5.68 [-14.54, +0.17] | -4.72 [-8.10, -1.41] | +0.08 [+0.02, +0.13] | +0.14 [+0.07, +0.22] | +1.15 |
| mg10c3 | +1.00 [-0.34, +4.09] | +2.51 [+1.20, +3.98] | -0.06 [-0.09, -0.03] | -0.52 [-0.70, -0.36] | -0.00 | -12.70 [-20.91, -6.42] | -10.66 [-13.70, -7.75] | +0.23 [+0.18, +0.28] | +0.44 [+0.28, +0.61] | +1.15 |
| mg05_vf01 | +3.69 [+0.67, +6.47] | +5.05 [+3.26, +6.89] | -0.17 [-0.21, -0.12] | -0.81 [-1.06, -0.59] | -0.00 | -10.01 [-18.98, -4.82] | -8.13 [-11.19, -5.06] | +0.12 [+0.07, +0.17] | +0.14 [+0.06, +0.24] | +1.15 |
| mg05_vf02 | +4.02 [+0.90, +7.02] | +5.74 [+3.92, +7.61] | -0.18 [-0.23, -0.13] | -0.84 [-1.10, -0.61] | -0.00 | -9.68 [-18.42, -4.46] | -7.44 [-10.54, -4.33] | +0.11 [+0.06, +0.16] | +0.11 [+0.03, +0.20] | +1.15 |
| mg07_vf01 | +4.93 [+0.97, +8.79] | +6.27 [+4.23, +8.40] | -0.19 [-0.24, -0.14] | -0.86 [-1.12, -0.61] | -0.00 | -8.77 [-17.36, -3.62] | -6.90 [-9.96, -3.86] | +0.10 [+0.05, +0.15] | +0.10 [+0.02, +0.18] | +1.15 |
| mg05_vt03 | +4.32 [+1.12, +7.62] | +6.01 [+4.15, +7.94] | -0.18 [-0.23, -0.14] | -0.81 [-1.06, -0.59] | +0.14 | -9.38 [-18.05, -3.98] | -7.16 [-10.36, -3.94] | +0.11 [+0.05, +0.16] | +0.14 [+0.06, +0.25] | +1.29 |
| sc50 | +0.39 [+0.00, +1.67] | +0.70 [+0.22, +1.30] | -0.03 [-0.04, -0.01] | -0.29 [-0.44, -0.16] | -0.39 | -13.31 [-22.14, -7.42] | -12.47 [-15.56, -9.46] | +0.26 [+0.21, +0.32] | +0.67 [+0.44, +0.92] | +0.76 |
| sc60 | +2.32 [+0.30, +4.22] | +2.82 [+1.69, +4.03] | -0.08 [-0.11, -0.06] | -0.49 [-0.69, -0.31] | +1.98 | -11.38 [-20.37, -5.77] | -10.36 [-13.42, -7.30] | +0.21 [+0.15, +0.26] | +0.47 [+0.28, +0.68] | +3.13 |
| nv08 | +3.29 [+0.52, +5.99] | +3.89 [+2.08, +5.91] | -0.07 [-0.10, -0.04] | -0.24 [-0.36, -0.13] | +1.03 | -10.41 [-19.70, -4.97] | -9.29 [-12.62, -5.94] | +0.22 [+0.16, +0.28] | +0.72 [+0.49, +0.97] | +2.18 |
| oracle | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -1.11 [-1.43, -0.82] | -0.39 | -13.70 [-22.57, -7.95] | -13.18 [-16.13, -10.24] | +0.29 [+0.23, +0.34] | -0.16 [-0.23, -0.09] | +0.76 |

### Reading it
1. **Dominant bucket = fragments and near-equal splits of a real item (183 of 193).** Rules therefore have to merge or drop pieces of items the scorer otherwise credits, so they cost own-item rate and strict APE.
2. **Two rules get C1 under 0.405 (point estimate) and keep most of the gain over C0**, both at a price vs C1:
   - **vt05** (drop items < 5 % of dish volume that touch another item): 0.351 extras (vs C0 +0.20 [+0.10, +0.30]); strict median 33.91, i.e. -11.12 [-20.17, -5.59] vs C0 = **81 %** of C1's -13.70 gain (mean capped diff 71 % of C1's); own-item 79.0 % vs C0 59.2 % (-9 points vs C1); vs C1 +2.58 [+0.47, +4.44], CI excludes 0.
   - **vf05** (same without the touching condition, 5 %): 0.253, 67 % of the gain, but worse (+4.49 vs C1, own-item 75.9 %, dish 17.23). The `touching` condition is what makes vt05 better than the plain floor at similar extras (vf03 0.420 / +2.58 vs vt05 0.351 / +2.58 at the same strict cost).
   - Merge-only rules cost more: mg05 sits at 0.408 (misses 0.405 by 0.003) with +3.69 vs C1 and 62 % of the capped gain, own-item 72 %; mg07/mg10 reach 0.356/0.293 but own-item 70/67 % and 53 %/41 % of the strict-median gain (mg10 vs C0 CI touches 0). Merging cannot tell a fragment from a real adjacent same-name item, and the real ones lose their own-item match (own-item -16 to -21 points).
3. **Score and view floors do not work**: sc50 / nv08 barely move extras (0.82 / 0.87) and sc60 / nv08 lose 2.3-3.3 strict points and push dish APE to 18.4 / 17.4. Extras look like real items on both (section 1).
4. **The dish-total test A(d) is not rescued.** Dish median APE for the passing-guard rules: vt05 16.37, mg05_vf01 16.39, i.e. +1.12 / +1.15 over C0 (tolerance +1.0). The medians jump with the threshold (vt03 15.88, vt04 15.80, vf05 17.23) and are within the scene bootstrap noise (CIs about +-2.3); the GT-aware ceiling is 16.00 (+0.76). No rule that meets the extras guard also meets A(d) on its point estimate (vt04 15.80 meets A(d) with 0.431 extras).
5. Selection optimism: thresholds were scanned on dev; vt05's 5 % is one point of a sweep (vt03 0.489, vt04 0.431, vt05 0.351 and 0.405 sits between vt04 and vt05) and the strict-median CI vs C1 only just excludes 0 at the low end. The adapter arm C3 (0.26 extras, strict median 27.87, -3.47 vs C1) still beats every rule on dev, but it is flattered on dev (shared assets).

### What was not tried / limits
- Not replayable from the JSONs and not run: `merge instance` / `samename` / `generic` arms and any frame-count or 2D-size rule (need the SAM dump or `*.lift.npz`, scratch only: `$SCRATCH/seg_upgrade/<tree>/dump/single_stock/**` for masks per frame, and `runs/C1/<set>/<scene>.lift.npz` (xyz, lift_label) for point-level adjacency). Not fetched.
- Replayed merges add volumes; the real merge would re-run carve / envelope on the union (a sum of fragment volumes over-states a union of overlapping carves slightly). A merged fragment that owned a GT item turns the target into a blob, the harness's own scoring convention.
- Rules are offline prototypes. If one is adopted it would go into `run_meal` as an opt-in flag (default off); nothing in the pipeline was changed.
