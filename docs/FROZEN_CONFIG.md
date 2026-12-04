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
| 5 | naming | **A5** = `C2.R.k5.K10.T0`: 5 visibility-chosen views, SigLIP 2 So400m pooled top-10 shortlist over V1 (`vocab.json["table"]`, 2404 names, sha256 2863f3cf1e1b4de2...), MiniCPM-V 4.6 closed choice, no size text, temperature 0, no extra body | docs/NAME_3D.md amendment A5, D8 (freeze, commit 61566951) | `frozen_gpu.stage_a5_embed`, `stage_a5_vlm` (calls `eval.name3d_embed.Siglip2`, `name3d_arms.closed_task`, `name3d_run.Caller2`, `cropname_run.snap`) | `openbmb/MiniCPM-V-4_6` (`model.safetensors` sha256 aa67da5820411176...), SigLIP 2 So400m (`model.safetensors` 9f4f4a49f908ef0c...); `results/frozen/model_hashes.txt` |
| 5b | comparison namer | shipped Qwen3-VL-8B (`naming.name_scan`, 3 food-footprint crops, `vote=True`) | docs/CROP_NAMING.md (shipped), docs/NAME_3D.md B0 is a different (per-instance, 6-call) recipe, NOT this namer | `foodscan.naming` | `Qwen/Qwen3-VL-8B-Instruct`, shards in `results/frozen/model_hashes.txt` |
| 6 | density, kcal | `density_table.estimate_mass`: whole-item material density for kind `single` (material x solid), bulk table otherwise; nutrition table (`local_per100g`, L1b); kcal fallback = LLM ingredient breakdown (Qwen3-VL-8B, cached), then the flagged generic median; FDC online lookup disabled (compute nodes have no internet) | docs/KCAL_E2E_BASELINE.md, docs/REAL_CHECK.md 3(g) | `foodscan.density_table`, `nutrition`, `kcal_fallback`, `main._price` | none |

## 3. ORACLE-INPUT AUDIT: where the end-to-end number can differ from the component studies

Every row lists what was ground truth or hand-supplied in the study and what the automatic chain uses instead. The consequence column says in which direction the end-to-end number is expected to move; these are expectations to be measured by the DEV dry run (section 8) and by the ORN diagnostic rows, not results.

| study | GT / hand-supplied input in the study | what FROZEN-1 uses instead | consequence |
|---|---|---|---|
| **P8** (SAM_PROMPTING) | (a) the SAM **name prompts were the oracle names** of the scene (`samlift_dump.prompts_for`, GT `instances.json`); (b) **k = the oracle count** of each name (`sp2_filter.scene_counts`); (c) the lift ran with `names = oracle names`, so instance names, `kind` and density came from oracle names; (d) GT masks only for scoring; (e) 40 DEV scenes incl. 19 bowls, 122 items | A5's names and counts: prompts for the names A5 chose, k = the number of instances A5 gave the name; kind and density from the A1 name | a wrong or missing name has no prompt that fires on its food; a wrong count truncates detections (k too small) or leaves them (k too large); P8's 66 -> 83 % own-name gain was measured with perfect prompts |
| **A1** (HEATMAP_CONSENSUS Part A) | **the oracle name set AND the per-name counts** (manifest `items[].name`) = the only GT-derived input; the instance set H0 came from a run whose prompts were the oracle names; selection on 25 single-dump DEV scenes (67 units), LOSO 91 %, TEST 29 scenes; A1 never saw a name set containing a wrong name | the A5 name set and counts; the instance set from the P8a-filtered dump with A5 prompts | A1 is a **permutation** of the name multiset when instances = slots: it fixes placement, not naming; with a wrong name in the set it can also move a correct name onto the wrong instance (not studied); the 94 / 89 % are conditional on a correct set |
| **A5** (NAME_3D) | (a) condition GT: **GT instance masks**; condition SAM: instances of a stored earlier end-to-end run (`vlm` arm: the 8B names as SAM prompts, plated stack, learned correction ON); (b) truth names, `price` / `exact` scoring and the item-to-GT assignment are GT; (c) the configuration was **selected on DEV among 363 (model, arm) configurations** (winner's curse: DEV +13.1, TEST +5.0 over the 8B B0, not significant); (d) the 29 TEST scenes had been scored by earlier studies; (e) vocabulary V1 = the crop-naming table name list (2404 names, not GT), but all study foods were category-members of it | the pass-A instances (generic prompt alone, `merge none`); no GT | instances without names are the cleaner input (fewer name-driven splits), but a fragment or a merged blob is named as one food; instances with fewer than 5 visible frames get fewer views; fresh families absent from V1 cannot be named exactly |
| **lowring T2** (LOW_RING) | **GT masks and oracle names** at every rung; B rung = exported drifted poses and simulated noisy depth (a **simulator property**: per-frame drift, `iphone_v2`); camera placement of the low frames used the generator spec (dish centre, rim clearance, clutter cylinders); truth = mesh volumes; `frac` stock; 21 plate scenes, 66 items | SAM instances; real scans: whatever frames the capture has (the low ring is a capture protocol the user must perform; not evaluated on real data) | the -2.3 [-9.9, +2.5] at rung B is a GT-mask number; with SAM masks it can move by +-1-2 points (masks) and the sign of drift effects is simulator-specific |
| **kcal rule** (KCAL_E2E_BASELINE, REAL_CHECK 3(g)) | **GT names** in the `gtnames` / `gtmasks` arms and in the real-scan check (oracle names kiwi / sweet potato); truth kcal / mass = the MetaFood3D sheet, whose kcal per 100 g **equals the FNDDS row our table is built from (circular, optimistic)**; 29 of 223 true names have no table row; real check: 2 foods, handbook densities, weighed masses, N = 4 | kind, density and kcal per gram from the A1 name through the same table; LLM fallback / generic median for names without a row | with a wrong name the density AND the kcal per gram change; the DEV kcal error is a lower bound for real food (circular truth) |
| **pose / depth (rung B)** | simulated drift and noise; real scans have ARKit poses and LiDAR | exported poses + shipped refinement | unchanged between arms |
| **stage order of the pose refinement** (surfbias / lowring GT-mask rows, REAL_CHECK, gates g1-g3, GTM_* arms; found by MAIN/realmask, docs/REAL_MASKS.md) | **masks supplied first**: the refinement uses its mask-aware object rule and `support_local` runs | the automatic order: `run_meal.run(segment=True)` refines BEFORE SAM 3 has produced a mask, so the depth-only accept rule (gain >= 0.30) applies and `support_local` is skipped | the GTM rows and every component number are not the volume ceiling of the live arms (DEV: median signed error +10.6 -> +5.7 % stock, +2.0 -> -0.2 % T2 with the same GT masks; the real towel scan -0.5 / -1.3 -> -13 / -11 %); primary arms stay as built, sensitivity family M (CONFIRM_PREREG B15) gives the masks first |

Not an oracle input but a difference to note: the studies used `volseg_run` / `eval.kcal_e2e_run` harnesses; the chain here calls `foodscan.main.run` itself (patched only for the stored names / replayed SAM detections, learned correction off, FDC online off).

## 4. What is fixed and what is a choice made here (deviations, reported prominently)

### 4.1 Implemented as stated
Capture T2; rung B poses; SAM 3 + P8a + A1 at the frozen configuration files; stock volume stage, learned correction off; A5 exactly as frozen; the shipped density / kcal rule.

### 4.2 Deviations and interpretations (each one flagged for the planner)
1. **P8 setting.** `docs/SAM_PROMPTING.md` Addendum 3 formally froze **Ca = P8a o P3fg** (SAM 3 exemplar refinement before the top-k filter). The brief names only the top-detection filter, and the doc itself recommends P8a alone (CPU only; P3fg adds +0.8 pp DEV / 0 on TEST own-name accuracy, n.s., at +17 s GPU per scene). **FROZEN-1 uses P8a alone; P3fg is not included.** `frozen_config.P8_CFG` says so.
   **AUDIT RULING (docs/FROZEN_AUDIT.md section 5):** the rule was that the formal freeze stands unless `docs/SAM_PROMPTING.md` itself, in text committed before 2026-12-03 20:00 CST (last commit of the file a4af1e50, 11:49 CST), designates P8a alone as the setting to adopt. It does not: Addendum 3 calls Ca = P8a o P3fg "the FROZEN configuration" and says P8a alone was run on TEST "as a pre-declared single arm (not a new selection)"; the Results section lists "P8b/P8a (top-k ...)" first (P8b needs no counts, so it is not P8a alone) and P3fg as "optional, weaker". **By the rule the formal freeze stood and FROZEN-1 as built does not implement it (P3fg is missing); the planner then OVERRODE the rule (2026-12-04 01:40 CST, before any CONFIRM data, not from an arm comparison): FROZEN-1 keeps P8a alone** (docs/CONFIRM_PREREG.md amendment B16: P3fg exists only in a ground-truth-coupled form, an automatic version would be new unrehearsed code, a sealed test needs the configuration fixed and described exactly). The component-study numbers measured for P8a + P3fg do not transfer exactly; docs/CONFIRM_PREREG.md B16 and docs/FROZEN_AUDIT.md section 5 say which numbers of docs/SAM_PROMPTING.md are for P8a alone and which for the pair.
2. **Two SAM 3 passes.** The brief lists SAM 3 + P8 + A1 as segmentation and A5 as naming; A5 names instances while P8 / A1 need the name set, so pass A (generic prompt) comes first (section 1.2). The instance set A5 names is the pass-A lift, not the final lift (the final lift is built on the P8a dump with the A5 prompts and can differ by a fragment).
3. **Plated stack forced on in every arm** (as `eval.kcal_e2e_run` did, `plated_stack=True`): the capture app writes `scanMode plated` for plate scans; the auto gate would turn it on for >= 2 distinct names anyway. BASE is therefore the V0 baseline of KCAL_E2E_BASELINE with the learned correction OFF, not the single-item path.  **Measured by the audit (job aud_gate, the stored `names8b` of the DEV run through `foodscan.main.names_decision`):** with the shipped auto gate (no `scanMode` in simulated scans, so the names decide) 2 of 21 stock scans (s902024, s902048: only "sweet potato" named) and 1 of 21 T2 scans (s902004: only "fried chicken" named, against four names on the stock scan) would have run the unchanged single-item path instead; 18 / 21 and 20 / 21 are plated by the names. The effect on BASE / CAP was not measured (it needs a second SAM 3 pass with the single-item prompts); it is confined to those 3 scan cells. The real app writes `scanMode plated` for plate scans (realkit), which forces the stack on exactly as here. The real-scan gate g1 uses `merge name` (REAL_CHECK defaults) because the table T2 was made that way (stored masks, sweet potato in two mask ids).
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

**THE ONE COMMAND of the sealed run (audit, docs/FROZEN_AUDIT.md section 7; `CONFIRM_CMD` of docs/CONFIRM_PREREG.md 8.2 and amendment B5):** after `bash scripts/bouchet/frz_seal.sh <commit> results/confirmcap/confirm_plates_both.txt results/confirmcap/confirmcap_summary.json` (checks N >= 100, both captures and a QA pass per scene, builds the lists of the roots main / v3b_nom / v3b_high [/ e2only / s9] and META.json, hashes the deployed tree, the data, the scan trees; prints the COORDINATION.md sealing entry and the command), run on the cluster `bash <CODE>/scripts/bouchet/frz_confirm.sh <CODE> <SEALDIR>`: one chain per root, each `frz_all.sh` below with the seal. Time limits: B5.

**One root: a scene list, every arm, scored** (`frz_all.sh`, what `frz_confirm.sh` calls per root; DEV dry run and rehearsals call it directly): lists `T0.txt` (stock scans) and `T2.txt` (T2 scans) with lines `<set><TAB><scan dir>`, same scenes in the same order:
```
bash scripts/bouchet/frz_all.sh $CODE $ROOT $LISTDIR [SEAL.json]        # ROOT must not hold a RUN_MARKER; creates it atomically; with SEAL.json `frozen_seal verify` (every sealed file, the lists, META.json) must pass first and the scorer re-checks the seal. env: NSH (default 56), ARMSET all | variant | base, AFTER, VARIANT, ROOTNAME, JOBPFX, CPU_TIME GPUA_TIME GPUB_TIME KFB_TIME
```
It submits one dependency chain `frz_verify -> frz_prep -> frz_gpu_a -> frz_mid -> frz_gpu_b -> frz_fin -> frz_kfb -> frz_score`; the last job id is in `$ROOT/LAST_JOB`; the scorer is `python -m eval.frozen_score all --root $ROOT --out $ROOT/score [--meta META.json --verify-rows rows.sha256]` (writes `rows_items.csv`, `rows_scenes.csv`, `crash_rows.csv`, `summary.json`, `summary.md`). `SCORE_ARGS="--meta META.json"` passes the manifest metadata. Variants (`v3b_nom`, `v3b_high`): run the same command once per variant root.
**Per-scene time limit** (`frozen_config.SCENE_LIMIT_S`): **3600 s per (arm, scene) cell of a CPU stage, 7200 s per scan of a GPU stage**; a time-out raises `SceneTimeout`, the cell becomes a crash row (pipeline failure, docs/CONFIRM_PREREG.md 8.4). DEV cells took 80-300 s (CPU) and 13-25 s per scan (SAM 3 dump, rehearsal on an H200). **Job wall limits (audit):** the first version had 8 h per CPU job in an array of 14 and 4 h for the GPU job; scaled from the DEV timings (fin stage 1340 s per shard of 7.5 cells) 300 scenes would have needed 5-7 h per shard of 14, and the GPU dump stage 3 h of 4: both too close. Now: arrays of 56 with 12 h, GPU a 10 h, GPU b 6 h, kcal stage 4 h. A cell is never re-run by the chain: `frozen_run run` skips every existing result file including error rows; an infrastructure re-run is `--retry-errors` plus the cell listed in `<root>/infra_reruns.json`.
DEV dry run (what was run): `bash scripts/bouchet/frz_all.sh $S/frozen/code_fb43438f $S/frozen/dev $S/frozen/dev_lists`; scoring: section 8.

Stage by stage (what the chain runs): `frozen_run prep|lift-a|bundle|run|price|show`, `frozen_gpu names8b|dump|dumpb|a5-embed|a5-vlm`, `frozen_score all|rows|stats|gates|hash-rows|dev-meta`; every stage is resumable and takes `--shard / --nshards` where it is CPU work.

## 7. Files that define FROZEN-1 (sha256; re-hashed at sealing)

**Superseded at sealing (audit):** the table below is the DEV-run snapshot of the core files and is out of date (the audit changed `frozen_config`, `frozen_run`, `frozen_gpu`, `frozen_score`); the seal (`SEAL.json`, written by `eval.frozen_seal seal` on the cluster) hashes the WHOLE `pipeline/` tree (the older list missed e.g. `synth_learn/rm_match.py`, `eval/surfbias_truth.py`, `foodscan/hull_excess_model.json`), every `scripts/bouchet/frz_*` file, the A1 configuration, `results/frozen/model_hashes.txt`, the two documents and every file of `data/` of the deployment, and `verify` also refuses a file that exists now but is not in the seal. `python -m eval.frozen_config hashes [--data-tree]` prints the dictionary; `verify SEAL.json` hashes exactly the paths a seal lists. `results/frozen/frozen1_hashes.json` is regenerated by the audit (commit in docs/FROZEN_AUDIT.md).

| file | sha256 |
|---|---|
| `pipeline/eval/frozen_config.py` | 8ab8c1401d6bdfd0728d935a74cbb53b2d570f4632c774cab0499418ab52b9a9 |
| `pipeline/eval/frozen_run.py` | 8009ff68ad19b732c9b6206c6d90bcc497140b04e15f28ff0e879e9886272dda |
| `pipeline/eval/frozen_gpu.py` | cb073e6b9dac625dd0e94a0a5705964bf518c511a16017f204293d50b1ff741f |
| `pipeline/eval/frozen_a1.py` | c306945c131662430927c4b75cdd07cfd3175e522ee582f5e1c9f3ecdb493b03 |
| `pipeline/eval/frozen_score.py` | 9e10cedcaf715be1bdff9fe06c3b644918b2db882b07a3c8797f3ac2b601ee79 |
| `pipeline/eval/sp2_filter.py` | 229aa37bd2e33d3d160af5f5bcc9cfb3447b0f6ceb713acf01f08b2077776e32 |
| `pipeline/eval/sp2_metrics2d.py` | cb9f8269ef8cfe676555df67f2dc68361dae47b9f7e28d1d0e1037042748d5d7 |
| `pipeline/eval/heat_field.py` | 4c941a7488a0ef94d9ec1c5c066d6b6234c76a52ee3acf6a266f2a223e421ac2 |
| `pipeline/eval/heat_core.py` | 6a6d26f90332e700eb43fa3fe34bdc18e50f6fcef919d6d675084fcd10c0c2ea |
| `pipeline/eval/heat_volume.py` | d43b466ee6892c3a9f1630d66c05b7f501c5fba3f5e3b9e839b1c1fe28c758e4 |
| `pipeline/eval/heat_name.py` | a000848fea435b18d4aadd55a7e2cec4b390774ebc1ec99d02c97444e8ff5886 |
| `pipeline/eval/name3d_prep.py` | e2be54112482d4a9829009c8bd7d966bdf8fae87e7366a83e9dcd8dea5119162 |
| `pipeline/eval/name3d_geom.py` | 65f2a9aa28ff3512592ba750270da39a092924c2f8dae2b6264070f97cb0fe3b |
| `pipeline/eval/name3d_embed.py` | 31004761c62dea48a852e27a173335630da64379969e37b154b0008d7d54d10e |
| `pipeline/eval/name3d_arms.py` | aa3f9a8f10a6e5d8a2413af6ec040030a38fa09dd6d4e8db7d78ec2d12597267 |
| `pipeline/eval/name3d_run.py` | 8714fdcd1ad5ac6127fdbbd4705cac067ece5dca51cffdecb54cf5342937a78f |
| `pipeline/eval/cropname_run.py` | 585261fc67c303caa8945c2d98d160348aba200bfb6baf665d1407d00d528ddd |
| `pipeline/eval/cropname_arms.py` | 165e52578b3578574d1d54043ce19fd4313ee2f06abc4eb5ab6ef77c4cc45375 |
| `pipeline/eval/cropname_crops.py` | 2c9de5d1fb985fdb53fda27cf711e318a91312b3f3f95b32b998abe32b0e9a64 |
| `pipeline/eval/cropname_core.py` | 950a0f7b35d0ce8713bd399ad919d4c293ae194a81f5f4f00051929c6622ed5e |
| `pipeline/eval/kcal_e2e_plated.py` | ff707b5184397648dda554a618c946d2ab589a1ee020258e68ac4ebe1a37269e |
| `pipeline/eval/honest_metric.py` | 9be98d43b6c334d3dd7cb46e1d1fb6249b29952ebf608c6cf87182972b4c0b53 |
| `pipeline/eval/samlift_freed.py` | 585ee3af55f457b94223f182478d4a8cbdddeeb542bab4a2a224120d82987166 |
| `pipeline/eval/volseg_run.py` | 4aeb7f0475a2253992cb79472fc2a865c279c530781ce490dda038855ffe3ead |
| `pipeline/eval/surfbias_run.py` | 1226911b57f66e4708efdfc93192bc29ca5814fec95d71b42345389e38129f36 |
| `pipeline/eval/lowring_run.py` | 46ce212a4d1af17854bfb461caa048f9c82f55ef360d177e0a528b5f67d726f2 |
| `pipeline/eval/realcheck_run.py` | 22ec6e51ca9fb4b58b2cfdd88d3197a9a0f8290659528ad0e7c19abe76fb53d8 |
| `results/heat/names/frozen.json` | e7aa1ebe4db3b233db31593d0c57bf614c7e9c409b65fd477648f9945112c61d |
| `data/density/bulk_density.csv` | 908c013285e04829cafcba65acdcf4d8b17474514a0031260a6d871713dc0a37 |
| `data/density/bulk_density_fao.csv` | cf37bafc65b24723fe27770b6d0dad9fd5c7e91ab43a50c28fc27b3ff272eadf |
| `data/nutrition_local.csv` | 5172b615f8b43eceffa94abd96c684d5d9ee84348ce2f8710d847ac43d0fe1d0 |
| `data/fndds/fndds_2019_2020_per100g.csv` | e3678051abcf02ae856ef2dd17b5581dc0ecf3b51e2ded6a97a719ad08c1fe93 |
| `data/densities.csv` | (absent: gitignored data not in this checkout) |
| `data/name_overrides.csv` | (absent: gitignored data not in this checkout) |
| `pipeline/foodscan/*.py` (37 files, listed in `results/frozen/frozen1_hashes.json`) | `pipeline_fingerprint()` = ff8cacd5195d8d8f68f8b6895e1df376b73291b1c6601a23a4d19969acb3dbdb |


## 8. Regression gates and the DEV dry run

### 8.1 Regression gates (all pass; `results/frozen/gates.json`, per-item gate rows in `$S/frozen/gates/gate_items.csv`)

| gate | what | reference | got |
|---|---|---|---|
| g1 | real scans, stored real SAM 3 masks + oracle names, `run_meal` defaults, all frames (arm STM_R, 2 CPU jobs) vs docs/REAL_CHECK.md table T2 raw volumes | 98.8, 258.0, 90.0, 248.7 mL (tolerance 0.5 mL) | 98.801, 257.998, 90.047, 248.742 mL (differences +0.001, -0.002, +0.047, +0.042 mL): **PASS** |
| g2 | DEV stock scans, GT masks + GT names (arm GTM_T0, shipped main path), 21 plate scenes | results/surfbias/dev/budget.md plate row at rung B: 66 items, median signed +10.6 %, APE 13.6 % | 66 items (66 found), median signed +10.57 %, median APE 13.62 %; per-item volumes against the stored `lowring` T0 / B rows: max abs difference 8.6e-12 mL: **PASS** |
| g3 | DEV T2 scans, GT masks + GT names (arm GTM_T2) | results/lowring/dev (T2 at B): APE 11.3 %, signed +2.0 % | 66 items, median signed +2.05 %, median APE 11.34 %; per-item max abs difference 5.7e-12 mL against the stored rows: **PASS** |

The scorer and the runner also agree with the study scorers on the same run JSONs: `hm_strict_diff_items` (strict APE of `frozen_score` rows vs `eval.honest_metric.scene_rows`) is 0 in all 189 (arm, scene) cells with a run (docs/CONFIRM_PREREG.md 8.1 P2); `convexity_by_gid` equals the `lowring` item table on s901000 (test).

### 8.2 DEV dry run: 21 plate scenes (66 items), fully automatic, stock and T2 captures, all arms

Run: `bash scripts/bouchet/frz_all.sh` (chain resumed twice after two orchestration bugs, listed in 8.5; every stage is resumable, outputs are produced by code whose `frozen_*` files equal this commit's, see 8.5). 0 crash rows in 9 arms x 21 scenes (`results/frozen/dev/crash_rows.csv` is empty). Scoring: `frozen_score` (docs/CONFIRM_PREREG.md section 3, B = 10 000 scene-clustered resamples, seed 0 per statistic); full tables `results/frozen/dev/summary.md` / `summary.json`, rows `items.csv` (= `rows_items.csv`), `rows_scenes.csv`. **DEV only; N = 21 scenes is below the pre-registered N_min of 100, so every label below is informational.**

| arm | capture | segmentation + naming | median APE % [CI] | median signed % | RNRI exact % | RNRI price % | per-plate kcal APE % [CI] | per-plate kcal signed % | extras / scene |
|---|---|---|---|---|---|---|---|---|---|
| BASE | stock | shipped (8B names, SAM 3 plated stack) | 13.3 [9.8, 18.9] | +4.7 | 34.8 | 47.0 [31.1, 63.6] | 32.0 [18.6, 66.7] | -31.9 | 0.29 |
| CAP | T2 | shipped | 9.5 [5.8, 13.5] | -0.4 | 37.9 | 50.0 | 40.8 [23.3, 48.6] | -29.1 | 0.52 |
| SEG | stock | P8a + A1 + A5 | 12.8 [8.6, 19.4] | +6.0 | 60.6 | 71.2 [56.1, 86.2] | 18.2 [12.8, 28.5] | -8.6 | 0.00 |
| **FROZEN1** | T2 | P8a + A1 + A5 | **10.0 [6.3, 15.3]** | +0.1 | **59.1** | **71.2 [56.3, 85.9]** | **21.8 [5.7, 31.5]** | -2.9 | 0.19 |
| NAM8 | T2 | P8a + A1 + 8B names | 10.0 [6.3, 15.3] | +0.1 | 42.4 | 56.1 [43.1, 70.3] | 29.8 [20.4, 49.3] | -26.5 | 0.19 |
| GTM_T0 (diagnostic) | stock | GT masks + GT names | 13.6 [9.6, 19.3] | +10.6 | 100 | 100 | 13.9 [9.0, 19.8] | +9.0 | 0 |
| GTM_T2 (diagnostic) | T2 | GT masks + GT names | 11.3 [6.9, 17.2] | +2.0 | 100 | 100 | 9.6 [5.2, 13.7] | 0.0 | 0 |
| ORN_T0 (diagnostic) | stock | P8a + A1, oracle names + counts | 12.8 [8.6, 19.4] | +6.0 | 97.0 | 97.0 | 12.8 [8.6, 17.6] | +4.9 | 0 |
| ORN_T2 (diagnostic) | T2 | P8a + A1, oracle names + counts | 10.0 [6.3, 15.3] | +0.1 | 100 | 100 | 9.4 [5.7, 16.7] | +0.3 | 0.19 |

Paired differences against BASE (arm minus BASE; negative APE / kcal = better; RNRI in percentage points; scene-clustered 95 % CI; 66 items, 21 scenes):

| arm | median APE (points) | median signed error (points) | RNRI exact (pp) | RNRI price (pp) | per-plate kcal APE (points) |
|---|---|---|---|---|---|
| CAP | -3.8 [-9.9, +0.6] | -5.1 [-10.8, +2.8] | +3.0 [-3.0, +8.9] | +3.0 [-4.6, +9.7] | +8.8 [-21.3, +15.0] |
| SEG | -0.5 [-3.1, +2.1] | +1.3 [+0.0, +6.6] | +25.8 [+10.4, +41.7] | +24.2 [+9.2, +40.5] | -13.8 [-49.1, +0.0] |
| **FROZEN1** | **-3.3 [-9.3, +1.8]** | -4.6 [-9.6, +4.6] | **+24.2 [+9.7, +38.8]** | **+24.2 [+9.8, +39.7]** | **-10.2 [-44.9, +1.9]** |
| NAM8 | -3.3 [-9.2, +1.8] | -4.6 [-9.6, +4.6] | +7.6 [-1.4, +17.7] | +9.1 [+0.0, +19.1] | -2.2 [-21.3, +15.2] |

Pre-registered contrasts and labels (informational at N = 21): H1 (FROZEN1 - BASE median APE) -3.3 [-9.3, +1.8] INCONCLUSIVE; H2 (GTM_T2 - GTM_T0) -2.3 [-10.0, +2.8], NOT SHOWN; H3a (RNRI-price SEG - BASE) +24.2 pp [+9.2, +40.5], Holm-adjusted p 0.017, SUPPORTED; H3b (SEG - BASE median APE) upper bound +2.07, HARM POSSIBLE by the +2.0 rule (point -0.5); H4 (FROZEN1 - NAM8 RNRI-price) +15.2 pp [+3.0, +28.3], raw p 0.021, Holm-adjusted 0.063, NOT SHOWN; H5 (per-plate kcal, FROZEN1 - BASE) -10.2 [-44.9, +1.9], NOT SHOWN; no harm flag; ships (7.4): BASE (because H1 is not SUPPORTED at N = 21).

What the dry run says, plainly:
1. **Volume.** FROZEN1 vs BASE is -3.3 points of median APE with a CI that includes 0 (-9.3 to +1.8). The capture part (CAP - BASE -3.8, GTM_T2 - GTM_T0 -2.3) is the whole of it: the segmentation / naming package does not move volume (SEG - BASE -0.5; FROZEN1 = NAM8 = ORN_T2 to the last digit, because the carved volume does not depend on any name and the instance set is the same). Signed error: BASE +4.7 / FROZEN1 +0.1 (found items).
2. **Naming.** Right-name-on-right-item rises from 47 % (BASE) to 71 % (FROZEN1) at the price level, 35 % to 59 % at the exact level (paired +24 pp, CI above 0). The shipped 8B namer inside the same chain (NAM8) reaches 56 % / 42 %; A5 beats it by +15 pp (price) but N = 21 is too small for the Holm rule. The oracle name set (ORN) gives 97-100 %: the remaining naming error is A5's, not P8 / A1's.
3. **Where the composed chain differs from the component studies** (the audit of section 3, measured): A5's name set equals the GT name set (exact strings) in only 5 of 21 scenes (FROZEN1; SEG 5 of 21; NAM8 6 of 21) and the multiset with counts in 4 of 21; most differences are synonyms that the `price` level accepts (gyoza -> potstickers / dumpling, falafel -> fritter, cookies -> potato patty / scone), which is why exact (59 %) is 12 points under price (71 %). Counts: the number of kept items equals the number of GT items in 17 of 21 T2 scenes (21 of 21 stock): the T2 chain has 4 extra / merged instances (extras 0.19 per scene; CAP 0.52, BASE 0.29). P8a's k and A1's slots therefore receive a wrong count in about one scene in five, and A1's accuracy with oracle names and counts (ORN: 97 / 100 %) is not the accuracy of the chain (59 / 71 %).
4. **Calories.** Per-plate kcal APE 21.8 (FROZEN1) vs 32.0 (BASE); the bias is the visible part: BASE -31.9 % (e.g. items named "food" or with a wrong table row are priced with the generic median or a wrong density), FROZEN1 -2.9 %. The paired difference (-10.2 [-44.9, +1.9]) is not resolved at N = 21. The truth is the MetaFood3D sheet, which is circular with the FNDDS table (section 3): an optimistic number.
5. **Cost.** Per (arm, scene) CPU cell: BASE 100 s, CAP 134 s, SEG 186 s, FROZEN1 257 s median (max 293 s); GPU: 8B namer about 4 s and SAM 3 dump 11-14 s per scan (32 frames), gpu_b 321 s wall for both captures including the server start; far below the per-scene limits of section 6.

### 8.3 The two real scans (report only, N = 4 items; FROZEN-1 and BASE fully automatic: no stored mask, no oracle name)

`results/frozen/real/real_table.md` (items paired with `data/demo_truth.json` by volume rank, never by name; kcal reference = table kcal per 100 g of the true name x weighed mass):

| scan | arm | predicted name | true | name exact / price | volume mL (true) | mass g (true) | kcal (ref) |
|---|---|---|---|---|---|---|---|
| 212836 (plate) | BASE | kiwi | kiwi | 1 / 1 | 101.7 (90.5), +12.3 % | 101.7 (95), +7.0 % | 62.0 (58.0) |
| 212836 | BASE | sweet potato | sweet potato | 1 / 1 | 262.2 (252), +4.0 % | 288.4 (270), +6.8 % | 248.0 (232.2) |
| 212836 | FROZEN1 | **mango** | kiwi | **0** / 1 | 101.7 (90.5), +12.3 % | 101.7 (95), +7.0 % | 61.0 (58.0) |
| 212836 | FROZEN1 | sweet potato | sweet potato | 1 / 1 | 262.2 (252), +4.0 % | 288.4 (270), +6.8 % | 248.0 (232.2) |
| 213105 (towel) | BASE | kiwi | kiwi | 1 / 1 | 78.6 (90.5), -13.2 % | 78.6 (95), -17.3 % | 47.9 (58.0) |
| 213105 | BASE | sweet potato | sweet potato | 1 / 1 | 224.3 (252), -11.0 % | 246.7 (270), -8.6 % | 212.2 (232.2) |
| 213105 | FROZEN1 | **mango** | kiwi | **0** / 1 | 78.6 (90.5), -13.2 % | 78.6 (95), -17.3 % | 47.1 (58.0) |
| 213105 | FROZEN1 | sweet potato | sweet potato | 1 / 1 | 224.3 (252), -11.0 % | 246.7 (270), -8.6 % | 212.2 (232.2) |

Scan totals (kcal, reference 290.1): 212836 BASE 310.0 (+6.8 %), FROZEN1 309.0 (+6.5 %); 213105 BASE 260.1 (-10.3 %), FROZEN1 259.3 (-10.6 %). Volumes are identical in the two arms (the same instances). **A5 named the kiwi "mango" in both scans** (kiwi was rank 1 of the SigLIP 2 shortlist in both scans; MiniCPM-V chose mango, shortlist rank 5 in scan 1 and rank 10 in scan 2): exact name wrong, `price` equivalent (mango and kiwi have nearly the same kcal per gram and density in the table), so the kcal is unaffected; the shipped 8B namer was right (kiwi, sweet potato) on all four items. N = 4 items of two easy, distinct foods; this is an anecdote, not an estimate. Compared with the stored-mask table of REAL_CHECK (g1: 98.8 / 258.0 and 90.0 / 248.7 mL) the fully automatic volumes are +3 / +2 % (scan 1) and -13 / -10 % (scan 2): the live SAM 3 masks of the plated stack ("single food item", merge none) are not the stored masks of the original run, and scan 213105 (towel, 207 frames) lost volume on both foods.

### 8.4 What this does not show
Synthetic MetaFood3D plates only; DEV only (the 21 scenes were used by the component studies: A1 / P8 selection, the A5 freeze on DEV-40, the T2 decision); N = 21 scenes cannot resolve effects of 2-3 points (CI half-width about 6 points); truth kcal circular with the table; no TEST or CONFIRM scene touched; no real-scan accuracy claim (N = 4).

### 8.5 Provenance of the DEV run (stage -> code version) and the bugs found on the way
All code dirs are `$S/frozen/code_<sha8>` deployed from this branch; the `frozen_*` files of the dirs that produced outputs are identical to this commit except `show` (frozen_run, no behaviour) and the empty-result guard of `frozen_gpu.stage_a5_*` (see below). prep + GTM arms: `code_fb43438f`; names8b + dump (gpu_a), lift-a, bundle, BASE, CAP: `code_f6c1e43f`; A5 (gpu_b), SEG / FROZEN1 / NAM8 / ORN, kcal fallback, scoring: `code_43cc2504`; real scans and g1: `code_6d2658f7` (g1) and `code_43cc2504` (real). GPU use (wall): gpu_a 1517 s, gpu_b 321 s, kfb 133 s, real 1537 s = about 0.9 GPU-h (plus about 2 GPU-min of two cancelled jobs) of the 16 GPU-h budget. Bugs (all fixed, none changed a number): (1) the GPU partition limit of 6 CPUs per GPU aborted the first submission (no job ran); (2) a vLLM log file name containing the model id's slash killed the first `frz_gpu_a` at start (0 GPU-minutes); (3) a cancelled `frz_gpu_b` had written an empty A5 result that a re-run took for done: the SEG / FROZEN1 results made on it were deleted and recomputed after the fix (stage outputs are now never written empty); (4) `to_md` raised on the S7 row (the three CSVs and `summary.json` were already written; statistics re-run locally from the CSVs).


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

* M1: a run that has kept items but fewer than 50 lifted food points has no overlap file (`samlift_freed.overlap` skips it); the prereg says the scorer stops. Implemented as a pipeline-failure crash row ("no usable lift") so one degenerate cell cannot block the scoring; the number of such cells is printed. **Settled by amendment B9.1 of docs/CONFIRM_PREREG.md** (3.1 and 8.4 contradict each other for this cell).
* Audit changes of the scorer (docs/FROZEN_AUDIT.md section 3, amendment B9): convexity from the stock scan's GT for every arm; metadata join and completeness checks; N, Holm family of four, `infra_rerun_ok`; subsets aligned by key; extra volume share; seal refusal and `rows.sha256`; family-clustered sensitivity (B2); `variants` and `s9` reports; E2-only derived scans (B12).
* 3.4: `any_mass_suspect` is read from `--meta` (manifest); DEV scenes have no flag (all count as not suspect; S7 equals the main kcal row on DEV).
* 3.8: `family`, `family_fresh`, `mesh_in_old_pool`, `volume_source`, `recipe`, `variant` come from `--meta`; for DEV they come from the existing lowring item table (`frozen_score dev-meta`: recipe v1, variant iphone_v2, family = the item's food name, convexity from the table); freshness flags do not exist for DEV (left empty).
* M8: convexity is computed from `gt/points.npz` (+ underside) as `surfbias_run` does and asserted equal to the table value on DEV (test `test_convexity_matches_the_lowring_item_table`).
* S1 / S2 are run by scoring variant roots separately; S9 needs `confirmcap_summary.json` and is not implemented in the scorer.
* P2 of 8.1 (the glue reproduces `honest_metric`): `rows_scenes.csv` carries `hm_strict_diff_items` = the number of GT items whose strict APE differs between the scorer's rows and `honest_metric.scene_rows` on the same run (they can differ only with fragments: `honest_metric` lets the last fragment win).

## 11. Row fields for the pre-registered sensitivity rows (docs/CONFIRM_PREREG.md 3.8, section 5)

`rows_items.csv` (one row per arm x scene x scored GT item; `results/frozen/dev/items.csv` is the DEV copy) carries: arm, scene, gid, true_name, V_g, convexity, `convex` (convexity >= 0.8411, the cut of M8 fixed from the 66 DEV plate items), family, family_fresh, mesh_in_old_pool, recipe (v1 / v2), variant (sensor: iphone_v2 / v3b_nom / v3b_high), found, row_item, V_hat, ape, signed, pred_name, exact, price, true_kcal, pred_kcal, k_ape, mass_suspect, volume_source. For DEV the recipe (v1), variant (iphone_v2), family (the item's food name) and convexity come from `results/lowring/dev/items.csv` through `python -m eval.frozen_score dev-meta`; freshness / mesh-in-old-pool flags do not exist for DEV (empty). For CONFIRM pass the manifest rows through `--meta` (`{"scenes": {scene: {recipe, variant, family, family_fresh, mesh_in_old_pool, any_mass_suspect, volume_source}}, "items": {"scene:gid": {family, ...}}}`). `rows_scenes.csv` carries status, failure reason, kept items, extras, absorbed fragments, per-scan volume and kcal APE / signed, `kcal_ok`, `any_mass_suspect`, `kcal_pop`, missed share, runtime, recipe, `hm_strict_diff_items`; `crash_rows.csv` every non-ok cell with its run-file path.

## 12. State and how to continue
**Audit (2026-12-03 / 04, docs/FROZEN_AUDIT.md):** independent recomputation agrees; scorer / runner / orchestration fixes (sections 3 and 4.2 here are annotated); rehearsal on non-sealed scenes in the sealed layout done (3 roots + E2-only + S9, 0 crash rows); sealing kit `scripts/bouchet/frz_seal.sh`, one command `scripts/bouchet/frz_confirm.sh`; P8 setting overridden to P8a alone (CONFIRM_PREREG B16). The state notes below predate the audit.
See `/home/nate/data/foodseg_main/frozen/STATUS.md` (copy `$S/frozen/STATUS.md`). Nothing is running. Open items for a fresh agent: (a) the sealing check of docs/CONFIRM_PREREG.md 8.1 (the scorer's P2 check is done on DEV: 0 differences); (b) S1 / S2 / S9 need the variant roots and `confirmcap_summary.json`; (c) A5's naming of the kiwi as "mango" and the T2 chain's extra / merged instances (4 of 21 scenes) are the two visible differences between the composed chain and its component studies; neither was tuned here.
