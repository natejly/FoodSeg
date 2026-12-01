# Semantic retrieval for FNDDS name matching: NOT ADOPTED

Pre-registered in `SEMANTIC_PREREG.md` (committed before any scoring; the TUNE pick was committed before any TEST number). Model: `all-MiniLM-L6-v2`, CPU, FNDDS embeddings precomputed once. Code: `pipeline/foodscan/semantic_match.py`, `pipeline/eval/food_matching_semantic.py`; tables `semantic_tune.md`, `semantic_test.md`; per-object rows `semantic_runs/`. Opt-in only: nothing in `SETTINGS`, `LEVELS` or the runtime dependencies changed (the module is not imported by the pipeline).

Arms: S-a L1 lexical (baseline); S-b pure embedding top-1; S-c = L1 exact/alias hits first, embedding for the rest; S-d = S-c + fixed rule rerank (head-noun match +0.10, cooked-vs-raw state +/-0.05, NFS/baby/formula -0.10, over the embedding top-10).

## TUNE (MF3D 132 scored objects; N5k 250 ingredients) and pick

| names | arm | top-1 % | top-5 % | kcal/100 g APE med / mean |
|---|---|---|---|---|
| oracle | S-a | 26.5 | 51.5 | 2.6 / 11.4 |
| oracle | S-b | 14.4 | 44.7 | 15.6 / 99.9 |
| oracle | S-c | 28.8 | 50.8 | 3.0 / 25.0 |
| oracle | S-d | 28.0 | 50.8 | 3.0 / 15.9 |
| VLM | S-a | 23.5 | 30.3 | 16.7 / 57.7 |
| VLM | S-b | 10.6 | 30.3 | 32.4 / 128.8 |
| VLM | S-c | 25.0 | 33.3 | 18.4 / 63.6 |
| VLM | S-d | 24.2 | 31.8 | 15.9 / 62.6 |
| N5k kcal/g APE med / mean | S-a, S-b, S-c, S-d | | | 12.6 / 29.3, 20.5 / 85.1, 13.1 / 55.0, 13.0 / 48.2 |

S-b excluded by the guards (oracle +13.0, N5k +7.9 points). S-d has the lowest VLM-name median among the survivors: pick = S-d.

## TEST: MF3D (147 objects, reused held-out) and N5k (296 ingredients, primary held-out, also reused)

| names | arm | top-1 % | top-5 % | kcal/100 g APE med / mean |
|---|---|---|---|---|
| oracle | S-a | 40.8 | 60.5 | 2.4 / 13.4 |
| oracle | S-b | 25.2 | 61.2 | 6.9 / 65.7 |
| oracle | S-c | 40.8 | 63.9 | 3.3 / 13.5 |
| oracle | S-d | 38.8 | 63.3 | 3.3 / 13.9 |
| VLM | S-a | 29.9 | 43.5 | 12.4 / 23.9 |
| VLM | S-b | 16.3 | 42.2 | 15.0 / 67.1 |
| VLM | S-c | 30.6 | 46.9 | 8.7 / 27.8 |
| VLM | S-d | 29.3 | 43.5 | 12.1 / 28.5 |
| N5k APE med / mean | S-a | | | 10.5 / 27.9 |
| N5k | S-b / S-c / S-d | | | 12.7 / 54.3, 11.7 / 46.0, 11.3 / 42.3 |

Paired difference vs S-a (category / head-noun cluster bootstrap, 95 % CI; points):

| set | arm | top-1 | kcal/100 g APE median | kcal/100 g APE mean |
|---|---|---|---|---|
| VLM names | S-d | -0.7 [-5.3, +4.0] | -0.3 [-4.6, +4.2] | +4.5 [-3.0, +17.2] |
| VLM names | S-c | +0.7 [-4.2, +6.2] | -3.7 [-8.9, +3.3] | +3.9 [-4.1, +17.0] |
| oracle names | S-d | -2.0 [-9.3, +4.9] | +0.9 [-3.1, +5.2] | +0.5 [-3.7, +3.7] |
| N5k | S-d | | +0.8 [-0.6, +2.4] | +14.5 [+0.4, +36.7] |
| N5k | S-c | | +1.2 [-0.3, +3.0] | +18.1 [+2.5, +40.7] |
| N5k | S-b | | +2.2 [+0.0, +5.4] | +26.4 [+8.0, +51.1] |

38 alias-shaped categories removed (87 objects), VLM names, S-d: top-1 -3.4 [-9.2, +2.3], kcal median +0.0 [-4.9, +6.5]; S-c kcal median -2.4 [-11.6, +7.7]. Top-5 recall with VLM names: S-a 43.5, S-c 46.9, S-d 43.5 (the 43 % did not move).

## Adoption decision: NOT ADOPTED

1. VLM-name kcal/100 g APE median: S-d -0.3 [-4.6, +4.2], top-1 -0.7 [-5.3, +4.0]: neither CI excludes 0. Fails.
2. Oracle names: no significant regression (S-d top-1 -2.0 [-9.3, +4.9], kcal median +0.9 [-3.1, +5.2]). Passes.
3. N5k TEST: S-d +0.8 points of median APE (limit +0.5) and the mean worsens significantly (+14.5 [+0.4, +36.7]). Fails.

S-c has the best TEST VLM-name median (8.7 vs 12.4, -3.7 [-8.9, +3.3], also n.s.) but it was not the TUNE pick, and on TUNE it was worse than S-a (+1.7). That is the kind of result a TEST half used this often can produce by chance; it is not a finding. The downstream MF3D end-to-end re-run was not done (no adoption); the L1 reference is TEST kcal median / mean 26.5 / 37.9 (ADOPTED_L1.md).

## Where it helps and where it hurts (TEST, per-object differences vs S-a)

Helps (embedding finds the wording FNDDS uses): "grilled salmon" -> "Fish, salmon, grilled" (kcal APE 77 % -> 0; L1 picked "Lomi salmon"), "salmon grill" likewise, "macaroni salad" -> "...made with creamy dressing" (50 % -> 6 %), "fried egg" -> "Egg, whole, fried with oil" (11 % -> 0), "beans" -> "Baked beans" (80 % -> 0, S-b only), N5k "corn on the cob" -> "Corn, cooked" (76 % -> 12), "alcohol" -> "Beer" (35 % -> 0).

Hurts:
- S-b alone drops exact names: "tomato" -> "Fried green tomatoes" (kcal APE 980 %), "cauliflower" -> "Fried cauliflower" (772 %). Cosine is high for any description containing the word and ties are broken by trailing words; this is why S-b is far worse (top-1 -13.6 [-24.8, -2.8] with VLM names, significant).
- Adjective-decorated names escape the exact branch and then meet the cooked prior: "yellow cauliflower" -> "Fried cauliflower" (0 % -> 772 %). The state rule (cooked preferred) is wrong for foods eaten raw.
- Head-noun sense errors: "pork chop" -> "Pork sandwich" (oracle), "grilled pork chop" -> "Shrimp, grilled" (the "grilled" token outweighs the noun), "quiche" -> "Cheese quiche, meatless", N5k "green onions" -> "Onions, green, cooked" (0 % -> 97 %), "smoothies" -> "Vegetable smoothie", "omelets" -> "Other vegetables as ingredient in omelet".
- "breaded fish" -> "Fish, cod, baked or broiled" instead of "Fish, NFS" (the NFS penalty removes the generic average that is often the best kcal guess).
Net: the semantic arms fix a handful of vocabulary mismatches and break an equal number of exact or near-exact names; the mean APE gets worse (N5k, MF3D mean) because the occasional wrong entry is a 5-10x kcal error.

## What this does NOT show

- Not that semantic retrieval cannot help: one small general-purpose model (MiniLM), one fixed set of rerank weights chosen in advance, no food-specific embedding model, no fine-tuning (zero-shot only by constraint), no LLM rerank beyond V2.
- Not a calories result: MF3D truth is the dataset's own FNDDS code (retrieval, not measured kcal); N5k truth is USDA-SR-derived ingredient cal/g.
- MF3D TEST is a reused held-out (scored many times before); N5k TEST is the primary held-out check but both halves were printed during the earlier development and the lexical baselines were re-run before this study. The S-c TEST gain is a post hoc observation on a reused half.
- The oracle-vs-VLM gap (2.4 vs 12 %) is mainly wrong names (the VLM says "yellow cauliflower", "sliced eggplant" for a Clif bar), which retrieval cannot repair; top-5 recall with VLM names stayed at 43.5 %.
- Nothing on plated or real photos; no downstream end-to-end number for the new arms (not adopted).
- A hybrid that routes only low-confidence, non-exact queries (e.g. by embedding margin) was not tried; it would need a new pre-registration and a fresh held-out half.
