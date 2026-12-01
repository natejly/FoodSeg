# Name-hedging pre-registration (hedge over the VLM's sampled name candidates instead of trusting top-1)

Written 2026-11-30 on branch `nov-checkpoint`, committed BEFORE any hedge arm is scored. v5, v6, v7 are not used. Same harness, records and key lists as `PREREG.md` / `ADOPTED_L1.md` (`pipeline/eval/food_matching.py`, `e1.load`, `tune_keys.txt`, 139 objects, `test_keys.txt`, 151 objects). Matching level L1 throughout.

Zero-shot: the arms use only the VLM's own outputs (no user data, nothing fitted on targets; the only parameter, the 2x factor of H4, is fixed here).

Exposure before this commit: none of the hedge arms. I read the data schema only (`results/user_hints/naming/signals_{dev,heldout}/*.json`, key `samples`, `h0.views`). The L1 / H0 baseline TUNE and TEST numbers were already published (`ADOPTED_L1.md`); the new script reproduces them as a check (H0 must equal the published L1 VLM rows) before any hedge arm is looked at.

## Candidates

For each of the 290 MF3D objects (non-bowl, as `e1.load`):
- the **8 joint samples** (`samples.joint[*].names[0]`, temperature-sampled answer to the same crop-vote prompt as the production naming call),
- the **per-view answers** (`h0.views[v][0]`, 3 greedy single-view answers; these already exist in the production crop-vote path),
- the **stored top-1** (`rec["name_v"]`, the name in `ADOPTED_L1.md`; this is H0).

Each occurrence counts weight 1 (frequency weighting by repetition). Names are used as stored (lower-cased, stripped); generic words (`naming.GENERIC`) become "food" via `e1.eff` and keep their weight, so the generic fallback (kcal/100 g, density) is itself a candidate, exactly as in the baseline. A name with an empty list is skipped. 12 candidates per object (fewer if a list is empty).
Sensitivity (reported, never used for selection): the same arms over all 32 samples (joint + 3 x 8 per-view samples) + 3 view answers + stored top-1.

Per candidate name n (L1, via the baseline's own calls):
- FNDDS entry: `nutrition.fndds_ranked(n, 5)[0]` (code, kcal/100 g); no entry or a generic name -> `generic_per100g()` with code `None` (the baseline's `per_object` convention). Used for the kcal/100 g endpoint and the FNDDS-top-1 endpoint.
- mass at a volume V: `mass_for(n, V, fp, hh)["mass_g"]` (kind rules and density row included); its density row identity is (`density_source`, `density_used_g_ml`). Per-candidate bulk density is `density_used_g_ml`.
- priced kcal/100 g for the end-to-end path: `local_per100g(n) or generic_per100g()` (`e1.price` convention).

## Arms (all rules fixed here)

Each arm turns the candidate multiset into one kcal/100 g, one mass (hence an effective density) and, for H3, one entry code.
- **H0** top-1: the stored name only (= the published L1 VLM-name numbers).
- **H1** frequency-weighted median: median of the candidates' kcal/100 g (weighted, lower-median on an exact half split taken as the mean of the two middle values); the mass is the weighted median of the candidates' masses at the same volume (equivalently of their densities where the kind rule is bulk). Priced kcal = hedged mass x hedged priced kcal/100 g.
- **H2** frequency-weighted geometric mean of kcal/100 g, and of the masses.
- **H3** mode entry: the most frequent FNDDS code among candidates (generic counts as code `None`); kcal/100 g of that entry, mass = weighted median of the masses of the candidates sharing that code; a tie for the top count -> H1 (flag rate reported).
- **H4** H1 restricted to candidates whose kcal/100 g lies within a factor 2 of the weighted median of all candidates' kcal/100 g (|ln(k/median)| <= ln 2); the mass is restricted the same way on the candidates' masses (within 2x of their median). Always keeps at least the candidate(s) at the median.

## Endpoints (VLM names; oracle names unaffected, reported once as reference)

1. kcal/100 g APE vs the dataset's FNDDS code kcal (n = scored objects as the baseline, 132 TUNE / 147 TEST): median, mean, p90.
2. Density APE = mass APE at the GT volume (baseline `dape`, noise-filtered 0.2 <= w/V <= 1.6): median, mean, p90.
3. End-to-end mass APE and kcal APE at the stored carved volume with the L1 kind rules (`e1.price` convention, as `ADOPTED_L1.md`'s downstream table): median, mean, p90.
4. FNDDS top-1 accuracy (picked entry code == dataset code) for H0, H1, H3, H4 and, for the median/geomean arms, the entry nearest to the hedged value; plus the rate at which the hedged pick is the oracle entry (the code retrieved from the oracle name).

## Selection (TUNE only), then TEST once

Pick among H1..H4: lowest TUNE VLM-name end-to-end kcal APE median; a difference under 0.5 points is a tie broken by the lower TUNE end-to-end kcal APE mean, then by the simpler arm (H1 < H2 < H3 < H4). TUNE tables and the pick are written and committed before any TEST number is computed. TEST is then scored once for all arms (descriptive for the non-picked); **TEST is a reused held-out**: it has been scored for E1, E1b, MASS_BUDGET, the naming studies, L0-L4, L1-fixed and the semantic arms, so a pass is evidence of non-regression, not of generalisation.

## Adoption (picked arm vs H0, TEST, VLM names, end-to-end kcal APE, paired category-bootstrap, 2000 resamples, seed 0, 95 % CI)

Adopt iff (a) the TEST end-to-end kcal APE median OR mean improves with the CI of (arm - H0) excluding 0 (upper bound < 0), AND (b) the other statistic is not significantly worse (CI lower bound > 0 on its difference is a failure). Mass APE is reported, not a criterion.

If adopted: `SETTINGS["name_hedge"]` default True, runtime sampling option with fallback to top-1, tests, full suites. If not: nothing in `SETTINGS` defaults changes; the code stays as an opt-in module.

## Not claimed in advance

Runtime needs N sampled answers (about 8x naming-call cost; the per-view answers are free in the production path); only MF3D single items; the dataset's kcal truth is its own FNDDS code (retrieval error, not measured calories); the sampling temperature and N are those of the stored run; the stored top-1 names are not reproducible in today's environment (`NAMING_RESULTS.md`, Amendment 1), so hedge candidates (this run's samples) and H0 (stored name) come from two different executions; per-object candidate sets may therefore not contain the stored name's neighbours in the same proportion.

## TUNE pick (written before any TEST number; `hedge_tune.md`, sensitivity `hedge_tune_all32.md`)

H0 reproduces the published L1 TUNE VLM rows (kcal/100 g 16.7 / 57.7, density 20.1 / 28.6, top-1 23.5, e2e kcal 30.3 / 61.7). With the primary 12-candidate sets no hedge arm beats H0 on TUNE end-to-end kcal APE median (H1 32.4, H2 34.4, H3 32.2, H4 32.4 vs 30.3); H1, H3, H4 tie within 0.5 and the rule's mean tie-break (lower mean; H1 63.6, H3 63.9, H4 63.4) gives **Pick = H4**. TEST is now scored once (all arms; adoption tested for H4 only; the all-32-sample sensitivity is scored descriptively, its TUNE-best arm H2 is not used for adoption).
