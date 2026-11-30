# Pre-registration: is the plated naming result real or a scoring / synthesis artifact?

2026-11-30, branch nov-checkpoint. Written and committed before any judge output exists and before any crop has been viewed. Tests the finding of `PLATED_NAMING_RESULTS.md`: token-scored item recall 0.24 (0.31 with the post-hoc prefix rule), top name correct in 21 % of single-item plated scenes against 68 % on MF3D single items. v5 and v6 are not used. No data goes to an external API. Code: `pipeline/eval/user_hints/plated_validate.py` (pair list, calibration sample, audit sample, judge client; analysis script added later, same file family). Outputs: `results/user_hints/plated_validate/`.

## 1. Semantic judge scorer

- Judge: Qwen/Qwen3-VL-8B-Instruct served by vLLM on Bouchet, text-only prompts, temperature 0, max 4 new tokens. The prompt is the `PROMPT` constant in `plated_validate.py` (fixed; it is committed with this file). Output yes / partial / no (anything else is recorded as unparsed and counted as no). Caveat fixed in advance: this is the same model that produced the names, so it may share blind spots with the namer; there is no independent judge.
- Question put to it: do name A (VLM) and name B (reference label) refer to the same food for nutrition lookup. yes = same food entry; partial = related but a different entry (family, ingredient, coarser category); no = different.
- Pair universe (one query per unique string pair, so identical strings always get one verdict): plated = every VLM name x every unique GT name of the same scene (174 dev scenes); MF3D = every VLM name of the 290 scans (`naming/signals_{dev,heldout}`) x the scan's category string (lower case, "(bowl)" stripped); pool = the stored `name_p` x category of the 290 non-bowl rows of `error_budget/mass/rows_after.csv` (used only to split the compose pool into right-name / wrong-name rows). 1109 unique pairs.
- Metrics, per scene (plated) or per scan (MF3D): GT item recalled iff some VLM name is judged yes against it; VLM name correct iff judged yes against some GT item of the scene; top-name correct iff the first VLM name is judged yes against some GT item. Macro (mean over scenes) and micro (over items / names) as in the original run, scene-cluster bootstrap 2000 draws seed 0 for plated, scan bootstrap for MF3D. Lenient variant: partial counts as yes. Reported next to the original token scorer and the 4-letter-prefix scorer (`prefix_match`, which is a re-implementation of the post-hoc rule; its numbers are reported as mine, not as the old ones if they differ).
- The headline MF3D vs plated comparison uses the SAME judge on both: top-name accuracy MF3D (290 scans) vs plated single-item scenes (48) and vs all plated scenes' first name; item recall micro on both.

## 2. Calibration (gate)

- 60 unique plated pairs: 20 token-match + all 4 prefix-only + 36 no-match, drawn with `random.Random(0)` from the sorted unique plated pairs (`calib_sample.json`, order shuffled, ids 0-59, stratum recorded but not shown to the labeller). The strata are unequal because only 4 prefix-only pairs exist. Negatives dominate the population (792 of 858 pairs are no-match), so the sample over-represents positives and agreement on easy negatives is cheap; per-stratum agreement is reported next to the pooled number.
- Hand labels: I label all 60 (A, B strings only, with the same yes / partial / no definition as the prompt) before the judge runs; they are committed (`calib_hand.json`) before the judge output exists. Single labeller, the same agent that wrote the prompt: the labels are not independent of the definition.
- Report: 3-way agreement, unweighted Cohen's kappa (3 classes), binary kappa (yes vs not-yes), the confusion matrix, per-stratum agreement.
- Gate: the judge is used for the headline only if the 3-class kappa >= 0.70. If it fails, judge-scored numbers are reported as descriptive and not used for the verdict or for steps 4 and 5; the token scorer stays the primary and the result is "not validated". No switch to the binary kappa after the fact.

## 3. Verdict rule ("does the gap hold")

The gap holds iff the judge-scored plated top-name accuracy on the 48 single-item scenes is lower than the judge-scored MF3D top-name accuracy by at least 0.15 absolute, and the unpaired bootstrap 95 % CI of the difference excludes 0. Otherwise the original finding is read as largely a scorer / vocabulary artifact (difference under 0.15) or inconclusive (CI includes 0). The same comparison on micro item recall (all plated vs MF3D) is reported but not the verdict.

## 4. Failure breakdown (descriptive, applied to every GT item not judged yes by any VLM name)

Per missed item: 
- label type: generator label if the GT name contains a hyphen, a digit or the string "procedural" (e.g. toast-with-strawberry-jam, cucumber-piece), else natural name;
- item source from `results/synth_v5/inventory_existing.json` (scene id -> items by name): procedural (source starts "procedural"), nv3d mesh, gso (source containing "gso"), as in `robustness/STRATA.md`; names that cannot be resolved to one source are reported as mixed;
- judge status of the best VLM name against it: partial (label-vocabulary / coarse near miss) or no;
- real VLM error candidate = no VLM name even partial AND natural-or-generator label; whether such an item was visually recognizable comes only from the audit (section 5) and is therefore a 30-item sample estimate with a Wilson 95 % interval, not a count over all misses.
Tables by source x judge status x label type, plus the share of VLM names (precision side) judged no / partial / yes.

## 5. Visual recognizability audit (single rater, self-graded, descriptive)

- Sample: `python -m eval.user_hints.plated_validate audit` (`random.Random(1)`): 30 token-scorer-missed GT items and 15 token-scorer-recalled items (the control), uniform over items, shuffled, ids a00-a44 (`audit_key.json` holds scene, GT name and hit / missed status and is not opened before viewing).
- Material: the 3 stored crops per scene (the exact images the VLM saw, JPEG q95 from `plated_naming/crops/*.npz` on Bouchet, fetched by scp, composed into one small PNG montage per scene, no more than 3 x 256 px wide). Montages named by scene-random id; hit / missed status and GT labels are not shown. Scene-level montage means the item is not marked; for scenes with several items I rate each sampled GT item against the single blind list.
- Procedure: view all montages first and write, per montage, the list of foods I would name as a human (blind list). Then reveal the GT names and rate each sampled item:
  2 = recognizable: my blind list contains the food at the level the judge definition calls yes;
  1 = ambiguous: my blind list has only a coarser or look-alike label, or the item is visible but small, occluded or generic enough that naming it is a choice among a few;
  0 = not recognizable: the food is not visible, hidden, or no plausible name can be given from the crops.
- Report the rating distribution for missed and hit items. Limits fixed in advance: one rater, the same agent that designed the study, not blind to the earlier written results (I have read the lists of frequent GT labels in `PLATED_NAMING_RESULTS.md`), no inter-rater agreement; it describes what the crops look like to me and is not a human-subject measurement.

## 6. If the gap holds (verdict rule above AND gate passed)

- Updated plated kcal estimate: `results/robustness/compose_plated_naming.py`, a copy of `compose.py` in which each item's density x name x kcal factor F is drawn from the MF3D non-bowl pool restricted to rows whose stored name is judged right with probability p_ok and to rows judged wrong with 1 - p_ok, where p_ok = the judge-scored plated micro item recall. Control run with p_ok = the pool's own judged accuracy, which must land near the published headline (C1 52.3 / 37.3). Arms C0, C1, C3, headline scenario only, same 2000 replicates and seed; independence assumptions of `STRATA.md` section 5 carry over unchanged.
- Hint arm (CPU, optimistic): for each GT item of each of the 174 dev scenes the oracle-name segmentation replay of arm C1 (`cluster_pull_2026-11-29/dev06ff8224/runs/C1`) supplies the item volume. VLM-name arm: the item is priced under the VLM name assigned to it (best judge verdict over the scene's VLM names, yes before partial before no; unmatched items take the unused VLM names in listed order, then "food"). Hint arms: the E1 simulator's `draw_name` (frozen rates, MED = 1.0 and also LOW and HIGH, seeds 0-4, `eval.user_hints.e1`) draws what a user types for the item; F1 (`foodscan/name_fusion.py`: typed name replaces the VLM name for pricing only if it resolves in FNDDS) and F0 (override) both reported. Pricing = `e1.price`-style: `mass_for(name, volume, footprint, height)` then `local_per100g(name)` kcal. Reference = same item volume priced under the oracle (GT) name; error = |kcal / kcal_oracle_name - 1|. Reported per item and per dish (sum over scored items), deltas arm minus VLM-names arm with scene-cluster bootstrap. No weighed kcal exists for plated scenes, so this measures name-induced error only, at oracle-mask volumes. Items the simulator cannot vary (names not in the E1 NAMES table: generic falls to "food", synonym to the same name, wrong to a random NAMES entry) make the simulated user more accurate than in E1: stated limit.
- Not done: any new SAM run, any GPU use beyond the judge job.

## 7. Compute and process

- GPU: one vLLM judge job on `gpu_devel` (H200), `--time=00:15:00`, cap 0.3 GPU-h total (allocated Elapsed). The pair list is 1109 short prompts. Crops are fetched by scp (CPU), no GPU. If the cap would be exceeded the job is stopped and reported.
- Polling: `squeue` by job id at intervals of at least 10 minutes. ssh with BatchMode, stop on Permission denied.
- Order: this file and the harness are committed; the calibration sample is printed and hand-labelled and `calib_hand.json` committed; then the judge is run; then the audit crops are fetched and rated (ratings committed before the failure breakdown that depends on them is read); then analysis.

## What this does NOT address (declared in advance)

Real-photo naming; whether names change masks or volume; any weighed-kcal truth on plated food; whether a judge from a different model family agrees (none is available here); the exact definition of "same food for nutrition" beyond the prompt text.
