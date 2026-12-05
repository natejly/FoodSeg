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

### 0.11 Amendments (dated)

* **Amendment 1 (2026-12-04, written after the run; changes no rule).** The sentence at the head of section 0 gives the writing time as 20:20 CST: that was a planned time, not the record. The git commit times are the record: this section `db56586e` at 20:17:46 CST, the tool `c1f95796` at 20:17:55 CST, the first control call (ledger tag `nj:ctl-luna`) at 20:18:05 CST, the first real-pair call (`nj:j1a`) at 20:18:12 CST. Nothing real was judged before this section was committed. The four `probe-early` ledger lines carry the time they were booked (20:16:02 CST); the calls themselves were made a few minutes earlier, on dummy pairs.

## 1. Results

Run on 2026-12-04, judge calls between 20:18 and 20:23 CST (ledger), after the commit of section 0 (db56586e) and of the tool (c1f95796). Everything below is read from the files of `results/namejudge/`; the tables are rebuilt from the committed files by `python3 -I pipeline/eval/name_judge.py score` (no key, no network; a test rebuilds them and compares them with the committed ones byte for byte). Every number computed on the sealed rows is **exploratory, post hoc, not pre-registered**; the registered M9 numbers stand. No parameter, rule or threshold was changed after a result was seen: section 0 was applied as written (1.10 lists what was added to it).

### 1.1 Summary

* **The judge (the owner's first idea).** gpt-6-luna, the cheapest of the three models, passes the 42 controls 42 of 42 at the binary and 42 of 42 at the five-way level (pass rule: 40 and 36), so it is **J1**; gpt-6.1-terra and gpt-6.2-sol were not needed for the choice. J2 = gpt-6.2-sol also scores 42 / 42. J1 judged all 1911 pairs in 77 requests for 0.028 USD, J2 for 0.48 USD. J1 and J2 agree on 96.7 % of the pairs at the binary level (kappa 0.830 [0.787, 0.868]; five-way 0.823 [0.786, 0.857]). J1 is the more lenient: it accepts 54 pairs J2 rejects (mostly "broader" or "narrower" for loosely related names, for example fried mushrooms -> fritter, 71 item rows over all arms and sets) and J2 accepts 10 that J1 rejects. J1 against its own repeat with another shuffle has a binary kappa of 0.844 [0.804, 0.880]: the borderline pairs are about as unstable inside one model as between the two models (J1 and J2 agree on 99.1 % of the pairs where J1 says "high" and on 66.0 % where it says "medium"). Reversed pairs: "same" stayed "same" in 6 of 6; "narrower" became "broader" in 9 of 12 and "broader" became "narrower" in 6 of 10 (the others stayed or became "different"). The ok / not-ok boundary on the asymmetric labels is the soft part of the judge, so read judge_ok as a range from "both judges ok" to "J1 ok".
* **What the owner's examples do.** gyoza -> potstickers (11 items of FROZEN1 on the sealed set) is "same" for both judges (gyoza -> potsticker: "same" for J1, "broader" for J2); gyoza -> dumpling (20 items) and dumplings (6) are "broader" for both: counted by judge_ok, not by judge_same. french fry -> chips is "same" for both (regional name). The registered exact level misses all of these.
* **The metric (T1, T2).** On the sealed set FROZEN1 is right on 28.5 % of the items at the exact level, 39.0 % at the price level, 31.8 % at judge_same and 53.2 % at judge_ok (J2: 48.5 %, both judges: 48.3 %); BASE 14.7 / 18.0 / 15.4 / 24.6 %. Synonyms are rare (judge_same adds 3.3 points to exact); the step is the broader and narrower names. FROZEN1 minus BASE is +13.7 points exact, +20.9 price, +16.5 judge_same and +28.5 [+24.4, +32.6] judge_ok; on validation +7.9, +8.7, +10.8, +14.7 [+8.9, +20.4]; on the 21 development plates +24.2, +24.2, +33.3, +33.3. The order of the arms is the same at all four levels on the sealed set (FROZEN1, SEG, NAM8, BASE, CAP) and on validation (one tie: SEG and NAM8 at the price level); on the development plates SEG and FROZEN1 trade places or tie; the two arms with the A5 names stay far above BASE and CAP everywhere. One thing does change: on validation the price level cannot tell FROZEN1 from NAM8 (+1.0 [-2.9, +4.9]) while judge_same (+7.3 [+2.4, +12.1]) and judge_ok (+7.9 [+3.3, +12.7]) can.
* **Where judge and price disagree (T3, FROZEN1, sealed).** Price 1 and judge_ok 1: 445 items (36.8 %); price 1, judge_ok 0: 26 (2.2 %); price 0, judge_ok 1: 198 (16.4 %); both 0: 540 (44.7 %). The 198 "accepted but priced wrong" items are concentrated: fried mushrooms -> fritter 38, chocolate -> candy 26, gyoza -> dumpling 20 are 84 of them; on validation 22 of the 23 are falafel -> fritter. The 26 "priced right but a different food" are peach -> orange (11), biscuits -> scone, chicken tender -> chicken nugget, shrimp -> pakora (4 each) and three single items.
* **Calories (T5).** Re-pricing the accepted-but-priced-wrong items at the true name's kcal per mL (W_ok) moves the median per-plate kcal APE of FROZEN1 by -0.4 [-5.7, +2.4] points on the sealed set (23.3 to 22.9), -1.4 [-7.2, +0.8] on validation and -7.4 [-17.1, +0.0] on the development plates; W_same moves nothing (0.0 on all three sets). Perfect names for every item (W_all) bring FROZEN1 from 23.3 to 14.6 (-8.7 [-16.8, -4.4]) on the sealed set and from 26.3 to 7.5 on validation: the calorie error that names can remove sits in the wrong foods that the judge also rejects, not in the recognised foods priced from another table row.
* **The shortlist (T6).** The A5 shortlist holds a judge_ok name for the true name in its top 10 for 66.4 % of the validation items (T2 capture; price 63.0 %, exact 52.8 %) and 92.4 % of the development items (price 87.9 %); FROZEN1's own choice reaches 48.0 % and 81.8 % at judge_ok, so the chooser leaves 18 and 11 points on the table at this level as well.
* **Similarity (the owner's second idea): no.** As a classifier of J1's judge_ok the cosine of text embeddings has ROC AUC 0.870 (OpenAI text-embedding-3-small) and 0.828 (all-MiniLM-L6-v2); with the threshold chosen on half A the F1 on half B is 0.609 and 0.674 (judge_same: AUC 0.890 / 0.836, F1 0.333 / 0.174). The declared replacement rule is not met by either embedding: kappa with J1 on half B is 0.555 and 0.637 against 0.849 between J2 and J1, and the judge_ok rate it implies differs from J1's by up to 10.6 and 12.1 points (best case: 2.0 allowed). The owner's own example is the failure: the cosine of gyoza and potsticker is 0.214 (OpenAI) and 0.182 (local), of gyoza and potstickers 0.335 and 0.158, while sandwich and sandwich bread (judged different by both judges) score 0.784 and 0.869. Similarity ranks well enough to be a cheap pre-filter, not to decide.

### 1.2 Controls and the choice of J1

The 42 controls were run first with gpt-6-luna (effort low, seed 0), which passed, so the order luna, terra, sol stopped there and terra was never run. gpt-6.2-sol ran them afterwards as J2's own control (reported, not a gate).

| run | model id returned | binary right | five-way right | rule |
|---|---|---|---|---|
| ctl-luna | gpt-6-luna | 42 / 42 | 42 / 42 | PASS |
| ctl-sol | gpt-6.2-sol | 42 / 42 | 42 / 42 | PASS |

### 1.3 T1: right name on the right item (percent of scored items, 95 % scene-clustered interval, B = 10 000)

exact and price are the registered levels and reproduce the published values exactly (point and interval; `identity_checks.md`: 54 exact / price values of the nine arms of three sets against `summary.json` and the published tables, all PASS). The J2 and both-judges columns are the sensitivity. All nine arms (the four diagnostic ones too) are in `T1_levels.md` / `.csv`.

**Sealed set, 285 plates (EXPLORATORY, POST HOC, NOT PRE-REGISTERED)**: 285 scenes, 1209 scored items per arm

| arm | exact (registered) | price (registered) | judge_same | judge_ok | J2 ok | both judges ok |
|---|---|---|---|---|---|---|
| BASE | 14.7 [12.3, 17.3] | 18.0 [15.5, 20.7] | 15.4 [12.9, 18.0] | 24.6 [21.8, 27.7] | 24.2 [21.3, 27.2] | 24.2 [21.3, 27.2] |
| CAP | 14.4 [12.0, 16.9] | 16.8 [14.4, 19.5] | 15.1 [12.6, 17.7] | 23.4 [20.6, 26.5] | 23.0 [20.1, 26.0] | 23.0 [20.1, 26.0] |
| SEG | 28.1 [25.4, 30.9] | 38.6 [35.7, 41.7] | 31.6 [28.8, 34.4] | 52.9 [49.9, 55.8] | 48.8 [45.8, 51.7] | 48.5 [45.5, 51.5] |
| FROZEN1 | 28.5 [25.8, 31.1] | 39.0 [36.1, 41.9] | 31.8 [29.1, 34.6] | 53.2 [50.1, 56.2] | 48.5 [45.5, 51.5] | 48.3 [45.3, 51.3] |
| NAM8 | 23.7 [20.8, 26.9] | 27.0 [24.0, 30.2] | 24.6 [21.6, 27.7] | 37.7 [34.3, 41.1] | 37.1 [33.7, 40.5] | 36.9 [33.5, 40.3] |

**Validation, 95 plates**: 95 scenes, 381 scored items per arm

| arm | exact (registered) | price (registered) | judge_same | judge_ok | J2 ok | both judges ok |
|---|---|---|---|---|---|---|
| BASE | 21.3 [16.4, 26.4] | 33.3 [27.6, 39.2] | 21.3 [16.4, 26.4] | 33.3 [27.5, 39.2] | 32.5 [26.8, 38.4] | 32.5 [26.8, 38.4] |
| CAP | 22.3 [17.6, 27.2] | 34.4 [29.3, 39.6] | 22.3 [17.6, 27.2] | 33.6 [28.5, 38.7] | 33.1 [27.9, 38.2] | 33.1 [27.9, 38.2] |
| SEG | 27.0 [22.5, 31.5] | 40.9 [36.2, 45.8] | 30.4 [26.0, 34.8] | 47.2 [42.6, 51.9] | 47.2 [42.6, 51.9] | 47.2 [42.6, 51.9] |
| FROZEN1 | 29.1 [24.6, 33.8] | 42.0 [37.2, 46.9] | 32.0 [27.3, 36.7] | 48.0 [43.1, 52.8] | 48.0 [43.1, 52.8] | 48.0 [43.1, 52.8] |
| NAM8 | 24.7 [19.8, 29.6] | 40.9 [35.9, 45.9] | 24.7 [19.8, 29.6] | 40.2 [35.2, 45.2] | 39.6 [34.6, 44.8] | 39.6 [34.6, 44.8] |

**Development, 21 plates**: 21 scenes, 66 scored items per arm

| arm | exact (registered) | price (registered) | judge_same | judge_ok | J2 ok | both judges ok |
|---|---|---|---|---|---|---|
| BASE | 34.8 [20.6, 50.8] | 47.0 [31.1, 63.6] | 36.4 [21.9, 52.6] | 48.5 [33.3, 64.2] | 47.0 [32.4, 61.9] | 47.0 [32.4, 61.9] |
| CAP | 37.9 [25.3, 52.4] | 50.0 [37.3, 63.6] | 39.4 [26.4, 54.3] | 51.5 [38.8, 64.9] | 50.0 [36.5, 64.1] | 50.0 [36.5, 64.1] |
| SEG | 60.6 [47.8, 74.6] | 71.2 [56.1, 86.2] | 69.7 [58.2, 81.8] | 84.8 [73.6, 95.2] | 81.8 [70.8, 91.9] | 81.8 [70.8, 91.9] |
| FROZEN1 | 59.1 [45.7, 73.0] | 71.2 [56.3, 85.9] | 69.7 [57.1, 82.3] | 81.8 [69.4, 93.2] | 80.3 [68.0, 91.7] | 80.3 [68.0, 91.7] |
| NAM8 | 42.4 [29.2, 57.4] | 56.1 [43.1, 70.3] | 43.9 [30.6, 59.3] | 59.1 [45.7, 73.1] | 56.1 [42.4, 70.3] | 56.1 [42.4, 70.3] |

### 1.4 T2: differences, percentage points (paired by item, same resamples)

| set | contrast | exact | price | judge_same | judge_ok | J2 ok | both judges ok |
|---|---|---|---|---|---|---|---|
| sealed (exploratory) | FROZEN1 - BASE | +13.7 [+10.6, +16.8] | +20.9 [+17.6, +24.3] | +16.5 [+13.2, +19.7] | +28.5 [+24.4, +32.6] | +24.3 [+20.3, +28.2] | +24.2 [+20.1, +28.0] |
| sealed (exploratory) | FROZEN1 - NAM8 | +4.7 [+1.7, +7.7] | +11.9 [+8.8, +15.0] | +7.3 [+4.1, +10.4] | +15.5 [+11.5, +19.4] | +11.4 [+7.6, +15.1] | +11.4 [+7.6, +15.2] |
| val | FROZEN1 - BASE | +7.9 [+3.4, +12.3] | +8.7 [+3.0, +14.0] | +10.8 [+6.5, +15.1] | +14.7 [+8.9, +20.4] | +15.5 [+9.6, +21.2] | +15.5 [+9.6, +21.2] |
| val | FROZEN1 - NAM8 | +4.5 [-0.5, +9.3] | +1.0 [-2.9, +4.9] | +7.3 [+2.4, +12.1] | +7.9 [+3.3, +12.7] | +8.4 [+3.7, +13.2] | +8.4 [+3.7, +13.2] |
| dev | FROZEN1 - BASE | +24.2 [+9.7, +38.8] | +24.2 [+9.8, +39.7] | +33.3 [+16.1, +49.3] | +33.3 [+16.4, +50.0] | +33.3 [+17.4, +49.3] | +33.3 [+17.4, +49.3] |
| dev | FROZEN1 - NAM8 | +16.7 [+4.8, +28.1] | +15.2 [+3.0, +28.3] | +25.8 [+11.3, +39.5] | +22.7 [+8.8, +37.1] | +24.2 [+11.9, +37.3] | +24.2 [+11.9, +37.3] |

### 1.5 T3: FROZEN1, price against judge_ok

**sealed set, 285 plates (EXPLORATORY, POST HOC, NOT PRE-REGISTERED) (1209 items)**

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 445 (36.8 %) | 26 (2.2 %) | 471 |
| price = 0 | 198 (16.4 %) | 540 (44.7 %) | 738 |
| total | 643 | 566 | 1209 |

**validation, 95 plates (381 items)**

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 160 (42.0 %) | 0 (0.0 %) | 160 |
| price = 0 | 23 (6.0 %) | 198 (52.0 %) | 221 |
| total | 183 | 198 | 381 |

**development, 21 plates (66 items)**

|  | judge_ok = 1 | judge_ok = 0 | total |
|---|---|---|---|
| price = 1 | 46 (69.7 %) | 1 (1.5 %) | 47 |
| price = 0 | 8 (12.1 %) | 11 (16.7 %) | 19 |
| total | 54 | 12 | 66 |

Sealed set (exploratory), the pairs in the two off-diagonal cells (twelve and seven of the lists; `T3_price_vs_judge.md` has the top 25 of every set and `T3_pairs.csv` all of them):

accepted by the judge but priced wrong (price = 0, judge_ok = 1): 198 items in 42 distinct pairs; top 25 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| fried mushrooms | fritter | 38 | broader | medium |
| chocolate | candy | 26 | broader | medium |
| gyoza | dumpling | 20 | broader | high |
| gyoza | potstickers | 11 | same | high |
| tortilla chips | chips | 11 | broader | high |
| french fry | chips | 9 | same | medium |
| frankfurter sandwich | hot dog | 7 | same | high |
| gyoza | dumplings | 6 | broader | high |
| edamame | bean seed | 5 | broader | medium |
| french toast | bread slice | 5 | broader | medium |
| sushi | roll | 5 | broader | medium |
| quickbread | bread | 4 | broader | high |

priced right but judged a different food (price = 1, judge_ok = 0): 26 items in 7 distinct pairs; top 7 by count

| reference | predicted | items | J1 relation | J1 confidence |
|---|---|---|---|---|
| peach | orange | 11 | different | high |
| biscuits | scone | 4 | different | medium |
| chicken tender | chicken nugget | 4 | different | high |
| shrimp | pakora | 4 | different | high |
| chicken wings | chicken nugget | 1 | different | high |
| quesadilla | knish | 1 | different | high |
| quesadilla | queso asadero | 1 | different | high |

### 1.6 T5: calorie what-ifs

Per-plate kcal APE, median [95 % interval] on the kcal population of the set (sealed 98 scenes, validation 55, development 21; W_all uses every found item). The published value is reproduced exactly (point and interval) for every arm; the fragment and extras kcal recovered from the published signed error agrees with `kcal_scenes.csv` to 1e-13 on validation and development. Cells: median (change against published [95 % interval]; items re-priced of found items in the kcal population).

| set | arm | scenes | published | W_ok | W_same | W_all |
|---|---|---|---|---|---|---|
| sealed (exploratory) | BASE | 98 | 37.2 [27.1, 46.4] | 35.8 (-1.4 [-5.1, +3.0]; 29 of 368) | 37.2 (+0.0 [+0.0, +0.0]; 0 of 368) | 16.5 (-20.8 [-30.8, -10.6]; 368 of 368) |
| sealed (exploratory) | CAP | 98 | 43.2 [35.4, 48.1] | 43.2 (+0.0 [-4.2, +3.3]; 25 of 368) | 43.2 (+0.0 [-0.9, +0.0]; 1 of 368) | 13.4 (-29.7 [-37.5, -21.9]; 368 of 368) |
| sealed (exploratory) | SEG | 98 | 18.0 [14.4, 27.7] | 17.7 (-0.3 [-8.4, +3.5]; 63 of 368) | 18.0 (+0.1 [-2.3, +1.3]; 6 of 368) | 17.3 (-0.7 [-13.0, +3.5]; 368 of 368) |
| sealed (exploratory) | FROZEN1 | 98 | 23.3 [20.7, 28.6] | 22.9 (-0.4 [-5.7, +2.4]; 62 of 368) | 23.3 (-0.0 [-0.0, +0.0]; 4 of 368) | 14.6 (-8.7 [-16.8, -4.4]; 368 of 368) |
| sealed (exploratory) | NAM8 | 98 | 37.5 [27.9, 43.3] | 30.7 (-6.7 [-11.0, +0.0]; 42 of 368) | 37.5 (+0.0 [-0.5, +0.0]; 1 of 368) | 15.3 (-22.1 [-29.5, -12.6]; 368 of 368) |
| val | BASE | 55 | 53.0 [44.0, 56.2] | 53.0 (+0.0 [-0.0, +0.0]; 0 of 226) | 53.0 (+0.0 [-0.0, +0.0]; 0 of 226) | 8.9 (-44.1 [-49.5, -34.9]; 226 of 226) |
| val | CAP | 55 | 52.5 [47.7, 63.3] | 52.5 (+0.0 [-0.0, +0.0]; 1 of 226) | 52.5 (+0.0 [-0.0, +0.0]; 0 of 226) | 5.6 (-46.9 [-58.1, -40.3]; 226 of 226) |
| val | SEG | 55 | 27.4 [20.2, 34.8] | 26.5 (-0.9 [-8.5, +4.4]; 13 of 226) | 27.4 (+0.0 [+0.0, +0.0]; 0 of 226) | 8.7 (-18.7 [-27.0, -10.5]; 226 of 226) |
| val | FROZEN1 | 55 | 26.3 [22.7, 32.4] | 24.9 (-1.4 [-7.2, +0.8]; 15 of 226) | 26.3 (+0.0 [+0.0, +0.0]; 0 of 226) | 7.5 (-18.8 [-27.3, -14.4]; 226 of 226) |
| val | NAM8 | 55 | 47.7 [31.0, 51.2] | 47.7 (+0.0 [-0.0, +0.6]; 1 of 226) | 47.7 (+0.0 [-0.0, +0.0]; 0 of 226) | 7.5 (-40.1 [-45.4, -23.2]; 226 of 226) |
| dev | BASE | 21 | 32.0 [18.6, 66.7] | 32.0 (+0.0 [-13.3, +0.0]; 2 of 66) | 32.0 (+0.0 [+0.0, +0.0]; 0 of 66) | 11.3 (-20.7 [-55.5, -7.3]; 66 of 66) |
| dev | CAP | 21 | 40.8 [23.3, 48.6] | 38.0 (-2.8 [-7.4, +0.0]; 2 of 66) | 40.8 (+0.0 [+0.0, +0.0]; 0 of 66) | 10.9 (-29.9 [-40.3, -11.0]; 66 of 66) |
| dev | SEG | 21 | 18.2 [12.8, 28.5] | 16.2 (-2.0 [-11.4, +0.0]; 10 of 66) | 18.2 (+0.0 [-4.0, +0.0]; 2 of 66) | 11.3 (-6.9 [-16.8, -1.5]; 66 of 66) |
| dev | FROZEN1 | 21 | 21.8 [5.7, 31.5] | 14.4 (-7.4 [-17.1, +0.0]; 8 of 66) | 21.8 (+0.0 [+0.0, +0.0]; 2 of 66) | 10.1 (-11.7 [-22.2, +3.4]; 66 of 66) |
| dev | NAM8 | 21 | 29.8 [20.4, 49.3] | 26.5 (-3.3 [-22.1, +0.0]; 3 of 66) | 29.8 (+0.0 [+0.0, +0.0]; 0 of 66) | 10.1 (-19.7 [-40.7, -8.7]; 66 of 66) |

### 1.7 T6: shortlist recall

**validation, 95 plates**

| capture | shortlist | items | exact, raw string (the shortlist file's flag) | exact | price | judge_same | judge_ok |
|---|---|---|---|---|---|---|---|
| T0 (SEG) | top-1 | 381 | 31.8 [27.4, 36.1] | 31.8 [27.4, 36.1] | 34.9 [30.5, 39.4] | 35.2 [30.6, 39.7] | 39.6 [34.8, 44.5] |
| T0 (SEG) | top-10 | 381 | 53.0 [48.3, 57.6] | 53.0 [48.3, 57.6] | 62.7 [57.9, 67.5] | 53.0 [48.3, 57.6] | 65.9 [60.9, 70.8] |
| T2 (FROZEN1) | top-1 | 381 | 31.2 [26.8, 35.6] | 31.2 [26.8, 35.6] | 34.4 [29.7, 39.1] | 34.9 [30.4, 39.5] | 39.6 [34.8, 44.4] |
| T2 (FROZEN1) | top-10 | 381 | 52.8 [48.2, 57.2] | 52.8 [48.2, 57.2] | 63.0 [58.3, 67.7] | 52.8 [48.2, 57.2] | 66.4 [61.5, 71.2] |

**development, 21 plates**

| capture | shortlist | items | exact, raw string (the shortlist file's flag) | exact | price | judge_same | judge_ok |
|---|---|---|---|---|---|---|---|
| T0 (SEG) | top-1 | 66 | 28.8 [16.2, 42.2] | 34.8 [21.7, 48.6] | 50.0 [35.5, 64.2] | 42.4 [30.2, 53.7] | 54.5 [41.8, 66.7] |
| T0 (SEG) | top-10 | 66 | 78.8 [69.7, 87.1] | 86.4 [77.3, 94.5] | 87.9 [78.8, 95.5] | 86.4 [77.3, 94.5] | 92.4 [86.7, 97.3] |
| T2 (FROZEN1) | top-1 | 66 | 27.3 [14.5, 40.8] | 33.3 [20.0, 47.1] | 50.0 [36.2, 63.5] | 42.4 [30.2, 53.7] | 57.6 [44.6, 69.8] |
| T2 (FROZEN1) | top-10 | 66 | 77.3 [68.1, 86.2] | 84.8 [76.3, 93.0] | 87.9 [80.9, 95.0] | 86.4 [78.5, 93.5] | 92.4 [86.7, 97.3] |

### 1.8 T4: reliability

Verdict distribution over the 1911 pairs:

| judge | pairs | same | narrower | broader | group | different |
|---|---|---|---|---|---|---|
| J1 | 1911 | 44 (2.3 %) | 115 (6.0 %) | 74 (3.9 %) | 42 (2.2 %) | 1636 (85.6 %) |
| J1b (repeat) | 1911 | 41 (2.1 %) | 115 (6.0 %) | 63 (3.3 %) | 45 (2.4 %) | 1647 (86.2 %) |
| J2 | 1911 | 39 (2.0 %) | 108 (5.7 %) | 42 (2.2 %) | 44 (2.3 %) | 1678 (87.8 %) |

J1 repeated with another shuffle (seed 2), all 1911 pairs:

Pairs judged in both runs: 1911. Relation flips: 79 (4.1 %); judge_ok flips (ok against not ok): 62 (3.2 %); same flips (same against not same): 5 (0.3 %). Kappa between the two runs: five-way 0.839 [0.804, 0.870], binary 0.844 [0.804, 0.880].

Effect on the judge_ok rate (percent of scored items) of using the repeat run instead of J1:

| set | arm | J1 run | J1 repeat | difference, pp |
|---|---|---|---|---|
| sealed | FROZEN1 | 53.2 | 53.1 | -0.08 |
| sealed | BASE | 24.6 | 24.6 | -0.08 |
| val | FROZEN1 | 48.0 | 50.7 | +2.62 |
| val | BASE | 33.3 | 34.1 | +0.79 |
| dev | FROZEN1 | 81.8 | 81.8 | +0.00 |
| dev | BASE | 48.5 | 47.0 | -1.52 |

J1 against J2 (the binary disagreements, 64 pairs with the number of item rows each covers, are in `disagreements.tsv`; 54 of the 64 are J1 ok against J2 not ok, mostly J1 "broader" or "narrower" against J2 "different"):

J1 against J2: n = 1911 pairs; agree five-way 95.7 %, binary 96.7 %; kappa five-way 0.823 [0.786, 0.857], binary 0.830 [0.787, 0.868] (95 % bootstrap over pairs)

five-way confusion (rows J1, columns J2):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 38 | 2 | 3 | 0 | 1 |
| narrower | 0 | 94 | 3 | 0 | 18 |
| broader | 0 | 5 | 34 | 3 | 32 |
| group | 0 | 0 | 0 | 39 | 3 |
| different | 1 | 7 | 2 | 2 | 1624 |

binary confusion (rows J1, columns J2; ok = same, narrower or broader):

|  | ok | not |
|---|---|---|
| ok | 179 | 54 |
| not | 10 | 1668 |

J1-J2 binary agreement by J1's confidence:

| J1 confidence | pairs | binary agreement % |
|---|---|---|
| high | 1756 | 99.1 |
| medium | 144 | 66.0 |
| low | 11 | 100.0 |

Reversed pairs (200 of the non-exact pairs, seed 4, judged with J1's model, seed 5):

200 pairs, reference and predicted swapped, judged by J1's model. Required: same stays same, narrower becomes broader, broader becomes narrower.

| J1 on the original | pairs | violations | rule |
|---|---|---|---|
| same | 6 | 0 | same must give same |
| narrower | 12 | 3 | narrower must give broader |
| broader | 10 | 4 | broader must give narrower |

judge_ok flips under reversal (ok against not ok): 11 of 200. Transitions (rows: original, columns: reversed):

|  | same | narrower | broader | group | different |
|---|---|---|---|---|---|
| same | 6 | 0 | 0 | 0 | 0 |
| narrower | 0 | 1 | 9 | 0 | 2 |
| broader | 0 | 6 | 1 | 0 | 3 |
| group | 0 | 6 | 0 | 0 | 0 |
| different | 0 | 0 | 0 | 0 | 166 |

Owner sheet and blind sample are written and not yet used: `human_check.csv` (60 pairs, 12 per J1 relation; the owner fills the empty `verdict` column with one of same, narrower, broader, group, different, by the rubric in `rubric.md`; key in `human_check_key.csv`), `blind_sample.tsv` (300 pairs, 28 same, 78 narrower, 74 broader, 42 group, 78 different: the short strata are taken whole), `rubric.md`. The agreement command of 0.7 (5) reads the other model's TSV, and also the filled owner sheet (`python3 -I pipeline/eval/name_judge.py agreement results/namejudge/human_check.csv`; rows with an empty verdict are skipped).

### 1.9 Similarity

Cosine of the two name embeddings as a classifier of J1's verdicts on the 1895 non-exact pairs (exact pairs left out); half A 948 pairs, half B 947 (seed 8). Threshold = the best F1 on half A, precision / recall / F1 on half B; the last two columns swap the halves.

| embedding | population | target | pairs | positives | ROC AUC | threshold (A) | precision (B) | recall (B) | F1 (B) | threshold (B) | F1 (A) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| openai | all pairs | judge_ok | 1895 | 217 | 0.870 | 0.507 | 0.560 | 0.667 | 0.609 | 0.540 | 0.610 |
| openai | all pairs | judge_same | 1895 | 28 | 0.890 | 0.709 | 0.259 | 0.467 | 0.333 | 0.798 | 0.222 |
| openai | pairs seen in the row files | judge_ok | 1409 | 147 | 0.873 | 0.524 | 0.630 | 0.708 | 0.667 | 0.615 | 0.530 |
| openai | pairs seen in the row files | judge_same | 1409 | 18 | 0.874 | 0.639 | 0.178 | 0.727 | 0.286 | 0.798 | 0.000 |
| openai | shortlist-only pairs | judge_ok | 486 | 70 | 0.866 | 0.546 | 0.533 | 0.485 | 0.508 | 0.474 | 0.651 |
| openai | shortlist-only pairs | judge_same | 486 | 10 | 0.914 | 0.751 | 0.333 | 0.250 | 0.286 | 0.888 | 0.000 |
| local | all pairs | judge_ok | 1895 | 217 | 0.828 | 0.599 | 0.739 | 0.619 | 0.674 | 0.610 | 0.560 |
| local | all pairs | judge_same | 1895 | 28 | 0.836 | 0.858 | 0.250 | 0.133 | 0.174 | 0.786 | 0.150 |
| local | pairs seen in the row files | judge_ok | 1409 | 147 | 0.823 | 0.650 | 0.826 | 0.528 | 0.644 | 0.610 | 0.550 |
| local | pairs seen in the row files | judge_same | 1409 | 18 | 0.794 | 0.533 | 0.098 | 0.727 | 0.172 | 0.786 | 0.000 |
| local | shortlist-only pairs | judge_ok | 486 | 70 | 0.841 | 0.584 | 0.645 | 0.606 | 0.625 | 0.544 | 0.587 |
| local | shortlist-only pairs | judge_same | 486 | 10 | 0.912 | 0.858 | 0.500 | 0.250 | 0.333 | 0.874 | 0.444 |

The replacement rule of 0.8 applied: (b) kappa of the cosine decision with J1 on half B against the J2-J1 kappa on the same pairs (needs at least J2's minus 0.05), (c) the judge_ok rate the cosine decision implies for FROZEN1 and BASE on each set against J1's (needs to be within 2.0 points).

| embedding | threshold (A, judge_ok) | kappa sim vs J1 (B) | kappa J2 vs J1 (B) | (b) met | worst |sim - J1| in the 6 cells, pp | (c) met | cells |
|---|---|---|---|---|---|---|---|
| openai | 0.5071 | 0.555 | 0.849 | no | 10.6 | no | sealed/FROZEN1: sim 50.1 vs J1 53.2; sealed/BASE: sim 28.7 vs J1 24.6; val/FROZEN1: sim 39.1 vs J1 48.0; val/BASE: sim 32.8 vs J1 33.3; dev/FROZEN1: sim 71.2 vs J1 81.8; dev/BASE: sim 50.0 vs J1 48.5 |
| local | 0.5990 | 0.637 | 0.849 | no | 12.1 | no | sealed/FROZEN1: sim 42.2 vs J1 53.2; sealed/BASE: sim 21.8 vs J1 24.6; val/FROZEN1: sim 41.7 vs J1 48.0; val/BASE: sim 32.5 vs J1 33.3; dev/FROZEN1: sim 69.7 vs J1 81.8; dev/BASE: sim 45.5 vs J1 48.5 |

**openai: DOES NOT MEET the declared replacement rule (kappa condition not met, metric condition not met)**
**local: DOES NOT MEET the declared replacement rule (kappa condition not met, metric condition not met)**

`similarity_lists.md` holds the 25 most similar pairs that J1 calls different and the 25 least similar that it calls same, narrower or broader, for each embedding; the first list is mostly near-neighbours that really are other foods (sandwich / sandwich bread, broccoli / broccolini, tortilla chips / potato chips, chicken nugget / chicken tender), the second is where meaning and wording part (quesadilla / wrap, gyoza / potsticker, french toast / egg, kiwi / fruit puree).

### 1.10 What was added to section 0, what was not done

* Added, nothing changed: the T6 column "exact, raw string" is declared in 0.9; the kappa between J1 and its repeat, and the J1-J2 agreement by confidence, are additions to 0.7 (reported, no rule attached); `agreement` also reads the owner's CSV sheet; the `probe` subcommand and `api_probe.txt`; the per-run spend in `spend.json` / `ledger.jsonl`.
* Not done: terra (not needed: luna passed first); a human verdict (the owner sheet is waiting); the independent check by another model family (the planner runs it from `blind_sample.tsv`).
* The shortlist file's exact flag (`is_true_exact`) is raw-string equality, not `norm_name`: the two differ for plural variants ('tomato slices' against 'tomato slice' is exact for `norm_name`, not for the file), which is why T6 shows both columns; the published shortlist recall (78.8 % development, 53.0 % validation, top 10, exact) is the raw-string column.
* `norm_name` makes 'fries' 'frie': 'french fry' against 'french fries' is not exact at the registered level.

### 1.11 Limits

The judge reads names, not pictures, and the same food can be named by a broader word that is useless for calories (fritter for falafel: both judges accept it, the nutrition tables do not agree); judge_ok is therefore an upper reading of "the system knew what it was", not a calorie-ready name. J1 is cheap and lenient: J2 rejects the pair for 55 of the 198 sealed FROZEN1 items that J1 accepts but price marks wrong (fried mushrooms -> fritter alone is 38 items). Reliability is that of one prompt at one effort setting on 1911 pairs; the reversal check shows 7 violations of the asymmetric rule in 22 pairs. Nothing here is validated against a human yet. All arms are scored on synthetic plate scenes.

### 1.12 Files, spend, reproduce

* `results/namejudge/`: `pairs.tsv`, `controls.tsv`, `judgments.jsonl` (6017 lines: one per pair and run; runs ctl-luna, ctl-sol, j1a, j1b, j2, rev), `judges.json` (roles), `similarity.tsv`, `T1_levels`, `T2_differences`, `T3_price_vs_judge` (+ `T3_pairs.csv`), `T4_reliability`, `T5_calorie_whatifs`, `T6_shortlist_recall`, `tables.md` (all), `similarity_eval.csv`, `similarity_lists.md`, `identity_checks.md`, `disagreements.tsv`, `human_check.csv`, `human_check_key.csv`, `blind_sample.tsv`, `rubric.md`, `api_probe.txt`, `spend.json`, `ledger.jsonl`.
* Spend (track cap 6 USD): track total **0.5606 USD** of the 6 USD cap (256 API calls): controls luna 0.0005, controls sol 0.0123, J1 (j1a) 0.0278, J1 repeat (j1b) 0.0282, J2 (j2) 0.4816, reversed sample 0.0029, embeddings 0.00004, capability probes 0.0073 (`probe` and `probe-early`); project total = the earlier record 4.851393 + this track 0.560649 = **5.412042 USD** of the 75 USD cap. Records: `results/namejudge/spend.json` and `ledger.jsonl` (copies; the originals are in `/home/nate/data/foodseg_main/namejudge/`).
* Reproduce (from the worktree root; the commands that call the API need the key file, `score` and the tests do not):

```
python3 -I pipeline/eval/name_judge.py pairs
python3 -I pipeline/eval/name_judge.py probe
python3 -I pipeline/eval/name_judge.py judge --controls --model gpt-6-luna --run ctl-luna --seed 0
python3 -I pipeline/eval/name_judge.py judge --controls --model gpt-6.2-sol --run ctl-sol --seed 0
python3 -I pipeline/eval/name_judge.py judge --model gpt-6-luna --run j1a --seed 1 --role J1
python3 -I pipeline/eval/name_judge.py judge --model gpt-6-luna --run j1b --seed 2 --role J1b
python3 -I pipeline/eval/name_judge.py judge --model gpt-6.2-sol --run j2 --seed 3 --role J2
python3 -I pipeline/eval/name_judge.py judge --reverse --sample 200 --model gpt-6-luna --run rev --seed 5 --role REV
python3 -I pipeline/eval/name_judge.py embed --backend openai
/home/nate/data/foodseg_main/namejudge/venv_embed/bin/python -I pipeline/eval/name_judge.py embed --backend local
python3 -I pipeline/eval/name_judge.py sheets
python3 -I pipeline/eval/name_judge.py score
cd pipeline && python3 -m pytest -q tests/test_name_judge.py
```
