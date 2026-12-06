# S3D fit survey: registering a predicted complete shape to partial metric RGB-D

Literature note, track MAIN/s3dfit, 2026-12-06 12:37 CST. [n] = reference in section 5 (each fetched and read); (ours) = inference that no cited paper states. No code was run.

## 1. What the literature does

**Q1. Registering a shape of unknown scale and pose to partial observations.** Closed-form similarity fitting [1] is the inner step of most systems, e.g. NOCS: Umeyama plus RANSAC between a predicted canonical map and the masked visible depth [13] (it needs a category-trained network; only the lift transfers to us). Free-scale ICP on nearest-neighbour pairs is ill-posed [3] and under-estimates scale when far-side model points go unmatched [2]. TEASER++ estimates scale from pairwise-distance ratios, but its ">99 % outliers" claim holds "when the scale is known" [4]; the Go-ICP and FGR abstracts do not mention scale [5,6]. Render-and-compare: FoundationPose and MegaPose take a known model and describe no test-time scale estimation [9,10]; Any6D adds size (oriented-box IoU start, sizes 0.6 to 1.4 per axis ranked by the FoundationPose network; shape never updated) [11]; OnePoseViaGen alternates a least-squares global scale with pose refinement, with no robustness to partial visibility beyond best-view choice [12]. Free space and silhouettes: in DSP-SLAM a surface term alone gives a shape "much larger than its actual size" under partial views; a ray-rendered depth term, where pixels inside the box but outside the mask must render empty, fixes it [15]. DeepSDF completion uses free-space samples [14], MoreFusion penalises poses in voxels observed empty [16], KinectFusion tracks against the fused model [7]. The photo hull (generalising the visual hull) subsumes every shape consistent with the images [8]; photometric terms alone let a shape-prior fit blow out or shrink to its centre until a 2D Chamfer silhouette term was added [17]. Support plane: CAST uses SDF contact, support and ground terms [24], MV-SAM3D collision and contact [23]; SAM 3D is not trained for contact or stability [21].

**Q2. SAM 3D and relatives.** SAM 3D predicts rotation, translation and scale with the shape in "normalized camera coordinates", optionally conditioned on a pointmap (LiDAR or monocular depth); I found no description of how metric scale is recovered [21]. Layout: 3D IoU of axis-aligned boxes 0.425 (SA-3DAO) and 0.497 (ADT); ADD-S below 10 % of diameter for 72 % and 77 % of samples; no scale-error metric. Optional render-and-compare (masks and pixels, kept only if mask IoU improves) lifts ADT 3D IoU from 0.484 to 0.526. Stated failures: thin-structure resolution limits, no reasoning about contact or interpenetration, one object at a time, symmetric-object texture orientation, compounding mask errors [21]. In the official repository a maintainer says the output `scale` should be metric; a user's 5 cm cube first came out near 15 cm, later "below 1 cm" (informal) [22]. Scene assemblers: CAST predicts canonical-space correspondences and applies Umeyama [24]; Gen3DSR fits the scale of visible mesh points to depth by RANSAC and does not address interpenetration [25]; MV-SAM3D uses multi-view metric pointmaps and a Chamfer-driven Sim(3) refinement [23]; Zhang et al. start from the extents ratio, guard scale to [0.5,1.5] of it and lock it in refinement [26]. None reports a direct metric-scale error.

**Q3. Completion consistent with observations.** Latent fitting with surface and free-space samples [14] and networks whose input marks known and unknown space [18] build the scan constraint into the loss or the input; conditional diffusion (DiffComplete, about 40 % lower l1 on two benchmarks) conditions on the scan with no stated guarantee for the observed surface [19]. Quality is reported as Chamfer, l1 or IoU; I found no general volume accuracy for the completed part. Case data: learned completion of potatoes from one RGB-D view, volume RMSE 22.6 ml, 9.0 to 19.1 % per size group; partial shapes "underestimate" volume; residual sign not reported [37].

**Q4. Food.** Scale comes from a checkerboard [32,33], reference card [30], plate [29,35], AR poses [34], size priors plus monocular depth [36] or metric depth [31,37]; errors are in section 3. The best-Chamfer MetaFood 2024 entry used support-plane projection and, for single views, a generated mesh corrected with depth and scaled by the checkerboard [32]. Named error sources: manual steps [33], single-view limits [32], plate segmentation, cleanup and generator thickness [35], concavity [29,37], extrinsics [31]. I found no work combining LiDAR RGB-D with generative completion of the hidden side.

**Q5. Several single-view reconstructions.** Fusion: Pix2Vox selects high-quality parts per location from per-view volumes [20]; MV-SAM3D fuses SAM 3D in latent space (5 views, Acc@5cm, undefined in the paper: 88.4 uniform vs 91.7 weighted; gains fade after 2 to 3 views) [23]. Selection: a ranking network [11]; a community repository ranks 20 candidates by size error, Chamfer, mask IoU, depth MAE, coverage and ICP fitness [28]; DSP-SLAM keeps the lower-loss of two flipped hypotheses [15]; OV-PEAR verifies generated voxels against multi-view RGB-D (abstract only) [27]. None reports volume.

**Q6. Other failure modes** (bias: section 4). Symmetric: texture-reliant matching fails [12], entropy fusion is fooled [23]. Thin or ring-like: thickness errors are amplified [35]; SAM 3D resolution [21]. Wrong proportions: "limitations when the initial 3D shape is inaccurate" [11]; generators change thickness [35]. Depth near outlines: flying pixels at depth edges [39]; long-tail noise on projection edges of iPhone LiDAR depth (256x192) [38]; FoundationPose erodes depth first [9].

## 2. Recipes for our setting

Shared set-up (ours): the item rests on the support plane, so fit yaw, in-plane translation, s_xy and s_z (height from plane contact), with scale guarded around the old fit, which is known to be low (try [0.9,1.3]; [26] uses [0.5,1.5], tight [0.8,1.2]). Volume goes with s_xy^2 s_z, so a 13 to 20 % deficit is a 4.5 to 7 % length deficit (cubic sensitivity [35]). Test each recipe first on the TRUE mesh from random start scales 0.7 to 1.3 (pass: volume error under about 2 %) and on a deliberately mis-proportioned mesh.

**R1. One-sided carving-consistent fit (try first).** Energy (ours, assembled from [14-17,21]): (a) robust one-sided distance from trusted observed points (not near the mask outline) to the transformed mesh; (b) free-space hinge: mesh samples in carved-empty voxels, or in front of observed depth along rays, beyond a margin of about a voxel or the mask error; (c) silhouette: mesh silhouette outside the mask plus uncovered mask, all 24 frames; (d) plane: no penetration, contact within tolerance; (e) weak log-scale prior and the guard. Optimise a grid over yaw x s_xy x s_z/s_xy with closed-form translation, then L-BFGS from the best five; report the scale interval where (a) and (b) stay under threshold as uncertainty. Uses: all inputs. Fixes: eroded outlines (outline from masks and free space), shrink (a is one-sided), growth (b, c bound it), one-sided depth (a pins the seen side). Breaks: the unseen sector is the mesh's own shape, bounded only by a loose hull; xy proportions stay wrong (R4); thin items need exact mesh-distance queries, not a coarse SDF; carving noise at outlines needs the margin. Cost: CPU, seconds to minutes per mesh.

**R2. Image-space render-and-compare over the 24 frames** (differentiable rasteriser). Per pixel: robust depth residual on valid non-outline pixels, hinge where rendered depth is in front of observed by more than a margin, mask IoU; seed scale from a grid (Any6D samples 0.6 to 1.4 [11]); keep a refined layout only if mask IoU improves, as SAM 3D does [21]. Uses: depth, masks, poses, plane, mesh. Fixes R1's issues if outline pixels are left out of the depth term; breaks: narrow scale basin, no explicit hull, thin items sensitive to raster resolution. Cost: GPU, seconds per hypothesis.

**R3. Consensus over the 12 meshes.** Fit each by R1 or R2, score by energy and free-space violation, drop outliers (MAD), voxel-vote the aligned meshes inside the carved set; volume = scan where seen, vote where not [20,23,27]. Cuts per-mesh proportion variance, not a bias shared by all meshes (ours); gains fade after 2 to 3 views [23]; a majority vote can erase thin parts (use a lower threshold inside the carved set). Cost: 12 x R1.

**R4. Low-DoF shape adaptation after R1.** Independent scales along the two horizontal principal axes; optionally a cage or as-rigid-as-possible deformation regularised to the prior and clipped by the carved set. Targets wrong proportions, which Any6D leaves unfixed [11]; extrapolates in the unseen sector, so report volume with and without; scale-only adaptation is safe for thin items, deformation can fold them. Cost: CPU, minutes.

**R5. Scale-guarded correspondence registration, initialiser only.** Extents-ratio start, FPFH or TEASER++-style Sim(3) with scale inside the guard, then lock scale and refine rotation and translation [26,4]; the guard, not the locking, prevents collapse [26]. Smooth food has few features and the TEASER++ robustness claim assumes known scale [4]; use it only to seed yaw and translation; it adds nothing against one-sided depth or eroded outlines beyond bounding the scale. Cost: CPU, seconds.

**R6. Simulation-calibrated correction (ours).** Regress true over estimated scale of the old extents fit on simulated scans against coverage and outline erosion, then apply. Cheapest; treats the symptom, corrects eroded outlines only on average, nothing for proportions or thin items, and transfers only as far as the simulator matches the sensor.

**Try first: R1.** The deficit is consistent (ours) with an extents fit on eroded, one-sided outlines; R1 takes outlines from masks and free space, uses depth only where reliable, and can be validated on true meshes offline in minutes. **Do not use** free-scale ICP or Umeyama on nearest-neighbour pairs, or a symmetric Chamfer with free scale (the refinement style of [23], which reports no shrink analysis), on a partly seen object: free scale shrinks it [2,26] and is ill-posed [3]. Do not use FoundationPose or MegaPose to set scale: they describe none [9,10], and in SAM 3D's own table SAM 3D plus FoundationPose scores 3D IoU 0.28 against 0.43 for its joint layout on SA-3DAO [21].

## 3. Reported food-volume accuracies

| Work, year | Inputs | Scale from | Prior | Data | Reported error |
|---|---|---|---|---|---|
| Chen [29], 2013 | 1 RGB | plate diameter | shape library, 3D/2D registration | 17 replicas x 5 images | mean 3.69 % (haddock ~22.8 %) |
| Dehais [30], 2017 | 2 RGB views | reference card | none | 77 real dishes | mean < 10 % |
| Lo [31], 2018 | 1 synthetic depth map | metric depth | learned view synthesis + ICP | 8 YCB objects, synthetic | 2.4 % (known extrinsics); ~6.9 % (predicted) |
| MetaFood 2024 / VolETA [32,33] | 200 / 30 / 1 RGB(D) images | checkerboard (manual) + depth | none; One-2-3-45 (1 image) | 18 scored MetaFood3D items | VolETA 10.97 % MAPE; runner-up per item 0.37 to 34.62 % |
| VolE [34], 2025 | RGB + AR poses | AR coordinates (board on MTF) | none | Foodkit 21 items; MTF 13 scenes | MTF 2.22 % (abstract) vs 3.08 % (Table III); Foodkit 1.22 % |
| CoRe++ [37], 2025 | 1 RGB-D view | metric depth | learned DeepSDF-type completion | 339 potatoes | RMSE 22.6 ml; 9.0 to 19.1 % per size group |
| Implicit-scale [36], 2026 | 1 image | size priors + monocular metric depth | scene mesh aligned by Sim(3) | 24 objects, 10 scenes | best 0.21 MAPE (others 0.31 to 0.46) |
| PerBite [35], 2026 | 1 image per state | plate diameter | SAM 3D / Hunyuan3D mesh | 17 before/after pairs | 33.87 % per state; 53.74 % consumed volume |

MAPE definitions are the sources' own.

## 4. Bias under partial views

I found no paper that measures the sign and size of scale or volume bias against the unseen fraction. Closest evidence:

- Free scale with nearest-neighbour pairs: unmatched far-side model points pull the first-iteration scale down (synthetic, no magnitude versus overlap) [2]; ill-posed objective [3].
- Partial-to-complete alignment: a free scale in refinement "leads to significant shrinkage"; runs with s* < 0.3 fall from 96.4 to 99.1 % (unguarded) to 0 % with a scale guard; locking alone does not fix it [26].
- Surface-only one-sided fitting grows the shape [15]; photometric terms alone blow it out or shrink it, curbed by silhouettes [17].
- Extents-based scale fails "when visible metric points cover only part of the food while the generator hallucinates hidden geometry"; volume error is cubic in length error [35].
- Partial single-view shapes underestimate volume [37]; oblique views bias size and z is unconstrained (community repository) [28].
- Flying pixels [39], edge noise [38] and erosion [9] shorten observed outlines; averaging views cuts variance, not a bias shared by all views (both ours).

## 5. References

Verified (page fetched and read; venue only where a fetched page shows it).

1. Umeyama S., Least-squares estimation of transformation parameters between two point patterns, IEEE TPAMI 13(4):376-380, 1991. https://web.stanford.edu/class/cs273/refs/umeyama.pdf
2. Zinßer T., Schmidt J., Niemann H., Point set registration with integrated scale estimation, PRIP 2005. https://www5.cs.fau.de/Forschung/Publikationen/2005/Zinsser05-PSR.pdf
3. Xu M. et al., Effective scaling registration approach by imposing the emphasis on the scale factor, arXiv 1705.00086 (2017). https://arxiv.org/pdf/1705.00086
4. Yang H., Shi J., Carlone L., TEASER: fast and certifiable point cloud registration, IEEE T-RO 2020. https://arxiv.org/abs/2001.07715
5. Yang J. et al., Go-ICP: a globally optimal solution to 3D ICP point-set registration, TPAMI 2016. https://arxiv.org/abs/1605.03344
6. Zhou Q.-Y., Park J., Koltun V., Fast Global Registration, ECCV 2016. https://vladlen.info/publications/fast-global-registration/
7. Newcombe R. et al., KinectFusion: real-time dense surface mapping and tracking, ISMAR 2011. https://www.microsoft.com/en-us/research/publication/kinectfusion-real-time-dense-surface-mapping-tracking/
8. Kutulakos K., Seitz S., A theory of shape by space carving, IJCV 38(3):199-218, 2000. https://www.cs.toronto.edu/~kyros/pubs/00.ijcv.carve.pdf
9. Wen B. et al., FoundationPose: unified 6D pose estimation and tracking of novel objects, CVPR 2024. https://arxiv.org/html/2312.08344v2
10. Labbé Y. et al., MegaPose: 6D pose estimation of novel objects via render and compare, CoRL 2022. https://arxiv.org/abs/2212.06870
11. Lee T. et al., Any6D: model-free 6D pose estimation of novel objects, CVPR 2025. https://arxiv.org/abs/2503.18673
12. Geng Z. et al., One View, Many Worlds: single-image to 3D object meets generative domain randomization for one-shot 6D pose estimation (OnePoseViaGen), CoRL 2025, PMLR 305. https://proceedings.mlr.press/v305/geng25a.html
13. Wang H. et al., Normalized object coordinate space for category-level 6D object pose and size estimation, CVPR 2019. https://arxiv.org/abs/1901.02970
14. Park J. J. et al., DeepSDF: learning continuous signed distance functions for shape representation, arXiv 1901.05103 (2019). https://arxiv.org/abs/1901.05103
15. Wang J. et al., DSP-SLAM: object oriented SLAM with deep shape priors, 3DV 2021. https://arxiv.org/abs/2108.09481
16. Wada K. et al., MoreFusion: multi-object reasoning for 6D pose estimation from volumetric fusion, CVPR 2020. https://arxiv.org/abs/2004.04336
17. Zhu R. et al., Object-centric photometric bundle adjustment with deep shape prior, arXiv 1711.01470 (2017). https://arxiv.org/pdf/1711.01470
18. Dai A., Qi C., Nießner M., Shape completion using 3D-encoder-predictor CNNs and shape synthesis, arXiv 1612.00101 (2016). https://arxiv.org/abs/1612.00101
19. Chu R. et al., DiffComplete: diffusion-based generative 3D shape completion, arXiv 2306.16329 (2023). https://arxiv.org/abs/2306.16329
20. Xie H. et al., Pix2Vox: context-aware 3D reconstruction from single and multi-view images, ICCV 2019. https://arxiv.org/abs/1901.11153
21. SAM 3D Team (Chen X. et al.), SAM 3D: 3Dfy anything in images, arXiv 2511.16624 (v2, June 2026). https://arxiv.org/html/2511.16624v2
22. facebookresearch/sam-3d-objects, README and issue 57 (scale with a real pointmap), Nov 2025 to Apr 2026. https://github.com/facebookresearch/sam-3d-objects/issues/57
23. Li B. et al., MV-SAM3D: adaptive multi-view fusion for layout-aware 3D generation, arXiv 2603.11633 (2026). https://arxiv.org/html/2603.11633v2
24. Yao K. et al., CAST: component-aligned 3D scene reconstruction from an RGB image, arXiv 2502.12894 (2025). https://arxiv.org/html/2502.12894v2
25. Ardelean A., Özer M., Egger B., Gen3DSR: generalizable 3D scene reconstruction via divide and conquer from a single view, arXiv 2404.03421 (2024). https://arxiv.org/html/2404.03421v2
26. Zhang Y. et al., Robust 3D alignment of generative reconstructions via partial monocular observations, arXiv 2607.00498 (2026). https://arxiv.org/html/2607.00498
27. Tang G. et al., OV-PEAR: observation-verified pose-scale estimation and reconstruction for unknown industrial manipulation objects, arXiv 2610.25840 (2026), abstract page only. https://arxiv.org/abs/2610.25840
28. Williamdu29/SAM3D_metric, community repository README, not peer reviewed. https://github.com/Williamdu29/SAM3D_metric
29. Chen H.-C. et al., Model-based measurement of food portion size for image-based dietary assessment using 3D/2D registration, Meas. Sci. Technol. 24(10), 2013. https://pmc.ncbi.nlm.nih.gov/articles/PMC3819104
30. Dehais J. et al., Two-view 3D reconstruction for food volume estimation, arXiv 1701.03330 (2017; comment: IEEE Trans. Multimedia). https://arxiv.org/abs/1701.03330
31. Lo F. P.-W. et al., Food volume estimation based on deep learning view synthesis from a single depth map, Nutrients 10(12):2005, 2018. https://pmc.ncbi.nlm.nih.gov/articles/PMC6316017/
32. He J. et al., MetaFood CVPR 2024 challenge on physically informed 3D food reconstruction: methods and results, arXiv 2407.09285 (2024). https://arxiv.org/html/2407.09285v1
33. AlMughrabi A. et al., VolETA: one- and few-shot food volume estimation, arXiv 2407.01717 (2024). https://arxiv.org/html/2407.01717v1
34. Haroon U. et al., VolE: a point-cloud framework for food 3D reconstruction and volume estimation, arXiv 2505.10205 (2025). https://arxiv.org/html/2505.10205v1
35. AlMughrabi A. et al., PerBite: a curated diagnostic workflow for bite-aware food volume estimation, arXiv 2606.02021 (2026). https://arxiv.org/html/2606.02021v1
36. Chen Y. et al., Implicit-scale 3D reconstruction for multi-food volume estimation from monocular images, arXiv 2602.13041 (2026). https://arxiv.org/html/2602.13041
37. Blok P. M. et al., High-throughput 3D shape completion of potato tubers on a harvester (CoRe++), Comput. Electron. Agric. 228, 2025; arXiv 2407.21341. https://arxiv.org/html/2407.21341v3
38. Huang Z. et al., Robust 6DoF pose estimation against depth noise and a comprehensive evaluation on a mobile dataset, arXiv 2309.13570 (2023). https://arxiv.org/html/2309.13570v5
39. Chugunov I. et al., Mask-ToF: learning microlens masks for flying pixel correction in time-of-flight imaging, CVPR 2021. https://arxiv.org/abs/2103.16693

Unverified, not relied on (search summaries only, or page refused): Herzig D. et al., food quantification on a depth-sensing smartphone, JMIR mHealth 2020; Chetverikov D. et al., trimmed ICP (cited only inside [3]); arXiv 2602.05078 (food portion review); arXiv 1903.07437 (MUSEFood); venues of Gen3DSR, CAST and DeepSDF.

## 6. Citation check (planner's note, 2026-12-06)

An independent worker fetched the eight sources this note leans on most and checked 21 specific statements against them (`results/s3dfit/survey_citation_check.md`): all eight exist as cited and 20 statements are confirmed. One differs: [2] (Zinßer et al. 2005) shows the under-estimated scale in an experiment where the data set is a complete noisy copy of the model and the start is far off, so that far-side model points are not chosen as correspondences in the first iteration; the paper does not treat partly seen objects, so it supports the mechanism named in sections 1 and 4, not the case. Caveats on confirmed statements: in [26] the collapse rate falls to 0 % only for moderate or tight scale guards (a loose guard of [0.2, 2.0] still collapses in 96.43 % of runs), "collapse" means a scale below 0.3 after the paper's own heuristic scaling, and the fractions of its ablation table are multiples of 1/112; the sentence quoted from [35] is about an auxiliary extents descriptor and says "can fail", the primary scale of that work being the plate diameter; "thin structures" is in the limitations of [21] from its version 2 on; the "rel. error" column of [37] is not defined in its text. The recommendation of section 2 does not depend on [2].
