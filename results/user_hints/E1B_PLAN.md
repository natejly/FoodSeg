# E1b plan: better fusion and question selection for simulated user hints (dev-only development)

Written 2026-11-30 on branch `nov-checkpoint`, committed BEFORE any E1b arm was scored on any object. Follow-up to E1 (`E1_RESULTS.md`). v5 and v6 are not used, no cluster, no pipeline default changed. Code: `pipeline/eval/user_hints/e1b.py` (committed after this plan), tests added to `pipeline/tests/test_user_hints.py`.

## 1. Data hygiene

- **Development set = the MF3D DEV half**: the 290 non-bowl objects minus `e1_heldout_keys.txt` = **139 objects in 49 categories**, disjoint in category from the 151-object E1 held-out half (52 categories). All fusion rules, policies, constants, the learned name-error model and the selection of the pick are looked at on dev only.
- Same stored data as E1 (it is the same `load()`): F carved volume, footprint, height, stored VLM top name and its vote share, GT. Checked before this plan: no dev record lacks a name or a volume; dev VLM name correct 71.9 % (held-out 66.2 %); H0 on dev = 20.7 mass / 32.0 kcal median (135 kcal-resolvable), E1's `test_h0_reproduces_stored_pipeline` still asserts the all-290 reproduction. Nothing about outcomes of the new methods has been looked at.
- **The E1 held-out half has already been used once** (E1 hint contrasts) and this plan was motivated by E1's held-out failure analysis (generic answers override a specific VLM name). The final pick is scored ONCE on it and labelled **"second look (held-out already used once in E1)"**. It is not a clean confirmation and is reported as such. No re-pick after it.
- **Cleaner single-item set**: checked, none usable. NV-3D (`results/nv3d/e2e/per_object.csv`, `pipeline/eval/errbudget_floor_nv3d.py`) has category, mass and volume truth but no kcal or FNDDS ground truth and no stored VLM names (no naming run exists for it), so a name-to-kcal effect cannot be scored. Nutrition5k / real scans are multi-item or have no stored per-item names plus kcal GT for a single-item test. So there is no cleaner confirmation set; the only confirmation is the held-out second look. Stated as a limitation, not hidden.
- **Simulator frozen**: the E1 simulator (`e1.draw_name`, `draw_portion`, `draw_confirm_dk`, seeds `MASTER_SEED` 20261130, 5 seeds, profiles LOW 0.5 / MED 1.0 / HIGH 1.5, the `NAMES` table) is reused unchanged. The one addition is a NEW question type (top-k pick, own rng channel 4) so no existing draw changes. If a simulator bug is found it is reported as a deviation in E1B_RESULTS.md; none is known now.

## 2. Candidate methods (all reuse `nutrition.local_per100g`, FNDDS index and scoring, `density_table`, `eval.mass_budget.mass_for`)

Notation: v = VLM name, u = the user's typed term, C(t) = the set of FNDDS 2019-2020 rows whose description contains every content token of t (same tokeniser, aliasing and shape-word stripping as `nutrition.fndds_per100g`). eff() = E1's rule: a word in `naming.GENERIC` prices as unnamed.

### 2a. Fusion rules (how a typed name is combined with v); "don't know / omitted" = v unchanged in all of them

| id | rule |
|---|---|
| F0 | E1's override: the typed name replaces v (baseline, = E1 H1) |
| F1 | generic guard: keep v if eff(u) is unnamed (in `naming.GENERIC`) or C(u) is empty (u does not resolve to any FNDDS row, i.e. would hit a fallback); otherwise u wins. If v is itself unnamed, any resolvable u wins |
| F2 | F1, plus hypernym test: if >= 80 % of C(v) lies inside C(u) (u is a less specific term that covers v, e.g. "chicken" vs "chicken breast", "pasta" vs "spaghetti" when the rows overlap) keep v. Otherwise (u more specific, or in conflict and specific) u wins. The 0.8 is fixed here and not tuned |
| F3 | F2, but when u and v conflict (C(u) and C(v) disjoint, u resolvable) hedge instead of choosing: mass and kcal are the geometric mean of the values under u and under v |

The specificity test is "resolves to FNDDS rows or is a GENERIC/fallback word" plus row-set containment. The density table was tried as a specificity signal in a pre-plan check and rejected (its synonyms map "vegetable" to garlic, "onion rings" to burrito, so almost everything looks specific); no word list keyed to MF3D names is used.

### 2b. Question-selection policies (budget B = 0..3, each question asked at most once, at most B asked)

Question types: confirm ("is it X?"), name (free typing), portion (E1 definitions) and new **topk**: "which of these is it?" with the 4 best FNDDS candidates for v (distinct food codes, shown by description); the simulated user picks the first option whose description shares a token with the GT category (`name_ok`, not the dataset's food code, to limit circularity), else answers "none of these" (state unchanged); noise: wrong pick 0.05 x s to a random other option, don't know 0.10 x s. Not offered when v is unnamed (no candidates). Choosing option 1 keeps v's pricing; choosing option i prices that FNDDS row's nutrition with its head phrase as the density name.

| id | ask score of question q (highest asked first; stops when all remaining scores are 0) |
|---|---|
| S0 | E1's policy: P(wrong) from votes / generic / density-fallback x reach (name 1.0, confirm 0.5, portion flat 0.4); topk reach 0.7 |
| S1 | S0 with P(wrong) replaced by a learned name-error probability: logistic regression on stored signals only (top-name vote share, FNDDS top-1 minus top-2 lexical margin, density fallback flag (mass_confidence <= 0.35), v unnamed flag), fit on dev with 5-fold GroupKFold by category for the dev evaluation (out-of-fold p), refit on all of dev for the held-out second look. Label = not `name_ok(v)` |
| S2 | S0's P(wrong) x EVOI factor: expected relative kcal/g move = mean over FNDDS candidates 2-4 of \|kcal_c / kcal_1 - 1\| (cap 1.5; 0.3 if fewer than 2 candidates; 1.0 when v is unnamed), name / confirm / topk use it; portion keeps its flat 0.10 (a portion hint removes about 0.1 relative error) |
| S3 | S1's learned P(wrong) x the S2 EVOI factor (same portion constant) |

References at the same budget: never ask (H0), random question (uniform subset of B of the 4 types, E1's rule extended to 4), hindsight oracle (best subset of at most B questions by kcal APE on the same answers; selection on outcome, upper bound only).

## 3. Reported per method on dev (LOW / MED / HIGH, 5 seeds x 139 objects, clusters = objects, E1's bootstrap helpers)

kcal APE median [95 % CI]; paired diff vs H0 [CI]; mass APE median; FNDDS top-1 code %; name-match %. Methods: H1 under F0-F3 (user forced to type), Q-topk, and S0-S3 x F0-F3 at B = 1 (plus B = 2, 3 for the curve). Curve (kcal vs budget 0-3): the picked method, S0+F0 (E1 as is), never, random, hindsight, on dev and again on the held-out second look. Failure cases and a "what this does NOT show" section in E1B_RESULTS.md.

## 4. Pick rule (stated before any result)

Among the 16 (fusion x policy) combinations at **budget 1**, take the one with the lowest **MED-noise dev kcal APE median** (point estimate, pooled rows). Exclusions: any combination whose HIGH-noise dev paired kcal diff vs H0 has a point estimate above +1.0 point. Ties within 0.3 point go to the combination with fewer mean questions, then to the lower fusion id, then lower policy id. This rule is not revised after seeing results; if the pick fails on the held-out half, that is reported as the result.

## 5. Scored once afterwards

The pick, plus the references (H0, oracle names, E1's H1 and S0+F0, random, hindsight), on the E1 held-out half, all three profiles, labelled "second look (held-out already used once in E1)". The learned model of S1/S3 (if picked) is fit on dev only. No set is scored a second time.

## 6. Known limits written in advance

Simulated users with assumed noise; kcal GT is the FNDDS lookup of the dataset's own code (food-entry retrieval, partly circular); single items only; the 16-way search on 139 objects selects on noise (optimism of the dev winner is expected and the held-out second look is the check, itself not clean); portions and the top-k "none" case are simplified.
