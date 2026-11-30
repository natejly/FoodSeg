# User-provided side information: design of a simulated-hint experiment

Status: DESIGN ONLY (2026-11-30, branch `nov-checkpoint`). Nothing was run, built or committed. v5 is spent and v6 is sealed; neither is used.
Question: how much do typed or spoken hints (items, counts, ingredients, portions, a voice note) improve per-item and per-dish mass and kcal over the current main path (`python -m foodscan.main`)? Hints are simulated from ground truth (GT).

## 0. Why this could matter, and a prediction made before running

| Fact (source) | Consequence for the design |
|---|---|
| VLM top-item name matches GT 57-69 % on MF3D (`results/metafood3d/e2e/runs/naming_v2/naming_table.md`: 63.4 % all, 57.3 % held-out, orbit, q8/vote) | The naming gap is real and is the thing hints fix |
| MF3D mass, n=290, pipeline V + predicted name 21.1 / 34.3 / 70 (median / mean / p90 APE); with oracle name 20.8 / 31.8 / 64; oracle volume + oracle name 15.9 / 26.2 / 55 (`results/error_budget/MASS_BUDGET.md` s.2) | **Names alone move median mass APE by ~0.3 pt** (2.6 pt at oracle volume). Mass is mostly the density-table floor (~16 %), not naming. Expect H1 to help the tail (mean, p90) far more than the median |
| MF3D kcal: predicted name 34.6 median vs oracle name 29.6 (`results/metafood3d/e2e/README.md`, B orbit; kcal/g differs more across wrong foods than density does) | **kcal is where H1 should show**: primary endpoint = kcal, not mass |
| Volume stage is 4 % median APE and 4-8 % of mass-error variance; table 55-57 %, name 39-48 % | A human portion guess (+-30-50 %) is WORSE than pipeline volume x density (~21 %). H4 should be null or harmful unless used only to disambiguate density |
| N5k, true ingredient names, mask-area only: mass MAE 36.7 -> 27.2 %, kcal 27.7 % (`results/n5k/README.md`; per-ingredient specific volume, `eval/density.py`) | Existing evidence that H3 ingredient hints help when density is the bottleneck; here it is an oracle-hint measurement with a different pipeline |
| Plated: SAM merges multi-food masks; same-name items are merged by `merge="name"`; own-item rate is the segmentation KPI (`results/seg_upgrade/DEV.md`) | Counts (H2) are the only hint that can act on segmentation |

Pre-registered expectation (to be written into a PREREG before the run): H1 gives a small median mass gain (<= 2 pt) and a larger kcal and tail gain (3-6 pt kcal median, p90 mass down 5+); H2 adds something only on plated scenes with same-name or merged items; H3 helps composite dishes only; H4 not better than H0 at the 40 % noise level; H5 lands between H0 and H1. If the data contradict this, report that.

## 1. What each dataset's GT actually contains (checked in repo files; cluster-only items marked)

| Dataset | Item names | Count | Ingredients | Mass | kcal and macros | Volume | Where |
|---|---|---|---|---|---|---|---|
| Synthetic plated (dev, v5, v6) `gt.json` items (`pipeline/synth/finalize.py:201-246`) | `name`, `category`, `asset_id`, `source` | items per scene (K); NOT pieces inside a pile | none | `mass_g` (real weight for scanned MF3D assets; procedural = volume x `synth/density.py` table, `mass_source`) | `kcal, carb, fat, protein` only for assets whose `assets.jsonl` row has them (MF3D-sourced); procedural items have none (UNVERIFIED which share of dev items have kcal, count it first) | `volume_ml` | scenes on cluster only (no `gt.json` of a plated scene is in the repo) |
| MetaFood3D e2e scans | category, `food_type` | 1 per scan (bowl excluded) | none; `fndds` code gives an FNDDS food (description in `data/fndds`) | `weight_g` (4 % implausible density, README) | `kcal, protein_g, fat_g, carb_g` | `vol_gt`, `mesh_vol` | `results/metafood3d/e2e/gt/*/gt.json` (299, LOCAL); scans cluster-only |
| NV-3D | folder name | 1 | none | scale grams | not verified here | derived from mass / assumed density: NOT independent (MASS_BUDGET s.1) | cluster |
| Nutrition5k metadata | dish id only | n ingredients | `ingredients_metadata.csv` + per-dish rows: per-ingredient grams, kcal | dish mass | per dish and per ingredient | none | CLUSTER ONLY (no ssh used). Overhead images failed to download, so the pipeline cannot run; usable only for the offline ingredient-to-density/kcal study already in `results/n5k/` |
| Real scans | `data/demo_truth.json` | 2 scans, 4 items | none | kitchen scale | none | displacement | local; too small for inference |

Gaps that limit the design: no ingredient GT on any dataset the pipeline can run; no piece counts; kcal GT absent for procedural synthetic items; counts are trivial (=1) on MF3D.

## 2. Injection points

Main path today: `foodscan/main.py:run` -> `run_meal.run` (`names` or `vlm_names=True`) -> `segment.segment_scan` -> `labels` lift -> volume -> `main._price` / `density_table.estimate_mass` -> `nutrition.local_per100g`. Key behaviours that shape the hint design:
- `main.run(names=...)` is **oracle mode** (`main.py:251`, no VLM, no SAM unless `masks_dir`): with names but no masks it takes the `run_meal` no-mask branch (`run_meal.py:~484`, clusters above plane). So it is NOT a hint path.
- `run_meal.run(segment=True, names=[...], vlm_names=False)` already works (`run_meal.py:242`, used by `eval/samlift_run.py:65` with a SAM replay). A hint path through `main.run` needs a new branch only.
- Names are the SAM 3 secondary prompts (`segment.prompt_names`, `prompt_origin`); the main path also prompts generic "food" (C0 in `results/seg_upgrade/PREREG.md`). `segment.name_generic` gives a generic instance a name only when a named prompt covers >= 2 % of its pixels (`NAME_EVIDENCE`). Consequence: a wrong or unfamiliar hint name does not mislabel, it leaves "food" and a generic density/kcal fallback (`nutrition.generic_per100g`).
- `main.recompute(result, renames, deletes)` (`main.py:125`) re-prices from stored `mass_volume_ml` after a user rename or delete (geometry and masks unchanged). This is the existing "user edit" injection and gives a CPU-only offline tier.

| Hint | Injection point (file:function) | Exists? | New code (estimate) |
|---|---|---|---|
| Names replace VLM output | `run_meal.run(names=, segment=True)` ; `naming.name_scan` skipped | partial: kwarg exists, `main.run` has no hint branch | `main.run(hints=...)` branch, ~25 lines + test |
| Names constrain VLM (user list as context, VLM assigns) | `naming.name_scan` / `name_foods` / `_openai`; new prompt key beside `PROMPTS` ("hinted") | no | ~40 lines; GPU path (vLLM) |
| Names after the fact (user edit) | `main.recompute` renames | yes | 0 (tier A harness only) |
| Count N: split when fewer kept items than N | after lift in `run_meal` (before volume): `mask_split.split_mask` (`_colour_seeds(..., k)`), `segment.split_by_depth/split_by_colour`, `segment.combine_split` (hybrid, in the seg-upgrade track, not default) | primitives exist, no count-driven controller | `count_reconcile(items, N)` ~100-150 lines + tests; depends on the seg-upgrade verdict for which splitter is default |
| Count N: merge when more items than N; per-name counts keep same-name items apart | `labels.merge_contiguous` (radius, `keep_apart`), `run_meal merge="name"` | primitives exist | same controller, +30 lines (disable name-merge for names whose hinted count > 1) |
| Ingredients -> kind and density | `density_table.infer_kind(name, hint=)` (already takes a `hint`), `estimate_mass(kind=)` | partial | ~20 lines: pass ingredient-derived kind |
| Ingredients -> kcal/100 g of a composite | `main._price` -> `nutrition.local_per100g` / `fndds_per100g` | no | `mixture_per100g(ingredients, fractions=None)` ~40 lines; fractions default to train-typical grams (as N5k "names" mode, `eval/density.py`) |
| Portion words -> prior on mass | after `estimate_mass` in `main._price`; new `portion.py` (parse "about a cup", "palm-size", "2 slices"; cup = 236.6 mL x table bulk density) | no | ~60-80 lines: log-space precision-weighted blend of volume x density mass and the hint mass |
| Voice note -> structured hints | new `hints.py`: text -> `{items:[{name,count,ingredients,portion}]}` via the vLLM openai backend (text only) | no | ~100 lines + schema validation; reuses `naming._openai` transport |
| Scoring mass and kcal (not volume) | new `eval/user_hints/score.py` reusing `eval.honest_metric.scene_rows`, `synthstack_report.boot` | no (scorer is volume-centric) | ~150 lines |

Total new code for the full ladder: ~450-650 lines (rough, the count controller is the uncertain part). The minimal first experiment (section 6) needs only the scorer and a hint generator (~250 lines), no pipeline change.

## 3. Hint simulator

Deterministic, seeded per (scene, item, level, noise profile); GT never reaches the pipeline except through the hint string. A noise profile is one of LOW / MED / HIGH; MED is primary, the rest are a sensitivity sweep. All rates below are ASSUMPTIONS (no dataset of real user hints exists); the sweep is how we cope with that.

| Level | Content | Generated from GT | Noise (MED; LOW = half, HIGH = 1.5x) |
|---|---|---|---|
| H0 | none | n/a | two baselines: H0v = real VLM names (the actual main path), H0o = oracle names (ceiling) |
| H1 | item name list | `gt.items[].name` | omit an item: 10 % overall, 30 % if its GT mass share < 10 % (users skip garnish, sauce, small sides) [assumed]. Generic name: 25 % ("chicken", "pasta", "fruit") via a hand synonym/generic table built WITHOUT looking at the density-table keys. Synonym: 20 % ("fries", "doughnut"). Wrong item: 5 % (swap with another food of the same coarse class, from a coarse-class list such as `mf3d_naming_exp.COARSE`). Order shuffled |
| H2 | names + counts | GT item count K (scene level) and per-name counts | count error: exact 70 %, +-1 30 % (counting pieces is unreliable, people say "a few"); optional word form ("a couple" = 2) |
| H3 | names + ingredients | no ingredient GT exists. Procedural/asset items: ingredient list from a fixed per-category table (hand-written, 1-4 ingredients, FNDDS-style); N5k study uses the real ingredient lists | omit 30 % of ingredients (hidden oil, sauce, spice); add 1 spurious ingredient 10 % |
| H4 | portion words | GT mass (or volume x table density) -> a unit phrase | log-normal error sigma = ln(1.4) = 0.34 (median |error| ~ 23 %, p90 ~ 75 %, i.e. "+-30-50 %" typical) plus flat-slope regression (over-estimate small, under-estimate large: slope b = 0.8 in log space); then quantise to household units (tbsp, half cup, cup, handful, slice, palm) so error is not continuous. Literature: human portion-size estimation errors of ~20-50 % and flat-slope bias are well documented in dietary-assessment reviews (e.g. Almiron-Roig et al., Br J Nutr 2013; Cypel 1997; Nelson 1996) [citations from memory, UNCERTAIN, verify before thesis use]. A second model for foods with strong unit shape (slices, pieces) uses count x typical piece mass |
| H5 | free-text voice note | compose H1-H4 content for the scene into a sentence template, then an LLM paraphrases it (temperature 0.7, cached by seed), then ASR-style corruption (homophone/word-drop at 3-8 % word rate, no punctuation, filler words), then the SAME parser as production (`hints.py`, LLM, schema output) recovers the structure | parser failures are part of the result: a note that parses to nothing = H0v for that scene. Paraphrase LLM must not see the density table or the VLM output; the parser must not see GT |

Conditions per scene (all paired on the same scene and the same dump): H0v, H0o, H1, H2, H3 (names+ingredients), H4 alone (VLM names + portion), H1+H4, H5. Controls: H1-shuffled (names assigned to the wrong instances), and H1-vocab-shifted (section 5).

## 4. Metrics and judge

| Item | Definition |
|---|---|
| Primary endpoint | per-dish kcal APE (median over scenes), paired difference vs H0v, scene-clustered paired bootstrap, seed 0, 10,000 resamples, percentile 2.5/97.5 (convention of `eval/synthstack_report.boot`, `eval/sam3_lora/score.py`) |
| Secondary | per-item strict mass APE and kcal APE (strict convention of `eval/honest_metric.scene_rows`: merged blob members and misses count 100, cap 100 for means); per-dish mass APE; mean and p90 and share of items > 50 % error (tail); name-match rate; own-item rate and extra items per scene (count hints only); density-source distribution (exact / fuzzy / fallback) |
| Gap closed | (H0v - Hx) / (H0v - H0o) on each metric: how much of the oracle-name gap a hint closes; reported with a bootstrap CI |
| Judge | GT from `gt.json` (`mass_g`, `kcal`), the existing per-item match harness (`gt_match`); no LLM grading of numbers. kcal on items with no GT kcal are excluded and the count reported |
| kcal convention | pipeline kcal = pipeline mass x per-100 g from `nutrition.local_per100g` (21 local foods then FNDDS); MF3D e2e used mass x leave-one-out category kcal/g because most MF3D foods lacked a local row (`results/metafood3d/e2e/README.md`). Keep both columns; the leave-one-out one is the like-for-like with the published floor |
| Multiplicity | one primary (dish kcal, H1 vs H0v); everything else exploratory, labelled so |

**Which split gives non-oracle naming and is clean?** The synthetic benchmarks all use oracle names (`samlift_run.py:64`). No plated set has a VLM-naming run recorded. Options:

| Split | Non-oracle naming? | Clean? | Verdict |
|---|---|---|---|
| MF3D e2e held-out half (odd-index categories, n = 147 non-bowl) | yes: stored VLM names (`runs/naming_v2/exp/q8/crop_vote`, local) and stored volumes (`resume_mass/items_F.json`) | held-out by the repo's own rule (`mf3d_geom_select`); the hint simulator is fixed a priori, nothing is tuned on it | **primary, confirmatory-style** (single items: no counts) |
| Plated dev, 174 scenes (`results/sam3_lora/splits/dev.txt`) | needs a NEW VLM naming run on these scenes (vLLM, GPU) | exploratory only: dev was used to pick the combiner; assets overlap LoRA training (matters only for adapter arms, not stock SAM or VLM) | **secondary, exploratory**; hints and H0v paired on the same scenes |
| v5 | n/a | spent, never use | excluded |
| v6 | n/a | sealed for the seg-upgrade verdict; reusing it would also tie two questions to one set | excluded; if plated confirmation is wanted, generate a fresh set (v7) AFTER the exploratory result, with its own PREREG |
| N5k | no images, no pipeline | metadata cluster-only | offline ingredient-to-density study only |
| NV-3D | single items, volume not independent | n/a | skip (cannot measure density error) |

## 5. Cost and reuse

| Stage | Hardware | Reuse | Estimate |
|---|---|---|---|
| E1 tier A: MF3D held-out, recompute mass/kcal from stored volume under each hint level | CPU, minutes | stored F volumes + VLM names; scorer pattern of `eval/mass_budget.py` | < 1 CPU-h; H5 needs ~150 x (paraphrase + parse) LLM calls, ~$1 or ~0.05 GPU-h on vLLM |
| E1 tier A on plated dev: rename/recompute only (masks fixed at oracle-name masks) | CPU | existing replays; `main.recompute` semantics | few CPU-h; a lower bound on the hint effect (no resegmentation) |
| Plated VLM naming run (H0v) | GPU, vLLM Qwen3-VL-8B | none | ~0.5 GPU-h for 174 scenes [estimate] |
| E2 tier B: hint names as SAM prompts, re-segmentation | GPU only for prompts NOT in the existing dumps (the dump is per scene per prompt per frame, `sam_replay.py`; oracle-name prompts and "food" are already cached; wrong/generic hint names are new) | oracle-name and generic-"food" dump prompts reused | ~168 prompt-frames took 1.1 min in the split smoke; 174 scenes x ~4 frames x ~3 new prompts ~ 2,000 prompt-frames ~ 0.3-1 GPU-h |
| E2 replay of each condition (CPU) | CPU array | replay per variant ~4 CPU-h on 174 scenes (DEV.md: "16 variants x 4 CPU-h") | ~9 conditions x 4 = ~36 CPU-h, parallel array; the geometry is shared so most of the cost is TSDF/carve repeated per variant (cache the fused scene if the harness allows: a speedup, not verified) |
| New code | CPU dev time | `run_meal`, `segment`, `labels` primitives | E1: ~250 lines; full ladder ~450-650 |

No cluster job, ssh, or training is needed for E1.

## 6. Risks and red team

| Risk | How it fools us | Control |
|---|---|---|
| Oracle-name leakage | H1 from `gt.items[].name` = exact synthetic category string = exact density-table key = exact SAM prompt; the gain would be an upper bound that no user reaches | The generic/synonym/omission/wrong-item channel is the primary condition, not an add-on; report H1-clean (exact GT string) only as the ceiling row (= H0o) |
| Vocabulary overlap | synthetic names come from a closed asset vocabulary that `density_table` (bulk table + rows copied from `synth/density.py` categories, see `SYNTH_DENSITY`, plus N5k ingredient rows) was built to match | Vocabulary-shifted control: a held-out LLM paraphrases names without seeing the table keys ("french fries" to "chips"); report exact / fuzzy / fallback density-hit rate per level; if H1's gain disappears under the shift it was lookup luck |
| Density and mass GT share a generator | procedural synthetic mass = volume x `synth/density.py`; the pipeline table is the same family, so a correct name looks perfect | Report mass on MF3D (real weights) as primary; synthetic mass as consistency only (MASS_BUDGET s.1 says the same) |
| Hints help the metric by changing segmentation, not naming | tier B mixes naming and resegmentation effects | tier A (recompute, masks fixed) vs tier B (resegment) decomposes it |
| Hint that duplicates what VLM already got right | most scenes have no naming error, so the average gain is diluted | stratify by H0v name correct vs wrong; report gain on the wrong-name stratum; claim a population effect only with the right mix (VLM wrong ~40 % on MF3D, unknown on plated) |
| Noise model is invented | omission, generic, +-40 % rates are assumed, so the headline number is a function of them | LOW/MED/HIGH sweep and a break-even plot: the portion error at which H4 stops helping |
| Portion hint derived from GT mass is circular for MF3D | hint is a noisy copy of the target | the noise is independent of pipeline error; report H4 only as "hint noise vs benefit" curve |
| Wrong hint names silently fall back to "food" | `name_generic` evidence rule leaves the instance generic, not mislabelled, so wrong-item harm is understated | log count of instances left "food" and `generic_fallback` kcal; score them as normal |
| Count hint on MF3D is trivial; on plated scenes counts are item-level only | H2 effect may not be measurable | state this; H2 is judged only on plated dev scenes with >= 1 merged or same-name pair, count those first |
| LLM paraphrase/parser contamination | the paraphrasing LLM or parser may know the answer or be the same model as the VLM | different model family or at least separate prompts with no image and no table; the parser never sees GT; fixed seeds, cached outputs, parse-failure rate reported |
| Power | MF3D held-out n = 147 and expected median gains of 0.3-5 pt may be below the bootstrap CI | compute the paired SD from `rows_before.csv` (MASS_BUDGET) BEFORE any run; if the CI half-width exceeds the expected gain for mass, mass is stated as not testable and kcal/tail is the claim |
| Held-out half reuse | MF3D held-out was used for several earlier decisions | fixed simulator, no tuning, one primary test, analysis plan committed first |
| Dev flattering | dev is selected-on for the seg-upgrade combiner | exploratory label; no confirmatory claim without v7 |

## 7. Recommended first experiment (E1, CPU only, no pipeline change)

1. Write the PREREG: expectations from section 0, one primary endpoint (MF3D held-out, per-object kcal APE, H1 MED vs H0v, paired scene/object bootstrap seed 0, 10,000), the simulator rates from section 3, no tuning.
2. Compute the oracle ceiling and power from existing rows (`results/error_budget/mass/rows_before.csv`, `resume_mass/items_F.json`): H0v vs H0o paired kcal APE and its CI. If the oracle-name gap itself is not significant, stop and report that names cannot matter here.
3. Build `hints.py` generator (H1, H3, H4, H5 templates, seeded, noise sweep) and `eval/user_hints/score.py` (~250 lines).
4. Run tier A on MF3D held-out: for each level, replace the item name (and kind/density, kcal/100 g, portion blend) and re-price from the stored F volume with the `_price`/`estimate_mass` code path; score mass and kcal; tables per level x noise profile x name-correct stratum; vocabulary-shifted control.
5. Decision gate: build tier B (plated dev, resegmentation, counts) only if H1 or H5 closes a significant share of the H0v-H0o kcal gap. Otherwise the thesis claim is "hints do not pay for themselves beyond the density floor", also a result, and the portion arm's break-even curve is the figure.
Document the outcome in `results/user_hints/` and index it from `results/BEST_RESULTS.md` (project rule: every experiment gets a write-up).

---
# Part II: agentic clarification, on-the-fly SAM re-prompting, database matching (scope extension, 2026-11-30)

Framing: sections 2-7 are the "ask everything up front" baseline. Part II adds a policy that asks a few targeted questions, plus two mechanisms (A: re-prompt SAM from answers, B: match descriptions to better food entries). All are scored with the same simulated user (section 8.4), paired against H0v, on the same scenes. v5 and v6 stay off limits.

## 8. Agentic clarification layer

### 8.1 Ask triggers: uncertainty signals (existing vs to add)

| Signal | Meaning | Exists? | file:function |
|---|---|---|---|
| VLM name votes (share of answers naming the item) | naming disagreement across joint + per-view samples | yes, but only when `vote=True` and not saved in `result.json` | `naming.vote_items` (items carry `votes`), `naming.name_scan(vote=True)`, called from `run_meal.run:245` |
| VLM generic name / retry / empty answer | the VLM could not be specific | partial: retried inside, outcome not stored | `naming.name_scan` (`GENERIC`, retry loop, `EMPTY_HINT`) |
| Top-k alternative names, per-name logprob | needed for "pick from top-k" | NO (single JSON answer, no alternatives) | add: sample k answers, or keep the per-view answers `name_scan` already computes (~20 lines) |
| Item left "food" (named prompt did not fire) / `name_candidates` | VLM name unconfirmed by SAM | yes | `segment.name_generic` (`name_source`, `name_candidates`, `NAME_EVIDENCE`), `relative_names` (rival prompts co-fire = name ambiguity: `RIVAL_SHARE`) |
| SAM instance scores, `mean_score`, frame agreement | mask confidence | yes in masks `instances.json` (`mean_score`, `name_px`); not surfaced in `result.json` | `segment.LabelAccumulator`, `segment._emit`, `segment.load_scores` |
| "This mask may be several foods": stock vs adapter disagreement | merged blob | yes in the hybrid arm only (seg-upgrade, not default): count of splits | `segment.combine_split` (`stats["split_counts"]`, `home_ties`) |
| Merged by name | two same-name items fused | yes (a decision, no flag kept) | `run_meal merge="name"` -> `labels.merge_contiguous` (`merge_map`) |
| Low solidity / depth or colour inhomogeneity of a mask | blob likely multi-item | primitives only | `mask_split._solidity`, `segment.split_by_depth`, `segment.split_by_colour`, `segment._hull_ratio` (add a scalar "multi-item score", ~30 lines) |
| Dropped small items | possible missed food | yes | `run_meal` `dropped_items`, `main._meal_warnings` |
| Volume uncertainty: depth noise sigma-hat, carve margin, auto-gate fail reason | noisy scan | yes | `volume.depth_noise_sigma`, `volume.carve_margin`, `volume.auto_carve` (returns a reason string) |
| Hidden-volume term / hull-vs-carve gap | share of volume that is a model, not seen | yes | `hull_excess.py` (`y`, capped at 0.3), `run_meal` `fill_ratio` |
| Calibrated per-item error interval | learned 80 % interval, "flag least certain 22 % leaves 16.4 %" (BEST_RESULTS) | yes, but post-processor, version-locked, never on real plates | `synth_learn.apply` |
| Density match quality | how the name hit the table | yes | `density_table.DensityTable.match` -> (method exact / synonym / fuzzy / kind / global, confidence 1.0 / 0.9 / <=0.8 / 0.35 / 0.2); stored as `mass_confidence` via `estimate_mass` |
| Nutrition match quality | FNDDS score, generic fallback | partial: `source` string and `generic_fallback` warning; the FNDDS rank score and the runner-up are not kept | `nutrition._fndds_score`, `_fndds_per100g`; `main._price` |
| Item share of dish kcal | value of resolving that item | derivable | `main._totals` |

Ask score (proposed): expected kcal-error reduction = P(wrong) x kcal share x question reach, with P(wrong) from (1 - name votes), name_source, density match method, SAM score. Calibrate P(wrong) on the MF3D held-out stored runs (name correct vs wrong is known) before use. Missing signals to build: top-k names and votes into `result.json`, a multi-item score per mask, FNDDS runner-up with margin, a scene-level expected-kcal-error. Roughly 100-150 lines.

### 8.2 Question types and human cost

Cost is human seconds, assumed (UNCERTAIN; order of magnitude from mobile-form interaction, not measured; a small timed pilot would replace it).

| Type | Example | Human cost (assumed) | Acts on | Answer noise in simulator |
|---|---|---|---|---|
| Confirm name | "Is this chicken? yes/no" | 2-4 s | naming -> mass -> nutrition | yes = GT match; no leaves the name open |
| Pick from top-k | "rice / quinoa / couscous" | 4-8 s | same | pick GT if offered else "none" |
| Count | "How many dumplings?" | 4-8 s | count controller (split / merge) | exact 70 %, +-1 30 %, "don't know" 10 % |
| Ingredients | "What is in it?" typed chips | 15-30 s | density kind, kcal mixture | omit 30 % of GT ingredients |
| Portion | "About how much? (cup, handful, ...)" | 6-12 s | mass prior | sigma ln 1.4 + quantised units |
| Free-form voice note | one sentence | 15-40 s | all of the above via parser | section 3 H5 channel |
Each question also has a "don't know / skip" with a cost of ~1-2 s. The study reports effort as seconds, and also as number of questions (the headline x-axis).

### 8.3 What must re-run after an answer (latency)

Live run: ~750 s after upload (queued 207 s, running ~450 s of which vLLM startup 156 s, then naming, SAM 3, volume, calories; `docs/demo_runbook.md`, `results/main_path/SERVER_E2E.md`). Per-stage times inside `run_meal` are not recorded (`main.py` ponytail comment: `timings_s` is one stage), so the numbers below are structure, not measurements; instrumenting the stages is a prerequisite.

| Answer | Stages that must re-run | Mechanism | Latency |
|---|---|---|---|
| Name confirmed / changed, applied after the result | mass -> nutrition only (volume stored: `mass_volume_ml`) | `main.recompute` -> `_price` (already served by `PATCH /meals/{id}/items`, `server/app.py:211`) | seconds, CPU |
| Name answer BEFORE SAM (ask after naming, before segmentation) | none wasted: the answer replaces / constrains the SAM prompts | `run_meal.run:245-252` already stops after naming (`require_names`); a gate there can wait for the user | 0 extra compute, but the pipeline blocks on the human |
| Name answer AFTER SAM when the name was also a prompt (a changed name may change masks) | SAM for the new prompt (GPU), link, lift, volume | `segment_scan` with a new prompt; replayable only if that prompt is in the dump (section 9) | live: a SAM pass + CPU carve; not seconds |
| Count | post-lift controller: re-split / re-merge instances, then volume for the changed items | primitives `mask_split`, `labels.merge_contiguous`; volume per item is separable | CPU, order of minutes with the full carve; seconds if only unchanged items are cached |
| Ingredients | density kind, kcal mixture | `estimate_mass`, `nutrition` | seconds, CPU |
| Portion | blend into mass | `_price` | seconds |
Design consequence: ask the cheap-to-apply questions after the result (name, ingredients, portion, rename-style) and the segmentation-affecting ones (names as prompts, count) either up front or in one batch after naming, so that at most one re-segmentation happens. The server job would otherwise need a persistent worker (vLLM + SAM warm) to avoid repaying the 156 s startup per round-trip; that is an engineering item outside this study.

### 8.4 Simulated user

A seeded function answer(question, GT) using the section 3 channels: names (omit, generic, synonym, wrong), counts (exact / +-1 / unknown), ingredients (omission, spurious), portions (log-normal 0.34, slope 0.8, quantised units), plus a per-question "don't know" rate (assumed MED 10 %, portion 20 %). Fatigue: answer quality does not degrade within <= 3 questions (assumption, flagged; a HIGH profile lowers accuracy with question index). The simulated user never sees pipeline internals, only the question text and, for pick-from-top-k, the offered options. Deterministic per (scene, question, seed) so policies are compared on identical answers; 5 seeds per scene, scene-clustered bootstrap.

### 8.5 Policies compared

| Policy | Definition |
|---|---|
| P0 never ask | H0v |
| P-all up front | H1..H5 of section 3 (passive hints) |
| P-ask-B, B = 1, 2, 3 | after pass 1, rank candidate questions by ask score (8.1), ask the top B, apply answers by the cheapest path (8.3) |
| P-ask-B-random | same budget, random questions: shows the ask score matters |
| P-oracle-B | hindsight upper bound: for each scene enumerate all single questions (<= ~12: per item x {name, count, ingredients, portion}), apply the SAME simulated answer, recompute, pick the best subset of size B (exhaustive: C(12,3) = 220 CPU recomputes per scene) |
| P-oracle-noiseless | oracle that gets exact GT answers: gives the ceiling when the human is perfect |
Headline figure: median per-dish kcal APE (y) vs questions asked (x, 0..3 and "all"), one curve per policy, paired bootstrap bands; second panel x = human seconds. Also gap closed (section 4) and a per-question-type marginal-value table (which question the oracle picks most).

### 8.6 Integration sketch

| Part | Where | Notes |
|---|---|---|
| Question state in the result | `result.json` `items[]` add `uncertainty: {name_votes, name_alternatives, density_match, nutrition_match, sam_score, multi_item_score, kcal_share}`; top level `questions: [{id, type, item_id, text, options, expected_gain}]` and `answers: [...]`; bump `SCHEMA_VERSION` (`main.py`) | additive keys only |
| Backend | `server/app.py`: new `POST /meals/{id}/answers` next to `PATCH /meals/{id}/items` (`:211`, which already calls `main.recompute`); state machine `awaiting_input` in the job lifecycle (stages in the runbook) | recompute path handles name / ingredient / portion; count and prompt answers trigger `POST /meals/{id}/retry`-style rerun (`:242`) |
| App | `capture-app/Sources/MealView.swift` already has rename / delete; add a question card per top-B question (yes/no, chips, stepper for count, unit picker, a mic button for a voice note) | speech-to-text on device (iOS), so the server receives text |
| LLM for question text and answer parsing | text-only. Templates for question text (no LLM needed for yes/no, top-k, count); an LLM only to parse free text / voice notes into the `hints.py` schema | options: (a) the vLLM Qwen3-VL-8B already started inside the Bouchet job (156 s startup, `docs/demo_runbook.md`), zero extra infra, but the parse would have to happen inside the job; (b) a hosted API called by the laptop server for text-only parsing (fast, but sends user text off-box and adds a dependency); (c) rule-based parser for typed lists with an LLM fallback. Keep open; the study uses a fixed cached parser so results do not depend on this choice |

## 9. Mechanism A: re-prompting SAM from user answers

What the dumps hold (verified from code docstrings; the dump files themselves are on cluster scratch only, `results/seg_upgrade/cluster_pull_2026-11-29/` contains only `runs/`, `ov/`, `out/`, `logs/`):

| Fact | Source |
|---|---|
| One npz per scene; per rgb frame, per prompt: score-sorted detections (cap 60) above `min_thresh` (0.05), masks packed | `eval/samlift_dump.py` docstring, `foodscan/sam_replay.py` |
| Prompts dumped: "food", the scene's ORACLE item names (unique names with id < 252 of `gt/masks/instances.json`, unsimplified), container and clutter prompts, plus `sauce`, `food item`, `plate`, `bowl` | `eval/samlift_dump.py` docstring (`EXTRA_PROMPTS`) |
| In the LoRA dump the key "food" := detections of "single food item"; the main-path generic prompt is the plain "food" (`--generic food`, arm C0); the seg-upgrade made three dumps (food/stock, single/stock, single/adapter) | `eval/sam3_lora/dump.py` (`GENERIC`, `--generic`), `results/seg_upgrade/DEV.md` |
| Per-scene dumps contain only that scene's own oracle names; no cross-scene prompt pool; a dump cannot be appended to (files skipped if present, tmp + replace) | `samlift_dump.py` (resumable skip) |
| `ReplayBackend` serves only prompts present in the index | `sam_replay.py` |

Answers on replayability:

| Mechanism | Replayable on CPU from the existing dev dumps? |
|---|---|
| H1 with EXACT GT names as prompts (the ceiling, = H0o) | YES: those prompts are in the dump (the whole existing benchmark is this arm) |
| H1 with omission only (subset of GT names) | YES (a subset of dumped prompts) |
| H1 with generic / synonym / wrong / ASR-corrupted names, any H5 transcript, user descriptions like "chicken curry and rice" | NO: the new strings are not in the dump (except by accident, e.g. "food", "sauce", "food item", "bowl", "plate") |
| Count N as post-processing on instances (keep top-N by score, force a split with `split_by_colour` / `split_by_depth`, `combine_split` with the adapter dump, un-merge same-name) | YES: operates on dumped detections plus scan RGB-D; the adapter dump (`single_lora`) exists on the cluster for dev |
| Names affecting only mass/kcal after masks are fixed (tier A) | YES, seconds |
GPU cost of a re-dump for hint-derived prompts: SAM 3 image-encodes every frame regardless of prompt count, so a re-dump costs most of a full dump (~30 min GPU each per the coordinator, ~20-30 min if the prompt list is shorter), NOT a few minutes. Cheapest design: ONE union dump for the dev scenes whose prompt list is every distinct string the simulator produces across all conditions, noise profiles and seeds (cap the simulator vocabulary: per scene about 15-25 strings), run once at ~30-40 GPU-min (stock SAM, generic "food", the main-path config), then every condition replays on CPU. Because the simulated hints are deterministic functions of (scene, seed, profile), their prompts are known before the dump. Sequence: simulator first, dump second. If the adapter or hybrid arm becomes the default, a second union dump is needed (another ~30-40 min).

## 10. Mechanism B: matching a description to better food entries

### 10.1 What the pipeline does today

| Stage | Database | Matching | file:function |
|---|---|---|---|
| Bulk density | `data/density/bulk_density.csv` (`DensityTable`; rows with kind, bulk, material, synonyms, source, `is_estimate`, plus rows added from published sources; synthetic categories and N5k ingredient names are referenced for coverage checks only) | exact -> synonym -> fuzzy (head-noun agreement and `difflib` ratio >= 0.88) -> kind median -> global median; confidence 1.0 / 0.9 / <=0.8 / 0.35 / 0.2 | `density_table.DensityTable.match`, `.lookup`, `infer_kind`, `estimate_mass` |
| Nutrition | `data/nutrition_local.csv` (21 foods), then offline FNDDS 2019-2020 (`data/fndds/fndds_2019_2020_per100g.csv`, kcal / protein / carb / fat per 100 g) | local: exact, then longest word-bounded table name inside the query; FNDDS: token coverage + head-noun rule + plainness heuristics (`_fndds_score`), no embeddings; `generic_per100g` fallback | `nutrition.local_per100g`, `nutrition.fndds_per100g` -> `_fndds_per100g`, `_fndds_score`; `main._price` |
| (unused in the main path) | USDA FDC via API with cache; `densities.csv`, `name_overrides.csv` | keyword / FDC search | `nutrition.Nutrition.lookup`, `_fdc_search` |
No embedding retrieval exists anywhere. Density and nutrition are matched independently by two different heuristics on the same name string, so they can disagree on which food it is.

### 10.2 Proposed matcher (offline-evaluable)

| Step | Option | Notes |
|---|---|---|
| Query | the user's free text ("chicken curry with rice, about a cup"), ingredient list, or the VLM name; normalise, strip portion words | portion words go to the portion channel, not to retrieval |
| Candidates | union of: density table rows, FNDDS descriptions (~7k), Nutrition5k ingredient table (`ingredients_metadata.csv`, per-ingredient kcal/g; cluster only, 555 ingredients [count UNVERIFIED]), optionally FDC Foundation / SR Legacy via cached JSON | one unified record {name, aliases, kcal/100 g, protein, carb, fat, bulk density if known, kind, source} with density attached by nearest density row |
| Retrieval | embedding (sentence-embedding model, local, CPU) top-10 + the existing lexical score as a fused ranker | new dependency decision; keep the lexical matcher as fallback and as the baseline arm |
| Rerank | LLM picks among the 10 given the original text, shows uncertainty (picks "none / ask") | cached, temperature 0; a low-margin result becomes an ask trigger (8.1) |
| Composite dish | if the description has ingredients, or the top match is a mixed dish with an ingredient decomposition (FNDDS recipes / N5k ingredient fractions): kcal/100 g = sum_i f_i kcal_i with f_i from stated fractions, else train-typical grams (as `eval/density.py` "names" mode); bulk density = mass-weighted harmonic mean of ingredient densities | the fractions are the uncertain part: report with and without GT fractions ("frac" mode in `results/n5k`) |
| Output | `density`, `kcal/100 g`, `match_confidence`, `alternatives` | feeds `main._price` and the uncertainty block |

### 10.3 Measuring it separately from volume

Everything below is at ORACLE volume (GT volume, no pipeline geometry), so only the mass/nutrition stage is scored.

| Quantity | Definition | Dataset | Arms |
|---|---|---|---|
| density APE | `|density_used - weight/volume| / (weight/volume)` | MF3D (measured weight and sheet/mesh volume; exclude the 8 implausible-density objects and report both ways, as MASS_BUDGET does) | VLM name (stored crop-vote names), user description (simulated H1/H5), oracle name (category string), matcher variants (lexical today, embedding+rerank, composite) |
| kcal/g APE | `|kcal_per_g_used - kcal/weight| / (kcal/weight)` | MF3D; N5k (cluster) | same |
| FNDDS retrieval accuracy | top-1 and top-5 hit of the dataset's own FNDDS code (`gt.json: fndds`) | MF3D (299, local; 11 codes absent from the local table) | same |
| mass/kcal APE at oracle volume | mass = GT volume x density; kcal = mass x kcal/g | MF3D | same; reproduces the 15.9 % "oracle volume + oracle name" row of MASS_BUDGET as the baseline to beat |
Decision: this isolates the ~16-19 % density floor. Expectation: user description beats the VLM name on kcal/g (names matter), but density APE barely moves because the floor is within-food variation, not matching (MASS_BUDGET: ~10 % floor with perfect volume and names).

### 10.4 Circularity check: where does GT density and nutrition come from, per dataset?

| Dataset | GT mass | GT density | GT kcal | Circular with the pipeline's tables? | Non-circular test it gives |
|---|---|---|---|---|---|
| MetaFood3D | weighed (`weight_g`) | weight / mesh or sheet volume: measured, but noisy (4 % implausible) | **= weight x FNDDS per 100 g of the dataset's own `fndds` code.** Verified on the local gt files: 282 of 288 objects with a resolvable code match `weight x kcal_per100g(local FNDDS table) / 100` within 2 % (median ratio 1.00) | kcal: YES for the database source: the pipeline's offline FNDDS table is the same table and GT is itself a lookup, so kcal error here measures "did the matcher pick the dataset's FNDDS code", not true calories (the e2e README's kcal floor 0 / 8 % reflects that). Density: NO, it is measured | density APE (non-circular); FNDDS-code retrieval accuracy (a real, non-circular test of name/description -> entry matching); kcal/g only as retrieval agreement |
| Nutrition5k | scale weights during plating | no volume, so none | per-ingredient grams x USDA per-ingredient kcal (`ingredients_metadata.csv`, cluster) | USDA-derived but ingredient identity and grams are measured | ingredient-match and composite-dish test with true ingredient grams: non-circular for identity; cannot test density; cannot run the pipeline (no images) |
| Synthetic plated | MF3D-asset items: real weight; procedural: volume x `synth/density.py` | the generator's table | kcal only on MF3D-sourced assets, via the same FNDDS code | **YES for procedural items** (same USDA-cup family as `density_table`, and names are the generator's category strings): matching an oracle name is circular; mass APE measures consistency | MF3D-sourced items only, and only for the matching/kcal retrieval question |
| NV-3D | scale grams | assumed class constant | not used | volume derived from assumed density | none for density |
So: the non-circular tests are (1) MF3D density at oracle volume, (2) MF3D FNDDS-code retrieval for names / descriptions, (3) N5k ingredient matching (metadata only, cluster). A claim about true calories cannot be made from any of these; it can only be "closer to the dataset's reference entry".

## 11. Combined policy comparison and the first experiment

Budget vs kcal APE panel, arms (all paired on the same scenes and simulated-user seeds):

| Arm | Naming | Segmentation | Matching | Replay cost |
|---|---|---|---|---|
| P0 | VLM | generic + VLM prompts | lexical | existing |
| P-all H1 / H3 / H5 | user text | tier A: masks fixed; tier B: hint prompts (needs union dump) | lexical, then embedding + rerank, then composite | tier A CPU; tier B ~30-40 GPU-min once |
| P-ask-B (B = 1, 2, 3) | VLM + answers | tier A first | same three matchers | CPU |
| P-oracle-B and noiseless | VLM + best answers | tier A | same | CPU (220 recomputes per scene) |
| Count (any policy) | n/a | post-processing on dumped detections | n/a | CPU |
Factorial reading: segmentation effect (tier B - tier A) x matcher effect (lexical / retrieval / composite) x budget.

Smallest experiment that covers the most, cheaply (CPU only, no cluster, no pipeline run, no GPU):
**E1 on MF3D held-out (n = 147, local gt + stored F volumes + stored VLM names), at oracle volume and at pipeline volume.** It covers: (i) H0v vs H0o gap and power (section 7 step 2); (ii) section 10.3 end to end: density APE, kcal/g APE and FNDDS-code retrieval for VLM name vs simulated user description vs oracle name, with the lexical matcher today and an embedding + rerank prototype; (iii) the simulated user and the budget policies P-ask-1..3, P-oracle-B on single items, where an item-level question set is {confirm name, top-k name, ingredients, portion} (counts are trivial here) using the cheap recompute path; (iv) the headline budget vs kcal APE plot for the single-item case. It does NOT cover segmentation (A) or counts: those need plated dev scenes. Second step, only if E1 shows names matter (gap closed significant): E2 on the 174 dev scenes, tier A (recompute) and count post-processing from the existing replays (CPU), then one union dump (~30-40 GPU-min) for tier B re-prompting. Prerequisite code for E1 is ~350 lines: hint/answer simulator (~150), scorer (~150), matcher prototype (~50 for lexical-only wrapper, embedding as an optional extra).
Document in `results/user_hints/` and index in `results/BEST_RESULTS.md` (project rule).
