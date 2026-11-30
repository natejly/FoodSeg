# Wrong-name signals for the clarification layer, MF3D only (stage P + A of NAMING_RUN_DESIGN)

2026-11-30. Pre-registration: `NAMING_PREREG.md` (+ Amendment 1). Code: `pipeline/foodscan/naming_signals.py`, `pipeline/eval/mf3d_naming_exp.py` (`signals` stage, opt-in), `pipeline/eval/user_hints/naming_{features,analysis,baseline}.py`; raw signals `naming/signals_{dev,heldout}/`. Qwen3-VL-8B via vLLM 0.31, H200, 290 MF3D scans (139 dev, 151 held-out), no SAM, no plated scenes. GPU use about 0.23 GPU-h of the 1.5 cap (pilot attempts 2:32 + 2:03, control 1:52, full run 7:01; all gpu_devel H200).

## Headline

1. **The pre-registered success criterion is NOT met.** The selected detector (S_34: B0 plus the sampled-name agreement and the per-view agreement features) reaches dev out-of-fold AUROC 0.791, needed >= 0.832 (B0 + 0.10). No feature set cleared it. Result for G1 on dev: no better signal available at this model, set and sample size.
2. **Held-out (third look, scored once):** the frozen S_34 gets AUROC 0.811 [0.718, 0.888] vs B0 0.739, +0.072 (paired CI [+0.031, +0.112]), above the held-out bar 0.789. That is a held-out-only pass; the overall criterion needs both halves, and the held-out half has been used by E1, E1b and this run, so it is descriptive.
3. **Where the gain comes from:** repeated sampling (signal 3, 0.78 alone on dev) and a per-view agreement (signal 4); logprobs (0.76) and the verifier (0.77) add nothing over the stored vote share (0.76 on this run's names); forced-candidate scoring (signal 2) is the weakest (0.67).
4. **Policy re-run (dev only, once):** the new detector does not move policy results: S1' -2.46 [-7.71, +2.82] and S3' -3.26 [-9.82, +1.47] kcal points vs H0 at MED, B = 1; vs the E1b pick S2+F1 +0.99 [-0.86, +5.55] and +0.19 [-2.44, +3.66]; vs the same arms with the old B0 P: -0.11 [-1.99, +2.38] and -0.81 [-2.63, +0.34]. The held-out policy re-run was not run (gated on the dev criterion, prereg points 6 and 8).

## Control and labels (Amendment 1)

The pilot's 20 scans gave 3 top-name differences vs the stored `q8/crop_vote` names. Control on the same node and tree: stock vs stock 0 differences, signals-on vs stock 0, each vs stored 3 (cereal bar, PB&J, rice). So the signals code does not change naming, and the stored names are not reproducible in today's environment. All labels and B0 features therefore come from this run's own names (41 wrong of 139 dev, 52 of 151 held-out, 0 generic names). B0 on this run's names: dev 0.732 [0.627, 0.823], held-out 0.739; vote share alone 0.760 on dev. (Stored-name B0 was 0.773 / 0.779.) Logprob mode: vLLM 0.31 default (raw); no schema-invalid token appeared in the top-20 at forced positions, so raw vs masked is not separable from this data. Forced-candidate token alignment: 88/88 on the pilot.

## Signals on their own (dev, 139 scans, single raw score, category-bootstrap CI)

| family | dev AUROC [CI] | held-out AUROC (reported at the third look) |
|---|---|---|
| 1 logprob (name sequence logprob) | 0.763 [0.664, 0.849] | 0.757 |
| 2 forced candidates (P of H0 among candidates) | 0.674 [0.576, 0.765] | 0.698 |
| 3 samples (agreement of 32 samples with H0) | 0.785 [0.685, 0.869] | 0.799 |
| 4 per-view greedy agreement | 0.765 [0.675, 0.844] | 0.749 |
| 5 verifier P(yes) | 0.766 [0.667, 0.852] | 0.797 |
| vote share (stored signal, new names) | 0.760 [0.664, 0.841] | - |
| 6 SigLIP/CLIP | not run (no text tower in the cache) | - |

## Feature sets (dev OOF GroupKFold(5) by category; L2 logistic, C by inner CV)

| set | dev OOF AUROC [CI] | minus B0 (0.732) [paired CI] |
|---|---|---|
| S_B0 (B0 refit with the same pipeline) | 0.755 [0.667, 0.832] | +0.024 [-0.027, +0.089] |
| S_1 | 0.726 [0.627, 0.817] | -0.006 [-0.049, +0.038] |
| S_12 | 0.699 [0.579, 0.807] | -0.033 [-0.085, +0.016] |
| **S_34 (picked)** | **0.791 [0.698, 0.871]** | **+0.060 [+0.021, +0.111]** |
| S_5 | 0.761 [0.665, 0.844] | +0.029 [-0.048, +0.121] |
| S_all | 0.783 [0.690, 0.865] | +0.052 [-0.007, +0.126] |

Leave-one-family-out from S_all (AUROC drop): signal 3 +0.023, all others about 0 (-0.005 to 0.000). The frozen model (`naming/frozen_model.json`, C = 0.01) was committed before the held-out features were read; `naming/heldout_scored.json` blocks a rerun.

## Criteria

| criterion | required | observed | met |
|---|---|---|---|
| dev OOF AUROC >= B0 + 0.10 and >= 0.75 | 0.832 | 0.791 | no |
| frozen model on held-out >= B0 + 0.05 | 0.789 | 0.811 | yes |
| overall (both) | | | **no** |

Missing-value rates: signal 1 missing on 13/139 dev and 18/151 held-out scans (the greedy first answer was an empty list that the retry path then filled; imputed with the dev median), signal 3 on 1 dev scan; above the 5% flag in prereg point 10, reported not hidden.

## What this does NOT show

- Not that the signals are useless: the picked set's dev gain over B0 is +0.060 with a CI that excludes 0, just short of the +0.10 bar fixed in advance. With 41 wrong names on dev the AUROC SE is about 0.05, so the bar was demanding.
- Not a confirmed held-out gain: the held-out half was opened by E1, E1b, the stored-name baseline and now this run; its +0.072 is descriptive. The one-set selection was made on dev, but the detector family was also chosen after seeing that the vote share dominates, which is only noted here.
- Not evidence about plated scenes, real photos or other VLMs: MF3D renders only; no SAM, no plated naming; signal 6 (independent image-text model) was not available, so the one signal least correlated with the VLM's own errors was never tested.
- Not a policy result: the dev re-run has CIs about 10 points wide and every contrast with S2+F1 or the old P contains 0; no held-out policy re-run exists.
- Not a measure of real-user benefit; the simulated user is E1's, kcal GT is circular, and absolute kcal numbers here are not comparable to E1b's (this run's names differ from the stored ones: H0 34.1 vs 29.9).
- The raw-vs-schema-masked question for the logprobs was not settled.

## Deviations from the prereg

Signal 6 dropped before the run; the stored-name labels replaced by this run's names (Amendment 1, written before the control output was read); held-out policy re-run gated off; the first pilot job failed on a keys-with-spaces bug (cost 2:32), fixed with `--keys-file`; the pilot top-name gate (3/20 > 2) was resolved by the control and the pre-written rule, not by changing the threshold.
