# L1b adopted as the default (`SETTINGS["matching"] = "L1b"`)

2026-12-01, branch `nov-checkpoint`. Rules and adoption rule: `L1B_PREREG.md` (committed c7505cd6 before any scoring, plus one amendment, also before scoring). Code: `pipeline/foodscan/matching.py` (level L1b), `nutrition.fndds_ranked`, `pipeline/eval/food_matching_l1b.py`. Tables: `lookup_tune_l1b.md`, `lookup_test_l1b.md`, `l1b_n5k.md`, `l1b_changes.md`; N5k decomposition re-run `results/n5k_e2e/kcal/tune_decomp_l1b.json`. No GPU, no OpenAI, no cluster.

## The rules (general bug classes; no N5k name appears in the code)

| rule | what it does | class of bug it fixes |
|---|---|---|
| R1 | FNDDS entries containing meatless / imitation / substitute / vegetarian / vegan / mock / analog(ue) are not eligible unless the query contains one of those words | the NFS bonus made a substitute product the "plain" entry ("chicken" -> "Chicken, meatless, NFS"; "meatball", "quiche", "lasagna", "calzone") |
| R2 | for a single-ingredient query (no and / with / & / + / comma, at most 2 content tokens) entries containing a dish word (sandwich, souffle, casserole, pie, stew, soup, salad, pizza, burrito, taco, quesadilla, lasagna, quiche, wrap) not in the query are not eligible | a dish that merely contains the food ("squash" -> "Squash, winter, souffle", "sardines" -> "Sardine sandwich") |
| R3 | a function word (the, a, an, of, on, in, with, and, or, to, for, over, at, from) is never the head noun in the drop-trailing-words fallback | "corn on the cob" fell back to head "on" -> "Ham sandwich on white" |
| R4 | whole-name synonyms of common foods: bok choy / pak choi / pok choy / bok choi -> chinese cabbage, courgette -> zucchini, aubergine -> eggplant, coriander -> cilantro | no FNDDS word for the name |

R1 and R2 are filters with a fallback (nothing eligible: the unfiltered ranking is used). Amendment 1 (before scoring): R1 is off when the query itself contains an R1 word ("vegetarian chili" keeps its entry). L1b has the same rank as L1 (`RANK["L1b"] = 1`), so every L1 fix (alias re-singularisation, part words, density synonyms, onion rings, doughnut) is active. Density rows are unchanged.

## Benchmarks (L1b minus L1, 95 % paired category-bootstrap CI; TUNE first, TEST = the E1 held-out half, REUSED and no longer clean)

TUNE (139 objects, 132 scored):

| names | level | top-1 | top-5 | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|
| oracle | L1 | 26.5 | 51.5 | 2.6 / 11.4 | 16.8 / 22.6 |
| oracle | L1b | 26.5 | 50.8 | 2.6 / 11.6 | 16.8 / 22.6 |
| VLM | L1 | 23.5 | 30.3 | 16.7 / 57.7 | 20.1 / 28.6 |
| VLM | L1b | 23.5 | 30.3 | 13.2 / 55.5 | 20.1 / 28.6 |

Differences: oracle top-5 -0.8 [-6.7, +3.1], kcal median +0.0 [+0.0, +0.0]; VLM top-1 +0.0, top-5 +0.0 [-2.3, +2.2], kcal median -3.5 [-10.1, +2.8]; density +0.0 everywhere. Downstream (stored carved volume x name, VLM names): mass 20.7 / 35.7 both; kcal APE median 30.3 -> 29.8 (-0.45 [-4.91, +0.00]), mean 61.7 -> 65.7.

TEST (151 objects, 147 scored):

| names | level | top-1 | top-5 | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|---|
| oracle | L1 | 40.8 | 60.5 | 2.4 / 13.4 | 12.9 / 20.3 |
| oracle | L1b | 40.8 | 63.3 | 2.4 / 14.1 | 12.9 / 20.3 |
| VLM | L1 | 29.9 | 43.5 | 12.4 / 23.9 | 15.3 / 23.7 |
| VLM | L1b | 29.9 | 44.9 | 10.5 / 24.5 | 15.3 / 23.7 |

Differences: oracle top-5 +2.7 [+0.0, +7.9], kcal +0.0 [+0.0, +0.0]; VLM top-5 +1.4 [+0.0, +4.2], kcal median -1.9 [-5.4, +0.0]; top-1 and density +0.0 everywhere. Downstream: mass 19.6 / 30.4 both; kcal APE median 26.5 -> 27.1 (+0.63 [-0.47, +4.24]), mean 37.9 -> 38.4. Excluding the 38 alias-shaped categories: the same signs (VLM kcal median -1.2 [-5.9, +0.0], oracle top-5 +1.1 [+0.0, +3.4]).

N5k ingredient name -> kcal/g (external check, not gating; TEST half reused):

| half | n | L1 median / mean APE | L1b median / mean APE | diff median / mean [CI] |
|---|---|---|---|---|
| TUNE | 250 | 12.6 / 29.3 | 12.6 / 29.7 | +0.0 [-1.3, +1.7] / +0.5 [-0.3, +1.5] |
| TEST | 296 | 10.5 / 27.9 | 10.4 / 26.5 | -0.1 [-1.1, +0.9] / -1.3 [-5.4, +1.1] |

## Every name whose match changes (`l1b_changes.md`)

MF3D (oracle category strings and stored VLM names; 7 of 255 distinct names change):

| name | L1 | L1b |
|---|---|---|
| Lasagna / lasagna | Lasagna, meatless (130) | Lasagna, with chicken or turkey, and spinach (201) |
| Whole_Chicken (oracle) | Chicken, meatless, NFS (224) | Chicken, back (298) |
| corn on the cob (VLM, TUNE and TEST) | Ham sandwich on white (187) | Corn, raw (86) |
| fried chicken (VLM) | Chicken, meatless, breaded, fried (234) | Chicken, NS as to part, fried, coated, skin / coating eaten (251) |
| meatball (VLM) | Meatball, meatless (197) | Meatballs, Puerto Rican style (225) |
| quiche (VLM) | Spinach quiche, meatless (298) | Quiche with meat, poultry or fish (386) |

N5k ingredient names (16 of 546 change): bok choy none -> Cabbage, Chinese, raw (13); calzones meatless 389 -> with meat and cheese 343; chayote squash and squash "Squash, winter, souffle" 78 -> "Winter squash, raw" 26; chicken, grilled chicken, roast chicken "Chicken, meatless, NFS" 224 -> "Chicken, back" 298; corn on the cob "Ham sandwich on white" 187 -> "Corn, raw" 86; fried chicken meatless 234 -> 251; lasagna 130 -> 201; meatballs 197 -> 225; quiche 298 -> 386; sardines "Sardine sandwich" 234 -> "Fish, sardines, canned" 208; **mixed greens "Mixed salad greens, raw" 17 -> "Greens, NS as to form, cooked" 58 (worse; R2 rejects "salad")**; **pie crust "Pizza, cheese, stuffed crust" 274 -> "Breakfast bar, cereal crust with fruit filling, lowfat" 376 (both wrong; R2 rejects "pizza")**; **taco salad "Taco or tostada salad, meatless" 162 -> "Cabbage salad, NFS" 41 (worse; R1 removes the only taco-salad entry and the fallback does not fire because other entries pass)**. Against N5k truth (kcal/g): chicken 1.65 vs 2.24 -> 2.98 (worse), grilled chicken 2.26 vs 2.24 -> 2.98 (worse), roast chicken 2.24 -> 2.98 (worse), fried chicken 2.46 vs 2.34 -> 2.51 (better), meatballs 2.86 vs 1.97 -> 2.25 (better), quiche 3.71 vs 2.98 -> 3.86 (better), lasagna 1.35 vs 1.30 -> 2.01 (worse), corn on the cob 1.06 vs 1.87 -> 0.86 (better), bok choy 0.13 vs none (generic 1.4) -> 0.13 (better), squash 0.20 vs 0.78 -> 0.26 (better), sardines 2.03 vs 2.34 -> 2.08 (better).

## Decision: adopt

Rule (L1B_PREREG): no regression on MF3D with oracle and VLM names, TUNE and TEST, a regression being a worsening whose CI excludes 0. None exists: every CI contains 0 or touches 0 on the good side; the point estimates that worsen are oracle TUNE top-5 -0.8 (CI [-6.7, +3.1]), oracle kcal mean +0.2 TUNE / +0.7 TEST, downstream kcal TUNE mean 61.7 -> 65.7 and TEST median +0.6 (CI [-0.5, +4.2]); the improvements are VLM kcal medians (TUNE -3.5, TEST -1.9) and top-5 (TEST oracle +2.7, VLM +1.4). So the rule is met and L1b is the default. It is a correctness fix, not a significant benchmark win, like L1.

## What this does not show, honest

- "chicken" does not become right: it moves from the meatless entry to "Chicken, back" (298 kcal/100 g, a cut), which is further from N5k's 1.65 kcal/g than before (224). The better entry ("Chicken, NS as to part ...") loses on the scorer's qualifier-word penalty; changing the scorer is a different change and was not made. The three N5k chicken names get worse against their N5k values, while the fix is right in kind (a bare "chicken" is not a meat substitute).
- The R1 / R2 filters can remove the only entry that matched a dish name (taco salad) or pick a worse remaining entry (mixed greens, pie crust, lasagna); the MF3D lists show the same pattern for lasagna and Whole_Chicken (the MF3D Lasagna target code is a plain lasagna entry; we cannot tell which is nearer).
- MF3D kcal truth is the dataset's own FNDDS code, so MF3D kcal APE is retrieval agreement; the TEST half was reused; only 7 MF3D names change, so the benchmark has almost no power on this change. The N5k names are an external check, not a gate.
- The N5k decomposition's database floor (descriptive, `tune_decomp_l1b.json`, TUNE, 100 dishes, true names and masses through the L1b lookup) is 11.2 % median kcal APE vs 11.1 % at L1 (mean 23.2 vs 22.8, within 10 % 42 vs 41), so the 11 % floor does not move. Unmatched ingredient rows 43 -> 37 (bok choy and others), mass-weighted mean |log ratio| vs N5k 0.308 -> 0.293, median |log| 0.109 -> 0.105. The O1 rung (true names only for covered segments) rises 17.5 -> 19.7 median because of the chicken entry. The offenders by mass x error now begin with "chicken" (2.98 vs 1.65) and "fish" (2.38 vs 0.90), then "egg whites", "salmon".

## Wiring

`SETTINGS["matching"] = "L1b"` (`foodscan/main.py`), the GPT-assist candidate path now sets "L1b" instead of "L1" (`gpt_assist.py`), `tests/test_main_path.py` and `tests/test_matching_levels.py` expect "L1b" as the default. Unit tests, one block per rule, are `test_l1b_*` in `tests/test_matching_levels.py`. `matching.DEFAULT` stays "L0" for eval scripts. `matching.py` and `nutrition.py` are in `FINGERPRINT_SKIP`, so the plated stack's fingerprint is unaffected (the fingerprint test is part of the suite below).

## Tests

Full laptop suite, foreground-equivalent run (`cd pipeline && OMP_NUM_THREADS=4 python3 -m pytest tests -q`, run after the L1b change and the default switch): **536 passed, 31 skipped, 0 failed** (678 s), including the fingerprint test in `test_plated_stack.py`; server tests from the repo root (`python3 -m pytest server/tests -q`): **34 passed**. `tests/test_matching_levels.py` alone: 15 passed (5 new `test_l1b_*`: R1, R2, R3, R4, and L1 matches / density rows unchanged).
