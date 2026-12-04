# An agentic calorie system for plated meals: what the evidence allows, a design, and how to test it

Track MAIN/agentdesign, 2026-12-04. A design study: nothing was built or run, no model or API was called, nothing under `results/confirm/` was read. Plates only. Numbers are computed from saved rows by `pipeline/tools/agentdesign_analysis.py` (outputs in `results/agentdesign/`) or quoted with their source (corrected values where a document was withdrawn); numbers pooled with bowls or from single-object studies are marked "pooled" and are context. **The 95-scene validation table (`docs/VAL_DEV_TABLE.md`) does not exist yet, so all development numbers use the 21 development plates (66 items, 25 foods; they helped choose FROZEN-1's parts, so they flatter it) and every interval is wide;** the script's `ladder --kcal-inputs results/frozen/val/kcal_inputs.csv` redoes section 1 on it.

Terms. APE = absolute percentage error; per-plate = error of the plate total, median over plates; signed = 100 (predicted - true) / true; price-equivalent name = kcal per gram and density within 15 % of the true name's; kind = how a volume becomes mass (single item, pieces, pile, puree); oracle = an input replaced by the truth. FROZEN-1 = the frozen automatic plate chain (low ring: 8 extra frames at 20 degrees elevation; SAM 3 masks; SigLIP 2 shortlist with MiniCPM-V chooser, "A5"; heat-map name assignment, "A1"; shipped volume and table pricing); BASE = the shipped chain; "shipped sensing" = exported poses with their drift plus simulated noisy depth. Truth is the MetaFood3D sheet: real weighings, but its kcal per 100 g is the FNDDS row our table uses (circular, optimistic).

## 1. Where the calorie error is now

**Conclusion.** The frozen chain's per-plate error is 21.8 % (21 plates), almost all spread rather than bias, and mostly from names: with true names and counts the same instances give 9.4 %, with true volume as well 4.5 %. From true names, volume is the largest remaining part (alone 9.4, density alone 3.3, kcal per gram alone 2.9; 16 plates). Name-to-item assignment is no longer a loss (1 of 66 items).

Table 1. Per-plate kcal error, FROZEN-1 with the low-ring capture; scene-clustered bootstrap, 10 000 draws (`ladder_dev21.md`). The 16-plate rows use the plates whose items all have a table row (kcal per gram re-derivable); with true names and all three errors in, they give 11.5 [5.7, 21.9], mean 15.1.

| state | median APE % [95 % CI] | signed median % [CI] | mean APE % | signed mean / SD % |
|---|---|---|---|---|
| FROZEN-1 as built | 21.8 [5.7, 31.5] | -2.9 [-21.8, +1.5] | 20.2 | -6.5 / 25.7 |
| + true names and counts (A1 then assigns 66 of 66 right) | 9.4 [5.7, 16.7] | +0.3 [-8.0, +5.7] | 13.4 | +0.4 / 17.2 |
| + true volume | 4.5 [3.4, 10.0] | +0.3 [-4.1, +3.9] | 8.9 | +0.9 / 12.3 |
| 16 plates, true names, only the volume error left | 9.4 [2.7, 13.7] | -1.6 [-10.1, +3.6] | 9.9 | |
| 16 plates, true names, only the density error left | 3.3 [2.3, 11.0] | -0.8 [-3.7, +2.3] | 6.9 | |
| 16 plates, true names, only the kcal-per-gram error left | 2.9 [1.7, 11.6] | +1.5 [-1.5, +6.7] | 5.6 | |
| shipped chain BASE, stock capture | 32.0 [18.6, 66.7] | -31.9 [-43.9, +4.9] | 39.0 | |

Bias versus spread. For FROZEN-1 bias is 6 % of the mean-square error; a global factor fitted on the other 20 plates leaves 20.2 (1.6 points gained), and worsens the true-name state (11.8 against 9.4) and BASE (55.9, bias -32 %). No single rule removes much. From FROZEN-1, true volume alone gives 11.3 [4.2, 21.4], true kcal per mL alone 10.1 [5.7, 15.7].

Names. 39 of 66 items are exact, 47 price-equivalent; of the 27 inexact, 26 lack the true name in the plate's name set, 1 is an assignment error. The 19 price-wrong items cost +36.0 points of item kcal error against the true-name run (median; mean +77.7): gyoza 5, falafel 4, sausages 2, singles; four are right in meaning (potstickers, dumplings) but priced from another row.

Table 2. Mass per item, items whose name has a table row (59 of 66 with true names, 63 with FROZEN-1's; the rest are priced by an LLM fallback whose cache is not in the repository).

| per-item quantity | true names: median APE % [CI]; signed | FROZEN-1 names: median APE % [CI]; signed |
|---|---|---|
| mass as built | 18.2 [11.5, 28.1]; -5.1 | 26.6 [15.7, 31.6]; -9.8 |
| volume error alone | 9.7 [5.8, 14.9]; -0.5 | 9.6 [5.8, 14.0]; -0.2 |
| density error alone (mass / reported volume against true density) | 11.0 [7.6, 16.9]; +1.7 | 17.1 [11.8, 26.5]; -7.6 |
| kcal per gram alone (table against sheet, circular) | 5.1 [0.0, 8.6] | 9.0 [7.4, 11.4] |

Per-plate mass: 16.8 [12.3, 29.4] %, signed -15.3 (19 plates). A wrong name costs most through kcal per gram (17 wrong-name items: density APE 37.8 %, kcal per gram 52.3 %; 46 right-name items: 12.4 %, 8.4 %). The density table's error is mostly between foods (62 % of its squared error, `results/error_budget/MASS_BUDGET.md` 2a), but spread inside a food (CV 31 %) floors any per-name row near 10 %.

## 2. Known not to work (do not repeat)

**Conclusion.** Whenever a model reasoned its way to a number, or a cleverer input replaced a measured one, the result was null or worse; what worked is retrieval-style naming, calibrated confidence and table lookups.

| area | attempt and result | source |
|---|---|---|
| naming | Point-cloud naming 0.8-16 %; more views, votes or size text +0.8 to +2.5 (CIs contain 0); the 8B chooser ignores a list holding the truth (54.9 against 56.6); 26 of 122 items (pooled) missed by every arm; Bayes view fusion gain gone on unseen scenes; Food-R1, plate pass, 32B model, splat renders: no better | `docs/NAME_3D.md`; `docs/CROP_NAMING.md` |
| LLM agent | GPT-class agent over retrieved candidates: names +9.9 points, kcal/100 g median 10.5 -> 5.1, but per-item kcal +4.6 [-5.6, +14.2]; 37 density adjustments, 17 closer, 19 further; kind overrides (43 of 148) worsen mass +5.7 [+1.0, +21.3]; its question trigger found 5 of 36 wrong names | `results/agentic_food/RESULTS.md` |
| LLM agent | LLM composite for names without a strict row: +4.1 [-2.2, +14.0] as registered, -4.7 [-7.8, -0.2] only with true names and volume (pooled); hybrid (pipeline mass x GPT kcal/g) no gain; the registered Claude-agent density experiment was never run (packets only) | `docs/KCAL_PATHS.md`; `agentic_food/HYBRID.md`; `docs/DENSITY_AGENT.md` |
| density | Direct kcal/mL, unit portions, portion prior: +0.4 to +2.1; path disagreement as error flag AUC 0.42; pile scale x1.25 (mean worse); median over density sources 21.9 against the table's 14.6 | KCAL_PATHS; MASS_BUDGET 4; `density_ceilings.md` |
| volume | Pose and depth arms (selected arm -1.8 [-6.4, +0.6], TEST -0.2 [-3.3, +4.6]); GT masks at most -2.0 [-4.5, +1.2] (pooled); SAM prompts -1.6 to +1.2; views beyond the low ring -0.3 [-2.2, +1.2]; heatmap volume, SAM 3, COLMAP poses | `docs/POSE_DEPTH_REFINE.md` 7; KCAL_E2E_BASELINE; `docs/SAM_PROMPTING.md`; `docs/LOW_RING.md` |
| volume | Learned corrections: one global bias (median 14.2) equals the learned model (15.1) on held-out foods; `stack_sam_v2` hurts on renders and real items; per-food correction 11.3 -> 13.0 | `docs/CORRECTION_REFIT.md`; `docs/REAL_CHECK.md`; `volume_where.md` |

## 3. The agentic system

**Conclusion.** The evidence supports an agent that identifies, chooses between table rows and kinds, checks consistency and decides when to ask, with every number made by a tool and FROZEN-1's value kept unless a tool result justifies a change. Measured ceilings: names up to 12.4 points of per-plate error, asking the user up to 11.8, a scale reading 5.6 (mean); density rules under 4.

**Rules.** (1) Every number comes from a tool (table row, measurement, fitted rule); the model never types a density, volume or kcal. (2) The model chooses among enumerated options (a shortlist name or a free-text name the reference tool must resolve, a kind, a row id, "none of these"); the loop is code making schema-constrained single calls, since tool calling for Qwen3-VL is untested (`docs/KCAL_PATHS.md`). (3) Do no harm: FROZEN-1's value stays unless a trigger fires and a tool result is cited. (4) Uncertainty comes from measured error classes and a calibrated name distribution, not from the model's confidence.

### 3.1 Tools

| tool | input -> output | cost per call |
|---|---|---|
| `measure` | item -> volume, height, footprint, fill ratio, hull fullness, piece count and size, thin flag, surface roughness (to add), each with its class interval (shipped sensing: under 40 mL median APE 18.8 %, larger 8.9 %) | none extra (257 s CPU per scan, `docs/FROZEN_CONFIG.md` 8.2) |
| `look_closer` | item, views -> up to 5 crops chosen by visibility from 32 frames, incl. the 8 low-ring side views (value for naming untested) | 0.1 s CPU; a VLM look = 1 call (8B: 0.5-0.8 s) |
| `name_shortlist` | item -> top-k names with calibrated probabilities (SigLIP 2 scores combined over views by Bayes fusion; ECE 0.10 pooled, 0.16 on unseen scenes); true name in the top 10 for 86.4 % of the 66 plate items | 0.1 s GPU |
| `reference_search`, `price` | name -> FNDDS rows and density rows of five sources side by side with provenance, basis, estimate flag (`pipeline/tools/food_ref.py`); portion weights (buildable from a public USDA file) and refuse fractions (no table exists) to add. `price`: name, kind, row ids, measurements -> mass, kcal, kcal per gram by the pipeline's own rules | ms |
| `cross_check` | item -> flags: volume x density against count x piece weight, plausibility ranges, size against the named food; speculative (a similar check had AUC 0.42), on only at AUROC 0.7 | ms |
| `ask_user` | plate -> one multiple-choice question about the item with the largest expected kcal reduction (sum over names of p(name) x \|kcal now - kcal under that name\|); the model only phrases it. Optional input: one total plate mass rescales all masses | user effort (not counted) |

### 3.2 Control flow per plate

0. **Base run (code):** FROZEN-1 with `measure` and `name_shortlist` gives each item a name distribution, measurements, kind, kcal and prices under its top-3 names.
1. **Triage (code):** escalate an item if its expected kcal loss exceeds 5 % of the plate, its name has no strict table row, it is thin or under 40 mL, or its kind is ambiguous; others keep the base value.
2. **Per escalated item (LLM, at most 4 schema-constrained steps):** (a) look closer, choose a name or "none" (free text goes to `reference_search`); (b) choose kind and count; (c) choose density and kcal row ids from the tool output, or for a name without a strict row, weights for a table-built composite; (d) code runs `cross_check`; a flag allows one repeat.
3. **Assembly (code):** per item the name distribution, kind, density interval (source spread, at least the 10 % within-food floor) and kcal-per-gram interval; the plate value is the **expected kcal over these distributions**, not the top name, with an 80 % Monte Carlo interval widened by a conformal factor fitted on development plates (errors within a plate correlate).
4. **Questions (code):** at most 2, one at a time; the answer sets the name; re-price.

Budget: 12 tool steps, 8 model calls, 2 questions per plate; under 15 s of GPU on top of the base run. Output: per item names and kind with probabilities, count, volume, density, kcal per gram, mass, kcal, each with an interval and row ids; per plate expected kcal, interval, the three items driving its width, questions asked, difference from FROZEN-1.

### 3.3 Model class

Today's cluster models suffice (Qwen3-VL-8B, MiniCPM-V 4.6, SigLIP 2). Any model must give structured output, take five images, say "none of these", be deterministic and have no numeric authority. An API model (an owner decision) might use the list better (the 8B used 0.60-0.72 of its recall; the perfect-chooser ceiling below is 8.2 points under FROZEN-1) and call tools reliably, but would not remove the need for tool-made numbers (the GPT studies gained names, lost on numbers); about 0.1-0.2 USD per plate (0.022 USD per item for two calls, `results/agentic_food/RESULTS.md`).

### 3.4 Ceilings from oracle rows

Table 3. Per-plate kcal error with one oracle input (`names_dev21.md`, `density_ceilings.md`). Rows 1-3: base FROZEN-1 (21.8 [5.7, 31.5], mean 20.2; 21 plates; shortlists of ground-truth instances, user answers assumed right). Rows 4-6 act after naming, on 16 plates (base: true names 11.5 [5.7, 21.9], mean 15.1). Volume is not an agent step (Table 1: -4.9). Oracle rows use the truth: ceilings, not estimates.

| component: oracle input | per-plate APE after: median [CI]; mean | gain median / mean | status |
|---|---|---|---|
| 1 name shortlist: true name on the pooled top-10 (86.4 % of items), perfect chooser | 13.6 [5.2, 30.1]; 17.3 | -8.2 / -2.9 | measured |
| 2 all names and counts: true names and counts | 9.4 [5.7, 16.7]; 13.4 | -12.4 / -6.8 | measured |
| 3 ask the user, 2 questions: items chosen with the truth; by "chosen name lowest in the shortlist"; at random | oracle 9.4, mean 12.6; rule 11.7 [5.7, 21.9], mean 14.4; random 17.5, mean 17.7 | oracle -12.4 / -7.6; rule -10.1 / -5.8 | measured; rule picked from four on the same plates; one question: oracle 10.0, no rule beats random |
| 4 kind: best of 7 kinds per item; best kind of the other objects of the food | 10.1, mean 12.6; 7.8 [3.8, 21.3], mean 12.3 | -1.4 / -2.5; -3.7 / -2.8 | small (290 objects: 14.6 -> 8.2; 12.6) |
| 5 density: best source per item; true density; perfect per-name row | 11.7, mean 16.9; 13.2, mean 11.5; 9.6, mean 15.8 | none; mean -3.6; mean +0.7 | at most 3.6 mean points (objects: 14.6 -> 8.9 best source) |
| 6 scale reading (optional input): true total mass; true item masses | 6.0 [3.8, 10.9], mean 9.5; 2.9 [1.7, 11.6], mean 5.6 | mean -5.6; -9.5 | measured |
| 7 count x piece weight: true count, piece kcal = median of the other objects of the food | 20.3 [7.1, 36.8]; 27.3 | worse, +12.2 mean | no ceiling as a replacement |
| 8 kcal per gram; expected-value pricing; cross-checks; look closer for kind and volume | not measurable | | speculative: truth is the table; raw SigLIP weights 30.0 [14.0, 39.0] against 21.8; a calibrated posterior -7.3 [-16.8, +3.4] per scan (pooled, NAME_3D D4) |

Reading. Naming is the only large, measured, reachable ceiling; for 9 of 66 items (14 %: falafel 2, sausages 2, crab cake, tomato, quickbread, cinnamon roll, melons) the true name is not on the list, so only a closer look or a free-text name could help (the six gyoza are on it and lose to synonyms). Two questions capture 76 % of the oracle's mean gain, with an unproven trigger (AUROC 0.75). The reference tool's value is mapping names to rows and kinds (price against exact: 8 of 66 items), not squeezing the density value.

## 4. Volume under 10 %

**Conclusion.** The chain is at 10.0 % [6.3, 15.3] median per-item error (66 items; 50 % within 10 %), so "under 10 %" cannot be shown at this N, and the simulated number will not go much lower without better simulated poses: 11.3 / 7.7 / 4.4 % at shipped, true-pose and clean-depth sensing, and every pose, depth, mask and correction idea tried was null.

Table 4. Per-item volume error after the low ring (T2; GT masks except the last row; `volume_where.md`).

| sensing | median APE % [CI] | within 10 % | above 20 % | median without worst 10 | under 40 mL (n = 32) / larger (n = 34) |
|---|---|---|---|---|---|
| shipped (drifted poses, noisy depth) | 11.3 [6.9, 17.2] | 47 % | 21 | 8.9 | 18.8 / 8.9 |
| true poses, noisy depth | 7.7 [5.9, 10.2] | 61 % | 11 | 6.8 | 10.4 / 6.8 |
| true poses, clean depth | 4.4 [3.3, 5.8] | 86 % | 0 | 3.6 | 5.3 / 3.5 |
| FROZEN-1 chain (SAM masks) | 10.0 [6.3, 15.3] | 50 % | | | |

Where. At shipped sensing the worst 10 items hold 62 % of the squared error: small thin or flat pieces that come out too big (gyoza +27 %, wings +26 %, broccoli +17 %, nuggets +17 %, tomato slices +10 %, one crab cake +46 %), against about 0 with clean depth; the two volume estimators the chain switches between (carving, plane closing) have opposite bias (+10.1 %, -6.5 %). Underside left +7 to +9 %, hidden-volume term -6 to -9 % (`docs/SURFACE_BIAS.md` 2, pooled); the low ring removes most unseeable volume (9.6 -> 4.7 %, ceiling 3.1 %).

Candidate changes (none built), with expected size from existing data:

1. **Stage order (masks before pose refinement, `docs/FAMILY_M.md`, `docs/REAL_MASKS.md`).** Simulation: +0.7 to +1.2 points (worse, CIs contain 0). Real: the one scan whose refinement gain fell under the 0.30 threshold loses 10-13 % in the live order and returns to -0.3 and -1.1 % masks-first; the other moves 1 point. Expected size: 0 where the decision does not flip (0 of 21 simulated scenes), about 10 points where it does (1 of 2 real scans).
2. **Consensus.** Over frame subsets of one scan: at most about 1 point, since subsets share one pose drift (real subset spread about 1 % at 48 or more frames, `docs/REAL_CHECK.md` T3). Over repeated captures: at shipped sensing two captures of one plate make uncorrelated errors on an item (r = 0.01, median difference 22.8 points; true poses r 0.97); variance arithmetic (11.3^2 = 7.7^2 + 8.3^2) gives about 9.1 for three scans, 7.7 at the limit: an estimate, smaller on real data (simulated rotation error is about twice the real, 0.48 [0.26, 0.94]); the real session's three scans per item measure it.
3. **Food-aware handling of unseeable volume.** Expected size 0 or negative: a leave-one-scene-out correction by food moves the median from 11.3 to 13.0 (true poses 7.7 to 10.5), by size class to 12.1; the unseeable residual is small (median 3.1 %, tail near 55 % on 10 items); only a shape prior could remove the tail.

Real scans (4 items; the truth is a quotient): -13.2 to +12.3 % in the live order (median absolute 11.7 %), +11.2, +3.0, -0.3, -1.1 % masks-first (2.1 %). The simulator is pessimistic on poses and optimistic on depth (real iPhone depth: about 5 mm low-frequency error, 2-10 times the simulated presets, `docs/MADIMA23.md`), so 10 % in simulation is no forecast for real plates; the registered real claim is mean bias within +-5 %.

## 5. Evaluation plan

**Conclusion.** Develop on the validation and old development plates with leave-one-food-out, ablate one tool at a time, and decide on a new sealed set of at least 100 plates of unseen foods, pre-registered and hashed like CONFIRM; the real session can test volume, naming and density of whole items, not calories.

**Development, ablations, metrics.** DEV (21 scenes) and VAL (95 scenes, 381 items) only; thresholds, prompts and triggers are tuned there and frozen with a hash before the test set exists. VAL has five foods (falafel, kiwi, tomato, crab cake, yeast bread): use leave-one-family-out. Ablations against FROZEN-1: remove one tool at a time (look closer, row choice, kind decision, cross-checks, expected-value pricing, triage, questions) and feed one tool its oracle, to compare with Table 3. Primary: per-plate kcal APE (median, mean) and signed bias, paired, scene-clustered bootstrap. Secondary: per-item mass APE (real weights); naming (exact, price-equivalent, name-set misses, assignment errors); per-item volume (must not move); coverage of the 80 % interval (70-90 %); harm rate (plates worse by over 5 points); calls, seconds.

**Against overfitting to the simulator's food sheet.** (1) Report kcal against the sheet and against a truth with kcal per gram from another nutrient release (the FNDDS 2024 release differs from the sheet's by over 1 % on 17 % of rows, `data/fndds/sources.md`); mass error is the non-circular headline for density. (2) No table row, synonym, threshold or trigger is chosen after looking at the sheet's weights for that food (the density_v2 rows were); log every edit. (3) Hide the true food's table rows for half the items, imitating foods the table lacks. (4) Report seen and fresh foods apart; the claim rests on fresh ones.

**The test.** A new sealed plate set, pre-registered before generation finishes and hashed at sealing like CONFIRM, the sealed FROZEN-1 test (`docs/CONFIRM_PREREG.md`); fresh scene seeds; foods from the 75 pool-v2 categories minus those in DEV and VAL (about 30). On DEV the paired per-plate difference between FROZEN-1 and true names has SD 17 points (conservative; `ladder_dev21.md`), so 100 plates give a 95 % half-width of 3.4 points, 150 plates 2.7; 92 plates give 80 % power at a true gain of 5 points (255 at 3, 36 at 8). Arms: FROZEN-1, agent without questions (primary), agent with at most 2 questions, ablations. H1: the agent beats FROZEN-1, paired; H2: interval coverage 70-90 %; H3: harm rate under 10 %. Cost per plate: FROZEN-1 257 s CPU and 15-20 s GPU, the agent at most 8 model calls (5-15 s); 107 low-ring captures took 13.0 GPU-hours (`docs/VAL_CAPTURE.md`).

**What the real session can and cannot say** (`docs/REAL_SESSION_PREREG.md`: 12 plates x 2 foods, displacement volume, weighed mass, 3 guided scans per item). It can decide the volume claim; give real mass error, naming rates and measured density (weighed mass over displacement volume) for 24 whole items of 8 or more foods, if the agent is registered as a secondary arm before part-1 scoring starts (amendment A2 guard); measure real between-scan spread. It cannot say anything about calories in the world (kcal truth = table x weighed mass, so a wrong row cancels), piles, crowded plates, bowls, other phones, or effects under 4-5 points on 24 items; the stage-order item (A3) comes first.

## 6. Decisions for the owner

**Conclusion.** Build the code-only layer first on open models; allow at most two questions and an optional scale reading; define success as a paired gain with calibrated intervals, not "under 10 %".

1. **Model class.** Recommend the open models with a code-driven loop, plus one pre-registered API-model arm (cost cap, version pinned) after the open result on VAL: reproducible, free, tool calling untested, and the ceilings do not depend on model size.
2. **Questions and scale.** Allow at most 2 multiple-choice questions per plate, chosen by expected kcal reduction (ceiling 10-12 points, trigger unproven), and one optional total plate mass (ceiling 5.6 mean points); report both separately and keep the automatic arm as the primary result.
3. **Success.** The automatic agent beats FROZEN-1 on per-plate kcal error on the new sealed set, paired, mean-difference CI excluding 0 and at least 3 points; interval coverage 70-90 %; harm rate under 10 %. Do not promise "under 10 %": with true names the development median is 9.4 %, so 10 % needs right names and good volume together; aim for a median of 12 to 15 %. For volume the registered real claim is bias within +-5 %.
4. **Order of building.** (i) Code only, on the FROZEN-1 output: calibrated name distribution, triage, expected-value pricing, interval, question rule (ceilings 6-12 points); (ii) reference tool, kind and row choice by the model, composite for names without a row; (iii) `look_closer`; (iv) cross-checks last, only if one reaches AUROC 0.7. The stage-order fix for real scans is independent and cheap: settle it with amendment A3.
5. **The new test set.** Approve a sealed set of 100-150 fresh-food plates (about 13-18 GPU-hours of capture plus generation), or rely on VAL and the real session; five foods cannot support a claim about new foods.

## Files and gaps

`pipeline/tools/agentdesign_analysis.py` (`selftest` reproduces the headline numbers of `results/frozen/dev/summary.md`); `results/agentdesign/{ladder_dev21,names_dev21,density_ceilings,volume_where}.{md,json}`. Not computed: the 95-plate ladder (table not produced yet); the kcal per gram of the 7 true-name items without a table row (LLM cache not in the repository); look-closer with side views, cross-checks, an LLM tool loop (nothing may be run).