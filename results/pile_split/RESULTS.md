# GPT zero-shot split of a touching group's volume (gpt-6.2-sol): NOT ADOPTED (2026-11-30)

Protocol `PREREG.md` (commit 42b91681, before any paid call). Frozen G2 `FROZEN.json` (commit d36633cf, before any TEST row). Tables `tune_tables.md`, `test_tables.md`; GPT answers `answers_*.json`, prompts' item lists `jobs.json`, spend `spend_log.jsonl`. Code `pipeline/eval/pile_split.py`, `pile_split_score.py`. Synthetic dev scenes only (174; v5/v6/v7 and server data untouched). TUNE = 97 scenes / 74 groups, TEST = 77 scenes / 65 groups (`plated_volume/stack/split.json` restricted to dev; GT-arm strict items TUNE 264, TEST 288). Group totals are unchanged in every arm.

## Verdict
**Not adopted.** Raw GPT shares (G1) are significantly WORSE per item on TEST with GT masks (+6.1 [+1.9, +11.6]) and not better with SAM masks (+3.2 [-3.8, +9.4]). The TUNE-frozen blend G2 (w = 0.4 of GPT, 0.6 of the current split) is flat with GT masks (-0.2 [-3.2, +2.7]) and improves with C1 SAM masks (-4.9 [-9.5, -1.2]); the pre-registered rule needs the CI to exclude 0 in both mask arms, so it fails. The SAM-arm gain of G2 is a secondary finding on one TEST look and is not confirmed by the primary arm. Final confirmation of anything here would need a fresh sealed set (v7 is spent).

## TEST, per-item strict median APE (GT masks, primary) [scene-clustered 95 % CI]; change vs G0 paired

| arm | GT masks | change vs G0 | C1 SAM masks | change vs G0 |
|---|---|---|---|---|
| G0 current split | 24.6 [20.8, 28.2] | | 32.0 [27.4, 37.4] | |
| G1 GPT shares | 30.6 [27.9, 35.8] | +6.1 [+1.9, +11.6] | 35.2 [29.8, 41.7] | +3.2 [-3.8, +9.4] |
| G2 blend w = 0.4 | 24.4 [21.3, 27.6] | -0.2 [-3.2, +2.7] | 27.1 [23.6, 31.1] | -4.9 [-9.5, -1.2] |
| GT shares (oracle ceiling) | 19.7 [15.3, 23.5] | -4.8 [-9.4, -0.7] | 19.4 [16.1, 26.9] | -12.7 [-18.9, -6.8] |

G2 selection (TUNE, GT masks, grid of 11 weights x {constant, confidence-scaled}): constant w = 0.4 gave 24.3 vs G0 26.2; confidence-scaled best 24.5 (w = 0.7); GPT alone (w = 1) 28.2. TUNE: G1 +1.9 [-5.5, +8.6], G2 -1.9 [-6.1, +2.0] (GT); SAM G1 -4.1 [-11.2, +4.7], G2 -3.4 [-7.4, +1.5]. Full TUNE tables in `tune_tables.md`.

## Share error inside groups (mean absolute share difference to GT, pp, group members)

| arm | TUNE GT | TEST GT | TEST SAM |
|---|---|---|---|
| G0 | 10.43 | 7.84 | 7.44 |
| G1 | 4.83 | 5.66 | 5.97 |
| G2 | 7.21 | 6.02 | 5.69 |
| GT shares | 0 | 0 | 0 |

GPT shares are closer to the GT shares than the geometric split on average (TUNE 10.4 -> 4.8 pp, TEST 7.8 -> 5.7 pp) yet per-item median APE does not follow: the median is carried by the large-error items and by the group total (unchanged), a few badly mis-split items cost more than many slightly better ones, and on TEST the mean-share gain is much smaller than on TUNE. Share error is a mean; APE is a per-item median, so they need not agree.

## Strata, TEST GT masks (median APE, n items; G1 / G2 changes vs G0 in the full table)

| arm | bowl | plate | stacked | touching | isolated | small |
|---|---|---|---|---|---|---|
| G0 | 27.3 (110) | 21.6 (178) | 25.8 (164) | 36.8 (108) | 21.2 (88) | 30.0 (125) |
| G1 | 36.6 | 28.6 | 38.8 | 42.4 | 28.1 | 37.5 |
| G2 | 31.1 | 18.9 | 27.0 | 34.6 | 20.7 | 31.2 |
| GT shares | 29.4 | 17.3 | 19.9 | 20.2 | 19.8 | 20.6 |

G1 is worse in every stratum.

## By group size and identical vs mixed (TEST GT masks, items in groups with >= 2 scored members; change vs G0 paired)

| arm | size 2 (24) | size 3 (57) | size >= 4 (190) | mixed names (269) | size >= 3 mixed (247) |
|---|---|---|---|---|---|
| G0 | 22.4 | 20.0 | 27.2 | 25.7 | 25.7 |
| G1 | 22.5 (+0.2 [-50.0, +15.1]) | 32.4 (+12.4 [-0.0, +23.6]) | 34.8 (+7.6 [+1.5, +15.9]) | 32.6 (+6.8 [+2.0, +13.4]) | 34.8 (+9.0 [+3.2, +16.3]) |
| G2 | 21.3 (-1.1 [-28.0, +3.9]) | 23.6 (+3.6 [-5.0, +10.6]) | 25.2 (-2.0 [-5.1, +2.5]) | 25.0 (-0.8 [-3.5, +3.1]) | 25.0 (-0.8 [-3.6, +3.4]) |
| GT shares | 10.6 (-11.8 [-56.0, -0.0]) | 18.0 (-2.0 [-14.8, +2.5]) | 20.6 (-6.6 [-12.0, +1.9]) | 19.2 (-6.5 [-11.1, -1.0]) | 20.0 (-5.8 [-10.2, -0.1]) |

TEST has no groups of identical items with >= 3 scored items, so the identical column is empty there (the two-item groups of identical items that GPT splits 0.5 / 0.5 in the pilot are trivially right; TUNE has 30 identical-group items: G0 20.5, G1 16.5 [-4.0 [-15.2, +7.6]], G2 16.6). The damage of G1 sits in groups of three or more with mixed items, which is where the split matters; pairs show nothing either way (n = 24 items, CI +-50 pp). SAM-arm and TUNE versions of this table: `test_tables.md`, `tune_tables.md`.

## Cost and tokens (ASSUMED prices)
* Calls: 3 synchronous (pilot cost check, effort medium) + 136 in one Batch, 139 groups, all completed, 0 failed, 0 unusable answers.
* Token usage from the API, whole task: **437,862 input tokens, 23,165 output tokens** (in `spend_log.jsonl`, one line per call; compute the real cost from your actual per-token price, batch calls get the batch discount).
* Assumed price $10 / $40 per MTok (in/out), half for Batch (the real gpt-6.2-sol price is unknown to the author): **$2.71 assumed in total** (pilot $0.107 + batch $2.60), against the $20 cap. Projection before the run was about $3.2 (with margin). Another agent's density-pilot spend on the same key is not in this log.
* Wall time of the batch: under about 30 minutes.

## Clarification questions GPT proposed
93 of 139 groups (67 %) came with one question (all in `test_tables.md`, listed with the relation and confidence). They are overwhelmingly about hidden geometry: "How thick was the layer of egg whites under the meatloaf?" (v3train:s000016), "Does the rice extend underneath the dal?" (v3val:s000258), "How much couscous is hidden under the chicken?" (gtrain:s002533), "How thick is each piece of toast?", "About how many tablespoons of salsa were in the serving?". Fewer ask for amounts that a user could actually know (spoonfuls, ladles). Group-level confidence was 0.55-0.89 and was not useful for blending (the confidence-scaled G2c was no better than constant w on TUNE). Whether the user could answer such questions, and whether the answers improve the split, was not tested (no answers were fed back).

## Examples
* s002000 group 5 (pilot; spaghetti, 2 toasts, 2 cucumber pieces): GPT 0.49 / 0.15 / 0.17 / 0.11 / 0.08 against GT 0.29 / 0.23 / 0.23 / 0.12 / 0.12. GPT over-weights the visible heap and under-weights thin slabs, the typical failure mode behind the G1 loss.
* s002007 and s002009 group 2 (two identical toasts): 0.5 / 0.5, matching GT, no gain possible.

## What this does NOT show
* Synthetic renders (clean light, perfect textures, a bounded set of assets shared between TUNE and TEST scenes; the split is scene-disjoint, not asset-disjoint). Real plates may be easier (more cues) or harder.
* Oracle names (GT names for items) and GT masks as the highlighted items in both arms; the C1 SAM arm applies the GPT shares of the GT group to the matched C1 items (members without a kept C1 item stay missed). A GPT call on real C1 masks, merged items and name errors was not made.
* One sample per group, one prompt, one model, medium reasoning effort (the model used 48-200 output tokens per group), 3 fixed views; no prompt iteration and no self-consistency. A different prompt or more views could behave differently; this is a single pre-registered look, not a bound on VLM allocation.
* TUNE is 74 groups for one weight; the TEST CIs are scene-clustered over 77 scenes and wide (G2 SAM -4.9 [-9.5, -1.2] is one look and the GT arm does not reproduce it).
* The learned-correction stack was not combined with it (G0 = ladder rung B, not C1 + learned). Group totals are untouched, so none of this addresses the total or hidden-volume term.
* No user answers to the questions, no real-scan data, v7 untouched; any adoption needs a fresh sealed set.
