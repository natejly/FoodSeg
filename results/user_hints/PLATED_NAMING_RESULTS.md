# Plated-scene VLM naming (naming only, no SAM), 174 dev scenes: results

2026-11-30, branch nov-checkpoint. Pre-registration: `PLATED_NAMING_PREREG.md` (committed before the GPU run, d997b3b6). Code: `pipeline/eval/user_hints/plated_naming.py` (crops + signals), `plated_naming_analysis.py` (CPU analysis), `scripts/bouchet/plated_naming_{crops,signals}.sbatch`. Raw output: `plated_naming/signals.tar.gz` (174 per-scene JSON, 7.7 MB unpacked), numbers in `plated_naming/results.json`. Qwen3-VL-8B via vLLM, H200 `gpu_devel`, signals flag ON, v5 and v6 not used. This is the first non-oracle naming on plated scenes.

Run: crops on the CPU `day` partition (job 35160118, 8 shards, 174/174 scenes, no errors, no GPU); naming job 35160181 (COMPLETED, Elapsed 20:27 = **0.341 GPU-h** of the 0.8 cap), 174/174 scenes named, 0 failures, 0 generic names.

## Headline

The VLM recovers about a quarter of the plated items by the pre-registered scorer, and the frozen wrong-name detector does not transfer (AUROC 0.575, CI includes 0.5).

## Tables (scorer = `toks` overlap = `e1.name_ok`, per the prereg; GT = unique oracle names per scene, 450 items; 556 instances)

| Metric | Value (scene-cluster bootstrap 95% CI) |
|---|---|
| Item recall, macro over scenes | 0.249 [0.205, 0.298] |
| Item precision of names, macro | 0.308 [0.252, 0.365] |
| Item recall, micro (per-item name accuracy) | 0.242 (109/450) |
| Precision, micro | 0.333 (112/336 names) |
| Scenes with every item recalled / perfect (recall and precision 1) | 9.8% / 9.2% |
| First (top) VLM name correct | 0.368 (64/174); 0.208 on the 48 single-item scenes |
| VLM names generic or empty | 0 / 336 |
| Names per scene vs GT items | 336 names for 450 items |

By GT item count:

| GT items | scenes | recall | precision | mean names |
|---|---|---|---|---|
| 1 | 48 | 0.229 | 0.219 | 1.06 |
| 2 | 56 | 0.295 | 0.345 | 1.68 |
| 3 | 24 | 0.264 | 0.305 | 2.29 |
| 4 | 22 | 0.170 | 0.352 | 2.41 |
| 5 | 17 | 0.235 | 0.359 | 3.29 |
| 6 | 5 | 0.333 | 0.427 | 4.20 |
| 7 | 1 | 0.143 | 0.400 | 5.00 |
| 8 | 1 | 0.000 | 0.000 | 1.00 |

Count error (names minus GT items): mean signed -0.66 [-0.83, -0.49], mean absolute 0.80, exactly right in 50.6% of scenes. Histogram: -7:1, -4:2, -3:8, -2:25, -1:38, 0:88, +1:11, +2:1. The VLM under-counts (merging or skipping items), it rarely over-lists. Counts are right half the time while the names are mostly wrong: the failure is vocabulary and identity, not enumeration.

Failures: 341 missed GT items (of 450), 224 hallucinated names (of 336), 2 merged names (a name matching two GT items). Counts here use the unchanged scorer.

## Failure cases (fixed rule: first 6 scene ids per category)

| Kind | Scene | GT | VLM names |
|---|---|---|---|
| merged | v3train_s000016 | corn, egg whites, meatloaf, pesto, white rice, yogurt | white rice, grilled corn on the cob, yogurt, lentil loaf |
| merged | v3train_s000094 | costco-california-sushi-roll-4, costco-salad-sushi-roll-4, toast-with-strawberry-jam | sushi roll |
| missed / hallucinated | gtrain_s002000 | cucumber-piece, spaghetti, toast-with-strawberry-jam | toasted bread, bean sprouts, zucchini, cucumber, fried noodles |
| missed / hallucinated | gtrain_s002005 | baked beans, brown rice, chicken-leg, costco-salad-sushi-roll-6, salad-beef-strip | brown rice |
| missed / hallucinated | gtrain_s002007 | toast-with-strawberry-jam | toasted sandwich |
| missed / hallucinated | gtrain_s002009 | toast-with-strawberry-jam | toasted bread |
| missed / hallucinated | gtrain_s002010 | black beans, chicken-wing, radicchio, roasted eggplant, salad-chicken-strip | red cabbage, truffle |
| hallucinated | gtrain_s002025 | cucumber-piece, white rice | white rice, zucchini |

Most missed GT names: toast-with-strawberry-jam 41, cucumber-piece 18, chicken-wing 15, crispy-pork-rib 12, dal 11, green curry 9, sour cream 9. Most frequent hallucinated names: toasted bread 27, zucchini 16, avocado 10, oatmeal 10, toasted sandwich 6, green leaf 5.

Scorer caveat that matters for reading these numbers: "toasted bread" for a toast-with-jam item is a near miss that the token scorer rejects ("toasted" does not stem to "toast"), so the top "hallucination" is partly a label-vocabulary artifact. Post-hoc sensitivity (NOT pre-registered, not a scorer replacement): letting names and GT also match on a shared 4-letter word prefix lifts recall 0.242 to 0.311 and precision 0.333 to 0.435. The conclusion (most items not named as the generator labelled them) holds under both. Real confusions also exist: zucchini for cucumber-piece (16 times), avocado, oatmeal, red cabbage and truffle for dark or unfamiliar dishes. GT names are generator labels (e.g. "costco-salad-sushi-roll-6", "stack-of-tofu-4pc", "salad-chicken-strip") that no VLM would output verbatim, so a lower bound on naming usefulness, not on food recognition.

## Comparison with MF3D single-item naming (same VLM, same prompt, this repo's own run)

| Domain | Top-name correct | Notes |
|---|---|---|
| MF3D single items, 290 scans | 0.679 (197/290); dev 0.705, held-out 0.656 | `NAMING_RESULTS.md`; category-level GT, one item, tight object crop |
| Plated, first name, 174 scenes | 0.368 | whole-footprint crop (plate included), generator-label GT |
| Plated, single-item scenes only (48) | 0.208 | closest like-for-like, still a different GT vocabulary |

Plated naming is about half as accurate as MF3D at the top name; the single-item plated scenes are the worst, which points at the GT vocabulary and the crop (whole plate and plate rim in view) more than at the number of items. Not a controlled comparison.

## Replayable fraction ("VLM names as SAM prompts" on the existing dev dumps)

Prompts in each scene's dump: "food", the scene's oracle names, plate/bowl/cup, fork/knife/spoon/napkin/phone, sauce, "food item" (`eval.samlift_dump.prompts_for`). A VLM name replays if, after `segment.simplify(name, table=False)`, it equals one of them.

| | Count | Share |
|---|---|---|
| VLM names exactly equal to a dumped prompt | 59 / 336 | **17.6%** (hyphen-as-space sensitivity: same, 17.6%) |
| of those, equal to an oracle name | 53 | 15.8% of names |
| of those, generic/container/clutter/extra prompt | 6 | 1.8% |
| Scenes whose entire name list replays | 12 / 174 | 6.9% |

So about 82% of VLM name strings, and 93% of scenes, are not replayable on CPU and need a new dump. Further, the 59 replayable names are almost all right names (they equal oracle strings), so a CPU replay would silently drop the wrong names and overstate the arm. Most frequent unreplayable strings: toasted bread 27, zucchini 16, avocado 10, oatmeal 10, toasted sandwich 6.

## Wrong-name detector, out of domain (frozen S_34, nothing fitted on plated)

Unit = each VLM name (336, 224 wrong = 66.7% base rate, label = matches no GT item). Features per name computed as in the prereg (B0 + sampled-name and per-view agreement; the scene-level entropy and distinct-count features are unchanged).

| Score | AUROC (scene-cluster CI) |
|---|---|
| Frozen detector S_34 | **0.575 [0.495, 0.645]**; AUPRC 0.696 (base rate 0.667) |
| Vote share alone | 0.593 [0.530, 0.652] |
| Frozen detector, first names only (174, 110 wrong) | 0.631 (vote share alone 0.649) |
| Mean P(wrong): wrong names / right names | 0.380 / 0.353 |
| MF3D reference (frozen model) | dev OOF 0.791, held-out 0.811 |

The CI includes 0.5, which the prereg reads as no transfer. The score also barely moves with correctness (0.380 vs 0.353), and vote share alone is as good or better than the learned model, as on MF3D. First names do a bit better (0.63) because that is what the features were built on. With two thirds of names wrong and sampled agreement not tracking it, the VLM is confidently wrong on plates: votes and samples agree with each other about names that do not match the labels.

## Recommendation on a union SAM re-dump (about 0.45 GPU-h)

Not yet. (1) The answer it would give is already largely determined: with 76% of items unnamed and 66% of names wrong under the generator labels, a VLM-names-as-prompts arm will mostly measure how SAM behaves on mismatched or invented prompts; the oracle-vs-VLM gap will be dominated by naming. (2) Whether a name is "right" depends on a scorer and a label vocabulary that this run shows to be a large share of the miss (toast vs toasted; generator labels). Fix that first (decide the food-class level at which plated naming is scored, CPU only, the 174 outputs are already in hand), and consider a crop or prompt change for plates, before paying for a dump. (3) If the author still wants the SAM coupling number, a cheaper version is a re-dump of the roughly 60 scenes with the highest recall (for example scenes with recall 1 or with at least half the items named, a rule fixed from these results) at about 0.15 GPU-h, reading it as an upper bound. The full 0.45 GPU-h re-dump is worth it only after the naming side is fixed.

## What this does NOT show

- Nothing about masks, volume, mass or kcal with VLM names: no SAM was run, so no V-A or V-B arm exists and no per-stage covariance is measured.
- Not food recognition quality on real photos: plated scenes are synthetic renders and GT names are generator labels; the 2 real scans were not included.
- The detector result is out-of-domain on a label definition (name matches no GT item) that the scorer's vocabulary partly drives; it says the frozen MF3D detector does not separate wrong from right here, not that no detector could. Nothing was refit on plated.
- Item-level logprob, forced-candidate and verifier signals cover only the first item and were not used in the plated detector test beyond what S_34 needs; item-level image-text signals need masks (stage C, not run).
- The recall/precision values depend on the token scorer, unchanged by design; the prefix-match sensitivity is post-hoc and descriptive. No human review of names was done.
- Dev is the adapter-contaminated split for SAM (not for the VLM, which never trained on it); the 174 scenes are one split, scene-clustered CIs only. Comparison with MF3D is not controlled.

## Deviations from the prereg

- No pose refinement in the crop stage (declared in the prereg). The deployed tree had one added file (`plated_naming.py`) and two sbatch files; harness commit stays 3105f866 for the naming code.
- GT item count is 450 unique names (556 instances); the design note's 552 counted instances. Metrics use unique names as the prereg states.
- The prereg listed "first 6 by sorted scene id" for examples; the merged category has only 2 cases in total. The "micro totals over 552-ish" phrase in the prereg is superseded by 450 (unique names).
- Poll interval: one squeue poll fell a few minutes inside the 10-minute floor; no other deviation. GPU-h 0.341 of 0.8, no overrun, the default partition was not tried (gpu_devel used directly, as in the earlier naming jobs).
