# Real capture session: plates only, weighed, volume by water displacement

Status 2026-12-03 (track MAIN/realkit). A checklist for one session at a kitchen table: **12 plates x 2 items = 24 items**, 2 empty-plate controls, 1 calibration object; per plate 3 guided scans + 1 free scan. Everything the analysis needs is fixed in `docs/REAL_SESSION_PREREG.md` (written before any scan exists); the sheets are `data/real_session/{sheet,scans,plates}_template.csv`; the validator is `pipeline/eval/realsession_sheet.py`, the scoring `pipeline/eval/realsession_score.py`. Build and transfer: `capture-app/FIRST_BUILD.md`.

**Scope: plates only.** No bowls, no paper towels, no trays (the older protocol, `docs/REAL_CHECK.md` section 6, listed them; this one does not). **Not scored here:** the up-direction block and the front TrueDepth mode of that older protocol.

**Why these numbers.** Sizing is taken from `results/realcheck/sizing.json` and `docs/REAL_CHECK.md` section 6 (2 real scans, 4 scan-item pairs: signed volume error SD 4.8 %, between-scan SD 5.0 %, frame-subset CV about 1 %): a 95 % CI half-width of 3 % on the mean bias needs 13 items (25 if the SD is 1.5x larger), 2 % needs 25 (52). 24 items on 12 plates therefore sit between "adequate if the error spread is as small as measured" and "short if it is larger"; the simulation of what 12 plates can decide is in `results/realsession/power_sim.json` and section 4 of the pre-registration. Scan length, distance and repeats come from `docs/REAL_CHECK.md` section 6 (25-35 cm, one full orbit, at least 96 frames, repeats re-lifted, different start azimuth) and `docs/collection_protocol.md` (indoor diffuse light, no backlight or sun, wait for tracking `normal`); the low ring from `docs/LOW_RING.md` (about 8 views near 20 deg elevation over the full circle, camera 0.30-0.38 m from the dish centre).

## 0. Equipment (tick before you start)

- [ ] iPhone 12 Pro or later (rear LiDAR) with the new FoodScan build (`capture-app/FIRST_BUILD.md`), charger, **40 GB free storage** (a 30 s scan is about 250 MB, `docs/collection_protocol.md`; a guided scan of 60-90 s is 0.5-0.75 GB), Developer Mode on. In Settings turn **"Save voxel map with the scan" ON** (about 7 MB per scan).
- [ ] Kitchen scale, **0.1 g** resolution, capacity at least 1 kg; the water vessel (below) must fit on it.
- [ ] Water vessel for the displacement: a clear beaker or jug that fits on the scale, wide enough to submerge the largest item with 2 cm of water above it and 2 cm to the wall; room-temperature tap water filled at least 30 minutes before (to lose dissolved air bubbles); **thermometer** (read to 0.5 deg C or better).
- [ ] Holder: thin thread or fishing line (and a stand, tripod clamp or a spoon laid across the rim to hang the thread from), a fork or skewer for items that float; tape for a depth mark; tongs; paper towels.
- [ ] Zip bags (thin, 10-15 cm) or cling film, string to tie the neck: for absorbent, porous or rough food (below).
- [ ] 12 food plates' worth of **plates only**: flat dinner plates, at least 3 different ones (white matte, dark, glossy; `docs/collection_protocol.md`), cleaned between plates; ruler or caliper for the diameter.
- [ ] A plain table with diffuse indoor light (no direct sun, no backlight, no glossy cloth), a small tray for weighing, 15 index cards with the plate ids (P01-P12, E01, E02, C01) written large.
- [ ] The foods (section 1), the calibration object, a printed copy of the three sheets or a laptop open on the CSVs, pens.

## 1. What to bring: 12 pairs of foods and one calibration object

- **At least 8 different foods** over the 24 items, a spread of shapes in the `shape_class` column: **round** (rounded whole items: kiwi, apple, egg, tomato, orange), **pile** (a heap of small pieces touching each other: grapes, blueberries, cherry tomatoes, rice, broccoli florets), **thin** (a flat item: ham or cheese slice, tortilla, pancake, bacon strip), **undercut** (an overhang that hides surface from steep views: mushroom, muffin, cauliflower or broccoli floret, bread roll, chicken drumstick). At least one item of each of the four classes; `other` for the rest.
- **Two different foods per plate** (the matcher joins by name: two items of the same name on a plate is an error), volumes that differ by at least 1.3x (the validator warns otherwise), each item at least 20 mL (about 20 g of a watery food): below that the displacement truth is not scored (pre-registration section 5).
- **Prefer firm, non-soaking, non-compressing foods.** Bread, sponge cake and leafy salad compress when bagged or soak water: avoid them (or measure by seed displacement and write it in `notes`); no soups, sauces, drinks, jelly or translucent items, nothing overhanging the plate edge (`docs/collection_protocol.md`).
- **Fill `food_name` and the accepted `name_aliases` (separated by `;`) before scanning** (e.g. `kiwi` with alias `kiwifruit; kiwi fruit`): the naming score uses them. `kcal_per_100g` from the package label if there is one (optional; without it the kcal table skips the item).
- **Calibration object (plate id C01, one item `C01a`, `kind` = calibration):** rigid, non-porous, convex, 100-300 mL, whose volume you can compute from measured dimensions (a solid rubber or wooden ball, cylinder or cube; not a can: its label volume is the content, not its outside). Measure its dimensions three times with the ruler or caliper, compute the volume, write it into `known_volume_ml`. Its displacement reading must agree within the pre-registered 2 %; if it does not, the displacement procedure itself is in doubt and nothing else in the session can be trusted to 3 %.
- **Pairing and order are drawn, not chosen.** Write the 12 pairs on 12 cards, shuffle, deal them in the order of `session_order` of `plates_template.csv` onto the plate ids; that file also gives, per plate, the slot of the free scan among its four scans (`scan_sequence`, drawn with seed 20261203; reproduce with `python3 -m eval.realsession_sheet order --plates P01,...,P12,E01,E02,C01 --seed 20261203`). Do not reorder.

## 2. Per plate (about 20 minutes; the plates sheet gives the order)

1. [ ] **Weigh** each item alone on the tared tray: `mass_before_g` (0.1 g). Write the food name, shape class, `bagged` (yes / no).
2. [ ] **Plate it** like a meal: both items on the plate centre region, 0-2 cm apart (touching is fine), neither covering nor leaning on the other, nothing else on the plate. Put the **id card** next to the plate and take **two photos** (from above, from 45 deg); put the file name of the better one in `photo_file` of the plates sheet.
3. [ ] **Scans, in the `scan_sequence` order** (e.g. `g1 f g2 g3`). Type the scan name `<plate id in lower case>_<g or f><n>`: `p07_g1`, `p07_g2`, `p07_g3`, `p07_f1` (the folder becomes `20261204_101530_p07_g1`; the validator checks the name against the sheet and against `meta.json`). Wait for tracking `normal` and the "ready" gate before pressing record; **re-lift the phone between repeats** (lower it, step away, pick it up again; start from a different azimuth each time).
   - **Guided scan** (switch on **Guided**): distance 25-35 cm. First one full orbit at about 45-70 deg elevation (about 20-40 s). Then **lower the phone to about 20 deg above the plate** (about 12 cm up at 33 cm from the plate centre: 0.34 m x sin 20 deg) and go **once all the way round** at 0.30-0.38 m, slowly, keeping the whole plate in view. Follow the line on the screen. **Stop when it says "Surface covered. You can stop."** If it has not appeared after **90 seconds**, stop anyway (`stop_reason` = `timeout`); if you stop earlier for any other reason, `user`. Never keep scanning after it appeared "to be safe": the stop rule is part of what is tested.
   - **Free scan** (switch on **Free scan**; the screen shows nothing but a small "free scan" tag): the **steep orbit only**, exactly like the earlier scans: one full circle at 45-70 deg, 25-35 cm, 20-40 s, no low ring. Ignore the screen. Stop it yourself.
   - After **every** scan: add its row to `scans_template.csv` (copy as `scans.csv`): `scan_folder` (as the app's scan list shows it), `plate_id`, `mode`, `repeat` (guided 1-3 in the order scanned, free 1), `stop_reason` (`covered` / `timeout` / `user` / `free`), `scan_valid` (yes / no), `invalid_reason`, notes.
4. [ ] **Re-weigh** each item with the tongs right after the last scan: `mass_after_g`.
5. [ ] **Displacement, 3 readings per item** (section 3), then fill the item rows (`water_temp_c`, `disp_1_g`-`disp_3_g`, `holder_blank_g`).
6. [ ] Read the row back once: units in the column names, `.` as decimal mark, no unit text in a cell. Then the next plate.

**Controls and calibration:** E01 and E02 are the **empty plate** on the table (one guided scan: steep orbit then the low ring, stop at "Surface covered" or 90 s; one free scan), no items, no sheet row beyond the scans. C01 is the calibration object alone on a plate, scanned like a food plate (3 guided + 1 free), displaced like an item.

## 3. Water displacement by the scale (Archimedes), 3 readings per item

The scale rises by the mass of the water the item pushes aside; volume = (reading - holder blank) / density of water at the recorded temperature (the validator applies the CIPM-2001 formula, `realsession_sheet.water_density_g_ml`). A reading of +-1 mL is 1.1 % of a 90 mL kiwi and 0.4 % of a 252 mL sweet potato (`docs/REAL_CHECK.md` section 6); for small items the 0.1 g balance is what keeps the truth better than the claim, so use this method for **every** item.

1. Vessel with water on the scale, **tare (0.0 g)**. Read the water temperature: `water_temp_c` (once per plate is enough unless the room changes).
2. **Holder blank:** hang the empty holder (thread, or the bag with its string, or the fork) so that it dips to a **tape mark at the depth the item will have** (mark on the thread at the water surface when the item is fully submerged). Read the rise: `holder_blank_g` (0 if you use nothing but a thread that does not change the reading). Tare again.
3. **Item:** attach it (bagged or not), lower it **slowly** until it is fully submerged and the mark is at the surface; it must touch neither wall nor bottom and carry **no bubbles** (tap or stir them off). Read once the number is steady (about 3 s): `disp_1_g`. Lift it out, wait for the water to settle, **tare** (the scale must read 0.0 g; drips make it drift), repeat for `disp_2_g` and `disp_3_g`. A floating item is held under with the fork at the marked depth (the fork is the holder blank).
4. **Agreement rule (pre-registered):** the three volumes must lie within max(1 mL, 2 % of their mean). If they do not, look for bubbles, a leaking bag or a touching wall, fix it, take **three new readings and record those** (one re-read only; if the new three still disagree the item is not scored for volume), and write `re-read` in `notes`. Never record a subset of the readings you took.
5. **Absorbent, porous or rough food** (mushroom, cauliflower, bread roll, a pile of rice): **bag it.** Use a thin zip bag, let the air out **without squeezing the food**, twist and tie the neck with the thread **above** the waterline; for a pile put all the pieces in one bag, touching, air pressed out by hand (the reading is then the solid volume; the pipeline's pile volume may include the gaps between the pieces, which is why piles are reported as their own stratum). Blank = an empty bag tied the same way, same depth. If water gets into the bag the item is invalid for volume (`notes`: `bag leak`). Non-absorbent smooth food (kiwi, egg, apple, tomato) goes in unbagged; set `bagged` accordingly.
6. Rinse nothing between readings; change the water if it turns cloudy or warms by more than 2 deg C.

## 4. What to write down (all of it, at the time)

| where | what |
|---|---|
| `sheet_template.csv` (copy as `items.csv`), one row per item | plate id, item id (P07a, P07b), kind, food name, aliases, shape class, bagged, mass before and after (g), three displacement readings (g), holder blank (g), water temperature (deg C), known volume (calibration only), kcal per 100 g (optional), notes (re-read, bag leak, anything odd) |
| `scans_template.csv` (copy as `scans.csv`), one row per scan | folder, plate id, mode (guided / free), repeat, stop reason, valid, invalid reason, notes |
| `plates_template.csv` (copy as `plates.csv`) | plate type and diameter (cm), photo file, notes; session order and scan sequence are prefilled |
| session notes (first line of `notes` of the first item row) | date, room light, table, phone model, the commit of the capture-app copy (`git rev-parse --short HEAD` in the worktree when you copied it), anything that changed during the day |
| photos | one per plate next to its id card (2 views), one of each filled sheet at the end |

Keep the originals; do not correct a number later except for a typo you can show (photo of the sheet or scale).

## 5. What invalidates a scan or an item (rules fixed before the session)

A **scan** is `scan_valid = no` (reason in the sheet) if: the plate or an item was moved, bumped or touched during it; a hand, arm or shadow covered the food for a stretch; the light changed visibly; the phone was covered or dropped; the wrong plate or the wrong mode was on the screen. The validator marks a scan invalid on its own if `meta.json` records a tracking failure (the runaway stop), fewer than 96 saved frames, or no `savedFrames`; it reports an **error** if the sheet's mode differs from `meta.json` `guideMode`. A guided scan that ended on the 90 s cap or that you stopped early is **valid** (it is recorded as `timeout` / `user`). Nothing is ever excluded because of its error or its coverage percentage.

An **item** is not scored for volume if: a displacement reading is missing, the three readings disagree after the re-read, the temperature is missing, a bag leaked, or the volume is under 20 mL. It is not scored for mass or kcal if its mass changed by more than 3 % between the weighings (evaporation, crumbs, juice).

## 6. Time (an estimate, not a measurement)

About **5-6 hours** with setup, in two sittings is fine (after plate 7 pull the scans off the phone and delete them in the app, `capture-app/FIRST_BUILD.md` step 5). Per plate: weighing and plating 4 min, photos 1 min, 4 scans with re-lifts about 10 min (a guided scan 1-1.5 min), re-weigh 1 min, displacement of two items about 8 min, writing 2 min: about 25 minutes, 12 plates about 5 hours; plus about 15 minutes each for the two controls and the calibration object, 30 minutes of setup, 20 minutes of transfer. (`docs/REAL_CHECK.md` section 6 planned about 3 hours for 36 scans; this session has 56.) Order, expected data volume: 56 scans (41 guided, 15 free), about 25-35 GB.

## 7. After the session (on the Linux machine)

1. Scans to the Linux machine: `capture-app/FIRST_BUILD.md` steps 5-6 (folder layout: `data/scans/<yyyyMMdd_HHmmss>_<name>/{meta.json, frames.jsonl, rgb/, depth/, smooth_depth/, conf/, coverage_voxels.bin}`).
2. `cd pipeline && python3 -m eval.realsession_sheet validate --items ../data/real_session/items.csv --scans ../data/real_session/scans.csv --plates ../data/real_session/plates.csv --scans-root /home/nate/Thesis/data/scans --out /tmp/validated.json` and fix every **error** (warnings are listed in the report; do not "fix" a reading to silence one).
3. Run FROZEN-1 on the valid scans (`docs/FROZEN_CONFIG.md`, `pipeline/eval/frozen_run.py`, track MAIN/frozen), then `python3 -m eval.realsession_score score --items ... --scans ... --plates ... --scans-root ... --results <runner output> --out ../results/realsession/session1`. Do not look at the tables before the validator reports no errors.
