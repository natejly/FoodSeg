# L1 adopted as the default (`SETTINGS["matching"] = "L1"`)

## Why, honestly

L1 corrects table mappings that were factually wrong: "french fries" resolved to FNDDS "French toast, NFS" (273 kcal/100 g, right entry 225), "potato chips" to plain potato (126, right 532), "tortilla chips" to "Tortilla, NFS", "lobster tail" to "Chicken, tail" (454, right 97), "crab legs" to "Frog legs", "pineapple ring" to "Onion flavored rings" (499, right 50), "donut" / "doughnut" to nothing, "onion rings" / "cheeseburger" / "vegetables" to the burrito or garlic density rows. These are bugs in the lookup (alias outputs not re-singularised, a wrong-direction alias, part words taken as the head noun, wrong-class synonyms), not tuned parameters, so the change is adopted as a correctness fix.

It did NOT meet the pre-registered adoption rule (`PREREG.md`: top-1 or density APE improving with a paired category-bootstrap CI excluding 0). Nothing in the benchmark is significant: TEST VLM-name top-1 29.9 -> 29.9, density APE 14.7 -> 15.3 (+0.6 [+0.0, +1.2]), kcal/100 g APE median 12.1 -> 12.4 (+0.3 [+0.0, +5.5]). The benchmark cannot value the fixes because the buggy names are rare in MF3D's 101 categories (and MF3D's kcal truth is the dataset's own FNDDS code). The decision rests on the mappings being wrong, not on a measured gain.

## Fixes made in this round (each with a unit test in `pipeline/tests/test_matching_levels.py`)

| name | L1 as frozen (RESULTS.md) | now |
|---|---|---|
| onion rings / onion ring | "Onions, raw" 38 kcal (part word "ring" stripped) | "Fried onion rings" 352 (name rewrite `matching.NAME_REWRITE`; density: no proxy, falls to the median) |
| corn stick | stripped to "corn" ("Corn, raw") | "Cornbread muffin, stick, round" 305 |
| donut / doughnut / donuts / glazed donut | no entry (L0 alias doughnut -> donut) | "Doughnut, NFS" 426 (`matching.ALIAS_L1`, donut -> doughnut) |

Searching the FNDDS table: 14 doughnut entries exist ("Doughnut, NFS", cake type, yeast type, jelly, ...); the generic query maps to NFS, which is what the FNDDS scorer prefers.

Also fixed while verifying (found, not planned): `nutrition.generic_per100g` (the flagged "food" fallback, an lru_cache over the density rows' FNDDS entries) was not cleared by `set_level`, so a benchmark run that scored L0 first and L1 second used L0's generic value for L1. TEST downstream numbers are unchanged; the TUNE L1 downstream kcal changes from the published 32.2 / 62.5 (median / mean) to 30.3 / 61.7.

Caveat on the corn-stick fix: in MF3D the category `Corn_Stick` is corn on the cob (dataset FNDDS code 75216111 "Corn, fresh, cooked"), so the old accidental match "corn stick -> corn" was right for those 3 TUNE objects and the fix makes them wrong (kcal/100 g APE 0 -> 255 %) with oracle names. The fix is right for the English phrase (a corn stick is a cornbread stick) and for VLM names ("corn on the cob" never goes through this path); it is wrong for the dataset's label. I followed the instruction to fix it and report the cost.

## Numbers with the fixed L1 (`lookup_tune_l1fixed.md`, `lookup_test_l1fixed.md`; L1 minus L0, 95 % category-bootstrap CI)

TEST (151 objects; 147 scored):

| names | top-1 | top-5 | kcal/100 g APE med / mean | density APE med / mean |
|---|---|---|---|---|
| VLM L0 / L1 | 29.9 / 29.9 | 42.2 / 43.5 | 12.1 / 28.3 and 12.4 / 23.9 | 14.7 / 23.8 and 15.3 / 23.7 |
| diff | +0.0 [+0.0, +0.0] | +1.4 [+0.0, +3.4] | +0.3 [+0.0, +5.5] (median) | +0.6 [+0.0, +1.2] |
| oracle L0 / L1 | 40.8 / 40.8 | 59.9 / 60.5 | 2.4 / 13.1 and 2.4 / 13.4 | 12.9 / 20.3 and 12.9 / 20.3 |
| diff | +0.0 | +0.7 [+0.0, +2.1] | +0.0 [+0.0, +2.3] | +0.0 [+0.0, +0.0] |

TUNE (139 objects; 132 scored): VLM top-1 22.7 -> 23.5, top-5 28.8 -> 30.3, kcal APE 19.4 / 51.4 -> 16.7 / 57.7, density APE 20.1 / 28.6 -> 20.1 / 28.6; oracle kcal APE 2.7 / 13.0 -> 2.6 / 11.4 (corn-stick rewrite reverted 2026-11-30, see note), density 16.8 / 23.1 -> 16.8 / 22.6.

Downstream MF3D (stored carved volume x name, E1 H0 conventions, VLM names):

| split | level | mass APE med / mean | kcal APE med / mean |
|---|---|---|---|
| TEST | L0 | 19.6 / 30.5 | 27.1 / 44.6 |
| TEST | L1 | 19.6 / 30.4 | 26.5 / 37.9 (median diff -0.63 [-4.13, +0.00]; mass diff +0.00 [+0.00, +1.74]) |
| TUNE | L0 | 20.7 / 35.8 | 32.2 / 65.0 |
| TUNE | L1 | 20.7 / 35.7 | 30.3 / 61.7 (median diff -1.95 [-5.37, +0.45]) |

So: TEST kcal mean 44.6 -> 37.9, median 27.1 -> 26.5 (neutral, CI contains 0), mass unchanged. No regression with VLM names on any metric; with oracle names TEST is flat (kcal mean +0.3), TUNE oracle kcal mean falls 13.0 -> 11.4 (after the corn-stick revert, note below). The alias-shaped-category sensitivity (38 categories removed) gives the same conclusion (TEST VLM: top-1 +0.0, density +0.0 [+0.0, +0.0], kcal median +0.0 [-1.9, +0.0]).

## What this does NOT show

- L1 is not shown to be better on the benchmark: the pre-registered rule is not met and the CIs contain 0.
- TEST has now been scored for L1 several times (RESULTS.md, this re-run after the three fixes, which did not change any TEST number: the new fixes touch no TEST name).
- Nothing about real plated food beyond MF3D single items and the audit's examples.
- `matching.DEFAULT` (module import default) stays "L0" so eval scripts that never call `set_level` reproduce the older tables; the app and `main.run_meal` call `set_level(SETTINGS["matching"])`, i.e. L1.

## Note 2026-11-30: corn-stick rewrite reverted

The "corn stick" -> "Cornbread muffin, stick, round" rewrite was reverted because it was wrong for the dataset's label: MF3D's Corn_Stick is corn on the cob (FNDDS 75216111), and the rewrite raised oracle kcal APE on those 3 TUNE objects from 0 to 255 %. "corn stick" again resolves to "Corn, raw". The onion-ring and doughnut fixes are kept. `lookup_tune_l1fixed.md` was regenerated (L0,L1 on TUNE): L1 oracle kcal APE is now 2.6 / 11.4 (was 2.9 / 17.2 with the rewrite; L0 2.7 / 13.0). The caveat paragraph and the Corn_Stick row of the fix table above describe the reverted state. VLM rows and `lookup_test_l1fixed.md` are unchanged (no VLM name goes through the rewrite, TEST has no corn-stick items; TEST not re-scored).
