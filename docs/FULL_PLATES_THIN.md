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

## 3. Results (scoring stage, before the HOLD step)

*Written by the stage-4B worker after the scoring stage had run on committed code and before the HOLD stage. Every table, every verdict and every number of this section and of the next is a generated block: it is rendered from the committed files of `results/fullplates/thin/` by `python3 -m tools.thin_arm_doc` and collected in `results/fullplates/thin/TABLES_THIN.md`, and it stands in the document between a pair of comment markers (`block` and `end`, each with the name of the block). `python3 -m tools.thin_arm_doc check` regenerates the blocks and compares them with this document and with that file, and a test looks for a number in the text between the blocks (there is none). The scoring ran once, on the code named in the block of the decision record, after the identity gate had passed and before any HOLD row was loaded or read: the loaders drop the HOLD families, and the HOLD stage has not run when this section is committed. The worker computed nothing by hand, ranks nothing and explains nothing away; where a sentence between the blocks says what a block shows, it says so without a number.*

### 3.1 What the rule returned

Rule `0.6` and amendment A2 were applied to each of the four arms: T(C1) and T(C2) with the class as first declared, T2(C1) and T2(C2) with the class of amendment A3. The five conditions of stage 2 are evaluated with stage 2's own functions on the rows K with R0 as the reference. An arm may be offered as a primary arm only if it holds by `0.6` and meets those five conditions, and after the HOLD step only if the second gate is not triggered. The rule does not rank the arms and the block below does not either. The expectations of `0.8` and A3 are stated HELD or FAILED from the numbers; expectation (g) belongs to the HOLD step.

<!-- block: thin_outcome -->
**What rule `0.6` and amendment A2 returned, applied mechanically to each arm (before the HOLD step; the rule does not rank the arms)**

| arm | class | holds by 0.6 | conditions of 0.6 that fail | meets stage 2's five conditions (A2) | conditions of stage 2 that fail | may be offered as a primary arm before the HOLD step |
|---|---|---|---|---|---|---|
| T(C1) | class as first declared | no | 1, 3 | no | 1 | no |
| T(C2) | class as first declared | no | 1, 3 | no | 3, 5 | no |
| T2(C1) | class changed after the prior table was read, before any volume was computed | yes | none | yes | none | yes |
| T2(C2) | class changed after the prior table was read, before any volume was computed | yes | none | no | 3, 5 | no |

- T(C1) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 1); it may not be offered as a primary arm before the HOLD step.
- T(C2) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.
- T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step.
- T2(C2) holds by `0.6`; it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.

Stage 2's own verdicts of C1 and C2 were recomputed from this run's numbers with stage 2's functions and compared with the committed `decision2.json`: C1 reproduced: yes (37 numbers, largest difference 0.0e+00); C2 reproduced: yes (38 numbers, largest difference 0.0e+00).

**Expectations of `0.8` and A3, judged mechanically (details in the block of the expectations; (g) is judged at the HOLD step)**

- T: (c) FAILED, (d) FAILED, (e) FAILED, (f) HELD, (g) pending: judged at the HOLD step.
- T2: (c) HELD, (d) HELD, (e) HELD, (f) HELD, (g) pending: judged at the HOLD step.

(a) and (b) are judged from the table alone (docs/FULL_PLATES_THIN.md section 1.7): (a) FAILED, (b) HELD.

Limit of every report of T and T2: the benefit rests on one food family of one simulator (the chips of a few scanned meshes); the thickness is the general knowledge of two language models, not a measurement; no real scan of a thin food exists in the project; the second sealed set shares its meshes and families with the first (declaration, `0.9`).
<!-- end: thin_outcome -->

The next block gives facts of the same files that belong next to the verdicts; they change no verdict.

<!-- block: thin_notes -->
**Read together with the verdicts (facts of the same files; nothing here changes a verdict)**

- Stage 2's condition 1 for T(C1): difference of the scores to R0 -2.055 [-5.474, +0.188] (family clusters, as stage 2 reads it), fail, margin -0.188 points. The smallest margin of the five conditions is that of condition 1: -0.188 points.
- Stage 2's condition 1 for T(C2): difference of the scores to R0 -4.300 [-7.188, -1.530] (family clusters, as stage 2 reads it), pass, margin 1.530 points. The smallest margin of the five conditions is that of condition 5: -0.219 points.
- Stage 2's condition 1 for T2(C1): difference of the scores to R0 -4.001 [-13.075, -0.048] (family clusters, as stage 2 reads it), pass, margin 0.048 points. The smallest margin of the five conditions is that of condition 1: 0.048 points.
- Stage 2's condition 1 for T2(C2): difference of the scores to R0 -6.115 [-14.761, -1.987] (family clusters, as stage 2 reads it), pass, margin 1.987 points. The smallest margin of the five conditions is that of condition 5: -0.219 points.
- Family-clustered intervals of the difference of the medians on the affected items (they decide nothing under `0.6`, declaration `0.5`): upper end below 0 in no cell; upper end not below 0, or not defined, in T(C1) K/ip, T(C1) K/v3b, T(C2) K/ip, T(C2) K/v3b, T2(C1) K/ip, T2(C1) K/v3b, T2(C2) K/ip, T2(C2) K/v3b; reduced to a single point (lower end equal to upper end) in T2(C1) G/ip, T2(C1) G/v3b, T2(C2) G/ip, T2(C2) G/v3b; no affected item in T(C1) G/ip, T(C1) G/v3b, T(C2) G/ip, T(C2) G/v3b.
- Family units that hold at least one affected item (count per arm and cell): T(C1) K/ip 2; T(C1) K/v3b 2; T(C2) K/ip 2; T(C2) K/v3b 2; T2(C1) G/ip 1; T2(C1) G/v3b 1; T2(C1) K/ip 2; T2(C1) K/v3b 2; T2(C2) G/ip 1; T2(C2) G/v3b 1; T2(C2) K/ip 2; T2(C2) K/v3b 2.
<!-- end: thin_notes -->

### 3.2 Rows, cells and the identity gate

The cells that the rule reads are G/ip, G/v3b, K/ip and K/v3b. G is the set with the true masks and the true names (the rows of stage 3, read through stage 1's loader); K is the set with the chain's masks and the chain's names (the rows of stage 2). The identity gate of section `2.8` compares the base arms and the score blocks of this module with a plain-numpy formula and with the committed numbers of stages 1 and 2 before any number of an arm T exists; its record was committed before the scoring stage ran.

<!-- block: thin_rows -->
**Cells (the four cells of `0.6` are G/ip, G/v3b, K/ip and K/v3b; items = scored ground-truth items; a missed item has volume 0 and APE 100 in every arm)**

| cell | what it is | set | role | items | found | missed | plates | family units |
|---|---|---|---|---|---|---|---|---|
| G/ip | G, FIT items, iphone_v2 | G | fit | 1092 | 1092 | 0 | 388 | 45 |
| G/v3b | G, FIT items, lidar_v3b nominal | G | fit | 1092 | 1092 | 0 | 388 | 45 |
| G/val | G, validation plates, iphone_v2 | G | val | 381 | 381 | 0 | 95 | 5 |
| G/T0_ip | G, FIT items, capture T0, iphone_v2 (read-out) | G | readout | 1092 | 1092 | 0 | 388 | 45 |
| G/T0_v3b | G, FIT items, capture T0, lidar_v3b (read-out) | G | readout | 397 | 397 | 0 | 118 | 29 |
| G/D_T0 | G, older plates, T0 (read-out) | G | readout | 65 | 65 | 0 | 21 | 21 |
| G/D_T2 | G, older plates, T2 (read-out) | G | readout | 65 | 65 | 0 | 21 | 21 |
| K/ip | K, FIT items, iphone_v2 (root main) | K | fit | 695 | 694 | 1 | 270 | 16 |
| K/v3b | K, FIT items, lidar_v3b nominal (root v3b_nom) | K | fit | 695 | 691 | 4 | 270 | 16 |
| K/val | K, validation plates (root val) | K | val | 381 | 381 | 0 | 95 | 5 |

FIT items of K: main 695 items on 270 plates, v3b_nom 695 items on 270 plates; 16 family units. Validation: 381 items on 95 plates in 5 family units. HOLD items (counted here, not loaded, not scored): main 514, v3b_nom 514; HOLD families: Edamame, Cereal bars+Nutrition bars, French_Fry, Biscuits, Sushi, Brownies, Peach, Green_Bean+Green_beans, Pork_Chop, Asparagus, Burrito.
Plates of K that the identity gate of stage 2 left out: val 0, main 0, v3b_nom 0. Names that are in no row of the frozen table, per cell: G/ip: 0; G/v3b: 0; G/val: 0; G/T0_ip: 0; G/T0_v3b: 0; G/D_T0: 0; G/D_T2: 0; K/ip: 0; K/v3b: 0; K/val: 0.
<!-- end: thin_rows -->

<!-- block: thin_identity -->
**Identity gate (before any number of an arm T): passed yes**

| check | passed |
|---|---|
| G score block equals stage1 core | yes |
| G arms equal independent formula | yes |
| K arms equal independent formula | yes |
| K score block equals score2 | yes |
| K core equals score2 | yes |
| wrappers add nothing | yes |
| every found item has a chain name | yes |
| S equals table | yes |
| S is the four names of A3 | yes |
| S2 is S plus tortilla chips | yes |
| no hold rows loaded | yes |
| wrappers restored | yes |

| comparison | numbers compared | largest absolute difference | keys in one record only |
|---|---|---|---|
| G: score block of the true-mask FIT rows against stage 1's `core.json` | 171 | 0.0e+00 | 0 |
| K: score block against `score2.json` | 171 | 0.0e+00 | 0 |
| K: stage 2's core numbers against `score2.json` | 393 | 0.0e+00 | 0 |
| K: core numbers with the wrappers that add no arm against the plain call | 393 | 0.0e+00 | 0 |

| base arm | G: largest difference to a plain-numpy formula | K: largest difference to a plain-numpy formula |
|---|---|---|
| R0 | 0.0 | 0.0 |
| C2 | 0.0 | 0.0 |
| C1 | 0.0 | 0.0 |

Code that ran: git head 44e7c8ed0a13, `pipeline/eval/fullplates_thin.py` sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, `pipeline/tests/test_fullplates_thin.py` sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2; code dirty: no; B = 10000.
Frozen table: sha256 2a18de742cd440a07b5bfca33dda545687da26b5a38582e7205e8f9cf5c00468, 271 names. Class S: crisps, potato chips, potato crisps, taco shell. Class S2: crisps, potato chips, potato crisps, taco shell, tortilla chips. Names in the read-out classes: T_cap 4, T_one 10, T_flat 11, T_any 6.
Names: 1385 found FIT items of K, of which 0 without a chain name; FIT names not in the table: "" 5 (the empty name is the name of an item without a chain item, a missed item; K/ip and K/v3b hold 5 missed items, the same number); names of G not in the table: none.
<!-- end: thin_identity -->

### 3.3 The rule, arm by arm

For each arm, the three conditions of `0.6` with every number they read, then the five conditions of stage 2 (amendment A2). In the tables x is the base arm of the arm (C1 for T(C1) and T2(C1), C2 for T(C2) and T2(C2)) and t is the arm. The interval of the first condition is the scene-clustered one, as section `2.5` reads `0.6`; the five conditions of stage 2 use the family-clustered interval of the scores, as stage 2 does.

<!-- block: thin_rule_T_C1 -->
**T(C1): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 0 | - | - | - | - | no | no | no | fail |
| G/v3b | 0 | - | - | - | - | no | no | no | fail |
| K/ip | 5 | 152.8 | 28.5 | -124.3 | +61.6 | no | yes | no | fail |
| K/v3b | 3 | 147.4 | 22.1 | -125.3 | +82.4 | no | yes | no | fail |

Condition 1 fail. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.17 -> 12.17 | 28.09 -> 28.09 | yes | yes | pass |
| G/v3b | 14.10 -> 14.10 | 29.71 -> 29.71 | yes | yes | pass |
| K/ip | 17.00 -> 17.00 | 38.12 -> 37.53 | yes | yes | pass |
| K/v3b | 21.26 -> 21.26 | 43.05 -> 42.71 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 7.55 -> 7.55 | +0.00 | 4.71 -> 4.71 | +0.00 | 0.25 | pass |
| K | 7.78 -> 7.78 | +0.00 | 5.26 -> 5.26 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 5 | 2 | 40.0 % | 25 % | fail |
| K/v3b | 3 | 1 | 33.3 % | 25 % | fail |

Condition 3 fail. Failing conditions of `0.6`: 1, 3. Rule `0.6` does not hold for T(C1).

**T(C1): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T(C1)) minus score(R0), family clusters, upper end below 0 | -2.055 [-5.474, +0.188] | -0.188 | fail |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | -1.840 (arm 7.782, R0 9.622) | 2.840 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +0.171 (arm 8.703, R0 8.533) | 0.829 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -1.311 (arm 7.380, R0 8.690) | 2.311 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 12.251 against 16.711 | 4.460 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 17.271 against 18.088 | 0.817 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | -0.926 (arm 5.256, R0 6.182) | 1.926 | pass |

Failing conditions of stage 2: 1.

Result: T_C1 does not hold with the chain's masks; failing: condition 1.
<!-- end: thin_rule_T_C1 -->

<!-- block: thin_rule_T_C2 -->
**T(C2): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 0 | - | - | - | - | no | no | no | fail |
| G/v3b | 0 | - | - | - | - | no | no | no | fail |
| K/ip | 5 | 154.0 | 28.5 | -125.4 | +65.6 | no | yes | no | fail |
| K/v3b | 3 | 207.7 | 22.1 | -185.6 | +77.8 | no | yes | no | fail |

Condition 1 fail. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.49 -> 12.49 | 27.27 -> 27.27 | yes | yes | pass |
| G/v3b | 12.70 -> 12.70 | 29.14 -> 29.14 | yes | yes | pass |
| K/ip | 15.08 -> 15.08 | 37.31 -> 36.70 | yes | yes | pass |
| K/v3b | 19.01 -> 19.01 | 42.38 -> 41.88 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 9.42 -> 9.42 | +0.00 | 6.91 -> 6.91 | +0.00 | 0.25 | pass |
| K | 10.24 -> 10.24 | +0.00 | 7.40 -> 7.40 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 5 | 2 | 40.0 % | 25 % | fail |
| K/v3b | 3 | 1 | 33.3 % | 25 % | fail |

Condition 3 fail. Failing conditions of `0.6`: 1, 3. Rule `0.6` does not hold for T(C2).

**T(C2): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T(C2)) minus score(R0), family clusters, upper end below 0 | -4.300 [-7.188, -1.530] | 1.530 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | +0.621 (arm 10.243, R0 9.622) | 0.379 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +1.001 (arm 9.534, R0 8.533) | -0.001 | fail |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -2.086 (arm 6.604, R0 8.690) | 3.086 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 8.629 against 16.711 | 8.082 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 15.009 against 18.088 | 3.078 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | +1.219 (arm 7.401, R0 6.182) | -0.219 | fail |

Failing conditions of stage 2: 3, 5.

Result: T_C2 does not hold with the chain's masks; failing: condition 3, condition 5.
<!-- end: thin_rule_T_C2 -->

<!-- block: thin_rule_T2_C1 -->
**T2(C1): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 73 | 166.4 | 26.3 | -140.2 | -125.6 | yes | yes | yes | pass |
| G/v3b | 72 | 154.2 | 28.0 | -126.2 | -90.2 | yes | yes | yes | pass |
| K/ip | 52 | 179.8 | 22.8 | -157.0 | -117.9 | yes | yes | yes | pass |
| K/v3b | 47 | 207.6 | 12.7 | -194.8 | -133.5 | yes | yes | yes | pass |

Condition 1 pass. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.17 -> 11.27 | 28.09 -> 17.53 | yes | yes | pass |
| G/v3b | 14.10 -> 13.25 | 29.71 -> 20.06 | yes | yes | pass |
| K/ip | 17.00 -> 15.76 | 38.12 -> 26.39 | yes | yes | pass |
| K/v3b | 21.26 -> 19.31 | 43.05 -> 29.78 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 7.55 -> 7.55 | +0.00 | 4.71 -> 4.71 | +0.00 | 0.25 | pass |
| K | 7.78 -> 7.78 | +0.00 | 5.26 -> 5.26 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 52 | 5 | 9.6 % | 25 % | pass |
| K/v3b | 47 | 3 | 6.4 % | 25 % | pass |

Condition 3 pass. Failing conditions of `0.6`: none. Rule `0.6` holds for T2(C1).

**T2(C1): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T2(C1)) minus score(R0), family clusters, upper end below 0 | -4.001 [-13.075, -0.048] | 0.048 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | -1.840 (arm 7.782, R0 9.622) | 2.840 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +0.171 (arm 8.703, R0 8.533) | 0.829 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -1.311 (arm 7.380, R0 8.690) | 2.311 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 8.672 against 16.711 | 8.039 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 13.194 against 18.088 | 4.893 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | -0.926 (arm 5.256, R0 6.182) | 1.926 | pass |

Failing conditions of stage 2: none.

Result: T2_C1 holds with the chain's masks.
<!-- end: thin_rule_T2_C1 -->

<!-- block: thin_rule_T2_C2 -->
**T2(C2): the three conditions of `0.6`, applied mechanically (APE in percent; x = the base arm, t = the arm)**

Condition 1, on the affected FIT items of each cell (upper end = upper end of the scene-clustered 95 % interval of the difference of the two medians):

| cell | affected items | median APE x | median APE t | difference t minus x | upper end | at least the minimum count | lower | upper end below 0 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | 73 | 168.1 | 26.3 | -141.8 | -130.1 | yes | yes | yes | pass |
| G/v3b | 72 | 162.4 | 28.0 | -134.4 | -97.9 | yes | yes | yes | pass |
| K/ip | 52 | 174.8 | 22.8 | -152.1 | -121.1 | yes | yes | yes | pass |
| K/v3b | 47 | 216.6 | 12.7 | -203.9 | -155.0 | yes | yes | yes | pass |

Condition 1 pass. Condition 2, on all FIT items of each cell (median and mean APE, x -> t), then on the validation plates (item and per-plate total, x -> t, difference, limit):

| cell | median APE | mean APE | median not larger | mean not larger | verdict |
|---|---|---|---|---|---|
| G/ip | 12.49 -> 11.55 | 27.27 -> 16.63 | yes | yes | pass |
| G/v3b | 12.70 -> 12.17 | 29.14 -> 18.74 | yes | yes | pass |
| K/ip | 15.08 -> 14.24 | 37.31 -> 25.57 | yes | yes | pass |
| K/v3b | 19.01 -> 17.20 | 42.38 -> 28.61 | yes | yes | pass |

| validation, set | median item APE | difference | median per-plate total APE | difference | limit | verdict |
|---|---|---|---|---|---|---|
| G | 9.42 -> 9.42 | +0.00 | 6.91 -> 6.91 | +0.00 | 0.25 | pass |
| K | 10.24 -> 10.24 | +0.00 | 7.40 -> 7.40 | +0.00 | 0.25 | pass |

Condition 2 pass. Condition 3, on the affected FIT items of K (an item is worse when its APE under the arm exceeds that under x by more than 10 points):

| cell | affected items | worse by more than 10 points | share | limit | verdict |
|---|---|---|---|---|---|
| K/ip | 52 | 5 | 9.6 % | 25 % | pass |
| K/v3b | 47 | 3 | 6.4 % | 25 % | pass |

Condition 3 pass. Failing conditions of `0.6`: none. Rule `0.6` holds for T2(C2).

**T2(C2): the five conditions of stage 2 (amendment A2), computed with stage 2's functions on the rows K with R0 as the reference (margin = distance from the limit in the passing direction, points)**

| condition | numbers | margin | verdict |
|---|---|---|---|
| 1: score(T2(C2)) minus score(R0), family clusters, upper end below 0 | -6.115 [-14.761, -1.987] | 1.987 | pass |
| 2: validation plates, median APE of the arm minus R0, at most 1.0 | +0.621 (arm 10.243, R0 9.622) | 0.379 | pass |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root main | +1.001 (arm 9.534, R0 8.533) | -0.001 | fail |
| 3: items of 80 mL and above, FIT, median APE of the arm minus R0, at most 1.0, root v3b_nom | -2.086 (arm 6.604, R0 8.690) | 3.086 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root main | 5.355 against 16.711 | 11.356 | pass |
| 4: absolute signed median of the arm not larger than that of R0, found FIT items, root v3b_nom | 11.457 against 18.088 | 6.631 | pass |
| 5: validation plates, median per-plate total APE of the arm minus R0, at most 1.0 | +1.219 (arm 7.401, R0 6.182) | -0.219 | fail |

Failing conditions of stage 2: 3, 5.

Result: T2_C2 does not hold with the chain's masks; failing: condition 3, condition 5.
<!-- end: thin_rule_T2_C2 -->

### 3.4 The affected items

An item is affected by an arm when the arm's volume differs from the volume of its base arm (section `2.2`). The first table counts the affected FIT items per arm and cell; in K an item is also counted by the true name of the matched ground-truth item, in two readings of a true positive of `0.7` (section `2.6`): whether that true name is in the class, and whether the item is a chip by truth. The second table gives the APE of the affected items before and after, with the interval of the difference of the medians for scene clusters and for family units. The two further tables give the affected items by true family unit and, in K, by the chain's name and the true name.

<!-- block: thin_affected -->
**Affected FIT items per arm and cell (an item is affected when the arm's volume differs from the base arm's; x = the base arm of the arm, t = the arm; in K the true name is the matched ground-truth item's; `-` = not defined, e.g. no affected item or a cell of G)**

| arm | cell | FIT items | affected items | share of the FIT items | affected items whose true name is in the class | affected items that are chips by truth | affected items that are not chips by truth | affected items worse by more than 10 points |
|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C1) | G/v3b | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C1) | K/ip | 695 | 5 | 0.7 % | 0 | 3 | 2 | 2 |
| T(C1) | K/v3b | 695 | 3 | 0.4 % | 0 | 2 | 1 | 1 |
| T(C2) | G/ip | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C2) | G/v3b | 1092 | 0 | 0.0 % | - | - | - | 0 |
| T(C2) | K/ip | 695 | 5 | 0.7 % | 0 | 3 | 2 | 2 |
| T(C2) | K/v3b | 695 | 3 | 0.4 % | 0 | 2 | 1 | 1 |
| T2(C1) | G/ip | 1092 | 73 | 6.7 % | - | - | - | 4 |
| T2(C1) | G/v3b | 1092 | 72 | 6.6 % | - | - | - | 6 |
| T2(C1) | K/ip | 695 | 52 | 7.5 % | 50 | 50 | 2 | 5 |
| T2(C1) | K/v3b | 695 | 47 | 6.8 % | 46 | 46 | 1 | 3 |
| T2(C2) | G/ip | 1092 | 73 | 6.7 % | - | - | - | 4 |
| T2(C2) | G/v3b | 1092 | 72 | 6.6 % | - | - | - | 7 |
| T2(C2) | K/ip | 695 | 52 | 7.5 % | 50 | 50 | 2 | 5 |
| T2(C2) | K/v3b | 695 | 47 | 6.8 % | 46 | 46 | 1 | 3 |

**APE of the affected items before and after (percent; the difference is the median of the arm minus the median of x, with the 95 % interval of the scene clusters and then of the family units; the last column counts the bootstrap replicates without an affected item, scene / family, which are left out of the percentiles)**

| arm | cell | affected items | median APE x -> t | mean APE x -> t | difference of medians, scene clusters | difference of medians, family units | replicates without an affected item |
|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C1) | G/v3b | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C1) | K/ip | 5 | 152.8 -> 28.5 | 132.3 -> 50.6 | -124.3 [-236.6, +61.6] | -124.3 [-160.9, +56.8] | 68 / 1141 |
| T(C1) | K/v3b | 3 | 147.4 -> 22.1 | 121.7 -> 42.6 | -125.3 [-194.6, +82.4] | -125.3 [-159.9, +82.4] | 470 / 1203 |
| T(C2) | G/ip | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C2) | G/v3b | 0 | - -> - | - -> - | - | - | 0 / 0 |
| T(C2) | K/ip | 5 | 154.0 -> 28.5 | 135.9 -> 50.6 | -125.4 [-243.7, +65.6] | -125.4 [-182.4, +62.7] | 68 / 1141 |
| T(C2) | K/v3b | 3 | 207.7 -> 22.1 | 157.9 -> 42.6 | -185.6 [-238.0, +77.8] | -185.6 [-211.8, +77.8] | 470 / 1203 |
| T2(C1) | G/ip | 73 | 166.4 -> 26.3 | 180.0 -> 22.2 | -140.2 [-182.2, -125.6] | -140.2 [-140.2, -140.2] | 0 / 3635 |
| T2(C1) | G/v3b | 72 | 154.2 -> 28.0 | 169.5 -> 23.2 | -126.2 [-174.9, -90.2] | -126.2 [-126.2, -126.2] | 0 / 3635 |
| T2(C1) | K/ip | 52 | 179.8 -> 22.8 | 180.7 -> 24.0 | -157.0 [-208.0, -117.9] | -157.0 [-161.2, +56.8] | 0 / 1141 |
| T2(C1) | K/v3b | 47 | 207.6 -> 12.7 | 215.2 -> 19.1 | -194.8 [-262.0, -133.5] | -194.8 [-197.4, +82.4] | 0 / 1203 |
| T2(C2) | G/ip | 73 | 168.1 -> 26.3 | 181.4 -> 22.2 | -141.8 [-179.6, -130.1] | -141.8 [-141.8, -141.8] | 0 / 3635 |
| T2(C2) | G/v3b | 72 | 162.4 -> 28.0 | 181.0 -> 23.2 | -134.4 [-188.2, -97.9] | -134.4 [-134.4, -134.4] | 0 / 3635 |
| T2(C2) | K/ip | 52 | 174.8 -> 22.8 | 180.8 -> 24.0 | -152.1 [-198.2, -121.1] | -152.1 [-155.2, +62.7] | 0 / 1141 |
| T2(C2) | K/v3b | 47 | 216.6 -> 12.7 | 222.8 -> 19.1 | -203.9 [-259.3, -155.0] | -203.9 [-205.1, +77.8] | 0 / 1203 |
<!-- end: thin_affected -->

<!-- block: thin_affected_family -->
**Affected FIT items by true family unit (G and K; APE in percent, x -> t)**

| arm | cell | family unit | affected items | median APE x -> t | mean APE x -> t |
|---|---|---|---|---|---|
| T(C1) | K/ip | Tortilla_Chips | 3 | 185.7 -> 24.8 | 199.0 -> 25.1 |
| T(C1) | K/ip | Gyoza | 2 | 32.2 -> 88.9 | 32.2 -> 88.9 |
| T(C1) | K/v3b | Tortilla_Chips | 2 | 180.0 -> 20.1 | 180.0 -> 20.1 |
| T(C1) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 5.2 -> 87.6 | 5.2 -> 87.6 |
| T(C2) | K/ip | Tortilla_Chips | 3 | 207.3 -> 24.8 | 209.0 -> 25.1 |
| T(C2) | K/ip | Gyoza | 2 | 26.2 -> 88.9 | 26.2 -> 88.9 |
| T(C2) | K/v3b | Tortilla_Chips | 2 | 231.9 -> 20.1 | 231.9 -> 20.1 |
| T(C2) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 9.9 -> 87.6 | 9.9 -> 87.6 |
| T2(C1) | G/ip | Tortilla_Chips | 73 | 166.4 -> 26.3 | 180.0 -> 22.2 |
| T2(C1) | G/v3b | Tortilla_Chips | 72 | 154.2 -> 28.0 | 169.5 -> 23.2 |
| T2(C1) | K/ip | Tortilla_Chips | 50 | 183.3 -> 22.1 | 186.7 -> 21.4 |
| T2(C1) | K/ip | Gyoza | 2 | 32.2 -> 88.9 | 32.2 -> 88.9 |
| T2(C1) | K/v3b | Tortilla_Chips | 46 | 210.1 -> 12.7 | 219.8 -> 17.6 |
| T2(C1) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 5.2 -> 87.6 | 5.2 -> 87.6 |
| T2(C2) | G/ip | Tortilla_Chips | 73 | 168.1 -> 26.3 | 181.4 -> 22.2 |
| T2(C2) | G/v3b | Tortilla_Chips | 72 | 162.4 -> 28.0 | 181.0 -> 23.2 |
| T2(C2) | K/ip | Tortilla_Chips | 50 | 177.3 -> 22.1 | 187.0 -> 21.4 |
| T2(C2) | K/ip | Gyoza | 2 | 26.2 -> 88.9 | 26.2 -> 88.9 |
| T2(C2) | K/v3b | Tortilla_Chips | 46 | 217.8 -> 12.7 | 227.4 -> 17.6 |
| T2(C2) | K/v3b | Chicken_Nugget+Chicken_breast+Chicken_tender+Chicken_thighs+Chicken_wings | 1 | 9.9 -> 87.6 | 9.9 -> 87.6 |
<!-- end: thin_affected_family -->

<!-- block: thin_affected_names_K -->
**Affected FIT items of K by the chain's name and the matched item's true name (`true name in the class` is the literal reading of `0.7`; APE in percent, x -> t)**

| arm | cell | chain's name | true name | true name in the class | affected items | median APE x -> t |
|---|---|---|---|---|---|---|
| T(C1) | K/ip | taco shell | gyoza | no | 2 | 32.2 -> 88.9 |
| T(C1) | K/ip | crisps | tortilla chips | no | 1 | 185.7 -> 24.8 |
| T(C1) | K/ip | potato crisps | tortilla chips | no | 1 | 258.5 -> 22.0 |
| T(C1) | K/ip | taco shell | tortilla chips | no | 1 | 152.8 -> 28.5 |
| T(C1) | K/v3b | crisps | chicken nugget | no | 1 | 5.2 -> 87.6 |
| T(C1) | K/v3b | crisps | tortilla chips | no | 1 | 212.6 -> 18.1 |
| T(C1) | K/v3b | potato crisps | tortilla chips | no | 1 | 147.4 -> 22.1 |
| T(C2) | K/ip | taco shell | gyoza | no | 2 | 26.2 -> 88.9 |
| T(C2) | K/ip | crisps | tortilla chips | no | 1 | 207.3 -> 24.8 |
| T(C2) | K/ip | potato crisps | tortilla chips | no | 1 | 265.7 -> 22.0 |
| T(C2) | K/ip | taco shell | tortilla chips | no | 1 | 154.0 -> 28.5 |
| T(C2) | K/v3b | crisps | chicken nugget | no | 1 | 9.9 -> 87.6 |
| T(C2) | K/v3b | crisps | tortilla chips | no | 1 | 256.0 -> 18.1 |
| T(C2) | K/v3b | potato crisps | tortilla chips | no | 1 | 207.7 -> 22.1 |
| T2(C1) | K/ip | tortilla chips | tortilla chips | yes | 47 | 182.4 -> 21.1 |
| T2(C1) | K/ip | taco shell | gyoza | no | 2 | 32.2 -> 88.9 |
| T2(C1) | K/ip | crisps | tortilla chips | yes | 1 | 185.7 -> 24.8 |
| T2(C1) | K/ip | potato crisps | tortilla chips | yes | 1 | 258.5 -> 22.0 |
| T2(C1) | K/ip | taco shell | tortilla chips | yes | 1 | 152.8 -> 28.5 |
| T2(C1) | K/v3b | tortilla chips | tortilla chips | yes | 44 | 211.0 -> 12.2 |
| T2(C1) | K/v3b | crisps | chicken nugget | no | 1 | 5.2 -> 87.6 |
| T2(C1) | K/v3b | crisps | tortilla chips | yes | 1 | 212.6 -> 18.1 |
| T2(C1) | K/v3b | potato crisps | tortilla chips | yes | 1 | 147.4 -> 22.1 |
| T2(C2) | K/ip | tortilla chips | tortilla chips | yes | 47 | 176.1 -> 21.1 |
| T2(C2) | K/ip | taco shell | gyoza | no | 2 | 26.2 -> 88.9 |
| T2(C2) | K/ip | crisps | tortilla chips | yes | 1 | 207.3 -> 24.8 |
| T2(C2) | K/ip | potato crisps | tortilla chips | yes | 1 | 265.7 -> 22.0 |
| T2(C2) | K/ip | taco shell | tortilla chips | yes | 1 | 154.0 -> 28.5 |
| T2(C2) | K/v3b | tortilla chips | tortilla chips | yes | 44 | 217.8 -> 12.2 |
| T2(C2) | K/v3b | crisps | chicken nugget | no | 1 | 9.9 -> 87.6 |
| T2(C2) | K/v3b | crisps | tortilla chips | yes | 1 | 256.0 -> 18.1 |
| T2(C2) | K/v3b | potato crisps | tortilla chips | yes | 1 | 207.7 -> 22.1 |
<!-- end: thin_affected_names_K -->

### 3.5 The chips

The chips are the FIT items whose true name is `tortilla chips`. The first table gives their median APE under every base arm and under the four arms. The second and the third give, for the chips that the chain found in K, the names the chain gave them and how many of those names are in each class; a chip named outside a class is a miss of the class.

<!-- block: thin_chips -->
**Median APE of the chips (the FIT items whose true name is `tortilla chips`) per arm and cell, percent**

| arm | G/ip | G/v3b | K/ip | K/v3b |
|---|---|---|---|---|
| chips by truth (found items) | 75 (75) | 75 (75) | 75 (74) | 75 (74) |
| R0 | 161.5 | 145.7 | 151.0 | 142.3 |
| C2 | 168.4 | 186.7 | 166.6 | 177.0 |
| C1 | 168.9 | 156.8 | 166.1 | 160.3 |
| T(C1) | 168.9 | 156.8 | 157.6 | 160.2 |
| T(C2) | 168.4 | 186.7 | 157.1 | 163.5 |
| T2(C1) | 26.4 | 29.0 | 29.9 | 29.2 |
| T2(C2) | 26.4 | 29.0 | 30.2 | 29.2 |

**K: the true chips that the chain found: how many carry the name `tortilla chips` and how many carry a name in each class**

| cell | found true chips | named `tortilla chips` | in S | in S2 | in cap | in one | in flat | in any |
|---|---|---|---|---|---|---|---|---|
| K/ip | 74 | 49 (66.2 %) | 3 (4.1 %) | 52 (70.3 %) | 3 (4.1 %) | 57 (77.0 %) | 57 (77.0 %) | 8 (10.8 %) |
| K/v3b | 74 | 46 (62.2 %) | 2 (2.7 %) | 48 (64.9 %) | 2 (2.7 %) | 53 (71.6 %) | 53 (71.6 %) | 7 (9.5 %) |

**K: the names the chain gave to the found true chips (the chips named outside the classes are the misses of the class)**

| cell | chain's name | found true chips | in S | in S2 | in cap | in one | in flat | in any |
|---|---|---|---|---|---|---|---|---|
| K/ip | tortilla chips | 49 | no | yes | no | yes | yes | no |
| K/ip | chips | 11 | no | no | no | no | no | no |
| K/ip | corn chips | 4 | no | no | no | yes | yes | yes |
| K/ip | abalone | 1 | no | no | no | no | no | no |
| K/ip | crisp | 1 | no | no | no | yes | yes | yes |
| K/ip | crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | guacamole | 1 | no | no | no | no | no | no |
| K/ip | pistachio | 1 | no | no | no | no | no | no |
| K/ip | potato crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | potstickers | 1 | no | no | no | no | no | no |
| K/ip | sugar | 1 | no | no | no | no | no | no |
| K/ip | taco shell | 1 | yes | yes | yes | yes | yes | yes |
| K/ip | tempura | 1 | no | no | no | no | no | no |
| K/v3b | tortilla chips | 46 | no | yes | no | yes | yes | no |
| K/v3b | chips | 15 | no | no | no | no | no | no |
| K/v3b | corn chips | 3 | no | no | no | yes | yes | yes |
| K/v3b | crisp | 2 | no | no | no | yes | yes | yes |
| K/v3b | abalone | 1 | no | no | no | no | no | no |
| K/v3b | crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/v3b | dumpling | 1 | no | no | no | no | no | no |
| K/v3b | guacamole | 1 | no | no | no | no | no | no |
| K/v3b | pita chips | 1 | no | no | no | no | no | no |
| K/v3b | potato crisps | 1 | yes | yes | yes | yes | yes | yes |
| K/v3b | potstickers | 1 | no | no | no | no | no | no |
| K/v3b | tempura | 1 | no | no | no | no | no | no |
<!-- end: thin_chips -->

### 3.6 Overall tables with the arms added

The overall tables of stage 1 (G) and of stage 2 (K), with the rows of the four arms added after the base arms R0, C2 and C1. They cover all items of a unit, found and missed, and the intervals are the percentile intervals of the declaration.

<!-- block: thin_overall_G -->
**Overall tables of stage 1 (true masks, true names) with the arms T and T2 added: all items of a unit; APE in percent; intervals 95 %, B = 10000**

| unit | arm | items | median APE, scene clusters | median APE, family units | mean APE | 90th percentile | signed median | share APE up to 10 | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|---|---|---|
| G/ip | R0 | 1092 | 15.1 [13.8, 16.7] | 15.1 [11.5, 20.7] | 30.7 | 61.1 | +12.9 | 34.5 % | - | +2.58 [+1.64, +3.92] |
| G/ip | C2 | 1092 | 12.5 [11.3, 13.6] | 12.5 [9.8, 15.6] | 27.3 | 46.6 | +4.1 | 42.4 % | -2.58 [-3.92, -1.64] | - |
| G/ip | C1 | 1092 | 12.2 [10.9, 13.6] | 12.2 [9.1, 17.2] | 28.1 | 50.6 | +7.5 | 44.1 % | -2.90 [-4.12, -1.95] | -0.32 [-1.08, +0.60] |
| G/ip | T(C1) | 1092 | 12.2 [10.9, 13.6] | 12.2 [9.1, 17.2] | 28.1 | 50.6 | +7.5 | 44.1 % | -2.90 [-4.12, -1.95] | -0.32 [-1.08, +0.60] |
| G/ip | T(C2) | 1092 | 12.5 [11.3, 13.6] | 12.5 [9.8, 15.6] | 27.3 | 46.6 | +4.1 | 42.4 % | -2.58 [-3.92, -1.64] | +0.00 [+0.00, +0.00] |
| G/ip | T2(C1) | 1092 | 11.3 [10.0, 12.6] | 11.3 [8.9, 14.5] | 17.5 | 35.7 | +4.8 | 46.3 % | -3.80 [-5.04, -2.71] | -1.22 [-1.91, -0.29] |
| G/ip | T2(C2) | 1092 | 11.5 [10.6, 12.6] | 11.5 [9.7, 13.9] | 16.6 | 32.2 | +1.4 | 44.7 % | -3.52 [-4.85, -2.34] | -0.94 [-1.35, -0.33] |
| G/v3b | R0 | 1092 | 16.9 [15.6, 18.7] | 16.9 [13.1, 21.1] | 31.4 | 63.7 | +9.5 | 33.6 % | - | +4.20 [+3.01, +5.74] |
| G/v3b | C2 | 1092 | 12.7 [11.6, 14.1] | 12.7 [9.2, 17.0] | 29.1 | 53.3 | +6.9 | 42.0 % | -4.20 [-5.74, -3.01] | - |
| G/v3b | C1 | 1092 | 14.1 [12.9, 15.7] | 14.1 [10.2, 19.3] | 29.7 | 58.5 | +8.9 | 38.8 % | -2.80 [-4.30, -1.45] | +1.40 [+0.66, +2.33] |
| G/v3b | T(C1) | 1092 | 14.1 [12.9, 15.7] | 14.1 [10.2, 19.3] | 29.7 | 58.5 | +8.9 | 38.8 % | -2.80 [-4.30, -1.45] | +1.40 [+0.66, +2.33] |
| G/v3b | T(C2) | 1092 | 12.7 [11.6, 14.1] | 12.7 [9.2, 17.0] | 29.1 | 53.3 | +6.9 | 42.0 % | -4.20 [-5.74, -3.01] | +0.00 [+0.00, +0.00] |
| G/v3b | T2(C1) | 1092 | 13.2 [12.2, 14.6] | 13.2 [10.0, 16.7] | 20.1 | 41.1 | +5.6 | 40.6 % | -3.65 [-5.23, -2.38] | +0.55 [-0.29, +1.34] |
| G/v3b | T2(C2) | 1092 | 12.2 [10.8, 13.0] | 12.2 [9.1, 15.1] | 18.7 | 37.8 | +3.8 | 43.8 % | -4.73 [-6.51, -3.64] | -0.54 [-1.31, -0.22] |
| G/val | R0 | 381 | 9.2 [7.7, 10.5] | 9.2 [7.7, 9.9] | 11.8 | 24.7 | +2.4 | 53.5 % | - | -0.22 [-2.10, +1.36] |
| G/val | C2 | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | - |
| G/val | C1 | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T(C1) | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T(C2) | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | +0.00 [+0.00, +0.00] |
| G/val | T2(C1) | 381 | 7.5 [6.4, 8.2] | 7.5 [5.9, 8.3] | 9.5 | 19.7 | -2.8 | 63.0 % | -1.64 [-3.30, +0.07] | -1.87 [-2.84, -1.11] |
| G/val | T2(C2) | 381 | 9.4 [8.2, 10.6] | 9.4 [7.8, 11.1] | 11.0 | 20.5 | -6.7 | 52.8 % | +0.22 [-1.36, +2.10] | +0.00 [+0.00, +0.00] |
| G/T0_ip | R0 | 1092 | 21.1 [19.3, 23.0] | 21.1 [15.3, 28.8] | 38.1 | 70.0 | +20.2 | 25.3 % | - | +9.21 [+7.59, +10.63] |
| G/T0_ip | C2 | 1092 | 11.9 [10.9, 13.1] | 11.9 [9.3, 16.8] | 28.3 | 51.6 | +7.9 | 43.0 % | -9.21 [-10.63, -7.59] | - |
| G/T0_ip | C1 | 1092 | 13.3 [12.3, 15.1] | 13.3 [8.9, 19.3] | 30.3 | 55.6 | +11.6 | 40.8 % | -7.82 [-8.97, -6.23] | +1.40 [+0.81, +2.42] |
| G/T0_ip | T(C1) | 1092 | 13.3 [12.3, 15.1] | 13.3 [8.9, 19.3] | 30.3 | 55.6 | +11.6 | 40.8 % | -7.82 [-8.97, -6.23] | +1.40 [+0.81, +2.42] |
| G/T0_ip | T(C2) | 1092 | 11.9 [10.9, 13.1] | 11.9 [9.3, 16.8] | 28.3 | 51.6 | +7.9 | 43.0 % | -9.21 [-10.63, -7.59] | +0.00 [+0.00, +0.00] |
| G/T0_ip | T2(C1) | 1092 | 12.6 [11.3, 13.6] | 12.6 [8.7, 16.8] | 19.1 | 39.6 | +7.7 | 42.7 % | -8.54 [-9.90, -6.90] | +0.67 [-0.13, +1.40] |
| G/T0_ip | T2(C2) | 1092 | 11.2 [10.4, 12.2] | 11.2 [9.3, 14.4] | 17.5 | 35.3 | +3.6 | 45.0 % | -9.94 [-11.38, -8.14] | -0.73 [-1.20, -0.25] |
| G/T0_v3b | R0 | 397 | 13.7 [11.9, 15.2] | 13.7 [11.3, 16.2] | 17.3 | 38.2 | +9.6 | 37.5 % | - | +5.88 [+4.16, +7.42] |
| G/T0_v3b | C2 | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | - |
| G/T0_v3b | C1 | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T(C1) | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T(C2) | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | +0.00 [+0.00, +0.00] |
| G/T0_v3b | T2(C1) | 397 | 8.2 [7.3, 9.2] | 8.2 [6.2, 11.4] | 12.8 | 30.4 | +3.3 | 56.9 % | -5.47 [-6.94, -3.68] | +0.42 [-0.21, +1.16] |
| G/T0_v3b | T2(C2) | 397 | 7.8 [6.7, 8.5] | 7.8 [6.3, 9.9] | 11.8 | 27.2 | +0.4 | 58.4 % | -5.88 [-7.42, -4.16] | +0.00 [+0.00, +0.00] |
| G/D_T0 | R0 | 65 | 13.6 [9.6, 19.6] | 13.6 [10.0, 19.2] | 20.0 | 41.9 | +11.1 | 35.4 % | - | +4.31 [+0.18, +11.44] |
| G/D_T0 | C2 | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | - |
| G/D_T0 | C1 | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T(C1) | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T(C2) | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | +0.00 [+0.00, +0.00] |
| G/D_T0 | T2(C1) | 65 | 9.1 [5.4, 11.7] | 9.1 [5.4, 12.1] | 12.0 | 27.0 | +0.8 | 52.3 % | -4.50 [-12.04, -1.39] | -0.19 [-3.34, +1.96] |
| G/D_T0 | T2(C2) | 65 | 9.3 [7.0, 14.0] | 9.3 [7.1, 13.6] | 12.4 | 22.8 | -4.5 | 53.8 % | -4.31 [-11.44, -0.18] | +0.00 [+0.00, +0.00] |
| G/D_T2 | R0 | 65 | 11.3 [6.9, 18.0] | 11.3 [6.5, 17.2] | 14.7 | 33.5 | +2.1 | 46.2 % | - | +0.37 [-4.50, +6.78] |
| G/D_T2 | C2 | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | - |
| G/D_T2 | C1 | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T(C1) | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T(C2) | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | +0.00 [+0.00, +0.00] |
| G/D_T2 | T2(C1) | 65 | 8.9 [7.4, 11.9] | 8.9 [7.1, 11.2] | 11.0 | 20.9 | -2.0 | 56.9 % | -2.46 [-8.27, +2.26] | -2.09 [-4.17, +0.61] |
| G/D_T2 | T2(C2) | 65 | 11.0 [8.1, 14.2] | 11.0 [8.2, 13.8] | 11.8 | 21.7 | -8.1 | 49.2 % | -0.37 [-6.78, +4.50] | +0.00 [+0.00, +0.00] |
<!-- end: thin_overall_G -->

<!-- block: thin_overall_K -->
**Overall tables of stage 2 (the chain's masks and names) with the arms T and T2 added: all scored items of a unit, missed items counted at APE 100; APE in percent**

| unit | arm | items | median APE, scene clusters | median APE, family units | mean APE | 90th percentile | signed median | share APE up to 10 | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|---|---|---|
| K/ip | R0 | 695 | 20.8 [17.9, 24.3] | 20.8 [13.8, 32.3] | 40.4 | 85.0 | +16.7 | 28.3 % | - | +5.68 [+3.35, +8.49] |
| K/ip | C2 | 695 | 15.1 [13.8, 16.3] | 15.1 [12.2, 25.2] | 37.3 | 85.6 | +9.2 | 34.4 % | -5.68 [-8.49, -3.35] | - |
| K/ip | C1 | 695 | 17.0 [15.1, 18.6] | 17.0 [11.6, 26.2] | 38.1 | 81.9 | +12.6 | 32.2 % | -3.76 [-6.16, -1.69] | +1.91 [+0.94, +2.87] |
| K/ip | T(C1) | 695 | 17.0 [15.1, 18.6] | 17.0 [11.6, 25.5] | 37.5 | 81.4 | +12.3 | 32.2 % | -3.76 [-6.16, -1.69] | +1.91 [+0.94, +2.87] |
| K/ip | T(C2) | 695 | 15.1 [13.8, 16.3] | 15.1 [12.2, 24.8] | 36.7 | 85.2 | +8.6 | 34.4 % | -5.68 [-8.49, -3.35] | +0.00 [+0.00, +0.00] |
| K/ip | T2(C1) | 695 | 15.8 [13.9, 17.3] | 15.8 [11.5, 20.8] | 26.4 | 54.2 | +8.7 | 34.5 % | -5.00 [-7.58, -2.73] | +0.68 [-0.56, +1.84] |
| K/ip | T2(C2) | 695 | 14.2 [13.3, 15.5] | 14.2 [12.1, 18.1] | 25.6 | 56.3 | +5.4 | 36.7 % | -6.51 [-9.44, -3.96] | -0.84 [-1.37, -0.21] |
| K/v3b | R0 | 695 | 23.3 [20.5, 26.4] | 23.3 [17.2, 34.2] | 43.7 | 95.2 | +18.1 | 24.9 % | - | +4.30 [+1.95, +6.95] |
| K/v3b | C2 | 695 | 19.0 [16.9, 21.4] | 19.0 [12.1, 31.6] | 42.4 | 100.0 | +15.2 | 30.4 % | -4.30 [-6.95, -1.95] | - |
| K/v3b | C1 | 695 | 21.3 [19.3, 23.4] | 21.3 [13.7, 33.3] | 43.0 | 99.8 | +17.6 | 26.9 % | -2.05 [-4.49, -0.12] | +2.25 [+0.73, +3.34] |
| K/v3b | T(C1) | 695 | 21.3 [19.3, 23.3] | 21.3 [13.7, 32.2] | 42.7 | 96.5 | +17.3 | 26.8 % | -2.05 [-4.54, -0.14] | +2.25 [+0.71, +3.35] |
| K/v3b | T(C2) | 695 | 19.0 [17.1, 21.4] | 19.0 [12.1, 30.6] | 41.9 | 99.8 | +15.0 | 30.2 % | -4.30 [-6.98, -1.95] | +0.00 [-0.28, +0.32] |
| K/v3b | T2(C1) | 695 | 19.3 [17.2, 21.2] | 19.3 [13.1, 23.9] | 29.8 | 68.0 | +13.2 | 29.5 % | -4.00 [-6.80, -1.78] | +0.30 [-1.44, +1.64] |
| K/v3b | T2(C2) | 695 | 17.2 [15.1, 19.0] | 17.2 [11.7, 22.5] | 28.6 | 70.6 | +11.5 | 32.9 % | -6.12 [-9.23, -3.63] | -1.81 [-3.27, -0.88] |
| K/val | R0 | 381 | 9.6 [8.3, 10.5] | 9.6 [8.3, 10.4] | 12.1 | 25.6 | +0.9 | 52.2 % | - | -0.62 [-2.14, +0.73] |
| K/val | C2 | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | - |
| K/val | C1 | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T(C1) | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T(C2) | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | +0.00 [+0.00, +0.00] |
| K/val | T2(C1) | 381 | 7.8 [6.8, 9.0] | 7.8 [6.3, 8.5] | 10.6 | 22.7 | -4.0 | 59.1 % | -1.84 [-3.09, -0.18] | -2.46 [-3.12, -1.60] |
| K/val | T2(C2) | 381 | 10.2 [8.8, 11.4] | 10.2 [8.5, 11.8] | 11.8 | 22.4 | -7.3 | 49.3 % | +0.62 [-0.73, +2.14] | +0.00 [+0.00, +0.00] |
<!-- end: thin_overall_K -->

### 3.7 The size conditions that bind

How often each of the two size conditions of `0.3` decides, among the found items whose name is in the class.

<!-- block: thin_binds -->
**The size conditions (found items whose name is in the class: how often the height condition h <= H and the footprint condition A <= L^2 / 100 bind; `capped` = the cap A t / 10 is below the base volume, so the item is affected)**

| arm | cell | items in the class | fail the height condition only | fail the footprint condition only | fail both | pass both | pass both and capped | pass both, cap not below the volume |
|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | G/v3b | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C1) | K/ip | 5 | 0 | 0 | 0 | 5 | 5 | 0 |
| T(C1) | K/v3b | 3 | 0 | 0 | 0 | 3 | 3 | 0 |
| T(C1) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/ip | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/v3b | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T(C2) | K/ip | 5 | 0 | 0 | 0 | 5 | 5 | 0 |
| T(C2) | K/v3b | 3 | 0 | 0 | 0 | 3 | 3 | 0 |
| T(C2) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C1) | G/ip | 75 | 2 | 0 | 0 | 73 | 73 | 0 |
| T2(C1) | G/v3b | 75 | 3 | 0 | 0 | 72 | 72 | 0 |
| T2(C1) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C1) | K/ip | 56 | 4 | 0 | 0 | 52 | 52 | 0 |
| T2(C1) | K/v3b | 51 | 4 | 0 | 0 | 47 | 47 | 0 |
| T2(C1) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | G/ip | 75 | 2 | 0 | 0 | 73 | 73 | 0 |
| T2(C2) | G/v3b | 75 | 3 | 0 | 0 | 72 | 72 | 0 |
| T2(C2) | G/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| T2(C2) | K/ip | 56 | 4 | 0 | 0 | 52 | 52 | 0 |
| T2(C2) | K/v3b | 51 | 4 | 0 | 0 | 47 | 47 | 0 |
| T2(C2) | K/val | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
<!-- end: thin_binds -->

### 3.8 Per-plate totals

The per-plate totals of G (all scored items of a plate), those of K on the validation plates, and the plates of G that hold at least one affected item. The per-plate totals of the sealed plates of K are made at the HOLD step: those plates also hold HOLD items and extras that cannot be told apart before it (section `2.4`).

<!-- block: thin_plates -->
**Per-plate totals of G over the scored items of a plate (cells G/ip, G/v3b and G/val; the carve and plane strata of stage 1 are in `plates4_G.csv`)**

| cell | arm | plates | median per-plate total APE, scene clusters | signed median | mean APE | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|---|
| G/ip | R0 | 388 | 13.1 [10.7, 14.9] | +10.6 | 20.6 | - | +3.43 [+1.24, +5.00] |
| G/ip | C2 | 388 | 9.7 [8.6, 11.0] | +1.8 | 16.4 | -3.43 [-5.00, -1.24] | - |
| G/ip | C1 | 388 | 9.4 [7.9, 11.2] | +5.1 | 17.1 | -3.70 [-5.23, -1.55] | -0.27 [-1.36, +1.09] |
| G/ip | T(C1) | 388 | 9.4 [7.9, 11.2] | +5.1 | 17.1 | - | - |
| G/ip | T(C2) | 388 | 9.7 [8.6, 11.0] | +1.8 | 16.4 | - | - |
| G/ip | T2(C1) | 388 | 8.4 [7.1, 9.6] | +3.1 | 12.1 | - | - |
| G/ip | T2(C2) | 388 | 8.7 [7.6, 9.8] | +0.1 | 11.5 | - | - |
| G/v3b | R0 | 388 | 12.0 [10.9, 14.1] | +9.3 | 20.7 | - | +2.84 [+1.04, +4.67] |
| G/v3b | C2 | 388 | 9.2 [7.8, 11.3] | +4.7 | 17.9 | -2.84 [-4.67, -1.04] | - |
| G/v3b | C1 | 388 | 10.4 [8.6, 12.6] | +7.3 | 18.8 | -1.66 [-3.56, +0.12] | +1.18 [-0.39, +2.44] |
| G/v3b | T(C1) | 388 | 10.4 [8.6, 12.6] | +7.3 | 18.8 | - | - |
| G/v3b | T(C2) | 388 | 9.2 [7.8, 11.3] | +4.7 | 17.9 | - | - |
| G/v3b | T2(C1) | 388 | 9.3 [7.7, 11.1] | +5.3 | 14.5 | - | - |
| G/v3b | T2(C2) | 388 | 8.4 [7.0, 9.5] | +3.6 | 13.3 | - | - |
| G/val | R0 | 95 | 6.5 [5.0, 7.9] | +2.5 | 7.7 | - | -0.40 [-2.56, +1.42] |
| G/val | C2 | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | +0.40 [-1.42, +2.56] | - |
| G/val | C1 | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | -1.79 [-3.49, +0.26] | -2.19 [-3.36, -1.20] |
| G/val | T(C1) | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | - | - |
| G/val | T(C2) | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | - | - |
| G/val | T2(C1) | 95 | 4.7 [3.9, 5.7] | -3.6 | 5.4 | - | - |
| G/val | T2(C2) | 95 | 6.9 [5.9, 8.5] | -6.5 | 7.5 | - | - |

**Per-plate totals of K on the validation plates (all kept chain items of a plate; the sealed plates are totalled at the HOLD step only)**

| arm | plates | median per-plate total APE, scene clusters | signed median | mean APE | minus R0, scene clusters | minus C2, scene clusters |
|---|---|---|---|---|---|---|
| R0 | 95 | 6.2 [4.4, 7.4] | +1.4 | 7.6 | - | -1.22 [-3.25, +0.44] |
| C2 | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | +1.22 [-0.44, +3.25] | - |
| C1 | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | -0.93 [-2.72, +1.37] | -2.14 [-3.27, -0.99] |
| T(C1) | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | - | - |
| T(C2) | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | - | - |
| T2(C1) | 95 | 5.3 [4.2, 6.5] | -3.8 | 6.6 | - | - |
| T2(C2) | 95 | 7.4 [6.3, 8.9] | -7.1 | 8.2 | - | - |

**Plates that hold at least one affected item (G; per-plate total over the scored items of the plate; APE in percent, x -> t over those plates)**

| arm | cell | plates with an affected item | median APE of the plate total x -> t | mean x -> t | plates where the APE falls | plates where the APE rises |
|---|---|---|---|---|---|---|
| T2(C1) | G/ip | 62 | 23.8 -> 11.2 | 46.0 -> 14.6 | 52 | 10 |
| T2(C1) | G/v3b | 62 | 28.1 -> 14.2 | 45.8 -> 19.1 | 51 | 11 |
| T2(C1) | G/T0_ip | 62 | 28.6 -> 14.1 | 51.7 -> 16.5 | 54 | 8 |
| T2(C2) | G/ip | 62 | 22.5 -> 10.7 | 44.1 -> 13.4 | 50 | 12 |
| T2(C2) | G/v3b | 62 | 25.3 -> 12.0 | 46.4 -> 17.4 | 51 | 11 |
| T2(C2) | G/T0_ip | 62 | 25.2 -> 11.5 | 47.9 -> 14.8 | 51 | 11 |
<!-- end: thin_plates -->

### 3.9 Read-out variants

The read-out variants of `0.3`, A1 and A3 (T_cap, T_one, T_flat, T_any, T_nosize, T2_nosize, and on K the variants with the true name of the matched item). They decide nothing.

<!-- block: thin_readouts -->
**Read-out variants (no decision; x = the base arm of the arm, t = the arm; APE in percent; the variants are defined in `0.3`, A1 and section 2.1; the `true` variants exist on K only)**

| arm | cell | affected items | median APE of the affected items x -> t | median APE over all FIT items x -> t | mean APE over all FIT items x -> t | affected items worse by more than 10 points |
|---|---|---|---|---|---|---|
| T_cap(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_cap(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_cap(C1) | K/ip | 5 | 152.8 -> 47.4 | 17.00 -> 17.00 | 38.12 -> 37.57 | 2 |
| T_cap(C1) | K/v3b | 3 | 147.4 -> 58.0 | 21.26 -> 21.26 | 43.05 -> 42.78 | 1 |
| T_cap(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_cap(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_cap(C2) | K/ip | 5 | 154.0 -> 47.4 | 15.08 -> 15.08 | 37.31 -> 36.73 | 2 |
| T_cap(C2) | K/v3b | 3 | 207.7 -> 58.0 | 19.01 -> 19.04 | 42.38 -> 41.96 | 1 |
| T_one(C1) | G/ip | 75 | 168.9 -> 27.8 | 12.17 -> 11.41 | 28.09 -> 16.76 | 5 |
| T_one(C1) | G/v3b | 75 | 156.8 -> 29.3 | 14.10 -> 13.35 | 29.71 -> 18.87 | 6 |
| T_one(C1) | K/ip | 69 | 149.6 -> 27.4 | 17.00 -> 16.32 | 38.12 -> 25.02 | 14 |
| T_one(C1) | K/v3b | 63 | 162.5 -> 17.6 | 21.26 -> 19.52 | 43.05 -> 28.42 | 13 |
| T_one(C2) | G/ip | 75 | 168.4 -> 27.8 | 12.49 -> 11.63 | 27.27 -> 15.90 | 4 |
| T_one(C2) | G/v3b | 75 | 186.7 -> 29.3 | 12.70 -> 12.25 | 29.14 -> 17.58 | 7 |
| T_one(C2) | K/ip | 69 | 154.0 -> 27.4 | 15.08 -> 14.39 | 37.31 -> 24.10 | 14 |
| T_one(C2) | K/v3b | 63 | 190.0 -> 17.6 | 19.01 -> 17.35 | 42.38 -> 27.11 | 12 |
| T_flat(C1) | G/ip | 73 | 166.4 -> 26.3 | 12.17 -> 11.27 | 28.09 -> 17.53 | 4 |
| T_flat(C1) | G/v3b | 72 | 154.2 -> 28.0 | 14.10 -> 13.25 | 29.71 -> 20.06 | 6 |
| T_flat(C1) | K/ip | 64 | 151.2 -> 25.5 | 17.00 -> 15.97 | 38.12 -> 26.36 | 11 |
| T_flat(C1) | K/v3b | 57 | 169.4 -> 13.5 | 21.26 -> 19.52 | 43.05 -> 29.69 | 9 |
| T_flat(C2) | G/ip | 73 | 168.1 -> 26.3 | 12.49 -> 11.55 | 27.27 -> 16.63 | 4 |
| T_flat(C2) | G/v3b | 72 | 162.4 -> 28.0 | 12.70 -> 12.17 | 29.14 -> 18.74 | 7 |
| T_flat(C2) | K/ip | 64 | 155.5 -> 25.5 | 15.08 -> 14.31 | 37.31 -> 25.44 | 11 |
| T_flat(C2) | K/v3b | 57 | 191.4 -> 13.5 | 19.01 -> 17.32 | 42.38 -> 28.37 | 9 |
| T_any(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_any(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_any(C1) | K/ip | 16 | 61.3 -> 56.6 | 17.00 -> 17.05 | 38.12 -> 37.37 | 7 |
| T_any(C1) | K/v3b | 13 | 18.9 -> 46.3 | 21.26 -> 21.60 | 43.05 -> 42.62 | 7 |
| T_any(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_any(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_any(C2) | K/ip | 16 | 70.5 -> 56.6 | 15.08 -> 15.09 | 37.31 -> 36.43 | 7 |
| T_any(C2) | K/v3b | 13 | 28.5 -> 46.3 | 19.01 -> 19.23 | 42.38 -> 41.64 | 7 |
| T_nosize(C1) | G/ip | 0 | - -> - | 12.17 -> 12.17 | 28.09 -> 28.09 | 0 |
| T_nosize(C1) | G/v3b | 0 | - -> - | 14.10 -> 14.10 | 29.71 -> 29.71 | 0 |
| T_nosize(C1) | K/ip | 5 | 152.8 -> 28.5 | 17.00 -> 17.00 | 38.12 -> 37.53 | 2 |
| T_nosize(C1) | K/v3b | 3 | 147.4 -> 22.1 | 21.26 -> 21.26 | 43.05 -> 42.71 | 1 |
| T_nosize(C2) | G/ip | 0 | - -> - | 12.49 -> 12.49 | 27.27 -> 27.27 | 0 |
| T_nosize(C2) | G/v3b | 0 | - -> - | 12.70 -> 12.70 | 29.14 -> 29.14 | 0 |
| T_nosize(C2) | K/ip | 5 | 154.0 -> 28.5 | 15.08 -> 15.08 | 37.31 -> 36.70 | 2 |
| T_nosize(C2) | K/v3b | 3 | 207.7 -> 22.1 | 19.01 -> 19.01 | 42.38 -> 41.88 | 1 |
| T2_nosize(C1) | G/ip | 75 | 168.9 -> 25.2 | 12.17 -> 11.24 | 28.09 -> 16.65 | 4 |
| T2_nosize(C1) | G/v3b | 75 | 156.8 -> 26.9 | 14.10 -> 13.23 | 29.71 -> 18.75 | 6 |
| T2_nosize(C1) | K/ip | 56 | 179.8 -> 22.8 | 17.00 -> 15.76 | 38.12 -> 24.90 | 7 |
| T2_nosize(C1) | K/v3b | 51 | 207.6 -> 12.7 | 21.26 -> 19.31 | 43.05 -> 28.35 | 5 |
| T2_nosize(C2) | G/ip | 75 | 168.4 -> 25.2 | 12.49 -> 11.49 | 27.27 -> 15.78 | 4 |
| T2_nosize(C2) | G/v3b | 75 | 186.7 -> 26.9 | 12.70 -> 12.04 | 29.14 -> 17.46 | 7 |
| T2_nosize(C2) | K/ip | 56 | 174.8 -> 22.8 | 15.08 -> 14.24 | 37.31 -> 24.09 | 7 |
| T2_nosize(C2) | K/v3b | 51 | 216.6 -> 12.7 | 19.01 -> 17.20 | 42.38 -> 27.18 | 5 |
| T_true(C1) | K/ip | 0 | - -> - | 17.00 -> 17.00 | 38.12 -> 38.12 | 0 |
| T_true(C1) | K/v3b | 0 | - -> - | 21.26 -> 21.26 | 43.05 -> 43.05 | 0 |
| T_true(C2) | K/ip | 0 | - -> - | 15.08 -> 15.08 | 37.31 -> 37.31 | 0 |
| T_true(C2) | K/v3b | 0 | - -> - | 19.01 -> 19.01 | 42.38 -> 42.38 | 0 |
| T2_true(C1) | K/ip | 72 | 163.9 -> 24.9 | 17.00 -> 15.39 | 38.12 -> 22.48 | 4 |
| T2_true(C1) | K/v3b | 72 | 160.2 -> 25.9 | 21.26 -> 19.26 | 43.05 -> 26.84 | 5 |
| T2_true(C2) | K/ip | 72 | 165.3 -> 24.9 | 15.08 -> 13.94 | 37.31 -> 21.35 | 4 |
| T2_true(C2) | K/v3b | 72 | 173.6 -> 25.9 | 19.01 -> 16.78 | 42.38 -> 25.30 | 5 |

**Validation plates: affected items per arm and read-out variant**

| arm | G/val | K/val |
|---|---|---|
| T(C1) | 0 | 0 |
| T(C2) | 0 | 0 |
| T2(C1) | 0 | 0 |
| T2(C2) | 0 | 0 |
| T_cap(C1) | 0 | 0 |
| T_cap(C2) | 0 | 0 |
| T_one(C1) | 0 | 0 |
| T_one(C2) | 0 | 0 |
| T_flat(C1) | 0 | 0 |
| T_flat(C2) | 0 | 0 |
| T_any(C1) | 0 | 0 |
| T_any(C2) | 0 | 0 |
| T_nosize(C1) | 0 | 0 |
| T_nosize(C2) | 0 | 0 |
| T2_nosize(C1) | 0 | 0 |
| T2_nosize(C2) | 0 | 0 |
| T_true(C1) | - | 0 |
| T_true(C2) | - | 0 |
| T2_true(C1) | - | 0 |
| T2_true(C2) | - | 0 |
<!-- end: thin_readouts -->

### 3.10 The expectations of `0.8` and A3

Judged mechanically as section `2.6` reads them; the verdicts are those of the decision record.

<!-- block: thin_expectations -->
**(c) G: median APE of the chips under the arm on the base C2, per sensor model (percent)**

| arm | G/ip | G/v3b | range | verdict |
|---|---|---|---|---|
| T(C2) | 168.4 | 186.7 | 10 to 35 | FAILED |
| T2(C2) | 26.4 | 29.0 | 10 to 35 | HELD |

**(d) K: the found true chips and the affected items, per sensor model (for T the first part reads the share of found true chips whose chain name is in S, at least 80 %; for T2 it reads the share that carry the name `tortilla chips`, between 50 and 75 %; the second part reads the share of the affected FIT items that are not chips by truth, at most 15 %)**

| arm family | sensor | found true chips | share named in S (T) or S2 (T2) | share named `tortilla chips` | first part | affected items | share not chips by truth | second part |
|---|---|---|---|---|---|---|---|---|
| T | ip | 74 | 4.1 % | 66.2 % | FAILED | 5 | 40.0 % | FAILED |
| T | v3b | 74 | 2.7 % | 62.2 % | FAILED | 3 | 33.3 % | FAILED |
| T2 | ip | 74 | 70.3 % | 66.2 % | HELD | 52 | 3.8 % | HELD |
| T2 | v3b | 74 | 64.9 % | 62.2 % | HELD | 47 | 2.1 % | HELD |

**(e) both arms of the family hold by `0.6` and the mean and median APE over all FIT items of K fall (base minus arm, points)**

| arm family | base | sensor | the arm holds by `0.6` | fall of the mean | range | fall of the median | range | verdict |
|---|---|---|---|---|---|---|---|---|
| T | C1 | ip | no | +0.59 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C1 | v3b | no | +0.34 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C2 | ip | no | +0.61 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T | C2 | v3b | no | +0.50 | 5.0 to 18.0 | +0.00 | 0.5 to 2.5 | FAILED |
| T2 | C1 | ip | yes | +11.73 | 4.0 to 14.0 | +1.23 | 0.3 to 2.0 | HELD |
| T2 | C1 | v3b | yes | +13.27 | 4.0 to 14.0 | +1.95 | 0.3 to 2.0 | HELD |
| T2 | C2 | ip | yes | +11.74 | 4.0 to 14.0 | +0.84 | 0.3 to 2.0 | HELD |
| T2 | C2 | v3b | yes | +13.77 | 4.0 to 14.0 | +1.81 | 0.3 to 2.0 | HELD |

**(f) validation: affected items (G and K, each base arm)**

| arm family | affected items | limit | verdict |
|---|---|---|---|
| T | C1/G 0, C1/K 0, C2/G 0, C2/K 0 | 3 | HELD |
| T2 | C1/G 0, C1/K 0, C2/G 0, C2/K 0 | 3 | HELD |

**All expectations, as judged from the record**

| arm family | (c) | (d) | (e) | (f) | (g) |
|---|---|---|---|---|---|
| T | FAILED | FAILED | FAILED | HELD | pending: judged at the HOLD step |
| T2 | HELD | HELD | HELD | HELD | pending: judged at the HOLD step |
<!-- end: thin_expectations -->

## 4. The decision record

The decision record `decision4.json` was committed before the HOLD step; the block names the commits and the files it was made from. It holds, for each arm, the verdict of `0.6` with every number, the verdict of stage 2's five conditions, whether the arm may be offered as a primary arm before the HOLD step, and the expectations (c) to (f). The second gate and expectation (g) are not in it. The HOLD stage runs once, through `python3 -m eval.fullplates_thin hold`, which refuses to run unless the files of the record and this document are committed unchanged; its output is added in the sections after this one and the blocks above do not change.

<!-- block: thin_decision -->
**The decision record `decision4.json` (first committed in f725f671bd65; `score4.json` in f725f671bd65; `identity4.json` in 9b8d272d23fd)**

The record was made from the files below (sha256 as recorded) with B = 10000 and the declared seeds (scene clusters 20261205, family units 20261204), on the planner's part of 20547 bytes.

| file of `results/fullplates/thin/` | sha256 |
|---|---|
| score4.json | e62029c07223fce6cb1ca1d0e1863adf2a8d97c3d87f8743a53f8a79e8828dba |
| identity4.json | 7663f7a6bc018947549916285e7d0915fbe9e65a92c994f5621f2a4efc31c3e3 |
| rows_thin.csv.gz | 90755883c513a24e7122fda4c46055cce8642216cac9f40d549c95c2c35bedaa |
| cells4.csv | a4df897040363fb975cbefb752ddb18cdf08edb50e9ae57cba63a6d6c456a504 |
| overall4_G.csv | 4b0d204b9cfd677147f9563870a999659548cbe11fff1baade57ad717e05871e |
| overall4_K.csv | 4eb4b544c64d1f3628e7c47794ca8fb6710837d01350a09bf83f4c42bf68e4a1 |

Code of the scoring stage: git head 9b8d272d23fd, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no. Code of the decision stage: git head 6dba3c09ad9b, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no. Code of the identity gate: git head 44e7c8ed0a13, module sha256 f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd, tests sha256 31a0909b7ebcd75f3969bba93c15b3d79593907f8a2ab14f7a823011d78f71a2, code dirty: no.

- T(C1) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 1); it may not be offered as a primary arm before the HOLD step.
- T(C2) does not hold by `0.6` (conditions that fail: 1, 3); it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.
- T2(C1) holds by `0.6`; it meets stage 2's five conditions; it may be offered as a primary arm before the HOLD step.
- T2(C2) holds by `0.6`; it does not meet stage 2's five conditions (conditions that fail: 3, 5); it may not be offered as a primary arm before the HOLD step.

The HOLD second gate and expectation (g) are not part of this record; they are judged at the HOLD step, once, after this record and this document are committed.
<!-- end: thin_decision -->

## 5. HOLD families

The HOLD stage ran once, through `python3 -m eval.fullplates_thin hold`, after `decision4.json` and this document with its sections 3 and 4 were committed unchanged (the module refuses to run otherwise and refuses to run a second time). Its output, `hold4.json` and the three tables `hold4_cells.csv`, `hold4_affected.csv` and `hold4_plates.csv`, was committed alone, before any word of this section was written; the order of the commits is checked by a test. The rows are the items of the HOLD families, which were not used for the design of the arm; this is the fifth use of these rows and they are labelled so. G: the HOLD items of stage 1's cells A_T2_ip and A_T2_v3b with their true names. K: the HOLD items of the roots `main` and `v3b_nom` with the chain's names (section `2.7`). Every number of this section is in a generated block of the kind used above, and the blocks above did not change.

### 5.1 The second gate, expectation (g) and the final offer

The second gate compares, under each sensor model, the mean APE over all HOLD items of K, found and missed, of an arm with that of its base arm. Expectation (g) looks at the share of the HOLD items that an arm affects. An arm is finally offered as a primary arm only if it holds by `0.6`, meets stage 2's five conditions and does not trigger the second gate.

<!-- block: thin_hold_outcome -->
**HOLD, once (families not used for the design; fifth use of these rows; code git head aea35d49c312; B = 10000). The second gate and expectation (g) for the four arms**

| arm | holds by 0.6 | meets stage 2's five conditions | K/ip: mean APE of all HOLD items, base -> arm | K/v3b: mean APE, base -> arm | second gate triggered | share of the HOLD items affected, K/ip / K/v3b | (g) | offered as a primary arm: final |
|---|---|---|---|---|---|---|---|---|
| T(C1) | no | no | 28.67 -> 28.36 | 30.01 -> 29.75 | no | 0.4 % / 0.4 % | HELD | no |
| T(C2) | no | no | 28.43 -> 28.13 | 29.51 -> 29.24 | no | 0.4 % / 0.4 % | HELD | no |
| T2(C1) | yes | yes | 28.67 -> 28.36 | 30.01 -> 29.75 | no | 0.4 % / 0.4 % | HELD | yes |
| T2(C2) | yes | no | 28.43 -> 28.13 | 29.51 -> 29.24 | no | 0.4 % / 0.4 % | HELD | no |

- T(C1): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).
- T(C2): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).
- T2(C1): the second gate is not triggered; expectation (g) HELD; the arm may be offered as a primary arm (final).
- T2(C2): the second gate is not triggered; expectation (g) HELD; the arm may not be offered as a primary arm (final).

**Every expectation of `0.8` and A3, from the decision record and the HOLD record ((g) per arm)**

- T: (c) FAILED, (d) FAILED, (e) FAILED, (f) HELD, (g) T(C1) HELD, T(C2) HELD.
- T2: (c) HELD, (d) HELD, (e) HELD, (f) HELD, (g) T2(C1) HELD, T2(C2) HELD.
- (a) and (b) are judged from the table alone (docs/FULL_PLATES_THIN.md section 1.7): (a) FAILED, (b) HELD.

The second gate is triggered when, under either sensor model, the mean APE over all HOLD items of K (found and missed) of the arm is larger than that of its base by more than 1e-9; expectation (g) is held when under both sensor models the share of affected HOLD items is below 5 % and the second gate is not triggered.

Limit of every report of T and T2: the benefit rests on one food family of one simulator (the chips of a few scanned meshes); the thickness is the general knowledge of two language models, not a measurement; no real scan of a thin food exists in the project; the second sealed set shares its meshes and families with the first (declaration, `0.9`).
<!-- end: thin_hold_outcome -->

### 5.2 The HOLD items per cell

For each of the four arms and each of the four cells: how many HOLD items there are, how many an arm affects, how many of the affected items are worse by more than ten points, and the medians and means before and after, over all items and over the affected ones. The read-out variants are counted below them.

<!-- block: thin_hold_cells -->
**HOLD items per cell (families not used for the design; fifth use of these rows)**

| cell | HOLD items | found | plates | family units |
|---|---|---|---|---|
| G/ip | 513 | 513 | 243 | 11 |
| G/v3b | 512 | 512 | 243 | 11 |
| K/ip | 514 | 513 | 243 | 11 |
| K/v3b | 514 | 512 | 243 | 11 |

**The four arms on the HOLD items: affected items, items worse by more than 10 points, medians and means before and after (APE in percent, x -> t; x = the base arm of the arm; the all-items columns include the missed items)**

| arm | cell | items | found | affected | share of the items | affected and worse by more than 10 points | share of the affected | median APE, all items x -> t | mean APE, all items x -> t | median APE, affected x -> t | mean APE, affected x -> t |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T(C1) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.86 -> 13.86 | 29.04 -> 29.04 | - -> - | - -> - |
| T(C1) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.74 -> 13.74 | 28.56 -> 28.56 | - -> - | - -> - |
| T(C1) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 13.87 -> 13.87 | 28.67 -> 28.36 | 149.1 -> 68.4 | 149.1 -> 68.4 |
| T(C1) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 15.29 -> 15.29 | 30.01 -> 29.75 | 135.3 -> 69.9 | 135.3 -> 69.9 |
| T(C2) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.69 -> 13.69 | 28.55 -> 28.55 | - -> - | - -> - |
| T(C2) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.13 -> 13.13 | 28.33 -> 28.33 | - -> - | - -> - |
| T(C2) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 14.08 -> 14.08 | 28.43 -> 28.13 | 145.5 -> 68.4 | 145.5 -> 68.4 |
| T(C2) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 14.82 -> 14.82 | 29.51 -> 29.24 | 138.5 -> 69.9 | 138.5 -> 69.9 |
| T2(C1) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.86 -> 13.86 | 29.04 -> 29.04 | - -> - | - -> - |
| T2(C1) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.74 -> 13.74 | 28.56 -> 28.56 | - -> - | - -> - |
| T2(C1) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 13.87 -> 13.87 | 28.67 -> 28.36 | 149.1 -> 68.4 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 15.29 -> 15.29 | 30.01 -> 29.75 | 135.3 -> 69.9 | 135.3 -> 69.9 |
| T2(C2) | G/ip | 513 | 513 | 0 | 0.0 % | 0 | - | 13.69 -> 13.69 | 28.55 -> 28.55 | - -> - | - -> - |
| T2(C2) | G/v3b | 512 | 512 | 0 | 0.0 % | 0 | - | 13.13 -> 13.13 | 28.33 -> 28.33 | - -> - | - -> - |
| T2(C2) | K/ip | 514 | 513 | 2 | 0.4 % | 0 | 0.0 % | 14.08 -> 14.08 | 28.43 -> 28.13 | 145.5 -> 68.4 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | 514 | 512 | 2 | 0.4 % | 0 | 0.0 % | 14.82 -> 14.82 | 29.51 -> 29.24 | 138.5 -> 69.9 | 138.5 -> 69.9 |

**Read-out variants on the HOLD items: affected items (share of the items)**

| arm | G/ip | G/v3b | K/ip | K/v3b |
|---|---|---|---|---|
| T_cap(C1) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_cap(C2) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_one(C1) | 0 (0.0 %) | 0 (0.0 %) | 5 (1.0 %) | 4 (0.8 %) |
| T_one(C2) | 0 (0.0 %) | 0 (0.0 %) | 5 (1.0 %) | 4 (0.8 %) |
| T_flat(C1) | 0 (0.0 %) | 0 (0.0 %) | 15 (2.9 %) | 16 (3.1 %) |
| T_flat(C2) | 0 (0.0 %) | 0 (0.0 %) | 15 (2.9 %) | 16 (3.1 %) |
| T_any(C1) | 0 (0.0 %) | 0 (0.0 %) | 4 (0.8 %) | 3 (0.6 %) |
| T_any(C2) | 0 (0.0 %) | 0 (0.0 %) | 4 (0.8 %) | 3 (0.6 %) |
| T_nosize(C1) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T_nosize(C2) | 0 (0.0 %) | 0 (0.0 %) | 2 (0.4 %) | 2 (0.4 %) |
| T2_nosize(C1) | 0 (0.0 %) | 0 (0.0 %) | 3 (0.6 %) | 3 (0.6 %) |
| T2_nosize(C2) | 0 (0.0 %) | 0 (0.0 %) | 3 (0.6 %) | 3 (0.6 %) |
| T_true(C1) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T_true(C2) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T2_true(C1) | - | - | 0 (0.0 %) | 0 (0.0 %) |
| T2_true(C2) | - | - | 0 (0.0 %) | 0 (0.0 %) |
<!-- end: thin_hold_cells -->

### 5.3 The affected HOLD items by family unit and by name

With the true names no HOLD item should be affected unless the name of a HOLD family is in the class, and with the chain's names every affected HOLD item is a naming false positive or a HOLD food that is a thin sheet (declaration, `0.6`). The tables list the affected items; they do not say which of the two a given item is.

<!-- block: thin_hold_affected -->
**Affected HOLD items by true family unit (APE in percent, x -> t, median of the affected items)**

| arm | cell | family unit | affected items | median APE x -> t |
|---|---|---|---|---|
| T(C1) | K/ip | French_Fry | 2 | 149.1 -> 68.4 |
| T(C1) | K/v3b | French_Fry | 2 | 135.3 -> 69.9 |
| T(C2) | K/ip | French_Fry | 2 | 145.5 -> 68.4 |
| T(C2) | K/v3b | French_Fry | 2 | 138.5 -> 69.9 |
| T2(C1) | K/ip | French_Fry | 2 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | French_Fry | 2 | 135.3 -> 69.9 |
| T2(C2) | K/ip | French_Fry | 2 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | French_Fry | 2 | 138.5 -> 69.9 |

**Affected HOLD items of K by the chain's name and the matched item's true name**

| arm | cell | chain's name | true name | affected items | median APE x -> t |
|---|---|---|---|---|---|
| T(C1) | K/ip | potato chips | french fry | 2 | 149.1 -> 68.4 |
| T(C1) | K/v3b | potato chips | french fry | 2 | 135.3 -> 69.9 |
| T(C2) | K/ip | potato chips | french fry | 2 | 145.5 -> 68.4 |
| T(C2) | K/v3b | potato chips | french fry | 2 | 138.5 -> 69.9 |
| T2(C1) | K/ip | potato chips | french fry | 2 | 149.1 -> 68.4 |
| T2(C1) | K/v3b | potato chips | french fry | 2 | 135.3 -> 69.9 |
| T2(C2) | K/ip | potato chips | french fry | 2 | 145.5 -> 68.4 |
| T2(C2) | K/v3b | potato chips | french fry | 2 | 138.5 -> 69.9 |
<!-- end: thin_hold_affected -->

### 5.4 Per-plate totals of the first sealed set

The per-plate totals over all items of a plate of the first sealed set, the HOLD items included (section `2.4`): for G the scored items of the plate with their true names, for K every kept chain item, an extra capped by its own name. They are a read-out and enter no verdict.

<!-- block: thin_hold_plates -->
**Per-plate totals of the first sealed set over ALL items of a plate (the HOLD items enter; APE in percent; K: every kept chain item, an extra capped by its own name; the table of every plate is `hold4_plates.csv`)**

| cell | arm | plates | median per-plate total APE | mean | signed median | plates with an affected item | median APE of those plates x -> t | extras | missed items |
|---|---|---|---|---|---|---|---|---|---|
| G/ip | R0 | 285 | 15.12 | 19.19 | +14.28 | - | - -> - | - | - |
| G/ip | C2 | 285 | 8.81 | 12.97 | +4.70 | - | - -> - | - | - |
| G/ip | C1 | 285 | 9.35 | 14.45 | +7.94 | - | - -> - | - | - |
| G/ip | T(C1) | 285 | 9.35 | 14.45 | +7.94 | 0 | - -> - | - | - |
| G/ip | T(C2) | 285 | 8.81 | 12.97 | +4.70 | 0 | - -> - | - | - |
| G/ip | T2(C1) | 285 | 8.57 | 12.67 | +6.60 | 62 | 17.6 -> 9.7 | - | - |
| G/ip | T2(C2) | 285 | 7.62 | 11.39 | +3.20 | 62 | 14.7 -> 8.5 | - | - |
| G/v3b | R0 | 285 | 14.27 | 19.45 | +11.21 | - | - -> - | - | - |
| G/v3b | C2 | 285 | 10.36 | 15.35 | +8.15 | - | - -> - | - | - |
| G/v3b | C1 | 285 | 11.16 | 16.79 | +8.70 | - | - -> - | - | - |
| G/v3b | T(C1) | 285 | 11.16 | 16.79 | +8.70 | 0 | - -> - | - | - |
| G/v3b | T(C2) | 285 | 10.36 | 15.35 | +8.15 | 0 | - -> - | - | - |
| G/v3b | T2(C1) | 285 | 10.11 | 15.05 | +7.27 | 62 | 26.1 -> 17.1 | - | - |
| G/v3b | T2(C2) | 285 | 8.85 | 13.53 | +6.82 | 62 | 22.4 -> 12.4 | - | - |
| K/ip | R0 | 285 | 14.07 | 17.69 | +12.49 | - | - -> - | 113 | 2 |
| K/ip | C2 | 285 | 8.97 | 12.74 | +3.25 | - | - -> - | 113 | 2 |
| K/ip | C1 | 285 | 9.10 | 13.70 | +6.85 | - | - -> - | 113 | 2 |
| K/ip | T(C1) | 285 | 9.01 | 13.39 | +6.42 | 7 | 29.7 -> 13.0 | 113 | 2 |
| K/ip | T(C2) | 285 | 9.02 | 12.50 | +2.63 | 7 | 25.7 -> 13.7 | 113 | 2 |
| K/ip | T2(C1) | 285 | 8.24 | 12.47 | +5.08 | 47 | 12.0 -> 8.2 | 113 | 2 |
| K/ip | T2(C2) | 285 | 8.09 | 11.66 | +1.57 | 47 | 11.9 -> 7.3 | 113 | 2 |
| K/v3b | R0 | 285 | 14.82 | 20.35 | +11.88 | - | - -> - | 106 | 6 |
| K/v3b | C2 | 285 | 11.34 | 16.38 | +8.69 | - | - -> - | 106 | 6 |
| K/v3b | C1 | 285 | 11.91 | 18.04 | +9.64 | - | - -> - | 106 | 6 |
| K/v3b | T(C1) | 285 | 11.42 | 17.83 | +9.53 | 5 | 34.1 -> 9.4 | 106 | 6 |
| K/v3b | T(C2) | 285 | 10.94 | 16.19 | +8.44 | 5 | 32.7 -> 10.2 | 106 | 6 |
| K/v3b | T2(C1) | 285 | 10.67 | 16.46 | +9.26 | 44 | 27.6 -> 17.4 | 106 | 6 |
| K/v3b | T2(C2) | 285 | 10.02 | 14.74 | +6.86 | 43 | 24.9 -> 13.4 | 106 | 6 |
<!-- end: thin_hold_plates -->

## 6. Reproduce (stage 4B)

Every command is run from the root of the worktree with `PYTHONPATH=pipeline:.`; no cluster, no language model and no web page is used in this stage, and nothing of the second sealed plate set and no held-out single-food TEST file is opened.

* `python3 -m eval.fullplates_thin identity`, then `score`, then `decide`: the identity gate, the scoring stage and the decision record; each refuses to run unless the planner's part of this document and the code are committed.
* `python3 -m eval.fullplates_thin hold`: the HOLD stage; it runs once, and refuses unless the files of the decision record and this document are committed unchanged.
* `python3 -m tools.thin_arm_doc tables`, then `doc`, then `check`: the generated blocks, their pasting into this document, and the check of the document. `python3 -m tools.thinprior_doc --check` checks section `1`.
* `python3 -m pytest pipeline/tests/test_fullplates_thin.py pipeline/tests/test_thin_arm_doc.py pipeline/tests/test_fullplates_thin_data.py`: the unit tests of the module, the tests of the document tool, and the data tests (an independent recomputation with plain pandas and numpy of the headline numbers of the committed files).
* `python3 -m tools.fullplates_thin_mutants` and `python3 -m tools.thin_arm_doc_mutants`: the mutation records of the module and of the document tool.

<!-- block: thin_records -->
**Mutation records (one-line deliberate defects of a module; a mutant is caught when a test fails)**

| module against its tests | mutants | caught | missed | undecided | module sha256 at the run |
|---|---|---|---|---|---|
| `pipeline/eval/fullplates_thin.py` against `pipeline/tests/test_fullplates_thin.py` | 83 | 83 | none | none | f6d0406b62cb9e55606ffff5b2e1321839d67ae96cb6382e9dbd75aaf4a4d4dd |
| `pipeline/tools/thin_arm_doc.py` against `pipeline/tests/test_thin_arm_doc.py` | 71 | 71 | none | none | c1e6e184802d286744a0fe1f6ae85644a35380c4345592b4823a826a4715ab6e |

Run times: scoring stage 123.1 s, HOLD stage 15.3 s.
<!-- end: thin_records -->

## 7. Not verified and limits

The limits known before the run are those of the declaration (`0.9`); nothing found in this stage removes one of them.

**What was not checked**

* The effect rests on one food family of one simulator, the chips of a few scanned meshes; no other thin food occurs on these plates, and the arm was not run on a real scan.
* The thickness is what two language models answered for a food name, not a measurement; the thickness of the simulator's meshes was not measured here.
* The read-out of the first condition of stage 2 at other seeds that stage 2 made for C1 and C2 was not made for T2(C1), whose margin on that condition is given in section `3.1`; how that margin moves with the seed was not measured.
* The added read-out of amendment A2 with the names of a naming arm of `docs/NAMER2.md` was not made; this stage did not read the outcome of the naming study.
* The independent recomputation (the data test file) re-derives the numbers of the FIT and validation cells and the decision of the rule, and checks the HOLD aggregates for consistency with each other and with the decision record; by the standing rule it does not recompute any number from the rows of a HOLD family.
* The mutation records show that the tests catch the defects listed in them; they do not show that no other defect exists.
* The identity gate compares the base arms with formulas written by the same worker and with the committed numbers of stages 1 and 2; no second person wrote the formulas.

**Readings of section 2 that could be disputed** (the planner can veto any of them; each is stated in section `2` and implemented by the code)

* The cluster draws are made once per set over the clusters of all the FIT rows of the set, and a cell takes the indices of its own rows; replicates without an affected item are left out of the percentiles.
* An item is affected when the arm's volume differs from its base arm's volume; a cap that is not below the volume changes nothing, and a missed item is never affected.
* The read-out variants T_one (either model alone, the geometric means when both qualify) and T_flat (the air rule of S2 without the confidence condition) are read as section `2.1` says.
* Expectation (d) for T2 is read literally, as the share of found true chips that carry the name `tortilla chips`; the share named in S2 is shown next to it.
* The per-plate totals of K exist for the validation plates before the HOLD step and for the first sealed set after it.
* "Numbers reported once" are those of the worse sensor model.
* With no affected item the third condition passes vacuously and the first fails.
* Stage 2's five conditions are computed by calling stage 2's own functions through wrappers that add the arms; the wrappers are restored after the call and an identity test covers them.
* The validation part of the second condition is four numbers: the item median and the per-plate median, in G and in K.
