# PLATING: untidy plating for the synthetic scan generator (opt-in)

Status 2026-12-03: generator, physics, exact-mesh metrics, QA checks, benchmark scripts and tests are written and committed. **The matched benchmark (renders, QA of the new scenes, the volume pipeline with GT masks, SAM 3)
has NOT been run**: Nate's ssh control master was gone for the whole session (`ssh ... bouchet` answered "Permission denied (keyboard-interactive)" on every single test; nothing was retried in a loop), and there are no meshes
or Blender locally. So there are **no volume-error numbers yet** and no honest "does it look like real plating" verdict from renders. Everything under "Results" is local: solver behaviour on sampler-made specs with the
nightgen collision parts, layout statistics on hull-proxy meshes, and tests. The section "Run it" lists the exact commands that produce the matched-set numbers once the control master is back (about 2-3 h wall, one GPU array).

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

## Results so far (all local; none is a measurement on real meshes or renders)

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

Renders of tidy vs natural beside real frames; the matched benchmark; QA of the new scenes; the volume pipeline and SAM 3 / `heat_*` runs; the touching-penalty answer, the factor ranking, the recommended default mixture. The scripts exist (below).
Hypotheses the benchmark decides (stated before any volume number exists): (1) tilt and leaning, not contact, drive the error added by the natural bundle, because they make the hidden underside non-planar (plane closing assumes a flat base);
(2) the touching penalty of the old sets needs stacked or occluding contact, which only the heaped arm produces in quantity; (3) a switch-on default should therefore be a share of scenes (`natural@0.5`), not all of them, unless the
natural arm is no harder than the tidy one.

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

`pipeline/synth/plating.py` (modes, physics, `settle_scene`, `verify_rest`), `plating_metrics.py`, `qa_plating.py`; hooks in `synth/batch.py` (`--plating`) and `synth/qa_gate.py` (`QA_PLATING`);
`pipeline/eval/plating_plan.py` (matched plan from the nightgen plan, val + held-out categories only), `plating_prep.py`, `plating_analyze.py`; `scripts/bouchet/plating_{deploy.sh,prep.sbatch,gen.sbatch,cpu.sbatch,sam.sbatch}`;
tests `pipeline/tests/test_plating.py`, `test_plating_eval.py`.
