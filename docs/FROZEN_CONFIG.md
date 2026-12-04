# FROZEN-1: the one frozen, plate-only, fully automatic end-to-end configuration

Track MAIN/frozen, 2026-12-03. Nothing is tuned here: every component is taken at the setting its own study chose; this document is integration, exact documentation and verification.
Code: `pipeline/eval/frozen_{config,run,gpu,a1,score}.py`, tests `pipeline/tests/test_frozen.py`, `test_frozen_score.py`, jobs `scripts/bouchet/frz_*`. Results of the DEV dry run: `results/frozen/dev/`.
Scope: plates only (CLAUDE.md, owner's rule 2026-12-03); DEV only (scene number N % 4 in (0, 1), plate subset of the DEV-40 list: 21 scenes, 66 scored items). The sealed nightgen2 CONFIRM set was not read, scored or viewed.

## 1. The chain as it is actually wired (read from the code, not assumed)

### 1.1 The shipped chain (arms BASE and CAP): `foodscan.main.run` -> `run_meal._run`

1. `Scan(scan_dir, poses)`, **pose refinement** (default ON; the SAM masks do not exist yet, so the refinement runs without the silhouette term / object rule: "depth-only"), `view_policy` (fuse stride, confidence gate), TSDF **fuse**, support-plane fit.
2. **Names first.** `naming.name_scan(food_crops(pick_frames(scan, 3), points_above_plane(pts, plane, 0.01)), vote=True)`: Qwen3-VL-8B (vLLM, `OPENAI_BASE_URL`) sees 3 crops around the 3D food footprint and lists the foods; `require_names`: no specific name = `NamingFailed`, the scan stops before SAM 3. These names are the **SAM 3 prompts**.
3. **Plated gate** (here forced on, see 4.2): `merge = "none"`, generic prompt `"single food item"`, learned correction (OFF in every arm here).
4. `segment_scan` (SAM 3 image mode, every rgb frame, image side 1008): prompts = generic key + `prompt_names(names)` + plate / bowl / cup + fork / knife / spoon / napkin / phone; thresholds generic 0.3, names 0.2 (vague one-word names 0.3), aux 0.3; per-frame `refine_frame`, 3D co-vote linking. **An instance's name is the name prompt that covers its pixels** (`name_generic`): the name is decided here, by SAM's name prompts.
5. `lift_for_meal` (cos + quality weights) -> per-point labels, `merge none` (instances stay as lifted).
6. Per item: support surface (support-local ring, `dish_surface` flat), **carve / plane-closing gate** (`auto`), derived shell model, hidden-volume `frac`, `item_volume_result`. **The name enters the volume stage only through `kind`** (`infer_kind(name)`): for a carved item `mass_volume_ml = carved x 1.28` if kind is `single`, else `carved`; the carved volume itself (`volume_ml`) does not depend on any name.
7. `estimate_mass(name, kind, mass_volume_ml, ...)` (whole-item material density for kind `single`, bulk table otherwise), nutrition table `local_per100g(name)` (L1b matching), then `main._nutrition_fallback` for names without a row (LLM ingredient breakdown through the vLLM endpoint, else the flagged generic median).

### 1.2 FROZEN-1 (arms SEG, FROZEN1; NAM8 and ORN_* are variants of the name source)

A5 names INSTANCES, so instances must exist before the names; P8 and A1 take a name SET with counts, so the names must exist before them. The chain therefore has two SAM 3 passes (same model, same frames, same prompts; the detections of pass A and B are stored and replayed on CPU):

| step | stage | where | input -> output |
|---|---|---|---|
| 0 | capture | scan | stock ring (24 frames) + 8 low frames at 20 deg elevation (arm T2); the scan directory is all the chain sees |
| 1 | pass A | GPU `frozen_gpu dump` | SAM 3 on every frame with the generic phrase + aux prompts (no names) -> dump |
| 2 | instances | CPU `frozen_run lift-a` | the shipped path (pose refinement, fuse, lift, `merge none`) replayed on dump A with `names = []` -> kept items = the instance set, masks, mask ids |
| 3 | bundle | CPU `frozen_run bundle` | `name3d_prep.build_scene3d`: per instance 5 visibility-chosen views (dim crops, 896 px) + geometry, from exported poses |
| 4 | **A5** | GPU `frozen_gpu a5-embed`, `a5-vlm` | SigLIP 2 So400m: mean of the 5 normalised view embeddings vs the text embeddings of V1 (template "a photo of {}, a type of food.") -> top-10; MiniCPM-V 4.6 (vLLM, temperature 0, JSON schema = enum of the 10) chooses one -> **one name per instance** |
| 5 | name set | CPU | distinct A5 names (first-seen order); **count of a name = the number of pass-A instances A5 gave it** |
| 6 | pass B | GPU `frozen_gpu dumpb` | SAM 3 on the A5 names that dump A does not hold |
| 7 | **P8a** | CPU `build_p8_dump` (`eval.sp2_filter.filter_dets`, cfg `{"topk": "count"}`) | per frame and name keep the k best detections, k = the count of step 5; generic and aux prompts untouched |
| 8 | shipped path | CPU `frozen_run run` | `foodscan.main.run` replayed on the P8a dump with the A5 name list as the SAM prompts and the plated stack, learned correction OFF -> lift, instances (names = SAM co-vote, preliminary), volume (carve / plane gate as shipped), mass, kcal |
| 9 | **A1** | CPU `frozen_a1.assign_names` (`heat_field.load_cloud / evidence`, `heat_name.evidence_matrix / solve`) | heat evidence over the P8a dump for the name set -> count-constrained Hungarian assignment of the name set to the kept instances of step 8 (an extra instance joins its best name) -> **final name per item** |
| 10 | re-price | CPU `frozen_run._reprice` | rename the items; `kind` from the A1 name; `mass_volume_ml = carved_mass_volume(carved, kind)` (plane-closed items keep their envelope); `estimate_mass`; nutrition table (`main._price`); LLM fallback for unpriced names (`frozen_run price`) |

So the name flows: A5 (per instance) -> name set and counts -> SAM prompts and P8a's k -> A1 slots -> final name -> kind, density, kcal. **It never touches the carved volume** (`volume_pipeline_ml`).
`NAM8`: steps 4-5 replaced by the shipped 8B namer's name set (`prompt_names(name_scan(...))`, count 1 for every name: the namer returns a set without multiplicities); steps 6-10 unchanged (the dump already holds the 8B-name prompts, no pass B). `ORN_*` (diagnostic): the GT name set and GT counts instead of A5. `GTM_*` (diagnostic): GT instance masks and GT names through the shipped path (the volume ceiling of the segmentation).

## 2. Component table (exact values)

| # | component | value | source (doc, section) | code path | models / checkpoints |
|---|---|---|---|---|---|
| 1 | capture | stock ring 24 frames + 8 frames at 20 deg elevation (arm T2), camera 0.30-0.38 m from the dish centre; real scans: the frames the scan has | docs/LOW_RING.md 0.3, 1.9 | the scan directory (`$S/lowring/arms/T2/scans/<scene>`); `frozen_config.T2_SPEC` | simulated `iphone_v2` LiDAR |
| 2 | poses, depth | exported (ARKit) poses, shipped pose refinement (`POSE_REFINE_DEFAULT_KW`: stride 2, win 5, w_sil 1, w_obj 1, rule object; depth-only when no masks yet), depth as exported ("rung B"); `poses = arkit` | docs/SURFACE_BIAS.md, docs/POSE_DEPTH_REFINE.md, docs/LOW_RING.md | `foodscan.main.SETTINGS` via `frozen_run.shipped_kw` | none |
| 3a | SAM 3 | image mode, floor 0.05, <= 60 detections per prompt, image side 1008, generic phrase `"single food item"` (keys `food` and `single food item` hold the same detections), pipeline thresholds unchanged (generic 0.3, name 0.2, aux 0.3) | docs/SAM_PROMPTING.md "Fixed protocol" | `frozen_gpu.dump_prompts`, `foodscan.segment` | `facebook/sam3`, `sam3.pt` sha256 9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e |
| 3b | P8 | **P8a**: keep per frame and name the k best detections, k = the count of the name (`{"topk": "count"}`, no score ratio) | docs/SAM_PROMPTING.md Addendum 1 (arm), Addendum 3 / Results (adopted), "Recommended dump configuration" 1 | `eval.sp2_filter.filter_dets`, `frozen_run.build_p8_dump` | none |
| 3c | A1 | `{"agg": "p", "beta": 3.0, "d0": 0.0, "f_bi": null, "tau_bg": null}`, per-name rescale ON (95th percentile over the foreground points), eps 0.02, c_t 0.3, heat field `HEAT_CFG` (depth tol 0.01, dist_ref 0.35, floor 0.05, ROI r 0.18, h -0.01..0.15) | docs/HEATMAP_CONSENSUS.md Part A (Recommendation: adopt A1), frozen config file | `results/heat/names/frozen.json`, `frozen_a1.py` -> `eval.heat_field`, `eval.heat_name` | none |
| 4 | volume | shipped estimator through `run_meal`: `volume auto` (carve / plane-closing gate as shipped), stock `frac` hidden-volume model, stock carve votes (`CARVE_VOTE_FRAC` 0.05), support-local, `dish_surface flat`; learned correction OFF: items carry `volume_pipeline_ml` (= `volume_ml`) | docs/LOW_RING.md 1.9 ("keep the stock frac and the stock carve vote fraction"), eval.surfbias_run `pipeline_volume` | `foodscan.main.SETTINGS` | `stack_sam_v2.pkl` is NOT used |
| 5 | naming | **A5** = `C2.R.k5.K10.T0`: 5 visibility-chosen views, SigLIP 2 So400m pooled top-10 shortlist over V1 (`vocab.json["table"]`, sha256 2863f3cf1e1b4de2...), MiniCPM-V 4.6 closed choice, no size text, temperature 0, no extra body | docs/NAME_3D.md amendment A5, D8 (freeze, commit 61566951) | `frozen_gpu.stage_a5_embed`, `stage_a5_vlm` (calls `eval.name3d_embed.Siglip2`, `name3d_arms.closed_task`, `name3d_run.Caller2`, `cropname_run.snap`) | `openbmb/MiniCPM-V-4_6` (`model.safetensors` sha256 aa67da5820411176...), SigLIP 2 So400m (`model.safetensors` 9f4f4a49f908ef0c...); `results/frozen/model_hashes.txt` |
| 5b | comparison namer | shipped Qwen3-VL-8B (`naming.name_scan`, 3 food-footprint crops, `vote=True`) | docs/CROP_NAMING.md (shipped), docs/NAME_3D.md B0 is a different (per-instance, 6-call) recipe, NOT this namer | `foodscan.naming` | `Qwen/Qwen3-VL-8B-Instruct`, shards in `results/frozen/model_hashes.txt` |
| 6 | density, kcal | `density_table.estimate_mass`: whole-item material density for kind `single` (material x solid), bulk table otherwise; nutrition table (`local_per100g`, L1b); kcal fallback = LLM ingredient breakdown (Qwen3-VL-8B, cached), then the flagged generic median; FDC online lookup disabled (compute nodes have no internet) | docs/KCAL_E2E_BASELINE.md, docs/REAL_CHECK.md 3(g) | `foodscan.density_table`, `nutrition`, `kcal_fallback`, `main._price` | none |

## 3. ORACLE-INPUT AUDIT: where the end-to-end number can differ from the component studies

Every row lists what was ground truth or hand-supplied in the study and what the automatic chain uses instead. The consequence column says in which direction the end-to-end number is expected to move; these are expectations to be measured by the DEV dry run (section 8) and by the ORN diagnostic rows, not results.

| study | GT / hand-supplied input in the study | what FROZEN-1 uses instead | consequence |
|---|---|---|---|
| **P8** (SAM_PROMPTING) | (a) the SAM **name prompts were the oracle names** of the scene (`samlift_dump.prompts_for`, GT `instances.json`); (b) **k = the oracle count** of each name (`sp2_filter.scene_counts`); (c) the lift ran with `names = oracle names`, so instance names, `kind` and density came from oracle names; (d) GT masks only for scoring; (e) 40 DEV scenes incl. 19 bowls, 122 items | A5's names and counts: prompts for the names A5 chose, k = the number of instances A5 gave the name; kind and density from the A1 name | a wrong or missing name has no prompt that fires on its food; a wrong count truncates detections (k too small) or leaves them (k too large); P8's 66 -> 83 % own-name gain was measured with perfect prompts |
| **A1** (HEATMAP_CONSENSUS Part A) | **the oracle name set AND the per-name counts** (manifest `items[].name`) = the only GT-derived input; the instance set H0 came from a run whose prompts were the oracle names; selection on 25 single-dump DEV scenes (67 units), LOSO 91 %, TEST 29 scenes; A1 never saw a name set containing a wrong name | the A5 name set and counts; the instance set from the P8a-filtered dump with A5 prompts | A1 is a **permutation** of the name multiset when instances = slots: it fixes placement, not naming; with a wrong name in the set it can also move a correct name onto the wrong instance (not studied); the 94 / 89 % are conditional on a correct set |
| **A5** (NAME_3D) | (a) condition GT: **GT instance masks**; condition SAM: instances of a stored earlier end-to-end run (`vlm` arm: the 8B names as SAM prompts, plated stack, learned correction ON); (b) truth names, `price` / `exact` scoring and the item-to-GT assignment are GT; (c) the configuration was **selected on DEV among 363 (model, arm) configurations** (winner's curse: DEV +13.1, TEST +5.0 over the 8B B0, not significant); (d) the 29 TEST scenes had been scored by earlier studies; (e) vocabulary V1 = the nutrition-table name list (not GT), but all study foods were category-members of it | the pass-A instances (generic prompt alone, `merge none`); no GT | instances without names are the cleaner input (fewer name-driven splits), but a fragment or a merged blob is named as one food; instances with fewer than 5 visible frames get fewer views; fresh families absent from V1 cannot be named exactly |
| **lowring T2** (LOW_RING) | **GT masks and oracle names** at every rung; B rung = exported drifted poses and simulated noisy depth (a **simulator property**: per-frame drift, `iphone_v2`); camera placement of the low frames used the generator spec (dish centre, rim clearance, clutter cylinders); truth = mesh volumes; `frac` stock; 21 plate scenes, 66 items | SAM instances; real scans: whatever frames the capture has (the low ring is a capture protocol the user must perform; not evaluated on real data) | the -2.3 [-9.9, +2.5] at rung B is a GT-mask number; with SAM masks it can move by +-1-2 points (masks) and the sign of drift effects is simulator-specific |
| **kcal rule** (KCAL_E2E_BASELINE, REAL_CHECK 3(g)) | **GT names** in the `gtnames` / `gtmasks` arms and in the real-scan check (oracle names kiwi / sweet potato); truth kcal / mass = the MetaFood3D sheet, whose kcal per 100 g **equals the FNDDS row our table is built from (circular, optimistic)**; 29 of 223 true names have no table row; real check: 2 foods, handbook densities, weighed masses, N = 4 | kind, density and kcal per gram from the A1 name through the same table; LLM fallback / generic median for names without a row | with a wrong name the density AND the kcal per gram change; the DEV kcal error is a lower bound for real food (circular truth) |
| **pose / depth (rung B)** | simulated drift and noise; real scans have ARKit poses and LiDAR | exported poses + shipped refinement | unchanged between arms |

Not an oracle input but a difference to note: the studies used `volseg_run` / `eval.kcal_e2e_run` harnesses; the chain here calls `foodscan.main.run` itself (patched only for the stored names / replayed SAM detections, learned correction off, FDC online off).

## 4. What is fixed and what is a choice made here (deviations, reported prominently)

### 4.1 Implemented as stated
Capture T2; rung B poses; SAM 3 + P8a + A1 at the frozen configuration files; stock volume stage, learned correction off; A5 exactly as frozen; the shipped density / kcal rule.

### 4.2 Deviations and interpretations (each one flagged for the planner)
1. **P8 setting.** `docs/SAM_PROMPTING.md` Addendum 3 formally froze **Ca = P8a o P3fg** (SAM 3 exemplar refinement before the top-k filter). The brief names only the top-detection filter, and the doc itself recommends P8a alone (CPU only; P3fg adds +0.8 pp DEV / 0 on TEST own-name accuracy, n.s., at +17 s GPU per scene). **FROZEN-1 uses P8a alone; P3fg is not included.** `frozen_config.P8_CFG` says so.
2. **Two SAM 3 passes.** The brief lists SAM 3 + P8 + A1 as segmentation and A5 as naming; A5 names instances while P8 / A1 need the name set, so pass A (generic prompt) comes first (section 1.2). The instance set A5 names is the pass-A lift, not the final lift (the final lift is built on the P8a dump with the A5 prompts and can differ by a fragment).
3. **Plated stack forced on in every arm** (as `eval.kcal_e2e_run` did, `plated_stack=True`): the capture app writes `scanMode plated` for plate scans; the auto gate would turn it on for >= 2 distinct names anyway. BASE is therefore the V0 baseline of KCAL_E2E_BASELINE with the learned correction OFF, not the single-item path. The real-scan gate g1 uses `merge name` (REAL_CHECK defaults) because the table T2 was made that way (stored masks, sweet potato in two mask ids).
4. **BASE comparator namer.** "Its baseline B0": NAME_3D's B0 is a per-instance 6-call recipe; the BASE arm needs the namer the shipped pipeline runs, `naming.name_scan`. BASE / CAP / NAM8 use that.
5. **NAM8 counts.** The shipped namer returns a set; every name gets count 1 (P8a k = 1, one A1 slot each; surplus instances join their best name). docs/CONFIRM_PREREG.md 2.1 leaves the counts to "those of the shipped 8B namer".
6. **Instance without an A5 answer** (cannot happen with the enum schema; guarded): it contributes no name and no prompt. **Naming failed** (no specific name) = shipped behaviour: `status naming_failed`, no items, a crash row for the scorer.
7. **FDC online lookup disabled** (`Nutrition.lookup` patched to raise) in every arm: the cluster has no internet, so the online path never contributed to any earlier number either.
8. **kcal fallback** is run in a separate GPU stage (`frozen_run price`, vLLM Qwen3-VL-8B, one cache file for all arms) so that the same unknown name gets the same kcal per gram in every arm.

## 5. Models, vocabulary, versions (hashed at sealing)

SAM 3 `facebook/sam3` (`sam3.pt` sha256 9999e2341ceef5e136daa386eecb55cb414446a00ac2b55eb2dfd2f7c3cf8c9e = `SAM3_WEIGHTS_SHA256` of the dump scripts); Qwen3-VL-8B-Instruct (4 safetensors shards); MiniCPM-V 4.6 (`openbmb/MiniCPM-V-4_6`, local dir `$S/name3d/models/minicpmv46`); SigLIP 2 So400m (`$S/name3d/models/siglip2_so400m`); vocabulary `$S/name3d/b0/vocab.json` (`table` list = V1). Full list with sha256 and the server versions: `results/frozen/model_hashes.txt` (written by `scripts/bouchet/frz_hash.sbatch`). vLLM: served with `--max-model-len 16384 / 20000 --max-num-seqs 64`, `VLLM_USE_FLASHINFER_SAMPLER=0 VLLM_USE_DEEP_GEMM=0`.

## 6. Commands

Environment on Bouchet (CLAUDE.md): `S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`, `P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36`; deploy a commit with `bash scripts/bouchet/frz_deploy.sh <sha>` (prints `$S/frozen/code_<sha8>`).

**One scan directory (simulated or real) -> name, volume, mass, kcal per item** (single entry point; one GPU job runs every stage, FROZEN1 and BASE):
```
bash scripts/bouchet/frz_scan.sh $CODE /path/to/scan_dir $S/frozen/scan_out            # prints the job id
python -m eval.frozen_run show --root $S/frozen/scan_out --arm FROZEN1                    # name / volume mL / mass g / kcal per item; BASE the same with --arm BASE
```
The two real scans of the thesis: `bash scripts/bouchet/frz_scan.sh $CODE $P/geom_real/scans/20261017_212836_scan $S/frozen/scan_212836` (and `..._213105_scan`).
Result files: `$ROOT/runs/<arm>/<set>/<scene>.json` (+ `.lift.npz`); items carry `name`, `volume_ml` (= `volume_pipeline_ml`), `mass_g`, `kcal`, `kind`, `nutrition_provenance`.

**A scene list, every arm, scored** (THE command; `CONFIRM_CMD` of docs/CONFIRM_PREREG.md 8.2; to be run once on the sealed set, NOT by this track): lists `T0.txt` (stock scans) and `T2.txt` (T2 scans) with lines `<set><TAB><scan dir>`, same scenes in the same order:
```
bash scripts/bouchet/frz_all.sh $CODE $ROOT $LISTDIR [SEAL.json]        # ROOT must not hold a RUN_MARKER; creates it atomically; with SEAL.json every hash of section 7 is verified first
```
It submits one dependency chain `frz_verify -> frz_prep -> frz_gpu_a -> frz_mid -> frz_gpu_b -> frz_fin -> frz_kfb -> frz_score`; the last job id is in `$ROOT/LAST_JOB`; the scorer is `python -m eval.frozen_score all --root $ROOT --out $ROOT/score [--meta META.json --verify-rows rows.sha256]` (writes `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`, `summary.json`, `summary.md`). `SCORE_ARGS="--meta META.json"` passes the manifest metadata. Variants (`v3b_nom`, `v3b_high`): run the same command once per variant root.
**Per-scene time limit** (`frozen_config.SCENE_LIMIT_S`): **3600 s per (arm, scene) cell of a CPU stage, 7200 s per scan of a GPU stage**; a time-out raises `SceneTimeout`, the cell becomes a crash row (pipeline failure, docs/CONFIRM_PREREG.md 8.4). DEV cells took 80-300 s (CPU) and ~1 min (SAM 3 dump).
DEV dry run (what was run): `bash scripts/bouchet/frz_all.sh $S/frozen/code_fb43438f $S/frozen/dev $S/frozen/dev_lists`; scoring: section 8.

Stage by stage (what the chain runs): `frozen_run prep|lift-a|bundle|run|price|show`, `frozen_gpu names8b|dump|dumpb|a5-embed|a5-vlm`, `frozen_score all|rows|stats|gates|hash-rows|dev-meta`; every stage is resumable and takes `--shard / --nshards` where it is CPU work.

## 7. Files that define FROZEN-1 (sha256; re-hashed at sealing)

`python -m eval.frozen_config hashes` prints `{"files": {path: sha256}}` for the table below plus every `pipeline/foodscan/*.py` (the fingerprinted shipped pipeline); `python -m eval.frozen_config verify SEAL.json` compares. The snapshot of this commit is `results/frozen/frozen1_hashes.json`.

<<HASHES>>

## 8. Regression gates and the DEV dry run

<<RESULTS>>

## 9. What is deliberately NOT included

| item | why (one line) | source |
|---|---|---|
| learned volume correction (`stack_sam_v2.pkl`) | a single global bias does as well on held-out categories; on the two real scans it made all four volumes 21-31 % low; learned correction is OFF in every arm | docs/CORRECTION_REFIT.md audit outcome; docs/REAL_CHECK.md T2 |
| plane closing as the default | at rung B the `auto` gate already sends 31 % of the items (38 of 121) to plane closing, a different estimator with signed -8.4 %; the gate stays as shipped | docs/SURFACE_BIAS.md, docs/LOW_RING.md 0.3 "Path" |
| Gaussian splat (renders, export, SAM 3 on renders) | stage B: no arm adopted, novel-view arms harmful; stage A / D give a point cloud for the CLS track only | docs/SPLAT_FUSION.md |
| SAM 3D (volume or completion) | as the volume +11.8 points worse on TEST; as features null; the underside completion gained only on bowls (plates -0.1 [-1.4, +0.6] at NP, COORDINATION.md 2026-12-03 19:35) | results/sam3d_plated/RESULTS.md, docs/CORRECTION_REFIT.md A, docs/SPLAT_FUSION.md |
| extra pose / depth arms (ICP, depth odometry, pose-graph, COLMAP SfM, gravity anchor, smoother depth) | better poses or depth edges do not lower volume error; the shipped refinement stays | docs/POSE_DEPTH_REFINE.md 7, docs/REAL_CHECK.md 3(c), docs/GS_RECON.md |
| P3fg exemplar refinement | naming gain on top of P8a not significant (+0.8 pp DEV, 0 TEST) | docs/SAM_PROMPTING.md Addendum 3 / Results |
| complete-coverage captures (T6, 48 / 64 frames) | nothing over T2 on plates, 8 points worse at rung B in the simulator (per-frame drift) | docs/LOW_RING.md 1.9 |
| A2 priors, H6 / H2 / H3 heatmap volume | A2 not better than A1; heatmap volume arms worse than naming by heatmap | docs/HEATMAP_CONSENSUS.md Part A, Part B |
| size text, Bayes view fusion (A4), pure 3D models (Uni3D, PointLLM) in naming | not qualified / worse | docs/NAME_3D.md |

## 10. Prereg mismatches (docs/CONFIRM_PREREG.md section 3 vs `frozen_score.py`)

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (`samlift_freed.overlap` skips it); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ("no usable lift") so one degenerate cell cannot block the scoring; the number of such cells is printed.
* 3.4: `any_mass_suspect` is read from `--meta` (manifest); DEV scenes have no flag (all count as not suspect; S7 equals the main kcal row on DEV).
* 3.8: `family`, `family_fresh`, `mesh_in_old_pool`, `volume_source`, `recipe`, `variant` come from `--meta`; for DEV they come from the existing lowring item table (`frozen_score dev-meta`: recipe v1, variant iphone_v2, family = the item's food name, convexity from the table); freshness flags do not exist for DEV (left empty).
* M8: convexity is computed from `gt/points.npz` (+ underside) as `surfbias_run` does and asserted equal to the table value on DEV (test `test_convexity_matches_the_lowring_item_table`).
* S1 / S2 are run by scoring variant roots separately; S9 needs `confirmcap_summary.json` and is not implemented in the scorer.
* P2 of 8.1 (the glue reproduces `honest_metric`): `rows_scenes.csv` carries `hm_strict_diff_items` = the number of GT items whose strict APE differs between the scorer's rows and `honest_metric.scene_rows` on the same run (they can differ only with fragments: `honest_metric` lets the last fragment win).
