# PLATING: untidy plating for the synthetic scan generator (opt-in)

Status 2026-12-03 (evening): generator, physics, exact-mesh metrics, QA checks, benchmark scripts, tests AND the matched benchmark are done (cluster, `$S/plating/`, scripts in `scripts/bouchet/plating_*`,
reports copied to `results/plating/matched/`). Short answer: **untidy plating does not restore a touching or occlusion penalty; it makes the adopted volume pipeline about 5 points (median per-item APE) worse, mostly through
items resting in non-capture poses**; see "Matched benchmark" below. The first version of this document (written while the cluster login was down) described only local checks; those are kept under "Local checks".

## Why

Tidy scenes (`synth.mesh_place`) set every scan down upright in its capture pose, yaw only, 0.1-7 mm from its neighbours; nothing tilts, leans, stacks or overlaps. Earlier results on older scene sets name contact
with a neighbour as the strongest volume-error driver (strict per-item APE 51 % in the top contact tertile vs 21 % in the bottom, `RESEARCH_HISTORY.md` "robustness"), while the new tidy nightgen scenes show no touching
penalty. Note that the crowded strata of the tidy scenes already **touch** (0.1-0.4 mm gaps; 50 % of the items touch a neighbour by the exact-mesh definition below, even on the hull proxies of the local run): what the tidy scenes
lack is not contact but contact that hides something (an item resting on or leaning against another, tilted items whose hidden underside is not planar). `--plating` re-plates the items of a mesh-only scene the way a person serves
food, with real rigid-body contact, so the benchmark can say what that does to the volume pipeline.

Default behaviour is unchanged: `--plating` defaults to `None`, the new code is only imported when it is given, `synth.qa_gate` loads the new checks only with `QA_PLATING=1`. Regression tests `test_simv2_regression`, `test_mesh_placement`, `test_mesh_crowded`, `test_qa_geom`, `test_qa_gate`: 86 passed after the last edit of the hooks (one earlier run had `test_qa_geom::test_real_scenes_run_fast_and_report` at 8.25 s
against its 8.0 s budget while the machine had load average 40-60; `qa_geom` is untouched).

## Flags

`synth.batch --mesh-only --preset hard --plating SPEC`; SPEC = `natural` (all modes, mixture below), `heaped` (all modes, piled and stacked much more: a dose-response arm), a comma list of modes, or `natural:-rim,-pile`;
a suffix `@0.5` plates only that share of the scenes (coin per scene id, so both arms of a pair agree).

| mode | what happens |
|---|---|
| `orient` | each item draws a random 3D orientation restricted to the **stable resting poses** of its convex hull (trimesh quasi-static toppling model about the volume centre of mass; poses with p < 2 % dropped, the rest renormalised); with probability 0.30 it keeps its capture pose (yaw only) |
| `contact` | the item approaches a settled neighbour along the dish from a random side and stops at a gap drawn from 0 mm (p 0.40, true contact), U(0.3, 1) mm (0.30), 1 mm + Exp(2 mm) capped at 6 mm (0.30) |
| `lean` | the item is tilted 25-60 deg toward a neighbour that is at least 15 mm tall, slid against it and released: it may keep leaning or fall flat, whatever the physics gives |
| `stack` | the item is dropped on a neighbour so that 25-80 % of its footprint lies over it (raster overlap of the footprints), then simulated |
| `pile` | a food served as >= 2 small copies (longest side < 75 mm) is poured with probability 0.5 (heaped: 0.9): random orientations, jittered positions, dropped one after another from 2-12 mm above the pile |
| `rim` | the item is dropped on the dish wall / plate rim (centre 0.2 radii outside to 0.7 radii inside the wall start) |

Items go in largest first. The first item takes a free spot (near the dish centre in a crowded stratum); each other item draws a mode from `{free 0.20, contact 0.30, lean 0.15, stack 0.15, rim 0.20}` (heaped:
`{0.05, 0.20, 0.15, 0.45, 0.15}`; modes that are off are removed and the rest renormalised; in a crowded stratum the free weight goes to `contact`, so a crowded scene stays a cluster). A mode that finds no site falls back to a
free spot, the dish wall, the top of an item, the capture pose, in that order; a scene that still cannot hold every planned item is re-drawn (4 internal attempts, then `batch` resamples the whole scene via `Resample`). Nothing is
forced to a final state: **what an item ends up doing is measured afterwards**, not assumed.

The tidy layout is sampled first with the main random stream exactly as without the flag (dish, sizes, cameras, sensor draws are therefore identical to the tidy scene of the same id and seed); plating draws from a stream of its
own (`crc32(scene id)`, attempt). The plated arm ignores the tidy xy layout (it re-places every item, the stratum only decides compactness). Ground truth stays exact: items are rigid (`det(matrix_world[:3,:3]) = scale^3`),
volumes are those of the meshes. Risk not checked: a flipped item (27-30 % of the items in the local runs) shows the scan's underside, whose texture quality was not inspected.

## Physics: pybullet, not MPM, not Blender

Contact between two scans cannot be simulated with `synth.mpm`: its rigid bodies exchange momentum only through shared grid nodes (no contact force; `separate_bodies` exists because overlap is never resolved) and the only
hard constraint is the dish height field. That is why mesh-only scenes were tidy (single layer, footprints kept apart) and why the MPM settle stays the default. Blender's rigid-body solver (Bullet, already the
`--physics bullet` fallback) would work but only runs inside the render process; the same Bullet is available as `pybullet` and can be driven and queried from Python (closest points, ray casts, contact forces) without a render. So:
**pybullet** (wheel installed to `$S/plating/pylibs` by `plating_prep.sbatch`), compound bodies of the CoACD convex parts (cache `$S/nightgen/collision`, vertices thinned to the extreme points of 150 directions), the dish as a
height field of the container mesh (ray-cast at 1.5 mm, every 4th cell given to Bullet: a concave triangle mesh cost 20x more per step), the table a plane. World scaled x20 (Bullet's convex margin left about 1 mm per contact at 1:1 and 0.1 mm at x10 in a box test; two boxes stacked at x20 end 0.10 mm apart). Friction 0.78 x 0.78 = 0.6 (the MPM dish friction). The result is written as `matrix_world` per item with `dynamic = False`, so renderer, `presettle`, `finalize` and QA are unchanged; `spec["physics"]`
holds `engine: bullet_plating` and the rest check in `mesh_place.rest_report` form (`settle_*` keys reach `meta.json` / `gt.provenance` and qa_geom C4).

Settling: each item is dropped 0.6 mm above its computed resting height (column height maps: it cannot start inside anything), simulated at damping 0.5 until everything is quiet (3 mm/s), then at damping 0.1 until quiet at 1.5 mm/s
(a heavily damped state can be a creeping one). After the last item, up to three 2 s probes at damping 0.02 run until the NET displacement and NET rotation over the last 0.5 s are under 0.5 mm / 1 deg (`rest_from_poses`;
the integrated |angular velocity| of `rest_report` counts solver chatter as rotation and failed scenes that were at rest). The pose after the last probe is the one written; the equilibrium gate (below) then re-simulates it in a fresh world.

## What is recorded per item

`spec["plating"]["items"]` (and `gt.provenance.plating` of rendered scenes): mode, stable-pose index and probability, gap target, lean angle, stack share, final scan-up tilt, Bullet contact forces and the share of
the vertical support force carried by other items. **Exact-mesh metrics** (`synth.plating_metrics`, for tidy and plated scenes alike, never from the collision hulls) add: visible surface fraction (any of the 24 views, mean per view, share blocked by
other items vs by the dish), contact graph (signed gap, penetration depth, contact patch area per touching pair; contact = surfaces within 1.5 mm), dish contact area, **support** (`dish` / `item` / `mixed` / `floating`: per 3 mm column,
item i rests on X where i's underside is within 2.5 mm above X's top surface; at least 30 mm2 of item-supported area, 60 % of the supported area = `item`, 10 % = `mixed`; side-by-side contact is not support: a first version counting patches
whose normal points up flagged 9-13 % of flat, side-by-side items as supported), tilt (`tilt_scan_deg` scan up axis vs vertical, `tilt_axis_deg` the same folded to 0-90, `tilt_flat_deg` thinnest principal axis vs vertical: only meaningful for flat items),
`leaning` (touching, `tilt_axis` > 20 and `tilt_flat` > 20 deg). Method: meshes decimated once to 40k faces, surfaces sampled at 1 mm with face normals; a sample is "inside" a neighbour when ALL of its 8 nearest neighbour samples lie
behind their face normals (the nearest sample alone mislabelled points past an edge as 10 mm deep: found by a test against `trimesh.proximity.signed_distance`; boxes now agree, 0.10 vs 0.0996 mm gap).

## QA: new opt-in checks (`QA_PLATING=1`, `synth.qa_plating`)

qa_geom B1 / C1 / C4 are **untested for tilted, leaning or stacked items** (their fixtures are upright yaw-only boxes; B1 depth warns at 4 mm on 2 mm voxels, C1 floating at 6 mm, C4 tests the centre of mass against the xy hull of
contact samples within 4 mm and ignores contact normals, B2 / B3 / C2 / C3 assume items on the dish). Added: `P1_mesh_penetration_mm` (warn 1.5, fail 3.0; stated tolerance 1.5 mm = 1 mm sampling + CoACD-part vs mesh deviation),
`P2_rest_drift_mm` / `P2_rest_rot_deg` (warn 1.0 mm / 1.5 deg, fail 3 mm / 5 deg, net), `P3_floating_mm` (warn 2, fail 5 mm to the nearest support), `P4_plating_record` (contact graph / support / record consistency). Thresholds are provisional until the
real-mesh penetration and floating distributions of the matched set exist. CoACD parts are convex hulls of mesh pieces, so they sit outside the mesh in concave regions: expect floating gaps rather than penetration on real meshes.

## Matched benchmark (cluster, 2026-12-03)

Design: 56 scene ids (28 from the nightgen plan's val groups s980000-s980027, 28 from the held-out groups s985000-s985027; compositions copied from existing nightgen plan entries, so only val / held-out meshes appear and no
training mesh can), the same plan, ids, seed 981, recipe v2, `iphone_v2` sensor and 24 views in every arm: **tidy** (the default MPM settle), **natural**, and **heaped** on a 24-scene subset (the first 12 val and first 12 held-out
ids). A plated arm starts at the placement attempt its tidy twin ended on (`--attempt0`), so dish, cameras and sensor draws are shared; the analysis still checks the camera poses and drops a scene whose arms differ (the first
pass, before `--attempt0`, lost 14 of 53 pairs to the tidy arm's QC resamples: 15 of 53 tidy scenes were resampled, mostly MPM interpenetration / not-at-rest, against 5 natural and 2 heaped). Generated: tidy 53, natural 53, heaped 23
of the planned scenes (s985005 hung the tidy arm three times at the 45 min limit and was dropped; s985013 and s985025 were lost to a deployment slip and not re-run); after matching, **51 pairs** (GT masks, 156 items) and **22** with heaped.
GPU: one array on `gpu_rtx6000,gpu_h100` (widened while pending, see COORDINATION.md), `--nice=300`, cap %6, about 8 min per render with six running. Volume: `eval.volseg_run --masks gt --rungs B` (shipped sensing, learned
correction OFF) and `--masks sam` on one SAM 3 dump (stock, "single food item"); scoring `eval.volseg_score` (strict: a missed item counts 100 %), bootstrap = scenes resampled, 2000 draws. Numbers are in
`results/plating/matched/report_*/report.md`.

| | tidy | natural | natural - tidy, paired on the same item |
|---|---|---|---|
| per-item median APE, GT masks (51 pairs, 156 items) | 14.7 [10.5, 16.6] | 18.6 [13.0, 24.3] | **+4.8 [3.2, 7.3]** |
| per-name total, GT masks | 14.7 [10.7, 17.4] | 16.9 [12.8, 24.5] | +2.2 [-1.3, 8.6] (unpaired difference of medians) |
| per-scan total, GT masks | 12.7 [10.6, 16.6] | 19.3 [13.1, 24.6] | +6.6 [0.9, 9.6] (unpaired) |
| per-item median APE, SAM 3 masks (same 51 pairs) | 13.0 [10.3, 16.3] | 16.6 [13.2, 21.0] | **+5.5 [3.3, 7.3]** |
| per-name total / per-scan total, SAM masks | 13.9 / 11.9 | 15.9 / 14.4 | +2.0 [-1.0, 6.4] / +2.5 [-1.0, 9.0] (unpaired) |
| heaped, 22 pairs, GT masks (heaped vs tidy 13.2 [7.9, 17.7]) | 13.2 | 15.8 [11.3, 21.3] | +2.5 [0.0, 6.3]; natural on the same 22 scenes: +3.7 [2.0, 6.8] |
| heaped, 22 pairs, SAM masks | 13.4 | 14.6 [10.4, 19.9] | +2.3 [0.9, 4.8] |

**Touching / occlusion penalty (the question).** Not restored. Median APE of items in contact with another item (exact meshes, within 1.5 mm) minus isolated items: GT masks tidy +3.2 [-5.2, 6.8], natural -1.3 [-13.5, 6.7]; SAM masks
tidy +2.1 [-7.9, 6.0], natural 0.0 [-13.9, 6.5]; heaped (22 pairs, GT) +1.7 [-7.5, 11.5]. Items occluded > 10 % by neighbours (n = 21): natural APE 13.5 [5.2, 29.1], paired delta vs tidy -1.7 [-5.2, 12.8]. 53 % of the items touch a
neighbour in the tidy arm already (63 % natural), so contact itself is common in both and carries no penalty with GT masks or with SAM masks. The 51 vs 21 % pattern of the old sets is therefore not an effect of contact; it needs a cause the
generator does not produce (heaps in which items hide each other: the heaped arm has 19 % items resting on another item vs 18 % natural and 7 % tidy, blocked-by-neighbour share 6.1 % vs 2.9 % natural vs 3.7 % tidy on the same 22 scenes, so it
is not a stronger dose of it).

**What does make it harder (GT masks, paired natural - tidy per item, median points [CI]):** everything except upright items: all items +4.8; isolated +6.2 [3.2, 10.6]; touching +4.1 [1.7, 6.7]; resting on another item +5.8 [2.1, 16.2];
leaning +4.6 [0.0, 7.5]; scan axis tilted 10-30 deg +5.7 [1.1, 9.5], >= 30 deg +5.6 [3.0, 7.6], but scan axis vertical (n = 24) +2.2 [-5.2, 19.7]; upside down (> 120 deg, n = 19) +7.6 [1.7, 19.0]. A pooled regression of |ln est/gt| on
standardised factors (both arms, 312 items) finds only two significant ones: **hidden surface share** (unseen in all 24 views: +0.034 per SD [0.009, 0.060], R^2 lost on dropping it 0.034) and item size (-0.043 [-0.064, -0.021]); touching, on-item,
tilt, flipped and occluded are not distinguishable from 0 (R^2 0.10 in total, 51 scenes: small data, wide intervals). So the best-supported reading is: **a non-capture resting pose hides a non-planar underside, which the carve / plane closing
handles worse than the scan's flat base**; neighbours and occlusion do not matter here. Tidy items are not upright either on the real meshes (on the 22 scenes that have all three arms, 32 % of the tidy items have their scan axis > 30 deg off vertical after the MPM settle, against 51 % natural and 60 % heaped; the hull-proxy
preview, which sets tidy items flat, said 0 %).

**Naming (heat Part A, frozen configuration A1, all scenes of each arm, val 28 scenes / held-out 25; `results/plating/matched/heat_*_ng.md`):** name-to-instance accuracy of the heatmap assignment: val tidy 100 % vs natural 98.9 %, held-out
tidy 81.2 [67.2, 92.8] vs natural 92.8 [84.8, 98.6]; SAM own names 64.1 vs 60.9 (val), 42.0 vs 44.9 (held-out); per-name APE after A1 val 9.1 vs 12.4, held-out 23.8 vs 24.0. Plating does not hurt name assignment; the arms are the
same scene ids but not restricted to the matched pairs here.

**QA of the new scenes** (`results/plating/matched/qa_*_summary.md`): tidy 45 of 53 pass (8 fail: qa_geom B1 item-item depth 13-14.5 mm in three scenes, crab cake / falafel interpenetrating after the MPM settle, one C4 stability), natural 53 of 53, heaped
23 of 23. qa_geom B1 / C1 / C4 did not misfire on tilted, leaning or stacked items (0 failures in 76 plated scenes; C1 floating max 1.56 mm). The new real-mesh checks over the 53 natural scenes: worst item-item penetration 0.51 mm (median 0), floating
median 0.40 mm / max 1.37 mm, rest drift max 0.27 mm / 0.53 deg: the provisional thresholds (1.5 / 3 mm penetration, 2 / 5 mm floating, 1 / 3 mm drift) are 1.5-3x the observed worst values (penetration 0.51, floating 1.37, drift 0.27 mm); about 1 mm / 2 mm / 0.5 mm would still pass every scene.

**What it looks like** (frame 10 of the orbit, 6 matched scenes x tidy | natural | heaped; `results/plating/matched/render_tidy_natural_heaped_6scenes.jpg`: left three columns scenes s980001, s980005, s980006, right s985000, s985002, s985007; the same dish and camera in all three): natural and heaped are believable arrangements of the scanned pieces (pieces on their side,
leaning on a neighbour or the dish wall, a few overlapping), with the same lighting and sensor as tidy. The two real iPad scans (`$P/geom_real/scans`: a sweet potato and a kiwi on a plate, and on a paper towel) are simpler than either arm: two
items, one lightly overlapping the other, lying in their natural pose. So the plated arms look plausible but messier than the real scans available; they are not evidence of what real plating looks like in volume. Dark falafels in natural / heaped
renders are the scan underside (below).

**Flipped-item undersides** (`eval.plating_underside`, `results/plating/underside.json`): for 10 of the 18 val / held-out meshes the bottom of the scan differs strongly from its top (Lab dE bottom vs top: kiwi 85, peach 56, tomato 54, avocado 53,
quickbread 43, tomato slice 43, falafel 40 with 54 % of the bottom near-black, crab cake 40, gyoza_4 34, chicken tender 26); only 8 meshes (chicken nuggets, breast, wings, corn stick, gyoza_3, pork chop, yeast bread) are safe (`results/plating/flip_ok.json`).
Renders confirmed it (a falafel turned over is almost black). The first generation, without the guard, was discarded. Now a scan may not rest with its up axis more than 105 deg from vertical unless it is on the safe list (placement), and a scene is
re-drawn when an unsafe item ends beyond 150 deg. It is not airtight: 29 of 161 natural items (18 %) and 18 of 71 heaped items (25 %) still end > 105 deg (falafel and tomato slices tumbling), so colour is partly confounded for them; with SAM masks the
"> 105 deg" items are not worse (natural 12.9 vs 19.0 [13.8, 23.2] for the rest).

**Recommended default (Nate decides):** keep tidy MPM scenes as the base but do not switch plating on for everything. If more varied rest poses are wanted for training or evaluation, use **`--plating natural@0.5`** (half the scenes, the flip guard
on, `PLATING_FLIP_OK=$S/plating/flip_ok.json` for the mesh pool in use). Reasons: it adds the pose diversity the tidy scenes lack at a modest, measurable cost (+5 points median per item, +3 to +7 for the scan total; scenes stay valid: 53 of 53 pass QA
against 85 % for the MPM tidy arm, exact-mesh penetration <= 0.5 mm; qa_geom B1 depth max 14.6 mm in the tidy arm against 0 in the plated ones); it changes neither naming nor the touching result; the real scans I have are tidier than it. Do not use `heaped`: it is not harder than `natural` and fails more
(1 of 24 could not be placed). If the old touching / occlusion penalty must be reproduced, this generator does not do it: that needs heaps in which items cover each other (a different generator: poured piles on the dish with soft food).
The honest limits: 51 pairs / 156 items (22 / 68 for heaped), one scene pool of 18 meshes, synthetic only, uncorrected volume, no kcal / mass step, and the real-plating question is open.

## Local checks (done before the cluster was back; hull proxies and sampler specs, not real meshes)

Files: `results/plating/local_modes.json`, `local_rest_verify.json`, `local_preview_hull_proxy.json`, `local_preview_hull_proxy_heaped.json`, the two geometry sheets. Scripts that made them: `scripts/plating_local/` (`make_proxy.py` hull proxies, `realspec.py` sampler specs, `many2.py` natural / heaped runs, `verify.py`, `preview.py` + `preview_lib.py`, `render_proxy.py`, `sheet.py`, `local_stats.py`); they expect a working dir with `collision/` (the nightgen collision cache), `assets_val.jsonl` / `assets_test.jsonl`, `proxy/` (hull proxy meshes) and `posecache/`, copied from the cluster before the control master died.

* **Tests**: `pipeline/tests/test_plating.py` (21: parsing incl. `@p` and `heaped`, gap distribution, rotations, stable poses of a box, net vs integrated rest check, one box on a dish, stack without penetration, contact gaps, lean and rim modes,
  determinism per scene id, pile, an unplaceable scene raises, metrics on hand-placed boxes: touching patch, 4 mm penetration found, 12 mm float found, tilt, occlusion, QA checks pass on a settled scene / fail on a sunk item and run through
  `qa_gate.run_scene`, `QA_PLATING` registration, `--plating` documented in `batch --help`, prep caches) and `test_plating_eval.py` (6: plan selection balanced and split-clean, statistics recover a planted touching effect, factor model,
  report sections, row join). 27 passed. The statistics are tested on a planted effect only.
* **Solver on realistic specs** (`spec_hard.sample_scene_hard` with the real dish sizing and crowded layout, box-fallback footprints because no meshes are local, collision parts from the nightgen cache; 56 scenes, 28 plates and 28 bowls,
  3.5 items per scene): all 56 placed (54 at the first internal attempt, 2 at the second), none flagged not-at-rest by the final probe; item modes: contact 49, first 52, pile 32, rim 27, lean 22, stack 10, free 4; 4 contact and 1 stack draws fell back
  to another mode; 66 % of the items end with their scan axis more than 30 deg off vertical (including flips), 30 % upside down; 12 s median per scene (max 50 s) on one core of a machine with load average 40-60 (from the run logs; the logs are not committed). (An earlier version, before the fallbacks, failed one scene in 56.)
* **Independent stability probe** (`plating.verify_rest`: rebuild the world from the stored poses, halve the time step to 1/960 s, no damping, 4 s; same engine, so it tests that the stored state is an equilibrium, not that Bullet is right):
  56 scenes (run BEFORE the gate below existed), median NET drift over the last second 0.002 mm (max 0.10 mm), net rotation max 0.6 deg; against the stored pose after the 4 s the median displacement is 0.015 mm, but **one scene (s980005, a bowl with
  piled falafel) moved an item 6.0 mm / 23.8 deg and three more rotated 2.5-3.6 deg (displacements under 0.7 mm)**: the in-scene rest check let a marginal pose pass (it had passed even a 0.5 mm / 1 deg version of itself). Fix, now in
  `settle_scene`: after writing the poses a **fresh world is rebuilt from them and simulated 3 s at dt/2 with no damping; the scene is rejected (next internal attempt) when any item moves more than 2 mm or 5 deg**. On the four scenes above:
  s980005 failed at attempt 0 and passed at attempt 1 (0.58 mm / 2.1 deg), s980008 / s980033 / s980039 passed at attempt 0 (0.56 / 0.56 / 0.34 mm, 2.1 / 3.3 / 3.9 deg: round items turn a few degrees in place); the full 56-scene set was not
  re-run with the gate (the four scenes were run by hand, log only), and `local_rest_verify.json` is the pre-gate probe.
* **Layout statistics on hull proxies** (convex hull of the collision parts instead of the real mesh, so contact / penetration numbers are not real; same dishes and items; "tidy proxy" = the tidy layout set flat in its capture pose, no MPM):
  natural vs tidy proxy over 56 scenes / 196 items: touching a neighbour 61 % vs 50 %, resting on an item (support item or mixed) 13 % vs 7 % (the 7 % is the proxy noise floor), leaning 30 % vs 0, scan axis > 30 deg off vertical 53 % vs 0, upside down 30 % vs 0,
  visible surface fraction (median over items) 0.609 vs 0.604, share blocked by other items 6.6 % vs 6.1 %. **The natural bundle changes how items are oriented and leaned much more than how much of them is hidden or stacked.**
  Heaped over 23 scenes / 78 items: touching 78 % vs 44 %, on an item 22 % vs 5 %, leaning 51 %, blocked by other items 10 % vs 5.8 %, 95th percentile of the gap to the dish 10.5 mm (items resting high on others); 1 of 24 heaped scenes could not be placed (item 14 mm over a bowl rim).
* **What it looks like** (geometry only: hull proxies, flat shading, no textures or lighting; `results/plating/local_geometry_sheet_a.png`, `local_geometry_sheet_b.png`: left tidy proxy, right natural, one camera of the scene's orbit): natural layouts are plausible tossed pieces, some standing on an edge or on their side
  next to a neighbour, some dished against the wall; tidy ones are flat and compact. The two real iPad scans available locally (`results/real_meals/20261017_212836_scan/viz/summary.png`: a sweet potato and a kiwi on a white plate) show
  two items apart, flat, no contact, nothing stacked: the natural bundle is much messier than that, and I cannot say from geometry whether it looks like real plating. A verdict needs the textured renders beside `$P/geom_real/scans/` frames.

## Not done / open

s985005 (hangs the tidy MPM arm), s985013 and s985025 are missing; `heaped` covers 24 scenes only; heat Part A was scored on all scenes of each arm (not restricted to the matched pairs); no render of the real-meshes tidy vs natural beside more than two real scans;
the kcal path and the learned correction were not run (correction is off by design).

## Run it (cluster)

```
# 0. deploy (scratch; the project file quota is nearly full)
bash scripts/bouchet/plating_deploy.sh HEAD                       # prints $S/plating/code_<sha>
# 1. wheel + plan + caches (CPU).  First: scp pybullet-3.2.7-cp311-*.whl to $S/plating/wheels/ (compute nodes may have no internet)
export CODE=...; sbatch --export=ALL scripts/bouchet/plating_prep.sbatch
# 2. paired generation: ONE GPU array (%3), gpu_rtx6000, --nice=500; tidy then natural per scene, 56 scenes (28 val + 28 held-out), s980000+ / s985000+; ARMS="tidy natural heaped" adds the dose-response arm
sbatch --export=ALL scripts/bouchet/plating_gen.sbatch
# 3. CPU: QA both arms (QA_PLATING=1), metrics, lists, gtinfo, volume pipeline with GT masks (learned correction off), analysis
for arm in tidy natural; do STAGE=qa ARM=$arm sbatch --export=ALL scripts/bouchet/plating_cpu.sbatch; STAGE=metrics ARM=$arm sbatch --export=ALL scripts/bouchet/plating_cpu.sbatch; done
STAGE=lists ...; STAGE=gtinfo ...; for arm in tidy natural; do STAGE=vol ARM=$arm sbatch --array=0-7 --export=ALL ...; done; STAGE=analyze ...
# 4. SAM 3: ONE GPU job (plating_sam.sbatch), then STAGE=volsam per arm and STAGE=analyze TAG=sam_
```
(`SET=qa` re-runs the volume and analysis stages on the pairs that pass QA in both arms; `PLATED=heaped` analyses the heaped arm.) Log a `MAIN/plating` line in `/home/nate/Thesis/COORDINATION.md` before the GPU array and when
the scene sets exist. Pair rule: a scene is a pair only when both arms have the same camera poses (same placement attempt); `eval.plating_analyze` checks this on `specs/<sid>/spec.json`. The name-assignment scores (`heat_*` Part A) take the
same lists (`$S/plating/lists/{tidy,natural}_all.txt`) and the SAM dumps in `$S/plating/sam_dump`.

## Files

`pipeline/synth/plating.py` (modes, physics, `settle_scene`, `verify_rest`, flip guard), `plating_metrics.py`, `qa_plating.py`; hooks in `synth/batch.py` (`--plating`, `--attempt0`) and `synth/qa_gate.py` (`QA_PLATING`);
`pipeline/eval/plating_plan.py` (matched plan from the nightgen plan, val + held-out categories only), `plating_prep.py`, `plating_analyze.py`, `plating_underside.py`;
`scripts/bouchet/plating_{deploy.sh,prep.sbatch,gen.sbatch,cpu.sbatch,sam.sbatch,heat.sbatch,chain.sh,chain_sam.sh,missing.sh}`; tests `pipeline/tests/test_plating.py`, `test_plating_eval.py`; local scripts `scripts/plating_local/`;
results `results/plating/` (local checks, `matched/` reports, QA summaries, heat reports, `underside.json`, `flip_ok.json`). Cluster outputs: `$S/plating/{gen_tidy,gen_natural,gen_heaped,qa_*,metrics,vol,sam_dump,heat_*,report_*}`.
