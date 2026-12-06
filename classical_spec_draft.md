# CLS spec draft (briefing input for docs/CLASSICAL_SEG_VOL.md section 0). Written by the CLS lead session, 2026-12-03.

## 0.1 Question
Can explainable classical segmentation (tier 1) / classical ML (tier 2) replace or complement SAM 3 masks lifted to 3D
(shipped pipeline B), and can DEM differencing replace the shipped carve volume? Segmentation quality is primary (MAIN's
finding: with oracle names, masks move volume by only ~0-2 points; sensing + support surface dominates), so we report BOTH 3D
segmentation quality and volume, with ceilings that separate them.

## 0.2 Inputs, information parity
- Cloud: `heat_field.load_cloud` maskless cloud (depth-only pose refine, w_sil=0), point-for-point identical to B's fused cloud
  (HEATMAP_CONSENSUS.md:57). Gives pts, normals, rgb. Classical arms never read SAM, names, counts, gt.json, gt/*, GT poses.
- Support plane: the shipped `fit_support_plane_info` (it is already RANSAC + gravity gate; reused, not re-tuned).
- ROI (SAM-free): plan-coordinate disk of radius 20 cm around the least-squares intersection of the camera optical axes
  (the orbit look-at point) projected onto the plane; heights -1..15 cm above the plane.
- Count information: primary arms are K-FREE. Secondary "K-oracle" variants (merge/split to the oracle item count) are
  labelled as using an oracle input that B does not get in this form (B gets names as prompts).
- Running custom labels through the shipped volume stage (`volseg_run --masks seg`) still replays the SAM dump for pose
  refinement; the cloud is identical, so this is accepted and stated.

## 0.3 Arms
Base surface / food mask (shared by tier-1 arms):
- F1 top-hat: 2 mm plan height map (max height per cell above the table plane); base = grey opening with a disk of radius r
  (rolling-ball background), then smoothed; food = points with height above base > tau. Then the base is replaced by the
  shipped `foodscan.dish_surface(pts, labels, plane, "auto")` computed with the F1 food labels (one iteration).
  DEV grid: r in {4, 6} cm, tau in {4, 8} mm.
- F2 = F1 + RGB-D graph cut (GrabCut-style): Lab colour GMMs (5 comps each) for food / non-food seeded from confident F1 points
  (top-hat > 2*tau vs < tau/2), unary = -log GMM + height term, Potts pairwise on a 10-NN graph, PyMaxflow min-cut,
  2 iterations. DEV grid: lambda in {1, 5}.
Instance step (applied to F1 or F2 food points):
- I1 Euclidean clustering (DBSCAN on 3D food points, min_samples 10). DEV grid: eps in {4, 6, 9} mm.
- I2 height-map watershed: top-hat height map of food cells, Gaussian sigma 1 cell, markers = h-maxima, watershed on
  -height restricted to the food footprint, points take their cell's label. DEV grid: h in {3, 6, 10} mm.
- I3 LCCP-like: voxel 4 mm supervoxels (seed 15 mm, hand-written region growing on normals+Lab+xyz), adjacency graph,
  edge convex if (n1-n2).(x1-x2) > 0 or angle < beta (LCCP convexity criterion with sanity check), connected components over
  convex edges. DEV grid: beta in {10, 20} deg.
- Fragments smaller than 1 cm^2 footprint / 30 points are dropped (label 0). Fixed.
Tier-1 families = F x I (F1/F2 x I1/I2/I3), each family selects its grid point on DEV by PQ (0.5).
Tier 2 (classical ML):
- M1: per-point LightGBM, 3 classes (food / dish / table+other); features: height above table plane, height above F1
  base, Lab and its 1 cm neighbourhood mean/std, |n . plane normal|, curvature (PCA lambda3/sum at r = 1 cm and 2 cm),
  FPFH (33-d, r = 1.5 cm), plan distance from ROI centre / ROI radius. Fixed: 500 trees, lr 0.05, 31 leaves, early stop on
  VAL. Training labels: GT points transferred to the fused cloud after per-scene rigid ICP, unmatched points dropped.
  TRAIN = nightgen train scenes only (s91xxxx, s95xxxx-train); VAL = nightgen val (s92xxxx, s96xxxx) for early stopping
  and the CRF lambda. NEVER DEV/TEST labels. Then Potts CRF on 10-NN graph (PyMaxflow alpha-expansion), lambda in
  {0, 1, 3} chosen on nightgen VAL by food IoU. Instances: I2 watershed on predicted food (h chosen on nightgen VAL).
- M2: M1 + per-point boundary classifier (GT: a food point whose 1 cm neighbourhood holds another instance), the
  boundary probability raises the watershed landscape (energy = -height + w * p_boundary, w in {0.5, 1} cm on nightgen VAL).
- Leakage note: nightgen train shares the MetaFood3D asset pool with DEV/TEST (no category split there), so DEV/TEST are
  "same pool"; the clean generalisation check is nightgen held-out (s93xxxx / s97xxxx) + the 6 held-out-only scenes.
Combine with SAM 3:
- H1: SAM B labels + DEM volume (V1/V2).
- H2: SAM food union (all SAM instances merged) + I2 watershed split (SAM decides food vs not, classical decides instances).
Tier 3 trigger (pre-declared): only if the best tier-1/2 family is worse than SAM-B on DEV in PQ by > 0.10 AND its paired
per-item strict delta CI vs B excludes 0 on the worse side. Given the GPU constraint and the deadline, if triggered we run at
most a CPU/2060 PointNet++-lite on nightgen train; otherwise tier 3 is not run and that is reported.

Volume arms (applied to any label set):
- V0 shipped: labels through the unchanged `foodscan.run_meal` volume stage (`volseg_run --masks seg`), raw, correction off.
- V1 DEM raw: per item, 2 mm plan grid; top = per-cell max height of the item's points; base = the shipped dish surface
  `dish_surface(pts, labels, plane, "auto")` evaluated at cell centres (table plane where it returns None); footprint =
  morphological closing (1 cell) of occupied cells with holes filled; empty cells inside the footprint get top by nearest
  occupied cell; volume = sum(max(top - base, 0)) * cell^2, in mL.
- V2 DEM calibrated: V1 x k, a single global constant k = median(gt / V1) fitted on nightgen TRAIN items with GT-transferred
  labels (no DEV/TEST data). Fixed before DEV scoring.
- V3 closed mesh (check only, never selectable): alpha shape (alpha = 1 cm) of item points + base cap, open3d volume.

## 0.4 Data
DEV = $P/volseg/lists/all.txt (40 scenes, N%4 in (0,1)); DEV-25 = c1.txt subset where the "single food item" SAM dump
exists. TEST = $P/heat/lists/test_single.txt (29). Tune on DEV only, run TEST once with the frozen selection.
TEST reuse note: TEST was already scored once each by heat phase 1, heat Part A and dishfit.

## 0.5 Metrics
- Segmentation (primary for segmentation claims): `eval.segbench_score` 3D PQ (IoU > 0.5), SQ, RQ, mIoU, merged / split /
  missed rates, `--gt-visible --align rigid --align-ref <SAM-B lift dir>`, paired scene-bootstrap of delta-PQ vs SAM-B.
- Volume (primary for volume claims): per-item strict median APE, raw, learned correction off (`eval.honest_metric` +
  `eval.volseg_score`), paired delta vs B with a scene-clustered bootstrap 95 % CI (`volseg_score.paired`, 5000 draws, seed 0).
  References: B-SAM on DEV-25 (15.0) and TEST (11.3); B-food-prompt SAM and B-GT-masks on DEV-40.
- Also per-scan total and signed bias as companions.

## 0.6 Ceilings grid (DEV-40; DEV-25 where SAM is needed)
masks {GT-lifted (volseg gt arm), SAM-B, best tier-1 family, best tier-2 family} x volume {V0, V1, V2}. Secondary condition
if time permits: the same at rung NP (GT poses + clean depth) for {GT, SAM-B, best classical} x {V0, V1}.

## 0.7 Selection rule (DEV only)
1. Within each family (F1I1, F1I2, F1I3, F2I1, F2I2, F2I3, M1, M2, H2): grid point with the highest DEV-40 PQ (M1/M2 hyper-
   parameters are fixed on nightgen VAL, not DEV).
2. Headline arm: among family winners x {V0, V1, V2} plus H1-V1/V2, the lowest DEV-40 per-item strict median APE; ties within
   1.0 point go to the higher PQ, then to fewer hyperparameters.
3. Frozen in a commit before TEST. TEST runs: the headline arm, the best-PQ family winner (if different, with V0), and SAM-B
   (reference, already scored). Nothing else on TEST.
Anything not listed here is labelled post hoc.
