# E1 pre-registration: simulated user hints and clarification questions, MetaFood3d held-out, single items, CPU only

Written 2026-11-30 on branch `nov-checkpoint`, committed BEFORE any arm was scored. Spec: `results/user_hints/DESIGN.md` section 7 and 11. Code: `pipeline/eval/user_hints/e1.py` (committed with this file; everything under its `FROZEN` banner is the protocol, fixed with this commit; later edits may fix bugs only and must be listed in E1_RESULTS.md as deviations). v5 and v6 are not used. No cluster, no GPU, no pipeline change.

Only checks run before this commit: the data loads, and H0 under MASS_BUDGET conventions reproduces that document (code check, not an E1 result):

| set | n | mass median APE % | kcal median APE % (n) | MASS_BUDGET.md |
|---|---|---|---|---|
| all non-bowl | 290 | 19.9 | 29.7 (284) | `after` table: 19.9 / 29.7 (s.3, s.6) |
| mixed 147 split (MASS_BUDGET "held-out") | 147 | 21.5 | 29.3 (143) | s.6: 21.5 / 29.3 |
| E1 split (category held-out) | 151 | 19.6 | 28.9 (149) | new split |

The briefing quoted "21.1 mass, ~34.6 kcal". 21.1 / 31.9 are the HEAD-table ("before") all-290 numbers of MASS_BUDGET s.2-3 (reproduced from `results/error_budget/mass/rows_before.csv`: 21.1 / 31.9). 34.6 is NOT in MASS_BUDGET.md: it is the median kcal APE of the full end-to-end B-orbit run (predicted masks and names, an older code state; `results/metafood3d/e2e/README.md` line 45). It is a different pipeline run and cannot be reproduced from stored F volumes. E1's H0 is "stored F volume x stored VLM name x the current table" = `rows_after.csv`, which is what the current default produces; the test file asserts that bit for bit.

## 1. Split

The category-level held-out half by the repo's own rule (`eval/mf3d_geom_select.py`, `eval/mf3d_naming_report.py`): categories (bowl pooled, lower-cased base name) sorted alphabetically, odd index = held-out; non-bowl objects only. **n = 151 objects in 52 categories**, listed in `results/user_hints/e1_heldout_keys.txt` (one key per line; keys contain spaces).

This differs from DESIGN.md, which says n = 147. 147 is MASS_BUDGET's "held-out", a DIFFERENT split (watertight objects by `heldout_keys.txt`, the rest by md5 parity of the key), under which 77 categories appear in both halves and only 78 objects overlap with the category split. The category split is the one the VLM namer was selected on (dev = even categories) and is a true held-out at category level, so it is primary. The 147 mixed split is a sensitivity row (`e1_sensitivity_keys_massbudget147.txt`) because H0 reproduces MASS_BUDGET numbers there. 5 simulator seeds per object are stacked; the bootstrap cluster is the object.

## 2. Arms (all paired on the same object and the same simulated answers; H0 is the VLM name path)

Single item per scan, volume = the stored F carved volume (pipeline volume); mass and nutrition are recomputed with the pipeline's own calls (`mass_for` = `density_table.estimate_mass`, `nutrition.local_per100g`, `generic_per100g`), as `main.recompute` does. A name in `naming.GENERIC` is treated as an unnamed item ("food", generic nutrition), as the main path does.

| Arm | Definition |
|---|---|
| H0 | stored Qwen3-VL-8B crop-vote name, no user input. Also = policy "never ask" |
| ORACLE | the sheet category string (ceiling for names, = H0o) |
| H1 | the simulated user types the name (noise below). Omitted answer = VLM name kept. One question asked |
| H3 | **DROPPED**: MetaFood3D has no ingredient ground truth (`gt.json` has category, food_type, fndds code, weight, volume, kcal, macros only; the `ingredients` field in the names files is the VLM's own output). No ingredient simulator can be built without inventing GT |
| H4 | VLM name plus a portion word (noisy household-unit mass, blended with volume x density mass in log space, weights below). One question asked |
| P-all | ask every question (3) |
| P-unc-B1/2/3 | ask-when-uncertain at budget B: repeatedly ask the remaining question with the highest ask score (below); may stop early; asked questions counted exactly |
| P-rand-B1/2/3 | a uniformly random subset of B of the 3 question types (seeded per object and seed) |
| P-hind-B1/2/3 | hindsight oracle upper bound: over all subsets of at most B questions with the SAME simulated answers, the one with the lowest kcal APE for that object (selection on the outcome, so optimistic by construction; not an achievable policy) |
| Q-confirm / Q-name / Q-portion | each question alone (the per-question-type value table) |

Question types (single item). **confirm**: "is this X?" about the VLM name; the user answers yes if the name shares a token with the category (`mf3d_e2e_report.toks`, the repo's synonym-aware matcher); "no" sets the item to unnamed ("food", generic density and nutrition, as the pipeline does when a name is not confirmed); "don't know" (10 %) changes nothing; not applicable once the user typed a name. **name**: free-typed name (= H1 channel). **portion**: = H4 channel. Dropped for lack of data or mechanism: ingredients (no GT), count (always 1 on MF3D), top-k pick (the stored namer output has no alternatives, only the top name and its vote share). Consequence: only 3 question types exist, so every policy with B = 3 asks the same set; P-all = P-rand-B3, and P-unc-B3 differs only if it stops early. The curves can differ only at B = 1 and 2 (and in hindsight).

Ask score of question q (all inputs from stored VLM output, never GT): P(wrong) x kcal share (1 for a single item) x reach. P(wrong) = 1 - vote share of the top name; = 1 if the VLM name is generic or empty; at least 0.7 if the name's density match is a kind/global fallback (`mass_confidence` <= 0.35). Reach: name 1.0 (1.0 after a "no"), confirm 0.5, portion flat 0.4 (portion always has some value, mass uncertainty is never zero); name and confirm score 0 once the user typed or confirmed the name. Constants frozen in `Q_SCORE`; none of them is calibrated on the held-out half (DESIGN 8.1 suggested calibrating P(wrong); not done here, to avoid fitting on the held-out).

## 3. Simulator (assumed, no dataset of real hints exists; all rates are ASSUMPTIONS)

Master seed 20261130; one `numpy.random.default_rng([seed, crc32(key), channel, seed_idx])` per (object, channel, seed_idx); seed_idx 0..4. Primary profile MED; LOW = every rate and the portion sigma x 0.5, HIGH = x 1.5 (sensitivity, reported for H1, H4, P-all, P-unc-B1-3 only for kcal).

- Name (MED): omit 0.10, generic word 0.25, natural variant ("synonym") 0.20, wrong item of the same coarse class 0.05, exact oracle string 0.40. The generic and variant words and coarse classes are a hand table (`NAMES`) written once for all 101 oracle names without opening the density table or nutrition aliases. "Generic" words that are in `naming.GENERIC` ("fruit", "vegetable", "meat", "dessert", "snack", "meal", "grain", "protein") price as unnamed; others ("chicken", "pasta", "bread", "fish", "seafood", "sauce") price as typed. Some "variants" are only plural/phrase forms (onions, tomatoes), so the variant channel is milder than a true synonym channel. The per-item omission-by-mass-share rule of DESIGN 3 does not apply to single items.
- Portion (MED): hint = exp(ln 150 + 0.8 (ln w - ln 150) + N(0, 0.34)) with w the true weight, snapped (in log space) to a household-unit grid {10, 15, 20, 30, 45, 60, 85, 110, 140, 170, 200, 250, 300, 400, 500, 650, 800} g; "don't know" 0.20. Blend: ln m = 0.58 ln hint + 0.42 ln m_pipeline (weights from sigma_hint 0.34 and sigma_pipeline 0.40; the system does not know the profile). The hint is a noisy copy of the GT mass, so every portion-arm mass or kcal gain is partly circular; the portion arms are a "hint noise versus benefit" statement, not evidence of a realistic gain.
- Confirm: "don't know" 0.10.
No tuning on results; no rate was chosen after seeing any arm score.

## 4. Endpoints

| | Definition |
|---|---|
| **Primary** | per-object kcal APE, H1 (MED) minus H0, difference of medians, paired. kcal = mass x per-100 g (main-path convention: `local_per100g`, then FNDDS lexical match, `generic_per100g` for unnamed). **Label: food-entry retrieval accuracy.** MF3D kcal GT = weight x FNDDS per-100 g of the dataset's own `fndds` code (282 of 288 resolvable objects within 2 %, DESIGN 10.4), and the pipeline's offline FNDDS table is the same table, so this measures whether the pipeline picked the dataset's own food entry, not true calories |
| Secondary | mass APE at pipeline volume; density APE at ORACLE volume (non-circular for name arms; = |mass(V_gt, name) / w - 1| since density x V_gt is the mass; circular for portion arms and flagged); FNDDS-code top-1 retrieval (`fndds_per100g(name).food_code` equals the object's `fndds`, over objects whose code is in the local table; unnamed = miss); name-match rate; mean questions asked |
| Exploratory | everything else: LOW/HIGH, strata by H0 name correct vs wrong, per-question value, hindsight, 147-split sensitivity. One primary only (no multiplicity correction needed for it) |
| Also reported | H0-vs-ORACLE paired kcal gap and CI first (DESIGN 7 step 2 power/gate): if that gap's CI includes 0, the conclusion is "names cannot matter here"; arms are still run and reported |

## 5. Statistics

Reuse, not reimplement: `eval.synthstack_report.boot(sc, a, b, n=10000, seed=0)` for paired differences of medians (percentile 2.5 / 97.5, resampling clusters; cluster = object, 5 seed rows each), `eval.honest_metric.boot_median(vals, clusters, 10000, 0)` for the CI of one median, `eval.synthstack_report.N_BOOT`. Diffs are arm minus H0, negative = better. Kcal APE is |kcal_est / kcal_gt - 1| x 100 with no cap; mass APE likewise. Failure counts use +-5 points of kcal APE.

## 6. Pre-registered expectation (DESIGN s.0, written before running)

H1 gives a small median mass gain (<= 2 pt) and a larger kcal and tail gain (3-6 pt kcal median); H4 is not better than H0 on mass at the MED noise level; ask-when-uncertain beats random at B = 1; hindsight B = 1 beats both. If the data contradict this, it is reported as such.

## 7. Contamination declaration (checked in `results/`, `git log`, `data/density/sources.md`, `density_table.py`, `nutrition.py`)

The held-out keys are NOT pristine for the pipeline pieces E1 uses (H0 and oracle volume x table are what they are; hints only change the name, so these matter for how realistic H0 is, and for a possible lookup advantage in oracle-like arms):

1. **Density table (`data/density/bulk_density.csv`, `density_table.py`).** `sources.md`: density_v2 (2026-11-10) rows/synonyms "chosen on the MF3D dev categories only", but several synonyms name objects that occur in the dev or held-out half of the category split (tomato slice, mac, corn stick, gyoza, pork rib, nachos, cabbage). The mass_budget edits (2026-11-11: brownie, banana bread, pie, quiche, fish cake, hash brown, cookie, quesadilla) were found "by inspecting MF3D objects", i.e. chosen while looking at all 290 objects, including held-out ones: category-split held-out categories that match are brownies, cookies, hashbrown, crab cake (fish cake), quickbread (banana bread), cake (value 0.50 -> 0.415, chosen on dev categories but the same category is held-out), muffin, french_fry (synonym moves). Values are all from independent sources (USDA, FAO, FSANZ), none is an MF3D measurement. `BULK_KIND_SCALE["solid"] = 0.87` was fitted on all categories' median d_true / d_used (both halves) and re-checked on both. MASS_BUDGET s.6 states the "after" gain was on the dev half. Direction of bias: H0 and oracle are slightly flattered.
2. **Naming (`naming.py`, prompt, vote).** The crop-vote configuration was chosen by mean dev score; held-out naming scores were read alongside (`naming_v2/README.md`), and diagnosis sheets looked at 20 random orbit misses from all categories. The stored VLM names are from an older code state (MASS_BUDGET s.7). Prompts were not otherwise tuned on a specific held-out key (UNVERIFIED line by line; not claimed).
3. **Synonyms / FNDDS matching (`nutrition.py`).** `_FNDDS_ALIASES` contains MF3D-shaped entries (quesedilla [a folder-name typo], mac, frankfurter, hashbrown, tofu, doughnut, ...), `_SHAPE_WORDS` includes "slice" ("tomato slice"). Not separated into dev and held-out. `eval/mf3d_e2e_report.SYN/PHRASES` (the name scorer used here for confirm/name-match) was built the same way: it merges hyponyms of MF3D category names ("hash brown" ~ "hashbrown", spaghetti ~ pasta, dumpling ~ gyoza), which flatters name-match but is applied to both H0 and hint arms identically. The `kcal_tail_v1` null result tried alias changes on dev names and reverted them.
4. **Overlap in developer output.** The robustness audit (`results/robustness/AUDIT.md` s.2.1) reports that held-out MF3D keys appear in about 100 developer output dirs, and that 35 of 72 watertight categories flip sides between the 104-category and 72-category splits used in different experiments; MF3D dev/test split is inconsistent across experiments. The simulator NAME table and rates were written for this study and are not derived from any of those outputs; the name table covers dev and held-out names alike.
5. **Net:** E1 is exploratory-on-a-contaminated-half for H0 and oracle, but its paired contrasts between hint arms and H0 use the same pipeline pieces on both sides, so contamination mostly biases levels (absolute APE) not the paired differences. MF3D kcal GT is itself the FNDDS lookup (see s.4), so the table and the GT share a source: kcal differences measure food-entry retrieval.

## 8. Not covered (written in advance)

Single items only; no segmentation or count effect (needs plated scenes; plated dev is a separate E2 under DESIGN.md); the nutrient database is the GT's own source (circular kcal); every noise rate is assumed; the user is simulated, not real; ingredients and top-k questions not studied; human cost is counted in questions, not seconds.
