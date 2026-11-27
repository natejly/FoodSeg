# kcal_tail_v1: why predicted names give a 55.6 % mean kcal APE (oracle 39.5 %): NULL RESULT, nothing shipped

Script: `pipeline/eval/mf3d_kcal_tail.py` (`--decompose N`, `--json`). It rescores the saved naming_v2 crop_vote B/orbit outputs (item names + `mass_g`) with
the offline FNDDS lookup, CPU only, and reproduces the headline exactly (all non-bowl: oracle 27.5 / 39.5, predicted 29.3 / 55.6; table is median / mean kcal APE %).
Split as in the harness: categories (bowl pooled) sorted alphabetically, even = dev, odd = held-out. Pred and oracle share the same mass, so the gap
(pred APE - oracle APE) is purely the kcal/100 g of the name's FNDDS row; density (c) cannot contribute to it by construction (density only matters through the mass, identical in both).

## Decomposition, 30 worst dev gaps (`decompose_dev30.txt`, summed gap 4003 APE points; dev mean pred 68.2 vs oracle 43.0)
| cause | share of summed gap | examples (pred name -> row kcal/100 g vs oracle row) |
|---|---|---|
| (a) wrong name | 74 % | bell pepper -> "avocado" 160 vs 22 (gap 1200); melon -> "cheese" 368 vs 36 (878); shrimp -> "fried cashews"; tofu -> "cheesecake"; mashed potato -> "scrambled egg"; nugget -> "yellow cheese"; PB&J -> "toasted bread" |
| (b) right food, bad FNDDS row | 24 % | "crab legs" -> **Frog legs** 220 vs 83 (303); "red bell pepper" -> Peppers, red, **cooked** 50 vs 22 (x2); "macaroni and cheese" -> **Cheese**, American 368 vs 147; "spaghetti" -> **Spaghetti squash** 49 vs 158; "corn on the cob" -> **Ham sandwich on white** 187; "white / candy bar" -> ice-cream / frozen-yogurt bar |
| (c) density of the predicted name | 0 (by construction, see above) | |
| (d) generic fallback ("food", 126 kcal/100 g) | 2 % | nugget, applesauce |
(a/b is by synonym-aware token overlap of the predicted name with the category, so a few "b" are really loose names, e.g. "purple candy bar" for cereal bars.)
The mean is dominated by a handful of high-kcal-density wrong names on small objects (one avocado-for-pepper row is 1291 % APE, 18 % of the dev mean on its own);
that is a VLM naming error, not addressable in the lookup. The addressable part (b) is about a quarter.

## Candidate lookup changes (in `nutrition.py`, all principled, none MF3D-specific), tried and reverted
1. Connector words (and/or/with/on/in/of/the/a/from) ignored in the query, so "macaroni and cheese" no longer matches on "cheese" alone and "corn on the cob" no longer matches on "on".
2. Raw preferred over "cooked" when the query names no cooking verb (raw bonus 1.3 vs cooked 0.8; stays below the NFS bonus 1.5; "from raw" excluded because that marks a cooked row).
3. Phrase aliases: chocolate/candy bar -> chocolate candy, spaghetti/penne/linguine/fettuccine -> pasta, "crab legs" -> crab, "cob" a shape word.
Tried and dropped on dev: penalising meatless/imitation/dehydrated/concentrate rows (lasagna -> chicken/spinach row and "fried chicken" -> wing row moved the *oracle* mean +4 points: helps no tail case),
and exempting connectors in the row's own words (pulled composite dishes up: "chili" -> "Chili with beans, without meat", pork chop -> "stewed with vegetables").

| median / mean kcal APE % | dev, pred names | held-out, pred names | dev, oracle | held-out, oracle |
|---|---|---|---|---|
| current (before) | 31.4 / 68.2 | **26.6 / 44.1** | 29.5 / 43.0 | 26.4 / 36.3 |
| rules 1+2+3 | 28.3 / 62.2 | **28.0 / 45.0** | 29.5 / 43.0 | 26.4 / 36.3 |
| rule 1 only | 31.2 / 68.2 | 30.3 / 47.0 | | |
| rule 2 only | 31.4 / 66.3 | 26.6 / 44.1 | | |
| rule 3 only | 30.3 / 64.8 | 27.3 / 44.6 | | |
(oracle names are unaffected by 1+2+3.) Dev improves (mean -6, median -3), held-out gets slightly worse on both (median +1.4, mean +0.9).

Why: the held-out changes are all name errors where the old wrong row happened to be closer: "corn on the cob" for a corn dog / sausages (Ham sandwich 187 -> Corn, raw 86, gt 548 / 216 kcal), "yellow candy bar" for quickbread (323 -> 535, gt 198).
The lookups are better FNDDS matches for the names given, but the names are wrong, and kcal APE rewards the accident. Ship rule (held-out mean must improve, median must not worsen) is not met -> `nutrition.py` restored byte-for-byte
(re-run gives 29.3 / 55.6 and 27.5 / 39.5 again). N5K and real-scan checks were not run for the reverted code; on the candidate, kiwi 61 and sweet potato 86 kcal/100 g come from `nutrition_local.csv` exact rows and were unaffected.

## What would actually cut the tail
The tail is naming (74 %): a name vote that returns a low-confidence or high-kcal-density outlier name (avocado, cheese, cashews, cheesecake) on a small object. Options outside this task's scope (naming.py is frozen):
fall back to the generic row or shrink kcal/100 g when the multi-view name vote disagrees, or an energy-density sanity gate against the item's FNDDS-implied density vs volume-based mass. The lookup rules above are worth re-trying once names improve.
