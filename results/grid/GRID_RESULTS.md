# Generalization-safe settings grid: results (2026-11-30, branch nov-checkpoint)

Implements `GRID_PREREG.md` (commit 90ca0036). Code `pipeline/eval/grid/run_grid.py`; data `tune_results.json` (selection on TUNE), `test_scored.json` (TEST, scored once). CPU replay only, `OMP_NUM_THREADS=4`, no v5/v6, no pipeline default changed. 32 configs, 5 stages, every config scored on every TUNE dataset (checked: V1 6x4, V2 2x2, S 12x2, M 8x2, F 4x3). The S reproduction check passes (C0 45.04, C1 31.34, C1+vt05 33.91, C1+mg05 35.03 on all 174 scenes = DEV.md / EXTRAS.md). Output is CANDIDATES only; nothing is adopted.

## Deviations from the prereg (run_grid.py vs the document)

* Eligibility is slightly stricter than section 5.3: besides J < -SE, the config must also beat the default by > 0.05 pp and be better on every dataset (delta < 0 everywhere). This only removes configs; it cannot add any.
* The "excl. heavy" sensitivity was run for V1 only (and a watertight-only variant); for M, S and F no clean subset exists or it was not run. The V1 result is unchanged (pick stays AC-f, nothing eligible).
* Section 8 of the prereg is "deferred" below.
* The secondary S endpoint "extras per scene" is a whole-set mean (not split by TUNE/TEST), so its TUNE and TEST values are identical; treat it as descriptive only. Group-sum APE was not computed per split.
* TEST bootstrap CIs are paired vs the default over groups (2,000 resamples). For S, TEST has only a few scene components, so the CIs are very wide.

## 1. Result in one paragraph

Only one config is eligible under the prereg rule: the S stage (seg arm) where the single-item prompt without merge, C1 (any of the four post rules), beats the default C0|none by about 10 to 11 pp on both TUNE datasets, more than 1 SE of the worst dataset (J -10.79 vs SE 5.31). The pick is C1|none. On TEST it keeps the sign on both datasets by a large margin (-16.9 and -19.0 pp) but the paired CI includes 0 on both (-49.1 to +3.6; -58.1 to +4.5) because TEST has few scene components. This is the known strict-metric C1 result (DEV.md), the S stage is flagged "not fresh", and C1 buys it with about 1.09 extra items per scene vs 0.17 (group-sum / extras are what C1 loses). It is a candidate for the v6 confirmatory test, not an adoption. Every other stage: nothing beats the default by more than 1 SE on every dataset; the default stays (V1 AC-f, V2 pose_refine on, M kind|0.87|1.28, F F1).

## 2. Per-knob sensitivity (TUNE; range = spread of the knob's value-means of the worst-dataset median APE, pp)

FLAT = range < 0.5 pp or below the SE (prereg section 5). SE is the pick-vs-default worst-dataset SE where available (V1 about 0.35 to 1.1; S about 4 to 6; M about 2.4 to 3).

| stage | knob | value means (worst-dataset median APE, %) | range | verdict |
|---|---|---|---|---|
| V1 carve | hidden-volume model | frac 5.18, reg 6.75, none 7.72 | 2.53 | NOT flat: frac is the knob that matters |
| V1 carve | shell model (legacy vs derived) | legacy 6.45, derived 6.76 | 0.31 | FLAT (confounded: legacy has no hidden term, derived x none is the worst config) |
| V1 carve | view stride (2 vs all) | 2: 6.77, all: 6.65 | 0.12 | FLAT |
| V2 | pose_refine (drifted sets) | off 16.05, on 6.45 | 9.60 | NOT flat, huge; positive control behaves, default confirmed |
| S seg | prompt + merge arm | C0 46.21, C1 35.92, C2 40.61 | 10.29 | NOT flat (C1 best) |
| S seg | post rule (none / vf02 / vt05 / mg05) | none 40.04, vf02 40.41, vt05 40.94, mg05 42.27 | 2.23 | FLAT vs SE (SE 4 to 6); no rule helps the strict metric |
| M mass | density fallback (kind vs global median) | kind 22.91, global 23.43 | 0.51 | FLAT (identical on TUNE for the default solid scale; it only matters when no table row matches) |
| M mass | BULK_KIND_SCALE solid (0.87 vs 1.0) | 0.87: 22.37, 1.0: 23.98 | 1.61 | borderline, below SE (2.4 to 3); keep 0.87 |
| M mass | envelope ratio for single items (1.28 vs 1.0) | 1.28: 20.92, 1.0: 25.42 | 4.49 | NOT flat; default 1.28 wins everywhere |
| F fusion | rename rule | F0 37.07, F1 31.75, F2 31.50, F3 31.75 | 5.57 | NOT flat only because F0 is bad; F1/F2/F3 are flat vs each other (range 0.25) |

Flat knobs are findings: shell model and view stride (V1), post-rule (S), density fallback (M), and F1 vs F2 vs F3 (F). Do not tune them on this evidence.

## 3. Pick vs default, TUNE and TEST, per dataset (median APE, %)

| stage | dataset | default TUNE | pick TUNE | default TEST | pick TEST | TEST delta [95% CI] |
|---|---|---|---|---|---|---|
| V1 (pick = default AC-f) | D1 MF3D clean | 3.19 | 3.19 | 8.43 | 8.43 | 0 |
| | D2 NV3D clean | 2.09 | 2.09 | 1.68 | 1.68 | 0 |
| | D3 MF3D drift+refine | 3.59 | 3.59 | 10.70 | 10.70 | 0 |
| | D4 NV3D drift+refine | 5.38 | 5.38 | 3.25 | 3.25 | 0 |
| V2 (pick = on) | D3 | 4.40 | 4.40 | 11.59 | 11.59 | 0 |
| | D4 | 6.45 | 6.45 | 4.80 | 4.80 | 0 |
| S (pick C1|none, default C0|none) | D_g | 45.40 | 34.61 | 65.29 | 48.44 | -16.85 [-49.05, 3.59] |
| | D_v3 | 36.21 | 25.23 | 51.09 | 32.05 | -19.04 [-58.10, 4.46] |
| M (pick = default) | MF3D watertight | 20.31 | 20.31 | 20.32 | 20.32 | 0 |
| | MF3D non-watertight | 18.75 | 18.75 | 28.70 | 28.70 | 0 |
| F (pick = default F1) | LOW | 28.62 | 28.62 | 22.75 | 22.75 | 0 |
| | MED | 29.58 | 29.58 | 26.48 | 26.48 | 0 |
| | HIGH | 31.75 | 31.75 | 28.92 | 28.92 | 0 |

Where the default stays the pick the table is trivial by construction. The informative TEST numbers are the non-picked configs (test_scored.json): on TEST, C-f beats AC-f on MF3D clean (-0.99 pp, CI [-1.34, 1.50]) but loses elsewhere; AC-r (reg) wins big on MF3D (-1.83 clean, -4.73 drift) but loses on NV3D (+1.87, +2.18; two of its CIs exclude 0 on the wrong side): this is the cross-dataset disagreement the worst-case rule exists to catch. F2 and F3 beat F1 on TEST (-0.5 to -3.5 pp, CIs include 0 mostly) but tie on TUNE (|delta| <= 1.1, J ~ 0): not eligible, a lead for fresh data, not a finding. M `global|0.87|1.28` ties the default on TUNE exactly and is -0.6 / -2.4 pp on TEST, CIs include 0.

## 4. TUNE-minus-TEST gap (selection optimism indicator)

Gap = TUNE median - TEST median per dataset (negative = TEST harder). TUNE and TEST contain different foods, so part of the gap is data difficulty; the default's own gap is the reference.

| stage | config | gap per dataset (pp) |
|---|---|---|
| V1 (D1..D4) | AC-f (pick = default) | -5.24, +0.40, -7.11, +2.13 |
| | C-f | -4.03, +1.29, -6.90, +1.25 |
| | AC-r | -2.41, -0.64, -0.60, +1.32 |
| | L0 | -5.11, +1.13, -7.19, +1.65 |
| | AC-d | -9.29, +1.48, -10.02, +0.47 |
| S (D_g, D_v3) | pick C1|none | -13.84, -6.82 |
| | C1|vf02 / vt05 / mg05 | (-14.75, -6.87) / (-13.29, -6.50) / (-11.45, -4.65) |
| | default C0|none | -19.90, -14.87 |
| M (wt, non-wt) | pick = default | -0.01, -9.95 |
| | global|0.87|1.28 / kind|1.0|1.28 / global|1.0|1.28 / kind|0.87|1.0 | (+0.57, -7.57) / (-1.57, -11.64) / (-0.64, -5.49) / (-0.58, -4.44) |
| F (LOW, MED, HIGH) | pick = default F1 | +5.87, +3.09, +2.83 |
| | F3 / F2 / F0 | (+5.31, +6.03, +5.05) / (+5.33, +6.61, +4.39) / (+0.89, -0.92, -2.51) |

Reading: (a) S: the pick's gap is smaller in size than the default's (-13.8 vs -19.9) and its advantage grows on TEST (-16.9 vs -10.8 on TUNE), so no winner's-curse sign here; but TEST CIs include 0 and the stage is not fresh. (b) V1 MF3D: TEST is much harder (about +5 to +7 pp) for every config, the default included, mostly data difficulty (TUNE holds the fit-set categories, which favours the default). (c) F: TUNE is harder than TEST for the E1 rules by 3 to 6 pp for F1/F2/F3 but the F0 gap is near 0, so F1-F3 look about 3 pp more "optimistic-on-TUNE" than F0 in the opposite direction; read as category difficulty, not selection optimism (nothing was selected). (d) The top-5 lists are in tune_results.json; V1 top5 = AC-f, C-f, AC-r, L0, AC-d; F top5 = F3, F2, F1, F0; M top5 = default, global|0.87|1.28, kind|1.0|1.28, global|1.0|1.28, kind|0.87|1.0; S top5 = C1|none, C1|vf02, C1|vt05, C1|mg05, C0|none.

## 5. Selection rule outcome

| stage | eligible | pick | note |
|---|---|---|---|
| V1 | none | AC-f (default) | best config worst-rank 2.0 AC-f; C-f is J +1.06 (worse than default on 3 of 4) |
| V2 | none | on (default) | off is +9.6 pp worse |
| S | C1|none, C1|vf02, C1|vt05, C1|mg05 | C1|none | all four C1 arms eligible; the rule picks the lowest worst-rank; rules differ by < 2 pp, flat |
| M | none | default | no config is better on both strata |
| F | none | F1 (default) | F2 / F3 are J about 0, SE 0.6 / 1.3 |

Answer to "did anything beat the default by more than 1 SE across datasets": only the seg arm C1 (S stage), and that is a TUNE-only statement on non-fresh dev data whose TEST CI includes 0.

## 6. Deferred GPU knobs (not replayable on CPU from local data)

Costs are order-of-magnitude, not measured in this work; a real number needs a timing run per knob.

| knob | where | why deferred | cost per evaluated value (rough) |
|---|---|---|---|
| SAM 3 mask score floor / threshold, `merge` thresholds beyond replay | `segment.py`, SAM 3 image mode | needs re-running SAM 3 on every scene | one SAM 3 dump over the 174 dev scenes (about 1 GPU job, the C0/C1/C2 pull took one cluster run each) |
| VLM naming: number of samples, crop vote vs orbit, prompt | Qwen3-VL-8B naming | needs VLM inference; outputs are stored for 1 config only | VLM pass over 290 MF3D scans plus plated dev: 1 GPU job per variant |
| `pose_refine_kw` (stride, win, w_sil, w_obj, rule) | `run_meal.POSE_REFINE_DEFAULT_KW` | refinement re-optimises with masks on images; drifted-set replays exist only for the default kw | CPU/GPU hours per drifted set (290 + 99 scans); slow |
| TSDF `voxel` (0.0015 m), `support_local`, `dish_surface`, `partition` | `main.SETTINGS` | re-fusion of every scan | full re-run per value; CPU-bound but long |
| linker (`covote`), `seg_mode` | segmentation | re-run with the SAM 3 backend | as SAM 3 dump |
| LoRA adapter variants | SAM 3 LoRA | verdict "do not adopt", v5 spent; excluded | not applicable |

## 7. Adaptive search design for the deferred knobs (not run)

Goal: spend GPU only on promising values and still end with an honest estimate.

1. Arms = values of the deferred knobs (a small factorial or random sample, at most about 20). One arm = the default.
2. Fidelity ladder (successive halving): rung 0 = 20 TUNE groups per dataset (cheap), rung 1 = 60, rung 2 = all of TUNE. Keep the top third at each rung by the section-5 criterion computed on the rung's data: worst-dataset rank, then mean rank. Alternative: UCB1 over arms with reward = negative worst-dataset median-APE difference to the default, bandit pulls = one more group batch; successive halving is preferred because per-arm cost is large and pulls are batchy.
3. Final rule unchanged: an arm is eligible only if it beats the default on EVERY dataset by more than 1 SE of its worst dataset (group bootstrap, default and arm paired, 2,000 resamples), computed on full TUNE only, never on partial rungs. Else the default stays.
4. TEST is scored once, only for the final pick and the default (script refuses a second run), with the paired CI; adoption additionally needs fresh data (v6-like, never seen).
5. Winner's curse: with k arms the best of k noisy medians is biased low; at rung 0 the bias is largest (few groups). Mitigations: eligibility uses full TUNE, rung-level choices are not reported as results, the 1-SE rule against the default is applied on the maximum over arms (state k in the write-up), TUNE-TEST gap of the pick vs the default's own gap is reported, and a Bonferroni-style widening of the SE multiplier is used if k > 10. The expected optimism is of the order of SE x sqrt(2 ln k) in the worst case; the S result above (a 10 pp TUNE gain with SE 5) shows how little a 1-SE rule protects when SE is that large.

## 8. What this does NOT show

* Nothing here is real-plate evidence: single-item MF3D, NV-3D, simulated plated scenes and a simulated user. No real-meal run was made.
* TEST halves are unseen categories w.r.t. this grid only; the objects have been used all over the project (about 100 developer output dirs). TEST is not a clean holdout.
* M and F each have one real dataset (strata / noise profiles of the same objects), so the cross-dataset criterion there is not a generalization test. M mass APE is dominated by sheet-volume GT noise on non-watertight objects (28.7 % TEST).
* S is not fresh (prompt, merge none, extras rules all tuned on these dev scenes); TEST has few connected components so its CIs span 0; the strict metric favours C1 and group-sum favours C0 (HONEST_METRIC.md); C1 produces about 6 times as many extra items. The v6 test is the only clean evidence.
* V1 replays reuse stored columns from past code states; a "flat" shell or view-stride knob is flat in these columns only, and legacy L0 differs from derived shells also by the missing hidden term.
* The 1-SE rule has low power at S and M (SE 2 to 6 pp): a real small improvement would not be found, and "no config eligible" does not prove the default is optimal.
* No GPU knob was explored; the default of any such knob is untested here.
* Defaults are unchanged; no config here is adopted.
