# E1b results: better fusion and question selection for simulated user hints (MF3D single items, CPU only)

Plan and pick rule: `E1B_PLAN.md` (commit ab45e8df, written before any E1b scoring). Code: `pipeline/eval/user_hints/e1b.py`; tests: `pipeline/tests/test_user_hints.py` (E1b section). Regenerate: `cd pipeline && OMP_NUM_THREADS=4 python -m eval.user_hints.e1b dev` (about 5 CPU-min); the held-out stage refuses to run twice (`e1b/heldout_scored.json`). Full tables: `e1b/dev_tables.md`, `e1b/heldout_tables.md`; figures `e1b/curve_dev.png`, `e1b/curve_heldout.png`.

Everything was developed and picked on the **dev half** (139 objects, 49 categories, disjoint from the E1 held-out categories). The E1 simulator is reused unchanged (same seeds, 5 per object, LOW/MED/HIGH, `NAMES` table); the only addition is a new question type with its own rng channel, so no E1 draw changed. No simulator bug found (E1's H0, ORACLE and S0+F0 B1 numbers on held-out reproduce exactly: 27.1, 22.4, 26.0). The one structural difference from E1 is that the question menu is 4 types (confirm, name, top-k, portion) instead of 3, so E1's random and hindsight references are re-run on the 4-type menu.

## Headline

1. **Fusion fixes most of the damage typed names did.** On held-out, forcing the user to type the name: E1's override (F0) +5.31 kcal points vs H0 at MED and +12.46 at HIGH; the generic guard (F1) -0.63 [-5.37, +4.67] at MED and +1.80 [-2.81, +8.36] at HIGH, FNDDS top-1 25.0 -> 32.2 % (H0 29.9 %). On dev the same ordering holds (F0 -0.70, F1 -2.63 at MED; HIGH +4.86 vs -0.46). F0 minus F1 on held-out MED = +5.9 points; the mechanism is that "vegetable", "fruit", unresolvable words no longer replace a specific VLM name. The hypernym test (F2) and the conflict hedge (F3) add nothing measurable over F1 on dev (all within 0.1 point at MED) and are not preferred.
2. **The pick (S2 + F1) is not distinguishable from doing nothing at B = 1.** Rule from the plan: lowest MED dev kcal median at B = 1 among 16 combinations, HIGH guard, ties by questions then fusion id. Winner S2 + F1 (EVOI-weighted ask score, generic-guard fusion); S2 + F2 had the pooled-lowest dev median by 0.1 and lost on the stated tie-break. **Dev:** 29.2 vs H0 32.2, diff -2.97 [-8.10, +2.38]. **Second look (held-out already used once in E1):** 26.0 [22.2, 31.0] vs H0 27.1 [20.5, 34.2], diff **-1.12 [-6.07, +4.57]**; vs E1's policy+override (S0+F0) 0.00 [-3.49, +2.68]; vs a random question -1.95 [-6.65, +1.29]; vs E1's forced typed name (H1/F0) -6.43 [-11.92, -1.68]. FNDDS top-1 31.4 % (H0 29.9 %), mass 19.9 (H0 19.6). HIGH noise: +3.65 [-1.28, +9.97] vs H0 (worse; E1's S0+F0 is +4.35).
3. **Question selection did not improve.** The learned name-error model (S1, S3) is a weak classifier from stored signals (out-of-fold mean P(wrong) 0.38 on wrong names, 0.25 on right ones) and was the worst policy family on dev; EVOI (S2) is the only selection signal that moved the dev number (-3.0 vs -1.7 for S0 at MED under F0/F1, CIs overlapping completely). On held-out S2+F1 and S0+F0 have the same B = 1 median (26.0). The top-k question (Q-topk) changes almost nothing (dev MED +0.69 [0.00, +2.70], held-out +0.43 [0.00, +3.64]; name match 71.9 -> 71.8 %), because the FNDDS candidate list is built from the VLM's own, often wrong, name and so rarely contains the right food. I did not measure the fraction of objects where it does.
4. **Gap to hindsight remains.** Hindsight B = 1 (with the F1 fusion): 14.9 dev, 12.6 held-out, against 29.2 / 26.0 for the pick. As in E1, hindsight selects on the outcome and the simulated noise (it also cancels errors), so it is a bound on what a perfect question chooser could extract, not a target any signal-based policy has approached. Nothing built here closes that gap: the bottleneck named in E1 (which question to ask) is not solved by VLM vote share, FNDDS margin, density fallback or kcal/g spread.
5. **Budget 2 on held-out looks better (pick 23.6 [21.9, 28.0]), but that is not the pre-registered budget and not a finding**: dev B2 is 29.6, no gain over B1, and the held-out contrast is not tested.

## Dev table (139 objects x 5 seeds; kcal APE median [95 % CI], diff vs H0 [CI] = paired diff of medians, negative is better)

H0 dev: kcal 32.2 [26.1, 37.8], mass 20.7, FNDDS top-1 22.7 %, name match 71.9 %. ORACLE names: 26.3 [19.3, 30.4], diff -5.91 [-13.47, -0.23] (significant on this half; it was n.s. on the held-out half).

**Fusion rules, user forced to type the name (one question):**

| method | LOW kcal [CI] / diff | MED kcal [CI] / diff | HIGH kcal [CI] / diff | mass med (L/M/H) | FNDDS top-1 % (L/M/H) |
|---|---|---|---|---|---|
| F0 override (E1) | 27.8 [23.7, 31.7] / -4.43 [-10.0, 1.2] | 31.5 [27.4, 37.6] / -0.70 [-5.6, 4.9] | 37.1 [30.9, 41.7] / +4.86 [-1.9, 10.7] | 22.0 / 23.8 / 26.1 | 22.4 / 19.7 / 17.6 |
| F1 generic guard | 28.6 [25.1, 32.2] / -3.59 [-8.7, 1.0] | 29.6 [26.1, 35.1] / -2.63 [-7.0, 2.2] | 31.7 [27.4, 37.7] / -0.46 [-4.9, 4.1] | 22.0 / 20.9 / 25.1 | 24.8 / 23.8 / 22.7 |
| F2 + hypernym test | 27.6 [23.5, 32.2] / -4.63 [-9.0, 0.3] | 29.6 [25.1, 34.6] / -2.59 [-7.1, 2.0] | 31.5 [26.4, 37.7] / -0.70 [-4.9, 3.7] | 22.0 / 20.9 / 24.6 | 24.8 / 23.8 / 22.9 |
| F3 + conflict hedge | 27.6 [23.5, 32.9] / -4.65 [-8.5, 0.0] | 29.6 [24.8, 35.4] / -2.63 [-6.9, 0.8] | 31.7 [26.1, 37.8] / -0.46 [-4.2, 3.6] | 20.6 / 20.6 / 22.0 | 24.6 / 23.7 / 23.0 |
| top-k pick alone | 32.2 [26.1, 37.8] / 0.00 | 32.9 [26.4, 37.8] / +0.69 [0.0, 2.7] | 32.9 [26.4, 37.8] / +0.69 [-0.2, 2.2] | 20.7 all | 22.7 / 22.0 / 22.3 |

**Policy x fusion at budget 1, MED (all 16; LOW and HIGH, mass, FNDDS top-1 for every row in `e1b/dev_tables.md`):**

| policy (ask score) | F0 | F1 | F2 | F3 |
|---|---|---|---|---|
| S0 (E1: votes / fallback x reach) | 30.6 [25.3, 35.7], -1.65 | 30.6 [25.0, 36.1], -1.65 | 30.4 [24.8, 35.7], -1.80 | 30.0 [24.8, 36.3], -2.25 |
| S1 (learned P(wrong)) | 30.6 [25.9, 36.5], -1.65 | 30.7 [25.9, 37.2], -1.48 | 30.6 [25.7, 36.5], -1.65 | 30.4 [24.8, 36.5], -1.80 |
| S2 (S0 x EVOI) | 29.7 [24.4, 34.6], -2.53 | **29.2 [24.0, 34.9], -2.97** | 29.1 [23.4, 34.6], -3.16 | 30.4 [24.5, 37.1], -1.81 |
| S3 (learned x EVOI) | 32.3 [26.2, 37.1], +0.06 | 30.6 [24.8, 35.7], -1.56 | 29.8 [23.6, 35.4], -2.40 | 30.6 [24.8, 36.1], -1.56 |

Every diff CI contains 0 (widths about 10 points). LOW-noise S2 + F0 reaches -9.49 [-14.0, -1.8], the only B = 1 dev combination with a CI excluding 0; at HIGH noise all combinations are +0.7 to +2.7 vs H0 (HIGH guard of +1.0 excluded 10 of 16 combinations). Mean questions at B = 1: 1.00 for all; at B = 2/3: 1.55 / 1.61 (S0, S2) and 2.00 / 2.11 (S1, S3).

**Curve, dev, MED** (`e1b/curve_dev.png`): never 32.2; E1 policy S0+F0 30.6 / 30.6 / 30.5 at B = 1/2/3; pick S2+F1 29.2 / 29.6 / 29.6; random (F1) 31.7 / 30.6 / 29.8; hindsight (F1) 14.9 / 13.2 / 13.2.

## Second look (held-out already used once in E1): 151 objects, MED unless stated; pick fixed on dev, scored once

| method | LOW kcal [CI] | MED kcal [CI] | HIGH kcal [CI] | MED diff vs H0 [CI] | MED mass | MED FNDDS top-1 % |
|---|---|---|---|---|---|---|
| H0 | 27.1 [20.5, 34.2] | same | same | - | 19.6 | 29.9 |
| ORACLE names | 22.4 [19.6, 28.9] | same | same | -4.77 [-8.75, 2.12] | 17.5 | 40.8 |
| H1 + F0 (E1 override) | 26.9 [22.1, 31.5] | 32.4 [27.1, 36.8] | 39.6 [34.7, 45.5] | +5.31 [0.00, 12.80] | 23.9 | 25.0 |
| H1 + F1 (guarded) | 22.8 [19.7, 28.0] | 26.5 [21.4, 31.0] | 28.9 [22.1, 35.6] | -0.63 [-5.37, 4.67] | 21.0 | 32.2 |
| S0 + F0 at B = 1 (E1 as run) | 23.0 [20.9, 26.4] | 26.0 [22.5, 30.9] | 31.5 [26.0, 36.2] | -1.12 [-5.92, 5.43] | 21.8 | 31.7 |
| **pick S2 + F1 at B = 1** | 22.5 [19.7, 26.4] | 26.0 [22.2, 31.0] | 30.8 [23.5, 35.4] | **-1.12 [-6.07, 4.57]** | 19.9 | 31.4 |
| random question (F1) | 24.7 [21.0, 31.0] | 28.0 [22.4, 34.4] | 29.3 [22.8, 35.6] | +0.83 [-1.64, 6.50] | 21.0 | 30.3 |
| hindsight (F1) | 12.2 [9.9, 14.9] | 12.6 [10.7, 16.7] | 15.1 [11.6, 18.5] | -14.51 [-19.12, -8.28] | 13.9 | 32.1 |

Pick minus others (MED, paired): H0 -1.12 [-6.07, +4.57]; E1's H1/F0 -6.43 [-11.92, -1.68]; S0+F0 0.00 [-3.49, +2.68]; random -1.95 [-6.65, +1.29]. Pick at LOW: -4.61 [-9.34, +1.61]; at HIGH +3.65 [-1.28, +9.97]. Curve (`e1b/curve_heldout.png`, MED): pick 27.1 / 26.0 / 23.6 / 24.0, S0+F0 27.1 / 26.0 / 26.6 / 26.6, random (F1) 28.0 / 27.1 / 27.0, hindsight 12.6 / 12.1 / 12.1.

Strata on held-out (MED): VLM name right (100 objects): H0 20.2, pick 22.0, diff +1.83 [-2.20, +5.15] (E1's S0+F0: +3.07); VLM name wrong (51): H0 50.5, pick 39.4, diff -11.13 [-20.38, +3.90] (oracle names -24.02 [-34.77, -2.23]; S0+F0 -14.77). So the pick still harms a little where the VLM is right and recovers about half of the oracle's gain where it is wrong, not significantly.

## Failure cases

Dev, pick S2 + F1 at B1 (the 8 worst by mean over seeds): in the first seven rows the VLM name is wrong (cheesecake for tofu, biscuit and cinnamon roll for mashed potato, candied fruit for melon, corn on the cob for corn stick), the policy asked a question that did not change the name (portion hint, user omitted the name, or top-k "none of these"), and the portion hint pushed a coincidentally good H0 away (Mashed_Potato__mash1: 2 -> 106). Held-out, same arm: crab cake priced as "fried chicken nugget" (the question asked was not a name question), "chili" for tuna salad and baked beans (the user typed generic "salad" or "beans" and F1 correctly accepted the typed term, but it priced worse than the lucky H0), guacamole as key lime pie. These are cases where the policy did not ask the question that would have helped, which is what hindsight does and S2 does not.

## What this does NOT show

- Not that user hints help in practice: the user is simulated with assumed noise (rates from E1, none measured), and no real user data exists. The fusion win is robust only in the sense that it removes a harm the same assumed noise caused.
- Not a significant gain of the pick over never asking (dev -2.97, held-out -1.12, both CIs contain 0 with about 10 points of width), nor over E1's policy (0.00 on held-out). The only clearly significant contrast is guarded fusion vs E1's override when the user is forced to type (-6.4 [-11.9, -1.7] at the picked-policy level; H1 level +5.3 vs -0.6), and that contrast was motivated by E1's held-out failure analysis, so the held-out half is not independent evidence for it. The dev half shows the same direction at HIGH (+4.9 vs -0.5) with CIs that overlap zero.
- Not a clean confirmation: the held-out half was used once in E1 and once here; no cleaner single-item set with names plus kcal GT exists locally (NV-3D has no kcal GT or stored names; see plan).
- Not a measure of nutrition accuracy: MF3D kcal GT is weight x FNDDS value of the dataset's own food code, so kcal APE is food-entry retrieval. Top-k picks use a name-match test, not the food code, to limit this, but the circularity is not removed.
- The 16-way pick on 139 objects selects partly on noise; dev numbers for the winner are optimistic. F1, F2 and F3 and S0 vs S2 are not separable on either half.
- The top-k option coverage, the learned model's calibration beyond the out-of-fold means above, and answer cost (seconds per question) were not studied. Single items only: no multi-item plated scenes, no segmentation or count effect.
- The mass hint (portion) is a noisy copy of GT mass and is partly circular, as in E1.
