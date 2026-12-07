# Glossary: the labels of the result files, with the names this kit uses

The result files of this repository use short internal labels (arms, estimators, sets, captures, sensor variants, rungs, metric ids). A reader of the thesis should meet the reader's names; the labels are given once in brackets so that the files can be found. Each entry has the reader's name, a one-sentence definition and the document that defines it. Everything is simulated except two weighed real scans of two foods; no definition here is a statement about real meals.

Two warnings first. **The same label can mean different things in different studies** (section "Same label, different meaning"): read a label together with the study that printed it. **A label that names a set or an arm says nothing about its evidence label** (sealed test, development, exploratory); `docs/writeup/METHODS.md` section 2.3 explains the three labels.

## How to read a cell tag

A "cell" is one set, capture, sensor model (and, for single foods, rung, mask source and knob set) of a result file. The parts are separated by underscores and always come in the same order.

* **Plate cells: set, capture, sensor model.** `A_T2_v3b` is the first sealed set (A), the low-ring capture (T2), the second sensor model at its nominal level (v3b); `A_T0_ip` is the same plates with the standard capture (T0) and the iPhone LiDAR model (ip); `C_R2_ip` is the validation plates (C), the first repeat capture (R2), iPhone model. The list of cells and their roles is in `docs/SIZE_POLICY.md` section 0.3.
* **Single-food cells: set, capture, sensor model, rung, mask source, knob set.** `EASY_T0_ip_B_sam_stock` is the single-food set (EASY), the standard capture (T0), the iPhone model (ip), the shipped-poses rung (B), the chain's own SAM 3 masks (sam, against gt = the true masks), and the stock settings of every constant (stock). `EASY_T2_v3b_NP_gt_stock` is the low-ring capture under the second sensor model with true poses and clean depth and the true masks. The parts are defined in `docs/VOL_DIAL.md` sections 0.2 and 0.3.
* **Scene numbers.** A scene id such as `s990045` is the letter s and six digits; the first digits tell the set (first sealed set s990000 to s991999, validation plates s992200 to s993257, train development plates s994200 to s995369, the second sealed set s996000 to s997999, single foods s998000 to s998299; `docs/CONFIRM2_CAPTURE.md`, `docs/VOL_DIAL.md` section 0.2).

## Same label, different meaning

| label | meanings (study) |
|---|---|
| `C1`, `C2` | the blend and plane closing (`docs/FULL_PLATES.md` section 0.3, `docs/VOL_DIAL.md` amendment A7); contrasts "frozen configuration 1 minus shipped pipeline" and "low-ring capture minus shipped pipeline" in the sealed pre-registration (`docs/CONFIRM_PREREG.md` section 2.2) |
| `P0` to `P6` | size policies between the two volume estimators (`docs/SIZE_POLICY.md` section 0.5); the paths from volume and name to calories, P1 to P8 (`docs/KCAL_PATHS.md` section 4); the SAM 3 prompting arms, P0 to P8 (`docs/SAM_PROMPTING.md`); rung P (true poses) |
| `A`, `B`, `C`, `D` | sets of plates (`docs/SIZE_POLICY.md` section 0.3); `B` is also the shipped-poses rung |
| `A1`, `A5` | the heat-map assignment and the frozen naming chain; `A1` to `A7` and `B1` to `B23` are also numbered amendments |
| `S1` to `S10` | sensitivity rows of the sealed pre-registration (`docs/CONFIRM_PREREG.md` section 5); `S` is the class of thin sheets in `docs/FULL_PLATES_THIN.md`; `S_ext`, `S_hid` are SAM 3D arms (`docs/S3D_FIT.md` section 0.1) |
| `T0` to `T6`, `T` | captures (`docs/LOW_RING.md` section 0.3); `T` and `T(X)` are the thin-sheet prior arms (`docs/FULL_PLATES_THIN.md` section 0.3) |
| `L1` to `L8`, `L1b` | candidate layer corrections (`docs/FULL_PLATES.md` section 7.3 and 7.9); `L1b` is a name-matching level (`pipeline/foodscan/matching.py`) |
| `G`, `K` | in the thin-sheet study, the rows with true masks and true names (G) and with the chain's masks and names (K) (`docs/FULL_PLATES_THIN.md` section 0.4) |

## The glossary, by label

Reader's names are in the second column; "kind" says what the label names.

| label | reader's name | kind | definition | defined in |
|---|---|---|---|---|
| `A` | first sealed set [CONFIRM-1] | set | The 285 plated scenes (1209 scored items) of the first sealed set, scored once by frozen configuration 1; development evidence in every later study because it has been scored. | `docs/CONFIRM_PREREG.md` appendix A, `docs/FULL_PLATES.md` section 0.2 |
| `A1` | heat-map name assignment | segmentation | A count-constrained matching of a name set to the kept instances by heat-map evidence; fixes where the names go, not which names are right. | `docs/HEATMAP_CONSENSUS.md` part A |
| `A5` | frozen naming chain [`C2.R.k5.K10.T0`] | naming | Five views per instance, a shortlist of 10 names from pooled image-text embeddings, a closed choice by a vision-language model. | `docs/NAME_3D.md` amendment A5 |
| `amendment` (`A1`, `B16`, ...) | dated amendment | rule | A dated, append-only addition to a declaration; it never edits the declaration. | `docs/CONFIRM_PREREG.md` appendix B |
| `APE` | absolute percentage error | metric | `100 |V_hat / V - 1|` for one item, missed items counting 100. | `docs/CONFIRM_PREREG.md` section 3.2 (M5) |
| `B` | train development plates | set | The plates of the train development set whose two captures pass every gate (118 of 127 accepted scenes). | `docs/TRAIN_DEV.md` |
| `B` | shipped poses | rung | The scan's exported poses with the shipped in-run refinement and the scan's own depth. | `docs/SURFACE_BIAS.md` section 0.1 |
| `B0` | shipped crop naming | naming | The baseline of the 3D naming study: Qwen3-VL-8B on dimmed crops, open names then a closed list of 30. | `docs/NAME_3D.md` section 0 |
| `BASE` | the shipped pipeline (comparator) | arm | Standard capture, the 8B namer, SAM 3 with name prompts, no P8a, no A1, learned correction off. | `docs/CONFIRM_PREREG.md` section 2.1 |
| `BL|w0.25`, `BL|w0.5`, `BL|w0.75` | blend with weight w on plane closing | estimator | The log-space blend of plane closing and carving with weight w on plane closing; w = 0.75 is the blend C1. | `docs/FULL_PLATES.md` section 0.3, `docs/VOL_DIAL.md` amendment A7 |
| `C` | validation plates | set | 95 plates with the low-ring capture, plus repeat captures. | `docs/SIZE_POLICY.md` section 0.3 |
| `C1` | the blend | estimator | `0.75 ln F(plane closing) + 0.25 ln F(carving)` in log volume, floor `F(v) = max(v, 1 mL)`. | `docs/FULL_PLATES.md` section 0.3 |
| `C1` to `C8` | contrasts | sealed pre-registration | Paired contrasts of the sealed run: frozen configuration 1 minus the shipped pipeline (C1), low-ring capture minus shipped (C2), segmentation and naming package minus shipped (C3), frozen minus low-ring (C4), frozen minus package (C5), true-mask arms low-ring minus standard (C6), frozen minus the 8B-namer arm (C7), interaction (C8). | `docs/CONFIRM_PREREG.md` section 2.2 |
| `C2` | plane closing | estimator | The visible surface closed straight down to the support, with the underside correction. | `docs/FULL_PLATES.md` section 0.3 |
| `CAP` | low-ring capture with the shipped chain | arm | Low-ring capture, shipped segmentation and naming; the capture half-arm. | `docs/CONFIRM_PREREG.md` section 2.1 |
| `CONFIRM-1` | first sealed set | set | See `A`. | `docs/CONFIRM_PREREG.md` appendix A |
| `CONFIRM-2` | second sealed set | set | 200 primary plates, captured and sealed, not scored; only its capture records may be used. | `docs/CONFIRM2_CAPTURE.md` |
| `CV` | space carving | estimator | The forced carve: carving used even where the shipped gate would choose plane closing. | `docs/FULL_PLATES.md` section 0.3 |
| `D` | older development plates | set | The 21 plates of the early low-ring study. | `docs/SIZE_POLICY.md` section 0.3 |
| `DEV`, `TEST` (older studies) | development scenes, test scenes | set | 40 development scenes (12 pilot scenes and 28 benchmark scenes with the scene number mod 4 in 0 or 1) and 29 test scenes (mod 4 in 2 or 3) of the early segmentation benchmark. | `docs/CONFIRM_PREREG.md` (abbreviations) |
| `E2_near_plane` | low-frame clearance gate | quality gate | A low frame fails if the nearest visible geometry is nearer than 0.06 m to the camera; scenes failing only this gate are the "E2-only" scenes. | `docs/CONFIRM_PREREG.md` amendment B10 |
| `EASY-single` | single-food set | set | Easily identified single foods, each alone on a plate: 46 development scenes and 28 held-out objects in 11 categories. | `docs/VOL_DIAL.md` section 0.1 and amendment A7 |
| `exact`, `price` | the two registered naming levels | metric | Same name after normalisation (exact); or the same table row, or calories per gram and density within 15 % of the true name's (price). | `docs/CONFIRM_PREREG.md` section 3.3 (M9) |
| `family M` | masks-first order | sensitivity | The chain's own masks supplied before the pose refinement, as the component studies did. | `docs/FAMILY_M.md` |
| `FROZEN-1`, `FROZEN1` | frozen configuration 1 | configuration, arm | Low-ring capture, SAM 3 with P8a and A1, the frozen naming chain, the shipped volume stage, learned correction off. | `docs/FROZEN_CONFIG.md` |
| `GTM_T0`, `GTM_T2` | true-mask diagnostic arms | arm | True instance masks and names through the shipped volume stage (standard, low-ring capture); the volume ceiling of segmentation. | `docs/CONFIRM_PREREG.md` section 2.1 |
| `H1` to `H5` | the hypotheses of the sealed run | hypothesis | H1 volume (primary), H2 capture effect with true masks, H3a and H3b segmentation and naming package (names, no harm), H4 the frozen naming against the 8B namer, H5 per-plate calories. | `docs/CONFIRM_PREREG.md` section 4.1 |
| `HOLD` | held-out families | rule | 11 of the 27 family units of the first sealed set, chosen by a hash, held out of every fit and selection of the later studies; 514 of the 1209 scored items. | `docs/SIZE_POLICY.md` section 0.4 |
| `ip`, `iphone_v2` | iPhone LiDAR model | sensor | The simulated iPhone LiDAR depth model of most of the evidence. | `docs/LIDAR_SIM_V3.md` |
| `J1`, `J2` | the two name judges | measuring tool | J1 `gpt-6-luna` and J2 `gpt-6.2-sol`, language models that say whether a predicted name is the same food as the true one. | `docs/NAME_JUDGE.md` section 1.1 |
| `judge_same`, `judge_ok` | judged-same, judged-acceptable name | metric | Exact or judged same; exact or judged same, narrower or broader. | `docs/NAME_JUDGE.md` section 0.4 |
| `L1` to `L8` | layer candidates | estimator | Fitted corrections that remove a layer of thickness t over the footprint (L1 to L5) or over the carve boundary (L6 to L8) from the carve or a blend; none passed the rule. | `docs/FULL_PLATES.md` section 7.3 and 7.9 |
| `L1b` | name-matching level | pipeline setting | The level of the name-to-table matcher used by the pipeline. | `pipeline/foodscan/matching.py` |
| `lidar_v3b` | second sensor model | sensor | The simulated plate-range LiDAR model; three levels differing only in the persistent bias amplitude: `v3b_low` 0.5 mm, `v3b_nom` (nominal) 1.5 mm, `v3b_high` 4.8 mm. | `docs/LIDAR_SIM_V3.md` |
| `M0` to `M10` | metrics of the frozen scorer | metric | M0 scored items; M1 matching; M2 rows, missed and extra items; M3 strict row convention; M4 volume estimate; M5 strict absolute percentage error; M6 signed error; M7 per-scan volume error; M8 convex and concave items; M9 right name on the right item; M10 per-plate calorie error. | `docs/CONFIRM_PREREG.md` section 3 |
| `N0` to `N5`, `X1`, `X2` | naming arms of the second naming study | arm | N0 the shipped naming; N1 open chooser; N2 paid chooser; N3 paid free naming; N4 union list with a paid chooser; N5 union list with an open chooser; X1 open chooser over the `pooled top-30`; X2 open free naming alone. | `docs/NAMER2.md` section 0.4 |
| `NAM8` | frozen configuration with the 8B namer | arm | Frozen configuration 1 with the name set and counts of the shipped 8B namer. | `docs/CONFIRM_PREREG.md` amendment B3 |
| `NP` | true poses and clean depth | rung | Ground-truth poses and noise-free depth. | `docs/SURFACE_BIAS.md` section 0.1 |
| `O1`, `O1p`, `O2` | naming oracles | diagnostic | Perfect chooser over the shortlist at the exact level (O1) and the price level (O1p); perfect names for every item (O2). | `docs/NAMER2.md` section 0.4 |
| `ORN_T0`, `ORN_T2` | true-name diagnostic arms | arm | The chain's segmentation with the true name set and counts instead of the frozen naming; the ceiling of naming. | `docs/CONFIRM_PREREG.md` section 2.1 |
| `P` | true poses | rung | Ground-truth poses, refinement off, the scan's own noisy depth. | `docs/SURFACE_BIAS.md` section 0.1 |
| `P0` to `P6` (size policy) | size policies | estimator | P0 shipped gate; P1 always plane closing; P2 one global log-bias; P3 size switch; P4 smooth blend by size; P5 height switch; P6 P4 plus a bias; none replaced the gate. | `docs/SIZE_POLICY.md` section 0.5 and 3.1 |
| `P3fg`, `P8a` | exemplar refinement, top-k filter | segmentation | P8a keeps the k best detections per frame and name (k = the count of the name) and is in frozen configuration 1; P3fg refines with box exemplars and is not. | `docs/SAM_PROMPTING.md` addenda 1 to 3 |
| `PJ`, `NPJ` | rungs with synthetic pose jitter | rung | True poses (P) or true poses with clean depth (NP) plus synthetic per-frame pose jitter of the size left by the refinement. | `docs/SURFACE_BIAS.md` section 0.1 |
| `R0` | shipped gate | estimator | Space carving when the scan has at least 8 views, an azimuth gap of at most 210 degrees and a noise estimate of at most 12 mm, plane closing otherwise. | `docs/SIZE_POLICY.md` section 0.1 |
| `R2`, `R3` | repeat captures | capture | The second and third capture of the same settled validation plate (cells `C_R2_ip`, `C_R3_ip`). | `docs/SIZE_POLICY.md` section 0.3 |
| `recipe v1`, `recipe v2` | orbit recipes | capture | v1: the stock ring at 35 to 65 degrees elevation; v2: a steep orbit centred at 68 degrees. | `docs/CONFIRM_PREREG.md` section 5 (row S6) |
| `S1` to `S10` | sensitivity rows | sensitivity | Exploratory subsets of the sealed set: S1 and S2 the second sensor model at its nominal and high level, S3 fresh against seen families, S4 meshes seen in development, S5 convex against concave items, S6 orbit recipe, S7 calories without the suspect-weight exclusion, S8 repaired meshes, S9 selection check for the low-ring requirement, S10 scenes failing only the clearance gate. | `docs/CONFIRM_PREREG.md` section 5 and amendment B12 |
| `SEG` | segmentation and naming package at the standard capture | arm | Standard capture with P8a, A1 and the frozen naming; the package half-arm. | `docs/CONFIRM_PREREG.md` section 2.1 |
| `T0` | standard capture | capture | 24 frames: a ring at 35 to 65 degrees elevation plus a near-overhead pass. | `docs/VOL_DIAL.md` section 0.2 |
| `T2` | low-ring capture | capture | The 24 standard frames plus 8 low frames at 20 degrees elevation. | `docs/LOW_RING.md` section 0.3 |
| `T6` | complete-coverage capture | capture | 64 frames in rings at 15, 30, 50 and 70 degrees plus a near-overhead pass. | `docs/VOL_DIAL.md` section 0.2 |
| `T(X)` | thin-sheet prior | estimator (under evaluation) | The base estimate capped at footprint times a thickness taken from the food's name, for names that two language models call thin sheets with air under them; never raises a volume. | `docs/FULL_PLATES_THIN.md` section 0.3 |

Sources: `docs/CONFIRM_PREREG.md`, `docs/SIZE_POLICY.md`.

## Reader's name to label

| reader's name | label |
|---|---|
| blend of plane closing and carving | `C1` |
| first sealed set | `A`, `CONFIRM-1` |
| frozen configuration 1 | `FROZEN-1`, `FROZEN1` |
| held-out families | `HOLD` |
| low-ring capture | `T2` |
| plane closing | `C2` |
| second sealed set | `CONFIRM-2` |
| shipped gate | `R0` |
| shipped poses, true poses, true poses and clean depth | rungs `B`, `P`, `NP` |
| space carving | `CV` |
| standard capture | `T0` |
| thin-sheet prior | `T(X)` |
