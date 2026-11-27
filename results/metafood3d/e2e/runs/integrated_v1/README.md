# integrated_v1: first benchmark of the whole current working tree (MF3D sim scans + both real demo scans)

Code: local `pipeline/` (branch nov-checkpoint, uncommitted) rsynced without `--delete` into `~/project_cpsc4900/cpsc4900_njl36/pipeline_integrated/{pipeline,data}`
(own `data/fndds`, `data/density`, csvs; `scripts/bouchet/mf3d_integrated_sync.sh`; shared `pipeline/`, `sync.sh` untouched). Scans are read-only symlink views
(`data/metafood3d/e2e_scans_integrated/*`, own `masks/`, `lift.npz`). 299 objects x {orbit, top1} x {A: oracle name + GT masks, B: VLM names -> SAM 3 -> full pipeline}.
Jobs: B plane + VLM names 32753527 (16 shards, GPU), A plane 32753528, A auto 32753529, B auto 32755171 (CPU, reuses the B-plane masks and names, so plane vs auto differ only in
volume), real 32755186, naming re-score 32754084, tests 32754066/7 (+32755836 final). Harness additions: `mf3d_e2e_run.py --view-root/--reuse-masks/--names-from`,
scorer `eval/mf3d_integrated_report.py` (`table.md`, `per_object.csv`), raw JSONs in `plane/raw`, `auto/raw`.
The baseline is `results/metafood3d/e2e/raw` (original run) scored with the same scorer (matches `runs/baseline_rescored`).

Metrics: vol = reported `volume_ml` (carved volume when `--volume auto` carved, else plane closing); bias/APE vs the exact watertight mesh volume (n = watertight objects only);
mass APE vs sheet weight; kcal = pipeline mass x real offline lookup (`nutrition.local_per100g`: nutrition_local.csv, then FNDDS 2019-2020) vs sheet kcal, with the oracle name (sheet
category) or the pipeline's item names (sum over items); name match = synonym-aware match of the top item to category / Food_Type; failures = runs without a usable answer.
The baseline pipeline had no fallback for "food", so its predicted-name kcal is undefined (excluded) for those scans: its n is smaller (191/136 vs 279/277), so the predicted-name
column is not like for like. Median / mean, non-bowl first, bowls separately.

### non-bowl (290 objects)

| run | n ok / runs | vol bias vs mesh, % (median) | vol APE vs mesh, % med / mean | mass APE, % med / mean | kcal APE, oracle name | kcal APE, predicted name | name match (syn) | items / object | failures |
|---|---|---|---|---|---|---|---|---|---|
| A orbit baseline | 290/290 | +23.7 | 23.7 / 32.1 (n=125) | 32.5 / 60.8 | 36.3 / 67.4 | 36.3 / 67.4 (n=281) | - | 1.00 | 0 |
| A orbit integrated plane | 290/290 | +21.3 | 21.3 / 29.9 (n=125) | 24.0 / 48.6 | 30.7 / 54.8 | 30.7 / 54.8 (n=281) | - | 1.00 | 0 |
| A orbit integrated auto | 290/290 | +8.3 | 8.3 / 14.4 (n=125) | 23.5 / 36.9 | 27.4 / 42.6 | 27.4 / 42.6 (n=281) | - | 1.00 | 0 |
| A top1 baseline | 290/290 | +26.8 | 26.8 / 39.0 (n=125) | 35.7 / 68.0 | 39.4 / 75.1 | 39.4 / 75.1 (n=281) | - | 1.00 | 0 |
| A top1 integrated plane | 290/290 | +25.9 | 25.9 / 38.7 (n=125) | 30.8 / 56.2 | 32.9 / 62.7 | 32.9 / 62.7 (n=281) | - | 1.00 | 0 |
| A top1 integrated auto | 290/290 | +25.9 | 25.9 / 38.7 (n=125) | 30.8 / 56.2 | 32.9 / 62.7 | 32.9 / 62.7 (n=281) | - | 1.00 | 0 |
| B orbit baseline | 279/290 | +20.4 | 22.3 / 28.7 (n=117) | 30.4 / 48.8 | 32.2 / 52.7 | 33.7 / 79.5 (n=191) | 46% | 1.75 | 11 |
| B orbit integrated plane | 286/290 | +18.7 | 20.0 / 27.2 (n=123) | 28.0 / 42.8 | 31.0 / 45.8 | 37.4 / 66.3 (n=279) | 60% | 1.07 | 4 |
| B orbit integrated auto | 286/290 | +7.7 | 8.3 / 15.2 (n=123) | 27.3 / 36.9 | 28.0 / 40.1 | 31.4 / 57.7 (n=279) | 60% | 1.07 | 4 |
| B top1 baseline | 258/290 | +21.9 | 21.9 / 30.5 (n=112) | 29.6 / 48.8 | 31.7 / 51.1 | 34.7 / 74.4 (n=136) | 34% | 1.52 | 32 |
| B top1 integrated plane | 282/290 | +21.5 | 21.6 / 30.9 (n=122) | 27.3 / 42.1 | 28.6 / 45.5 | 38.8 / 69.6 (n=277) | 44% | 1.07 | 8 |
| B top1 integrated auto | 282/290 | +21.5 | 21.6 / 30.9 (n=122) | 27.3 / 42.1 | 28.6 / 45.5 | 38.8 / 69.6 (n=277) | 44% | 1.07 | 8 |

### bowls (9 objects, reported separately: the GT mask includes the bowl)

| run | n ok / runs | vol bias vs mesh, % (median) | vol APE vs mesh, % med / mean | mass APE, % med / mean | kcal APE, oracle name | kcal APE, predicted name | name match (syn) | items / object | failures |
|---|---|---|---|---|---|---|---|---|---|
| A orbit baseline | 9/9 | +25.7 | 25.7 / 25.7 (n=1) | 81.3 / 86.5 | 81.3 / 86.4 | 81.3 / 86.4 (n=9) | - | 1.00 | 0 |
| A orbit integrated plane | 9/9 | +21.4 | 21.4 / 21.4 (n=1) | 79.7 / 83.3 | 79.7 / 83.2 | 79.7 / 83.2 (n=9) | - | 1.00 | 0 |
| A orbit integrated auto | 9/9 | +2.3 | 2.3 / 2.3 (n=1) | 26.5 / 31.3 | 26.5 / 31.2 | 26.5 / 31.2 (n=9) | - | 1.00 | 0 |
| A top1 baseline | 9/9 | +39.5 | 39.5 / 39.5 (n=1) | 75.6 / 96.5 | 75.6 / 96.4 | 75.6 / 96.4 (n=9) | - | 1.00 | 0 |
| A top1 integrated plane | 9/9 | +38.5 | 38.5 / 38.5 (n=1) | 75.7 / 96.4 | 75.7 / 96.3 | 75.7 / 96.3 (n=9) | - | 1.00 | 0 |
| A top1 integrated auto | 9/9 | +38.5 | 38.5 / 38.5 (n=1) | 75.7 / 96.4 | 75.7 / 96.3 | 75.7 / 96.3 (n=9) | - | 1.00 | 0 |
| B orbit baseline | 9/9 | +3.0 | 3.0 / 3.0 (n=1) | 24.9 / 22.7 | 24.3 / 22.7 | 22.2 / 22.2 (n=9) | 100% | 3.89 | 0 |
| B orbit integrated plane | 9/9 | +4.2 | 4.2 / 4.2 (n=1) | 21.4 / 21.7 | 21.4 / 21.6 | 21.4 / 21.6 (n=9) | 100% | 1.00 | 0 |
| B orbit integrated auto | 9/9 | -7.7 | 7.7 / 7.7 (n=1) | 9.9 / 10.1 | 9.9 / 10.0 | 9.9 / 10.0 (n=9) | 100% | 1.00 | 0 |
| B top1 baseline | 9/9 | +1.9 | 1.9 / 1.9 (n=1) | 20.4 / 22.1 | 20.4 / 22.0 | 20.4 / 21.5 (n=9) | 100% | 1.44 | 0 |
| B top1 integrated plane | 9/9 | +1.9 | 1.9 / 1.9 (n=1) | 20.3 / 22.5 | 20.3 / 22.4 | 20.3 / 22.4 (n=9) | 100% | 1.00 | 0 |
| B top1 integrated auto | 9/9 | +1.9 | 1.9 / 1.9 (n=1) | 20.3 / 22.5 | 20.3 / 22.4 | 20.3 / 22.4 (n=9) | 100% | 1.00 | 0 |

Reading it
- Geometry: auto (carving) cuts the orbit volume bias +21 -> +8 % (A and B) and mass 24.0/48.6 -> 23.5/36.9 (A orbit); for `top1` auto falls back to plane (one view cannot carve) so plane = auto exactly (sanity check: identical rows).
  Plane closing still biases high by +19..+26 % (unchanged known cause).
- Integrated vs baseline, B orbit: mass 30.4/48.8 -> 28.0/42.8 (plane) -> 27.3/36.9 (auto); failures 11 -> 4 (top1 32 -> 8); items/object 1.75 -> 1.07 (fragment merge); name match 46 -> 60 % (orbit), 34 -> 44 % (top1).
- Bowls (9): A-orbit plane stays bad (mass 80 %: GT mask contains the bowl); A-orbit auto 26 % (mechanism not investigated). Bowls B 21 % -> 10 % (auto). n=9, one watertight mesh: anecdotal.
- kcal with predicted name is worse than with the oracle name (naming errors and the generic fallback), as expected: 31.4/57.7 vs 28.0/40.1 (B orbit auto).

## Part 1: labelling trade-off (naming rule), CPU re-score from the saved masks
Change: `segment.name_generic` (segment.py:319) renames a generic "food" instance only when the named prompt covers >= `NAME_EVIDENCE` (2 %) of the instance's pixels (SAM support); otherwise it stays
"food" and the VLM names go to `name_candidates` (segment.py:338/662, item meta in run_meal.py:201). Fragment merge untouched. For "food" items `nutrition.generic_per100g` (nutrition.py:368; median FNDDS
kcal/protein/carb/fat of the 163 foods of the bulk-density table = 126 kcal/100 g) gives a number with `nutrition_source: "generic_fallback"`, `nutrition_confidence: "low"` (run_meal.py:245-268);
`estimate_mass` already handled "food" (kind pile, median pile bulk density 0.609 g/mL, conf 0.35), no change.
Re-score (`labels_resim/`, `eval/mf3d_labels_resim.py --masks-alt`: name_px from the 251 GPU re-run scans, which contain every scan that had a "food" instance; other scans keep their robust_v1 masks), non-bowl B, 580 scans:

| | top item "food" | name match (syn) | items / object | mass APE med / mean | kcal_predname (LOO stand-in) |
|---|---|---|---|---|---|
| robust_v1 | 21.5 % | 51.2 % | 1.69 | 27.8 / 44.5 | 33.3 / 65.6 |
| merge only (ablation) | 19.9 % | 51.8 % | 1.07 | 28.1 / 44.1 | 33.8 / 65.3 |
| labels_v1 (always rename) | 0 % | 56.0 % | 1.07 | 29.3 / 46.1 | 34.5 / 64.8 |
| **new rule** | 18.7 % | 50.7 % | 1.07 | **26.9 / 41.6** | 33.1 / 63.9 |

Mass is back below the merge-only ablation (and better than robust_v1) with the items/object gain kept (96 % of scans have one item); `compare_vs_*.md` has the paired and orbit/top1 splits. Cost: name match 56 -> 50.7 % (the wrong names
labels_v1 produced counted as matches only 23 % of the time anyway). In the full integrated B-plane run 31/286 orbit and 75/282 top1 scans end with a "food" item; the stored candidate is right for 9/31 and 15/76 (29 %, 20 %), which is why it is not applied.

## Part 2: real-scan naming bug (both items "kiwi")
- The VLM did name both (`names.json`: ["sweet potato", "kiwi"], same on both scans; the demo run used these). SAM 3's "kiwi" prompt also fires on the sweet potato: `name_px` of the sweet-potato instance is kiwi 7.1 M / sweet potato 4.9 M px (scan 212836) and
  kiwi 6.0 M / sweet potato 1.7 M (scan 213105). `_choose_name` (segment.py:304) takes the per-instance pixel majority, so "kiwi" wins on any object it fires on; the "sweet potato" prompt only fires on a third of the frames.
- Fix at the root (selection, not threshold): `segment.relative_names` (segment.py:344), called from `name_generic`. When >= 2 named prompts co-fire on an instance (each >= `RIVAL_SHARE` 15 % of its named pixels), the name is the prompt most over-represented on this instance relative to the
  whole scan (instance share / scan share), vague names ("fruit") only if nothing specific co-fires. Single-prompt instances and stray < 15 % co-fires are unchanged, so fragments of one object keep the majority name (MF3D items/object unchanged: 1.07, see Part 1).
  Test: `tests/test_label_merge.py::test_relative_names_broad_prompt_does_not_win_everywhere` (uses the real pixel counts).
- Real scans through the integrated pipeline (SAM 3 + VLM names, full run; plane then auto on the same masks). The "before" rows are robust_v1 code on the same scans:

| scan | run | item | volume mL | mass g | GT (mass / volume) | err mass / volume | kcal |
|---|---|---|---|---|---|---|---|
| 212836 | before (robust_v1) | kiwi | 116 | 91 | 95 g / 90.5 mL | -4% / +29% | 55 |
| 212836 | before (robust_v1) | kiwi | 280 | 218 | 95 g / 90.5 mL | +130% / +209% | 133 |
| 212836 | integrated plane | kiwi | 116 | 91 | 95 g / 90.5 mL | -4% / +28% | 55 |
| 212836 | integrated plane | sweet potato | 279 | 240 | 270 g / 252 mL | -11% / +11% | 207 |
| 212836 | integrated auto | kiwi | 91 | 91 | 95 g / 90.5 mL | -5% / +0% | 55 |
| 212836 | integrated auto | sweet potato | 278 | 306 | 270 g / 252 mL | +13% / +10% | 263 |
| 213105 | before (robust_v1) | kiwi | 267 | 209 | 95 g / 90.5 mL | +120% / +196% | 127 |
| 213105 | before (robust_v1) | kiwi | 102 | 80 | 95 g / 90.5 mL | -16% / +13% | 49 |
| 213105 | integrated plane | kiwi | 102 | 80 | 95 g / 90.5 mL | -16% / +13% | 49 |
| 213105 | integrated plane | sweet potato | 267 | 230 | 270 g / 252 mL | -15% / +6% | 198 |
| 213105 | integrated auto | kiwi | 94 | 94 | 95 g / 90.5 mL | -1% / +4% | 57 |
| 213105 | integrated auto | sweet potato | 257 | 283 | 270 g / 252 mL | +5% / +2% | 243 |

Both items are now named correctly. Sweet potato mass is -11..-15 % (plane) / +5..+13 % (auto); kiwi volume +28 % (plane) / 0..4 % (auto) vs GT, kiwi mass -1..-16 %. The earlier replay from the saved masks gives the same names (`real_replay/`).
Not verified: the one real multi-item meal pair is two scans of the same meal; the rule is untested on real scans with three or more foods.

## Part 4: tests
`pipeline/tests` at HEAD (scratch `git worktree` of HEAD with the untracked data files linked in, since removed) vs the working tree. Local Mac: 9 failed / 179 passed at HEAD, 9 failed / 198 passed now; cluster (`envs/thesis`): 8 failed / 186 passed at HEAD
(`pipeline_headref`), 8 failed / 205 passed now. **The failing sets are identical at HEAD and now: no regression.** Failing in both: test_boundary_refine x2, test_lift_synthetic x3, test_mass_step::test_whole_items_keep_name_and_are_single (KeyError 'fruit'),
test_segment_v2::test_prompt_names_simplify_dedupe_ban and ::test_video_mode_food_primary_split_and_name (KeyError 'egg'); locally also test_synth_mass_labels (passes on the cluster). They are stale or environment failures that predate this work and were not touched.
One test changed on purpose: test_segment_v2::test_image_mode_covote... now expects unsupported generic instances to stay "food" with `name_candidates == ["egg"]`.
