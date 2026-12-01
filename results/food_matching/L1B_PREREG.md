# L1b: generic food-lookup bug classes, pre-registration

Written 2026-12-01 on branch `nov-checkpoint`, committed BEFORE any L1b scoring. Parents: `ADOPTED_L1.md`, `PREREG.md`, `results/n5k_e2e/KCAL.md` (decomposition, term (a)). Code to be committed after this file: `pipeline/foodscan/matching.py` / `nutrition.py` (level `L1b`, opt-in until adopted), `pipeline/eval/food_matching_l1b.py`.

## Provenance and no-fitting statement (disclosed)

Three failures were seen in the N5k database-floor diagnosis: "chicken" -> "Chicken, meatless, NFS", "corn on the cob" -> "Ham sandwich on white", "bok choy" -> no match. I traced their causes in the matcher (the NFS bonus lets a meatless substitute win; the head-noun fallback drops trailing words until the "head" is the preposition "on", which matches "... sandwich on white"; no FNDDS word for bok choy). The rules below are the bug CLASSES those causes belong to, written as general rules over FNDDS vocabulary and English function words. No rule names an N5k ingredient. Nothing is tuned: word lists are fixed here, and I did not run L1b on any split before writing this file (I did print the L1 top-3 FNDDS rows of the three names above, and of "egg whites", "squash", "fish", "carrot", "tomatoes", to see the failure mechanisms). The one exception to "class, not name" is rule R4, a small synonym table of common foods, listed in full below.

## Rules (level L1b = L1 + R1..R4, all in the FNDDS lexical path `nutrition.fndds_ranked`; density rows unchanged)

- **R1 substitute / negation entries.** An FNDDS entry whose description contains a word of {meatless, imitation, substitute, vegetarian, vegan, mock, analog, analogue} is not eligible unless the query contains any word of that list (amended before any scoring, see Amendment: "vegetarian chili" must keep "Vegetarian chili, made with meat substitute"). ("chicken" must not return "Chicken, meatless"; "egg" not "Egg substitute, omelet".)
- **R2 composite-dish entries for a single-ingredient query.** An entry whose description (head or qualifier) contains a dish word of {sandwich, souffle, casserole, pie, stew, soup, salad, pizza, burrito, taco, quesadilla, lasagna, quiche, wrap} is not eligible unless the query contains that word. Applies only when the query is a single ingredient: no connector word (and, with, &, +, comma) in the name and at most 2 content tokens after dropping function words and shape / state words.
- **R3 function words are never the head noun.** In the head-noun fallback loop (drop trailing words until some FNDDS entry contains the last remaining word) a candidate head that is a function word of {the, a, an, of, on, in, with, and, or, to, for, over, at, from} is skipped, so "corn on the cob" falls back to "corn", not to "on".
- **R4 common-food synonym table** (a whole-name alias applied before tokenising, with a direct FNDDS counterpart that I verified exists by looking at FNDDS, not at any benchmark): bok choy / pak choi / pok choy / bok choi -> chinese cabbage ("Cabbage, Chinese, raw"); courgette -> zucchini; aubergine -> eggplant ("Eggplant, raw"); coriander -> cilantro ("Cilantro, raw"). Singular / plural handling stays the existing `_sing` head-noun mechanism.
- **Safety.** R1 and R2 are filters with a fallback: at each fallback step, if every candidate is filtered out, the unfiltered ranking is used (a food that exists only as a dish, or only as a substitute, still resolves).
- Not changed: the scorer weights, the density table, the part-word strip, L1's own fixes. Residual failures after these rules (for example "chicken" resolving to a specific cut instead of the "NS as to part" entry, "egg whites", "fish") are reported, not fixed.

## Amendment 1 (2026-12-01, before any scoring; one hand check of 14 names, none of them from a benchmark, showed that the literal R1 rejected "Vegetarian chili, made with meat substitute" for the query "vegetarian chili", because the word "substitute" was not in the query)

R1 is switched off for a query that contains any word of the R1 list; otherwise unchanged. Same hand check also showed, as expected consequences and left as is: "chicken" -> "Chicken, back" (a part-specific entry, 298 kcal; the meatless entry was 224; the NS-as-to-part entries lose on the qualifier-word penalty; NOT fixed here, reported), "courgettes" -> "Zucchini, pickled" (same as "zucchini" before), "ham sandwich" -> "Ham biscuit sandwich" (R2 rejects the "wrap" entry; a query naming a dish is a single ingredient by the token-count rule; neutral by construction, will show in the change list).

## Evaluation (all existing benchmarks; the new code is `eval/food_matching_l1b.py` plus the unchanged `eval.food_matching_report`)

1. **MF3D TUNE (139 objects, 132 scored) first**, then **MF3D TEST (151, 147 scored): the held-out half REUSED**, already scored for L0 / L1 many times; it is no longer clean, and the 38 alias-shaped sensitivity is reported with it. Oracle names and stored VLM names, `python -m eval.food_matching_report tune|test --levels L1,L1b --base L1` (top-1, top-5, kcal/100 g APE, density APE, downstream MF3D mass / kcal APE with stored carved volumes). Paired category-bootstrap CI (2000 resamples) of L1b minus L1.
2. **N5k ingredient benchmark (c1) as external check**, same definition as `RESULTS.md` / `SEMANTIC.md` (551 ingredients, TUNE / TEST by head-noun hash parity, truth = N5k cal/g): median / mean APE, paired difference vs L1. Reported, not gating.
3. **Every name whose FNDDS match or density row changes (L1 -> L1b) is listed**, for the MF3D oracle and VLM names (all 290 objects) and for the 551 N5k ingredient names, with old and new entry and kcal/100 g.
4. Descriptive only: the N5k TUNE decomposition's database floor (true names + true masses through the lookup, `n5k_kcal decomp`, level L1b, local TUNE data) vs the published L1 11.1 % (`KCAL.md`), and the mass-weighted offender list.

## Adoption rule (matches ADOPTED_L1)

Adopt L1b as the default level (`SETTINGS["matching"] = "L1b"`) iff, on MF3D, with oracle names AND with VLM names, on TUNE and TEST, there is no regression: none of top-1, top-5, kcal/100 g APE median, density APE median, downstream mass APE median or downstream kcal APE median worsens by more than the existing paired-bootstrap noise (a difference whose 95 % CI excludes 0 on the bad side counts as a regression; a point-estimate worsening with a CI containing 0 is reported and does not block). The N5k ingredient benchmark is reported next to it and does not gate. A significant gain is not required (L1 was adopted as a correctness fix on the same basis). If a regression is found it is reported and L1b is not adopted; no rule is then edited and re-scored (the list above is the only L1b).

## Reference (L1, unchanged, from `lookup_tune_l1fixed.md` / `lookup_test_l1fixed.md`)

| split | names | n | top-1 % | top-5 % | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|---|
| TUNE | oracle | 132 | 26.5 | 51.5 | 2.6 / 11.4 | 16.8 / 22.6 |
| TUNE | VLM | 132 | 23.5 | 30.3 | 16.7 / 57.7 | 20.1 / 28.6 |
| TEST | oracle | 147 | 40.8 | 60.5 | 2.4 / 13.4 | 12.9 / 20.3 |
| TEST | VLM | 147 | 29.9 | 43.5 | 12.4 / 23.9 | 15.3 / 23.7 |

N5k ingredients (c1), L1 median APE 12.8 (TUNE) / 10.5 (TEST). N5k decomposition database floor at L1: 11.1 % median (TUNE, 100 dishes).
