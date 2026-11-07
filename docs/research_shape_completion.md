# Shape completion for hidden food geometry: research notes

Date: 2026-10-18. Scope: how to stop overestimating round items (kiwi) whose underside the iPad LiDAR orbit never sees.
Legend: [V] = verified in a page I fetched; [S] = from search-result snippets only; [U] = unverified or my inference.
Limits of this pass: SAM 3D Appendix F (limitations) was not readable, MV-SAM3D numbers were not available, and no food paper was found that uses SAM 3D, TRELLIS or Amodal3R.

## 1. SAM 3D Objects

**What it is.** A single-image generative 3D model. Input is an image plus an object mask. Output is shape, texture and layout (rotation R as 6D, translation t, scale s) relative to the camera. [V: arXiv 2511.16624 abstract and html]

**Architecture.**
- Two stages. A Geometry model (1.2B-parameter flow transformer, Mixture-of-Transformers) jointly predicts coarse voxel shape and layout. A second model refines texture and detail. [S: secondary summaries; the 1.2B and MoT details were not confirmed in the paper text I read]
- The conditioning encoder is DINOv2 on two views: the object crop and the full image. [S]
- The geometry model can optionally take a "coarse scene point map" from a depth sensor (the paper names iPhone LiDAR) or from monocular depth. [V]

**Scale and pointmap.**
- In mid-training the model emits translation and scale in normalised camera coordinates. [V]
- The text does not say how pointmap scale or shift is handled, or whether metric output is guaranteed. [V: absent from the text I read]
- Appendix E.5: in a LVIS preference test, pointmap-conditioned and unconditioned shapes were each preferred 48% of the time, so the pointmap barely changes shape. [V] The paper says pointmaps help layout, but I did not see layout numbers for them. [S]
- Consequence for us: do not expect SAM 3D to inherit LiDAR metric scale. Your 12–28% footprint excess at the model's own pointmap scale fits this, but no source confirms the cause. [U]

**Built-in test-time refinement.**
- Appendix E.3 describes layout test-time optimisation by render-and-compare. The feed-forward layout is applied to the generated object, the rendered mask is compared with the input mask, and gradients refine R, t, s. The result is kept only if mask IoU improves. [V]
- On Aria Digital Twin it was accepted for 554 of 1,027 instances. 3D IoU went from 0.484 to 0.526 and 2D mask IoU from 0.514 to 0.649. [V]
- So a sample-then-optimise step on mask IoU is the authors' own recommended refinement. It is single-view only, and I found no released code for it. [U on code]

**Failure modes.** The Limitations appendix was not read. Known from the above: pose is feed-forward with no pixel loss [V]. Your own measurements show frame-to-frame volume variation of 5–17% and sensitivity to z-shift. General generative-prior risks (hallucinated shape, symmetric ambiguity) are my inference. [U]

**Official and community multi-view tools.**
- The official repo `facebookresearch/sam-3d-objects` supports multi-object scene composition. I saw no multi-view fusion in it. [S]
- Open community PR #79 adds a notebook that builds a metric pointmap from depth plus intrinsics and aligns the mesh to it. It is not merged. [S]
- **MV-SAM3D** (arXiv 2603.11633, repo `devinli123/MV-SAM3D`). Training-free multi-view extension. It fuses views as MultiDiffusion in 3D latent space, weighted by attention entropy and visibility, and adds collision and contact constraints for multi-object layouts. It needs per-view RGBA object crops and Depth Anything 3 output (metric-scale pointmaps, per one search summary). [V for method and inputs; S for the metric-pointmap claim] No quantitative numbers in the abstract or README. Repo was reported to have 436 stars and 11 open issues. [S]
- **Scene-SAM3D** (arXiv 2607.16805). Fuses velocity fields only early in sampling, then runs a short rigid Gaussian-optimisation layout refinement. Code "to be released". [S]
- Net: multi-view SAM 3D exists in research code, but none of it is validated for metric volume.

## 2. Making single-view completion consistent with multi-view data

**(a) Silhouette or visual-hull carving.**
- Fact: the visual hull always contains the true shape, so it overestimates, most at concavities. Few views make it coarse. [S: several general sources]
- For a convex or ellipsoidal food on a table, a hull from an orbit of 150–300 calibrated frames is a tight upper bound on the visible-side extent. It does not constrain the underside, because the table hides it from every camera. [U]
- It still helps in the horizontal footprint, and it gives a hard limit on lateral extent that completion should not exceed. Your 12–28% footprint error would be caught by this directly.
- Cost: voxel grid, project into masks. CPU is fine. Our ARKit poses are already available.

**(b) Optimise scale and pose of the completed mesh by multi-view mask IoU plus depth agreement.**
- Direct precedent is SAM 3D's own E.3 render-and-compare (mask IoU gain 0.51 to 0.65). [V]
- Extending it to all frames and adding a LiDAR depth term is the obvious fix for the footprint mismatch and the frame-to-frame variance. Estimate: the multi-view objective should remove most of the 5–17% variance. [U]
- Tools: nvdiffrast (https://github.com/NVlabs/nvdiffrast) and PyTorch3D (https://github.com/facebookresearch/pytorch3d) are the standard differentiable rasterisers [S: well-known, not fetched]. Both need a CUDA GPU for speed.
- Non-differentiable fallback: rasterise the mesh at a grid of (scale, dz, yaw) for about 30 frames and pick the maximum of IoU minus depth error. The mesh is small, so numpy or open3d raycasting on CPU is feasible. Parameters are few, so a grid is enough. [U]
- Free-parameter note: fixing the base at the table plane and optimising only scale (1 to 3 axes) removes the z-shift sensitivity you observed. [U]

**(c) Fusing several single-view completions.**
- Options: average signed distance fields after pose alignment, or take the intersection (a conservative volume estimate).
- No paper tested this on SAM 3D. This is my suggestion and is untested. [U]
- Cheaper variant: take the median of per-frame volumes after the (b) alignment. This addresses the 5–17% spread without any new model.
- MultiDiffusion fusion (MV-SAM3D) does this inside generation instead. [V]

**(d) Newer multi-view-aware or amodal completion models.**
- **Amodal3R** (ICCV 2025, arXiv 2503.13439). Occlusion-aware 3D generation built on a pretrained 3D generator (TRELLIS-based per my reading, not confirmed), with mask-weighted and occlusion-aware attention. Trained on synthetic data only. Samples differ per run. [S] It targets occluders in the image, not self-occlusion from the camera viewpoint, so its fit to the "unseen underside" problem is unclear. [U]
- **TRELLIS-based multi-view.** Affostruction (arXiv 2601.09211) projects per-view RGBD features into 3D before the transformer. A model trained only on single views degraded with several, and random 1–8 view training fixed it. [S] ReconViaGen (arXiv 2510.23306) injects VGGT multi-view features into TRELLIS as conditioning. [S] Fuse3D (arXiv 2602.17040) fuses multiple condition images. [S]
- **Hunyuan3D.** A product comparison page says 2.1 takes one reference image and a separate multi-view model takes up to 4 views. [S: weak source, not a technical report]
- Caveat for all of these: generated meshes have no guaranteed metric scale, so they still need the alignment step in (b).

**(e) Depth-conditioned completion from partial point clouds.**
- **PoinTr / AdaPoinTr** (arXiv 2301.04545). Transformer set-to-set completion. AdaPoinTr reports CD 6.53 on PCN, 0.81 on ShapeNet-55 and MMD 0.392 on real KITTI. [S] Repo: https://github.com/yuxumin/PoinTr. Trained on rigid man-made categories. I found no evidence of use on food and expect a domain gap for kiwis and sweet potatoes. [U]
- Diffusion-based real-world completion: RealDiff and PCDreamer (CVPR 2025) were found, with no food results. [S]
- Dedicated crop-to-completion needs the table plane as the cut; a completed cloud that crosses the table must be clipped.
- Food-specific precedent: Lo et al. (Nutrients 2018) predict the opposite-view depth image with a network and complete the cloud. Errors were 1.0–4.8% (mean 2.4% over four objects) on rendered YCB objects, not real food. [V] The authors note a laboratory-only setting and sensitivity to off-centre objects. [V]

## 3. Food-specific completion, priors and primitives

| Work | Idea | Reported error | Notes |
|---|---|---|---|
| Lo et al., Nutrients 2018 (PMC6316017) | Opposite-view depth network plus completion plus ICP, alpha-shape mesh | 2.4% mean completion; 3–9% ICP baseline | Rendered non-food YCB objects. [V] |
| Food-specific shape templates (ORNL/SPIE 2011, impact.ornl.gov) | Choose template per food, scale from feature points | Not retrieved | [S] |
| Review (arXiv 2602.05078) | Model-based methods fit shape priors: cylinders for drinks, half-spheres for bowls, prisms for cake | Not extracted | Poor generalisation to amorphous foods. [S] |
| Two-view reconstruction (arXiv 1701.03330) | Two views plus reference card | about 15% with card alone | Notes single-view needs per-class shape models. [S] |
| VolETA (arXiv 2407.01717) | Few-shot RGBD scaled mesh | 10.97% MAPE on MTF | [S] |
| VolE (arXiv 2505.10205, Sci. Rep. 2026) | AR-phone point cloud, scale from video segmentation | 2.22% MAPE (authors) | Needs author replication. [S] |
| MFP3D (arXiv 2411.10492) | Single-image point cloud, regress volume | not found | MetaFood3D dataset, 2409.01966. [S] |

- A 2020 paper argues occlusion makes bird's-eye volume estimates too high and that completion is required. [S] This matches your kiwi result.
- I did not find any paper using superquadrics for food. Ellipsoid fits on partial clouds are therefore my extrapolation from the geometry, not a food-literature method. [U]
- No source I found tested a LiDAR-orbit scan of food on an iPad. The nearest hardware studies measure stockpiles. [S]

## 4. Support surface under the food

- Stereo plate-plane method (aimspress mbe.2023271): fit the plate plane from the disparity map, slice food by depth and sum the slices. [S]
- A patent (US 8345930) estimates the table plane from a reconstructed cloud. [S]
- I found no food paper with a plate-rim or plate-template fit and accuracy figures. [S]
- Practical ideas, all [U]:
  1. Fit the plane to the plate rim or annulus, using points just outside the food mask, with RANSAC. This avoids the 8 mm bias from fitting the table.
  2. Distinguish the two planes: fit the table with a wide RANSAC, then fit a second local plane inside the plate mask, and take the difference as plate thickness. Volume should be cut at the plate-food contact.
  3. If plate diameter and rim height are known, fit a shallow-bowl template and cut at its inner surface.
  4. Check ARKit depth bias with a flat reference near the plate. Your 8 mm may be partly depth bias.

## 5. Ranked recommendation

| Rank | Method | Expected gain | Effort | GPU |
|---|---|---|---|---|
| 1 | Replace the tuned shrink: fit a parametric ellipsoid or half-ellipsoid to visible points, constrain by multi-view silhouette hull (laterally), cut at a plate-fitted plane. Evaluate with leave-one-out across items. | Keeps the 4% MAE with an honest estimate of generalisation. Also fixes the plate 8 mm bias. | Low (a day or two, numpy) | No |
| 2 | Local plate-rim plane fit (section 4, idea 1 and 2) | Removes about 8 mm height bias. Likely more than a mL-level effect on flat items. [U] | Low | No |
| 3 | Multi-view render-and-compare on the SAM 3D mesh: optimise scale (and dz, yaw) over all frames with mask IoU plus LiDAR depth term, base held at the plate plane. Start with a CPU grid search, then nvdiffrast. | Should cut the 12–28% footprint error and the 5–17% frame variance. Absolute accuracy vs the ellipsoid is unknown. [U] | Medium (several days) | SAM 3D inference needs a GPU. The grid search does not. |
| 4 | MV-SAM3D (or Scene-SAM3D when released) as a drop-in comparison, followed by method 3 alignment | Unknown; no quantitative evidence available. Worth one trial for the thesis ablation. | Medium to high (setup of SAM 3D plus Depth Anything 3) | Yes |

Not recommended first: AdaPoinTr or Amodal3R. They have no food evidence, and training or domain gap costs are high.

**Evaluation caveat.** With 4 items, 4% MAE is not a reliable benchmark. Add more items (the Nutrition5k baseline already exists in the repo) and report leave-one-item-out error for any fitted shrink parameter.

## References

- SAM 3D paper: https://arxiv.org/abs/2511.16624 and https://arxiv.org/html/2511.16624v2
- SAM 3D CVPR 2026: https://openaccess.thecvf.com/content/CVPR2026/papers/Chen_SAM_3D_3Dfy_Anything_in_Images_CVPR_2026_paper.pdf
- SAM 3D repo: https://github.com/facebookresearch/sam-3d-objects (PR #79 metric pointmap notebook)
- MV-SAM3D: https://arxiv.org/abs/2603.11633 , https://github.com/devinli123/MV-SAM3D
- Scene-SAM3D: https://arxiv.org/pdf/2607.16805
- Amodal3R: https://arxiv.org/abs/2503.13439
- Affostruction: https://arxiv.org/pdf/2601.09211
- ReconViaGen: https://arxiv.org/pdf/2510.23306
- Fuse3D: https://arxiv.org/pdf/2602.17040
- AdaPoinTr / PoinTr: https://arxiv.org/abs/2301.04545 , https://github.com/yuxumin/PoinTr
- PCDreamer: https://openaccess.thecvf.com/content/CVPR2025/supplemental/Wei_PCDreamer_Point_Cloud_CVPR_2025_supplemental.pdf
- nvdiffrast: https://github.com/NVlabs/nvdiffrast ; PyTorch3D: https://github.com/facebookresearch/pytorch3d
- Lo et al. food view synthesis: https://pmc.ncbi.nlm.nih.gov/articles/PMC6316017/
- Food portion estimation review: https://arxiv.org/pdf/2602.05078
- VolE: https://arxiv.org/abs/2505.10205
- VolETA: https://arxiv.org/html/2407.01717v1
- Two-view food reconstruction: https://arxiv.org/pdf/1701.03330
- MetaFood3D: https://arxiv.org/pdf/2409.01966 ; MetaFood challenge: https://arxiv.org/pdf/2411.10492
- Plate-plane stereo method: https://www.aimspress.com/article/doi/10.3934/mbe.2023271
- Food shape templates: https://impact.ornl.gov/en/publications/volume-estimation-using-food-specific-shape-templates-in-mobile-i/
- Visual hull background: https://homepages.inf.ed.ac.uk/rbf/CVonline/LOCAL_COPIES/MANESSIS/liter/node7.html
