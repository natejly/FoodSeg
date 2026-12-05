# NAME_JUDGE: is the predicted name the same food as the true name?

Track MAIN/namejudge. Tool `pipeline/eval/name_judge.py`, tests `pipeline/tests/test_name_judge.py`, files `results/namejudge/`. Local only (no cluster).

The registered naming metric (right name on the right item, `pipeline/eval/cropname_core.py`) has two levels: **exact** (the same string after `norm_name`) and **price** (exact, or the same nutrition-table row, or kcal per gram and density both within 15 %). The owner finds this too hard on the system: "gyoza" called "dumpling" or "potstickers" counts as wrong at the exact level, and so does "french fries" for "french fry" (`norm_name` makes it "french frie"). He asked for (a) a quick OpenAI model that decides whether two names are the same food, and (b) whether text semantic similarity could decide it instead. This document builds both, measures them against each other, and reports the naming accuracy of the arms at the new levels next to the registered ones. The registered levels stay exactly as they are: the sealed test (`docs/CONFIRM_RESULTS.md`) was scored with them under a pre-registration.

## 0. Declared before any real pair was judged

Written 2026-12-04 20:20 CST and committed BEFORE the first API call on a control pair or a real pair. The only API calls made earlier are the capability probes on five dummy pairs (none is a control or a project pair): `results/namejudge/api_probe.txt` (the script is `name_judge.py probe`; four earlier successful probe calls of the same kind, run from a scratch script, are booked in the ledger as `probe-early`). Everything below is fixed; a change after this commit is a dated amendment at the end of this section, never an edit.

### 0.1 Status of the numbers

* Every number computed on the sealed rows (`results/confirm/main`, 285 plates) with the new levels is **exploratory, post hoc, not pre-registered**, and is labelled so in every table and sentence. The registered M9 numbers stand.
* The validation rows (95 plates, `results/frozen/val`) and the older development rows (21 plates, `results/frozen/dev`) are development data: reported without that label, but nothing here is tuned on them; no threshold, prompt or rule is changed after seeing a result.
* Plates only (owner's scope rule of 2026-12-03): all three sets are plate scenes.

### 0.2 Pairs

* A **pair** is an ordered (reference, predicted) name pair. Reference = the true name of a scored item (what the food really is), predicted = the name the system gave it.
* Names are shown to the judge in **judge form**: ASCII, lower case, `_` and `-` to a space, punctuation dropped (apostrophes inside a word kept), whitespace collapsed. They are NOT singularised: `norm_name` garbles names ("french fries" becomes "french frie", "asparagus" "asparagu", "cake made with glutinous rice" "glutinou rice"), and the judge must see real words. The exact level in every table is still the scorer's own column (`norm_name`).
* `name_judge.py pairs` collects the unique ordered pairs in judge form from (i) every FOUND row of every arm (BASE, CAP, SEG, FROZEN1, NAM8 and the diagnostics GTM_T0, GTM_T2, ORN_T0, ORN_T2) of `results/confirm/main/rows_items.csv`, `results/frozen/val/rows_items.csv`, `results/frozen/dev/rows_items.csv`, and (ii) the pairs (true name, candidate) of every `a5_candidates.csv` found locally (`results/frozen/val`, `results/frozen/dev`). Pairs whose two judge forms are identical are not judged (trivially the same food). Result: 1911 unique ordered pairs (1895 of them not exact under `norm_name`, 16 exact: plural or case variants), 642 distinct names (`results/namejudge/pairs.tsv`; a pair's id is the first 10 hex digits of sha1 of "reference TAB predicted").
* A missed item (found = 0) has no predicted name and stays wrong at every level, as in the registered metric.

### 0.3 The rubric and the request

The rubric is the planner's text, used verbatim, with no example from the project data:

```
You compare food names. Each pair has a REFERENCE name (what the food really is) and a PREDICTED name (what a system called it). Decide how the PREDICTED name relates to the REFERENCE food. Use exactly one label.
same: both names denote the same food. A cook or shopper would treat them as interchangeable: synonyms, regional or foreign-language names for the same thing, spelling or word-order variants, singular and plural.
narrower: the predicted name is a more specific kind, cut, variety or preparation of the reference food and is compatible with it (reference 'rice', predicted 'brown rice').
broader: the predicted name is less specific but is still a food-level or dish-level name that correctly covers the reference food; a person looking at the food would accept it as a correct, vaguer name (reference 'spaghetti', predicted 'pasta').
group: the predicted name is only a food group, course or occasion word that says almost nothing about which food it is (vegetable, fruit, meat, snack, dessert, side dish, food).
different: anything else: another food, even one that looks alike, is in the same family or has similar nutrition (reference 'apple', predicted 'pear').
Rules. Judge the names only, by their ordinary culinary meaning. Preparation counts: if both names state a preparation and the two conflict (fried against raw, boiled against baked), answer different; if only one of them states a preparation, answer narrower or broader. Similar calories do not make two foods the same. If unsure between same and different, answer different. If unsure between broader and group, answer group.
```

* Instructions sent = the rubric, a blank line, and the format note: "Answer with JSON only: one object per pair id with the fields id, relation (same, narrower, broader, group or different) and confidence (high, medium or low)." The **rubric hash** stored with every verdict is the first 12 hex digits of the sha256 of that instruction string: `ec7c60256a6b`. Verdict lines with another hash are ignored by `score`.
* User message: the line `Pairs:`, then one JSON line per pair `{"id": 1, "reference": "eggplant", "predicted": "aubergine"}` (ids 1..k within the request), then `Judge each of the k pair ids once.` Nothing else is sent: no path, scene id, project name, arm or personal data.
* Output: strict JSON schema, `{"judgments": [{"id": int, "relation": one of the five, "confidence": "high" | "medium" | "low"}]}`; the confidence is recorded and reported but never changes a verdict or a level.
* About 25 pairs per request (the fewest requests of at most 25, sizes as equal as possible; 42 controls -> 21 + 21; 1911 pairs -> 77 requests of 24 or 25), pairs sorted, then shuffled with `numpy.random.default_rng(seed).permutation`, one seed per run (0.6).
* Model settings: Responses API through the existing backend (`pipeline/tools/kcalpath_llm.py`: `OpenAIResponsesBackend`, request cache keyed by the sha256 of the canonical request, key redaction, spend ledger). **Temperature**: none of the three models accepts one (HTTP 400 "Unsupported parameter: 'temperature' is not supported with this model", `api_probe.txt`), so none is sent; the variance control is the reasoning effort, fixed at **low** for every judge and every run (accepted by all three; `minimal` is accepted by none; `none` is not accepted by gpt-6.2-sol). `store` false, `max_output_tokens` 16000.
* Pairs the model leaves unanswered, answers twice or answers outside the schema are asked again (shuffled differently, at most two more rounds). A pair still without a verdict after that is reported and the run is not recorded as a judge; nothing is ever defaulted.

### 0.4 Derived levels

For an item row with reference r and predicted p (judge forms), `exact` and `price` are the scorer's columns, and

* `judge_same` = exact OR J1 relation(r, p) = same
* `judge_ok` = exact OR J1 relation(r, p) in {same, narrower, broader}
* sensitivity: `J2 same`, `J2 ok` (the same with J2's verdicts) and `both judges ok` = exact OR (J1 ok AND J2 ok).

exact implies judge_same implies judge_ok. price is not nested with the judge levels (exact implies price; a row can be priced right and judged a different food, or accepted by the judge and priced wrong). Items with identical judge forms are `same`. A missed item is 0 at every level.

### 0.5 Models, prices, spend

* Models (all listed by the API on 2026-12-04, `api_probe.txt`): gpt-6-luna, gpt-6.1-terra, gpt-6.2-sol, in that order of cost. Prices, USD per 1M tokens in / cached in / out, from https://developers.openai.com/api/docs/pricing (fetched 2026-12-04; unchanged from the 2026-12-02 record in `docs/KCAL_PATHS.md`): luna 0.10 / 0.01 / 0.50, terra 1.00 / 0.05 / 5.00, sol 2.00 / 0.10 / 10.00; embeddings text-embedding-3-small 0.02 per 1M input tokens.
* **Cap for this track: 6 USD.** Before every batch run the tool estimates the cost (input tokens = text length / 3.2, output tokens per pair = the track's measured mean for that model, 150 before any measurement, times 1.5) and refuses to send if the track total so far plus the estimate would pass 6 USD. The ledger is `/home/nate/data/foodseg_main/namejudge/llm_cache/ledger.jsonl` (same format as the project's kcalpath ledger), the record `/home/nate/data/foodseg_main/namejudge/spend.json` (track total and project total = the earlier record 4.851393 USD of `tmp_keep/kcalpath/spend.json` + this track). Raw request cache: `/home/nate/data/foodseg_main/namejudge/llm_cache/` (outside the repo).
* Key: read at run time from `/home/nate/Desktop/openai.env` into process memory only (the environment is ignored on purpose); never printed, written to any file, log, cache, commit or command line; exception text is scrubbed (the API's masked-key error text included); nothing is copied to the cluster; this machine only.

### 0.6 Judges, controls, order of runs

**Controls first** (known answers chosen by the planner, none from the project data). reference -> predicted, expected label:

| expected | pairs |
|---|---|
| same (12) | eggplant -> aubergine; zucchini -> courgette; chickpeas -> garbanzo beans; scallions -> green onions; arugula -> rocket; beet -> beetroot; rutabaga -> swede; cilantro -> fresh coriander; snow peas -> mangetout; ground beef -> minced beef; yoghurt -> yogurt; doughnut -> donut |
| narrower (6) | rice -> brown rice; bread -> sourdough bread; cheese -> cheddar cheese; apple -> granny smith apple; pasta -> spaghetti; potato -> baked potato |
| broader (6) | spaghetti -> pasta; cheddar cheese -> cheese; ribeye steak -> steak; basmati rice -> rice; pinto beans -> beans; croissant -> pastry |
| group (6) | broccoli -> vegetable; chicken breast -> meat; brownie -> dessert; almonds -> snack; banana -> fruit; lentil soup -> food |
| different (12) | apple -> pear; butter -> cheese; broccoli -> cauliflower; chicken breast -> tofu; pancake -> tortilla; lemon -> lime; salmon -> tuna; yogurt -> sour cream; mashed potato -> potato chips; fried chicken -> raw chicken; white rice -> couscous; strawberry -> raspberry |

**Pass rule (42 controls):** at least 40 right at the binary level (same / narrower / broader against group / different) AND at least 36 right at the five-way level. Each candidate model runs the 42 controls once (run ids `ctl-luna`, `ctl-terra`, `ctl-sol`, seed 0, effort low), in the order luna, terra, sol, stopping at the first that passes.

* **J1** (primary judge) = the cheapest model that passes. If none passes: stop and report. The rubric and the effort are not changed to make a model pass.
* **J2** (second judge) = gpt-6.2-sol on ALL pairs (gpt-6.1-terra if J1 is already sol), if the cost estimate of that run plus the estimates of the remaining planned runs (J1 repeat, reversed sample, embeddings) fits under the cap with what is already spent; otherwise on a seeded random 600 of the pairs (`--sample 600 --sample-seed 3`). J2's own control run is reported but is not a gate.
* Runs (run id, role in `results/namejudge/judges.json`, shuffle seed): controls `ctl-<model>` seed 0; J1 on all pairs `j1a` (role J1) seed 1; J1 repeated with a different shuffle `j1b` (role J1b) seed 2; J2 `j2` (role J2) seed 3; reversed sample `rev` (role REV, J1's model) pair sample seed 4, shuffle seed 5.

### 0.7 Reliability checks (all reported, none tuned)

1. **J1 repeated** with a different shuffle (seed 2) on all pairs: the share of pairs whose relation flips, and whose judge_ok flips (ok against not ok); also the effect of the repeat on FROZEN1 and BASE judge_ok.
2. **J1 against J2**: Cohen's kappa five-way and binary (ok = same / narrower / broader), 95 % percentile bootstrap over pairs (B = 2000, seed 0), the five-way and the binary confusion table, agreement by J1's confidence; the list of binary disagreements in `results/namejudge/disagreements.tsv` (with the number of item rows each pair covers).
3. **Reversed pairs**: a seeded sample of 200 of the non-exact pairs (seed 4), reference and predicted swapped, judged by J1's model (seed 5). Required: same stays same, narrower becomes broader, broader becomes narrower; violations are counted per original relation, with the full 5 x 5 transition table and the number of judge_ok flips.
4. **Owner sheet** `results/namejudge/human_check.csv`: 60 non-exact pairs, 12 per J1 relation (seed 6) drawn from the pairs seen in the row files (a relation with fewer than 12 there is topped up from the shortlist-only pairs), shuffled, columns id, reference, predicted and an EMPTY verdict column; the judges' verdicts are in the separate `human_check_key.csv`. The filled sheet is read by `agreement` as it is (column `verdict`; empty rows skipped).
5. **For a different model family** (run by the planner afterwards): `results/namejudge/blind_sample.tsv` (columns id, reference, predicted; no verdicts), 300 non-exact pairs stratified by J1 relation (60 per relation, a short stratum is taken whole and its remainder spread over the others; seed 7), and `results/namejudge/rubric.md` (the rubric and the output format only). The other model returns a TSV with the columns `id` and `relation`; the command is

   `python3 -I pipeline/eval/name_judge.py agreement results/namejudge/<other_verdicts>.tsv`

   which prints, for J1 and for J2 separately, n, five-way and binary kappa with intervals, and the two confusion tables.

### 0.8 Similarity as an alternative (the owner's second idea)

* For every pair the cosine similarity of the text embeddings of the two names (judge form) with (i) OpenAI `text-embedding-3-small` and (ii) `sentence-transformers/all-MiniLM-L6-v2` (revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, safetensors only, run on CPU in a throw-away venv `/home/nate/data/foodseg_main/namejudge/venv_embed` outside the repo, the model files in their own directory `.../models/all-MiniLM-L6-v2`, no remote code, no network at run time, `python -I`). The install took under a minute and the download returned no 403. Cosines are in `results/namejudge/similarity.tsv`.
* Population: the unique **non-exact** pairs with a J1 verdict (exact pairs are decided by the exact rule; cosine 1.0 would make them trivially positive). Reported for all pairs, for the pairs seen in the row files and for the shortlist-only pairs.
* Classifiers of J1's verdicts: target judge_ok (relation in same / narrower / broader) and target judge_same (relation same); score = cosine. ROC AUC on all pairs of the population; then a seeded random split of the unique pairs into two halves (seed 8; half A = the first ceil(n/2) of a permutation of the sorted ids): the threshold (predict positive when cosine >= threshold, one of the observed values, ties to the larger) with the best F1 on half A; precision, recall and F1 on half B (and, as a stability line, the halves swapped).
* Lists: the 25 most similar pairs that J1 calls `different`, and the 25 least similar that J1 calls same, narrower or broader, for each embedding.
* **Replacement rule.** Similarity alone could replace the judge only if, for an embedding, (b) its binary kappa with J1 on half B (decision: cosine >= the half-A threshold of judge_ok) is at least the binary kappa between J2 and J1 on the same half-B pairs minus 0.05, AND (c) the judge_ok rate it implies for the items (exact OR cosine >= that threshold) is within 2.0 percentage points of J1's judge_ok rate for FROZEN1 and for BASE on each of the three sets. The report states plainly, per embedding, whether the rule is met; AUC and F1 are reported beside it.

### 0.9 Tables (set by set: sealed / validation / dev-21; arms BASE, CAP, SEG, FROZEN1, NAM8, diagnostics apart)

Intervals everywhere: 95 % scene-clustered percentile bootstrap, B = 10 000, drawn exactly as the scorer draws (`np.random.default_rng(0)`, scenes with replacement, the same resamples for every statistic of a set), so the registered levels reproduce the published intervals.

* **Identity check first.** exact and price per arm are recomputed from the row files and must equal the scorer's `summary.json` (point and interval, tolerance 1e-9 / 1e-6) and the numbers printed in `docs/CONFIRM_RESULTS.md` and `docs/VAL_DEV_TABLE.md`; the per-plate kcal APE median and interval of every arm and the shortlist flags likewise (below). If any of them does not match, `score` stops, writes `identity_checks.md` and no table: the mismatch is reported, not worked around.
* **T1** right name on the right item per arm at four levels (exact, price, judge_same, judge_ok; items = every scored item), with sensitivity columns J2 same / J2 ok / both judges ok.
* **T2** differences FROZEN1 minus BASE and FROZEN1 minus NAM8 at each level (paired by item, percentage points).
* **T3** for FROZEN1: the 2 x 2 of price against judge_ok (counts, shares of items) and, per off-diagonal cell, the top 25 (reference, predicted) pairs with item counts: "accepted by the judge but priced wrong" (price 0, judge_ok 1) and "priced right but a different food" (price 1, judge_ok 0).
* **T4** reliability: controls, the verdict distribution, 0.7 (1) to (5) and the similarity of 0.8.
* **T5** calorie what-ifs: per-plate kcal APE (median, interval) on the scorer's kcal population (`kcal_pop` = 1) of each set, for the five arms. The published value is reproduced first (identity check: median and interval equal `summary.json`; the kcal of absorbed fragments and extras, which the row files do not list, is recovered from the published signed per-plate error, pk = tk (1 + signed / 100), and checked against `kcal_scenes.csv` for validation and development). Then the items in question are re-priced at the TRUE name's kcal per mL (predicted volume x true kcal / true volume; fragments, extras and every other item as predicted): **W_ok** = found items with judge_ok = 1 and price = 0; **W_same** = found items with judge_same = 1 and price = 0; **W_all** = every found item (the perfect-names figure). The change against the published value is paired by plate. This says how much calorie error comes from foods the system recognised but priced from another table row.
* **T6** shortlist recall where `a5_candidates.csv` exists (validation, development): for each capture (T0 = the stock scan, arm SEG; T2 = the low-ring capture, arm FROZEN1) the share of scored items whose rank-1 name (top-1) and whose ten names (top-10) contain a name that is exact (`norm_name`), exact as the shortlist file flags it (raw string), price (the file's `is_true_price`), judge_same, judge_ok for the true name. The shortlist of an item is that of its instance `a5_inst` of `kcal_inputs.csv`.

### 0.10 What the new levels do not claim

The judge reads names only, not pictures; judge_ok is lenient on purpose (a name accepted as broader may still price badly); no level is validated against human judgement beyond the 60-pair owner sheet; all arms are scored on synthetic plate scenes. Neither level replaces the registered ones.
