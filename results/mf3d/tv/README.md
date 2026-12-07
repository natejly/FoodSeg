# Development three-volume replay on the 51 single-food development scenes

Rows of the three-volume replay (`pipeline/eval/plates_threevol.py`, unchanged) for the kept items of the pipeline benchmark's own chain on the 51 single-food DEVELOPMENT scenes (`results/mf3d/arms/dev_sids.txt`, set `easy`; `docs/MF3D_SINGLE.md`). Two arms: FROZEN1 on capture T2 (low ring) and BASE on capture T0 (standard), iPhone sensor model (variant `iphone_v2`) only. Masks and names are the chain's own.

The rows feed the benchmark sheet of the project's best volume arm. **The rows hold no truth value and nothing is scored here**: no arm and no error against the truth is computed. Only the 51 development scenes were read; the wrapper refuses any scene id outside `dev_sids.txt`.

## Files

| file | content |
|---|---|
| `tv_rows_single_frozen1.csv` | 58 rows: the kept chain items of FROZEN1 (T2), one row per item, 50 columns |
| `tv_rows_single_base.csv` | 57 rows: the kept chain items of BASE (T0) |
| `manifest_single_frozen1.json`, `manifest_single_base.json` | the collector's manifest of each root (cells, flags, code commit, job ids); tool output, it names the cluster roots as the plates' manifests do |
| `identity.json` | result of the identity check below (counts, A1 rows, SHA-256 of every input) |
| `identity_items_single_frozen1.csv`, `identity_items_single_base.csv` | per item: `v_stock` against the published volume, envelope, footprint, height, name and gate path, each with its flag; `role` is `scored` or `extra` |
| `step1_committed_rows_check.py`, `.txt` | step 1: the check of the committed files that showed a replay was needed (reads committed files only) |

The 51 per-scene cell files of each root were fetched and are kept outside the repository.

## Counts (from `identity.json`, the two manifests and the rows files)

| | FROZEN1 (T2) | BASE (T0) |
|---|---|---|
| scenes with rows (of the 51) | 51 | 51 |
| cells expected / done / failed / identity pass | 51 / 51 / 0 / 51 | 51 / 51 / 0 / 51 |
| kept chain items = rows | 58 | 57 |
| scored items (the `row_item` of the benchmark's scorer rows) | 51 | 51 |
| extra items (kept, match no true item) | 7 | 6 |
| scenes with more than one kept item | 3 | 3 |
| gate path carve / plane | 57 / 1 | 56 / 1 |
| plane-path item | s998027 item 1 | s998046 item 1 |
| carve unavailable | 0 | 0 |
| rows with an empty `v_plane` (amendment A1 rows) | 2 | 0 |
| failing rows | 0 | 0 |
| `identity_ok` | True | True |
| `ok_all` of the manifest | true | true |

SHA-256 of the rows files: FROZEN1 `3c0efbac2ddab55966e6ed6801edaccb390f866c5ce9a16dcc85cee5f5b5456a`, BASE `a9acb8d144242c7145a12a5089bc2f8279c54c0d41ec2f34d5b796cafb59df30`.

## Identity check (`pipeline/tools/mf3d_tv_identity.py --full`, exit 0)

The chain's own volume of every kept item equals the volume the benchmark published:

* the benchmark's scorer rows (`results/mf3d/arms/rows_items.csv`: `row_item`, `V_hat`): `v_stock` of the replay row with the same (scene, chain item id) equals `V_hat` for 51 of 51 scored items per arm, largest relative difference 0.0;
* the benchmark's per-item table (`results/mf3d/arms/dev_items_for_par.csv`, which also holds the extra items): the item sets are equal (no item only on one side), and `v_stock` (58 and 57 items), envelope, footprint, `height_mm`, item name and gate path all equal, largest relative difference of `v_stock` 0.0 (tolerance 1e-6 relative);
* no scene outside the 51; all 51 present; no repeated item; the replay's own flags (`row_status`, `identity_pass`, `audit_ok`, `inputs_ok`, `identity_conflict`, `geom_equal`) are all in the passing state for all 58 and 57 rows.

A second derivation with a separate one-off script (csv module only, join on (arm, scene, item), tolerance 1e-9, not kept) gave the same counts: item sets equal; `v_stock` equal to the published volume for 58 of 58 and 57 of 57 items (bitwise equal); envelope, footprint, `height_mm` and name 58 of 58 and 57 of 57; 51 of 51 scored items equal `V_hat` in each arm. The tool has 17 unit tests (`pipeline/tests/test_mf3d_tv_identity.py`); 13 of 13 deliberately inserted defects were caught.

## Amendment A1 rows

A1 (`docs/FULL_PLATES_CHAIN.md` 0.10 and 1.2): a row whose `v_plane` is empty and whose `v_env` is finite and not above 0. FROZEN1 has 2: scene s998001, chain items 2 and 4, both kept items named apple and both extras (the scored item of that scene is item 1). Their `v_env` is -3.23 and -1.51 mL, `v_plane` is empty, the gate path is carve and `v_stock` equals `v_carve` (2.69 and 3.97 mL), so both pass the A1 identity rule (`a1_rows_passing_by_the_rule` 2 of `a1_rows_count` 2, `failing_rows_count` 0). BASE has no A1 row. The rows are not changed: `v_plane` stays empty in the file, and applying A1 (`V_plane := v_env`, floored at 1 mL only inside the blends that floor) is the job of whoever computes the arms.

## Using the rows

* Join key: (scene, `chain_item_id`) = (scene, `row_item`) of the scorer rows; `role` in the identity item tables says which rows are scored items and which are extras.
* `v_stock` is the chain's published volume of the item. On the plane-path item of each arm it equals `v_plane` (FROZEN1 307.84 mL, BASE 227.95 mL), and `v_carve` differs (358.87 and 280.22 mL).
* The identity check covers `v_stock`, `v_env`, `footprint_cm2`, `height_mm`, `item_name` and `gate_path`. `height_med_mm`, `height_mean_mm`, `kind`, `hidden_ml` and the carve columns are the replay's own and have no counterpart in the benchmark's published table.
* Column meanings: `docs/FULL_PLATES_CHAIN.md` and the header of `pipeline/eval/plates_threevol.py`.

## Step 1: why a replay was needed

No committed file held the three volumes with footprint, height and name per kept item of the chain's own masks on all 51 development scenes (`step1_committed_rows_check.txt`):

* `results/mf3d/arms/dev_items_for_par.csv` has the chain volume, envelope, footprint, height, name and gate path for 9 arms (FROZEN1 58 and BASE 57 kept items in 51 scenes), but no forced-carve column and no plane-closing column.
* `results/voldial/round2b/r2b_sam_items.csv` has three volumes but for 46 of the 51 scenes (s998044, s998050, s998053, s998054 and s998064 have no row) and only 8 of the 50 replay columns (no chain item id, no item name, no footprint); its `v_stock` equals a published chain volume of the same scene in 50 of 52 rows against BASE (T0) and in 47 of 55 rows against FROZEN1 (T2), so it is not the replay of these two arms' kept items.

## Not covered

* A second sensor model: the chain was run on the iPhone model only (captures T0 and T2); no chain run exists under another model, so there are no rows for it.
* The benchmark's arms NAM8, GTM and ORN: `eval.plates_threevol` does not cover them.
* SEG (T0, frozen chain) and CAP (T2, shipped chain) are covered by the same wrapper: `bash scripts/bouchet/ptv_single_submit.sh <code dir> SEG full` (or `CAP`), about 10 minutes of CPU each.

## Code, jobs, environment

* Replay deployment: the existing deployment of commit 242cc4c1 (nothing new was deployed; its `plates_threevol.py` and `scripts/bouchet/ptv.sbatch` were byte-identical to the repository's at submission, checked by the first worker); all 51 cells of each root report code commit 242cc4c1, python 3.12.14, numpy 2.5.3.
* Wrapper `scripts/bouchet/ptv_single_submit.sh` (commit 67cc66a4, tests `pipeline/tests/test_ptv_single_submit.py`); identity tool (commit 1dfe14c0).
* The benchmark chain's code folder (commit e48a9269) compared with the replay's code tree: 42 files compared, 0 differ (one-off probe of the first worker on 2026-12-07; its output is not in the repository).
* Jobs on the university cluster, CPU only, 17 array tasks per root (3 cells each), 12 GB and 2 CPUs per task: smoke runs on two scenes (s998027, s998046) were 36004872 + collector 36004876 (FROZEN1) and 36004889 + collector 36004890 (BASE); full roots were 36005364 + collector 36005365 (FROZEN1, tag `single_frozen1`) and 36005377 + collector 36005394 (BASE, tag `single_base`). All 36 tasks of the full roots (2 x 17 array tasks and the 2 collectors) completed with no failure, within 8 minutes of submission (2026-12-07).
* Both manifests carry the text `seal_verify: 30 mismatches`, the same text as the committed plate manifests (`results/fullplates/stage2r/manifest*.json`); it is informational and `ok_all` is true. The first worker of this task recorded its cause as 30 edited test files that the chain does not execute (not re-checked here).

## Reproduce

From the repository root (cluster steps need the owner's login):

```
bash scripts/bouchet/ptv_single_submit.sh <code dir deployed by scripts/bouchet/ptv_deploy.sh for 242cc4c1> FROZEN1 full
bash scripts/bouchet/ptv_single_submit.sh <same code dir> BASE full
bash scripts/tools/cluster_wait.sh --jobs <the four job ids> --ignore-fail --max-minutes 40 --eta
for T in single_frozen1 single_base; do PTV_OUT=<scratch> PTV_CELLS_DIR=<scratch 2> bash scripts/bouchet/ptv_fetch.sh $T; done
python3 pipeline/tools/mf3d_tv_identity.py --full \
  --rows results/mf3d/tv/tv_rows_single_frozen1.csv --rows results/mf3d/tv/tv_rows_single_base.csv \
  --scorer results/mf3d/arms/rows_items.csv --par results/mf3d/arms/dev_items_for_par.csv \
  --dev results/mf3d/arms/dev_sids.txt --out results/mf3d/tv/identity.json --items-dir results/mf3d/tv
```

Copy the four files `tv_rows_single_*.csv` and `manifest_single_*.json` fetched into `<scratch>` to `results/mf3d/tv/` before the identity step (not the merged `manifest.json` that the fetch script also writes). Step 1: `python3 results/mf3d/tv/step1_committed_rows_check.py` from the repository root.
