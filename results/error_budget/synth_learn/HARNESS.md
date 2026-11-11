# HARNESS: the code path behind the 23.9 % "full geometric stack" and how the learned-estimator features hook into it

Scope: how to run the SAME path on any scene root, what it emits, where intermediates can be intercepted, which oracles remain. Everything below was read from the cluster snapshot `$PROJ/resume_synthstack/` (= `git archive fecafac1`; the uncommitted foodscan default edits of the other agent are NOT in it). Features reuse that snapshot: `$PROJ/resume_synthlearn/repo_fs/` = copy of `resume_synthstack/{pipeline,data}` + `pipeline/synth_learn/` + `pipeline/eval/synthlearn_extract.py` overlaid (do not pull foodscan from the worktree if you want numbers equal to SYNTH_STACK.md).

## 1. Call chain (one scene)

```
eval.synthstack_run  (main; P.shipped := synthstack_run.shipped)
 imports eval.carvefix_synth      (wraps P.shipped: + ship_raw_ml, ship_model_ml, ship_iface_cm2, ship_model_t_mm)
   eval.posecorr_split_run.run_scene(sd, ROOT, False, refine_kw)      # per scene
     1. scene dir ROOT/scans/<scene>/: symlinks rgb depth conf smooth_depth gt -> data scene; copies frames.jsonl meta.json gt.json;
        GT instance masks (gt/masks/*.png) resized to 960x720 -> masks/ + instances.json            (ORACLE masks + names)
     2. refine_kw given: foodscan.pose_refine.pose_refine(Scan, masks=food_masks(...), **kw) -> frames.jsonl OVERWRITTEN with refined poses (P @ FLIP)
        (kw = {"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}); none = drifted exported poses
     3. eval.sam3d_synth_prep.gt_run(cl, sd, stride=1, min_conf=1, carve=True, radius=0.004, lift="stock", register=True)
          fuse (TSDF, 24 views, conf>=1) -> fused cloud pts; fit_support_plane_info (numpy RANSAC, up hint) -> Plane
          reg_icp(fused above-table points -> GT points) -> (reg_R, reg_t); gt_support(): GT container surface (label 254 of gt/points.npz)
          moved into the pipeline frame, top envelope in 2 mm cells -> foodscan.container.Support          (ORACLE dish support)
          foodscan.labels.lift_for_meal(GT masks) -> lift_label per fused point; saved to cl/lift.npz (xyz, lift_label)
          per item id: ip = sup.points_above(food==id), drop if < 50 points; envelope = Support.mesh_prism_volume(label-cropped mesh)
          (gt_run's own `auto`/`carve_ml_by_margin_mm` fields are for the older tables)
     4. P.shipped chain (called as shipped(cl, sd, res), res = the dict that becomes result.json):
          posecorr_split_run.shipped : per item  pi = Plane(n, d - median(sup.height_at(ip)));  gate+margin = volume.carve_plan("auto", views, plane, centre);
                raw = carve_item_volume(ip[ipi], pi, views, owner, id, margin) ; ship_auto_ml = item_volume_result(env, ..., carved_ml=raw - const 0.7 mm shell)
                ship_plane_ml (plane closed + underside corr.), ship_auto_used / why / sigma_mm / margin_mm, gt_ml, stack_frac_any (GT diagnostic)
          carvefix_synth.shipped      : same carve with interface=True; model = carve_shell_model_ml(raw, iface, views, sigma, margin, min_votes) -> ship_model_ml
                (item not carved by the gate: fields absent / None -> the stack falls back to ship_auto_ml)
          synthstack_run.shipped      : amodal_add_ml = foodscan.amodal_fill.hidden_added_ml(lift xyz, labels, plane, ids, frozen U-Net ensemble),
                a_obs_cm2 (amodal.features.crop_inputs channel 2 > 0.5, 3 mm cells), kind = density_table.infer_kind(oracle name)[0]
     5. result.json written (items[], plane, reg, pose_err ...)
```

**The full-stack (R4) per-item volume is not stored; it is composed afterwards** by `eval/synthstack_report.build` (declared order R0..R4), from `refine_{ds}` rows:

```
R2 = ship_model_ml  (or ship_auto_ml where the carve gate declined)
R3 = R2 + amodal_add_ml * [kind not in (leaf, topping)]
R4 = a_obs_cm2 * 0.8189281643514171 (cm)  if kind == "topping"  else R3          # sauce thin layer, t fitted on 40 v3-TRAIN items
```
`synth_learn.features.compose_stack` reproduces this and writes it as `v_stack_ml` (equality with the frozen refine_v3 rows: section 5).

## 2. Entry points and job layout

| piece | file |
|---|---|
| scene runner (harness core) | `pipeline/eval/posecorr_split_run.py`, `eval/sam3d_synth_prep.py` (gt_run, gt_support) |
| + derived shell model | `pipeline/eval/carvefix_synth.py` |
| + amodal add / a_obs / kind (the composition run) | `pipeline/eval/synthstack_run.py` (`--refine JSON`, `--ckpt data/amodal_v3/run3b/model.pt`) |
| rows -> one JSON, tables | `eval/synthstack_collect.py` (KEEP columns below), `eval/synthstack_report.py` |
| cluster job (array over shards, restartable: skips scenes with result.json) | `scripts/bouchet/synthstack_run.sbatch` (`--export=ALL,DS=v4,COND=refine,NSHARDS=10`), 4 cpu / 24 G / `day`, about 40-50 s per scene |
| NEW: features on top of the same run | `pipeline/eval/synthlearn_extract.py`, `scripts/bouchet/synthlearn_extract.sbatch`, `pipeline/synth_learn/features.py` |

Run the stack on any scene root (needs `gt/` per scene, i.e. a rendered synth scene; for held-out data run it only in the later phases):
```
cd $REPO/pipeline; export PYTHONPATH=$REPO:$REPO/pipeline:$REPO/pipeline/eval/sam3d_test:$REPO/pipeline/eval/sam3d_real/improve
python -m eval.synthstack_run SCENE_DIR... --out ROOT --ckpt $P/data/amodal_v3/run3b/model.pt --refine '{"use_masks":true,"raw":true,"stride":2,"win":5,"w_sil":1,"w_obj":1.0,"rule":"object"}'
python -m eval.synthstack_collect ROOT rows.json     # rows -> R4 via synthstack_report.build
```
Learned-feature run (same harness + features, one scene dir per task, array over shards, output `$P/resume_synthlearn/feats/<split>/`):
```
sbatch --array=0-23 --export=ALL,SPLIT=train,SD=v3/train,NSHARDS=24 scripts/bouchet/synthlearn_extract.sbatch      # SD = path below data/synth ("v3/<split>" = nvpilot_v3/<split>)
python -m eval.synthlearn_extract --merge $P/resume_synthlearn/feats/train      # -> features.csv, grids.npz
```
Output layout of the original runs: `$PROJ/resume_synthstack/out/{drift,refine}_{v3,v4}/scans/<scene>/{result.json, lift.npz, frames.jsonl (refined), masks/, gt, rgb ...}`; v3 = val+test scenes (142 items), v4 = `nvpilot_v4_test/test` (175 items). Frozen amodal checkpoint `data/amodal_v3/run3b/model.pt` (thr 0.3, kcal 0.8517).

## 3. Per-item rows emitted by the harness (`result.json["items"][k]`, what `synthstack_collect` keeps)

`id, name, gt_ml, ship_auto_ml, ship_model_ml, ship_raw_ml, ship_plane_ml, ship_auto_used, ship_why, ship_sigma_mm, amodal_add_ml, a_obs_cm2, kind, stack_frac_any, volume_envelope_ml, n_points` (plus `crop`, `carve_*`, `auto{}`, `ship_margin_mm`, `ship_iface_cm2`, `ship_model_t_mm`, `ship_auto_shell0_ml`, `off_container`, `source`). Scene level: `plane_normal/plane_d`, `reg_R/reg_t`, `sigma_true_mm`, `pose_err{D,PR}`, `dropped_items` (< 50 points above the support). Items of `gt.json` not in `items` are the dropped ones.

## 4. Interception points (what `synth_learn.features.extract_scene` uses)

All inside the `P.shipped(cl, sd, res)` hook, after the synthstack hook (so `ship_*`, `amodal_add_ml`, `a_obs_cm2`, `kind` are on `res["items"]`). Nothing in foodscan is edited; the carve is re-derived with the same calls (verified bit-equal, section 5).

| artefact | where | how obtained |
|---|---|---|
| refined poses | `cl/frames.jsonl` (rewritten in step 2) | `Scan(cl, poses="arkit")`, `depth_views(scan, stride=1, min_conf=1)` = the 24 carve views |
| fused cloud + labels | `cl/lift.npz` (`xyz`, `lift_label`) | label >= 252 is never set here (the lift has no container class): non-food = label 0 |
| plane, registration | `res["plane_normal"], res["plane_d"], res["reg_R/reg_t"]` | `foodscan.volume.Plane` |
| GT dish support | `prep.gt_support(sd, plane, reg)` | `Support.height_at(pts)` (2 mm height field) |
| per-item points above support | `sup.points_above(pts[food==id], 0.001)` | `ip`; `pi` = plane lowered to the item's median support height |
| plan occupancy, top height map (2 mm) | `volume._plan_occupancy`, per-cell max of `pi.height(ip)` | same construction as `carve_item_volume` |
| carved voxel grid (survivors, candidates, uv origin, 2 mm voxel) | `carve_item_volume(..., interface=True)[1]["grid"]` | `hull_excess.hull_grid`; `synth_learn.features.dense_carve` |
| carve boundary faces (position, normal, weight, area) | `[1]["interface"]` | feeds `carve_shell_model_ml`, face-visibility |
| carve gate, sigma, margin | `volume.carve_plan("auto", views, plane, ip.mean(0))` | |
| amodal U-Net crop (7 ch, 128x128 at 3 mm) | `amodal.features.crop_inputs(xyz, lab, plane, id)` | the model input; not saved (re-derivable) |

## 5. Verification of the reuse (base estimate == harness)

All 30 v3 val scenes (83 items) were extracted and compared with the FROZEN stack rows `resume_synthstack/out/refine_v3/scans/<scene>/result.json` (R4 recomposed with the synthstack_report formula): max |v_stack_ml - frozen R4| = 5.7e-14 mL; the recomputed carve (`chk_model_ml`) equals the harness `ship_model_ml` to 5.7e-14 mL (3-scene smoke before it: 0.0). Train (240 scenes, 810 harness items + 6 dropped GT items) has no frozen stack run to compare with; it runs the identical code. Median APE vs solid GT of `v_stack_ml`: train 20.5 % (R0 24.6), val 19.0 % (R0 20.5).
Runtime per scene (4 cpu, `day`): 47 s mean on train, 63 s on val (max 97 s) = harness 40-50 s + features about 5-15 s. Jobs: smoke 32965069 / 32965436, val array 32965915 (0-2), train array 32965916 (0-23); all 270 scenes OK, none FAILED, wall clock about 12 min.

## 6. Oracles that remain in the path (all inherited from the harness; a deployed system would not have them)

1. GT instance masks (labels per fused point via `lift_for_meal` on GT masks; also the silhouette / object-region term of `pose_refine` via `food_masks`) and the GT mask names (`instances.json`): drive `kind` (class gate of the amodal add, the sauce layer), the 50-point item filter and the item set itself.
2. GT dish support: label-254 GT container surface, registered by an ICP against the GT point cloud (uses GT geometry for the registration as well), top envelope. Gives the support height under every item; the carve plane is lowered to it. (The harness-vs-run_meal gap, SYNTH_STACK section 4, is mostly this term plus fuse stride / confidence.) Feature columns `sup_gt_*`, grid channel `support_gt` and `container_kind_gt` carry it.
3. Poses: refined from the drifted exported poses (not GT poses) but with GT masks in the refinement.
4. Constants fitted on v3 TRAIN: the sauce thickness 8.189 mm (40 topping-kind items) and the amodal U-Net weights / kcal / threshold (v3 train, 772 items). Consequence for a learner trained on v3 train rows: `amodal_add_ml`, `v_r3_ml`, `v_stack_ml` and the sauce layer are IN-SAMPLE on those rows (the add is better than on held-out scenes), so a model fed with them will over-trust them; held-out behaviour is only seen on v3 val / test and v4. Use `use_class=False` / drop `amodal_add_*` for a check.
5. Scoring oracles (not features): `lbl_*` columns come from gt.json (volume, envelope, asset, source); leafy GT definition question of SYNTH_HIDDEN s.2b.
6. The carve gate is item-centred (`run_meal` uses one scene-level gate; swap 4 of SYNTH_STACK s.4 is neutral).
7. 24 views, conf >= 1, stride 1 (a benchmark property, `run_meal` default is stride 2, conf >= 2).
8. Diagnostics that read GT and are NOT used as features: `stack_frac_any`, `sigma_true_mm`, `plane_off_mm`, `pose_err`.

## 7. Gate behaviour worth knowing

`carve_plan("auto")` declines (plane-closed fallback) when noise sigma_hat is outside 0.3-12 mm or the views have an azimuth gap > 210 deg. Pose-drifted scenes can have sigma_hat > 12 mm (e.g. val s000240: 12.69 mm, 5 items on the plane path). The features carry `carve_used` (harness) and `carve_forced` (features computed from a carve with margin = sigma = 4 mm when the gate declined; `v_*` harness columns are never affected).
