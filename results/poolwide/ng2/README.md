# nightgen2 (pool v2) - manifest README

**THE CONFIRM SET IS SEALED.** It is generated and quality-checked only (generation, QA gate, label-volume vs rendered-mesh-volume, sensor-variant post-processing).
No segmentation, volume, naming, correction or any other method has been run on it, no error has been computed on it, and nobody should look at method outputs on it.
It is for ONE scoring of frozen configurations under a pre-registration logged in COORDINATION.md. Viewing a scene image to check it renders is not a method output, but please do not.

**PLATES ONLY (owner's rule 2026-12-03, CLAUDE.md "Scope: plates only").** Bowls are out of scope. All TARGETS and all headline use of this set are PLATE-ONLY: the CONFIRM target is 300 accepted PLATE scenes (raised from 200 at 21:38 EST; val and train are held, target 0, until CONFIRM is complete), a
bowl scene counts toward nothing and a bowl number may appear only as a labelled aside. Bowl scenes that were rendered before the rule (ids s990000-s990114 / s991000-s991114 range, about half of the first ~100 scenes)
are KEPT, not deleted, and stay in this manifest, flagged: every row carries `dish` (`plate` / `bowl`: the rendered container `container.kind`, else the planned dish) and `counts_toward_target` (accepted AND plate).
Select the plate subset with `status == "accepted" and dish == "plate"`; the ready-made lists are `$S/nightgen2/lists/<set>_plate_accepted.txt` (scene ids) and `.jsonl` (id, attempt, recipe, seed, layout, paths).
Everything not yet started was re-planned to plate scenes under NEW ids (old id + 200: s990200-, s991200-, s992200-, s993200-, s994200-, s995200-; the CONFIRM lines that had not started when the target was raised to 300 were replaced once more by s990400-s990524 and s991400-s991524); mapping and family table in docs/POOL_WIDENING.md section 10 and `results/poolwide/ng2/plateonly/` (`plan300/` for the second layer). Select scenes by the manifest (`dish`), not by id range.
Accepted PLATE scenes of CONFIRM and val also have the `lidar_v3b` HIGH-bias variant `v3b_high` (`var/v3b_high/<sid>`, preset v3b_high, docs/LIDAR_SIM_V3.md sections 8-12) next to `v3b_nom`; train and bowl scenes only the nominal one.

`manifest.jsonl`: one line per scene attempt that ended (status accepted / rejected by the QA gate / gen_failed / finalize_failed). Location on the cluster: `$S/nightgen2/manifest.jsonl`
(scratch, 30-day purge; a copy of the manifest, plan and family report is committed under `results/poolwide/ng2/`).

## Scene ids
| ids | set | recipe | plan seed |
|---|---|---|---|
| s990000-s990114 (old plan: plate and bowl scenes; only the ones that started exist; new plate-only plan: s990200-s990314) | CONFIRM (held-out v2 meshes only), `set: "confirm"`, `split: "test"` | v1 | 991 |
| s991000-s991114 (old; new plate-only plan s991200-s991314) | CONFIRM | v2 (`--recipe v2`, docs/SIM_V2.md) | 992 |
| s992000-s992057 (old, none started; new s992200-s992257) | val | v1 | 993 |
| s993000-s993057 (old, none started; new s993200-s993257) | val | v2 | 994 |
| s994000-s994169 (old, none started; new s994200-s994369) | train | v1 | 995 |
| s995000-s995169 (old, none started; new s995200-s995369) | train | v2 | 996 |
(planned scenes per recipe: 115 / 58 / 170; accepted targets: CONFIRM 200 (about 100 per recipe), val 100, train 300; a rejected scene gets ONE retry with seed + 1000, so the accepted scene may be attempt 1.)

## Fields (beyond docs/NIGHTGEN.md rows)
`set`, `recipe` (what the generator applied: `provenance.recipe`), `recipe_requested`, `sensor_variants` (`iphone_v2` = the batch scan in `gen/scans/<sid>`, `v3b_nom` = lidar_v3b nominal preset made by
`eval.lidarsim_make` from the same render, `var/v3b_nom/<sid>`; train scenes may lack it if the storage guard fired: `variants_present`), `families`, `n_fresh_items`, `fresh_item_share`, `any_mass_suspect`, and per item:
`family` (split unit: category with near-identical foods merged), `family_fresh` (no mesh of that family was in the old 51-mesh pool, any split), `mesh_in_old_pool` (that mesh itself was), `mass_suspect` (weight out of line with
its category: use for segmentation / volume, NOT for calorie truth), `pool_status` (usable / usable_downranked), `pool_origin`, `volume_source` (`mesh_weld` or `mesh_repaired_meshfix`, see docs/POOL_WIDENING.md),
`volume_check` (|rendered mesh volume - label volume| / label volume; the QA gate fails a scene above its threshold).

## Split
`SPLIT_v2.json` (revised 2026-12-03 before any scene: fresh families moved from train / val to held-out, original kept as `SPLIT_v2_pre_ng2.json`; reasons in docs/POOL_WIDENING.md section 9).
A scene only contains meshes of its own split (`assets_<set>.jsonl`). CONFIRM sampling is balanced across FAMILIES (one family never exceeds ~10 % of the planned items).
