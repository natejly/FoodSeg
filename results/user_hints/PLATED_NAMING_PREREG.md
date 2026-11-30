# Pre-registration: plated-scene VLM naming (naming only, no SAM), 174 dev scenes

2026-11-30, branch nov-checkpoint. Written and committed before any plated VLM output exists (the CPU crop stage may already have run; it produces no names). Implements stage B of `NAMING_RUN_DESIGN.md` (sections 2.2, 3 E-d first half, 5) and experiment 3 of `results/robustness/AUDIT.md`. v5 and v6 are not used. No SAM is run, no mass or kcal is computed.

## Set and run recipe

- Scenes: `results/sam3_lora/splits/dev.txt`, 174 scenes (gtrain 98, gval 7, v3train 39, v3val 30), sha256 `ffe76dd48546e0f8314bd546022ef5d8ace392ba49a6b3e091b19068dc34e5e6`. All scenes are scored; failures are counted, not dropped.
- Crops (CPU, `eval/user_hints/plated_naming.py crops`): the `run_meal --vlm-names` path before the naming call: `Scan(poses="arkit")`, `view_policy` stride and confidence gate, `fuse(voxel=0.0015)`, `fit_support_plane_info(up_hint=ARKIT_UP)`, `points_above_plane(min_height=0.01)`, `pick_frames(scan, 3)`, `food_crops`. No pose refinement (it needs no precision here; recorded deviation from the production default).
- Naming (GPU, `plated_naming.py signals`, signals flag ON): `naming_signals.collect` unchanged from the MF3D run (deployed tree `pipeline_namesig_3105f866`, commit 3105f866; the only change is one added file, `eval/user_hints/plated_naming.py`, plus two sbatch files). Qwen/Qwen3-VL-8B-Instruct, vLLM `--max-model-len 16384 --gpu-memory-utilization 0.88 --max-num-seqs 64`, 48 client threads, H200, `gpu_devel`. The H0 path is `name_scan` joint + 3 per-view answers + `vote_items` (the production names). Sections logprobs, samples, forced and verify are logged on the FIRST item only (their code is first-item based); they are not used by the metrics below except through the frozen detector features (samp_frac, samp_ent, samp_ndist, view_frac, view_ndist).
- Compute cap: 0.8 GPU-h (allocated `sacct` Elapsed of GPU jobs). The CPU crop stage uses no GPU. Overrun: stop and report.

## Matching rule (existing scorer, no new matcher)

Per scene, GT items = the unique names with id < 252 in `gt/masks/instances.json` (the same oracle names the dev SAM dumps use). A VLM name `n` and a GT name `g` match iff `eval.mf3d_e2e_report.toks(n) & toks(g)` is non-empty, which is exactly `eval.user_hints.e1.name_ok` (synonym-aware token scorer: stop words, stemming, `SYN`, `PHRASES`, `HEADS`). Predicted names = `h0.items` (the voted list). Derived, not fitted:
- GT item recalled iff some VLM name matches it. VLM name correct iff it matches at least one GT item; otherwise hallucinated.
- A VLM name matching two or more GT items is a merged name (reported as a failure case; counted correct for precision). A GT item matched by no name is missed.
- Generic names (`naming.GENERIC`, "food") match nothing unless their token set intersects a GT name (they do not) and count as hallucinated.

## Metrics (all on the 174 scenes; scene-clustered bootstrap, 2000 resamples)

1. Per-scene item recall = recalled GT items / GT items; precision = correct VLM names / VLM names; macro mean over scenes with CI, and micro totals over the 552-ish items. Scenes with zero names count precision 0.
2. Per-item name accuracy = micro item recall (fraction of all GT items recalled), also by scene item count.
3. Count error = (number of VLM names) - (number of GT items): signed mean, mean absolute, histogram, share exactly right.
4. Replayable fraction: share of VLM name strings that exactly equal a prompt already in the scene's SAM dump (`eval.samlift_dump.prompts_for`: "food", the scene's oracle names via `segment.prompt_names(simplify_names=False)`, container prompts plate/bowl/cup, clutter prompts fork/knife/spoon/napkin/phone, plus sauce, "food item", plate, bowl). Primary: after the same cleaning `segment.simplify(name, table=False)` applies (underscores to spaces, lower case, whitespace). Sensitivity: also with hyphens treated as spaces on both sides. Also reported: share of scenes whose entire VLM name list is replayable (the scenes a CPU-only "VLM names as SAM prompts" arm could serve without a re-dump), and the share of names that are replayable only because they equal an oracle name (leakage-flavoured) versus a generic/container/clutter/extra prompt. The generic key "single food item" is the dump's mapping for "food", so a VLM name "food" counts as replayable.
5. Comparison number: MF3D single-item top-name accuracy from `NAMING_RESULTS.md` (this run's own MF3D names; same VLM, same prompt), reported next to plated first-name accuracy (top VLM name correct) and item recall. Not a controlled comparison (different domains, crops, item counts).

## Wrong-name detector, out-of-domain test

`naming/frozen_model.json` (set S_34, C 0.01, dev OOF AUROC 0.791 on MF3D) applied unchanged to every VLM name on plated scenes; nothing is fitted or tuned on plated. Unit = each VLM name of `h0.items` (not only the first). Features per name n: B0 (votes = n's vote share, FNDDS margin/10 of n, density-fallback flag of n via `e1b.add_signals` pricing with a fixed dummy volume, is-generic), s3 (samp_frac = fraction of the 32 samples listing n; samp_ent and samp_ndist = scene-level first-item-name entropy and distinct count, unchanged definitions), s4 (view_frac of n over the 4 greedy answers; view_ndist scene-level). Label wrong = name matches no GT item (above). Generic names get P(wrong) 1.0 as in E1b and stay in. Reported: AUROC with scene-cluster bootstrap CI, AUPRC at base rate, the vote-share-alone AUROC as comparator, and AUROC on first names only (the case the features were built for). Reference numbers (MF3D, frozen thresholds in `NAMING_PREREG.md`): dev OOF 0.791; held-out score in `NAMING_RESULTS.md`. No success threshold is declared for plated (it is an out-of-domain description); an AUROC with CI including 0.5 is read as "no transfer", and a value below the MF3D dev OOF with a CI excluding it as "degrades out of domain". If fewer than 20 names are wrong the AUROC is reported but flagged as not informative.

## Failure and exclusion rules

A scene whose crop stage or naming fails is kept with zero names (counted in recall, precision 0, count error = -n_GT) and the failure count is reported; if more than 5% of scenes fail the run is flagged. Empty answers are zero names, not "food". No label or scorer edits after seeing outputs. Failure-case examples (merged, missed, hallucinated) are picked by a fixed rule: first 6 by sorted scene id per category, not by eye.

## Scope statements (carried into the results)

Names only: nothing here says whether VLM names change SAM masks, volume or mass; plated GT is synthetic renders; the item-level signals (logprob, forced, verify) cover only the first item; dev is "dev, optimistic" for any seg decision (DEV.md) but the VLM never trained on it; MF3D comparison is uncontrolled; real-photo behaviour is untested (2 real scans exist).
