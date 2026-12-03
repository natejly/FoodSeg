# name3d: does the 3D reconstruction help food naming, and which way of using it?

Status: PRE-DECLARATION, written and committed BEFORE any naming score of a new arm was computed (2026-12-03). The only naming numbers that existed before this file are the frozen crop-naming results of `docs/CROP_NAMING.md`. Results are appended below in sections marked RESULTS, never edited into this declaration; deviations go in an "Amendments" section with a timestamp.

## 0. Question and design in one paragraph

Owner's question: "For naming, is it possible to give a model a 3D scene and have it name the foods, because the 3D scene might capture the semantics better, like a scene-understanding model?" Follow-up from the owner: "let's see how 3D can help", and prefer small recent open models over frontier ones. We test five ways of using the 3D reconstruction for naming, each paired against the frozen crop-naming configuration (B0, `docs/CROP_NAMING.md`: Qwen3-VL-8B, `dim` crops at 896 px, 4 views, open names then closed list `a30`) on identical items: (A) several views chosen with 3D visibility, (B) metric size and shape from the reconstruction as text, (C) 2D image embeddings pooled over the views of a 3D instance and matched to the food vocabulary, then re-ranked by the VLM, (D) a "pure 3D" model (CLIP-aligned point-cloud encoder, and a whole-scene set-of-marks prompt with sizes), (F) a ceiling and a confusion diagnosis. Model size is a first-class axis: the main arms are also run with small recent open VLMs and the result is an accuracy-versus-size table. DEV only is used for choosing; TEST is run once, for one frozen configuration chosen by the rule of section 6, or not at all.

## 1. Data, conditions, items, reuse

* Scenes and items are those of `docs/CROP_NAMING.md`: 69 synthetic plated scenes (MetaFood3D meshes rendered by BlenderProc; 24 views 1920x1440, LiDAR depth 256x192 simulated with the `iphone_v2` profile, ARKit-like poses with simulated drift). DEV = pilot s9010xx + scene number N % 4 in (0,1): 40 scenes, 122 scored GT items. TEST = N % 4 in (2,3): 29 scenes, 101 items. **The 29 TEST scenes have already been scored by earlier naming and volume studies** (cropname frozen run, heat phase 1 / Part A, dishfit, corrfit TEST29, a Gemini naming arm); nothing here is a fresh scene set. TEST is used once, for one frozen configuration plus the reference rows.
* Two instance conditions, same instances as `eval.cropname_crops.build_instances`, so that every arm is paired with B0 on the same items:
  * **GT** (isolates naming from segmentation, the development condition): one instance per scored GT item, masks from `gt/masks`; accuracy per GT item.
  * **SAM** (the deployment condition): the stored `vlm` end-to-end run's SAM 3 instances (`main_vlm/<scene>/masks`, lifted to 3D by the pipeline); a GT item is represented by the instance that overlaps it most (`kcal_e2e_plated.assign`), items without a representing instance count as wrong. **Deviation from the brief:** the brief says "frozen P8 + A1 assignment". P8 / A1 (docs/SAM_PROMPTING.md, docs/HEATMAP_CONSENSUS.md) assign a KNOWN name set to instances; here the names are the output, so the instance set is the stored run's (the same as B0 and the crop-naming study); P8 / A1 are the step after naming and are not part of this question.
* Metrics (scorer: `eval.cropname_core`, unchanged): `exact` (normalised name equality with the MetaFood3D truth name), `row` (same FNDDS / table row through the L1b lookup), `price` (kcal per gram and density within 15 % of the truth's; includes exact and row). **`price` is primary** (names need not be exact, only semantically close with similar kcal), then `exact`. kcal effect (`kcal_e2e_plated` strict matching, re-pricing of the stored runs) is reported for B0, the frozen configuration and the best-by-price arm, descriptively.
* Paired design: every arm vs B0 of the same model and condition, over the same GT items. Per arm: McNemar discordant counts (b = B0 wrong / arm right, c = B0 right / arm wrong) with the exact two-sided binomial p, and the scene-clustered paired bootstrap 95 % CI of the difference of means (2000 resamples, seed 0, `cropname_core.paired_acc_delta`). Scene-clustered CIs on 40 scenes / 122 items are wide (about +-8 points on a paired difference): small effects will not be resolved and are reported as unresolved, not as nulls of zero.
* Reuse: B0 for Qwen3-VL-8B is re-run inside every job with the same server and code as the arms (so conditions are identical); the stored frozen names (`out_hr/qwen8b/dev`, DEV exact 41.0 / row 49.2 / price 55.7, reproduced locally before this declaration from the stored names) are the reproducibility check (agreement rate reported). Crops of B0 come from the stored bundle (`$S/cropname/bundle_hr`, SIDE 896).

## 2. Evidence from the 3D reconstruction (fixed before any naming score)

Code: `pipeline/eval/name3d_geom.py`, `pipeline/eval/name3d_prep.py` (tests `pipeline/tests/test_name3d_geom.py`). Everything uses only raw LiDAR depth, exported poses and the instance masks (no ground truth, no pipeline internals).

* **Instance points**: masked depth (mask eroded by one depth pixel, confidence >= 1) of every view back-projected with the exported poses; statistical outlier removal.
* **Table plane**: RANSAC on all scene depth (normal within 15 deg of +Y, 6 mm tolerance) and SVD refit.
* **Size** (`instance_geometry`): `height` = p98 height of the item's points minus the support height (median height of non-food depth points in a 8-40 mm ring around the item footprint: plate / bowl floor); `long` / `short` = minimum-area rectangle of the points projected on the plane; `volume` = shape factor x prism volume (4 mm height map, holes closed). The shape factors (round 0.527, elongated 0.464, flat 1.071, pile 0.541 = median GT volume / prism volume) were fitted once on the 122 DEV GT items before any naming score (`results/name3d/geom_vs_gt_dev.csv`). Validation on those DEV items against the GT point clouds (descriptive, in-sample for the volume factors): height ratio median 0.89 (IQR 0.77-0.98, median |err| 0.51 cm), long / short axis ratio 1.09 / 1.11 (corr 0.92), volume median |relative error| 24 % (IQR 13-49 %, 55 % of items within 30 %). The text therefore carries coarse sizes, not precise ones.
* **Shape word** (`shape_word`, thresholds fixed here, never tuned on naming): `pile` if >= 3 separate pieces (occupancy components closer than 1 cm merged) or footprint solidity < 0.70; else `flat` if height < 0.30 x short side; else `elongated` if long / short >= 1.8; else `round`.
* **View score** (arm A): score(view) = visible mask area (pixels at 1920x1440) x unoccluded fraction x (0.5 if the mask touches the frame border). Unoccluded fraction = share of the instance's 3D points (all views pooled, 1500 sampled) that the camera sees unoccluded and inside the image (z-buffer test against the LiDAR depth of that view, tolerance 12 mm, 3x3 neighbourhood). Greedy selection of up to 5 views, best score first, each next view >= 40 deg azimuth (around the instance, in the table plane) from every chosen one (relaxed 40 -> 20 -> 0 deg when fewer qualify). The list is ordered, so k = 1, 3, 5 are nested prefixes (`n1` in `n3` in `n5`). The study's own selection (4 views: area x border x sharpness, 40 deg separation around the scan centroid) is the viewset `c4`.
* **Crops**: the study's `dim` rendering at 896 px (same filters and margin as `eval.cropname_crops.render`, checked identical), one per selected view.

## 3. Model survey and choice (web search 2026-12-03, generic queries only; facts as stated by the pages listed)

Selection rule written before any run: (i) released after 2025-08-01; (ii) <= 4.5 B total parameters (VLMs), <= 1.2 B (embedders); (iii) Apache-2.0 / MIT, or a research-use licence for the embedders and the point-cloud models, since this is a thesis experiment; (iv) loadable with standard libraries (vLLM 0.31 / transformers 5.17 on the cluster; no `trust_remote_code` unless the code has been read), safetensors preferred; (v) multi-image prompts. Candidates meeting all are ranked by release date; picks: the same-family 4B and 2B siblings of the 8B (a clean size axis with identical prompts and tokenizer), the newest compact model of the same lab, and the newest compact model of another lab. Weights are downloaded into one directory per model under `$S/name3d/models`, verified against the Hub file hashes, and never executed.

**(a) VLMs**

| model | released | params | licence | note / decision |
|---|---|---|---|---|
| Qwen3-VL-8B-Instruct | 2025 (Qwen3-VL report arXiv 2511.21631) | ~8.8 B | Apache-2.0 | the reference of all earlier studies; B0 |
| Qwen3-VL-4B-Instruct | 2025 | ~4.4 B (card: "4B params") | Apache-2.0 (card) | PICK: same-family sibling |
| Qwen3-VL-2B-Instruct | 2025 | ~2 B | Apache-2.0 (mirrors) | PICK: same-family sibling |
| Qwen3.5-2B (small series 0.8 / 2 / 4 / 9 B) | 2026-03 (series; card citation 2026-02) | 2 B LM + vision encoder | Apache-2.0 (card) | PICK: newest compact model of the same lab; natively multimodal; non-thinking by default; card asks for latest transformers / vLLM (the cluster has vllm 0.31, transformers 5.17: smoke test decides) |
| MiniCPM-V 4.6 | 2026-05 | ~1.3 B (SigLIP2-400M + Qwen3.5-0.8B) | Apache-2.0 (card) | PICK: newest compact model of another lab, designed for phones; card requires transformers >= 5.7 (ok), vLLM supported |
| InternVL3.5-2B | 2025-08-25 | 2.3 B | Apache-2.0 | alternate (used only if a pick fails to load) |
| Ministral 3 3B (2512) | 2025-12 | 3 B + 0.41 B ViT | Apache-2.0 | alternate |
| SmolVLM2, Gemma 3 4B, Karti-Small-VL-4B (4.66 B), Jina-VLM, Tiny Aya Vision, VisionPsy-Nano | various | | | not used (too old, licence not permissive / unverified, or over the size limit) |

**(b) image-text embedders (arm C)**

| model | released | params | licence | note / decision |
|---|---|---|---|---|
| SigLIP 2 So400m/14-384 (`google/siglip2-so400m-patch14-384`) | 2025-02 (arXiv 2502.14786) | "1 B params" total (400 M vision tower) | Apache-2.0 (card) | PICK: reference-size embedder (transformers) |
| SigLIP 2 B/16-384 | 2025-02 | ~86 M vision tower (+ text tower) | Apache-2.0 | PICK: small embedder (transformers) |
| MobileCLIP2-S0 (`apple/MobileCLIP2-S0`) | 2025-08 (arXiv 2508.20691) | 11.4 M image + 42.4 M text encoder | Apple AMLR (research use) | PICK if it loads through `open_clip` in an isolated directory; else "not run" |
| larger SigLIP 2 / MobileCLIP2-S4 / Perception Encoder | | | | not used (budget) |

**(c) 3D encoders and point-cloud LLMs (arm D)**

| model | released | params | licence | note / decision |
|---|---|---|---|---|
| Uni3D (BAAI, arXiv 2310.06773; repo `baaivision/Uni3D`) | 2023-10 (ICLR 2024) | paper: Tiny 6 M ... giant 1 B; released weights on `BAAI/Uni3D`: B, L, g | MIT (repo, per its page; weights licence to be read on the HF card) | PICK Uni3D-B (smallest released; ensembled weights) then L if time: CLIP-aligned, zero-shot over any text vocabulary; needs the OpenCLIP EVA02-E-14-plus text tower (`timm/eva02_enormous_patch14_plus_clip_224.laion2b_s9b_b144k`) and the `pointnet2_ops` CUDA op (reimplemented in pure torch after reading the code) |
| OpenShape (arXiv 2305.10764), ULIP-2 | 2023 | | | not used (superseded by Uni3D on the same task; extra dependencies) |
| PatchAlign3D (CVPR 2026) | 2026 | | | part-level features, not whole-object naming: not used |
| PointLLM 7B / 13B (`RunsenXu/PointLLM_7B_v1.2`) | 2023-08 | 7 B (14 GB fp16) / 13 B | CC BY-NC-SA 4.0 (research use ok) | the "large point-cloud LLM": run ONLY if the small aligned encoder is done and budget remains; input (8192, 6) xyz + rgb in [0, 1]; tested env pins transformers 4.28 (separate environment); setup capped at 3 GPU-hours |
| ShapeLLM 7B / 13B | 2024 | | | alternate to PointLLM |

Sources: Hugging Face model cards (Qwen/Qwen3.5-2B, Qwen/Qwen3-VL-4B-Instruct, openbmb/MiniCPM-V-4_6, OpenGVLab/InternVL3_5-2B, google/siglip2-so400m-patch14-384), github.com/baaivision/uni3d, github.com/OpenRobotLab/PointLLM, arXiv 2310.06773, 2305.10764, 2502.14786, 2508.20691, 2308.16911, 2402.17766, Artificial Analysis / NYU RITS write-ups for dates and sizes (fetched 2026-12-03). Not independently verified: release dates of the Qwen3-VL siblings (the cards give none), parameter counts beyond the cards.

## 4. Arms (exact prompts; temperature 0 everywhere; strict JSON through vLLM json_schema; seed-free)

Prompts are the frozen crop-naming prompts (`eval.cropname_arms.OPEN_PROMPT`, `CLOSED_PROMPT`, `HOW['dim']`, unchanged). Arms differ only in the evidence in the `{how}` slot and in the images.

* **Recipe** (per instance; viewset V in {c4, n1, n3, n5}; text T in {T0, T1}):
  1. open joint call OJ over all images of V; open single-view calls OS_v, one per view;
  2. shortlist L30 = the 30 table labels nearest (bge-large-en-v1.5 cosine, max over names of vote share x cosine) to the open names (joint + singles), exactly as `cropname_run`;
  3. closed joint call CJ over L30 with all images of V; closed single-view calls CS_v over L30.
  Answers: `Cj` = CJ; `Cmaj` = majority of the CS_v answers (ties to the highest-ranked view); `Carea` = the same vote weighted by the view score (viewset c4: area x 0.5 if the mask touches the border); `Oj`, `Osc`, `Omaj`, `Oarea` = the open-vocabulary counterparts (secondary). Label `V.T.answer`, e.g. `n3.T1.Cj`.
* **B0** = `c4.T0.Cj` (the frozen configuration).
* **A (multi-view per 3D instance)**: A2-k = `n{k}.T0.Cj`, k = 1, 3, 5 (all k crops in one prompt); A1-k-maj / A1-k-area = `n{k}.T0.Cmaj` / `Carea`, k = 3, 5 (each view named separately, then voted; k = 1 is identical to A2-1). Family A = these 7 arms.
* **B (size and shape as text)**: T1 adds this sentence to the `{how}` slot of every call of the recipe (open and closed, joint and single): "Measured from a 3D reconstruction of the scene (metric, from a LiDAR depth scan): this item is about {h} cm tall, {l} cm long and {w} cm wide at its footprint, with a volume of about {v} mL; its overall shape is {shape}. Use these real-world sizes to separate look-alike foods (for example cherry tomato vs tomato, meatball vs falafel, bread roll vs loaf), but judge what the food is from the images." (h, l, w with one decimal; v rounded to 5 mL below 100 mL, 10 mL above; `eval.name3d_arms.size_text`). B alone = `c4.T1.Cj` (family B). B + best A = `n{k*}.T1.{ans*}` where (k*, ans*) is the best family-A arm of the same model by the DEV rule of section 6 (family AB, 1 arm); all `n{k}.T1.*` are computed and reported as descriptive.
* **C (3D-pooled embedding retrieval)**: image embeddings of the k `dim` crops of the instance (k = 1, 3, 5 from the n-sets, and the 4 crops of c4), L2-normalised, mean-pooled over views, re-normalised, cosine to text embeddings of the vocabulary (template "a photo of {label}, a type of food.", lower case), models of section 3(b). Vocabularies: V1 = the crop-naming study's table list (2404 labels, `vocab.json`), V2 = all 5624 FNDDS 2019-2020 descriptions (`data/fndds`, lower-cased, de-duplicated; scored through the same L1b lookups). **C1** (retrieval only, no VLM): top-1 as the name (`exact`, `row`, `price`), and hit@5 / hit@10 = any of the top-K labels matches (same three levels). **C2**: the VLM chooses among the retrieved top-K (V1; embedder chosen on DEV by highest GT-condition hit@10 `price`, ties by smaller model) with the k crops of `n{k}` and optionally T1: `C2.k{k}.K{K}.{T}`, k in {3, 5}, K in {10, 30}, T in {T0, T1} (8 arms, family C). One closed joint call per instance (the same CLOSED_PROMPT).
* **D (pure 3D)**: (D1) **Uni3D** (section 3c): the instance's coloured point cloud (up to 10 000 points sampled from the fused item points with RGB from the frames; centred and scaled into the unit sphere as the Uni3D data loader does, to be read from the repo before use; gravity axis as the model's training data expects, to be read from the repo) is embedded and matched to V1 (and V2) text embeddings with the same template: top-1 / hit@5 / hit@10, label `D.uni3d`. (D2) **whole-scene set-of-marks with the VLM itself**: the study's two marked overview frames (instances outlined in colour with their number) plus, for S1, the list of per-instance sizes; one call per scene returns all names: `eval.name3d_arms.SCENE_SIZES_PROMPT` (the prompt: "The {n} image(s) show the same plate from different viewpoints. Each food item is outlined in a colour and carries a number. [A 3D reconstruction of the scene (metric, from a LiDAR depth scan) measured these real-world sizes: item 1: ...; item 2: .... ] Name every numbered item with the MOST SPECIFIC common English name a diner would use ... Foods that go together on a plate can help you decide between look-alike foods; judge what each food is from the images. ... Answer with JSON only: {"items": [{"id": int, "name": str}]}"). `S0` = without the size sentence, `S1` = with it; `open` = free names, `closed` = names constrained to the union of the scene's instance shortlists L30 of B0. (D3) **PointLLM**: only if budget remains (section 7). Family D = S0.open, S1.open, S0.closed, S1.closed, D.uni3d.
* **E**: isolated-item splat renders from the sibling `splatfuse` track: used only if they exist after A-D (docs/SPLAT_FUSION.md did not exist at the time of writing); otherwise "not run".
* **F1 (ceiling)**: (i) the single best unoccluded view with the GT mask = `n1.T0.Cj` in the GT condition; (ii) the generator's clean render of the item alone on a neutral background only if it can be obtained from existing assets without a new render job (checked in section RESULTS; otherwise "not obtainable cheaply"). **F2 (diagnosis)**: per true name, the share of items missed (price) by every arm vs fixed by multi-view (family A) or by size (T1); descriptive table.

## 5. Statistics and multiplicity

* Unit of analysis: GT item (DEV 122). For each arm, paired difference of `price` (primary), `exact`, `row` vs B0 of the same model and condition; McNemar exact p and bootstrap CI as in section 1.
* Multiplicity: for each family (A: 7 arms, B: 1, AB: 1, C2: 8, D: 5) the family p-value is the smallest McNemar p of its arms (on `price`, GT condition, Qwen3-VL-8B) times the number of arms of the family (Bonferroni, capped at 1); then Holm across the 5 families. A family is SUPPORTED when its Holm-adjusted p < 0.05 and its best arm's paired difference is positive. SAM-condition and small-model results are reported with their own CIs but are not part of the Holm set (they are replications / extensions, not additional chances to win).
* All CIs scene-clustered (40 DEV scenes; 29 TEST scenes).

## 6. Freeze rule (written before scoring)

1. Selection condition: **GT-DEV, Qwen3-VL-8B**, metric `price` (ties by `exact`, then by fewer model calls per instance).
2. An arm QUALIFIES iff (i) its paired `price` difference vs B0 has a bootstrap 95 % CI excluding 0 on the positive side, (ii) its family is SUPPORTED (section 5), and (iii) its SAM-DEV paired difference is not negative (point estimate >= 0). Retrieval-only arms (C1, D.uni3d) are compared with B0 too but a retrieval-only arm cannot be frozen unless it also satisfies (i)-(iii).
3. Let a* be the qualified arm with the highest GT-DEV `price`. If no arm qualifies: report "no arm qualified", do not run TEST.
4. SIZE CLAUSE (model axis): evaluate the configuration (m, a*) for every model m of section 3(a) that ran. Let best = the configuration with the highest GT-DEV `price`. A configuration is within reach of best when the paired difference (configuration - best) has a bootstrap 95 % CI that includes 0, and its own `price` is >= the `price` of B0 of Qwen3-VL-8B (it at least matches the incumbent). Freeze the SMALLEST model among those (ties: higher DEV `price`, then fewer calls).
5. TEST (29 scenes, both conditions) is run ONCE for: the frozen configuration, B0 of Qwen3-VL-8B (reference row), B0 of the frozen model if it differs (so the 3D arm can be separated from the model change). Nothing else is scored on TEST; the same `cropname_core` scorer, same paired bootstrap, same McNemar.
6. Non-inferiority reading of the size axis (descriptive, reported on DEV): a small-model configuration "matches" an 8B baseline (reported against both the 8B B0 `c4.T0.Cj` and the 8B single-best-crop `n1.T0.Cj`, the owner's "single crop") if the lower end of the CI of (configuration - 8B baseline) is > -5 points.

## 7. Compute, order, budget

Budget: 16 GPU-hours for the track (raised from 10 by the owner); one GPU job at a time (`-p gpu_rtx6000,gpu_h100 --nice=300`, job names `name3d_*`, logged in COORDINATION.md before every submission). Expected: embeddings + retrieval ~0.5 h; Qwen3-VL-8B full DEV grid (both conditions) ~1-1.5 h; each small model ~0.5-1 h; Uni3D arm ~0.5 h; frozen TEST + real scans ~1 h; PointLLM (only if budget remains) <= 3 h. Order: geometry / crops / bundles on the local CPU (<= 5 workers, nice 15) -> embeddings -> 8B grid -> small models -> Uni3D -> freeze -> TEST -> real scans -> optional (nightgen check, PointLLM). Costs reported per scan: model calls, prompt / completion tokens, GPU seconds per scan on a saturated server, and sequential latency (one worker) for a subset; weights GiB from the vLLM log. Whether a configuration could run on a phone is judged only from the measured weights memory and latency, with no claim about devices that were not measured.

## 8. Hypotheses (pre-declared predictions; each can fail)

* H-A: multi-view on 3D-chosen views helps little over B0, which already uses 4 azimuth-diverse sharp views and is limited by recognisability of the rendered textures, not by the viewpoint (CROP_NAMING reading 3; REAL_CHECK). Prediction: A2-5 / A1-5 within +-4 points of B0; A2-1 below B0 by 3-10 points.
* H-B: the size text helps foods that look alike at different scales and can mislead small models. Prediction: +0 to +5 points on `price` for the 8B; neutral or negative for the 1-2 B models.
* H-C: SigLIP 2 retrieval alone is far below the VLM at top-1 (>= 10 points under B0 `price`) but has high hit@10; C2 re-ranking ~ B0 (+-4).
* H-D: Uni3D top-1 `price` <= 15 % (general-object training, sparse noisy colour points); S1 / S0 ~ B0 or below (the earlier plate-level pass N4 was not supported).
* H-size: with 3D-organised evidence a 4B model reaches within 5 points of the 8B baseline; the 1-2 B models stay well below it.
* H-F: gyoza, falafel, crab cake, quickbread, melons, tomato are missed by every arm (texture-limited, the same list as the crop-naming study).

## Amendments
(none yet)
