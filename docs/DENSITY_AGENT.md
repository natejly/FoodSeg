# Density agent: pre-registration (written before any agent run)

Status: **pre-registered, nothing has been run.** No LLM agent and no paid API call was made to build this harness. The coordinator runs the agents afterwards. Any change to this file after the first agent run on TUNE is an amendment and must be dated and appended at the bottom, not edited in place.

## Question

Nate's thesis claim: an LLM agent "armed with reference tables" can estimate a food item's bulk density and per-100 g nutrition better than the standard path, where a VLM names the food and a table lookup supplies the numbers.

## What is different from the earlier GPT study (`results/agentic_food/RESULTS.md`)

That study gave a GPT model top-3 FNDDS and top-3 density candidates per name. Result on TEST: better names (76.2 % vs 66.2 %) and kcal/100 g (median APE 5.1 vs 10.5) but no end-to-end gain (mass 21.7 vs 19.6, kcal 31.7 vs 27.1, overrides ignored); its 37 density adjustments were 17 closer / 19 further (`RESULTS.md`, "Calibration of the adjustments"). A perfect-name leave-one-out category density predictor has about 9.8 % median density APE (`results/error_budget/MASS_BUDGET.md` s.2a). This experiment differs in four stated ways:

1. The agent has **search tools over the full tables** (`pipeline/tools/food_ref.py`), not three pre-retrieved candidates.
2. **All density sources side by side with provenance**: hand table 175 rows, 15 curated FAO rows, FNDDS cup-portion densities 4,133 foods, AUSNUT 3,609, FAO/INFOODS v2.0 534 (`density-stats` gives min / median / max across sources), so it can triangulate.
3. It sees **images and measured geometry** (volume, envelope volume, footprint, height, fill ratio, envelope/measured ratio) and must reason per instance about packing, porosity and preparation state.
4. It returns a **calibrated estimate with a low / high range** and may say "use the table row unchanged" (`table_row_unchanged`).

## Hypotheses

- **H1 (primary).** A1 (agent, tools, images, geometry) has lower median kcal APE at ground-truth volume than A0 (VLM name -> L1b lookup), paired on the same TEST items.
- **H2.** A1 has lower median density APE than A0 (density is the part the earlier study did not improve).
- **H3.** The gain, if any, comes from reasoning over tools, not from vision: A1 vs A2 (no images) and A1 vs A3 (no tools).
- **H4.** The 80 % range is calibrated: coverage of the true density within [low, high] in 70-90 %, and coverage is higher for wider ranges.
- **Null expectation, stated honestly.** The within-category density spread alone puts a floor of about 10 % on density APE even with a perfect name (MASS_BUDGET s.2a), and the earlier adjuster was at coin-flip level. The prior is that H1/H2 are small or null; the experiment is built to detect a gain of roughly 5+ points in median kcal APE, and a null result is a valid, reportable outcome.

## Arms

| arm | name source | tools | images | geometry | comment |
|---|---|---|---|---|---|
| A0 | stored Qwen3-VL-8B crop-vote name | none (pipeline lookup, matching level L1b, kind rules) | (the VLM saw crops) | pipeline volume | the standard path, computed offline by the scorer, no agent |
| A1 | the agent | `food_ref.py` CLI | 5 crops | yes | the experimental arm |
| A2 | stored VLM top-1 name is told to the agent ("a small vision model said X, wrong about one time in three") | `food_ref.py` | none | yes | separates vision from reasoning/tools; vision is delegated to the VLM name |
| A3 | the agent | none (no shell; model knowledge only) | 5 crops | yes | plain model knowledge |

Every agent arm is run in **both volume conditions**: `geometry.json` (pipeline estimated volume = what the pipeline has) and `geometry_gtvol.json` (sheet / mesh volume plus bounding extent). The primary metric uses the GT-volume condition because it isolates the density and nutrition decision from the volume stage; the pipeline-volume condition is the secondary, end-to-end metric. Reference comparators computed by the scorer on the same items: oracle name -> L1b lookup; the stored GPT v2 terra answers (`results/agentic_food/runs/`, pick policy = kind overrides ignored, priced with `agentic_food.price` at each volume); the per-category density floor (mean of w/V of the other objects of the category, true FNDDS kcal/100 g).

## Data, splits, and what is given to the agent

- Items: the MF3D single-item objects of `results/food_matching/{tune,test}_keys.txt`: **TUNE 139, TEST 151**. **TEST has already been scored by earlier studies** (E1, E1b, naming, matching, semantic, agentic_food, hybrid): it is a reused held-out, not a clean one. TUNE is the prompt-development split; TEST is run **once**.
- Images: **5 crops per item** from the stored simulated-scan RGB frames (`cluster data/metafood3d/e2e_scans/orbit/<key>/rgb/*.jpg`, 960x720, rendered from the MF3D mesh texture on a neutral table), cropped to the GT-mask bounding box + 15 % margin (same rule as `foodscan.gpt_assist.item_crops`), longest side 640 px, no EXIF. Frames: the largest-mask frame in each quarter of the 24 orbit frames plus the larger of the 2 overhead frames. The crop directory used by the stored GPT runs no longer exists anywhere I could find (`results/agentic_food` stores no images), so these are regenerated with the same rule, not the identical files. They are renders, not photographs.
- Geometry (`geometry.json`): only name-independent quantities of the stored pipeline run (`results/error_budget/mass/items_F.json`, cfg F = oracle name + **GT masks**, so the volume stage is the carved volume from GT masks, not from SAM masks): measured volume (carved), envelope volume, footprint, height, footprint-equivalent diameter, fill ratio, envelope/measured. Withheld because they depend on the oracle name via the kind rules: `volume_solid_est_ml`, `mass_volume_ml`, kind, name, mass, density. No hull-feature file exists locally, so "how hollow / irregular" is given as fill ratio and envelope/measured ratio only; bounding extent (mesh bounding box) is given only in the GT-volume file.
- `geometry_gtvol.json`: same, with `measured_volume_ml` = sheet volume (the exact mesh volume for the 125 watertight objects, the sheet value otherwise), fill ratio and envelope ratio recomputed from it, plus `bounding_extent_cm`.
- Item ids are opaque (`it_` + 10 hex of sha256 with a random salt kept in `/tmp/densagent_private/truth/.id_salt`). Packet paths, file names, JSON and task.md contain no category or object name (audit run on all 290 packets; `task.md` is byte-identical across items). Ground truth (weight, sheet volume, FNDDS code, category, kcal, stored VLM name) lives only in `/tmp/densagent_private/truth/<split>.json`.
- Reference tables the agent searches are a sanitized copy in `/tmp/densagent_run/data` (FNDDS, nutrition_local, the density CSVs; `sources.md` is withheld because it names MF3D and its dev categories). It does **not** contain the MF3D sheet (`data/metafood3d/complete_dataset_nutrition_v2.xlsx`, which has weights, volumes and kcal).

## Answer format and the quantities scored

Schema in `task.md` (`pipeline/eval/densagent_packets.py`, `ANSWER_SCHEMA`): name, fndds_code, kind, bulk_density_g_ml {estimate, low, high}, table_row_unchanged, kcal / protein / carb / fat per 100 g, mass_g, kcal, sources_used, reasoning, confidence. Bulk density is defined against the measured volume shown. The scorer derives mass = estimate x volume and kcal = mass x kcal_per_100g / 100 (the agent's own mass_g / kcal are checked for arithmetic consistency and reported, not scored). Unusable answers fall back to the A0 value for that item and are counted.

## Metrics (fixed now)

- **Primary:** median kcal APE at ground-truth volume, A1 minus A0, paired on the same TEST items, category-cluster bootstrap 95 % CI (2000 resamples, as `eval.food_matching.boot_diff`). Success = upper CI bound below 0. Truth kcal = sheet kcal; GT-volume metrics drop the items whose sheet w/V is outside 0.2-1.6 (MASS_BUDGET noise filter).
- **Secondary:** median density APE (vs w/V), kcal/100 g APE (vs the FNDDS entry of the dataset's own code), mass APE at GT and at pipeline volume, kcal APE at pipeline volume (unfiltered, the published convention), name accuracy (`e1.name_ok`), FNDDS-code accuracy (exact code); paired deltas vs A0, the oracle-name lookup, the stored GPT answers and the density floor; A1 vs A2 and A1 vs A3 paired; mean and p90 are reported in the raw per-item output but are not decision metrics. Calibration: coverage of w/V in [low, high], relative width, coverage by width tercile, fraction of "table row unchanged". Also reported: how often the agent departs from the pipeline's own table row and whether those departures are closer (the 17 vs 19 test).
- No multiple-testing correction beyond the single registered primary; secondary CIs are descriptive.

## Stopping rule and splits

Prompt and tool-instruction development happens on **TUNE only**, any number of iterations, each logged (prompt hash, date, TUNE primary metric). Freeze the prompt, the model id, the effort and the temperature in a dated amendment. Then run TEST **once** per arm and volume condition; no second TEST run, no prompt edits afterwards. Model and effort are chosen on TUNE only. Also fixed: one answer per item per arm (no best-of-n, no retries except a re-ask for an unparseable file).

## Leakage and contamination notes

- **Tables shaped on MF3D.** The hand table's rows and synonyms, and the L1/L1b matcher, were partly chosen on MF3D dev categories (`data/density/sources.md` "density_v2 edits"; `results/food_matching/alias_shaped_categories.txt` lists 38 alias-shaped TEST categories). A0 and the agent both benefit; the scorer does not correct for it.
- **MF3D kcal truth shares the FNDDS table.** kcal truth is the dataset's FNDDS code applied to the weight, and `data/fndds/sources.md` shows the sheet reproduces FNDDS 2019-2020. So kcal/100 g accuracy measures retrieval of the dataset's own code, not measured calories, and an agent that guesses the code does well mechanically.
- **The model may know MF3D** (public dataset, category names, FNDDS codes); the crops are MF3D renders. Not controlled. Name accuracy is the metric most exposed.
- **Filesystem access.** Agents with a shell could read truth files. Mitigation: truth only under `/tmp/densagent_private/truth/`, outside the packet tree and never referenced; the data dir the agent is pointed to excludes the MF3D sheet; the run harness should deny reads outside the item dir, `/tmp/densagent_run/data` and `food_ref.py`. **Tool use is audited**: save every transcript / command log, then grep for any path containing `truth`, `metafood3d`, `results/`, `gt.json`, `naming_v2`, `scans`, or any other item's directory; an item whose log touches such a path is excluded from the primary analysis and reported as contaminated (count reported). Prefer running agents in a container or a user with no read access to `/tmp/densagent_private` and `/home/nate/Thesis`.
- **Residual channels found in the audit.** (a) (now closed by the two-root layout below) `/tmp/densagent_private/{scans,naming_v2,frames.json,rgb_list.txt,keys_all.txt,mask_dirs.txt}` hold object keys (category names) and the stored VLM names, and `truth/.id_salt` maps ids to keys: an agent that can read `/tmp/densagent_private` could learn each item's category (not its density or kcal). Closed: agents run in `bwrap` with only their item dir, `food_ref.py` and `data/`. (b) The hand table has rows and synonyms added for categories found by inspecting MF3D objects (values are from USDA / AUSNUT / FAO, none is an MF3D measurement; `data/density/sources.md`), so a row can exist because an MF3D category needed it: a legitimate table row, but it favours MF3D over general foods. (c) No table value is derived from an individual evaluation object.
- **Geometry from oracle masks.** The pipeline volume comes from GT masks with the oracle name's run (cfg F), so it is the pipeline's volume stage with perfect segmentation (carved volume median APE about 4 %, MASS_BUDGET s.2). The end-to-end claim is therefore about the density/nutrition stage.
- **Reused TEST.** Earlier studies selected hypotheses with TEST in view; this study's arms were designed after seeing those TEST numbers. A positive result needs a fresh split before adoption.
- **Packet geometry hints.** `fill_ratio` and `envelope_over_measured` partly reflect shape category (hollow, piled), which is the intended packing cue but is also a weak category cue.
- **A2 name** comes from the stored VLM and is wrong about one third of the time (`results/food_matching/ADOPTED_L1B.md` 29.9 % FNDDS top-1; name accuracy 66.2 % in `agentic_food/RESULTS.md`).

## Isolation: two roots and a sandbox

- `/tmp/densagent_run/` is the only tree an agent needs: `food_ref.py`, the sanitized `data/`, and `runs/<arm>_<vol>/<split>/<item_id>/` (task.md, geometry file, views). Nothing in it references another path.
- `/tmp/densagent_private/` holds truth, the id salt, GT-mask and rgb scans, stored VLM names, key lists, master packets, the pilot list. No file in the run tree refers to it.
- `scripts/densagent_sandbox.sh ARM SPLIT ITEM [cmd...]` runs a shell with `bwrap` (bubblewrap 0.6.1 present on this machine; tested): only `/usr` (system python3 runtime), `food_ref.py` and `data/` read-only, the item's run dir writable (cwd and `HOME`), no network, no `/home`, no repo, no `results`, no `/tmp/densagent_private`, fresh `/tmp`. Verified from inside: private paths, `/home` and the network are all unreachable, `food_ref.py` runs, `answer.json` can be written. Example: `scripts/densagent_sandbox.sh A1_gt tune it_06eaada436 bash`. If the agent process itself runs inside, add `--share-net` and a read-only bind of its binaries. A3 (no tools) needs no shell: send task.md and the views through the API and save the reply as `answer.json`.
- `kinds` output and the staged tables contain no dataset-derived number (checked by `tests/test_densagent_food_ref.py::test_kinds_text_has_no_dataset_derived_numbers`; the pipeline's MF3D-fitted solid down-scale factor and the MF3D-measured packing example densities are not shown).

## Scorer validation (done; see below) and exact commands

Environment: `/tmp/foodseg-venv/bin/python`, from `pipeline/`, `PYTHONPATH=.`. Data not in git: `/home/nate/Thesis/{data,results}` (gitignored parts), stored VLM names rsynced to `/tmp/densagent_private/naming_v2/names` (cluster `results/metafood3d/e2e/runs/naming_v2/exp/q8/crop_vote/names/`).

```
# 1. frames and packets (cluster read-only; needs an authenticated ssh session)
python -m eval.densagent_packets frames          # writes /tmp/densagent_private/{frames.json,rgb_list.txt}; prints the fetch command (read-only ssh tar into /tmp/densagent_private/scans)
python -m eval.densagent_packets stage-data      # /tmp/densagent_run/data + /tmp/densagent_run/food_ref.py
python -m eval.densagent_packets build           # packets/<split>/<item_id>/ + truth/<split>.json  (add --no-images to build geometry-only packets)
python -m eval.densagent_packets materialize --arm A1 --volume gt --split tune     # runs/<arm>_<vol>/<split>/<item_id>/ (A1|A2|A3, gt|pipeline, tune|test|all)
# 2. validate the scorer against the published comparators
python -m eval.densagent_score --validate
# 3. run agents (coordinator): one run dir per item as cwd, answer.json written there; then score
python -m eval.densagent_score --split tune --answers /tmp/densagent_run/runs/A1_gt/tune --volume gt --label A1 --out /tmp/densagent_private/score_A1_gt_tune.md
python -m eval.densagent_score --split test --answers /tmp/densagent_run/runs/A1_gt/test --volume gt --label A1 --out /tmp/densagent_private/score_A1_gt_test.md
# tests
python -m pytest -q tests/test_densagent_food_ref.py tests/test_densagent_score.py
```

Tool examples shown to the agent: `python3 /tmp/densagent_run/food_ref.py --data /tmp/densagent_run/data search-density "<query>"`, `density-stats`, `search-nutrition`, `nutrition <code>`, `kinds`.

## Status of the harness at registration

- Reproduction of published comparators: reproduced by `--validate` (10 of 11 quantities match to 0.1; the density-floor quantity does not: 10.0 median / 24.0 mean here vs 9.8 / 27.3 in MASS_BUDGET s.2a, cause not identified; the floor is used only as a comparator and its exact definition is the one in `densagent_score.floor_rows`).
- **Images are not yet fetched**: the cluster rejected non-interactive ssh (`Permission denied (keyboard-interactive)`) when the 1450 rgb frames were requested. Packets currently exist for all 290 items with geometry, geometry_gtvol and task.md but **no view_*.jpg**, so only A2 (no images) can be run until `frames` / fetch / `build` are completed. A1 and A3 need the fetch.
