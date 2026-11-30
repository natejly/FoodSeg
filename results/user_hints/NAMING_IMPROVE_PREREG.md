# Pre-registration: improving VLM naming on plated scenes (TUNE/TEST)

2026-11-30, branch nov-checkpoint. Written and committed before any variant has been run. Context: `PLATED_NAMING_RESULTS.md`, `PLATED_NAMING_VALIDATE.md` (judge kappa 0.907; failures are generic-vs-specific dish labels such as "toasted bread" for toast with jam, and real errors on soft or procedural dishes such as green curry, dal, sour cream, congee). v5 and v6 not used, no external API. Qwen3-VL-8B-Instruct on Bouchet `gpu_devel`, hard cap 1.0 GPU-h (allocated Elapsed).

## Review of the earlier partial work

The split in `pipeline/eval/user_hints/naming_improve.py` was reviewed and kept. It reproduces byte-identically: 174 dev scenes (`results/sam3_lora/splits/dev.txt`, sha256 `ffe76dd4...e34e5e6`). Within each stratum (NV-3D-containing scene 106, procedural-only 68) scenes are sorted by sha256 of the scene key and alternated, so TUNE gets ranks 0,2,4,... and TEST 1,3,5,.... Result: TUNE 87 (53 NV-3D), TEST 87 (53 NV-3D). The file code was extended (run, mf3d, judge); the split code is unchanged.

Split files (sha256): `naming_improve/tune_keys.txt` 6481fca99b21dea3c14a651db2197e0212d769da67147e61abc89e3c93cf3489; `test_keys.txt` b6976f55776abd2f3e210f099f476590bce979a9b85dd395966f241f45afc5ea; MF3D dev half (139 keys = `naming/keys_all290.txt` minus `e1_heldout_keys.txt`) `mf3d_dev_keys.txt` 5ac32ff36557f5583cd073e7455afc446e2f29dd3b80c1b10be632ed9b716b6b.

## Current naming (baseline) and why per-item crops need a different route

Production: 3 food-footprint crops, `name_scan(crops, vote=True)` = one joint answer + one answer per view with the "specific" prompt and JSON schema, majority vote at 0.5 (`run_meal.py:245`). It is whole-scene. True per-item crops need masks, which come after naming (SAM is prompted by the names), so the per-item variant here uses VLM-proposed boxes (see gcrop). The baseline is re-run inside the same job as every variant (same crops, same server) and compared with that re-run, not with stored outputs. Stored-output reproduction is reported as a check (MF3D notes say stored names were not exactly reproducible).

## Variants (all cheap, same 3 crops; code `pipeline/foodscan/naming_variants.py`)

1. `dish`: same joint + per-view + vote structure, prompt asks for the specific dish including toppings, sauces and preparation. Prompt examples are deliberately NOT dataset labels (pancakes with maple syrup, pasta with tomato sauce, tomato soup). Disclosure: the prompt was written after reading the failure analysis computed on all 174 dev scenes (TEST included), so it is informed by failure categories, not by label strings.
2. `sv`: baseline answers plus 8 sampled joint answers (T 0.7), majority over 12. Deviation from "more views": only 3 crops exist on scratch (no re-crop), so this adds answers, not views.
3. `desc`: enumerate-then-name in one constrained call: each item gets a `look` field (colour, texture, toppings, sauce, cooking) before its `name`; joint + per-view + vote.
4. `top3`: each item also returns its 2 next-most-likely names; top-1 stays the item name; alternatives are logged for the clarification layer and judged (top-3 recall is secondary, not used for selection).
5. `gcrop`: per-item crop naming: the VLM boxes the items on the overhead crop (0-1000 box coordinates, at most 6, boxes under 4 percent of a side dropped), each box is cropped and named alone, names deduplicated. No boxes at all falls back to the baseline answer (fallback count logged).

No judge-prompt tuning. The judge prompt is `plated_validate.PROMPT`, byte-unchanged.

## Metrics (scene-clustered; micro over items unless stated)

Primary: judge-scored item recall, "yes" only = fraction of unique GT names per scene (id < 252 in `instances.json`) for which some VLM name is judged yes against it, summed over scenes (micro). Secondary: recall with yes-or-partial; precision (fraction of VLM names judged yes, or yes-or-partial, against some GT name; scenes with zero names add no names); top-name accuracy (first name judged yes against some GT; token version too); count error (names minus GT items: mean signed, mean absolute, share exact); token-scorer (`toks` overlap) and 4-letter-prefix recall and precision; macro recall; top-3 recall for `top3`. Scenes with no output count as zero names; the number is reported.

## Selection on TUNE (87 scenes)

Run base + 5 variants on TUNE. Among variants whose micro judge-yes precision is no lower than base minus 0.03, pick the one with the highest primary. If none beats base on the primary, nothing goes to TEST and nothing is adopted. Single pick, ties to the cheaper variant (order dish, desc, top3, sv, gcrop). Paired TUNE CIs are printed for information only.

## Adoption on TEST (87 scenes, scored once)

Run pick + base once on TEST. Adopt only if BOTH: (a) the paired scene-bootstrap (2000 resamples, seed 0, same resampled scenes in both arms) difference in micro judge-yes recall, pick minus base, has a 95 percent CI whose lower bound is above 0; (b) the micro judge-yes precision difference (point estimate) is not below -0.03. TEST is not looked at before the pick, and there is no second TEST look.

## If adopted

Make the variant the default naming in `foodscan.main` SETTINGS behind a switch (`naming_variant`, "base" restores today's path), update tests, run the laptop suite, and check MF3D single-item naming on the MF3D dev half (139 scans, same boxes/crops as the MF3D signals run, token scorer = the one behind the 0.679 number, top name): regression greater than 0.05 (pick minus base below -0.05) blocks adoption. The MF3D stage is run in the TEST job for base and pick so no extra cluster trip is needed; it informs only the adoption decision and is not used for selection.

## Risks stated up front

- Judge self-preference: the judge is Qwen3-VL-8B, the same model that names the food, so it may be lenient toward its own phrasing; a variant that shifts wording toward what the judge likes could win without being more correct. Token and prefix scorers are reported next to the primary as a cross-check, and a primary win not mirrored there is flagged.
- Judge kappa 0.907 was measured against one labeller on 60 pairs, 60 percent easy negatives.
- Plated scenes are synthetic renders with generator labels; GT vocabulary caps what any VLM can score. Names only: nothing here measures masks, volume or kcal.
- Five variants are tried on TUNE; the TEST step has a single comparison, so selection does not inflate the TEST CI.
- Temperature-0 vLLM is not bit-reproducible; hence the same-job baseline.

## Compute and process

Job 1: TUNE, base + 5 variants + judge. Job 2: TEST pick + base, MF3D dev half for base + pick, judge. Cap 1.0 GPU-h in total. Squeue polls by job ID at 10 minutes or more. Failure rule: a scene whose naming errors is kept with zero names and counted.
