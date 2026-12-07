# After the one-time reading: the real pack of leave-one-object-out tables (stage K10b, track PAR/kcal)

Written 2026-12-06 21:35 CST by worker K10b. No code, test or doc was changed: the pack was built by the committed step `pack --real` of `pipeline/eval/par_kcal_lines.py`.
The proofs are in `gates_real.json` (made by a scratch script from the outputs of the proof commands; all six pass).

## What was built, when, from which commits

- `results/par_kcal/lines/pack_345.json` (1685283 bytes) with `pack_345.json.sha256`: the leave-one-object-out tables of all 345 pool objects (the 243 objects of version 2's universe and the 102 held-out objects).
  sha256 of the pack: `99c50487d2fe8e0d4485bfa09d1e1ab54a224fb7d5895def3f85cca99a6878eb`.
- Built on 2026-12-06 from 21:25:51 to 21:26:08 CST, in the venv (python 3.10.12, numpy 1.26.4), exit status 0, in the worktree at commit `58eb7b2bb14e3cf9405bbed25c307692196545f0` (the commit that holds the outputs of the
  one-time reading: `results/par_kcal/heldout2/` with `GO.txt`, `run.json` with mode real, `loo/objects.csv`).
- The code is commit `bd68f899ea54d69b85f15cb65a3eb7e0a6bc1337`, unchanged (`git diff --stat` of `pipeline/eval/par_kcal_lines.py` against it is empty). The pack records the sha256 of FREEZE.json, FREEZE_V2.json and
  par_kcal_v2.py; `price --line loo` refuses a pack made under other frozen files.
- Consistency gate of the build: the 102 objects with truth were priced through the loo line at their pool name and mesh volume and compared with `mass_L` of `results/par_kcal/heldout2/loo/objects.csv`:
  102 compared, 0 missing, largest scaled difference 4.023886033540985e-12 (at `metafood3d_Taco_new_taco_1`), tolerance 1e-9, pass.
- The pack holds 345 tables: 323 objects train the full table (74 rows); 22 entries are empty (345 minus 323: their table is the full table); 2 rows dropped and 23900 rows changed over all tables; no object without truth.
- Self-test: `selftest_hashes.json` has a new entry for this pack (`"pack": "real"`, output sha256 of the 31-row self-test input below). `self-test --pack results/par_kcal/lines/pack_345.json` prints `self-test OK`
  under the venv and under the system python. Constants to compare on another interpreter (the line `par_kcal_lines: python ...` on stderr tells which one ran):
  v1 `8c4bd2a94ef9b72b890b582327af0a13781ccc381736be64c5ccdac22159a7b3`, v2 `cdd20f39f789bff2907721fc25d17fe69b966ba4db90177e83f8d4b7d8ef3e83`,
  loo with this pack `64ccc64585b2c815dda28be1745d19f8ce4e98e54d343aada8f97587a9ad90f6`.

## The six proofs (`gates_real.json`; all pass)

1. The pack built a second time into scratch under the system python (python 3.10.12, numpy 2.2.6, open3d stand-in) has the same bytes and the same sha256 as the committed pack; its consistency gate passes with the same numbers.
2. `price --line loo --pack` on the 102 objects (row_id, pool name, mesh volume, own object id, as in the columns of `results/par_kcal/heldout2/loo/objects.csv`) is byte-identical under the two interpreters, and its mass equals
   `mass_L` for 102 of 102 (largest scaled difference 9.304575325126366e-12, none above 1e-9); every rule names the object itself as the table left out.
3. The same input with EMPTY object ids: all 102 rules say `table:full`; the mass differs from `mass_L` for 97 of the 102 objects (largest scaled difference 0.1649165154107024) and equals it within 1e-9 for 5. The one object whose row
   exists in the full table only through itself (`metafood3d_Nutrition bars_new_nutrition_bar_1`, row `nutrition bars`, n 1) is priced by the row in the full table (68.3701517888 g) and by the shipped rule when it is left out
   (`mass_L` 66.2794732876 g). So the object id selects the table.
4. `--line v2` on the same 102 objects equals the `mass_F2` column of `results/par_kcal/heldout2/objects.csv`, and `--line v1` equals `mass_F1`: 102 of 102 compared each, largest scaled difference 9.155324659678391e-12 for both,
   none above 1e-9; both are byte-identical under the two interpreters.
5. The four call forms below run with exit status 0 on `results/par_kcal/lines/selftest_in.csv` (31 rows) and give byte-identical outputs under both interpreters.
6. `pipeline/tests/test_par_kcal_lines.py`: 43 passed under the venv (and 43 under the system python); `par_kcal_v2 verify`: 13 files match; `par_kcal_heldout verify`: 17 files match.

## Command lines for the other session

From the root of a checkout of the commit that holds this file. `items.csv` has the columns `row_id, name, volume_ml, object_id` (README section 2 has the whole interface).

    python pipeline/eval/par_kcal_lines.py price --line v2  --in items.csv --out priced.csv
    python pipeline/eval/par_kcal_lines.py price --line loo --pack results/par_kcal/lines/pack_345.json --in items.csv --out priced.csv

Optional, not asked for: the alias forms. The alias map `results/par_kcal/vocab/aliases_v0.csv` was dropped by a rule of the track and the other session calls the command without a map; proof 5 used the map only to show that
the option works (`MAP.csv` stands for any map with the columns `alias,row_name`).

    python pipeline/eval/par_kcal_lines.py price --line v2  --aliases MAP.csv --in items.csv --out priced.csv
    python pipeline/eval/par_kcal_lines.py price --line loo --pack results/par_kcal/lines/pack_345.json --aliases MAP.csv --in items.csv --out priced.csv

`--line v1` also works (proof 4). For loo, `object_id` is the id of the item's true mesh and selects the table that leaves that object out; an empty id gives the table of all 345 pool objects (labelled fitted on every pool
object, README section 8); an id that the pack does not hold stops the command (status 2, the ids are listed, nothing is priced).

## Files of the gitignored `data/` directory that the command needs

`data/density/bulk_density.csv`, `data/density/bulk_density_fao.csv`, `data/fndds/fndds_2019_2020_per100g.csv`, `data/nutrition_local.csv`. In a worktree of this repository `data/fndds` and `data/nutrition_local.csv` are symlinks: copy
what they point to (`cp -rL`). Their sha256 are recorded in `results/par_kcal/frozen/FREEZE.json` under `pipeline.data_sha256`; the four files used for this pack and for the proofs match that record.
The other run-time files and the deploy commands are in README section 4; its `git archive` line includes `results/par_kcal/lines`, so the pack and its `.sha256` come along.

## Caveats

- The pack lists the ids of the 345 pool objects and tables derived from their masses and volumes: a licence check is due before any push, as for the other per-object files of this track.
- The loo table is the out-of-sample price of a new object of a known category, never a new family and never "version 2" (README section 8). The table of all 345 objects (empty `object_id`) has no object left to test it.
- Python 3.12 (the other session's) was not available here: the first thing to compare there is the stderr line and the three self-test constants above.
