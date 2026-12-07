# Full plates, stage 4: thin sheets by name (a thickness prior from general knowledge)

Status: declaration only. No volume of this stage's arm has been computed for any item, and no language model has been asked anything for it.

## 0. Declaration (planner's text of 2026-12-06 22:22 CST, written before the prior table exists and before any volume of the arm T is computed)

### 0.1 Why, and the question

Stages 1 to 3 (`docs/FULL_PLATES.md`) left one food at the top of the error list. On the items of the first sealed set outside the HOLD families, one family, tortilla chips (75 of 695 items), carries about half of the summed per-item error of every volume arm: each chip is over-estimated by about 170 %. A chip is a thin curved sheet. Seen from above, the space under it cannot be told from food, so every estimator that closes the visible surface down to the plate counts air. Stage 3 showed that no correction computed from the scan alone removes this without hurting other foods, and the repeat captures of the validation plates show that the remaining per-item error is a property of the item, not of the capture (the planner's read of 22:25 CST, 0.8). What the scan cannot see, the name can say: a tortilla chip is a sheet about two millimetres thick whatever the scan measures under it.

Question: **does a thickness prior taken from general knowledge by the item's name, applied only to foods that are thin sheets with air under them, lower the volume error on plates without harming the other foods, with the true names and with the names the chain gives?**

The prior is not fitted to any truth of this project: the thickness comes from two language models that are given the name and nothing else. Nothing of CONFIRM-2 and nothing of the held-out single-food TEST is touched. All plates used here have been looked at before; every number is development evidence.

### 0.2 The prior procedure (frozen before any call)

* **Names.** Every distinct value of the column `name` in `results/fullplates/stage3/rows_slim3.csv.gz` (the truth's own name of an item's category) and every distinct `item_name` in `results/fullplates/stage2/tv_rows_{val,s1_main,s1_v3b}.csv` (the chain's names). Names only; no volume, no scene.
* **Models.** The two judge models registered for `docs/NAMER2.md` (J1 and J2), through the same client, cache and ledger code as that study but with this stage's own cache folder. One call per name and model, the lowest temperature the model accepts, JSON answer. A request holds the fixed prompt below and the name: no path, no scene id, no project name, no number of this project. Spending cap of the stage: 2.00 USD (read from the ledger before every batch; the stage stops at the cap).
* **Prompt** (verbatim, `{name}` replaced):

```
You are a food scientist. Answer with one JSON object and nothing else.

Food label: "{name}"
The label was given to one segmented food item lying on a dinner plate. It may be generic.

Fields:
"sheet": true only if the edible material of this food is, by its nature and in practically every serving, a thin sheet or a thin-walled shell of roughly uniform thickness, much thinner than it is long and wide. false if it is commonly a chunk, a stick, a filled or stuffed item, a slice thicker than about 8 mm, a spread, a liquid or a granular food, or if the label is too generic to tell.
"air_under": true only if "sheet" is true and a single piece is usually curved, cupped, wavy or ring-shaped, so that when it lies on a plate a clearly visible amount of air sits under it or inside its outline. false if a piece lies flat on the plate.
"thickness_mm": {"low": number, "typical": number, "high": number}: the thickness of the food material itself of one piece, in millimetres (not the height the piece reaches above the plate). null if "sheet" is false.
"piece_max_dimension_mm": the largest length a single piece commonly has, in millimetres. null if "sheet" is false.
"piece_max_height_mm": the greatest height above the plate that a single piece lying on a plate commonly reaches, its curvature included, in millimetres. null if "sheet" is false.
"confidence": a number from 0 to 1: how sure you are that "sheet" is right for an item carrying this label.
```

* **Class S (thin sheets with air under them).** A name is in S when BOTH models answer `sheet` true and `air_under` true, both give the three numeric fields, both `thickness_mm.typical` are at most 8, and the two typical values differ by less than a factor of 2. For a name in S: t = the geometric mean of the two typical thicknesses, H = the geometric mean of the two `piece_max_height_mm`, L = the geometric mean of the two `piece_max_dimension_mm`. An answer that cannot be parsed after one repeat of the call counts as `sheet` false.
* **Freeze.** The table (name, both answers, in S or not, t, H, L), the prompt, the model ids and the code are committed, with the table's sha256 in the commit message, BEFORE any volume of the arm is computed. Afterwards neither the prompt nor the class rule nor a number of the table is changed. A name that appears later (another naming arm, CONFIRM-2) is answered by the same frozen procedure.

### 0.3 The arm (no number is fitted)

For a base arm X (C1 = the owner's blend, C2 = plane closing, as defined in stage 1) and an item with name n, footprint A (cm^2, the estimator's own footprint) and median height h (mm, `height_med_mm`):

**T(X) = min(V_X, A t / 10)** if n is in S, h <= H and A <= L^2 / 100; otherwise T(X) = V_X.

In words: an item whose name says "thin sheet with air under it", and whose size is that of a single piece, gets at most its footprint times the sheet's typical thickness. The two size conditions keep a heap of such pieces, or a large item that carries the name wrongly, on the measured volume. The prior never raises a volume.

Read-out variants (no decision): T_cap (the models' `high` thickness instead of the typical one); T_one (class by either model, numbers of that model); T_flat (also names with `sheet` true, `air_under` false and both `high` at most 4 mm); T without the two size conditions; and, on the chain's rows, T with the TRUE name of the matched ground-truth item instead of the chain's name (it separates the naming from the rule).

### 0.4 Rows

* **G: true masks, true names.** `results/fullplates/stage3/rows_slim3.csv.gz`: FIT rows as in stage 1 (the first sealed set outside the 11 HOLD families plus the train development set, capture T2, both sensor models), the validation plates (C_T2_ip), read-outs on T0 and the older plates. Name = `name`, A = `f_footprint_cm2`, h = `height_med_mm`.
* **K: the chain's masks, the chain's names.** The joined rows of stage 2 (`docs/FULL_PLATES_CHAIN.md`: the scored ground-truth items of the validation plates and of the first sealed set under both sensor models, each with the three volumes of its chain item; a missed item has volume 0 and APE 100 in every arm) and, for the per-plate totals, every kept chain item. Name = the chain item's `item_name`, A = `footprint_cm2`, h = `height_med_mm` of the chain row. FIT = the scored items of the first sealed set outside HOLD. If stage 2's identity gate has not passed, K waits for it.
* **HOLD** rows of both G and K: once, after the decision record is committed (0.6).
* **Affected items** of T(X) = the items whose volume T(X) changes.

### 0.5 Metrics and intervals

As stages 1 and 2 and with their code: per-item strict APE, median (headline), mean, p90, signed median; per-plate total over all kept items (K) or all scored items (G); the worse of the two sensor models where a single number is needed. Intervals: 95 % percentile bootstrap, B = 10 000, the same draws for both columns of a pair; family units as clusters (seed 20261204) and scenes as clusters (seed 20261205). Because the affected items lie in very few families, a family-clustered interval of this arm's benefit says little; it is reported, and the conditions below use scene clusters and say so.

### 0.6 The rule

For X in {C1, C2}, **T(X) holds** if all of the following hold.

1. *It helps where it acts.* On the affected FIT items, in each of the four cells (G and K, each under `iphone_v2` and `lidar_v3b`), there are at least 20 affected items, the median APE of T(X) is lower than that of X, and the difference of the two medians has a scene-clustered 95 % interval whose upper end is below 0.
2. *It does not harm the whole.* On all FIT items, in each of the four cells: the median APE of T(X) is not larger than that of X, and the mean APE of T(X) is not larger than that of X. On the validation plates (G and K): the median APE and the median per-plate total APE of T(X) are not worse than those of X by more than 0.25 point.
3. *Wrong names stay rare.* On the affected FIT items of K, under each sensor model: at most a quarter of them have an APE that is more than 10 points worse under T(X) than under X.

Then, once, the HOLD rows (their fifth use; labelled so): T(X) against X under G and K. With the true names no HOLD item should be affected unless a HOLD family's name is in S. With the chain's names every affected HOLD item is a naming false positive or a HOLD food that is a thin sheet. **Second gate, declared here:** if on the HOLD items of K the mean APE of T(X) is larger than that of X under either sensor model, T(X) is not offered as part of a primary arm of CONFIRM-2; it may still be registered there as a secondary arm.

Comparisons at a limit are inclusive with a tolerance of 1e-9; "lower" and "below 0" are strict. The rule is applied to each X separately. Whether an arm T(X) that holds is named in the pre-registration of CONFIRM-2, and as what, is decided by the planner with the owner before that pre-registration is sealed.

### 0.7 Read-outs (no decision)

* The table of S: every name in it, the two answers, t, H, L; the names where the two models disagree; how many names of each source (truth, chain) are in S.
* Per true family: affected items, APE before and after, for every variant of 0.3.
* K: affected items by whether the matched ground-truth item's true name is in S (true positives and false positives), the chips the chain found but named outside S (misses of the class), and the same with the true name in place of the chain's.
* How often each size condition binds.
* Per-plate totals of the plates that hold at least one affected item.
* The overall tables of stages 1 and 2 with the rows T(C1) and T(C2) added.

### 0.8 What the planner already knows, and expects

Known before this declaration:

* Everything listed in 0.8 of stage 2's declaration and in `docs/FULL_PLATES.md`.
* Read by the planner on 2026-12-06 between 22:15 and 22:30 CST from `rows_slim3.csv.gz`, rows outside HOLD only: (i) a table per family of the FIT and validation rows (count, median true volume, footprint, true volume over footprint, median height, median APE of R0, C2, C1, share of the summed error): tortilla chips 75 items, true volume 3.9 mL over 21.4 cm^2 (1.9 mm), median height 6.6 mm, APE 161 to 169 %, 54 % of the summed APE of C1 on the sealed-type FIT items; bell pepper 58 items, 5.6 mm, APE 36 to 45 %, 11 %; every other family of these rows has a true volume over footprint of 7.5 mm or more. (ii) For those two families only, the median APE of "footprint times a constant thickness" on a grid: tortilla chips 22.6 to 24.3 % at 1.5 mm, 10.8 to 14.2 % at 2.0 mm, 26.9 to 34.2 % at 2.5 mm; bell pepper about 10 % at 5 mm, 17 to 20 % at 6 mm, 31 % at 7 mm. So the planner knows what thickness would suit these meshes; that is why the thickness is not the planner's to choose, and why the prompt names no thickness and no food of this project. (iii) The three-capture consensus of the validation plates with true masks: median APE of C1 7.49 single capture against 7.57 consensus (C2 9.31 against 9.20; R0 8.59 against 8.41); the correlation of an item's log error between two captures is 0.43 to 0.63.
* Read at the same time from `tv_rows_s1_main.csv`: the 60 most frequent names the chain gives on the first sealed set, HOLD items included (names and counts only): among them "tortilla chips" 52, "chips" 21, "corn chips" 10, "crisp" 7, "wafers" 8, "green pepper" 7, "cheese slice" 8.
* From the published anatomy of the first sealed set (`docs/CONFIRM_ANATOMY.md`): the five thin families named there and their errors, two of which are HOLD families of this study (French fries 129, green beans 29, asparagus 34).

Expectations, written down so that they can fail:

(a) With the true names, S holds "tortilla chips" and no other name of the FIT or validation families; "bell pepper" is not in S (the models will not call it a sheet in practically every serving).
(b) The typical thickness the models give for tortilla chips is between 1.2 and 2.5 mm.
(c) G: the median APE of the chips under T(C2) is between 10 and 35 % under each sensor model (from about 168).
(d) K: at least 80 % of the true chips that the chain found carry a name in S; at most 15 % of the affected FIT items are not chips by truth.
(e) T(C1) and T(C2) both hold by the rule. On the FIT items of K the mean APE falls by 5 to 18 points and the median by 0.5 to 2.5 points.
(f) Validation: at most 3 items are affected (no thin sheet is plated there).
(g) HOLD, K: fewer than 5 % of the HOLD items are affected, and the second gate is not triggered.

### 0.9 Limits known before the run

The benefit, if any, rests on one food family of one simulator (a few scanned chip meshes); other thin sheets (leaves, crisps of other kinds, shells) do not occur on these plates, so the class is tested by one member and the rule's protection against wrong names by whatever the chain mislabels. The thickness is general knowledge of two language models, not a measurement, and the simulator's chips are photogrammetry meshes whose thickness may differ from real chips. The second sealed set shares its meshes and families with the first, so it can confirm the rule on new plates of the same chips, not on new thin foods. A heap of chips in one mask, the usual way chips are served, is left to the measured volume by the size conditions and is not tested here. No real scan of a thin food exists in the project.

### A1. Planner's amendment of 2026-12-06 22:28 CST: the class S also requires the models' own confidence

Written before the planner has seen any answer of a language model, any prior table or any volume of the arm; the planner does not know at the time of writing whether the worker has begun the calls (the worker records that in its section). Nothing in it comes from data.

In 0.2, a name is in S only if, in addition to the conditions written there, BOTH models give a `confidence` of at least 0.8 (inclusive; a missing or non-numeric confidence counts as 0). Reason: the class is meant to hold only names that leave no doubt (a leaf vegetable can be a loose leaf or a solid wedge, and from above the two cannot be told apart, so a doubtful name must stay on the measured volume); the prompt already asks for `sheet` to be true only without doubt, and the models' own confidence is the second, independent statement of the same thing. The threshold is fixed here and is not tuned.

Added read-out variant (no decision): T_any = the arm with the class as 0.2 wrote it, without the confidence condition. Everything else in section 0 is unchanged; the rule of 0.6 is applied to the arm with the amended class.

### A2. Planner's amendment of 2026-12-06 22:47 CST: the conditions of stage 2 also apply to the arm that is offered

Written before any volume of the arm T was computed. The prior table may exist by now; the planner has not seen it, nor any result of stage 2's scoring of C1 and C2 with the chain's masks.

Stage 2 (`docs/FULL_PLATES_CHAIN.md` 0.6) declares five conditions under which a volume arm "holds with the chain's masks", and says that an arm that does not hold is not named primary for the chain's masks. The same five conditions are evaluated for T(C1) and T(C2) on the rows K, with R0 as the reference and with stage 2's own code, and are reported next to those of C1 and C2. **An arm T(X) is offered as a primary arm of CONFIRM-2 only if it holds by the rule of 0.6 of this document and also meets those five conditions.** It is not required that X itself met them: the prior acts on the very items that carry most of the positive bias, so T(X) is judged as the arm it is.

Added read-out (no decision): the rows G and K once more with the names of any naming arm that the naming study (`docs/NAMER2.md`) selects, if it selects one; if it keeps the present naming, nothing is added.

Nothing else changes.

### A3. Planner's amendment of 2026-12-06 23:07 CST: the class after the prior table; the arm T2

Written after the prior table was frozen and read by the planner, and after stage 2's result with the chain's masks was reported to the planner; before any volume of the arm T or of any variant of it was computed by anyone.

**What is known now.** (1) The frozen table (commit 4991aeaf, table sha256 2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468). The class S holds four names, all given only by the chain: crisps, potato chips, potato crisps, taco shell. "tortilla chips", the food this stage was declared for, is not in S. Both models call it a sheet (confidence 0.94 and 0.99) and give a typical thickness of 1.5 and 1.4 mm, but one model says a chip lies flat (`air_under` false, piece height 8 mm) and the other says it does not (15 mm). Expectation (a) failed; (b) held. (2) Stage 2 (`docs/FULL_PLATES_CHAIN.md`, sections 3 to 5): by its rule neither C1 nor C2 holds with the chain's masks. C1 fails condition 1 only (score difference to R0 -2.05, family-clustered interval [-5.24, +0.38]); C2 fails conditions 3 and 5, both narrowly. (3) No volume of T exists.

**What stays.** The arm T with the class S as declared (0.2 with A1) is scored and reported exactly as declared, under the label "class as first declared". With four names that only the chain gives, it will most likely change fewer than 20 FIT items in a cell and so fail condition 1 of 0.6. That is then the outcome of the declared arm and is reported as such.

**What is added: the arm T2, with one change to the class.** The declaration asked for air under the piece because air is what makes the error large. The reason a name can do better than the scan does not depend on air, though: a sheet thinner than what the scan resolves is better described by its nominal thickness whether it lies flat or curved. The declaration had written that case down as the read-out T_flat, with a limit of 4 mm on the models' `high` thickness (0.3, before the table existed). **Class S2:** every condition of S as amended by A1 (`sheet` true by both models, both confidences at least 0.8, the numeric fields present, both typical thicknesses at most 8 mm, the two typical values within a factor of 2), with the air condition replaced by: `air_under` true by both models, OR `thickness_mm.high` at most 4 mm by both models. t, H and L are computed as in 0.2. **T2(X)** is the formula of 0.3 with S2 in the place of S.

On the frozen table S2 is S plus "tortilla chips". Asking instead for air from at least one of the two models would give the same class on this table; this is stated so that the wording of the change cannot be read as a choice of names.

**The rules.** The rule of 0.6, the second gate on the HOLD rows, and amendment A2 are applied to T2(C1) and T2(C2) exactly as they were written for T. Wherever T2 is reported it carries the label "class changed after the prior table was read, before any volume was computed". The read-outs of 0.3 stay as declared (T_flat there has no confidence condition and is a different, wider class).

**Expectations for T2.** (c), (f) and (g) as written in 0.8. (d), revised with what 0.8 already listed about the chain's names: of the true chips the chain found, between 50 and 75 % carry the name "tortilla chips" (the others carry "chips", "corn chips" or "crisp", none of which is in S2), so the 80 % of (d) will fail; at most 15 % of the affected FIT items are not chips by truth. (e) T2(C1) and T2(C2) hold by the rule of 0.6; on the FIT items of K the mean APE falls by 4 to 14 points and the median by 0.3 to 2 points. On A2: I expect condition 1 of stage 2 to remain the open one for T2(C1) and do not know which way it falls; T2(C2) cannot meet conditions 3 and 5, because the prior changes neither the items of 80 mL and above nor the validation plates.

## 1. The prior table (stage 4A; written after the freeze)

*The stage-4A worker's text, not the planner's. Section 0 above is the planner's declaration and amendment A1 and is unchanged (its first 15438 bytes have sha256 f559658b6040e81813a8834feb8d4a536788d354184fbe8fb6acb6b17c61801f). This section is generated from the committed files `results/fullplates/thin/names.csv`, `prior_answers.jsonl`, `prior_table.csv`, `prior_meta.json`, `mutants_prior.json` and `worker_log.txt` by `python3 -m tools.thinprior_doc`, and `python3 -m tools.thinprior_doc --check` regenerates it and compares it with this text, so every number and every name in it is taken from those files (numbers of the table are printed here with 3 significant digits, the table holds 9). No volume of any arm has been computed, opened or looked at in this stage.*

### 1.1 What ran

* Code: `pipeline/eval/thinprior.py` (sha256 6b60a718ed41bac69b7f65c0f57f82b9551b10b3faf19eb0290830edb1507cd0 at the freeze), tests `pipeline/tests/test_thinprior.py`; 79 of 79 one-line mutants of the module are caught by those tests (`results/fullplates/thin/mutants_prior.json`, for module sha256 6b60a718ed41bac69b7f65c0f57f82b9551b10b3faf19eb0290830edb1507cd0). The prompt of 0.2 is the constant `PROMPT` (sha256 ee229391ea4166163d84bad4fdf2e15f1c7f3d6b58a7586da32e95ce57e3e530); a test compares it byte for byte with the text between the code fences of 0.2 of this document.
* Names: 271 distinct names, used as written: 38 only in the truth rows, 202 only in the chain's names, 31 in both (`names.csv`, sha256 c87caf6fcb6d0e0f6c05869b00dcba8caf8e5298e777070f9e8e71f0963354e9; only the name columns of `rows_slim3.csv.gz` and of `tv_rows_{val,s1_main,s1_v3b}.csv` were read).
* Models: J1 requested `gpt-6-luna`, answered as `gpt-6-luna` (271 answers); J2 requested `gpt-6.2-sol`, answered as `gpt-6.2-sol` (271 answers). Reasoning effort `low`. Temperature: not sent: both models refuse the parameter (HTTP 400 'Unsupported parameter: temperature', results/namejudge/api_probe.txt); the variance control is the reasoning effort, low. Response format `json_object`, max_output_tokens 6000, store false. One request per name and model, whose only content is the prompt with the name.
* Parse: J1 ok 271; J2 ok 271 (ok = the first answer parsed, repeat = the one repeat was needed and parsed, unparsable = both answers failed, so `sheet` false). Stop reasons of the answers: end_turn 542.
* Cost: 0.375932 USD in 542 real calls (gpt-6-luna: 271 calls, 0.024676 USD, gpt-6.2-sol: 271 calls, 0.351256 USD) against the stage cap of 2.00 USD (the project stop was 70 USD). First call 2026-12-07T04:49:24+00:00, last call 2026-12-07T04:52:57+00:00 (UTC); the table was built 2026-12-06T22:53:43-06:00.
* Frozen: `prior_table.csv` sha256 2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468 (committed with `prior_answers.jsonl`, sha256 2d2674ec34a84c82adcba1ec12afab57a028dc8e81321eb9b91faabeab067b04, and `prior_meta.json` in commit 4991aeaf3dad). The table is a pure function of `names.csv` and `prior_answers.jsonl`: `python3 -m eval.thinprior table --check` rebuilds it; rebuilt when this section was generated: identical (same bytes, same sha256).

### 1.2 Amendment A1: what the worker had done when it arrived, and what it had looked at

The worker's own log (`results/fullplates/thin/worker_log.txt`), verbatim, in the clock of the machine (CST); the calls themselves are timed by the stage's ledger (UTC, above):

    2026-12-06 22:28:31 CST  worker log of stage 4A (events with the clock; no answer text, no key)
    2026-12-06 22:28:31 CST  amendment A1 message received from the planner; at this moment: no language-model call made by this stage, no answer exists, the stage cache/ledger folder is empty; step 0 (declaration copy) staged nothing yet
    2026-12-06 22:28:38 CST  step 0 committed: declaration copy, commit f550849a693f
    2026-12-06 22:28:51 CST  amendment A1 appended and committed alone: commit 462be9a2b484 (still no call, no answer)
    2026-12-06 22:49:10 CST  module, tests, mutants (79 of 79 caught) and names.csv committed: commit e3c07249d787; still no real call, no answer
    2026-12-06 22:49:21 CST  starting the real calls (systemd unit thinprior_ask; output to ask_log.txt outside git); no answer has been looked at
    2026-12-06 22:53:30 CST  the asking unit thinprior_ask has finished (542 ledger calls, no repeat needed, see ask_log.txt for counts); only counts have been looked at, no answer text
    2026-12-06 22:54:06 CST  answers exported (542 records), table and meta built, table --check OK (exit 0), tests 191 passed; seen so far: aggregate counts only (in S 4, in S without the confidence condition 6, 542 of 542 answered, 0 repeats, cost 0.375932 USD); no name of S, no answer text and no table row has been looked at; next: freeze commit
    2026-12-06 22:54:06 CST  FREEZE committed: commit 4991aeaf3dad (prior_table.csv sha256 2a18de74...c00468); from here the prompt, the rule and the table are frozen
    2026-12-06 22:54:16 CST  FIRST LOOK at the contents of the table (names in S, confidences, disagreements): after the freeze commit 4991aeaf3dad, never before
    2026-12-06 22:57:25 CST  after the freeze the worker also read the raw answers of tortilla chips, chips, corn chips and taco shell to check the table against them (it agrees with the raw answers); the prompt, the rule and the table were not touched
    2026-12-06 22:57:25 CST  generating section 1 of docs/FULL_PLATES_THIN.md from the committed files (python3 -m tools.thinprior_doc --write, then --check); no further line is added to this log

In plain words, from the log and the ledger. When amendment A1 arrived (2026-12-06 22:28:31 CST) no real call had been made and no answer existed. The first real call of this stage is at 2026-12-07T04:49:24+00:00 UTC = 2026-12-06 22:49:24 CST (from the ledger; the log line 'starting the real calls' is at 2026-12-06 22:49:21 CST), after the declaration and the amendment were committed and after the module, its tests, the mutants and the name list were committed. The freeze commit is logged at 2026-12-06 22:54:06 CST; the worker first looked at the contents of an answer or of the table at 2026-12-06 22:54:16 CST, after the freeze commit. Before it the worker had seen only aggregate counts printed by the commands (answered, repeats, cost, the number of names in S and in `in_S_any`), no name of S and no answer text.

### 1.3 The class S (both models `sheet` and `air_under` true, the three numbers in both, typical thickness at most 8 mm, the two typical thicknesses less than a factor of 2 apart, both confidences at least 0.8)

4 of 271 names are in S (chain: 4). Columns: thickness = `thickness_mm` low/typical/high, L = `piece_max_dimension_mm`, H = `piece_max_height_mm`, conf = `confidence`; t, H, L in the last three columns are the geometric means of the two models' typical thickness, height and length (the numbers 0.3 uses).

| name | sources | J1 thickness low/typ/high | J1 L | J1 H | J1 conf | J2 thickness low/typ/high | J2 L | J2 H | J2 conf | t mm | H mm | L mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| crisps | chain | 0.5/1.2/2.5 | 70 | 15 | 0.82 | 0.8/1.4/2.5 | 80 | 25 | 0.93 | 1.3 | 19.4 | 74.8 |
| potato chips | chain | 0.7/1.5/3 | 75 | 12 | 0.96 | 0.8/1.4/2.5 | 85 | 25 | 0.99 | 1.45 | 17.3 | 79.8 |
| potato crisps | chain | 0.5/1/2 | 80 | 15 | 0.97 | 0.8/1.4/2.5 | 85 | 20 | 0.99 | 1.18 | 17.3 | 82.5 |
| taco shell | chain | 0.8/1.5/2.5 | 150 | 50 | 0.97 | 1/1.7/3 | 160 | 65 | 0.99 | 1.6 | 57 | 155 |

The raw answers of these names (J1, then J2; the committed `prior_answers.jsonl` holds them with every repeat):

* crisps / J1: attempt 1: `{"sheet":true,"air_under":true,"thickness_mm":{"low":0.5,"typical":1.2,"high":2.5},"piece_max_dimension_mm":70,"piece_max_height_mm":15,"confidence":0.82}`
* crisps / J2: attempt 1: `{ "sheet": true, "air_under": true, "thickness_mm": { "low": 0.8, "typical": 1.4, "high": 2.5 }, "piece_max_dimension_mm": 80, "piece_max_height_mm": 25, "confidence": 0.93 }`
* potato chips / J1: attempt 1: `{"sheet":true,"air_under":true,"thickness_mm":{"low":0.7,"typical":1.5,"high":3},"piece_max_dimension_mm":75,"piece_max_height_mm":12,"confidence":0.96}`
* potato chips / J2: attempt 1: `{ "sheet": true, "air_under": true, "thickness_mm": { "low": 0.8, "typical": 1.4, "high": 2.5 }, "piece_max_dimension_mm": 85, "piece_max_height_mm": 25, "confidence": 0.99 }`
* potato crisps / J1: attempt 1: `{"sheet":true,"air_under":true,"thickness_mm":{"low":0.5,"typical":1.0,"high":2.0},"piece_max_dimension_mm":80,"piece_max_height_mm":15,"confidence":0.97}`
* potato crisps / J2: attempt 1: `{ "sheet": true, "air_under": true, "thickness_mm": { "low": 0.8, "typical": 1.4, "high": 2.5 }, "piece_max_dimension_mm": 85, "piece_max_height_mm": 20, "confidence": 0.99 }`
* taco shell / J1: attempt 1: `{"sheet":true,"air_under":true,"thickness_mm":{"low":0.8,"typical":1.5,"high":2.5},"piece_max_dimension_mm":150,"piece_max_height_mm":50,"confidence":0.97}`
* taco shell / J2: attempt 1: `{ "sheet": true, "air_under": true, "thickness_mm": { "low": 1, "typical": 1.7, "high": 3 }, "piece_max_dimension_mm": 160, "piece_max_height_mm": 65, "confidence": 0.99 }`

### 1.4 The class without the confidence condition (the read-out variant T_any of A1)

6 names are in `in_S_any` (the class as 0.2 wrote it), and of these 2 are not in S (the reason column names the first condition of the amended class that fails):

| name | sources | J1 confidence | J2 confidence | reason it is not in S | t_any mm | H_any mm | L_any mm |
|---|---|---|---|---|---|---|---|
| corn chips | chain | 0.75 | 0.94 | confidence_below_0.8(j1) | 2 | 12.2 | 52 |
| crisp | chain | 0.78 | 0.88 | confidence_below_0.8(j1) | 1.18 | 19.4 | 74.8 |

Names where both models say `sheet` true but which are not in `in_S_any` (8; the names that the read-out variants T_one and T_flat of 0.3 look at; the reason is the first failing condition of the class of 0.2):

| name | sources | J1 air_under | J2 air_under | J1 thickness typ/high | J2 thickness typ/high | J1 conf | J2 conf | reason |
|---|---|---|---|---|---|---|---|---|
| cheese slice | chain | false | false | 2/5 | 2/5 | 0.82 | 0.93 | air_under_not_true(j1,j2) |
| kale | chain | false | true | 0.7/1.5 | 0.5/1 | 0.78 | 0.9 | air_under_not_true(j1) |
| luncheon slice | chain | false | false | 3/6 | 3/6 | 0.65 | 0.84 | air_under_not_true(j1,j2) |
| pita chips | chain | false | false | 3/5 | 3/6 | 0.91 | 0.93 | air_under_not_true(j1,j2) |
| shredded cabbage | chain | false | true | 0.8/2 | 0.7/1.5 | 0.72 | 0.89 | air_under_not_true(j1) |
| snow peas | chain | false | false | 1/2 | 1/2 | 0.72 | 0.94 | air_under_not_true(j1,j2) |
| snowpeas | chain | false | false | 1/2 | 0.8/1.5 | 0.72 | 0.92 | air_under_not_true(j1,j2) |
| tortilla chips | truth\|chain | false | true | 1.5/2.5 | 1.4/2.5 | 0.94 | 0.99 | air_under_not_true(j1) |

### 1.5 The names where the two models disagree on `sheet` or on `air_under`

`sheet` differs for 8 names and `air_under` for 5 (the sets overlap; `-` = no boolean answer: a name whose answers could not be parsed, or an `air_under` that is missing). Both models say `sheet` true for 14 names; J1 says it for 21, J2 for 15; `air_under` true: J1 7, J2 10.

| name | sources | J1 sheet | J1 air_under | J1 conf | J2 sheet | J2 air_under | J2 conf |
|---|---|---|---|---|---|---|---|
| cabbage shredded | chain | false | false | 0.87 | true | true | 0.94 |
| chips | chain | true | true | 0.68 | false | false | 0.95 |
| cucumber sliced | chain | true | false | 0.72 | false | false | 0.95 |
| kale | chain | true | false | 0.78 | true | true | 0.9 |
| naan | chain | true | false | 0.78 | false | false | 0.95 |
| nacho | chain | true | false | 0.78 | false | false | 0.9 |
| pita | chain | true | false | 0.74 | false | false | 0.87 |
| shredded cabbage | chain | true | false | 0.72 | true | true | 0.89 |
| sliced tomato | chain | true | false | 0.68 | false | false | 0.97 |
| tomato slice | truth\|chain | true | false | 0.72 | false | false | 0.95 |
| tortilla chips | truth\|chain | true | false | 0.94 | true | true | 0.99 |

### 1.6 Counts per source

| names occurring in | names | in S | in S_any | J1 sheet true | J2 sheet true | both sheet true |
|---|---|---|---|---|---|---|
| truth | 38 | 0 | 0 | 0 | 0 | 0 |
| truth\|chain | 31 | 0 | 0 | 2 | 1 | 1 |
| chain | 202 | 4 | 6 | 19 | 14 | 13 |
| all | 271 | 4 | 6 | 21 | 15 | 14 |

Truth names (those occurring in `rows_slim3.csv.gz`): 69, of which 0 in S. Chain names (those occurring in the three `tv_rows` files): 233, of which 4 in S.

### 1.7 The expectations (a) and (b) of 0.8, judged mechanically from the table (not explained away)

* **(a) FAILED.** (a) says that, with the true names, S holds "tortilla chips" and no other name of the FIT and validation families, and that "bell pepper" is not in S. Evaluated on the truth-name source as a whole (the HOLD families' names are in it; the planner reads this against the HOLD list), the truth names in S are: none. "bell pepper" is not in S. The same on the class without the confidence condition: the truth names in `in_S_any` are none. "tortilla chips" itself: not in S, first failing condition air_under_not_true(j1); J1 `sheet` true, `air_under` false, confidence 0.94; J2 `sheet` true, `air_under` true, confidence 0.99.
* **(b) HELD.** (b) says that the typical thickness the models give for "tortilla chips" is between 1.2 and 2.5 mm: J1 gives 1.5 mm, J2 gives 1.4 mm.

Nothing in this section changes the prompt, the class rule or a number of the table; they are frozen by the commit named in 1.1.

## 2. Readings fixed before the numbers

Written by the stage-4B worker after `pipeline/eval/fullplates_thin.py`, its unit tests `pipeline/tests/test_fullplates_thin.py` and its mutation record `results/fullplates/thin/mutants_arm.json` existed, and before any volume of the arms T and T2, or of one of their read-out variants, was computed on a real row. The planner can veto any reading; the worker does not wait for an answer. Nothing in section 0 and nothing in section 1 is edited. Where the declaration and its three amendments leave room, the reading below is the one the code implements and the unit tests check. Section 1 above was generated before amendments A2 and A3 were inserted into the planner's part (commits 05627eae and ba55863e, each alone); it is unchanged byte for byte, its sentence "Section 0 above is the planner's declaration and amendment A1" is true of the first 15438 bytes, and A2 and A3 follow those bytes (the generator `tools/thinprior_doc.py` and its tests now pin the planner's part by the four sha256 values and treat section 1 as the text up to the heading of this section).

**What had been seen before this section was written** (structure, code and committed results of other stages only). The planner's part of this document with A2 and A3, section 1, the status file of stage 4A, the modules and the document of stages 1 to 3 as far as they define the arms, the join, the five conditions and the bootstrap, the column names of `rows_slim3.csv.gz`, `rows_chain.csv.gz` and the prior table, and two rows of the prior table (printed with its header). From the committed files of stage 2: the keys of `identity2.json`, `score2.json` and `decision2.json`, the counts of `score2.json` (FIT items, plates, families, HOLD items per root), its six scores of the arms R0, CV, C2, C1, BL25 and BL50, and the numbers of conditions 1 and 2 of C1 in `decision2.json`; these are numbers of the base arms and are quoted in A3. No row of `rows_slim3.csv.gz`, `rows_chain.csv.gz` or `tv_rows_*.csv` had been loaded by this stage's code, no volume of an arm T had been computed or looked at, and the module had run only on hand-made rows, apart from two dry runs made to debug the code before it was committed, whose output is not used and was not written to a file of the repository (the committed stages are run again on committed code): `identity` into a scratch folder (base arms only: it showed that the gate compared the class numbers with the table's nine printed digits at 1e-12, which is wrong; the relative tolerance is now 1e-8 and a unit test pins it), and the whole scoring code with an EMPTY prior (no name in any class, so every arm equals its base arm and no item is affected) on the real FIT and validation rows, of which only the shapes of the tables, the number of affected items (zero) and counts of chips (75 per FIT cell of G and of K, 74 of them found in K) were printed.

### 2.1 Names, the table and the classes

* **A name is matched as written**: surrounding white space stripped, nothing else (no case folding, no plural, no synonym). A name that is not in the table is in no class (the arm leaves the item on the base volume). The names that are not in the table are counted per cell and per source (G: the truth's name; K: the chain item's name of the found items and the matched item's true name; an empty name counts under the empty name, a missed item has no chain name and is not counted) in `score4.json` and `unknown_names4.csv`. No language model is called.
* **The class S** is the `in_S` column of the frozen table; the module computes the same rule from the per-model columns (`pair_class`), a unit test compares it with `eval.thinprior.first_failure` on 1500 random answer pairs, and the identity gate compares it with the table on every name (the table's t, H and L hold nine significant digits, so the gate compares them at a relative 1e-8; the arm uses the numbers recomputed from the per-model columns, for S and S2 alike). **The class S2** (A3) is computed from the per-model columns only: `sheet` true by both models; `air_under` true by both models OR `thickness_mm.high` a number at most 4 mm (inclusive) in both models (a missing high thickness does not satisfy the second clause); the three numeric fields (typical thickness, piece length, piece height) finite and above 0 in both; both typical thicknesses at most 8 mm (inclusive); the larger typical thickness below 2 times the smaller (exclusive); both confidences at least 0.8 (inclusive, a missing one counts as 0). t, H and L of a name in S2 are the geometric means of the two typical thicknesses, the two piece heights and the two piece lengths, as in 0.2; they are computed here for "tortilla chips" because the table's own t, H and L columns are empty for names outside S.
* **Read-out classes**, fixed here because 0.3 and A1 leave room: T_any = the class of 0.2 without the confidence condition (the table's `in_S_any` columns); T_cap = the class S with t = the geometric mean of the two models' `high` thicknesses (H and L as in S; a name for which a model gave no `high` is out); T_one = a name is in when at least one model alone meets the per-model conditions of S (`sheet` and `air_under` true, the three numbers, typical thickness at most 8 mm, confidence at least 0.8; no ratio condition), with that model's typical thickness, piece height and piece length, and with the geometric means of the two models when both qualify; T_flat = the air rule of S2 without the confidence condition (so it contains T_any and every name whose two models call it a sheet with high thicknesses of at most 4 mm).

### 2.2 The arm and an affected item

* **T(X) = min(V_X, A t / 10)** with A in cm^2, t in mm and the result in mL, applied when the name is in the class, `h <= H` and `A <= L^2 / 100` (H, L, h in mm). The two size conditions are plain `<=` on the numbers as stored, without a tolerance: the tolerance of 1e-9 written in 0.6 belongs to the comparisons of the rule. A missing footprint or height leaves the item on the base volume. T(X) is not floored: the cap can be below 1 mL, and T(C1) can therefore be below the floor that C1 itself applies inside its blend.
* **An item is affected by an arm when the arm's volume differs from the base arm's volume** (exact comparison). So an item is not affected when its name is in no class, when a size condition fails, when the cap A t / 10 is not below the base volume (a cap equal to the volume included: nothing changes), and a missed item, whose volume is 0 in every arm, is never affected and never counted among the affected items; it keeps APE 100 in every statistic over all items.
* **Base arms.** G: R0, C2 and C1 as `eval.fullplates_blend.frame_arms` computes them on the rows of `rows_slim3.csv.gz`. K: as `eval.fullplates_chain.item_arms` computes them on stage 2's rows (A1 applied, C2 unfloored, C1 the blend with its floor inside, a missed item with volume 0). The base arms are imported, never written again; the identity gate compares them with a plain-numpy formula and with the committed scores of stages 1 and 2.

### 2.3 Rows, cells and sets

* **G (true masks, true names)**: `results/fullplates/stage3/rows_slim3.csv.gz` through stage 1's loader (the HOLD families are dropped at the load). Name = `name`, A = `f_footprint_cm2`, h = `height_med_mm`. FIT = the sets A and B outside HOLD under capture T2: cell G/ip is stage 1's unit FIT_T2_ip (iphone_v2) and G/v3b is FIT_T2_v3b (lidar_v3b nominal). **The validation plates in G** = stage 1's unit C_T2_ip (the 95 validation plates, capture T2, iphone_v2). Read-outs without a decision: FIT_T0_ip and FIT_T0_v3b (capture T0), and the older plates, the units D_T0_ip and D_T2_ip.
* **K (the chain's masks and names)**: stage 2's rows without the plates its identity gate left out (none) through stage 2's loader (the HOLD items are dropped at the load; the sealed-set kept chain items that are no row stay out until the HOLD step). Name = the `item_name` of the chain item `row_item` of a found item, taken from `results/fullplates/stage2/tv_rows_*.csv` by root, scene and chain item id; A = `footprint_cm2` and h = `height_med_mm` of that chain row; a missed item has no chain item. FIT = the scored items of the first sealed set outside HOLD: cell K/ip is root `main` (iphone_v2), K/v3b is root `v3b_nom` (lidar_v3b nominal). **The validation plates in K** = root `val`. The four cells of 0.6 are G/ip, G/v3b, K/ip, K/v3b.
* **The true-name variants** (T_true, T2_true) read the `true_name` of the matched ground-truth item of the published rows in the place of the chain's name; they exist on K only.

### 2.4 Statistics and intervals

* Per-item APE is the strict APE of stages 1 and 2, 100 |V / V_g - 1|, a missed item 100. The median is the headline; mean, 90th percentile and the signed median (found items only, as stage 2) are reported with it.
* **The interval of condition 1** is the percentile interval (2.5 and 97.5, B = 10000) of the difference of the median APE of the arm and of the base arm over the affected items of the cell, computed replicate by replicate on the same draws (so the two columns share the draws). Scene clusters use seed 20261205 and family units use seed 20261204. The draws are made once per set and kind, over the clusters of ALL the FIT rows of the set, as stage 1's score block and stage 2's core numbers make theirs (G: the scenes and families of all FIT rows of sets A and B, captures T0 and T2, both sensor models; K: those of all FIT rows of both roots); a cell takes the cluster indices of its own rows; so the number of affected items in a replicate varies with the clusters drawn. A replicate in which no affected item is drawn has no median and is left out of the percentiles; their number is reported (`nan_draws_scene`, `nan_draws_family`). The validation and read-out cells have draws of their own over their own scenes and families; no condition reads their intervals. The family-clustered interval is reported next to the scene-clustered one and decides nothing.
* **Per-plate totals.** G: over the scored items of the plate in the cell (HOLD items are not in the rows, as in stage 1). K: over all kept chain items of the plate, the rows of the found items and the kept chain items that are no row, with an extra capped by its own name (stage 2's plate frame); this exists for the validation plates only before the HOLD step, because the sealed plates also hold HOLD items and extras that cannot be told apart; the sealed plates' totals are made at the HOLD step. A plate "with an affected item" holds at least one item changed by the arm, an extra included.

### 2.5 The rule of 0.6 and amendment A2

* **Condition 1** in each of the four cells: at least 20 affected FIT items (found items; the count of the cell, not of the pair of cells); the median APE of the arm lower than the base's on them (strict); the upper end of the scene-clustered interval of the difference below 0 (strict; an interval that cannot be computed fails).
* **Condition 2** in each of the four cells: over ALL FIT items of the cell, found and missed (a missed item counts 100 in both columns), the median and the mean APE of the arm not larger than the base's (inclusive, tolerance 1e-9). On the validation plates, G and K: the median item APE and the median per-plate total APE of the arm each not worse than the base's by more than 0.25 point (arm minus base at most 0.25, inclusive with 1e-9): four numbers.
* **Condition 3** on the affected FIT items of K, under each sensor model: "more than 10 points worse" is the strict APE of the arm minus that of the base for the same item, in points, above 10 + 1e-9 (an increase of exactly 10 is not more than 10); "at most a quarter" is the count of such items over the count of affected items at most 0.25 + 1e-9. An item at the cap is every affected item: its volume is the cap, so the comparison is between the APE of the capped volume and the APE of the base volume. With no affected item the share is defined as 0 and the condition passes vacuously (condition 1 then fails).
* T(C1), T(C2), T2(C1) and T2(C2) are each judged alone; "holds" means all three conditions.
* **A2.** The five conditions of stage 2 for T(X) and T2(X) on the rows K with R0 as the reference are computed by stage 2's own `core_numbers`, `rule_inputs` and `evaluate_rule`. `core_numbers` computes its arms with the module-level functions `item_arms`, `nonrow_arms` and `plate_frame` and the constant `PAIRS` of `eval.fullplates_chain`; for the duration of the call this stage replaces them with wrappers that add the four arms to what the originals return (an extra is capped by its own `item_name`), and restores them afterwards. A unit test shows that with no arm added every number of `core_numbers` equals the unwrapped call, the identity gate shows that it equals the committed `score2.json`, and the decision step recomputes the verdicts of C1 and C2 from this run's numbers and stops unless they equal the committed `decision2.json`. **An arm is offered as a primary arm** when it holds by 0.6 and meets all five conditions of stage 2; after the HOLD step the second gate must also be untriggered.
* A2's added read-out (G and K once more with the names of a naming arm that docs/NAMER2.md selects) is not computed here; this stage has not read the naming study's outcome. If that study keeps the present naming, nothing is added.

### 2.6 Expectations of 0.8 and A3, judged mechanically

* **(c)** G, cells G/ip and G/v3b: "the chips" are the FIT items whose name is "tortilla chips"; the median strict APE of those items under T(C2), resp. T2(C2), between 10 and 35 inclusive under each sensor model. Held when both are.
* **(d)** K, per sensor model: "the true chips that the chain found" are the FIT items whose matched true name is "tortilla chips" and that are found. For T: at least 80 % of them carry a chain name in S. For T2 (A3's revision, read literally): between 50 and 75 % (inclusive) carry the chain name "tortilla chips" exactly; the share in S2 is reported next to it. For both: at most 15 % of the affected FIT items (arm on the base C2) have a matched true name other than "tortilla chips". Held when both sensor models meet both parts. The tables also give the affected items by whether their true name is in the class (the literal reading of 0.7, under which every item affected by T is a "false positive" because no true name is in S) and by whether it is a chip by truth.
* **(e)** each of the two arms of the family holds by 0.6 and, for each base arm and each sensor model, the mean APE over all FIT items of K falls (base minus arm) by 5 to 18 points and the median by 0.5 to 2.5 (T), resp. 4 to 14 and 0.3 to 2 (T2), inclusive.
* **(f)** at most 3 validation items affected, in G and in K, for each of the four arms (extras are not items here).
* **(g)** at the HOLD step: under each sensor model fewer than 5 % (strict) of the HOLD items of K, found and missed, are affected, and the second gate is not triggered.
* **Numbers reported once** (a headline, a share, a fall) are those of the worse sensor model: the larger APE, the larger share of wrong names, the smaller fall of the mean. Every expectation is judged on both sensor models.

### 2.7 The HOLD step

* Runs once, after `decision4.json` and this document with its results are committed; labelled "families not used for the design; fifth use of these rows". G: the HOLD items of stage 1's cells A_T2_ip and A_T2_v3b with their true names; K: the HOLD items of roots `main` and `v3b_nom` with the chain's names; every arm against its base with draws made over the HOLD rows of the set. **The second gate**: under either sensor model the mean APE over all HOLD items of K (found and missed) of T(X) larger than that of X by more than 1e-9. The per-plate totals of the first sealed set over all items of a plate (HOLD items enter) are made at this step.

### 2.8 What the record is made of

* The arms are pure functions of the committed rows and the frozen table (sha256 2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468). The module is tested on hand-made rows at every limit named above; the mutation record holds one-line deliberate defects of the module, each of which a test catches; an independent recomputation with plain pandas and numpy of the headline numbers is a data test of the results. Nothing is graded by the worker: the numbers, the verdicts of the rule and the expectations come from the committed files.
