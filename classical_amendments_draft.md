# Amendments A1-A15 to section 0 (decided by the CLS lead before ANY DEV/TEST scoring; respond to results/classical/PREREG_REVIEW.md findings 1-15)

A1 (finding 1, matching). All arms, B included, are matched to GT with ONE fixed per-scene transform T_scene, never by per-arm ICP.
  T_scene = label-free trimmed rigid ICP of the fused-cloud ROI (all points, -1..15 cm above the plane) to the GT cloud
  (gt/points.npz, all labels incl. table/dish), initialised at identity. Accept if the median NN residual <= 3 mm; else fall back to
  rm_match ICP on the GT-mask-lifted food points (evaluation-only use of GT; logged per scene). gt_match for every arm is recomputed
  from its labels on the shared cloud with T_scene (wrapper in pipeline/eval/classical_match.py reusing rm_match pieces; rm_match
  itself unchanged). B is re-scored under A1 matching and the A1 numbers are the references for all paired deltas; the stock
  numbers (15.0 / 16.7 / 11.3) and the A1 reproductions are both reported, with any difference explained. segbench_score uses
  the same T_scene (passed as the alignment) so seg and volume share one registration.
A2 (finding 2, SAM regimes). Correction: the dumps use generic prompts, not oracle names: DEV-25 'single food item', DEV-40 'food',
  TEST single_stock (same regime as DEV-25; the agent verifies this from the dump index and states it). References: selection uses
  B-food on DEV-40 (V0 raw); DEV-25 B-single is reported as the regime that matches TEST. H1/H2 use the dump of the set they run on.
  DEV-25 and DEV-40 numbers are never compared with each other.
A3 (finding 3, rim). F1/F2 get one fixed container-rim rule (no grid): the above-table blob containing the ROI centre (points >2 mm
  above the table, 3D connected at 6 mm); a RANSAC circle (plan coordinates) is fitted to its outer boundary points; points within
  a 10 mm plan band inside the circle and with top-hat height < 15 mm are labelled dish (254), never food. If the circle fit has
  < 50 % inliers (no round container), the rule is skipped and logged. The dish_surface base is recomputed after the rule. We
  report the rim false-positive rate (fraction of predicted-food points with GT label 254) for every arm.
A4 (finding 4). Every prediction is written on the full shared cloud (bit-identical xyz to B's lift.npz, index map 'exact'),
  label 0 outside food.
A5 (finding 5, failures). No scene is dropped. A failed or missing arm-scene output scores as all GT items missed (APE 100 %,
  PQ 0 for the scene). Every arm must have 40 DEV / 29 TEST outputs; failure counts are reported.
A6 (finding 6). Report missed % and merged-blob % for every arm next to PQ and APE. A segmentation claim ('better/worse than SAM')
  requires PQ and per-item strict APE to agree in direction; otherwise it is reported as mixed.
A7 (finding 7, forking paths + success criterion). Report the number of configs scored (seg) and headline candidates (volume).
  Add a selection-stability check: 8-fold leave-5-scenes-out on DEV-40 (fixed seed 0 scene folds), rerun the rule on 35 scenes
  and score the selected arm on the held-out 5; report the out-of-fold per-item strict median and the optimism (in-sample minus
  out-of-fold). Success criteria on TEST (paired vs B-single under A1, 95 % CI of per-item strict delta): 'better' if upper < 0;
  'non-inferior' if upper <= +3.0 points; 'worse' if lower > 0; otherwise 'inconclusive'. For PQ: 'non-inferior' if the lower
  CI of delta-PQ >= -0.05.
A8 (finding 8, DEM calibration). Report k on nightgen TRAIN, VAL and held-out. Add V2b: additive per-cell height offset b (mm),
  volume = sum(max(top - base - b, 0)) * cell^2, b fitted on nightgen TRAIN (GT-transferred labels, minimise the median |APE|
  over a 0.1 mm grid in [-5, 5] mm). V2b joins the headline candidate set. H1 (SAM-B labels + V1/V2/V2b) separates label from DEM error.
A9 (finding 9). State the nightgen TRAIN scene count, call all tier-2 DEV/TEST results 'same pool', and report nightgen held-out PQ next to them.
A10 (finding 10). Unmatched cloud points in nightgen TRAIN/VAL are labelled class 'other' (not dropped). Watershed h and M2 w are
  chosen on nightgen VAL with the segbench scorer (PQ), lambda by food IoU on all VAL ROI points.
A11 (finding 11). State that dish_surface is not a GT leak, that its base depends on each arm's food mask, that its constants
  predate this study (tuned on earlier synthetic data), and that V1 uses the stock surface, not the DEV-tuned a_p70.
A12 (finding 12). State that the ROI centre is a capture-geometry prior (look-at point); report its plan offset from the GT food
  centroid per scene (evaluation only).
A13. State that predictions and B share the same cloud, and the 1 cm^2 / 30-point fragment rule.
A14. Tier-3 trigger made exact: DEV-40, best tier-1/2 family winner with V0, vs B-food V0 under A1: delta-PQ < -0.10 AND per-item
  strict delta lower CI > 0.
A15. Report the TEST minimum detectable paired delta (half-width of the B-vs-B-food bootstrap CI scale, from DEV) and read any
  TEST null as 'not resolvable below X points'.
