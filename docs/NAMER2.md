# NAMER2: the naming stage of the next frozen configuration (FROZEN-2)

Track MAIN/namer2. Plates only (owner's rule of 2026-12-03). Stage 1 (worker): read, declare, build, start, hand off. Stage 2 (a fresh agent): collect, judge, score, select, write. Status of this file: **section 0 was written and committed BEFORE any new arm produced a name** (no API call and no open-model call of this track had been made when it was committed). It is not edited afterwards: a change is a dated amendment in section A at the end.

Question. With FROZEN-1's masks, crops and volumes held fixed (only the name of an item changes), which naming stage gives the lowest median per-plate calorie error? Names decide the calorie error: with perfect names the median per-plate error of FROZEN-1 would fall from 23.3 % to 14.6 % on the 285 spent sealed plates and from 26.3 % to 7.5 % on the 95 validation plates (`results/namejudge/T5_calorie_whatifs.md`, `docs/NAME_JUDGE.md` 1.6, `docs/CONFIRM_ANATOMY.md` 4). Two LLM judges (`docs/NAME_JUDGE.md`) accept FROZEN-1's name for about half of the items on the sealed and validation plates (53.2 % / 48.0 %, both judges 48.3 % / 48.0 %) and for 81.8 % on the 21 older development plates; the pooled SigLIP 2 top-10 shortlist holds an accepted name for 66.4 % of the validation items and 92.4 % of the older ones, so there is room in the choice from the shortlist and, beyond it, in the shortlist itself. Re-pricing items that were recognised but priced from another table row gains almost nothing (-0.4 [-5.7, +2.4] sealed, -1.4 [-7.2, +0.8] validation): an alias table is not the answer, the loss is in wrong foods. No LLM output is ever used as a number here: names only (earlier work showed that LLM density adjustments and kind overrides hurt, `docs/AGENT_SYSTEM_DESIGN.md` section 2).

## Already tested (nothing in section 0 repeats a row of this table without the reason given at the end of section 0.4)

Sources were read for their conclusions and result tables; every number is quoted from the file named. "price" = the registered price level (same table row, or kcal per gram and density within 15 % of the true name's); "judge_ok" = exact or accepted by the judge as same / narrower / broader.

| arm | data | result | source |
|---|---|---|---|
| Per-instance multi-view crop naming (Qwen3-VL-8B open joint and closed retrieval list a30, Qwen3-VL-32B-FP8, Food-R1; N4 whole-plate pass; whole-plate list) | 69 older e2e scenes (DEV 40, TEST 29 = 101 items), SAM instances, stored runs re-priced | TEST exact 10.9 -> 35.6 % (8B closed a30), price 24.8 -> 47.5 %; kcal per scan -8.6 [-24.2, +4.0], per item -2.1 [-12.7, +6.9] (not significant). 32B: highest lenient accuracy (DEV price 63.9, TEST 51.5), lower exact; Food-R1 not better than its base; plate pass and whole-plate list not supported; `mark` crops worst; retrieval-list recall @10 exact 41-58 % | `docs/CROP_NAMING.md` |
| 3D scene as input (Uni3D, PointLLM), views, votes, size text, set-of-marks scene prompt, Bayes view fusion (arm G), five VLMs by size | 122 DEV and 101 TEST items (GT or SAM instances), 4 real cells | point-cloud models 0.8-16 % price; more views / votes / size text on the 8B +0.8 to +2.5 (CIs contain 0); scene prompt -10.7 [-20.9, -1.6]; the 8B chooser ignores a list that holds the truth (54.9 against 56.6); G fusion gain gone on unseen scenes (0.0 [-9.4, +8.3]); 26 of 122 items missed by every arm (falafel, gyoza, crab cake, quickbread, melons, sausages); SigLIP 2 5-view pooled top-10 recall 86.1 % exact (top-30 91.8 %) against 54.9 % for the text builder | `docs/NAME_3D.md` D1-D6 |
| A5 = FROZEN-1's naming (SigLIP 2 So400m 5-view top-10 shortlist, MiniCPM-V 4.6 closed choice) | TEST 101 items | price +5.0 [-1.0, +12.2] over the 8B B0 (not significant), exact 5 points lower; +21.8 [+13.9, +30.3] over MiniCPM-V alone; kcal per scan +7.1 [-3.7, +20.6] (no gain) | `docs/NAME_3D.md` TEST |
| Heat-map name assignment A1 (a known name set to the kept instances) | 25 / 29 scenes | 93.7 % / 89.1 % name-to-instance accuracy given the ORACLE name set; part of FROZEN-1 after A5; a different problem (assigning names, not finding them) | `docs/HEATMAP_CONSENSUS.md` Part A |
| GPT zero-shot naming (gpt-6.2-sol, gpt-6.1-terra), 3 views, names per scene, no list | 87 TUNE + 87 TEST older plated scenes; 151 MF3D single objects | TEST micro recall (judge yes) 0.179 -> 0.330 (+0.152 [+0.092, +0.208]); MF3D names +10 points, but mass and kcal not better when the model's kind overrides were honoured; never priced end to end on plated scenes, never per instance, never over a list | `results/gpt_naming/RESULTS.md` |
| GPT agent over retrieved FNDDS candidates (names, density and kind choices) | 151 MF3D single objects | names +9.9 points, kcal per 100 g 10.5 -> 5.1, but per-item kcal +4.6 [-5.6, +14.2]; 17 of 37 density adjustments closer, 19 further; kind overrides worsen mass +5.7 [+1.0, +21.3] | `results/agentic_food/RESULTS.md` via `docs/AGENT_SYSTEM_DESIGN.md` 2 |
| Ceilings of FROZEN-1's naming (oracle rows) | 21 older plates, 55 validation plates | perfect chooser over the top-10 (true name exact): -8.2 / -3.6 [-11.5, -0.0] points of per-plate error; perfect names -12.4 / -18.8 [-26.0, -14.6]; two questions to the user -20.4 (truth-chosen) / -15.4 (best rule); expected-value pricing over the raw top-5 -11.8 [-18.0, -2.8] on validation but worse on the 21 plates (a pricing change, not a name: not in this track) | `docs/AGENT_SYSTEM_DESIGN.md` 3.4, `docs/AGENT_SYSTEM_DESIGN_VAL.md` 2 |
| Name metric by LLM judges on FROZEN-1 | sealed 285, validation 95, development 21 plates | judge_ok 53.2 / 48.0 / 81.8 %; top-10 holds a judge_ok name for 66.4 % (validation) and 92.4 % (development) of the items against 48.0 % / 81.8 % chosen; re-pricing accepted-but-priced-wrong items moves the per-plate median by -0.4 / -1.4 / -7.4 | `docs/NAME_JUDGE.md` 1.1-1.7 |
| Model zoo | depth, pose, shape completion, segmentation screens | no naming arm: nothing to repeat for naming | `docs/MODEL_ZOO.md` |

What the table leaves open, and what this track tests: (1) a stronger chooser than MiniCPM-V over FROZEN-1's own shortlist (open: N1; paid: N2) priced end to end on the per-plate calorie error of 150 and more plates; (2) names from outside the shortlist (free naming, N3, and its union with the list, N4, N5); (3) whether an open model is enough (the selection rule prefers it).

## 0. Declared before any new arm was scored

Written 2026-12-04, committed before the first call of any new arm. Everything below is fixed. Where the planner's text of this track fixed a point it is quoted in substance; the details added by the worker are marked "(detail)".

### 0.1 Status of the numbers

* The spent sealed set (`results/confirm/main`, 285 plates) is DEVELOPMENT data from now on (planner, COORDINATION.md 2026-12-04 19:51); nothing chosen on it can be confirmed on it. The new sealed set of MAIN/seal2 is never run and never read here.
* A number appears in a document of this track only if a file of this track produced it. Intervals: 95 % scene-clustered percentile bootstrap, B = 10 000, numpy `default_rng`, seed 20261205, a scene (plate) is a cluster, the same draws for every arm of a table (so differences are paired).
* Plates only. Bowls never appear.

### 0.2 Data

* **Capture and arm.** FROZEN-1 = arm `FROZEN1` of the frozen scorer (`docs/FROZEN_CONFIG.md`), capture T2 (stock ring plus low ring), sensor `iphone_v2`, automatic order (not family M). Its masks, crops and volumes are fixed; an arm changes only the name of an item and the price that follows from the name (0.5).
* **Sets.** (i) V: the 95 validation plates, 381 scored items, kcal population 55 plates / 226 items (`results/frozen/val/`). (ii) D: the 21 older development plates, 66 items, kcal population 21 plates (`results/frozen/dev/`). (iii) S: the spent sealed plates, 285 plates, 1209 scored items, kcal population 98 plates / 368 items (`results/confirm/main/`), WITHOUT the items of the HOLD families: 695 FIT items (225 of them on 91 kcal-population plates), 514 HOLD items. (iv) T: the train development set (150 plates targeted, `docs/TRAIN_DEV.md`) once its frozen table exists: it is not there yet, stage 2 adds it with the commands of the hand-off; until then every table says "T not yet".
* **HOLD.** `results/frozen2/hold_families.txt` (committed by MAIN/sizepolicy, commit 4b9329bd): Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito. Checked at the time of writing: the declared rule (sort the 27 family units of `results/confirm/sealed/META.json` by name, h = sha256(name + "frozen2-hold-v1"), the 11 smallest h) reproduces the file exactly (same 11 names, same order). HOLD concerns set S only (validation, older and train families are disjoint from the sealed families, `docs/SIZE_POLICY.md` 0.4). HOLD items are excluded from every choice of this track and are scored once, after the selection (0.8), and reported separately as "families not used for fitting". (detail) Plates that hold a HOLD item stay in S (only the items are excluded; removing the plates would remove most crowded plates, as in `docs/SIZE_POLICY.md` 0.4).
* **Unit of naming (detail).** The unit an arm names is a pass-A instance of the T2 capture (the instance A5 names; its five crops are the visibility-chosen views `<inst>_<r>_dim.jpg`, r = 0..4, of the run tree's `bundle/T2/sam/<scene>/`, 896 px, the surroundings dimmed). A scored row of FROZEN1 (a scored GT item that was found) is linked to its instance by the collector's pixel link (`eval.valdev_kcal.link_instances`, the instance of the largest IoU with the GT item; `a5_inst` of `kcal_inputs.csv`; every link is used, its IoU is a column). The row's N0 name is FROZEN-1's final item name (`pred_name`, after A1); A5's own choice for the instance is `a5_name`. The link uses the ground truth and exists only for scoring and for choosing which instances the paid arms are run on; no prompt, no cluster file of an arm and no cached request holds a GT item id, a true name or a family.
* **How an arm's names reach a row (detail).** For a scored row with linked instance i: if the arm gives no name for i ("none of these", an unparseable answer, an API or server failure, or an instance that was not run) the row keeps its N0 name; if the arm's name equals `a5_name` of i at the exact level (`norm_name`) the row keeps its N0 name (so an arm that agrees with A5 reproduces N0 exactly, A1's reassignments are not undone); otherwise the row takes the arm's name. Absorbed fragments and extras (predicted items that belong to no scored row) keep their N0 name and price in every arm, exactly as in the what-ifs of `docs/NAME_JUDGE.md` 1.6.
* **Per-plate value (detail).** The scorer's per-plate calorie APE (`eval.kcal_e2e_plated`, the functions of `frozen_score.build_rows`; no formula is re-implemented): predicted total = predicted kcal of the scored rows + of their absorbed fragments + of the extras; true total = true kcal of the scored rows; on the scorer's kcal population (complete truth, no mass-suspect item) of each set. The FIT value of a plate drops its HOLD rows (and their fragments) from both totals and keeps the extras; for a plate without a HOLD row it IS the published value (identity check 0.7). The HOLD value of a plate (reported once, after the selection) is the same with only its HOLD rows.

### 0.3 Inputs of the arms

* Crops: the five crops of the instance exactly as A5 saw them. Open arms read the 896 px JPEGs from the run trees on the cluster; paid arms receive them resized to 512 px on the longer side (Lanczos), re-encoded as JPEG quality 90, detail `low`.
* Lists: the pooled top-10 = `a5/T2/lists.json` (the ten names shown to MiniCPM-V, SigLIP rank order, vocabulary V1 of 2404 table names); the pooled top-30 = `retrieval.json` `V1[:30]` (its first ten are the top-10). Scores are not shown to any model.
* Nothing else: no scene id, no path, no measured size, no truth, no other item of the plate (0.10).

### 0.4 Arms

Prompt texts are the project's own (`cropname_arms.CLOSED_PROMPT` / `OPEN_PROMPT`, dim variant) with the changes written here; `{n}` = number of crops (up to 5), `{how}` = "The food item of interest is the sharp, bright one in the centre of each image; its surroundings are blurred and darkened."

* **Chooser prompt (N1, N1w, N2, N4, N5).** "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} Which of the following food names is the best name for that one item? Candidates: {cands}. Choose exactly one candidate, copied exactly, or choose 'none of these' if no candidate is a good name for the item. The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {"name": str}" Candidates are joined by "; " in list order, the last entry is the literal `none of these`; the answer is constrained to the list (enum). Changes against the A5 prompt: the none clause and the none entry.
* **Free-naming prompt (N3, N5, X2).** "These {n} image(s) show the SAME single food item on a plate or in a bowl, from different viewpoints. {how} Name that one food item with the MOST SPECIFIC common English name a diner would use, never a category word such as 'fruit', 'vegetable', 'meat', 'food' or 'snack'. Name the item itself, not the plate and not neighbouring foods. Give your three best names, most likely first. The lighting and colours of the photos may be unusual. Do not explain. Answer with JSON only: {"name_1": str, "name_2": str, "name_3": str}" Changes against OPEN_PROMPT: three names; the four example foods of the old prompt ('kiwi', 'sweet potato', 'grilled chicken breast', 'chicken nugget') are removed because foods of the evaluation sets are among them. Names are cleaned with `cropname_arms.clean_name`; empty names are dropped.
* **Union list (N4, N5).** pooled top-10, then the free names of the same instance (in answer order, at most three) whose normalised string (`cropname_arms._n`) is not already in the list, then `none of these`.
* **N0** FROZEN-1's naming as shipped (reference). First reproduced (0.7).
* **N1 open chooser.** Qwen3-VL-32B-Instruct-FP8 (`Qwen/Qwen3-VL-32B-Instruct-FP8`, on the cluster in the shared Hugging Face cache, snapshot 4bf2c2f39c37c0fede78bede4056e1f18cdf8109, 34 GB): the strongest open vision-language model already usable on the cluster (the others there are Qwen3-VL-8B / 4B / 2B, Qwen3.5-2B, MiniCPM-V 4.6 and Food-R1; the 32B had the highest lenient accuracy in `docs/CROP_NAMING.md`). vLLM 0.31 in the `vlm` environment, temperature 0, strict JSON schema, up to five 896 px crops, the pooled top-10 plus `none of these`. On "none" (or an answer outside the list) the N0 name stays.
* **N2 API chooser.** The same prompt, list and rule with gpt-6.1-terra.
* **N3 API free naming.** gpt-6.1-terra with the free-naming prompt. The item's name is its first name (most likely first); the existing matcher maps it to a table row at pricing (`local_per100g`, level L1b, 0.5); the second and third names are not priced, they only feed N4.
* **N4 union with API.** The union list of the pooled top-10 and N3's three names of the same instance; gpt-6.1-terra chooser; "none" keeps the N0 name.
* **N5 union with open models only.** The union list of the pooled top-10 and the free names of Qwen3-VL-32B-FP8 (X2's call); Qwen3-VL-32B-FP8 chooser; "none" keeps the N0 name.
* **Oracles (reported, never selectable).** O1 perfect chooser over the pooled top-10: a row whose true name is in the list at the exact level gets it, otherwise it keeps N0; O1p the same at the price level (the first list entry that is price-equivalent to the true name, exact entry preferred); O2 perfect names: every scored row priced under its true name by the shipped rules on its own instance and volume (`docs/AGENT_SYSTEM_DESIGN_VAL.md`: equal to the oracle arm ORN_T2 for 374 of 374 items; that equality is re-checked on the rows of this track).
* **Two added arms, suggested by the table and fixed here (at most two allowed).**
  * **X1 = N1w, open chooser over the pooled top-30** (N1's prompt, model and rule; list = `V1[:30]` + `none of these`). Reason: top-30 recall is 91.8 % exact against 86.1 % at top-10 on the older GT items (`docs/NAME_3D.md` D2) and the small chooser of A5 could not use more than ten names; the 32B might. Not a repeat: the earlier 32B closed arm used a list built from the model's own open names (`docs/CROP_NAMING.md`), never the SigLIP list.
  * **X2 = N3o, open free naming alone** (Qwen3-VL-32B-FP8, the free-naming prompt, the first name priced; no list, no chooser). It is the free-naming call that N5 needs anyway (no extra compute) and gives the open counterpart of N3. Reason: the open joint answer beat the closed list by +5.7 on the 8B (`docs/NAME_3D.md` D1) and the list cap is the shortlist (D2). Not a repeat: the earlier open arms were scored per scan on 101 items and never priced through FROZEN-1's volumes.
  * X1 and X2 are selectable and count as open-only arms (0.8); they are two more arms in the multiplicity of the selection and are reported as such.
* **Reasons for the three arms that touch an earlier row.** N1 and X1 versus the 32B closed arm of `docs/CROP_NAMING.md`: that arm used a text-retrieval list from the model's own names on four crops of 69 older scenes; here the list is FROZEN-1's SigLIP 2 list, the crops are FROZEN-1's five, a "none" exit exists, and the price is FROZEN-1's volumes on 167 and more plates. N3 versus `results/gpt_naming`: names per instance from crops (not per scene), priced end to end, three names with the first one priced. N2 and N4 are new (a paid chooser over a list; the earlier GPT-over-candidates study was single objects with density and kind choices).

### 0.5 From a name to a number

* Every name is priced through the existing tables with the pipeline's own code: `foodscan.main._price` on an item whose kind comes from the name (`density_table.infer_kind`), whose mass volume is `volume.carved_mass_volume(pipeline volume, kind)` for items on the carve path (the envelope for plane-closed items, which keep it), then `density_table.estimate_mass` and the nutrition table (`nutrition.local_per100g`, L1b matching). The inputs of an item are the saved fields of the collector's `kcal_inputs.csv` (`pred_volume_ml`, `volume_envelope_ml`, `mass_volume_ml`, `footprint_cm2`, `height_mm`, `pred_kind`). Re-pricing a row under its own N0 name must reproduce its published kcal (0.7).
* A name without a table row is priced by the pipeline's own fallback (the cached LLM ingredient breakdown of `kcal_cache.json` of the run tree, computed by the pipeline's Qwen3-VL-8B for names not yet cached, then the flagged generic median), the same for every arm. That is part of FROZEN-1's pricing path (N0's gyoza is priced this way), not a number typed by a model in the naming stage.
* Nothing else changes: volumes, kinds beyond the name, densities and the nutrition tables are the pipeline's.

### 0.6 Metrics

* Per item (scored rows, FIT items): the right name at the registered **exact** and **price** levels (`eval.cropname_core.match_level`, the scorer's columns) and at the level **both judges accept** = exact OR (J1 ok AND J2 ok), J1 = gpt-6-luna, J2 = gpt-6.2-sol, effort low, through `pipeline/eval/name_judge.py` and its committed cache `results/namejudge/judgments.jsonl` with the rubric of `docs/NAME_JUDGE.md` 0.3 (hash ec7c60256a6b); (true name, predicted name) pairs not in the cache are judged on the fly with the same rubric and appended to the cache (spend booked to this track). Reported as percent of scored FIT items with scene-clustered intervals and paired differences to N0.
* Per plate (primary): the per-plate calorie APE of 0.2, median over the plates of a set, signed median as a secondary, mean APE as a secondary.
* Also reported: how many rows each arm changed against N0, how many answered "none", how many failed (API or server error, unparseable), tokens and spend per arm.

### 0.7 Identity checks (stop rule)

Before any new arm is scored, N0 is reproduced on every set from the files of this track's own pipeline: (a) per row `exact` and `price` of the re-matched `pred_name` equal the published columns of `rows_items.csv` (every FROZEN1 row of V, D, S); (b) the full-plate APE (no row dropped, extras included) of every kcal-population plate equals the published `tot_k_ape` of `rows_scenes.csv` to 1e-9, and the medians with their intervals equal `summary.json` `per_plate_kcal_ape`; (c) re-pricing every scored row under its own N0 name reproduces its `pred_kcal` (relative difference below 1e-9 for rows priced from a table row, and equal for rows priced from the cached fallback); (d) O2 reproduces ORN_T2's published per-row kcal on the rows whose volume is unchanged. If any check fails, stop and report; no arm is scored.

### 0.8 Selection

* **Primary** = median per-plate calorie APE. FIT plates = the kcal-population plates of V (55), D (21), S (91 plates with FIT rows; HOLD rows dropped as in 0.2) and, when it exists, T. An arm is compared with N0 on the FIT plates it covers (the paid arms may cover a subset, 0.9; open arms cover all).
* An arm **qualifies** if (a) on the pooled FIT plates its paired difference to N0 (median of the arm's plate values minus median of N0's, same plates) has a scene-clustered 95 % percentile bootstrap interval entirely below 0 (upper end < 0), and (b) it is not worse than N0 by more than 2.0 points on any single set (the same difference of medians computed on V, on D, on S-FIT, on T, each at its point value, at most +2.0).
* Among qualifying arms the **best arm** is the one with the lowest pooled median (on the plates covered by all arms compared). If an open-only arm (N1, N5, and the open arms X1 and X2) qualifies and is within 2.0 points of the best arm's pooled median, the open-only arm with the lowest pooled median is selected for FROZEN-2 and the best paid arm is reported as "what a paid model would add"; otherwise the best arm is reported and the planner decides with the owner. If nothing qualifies, N0 stays.
* Oracles are never selectable. The selection is written to `results/namer2/selection.json` and committed BEFORE the HOLD items are scored; the scoring tool refuses to score HOLD rows if that file is not in the committed tree. The HOLD scoring is run once, for the selected arm and N0 (and the oracles), and reported as "families not used for fitting".
* Multiplicity: seven selectable arms (N1, N2, N3, N4, N5, X1, X2) are compared with N0 without correction; "qualifies" is a development decision, not a confirmation. The sealed confirmation of FROZEN-2 is a new sealed set.

### 0.9 Paid arms: key, budget, pilot, sampling

* **Key (hard rules).** The key is in `/home/nate/Desktop/openai.env`; it is read at run time into process memory only (the environment is ignored on purpose, as in `name_judge.load_key`); never printed, never written to a file, log, cache, commit or command line; never copied to the cluster (paid arms run on this machine only); exception text and saved requests are scrubbed (`name_judge.scrub`, `kcalpath_llm.redact`; image bytes are saved as hashes); no other key. A test checks that no 12-character window of the key is in any file written by the tool.
* **Models and settings.** gpt-6.1-terra for N2, N3, N4 (prices per 1M tokens: 1.00 input, 0.05 cached input, 5.00 output, `docs/NAME_JUDGE.md` 0.5); Responses API through `kcalpath_llm.OpenAIResponsesBackend`, strict JSON schema, reasoning effort low, no temperature (none of the models accepts one), `store` false, max output tokens 2000, five crops in one user message after the instructions, request cache and ledger of the project's convention under `/home/nate/data/foodseg_main/namer2/llm_cache/`, `spend.json` next to it (project total = 5.412042 USD recorded before this track + this track's ledger; project cap 75 USD).
* **Cap.** 15 USD for this track, of which 2.0 USD are reserved for the judge calls of stage 2. Before every batch the tool estimates its cost from the tokens per item measured so far (150 % safety factor), and refuses to send a batch that would take the track total (ledger) past 13.0 USD. A hard stop in the client also refuses at the cap.
* **Pilot.** 40 scored rows of V drawn with seed 20261204 (rows of V only, drawn before any answer exists); the pilot runs N2 and N3 on their instances with the declared setting; only tokens, cost per item, parse rate and cache behaviour are read from it, not accuracy; its answers stay in the cache and are reused by the full run (the request is identical). A token probe re-sends three of the pilot instances at detail `high` for token counts only (their answers are not used).
* **Sizing.** The cost of the full paid runs is projected from the pilot's measured tokens per item. Order of coverage: all of V, all of D, the S FIT instances of the 91 kcal-population plates, then the S FIT instances of the other FIT plates in a seeded random plate order (seed 20261204), as far as the cap allows, whole plates only. If the projected cost of N2 + N3 + N4 on all FIT instances of V, D and S fits under the cap, they are all run. The instances of HOLD items and of the train set get paid names only for the selected paid arm after the selection (stage 2), within the reserve. Paid arms are compared with N0 on the plates they cover.
* N4 needs N3's names of the same instance, so N3 is run before N4 on the same instances.

### 0.10 No leakage

Prompts hold only item crops and candidate names. Never the true name, a scene id, a file path, the project name or personal data. The instance tables handed to the arms (`instances.jsonl`) hold the instance key, the crop file names, the lists and A5's choice, and nothing derived from the ground truth. A test runs every prompt builder on a planted row and asserts the absence of the planted scene id, path and name strings.

### 0.11 What stage 1 looks at

Stage 1 does not score, compare or eyeball arms. It reads only the sanity check of the hand-off: a handful of items per arm (the answer is a food name or "none", the cache works, tokens and costs are as estimated), the pilot's tokens and cost, and the identity checks of 0.7.

## A. Amendments (dated; section 0 above is never edited)

**A1 (2026-12-04 21:19 CST, worker; before any arm produced a name; no arm has been called).** Identity check 0.7(c), rows priced from the cached fallback: "equal" is replaced by "relative difference below 1e-12". Reason: on the 21 older development plates 2 of the 68 rows with a stored kcal (both `potstickers`, priced from the cached LLM ingredient breakdown) differ from the stored value by one unit in the last place (relative 1.7e-16 and 1.4e-16) when the check runs under the local CPython 3.10.12. `foodscan.kcal_fallback` takes a mass-weighted mean with the builtin `sum()`, which CPython compensates from 3.12 on; the cluster's collector environment runs 3.12, and under a local CPython 3.12.16 all 3 development fallback rows are bit-identical (`results/namer2/identity/evidence_dev_fallback_cpython312.txt`). Checks (a) and (b), the two that the planner's brief names (name levels and per-plate calorie error), pass exactly: 381 and 66 rows equal to the published columns, every plate value equal to the published `tot_k_ape` to 4e-14, medians and intervals equal to `summary.json`; (c) passes on the validation rows. Nothing else in section 0 changes. Files: `results/namer2/identity/`.

**A2 (2026-12-04 22:00 CST, worker; before any arm was scored).** Paid arms (N2, N4): a candidate name that contains a double quote is sent with the quote replaced by an apostrophe in the enum of the answer schema, because the API's strict schema validator rejects a double quote inside an enum string (HTTP 400 on 5 of the 695 sealed N2 calls of the first pass; the names are three variants of `chicken "wings"` of the vocabulary V1, present in the top-10 of 10 sealed instances and in no validation or development instance). The prompt text still shows the original names; the answer is mapped back to the original candidate by the project's normalisation (`cropname_arms._n` drops punctuation). The open arms (vLLM) take the names unchanged and had no error. The failed instances are re-sent with the fix; nothing else changes. Code: `namer2_api.safe_enum`, test `test_safe_enum_replaces_the_double_quote_and_the_answer_maps_back`.

**A3 (2026-12-04 22:25 CST, worker; before any arm was scored).** Detail of 0.2 found while building the scorer (`namer2_score.py`): a row whose arm name equals its N0 name at the exact level (`cropname_core.norm_name`) is not re-priced, it keeps N0's stored price, so an arm that never changes a name reproduces N0 to the last bit; a row is "changed" when its new name differs from N0's name at the exact level. The name of a free-naming record is its `choice`, or its first free name when the record has no `choice` (the paid runner writes the free names into `names` only). The oracle O1 and O1p go through the same row rule, O2 does not (it is the oracle arm ORN_T2 of 0.4). Nothing else changes.

**A4 (2026-12-06 21:49 CST, planner; before any table of stage 2 exists: `score` has not run and no arm has been scored).** Local pricing under CPython 3.10: inside `namer2_price.setup_pricing()`, when the interpreter is older than 3.12, the module `foodscan.kcal_fallback` is given a module-level `sum` that reproduces the float `sum()` of CPython 3.12 (the compensated summation of its `builtin_sum_impl`). Nothing under `pipeline/foodscan/` is edited. Reason: the pipeline of record (the cluster's collector and fallback job, CPython 3.12) priced the 32 new names. One of them, `macaron`, is priced there from its first-round ingredient answer: the matched share is 0.3 + 0.3 + 0.1 + 0.1 = 0.8, which meets the threshold `MIN_MATCHED` of 0.8 (363.0 kcal per 100 g in the job's report). The plain float sum of CPython 3.10 gives 0.7999999999999999 for the same four numbers, misses the threshold by one unit in the last place, and asks for a repair answer that the pipeline of record never needed and that does not exist. This is the cause named in A1 (the builtin `sum()` of 3.10 against 3.12), here turning a priced name into an unpriceable one; the scorer prices every changed row of a covered plate and therefore cannot run. `macaron` is the arm name of three sealed FIT rows (X2 twice, N5 once), none of them on the calorie population. Conditions, all checked before the shim is used, each with an evidence file under `results/namer2/identity/`: (i) the shim equals the builtin `sum` of a local CPython 3.12 bit for bit on 100 000 random float lists (0 to 50 items, mixed magnitudes and signs, some with cancelling pairs) and on every share and weight list that the pricing of the merged cache passes to `sum`; (ii) with the shim, every one of the 32 new names is priced locally from the same round and by the same kind (`llm_ingredients` or `generic`) as in the cluster job's report, and its price per 100 g equals the report's value bit for bit; a value that differs is listed and must be within the 1e-12 of A1; a name priced on one side and not on the other fails the condition; (iii) the identity checks of 0.7 are run again with the shim: (a) and (b) pass exactly as before, and in (c) the rows that differed by one unit in the last place under 3.10 (A1) are now equal, while no row that was equal changes; (iv) the track's tests pass, with new tests for the shim (the four macaron shares give exactly 0.8; a list on which the compensated and the plain sum differ; integers and an empty list behave as the builtin). If (i), (ii) or (iii) fails the shim is not used, and the stage stops and reports. Not allowed: a typed cache entry for the repair round of `macaron`, pricing it by the generic median, or leaving the three rows out. The tolerance of A1 stays as written; it is not tightened after the fact. Nothing else in section 0 changes.

## 1. Stage 1 log (worker, 2026-12-04; every number below comes from a file of this track, named in the text)

Nothing in this section scores, compares or ranks an arm: it records what was built and run, the identity of N0 and the sizes and costs of the runs. The results are section 2, written by stage 2 (a fresh agent that reads `/home/nate/data/foodseg_main/namer2/STATUS.md`).

### 1.1 Built (new files only; no sealed file touched, `scripts/famm_seal_check.py` before every commit; 192 offline tests pass, one opt-in test skipped)

| file | what | tests |
|---|---|---|
| `pipeline/eval/namer2_core.py` | prompts (verbatim of 0.4), schemas, union list, answer parsers, the row rule, file layout | `test_namer2_core.py` (10) |
| `pipeline/eval/namer2_data.py`, `scripts/nm2_fetch.sh` | instance tables from the fetched A5 files (no ground truth in them) and the coverage plan of the paid arms | `test_namer2_core.py` |
| `pipeline/eval/namer2_open.py`, `scripts/bouchet/nm2_{deploy.sh,gpu.sbatch,py.sbatch}` | open arms X2, N1, X1, N5 on the cluster (Qwen3-VL-32B-FP8 through vLLM), deploy of a committed state, GPU job, CPU module runner | `test_namer2_open.py` (19) |
| `pipeline/eval/namer2_api.py`, `scripts/nm2_api_run.sh` | paid arms N2, N3, N4 (gpt-6.1-terra): key read at run time only, cache and ledger, 13 USD stop before the cap, resume, pilot | `test_namer2_api.py` (59, one opt-in real-key scan) |
| `pipeline/eval/namer2_price.py` | a row priced under a new name by the pipeline's own code; plate values through the scorer's functions; the identity checks of 0.7 | `test_namer2_price.py` (24) |
| `pipeline/eval/namer2_judge.py` | judges the (true, predicted) pairs that are not in the committed cache with J1 and J2, registers the runs additively, levels with a hard error on a missing verdict | `test_namer2_judge.py` (33) |
| `pipeline/eval/namer2_fallback.py`, `scripts/bouchet/nm2_kfb.sbatch` | the pipeline's kcal fallback for new names without a table row (cluster, Qwen3-VL-8B) | covered by the price tests (cache-only mode) |
| `pipeline/eval/namer2_score.py` | prepare / score / select / hold of 0.2, 0.6, 0.8 | `test_namer2_score.py` (47) |

### 1.2 Data and runs

* Instance tables (`NM2/data/<set>/instances.jsonl`): validation 391 pass-A instances (1933 crops), older development 70 (342), spent sealed 1320 (6539); crops and A5 files fetched read-only from `$S/valdev/main`, `$S/frozen/dev`, `$S/frozen/confirm/main` by `scripts/nm2_fetch.sh` (about 0.5 GB). The sealed collector (`eval.valdev_kcal collect`, arms FROZEN1 and ORN_T2, job nm2_collect 35772584, 29 minutes of CPU) reproduced the published rows (`collect_check_sealed.json`: identical to the scorer's rows; 2418 scored rows, all linked to an instance; 0 fragment rows, 225 extra rows; 0 derive-mass mismatches).
* Paid coverage plan (`namer2_data.py plan`, `coverage.json`): all FIT instances: validation 381, development 66, sealed FIT 695 (225 on the kcal-population plates, 470 on the other FIT plates), 1142 instances on 386 plates; HOLD instances are in no paid plan. N2, N3, N4 were run on all of them; no record has status error (the five sealed calls that failed on a double quote were re-sent after amendment A2).
* Open arms: job nm2_gpu 35772665 (1 x H100, started 22:22 EST, wall 3465 s, commit 012c7991); X2, N1, X1, N5 over all 1781 instances, 0 error records; the counts of every (arm, set) are in `results/namer2/stage1/DONE_open.txt`.
* Pilot (`results/namer2/stage1/pilot_report.json`): 40 validation instances drawn with seed 20261204, N2 and N3 at the declared setting (512 px crops, detail low, effort low): N2 1761 input and 40.5 output tokens per call, 0.00196 USD per instance; N3 1744 and 94.5 tokens, 0.00222 USD per instance; parse rate 1.0 for both. The token probe (three pilot instances at detail high) gave the same prompt tokens as detail low (ratio 1.0).
* Spend (`NM2/spend.json`): 7.018876 USD of the track's 15 USD at the end of the paid runs (3378 calls); project total 5.412042 + 7.018876 = 12.430918 USD of 75. The judge calls of stage 2 and the paid names of the selected paid arm for HOLD instances come out of the remaining 7.98 USD (2.0 USD reserved).
* Names that need the pipeline's kcal fallback (no table row, not in the three run trees' caches): 32 (`results/namer2/stage1/need_fallback.txt`), job nm2_kfb 35777769 submitted (pending at the time of writing); 1055 (true, predicted) pairs of the FIT rows are not exact and wait for the judges (`NM2/scored/judge_pairs_fit.tsv`).

### 1.3 Identity of N0 (0.7, with A1; `results/namer2/identity/identity_<set>.md`)

| set | (a) names, exact and price | (b) plate values, medians and intervals | (c) re-pricing under the own name | (d) O2 against ORN_T2 (report) |
|---|---|---|---|---|
| validation | PASS, 381 rows | PASS, 55 plates, largest difference 4.3e-14 | PASS, 388 rows | 376 comparable, 368 agree, 8 disagree |
| older development | PASS, 66 rows | PASS, 21 plates, 2.2e-14 | PASS, 68 rows (2 fallback rows at one ulp, A1) | 59 comparable, 59 agree |
| spent sealed | PASS, 1209 rows (1207 found) | PASS, 98 plates, 4.3e-14 | PASS, 1309 rows (9 of 36 fallback rows at one ulp, A1) | 1053 comparable, 997 agree, 56 disagree |

The rows that disagree in (d) are rows where ORN_T2's own name is not the true name (A1 swaps two names inside ORN_T2); priced under ORN_T2's own name they reproduce its kcal in every case (sealed: 56 of 56, validation: 8 of 8). The carve / plane rule of `price_row` agrees with the published carve flag on 1309 of 1309 sealed rows (validation 388 of 388).

### 1.4 What differs from the brief, and why

* Three dated amendments (A1 tolerance for one-ulp fallback rows, A2 quote in an enum entry, A3 row rule detail), each written before any arm was scored.
* The first outputs of every arm were looked at only as a sanity check (a handful of records: names are food names or "none of these", counts and tokens as estimated); N1, X1 and N5 were seen from the running job, X2 and N1 were complete when the check was made.
* A worker agent smoke-tested `namer2_api.py run` once against the real tree without knowing that a plan file existed: the tool read the key file into process memory as designed, no request was sent (the batch failed before any call), nothing was printed or cached, spend 0; the stray lock file was removed.
* Wording of 0.9: "five crops in one user message after the instructions": there are no separate instructions; the user message of a paid call is the five crops followed by the prompt text of 0.4 (the order of the A5 call), the Responses request has no `instructions` field.
* The paid records of the free arm N3 hold the free names in `names` and no `choice`; the scorer takes the first name (A3).
* The train development set has no frozen table yet: its arms and its identity wait (STATUS.md lists the commands).

<!-- NM2-TABLES:begin (written by pipeline/eval/namer2_doc_tables.py from results/namer2/*.json; do not edit by hand) -->

## 2. Stage 2: results (worker MAIN/namer2 stage 2b, 2026-12-06; every number of this section is in a file of `results/namer2` or is a quotient or sum of such numbers, written out; the section is rendered from those files by `pipeline/eval/namer2_doc_tables.py` and a test checks it)

### 2.1 In short

* **Selection (0.8; `results/namer2/selection.json`): decision `n0_stays`.** Of the seven selectable arms 0 qualify, so the shipped naming N0 (FROZEN-1: SigLIP 2 top-10 shortlist, MiniCPM-V choice) stays. N1 (open chooser, Qwen3-VL-32B-FP8 over the pooled top-10 and `none of these`) is the closest: median per-plate calorie error 19.1 [16.8, 23.3] against 26.6 [22.7, 32.0] for N0 on the 167 FIT plates with a calorie truth (V 55, D 21, S-FIT 91), difference -7.6 [-13.7, -2.3] points; it is better on V (-8.7 [-17.8, -3.5]) and S-FIT (-12.2 [-16.4, -0.3]) and worse on D (+5.8 [-7.3, +28.4], 21 plates), which breaks the guard (b) (at most +2.0 points on every set). N2 (paid chooser gpt-6.1-terra over the same list) is second, pooled -5.4 [-11.2, -0.7], and breaks (b) on D (+15.1 [-15.6, +38.4]). N3, N4, N5 and X1 have pooled intervals that include 0 (-4.0 [-11.9, +3.7], -0.5 [-9.0, +7.5], -1.5 [-7.7, +4.8], -1.5 [-9.3, +3.6]); X2 is worse than N0 (+9.0 [+0.6, +16.9]).
* **Name accuracy does not follow the calorie error.** Items whose name both judges accept (or exact), pooled over V, D and S-FIT (1142 items): N0 46.8 %, N1 37.0 % (difference to N0 -9.8 [-12.5, -7.1] points), N2 50.2 % (difference to N0 +3.4 [+0.9, +6.0] points), N3 51.6 % (difference to N0 +4.8 [+1.9, +7.8] points), N4 51.2 % (difference to N0 +4.5 [+1.6, +7.4] points), N5 34.8 % (difference to N0 -12.0 [-15.0, -8.9] points), X1 35.2 % (difference to N0 -11.6 [-14.3, -8.7] points), X2 35.5 % (difference to N0 -11.3 [-14.4, -8.2] points). The paid arms (N2, N3, N4) name better than N0 at that level, the open arms worse; N1, with the lowest calorie error, also has lower exact-level and price-level accuracy than N0 (exact 17.9 against 27.5 %, price 27.0 against 36.1 %; Table 2.2). N1's gain is therefore not a gain in right names by any name metric of this track.
* **The secondaries declared in 0.6.** Pooled signed median error of the plate total: N0 -11.9 [-19.2, -3.8] (under-estimate), N1 -2.9 [-8.1, +1.8], O2 (every item under its true name) +1.3 [-1.2, +4.3]; on the HOLD plates N0's is +0.1 [-10.4, +16.3]. Mean per-plate APE, pooled: N0 34.9 [30.0, 40.3], N1 30.4 [25.4, 35.9] (-4.5 [-9.0, -0.1]), N2 28.8 [24.7, 33.3] (-6.1 [-11.9, -0.4]), N3 27.5 [24.4, 30.6] (-7.4 [-12.9, -2.2]): the declared primary (median) and this secondary do not rank the arms alike, and N1's median gain comes with a shift of the signed median towards zero.
* **HOLD (once, after the committed selection; families not used for fitting).** Because N0 stayed, only N0 and the oracles were scored: N0 median per-plate APE 33.6 [23.6, 43.3] on 71 plates (514 items; names exact 35.0 %, price 51.8 %, both judges 55.6 %); the oracle O2 -12.4 [-23.5, -4.2] points against N0. No arm other than N0 has a HOLD result.
* **What a paid model adds over the best open arm.** N2 minus N1 (median per-plate APE, paired): pooled +2.2 [-2.2, +5.8], V +2.7 [-2.1, +7.4], D +9.3 [-17.1, +25.8], S-FIT +3.2 [-5.3, +10.1]: every interval contains 0 and the point values favour the open arm. On the judged name level the paid arms are better (N2 50.2 %, N1 37.0 %). Cost: N2 0.00198 USD per instance (0.00585 USD per FIT plate; with all 1781 instances on 401 plates, 4.44 per plate, about 0.0088 USD per plate); N3 + N4 0.00425 USD per instance.
* **For the pre-registration of the second sealed set.** By the declared rule the arm to name in advance is **N0** (the shipped FROZEN-1 naming, nothing new to run). If the planner wants a challenger, the arms whose pooled interval lies below 0 are N1 (open, no API cost, the larger pooled gain) and N2 (paid, the better judged names); both break the guard (b) on D. What a run of N1 or N2 needs is in 2.7 and where the evidence for them is thin in 2.8.

### 2.2 What was run in stage 2

* The cluster fallback job nm2_kfb priced the 32 names without a table row (27 from an LLM ingredient breakdown, 5 by the flagged generic median); merged into `inputs/caches/kcal_cache_all.json`. `prepare` then still reported **1** name that needed the fallback (`macaron`, the arm name of three FIT rows of the sealed set: `stage2/prepare_before_A4.log`): the cause is the builtin `sum()` of the local CPython 3.10 against the pipeline of record's 3.12 (amendment A1's cause, here turning a priced name into an unpriceable one). The planner ruled amendment A4 (inserted verbatim, commit 66cb5442): `setup_pricing()` gives `foodscan.kcal_fallback` CPython 3.12's float `sum()` below 3.12 (`pipeline/eval/namer2_sum312.py`, commit cdab20c4; nothing under `pipeline/foodscan/` is edited).
* The conditions of A4 (`results/namer2/identity/a4_*`, command `bash scripts/nm2_a4_evidence.sh`): (i) the shim differs from the builtin `sum()` of CPython 3.12.16 on 0 of 100000 random float lists (under 3.10; 0 when run by 3.12 itself) while the plain sum differs on 62499, and on 0 of the 333 lists that the pricing of the merged cache passes to `sum` (the plain sum differs on 41); (ii) 32 of 32 new names have the same kind, the same rounds and a price per 100 g bit for bit equal to the job's report (without the shim 29; `macaron` changes kind); (iii) the identity checks of 0.7 re-run with the shim: (a) and (b) identical to the committed reports, and in (c) the rows that differed by one unit in the last place are equal (2 of D, 9 of S) while 0 rows that were equal changed; (iv) the track's tests: 238 passed, 1 skipped (the opt-in real-key scan). All four hold, so the shim was used. `prepare` then reported **0** names that need the fallback (`stage2/prepare_after_A4.log`).
* Judge verdicts: J1 (gpt-6-luna) and J2 (gpt-6.2-sol) judged the 651 pairs that the committed cache lacked (1051 unique pairs, 400 already cached; 27 requests each), 0.0092 + 0.1618 USD (`stage2/judge.log`, commit 81d3fb73).
* `score` (identity gate (a), (b), (c) PASS on V, D, S-FIT, `results/namer2/tables.md`), `select` and the descriptive `pairs` were run and committed (commit 313540ec) before any HOLD row was read; then `hold` once (commit 7242afc0). The first `score` run did not write the secondaries that 0.6 declares (signed median, mean APE); they were added to the scorer (tables B2 to B4) and `score` was run again: every primary number is bit-identical to the first run. `pairs` (paid against open arms, cost) was added as a descriptive subcommand: `select` does not read it.
* A redo from the repository alone (`bash scripts/nm2_redo_score.sh`, inputs in `results/namer2/inputs`) reproduced `tables.json`, `selection.json` and `pairs.json` (largest numeric difference 0; `stage2/redo.log`).
* The train development set T (150 plates targeted, 0.2 (iv)) is **not yet**: no FROZEN-1 chain run exists for it and the planner decided on 2026-12-06 not to wait for one, so every table here is V, D and S-FIT only.

### 2.3 Tables

**Table 2.1. Per-plate calorie error against N0 (FIT plates; median per-plate APE in percent; differences in percentage points, arm minus N0, paired; 95 % intervals; negative is better; T not yet).**

| arm | pooled median APE [interval] (n 167) | pooled diff to N0 [interval] | V diff (n 55) | D diff (n 21) | S-FIT diff (n 91) | (a) upper end < 0 | (b) worst set diff (within +2.0) | qualifies |
|---|---|---|---|---|---|---|---|---|
| N0 | 26.6 [22.7, 32.0] | - | - | - | - | - | - | - |
| O1 | 23.8 [19.6, 27.7] | -2.9 [-8.4, +0.2] | -3.6 [-11.9, -0.0] | -7.4 [-15.7, +6.6] | -3.8 [-8.7, +5.8] | oracle | oracle | never selectable |
| O1p | 22.2 [19.0, 27.4] | -4.4 [-9.8, +0.0] | -4.9 [-11.9, -0.2] | -7.4 [-16.6, +7.9] | -3.8 [-12.2, +10.1] | oracle | oracle | never selectable |
| O2 | 11.7 [8.9, 14.7] | -14.9 [-22.1, -10.2] | -18.8 [-26.1, -14.6] | -12.3 [-22.4, +7.9] | -9.1 [-17.9, +5.9] | oracle | oracle | never selectable |
| N1 | 19.1 [16.8, 23.3] | -7.6 [-13.7, -2.3] | -8.7 [-17.8, -3.5] | +5.8 [-7.3, +28.4] | -12.2 [-16.4, -0.3] | yes | +5.8 (no) | no |
| N2 | 21.3 [19.4, 24.5] | -5.4 [-11.2, -0.7] | -6.1 [-14.4, -1.5] | +15.1 [-15.6, +38.4] | -9.0 [-14.4, +1.9] | yes | +15.1 (no) | no |
| N3 | 22.7 [16.9, 30.3] | -4.0 [-11.9, +3.7] | -9.4 [-18.7, -0.8] | -6.2 [-19.7, +13.9] | +0.8 [-5.9, +9.8] | no | +0.8 (yes) | no |
| N4 | 26.1 [21.4, 33.0] | -0.5 [-9.0, +7.5] | -4.7 [-17.4, +6.5] | +1.1 [-11.9, +24.5] | +1.5 [-8.1, +12.2] | no | +1.5 (yes) | no |
| N5 | 25.1 [21.7, 31.3] | -1.5 [-7.7, +4.8] | +1.2 [-8.3, +12.1] | +1.5 [-7.4, +39.0] | -6.1 [-12.7, +4.7] | no | +1.5 (yes) | no |
| X1 | 25.1 [19.7, 29.3] | -1.5 [-9.3, +3.6] | -6.6 [-14.0, +2.5] | +8.9 [-0.8, +33.6] | -6.1 [-10.6, +4.4] | no | +8.9 (no) | no |
| X2 | 35.7 [30.9, 42.5] | +9.0 [+0.6, +16.9] | +17.0 [+0.9, +27.2] | +4.7 [-7.4, +25.9] | +2.4 [-1.9, +14.8] | no | +17.0 (no) | no |

**Table 2.2. Name accuracy on the scored FIT items of the covered plates (percent of items, pooled over V, D, S-FIT; both judges = exact or accepted by both judges).**

| arm | items | exact | price | both judges | both judges: diff to N0 (points) | both judges V | both judges D | both judges S-FIT |
|---|---|---|---|---|---|---|---|---|
| N0 | 1142 | 27.5 [24.6, 30.5] | 36.1 [32.9, 39.3] | 46.8 [43.5, 50.0] | - | 48.0 | 80.3 | 42.9 |
| O1 | 1142 | 55.1 [52.1, 58.0] | 59.1 [56.0, 62.1] | 61.2 [58.1, 64.2] | +14.4 [+12.2, +16.7] | 61.7 | 84.8 | 58.7 |
| O1p | 1142 | 55.1 [52.1, 58.0] | 64.7 [61.8, 67.6] | 61.7 [58.7, 64.8] | +15.0 [+12.7, +17.4] | 62.7 | 86.4 | 58.8 |
| O2 | 1142 | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | 99.9 [99.7, 100.0] | +53.2 [+50.0, +56.4] | 100.0 | 100.0 | 99.9 |
| N1 | 1142 | 17.9 [15.5, 20.2] | 27.0 [24.2, 29.8] | 37.0 [33.9, 40.0] | -9.8 [-12.5, -7.1] | 40.7 | 63.6 | 32.4 |
| N2 | 1142 | 23.6 [21.0, 26.2] | 37.9 [34.8, 40.9] | 50.2 [47.1, 53.2] | +3.4 [+0.9, +6.0] | 54.6 | 71.2 | 45.8 |
| N3 | 1142 | 22.8 [20.0, 25.5] | 38.0 [34.8, 41.2] | 51.6 [48.7, 54.5] | +4.8 [+1.9, +7.8] | 52.8 | 59.1 | 50.2 |
| N4 | 1142 | 14.9 [12.7, 17.0] | 34.0 [30.9, 37.1] | 51.2 [48.3, 54.1] | +4.5 [+1.6, +7.4] | 52.8 | 56.1 | 49.9 |
| N5 | 1142 | 12.5 [10.5, 14.6] | 25.0 [22.2, 27.9] | 34.8 [31.8, 37.8] | -12.0 [-15.0, -8.9] | 34.9 | 54.5 | 32.8 |
| X1 | 1142 | 18.2 [15.9, 20.6] | 26.5 [23.9, 29.2] | 35.2 [32.2, 38.2] | -11.6 [-14.3, -8.7] | 39.1 | 57.6 | 30.9 |
| X2 | 1142 | 17.4 [15.2, 19.8] | 28.5 [25.7, 31.5] | 35.5 [32.5, 38.4] | -11.3 [-14.4, -8.2] | 31.8 | 51.5 | 36.0 |

**Table 2.3. The secondaries declared in 0.6 (pooled over the 167 FIT plates).**

| arm | signed median error, pooled (percent; negative = under-estimated) | diff to N0 (points) | mean APE, pooled (percent) | diff to N0 (points) |
|---|---|---|---|---|
| N0 | -11.9 [-19.2, -3.8] | - | 34.9 [30.0, 40.3] | - |
| O1 | -4.4 [-9.6, +0.2] | +7.4 [+1.3, +12.8] | 32.7 [27.8, 38.0] | -2.2 [-6.0, +1.3] |
| O1p | -3.4 [-7.6, +0.3] | +8.5 [+1.3, +14.1] | 32.8 [27.8, 38.2] | -2.1 [-6.2, +1.7] |
| O2 | +1.3 [-1.2, +4.3] | +13.2 [+5.8, +20.4] | 22.1 [18.5, 26.0] | -12.8 [-18.1, -7.5] |
| N1 | -2.9 [-8.1, +1.8] | +9.0 [+1.1, +16.0] | 30.4 [25.4, 35.9] | -4.5 [-9.0, -0.1] |
| N2 | -5.7 [-11.8, +1.6] | +6.2 [-1.9, +13.5] | 28.8 [24.7, 33.3] | -6.1 [-11.9, -0.4] |
| N3 | -16.7 [-24.0, -11.7] | -4.8 [-14.3, +2.9] | 27.5 [24.4, 30.6] | -7.4 [-12.9, -2.2] |
| N4 | -17.9 [-22.7, -10.7] | -6.0 [-15.3, +3.3] | 30.9 [27.3, 34.7] | -4.0 [-10.2, +2.0] |
| N5 | -11.4 [-18.5, -6.7] | +0.5 [-8.7, +7.8] | 37.3 [31.8, 43.5] | +2.4 [-3.1, +8.1] |
| X1 | -2.7 [-8.1, +6.1] | +9.2 [+1.3, +18.4] | 33.9 [29.0, 39.3] | -1.0 [-5.4, +3.4] |
| X2 | -23.6 [-30.9, -13.5] | -11.7 [-20.7, -2.7] | 42.7 [37.4, 48.4] | +7.8 [+2.2, +13.5] |

**Table 2.4. Selection of 0.8 applied to the stored per-plate values (selection.json: decision `n0_stays`, selected `N0`).**

| arm | kind | plates | pooled diff to N0 [interval] | (a) upper end < 0 | difference of medians per set (point values; (b) needs at most +2.0 on each) | (b) | qualifies |
|---|---|---|---|---|---|---|---|
| N1 | open-only | 167 | -7.6 [-13.7, -2.3] | yes | val -8.72 / dev +5.75 / sealed -12.22 | no | no |
| N2 | paid | 167 | -5.4 [-11.2, -0.7] | yes | val -6.06 / dev +15.10 / sealed -9.00 | no | no |
| N3 | paid | 167 | -4.0 [-11.9, +3.7] | no | val -9.36 / dev -6.19 / sealed +0.82 | yes | no |
| N4 | paid | 167 | -0.5 [-9.0, +7.5] | no | val -4.67 / dev +1.10 / sealed +1.50 | yes | no |
| N5 | open-only | 167 | -1.5 [-7.7, +4.8] | no | val +1.20 / dev +1.45 / sealed -6.08 | yes | no |
| X1 | open-only | 167 | -1.5 [-9.3, +3.6] | no | val -6.64 / dev +8.95 / sealed -6.08 | no | no |
| X2 | open-only | 167 | +9.0 [+0.6, +16.9] | no | val +17.01 / dev +4.70 / sealed +2.43 | no | no |

**Table 2.5. HOLD, scored once after the selection was committed: families not used for fitting (N0 and the oracles; no arm was selected).**

| arm | median APE [interval] (n 71 plates) | diff to N0 | signed median | exact (514 items) | price | both judges |
|---|---|---|---|---|---|---|
| N0 | 33.6 [23.6, 43.3] | - | +0.1 [-10.4, +16.3] | 35.0 [31.0, 39.1] | 51.8 [47.5, 56.1] | 55.6 [51.2, 60.3] |
| O1 | 23.6 [18.3, 35.7] | -10.0 [-17.2, +0.0] | -5.5 [-11.5, +6.4] | 71.8 [67.5, 75.8] | 74.9 [70.8, 78.7] | 76.3 [72.2, 80.0] |
| O1p | 22.2 [16.5, 33.6] | -11.5 [-19.7, -1.2] | -7.2 [-11.5, +3.7] | 71.8 [67.5, 75.8] | 86.6 [83.3, 89.6] | n/a (2 unjudged pairs) |
| O2 | 21.2 [14.5, 24.5] | -12.4 [-23.5, -4.2] | -3.3 [-10.1, +8.3] | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] | 99.8 [99.4, 100.0] |

**Table 2.6. What a paid model adds: each paid arm against the best open-only arm (N1), paired difference of the median per-plate APE (paid minus open; negative = the paid arm is better).**

| paid arm | open arm | V (paid vs open median: diff) | D (paid vs open median: diff) | S-FIT (paid vs open median: diff) | pooled (paid vs open median: diff) |
|---|---|---|---|---|---|
| N2 | N1 | 20.2 vs 17.6: +2.7 [-2.1, +7.4] | 36.9 vs 27.6: +9.3 [-17.1, +25.8] | 22.2 vs 19.0: +3.2 [-5.3, +10.1] | 21.3 vs 19.1: +2.2 [-2.2, +5.8] |
| N3 | N1 | 16.9 vs 17.6: -0.6 [-6.7, +8.5] | 15.6 vs 27.6: -11.9 [-30.5, +0.7] | 32.0 vs 19.0: +13.0 [+2.3, +17.1] | 22.7 vs 19.1: +3.6 [-3.2, +10.9] |
| N4 | N1 | 21.6 vs 17.6: +4.0 [-5.8, +15.3] | 22.9 vs 27.6: -4.7 [-17.1, +16.2] | 32.7 vs 19.0: +13.7 [+1.0, +19.8] | 26.1 vs 19.1: +7.1 [+0.1, +14.5] |

**Table 2.7. Cost of the arms (from the arms' output files; the paid arms were run on the FIT instances only, the open arms' files also hold the HOLD instances).**

| arm | instances | USD | USD per instance | USD per FIT plate (paid arms; 386 plates) | prompt tokens per instance | completion tokens per instance |
|---|---|---|---|---|---|---|
| N1 | 1781 | 0.0000 | 0.00000 | n/a | 4051 | 9 |
| N2 | 1142 | 2.2566 | 0.00198 | 0.00585 | 1761 | 43 |
| N3 | 1142 | 2.5503 | 0.00223 | 0.00661 | 1744 | 98 |
| N4 | 1142 | 4.8556 (with N3) | 0.00425 | 0.01258 | 1779 | 48 |
| N5 | 1781 | 0.0000 | 0.00000 | n/a | 4059 | 9 |
| X1 | 1781 | 0.0000 | 0.00000 | n/a | 4113 | 9 |
| X2 | 1781 | 0.0000 | 0.00000 | n/a | 4054 | 31 |

### 2.4 The selection, arm by arm

The rule of 0.8 applied by `select` to the stored per-plate values (`selection.json`, sha256 of `tables.json` 650afc38fc288ae7): an arm qualifies when (a) the upper end of its pooled paired interval is below 0 and (b) its difference of medians to N0 is at most +2.0 on every single set (point values). Seven arms are compared without correction for multiplicity: a development decision, not a confirmation.

* N1: (a) met (pooled interval -7.6 [-13.7, -2.3]); (b) not met (worst set difference +5.75: val -8.72, dev +5.75, sealed -12.22).
* N2: (a) met (pooled interval -5.4 [-11.2, -0.7]); (b) not met (worst set difference +15.10: val -6.06, dev +15.10, sealed -9.00).
* N3: (a) not met (pooled interval -4.0 [-11.9, +3.7]); (b) met (worst set difference +0.82: val -9.36, dev -6.19, sealed +0.82).
* N4: (a) not met (pooled interval -0.5 [-9.0, +7.5]); (b) met (worst set difference +1.50: val -4.67, dev +1.10, sealed +1.50).
* N5: (a) not met (pooled interval -1.5 [-7.7, +4.8]); (b) met (worst set difference +1.45: val +1.20, dev +1.45, sealed -6.08).
* X1: (a) not met (pooled interval -1.5 [-9.3, +3.6]); (b) not met (worst set difference +8.95: val -6.64, dev +8.95, sealed -6.08).
* X2: (a) not met (pooled interval +9.0 [+0.6, +16.9]); (b) not met (worst set difference +17.01: val +17.01, dev +4.70, sealed +2.43).

### 2.5 HOLD

Scored once, after `selection.json` was committed unchanged (the tool refuses otherwise). The selection was `n0_stays`, so the arms scored are N0 and the oracles (`hold.md`, Table 2.5): 71 kcal-population plates with HOLD items, 514 items, 11 families not used for fitting (0.2). The run ended with status 3: two (true, predicted) pairs of the oracle O1p have no judge verdict, so O1p's judged name level is n/a; `hold` was **not** run again (HOLD is scored once) and no paid call was made. HOLD numbers inform nothing chosen here.

### 2.6 Cost, ledger, caps

* Ledger of this track (`stage2/ledger.jsonl`, the sum of `usd` over its 3436 lines): **7.200013 USD** of the 15 USD cap: N2 2.256574; N3 2.550283; N4 2.199868; nj 0.181137; probe 0.012151 (`nj` = judge calls). `stage2/spend.json` still says 7.018876 USD because the judge runner does not update it: 7.018876 + judges 0.181137 = 7.200013.
* Project total: 5.412042 (recorded before this track) + 7.200013 = **12.612055 USD** of the 75 USD cap (computed here; `spend.json` says 12.430918). Stage 2b made no paid call (the HOLD step needed none: no arm was selected); the judge calls of stage 2a cost 0.1710 USD. The key was read at run time into process memory only (never printed, logged or committed).

### 2.7 What a run of an arm on new plates needs

* **N0 (the rule's choice):** nothing new; it is the shipped FROZEN-1 naming (`docs/FROZEN_CONFIG.md`). Nothing under `pipeline/foodscan/` was changed by this track.
* **N1 (the open challenger with the larger pooled gain; no API cost):** one GPU (`nm2_gpu.sbatch` asks partition `gpu_rtx6000,gpu_h100`, 1 GPU, 8 CPUs, 96G memory, limit 04:00:00) with vLLM serving `Qwen/Qwen3-VL-32B-Instruct-FP8` (34 GB). The run of record was one job on node a1127u17n01 (the stage-1 status file says one H100): wall 3465 s for the 4 open arms (X2, N1, X1, N5) over 1781 instances, of which 292 s to start the server; that is (3465 - 292) / (4 x 1781) = 0.45 s per instance and arm on average (N1's prompt is 4051 tokens per instance), so about 2.0 s per plate at 4.44 instances per plate, plus the server start. Inputs: the instance table of the new plates (`pipeline/eval/namer2_data.py instances`: five 896 px crops per instance from the run tree's `bundle/T2/sam`, A5's pooled top-10 list), the crops root (`CROPS_EXTRA=<set>=<run root>/bundle/T2/sam`), the deployed code (`scripts/bouchet/nm2_deploy.sh`), then `export CODE=...; ARMS=N1 SETS=<set> sbatch --export=ALL $CODE/scripts/bouchet/nm2_gpu.sbatch`; output `out/<arm>/<set>.jsonl`; the collector rows of the new plates (`eval.valdev_kcal collect`) and `namer2_score.py` price the new names. These arms re-name FROZEN-1's items after the fact and re-price them (masks, volumes and densities stay); as a stage of a live pipeline N1 is **not integrated** (that would be a change under `pipeline/foodscan/`, not done here).
* **N2 (paid chooser, gpt-6.1-terra, this machine only; the key file is read at run time):** one call per instance, 1761 prompt and 43 completion tokens, 0.00198 USD per instance, about 0.0088 USD per plate (4.44 instances per plate); `scripts/nm2_api_run.sh` / `pipeline/eval/namer2_api.py run --arm N2 --sets <set>`. N3 + N4 (free naming, then the chooser over the list and the free names) cost 0.00425 USD per instance with two calls.

### 2.8 Where the evidence is thin

* Few plates: the calorie population is 167 FIT plates (V 55, D 21, S-FIT 91); the guard (b) uses point values of the difference of medians per set, and on D (21 plates) N1's interval is +5.8 [-7.3, +28.4] and N0's own median interval 21.8 [5.7, 31.5]. D is also the set where N0's naming is already good (80.3 % judged) and N1's is not (63.6 %).
* Families: the S-FIT plates come from 16 of the 27 family units of the spent sealed set (the other 11 are the HOLD families, which have a result for N0 only). No arm other than N0 was scored on families not used for fitting, so there is no out-of-family evidence for N1, N2 or any other arm.
* N1 improves the median calorie error while its names are less accurate at every level: with these data one cannot tell better calorie-typical names from compensating errors (a shift of a systematic under-estimate that the FIT plates show and the HOLD plates do not: N0's signed median -11.9 [-19.2, -3.8] on the FIT plates and +0.1 [-10.4, +16.3] on the HOLD plates). That is a reading of the secondaries, not a result of a test.
* Seven arms were compared with N0 without a correction for multiplicity; the median of a per-plate error is the declared primary and the mean APE ranks the arms differently (2.1). The tables are conditional on FROZEN-1's masks and volumes.
* T (the train development set) is not yet; the judged level uses two LLM judges and its verdicts for the new names are single-run.

### 2.9 Reproduce

From the repository alone (no data root, no network, no key, no GPU; the arms' outputs, the instance tables, the spent sealed set's collector tables and the merged fallback cache are copied into `results/namer2/inputs`):

```
bash scripts/nm2_redo_score.sh                    # FIT tables, selection and pairs again in /tmp/nm2_redo, compared with the committed files: prints REPRODUCED
python3 -I pipeline/eval/namer2_doc_tables.py --write docs/NAMER2.md   # this section from the result files (a test checks it)
cd pipeline && python3 -m pytest -q tests/test_namer2_core.py tests/test_namer2_open.py tests/test_namer2_api.py tests/test_namer2_price.py tests/test_namer2_a4_evidence.py \
    tests/test_namer2_judge.py tests/test_namer2_score.py tests/test_namer2_doc_tables.py tests/test_name_judge.py
python3 -I pipeline/eval/namer2_score.py hold --out results/namer2   # re-writes hold.* identically; needs the committed selection (HOLD was scored once, 2.5)
bash scripts/nm2_a4_evidence.sh                    # the evidence of A4 (needs the data root and the local CPython 3.12 of uv)
```

Producing the arms' outputs again needs the cluster job (`nm2_gpu.sbatch`, 2.7) for N1, N5, X1, X2 and the key and `scripts/nm2_api_run.sh` for N2, N3, N4; the commands are in the stage-1 status file and 1.2.

### 2.10 Not done

* The train development set T (above).
* `hold` for any arm other than N0 (none was selected).
* The judged level of the oracle O1p on HOLD (two unjudged pairs; `hold` is not run twice).
* Integration of a naming arm into the live pipeline.
* No second sealed set was run or read.

<!-- NM2-TABLES:end -->
