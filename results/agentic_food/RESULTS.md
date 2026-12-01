# Agentic food step (GPT, zero-shot, chart-grounded): NOT ADOPTED

Pre-registration `PREREG.md` (+ Amendment 1, + `PICK.md` with Amendment 2, both committed before the calls they govern). Code `pipeline/eval/agentic_food.py`; raw model outputs, candidates and token usage `runs/`; pilot `pilot.json`. Provider: OpenAI (the user's key), models restricted to gpt-6.x (no astra, no healthcare): **gpt-6.2-sol** and **gpt-6.1-terra** were run; gpt-6.1-sol was dropped at the user's request. MF3D crops (3 views, 512 px), scan numbers and chart rows only were sent; no ground truth in any prompt. Batch API worked (half price) on both models.

## Answer
The model is a much better **namer and retriever** than the 8B VLM but its end-to-end mass and kcal are **worse** than the current pipeline. TEST (151 objects, reused held-out), pick = variant 2, gpt-6.1-terra, effort medium, kind overrides ignored (Amendment 2): name accuracy 66.2 -> 76.2 (+9.9 [+3.3, +17.8]), FNDDS top-1 29.9 -> 35.1 (+6.1 [+0.7, +12.8]), kcal/100 g APE median 10.5 -> 5.1 (-5.4 [-11.8, -0.8]); but mass APE median 19.6 -> 21.7 (+2.2 [-2.3, +11.5]) and kcal APE median 27.1 -> 31.7 (+4.6 [-5.6, +14.2]). The adoption rule (mass or kcal median improves, CI excluding 0) is **not met**.

## Design (what was run)
- **P0**: stored VLM top-1 name, L1, the pipeline's kind rules at the stored carved volume.
- **C1 variant 2 (the pick)**: two calls per item. Step 1: crops + geometry, the model names the food. Retrieval at L1 for the model's name plus the VLM's top-1 and sampled alternatives (top-3 FNDDS, top-3 density rows per name; caps 12 / 9). Step 2: the model picks FNDDS id and density row (bulk g/mL only) or gives an adjusted bulk (ratio clipped x0.5-2) with a reason, may composite-split, may ask up to 2 questions; kind comes from the pipeline's `infer_kind` unless the model gives `kind_override` + reason. Mass = our `estimate_mass(row, kind, volume)` times the adjustment ratio, so the kind logic stays in our code.
- **C1 variant 1 (comparison)**: one call, chart candidates for the VLM names only, the model picks the kind.
- Diagnostics (offline, same answers): "GPT name + chart pick with the pipeline's kind" (overrides ignored), N1 "GPT name only through the unchanged pipeline".

## TUNE (139 objects; APE as median / mean / p90 %; paired category bootstrap vs P0 on medians)

| config | n / C1 used | name acc % (P0) | FNDDS top-1 % (P0) | kcal/100 g APE med/mean/p90 | density APE @V med/mean/p90 | mass APE @stored V med/mean/p90 | kcal APE med/mean/p90 | diff vs P0 median mass / kcal [95% CI] | kind overrides |
|---|---|---|---|---|---|---|---|---|---|
| P0 (VLM names, L1) | 139 / - | 71.9 | 22.7 | 15.7 / 50.1 / 117.4 | 20.1 / 28.7 / 64.4 | 20.7 / 35.8 / 76.0 | 32.2 / 65.0 / 94.3 | - | - |
| v2:gpt-6.2-sol | 139 / 130 | 83.5 (71.9) | 26.6 (22.7) | 11.4 / 30.4 / 67.4 | 21.2 / 47.9 / 120.2 | 22.0 / 57.9 / 170.0 | 32.1 / 77.4 / 236.8 | +1.3 [-10.5, +13.4] / -0.1 [-11.0, +18.9] | 53 |
| v2:gpt-6.2-sol (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 130 | 83.5 (71.9) | 26.6 (22.7) | 11.4 / 30.4 / 67.4 | 19.3 / 27.0 / 56.4 | 19.4 / 33.0 / 60.3 | 25.9 / 50.4 / 84.6 | -1.3 [-11.5, +3.6] / -6.4 [-14.7, +0.4] | 0 |
| v2:gpt-6.1-terra | 139 / 134 | 84.2 (71.9) | 28.1 (22.7) | 11.2 / 34.1 / 64.2 | 21.2 / 40.0 / 86.6 | 23.8 / 47.5 / 99.1 | 29.5 / 66.6 / 197.5 | +3.1 [-7.2, +11.4] / -2.7 [-11.8, +6.4] | 39 |
| v2:gpt-6.1-terra (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 134 | 84.2 (71.9) | 28.1 (22.7) | 11.2 / 34.1 / 64.2 | 19.5 / 25.1 / 50.7 | 19.4 / 31.9 / 56.8 | 23.4 / 49.6 / 84.9 | -1.3 [-10.2, +4.5] / -8.8 [-16.1, -1.0] | 0 |
| v1:gpt-6.2-sol | 139 / 121 | 78.4 (71.9) | 23.7 (22.7) | 12.3 / 56.0 / 86.6 | 27.1 / 49.1 / 115.0 | 27.1 / 56.0 / 131.4 | 44.4 / 89.2 / 241.0 | +6.5 [-5.7, +14.3] / +12.2 [-1.2, +22.1] | 0 |
| v1:gpt-6.2-sol (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 121 | 78.4 (71.9) | 23.7 (22.7) | 12.3 / 56.0 / 86.6 | 27.1 / 49.1 / 115.0 | 27.1 / 56.0 / 131.4 | 44.4 / 89.2 / 241.0 | +6.5 [-5.7, +14.3] / +12.2 [-1.2, +22.1] | 0 |
| v1:gpt-6.1-terra | 139 / 127 | 79.9 (71.9) | 23.7 (22.7) | 11.9 / 53.6 / 78.1 | 23.9 / 47.3 / 110.5 | 22.9 / 52.7 / 124.4 | 33.3 / 83.2 / 236.9 | +2.2 [-7.8, +10.9] / +1.1 [-7.4, +14.5] | 0 |
| v1:gpt-6.1-terra (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 139 / 127 | 79.9 (71.9) | 23.7 (22.7) | 11.9 / 53.6 / 78.1 | 23.9 / 47.3 / 110.5 | 22.9 / 52.7 / 124.4 | 33.3 / 83.2 / 236.9 | +2.2 [-7.8, +10.9] / +1.1 [-7.4, +14.5] | 0 |

Pick by the registered rule (lowest (median+mean)/2 kcal APE as answered): v1 sol 66.8, v1 terra 58.2, v2 sol 54.7, v2 terra 48.0 (P0 48.6) -> v2 terra. Amendment 2 then extended the search over the override policy (ignored: v2 terra 36.5, v2 sol 38.2). That policy choice was made after seeing TUNE override outcomes: disclosed, TUNE-selected, not pre-registered before TUNE.

## TEST, scored once (151 objects, 148 with a usable chart pick; the other 3 fall back to P0)

| config | n / C1 used | name acc % (P0) | FNDDS top-1 % (P0) | kcal/100 g APE med/mean/p90 | density APE @V med/mean/p90 | mass APE @stored V med/mean/p90 | kcal APE med/mean/p90 | diff vs P0 median mass / kcal [95% CI] | kind overrides |
|---|---|---|---|---|---|---|---|---|---|
| P0 (VLM names, L1) | 151 / - | 66.2 | 29.9 | 10.5 / 26.2 / 66.6 | 14.7 / 23.9 / 54.8 | 19.6 / 30.5 / 64.5 | 27.1 / 44.6 / 86.0 | - | - |
| v2:gpt-6.1-terra | 151 / 148 | 76.2 (66.2) | 35.1 (29.9) | 5.1 / 19.2 / 51.8 | 24.8 / 34.8 / 73.3 | 25.3 / 42.0 / 89.4 | 35.9 / 54.3 / 93.9 | +5.7 [+1.0, +21.3] / +8.8 [-0.8, +21.8] | 43 |
| v2:gpt-6.1-terra (diagnostic: GPT name + chart pick, pipeline kind, overrides ignored) | 151 / 148 | 76.2 (66.2) | 35.1 (29.9) | 5.1 / 19.2 / 51.8 | 19.9 / 28.9 / 68.0 | 21.7 / 35.1 / 79.9 | 31.7 / 46.8 / 84.8 | +2.2 [-2.3, +11.5] / +4.6 [-5.6, +14.2] | 0 |
| v2:gpt-6.1-terra (diagnostic N1: GPT name only through unchanged pipeline) | 151 / 151 | 76.2 (66.2) | 35.1 (29.9) | 5.1 / 19.2 / 51.8 | 18.2 / 26.9 / 59.3 | 21.5 / 33.8 / 79.9 | 29.0 / 47.1 / 89.9 | +1.9 [-1.9, +8.8] / +1.9 [-3.1, +10.7] | 0 |

"As answered" (first C1 row, kind overrides honored) is the registered-rule arm: mass APE +5.7 [+1.0, +21.3] and kcal +8.8 [-0.8, +21.8] median difference, mean mass +11.5 [+4.2, +19.8], p90 mass +24.9 [+1.1, +42.9]: significantly worse on mass. The pick row (second C1 row, overrides ignored) is not significantly different from P0 on either endpoint. Neither passes adoption. Diagnostic N1 (the model's name alone through the unchanged pipeline) is also not better than P0 (mass +1.9 [-1.9, +8.8], kcal +1.9 [-3.1, +10.7]), so the better names do not by themselves lower end-to-end error.

## Cost (assumed prices $10 in / $40 out per MTok, halved for batch; the real gpt-6.x prices are unknown to me, so these are estimates from logged tokens)
- Per item, variant 2 (two calls): about $0.022 batch (TEST 458k in + 50k out tokens for 151 items = $3.29); variant 1 about $0.013.
- Whole study: pilot $0.31, TUNE v2 $5.84, TUNE v1 $3.73, TEST $3.29, total about $13.2 of the $40 cap. Latency: each batch finished within minutes to under an hour.

## Where it helps and hurts (TEST, pipeline kind, per object)
- Good, name: 72 of 151 names differ from the VLM's; 18 changed to a correct name where the VLM was wrong, 3 changed from right to wrong. Fixes e.g. VLM "burrito" -> "flour tortilla" (mass APE 157 -> 61), "pancake" -> "grilled eggplant" (mass 50 -> 2, but kcal 35 -> 88: the chart row is a chicken proxy).
- Good, adjustment: peanuts in shells, adj bulk 0.3 ("shells create larger air gaps than shelled peanuts"), mass APE 128 -> 14; edamame pods 0.45 ("pods pack less tightly than shelled peas") 129 -> 52.
- Bad, adjustment: cucumber, adj bulk 0.95 "whole, so no air gaps between slices", mass APE 3-7 -> 86-94 (the chart row was already right for whole cucumber; the pipeline's own single/solid rule handles that and the adjustment doubled it). Asparagus (candidate chart, kcal APE 138 -> 670).
- Calibration of the adjustments: of 37 adjusted densities on TEST, 17 moved mass closer to the measured weight (by more than 1 point), 19 further, 1 within 1 point: no better than a coin flip, i.e. the model's visual-physical reasons are plausible but not reliable, the same finding as Qwen V2 ("the model copies the candidate or its adjustment is noise"), now with an adjuster that actually adjusts (37 of 148).
- Kind overrides (43 of 148 on TEST; 39 of 134 on TUNE terra, 53 of 130 sol): mostly "whole bagel / pepper / burger, not pieces" -> single. The reasons are visually right but the pipeline's whole-item rule (material density x envelope ratio) is wrong for porous bakery and assembled foods: bagel mass APE 236-267 % with the override vs 26-38 % without. This is a limit of the pipeline's kind rules that the model's honest answers exposed; it is not a model failure.

## Clarification questions it generated (TEST: 11 of 151 items asked, 12 questions)
Mostly binary disambiguation of its own name: "Is this roasted squash or fried chicken?" (name wrong), "Is this falafel or a truffle?" (right), "Is this custard or a boiled egg?" (wrong), "Is this cornbread or cake?" (right), "Is this cooked polenta or another food?" (wrong), "Is this candied fruit or a watermelon-flavored candy? What fruit is it made from?". 5 of the 11 asked-about names were wrong (45 %) vs 24 % wrong overall (36 / 151): the questions are enriched for errors (small n), but 31 wrong names asked nothing (confidence 0.9+ on most), so the question trigger finds under a sixth of the wrong names. Not simulated-user tested; no gain from asking is measured here.

## What this does NOT show
- Not that GPT cannot help mass: the endpoint is dominated by volume and table-density error (density spread floor about 14 %, MASS_BUDGET); a better name moves kcal/100 g (median 10.5 -> 5.1, CI excludes 0) but the stored-volume mass and kcal are not significantly better.
- Not clean: TEST is the reused held-out (E1, E1b, naming, matching, semantic studies). The override-policy choice was made after TUNE; the registered-rule arm is reported alongside. 6 pilot items are in TUNE. Effort was fixed at medium; no second effort and no second model was run on TEST.
- Contamination: gpt-6.x may know MetaFood3D or its categories (renders and public class names); not controlled. Prompts never carry the category or FNDDS code, but the crops are MF3D renders, and naming accuracy (+10 points) is the endpoint most exposed to memorisation.
- MF3D single items only, stored volumes; kcal GT is the dataset's own FNDDS code (retrieval, not measured calories); no plated food, no real photos, no user in the loop.
- Costs are estimates at assumed prices; real billing may differ.

## Integration plan (only if later adopted; nothing was changed in the pipeline)
Not adopted, so no change. The pieces that look usable on their own: (1) the model as namer or second-opinion namer in `naming` (+10 points name accuracy, +6 FNDDS top-1, kcal/100 g median halved), tested end to end with its names only (N1: no gain), so only worth it with a fix on the density / kind side; (2) hold the kind rules and the density chart fixed, take only name + FNDDS pick from the model (kcal/100 g), which is the part with a significant gain. That would be a new pre-registered arm on a fresh split, not a re-run on this TEST.
