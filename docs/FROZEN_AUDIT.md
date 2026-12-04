# FROZEN-1 audit: findings before the one sealed run (track MAIN/audit, 2026-12-03 / 04)

Auditor: an agent that wrote none of the audited code or documents (docs/CONFIRM_PREREG.md, docs/FROZEN_CONFIG.md, `pipeline/eval/frozen_{config,run,gpu,a1,score}.py`, `scripts/bouchet/frz_*`). The sealed nightgen2 CONFIRM set was not read, run or opened: only lists, counts and the capture track's documents were used (the capture layout was exercised on the three NON-sealed validation scenes, section 8). Every number below comes from a file named next to it. Job-name prefix `aud_`; GPU use is in section 8.

**Verdict in one paragraph.** The independent recomputation agrees (section 10). The runner has no path through which ground truth enters the automatic arms (section 4). The scorer matched the pre-registration except for the places listed in section 3, one of which (convexity) would have silently emptied sensitivity row S5 on CONFIRM and others of which (seal refusal, row hash, whole-arm-absent, crash vs infrastructure, N, Holm family) would have let the first unblinding start from a state the pre-registration forbids; all are fixed with tests. The orchestration had several quiet-failure classes of the kind the freeze track met on DEV (a one-failure kill switch in the kcal fallback, an exception swallowed into a silent fall-back, error cells re-run silently, time limits too tight for 300 scenes); fixed. **One item is not mine to fix and blocks sealing: the P8 setting** (section 5; decision 1). The rest of section 11 are decisions, none of which blocks.

## 1. Files and commits

| commit | what |
|---|---|
| 50899568 | scorer / runner / orchestration fixes, `eval.frozen_seal` (kit), `frz_seal.sh`, `frz_seal.sbatch`, `frz_confirm.sh`, `audit_recompute.py`, 15 tests |
| e911531b | job-name prefix variable (`JOBPFX`) in `frz_all.sh` |
| b029c02c | family-clustered sensitivity (B2), S9 / S10 paths, `CONFIRM_SEQ`, `LAST_GPU_JOB`, 56 shards, power projection, DEV re-score, appendix B of the pre-registration |
| (final commits listed in section 12) | kcal-stage guard, FROZEN_CONFIG / audit docs, regenerated hash snapshot, rehearsal records |

Tests: `pipeline/tests/test_frozen_audit.py` (19 tests, CPU, synthetic scenes through the real `rm_match` / `samlift_freed` / loader code) plus the existing `test_frozen.py`, `test_frozen_score.py` (27; two of them need `open3d` and run on the cluster env only, they failed locally before and after for that reason).

## 2. Findings, ranked

### Blocker

| # | finding | evidence | status |
|---|---|---|---|
| F1 | **The P8 setting is not the formally frozen one.** `docs/SAM_PROMPTING.md` Addendum 3 froze Ca = P8a o P3fg; the runner, `frozen_config.P8_CFG` and sections 1.2 / 2.1 of the pre-registration say P8a alone. By the planner's rule the formal freeze stands (section 5). | git log of the file (last commit a4af1e50, 2026-12-03 11:49 CST); Addendum 3 text | **OPEN: planner / owner decision 1.** Not built (the brief said report). |
| F2 | **Scorer: convexity was never computed on the CONFIRM metadata path.** `build_rows` computed `convexity_by_gid` only `if not meta.get("items")`, but every CONFIRM run has metadata items (family, fresh, mass_suspect); convexity was then read from the metadata (which has none) = NaN, so S5 convex / concave would be empty. Related: convexity was taken per capture, so a flag that differs between the stock and T2 ground-truth samples would have made the BASE and FROZEN1 subsets of S5 unequal (index error or misalignment). DEV hid both (the DEV metadata carries the table values). | `frozen_score.py` (before 50899568); test `test_convexity_is_computed_from_the_stock_ground_truth_even_when_the_metadata_has_items`, `test_sensitivity_subsets_are_chosen_by_key_once_and_s4_is_scene_level` | fixed |
| F3 | **The one command did not do what 3.7 item 5 / 8.2 steps 4-5 require, and could silently score a partial run.** No seal check in the scorer (the chain's first job verified hashes, nothing re-checked after the run), no `rows.sha256` (the chain cannot hash rows before the scorer that is its last job), an arm whose `runs/` directory was absent was dropped from the scored set without a message (H4 would read NOT TESTED or, worse, an arm of all crash rows would make H4 trivially SUPPORTED), a scene missing from the metadata counted silently as "not mass-suspect". | code; tests `test_seal_problems_and_the_refusal_to_score_a_partial_arm_set`, `test_metadata_join_failures_abort` | fixed (`--seal`, `rows.sha256`, all arms required, metadata completeness and mesh-id join) |
| F4 | **Seal hash scope.** The hashed list (`CODE_FILES`, 4 data files, `foodscan/*.py`) did not contain `synth_learn/rm_match.py`, `rm_features.py`, `eval/surfbias_truth.py` (the scorer's matcher and convexity), `foodscan/hull_excess_model.json` (read at run time), the other files under `data/`, or the two documents; `verify` compared only the paths of the seal and accepted a new unsealed module. | static import closure of the five entry modules: 29 repository files outside the list (section 7) | fixed: whole `pipeline/` tree, `frz_*` scripts, `data/` tree of the deployment; `verify` compares the file SET too |
| F5 | **Wall limits too tight for 300 scenes.** CPU jobs 8 h in arrays of 14, GPU job 4 h. From the DEV timings (stage `fin`: 1340 s per shard for 7.5 cells = 178 s per cell, 1500 cells at N = 300) a shard of 14 needs 5-7 h of 8; the GPU dump stage (13-25 s per scan, 600 scans) 3-3.7 h of 4. A job killed at its limit leaves its cells without a result file = crash rows (re-runnable only as "infrastructure" by 8.4). | `$S/frozen/STATUS.md` wall times (section 6) | fixed: arrays of 56, 12 h CPU, 10 h GPU a, 6 h GPU b, 4 h kcal stage |
| F6 | **kcal fallback kill switch.** `foodscan.kcal_fallback.ask` sets `_DOWN` after ONE failed call (one time-out) and then answers "unreachable" for every later name in the process; the kcal stage runs all nine arms in one process, so every unpriced name of the arms processed after the blip would be priced with the flagged generic median (asymmetric across arms; H5 and every kcal number) with exit status 0 and no message. | `kcal_fallback.py` lines 56-166 | fixed in `frozen_run.stage_price` (flag cleared per name; every item whose answer failed because of the server is counted, the stage exits 3); test |

### Should fix (all fixed)

| # | finding | status |
|---|---|---|
| F7 | An exception in A1 was swallowed (`except Exception: info = {"error": ...}`): the item kept the SAM co-vote name but the cell counted as `ok`, mixing A1 and non-A1 naming inside one arm. Now the cell is an error row (a pipeline failure by 8.4). DEV had 0 such cases (checked on the cluster: 0 `a1.error`, 0 non-A1 items, 0 unanswered A5 instances). | fixed |
| F8 | `frozen_run run` re-ran every error cell whenever the stage was submitted again (pre-registration 8.4: only an infrastructure failure, logged first, is a ground for a re-run); an unreadable / empty result file crashed the whole shard. Now error rows stay, `--retry-errors` is the explicit infrastructure re-run (listed in `<root>/infra_reruns.json`, status `infra_rerun_ok`), an unreadable file counts as not done. | fixed |
| F9 | Monitoring rule 8.2 step 3: the `run` stage printed per-scan totals (kcal, volume) into the Slurm logs. Now status, wall time, number of items and of names only. | fixed |
| F10 | `names8b` wrote an empty-names file with an `error` field when the 8B call failed, which a resumed stage takes for done (the empty-file class of FROZEN_CONFIG 8.5 bug 3). Failures are now written to `names8b_failed/` and the cell stays resumable. The A5 stage prints the number of server errors and unanswered instances and exits 3 when there are any. | fixed |
| F11 | `blind_workdir` copied `meta.json` whole; the generator's `settle_per_body` list has one entry per rigid body (= items + dish), i.e. a count that no code reads but that sat in the "GT-free" view. Filtered. | fixed (`test_blind_workdir_has_no_gt_and_no_physics_bookkeeping`) |
| F12 | Pre-registration items without code: S1 / S2 had to be started by hand per root and joined by hand; S9 and (new) S10 had no path; the extra volume share of M2 was not computed; `infra_rerun_ok` could not be produced; N of 6.4 counted scenes with no scored item; the Holm family shrank to three when NAM8 was absent; S4 was an item subset where the table says scenes; crash share counted any non-`ok` status. | fixed (sections 3, 7, amendments B9, B12) |
| F13 | M1 "the scorer stops" contradicts 8.4 for a run with fewer than 50 lifted food points (no overlap file). Not changed to "stop" (a stop at the first unblinding forces an edit afterwards): settled by amendment B9.1 (crash row "no usable lift"). | amended |

### Notes (no change, or documented)

* Oracle prompts sit in the shared SAM dump `dump/<cap>/<scene>.npz` (needed by the ORN diagnostics; `oracle_names_in_dump` in the dump meta). No automatic arm can use them: the replay raises `KeyError` for a prompt it was not asked for and `build_p8_dump` copies only the wanted prompts; nothing reads the meta key (grep). Structural isolation (a separate oracle dump file) would be cleaner; it was not built (risk after the DEV run for no behavioural gain). The variant roots run without any oracle prompt (`ARMSET=variant` sets `NOORACLE=1`).
* The plated-stack gate (section 4.3): the shipped auto gate would have left the single-item path on for 2 of 21 DEV stock scans and 1 of 21 T2 scans.
* The 8B namer differs between the two captures of one scene (DEV s902004: four names on the stock scan, one on T2), so C2 (CAP - BASE) contains naming noise as well as the capture; inherent in "BASE = shipped pipeline on each capture".
* Counts for NAM8 are 1 for every name (amendment B3).
* The vLLM port is `8000 + (JOBID + RANDOM) % 500`: two jobs on one node can collide (a start failure is then loud: the job exits 1 before any cell and the stage is re-run by the infrastructure rule).
* `frz_hash` (model weights) was run at DEV time only; the seal records the repository copy `results/frozen/model_hashes.txt`. Re-running `scripts/bouchet/frz_hash.sbatch` and diffing at sealing is recommended (decision 8).
* The 63-quantity DEV result tables in FROZEN_CONFIG 8.2 are unchanged by every fix below (section 3).

## 3. Scorer against section 3 of the pre-registration, item by item

(`frozen_score.py` after the audit; "ok" = read and, where marked T, tested on synthetic scenes; DEV re-score: no item row and no scene row changed, `results/frozen/audit/dev_rescore` against `results/frozen/dev`: 594 / 594 item rows and 189 / 189 scene rows equal to 1e-9; the summary differs only by new fields.)

| item | requirement | verdict |
|---|---|---|
| M0 | scored GT items = `gt_rows`; identical in stock and T2 `gt.json` (assert, before any statistic) | ok (T) |
| M1 | two-stage matching, geometry only, same for every arm; no overlap file = stop | ok except the stop: crash row "no usable lift" (amendment B9.1) |
| M2 | missed = 100 / 0 / wrong / kcal 0 in every denominator; extras not rows, counted in extras per scene, **the extra volume share**, totals | share was missing: added (`extra_vol_share`) (T) |
| M3 | one row per GT item, overlap pick, fragments absorbed | ok (T); `hm_strict_diff_items` = 0 in 189 / 189 DEV cells |
| M4 | `volume_pipeline_ml` else `volume_ml` | ok (T) |
| M5, M6 | strict APE; signed; headline median over found items, secondary over all | ok (recomputed independently from rows) |
| M7 | per-scan volume APE with extras and fragments, failed run 100 | ok (T) |
| M8 | convexity from `ItemTruth.pts`, cut 0.8411 fixed | **bug F2** (fixed): once per item from the stock scan, assert equal to the DEV table on all 66 items (passes) |
| M9 | RNRI exact / price, found-only accuracy | ok |
| M10 | per-plate kcal, kcal population = kcal_ok and not any_mass_suspect, shared fallback cache | ok; a scene missing from the metadata now aborts instead of counting as not-suspect |
| 3.5 | scene-clustered percentile bootstrap, B = 10 000, `default_rng(0)` per statistic, difference of medians, p formula | ok: re-implemented from the text and equal to 1e-9 (section 10) |
| 3.6 | absolute quantities | ok |
| 3.7 | read the list; absent run file = crash row; `scene_record`; CSVs before statistics; refuse unless the row hash matches; no metric on assertion failure; unit tests | absent file ok (T); refusal and row hash were missing (F3); tests extended |
| 3.8 | published rows; status `infra_rerun_ok` | status could not be produced: added |
| 4.1 | H1 estimand; H2, H3a, H4, H5 rules; H3b | ok |
| 4.2 | one Holm family of four | was three when NAM8 absent: fixed (p = 1 for an untested one) (T) |
| 6.4 | N = scenes with at least one scored item | counted all scenes: fixed (T) |
| 7.1 to 7.4 | labels, harm criteria 1-6, ship rule, "FROZEN-1 only by the first row" | ok; crash share now counts only `pipeline_failure` (T) |
| 5 | S3 to S8 subsets | S4 was item-level (table: scenes): fixed; subsets now chosen by BASE keys and applied to every arm (T); S1 / S2 / S9 wired (`variants`, `s9`, `frz_confirm.sh`) |

Added by amendment (not in the original text): family-clustered sensitivity (B2), S10 (B12).

## 4. Leakage and validity of the runner

**Where ground truth or scene metadata can enter an automatic arm, traced.** Entry points checked in `frozen_run`, `frozen_gpu`, `frozen_a1` and everything they import that touches a scan directory:

1. `blind_workdir` links `rgb`, `depth`, `conf`, `smooth_depth`, `depth_hr` and copies `frames.jsonl` (exported, drifted poses) and `meta.json` (now without `settle_*`); no `gt.json`, no `gt/`, no masks. `foodscan.main.run` reads from that view only (`meta.json`: `scanMode`, `trackingFailure`, `poseSource`, `consentGpt`, `gptAssist`; nothing else).
2. A1 and the A5 bundle receive the ORIGINAL scan directory (`frozen_a1.build_field`, `name3d_prep.build_scene3d(override=...)`) but read it only through `foodscan.loader.Scan` (meta, frames, rgb, depth, conf) and `rgb/*.jpg`; `heat_field.gt_labels` (the one function that reads `gt/points.npz` / `gt.json`) is reached only with `--gtlab`, never from `frozen_a1`; `heat_name.solve` / `evidence_matrix` do not touch `SceneData.gt`.
3. `gt/masks/instances.json` is read in exactly three places: `stage_dump` (the oracle prompts of the ORN diagnostics, switch `--no-oracle`, ON by default and OFF for the variant roots), `oracle_name_list` (ORN arms) and `run_gt` (GTM arms). The default of `stage_dump` is an oracle ON; this is the only default that touches GT inside a stage that automatic arms also use (note in section 2). Whether it can influence an automatic arm: the replay serves only requested prompts (`KeyError` otherwise), `build_p8_dump` keeps `sam_prompts(names)` only, and no code reads `oracle_names_in_dump`.
4. Manifest item counts, family flags and `mass_suspect` are read only by the scorer's metadata join.
5. GT poses: the runner uses `frames.jsonl` `transform` = the exported pose; GT poses exist only in `gt.json` / specs.
6. The scorer reads `gt.json`, `gt/points.npz`, `gt/underside.npz` (matching, truth, convexity) and nothing else.
7. Vocabulary V1 (`vocab.json["table"]`, 2404 names, file dated 2026-12-03 00:49 EST, before the nightgen2 plan) is a name table; the file also holds an `oracle` key that A5 does not read (`frozen_gpu.stage_a5_embed` reads `["table"]`).

**Switches off by default and in the one command.** `NOORACLE` is not a switch of the automatic arms; the automatic arms never take an `oracle` argument (`run_frozen(..., oracle=False)` is set only by chain `oracle_names`, i.e. the ORN arms). The one command runs the diagnostics in the same chain by design (labelled in every table, 2.1).

**Arms differ only in the intended components** (read from `ARM_SPEC` and `run_arm`): BASE vs CAP: the capture only (the 8B namer sees each capture's own crops, so its name set can differ; inherent). BASE vs SEG: segmentation prompts and names only (both stock, both `_run_main` with `learned_correction` None, plated stack on). FROZEN1 vs NAM8: `names, counts` only (same dump A, same P8a code, same A1, same re-pricing; DEV: FROZEN1 and NAM8 have identical volumes to the last digit). The name items passed to the shipped path carry only `name` for SEG / FROZEN1 / NAM8 and the full 8B item for BASE / CAP; `run_meal` reads only `name` from them (`names = [i["name"] ...]`).

**Plated stack forced on vs the shipped gate (DEV, 21 plate scenes; job aud_gate).** The simulated scans have no `scanMode`, so the gate decides by names: stock scans s902024 and s902048 (the namer returned only "sweet potato") and the T2 scan of s902004 ("fried chicken", against four names on its stock scan) would have run the single-item path: 2 / 21 for BASE, 1 / 21 for CAP; SEG, FROZEN1, NAM8 get their prompts from A5 (not affected). Forced on is the app's behaviour (`scanMode plated`). The effect on BASE / CAP was not measured (it needs a second SAM 3 pass); it is confined to these three cells.

**Quiet failures looked for.** Silently dropped scenes: the scorer iterates the whole list, an absent run file is a crash row (T). Dropped items: one row per scored GT item (T). Oracle fallback: none found. Caching across arms: the A1 cloud cache `cache/<cap>/<scene>.npz` is keyed by capture and is arm independent (depth-only refinement, no masks); the kcal cache is shared by design; every stage skips on the existence of its own output file; a stale output of another root is impossible (roots are separate directories, `RUN_MARKER` is created atomically). Seeds: `default_rng(0)` in ICP and matching, `OMP_NUM_THREADS = 1`; FROZEN1 / NAM8 / ORN_T2 agree to the last digit on DEV, i.e. the chain is deterministic. Empty output taken for done: found in `names8b` and in the A5 server-error path (F10), fixed; `a5-embed` writes nothing when empty (existing guard); `run` treats an unreadable file as not done (F8).

## 5. The deviations of FROZEN_CONFIG section 4, and the P8a ruling

**Ruling on "P8a alone instead of the formal freeze P8a + P3fg".** Rule: the formally frozen setting stands unless `docs/SAM_PROMPTING.md` itself, in text committed before 2026-12-03 20:00 CST, designates P8a alone as the setting to adopt. History of the file (git log): 00:32, 09:39, 10:42, 11:09 (the freeze), 11:49 CST (results and recommendation); nothing after 20:00. What the text says:

* Addendum 3 (f015e864, 11:09): "Ca = P8a o P3fg is the FROZEN configuration"; "P8a alone is therefore ALSO run once on TEST as a pre-declared single arm (not a new selection)".
* Results (a4af1e50, 11:49): the arm table marks P3 / P3fg and P8a / P8b / P8c all "adopted" (winners of the adoption rule); "Recommended dump configuration" 1. "P8b/P8a (top-k name detections), CPU only ... (k = the name's count, or simply 1: DEV 82.0 % vs 83.6 %, no oracle count needed)", 2. "Optional, weaker: P3fg exemplar refinement before P8 (...) its naming gain on top of P8a is not significant (+0.8 pp DEV, 0 on TEST), its mIoU gain is (TEST +0.018 [+0.004, +0.032] vs +0.006 n.s. for P8a alone)", 3. not recommended: the rest.

That is a recommendation in which the P8 family is first and P3fg is optional and "weaker"; it offers P8b as an equal alternative to P8a and never says "adopt P8a alone". **The formal freeze stands.** FROZEN_CONFIG deviation 1 ("the doc itself recommends P8a alone") overstates the text.

**What has to change in the runner if the formal freeze is implemented** (not built; estimated):
1. A GPU stage `p3fg` (in `frz_gpu.sbatch` MODE=b after `dumpb`) per (scan, name set): full-frame SAM 3 sessions of `eval.sp2_dump` (`refine` with `pick_exemplars` / `Sam.session`, two rounds, positive box = the most confident instance of the name, up to three negative boxes of touching other names, then `union_generic` / `_merge_names` to rebuild the generic key). `sp2_dump.run_scene` is coupled to ground truth (names from `gt/masks/instances.json`, `prompts_for(sd)`): the stage has to be rewritten around the name list, reusing only the pure functions.
2. The name set differs per arm family, so the stage runs once per set: A5 names (SEG at T0, FROZEN1 at T2), the 8B names (NAM8), the oracle names (ORN_T0 / T2); `build_p8_dump` must read the refined detections instead of the raw ones and take the refined generic key; ORN would otherwise not be "the FROZEN1 chain with oracle names".
3. Cost: 17 s per scene per name set (TEST measurement, docs/SAM_PROMPTING.md): about 900 scan-sets (A5: 600, NAM8: 300) = 4.3 GPU-h plus 600 for ORN = 2.8 GPU-h in the main root, plus 300 per variant root (FROZEN1 only) = 1.4 GPU-h each: about 7 GPU-h (10 with ORN) on top of about 10 GPU-h.
4. Re-run the DEV dry run (all SEG / FROZEN1 / NAM8 / ORN arms; about 0.3 GPU-h), refresh `results/frozen/dev`, gates, the hash snapshot, FROZEN_CONFIG 1.2 / 2 / 4, and the pre-registration rows 1.2.3, 2.1 and the threat 3; then rehearse again.

**Recommendation** (decision 1): see section 11. The pre-registration already says P8a alone; under the rule the choice is between implementing P3fg and a documented, owner-approved deviation.

**Other deviations of FROZEN_CONFIG 4.2** (verdicts):

| # | deviation | verdict |
|---|---|---|
| 2 | two SAM 3 passes (A5 names instances, P8 / A1 need the set) | acceptable as documented: required by the composition; the instance A5 names is the pass-A lift, the final lift is built on the P8a dump and A1 assigns names to the final instances |
| 3 | plated stack forced on | acceptable as documented, now measured (2 / 21 stock, 1 / 21 T2 would differ); the pre-registration's BASE definition names the plated stack |
| 4 | BASE namer = `naming.name_scan` | acceptable: pre-registration 2.1 defines BASE so |
| 5 | NAM8 counts = 1 | acceptable with amendment B3 (limitation stated) |
| 6 | an instance without an A5 answer contributes no name | acceptable; the A5 stage now reports such cases (exit 3, counts in the log) so the monitoring step can read them (number of names per cell is allowed) |
| 7 | FDC online lookup disabled | acceptable (no internet on compute nodes; no earlier number used it); note that the deployed app may use it for unmatched names |
| 8 | kcal fallback in a separate stage with one cache | acceptable; the stage had the kill-switch problem F6, fixed; the cache starts empty per root (B8.5) |

## 6. Sizing for 300 scenes (basis of the new limits)

DEV timings (21 scenes, 42 scans; `$S/frozen/STATUS.md`): stage prep + GTM 615-830 s per shard of 14 (84 cells, about 115 s per cell); mid 670-870 s (about 125 s per cell); fin 990-1340 s per shard for 7.5 cells (about 178 s per cell, FROZEN1 median 257 s); GPU a 1517 s for 42 scans (13-25 s per scan dump in the rehearsal on an H200, about 4 s per scan for the 8B namer); GPU b 182-321 s; kcal stage 133 s; scorer 96 s for 189 cells including the bootstrap. For 300 scenes (600 scans; 1500 cells in `fin`) in arrays of 56: prep about 0.7 h, mid about 0.7 h, fin about 1.3 h per shard; GPU a about 3.7 h, GPU b about 0.5 h, kcal stage under 0.5 h, scorer under 1 h; main root about 8-9 h of wall time without queueing, a variant root (BASE + FROZEN1 only, no oracle prompts) about 5 h, about 2.7 GPU-h each. GPU use of the whole command about 4.4 GPU-h (main) + 2 x 2.7 (variants) + 0.3 (S9) + 0.5 (S10) = about 10-11 GPU-h. Sequential roots (`CONFIRM_SEQ=gpu`, the default) take about 19 h; `CONFIRM_SEQ=none` about 9 h if the GPUs are free. The wall limits in `frz_all.sh` leave a factor of 3 for the CPU stages and 2.7 for GPU a. Slurm: no submit limit found (`MaxSubmitPU` empty); `part_day` allows 1500 CPUs per user; a root submits 173 array tasks and jobs at once.

## 7. The sealing kit (not run on CONFIRM)

`scripts/bouchet/frz_seal.sh COMMIT IDS SUMMARY [NAME]` (local driver) deploys the committed state (`git archive`, so uncommitted edits cannot enter), uploads the two inputs, runs ONE CPU job (`frz_seal.sbatch` -> `python -m eval.frozen_seal seal`) and copies back `SEAL.json`, `META.json`, `CHECK.json`, `lists/<root>/{T0,T2}.txt`, prints the COORDINATION.md "CONFIRM SEALED" entry and the one command. `seal` checks N >= 100 (exit 2 unless `ALLOW_UNDERPOWERED=1`, then it is recorded as UNDERPOWERED), that every listed scene has both captures (directories, frame counts 24 and 32, `gt.json`, `meta.json`, `frames.jsonl`) and a QA pass (`qa/<sid>.json` ok), that the list and the capture summary agree (`in_both_list`), counts the failures by class (`only_E2_near_plane`, other) and the S9 share, builds `META.json` (recipe, family, fresh, old-pool, mass-suspect flags, per scene `volume_source`) from the summary, the lists of `main` / `v3b_nom` / `v3b_high` (variants: scenes whose stock AND T2 variant exist with the right frame counts), `e2only` (with `--e2only-list`, derived scans, section 9) and `s9`, digests the scan trees (per capture and variant, `gt/` separately) and hashes the deployed tree. `frozen_seal verify` is the first job of every chain and the scorer repeats the check.

**Test on the DEV lists:** `MODE=lists T0_LIST=$S/frozen/dev_lists/T0.txt T2_LIST=$S/frozen/dev_lists/T2.txt ALLOW_UNDERPOWERED=1 MIN_N=2 bash scripts/bouchet/frz_seal.sh <commit> "" "" dev_kit` (result in section 8). Rehearsal layout: three non-sealed scenes exposed through symlinks as `$S/audit/reh/{stock,t2,var,qa}` (the exact layout of `$S/nightgen2/gen/scans`, `$S/confirmcap/{T2/scans,var,qa}`).

Order for the later agent (about 1 h): (1) the final list exists (`results/confirmcap/confirm_plates_both.txt`, `confirmcap_summary.json`, `confirm_plates_e2only.txt` from the capture track, format `scene<TAB>frame,frame`); (2) commit the final `docs/CONFIRM_PREREG.md` (appendix A filled by hand from the entry); (3) `bash scripts/bouchet/frz_seal.sh HEAD <ids> <summary> sealed` (add `E2ONLY_LIST` through `SEAL_ARGS` as in the script header); (4) append the printed entry to COORDINATION.md after MAIN/poolwide and MAIN/confirmcap have entered attestations C1 / C2, commit `results/confirm/sealed`; (5) the one command (`CONFIRM_SEQ` per decision 2); (6) `frozen_score hash-rows` is automatic (`rows.sha256`); (7) independent recomputation `pipeline/tools/audit_recompute.py --rows results/confirm/main --summary results/confirm/main/summary.json`.

## 8. Rehearsal on non-sealed scenes in the sealed layout

(see the end of this file: filled in when the chain finished)

## 9. Amendments written into docs/CONFIRM_PREREG.md (appendix B, all before sealing)

B1 target 300 and the freeze rule; B2 family-clustered sensitivity; B3 NAM8 as implemented; B4 threats 18-21 (shared-frame noise draws, T2 1-6 % brighter, drift of 32 frames, noisier low frames); B5 the one command and the time limits; B6 section 6 with the DEV dry run (observed paired spread, projected half-widths, label DEV); B7 the pose rotation correction (about twice the real one, translation 1.13); B8 open choices closed; B9 clarifications of section 3 (M1, extra volume share, N, Holm, seal refusal, convexity, S4); B10-B12 the near-plane population, threat 22 and sensitivity S10 (planner decision of the late evening, written at the planner's instruction); B13 what is left open. None is motivated by a comparison of arms; the only outcome-related data used are the DEV dry-run numbers of B6, which do not change any threshold.

**E2 frame dropping (B12): can the runner take a per-scene list of frames to drop?** It does not need to: `eval.frozen_seal.make_derived_scan` builds, per scene, a directory of symlinks to the sealed T2 scan with the listed low frames removed and the rest renumbered 0..n-1 (frames.jsonl, meta.json, rgb / depth / conf / smooth_depth, per-frame ground-truth directories; scene-level ground truth linked), tested through the real `foodscan.loader.Scan` (frame k of the derived scan equals frame `kept[k]` of the source in pose, depth, rgb, confidence). The chain then runs the E2-only scenes as one more root (`e2only`, all arms) with `T2.txt` pointing at the derived directories. Not built and not needed: any change to the runner. What remains for the capture track: `confirm_plates_e2only.txt` with the offending frame indices (format in the kit's docstring); the kit refuses a list that disagrees with the failure reasons of `confirmcap_summary.json`.

## 10. Independent recomputation (task 1)

`pipeline/tools/audit_recompute.py` (numpy / csv only; does not import `frozen_score`, `kcal_e2e_plated` or `honest_metric`; it re-implements 3.5, 4 and 7 from the text) on `results/frozen/dev/{rows_items,rows_scenes}.csv` (`items.csv` is the same file): the per-item APE and signed error recomputed from V_g, V_hat and the found flag equal the table's columns (max difference 0.0 over 594 rows); the per-scene missed shares equal; **698 quantities (single-arm medians, intervals and rates of all nine arms, the paired contrasts C1-C9 with point, interval, p-value, the labels H1-H5, H3b, the harm flags, the ship rule) agree with `results/frozen/dev/summary.json` to 1e-9 (0 disagreements)**, including the bootstrap streams (the resampled scene indices are generated once per number of scenes from the same `default_rng(0)` stream a loop of B calls gives). Per-scan volume and per-plate kcal totals (they include extras and absorbed fragments, which are not item rows) are taken from the scene table; everything computed from them is recomputed. The scorer's `hm_strict_diff_items` check (strict rows against `eval.honest_metric`) is 0 in all 189 cells. Output: `results/frozen/audit/recompute.{json,compare.tsv}`.

Projection of the interval width from the DEV dry run: `results/frozen/audit/power_dev.md` (B6).

## 11. DECISIONS FOR THE PLANNER

1. **The P8 setting (blocks sealing until decided).** By your rule the formal freeze Ca = P8a o P3fg stands (section 5); the runner, `frozen_config.P8_CFG`, the DEV dry run and sections 1.2 / 2.1 of the pre-registration all have P8a alone. Options: (A) build P3fg into the A5-names chain (section 5: a rewritten GPU stage per name set, about 7 GPU-h more in the sealed run, about 0.3 GPU-h and several agent-hours for a new DEV dry run, a new rehearsal, a new hash snapshot, amendments to 1.2 / 2.1 / threat 3); (B) keep P8a alone and record it as an owner-approved deviation from the Addendum 3 freeze before sealing (no pre-registration text has to change; add one line to appendix B naming the deviation and its source). **Recommendation: B, but only if you or the owner say so explicitly**, because the rule as written points to A. Evidence for B: the same document reports that P3fg adds +0.8 pp own-name accuracy on DEV (not significant) and 0 on TEST, no per-item volume effect (-1.5 vs -1.6, intervals contain 0), a significant but small mIoU gain (+0.018 [+0.004, +0.032] TEST), costs +17 s of GPU per scene, and was never run on the composed chain (A5 names instead of oracle names; a wrong name changes its exemplar session); A would put an unrehearsed GPU stage on the sealed path hours before sealing. Evidence for A: the document froze it, and a reader who finds Addendum 3 and a different runner will ask why.
2. **Concurrency of the roots (`CONFIRM_SEQ`).** Default `gpu`: the next chain starts after the last GPU job of the previous one, about 19 h in all. `none` runs the roots in parallel (up to three GPU jobs at once), about 9 h. **Recommendation:** `none` if the GPUs are free after the sealed-set renders end (07:30 CST), else `gpu`. GPU use of the whole command about 10-11 GPU-h (section 6).
3. **The E2-only list.** The kit needs the capture track's `confirm_plates_e2only.txt` (`scene<TAB>frame,frame`, offending LOW frame indices 24-31) before sealing, and refuses a list that disagrees with the failure reasons of `confirmcap_summary.json` (which must carry the gate name `E2_near_plane` in the reason strings). Without it the `e2only` root is simply not created (S10 not run) and amendment B12 must be marked NOT RUN in the result.
4. **Weights check.** `frz_hash.sbatch` ran at DEV time; the seal records its output file. **Recommendation:** re-run it just before sealing and diff `results/frozen/model_hashes.txt` (CPU, minutes).
5. **Attestations C1 / C2** (no image opened, no method run on CONFIRM) are still to be entered by MAIN/poolwide and MAIN/confirmcap in COORDINATION.md before the run; the kit prints the line that says so.
6. **S9 will fire** (more than 5 % absent for a T2 failure by construction of B10): BASE alone on about 45 stock scans (about 0.3 GPU-h); it runs after the primary scoring in the same command. If you do not want it, delete `lists/s9` from the seal directory before the run (then record it as NOT RUN).
7. **Conventions** (NOT SUPPORTED margin -2.0, kcal tolerance +3.0, harm thresholds, N_min = 100, Holm family): unchanged; the audit found no reason to veto any of them; the power projection (B6) says N around 255 resolves a true H1 effect of about 2 points with 74 % power (DEV-based lower bound, so optimistic).
8. **Not changed, for your information:** count 1 for NAM8, the oracle prompts in the shared dump, the forced plated stack (2 / 21 and 1 / 21 DEV cells would differ), naming noise between the two captures inside C2.

**Is the configuration ready to seal?** Not yet, for exactly one reason: decision 1. Everything else listed here is either done or a routine step of the sealing procedure (list, E2 list, attestations, weights re-check). If decision 1 is B and recorded, the configuration as audited (commit listed in section 12) is ready to seal once the capture track's final files exist.
