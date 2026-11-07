# Challenges, root causes, fixes (midterm draft)

Evidence is cited as a file, commit or cluster log (`LOGS` = `/nfs/roberts/project/cpsc4900/cpsc4900_njl36/logs/` on Bouchet). Items marked [inferred] are my reading of the code and logs, not something the log states.

## A. Cluster and environment

### A1. Bad GPU node a1127u05n01 (always `--exclude`)
- Symptom: Nutrition5k jobs died with `torch.OutOfMemoryError ... GPU 0 has a total capacity of 79.18 GiB of which 44.75 MiB is free. Process 572305 has 72.08 GiB memory in use` (`LOGS/n5k1bvit-29896458_*.out`, `n5k1bvit-29897457_*.out`); vLLM refused to start with `Free memory on device cuda:0 (6.46/79.18 GiB) on startup is less than desired GPU memory utilization (0.85, 67.3 GiB)` (`LOGS/vllm-29894554.log` and others).
- Root cause: GPU 0 on that node held a stray 74 GB process (pid 571610) that was not ours (`LOGS/diag_gpu-29898966.out`: 73870 MiB used before our job started). Separately, two jobs on the a1127* H100 nodes both landed on cuda:0 although Slurm assigned different GPU indices, because `CUDA_VISIBLE_DEVICES` was unset.
- Fix: `#SBATCH --exclude=a1127u05n01` in every GPU sbatch (`n5k_sweep`, `n5k_phase3`, `naming_bench`, `naming_mv_qwen`, `sam3d_*`); a pre-flight check that exits with code 3 if the assigned GPU already has more than 2000-2048 MiB in use; and explicit binding `CUDA_VISIBLE_DEVICES=${SLURM_STEP_GPUS:-$SLURM_JOB_GPUS}` when unset.
- Lesson: check `nvidia-smi` memory at job start and fail fast; a shared node can have an orphan process that Slurm does not know about. New sbatch files must copy the exclude line.

### A2. vLLM GPU memory (`gpu_memory_utilization`)
- Symptom: same ValueError as A1. vLLM reserves `gpu_memory_utilization` x total memory at startup (0.85 x 79.18 GiB = 67.3 GiB) and aborts if less is free.
- Root cause: the 0.85 setting is fine on an empty GPU, but not when another process holds memory (A1). The failure looks like a vLLM configuration error rather than a node problem.
- Fix: the final scripts keep `--gpu-memory-utilization 0.85` with `--max-model-len 8192` (16384 for multi-view) and `--max-num-seqs 64`, and rely on the exclude plus the pre-flight check. Lowering utilization is the fallback if a GPU is shared. The server runs inside the job and is killed in an `EXIT` trap, including its EngineCore child, so it does not hold the GPU while the embedder runs.
- Lesson: when this error appears, read the "Free memory" numbers first; they show whether the setting or the node is at fault.

### A3. nvcc / FlashInfer JIT build failure
- Symptom: vLLM engine crashed compiling FlashInfer kernels (`LOGS/vllm-29894554.log`, `vllm-29896130.log`, `vllm-29896953.log`; the failing command is a pip-installed `nvidia/cu13/bin/nvcc` JIT compile). SAM 3D environment build failed with `RuntimeError: Could not find nvcc and default cuda_home='/usr/local/cuda' doesn't exist` (`LOGS/sam3d_env-29893158.out`).
- Root cause: compute nodes have no CUDA toolkit; FlashInfer's sampler, DeepGEMM and (on Blackwell B200) attention kernels are JIT-compiled at runtime and need a matching `nvcc`. SAM 3D's CUDA extensions (pytorch3d, kaolin) need nvcc at build time.
- Fix: in the naming scripts, `VLLM_USE_FLASHINFER_SAMPLER=0` and `VLLM_USE_DEEP_GEMM=0`, and restrict the partition to Hopper (`gpu_h100,gpu_h200`) because B200 needs the JIT path. For SAM 3D, install on a CPU node into a conda env with `CUDA_HOME=$CONDA_PREFIX FORCE_CUDA=1 TORCH_CUDA_ARCH_LIST="8.0;8.6;8.9;9.0"` (`sam3d_install.sbatch`), and compile pytorch3d separately and offline from sources cloned on the login node (`sam3d_install_login.sh`, `sam3d_build.sbatch`). torch 2.5.1+cu121 has no Blackwell kernels, so SAM 3D runs on H100.
- Lesson: decide the GPU architecture before choosing an inference stack; anything that JITs on first use will fail on a node with no toolchain.

### A4. SAM 3D sbatch needs `export CONDA_PREFIX=$P/envs/sam3d`
- Symptom: `KeyError: 'CONDA_PREFIX'` at `os.environ["CUDA_HOME"] = os.environ["CONDA_PREFIX"]` (`LOGS/sam3d_test-29909334.out`).
- Root cause: the job runs the env's python by absolute path (`$P/envs/sam3d/bin/python`) without `conda activate`, so `CONDA_PREFIX` is unset, and a SAM 3D module reads it.
- Fix: the sbatch files export `PATH`, `CUDA_HOME`, `CONDA_PREFIX` and `LD_LIBRARY_PATH` for `envs/sam3d` before calling python (`sam3d_test.sbatch`, `sam3d_real.sbatch`, `sam3d_real_more.sbatch`).
- Lesson: calling an env's python directly does not replicate activation; set the variables the code expects.

### A5. MoGe weights offline (compute nodes have no internet)
- Symptom: `huggingface_hub.errors.LocalEntryNotFoundError ... cannot find the requested files in the local cache`, then `hydra.errors.InstantiationException ... moge.model.v1.MoGeModel.from_pretrained` (`LOGS/sam3d_test-29912216.out`).
- Root cause: SAM 3D's pointmap path loads MoGe (`Ruicheng/moge-vitl`) from the Hugging Face hub at run time; the node cannot reach it.
- Fix: download on the login node into the shared cache (`LOGS/moge_dl.sh`: `hf_hub_download("Ruicheng/moge-vitl","model.pt")` with `HF_HOME=$P/checkpoints/hf_cache HF_HUB_DISABLE_XET=1`), then run jobs with `HF_HUB_OFFLINE=1`. The same applies to the SAM 3D checkpoint (`sam3d_weights.sbatch` runs on the `day` partition, which has network access).
- Lesson: every model a pipeline pulls lazily must be pre-fetched; set `HF_HUB_OFFLINE=1` so a missing file fails immediately instead of hanging.

### A6. Scratch disk quota spike
- Symptom: `cp: cannot create regular file '.../real_alt/meal/20261017_213105_scan/masks/raw/000204.png': Disk quota exceeded` repeated for the whole `masks/raw/` directory (`LOGS/real_meal-29918932.out`).
- Root cause: `run_meal --segment` writes per-frame raw instance maps (`masks/raw/`, used for replaying the lift) for every frame of two scans, on top of the scan copies and Nutrition5k outputs already on scratch; the copy back hit the quota. [inferred: exact quota figure not in the log]
- Fix: `real_meal.sbatch` now excludes `raw/` when syncing results (`rsync -a --exclude raw`), and old outputs are deleted before copying (`rm -rf $OUT/masks`). The job was re-run (later `real_meal-*` logs).
- Lesson: large replay artifacts stay in node-local or scratch space and are not synced; check `quota` before multi-scan jobs. Scratch has a 30-day purge, so anything needed for the thesis is copied to `results/`.

### A7. Partial output of Nutrition5k Phase 2 array tasks: `KeyError: 'val'`
- Symptom: 7 Phase 2 tasks ended with `KeyError: 'val'` at `summary["val"].items()` (`LOGS/n5kp2-29896459_*.out`, `n5kp2-29897458_4.out`).
- Root cause: Phase 2 trains on all labelled data (`--full`), so there is no validation set and `summary["val"]` is never set; the final print assumed it exists. It runs after `summary.json` is written [inferred from `n5k_train.py` order], so training outputs were produced but the task was marked failed.
- Fix: the print is guarded by `if val:` (uncommitted diff in `pipeline/eval/n5k_train.py`), and `n5k_sweep.sbatch` copies results back in an `EXIT` trap so outputs survive a failing exit.
- Lesson: check every code path for the "no validation" configuration, and confirm that a non-zero exit actually lost data before rerunning.

### A8. Ambiguous unlabeled log output in `real_n5k` ("two DONE estimates")
- Symptom: the job log printed four `DONE` lines with different mass estimates (172.3 g / 251 kcal and 141.7 g / 210 kcal for what looked like the same scan), which read as a contradiction.
- Root cause: no bug. The job runs 2 scans x 2 assumed camera heights (0.319 m intended; 0.359 m sensitivity check). The `DONE` line did not name the scan or the height.
- Fix: the print now labels scan and `cam_h`; the summary is in `results/real_alt/n5k/summary.json`. The 0.319 m values are the ones to quote.
- Lesson: label every result line with all of its inputs.

## B. Data handling

### B1. Half-uploaded scan
- Symptom: a scan copied to the cluster (or off the iPad) with fewer frames than were recorded produces fusion and lift results that look plausible but cover part of the orbit.
- Root cause: transfer (Files/AirDrop/rsync) interrupted; nothing in the scan folder says it is incomplete except the frame count.
- Fix and check: before running anything, compare `ls rgb | wc -l` with `savedFrames` in `meta.json`. For the demo scans: 20261017_212836_scan has 292 and 20261017_213105_scan has 207, and both match. Re-sync with `rsync` if they differ.
- Lesson: add the check to the loader as an assertion. [TODO: not implemented in `loader.py` as of this draft; the details of the incident that prompted this note were not found in the logs or reports.]

### B2. ARKit tracking runaway
- Symptom: metres of fake straight-line motion with `trackingState == normal`; first real scan had a 374 cm first-vs-last misalignment.
- Root cause: unconfirmed (OS regression, texture-poor table, or fast motion). An Apple forum report of drift on LiDAR devices in iOS 26.4+, fixed reportedly in 26.6.1, did not hold on our 26.6.1 iPad.
- Fix: app guards (reset, readiness gate, HUD, auto-stop) and a pipeline fallback (`arkit_runaway()` then features-ICP with table drop). The fallback is worse than ARKit on healthy scans, so it is used only when flagged. Self-consistency metrics are noisy (single runs differ by several cm).
- Lesson: no fiducial boards by choice, so validation needs known-volume objects.

## C. Evaluation and pipeline bugs

### C1. Empty food names
- Symptom: the density matcher raised an error when an item had an empty or whitespace name. [inferred: the commit-less fix is a 1-line guard in `density_table.py`.]
- Root cause: `qlast = q.split()[-1]` raised `IndexError` on an empty query; empty names arise when SAM 3 / VLM returns no usable name, or after simplification removes generic words.
- Fix: `(q.split() or [""])[-1]` (uncommitted diff in `pipeline/foodscan/density_table.py`). Related guards: `BANNED_PROMPTS` (food, dish, meal) and the `GENERIC` set in `naming.py` so category words are not used as names.
- Lesson: validate names at the stage boundary; an empty name should produce a flagged low-confidence item, not an exception.

### C2. Infinity `pct_err` from zero targets
- Symptom: `"pct_err": Infinity` in the naming benchmark summaries (93 and 20 occurrences in the `nm_*` and `naming_mv*` logs), and unusable percentage errors in `summary.json`.
- Root cause: percentage error is `abs(pred - true) / true`; some ground-truth values are zero (for example dishes or items with zero kcal/g), so the ratio is infinite and any mean over it is infinite. [inferred from the field name and values; the divide site was not re-checked]
- Fix: report MAE (kcal/g) instead of percentage error for naming. For the Nutrition5k models the metric is MAE divided by the split mean, which is defined when individual targets are zero.
- Lesson: use the mean-normalised MAE (sum of errors over sum of targets) when targets can be zero.

### C3. 0 kcal in the meal pipeline
- Symptom: `run_meal` results reported 0 kcal and 0 macros per item and in the total.
- Root cause (resolved): `run_meal.py` wrapped all nutrition work in `if nutrition and items:`; `real_meal.sbatch` passed `--no-nutrition`, so per-item kcal and macros were never set, and the total used `it.get(k, 0.0)`, which turned missing values into 0.0 silently. The old path also needed the online USDA FoodData Central API, which compute nodes cannot reach; `fdc_cache.json` was excluded from sync and held only rice and chicken.
- Fix: `data/nutrition_local.csv` (21 foods, USDA FDC per 100 g, with a source column) and `nutrition.local_per100g()` (exact match, then longest whole-word match); `run_meal` uses the local table first, FDC only as fallback, and emits `None` plus a warning instead of 0. [Status: working-tree changes to `nutrition.py` and `run_meal.py`, not committed at the time of writing.]
- Verified end to end in demo job 29970341: both scans report non-zero kcal and macros per item and in the totals, with `nutrition_source` recorded from the local table (RESULTS.md section 7).
- Lesson: never default a missing value to a valid-looking number; remove `--no-nutrition` from the sbatch when nutrition is wanted.

### C4. SVD out of memory in SAM 3D analysis
- Symptom: `numpy._core._exceptions._ArrayMemoryError: Unable to allocate 1.42 TiB for an array with shape (442338, 442338)` (`LOGS/sam3d_real-29926504.out`, `analyze_real.py` line 129).
- Root cause: `np.linalg.svd(Va - Va.mean(0))` on a 442k-vertex mesh computed the full N x N `U` matrix; only the 3x3 right singular vectors were needed.
- Fix: `full_matrices=False` and a subsample (`Va[::50]`) for the principal axes (current `analyze_real.py` line 145). The analysis was split into a CPU-only job so it can be re-run without a GPU (`sam3d_real_analyze.sbatch`, `day` partition).
- Lesson: pass `full_matrices=False` whenever only the small factor is needed; keep CPU analysis separate from GPU inference.

### C5. Density: wrong mass for whole items
- Symptom: real-scan masses were 22-41% low although volumes were close (kiwi 104-121 mL vs about 90 mL, sweet potato 271-287 mL vs 252 mL).
- Root cause: `SIMPLE_NAMES` mapped "kiwi" to "fruit" before the SAM 3 prompt, and the instance took the prompt as its name; the lookup then classed it `pile` and used the 0.613 g/mL bulk density, which includes air between loose pieces. Earlier runs matched cut rows ("kiwi sliced" 0.761, "sweet potato baked" 0.845).
- Fix (commit c468b01): keep the original name alongside the prompt; infer kind `single` for countable whole items; use `envelope / 1.28 x material density`.
- Result: total mass error against the 365 g meal went from about -32% and -37% (250 g and 230 g) to -6% and -14% (342 g and 314 g; RESULTS.md). The 1.28 ratio was calibrated on synthetic shapes and slightly over-corrects the sweet potatoes.
- Lesson: a hard-coded override (kiwi 1.05, sweet potato 1.0) fit the example but hid the real problem; fix the general rule and replay saved volumes to check it.

### C6. Nutrition5k validation split leaks siblings
- Symptom: validation mean over five targets 11.2 vs test 16.4.
- Root cause: dishes were captured incrementally, so one plate appears under several dish_ids seconds apart; the random validation carve-out keeps siblings in train (median gap to nearest train dish 36 s for val, 255 s for test). Reweighting val to test's gap distribution gives 17.4-17.9, so at least 90% of the gap is leakage (`results/n5k/phase3/val_test_gap.md`).
- Fix: none retroactively (nothing retrained); report only the pre-registered test result and group the next validation split by capture time.
- Lesson: group validation splits by capture session; validation numbers on this split are optimistic.

![Validation mean MAE 11.19 vs test 16.41 (right); reweighting validation to the test capture-time gap gives 17.4 (5 bins) to 17.9 (3 bins). Left: the pre-registered ensemble on the test set.](figures/results_n5k_phases.png)
*Validation mean MAE 11.19 vs test 16.41 (right); reweighting validation to the test capture-time gap gives 17.4 (5 bins) to 17.9 (3 bins). Left: the pre-registered ensemble on the test set.*


### C7. Nutrition5k models do not transfer to iPad scans
- Symptom: the ensemble predicted 142-172 g for a 365 g meal.
- Root cause: domain gap (256x192 LiDAR depth vs RealSense, bare table, lighting), a meal outside the training mass range (training dishes average about 199 g), and sensitivity to the assumed camera height (about 18-19% swing between 0.319 and 0.359 m). Per-model SD is about 10 g, so the error is bias, not noise.
- Fix: none; this is the reason the baseline is secondary and the volumetric pipeline is primary.

![Nutrition5k ensemble (172 g and 142 g) vs the volumetric pipeline (343 g and 314 g) on the 365 g meal: the 2D model is 53% and 61% low.](figures/results_demo_vs_baseline.png)
*Nutrition5k ensemble (172 g and 142 g) vs the volumetric pipeline (343 g and 314 g) on the 365 g meal: the 2D model is 53% and 61% low.*


### C8. Ground-truth inconsistency
- Resolved. Discrepancy: the progress report of 2026-10-17 listed the sweet potato as 280 g (meal 375 g), while `data/demo_truth.json` and the user's brief gave 270 g (meal 365 g) and 252 mL. Nate confirmed 270 g (meal 365 g) on 2026-10-18; the 280 g was an error in the report.

### C9. Both items named "kiwi" (vague prompt claims the sweet potato)
- Symptom: in the demo scans both instances came out as kiwi, so the sweet potato got the kiwi density and nutrition row.
- Root cause: `segment.SIMPLE_NAMES` maps kiwi to the SAM 3 prompt "fruit". The vague prompt "fruit" also fires on the sweet potato (raw name pixels, 212836: fruit 13.4M vs sweet potato 6.3M; 213105: fruit 10.0M vs sweet potato 1.4M). Two places decided wrongly. `refine_frame` (`segment.py`, about line 234) sorted detections by score only, so "fruit" claimed the sweet potato pixels first. `_choose_name` (about line 302) took the pixel majority across frames, but the "sweet potato" prompt fires on only 12-40% of that instance's pixels.
- Fix: specific prompts claim first (sort key `(vague, -score)`); a non-vague name holding at least 10% of the instance's pixels (`SPECIFIC_SHARE = 0.1`) beats a vague name. Check: `pipeline/foodscan/test_specific_beats_vague.py`.
- Evidence: job 29933456 had a partial fix (212836 correct, 213105 still wrong); job 29970341 has both scans correct.
- Lesson: vague prompts used for recall must not win the naming vote.

### C10. "fruit" instead of "kiwi" as the item name
- Symptom: job 29920230 listed the kiwi as "fruit" and the density lookup treated it as a generic pile.
- Root cause: the VLM never ran in `run_meal`; `SIMPLE_NAMES` rewrote kiwi to fruit and the SAM 3 prompt was reused as the item name.
- Fix: keep prompt and name separate (`prompt_origin`, commit c468b01), and name items with the VLM (`naming.name_scan` with the `specific` prompt, generic-word rejection and up to 2 retries; `run_meal --vlm-names`). The demo starts vLLM first and kills it before SAM 3 to free the GPU. Validation job: 29929502.
- Lesson: a name used for the prompt is not the same as the name used for lookups.

## D. Segmentation findings that changed the plan
- Real SAM 3 votes initially left 55% of points unvoted on renders (video mode with oracle names); cause was prompting defaults and the video path, not render realism. Fix: generic "food" at 0.3, simplified names as a second pass, per-frame image inference with 3D linking (unvoted 0.4%, instance mIoU 0.66).
- A refiner trained on synthetic corruption did not predict real SAM 3 failure modes. Lesson from the progress report: validate any synthetic corruption against real failures before training on it.
- No learned refiner or post-process (CRF, fragment merge, PTv3, SAM 3.1, 3D-guided prompts) beat the co-vote lift on instance mIoU; the line was paused 2026-10-16.

## E. Schedule
- Weighed-meal collection (due Oct 4-17) was missed; the first food scans were taken on Oct 17. The only real ground truth is the kiwi and sweet potato pair scanned twice.
