# VLM naming run on Bouchet: wrong-name signals for the clarification layer, and first non-oracle plated naming (design only)

2026-11-30, branch nov-checkpoint. Design only: no code, ssh, job or commit. Nothing was re-run; numbers are copied from the cited files. v5 and v6 are not used anywhere below.

Sources: `results/user_hints/{DESIGN,E1_RESULTS,E1B_RESULTS,E1B_PLAN}.md`, `results/robustness/AUDIT.md` (#3, #10), `results/metafood3d/e2e/runs/naming_v2/README.md`, `pipeline/foodscan/naming.py`, `pipeline/foodscan/main.py` (SETTINGS), `pipeline/eval/user_hints/e1b.py`, `pipeline/eval/mf3d_naming_exp.py`, `scripts/bouchet/{main,mf3d_naming_exp}.sbatch`, `results/sam3_lora/README.md`, `results/seg_upgrade/DEV.md`.

## 0. Goals and what is being fixed

| Goal | Today | Needed from the run |
|---|---|---|
| G1: "is this VLM name wrong?" | Learned P(wrong) from 4 stored signals (vote share, FNDDS margin, density fallback, name is "food"): out-of-fold mean 0.38 on wrong names vs 0.25 on right (E1B s.3). No AUROC was reported. S1/S3 were the worst policies on dev. Where the VLM was wrong, the pick recovers -11.1 vs oracle -24.0 kcal points on held-out (about half, n.s.) | Per-item raw model evidence (samples, logprobs, verifier, image-text score) so a detector can be trained and scored with an AUROC |
| G2: plated naming | Every plated and seg number uses oracle names (AUDIT #3, #10). `run_meal --vlm-names` exists but was never run on plated dev | Non-oracle names for the 174 dev scenes, then per-item mass with VLM names vs oracle names |

Facts that shape the design:

| Fact | Source | Consequence |
|---|---|---|
| Naming = Qwen3-VL-8B via vLLM, `temperature=0`, JSON, 3 tight crops around the 3D food footprint, joint answer + one per view, majority (`vote_items`, `min_frac` 0.5), plus retries for generic words and for empty answers | `naming.py:name_scan`, `run_meal.py:242-245` | Per-view answers and retries are thrown away today; logging them is new code in the harness, not in the model |
| On a plated scene the crop is the whole above-plane footprint, so one answer lists all items; a name is tied to a mask only after SAM | `run_meal.py:245` | Per-item image-text scoring needs masks (plated stage C); before that only scene-level signals exist |
| Names are SAM 3 prompts and the `name_generic` key (`NAME_EVIDENCE` 0.02, `RIVAL_SHARE` 0.15); replay serves only prompts in the dump (oracle names, "food", "single food item", `sauce`, `plate`, ...) | DESIGN s.9, `sam_replay.py` | VLM names that are not string-identical to a dumped prompt need a new SAM dump |
| Stock SAM dump on dev measured 25.3 min = 0.42 GPU-h (LoRA dump 0.41) | `sam3_lora/README.md` | Cost anchor for any re-dump |
| No SigLIP/CLIP code in the pipeline. SigLIP2-L was fine-tuned in the n5k phase 1 (`docs/n5k_preregistration.md`), so weights were downloaded once; cache location not verified (no ssh) | grep, docs | Check `$HF_HOME/hub` on a login node; compute nodes are offline, so a missing model must be fetched there first |
| `main.sbatch` caps vLLM at 0.45 of GPU to leave room for SAM 3; `mf3d_naming_exp.sbatch` uses 0.88, 48 workers, `--max-num-seqs 64`, 4 h limit | sbatch files | Naming-only jobs use the 0.88 recipe; a joint job uses 0.45 |
| Seg candidate (CAND) is not frozen | git log, DEV.md | Plated arms use C1 (stock SAM, "single food item", `merge none`) as the reference; do not tie the naming run to a hybrid |

## 1. Signals logged per item

"New code" = outside the existing harness `eval/mf3d_naming_exp.py` + `naming.py`. Costs are estimates (see s.4; no per-call timing for naming is stored in the repo).

| # | Signal | How it is obtained | Cost per MF3D scan | New code? | Notes and caveats |
|---|---|---|---|---|---|
| 0 | Current name, vote share, FNDDS margin, density fallback, name is "food" | already computed (`e1b.add_signals`, `margin`, `votes`) | 0 | no | The baseline detector's feature set; kept as baseline B0 |
| 1 | Top-k first-name-token logprobs and the full-name sequence logprob (`logprobs=True`, `top_logprobs=20`) | same chat call as today, locate the name tokens inside the JSON, sum their logprobs; top-k at the first name token gives alternative first words | 0 extra calls | yes, about 40 lines: parse token stream, find name span | vLLM default logprobs are pre-processor (raw model), not the schema-masked distribution; confirm with `--logprobs-mode` on a 20-scan pilot. First-token alternatives are only partly whole names |
| 2 | Candidate scoring: logprob of each candidate name as the forced answer (candidates = sampled names + FNDDS top-5 for the VLM name + user-hint style generics) | `prompt_logprobs` on prompt + JSON prefix + candidate; prefix cache makes it one prefill per image | about 8 short calls | yes, about 60 lines | Gives a calibrated-looking distribution over a closed set and a rank for the chosen name; also supplies the top-k question's options with the VLM's own plausibility (E1b found the FNDDS list from the wrong name rarely holds the right food) |
| 3 | Self-consistency over N sampled names (T = 0.7, `n=8`, joint prompt and each of the 3 crops) | one prefill, `n` completions per request | 4 calls x n | small: pass `n` and `temperature`; keep every answer, do not call `vote_items` | Log the raw per-view answers too: gives cross-view and cross-crop agreement and distinct-name count, entropy of the sampled set |
| 4 | Cross-crop / cross-frame agreement (greedy answer of each of the 3 crops vs the joint) | already issued by `vote=True`, only discarded | 0 | small: return `ans` list instead of the vote | Equals today's "votes" at finer resolution |
| 5 | Verifier probe: P("yes") to "Is the food in this image {name}?" per crop, for the chosen name and the top 4 candidates | 1 generated token, `logprobs`, per crop | about 15 short calls | yes, about 30 lines | Free proxy for image-text agreement from the same weights; correlated with signals 1 to 3, so it may add little (to be measured, not assumed) |
| 6 | Image-text similarity: SigLIP2 (or CLIP) cosine between each crop and "a photo of {name}" for the chosen name and candidates; features = chosen-name score, margin to best candidate, rank | CPU or small GPU, text and image towers | about 3 crops x 8 names, negligible | yes: new module, about 50 lines, plus model availability check | Independent model family, so the least correlated with the VLM's own errors. MF3D sim crops are untextured-looking and colour-shifted (`naming_v2` diagnosis), which may hurt it as much as the VLM. On plated scenes a whole-footprint crop vs a name list is weak; per-item crops need masks (stage C) |
| 7 | SAM 3 text-prompt score for the name (`mean_score`, `name_candidates`, rival co-firing) | `segment.name_generic` outputs already carry it | 0 where SAM runs | no code, but needs SAM runs with the VLM's names | Plated only: MF3D e2e uses oracle masks, SAM is not run on MF3D, so this signal cannot train the MF3D detector. Evaluate it on plated as an add-on and as an out-of-domain check; deferred to stage C |
| 8 | Prompt-variant disagreement (the `base`, `specific` prompts' top item vs `crop_vote` name) | 2 extra calls | 2 calls | no: prompts exist in `PROMPTS` | Cheap diversity source; optional |

Raw outputs are stored verbatim (JSON per key with every sampled string, token logprobs, probe logits, candidate scores, SigLIP vectors) so features can be re-derived on CPU without a second GPU job. Feature extraction is CPU and offline.

## 2. Sets and how to keep the evaluation honest

### 2.1 MF3D (single items, 290 non-bowl objects)

| Set | n | Role | Honesty rule |
|---|---|---|---|
| MF3D dev half (139 objects, 49 categories; keys = all minus `e1_heldout_keys.txt`) | 139 | train and select the detector (GroupKFold by category, out-of-fold AUROC); policy re-run first look | Everything chosen here: feature set, regularisation, threshold, policy arm |
| MF3D held-out half (151 objects, 52 categories) | 151 | detector AUROC and policy re-run, **third look** (E1 and E1b already scored it; the pipeline pieces were also looked at with its keys in view, E1 s."Contaminated half") | Raw outputs are produced for all 290 scans in one job but the held-out file is not opened until the dev pick is committed. Score once; refuse a second run (reuse the `heldout_scored.json` guard pattern from E1b) |

Honesty measures for the held-out reuse, to put in the pre-registration:

| Measure | Why it helps |
|---|---|
| Detector parameters and the single threshold are fit on dev only; the held-out sees one frozen model | No tuning on the twice-used half |
| At most one detector config goes to the held-out, chosen by a rule fixed beforehand from at most 6 declared feature sets (B0, +1, +1/2, +3/4, +5, +6, +all) on dev out-of-fold AUROC | Limits selection noise on 139 objects (about 39 wrong names on dev, 51 on held-out; AUROC SE about 0.05) |
| At most 2 policy arms (S1' learned-new, S3' learned-new x EVOI) go to the held-out policy re-run, against S2+F1 as the fixed comparator | The E1b grid of 16 selected partly on noise |
| Held-out result labelled "third look, confirmatory-descriptive, not independent evidence"; CIs reported but no new claim rests only on it | Matches the stance E1B took |
| An independent second domain: the plated dev scenes (s.2.2), where nothing is fitted and the VLM was never trained | The only clean out-of-sample check of the frozen detector locally; NV-3D has no stored names or kcal GT (E1B plan) |
| Wrong-name label = unchanged synonym-aware scorer (`eval/mf3d_naming_report.py`, `PHRASES` incl. hash brown fix), frozen before the run | No label drift between this run and the stored `naming_v2` numbers |
| Detector may not see category, the GT, GT-derived density, or anything keyed on the held-out list | Leakage |

Power note: a +0.10 AUROC gain over the baseline is about 2 SE on one half; the paired difference on dev and held-out pooled is the more informative number, but it mixes in the held-out. Report dev OOF, held-out, plated separately and the pooled paired difference as descriptive.

### 2.2 Plated dev scenes (`results/sam3_lora/splits/dev.txt`, 174 scenes, 552 items)

| Question | Answer |
|---|---|
| Contamination | Dev is asset-contaminated for the adapter (97% trained names, 70 shared meshes; AUDIT 2.1) but naming was never run on it and the VLM is not trained on it; stock SAM is untrained. Naming on dev is therefore clean for the VLM, and the seg arm used (C1, stock) is not the adapter. Dev seg decisions were tuned on dev (combiner, prompt), so plated seg numbers stay "dev, optimistic" per DEV.md |
| Joint with SAM or naming only? | **Naming only first (stage B), then SAM re-dump only if needed (stage C).** Reasons: (1) naming needs no SAM, only the CPU plane fit and crops; (2) the replay can use VLM names whose strings equal a dumped prompt (oracle names, "food", "single food item"); the fraction is measurable offline from stage B output for free; (3) a re-dump costs about 0.4 to 0.7 GPU-h by the stock-dump anchor, so spend it once, with the union of prompts, on the scenes that need it |
| Prompts in the union dump | VLM chosen names + sampled alternatives (frequency >= 2 of 8) + FNDDS top-1 name for each; stock SAM, C1 config; both names-as-prompts and generic prompts in one dump so every arm replays on CPU (same trick as DESIGN s.9 "union dump") |
| Names with SAM at 0.45 share | Only needed if one job does naming + dump together. Do not: run stage B (vLLM 0.88), shut it down, then stage C (SAM only, full GPU). Avoids 0.45-share slowdown and simplifies failure handling |
| Per-item crops for SigLIP and the verifier on plated | Stage C only: after SAM, crop the mask bbox of each item from the best frame, run signals 5 and 6 per item with the item's assigned name. This is the only place the per-item image-text signal exists on plated |

Plated name labels for the detector check: each predicted item gets the GT owner by mask overlap (the harness's own owner assignment, unchanged), then correctness by the synonym-aware scorer against the generator item name. Items with no GT owner (spurious fragments) are labelled "no GT" and excluded from AUROC, reported separately.

## 3. Evaluation

| # | Question | Metric | Sets | Comparator | Decision rule (to be pre-registered) |
|---|---|---|---|---|---|
| E-a | Does the new signal separate wrong from right names? | AUROC for P(wrong), cluster bootstrap by category (MF3D) or scene (plated), 10,000 resamples; also AUPRC at the set's base rate, Brier, ECE, and selective risk (name-error rate among the 30% most confident) | MF3D dev OOF, MF3D held-out (once), plated dev (stage B scene-level, stage C item-level) | B0 = the E1b learned model on stored signals, its AUROC computed first from stored data (it has never been reported) | Success if dev OOF AUROC >= B0 + 0.10 with paired CI excluding 0 AND >= 0.75; the same frozen model on held-out and plated must keep >= B0 + 0.05. Otherwise "no better signal available" is the result |
| E-b | Ablation of each signal family | AUROC drop leaving one family out, on dev only | MF3D dev | all-features model | Descriptive; says whether signal 6 (independent model) adds beyond signals 1 to 5 |
| E-c | Policy re-run with the new P(wrong) | E1b protocol unchanged: same simulator, seeds (5 per object), LOW/MED/HIGH, 4-type menu, F1 fusion, budgets 1 to 3; primary = B = 1, MED, median kcal APE, paired diff of medians vs H0 and vs S2+F1; secondary = wrong-name stratum diff, ask precision/recall for name questions, mean questions | MF3D dev (first), then held-out (once, 2 arms) | S2+F1 pick (dev 29.2, held-out 26.0), E1 S0+F0, hindsight (14.9 dev, 12.6 held-out) | Reported as is. Expect CIs about 10 points wide (E1B); a null at policy level with a clear AUROC gain is a valid, publishable result: the bottleneck moved from "which question" to "what the answer does" |
| E-d | Plated end to end, per-item mass with VLM names vs oracle names | Strict median APE of per-item mass (same metric family as DEV.md, 174 scenes, bootstrap by scene), plus group-sum / dish total, spurious-item rate, item recall and precision of the name list | plated dev, C1 | Oracle names (existing dumps, the `crosscheck_table` row C1: 31.3 strict, 88.2% own-item); arm V-A: VLM names, tier A (masks fixed at the oracle-name replay, rename then recompute, as `main.recompute`; CPU; optimistic for seg); arm V-B: VLM names as prompts through the union dump and replay (stage C) | Primary = V-B minus oracle, paired by scene. V-A is the lower bound on the damage (seg unchanged), V-B includes the SAM coupling (AUDIT #4.3 "per-stage covariance") |
| E-e | Stratify E-d | by item name right / wrong, by item count, by item type; attribute error to name via paired rename test (V-A with the single wrong item restored to its oracle name) | plated dev | | Descriptive: share of V-B vs oracle gap that is name-driven, mass-driven (density) or seg-driven |

Honest limits to carry into the write-up: kcal GT on MF3D is circular (food-entry retrieval, E1 s.what-not); plated mass GT is generator density x volume, a consistency check (AUDIT 4.3); MF3D and plated crops are rendered, so image-text signals are untested on real photos (2 real scans exist, both named correctly).

## 4. GPU-hours (estimates; no naming timing is stored, so they are derived and the first pilot measures them)

Anchors: stock dev SAM dump 0.42 GPU-h measured (`sam3_lora/README.md`); vLLM startup 156 s (`SERVER_E2E.md`); AUDIT's own unmeasured estimate for a plated naming pass was about 1 GPU-h; `mf3d_naming_exp` job budget 4 h at 48 workers.

| Stage | Content | Calls / compute | GPU-h (est., range) | CPU |
|---|---|---|---|---|
| P: pilot | 20 dev MF3D scans, all signals; checks logprob mode under JSON schema, probe format, SigLIP weight availability, measures calls/s | about 800 calls | 0.15 (0.1 to 0.25), mostly vLLM startup | minutes |
| A: MF3D, all 290 scans, signals 0 to 6, boxes reused from `naming_v2/exp` | about 40 calls per scan (4 greedy, 4 x n sampled in one prefill each, 8 scoring, 15 probes, retries), about 12k calls | 0.5 (0.3 to 1.0) | feature build and fits: a few CPU-h |
| B: plated dev naming only, 174 scenes, signals 0 to 5 at scene level | CPU plane fit and crops per scene (same as `run_meal` pre-naming), then about 40 calls per scene, longer outputs | 0.4 (0.25 to 0.8) | plane/crops about 174 scene-runs, array job; replay not needed |
| C: union SAM dump for the scenes that need new prompts, stock SAM, C1 config, SAM-only job | scenes not covered by string-identical prompts (measured from B, expected most of 174) | 0.45 (0.2 to 0.7; scales with the scene count and the 0.42 anchor) | replays: about 4 CPU-h per variant x 2 (V-A is cheaper) = 8 to 12 CPU-h, array |
| C2: per-item crops, signals 5 and 6 on plated items | 552 items x 3 crops, vLLM short calls + SigLIP | 0.15 | small |
| Total | P + A + B + C + C2 | **about 1.7 GPU-h (range 1.0 to 3.2)** | about 15 CPU-h | |

Against the seg track's remaining budget of about 45 h this is about 4% (7% at the top of the range). Wall-clock job limits: request 2 h per stage, per-key resumable output (skip existing files), one job per stage so a failure costs one stage.

Smallest version worth running first:

| Item | Definition |
|---|---|
| Stage | P then A restricted to MF3D, signals 0 to 3 and 5 (all vLLM, no new model weights), with SigLIP signal 6 computed on CPU from stored crops if the weights exist; plated untouched |
| Why this one | It alone decides G1: it produces the AUROC of every signal family on a set with labels, at about 0.65 GPU-h, no SAM and no dump. If no family beats B0 by the pre-registered margin, the plated naming run is still worth doing for G2 but the detector side stops there |
| Not included | Plated stages B, C, C2, the policy re-run on held-out (run only after E-a passes on dev) |
| Cost | about 0.65 GPU-h (0.4 to 1.2) and about 3 CPU-h |
| Follow-on gate | Stage B proceeds regardless (G2 is independent of E-a), run after A so vLLM settings are tested; stage C only after B shows how many scenes need new prompts and which config is current |

## 5. Pre-registration points (commit before the first scored output exists)

| # | Pin down | Value or rule to fix |
|---|---|---|
| 1 | Sets and keys | dev and held-out MF3D key lists (`e1_heldout_keys.txt` hash), plated `dev.txt` hash; v5 and v6 excluded by name; the 9 bowls excluded as before |
| 2 | Run recipe | vLLM model and version, `temperature`, `n`, `top_p`, `top_logprobs`, `max-model-len`, GPU share, prompt strings (`PROMPT_SPECIFIC` and retries), crop recipe (`pick_frames(scan, 3)`, `crop_view`), SigLIP model name and prompt template, probe wording; commit hash of the harness |
| 3 | Labels | Wrong-name definition = synonym-aware `mf3d_naming_report` scorer (MF3D); owner-by-overlap + same scorer (plated); spurious items excluded from AUROC and counted; no label edits after seeing outputs |
| 4 | Feature sets | The 6 declared sets and the one selection rule (highest dev OOF AUROC, ties to the fewer-signals set); model class (L2 logistic regression, fixed C grid chosen by inner CV on dev), no other model class; GroupKFold by category |
| 5 | Baseline | B0 = E1b learned model on stored signals, its dev OOF and held-out AUROC computed and committed **before** any new signal is looked at |
| 6 | Success and failure thresholds | E-a rule above (>= B0 + 0.10 and >= 0.75 on dev OOF; >= B0 + 0.05 frozen on held-out and plated); what a negative result means and that it is reported with equal prominence |
| 7 | Held-out discipline | Held-out features unopened until the frozen model file is committed; one detector config, at most 2 policy arms, scored once; script refuses a rerun; labelled third look |
| 8 | Policy re-run | Same simulator, seeds, noise profiles, menu, F1 fusion, budget 1 primary, comparators S2+F1 and hindsight; policy comparison is secondary to AUROC because CIs are 10 points wide |
| 9 | Plated arms | C1 (stock SAM, "single food item", `merge none`) as the reference config; arms O, V-A, V-B; strict median APE of per-item mass as primary; scene-clustered bootstrap; the union dump prompt rule; V-A flagged as seg-optimistic |
| 10 | Exclusions and failures | What happens on empty VLM output, `naming_failed`, scans with failed plane fit: counted as "name = food", not dropped; rate reported |
| 11 | Compute | GPU-hour cap per stage (P 0.3, A 1.2, B 1.0, C 0.8, C2 0.3; total cap 3.5 h) and the rule that overruns stop and report |
| 12 | Scope statements | MF3D kcal GT circular; plated mass GT is consistency only; image-text signals unvalidated on real photos; simulated user unchanged from E1/E1b and unmeasured; no claim of benefit to a real user |

## 6. Open items for the author

| Item | Why it matters |
|---|---|
| Confirm on a login node that a SigLIP-class model is in `$HF_HOME/hub` (n5k used SigLIP2-L) | If absent it must be downloaded before the job; compute nodes have no internet |
| Decide whether to keep the verifier probe (signal 5) if the pilot shows it correlates above 0.9 with the logprob signal | Saves calls; a pilot output, not a design choice |
| Decide who computes B0's AUROC (CPU, stored data, minutes) | It is the first pre-registered number and costs nothing |
