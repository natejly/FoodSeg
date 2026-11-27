# SAM 3 LoRA benchmark: pre-registration (2026-11-26)

Written and committed before any training and before any baseline rerun. Spec: `docs/superpowers/specs/2026-11-26-sam3-lora-design.md`.
Amendments are appended at the bottom as dated entries and never edit the text above them.

## 1. Provenance (read-only investigation)

| question | answer | evidence |
|---|---|---|
| Mode behind the 31.4% dev number | IMAGE mode. SAM 3 image model, run once per frame, detections cached, `run_meal` replayed on CPU with `segment=True`, image mode, co-vote linker | `pipeline/eval/samlift_dump.py:1-3,58-60` (`backend.set_image/detect`, image_side 1008); `pipeline/eval/samlift_run.py:43-44` (`run(..., segment=True, sam_replay=dump)`, `seg_mode` left at its default "image"); `pipeline/foodscan/run_meal.py:114,581` (`seg_mode="image"`, `--seg-mode` default image); `pipeline/foodscan/segment.py:512-514` (replay forces image mode) |
| Checkpoint behind it | Stock SAM 3 via `build_sam3_image_model(device="cpu")` with no checkpoint argument (the sam3 package default, gated HF weights, `HF_HOME=$P/checkpoints/hf_cache`). NOT SAM 3.1 multiplex: that builder is only reached by `sam31=True` in video mode | `segment.py:688-692` (`Sam3ImageBackend`), `segment.py:542-548` (multiplex only for video + `sam31`); `scripts/bouchet/samlift_dump.sbatch` (job env, no checkpoint flag). The sam3 package commit and weight hash installed on Bouchet cannot be read from the laptop; the smoke test must record them |
| Config of the 31.4% (`fsmn`) | generic prompt "single food item" (written into the dump under the key `food`, via `samprompt_dump --variant food:single food item`) + the 2D name prompts + `--merge none`, everything else run_meal default, 174 dev scenes, 552 items. Strict median APE 31.4%, paired vs default -12.7 [-21.1, -7.8] | `results/samprompt/README.md` "Combo test" (table and `fsmn` definition), `results/samprompt/tables/combo_strict_paired.md`, `results/BEST_RESULTS.md:338-341`, `pipeline/eval/samprompt_dump.py:9,225-226` |
| Mode the main path uses | `run_meal` (the pipeline's entry point) segments in IMAGE mode by default. `python -m foodscan.segment` alone defaults to VIDEO (`--mode` default "video", `segment_scan(mode="video")`). `foodscan.main` (app track) does not exist in this branch, so the main path's own setting is not yet decidable | `run_meal.py:114,581`; `segment.py:493,1140`. Open: if `foodscan.main` calls `segment_scan` in video mode, the adapter must be wired into the video predictor (spec "Calls made"), otherwise the image-mode result stands. Re-check when the app-track merge lands and record in an amendment |
| Prompt list, thresholds | Generic: "food" in the code defaults (`FOOD`, thr 0.3), "single food item" in the best config (thr still 0.3, key `food`). Names: each scene item name (ORACLE names from `gt/masks/instances.json`), thr 0.2, vague one-word names (meat, fruit, vegetable, sauce, salad, grain, dip, fish) 0.3. Aux: plate/bowl/cup (container, 0.3, prior -0.15), fork/knife/spoon/napkin/phone (clutter, 0.3). Dump floor 0.05, 60 detections per prompt, cap 12 name prompts at replay (`max_names=12`) | `segment.py:62-70,95-102,115-116`; `samlift_dump.py:34-41,52` (dump itself uses cap 0 = all names, replay applies 12); `segment.py:498` (`max_names=12`) |
| `simplify_names` | `False` everywhere in the benchmark runs (the dump, `run_meal` -> `segment_scan` default). With False, `simplify()` skips the table and keeps the last two words, so "mac and cheese" becomes "and cheese" and hyphenated dev names stay hyphenated | `segment.py:86-92,95-102,499`; `samlift_dump.py:38`; `results/samprompt/README.md` (Observed defect, last paragraph) |
| v5 strict APE ever scored with SAM 3 masks? | YES, but only for the DEFAULT config, not for `fsmn`. v5 held-out, SAM 3 masks (live SAM 3 image mode, `COND=sam`, oracle names as prompts), real `run_meal` default (generic "food", default merge): strict 80.0% [59.8, 98.2], old metric 25.3%, dish total 11.4%, 33.2% of GT items inside merged blobs. Strict there is the largest-GT proxy (no per-item overlap files). The best config (single food item + merge none) has NOT been run on v5 | `results/BEST_RESULTS.md:392-397`; `scripts/bouchet/synthv5_run.sbatch`, `synthv5_heldout_submit.sh` (`default_sam`); `pipeline/eval/runmeal_learned_run.py:13,59` |
| Caveat on those v5 rows | The v5 baseline number in the spec is for a different (weaker) config than the baseline fixed here. It is NOT used. The baseline for the decision is a fresh `fsmn` run on v5 in the same job script as the LoRA arm | this document, section 4 |

Ambiguity: none about the mode or checkpoint for the dev baseline. The sam3 package commit and weight file are not recorded in any repo file (open item above).

## 2. Splits

Scene id = `tag/<scan dir name>` (names repeat across sets). Built by `pipeline/eval/sam3_lora/split_check.py`; tests `pipeline/tests/test_sam3_lora_split.py`.

| split | definition | scenes |
|---|---|---|
| test | v5 held-out, `results/synth_v5/lists_heldout.txt` | 150 scenes, 509 items (counted from the committed list and `disjointness_heldout.txt`) |
| dev | `lists/dev.txt`, drawn from gtrain, gval, v3train, v3val | 174 scenes, 552 items (`results/samprompt/README.md`) |
| val (checkpoint selection) | (gval + v3val) minus dev | counted at split-build time, see below |
| train | (gtrain + v3train + NV-3D train `nvtrain`) minus dev minus val | counted at split-build time, see below |

Rule: scene-disjoint across all four; mesh, procedural-generator and meal-template disjoint between train+val and test (fatal); dev-vs-train mesh/generator/template overlap is reported, not fatal (dev is drawn from train-side sets; this is why the decision rests on v5 only). The existing check (`results/synth_v5/disjointness_heldout.txt`: 0 mesh, 0 generator, 0 template overlap, v5 vs the 820 synthetic scenes) did NOT include NV-3D train; the new check does. v5 shares HDRIs, tables and dish kinds with training (100%); that is accepted and stated.

Status of the real split files: the train/val/dev lists (`lists_all`, `dev.txt`) and the scene directories exist only on Bouchet, and SSH was not connected, so `results/sam3_lora/splits/` was NOT produced in this commit and the counts for train and val are not yet known. Command, run on Bouchet from `pipeline/` with the scene dirs readable,
`python -m eval.sam3_lora.split_check --lists-all <resume_synthv5/lists_all.txt + NV-3D train list, tag nvtrain> --dev <resume_samprompt/lists/dev.txt> --test <resume_synthv5/lists_heldout.txt> --out ../results/sam3_lora/splits`.
Training does not start until it exits 0 and its output is committed (amendment with counts).

## 3. Arms

- Baseline arm: stock SAM 3 (`build_sam3_image_model`, same weights), config `fsmn` of section 1, re-run through the harness of section 5 in the same job script as the LoRA arm, on dev and (once, at the end) on v5.
- LoRA arm: identical except the adapter is loaded into the same `build_sam3_image_model` path. One frozen config.
- No other arms in the decision. Ablations (rank, which modules) are dev-only and reported as such.

## 4. Baseline config (fixed now)

Stock SAM 3 image model, fp16 backbone, image side 1008; generic prompt "single food item" at 0.3; ORACLE name prompts, `simplify_names=False`, 12-name cap, 0.2 / 0.3 (vague); aux plate/bowl/cup + fork/knife/spoon/napkin/phone at 0.3; co-vote linker; `run_meal` merge `none`, poses `arkit`, volume `auto`, all other defaults of the merged branch. The `segment.py:92` truncation is owned by another plan (controller ruling). Whatever `segment.py` the merged branch has at baseline time is used by BOTH arms and for training prompts; the commit and whether the truncation is fixed are recorded in the baseline amendment. The existing 31.4% was produced with the bug present and is not reused as the baseline; the baseline is re-run (spec) and its number may differ.

## 5. Scoring pipeline and frame subset (declared before the baseline run)

- Frames: every `rgb/*.jpg` frame of every scene (no subsampling), exactly as the dump of the 31.4% run.
- Per arm: `eval.samlift_dump`-style SAM 3 dump (food key := "single food item"; the LoRA arm needs a dump script that loads the adapter, built in the smoke-test task), then `eval.samlift_run --variant default --kw '{"merge":"none"}'` (CPU `run_meal` replay), then `eval.samlift_freed overlap` and `eval.samlift_report --strict --ov` / `eval.honest_metric` for the strict metric, and `eval.samprompt_score` for 2D. The same scripts and code commit for both arms.
- Every result row records the git commit and `mask_source`; the scorer refuses rows whose `mask_source` is not `sam3` / `sam3_lora`.
- The LoRA arm's dump on v5 is run exactly once, after freeze.

## 6. Metrics

- Primary: strict per-item volume median APE (`results/error_budget/HONEST_METRIC.md`, one GT item per kept item, absorbed or unowned GT items = 100%), ORACLE names held fixed.
- Secondary, 2D (`eval/samprompt_score.py`): own-mask share, multi-item (merge) share, missed share, mask IoU.
- Also: dish-total APE (note: it does not assess orphan fragments).
- All reported with scene-level (scene-clustered) paired bootstrap 95% CIs on LoRA minus baseline (10,000 resamples, seed 0, percentile 2.5/97.5, as `heldout_v5_report.boot`).

## 7. Power

From the only paired scene-level variance on file: `fsmn` vs default strict, dev, 174 scenes: -12.7 [-21.1, -7.8], CI width 13.3, so a paired SE of about 3.4 points. Scaled to 150 scenes: SE about 3.7, so the minimum detectable paired difference (two-sided 5%, 80% power, 2.8 SE) is about 10 strict-APE points. That is a large-effect-only test. Caveats: this SE is for a different contrast (config change, large systematic effect, asymmetric CI on medians), the LoRA-vs-baseline paired variance is unknown until the baseline rerun and a first dev LoRA run, and v5 baseline noise is larger (default-config strict CI [59.8, 98.2]). It will be replaced by the LoRA-vs-baseline dev estimate in an amendment before the v5 run. A null on v5 is an acceptable, reportable outcome; no new held-out set is generated.

## 8. Decision rule (from the spec, unchanged)

Adopt the adapter only if, on v5, the paired strict-APE difference (LoRA minus baseline) is below 0 with the 95% CI excluding 0, AND the merge share does not rise. Otherwise do not adopt and write up why. Dev results never decide. The v4 test/novel sets are not used.

## 9. Early stopping and selection

Training-time validation: val scenes, full main-path prompt set (generic "single food item" + oracle names + aux), 2D only (no 3D, cheap). The driving metric is the pooled own-mask share from `samprompt_score` on val; ties (within 0.5 points) broken by the lower multi-item share. Evaluate at least once per epoch, stop after 3 evaluations without improvement, keep the best checkpoint. Hyperparameters (rank, LR, epochs) are tuned on val only; dev may be inspected between runs but does not pick the checkpoint. If val ends up with fewer than 20 scenes, an amendment will say how val is enlarged (scene-level, asset-grouped, from train) before training.

## 10. Budget

At most about 100 GPU-hours and 10 training runs in total, smoke tests excluded. Going past that goes back to the user.

## 11. Real-food keyframes (report only)

Scans: the 7 usable real iPad scans of `BEST_RESULTS.md` section 10a (201428, 201507, 201530 excluded), plus the user's weighed-food scans if the app track provides them, fixed by scan id before the baseline run. Keyframes per scan: 6, at indices `round(linspace(0, n-1, 6))` of the sorted rgb frames, with `n` the frame count; chosen by this rule only, before any model output is seen; a chosen frame with no visible food is replaced by the next frame index and the replacement is logged. Labels: hand-labelled item masks with `pipeline/tools/label_items.py`. Reported: 2D IoU and merge counts for both arms. No decision rests on it.

## 12. Prompt-training overlap

Name strings of the eval scenes are not trained on beyond what the shared vocabulary makes unavoidable. The overlap (eval name strings that also occur in train `gt.json` names, after the `simplify_names` rule) is computed and reported with the split counts.

## Amendment 1 (2026-11-26): real split counts, tag resolution

Run on Bouchet (`$PROJ/sam3_lora/`, code copied from this commit, `lists_all.txt` + `resume_samprompt/lists/dev.txt` + `resume_synthv5/lists_heldout.txt`); exit 0, output in `results/sam3_lora/splits/{train,val,dev,test}.txt` and `check.json`.

- Counts: train 589, val 57, dev 174, test 150 scenes. Val = gval minus dev (64 - 7 = 57); all 30 v3val scenes are in dev, so v3val contributes none. Val is above the 20-scene floor of section 9, so no enlargement is needed.
- Tags: `dev.txt` uses the same tags as `lists_all.txt` (gtrain 98, gval 7, v3train 39, v3val 30), so the `tag/name` ids match.
- NV-3D: `v3train` / `v3val` ARE the NV-3D pilot split (240 / 30 scenes, paths `data/synth/nvpilot_v3/{train,val}/`). There is no separate `nvtrain` set, and the spec's "820 scenes plus NV-3D train (240)" double counts: the 820 synthetic scenes (gtrain 486, gval 64, v3train 240, v3val 30) already include the NV-3D train scenes. The earlier v5 disjointness check (`results/synth_v5/disjointness_heldout.txt`) therefore already covered NV-3D train. Training set = 589 scenes (gtrain 388 + v3train 201 by construction; the `nvtrain` tag in `TRAIN_TAGS` is unused). Section 2's "(NV-3D train `nvtrain`)" and the "did NOT include NV-3D train" remark are superseded by this entry.
- Leakage result: test vs train+val: 0 mesh, 0 procedural generator, 0 meal template overlap. Dev vs train (reported, allowed): 70 shared mesh assets covering 297/300 mesh-item rows of dev, 48 shared generators covering 256/256 procedural items, 41 shared templates covering 103/137. So dev is almost fully asset-contaminated by train, as expected; this is why only v5 decides.
- Still open from section 12: the eval-name vs train-name string overlap is not yet computed; it will be added when training prompts are built.

## Amendment 2 (2026-11-26): main-path mode decided, checkpoint provenance, val caveat

Supersedes the "Mode the main path uses" and "Checkpoint behind it" rows of section 1 where they say "open" or "cannot be read".

1. Main-path SAM 3 mode: DECIDED, IMAGE mode (controller ruling). `foodscan.main` (being built on nov-checkpoint) uses SAM 3 image mode, the `run_meal` default and the mode the 31.4% baseline was measured in. The adapter therefore targets the image model only; no video-predictor wiring is in scope. GATE: at Task 3, after the rebase onto the merged nov-checkpoint and before the baseline run, confirm that `foodscan/main.py` runs image mode (cite file:line in the baseline amendment). If it does not, STOP and go back to the controller; no baseline or training starts.
2. Checkpoint provenance, read-only on Bouchet (`PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`, env `$PROJ/envs/thesis` as in `scripts/bouchet/samlift_dump.sbatch`, nothing written):
   - Weights: `$PROJ/checkpoints/hf_cache/hub/models--facebook--sam3/snapshots/3c879f39826c281e95690f02c7821c4de09afae7/sam3.pt`, 3450062241 bytes, sha256 `9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e` (computed with `sha256sum`; equals the HF blob name). HF snapshot `3c879f39826c281e95690f02c7821c4de09afae7`. Stock SAM 3, not 3.1.
   - sam3 package: `sam3==0.1.4`, regular (non-editable) install in `$PROJ/envs/thesis/lib/python3.12/site-packages/sam3`, no `direct_url.json`, so NO git commit can be recovered. Substitute fingerprints: sha256 of `sam3-0.1.4.dist-info/RECORD` = `60cf0976d5af3d470bcdc4a33152a66b10fe0f56966135daeb7b2ec3a7feb87d`; sha256 over the sorted per-file sha256 list of the 140 `sam3/**/*.py` files = `76b45139f0792ed6ee734ec813987c0e533241742bdb8066f18cc57de87bff9a` (`find sam3 -name '*.py' -print0 | sort -z | xargs -0 sha256sum | sha256sum`, run from site-packages).
   - Requirement: the Task 3 baseline amendment MUST record the weight sha256, the package version and both package fingerprints again, measured in the job environment, and they MUST match the values above. Any mismatch BLOCKS the run until the controller rules on it.
3. Caveat: val is only scene-disjoint from train (section 2), not asset-disjoint, so early stopping on val may favour memorised assets. This is one more reason the decision rests on v5 only.

## Amendment 3 (2026-11-26): eval-vs-train name-string overlap (closes the open part of section 12)

Computed on Bouchet from `gt/masks/instances.json` of every split scene (`pipeline/eval/sam3_lora/name_overlap.py`, items = instance ids < 252, string = `segment.simplify(name, False)` as sent to SAM 3; the per-scene 12-prompt cap is not applied, so train strings are an upper bound of what is trained on). Train: 589 scenes, 85 distinct prompt strings (86 raw names).

| eval split | scenes | distinct prompt strings | also in train | items whose string is in train |
|---|---|---|---|---|
| test (v5 held-out) | 150 | 37 | 3 (`chicken-leg`, `meatloaf`, `salad-beef-strip`) | 15.5% of 509 |
| dev | 174 | 86 | 82 | 97.3% of 556 |
| val | 57 | 49 | 46 | 87.5% of 168 |

Reading: on v5 (the deciding set) 34 of 37 name strings are never trained on, so the v5 name-prompt result tests transfer to unseen names. The dev set is the opposite (97% of items carry a trained name), another reason dev numbers never decide. Dev item count here is 556 instances vs 552 items in section 2 (instance ids vs gt items; difference not investigated, no effect on the decision). The training prompts include the `segment.py:92` truncation (e.g. "of wheat" from "cream of wheat") because they come from the same function as inference; both arms see the same strings.

## Amendment 4 (2026-11-26): Task 3 gates passed, measured provenance, numerics policy, power

Written with the baseline rerun (`results/sam3_lora/BASELINE.md`). Does not change any earlier text.

1. Amendment 2 mode gate: PASSED. `pipeline/foodscan/main.py:36` sets `"seg_mode": "image"` and passes it to `run_meal.run` at `main.py:256`; the oracle branch (`main.py:247`) calls `run_meal.run` without `seg_mode`, so it takes the `run_meal.py:114` default, image. The adapter targets the image model only, as decided.
2. Provenance re-measured in the job environment (job 34840306 on `c1102u13n03`, and again at the start of dump job 34840312 task 0 = job 34840365 on `a1112u17n01`, env `$PROJ/envs/thesis`, commands exactly as Amendment 2): weights sha256 `9999e234...8c9e` (3450062241 bytes), `sam3==0.1.4`, RECORD sha256 `60cf0976...b87d`, tree hash (140 `sam3/**/*.py`, from site-packages) `76b45139...ff9a`. All four equal the Amendment 2 values; the sbatch aborts on any mismatch (`scripts/bouchet/sam3_lora_eval.sbatch`). Raw output: `results/sam3_lora/baseline/provenance_*.txt`.
3. Numerics policy (both arms, every dump and replay row): the sam3 import runs `_setup_tf32()` (`sam3/model_builder.py:46-55`), so stock inference has TF32 ON for matmul and cuDNN. The harness (`eval/sam3_lora/dump.py::set_numerics`) sets `torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = True` explicitly after the model is built, identically for both arms, and records TF32, the pre-override state, `float32_matmul_precision`, fp16 autocast + half backbone (`segment.Sam3ImageBackend`) and the torch version in the dump index; `eval.samlift_run` copies them, with `git_commit`, `arm` and `mask_source`, into every result row. The LoRA arm must use the same function.
4. Scorer guard: `eval.honest_metric.scene_rows(..., require_source=True)` raises unless the row's `mask_source` is `sam3` or `sam3_lora`; a present bad value (`gt`, `oracle`, ...) raises even without the flag. The benchmark scoring (`eval/sam3_lora/score.py`) always passes `require_source=True`. Test: `pipeline/tests/test_sam3_lora_guard.py`.
5. Segment.py in use: the rebased branch (nov-checkpoint 38a3db94), name-truncation fix present (`test_segment_names.py` passes), code commit `026f4de1`; used by both arms and for training prompts. The baseline therefore differs from the 31.4% run only by this fix (and the GPU generation); see BASELINE.md for the measured shift (strict -0.1).
6. Power: still PENDING for the LoRA-vs-baseline contrast (needs a LoRA arm). Bound from the baseline alone: its scene-clustered strict-median CI on 174 dev scenes is [27.3, 36.1], SE about 2.2, about 2.4 on 150 scenes. The paired SE of (LoRA - baseline) is `2.4 * sqrt(2(1-rho))` with rho the between-arm correlation of the scene-clustered median: minimum detectable difference (2.8 SE) about 9.5 points at rho 0, 6.7 at rho 0.5, 4.3 at rho 0.8. This replaces the section 7 figure only once the first dev LoRA run gives the real paired SE (amendment before the v5 run).

## Amendment 5 (2026-11-27): v5 freeze marker, coverage assertions

Procedural rules for the benchmark harness; no change to metrics, config or the decision rule.

1. v5 freeze marker. The v5 held-out set (tag `v5h`, `results/sam3_lora/splits/test.txt`) is now in `eval.samlift_report.RESERVED`. Any `SET=v5` stage of `scripts/bouchet/sam3_lora_eval.sbatch` aborts unless `FREEZE_MARKER` points to a `FREEZE.json` `{"commit", "adapter_sha256"}` whose commit equals the code `COMMIT` about to run and, for `arm=lora`, whose adapter sha256 equals the adapter file's. `--look` is passed only after that check validates. `eval.sam3_lora.score` repeats the check on the rows (`git_commit`, `adapter_sha256`) for any reserved set and raises without a valid marker. Tests: `pipeline/tests/test_sam3_lora_score.py`.
2. Coverage assertions (benchmark scoring only). The loaded scene set must equal the split list (dev 174), with no errored, missing or extra run files; both arms must have identical scene and scored-GT-item sets, one shared git commit, numerics (TF32/fp16), weights sha256 and pipeline version (and none mixed within an arm); `paired_items` must equal the scored GT items (dev 552). Any mismatch aborts. The error count, bootstrap seed (0) and resamples (10,000) are written to the output JSON.
3. Overlap files: in benchmark mode a missing overlap, lift or run file for any scene is a hard error (`samlift_freed overlap --strict`, `score.py`); legacy callers stay lenient.
4. `mask_source` is derived from what the backend merged (`Sam3ImageBackend.lora_modules > 0`), and the dump aborts if that disagrees with `--arm`.


## Amendment 6 (2026-11-27): history rewrite, pairing rule, adapter provenance, validation metric (Task 4, before any training)

Procedural; no change to metrics, config or the decision rule.

1. History rewrite. `nov-checkpoint` was rewritten (bulk benchmark JSON dropped, `results/main_path/HISTORY_CUT.md`; user-approved, nothing pushed) and this branch was rebased with `git rebase --onto nov-checkpoint 38a3db94 sam3-lora` (no conflicts, 40 tests pass). The old history stays reachable under tag `pre-jsoncut-backup` (`5bb0f906`). Old to new SHAs of this branch's commits (short SHAs cited in PREREG, BASELINE and the stock result rows are on the left; the stock dev rows carry `git_commit` `026f4de1`, the dump commit, and the deployed tree's `COMMIT` file says `8300abea`):

| old | new |
|---|---|
| `0c3346df` | `23cabb8e` |
| `8300abea` | `9e9a3462` |
| `2fcc938e` | `fbab2752` |
| `026f4de1` | `82a662ce` |
| `b7770370` | `f1308fa8` |
| `3eec5c13` | `a3c56a42` |
| `8d616fed` | `749e1e63` |
| `79540a2b` | `9234d2ab` |
| `54a2fc41` | `787ae8b8` |
| `f40df6b3` | `c08d7bf4` |
| `f019fd8c` | `46f8347c` |

   The base `38a3db94` (merge of `demo-ios`) is `af63fa8d` in the new history; the branch now sits on `dd14472f`, which also contains four later `nov-checkpoint` commits (`main.py` poses option, `pose_source` in the `run_meal` result JSON, gate tweaks; `git diff af63fa8d dd14472f -- pipeline` = 4 files, 24 insertions, 14 deletions, none in segmentation or the volume path). No code in the benchmark path changed by the rewrite itself.
2. Pairing rule, stated plainly. `eval.sam3_lora.score` requires both arms of a comparison to share ONE git commit (and numerics, weights sha256, pipeline version). The existing stock dev rows (commit `026f4de1`) therefore do NOT pair with any later LoRA dump, and they are kept only as the historical baseline of BASELINE.md. For Task 4 the stock arm is re-dumped at the same deployed eval commit as every LoRA candidate (the deployed tree `$PROJ/sam3_lora/code` and its `COMMIT` file stay fixed across dev iterations, so one stock dump pairs with all candidates; if eval code must change, stock is re-dumped). This assertion is never loosened. The eval commit and the stock-vs-historical reproduction check are recorded in `TRAINING.md`.
3. Adapter provenance. A lora-arm row (`mask_source` `sam3_lora`) must carry a non-null `adapter_sha256` (already written by `eval.sam3_lora.dump`); a stock row must carry none. Enforced in `eval.sam3_lora.score.arm_meta` for every scored arm, any set; test `test_lora_arm_needs_adapter_sha`.
4. Validation-fold metric for checkpoint selection (pins PREREG section 9). Val = `splits/val.txt` (57 scenes). Cost control, declared before training: every 4th frame of each scene (sorted rgb indices 0, 4, ..., 20 = 6 of 24 frames, 342 frames), materialised as shadow scene dirs (symlinks to `rgb/` and `gt/masks/` of the kept frames, `gt/masks/instances.json`), so the unchanged dump and scorer code runs on them. Per evaluation: the saved adapter is loaded through `segment.Sam3ImageBackend(lora_ckpt=...)` (the production merge path, fp16 backbone, TF32 as in the benchmark), `eval.sam3_lora.dump` machinery (`GenericBackend`, `prompts_for`: generic "single food item", oracle names, aux prompts), then `eval.samprompt_score.score_scene` / `summarize` with default `segment_scan` kwargs (ORACLE names, as in the dev 2D score of BASELINE.md). Driving metric: pooled `own` share over all (frame, GT item) pairs of the 57 scenes. A checkpoint IMPROVES on the best so far if its own share is higher by more than 0.5 points, or within 0.5 points with a strictly lower pooled `multi` share. Evaluate at least once per epoch (runs state their interval in steps); stop after 3 consecutive evaluations without improvement; the kept checkpoint is the last improving one (ties never replace it). Dev and v5 never enter selection. The stock model is scored once on the same val frames as the reference. Training-time numerics (bf16 autocast or fp32) are a training detail and are recorded per run in `TRAINING.md`.

## Amendment 7 (2026-11-27): power from the first paired dev contrasts, cross-run selection (Task 4)

1. Power (replaces section 7 and point 6 of Amendment 4, as announced there). The frozen candidate's paired strict contrast on 174 dev scenes is -3.5 [-7.1, -0.5] (mean of per-item APE differences), CI width 6.6, so the paired SE is about 1.7; the same recipe with another seed gives -3.3 [-6.8, -0.3]. Scaled to 150 scenes: SE about 1.8, minimum detectable paired difference (2.8 SE) about 5 strict-APE points. A true v5 effect of the dev size (about 3.5 points) is therefore below the detectable size; a null v5 result would not exclude it. Dev and v5 variances differ (v5 strict baseline CI was much wider in earlier runs), so this is a bound, not a promise.
2. Cross-run selection (section 9 only covered checkpoints within a run): the frozen configuration is the run whose best-val checkpoint wins under the Amendment 6(4) rule applied between runs; dev is reported for every candidate and never selects. Result and numbers in `TRAINING.md`.

## Amendment 8 (2026-11-27): decision statistic and merge criterion pinned, disclosures (controller rulings, before the v5 run)

1. Decision statistic. The v5 decision uses the scorer's paired strict difference exactly as implemented at eval commit `60f38ba6`: the mean over GT items of (LoRA strict APE minus stock strict APE), with a scene-clustered paired bootstrap 95 % CI (seed 0, 10,000 resamples). Adopt requires the CI to lie entirely below 0. The difference of strict medians is reported next to it as secondary and does not decide. Reason: this is the statistic the harness computed (written in Task 3) before any LoRA number existed, and the power estimates of Amendments 4 and 7 refer to it.
2. "Merge share does not rise" (section 8), pinned. Neither the 2D multi-item share (`samprompt_score`) nor the GT merged-item share (harness definition; 10.1 % to 2.9 % on dev) may be higher for LoRA than for stock on v5, as point estimates. This is stricter than either reading alone; it pins, it does not loosen.
3. Disclosure. Amendment 7's cross-run application of the 0.5-point val rule, and the choice of which runs to do (R3 ablation, R4 longer schedule, R5 seed), were written and made after dev results were visible. The R4-over-R2 val margin is 0.518 points against the 0.5 threshold. Under an "all checkpoints of all runs" reading, R5 at step 3150 (val own 0.9545, multi 0.0134) would win the tie-break. Dev outcomes of R2, R4 and R5 are equivalent (strict 28.0 / 27.9 / 28.0). The freeze stays R4 at step 4500 (sha256 `aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f`): the pick under the rule as written; the choice among the three is immaterial on dev.
4. Dev is exploratory: five LoRA-versus-stock contrasts were examined with unadjusted CIs. v5 is the only confirmatory test.
5. Power. The minimum detectable difference of about 5 strict-APE points on v5 (Amendment 7) scales the dev SE. v5 is out of distribution (34 of 37 name strings unseen, wider stock CI), so the true MDD is likely larger. An inconclusive v5 result is a real possibility and will be reported as such.

## Amendment 9 (2026-11-27): decision statistic corrected to the difference of strict medians, mechanical read-off, abort policy (before the v5 run; Amendments 7 and 8 are not edited)

1. Correction of Amendment 8(1) and of the wording of Amendment 7. The pinned v5 decision statistic is `paired_strict_lora_minus_stock` in `strict_lora.json`: the DIFFERENCE OF STRICT MEDIAN APE (LoRA minus stock) over all GT items, with a scene-clustered paired bootstrap 95 % CI (seed 0, 10,000 resamples, percentile 2.5 / 97.5), as implemented at eval commit `60f38ba6` (`eval/sam3_lora/score.py` calls `eval.synthstack_report.boot`, which returns `median(a) - median(b)` and uses the same statistic inside every bootstrap resample). Adopt requires the CI's upper bound to be below 0. The words "mean over GT items of (LoRA strict APE - stock strict APE)" (Amendment 8(1)) and "mean of per-item APE differences" (Amendment 7, `TRAINING.md`) were a labelling error, caught in review before v5 was run; no number changes and no code changes. Check against the dev numbers: R2 28.0 - 31.3 = -3.3, R4 27.9 - 31.3 = -3.4 (unrounded medians give -3.5), R5 28.0 - 31.3 = -3.3, all equal to the reported `paired_strict` points. The dev -3.5 [-7.1, -0.5] and the power estimate of Amendment 7 came from this code path: Amendment 7 took the paired SE from the width of this bootstrap CI (6.6 / 3.92, about 1.7); Amendment 4 point 6 used the baseline-alone strict-median CI of the same family (`boot_median`, SE about 2.2) with an assumed between-arm correlation. Neither used a mean-based statistic. The per-stratum "mean diff" column of the first failure-analysis tables was the same `boot` output (a median gap) and is now named `median_gap`.
2. Mechanical read-off for the v5 decision, all from the outputs of `scripts/bouchet/sam3_lora_eval.sbatch` (names checked against `score.py`, `samprompt_score.py` and the sbatch at `60f38ba6`):
   - paired difference: `$R/out/strict_lora.json` -> `paired_strict_lora_minus_stock` = [point, lo95, hi95] (written by the paired score stage, `ARM=lora BASE=stock VS=lora`);
   - GT merged share: the same file, `stock.merged_share_pct` and `lora.merged_share_pct` (`merged_share_delta_pp` = lora minus stock);
   - 2D multi share: `$R/out/s2d_stock.json` and `$R/out/s2d_lora.json` -> `summary.multi` (the stock s2d file comes from the stock arm's own score stage in its SROOT).
3. Tie rule. "Merge share does not rise" means LoRA <= stock on the unrounded point estimates, and equality counts as not rising. Both the GT merged share and the 2D multi share must satisfy it.
4. Coverage and abort policy. Missed items count as strict APE 100 in both arms. Both arms must cover identical scene and item sets, equal to the v5 split list (150 scenes), or the scorer aborts. A job that fails or aborts BEFORE any v5 score is written may be fixed and rerun; such fixes are infrastructure only, and both arms are re-dumped if the eval commit changes. Once v5 scores exist they are final: no rerun, no reselection.
5. Outcomes. Any outcome other than "adopt" under the rule, including an inconclusive CI, means do not adopt, and it is written up as it is.

## Amendment 10 (2026-11-27): v5 run record and verdict; v5 is spent

- Deployed commit: `9df159bbcd7beca9d1863621fa0e616cf17b2b78` (HEAD of `sam3-lora`, clean tree; `git diff --stat 60f38ba6 HEAD` over the eval path was empty), cluster tree `$PROJ/sam3_lora/code_v5_9df159bb` (`git archive` of HEAD plus `COMMIT`). Because `sam3_lora_eval.sbatch` hard-codes `CODE=$W/code`, a copy differing only in that line (`CODE=$W/code_v5_9df159bb`) was submitted; the committed sbatch is unchanged.
- Freeze marker `FREEZE.json` (copy in `results/sam3_lora/v5/FREEZE.json`, kept untracked until the run ended): `{"commit": "9df159bbcd7beca9d1863621fa0e616cf17b2b78", "adapter_sha256": "aa54f267c0482b5acae3deb5fc7a08d90ae7de9751e518be288981ccca5abb3f"}`. The adapter sha was recomputed on the cluster and matched; the marker validated at every dump, run and score stage of both arms.
- Jobs (both arms: one fresh stock dump, one lora dump, same commit): dumps 34893599 (stock) and 34893600 (lora); `run_meal` replays 34894249 (stock) and 34895529 (lora); scores 34895607 (stock) and 34896154 (paired); failure analysis 34896691. No failures, no reruns, no output inspected before scoring. 150 scenes, 509 GT items, 0 errors, one commit and numerics for both arms.
- Read-off (Amendment 9): `paired_strict_lora_minus_stock` = +2.54 [-2.95, +5.80] (seed 0, 10,000 resamples, confirmed in the JSON); 2D multi 0.0758 (LoRA) vs 0.1464 (stock); GT merged share 8.64 % vs 16.70 %. Condition (1) fails (upper bound +5.80 is not below 0); conditions (2) and (3) hold.
- **Verdict: DO NOT ADOPT.** v5 is now spent: it has been scored for both arms and looked at, and must not be reused as a held-out test for any further candidate. The scores are final.
- After the verdict: the failure analysis (`failure.py` strata and a seen / unseen name split, `failure_seen.py`, added after the run) was run on v5; it is descriptive and cannot change the verdict. Real-food keyframes (section 11) remain pending (parked by the user).
