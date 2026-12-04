# Pre-registration: one scoring of the frozen configuration FROZEN-1 on the sealed CONFIRM plate set

Status: **DRAFT, written 2026-12-03 (track MAIN/prereg), NOT YET SEALED.** Nothing in this document has been scored. Sealing (section 8.2 and appendix A) fills the placeholders written as `<<...>>`, appends one "CONFIRM SEALED" entry to `/home/nate/Thesis/COORDINATION.md`, and commits this file together with the hash record. After sealing this file is append-only: a dated amendment may be added at the end (appendix B), and no amendment may change sections 3, 4 or 7.

This draft was written from documents, code and DEV result files only. The author opened nothing under `$S/nightgen2` or `$S/confirmcap` (`S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36`) and used no CONFIRM image, truth or score. Every number below comes from a file whose path is given next to it; the two DEV computations made for this document are in `pipeline/eval/prereg_dev_power.py` and `results/prereg/dev_power.{md,json}`.

Abbreviations. DEV = the 40 scenes of `$P/volseg/lists/all.txt` (12 pilot scenes s901000-s901011 and 28 segbench scenes s902xxx with N % 4 in 0, 1; 21 plate scenes, 19 bowl scenes; docs/LOW_RING.md 0.5). TEST = the 29 scenes s9020xx with N % 4 in 2, 3 (docs/NAME_3D.md section 1). CONFIRM = the nightgen2 set built from held-out v2 meshes (docs/POOL_WIDENING.md sections 9 and 10), plate scenes only (CLAUDE.md "Scope: plates only"). APE = absolute percentage error. "Points" = percentage points.

---

## 1. Purpose, what is frozen, what has and has not been seen

### 1.1 Purpose

One scoring, on scenes nobody has scored or looked at, of one fully automatic configuration, to answer: (a) how accurate are volume, name and calories of FROZEN-1 on simulated plated scans of held-out foods (the absolute estimate), and (b) is FROZEN-1 better than the shipped pipeline (BASE), and which of its parts carry the difference. The owner's instruction (COORDINATION.md, 2026-12-03 20:25 CST) is "freeze one plate configuration, score it once on the sealed CONFIRM set under a pre-registration". This document is that pre-registration.

### 1.2 What is frozen (definition lives in `docs/FROZEN_CONFIG.md` and `pipeline/eval/frozen_config.py`; both are hashed at sealing)

| # | component | choice | study that chose it | DEV evidence file |
|---|---|---|---|---|
| 1 | capture | stock ring (24 frames) + 8 low frames at 20 deg elevation = arm T2 | docs/LOW_RING.md 0.3, 1.9 | results/lowring/dev/summary.md |
| 2 | poses and depth | exported poses + the shipped pose refinement, `run_meal` defaults ("rung B") | docs/SURFACE_BIAS.md, docs/POSE_DEPTH_REFINE.md | results/surfbias/dev |
| 3 | segmentation | SAM 3 generic key "single food item" + P8a (keep per frame and name only the k best detections, k = the count of the name) + A1 heatmap name assignment (frozen configuration `results/heat/names/frozen.json`: agg p, beta 3, d0 0, no bimodal split, no non-food threshold) | docs/SAM_PROMPTING.md Addenda 1-3, docs/HEATMAP_CONSENSUS.md Part A | results/sp2/dev/report.md, results/heat/names/dev.md |
| 4 | volume | the shipped estimator through `run_meal`, stock hidden-volume `frac`, learned correction OFF (volume field `volume_pipeline_ml`) | docs/LOW_RING.md 1.5, docs/SURFACE_BIAS.md | results/lowring/dev/summary.md |
| 5 | naming | A5 of docs/NAME_3D.md: MiniCPM-V 4.6 chooses among a SigLIP 2 So400m top-10 shortlist pooled over 5 views (`C2.R.k5.K10.T0`); comparison namer: the shipped Qwen3-VL-8B (`foodscan.naming.name_scan`) | docs/NAME_3D.md amendment A5 | results/name3d/dev/freeze_A5.md |
| 6 | density and kcal | the adopted rule of the shipped pipeline: L1b name matching, `density_table.estimate_mass`, nutrition table, kcal fallback (Qwen3-VL-8B, temperature 0, cached) | docs/KCAL_E2E_BASELINE.md | docs/KCAL_E2E_BASELINE.md |

Nothing in the table is tuned on CONFIRM, and nothing is allowed to change after sealing (section 8). In `frozen_config.py` P8a takes k from the name counts produced by A5 (not from the oracle); where the runner needs a count or a name set, it comes from the namer of the arm, never from `gt/`.

### 1.3 What has been seen, by whom, and what drove which choice

* **DEV scenes drove every choice.** The capture (T2), the hidden-volume setting (stock `frac`), the P8a / A1 configuration, the A5 naming configuration and every threshold in sections 3 and 7 below were chosen or fixed on DEV (21 plate scenes for capture and volume; 40 scenes for segmentation and naming; the kcal baseline of docs/KCAL_E2E_BASELINE.md was measured on 69 scenes, DEV and TEST pooled, with nothing tuned).
* **TEST scenes (29, 101 items) were scored once by several component studies and the planner saw those results before composing FROZEN-1:** P8a / Ca (results/sp2/test/report.md), A1 (results/heat/names/test.md), A5 (results/name3d/test/score_test.md: A5 vs the 8B crop-naming baseline B0 +5.0 [-1.0, +12.2] price, exact -5.0 [-17.2, +7.0], GT-instance condition). The decision to put A5 into FROZEN-1 was made with that TEST result known; hypothesis H4 below therefore tests it afresh on unseen scenes. The low ring was chosen from DEV alone (docs/LOW_RING.md: TEST never rendered).
* **No composed chain has been run on any scene before the DEV dry run of the runner (`results/frozen/dev`, not present when this draft was written).** Every component's DEV / TEST number was measured with its inputs given by oracle information (P8a and A1 with the oracle name set and counts; A5 on instances of earlier runs); FROZEN-1 chains A5 names and counts into P8a and A1 with no oracle. The DEV numbers of docs/HEATMAP_CONSENSUS.md (A1 93.7 % / 89.1 % name accuracy) and docs/SAM_PROMPTING.md (P8a) therefore do not transfer to the composed chain.
* **Who touched the CONFIRM set, and for what:**

| who | what | source |
|---|---|---|
| MAIN/poolwide (jobs `ng2_gen`, `ng2_fin`) | generation of the scenes (BlenderProc, `iphone_v2`), the generator's QA gate (`synth.qa_gate`, including label volume against rendered mesh volume), one retry with seed + 1000 for a rejected scene, the `v3b_nom` variant (`eval.lidarsim_make`, CPU, same render), the manifest and family report | docs/POOL_WIDENING.md sections 9, 10; COORDINATION.md 17:10 EST entry |
| MAIN/poolwide | plate-only re-plan on 2026-12-03 20:58-21:20 EST, from plan and manifest metadata only (dish, family, counts), no image, no method output | docs/POOL_WIDENING.md section 10 |
| MAIN/confirmcap (jobs `ccap_`) | low-ring (T2) re-render of every accepted plate scene, automatic QA of both captures (`eval.confirmcap qa`), `v3b_nom` / `v3b_high` variants of both captures, the scene list (`eval.confirmcap lists`) | pipeline/eval/confirmcap.py docstring |
| nobody | any segmentation, volume, naming, correction method, any error computation, any preview | COORDINATION.md 15:00 CST and 17:10 EST sealing rule |

  The two QA tracks must attest at sealing (appendix A, check C1) that no one opened an image of a CONFIRM scan; `eval.lowring_qa.contact_sheet` and `synth.qa_gate --sheet` write pictures and are not to be called on CONFIRM scenes (confirmcap.py docstring).

### 1.4 Prior evidence the hypotheses are set against (DEV unless stated; all with scene-clustered 95 % CIs)

| quantity | value | file |
|---|---|---|
| capture T2 vs T0, plates, 66 items / 21 scenes, GT masks, rung B (shipped sensing): median APE | 11.3 vs 13.6, paired change **-2.3 [-9.9, +2.5]**; signed bias 2.0 vs 10.6, change -8.5 [-16.4, -2.2] | results/lowring/dev/summary.md; recomputed in section 6.1 |
| same, rung P (GT poses, noisy depth) / NP (GT poses, clean depth) | -2.6 [-6.2, -0.6] / -1.2 [-4.4, +1.2] | same |
| P8a vs P0, per-item strict volume APE, SAM masks, oracle names, 122 items / 40 scenes (plates and bowls) | 14.9 vs 16.5, change -1.6 [-3.7, +0.4] | results/sp2/dev/report.md (row p8a) |
| P8a own-name accuracy, DEV / TEST | 83.6 vs 66.4 (+17.2 [+9.5, +25.8]) / 79.2 vs 60.4 (+18.8 [+9.7, +27.8]) | results/sp2/dev/report.md, results/sp2/test/report.md |
| A1 name-to-instance accuracy (oracle names and counts), DEV / TEST | 93.7 [86.1, 100.0] / 89.1 [78.8, 97.2] against 63.3 / 60.4 for the pipeline's own names | results/heat/names/dev.md, test.md |
| A5 vs the 8B crop-naming baseline B0, `price`, GT-instance condition | DEV +13.1 [+3.3, +23.4] (odd-scene half +5.4); TEST +5.0 [-1.0, +12.2], exact -5.0 [-17.2, +7.0]; SAM condition TEST +3.0 [-2.9, +8.8] | results/name3d/dev/freeze_A5.md, results/name3d/test/score_test.md |
| shipped pipeline end to end (SAM 3 + 8B names, learned correction ON in that study), 69 scenes / 223 items | per-item volume APE 13.8 [11.0, 17.4]; per-scan kcal APE 39.4 [31.6, 47.8]; GT names as the single swap: per-scan kcal -10.8 [-24.7, -1.0] | docs/KCAL_E2E_BASELINE.md (scorer output is on the cluster, `$P/kcalgoal/score/results.md`) |

---

## 2. Arms and the exact comparison structure

### 2.1 Arms (arm names as in `pipeline/eval/frozen_config.py`, `ARMS`, `DIAG_ARMS`)

All arms are run on the same scenes. The stock capture is the scan as generated by nightgen2; the T2 capture is its low-ring re-render (docs/LOW_RING.md arm T2: the 24 stock frames + 8 frames at 20 deg elevation, same settled scene, same sensor parameters and persistent bias fields, per-frame noise draws independent). Learned correction is OFF in every arm (mass and kcal are priced from the raw volume).

| arm | capture | segmentation and naming | role |
|---|---|---|---|
| **BASE** | stock | shipped: Qwen3-VL-8B names (`foodscan.naming.name_scan`), SAM 3 plated stack with name prompts, no P8, no A1 | the comparator ("the shipped pipeline today") |
| **CAP** | T2 | as BASE | capture half-arm |
| **SEG** | stock | P8a + A1 + A5 | segmentation / naming half-arm |
| **FROZEN1** | T2 | P8a + A1 + A5 | the configuration under test |
| **NAM8** (required, see 2.3) | T2 | as FROZEN1 with the A5 name set and counts replaced by those of the shipped 8B namer (same P8a, same A1) | isolates naming for H4 |
| GTM_T0 / GTM_T2 (diagnostic) | stock / T2 | GT instance masks and GT names, shipped volume stage; no SAM, no namer | capture effect without segmentation error (H2) |
| ORN_T0 / ORN_T2 (diagnostic) | stock / T2 | the FROZEN1 segmentation chain with the oracle name set and counts instead of A5 | ceiling of the naming step |

GTM and ORN rows are **diagnostics**: they use GT information by construction, are labelled so in every table, and no decision in section 7 depends on them (H2 uses GTM rows as a hypothesis about the capture mechanism, not as a shipping criterion). Automatic arms (BASE, CAP, SEG, FROZEN1, NAM8) never read `gt/`: they run from a gt-free view of the scan directory (as the `vlm` arm of docs/KCAL_E2E_BASELINE.md did with "a work dir without any ground truth"); the function that builds the view is among the hashed files.

### 2.2 Contrasts (all paired: same scenes, same GT items, scenes resampled jointly)

| id | contrast | question | used for |
|---|---|---|---|
| C1 | FROZEN1 - BASE | full effect | **H1 (primary)**, H5, absolute estimate |
| C2 | CAP - BASE | capture effect, shipped segmentation and naming | fallback rule (7.4) |
| C3 | SEG - BASE | segmentation and naming package, stock capture | H3, fallback rule (7.4) |
| C4 | FROZEN1 - CAP | package effect at the T2 capture | exploratory |
| C5 | FROZEN1 - SEG | capture effect with the new package | exploratory |
| C6 | GTM_T2 - GTM_T0 | capture effect with GT masks and GT names | H2 |
| C7 | FROZEN1 - NAM8 | A5 against the shipped 8B namer inside the same chain | H4 |
| C8 | (FROZEN1 - SEG) - (CAP - BASE) | interaction (are the two halves additive) | exploratory |

Note on C3 and H3: SEG changes three things at once (P8a, A1, A5). H3 is a statement about that package. The split of the package is C7 (A5 against the 8B namer) and the diagnostic ORN rows.

### 2.3 What the other tracks must provide so that this structure is runnable (open until the sealing check)

* NAM8 must exist in the sealed runner (`frozen_config.ARM_SPEC` entry `("T2", "frozen_n8b")` or equivalent). It reuses stages that FROZEN1 already needs (`names8b`, the SAM 3 dump holding the 8B-name prompts, A1); no new GPU stage is expected. **If NAM8 is not in the sealed runner, H4 is declared NOT TESTED**; no substitute is evaluated for any decision.
* The scoring must also work on the `v3b_nom` and `v3b_high` variants of both captures where they exist (section 5).

---

## 3. Metric definitions (exact; `pipeline/eval/frozen_score.py` implements this section)

Notation. Scene s of the frozen list, scored GT item g of s. Volumes in mL, errors in percent. "Run" = the run JSON of an (arm, scene) cell.

### 3.1 Units, truth, matching

**M0 (scored GT items).** The scored GT items of a scene are those of `synth_learn.rm_match.gt_items` / `eval.kcal_e2e_plated.gt_rows`: GT `volume_ml` > 1 mL and not `off_container`. Truth per item: `volume_ml` (the mesh volume x serving scale), `mass_g`, `kcal`, `name` of `gt.json`. The set is a property of the scene and must be identical in the stock and the T2 `gt.json` (the scorer asserts equal ids, names and volumes for both captures; a mismatch is a scene-list error found before sealing, not a scoring choice).

**M1 (geometry-based matching of predicted items to GT items).** Matching never uses a predicted name. Two stages, both existing code, identical for every arm:

1. `synth_learn.rm_match.match_scene(result, lift_path, scene_dir, identity=...)`: every lift point is registered to the GT frame by the rigid trimmed ICP of `rm_match.reg_icp` (30 iterations, trim 0.8, at most 8000 points, `np.random.default_rng(0)`); a lift point takes the GT instance of the nearest GT food surface point within 5 mm (`MATCH_MM`); a GT item is OWNED by the pipeline label with the highest IoU between its lift points and the GT item's, with at least 20 shared points (`MIN_OWN_PTS`). `identity=True` only for the GTM arms (the lift label is the GT id).
2. `eval.kcal_e2e_plated.assign` with the point overlaps `ov` from `eval.samlift_freed.overlap` (same registration and 5 mm rule): a kept item that owns several scored GT items is assigned to the one with the best overlap IoU (tie: larger GT volume), its full prediction scored against that one; when several kept items are assigned to the same GT item (fragments) the ROW is the one with the largest overlap, the others are absorbed fragments.

If a scene has no overlap file for an arm the scorer stops (no silent fallback to the "largest GT volume" proxy of `honest_metric`).

**M2 (rows, missed, spurious).** A scored GT item with a row is FOUND; one without a row is MISSED (merged away into another item, dropped, never lifted, or the whole run failed). A kept predicted item that is neither a row nor an absorbed fragment is an EXTRA (orphan, false positive, item matched only to an unscored GT item). Counting rules, fixed:

* a missed item counts in every per-item denominator with APE 100 and estimate 0 (signed error -100); it counts as a wrong name; its kcal is 0;
* an extra is not a per-item row (it cannot improve or worsen a per-item median) but is counted in three places: extras per scene (`rec["extras"]`), the extra volume share, and the per-scan totals of volume and kcal (the user sees it). Absorbed fragments stay in the scan totals with no swap, as in `kcal_e2e_plated.arm_values`;
* the extras per scene (mean over scenes) and the missed share are reported for every arm and are harm criteria (7.3).

**M3 (strict row convention, and why).** One row per scored GT item, missed = 100, as in `eval.honest_metric` strict, with the fragment rule and the overlap pick of `eval.kcal_e2e_plated.assign` (the scorer of docs/KCAL_E2E_BASELINE.md and of the name studies). Reason: one matcher then serves volume, name and kcal, so the three metrics are computed on the same item-to-GT pairs; `honest_metric.scene_rows` lets the LAST fragment in dictionary order win and falls back to the largest GT volume without overlaps, which is order dependent.

### 3.2 Volume

**M4 (volume estimate).** `V_hat` = `volume_pipeline_ml` of the row item when present, else `volume_ml` (the geometry stage's own volume; the same field as `eval.surfbias_run.pipeline_volume` and the `raw` variant of `eval.volseg_score`). Learned correction is off, so both fields coincide; the rule is stated so that a leak of a correction would not change the scored quantity.

**M5 (strict per-item APE).** `APE_g = 100 |V_hat / V_g - 1|`; missed: `V_hat = 0`, APE = 100. Unit of analysis = scored GT item; cluster = scene. Same quantity as `strict` in `eval.honest_metric.metrics` and `v_ape` in `eval.kcal_e2e_plated.arm_values`, and as the per-item APE of `eval.surfbias_run` / `eval.lowring_agg` (`100 |total_ml| / gt_ml`) for items that have a row.

**M6 (signed error).** `e_g = 100 (V_hat / V_g - 1)`. **Headline signed error = the median over FOUND items only** (a missed item has no estimate that could be biased; its omission is reported by the missed share next to it). Secondary: the median over all items with missed counted as -100 (this is what `kcal_e2e_plated.arm_values` returns as `v_sgn`).

**M7 (per-scan volume).** `100 |sum of V_hat over every kept item (rows, absorbed fragments, extras) / sum of V_g over scored GT items - 1|` (`tot_v_ape`). A failed run has total 0, APE 100.

**M8 (convex and concave items).** Convexity = V_g / ConvexHull(GT item surface samples).volume, the samples being the item's `ItemTruth.pts` of `eval.surfbias_truth` exactly as `eval.surfbias_run.score_scene` computes `hull_ml` and `convexity`. Cut: **0.8411**, the median convexity of the 66 DEV plate items (`results/prereg/dev_power.json`, key `convexity_median_T0_plates`; docs/LOW_RING.md prints 0.84). Convex = convexity >= 0.8411, concave = below. The cut is fixed from DEV and is not recomputed on CONFIRM.

### 3.3 Naming

**M9 (right name on the right item, RNRI).** For a scored GT item g with row item i: the name of i is the `name` field of i in the FINAL run JSON (the name that feeds the density and kcal stage; with A1 a single name per item because the frozen A1 has the bimodal split off; if an item ever carries several names, the one with the largest volume share). A missed item is wrong. Two levels, both from `eval.cropname_core`:

* **exact**: `norm_name(pred) == norm_name(true)` (lower case, `_` and `-` to space, punctuation dropped, trailing plural `s` dropped except `ss`);
* **price**: `match_level(pred, true)["price"]`: exact, or the same FNDDS / table row, or kcal per gram within 15 % AND density within 15 % of the true name's (L1b lookups; docs/NAME_3D.md section 1).

RNRI-exact and RNRI-price are shares of ALL scored GT items (missed = wrong). **Naming accuracy among found items** (denominator: found items only, same two levels) is reported next to it to separate recall from naming.

**Where the studies differed, and the choice.** Three conventions exist. (a) `eval.segbench_score` (the `name_acc (matched)` column of results/sp2/dev/report.md) matches by 3D mask IoU >= 0.5 on visible GT points after a translation alignment, compares lower-case stripped names (no singularisation) and scores matched pairs only. (b) The "own-names acc" and "A1 acc" of docs/SAM_PROMPTING.md (DEV 66.4 -> 83.6 for P8a) and the "name-to-instance accuracy" of docs/HEATMAP_CONSENSUS.md Part A (93.7 % / 89.1 %) come from `eval.heat_name.evaluate` on the strict rows of `eval.volseg_score` (`honest_metric`, `rm_match` owners; among several owned GT items the largest GT volume is picked because no overlap file is used; the last fragment wins), missed = wrong, exact equality of the oracle names. (c) `eval.cropname_core` (docs/NAME_3D.md) uses `kcal_e2e_plated.assign` with overlap files, missed = wrong, and exact / row / price. **Chosen: (c)** (M1 matcher, missed = wrong, `norm_name`, `price`), because it is the convention of the A5 freeze and of the kcal chain, it reads the name that is priced, and `price` is the quantity that sets an item's kcal. Numbers of the three conventions are not interchangeable (for example the 93.7 % of A1 is convention (b) with oracle names and counts).

Primary level for H3 and H4 is **price** (docs/NAME_3D.md declared it primary before any run); exact is reported with equal prominence. NAME_3D's TEST showed price up and exact down for A5, so a disagreement of the two levels is a possible and pre-declared outcome (section 7.2).

### 3.4 Calories

**M10 (per-plate kcal error).** Per scene: `100 |sum of predicted kcal over every kept item (rows, absorbed fragments, extras; kcal None counts 0) / sum of k_g over scored GT items - 1|` (`tot_ape`; signed `tot_sgn`). Pricing is the pipeline's own: the final run JSON's `kcal`, no re-pricing by the scorer. Requirement on the runner: in one run every arm shares one kcal-fallback cache and one pricing setup, so that the same name gets the same kcal per gram and density in every arm (arms then differ only through names, masks and volumes). A failed run has total 0, APE 100.
**Population for kcal metrics:** scenes where every scored GT item carries `mass_g` and `kcal` (`kcal_ok` of `kcal_e2e_plated.gt_rows`) AND the manifest says `any_mass_suspect` is false (docs/POOL_WIDENING.md section 9 and `results/poolwide/ng2/README.md`: `mass_suspect` is "for segmentation / volume, NOT for calorie truth"). The same metrics on all `kcal_ok` scenes are reported as a sensitivity row. Per-item kcal APE (`k_ape`) is secondary, on items not flagged `mass_suspect`.

### 3.5 Statistics (one definition for everything)

* **Single-arm interval:** scene-clustered percentile bootstrap of the statistic, B = 10 000 resamples, `np.random.default_rng(0)` created afresh for each statistic, scenes drawn with replacement with all their items, 2.5 / 97.5 percentiles (`honest_metric.boot_median` convention).
* **Paired difference of medians** (B - A): `median over the common units of arm B - median of arm A`, both arms resampled jointly by scene (`kcal_e2e_plated.boot_delta`, `lowring_agg.paired_delta`); a difference of medians, not a median of differences. The median of the paired item differences and the shares of items improved / worse are reported next to it.
* **Paired difference of rates or means** (RNRI, missed share, extras per scene, crash share): difference of means, same bootstrap (`cropname_core.paired_acc_delta`).
* **Bootstrap p-value** (only for Holm, 4.2): `p = min(1, 2 (1 + min(#{d* <= 0}, #{d* >= 0})) / (B + 1))` over the B resampled differences.
* **A CI "excludes 0"** when its two bounds are on the same side of 0.
* The bootstrap size is 10 000 for every interval in this study (the earlier studies used 2000 or 10 000; intervals in this study are therefore not bit-comparable with theirs, only comparable in size).

### 3.6 Absolute-estimate quantities reported for FROZEN1 (and for every other arm) whatever happens

Median strict APE (M5) with CI; median signed error of found items (M6) with CI; missed share; extras per scene; share of items with APE <= 10 %; mean APE capped at 100; 90th percentile; per-scan volume APE (M7); RNRI-exact / RNRI-price and naming accuracy among found (M9); per-plate kcal APE and signed (M10); crashed-scene count and runtime per scene.

### 3.7 Implementation checklist for the scorer author

1. Read the frozen scene list; for each (arm, scene) cell read `<root>/runs/<arm>/<set>/<scene>.json` and the overlap file. **An absent run file is a crash row, never a skipped scene** (`kcal_e2e_plated.load_arm` skips absent files; the CONFIRM scorer must not).
2. Build the record with `kcal_e2e_plated.scene_record(run, gt, scene, ov)` (a run that is `None`, has `error`, has no `gt_match` or no items is `failed`: every scored GT item is a missed row).
3. Compute per-item rows (M5, M6, M9, M8 and the manifest strata) and per-scene rows (M7, M10, extras, missed) once; write them to CSV (3.8) before any statistic.
4. Compute statistics only from those CSVs with the bootstrap of 3.5; keep the arm / scene / item order sorted so that the seed gives reproducible resamples.
5. The scorer must refuse to run unless the row manifest hash (8.3) matches, and must exit without printing any metric when any assertion fails (matcher exception, mismatched `gt.json` of the two captures, a scene missing from a manifest). A scorer bug may be fixed only if no arm's number was printed, and the fix must not change a definition above.
6. Unit tests on synthetic rows for every definition, including: missed = 100 in every denominator, an extra not a row, a crashed scene in both arms' denominators, absent file = crash, fragments absorbed.

### 3.8 Published rows (so that anyone can recompute every number)

`results/confirm/rows_items.csv`: arm, scene, gid, true name, V_g, convexity, family, family_fresh, mesh_in_old_pool, recipe, found, row item id, V_hat, APE, signed error, predicted name, exact, price, true kcal, predicted item kcal, mass_suspect. `rows_scenes.csv`: arm, scene, status (`ok`, `pipeline_failure`, `infra_rerun_ok`), failure reason, number of kept items, extras, absorbed fragments, per-scan volume APE, per-scan kcal APE and signed, kcal population flags, runtime. `crash_rows.csv`: every non-`ok` cell with its log path. Plus `summary.json` / `summary.md` with every statistic of sections 3 to 5.

---

## 4. Hypotheses

Direction and threshold of every hypothesis are fixed here. Intervals are the 95 % scene-clustered bootstrap intervals of 3.5. Every scene of the frozen list and every scored GT item of it enters every primary analysis (analysis as listed, no per-protocol subset); a crashed cell enters as a crash row (8.4). A "difference" is arm B minus arm A, so negative = better for APE-type metrics and positive = better for accuracy-type metrics.

### 4.1 The hypotheses

| id | statement | estimand | SUPPORTED iff |
|---|---|---|---|
| **H1 (primary)** | FROZEN-1 has a lower median per-item volume APE than BASE on the same scenes, fully automatic chain | `median APE(FROZEN1) - median APE(BASE)`, all scored GT items of all scenes of the frozen list, strict (M5, missed = 100), rung B (shipped sensing), iphone_v2 | upper bound of the CI < 0 |
| **Absolute estimate** | not a hypothesis; reported whatever happens | FROZEN-1 median strict APE and median signed error of found items (M5, M6), each with CI; plus the same for every arm | n.a. |
| **H2** | capture effect with GT masks: T2 lowers the median APE against the stock capture | `median APE(GTM_T2) - median APE(GTM_T0)`, strict, rung B | Holm-adjusted p < 0.05 and point estimate < 0 |
| **H3a** | segmentation / naming package raises right-name-on-right-item at the stock capture | `RNRI-price(SEG) - RNRI-price(BASE)` | Holm-adjusted p < 0.05 and point estimate > 0 |
| **H3b** | the package does not harm volume (a no-harm check, no direction claimed) | `median APE(SEG) - median APE(BASE)` | upper bound of the CI < +2.0 points (the guard of docs/SAM_PROMPTING.md, "not worse by more than 2 points"); not part of the Holm family |
| **H4** | A5 names better than the shipped 8B namer inside the same chain | `RNRI-price(FROZEN1) - RNRI-price(NAM8)` | Holm-adjusted p < 0.05 and point estimate > 0 (judged on price; exact is reported and may reverse, 7.2) |
| **H5** | per-plate kcal error is lower for FROZEN-1 than for BASE | `median per-scan kcal APE(FROZEN1) - median(BASE)`, kcal population of 3.4 | Holm-adjusted p < 0.05 and point estimate < 0 |

### 4.2 Multiplicity (fixed now)

One primary hypothesis, tested at the 5 % level with no adjustment and no gatekeeping: secondaries are reported whatever H1 shows. The four secondary tests H2, H3a, H4, H5 form ONE Holm family (bootstrap p-values of 3.5, adjusted by Holm over the four); an unadjusted CI is reported next to each adjusted p, and a secondary is called SUPPORTED only by the adjusted rule in the table. H3b, every contrast labelled exploratory (C4, C5, C8), every sensitivity row (section 5) and every metric not named in the table are **exploratory: unadjusted intervals, no label, no decision depends on them**.

### 4.3 Expectations written before scoring (so that surprise is measurable)

From the DEV rows of 1.4 and section 6: the capture part of H1 is about -2 points (DEV -2.3 at rung B), the segmentation part about -1.6; the sum of the two DEV point estimates is -3.9. At 150 to 200 scenes the projected half-width of the H1 interval is 2.5 to 2.2 points (section 6.3), so H1 is more likely SUPPORTED than not only if the DEV effects add and hold. Winner's curse is known for A5 (DEV +13.1, TEST +5.0), so the effects should be expected to be smaller than DEV. H3a is expected to be clearly SUPPORTED (+17 to +19 points of own-name accuracy for P8a on DEV and TEST), H4 uncertain (price up, exact down), H5 likely INCONCLUSIVE (a per-plate kcal difference of less than about 7 points cannot be resolved at 200 scenes, 6.3).

---

## 5. Pre-specified sensitivity rows (all exploratory: unadjusted intervals, no labels, none enters section 7)

For each row: the absolute medians of BASE and FROZEN-1 and the paired difference of medians (C1), on the stated subset, with the subset size. Subsets are fixed by files written before scoring.

| row | subset | definition | source of the flag |
|---|---|---|---|
| S1 | sensor `lidar_v3b` nominal | BASE on the stock v3b_nom scan, FROZEN1 on the T2 v3b_nom scan, same scenes (only those where both exist and carry identical `lidar_params`); also the iphone_v2 numbers of the same scenes | `eval.confirmcap variants`, `variant_status` |
| S2 | sensor `lidar_v3b` high (persistent bias 4.8 mm) | same | same |
| S3 | held-out FRESH families vs SEEN families | items whose manifest `family_fresh` is true / false (a fresh family had no mesh in the old 51-mesh pool, any split); also scenes by `family_status` (fresh_only / mixed / seen_only), counts only | manifest; `confirmcap.family_status` |
| S4 | meshes seen in DEV / TEST | scenes with no item whose manifest `mesh_in_old_pool` is true | manifest |
| S5 | convex vs concave items | M8, cut 0.8411 | scorer, M8 |
| S6 | orbit recipe v1 vs v2 | scenes by manifest `recipe` (v1: stock ring at 35-65 deg elevation; v2: steep orbit centred at 68 deg). On v2 scenes T2 is "steep orbit + low ring", which is arm T5 of docs/LOW_RING.md and was rendered but never scored on DEV | manifest |
| S7 | kcal on all `kcal_ok` scenes (including `mass_suspect`) | M10 without the mass_suspect exclusion | manifest |
| S8 | truth volume source | scenes with a repaired-mesh item (`volume_source` = `mesh_repaired_meshfix`) vs welded only | manifest |
| S9 | selection check for the T2 requirement | if more than 5 % of the accepted plate CONFIRM scenes are absent from the list only because their T2 capture failed QA (`confirmcap_summary.json`, `failures`), BASE alone is run on those scenes after the primary scoring and compared (median APE, CI) with BASE on the included scenes | `confirmcap_summary.json` |

Rows S1 and S2 are the only ones that need extra pipeline runs besides S9; if a variant is missing for a scene the row is computed on the scenes that have it and says so.

---

## 6. Power and minimum N (DEV data only)

### 6.1 Independent recomputation of the LOW_RING plate headline (T0 and T2, rungs B / P / NP)

Method: `pipeline/eval/prereg_dev_power.py` reads only `results/lowring/dev/items.csv` (791 rows, plates only, 21 scenes) and imports nothing from `eval.lowring_agg`. APE = `100 |total_ml| / gt_ml`, signed = `100 total_ml / gt_ml`, items matched on (scene, item id) at each rung, medians, paired difference of medians (T2 - T0), 2000 scene-clustered resamples, seed 0, percentile CI (the convention declared in docs/LOW_RING.md 0.4). Output: `results/prereg/dev_power.{md,json}`.

| rung | n items / scenes | APE T2 | APE T0 | change in APE | signed T2 | signed T0 | change in signed |
|---|---|---|---|---|---|---|---|
| B | 66 / 21 | 11.3 [6.8, 16.2] | 13.6 [9.6, 19.2] | **-2.3 [-9.9, +2.5]** | 2.0 [-4.0, 8.6] | 10.6 [5.4, 17.2] | -8.5 [-16.4, -2.2] |
| P | 66 / 21 | 7.7 [5.9, 10.1] | 10.3 [8.8, 16.2] | **-2.6 [-6.2, -0.6]** | 3.5 [-1.2, 7.6] | 9.3 [3.6, 13.8] | -5.8 [-9.7, -3.1] |
| NP | 66 / 21 | 4.4 [3.3, 5.8] | 5.6 [3.7, 8.2] | **-1.2 [-4.4, +1.2]** | -2.8 [-5.1, -0.6] | 2.3 [-2.2, 5.9] | -5.1 [-7.6, -2.5] |

**Agreement with docs/LOW_RING.md section 1.1 and results/lowring/dev/summary.md: AGREE.** All 33 compared quantities (n items, the two medians, the paired change with both bounds, the two signed medians, the paired signed change with both bounds, at each of the three rungs) match the documented one-decimal values; disagreements: 0. The recomputed median convexity of the plate items is 0.8411 (the doc prints 0.84).

### 6.2 Resampling study of the interval width (capture part of H1, and H2)

The DEV rung-B comparison (T2 against T0, GT masks, shipped sensing) is exactly the DEV analogue of H2 and the capture part of H1. To project its interval to N scenes, N scenes were drawn with replacement from the 21 DEV plate scenes (items of a scene stay one cluster), the paired difference of medians and its cluster-bootstrap CI (400 resamples) computed, 200 replicates per N (seed 1); the study reproduces the observed half-width at N = 21 (6.2, observed 6.2).

| N scenes | rung B: mean CI half-width (10-90 % range) | share of replicates with CI < 0 if the DEV effect (-2.3) were true / if halved | rung P: mean half-width |
|---|---|---|---|
| 21 (DEV) | 6.21 (4.50-8.18) | 0.20 / 0.08 | 2.95 |
| 50 | 4.10 (2.93-5.31) | 0.35 / 0.16 | 1.79 |
| **100** | **2.89** (2.08-3.80) | 0.68 / 0.23 | 1.15 |
| **150** | **2.26** (1.61-3.06) | 0.88 / 0.26 | 0.90 |
| **200** | **2.01** (1.44-2.72) | 0.92 / 0.42 | 0.74 |

(Source: `results/prereg/dev_power.md` part B.) The width at the shipped sensing is dominated by two independent noise realisations (the two captures differ in per-frame noise, docs/LOW_RING.md amendment (ii)), the drift walk and the carve / plane gate; rung P, without the drift, is far narrower.

### 6.3 Projection for H1 (capture and segmentation parts together)

The segmentation part is taken from the one DEV paired interval for P8a on per-item volume (-1.6 [-3.7, +0.4], 40 scenes, results/sp2/dev/report.md): half-width 2.05, scaled by sqrt(40 / N) and added in quadrature to the capture part. Normal-approximation power uses SE = half-width / 1.96; the minimum detectable effect at 80 % power is 2.8 SE.

| N scenes | capture part | segmentation part | **projected half-width of H1** | minimum detectable effect (80 % power) | power if the true effect is -1 / -2 / -3 / -3.9 / -5 points |
|---|---|---|---|---|---|
| 100 | 2.89 | 1.30 | **3.17** | 4.52 | 0.09 / 0.24 / 0.46 / 0.67 / 0.87 |
| 150 | 2.26 | 1.06 | **2.50** | 3.57 | 0.12 / 0.35 / 0.65 / 0.86 / 0.98 |
| 200 | 2.01 | 0.92 | **2.21** | 3.16 | 0.14 / 0.43 / 0.76 / 0.93 / 0.99 |

-3.9 is the sum of the two DEV point estimates (-2.3 and -1.6). These half-widths are **lower bounds**: the DEV source has GT masks (no SAM 3 variation between captures, no missed items), 21 scenes of one generator and no unseen families, and the P8a interval comes from one capture, whereas FROZEN-1 against BASE changes the capture as well, so the SAM masks differ between the two arms. The two other DEV sources are used the same way for the secondary hypotheses (square-root scaling of one published interval, indicative only): H3a, P8a own-name accuracy +17.2 [+9.5, +25.8] on 40 scenes gives half-widths 5.2 / 4.2 / 3.6 points at N = 100 / 150 / 200 (TEST +18.8 [+9.7, +27.8], 29 scenes: 4.9 / 4.0 / 3.5); H4, A5 vs the 8B on TEST +5.0 [-1.0, +12.2], 29 scenes: 3.6 / 2.9 / 2.5 (DEV +13.1 [+3.3, +23.4], 40 scenes: 6.4 / 5.2 / 4.5); H5, GT names as a swap on per-scan kcal -10.8 [-24.7, -1.0], 69 scenes (docs/KCAL_E2E_BASELINE.md): 9.8 / 8.0 / 7.0. `results/frozen/dev/` did not exist when this draft was written: if it exists at sealing, section 6.3 is re-derived from it and the re-derivation is recorded in appendix B before sealing (it may not change N_min below).

### 6.4 Minimum N (fixed now)

* **N = number of plate scenes in the frozen list with at least one scored GT item.**
* **The run is declared UNDERPOWERED if N < 100.** At 100 scenes the projected half-width of H1 is 3.2 points (minimum detectable effect 4.5, more than the 3.9 DEV sum); below that the DEV effects cannot be resolved even if they are real.
* Target N = 200 (half-width 2.2, minimum detectable effect 3.2). Between 100 and 199 the run is valid and is reported with its achieved N and the corresponding row of 6.3.
* Consequence of UNDERPOWERED (7.1): a result that would be NOT SUPPORTED is reported as INCONCLUSIVE; a SUPPORTED result stands, labelled with the N.

---

## 7. Decision rule and what ships

### 7.1 Label for H1 (fixed now)

Let [L, U] be the 95 % interval of `median APE(FROZEN1) - median APE(BASE)` (negative = FROZEN-1 better).

| label | condition |
|---|---|
| **SUPPORTED** | U < 0 |
| **NOT SUPPORTED** | L > -2.0 (the interval rules out every improvement of 2.0 points or more; this includes FROZEN-1 being significantly worse, L > 0). 2.0 points is the "ADOPT" threshold of docs/LOW_RING.md 0.9 and `eval.lowring_agg.ADOPT_DELTA_PTS` |
| **INCONCLUSIVE** | otherwise (L <= -2.0 and U >= 0), and every case that would be NOT SUPPORTED when N < 100 |

The point estimate and interval are always printed next to the label. A statistically SUPPORTED change smaller than 1 point is labelled SUPPORTED and the sentence "below the 1-point threshold of docs/LOW_RING.md 0.9" is added.

### 7.2 Labels for the secondaries

H2, H3a, H4, H5: SUPPORTED by the rule of 4.1 (Holm-adjusted p < 0.05, right sign); REVERSED if the adjusted p < 0.05 with the opposite sign; NOT SHOWN otherwise. H3b: NO HARM if U < +2.0, otherwise HARM POSSIBLE. H4 is judged on price; if the exact level shows the opposite sign with an interval excluding 0 the label is SUPPORTED WITH CAVEAT (exact reverses), as the TEST of A5 (price +5.0, exact -5.0) makes possible. H4 is NOT TESTED if NAM8 is absent (2.3).

### 7.3 What counts as harm

FROZEN-1 (or a half-arm) is flagged HARMFUL against BASE if any of the following holds on the paired comparison of 3.5:

1. median strict volume APE: L > 0;
2. per-plate kcal APE (kcal population): L > 0;
3. RNRI-price: U < 0;
4. missed share (mean over scenes): the difference has L > 0 and a point estimate above +2 percentage points;
5. extras per scene: the difference has L > 0 and a point estimate above +0.25 (the guard of docs/SAM_PROMPTING.md);
6. crashed scenes: the share of scenes with a pipeline failure (8.4) is higher than BASE's by more than 2 percentage points.

Harm criteria are evaluated and reported whatever the label of H1.

### 7.4 What ships

"Ships" means: the configuration used for the real capture session and named as the system in the thesis.

| H1 | harm flag for FROZEN-1 | ships |
|---|---|---|
| SUPPORTED | none | **FROZEN-1** |
| SUPPORTED | any | the component rule below |
| INCONCLUSIVE or NOT SUPPORTED | any | the component rule below |

**Component rule (the pre-registered half-arm comparisons).** Admit a candidate when it passes its own test against BASE:

* CAP is admitted iff the paired C2 interval of median strict APE has U < 0 and CAP has no harm flag. (A capture change costs user effort, which the owner declared free; it costs no model risk.)
* SEG is admitted iff H3a is SUPPORTED, H3b is NO HARM, the C3 per-plate kcal difference has U < +3.0 points, and SEG has no harm flag.
* BASE is always admitted.

Ship the admitted non-BASE candidate with the lower point estimate of median strict APE (exact tie: CAP); ship BASE if none is admitted. FROZEN-1 itself can only be shipped by the first row of the table; it is never assembled from the two half-arms by this rule (so a harmful combination of two individually admitted halves is not shipped). The 3.0-point kcal tolerance and the 2.0-point volume tolerance are conventions fixed here, not derived from data.

### 7.5 What the result may be called

Only the labels of this section, with the achieved N, the interval and the harm flags, may be used for the claim "FROZEN-1 improves on the shipped pipeline". No threshold, label, population or comparator may be changed after the scorer has been run.

---

## 8. Run protocol

### 8.1 Preconditions (all must hold, checked and logged before sealing)

* P1. `results/frozen/dev` shows the runner and the scorer completing on the DEV plate scenes (21 scenes, stock and T2 captures from `$S/lowring/arms`) for every arm of 2.1, with zero unexplained crash rows.
* P2. The scorer passes its tests (3.7, item 6) and, on the DEV dry run, reproduces the per-item strict APE and per-scan kcal APE of BASE-type rows computed by `kcal_e2e_plated` and `honest_metric` directly from the same run JSONs (it calls those functions; the check guards the glue).
* P3. The frozen scene list exists (8.3) and N >= 100, or the UNDERPOWERED declaration is written into appendix A.
* P4. Attestations C1 (no image opened), C2 (no CONFIRM run of any method, no error computed) are written by MAIN/poolwide and MAIN/confirmcap.
* P5. This document is committed, and its commit id is in appendix A.

### 8.2 Sealing and the one run

1. **Seal.** Compute the hashes of 8.3, write them to `results/confirm/SEAL.json` and appendix A, append a "CONFIRM SEALED" entry to COORDINATION.md, commit. The seal is complete when the entry and the commit exist; the run may not start before.
2. **Run once.** One command (`<<CONFIRM_CMD>>`, recorded in docs/FROZEN_CONFIG.md and in appendix A) runs every arm on every scene of the frozen list. It verifies every hash of 8.3, refuses to start if the output root already holds a run marker, and creates the marker atomically. Two sets of runs are part of the same command: the main arms of 2.1 on iphone_v2, and S1 / S2 on the variants.
3. **Monitoring.** While it runs, only exit status, wall time, number of kept items and number of names per cell may be read. No volume, name, kcal or error of any arm, and no comparison with GT, may be computed on partial output.
4. **Row hash.** After the last cell finishes, hash the run JSON tree and write `results/confirm/rows.sha256`.
5. **Score once.** `frozen_score` verifies the row hash and writes the published rows and summary (3.8). The scorer is deterministic and may be re-run on the same rows; the "one scoring" is the first unblinding, and the first printed table is the result.
6. **Independent recomputation.** A second implementation (numpy and csv only, from the published rows, not importing `frozen_score`) recomputes H1 to H5 and the absolute estimate; any disagreement is published (as done for docs/LOW_RING.md in 6.1).
7. **Report.** `docs/CONFIRM_RESULT.md` states labels by section 7, all rows by 3.8, deviations from this document (none expected) and the threats of section 10 that materialised.

### 8.3 What is hashed at sealing (placeholders)

| item | what | sha256 |
|---|---|---|
| scene list (stock and T2) | `confirm_plates_both.txt` written by `eval.confirmcap lists` (accepted plate CONFIRM scenes whose stock and T2 captures both pass automatic QA, sorted, a pure function of the manifest and the QA JSONs) | `<<sha256>>` |
| scene metadata | manifest rows of the listed scenes (recipe, family, family_fresh, mesh_in_old_pool, any_mass_suspect, volume_source, variants present) as one JSON | `<<sha256>>` |
| list summary | `confirmcap_summary.json` including its `inputs_digest`, the counts by recipe and family status, the QA failures with reasons, the pending scenes | `<<sha256>>` |
| scan trees | sorted (relative path, size, sha256) of every file of every listed scan, stock and T2, and of the `v3b_nom` / `v3b_high` variants; `gt/` digested separately | `<<sha256>>` |
| runner | `pipeline/eval/frozen_run.py`, `frozen_gpu.py`, `frozen_a1.py` | `<<sha256>>` |
| scorer | `pipeline/eval/frozen_score.py` and the files it imports (`kcal_e2e_plated.py`, `honest_metric.py`, `cropname_core.py`, `synth_learn/rm_match.py`, `samlift_freed.py`, `surfbias_truth.py`) | `<<sha256>>` |
| configuration | `docs/FROZEN_CONFIG.md`, `pipeline/eval/frozen_config.py` (its `defining_files()` table of code and data hashes), `results/heat/names/frozen.json`, density / nutrition data files, the kcal-fallback cache as it is at sealing | `<<sha256>>` |
| shipped pipeline | the `pipeline/foodscan/*.py` set and `pipeline_fingerprint()` | `<<fingerprint>>` |
| model weights and servers | SAM 3 checkpoint, Qwen3-VL-8B-Instruct, MiniCPM-V 4.6 (`openbmb/MiniCPM-V-4_6`), SigLIP 2 So400m, the vocabulary `vocab.json`; vLLM and transformers versions | `<<sha256 list>>` |
| QA | `pipeline/eval/confirmcap.py` (the gates), `pipeline/eval/lowring_qa.py`, the generator's QA gate version | `<<sha256>>` |
| this document | `docs/CONFIRM_PREREG.md` | `<<sha256>>` |
| commit | the repository commit id of the sealed tree and the pre-registration commit id | `<<commit>>`, `<<commit>>` |

### 8.4 Crash rows, re-runs, exclusions

* **Crash rows.** A cell (arm, scene) is `ok` or a failure. A failure is a **pipeline failure** when the cause is not demonstrably outside our code and data: a Python exception in the pipeline, a time-out of the per-scene limit set in the sealed configuration, no kept items, a non-finite volume, a model-server error after the configured retries. It stays in the result as a crash row: every scored GT item of the scene is a missed row (APE 100, signed -100, wrong name, kcal 0), the per-scan volume and kcal APE are 100 (3.1 M2, 3.4). **A crashed scene is never dropped from the denominator of any arm**; both arms of a paired comparison keep the scene.
* **Infrastructure failure** = hardware fault, node loss, scheduler pre-emption or whole-job time-out, disk quota, file-system or network error, a model server that was down for reasons unrelated to the request. It is the **only** ground for a re-run. The re-run is logged in COORDINATION.md BEFORE it starts (cells, cause, scheduler evidence), uses the identical code, configuration and seeds, is limited to 2 attempts per cell, and keeps both logs; the re-run result replaces the failed cell and the cell is marked `infra_rerun_ok`.
* **Exclusions.** None after sealing. The scene list is frozen; a scene leaves the analysis only through the automatic QA rules of `eval.confirmcap qa` (file integrity, pose identity of the shared frames, sensor identity, provenance, GT-pose gate, zero error rows, `synth.qa_gate` on the T2 scan), which are evaluated before sealing, depend only on scan files and never on a method output or error. The reasons for every scene that is accepted by nightgen2 but absent from the list are published (`confirmcap_summary.json`, `failures` and `pending`).
* **All rows published**, including crash rows, the NAM8 / ORN / GTM diagnostics and every sensitivity row, whether or not they support the hypotheses.
* **Deviation clause.** Any deviation from this document (a changed command, a missed cell, an assertion that fired) is listed in `docs/CONFIRM_RESULT.md` with the reason; the labels are computed as pre-registered regardless.

---

## 9. Limits: what this run can and cannot support

* **Simulated everything.** Renders are BlenderProc images of scanned MetaFood3D meshes; the depth is the `iphone_v2` simulator (and `lidar_v3b` in S1 / S2), the poses are the simulator's ARKit-like drift. The simulator's pose error is a random walk per frame, with 7.8 mm and 2.3 deg of rigid error per frame in the exported poses; against the two real scans its rotation inconsistency is about twice the real one, its translation inconsistency about the real one (ratio 1.13 [0.93, 1.41]) and its global tilt (about 2 deg) is 3 to 10 times the real up deviation (docs/POSE_DEPTH_REFINE.md section 8.3, quoted in docs/SURFACE_BIAS.md section 0.9; N = 2 real scans, upper bounds), while real ARKit drift accrues per unit of time and is gravity-anchored (docs/LOW_RING.md 1.4). docs/LIDAR_SIM_V3.md does not state a pose factor. Consequence seen on DEV: a longer scan drifts more in the simulator, so the benefit of extra frames at the shipped sensing is probably understated, and the two captures differ in drift by construction. docs/LIDAR_SIM_V3.md states that the calibration of `lidar_v3b` is calibration and not validation (11 of 14 targets passed, no held-out scene).
* **No real scan, no real food.** TrueDepth is not measured. Whether the low ring is accepted by users, whether the real sensor's grazing-angle behaviour matches the simulator's (x1.9 noise amplitude at 70 deg incidence, docs/LOW_RING.md 0.3), and whether naming works on real photographs of real meals (docs/NAME_3D.md: 4 real cells, 34 Madima23 items) are not tested here. **Real validation is a separate pre-registered session** (MAIN/realkit); nothing in this run's result may be quoted as a real-world accuracy.
* **One generator, one set.** The CONFIRM scenes come from the same generator code, renderer and sensor model as DEV and TEST; unseen families test the food, not the generator.
* **Plates only.** No statement about bowls.
* **What the run can support:** a simulated-sensor estimate of the median per-item volume error, name accuracy and per-plate kcal error of FROZEN-1 on plated scenes of held-out foods; the paired difference against the shipped pipeline; which half-arm carries it; the choice of what to take into the real session.
* **Learned correction is OFF in BASE**, so BASE is "the shipped geometry stage with the correction switched off" (decision of the planner), not the correction-ON pipeline that docs/KCAL_E2E_BASELINE.md measured.
* **Power.** At N = 100 to 200 the H1 interval has a projected half-width of at least 2.2 to 3.2 points (6.3, lower bounds); a true effect below about 3 points may well be INCONCLUSIVE.

---

## 10. Threats to validity, written adversarially

| # | how this design could produce a favourable result that is not real | handling |
|---|---|---|
| 1 | **Leakage of DEV choices.** Every component was tuned or chosen on DEV (21 plate scenes for capture and volume), some on TEST as well; the shipped geometry stage, density table and `frac` were developed on the same families as DEV / TEST. CONFIRM families that overlap them (the six non-fresh families, items with `mesh_in_old_pool`) are partly seen. | Fresh vs seen families and no-old-mesh scenes are reported (S3, S4); the primary pools all items as pre-registered. Not eliminated: the pipeline's constants carry DEV information. |
| 2 | **TEST seen before composing FROZEN-1.** A5 was kept after its TEST result (+5.0 [-1.0, +12.2], exact -5.0) was known; P8a and A1 TEST results were seen. | Stated in 1.3. H4 re-tests A5 on unseen scenes; the choice of price as primary level is the one NAME_3D declared before it ran, not one made after TEST. |
| 3 | **The composed chain is untested.** Components were validated with oracle names and counts; FROZEN-1 chains A5 names and counts into P8a and A1 (a wrong count changes P8a's k and A1's slots). The favourable DEV numbers of A1 and P8a do not transfer. | Reported as the reason for the absolute estimate and for the ORN diagnostic (naming ceiling); the P1 precondition requires a DEV dry run of the composed chain before sealing. |
| 4 | **Matching rule favourable to one arm.** The matcher uses GT surface points and a registration to the GT frame; a more fragmented or more generous segmentation could gain rows. | One matcher for all arms (M1, M3); missed = 100, extras not rows but counted in extras per scene, per-scan totals and harm criterion 5; fragments are absorbed so that splitting an item under-estimates it rather than helping. A per-item median hides the tail, so the missed share, APE <= 10 % share, mean capped APE and p90 are reported (3.6). |
| 5 | **Selective scene acceptance.** The list requires the T2 capture to pass QA; a scene whose low frames are blocked by clutter or that fails any T2 gate is absent, which can select scenes where the low ring works. Acceptance by nightgen2 includes one retry with another seed. | S9 runs BASE on those scenes if they exceed 5 % of the accepted scenes; all QA reasons, retries and pending scenes are published; QA inputs are scan files only. Not eliminated for small shares. |
| 6 | **GT-dependent QA.** The generator's gate compares label volume with rendered-mesh volume and the T2 gates use GT poses and GT depth. | The gates use only generator and GT files, never a method output; they act identically on both captures of a scene, so they cannot favour one arm within a scene, but they define which scenes exist. |
| 7 | **Different noise draws between the captures** (docs/LOW_RING.md amendment (ii)): the 24 shared frames carry independent per-frame noise, the exposure key is re-metered over 32 frames, and T2 was rendered later than the stock scan. A systematic difference of render settings would look like a capture effect. | No bias in expectation, only variance, and the CIs include it (6.2). `eval.confirmcap qa` gates the shared frames: clean depth and masks of the 24 shared frames must agree (at most 0.05 % of pixels off by 1 mm, at most 50 mask pixels), sensor parameters and persistent bias fields must be identical (`check_sensor_identity`), provenance must say replay of the settled scene. The luminance ratio of shared frames is published. |
| 8 | **Low frames are noisier by design** (grazing incidence, 28 % of low-frame pixels without LiDAR return). | This is part of what is measured (the capture protocol includes it). |
| 9 | **T2 on recipe-v2 scenes is an untested geometry** (steep orbit + low ring = T5, never scored on DEV; docs/LOW_RING.md H5 expected larger hidden volume on steep orbits). | S6 splits by recipe; the primary pools both. |
| 10 | **Winner's curse.** A5 was the best of about 380 DEV configurations and shrank from +13.1 to +5.0 on TEST; the DEV effects in 4.3 are likely optimistic. | Power in 6.3 is shown for halved effects; expectations in 4.3 say so; the decision rule needs the CI, not the point estimate. |
| 11 | **Garden of forking paths in the scorer.** Many conventions exist (matcher, signed error, bootstrap size, which level of naming). | All fixed in section 3 with the reason; rows published; second implementation (8.2 item 6). |
| 12 | **Selective reporting.** | One primary, one Holm family, everything else exploratory by name (4.2, 5); every row published (3.8, 8.4). |
| 13 | **Kcal truth.** Meshes with suspect weights, and the circularity that the FNDDS table is also the truth source (docs/KCAL_E2E_BASELINE.md: with a perfect name the kcal-per-gram stage is optimistic). | `mass_suspect` scenes excluded from the kcal population (sensitivity S7 shows them); circularity applies to both arms alike and is stated in the report. |
| 14 | **Run-to-run nondeterminism of model servers.** Re-running the 8B namer changes about 3 % of names (4 of 129, docs/NAME_3D.md, RESULTS: DEV). | Not in the bootstrap; run once; RNRI differences of about 3 % are inside this floor; stated in the report. |
| 15 | **Baseline strawman.** BASE names only 23 % of items exactly (docs/KCAL_E2E_BASELINE.md), so H3a, H4 and H5 are easy against it. | BASE is the shipped pipeline by the owner's definition; ORN rows show what perfect names would give; H1 (volume) is the primary because it is the claim that a better naming alone cannot make. |
| 16 | **Peeking or editing after the fact.** | Seal, row hash, monitoring rule, one marker file, re-run only for infrastructure and logged beforehand, amendments append-only (8). |
| 17 | **Scene count shrinks.** Plate acceptance is slow (64 accepted by the 21:21 EST snapshot of docs/POOL_WIDENING.md section 10, target 200). | N_min = 100; below it the run is UNDERPOWERED by definition (6.4); whatever N is reached is written into appendix A before sealing and no scene is added after. |

---

## Appendix A. Sealing record (filled after the seal, 2026-12-04; the Status line at the top of this document predates the seal: the pre-registration is SEALED)

| field | value |
|---|---|
| pre-registration commit | `c07844f3e667ebdb88c6596232248091287bf4a9` (the sealed commit: pre-registration text and code; sha256 of this document as sealed `ee1bf2e74897ae20ea975bf4ee32d48274249a4c7d9f910a17d356e8ce147439`; this table was filled after the seal, the document hashed in SEAL.json is the version of that commit) |
| seal date and time | 2026-12-04 05:11-05:12 CST (SEAL.json `sealed_at` 06:11:47 EST, cluster clock); COORDINATION.md entry "MAIN/seal — PRE-REGISTRATION SEALED" 05:14 CST; one run started 05:14:47 CST |
| N plate scenes in the frozen list / by recipe v1 / v2 | **285** / 142 / 143 (list sha256 `d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265`, amendment B19) |
| scored GT items in the list | 1209 |
| fresh-only / mixed / seen-only scenes | 106 / 176 / 3 |
| scenes accepted by nightgen2 but not in the list (QA failures, pending) | 25 of 310 (22 fail only E2_near_plane, 1 fails E2_near_plane and F3_depth_vs_clean, 2 dead: B20; 0 pending), reasons in `results/confirmcap/primary/confirmcap_summary.json` |
| variants present for both captures | v3b_nom 285, v3b_high 285 |
| UNDERPOWERED declaration (N < 100) | no |
| attestation C1 (no image of a CONFIRM scan opened) by MAIN/poolwide, MAIN/confirmcap | compiled by MAIN/seal from the tracks' own recorded statements (their sessions had ended), 2026-12-04 05:02 CST, COORDINATION.md entry "MAIN/seal - ATTESTATIONS C1 / C2" (sources: docs/POOL_WIDENING.md, docs/CONFIRM_CAPTURE.md section 9, the entries of MAIN/poolwide, MAIN/confirmcap, MAIN/prereg, MAIN/frozen, MAIN/audit; plus a search of nightgen2 and confirmcap for picture files: none outside the scan trees and the non-sealed validation directory) |
| attestation C2 (no method run, no error computed on CONFIRM) | the same entry, 2026-12-04 05:02 CST; the only quantities computed from CONFIRM scans are QA statistics and numbers of the identity diagnosis, none an error of a method |
| one command | `CONFIRM_SEQ=none bash /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/code_c07844f3/scripts/bouchet/frz_confirm.sh /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/code_c07844f3 /nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/frozen/confirm/sealed` (B5, B22) |
| hashes | table 8.3: `results/confirm/sealed/SEAL.json` (sha256 `831732443fada0cc3724045cfa9c72e4ebc0103ab3361fc1e543c1c338ea1350`; 810 files, META.json `8d44391d2dfdc4dde0ae4320c16cd34fe752809aee5ad4eccc031489cdb5fb54`, capture summary `f32b3f31b62bbc17a256bb261462d106a41ad00d733f79f812ab9ac453ef4791`, QA digest `43ff0ab12f336530d03c30187cb88e3460aebe25127759c9768ffd9f94681e62`, scan-tree digests per capture and variant) |

## Appendix B. Amendments (dated, append-only; none may change sections 3, 4 or 7)

**Standing note for B1 to B17 (written 2026-12-03 between 23:30 and 23:59 CST by the independent audit track MAIN/audit, BEFORE sealing, before any CONFIRM scene was scored, run or opened).** The only data behind them are the DEV dry run `results/frozen/dev` (21 plate scenes), the audit's own checks (`docs/FROZEN_AUDIT.md`), the capture track's QA counts and `docs/CONFIRM_CAPTURE.md`; no amendment is motivated by how any arm compares with another. Where an amendment and the body of this document disagree, the amendment governs. Sections 3, 4 and 7 keep every definition, threshold and label; B9 contains three CLARIFICATIONS of section 3 (marked as such) where the text contradicted itself or could not be executed as written.

**B1 (a) Scene target and freeze of the list (amends 6.4 "target N = 200" and threat 17).** The plate target is **300** scenes. The scene list `confirm_plates_both.txt` is frozen when 300 plate scenes have both captures passing automatic QA, or at **08:00 CST on 2026-12-04**, whichever comes first, provided N >= 100; N < 100 at that time is UNDERPOWERED by 6.4 and the run is declared so. Because of B10 (scenes whose low-ring path fails the fixed near-plane gate are not in the list) fewer than 300 scenes pass both captures even when 300 are accepted by the generator (the capture track expects about 255); the 08:00 deadline is then the binding rule and nothing is added after it. The achieved N, by recipe and family status, is written into appendix A at sealing.

**B2 (b) Family-clustered sensitivity interval.** Meshes (and families) repeat across scenes, so scene-clustered intervals may be too narrow. Next to every scene-clustered interval of an item-level statistic the summary reports an interval with the same point estimate, the same B = 10 000 resamples and seed 0, but with the cluster = the food FAMILY of the item (manifest `family`; one cluster contains every scored item of that family in every scene; both arms of a paired comparison are resampled jointly through the (scene, item) rows). It is reported for the single-arm median APE, for H1, H2, H3b (upper bound), C1 to C7 median APE, and for the RNRI differences (H3a, H4). It is a SENSITIVITY: it decides no label and no Holm adjustment (the labels of sections 4 and 7 remain defined by the scene-clustered interval); if the two intervals disagree about the sign of H1 the report says so in its first paragraph. Per-scene quantities (per-scan volume, per-plate kcal, H5, missed share, extras, crash share) have no family cluster (a plate holds several families) and get none. Implemented in `eval.frozen_score` (`median_ape_family_clustered`, `rnri_*_family_clustered`, `H*.family_clustered`), recomputed independently in `pipeline/tools/audit_recompute.py`.

**B3 (c) The arm NAM8 as implemented (completes 2.1 / 2.3).** NAM8 = FROZEN1 (capture T2, P8a, A1) with the A5 name set and counts replaced by the shipped Qwen3-VL-8B namer's: the name set is `segment.prompt_names(naming.name_scan(...))` of that scan (the namer of arm BASE / CAP, run on the T2 capture's own crops), and **every name has count 1** because the namer returns a set without multiplicities (P8a keeps k = 1 detection per frame and name, A1 gets one slot per name and a surplus instance joins its best name). Everything else (pass-A instances, the SAM 3 dump, lift, volume, A1, re-pricing) is the code of FROZEN1, so NAM8 and FROZEN1 differ only in the names and counts. NAM8 is in the sealed runner (`frozen_config.ARM_SPEC["NAM8"] = ("T2", "frozen_n8b")`); H4 is therefore TESTED. Limitation (stated, not corrected): count 1 can matter only on scenes with repeated foods, where A5's instance-derived counts carry information that the 8B set cannot; H4 compares the two namers as they would run in the shipped chain (A5 names instances, the 8B namer names a set).

**B4 (d) Threats to validity added (numbered 18 to 21; sources `docs/CONFIRM_CAPTURE.md` sections 4 and 5, measured on the three non-sealed validation scenes).**

| # | threat | handling |
|---|---|---|
| 18 | **Independent noise draws on the shared frames.** The 24 frames common to the stock and the T2 capture carry independent per-frame noise / dropout draws (finalize noise stream depends on the frame set; share of noisy-depth pixels differing by more than 0.1 mm on the validation scenes 0.007 % / 46 % / 80 %, confidence 0.007 % / 0.8 % / 5.2 %). Clean depth, masks, GT poses, exported poses and sensor parameters are identical. | Not a bias in expectation (variance only: paired comparisons are noisier than a shared-noise design); included in every interval. |
| 19 | **Exposure.** The finalizer meters exposure over every 4th frame of the whole scan, so the shared frames of the T2 capture are developed slightly differently: mean luminance ratio T2 / stock 1.011 / 1.050 / 1.061 (single frames 0.97 to 1.12), i.e. the T2 capture is 1 to 6 % brighter. A segmentation or naming model sees a slightly brighter picture of the same frames. | Recorded per scene (`checks.shared_frames` in the QA JSON) and available as a covariate; not corrected. A systematic effect on naming or SAM masks is possible and would load on C2 / C1, not on C3 / C7. |
| 20 | **More frames, more simulated drift.** The simulator's pose random walk is per time step: 32 frames walk further than 24 (DEV median 14 mm / 3.3 deg at 24 frames, 17 mm / 3.8 deg at 32; validation scans 4.4-12.3 mm / 1.6-3.3 deg stock vs 6.1-17.5 mm / 1.9-4.5 deg T2). Real ARKit drift accrues per unit time and is gravity-anchored, so the effect of adding frames at the shipped sensing is probably understated in the simulator (see B7 for the rotation factor). | Part of the rung-B measurement; rungs P / NP are not affected (not scored here). |
| 21 | **Low frames are noisier by design.** Grazing incidence (1.9 times the smooth error at 70 deg incidence), about 28 % of low-frame pixels without a LiDAR return (confidence-2 share about 0.68 against 0.97 for stock frames), camera 0.30-0.39 m from the plate, rim clearance >= 0.20 m. | Part of what the capture protocol measures (as threat 8); the sensor-variant rows S1 / S2 show the dependence on the sensor model. |

**B5 (e) The one command and the time limits (fills `<<CONFIRM_CMD>>` of 8.2 and appendix A).** The command is `bash scripts/bouchet/frz_confirm.sh <CODE> <SEALDIR>` run on the cluster (login node; it only submits jobs), `<CODE>` = the deployment of the sealed commit (`scripts/bouchet/frz_deploy.sh`), `<SEALDIR>` = the output of the sealing kit `scripts/bouchet/frz_seal.sh` (SEAL.json, META.json, per-root lists). It submits one dependency chain per sensor root, one after the other (`CONFIRM_SEQ`: by default the next chain starts after the last GPU job of the previous one): `main` (iphone_v2, every arm of 2.1), `v3b_nom` and `v3b_high` (S1 / S2: BASE on the stock variant, FROZEN1 on the T2 variant, no diagnostics, no oracle prompts), `e2only` (S10, B12, all arms) and `s9` (S9, BASE alone, only if the kit wrote its list). Each chain = `frz_all.sh`: `frozen_seal verify` (every file of the sealed tree and of `data/`, the lists and META.json; the chain starts only if it passes) -> prep -> GPU a (shipped 8B namer, SAM 3 dumps) -> lift-a / bundle / BASE / CAP -> GPU b (A5, pass-B dump) -> SEG / FROZEN1 / NAM8 / ORN_* -> GPU kfb (kcal fallback) -> scorer. The scorer (`frozen_score all --seal`) re-verifies the seal, requires META.json and every arm, writes `rows.sha256` BEFORE it reads a row (8.2 steps 4-5) and publishes rows and summary to `<root>/score/` (copied to `results/confirm/<root>/`). Limits: per (arm, scene) cell of a CPU stage 3600 s, per scan of a GPU stage 7200 s (`frozen_config.SCENE_LIMIT_S`; a time-out is a pipeline failure, 8.4); job wall limits sized for 300 scenes (CPU stages 12 h in arrays of 56, GPU a 10 h, GPU b 6 h, kcal stage 4 h). A failed cell is never re-run by the chain; an infrastructure re-run is the explicit `frozen_run run --retry-errors` after the 8.4 log entry, and the cell is listed in `<root>/infra_reruns.json` (status `infra_rerun_ok`).

**B6 (f) Section 6 updated with the DEV dry run (label: DEV).** `results/frozen/dev` (21 plate scenes, 66 items, fully automatic chain, 0 crash rows) gives H1 = FROZEN1 - BASE median strict APE -3.31 [-9.27, +1.84] (13.31 -> 10.00 %), half-width 5.56 points at N = 21; median of the paired item differences -1.93, FROZEN1 better on 59 % and worse on 41 % of the items; the capture part C2 (CAP - BASE) -3.84 [-9.93, +0.61], the package part C3 (SEG - BASE) -0.50 [-3.11, +2.07] (upper bound above the +2.0 guard of H3b at N = 21). Resampling study `pipeline/tools/audit_power.py` (`results/frozen/audit/power_dev.{md,json}`; N scenes drawn with replacement from the 21 DEV scenes, 200 replicates, 400 inner resamples, seed 1; the composed chain, so capture AND segmentation vary between the arms, unlike the GT-mask projection of 6.2 / 6.3): mean half-width of the H1 interval **5.41 / 3.63 / 2.66 / 2.06 / 1.76 / 1.51 / 1.36 points at N = 21 / 50 / 100 / 150 / 200 / 255 / 300**, minimum detectable effect at 80 % power 7.7 / 5.2 / 3.8 / 2.9 / 2.5 / 2.2 / 1.9 points. These are LOWER BOUNDS (21 scenes of one generator, seen families, winner's curse of 4.3, resampling from 21 scenes cannot create the tails of a larger set), they replace nothing in 6.3 (the result document reports both), they do not change N_min = 100 (6.4), and they are not a prediction of the CONFIRM effect.

**B7 (g) Correction of the simulator's pose statement.** An earlier MAIN statement about the simulator's pose error relative to real ARKit is corrected: the simulator's pose ROTATION inconsistency is about TWICE the real one (real / simulated ratio of the rotation correction 0.48 [0.26, 0.94], of the table-normal spread 0.42 [0.33, 0.51]), while the TRANSLATION inconsistency matches (ratio 1.13 [0.93, 1.41]; N = 2 real scans, a consistency check, not an estimate). Source: `docs/POSE_DEPTH_REFINE.md` section 1 (label-free consistency, step 2) and section 8.3 (report only). Section 9 of this document already states this; B7 records that every statement elsewhere that the simulator's drift is uniformly larger or smaller than real ARKit's is superseded, and that the benefit of the 8 extra T2 frames at the shipped sensing is understated by an amount this study cannot quantify.

**B8 (h) Open choices of the draft closed from `docs/FROZEN_CONFIG.md`, `docs/CONFIRM_CAPTURE.md` and the audit.**
1. 2.3 NAM8: exists in the sealed runner (B3). The scoring of `v3b_nom` / `v3b_high` exists (B5); the variant roots hold only the scenes whose stock AND T2 variant exist with the right frame counts (the capture QA gated `lidar_params` identity), and `frozen_score variants` joins their rows with the main rows (S1 / S2 incl. the iphone_v2 numbers of the same scenes).
2. 1.3 / 8.1 P1: the DEV dry run exists (`results/frozen/dev`, 0 crash rows, gates g1-g3 pass, `hm_strict_diff_items` 0 in all 189 cells); the audit re-scored it with the audited scorer: no item or scene row changed (`results/frozen/audit/dev_rescore`).
3. 8.2 `<<CONFIRM_CMD>>`: B5. 8.2 step 4 / 5 (row hash): the scorer writes `rows.sha256` first.
4. 8.3 hash table: the seal hashes the whole `pipeline/` tree (code and the json it loads, e.g. `foodscan/hull_excess_model.json`, which the older list did not cover), every `scripts/bouchet/frz_*` file, `results/heat/names/frozen.json`, `results/frozen/model_hashes.txt` (weights, vocabulary, vLLM / transformers versions as measured by `frz_hash.sbatch`), `docs/CONFIRM_PREREG.md`, `docs/FROZEN_CONFIG.md` and every file under `data/` of the deployment (density, nutrition, FNDDS tables), plus the scene list, META.json, the capture summary (with its `inputs_digest`), a digest of the QA JSONs of the listed scenes and the scan-tree digests (`gt/` separately). The scorer's imports (`rm_match`, `surfbias_truth`, ...) are inside the `pipeline/` tree. The sealed commit id and the pre-registration commit id are recorded in SEAL.json. The deployment is `git archive` of the sealed commit, so an uncommitted edit cannot enter.
5. 8.3 "the kcal-fallback cache as it is at sealing": there is no shipped seed (`data/density/kcal_fallback_cache.json` is absent from the deployment, checked), so the cache of each root starts EMPTY and is filled by the single kcal stage (one cache for every arm of a root, temperature 0); the final `<root>/kcal_cache.json` is published with the rows.
6. 3.8 file locations: scorer output of a root is `<root>/score/{rows_items.csv, rows_scenes.csv, crash_rows.csv, summary.json, summary.md, rows.sha256}`, published under `results/confirm/<root>/`.
7. 8.4 time limits: B5. "Model-server error after the configured retries" is a pipeline failure; a failed 8B naming call is not persisted as a result (the cell has no names file and BASE / CAP of that scan become crash rows), and an A5 server error leaves the instance without a name and makes the A5 stage exit with status 3 (visible in the job's exit status; the counts are in the stage log).
8. Monitoring rule 8.2 step 3: the runner logs status, wall time, number of kept items and number of names per cell and nothing else (the earlier log line that printed per-scan totals was removed).

**B9 CLARIFICATIONS of section 3 made so that the scorer conforms (no definition of a metric is changed).**
1. *M1, "if a scene has no overlap file for an arm the scorer stops".* 3.1 and 8.4 contradict each other for a cell whose run has kept items but fewer than 50 lifted food points: `samlift_freed.overlap` then writes no overlap file, and 8.4 says that a pipeline run with no usable output is a pipeline failure that stays in the denominators. Stopping the scorer would make one degenerate cell block the first unblinding and force a scorer edit afterwards. CLARIFICATION: such a cell is a **pipeline failure with reason "no usable lift"** (crash row: every scored GT item missed, per-scan volume and kcal APE 100); the number of such cells is printed and listed in `crash_rows.csv`. The protection the sentence aims at, no silent fall-back to the "largest GT volume" proxy, is kept: there is no overlap-free matching path. An ABSENT run file, an error row, a naming failure, no kept items and a non-finite volume are crash rows as in 8.4.
2. *M2, "the extra volume share".* Defined as, per (arm, scene): the volume of the extras divided by the volume of every kept item (rows, absorbed fragments, extras), not defined for a cell without kept items; reported as the mean over the scenes where it is defined (`extra_vol_share`, `extra_volume_share_mean`). Extras are otherwise counted as in M2.
3. *6.4, N.* N = the number of scenes of the frozen list that have at least one scored GT item (the scorer counts exactly those). *4.2, Holm family.* The family is always the four hypotheses H2, H3a, H4, H5; a hypothesis that cannot be tested (arm absent) enters with p = 1 and is labelled NOT TESTED, so an absent arm can never make the other three look better. *8.4, status values.* `infra_rerun_ok` is read from `<root>/infra_reruns.json`; only `pipeline_failure` cells count as crashes in the crash share and in harm criterion 6.
4. *Sealed scoring.* With `--seal` the scorer refuses (nothing is scored, nothing is printed) when a sealed file, the metadata, the root's lists or the scene set differ from the seal, when META.json lacks a listed scene or a scored item (join by `scene:id`, checked against the mesh id `asset_id` of `gt.json`), when a main arm has no runs directory, or when the stock and T2 `gt.json` of a scene disagree (3.7 item 5).
5. *M8, convexity* is computed once per item from the STOCK scan's ground-truth samples and used for every arm and capture (a property of the item, not of the capture); S5 subsets, like every other subset of section 5, are chosen once by the (scene, item) keys of the BASE rows and applied to every arm. *S4* is a SCENE-level subset as written in the table (scenes with no item whose mesh was in the old pool; all items of those scenes), not an item-level one.

**B10 (planner decision of 2026-12-03 late evening, made without any outcome data and written here at the planner's instruction) Primary population: plate scenes whose low-ring path is clear by the fixed gate.** The capture track reports that 6 of the first 39 T2 captures of the sealed scenes fail the fixed automatic gate `synth.qa_gate` E2_near_plane (in at least one low frame the nearest visible geometry is 0.035-0.060 m from the camera, threshold 0.06 m) while all 39 stock captures pass. The gate stays as fixed. The primary population of every hypothesis is therefore "accepted plate scenes whose stock AND T2 captures pass every automatic QA gate, including E2_near_plane" (the list `confirm_plates_both.txt` as defined in 8.3, unchanged); such scenes are excluded from the primary list for ALL arms (BASE, CAP, SEG, FROZEN1, NAM8 and the diagnostics), so every paired comparison keeps the same scenes. The expected shrinkage is about 15 % (about 255 of 300 scenes). The exclusion counts (accepted, in the list, failing only E2_near_plane, failing for another reason, pending) are copied from `confirmcap_summary.json` into appendix A at sealing (the kit writes them to CHECK.json: `failure_classes`, `s9`). Because the excluded scenes are absent only because of their T2 capture, the S9 selection check (5) is triggered by construction (more than 5 % absent): BASE alone is run on their stock scans (`ARMSET=base`) after the primary scoring and compared with BASE on the listed scenes (`frozen_score s9`).

**B11 Threat to validity 22: selection on capture geometry.** The exclusion in B10 depends on scan geometry (an object close to the planned low camera path), not on any outcome and not on a method output, and it acts identically on every arm of a scene. But scenes with tall or protruding objects near the low-ring camera path are under-represented in the primary population, and the low ring is therefore evaluated on layouts that leave its path clear; the result must not be quoted as the low ring's effect on every plated layout (a real user can see the same collision and has to choose a different path or a different capture). Handling: S9 and S10 (B12) report what happens on the excluded scenes with BASE and on the E2-only scenes with all arms; neither changes the verdict of the primary.

**B12 Sensitivity S10: scenes that fail ONLY E2_near_plane, scored with the offending low frames removed (exploratory; run AFTER the primary scoring; no label; does not change the verdict).** Subset: the scenes of `confirm_plates_e2only.txt` (capture track; per scene the indices of the offending LOW frames of the T2 capture, 24 to 31), restricted to scenes whose QA record fails for E2_near_plane and for nothing else and whose stock capture passes (the kit refuses a list that disagrees with the failure reasons of `confirmcap_summary.json`). For each such scene the T2 capture is replaced by a DERIVED scan: a directory of symlinks to the sealed T2 scan with the listed frames removed and the others renumbered 0..n-1 in their original order (rgb, depth, confidence, smooth depth, frames.jsonl, meta.json and the per-frame ground-truth directories; scene-level ground truth linked unchanged; nothing in the sealed scan is modified; tested through the real scan loader). The stock capture is unchanged. All arms (including the GTM / ORN diagnostics) are run by the same chain (`frz_confirm.sh`, root `e2only`) and scored by the same scorer; the report prints the e2only summary next to the primary one (H1 contrast, absolute medians, RNRI, kcal) with its N, labelled sensitivity. The T2 of such a scene has 32 minus k frames (k = number of dropped frames), so the capture is no longer the pre-registered T2 geometry; that is the point of the row. Scenes that fail for any other reason are not in S10 or in the primary.

**B14 Stage order of the automatic chain against the component studies (oracle-input discussion and threat to validity 23; planner decision of 2026-12-04, made without any CONFIRM data and not from any arm comparison; source `docs/REAL_MASKS.md` sections 0-3, 5, 7, commits 38dd4305 and 55d39dba).** In the automatic chain `run_meal.run(segment=True)` fuses and refines the poses BEFORE SAM 3 has produced any mask: the pose refinement then uses its depth-only accept rule (held-out whole-cloud gain >= 0.30) and `support_local` is skipped ("no masks"; recorded in every run JSON as `support.pose_correct.refine.mask_note` and `support.mask_evidence`). Every component study that supplied masks first (GT masks in the surfbias and low-ring studies, the stored masks of REAL_CHECK, the regression gates g1-g3, the GTM_* diagnostic arms) ran the mask-aware refinement (object rule) instead. The masks themselves are the same (per-frame IoU 0.997-0.999 against the stored real masks); the effect is the accept decision of the refinement: on the real towel scan it moves the volumes from -0.5 / -1.3 % to -13 / -11 % (refused at gain 0.268 against 0.30), on the 21 DEV plate scenes with GT masks held fixed it moves the median signed error from +10.6 to +5.7 % (stock capture) and from +2.0 to -0.2 % (T2), flips the decision in 2 of 21 stock scenes (items -68 ... +5 %), and `support_local` is inert in simulation (132 of 132 item volumes identical). Consequences for this study, none of which changes a definition: (1) **BASE, CAP, SEG, FROZEN1, NAM8 and the ORN diagnostics all run the automatic order and stay exactly as built for the primary sealed run**, so the paired comparisons share one volume path; (2) the GTM_* arms, gates g2 / g3 and every DEV number taken from a component study (docs/LOW_RING.md rung B, docs/SURFACE_BIAS.md) used the masks-first path: H2 / C6 (GTM_T2 - GTM_T0) therefore measures the capture effect in the component studies' volume path, not in the automatic arms' path, and the GTM rows are not the volume ceiling of the automatic arms (2-5 points of median signed error on DEV); the expected effect sizes of 4.3 transfer to the automatic arms only insofar as the refinement decision is the same in the two paths; (3) threat 23, listed with handling: the automatic order can refuse a refinement that the masks-first order accepts (scan-level, near the 0.30 threshold) and then changes every item of that scan by 10 % or more; this adds noise to every arm of the scenes concerned and a possible bias to the comparison if the capture changes the decision (the T2 capture has more views and a different gain). Handling: sensitivity family M (B15); each cell's refinement decision and carve-gate decision are published in `rows_scenes.csv` (`refine_mode`, `refine_gain_all`, `refine_gain_obj`, `carve_used`); the primary is not changed.

**B15 Pre-registered sensitivity family M (masks-first), exploratory, run AFTER the primary scoring, verdict unchanged, NOT built before sealing.** Arms: BASE, CAP, SEG, FROZEN1. For every (arm, scene) cell the chain's OWN per-frame masks (the label PNGs and `instances.json` of the arm's own run) are given to `run_meal` FIRST through the existing supplied-mask entry point (`foodscan.main.run(..., names=..., masks_dir=...)` as the GTM_* rows and `run_meal.run(masks_dir=...)` as gate g1 use it; no SAM 3, no namer), so that the pose refinement sees the masks and uses its object rule and `support_local` runs; everything else (plated stack, learned correction OFF, FDC off, the shared kcal cache, the item names of the arm: the SAM co-vote names for BASE / CAP, A1 re-run on the new lift with the saved name set and counts for SEG / FROZEN1) is the primary's. Reported, with the same metrics and intervals as the primary (absolute medians, C1-C5, RNRI, per-plate kcal; unadjusted, no label, no Holm): plus how often the refinement decision differs from the automatic order (per arm and capture: scenes with `refine_mode` accepted in one order and refused / none in the other, the share, the items whose volume changes by more than 2 %, and the carve-gate agreement `carve_used`). **What the one command keeps so that family M can be computed later on CPU without re-running SAM 3 or a namer:** the raw SAM 3 detections of every scan (`<root>/dump/<cap>/<scene>.npz`, `dumpb/`), the names (`names8b/`, `a5/<cap>/names.json`, per run `name_list`, `name_counts`, `a1_assign`, `vlm_names`), the masks each run actually used (`runs/<arm>/<set>/<scene>.masks/`, written by the runner since the audit), the lift of each run, and the per-scene decisions (`support.pose_correct.refine`, `support.carve`, `support.mask_evidence` in the run JSON; `refine_mode`, `refine_gain_all`, `refine_gain_obj`, `carve_used` in `rows_scenes.csv`). Family M is a later run on a new root with these inputs; it never alters the primary rows.

**B16 The P8 setting is P8a alone: a planner override of the formal freeze of `docs/SAM_PROMPTING.md` Addendum 3 (decision of 2026-12-04 01:40 CST, made without any CONFIRM data and not from a comparison of arms).** FROZEN-1 keeps P8a (per frame and name keep the k best detections, k = the count of the name, no exemplar refinement), exactly as built, rehearsed and described in 1.2 and 2.1 of this document. The component study's formal freeze (Addendum 3, commit f015e864, 2026-12-03 11:09 CST) was Ca = P8a o P3fg; the independent audit applied the planner's rule ("the formal freeze stands unless the document itself, in text committed before 2026-12-03 20:00 CST, designates P8a alone as the setting to adopt") and found that the Results section of the same file (a4af1e50, 11:49 CST) only RECOMMENDS "P8b/P8a" first and P3fg as "optional, weaker", so the rule pointed to Ca; the planner then overrode it. Reasons: P3fg exists only in a ground-truth-coupled form (`eval.sp2_dump.run_scene` takes its names from `gt/masks/instances.json` and its prompt list from `prompts_for(sd)`); an automatic version (full-frame SAM 3 exemplar sessions for the A5 name set, for the 8B name set of NAM8 and for the oracle set of ORN, 17 s per scene and name set on TEST) would be new, unrehearsed code a few hours before sealing; and a sealed test requires that the configuration is fixed and described exactly before scoring, not that it equals an earlier study's freeze. **What this costs, plainly:** the component-study numbers that were measured for the formal freeze (P8a + P3fg) do not transfer exactly to FROZEN-1, and FROZEN-1 lacks the one component of Addendum 3 that improves mask quality. The document separates the two in part. Numbers for **P8a alone**: DEV own-name accuracy 83.6 % (P0 66.4 %, paired +17.2 [+9.6, +25.9]) and A1 accuracy 97.5 % (+3.3 [0.0, +7.4]), aligned mIoU +0.019 [+0.010, +0.030], per-item strict volume -1.6 [-3.7, +0.4] (the figures quoted in 1.4 of this document are these); per-name volume with own names 15.2; TEST (pre-declared single arm, 29 scenes, 101 items) own-name accuracy 79.2 [71.6, 85.9], A1 accuracy 95.0, per-name volume own names 16.0, A1 names 14.3, per-item strict volume 11.3 (+0.0 [-1.8, +2.5]), per-scan 9.6, aligned mIoU 0.838 (+0.006 [-0.021, +0.026], not significant), pair-separated 0.850, name wrong-area share 7.3 %. Numbers for **the pair Ca**: DEV own-name accuracy 84.4 % [76.8, 91.2], A1 accuracy 98.4 %, aligned mIoU 0.866 (+0.020 [+0.010, +0.032]), clean items 1.000 (0.94 for P0), pair-separated 0.944 (P0 0.861), per-name own-names volume 15.8; TEST own-name accuracy 79.2 [71.3, 86.1], A1 accuracy 94.1, per-item strict volume 11.7, per-scan 9.5, aligned mIoU 0.849 (+0.018 [+0.004, +0.032], significant), pair-separated 0.875. Not separated in the document: per-item volume and clean-item share on DEV for the pair, and every number of the composed chain (all of them were measured with oracle names and counts). The difference that matters for this study is instance separation of touching foods (pair-separated 0.850 against 0.875 on TEST, mIoU +0.006 against +0.018): FROZEN-1 may merge or split touching items slightly more often than the pair would; no per-item volume effect was significant for P3fg alone (-1.5 DEV), P8a alone (-1.6 DEV, 0.0 TEST) or the pair (+0.4 TEST). The frozen configuration is the one in this document; no result of this study may be described as the performance of "Ca".

**B17 Not amended here (left open, decided by the planner or the owner).** The order and concurrency of the sensor roots (`CONFIRM_SEQ`, `docs/FROZEN_AUDIT.md` decision 2); whether an owner veto of the 7.1 thresholds applies. Nothing in B1 to B16 depends on them.


**Standing note for B18 to B23 (written 2026-12-04 between 04:50 and the sealing by the sealing track MAIN/seal, BEFORE the seal, before any CONFIRM scene was scored or run).** B18 to B22 apply the planner's decisions of 2026-12-04 04:44 CST (COORDINATION.md entry "planner decisions before sealing", with the text of B21 and the value in B22 handed to MAIN/seal in the same session's brief); B23 lists the code changes made between the audit and the seal. The only data behind them are the capture track's QA records and counts, `results/confirmcap/identity_diag.json` (numbers of two metadata blocks), `docs/CONFIRM_CAPTURE.md` and the sealing track's own checks; no CONFIRM image was opened, no method was run, no error was computed, and no amendment is motivated by how any arm compares with another. Where an amendment and the body of this document disagree, the amendment governs; B19 amends the definition of the scene list in 8.3 and the exclusion rule of 8.4 (the automatic QA rules named there), nothing in sections 3, 4 or 7.

**B18 Freeze of the scene list (amends B1 and threat 17) -- decided at 04:44 CST on 2026-12-04 without any CONFIRM outcome data and not from a comparison of arms.** The generation chain closed at 310 accepted plate CONFIRM scenes (target 300 reached; `confirmcap_summary.json`, `n_accepted_plate_confirm`). The capture controller wrote its DONE file (COMPLETE) at 04:36:55 CST on 2026-12-04 (05:36:55 EST), and every accepted scene has a verdict: 308 T2 renders (all at the first attempt), 2 dead (B20), 0 pending, 0 not rendered in time. The list is therefore final now and is sealed before the 08:00 CST limit of B1. The branch of B1 "300 scenes have both captures passing automatic QA" can no longer be reached (310 accepted, fewer than 300 can pass: B19 gives 285), so the second branch of B1, the time limit, is the rule that applied; no scene is added after the seal. N, its composition and the hashes are written into Appendix A and SEAL.json at sealing.

**B19 Identity gate tolerance: the primary list is the tolerant list; the strict list is a pre-registered sensitivity subset (amends the definition of the scene list in 8.3, the QA rules named in 8.4 and B10) -- decided at 04:44 CST on 2026-12-04 without any CONFIRM outcome data and not from a comparison of arms.**
1. *Finding.* The capture track's automatic QA compared the stock and the T2 capture of a scene with EXACT equality in the checks `pose_identity` (spec poses, exported poses and per-frame records of the 24 shared frames) and `sensor_identity` (`gt.json`: scene, sensor parameters, `pose_noise`, phone camera, items, provenance). 41 recipe-v2 scenes failed these checks, and only at float64 round-off (`results/confirmcap/identity_diag.json`, produced from `gt.json` configuration blocks and `frames.jsonl` pose records only): the `pose_noise` block differs in its last bit (largest relative difference 4.7e-16, largest absolute 1.1e-16), the exported shared-frame poses and records differ by at most 2.2e-16 absolute (25 of the 41 scenes; the relative figure of those records, up to 2.3e-13, belongs to matrix elements of magnitude about 1e-3 and is an artefact of near-zero denominators, it is 4500 times below the absolute allowance below); no other `gt.json` key and no non-numeric field differs; every other check of those scenes passes. 37 of the 41 fail on nothing else; 4 fail E2_near_plane as well.
2. *Reason (the planner's).* The identity gate exists to guarantee that the two captures share scene, poses and sensor parameters; a difference of 1e-16 does not bear on that, and the strict rule under-represents recipe v2 (42.7 % of the list, against 50 % of the accepted scenes).
3. *Rule.* The identity checks accept float64 round-off: two numbers are the same when |x - y| <= 1e-12 + 1e-12 * max(|x|, |y|), i.e. a relative tolerance of 1e-12 with the matching absolute tolerance of 1e-12 in the quantity's own unit (metres for translations, dimensionless for rotation-matrix elements and for the pose-noise parameters); strings, booleans, `None`, key sets and array lengths must still be EXACTLY equal. It applies to every numeric comparison inside `pose_identity` and `sensor_identity` and to nothing else: every other gate (files, E2_near_plane and the rest of `synth.qa_gate`, GT-pose gate, provenance, error rows, shared-frame sanity) is unchanged.
4. *Margin check, before sealing.* From `identity_diag.json`: largest observed deviations 1.1e-16 (pose_noise, absolute), 4.7e-16 (pose_noise, relative), 2.2e-16 (shared poses, absolute), i.e. 9000, 2100 and 4500 times below the tolerance; all 41 scenes lie at or below 2.2e-16, so no scene sits between the tolerance and any physically meaningful size (the capture gates themselves resolve 1e-6 m / 1e-6 deg, ten orders above), and the 248 scenes of the strict list differ by exactly 0.
5. *Implementation (tested, `pipeline/eval/confirmcap.py`, commit b295e30e).* `eval.confirmcap qa --identity-tol-rel 1e-12 --identity-tol-abs 1e-12` re-ran the capture QA of all 310 accepted scenes into a NEW directory (`qa_tol`; the production records `qa/` are untouched); each record carries the tolerance and `identity_exact` (whether the bit-for-bit rule would have passed too); `lists` and `e2only` build the lists with the same functions as before and REFUSE records made with another tolerance. Unit tests: the comparator, round-off accepted and 1e-9 / 1e-6 / non-numeric differences still refused, mixed tolerances refused. `pipeline/tools/confirmcap_qa_compare.py` compared the 310 production and 310 tolerant records: the identity checks are the only difference (no other check of any scene changed), 248 scenes unchanged and bit-identical, 37 scenes from not ok to ok and every one of them failed only on identity reasons, 25 still not ok (`results/confirmcap/primary/qa_compare.json`).
6. *The PRIMARY list* (every hypothesis, sections 3, 4, 7, in place of the list of B10 / 8.3 as defined there): **285 scenes (recipe v1 142, v2 143; 1209 scored GT items; family status fresh_only 106, mixed 176, seen_only 3; 952 items in fresh families)**, `results/confirmcap/primary/confirm_plates_both.txt`, sha256 d3d90d12b9d31f334f0e92978bbeadfe75db867759cc3b28a0269cd2b608b265. It is byte-identical to `results/confirmcap/identity_ulp_candidate.txt`, which the capture track derived independently from `identity_diag.json` (`pipeline/tools/confirmcap_identity_candidate.py`): two derivations, one list. Sensor variants `lidar_v3b` nominal and high exist for both captures of all 285 scenes, with equal `lidar_params`.
7. *The strict list as sensitivity row S11 (exploratory, decides no label, verdict unchanged).* The 248 scenes whose stock and T2 shared-frame records are bit-identical (`results/confirmcap/confirm_plates_both.txt`, sha256 ea33d43508996bb7c0ddd0e7db4b6f88504419e49c9a3a8366e87e70b6ddb96d, v1 142 / v2 106, 1050 items) are a subset of the 285; S11 is the SAME rows of the SAME single run restricted to them (`identity_exact` = true in META.json, a column of `rows_items.csv`; `eval.frozen_score` `sensitivity`: `S11_identity_bit_exact_scenes`), with the same estimators as S3 to S8 (absolute medians of BASE and FROZEN1, paired difference of medians, scene-clustered, B = 10 000, seed 0), next to its complement `S11_identity_roundoff_only_scenes` (the 37 scenes). It is NOT a second run and not an alternative primary; if its H1 contrast disagrees in sign with the primary the report says so in its first paragraph.
8. *Population definitions that follow.* The E2-only list of B12 is evaluated with the same tolerance: **22 scenes** (the 18 of the strict evaluation and the 4 that fail E2_near_plane plus round-off: s991013, s991053, s991438, s991491; recipe v1 12, v2 10; one offending low frame each; `results/confirmcap/primary/confirm_plates_e2only.txt`, in the kit's format, sha256 3786684a209ea65a11a4cf97139f9ace52af59e3ee5cb43522f1fe98a512cd37). The S9 population (B10: absent from the list only because the T2 capture failed, stock capture passes) is 23 scenes (the 22 E2-only and the one scene failing E2 and F3_depth_vs_clean); it is 7.4 % of the 310 accepted scenes, so S9 still fires. Scenes absent from the primary list: 25 of 310 (22 E2-only, 1 E2 plus F3, 2 dead: B20).

**B20 The two dead scenes are excluded as data inconsistencies -- decided at 04:44 CST on 2026-12-04 without any CONFIRM outcome data and not from a comparison of arms.** Two of the 310 accepted scenes cannot be re-rendered because their STOCK capture does not match its manifest row (pre-render check of the capture track, deterministic; no render was wasted; reported in COORDINATION.md at 03:22 CST and in `docs/CONFIRM_CAPTURE.md` 6.5). **s991207** (recipe v2): the manifest holds two accepted rows, attempt 1 (seed 1992) and attempt 0 (seed 992, written later); the scan on disk carries seed 992, the row the manifest rule picks (highest attempt) says seed 1992 (`render failed: seed mismatch: row 1992 vs stock gt.json 992`). **s991405** (recipe v2): the accepted row is attempt 1 (seed 1992) but `gen/scans/s991405` and `gen/raw/s991405` do not exist and `gen/specs/s991405` holds only `container.npz` (no `spec.json`). Both are nightgen2 data inconsistencies, not outcomes of any method. They are excluded from the primary list, from every arm and from every sensitivity row (S9 and S10 included: a dead scene is not a T2-capture failure); they stay in the accounting of the 310 accepted scenes (`failures`, class `no_t2_scan`, with these reasons). Neither scene was opened and nightgen2 was not touched.

**B21 Threat to validity 24 (added; planner decision, decided at 04:44 CST on 2026-12-04 without any CONFIRM outcome data and not from a comparison of arms).**

| # | threat | handling |
|---|---|---|
| 24 | **Render hardware differs between the captures.** The T2 captures were rendered mostly on one GPU type (H100: 228 scenes, 74 %; RTX PRO 6000 Blackwell: 80 scenes; `docs/CONFIRM_CAPTURE.md` 6.5), the stock captures on a mix of GPU types (the generation task's GPU is in the nightgen2 task logs, not in the manifest). Float noise of the renderer can differ between GPU types; the shared-frame gate (clean depth, masks) passes in every listed scene, but RGB, exposure and the noisy channels were not examined by GPU pair. The luminance ratio T2 / stock (scene mean) has median 1.038 and range 0.957-1.182 on the 248 scenes of the strict list (capture statistics from `confirmcap_summary.json`; the 285 scenes of the sealed list give median 1.038, range 0.957-1.182 as well; a wider range than on the three validation scenes, threat 19). | Not corrected. Recorded per scene in the QA JSON (`checks.shared_frames`) and published, so it can be examined as a covariate after the run; a systematic effect on SAM masks or naming would load on C2 and C1 (capture contrasts), not on C3 and C7 (same capture). The summary of the sealed 285-scene list (`results/confirmcap/primary/confirmcap_summary.md`) carries the same statistics for the sealed scenes. |

**B22 Root concurrency of the one command, and GPU priority (fills the open item of B5 and B17) -- decided at 04:44 CST on 2026-12-04 without any CONFIRM outcome data and not from a comparison of arms.** The one command is run with `CONFIRM_SEQ=none`: `bash scripts/bouchet/frz_confirm.sh <CODE> <SEALDIR>` with the environment variable `CONFIRM_SEQ=none` set on the login node, so the sensor roots `main`, `v3b_nom`, `v3b_high` are independent dependency chains (up to three GPU jobs at once; `e2only` and `s9` wait for the scorer of `main`, as the script does for every setting). The order and concurrency of the roots change no computation and no seed, only the wall time. The sealed run has priority over the validation-scene generation of nightgen2 (jobs `ng2_gen` / `ng2_fin`, a development set, not sealed): if the sealed run's GPU jobs wait because of the account's running-job limit, the array throttle of the validation generation may be lowered (`scontrol update ... ArrayTaskThrottle`); no running task is cancelled and nothing else of nightgen2 is touched. Any such change is logged in COORDINATION.md.

**B23 Code and tooling changes between the audit (docs/FROZEN_AUDIT.md, commit 28230e79) and the seal; all tested, committed before the seal, none changes a definition of sections 3, 4 or 7.**
1. *Identity tolerance* as an explicit parameter of `eval.confirmcap` (B19, commit b295e30e) and the QA-directory comparison tool (`pipeline/tools/confirmcap_qa_compare.py`).
2. *Near-plane classification of the sealing kit* (`eval.frozen_seal`, commit 13bebcba). The kit decided "this scene fails ONLY E2_near_plane" by the substring `E2_near_plane` in every reason; the production reason of a scene failing E2 and F3 is one string `['E2_near_plane', 'F3_depth_vs_clean']`, so that scene counted as E2-only, the kit's classification then disagreed with the capture track's E2-only list and the seal would have been refused (the audit rehearsal used synthetic reason strings). The kit now reads the gate LIST of the reason. Also: S9 counts only scenes whose stock capture passes and whose T2 capture fails (the capture summary's `failure_detail`), so the two dead scenes (B20) are not run as "T2 failures".
3. *Sensitivity row S11 and the `identity_exact` flag* (B19 item 7; `eval.frozen_score`, `eval.frozen_seal.build_meta`): one new column in `rows_items.csv` and two new rows in the sensitivity table; no existing row, column or statistic changes (the 63 DEV quantities and the 821 recomputed quantities of the audit are not affected: the new column is empty for DEV).
4. *`volume_source` in the capture summary* (`eval.confirmcap.META_ITEM_KEYS`, commit 24de56c9). The summary copied the item metadata of the manifest without `volume_source` (it is in the manifest, `eval.poolwide_ng2_manifest`), so META.json would have carried none and sensitivity row S8 (truth volume source) would have been empty without a message. Now copied: 688 items `mesh_weld`, 521 `mesh_repaired_meshfix` in the primary list.
5. *Metadata join replayed on the real list* (`pipeline/tools/confirmcap_meta_join_check.py`, commit 24de56c9; the scorer asserts, for every scored item, that the `asset_id` of `gt.json` equals the metadata `mesh`, and the assertion aborts the scoring): for all 285 scenes and both captures every gt item id has a summary item with the same id and the same mesh, no summary item is extra, and every item carries family, family_fresh, mesh_in_old_pool, mass_suspect and a `volume_source` of `mesh_weld` / `mesh_repaired_meshfix` (`results/confirmcap/primary/meta_join_check.json`: 0 problem scenes, 1209 items). Metadata only.
6. *Weights re-check* (audit decision 4): `frz_hash.sbatch` re-run on 2026-12-04 05:55 EST into a separate file (`results/frozen/model_hashes_recheck_2026-12-04.txt`): all 30 file hashes (SAM 3, Qwen3-VL-8B, MiniCPM-V 4.6, SigLIP 2, vocabulary) identical to `results/frozen/model_hashes.txt`; the "versions" part of the DEV-time file was empty, the re-check records the `vlm` environment (vllm 0.31.0, transformers 5.17.0, torch 2.13.0+cu130); the script's own import test of the `thesis` environment prints `No module named 'transformers'` (the same script, unchanged; recorded as it is).
