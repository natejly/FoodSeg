# Semantic-retrieval pre-registration (FNDDS name matching with a small public embedding model)

Written 2026-11-30 on branch `nov-checkpoint`, committed BEFORE any semantic arm is scored. v5, v6, v7 are not used. Extends `PREREG.md`; same benchmark harness (`pipeline/eval/food_matching.py`), same key lists (`tune_keys.txt`, `test_keys.txt`), same N5k ingredient file and split.

Motivation: with VLM names the matched FNDDS entry's kcal/100 g APE is ~12 % (TEST median, L1) against 2.4 % with oracle names, and FNDDS top-5 recall is ~43 % (60 % oracle). `PREREG.md` s.3 could not test semantic retrieval (no embedding model was installed; the idf lexical arm L2 lost). This round installs one.

Only exposure before this commit: while checking that the N5k ingredient split code reproduces the published L0/L1 medians (12.6/10.6, 12.5/10.6 here) I ran the L0 and L1 lexical baseline on both N5k halves. No semantic arm has been run on any split.

## Constraints

Zero-shot: no per-user data, no tuned weights from any user. CPU only (`OMP_NUM_THREADS=4`). One public model, fixed now: `sentence-transformers/all-MiniLM-L6-v2` (22 M parameters, 384-d, cosine), installed in a scratch venv (`venv_emb`); only the model download touches the network, no project data leaves the machine. No model alternatives are tried. FNDDS descriptions (5625 entries of `data/fndds/fndds_2019_2020_per100g.csv`) are embedded once; the query is the L1-normalised name (`matching.strip_parts`, i.e. part words stripped, onion-ring rewrite; no other change).

## Arms (all rules fixed here; no weight is fitted)

Notation: q = normalised query name, E(.) = unit-normalised embedding, cos = dot product, L1 = the current lexical matcher (`nutrition.fndds_ranked` at level L1). A generic name (`naming.GENERIC`) is "no retrieval" in every arm, as in the harness.

- **S-a**: L1 lexical, top-1 / top-5 of `fndds_ranked` (baseline; identical to the numbers in ADOPTED_L1.md).
- **S-b**: pure embedding: rank all FNDDS entries by cos(E(q), E(description)); top-1 and top-5.
- **S-c**: hybrid. If L1's top-1 is an *exact/alias hit* (the set of head tokens of the FNDDS description, i.e. the words before the first comma, equals the set of query tokens after alias mapping, singularisation and shape-word removal - the `hs == qs` case of the scorer) return L1's ranking (top-5 = L1 top-5). Otherwise (no hit, or a partial hit) return the S-b ranking.
- **S-d**: S-c, where the embedding branch is reranked. Candidates = embedding top-10; score = cos + 0.10 * H + 0.05 * T - 0.10 * N, then top-5 by score:
  - H = 1 if the last token of the description's first comma segment (singularised) equals the last token of q (head noun agreement), else 0;
  - T = state preference: preferred state is *raw* if q contains "raw" or "fresh", otherwise *cooked/prepared*. T = +1 if the description carries the preferred state word (raw; or one of cooked, boiled, baked, roasted, steamed, fried, grilled, toasted, sauteed, scrambled, poached, broiled, braised, prepared), T = -1 if it carries only the opposing state, 0 if it carries none;
  - N = 1 if the description contains the token NFS or NS (not further specified), or baby / infant / toddler / formula, unless q contains that word; else 0.
  The exact/alias branch is not reranked.

## Benchmarks and splits (as in PREREG.md; nothing new except the arm list)

1. **MF3D** FNDDS-code retrieval, oracle names and stored VLM names (Qwen3-VL-8B crop-vote), TUNE = 132 scored objects, TEST = 147. Endpoints per name condition: top-1 and top-5 code accuracy, kcal/100 g APE (median and mean) of the chosen top-1 entry against the target code's kcal. **TEST is reported as a "reused held-out"**: it was scored for E1, E1b, MASS_BUDGET, the naming studies, L0-L4 and L1-fixed; it cannot confirm anything on its own.
2. **Nutrition5k ingredient names -> kcal/g** (551 ingredients, truth = N5k `cal/g`, independent of FNDDS; groups = crc32 parity of the ingredient's last token, TUNE even / TEST odd). Pipeline path: `nutrition_local.csv` exact/contained hit first (identical in every arm), else the arm's FNDDS retrieval; endpoint = kcal/g APE of the matched entry (median, mean). No FNDDS code truth exists, so top-1 / top-5 are n/a. **N5k TEST is the primary held-out check, with the disclosure that it is also reused**: both N5k halves were printed during the PREREG.md development (see RESULTS.md, Deviations 1) and the L0 / L1 baseline was run again for the split check above; the semantic arms have not seen it.
3. Sensitivity for MF3D TEST: drop the 38 alias-shaped categories (`alias_shaped_categories.txt`).

Paired cluster bootstrap (2000 resamples, seed 0) of arm minus S-a, clusters = MF3D category / N5k head noun; 95 % percentile CI. Top-1 / top-5 in points, APE as difference of medians (negative is better).

## Selection on TUNE, then adoption on TEST

**Pick (TUNE only, fixed now):** among S-b, S-c, S-d, exclude an arm whose TUNE oracle-name kcal/100 g APE median is worse than S-a by more than 1.0 point, or whose N5k TUNE kcal/g APE median is worse by more than 1.0 point. Of the rest take the lowest TUNE VLM-name kcal/100 g APE median; a difference under 0.5 points is a tie broken by higher TUNE VLM top-1, then by the simpler arm (b < c < d). If none survives, S-a stays and TEST is still reported for all arms (descriptively). TUNE results and the pick are written and committed before any TEST number is computed.

**Adoption (picked arm vs S-a, TEST):**
1. TEST VLM-name kcal/100 g APE median improves (CI of the difference excluding 0, upper bound < 0) OR TEST VLM-name top-1 improves (CI lower bound > 0);
2. no significant regression with oracle names: neither oracle top-1 (CI upper bound < 0) nor oracle kcal APE median (CI lower bound > 0) is significantly worse;
3. N5k TEST kcal/g APE median not worse: point difference <= +0.5 points and the CI lower bound <= 0 (i.e. not a significant loss).
All three must hold. The primary held-out check is item 3 plus item 2 on N5k; MF3D TEST item 1 is labelled reused. A pass on a reused held-out is evidence of non-regression, not of generalisation.

Adoption means: matching level `L2s` set as `SETTINGS["matching"]` default; the embedding index is a precomputed file in `data/fndds/` (5625 x 384 float16, `.npz`), the model is optional (lazy import; if the model or `sentence_transformers` is absent, or the query cannot be embedded, the level falls back to L1 lexical, logged once); tests; full laptop and server suites; downstream MF3D end-to-end kcal with VLM names before and after (`food_matching_report` conventions, `e1.price`). If not adopted, the code stays as an opt-in module and nothing in `SETTINGS` changes.

## Not claimed in advance

MF3D kcal truth is the dataset's own FNDDS code (retrieval, not calories); the descriptive-only arms (S-b alone) are expected to lose on exact names like "apple"; MiniLM was trained on general sentence pairs, not food ontology, so "chicken" vs "chicken breast" behaviour is empirical; the model is a single fixed choice (no bge-small comparison); no plated or real-photo names are tested; the VLM names are the ones stored for the Qwen3-VL-8B naming run.

## TUNE pick (written before any TEST number; `semantic_tune.md`)

Pure embedding S-b is excluded by both guards (TUNE oracle kcal/100 g APE median +13.0, N5k TUNE +7.9 points vs S-a). S-c and S-d pass (oracle +0.4, +0.4; N5k +0.4, +0.4). Lowest TUNE VLM-name kcal/100 g APE median: S-d 15.9 (S-c 18.4, S-a 16.7; difference over 0.5). **Pick = S-d.** TEST is now scored once for all arms (S-b..S-d descriptively); adoption is tested for S-d only.
