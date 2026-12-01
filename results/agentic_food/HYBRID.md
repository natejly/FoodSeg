# Decoupled hybrid: P0 mass x GPT kcal/g. NOT an adoption candidate

Pre-registration `HYBRID_PREREG.md` (commit bc3f3c42, before any number). Code `pipeline/eval/agentic_hybrid.py` (offline; `cd pipeline && python -m eval.agentic_hybrid tune` / `test T MODEL`). Stored answers of the agentic_food study only (variant 2, medium effort): no API call.

## Provenance (read first)
The idea came from seeing the TEST results of the full arm (GPT's FNDDS pick halved kcal/100 g error; end-to-end kcal did not move). The hypothesis is therefore **post-hoc and TEST-motivated**, and TEST (151 objects) is a reused held-out (E1, E1b, naming, matching, semantic, agentic_food). This is an additional look at it, not a clean test. Everything else (arm definitions, guard rule, threshold grid, model pick) was fixed on TUNE only; TEST was scored once per arm.

## TUNE selection (139 objects; score = (median + mean)/2 of end-to-end kcal APE, P0 = 48.59)
| model | HY | HY-guard T=0.5 / 0.6 / 0.7 / 0.8 / 0.9 / 0.95 / never |
|---|---|---|
| gpt-6.1-terra | 41.67 | 41.67 / 40.58 / 41.37 / 45.66 / 46.11 / 46.16 / 46.37 |
| gpt-6.2-sol | **39.76** | **39.76** / 42.31 / 42.10 / 45.87 / 47.20 / 46.78 / 47.33 |

Pick by the registered rule (best HY): **gpt-6.2-sol**. Guard threshold on sol: **T = 0.5 (lowest of the grid)**, which makes HY-guard identical to HY on sol (verified on TEST: same values for all 151 objects): on sol's TUNE answers the guard never helped, so the guard arm is degenerate. Terra's best T (0.6) is reported as secondary.

## TEST (151 objects, reused; differences are arm minus P0 with a paired category-bootstrap 95 % CI, points)
Primary: gpt-6.2-sol (TUNE pick). Mass APE is bit-identical to P0 in every arm (asserted in code): 19.6 / 30.5 / 64.5 (median / mean / p90).

| arm | n kcal/g changed | kcal/100 g APE med / mean / p90 | e2e kcal APE med / mean / p90 | d kcal median | d kcal mean | d kcal p90 | d kcal/100 g median |
|---|---|---|---|---|---|---|---|
| P0 | 0 | 10.5 / 26.2 / 66.6 | 27.1 / 44.6 / 86.0 | - | - | - | - |
| HY (sol) | 88 | 5.2 / 17.3 / 54.3 | 26.5 / 37.2 / 69.5 | -0.7 [-8.4, +5.4] | -7.3 [-18.2, +2.0] | -16.5 [-39.9, -2.0] | -5.3 [-12.0, -0.0] |
| HY-guard (sol, T=0.5; = HY) | 88 | 5.2 / 17.3 / 54.3 | 26.5 / 37.2 / 69.5 | same | same | same | same |
| ORACLE kcal/g (ceiling) | 100 | 0 / 0 / 0 | 19.6 / 33.9 / 67.3 | -7.6 [-15.7, -0.8] | -10.6 [-18.5, -3.8] | -18.7 [-41.9, +4.7] | -10.5 [-15.9, -4.7] |

Secondary (gpt-6.1-terra, not the TUNE pick; HY-guard at terra's TUNE-best T = 0.6):

| arm | n changed | kcal/100 g APE | e2e kcal APE | d kcal median | d kcal mean | d kcal p90 |
|---|---|---|---|---|---|---|
| HY (terra) | 84 | 5.1 / 19.2 / 51.8 | 22.8 / 40.9 / 76.0 | -4.3 [-8.1, +4.3] | -3.6 [-15.9, +7.1] | -10.0 [-28.9, +7.8] |
| HY-guard (terra, T=0.6) | 77 | 5.1 / 18.7 / 46.1 | 22.4 / 39.2 / 80.2 | -4.8 [-8.6, +2.6] | -5.4 [-16.4, +4.1] | -5.8 [-27.3, +7.7] | 

## Verdict
**No arm is an adoption candidate.** The rule needs TEST end-to-end kcal median or mean to improve with a CI excluding 0; for HY (sol, the TUNE pick) the median is -0.7 [-8.4, +5.4] and the mean -7.3 [-18.2, +2.0]; HY-guard equals HY; the terra variants are also inside 0. Mass is unchanged by construction (verified). What does hold: kcal/100 g improves (median -5.3 [-12.0, -0.0], the CI touches 0), and the e2e kcal p90 falls (-16.5 [-39.9, -2.0]; tail only, p90 is not in the adoption rule). Point estimates are all favourable (mean 44.6 -> 37.2), so the direction supports the hypothesis, but the study is underpowered to confirm it.

## How much of the kcal error is density vs mass (oracle ceiling)
With the true entry's kcal/g and the pipeline mass, TEST e2e kcal APE is 27.1 / 44.6 / 86.0 -> 19.6 / 33.9 / 67.3, and the median (19.6) equals the mass median exactly: once the calorie density is right, the median kcal error is the mass error. So at most about 7.6 points of the 27.1 median (28 %) and 10.6 of the 44.6 mean (24 %) can come from fixing kcal/g; the rest is mass (volume and density). HY on sol captures about 0.7/7.6 (9 %) of the median ceiling and 7.3/10.6 (69 %) of the mean ceiling; terra HY about 57 % and 34 %. The median is dominated by mass error that this route cannot touch; the mean gain comes from a few large retrieval errors that GPT fixes.

## What this does NOT show
- Not a clean test: TEST is reused and the hypothesis was motivated by TEST results of the full arm. The result should be treated as exploratory; a fresh split is required.
- Not that the hybrid is useless: the CIs are wide (151 objects, about 100 categories) and mostly include a real gain; not that it helps either.
- The guard (agree / more specific, or confidence >= T) could not be validated: on sol's TUNE answers no threshold beat "always use GPT"; GPT's confidence is not informative enough on this set, consistent with the clarification finding that wrong names are often reported at confidence 0.9+.
- Ground truth for kcal is the dataset's own FNDDS code, so kcal/100 g error is retrieval agreement with that code, not measured calories; the oracle arm is perfect by construction on that scale, and objects with no code (4 TEST, 7 TUNE) fall back to P0.
- MF3D single items at stored volumes only; no plated food or real photos; the GPT model may have seen MetaFood3D (contamination, not controlled).
- Cost not re-measured: the stored answers needed both GPT calls per item (about $0.022 batch at assumed prices); a naming-only call would be cheaper but was not tested.

## Integration sketch (only if later adopted; nothing was changed; needs the user's consent on sending photos to OpenAI)
Opt-in step in `foodscan.main._price`: after `estimate_mass` (mass path untouched), if `SETTINGS["gpt_kcal"]` is on and a GPT answer for the item exists (name + FNDDS id from the same two-step chart pick as `agentic_food`, run by the Bouchet or server job), replace `per100["kcal"]` (and the macros from the same FNDDS entry) with the picked entry's values and set `nutrition_source = "gpt_fndds"`; on "none", an invalid id, no answer or no consent, fall through to the current `local_per100g(name)` (L1). Default off; the photo upload is the consent point. Not implemented.
