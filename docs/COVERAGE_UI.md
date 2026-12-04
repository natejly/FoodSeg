# Live scan-coverage guide (track `covui`)

Status 2026-12-03 (updated by track MAIN/realkit, section 9: label "surface covered", per-item rule, constants provenance, free-scan switch, static review).
**Written without Xcode.** The platform-independent coverage core is built, unit-tested and benchmarked on Linux
(section 5). The Apple-side glue (ARKit frame -> core, overlay, SwiftUI controls) is **not compiled and has never run**: it was only
syntax-checked (`swiftc -parse`) and type-checked against hand-written stubs of the few Apple APIs it touches (section 6). Do not read
anything here as "the app builds" or "the app works on a phone".

Owner brief: "similar to how fingerprint scanning goes: we make sure we have a certain point-cloud density, and in the app show green to
red of point density during the scanning", "we will have the user scan until we have a complete mesh", "user effort doesn't matter".
The dominant remaining volume error is surface the cameras never saw (the lower sides / undercut of rounded foods), because users scan
from steep angles; the guide's point is to make the user also scan from low angles, and to say so when they have not.

## 1. What it does (rear LiDAR mode)

While a rear-LiDAR scan records, every saved frame (same buffers the recorder already copied; nothing recorded changes) is also fed to a
coverage engine on its own serial queue:

1. depth map (confidence >= 2, range 0.15-0.8 m, every 2nd pixel) -> world points -> sparse voxel map (4 mm voxels, cap 400k) inside a
   vertical **ROI cylinder** (radius 0.20 m) around the plate. Per voxel: observation count (saturating at 255) and a 24-bit mask of
   viewing-direction bins (8 azimuth x 3 elevation bands, elevation of the camera as seen from the voxel: below 30 deg / 30-55 / above 55).
2. At about 4 Hz an analysis pass finds the **table plane** (lowest dense height layer of ROI voxels), the **food** voxels (lower face
   more than 6 mm above the table, plate surface excluded, see 3.5), scores them, tests the **blind-spot sectors**, and builds the overlay
   (<= 60k coloured points), the completion percentage, the ring and one guidance line.
3. The overlay is an `SCNNode` point cloud in the `ARSCNView` scene (ARKit world coordinates), coloured red (not enough) -> yellow ->
   green (enough). A ring of 8 sector segments around the "surface covered" percentage shows, per side of the plate, whether the food there has
   been seen from the **low** elevation band. When the threshold is crossed: haptic + system sound once, green border, "Surface covered. You can
   stop." (the word "complete" is not used anywhere on screen: docs/BAYES_FUSION.md section 3 says no stop rule was validated against the unseen
   volume). The user can stop earlier; the stop button carries the live percentage ("NN% covered").
4. At stop, a summary (config used, completion, per-sector flags, histograms, cap flag, seconds) is added to `meta.json` under the new key
   `"coverage"`; an optional voxel dump (Settings, off by default) goes to `coverage_voxels.bin`. None of the recorded frames change.
   Three modes (switch on the scan screen, rear LiDAR, latched when the recording starts, written to `meta.json` as top-level `guideMode`):
   **Guided** (default: the above), **Free scan** (the guide is hidden: no overlay, ring, percentage, guidance line, haptic or sound, only a small
   "free scan" tag by the stop button; the engine still runs silently with the same cadence, so `meta.json` carries the `coverage` summary the
   guide would have shown; the recording itself is unchanged: this is the unguided baseline scan of docs/REAL_SESSION.md), **Off** (no coverage
   code runs and no `coverage` key; only `guideMode: "off"` is added to `meta.json`). Front TrueDepth scans carry no `guideMode`.
Every rear-LiDAR scan of this build also gets `"scanMode": "plated"` (additive): `foodscan.main` reads that key to switch the plated-meal stack on
(`is_plated_scan`; the thesis scope is plates), which the capture app did not write before.

Front TrueDepth mode (and the legacy ARKit face-tracking path): **not implemented** (no poses on device, so a world map is impossible).

## 2. Code map

| path | what | compiled where |
|---|---|---|
| `capture-app/Sources/Coverage/CoverageConfig.swift` | every constant, one struct | app + Linux package |
| `.../CoverageMath.swift` | tiny vector type, angle / bin conventions, voxel key, direction bits | app + Linux |
| `.../VoxelTable.swift` | capped open-addressing voxel hash | app + Linux |
| `.../CoverageEngine.swift` | frame input type, depth -> voxels, ROI centre, re-centre | app + Linux |
| `.../CoverageAnalysis.swift` | table plane, dish slab, food, score, sectors, completion, overlay arrays | app + Linux |
| `.../CoverageGuidance.swift`, `CoverageColor.swift` | guidance line, score -> colour | app + Linux |
| `.../CoverageGuideMode.swift` | guided / free / off, storage key `coverageMode`, flags (`runsEngine`, `showsGuide`) | app + Linux |
| `.../CoverageSummary.swift` | `meta.json` summary type, voxel dump encode / decode / restore | app + Linux |
| `capture-app/Sources/CoverageUI/CoverageController.swift` | Apple glue: queue, busy flag, SCNGeometry, haptic | app only (unverified) |
| `capture-app/Sources/CoverageUI/CoverageViews.swift` | SwiftUI: ring, HUD, stop badge, toggle, settings rows | app only (unverified) |
| `capture-app/CoverageCore/` | SwiftPM package for Linux: `Sources/CoverageCore` is a **symlink** to `../../Sources/Coverage` (the same files), tests in `Tests/CoverageCoreTests` | Linux / macOS |
| `pipeline/eval/coverage_reader.py`, `pipeline/tests/test_coverage_reader.py` (+ `fixtures/coverage/`) | Python reader of the summary and the voxel dump, tested on files written by the Swift core | CPU |

Edits to existing files (all additive, see `git show`): `ScanRecorder.swift` (a `coverage` property, `begin(mode:)` at record start,
`noteTracking`, `ingest` next to the preview hand-off, `finish` in `stopRecording` with the old path kept verbatim for the off case, the mode
latched into the `FrameWriter`), `FrameWriter.swift` (optional `guideMode` and `coverage` fields of `ScanMeta`, optional parameter of `finish`; if
the JSON encoder throws, e.g. on a NaN in the summary, `meta.json` is written again without `coverage` so that `finishedAt` / `savedFrames` are
never lost), `ContentView.swift` (overlay parameter of `ARPreview`, HUD, mode row, stop badge, settings section). `project.yml` and `project.pbxproj` are untouched: **run
`xcodegen generate` on the Mac** (the new folders are under `Sources/`, which `project.yml` lists as a directory).

## 3. Design and the exact formulas

### 3.1 Frames in, world frame, conventions
ARKit world with `worldAlignment = .gravity` (+Y up), camera looks along -Z, `transform` camera-to-world, `sceneDepth` is planar depth,
intrinsics of the full-resolution colour image scaled to the depth map (`PointCloud.add` does the same). Input per frame
(`CoverageFrame`): depth floats, confidence bytes, scaled intrinsics, 4x4 transform, tracking flag. Pixel step 2, depth in [0.15, 0.8] m,
confidence >= `minConfidence`. A point enters the map only inside the cylinder (horizontal distance to the ROI centre <= 0.20 m) and
inside a generous height band around the centre height (so an early wrong table estimate can never reject real table points).

### 3.2 ROI centre, table plane
* Centre: when the scan starts, the world point at the median depth of the 33 x 33 central window (>= 30 valid pixels). **Re-centre**
  (button): the optical-axis ray hit on the known table plane (camera looking down by more than 6 deg, hit within working range), else the
  median-depth point again; voxels outside the new cylinder are dropped.
* Table plane: histogram of the voxel height layers (4 mm) over the insertion band (voxels with >= 2 observations); the table is the
  **lowest** layer window (2 layers) holding at least max(100, 3 % of the counted voxels) voxels, refined to the weighted mean of the peak layer
  +-1. Re-estimated every analysis; the previous estimate is kept if no layer is dense enough yet. Voxels more than 10 mm below the plane or
  more than 0.15 m above it are ignored (counted as `ignoredVoxelCount`).

### 3.3 Per-voxel score (declared)
`score = min(1, count / fullCount, distinctDirectionBins / fullBins)`, defaults fullCount 10, fullBins 3. The weaker of the two criteria,
so a voxel is not green until it has both the points and the viewing directions; full (green) iff count >= 10 and >= 3 distinct bins.
Colour: hue from red (0) through yellow (0.5) to green (1), linear (`CovColor`). Voxels seen once are never counted or drawn; voxels seen
fewer than `fullCount` times without at least 2 occupied face neighbours are isolated depth flying pixels and are neither counted nor drawn
(reported as `tentative` / `unsupported`). A voxel next to a full voxel counts as covered (`dilateFull`): depth noise spreads a real surface
over one or two extra voxel layers whose counts stay low however long the scan, and without this the share could not reach 95 % (found
with the synthetic scenes, section 5).

### 3.4 Blind-spot signal, completion, completion event
* Sectors: 8 azimuth bins of the voxel position about the **sector origin** (centroid of the food voxels; the ROI centre until 200 food
  voxels exist). Sector occupied iff >= 40 food voxels.
* A food voxel is **low-seen** iff it has a band-0 observation whose view azimuth bin is within 1 bin of its own sector (the camera was
  on that side of the food). Sector `lowShare` = low-seen food voxels / food voxels; the sector is low-seen iff `lowShare >= 0.5`
  (`lowShareFull`). A food voxel in a sector that is not low-seen is **drawn no greener than yellow** whatever its density; this is what
  makes a steep-only scan look unfinished although its point density is high.
* `completion = densityFactor x sectorShare x ringShare x evidence` with `densityFactor` = the covered share of the WORST ITEM (`minItemShare`;
  items = the 26-connected components of the food voxels with at least `minItemVoxels` = 40 voxels, so a speck is not an item; the pooled
  `densityShare` = covered / all food voxels is still reported and is the fallback when no component is large enough; `itemwiseCompletion =
  false` restores the pooled share), `sectorShare` = mean over occupied sectors of `min(1, lowShare / lowShareFull)`, `ringShare` = share of
  the 8 camera azimuth bins (about the ROI centre) from which >= 3 frames were taken (the camera must be >= 0.10 m from the centre axis),
  `evidence = min(1, foodVoxels / 300)`. Why per item: docs/LOW_RING.md states the stop criterion per item ("item coverage of the seeable
  surface >= 0.95") and docs/BAYES_FUSION.md says "plate completion = every item"; a pooled share can read 95 % while one small item is at 60 %.
  The plate rim (if not removed as the dish slab) is one more component, a large one that the low ring covers easily.
* **Surface covered** (the state called `isComplete` in the code, the word "complete" is never shown) iff completion >= 95 % (93 % once it
  has been reached: hysteresis) AND every occupied sector is low-seen AND the ring is fully visited AND the table plane is known AND >= 300
  food voxels. The event fires once (haptic, sound, border); the scan is not stopped. It is NOT a claim that the scan is complete or accurate:
  with the density display green, 28 of 51 odd-scene items still carried more than 1 % of V_gt of unseen empty volume (docs/BAYES_FUSION.md section 3).

### 3.5 Known simplifications you should know about
* **The plate surface is flat and huge.** With "food = more than 6 mm above the table" it would be 80-90 % of the food voxels and dominate
  both the density share and the sector low shares (measured on the synthetic plate: low share 0.43 for plate-top voxels against 0.85 for the
  food items). The dominant flat horizontal surface above the table (one height layer +-1 holding >= 20 % of the counted voxels above the
  table) is therefore treated as the dish slab and excluded (not counted, not drawn; `dishHeightM` in the summary). A bowl has no flat
  layer, so nothing is excluded. This goes beyond the brief; `dishSlabShare = 0` restores the literal definition.
* Sector geometry is by voxel **position** about the food centroid, not by surface normal: the inner face of an off-centre item is in a sector
  whose aligned cameras cannot see it. The share thresholds absorb this (plate scene, section 5); calibrate on real scans.
* Direction-diversity needs 3 bins; undercut voxels near the contact line are visible only inside a narrow azimuth window and may never
  reach 3 bins. The summary carries `binsHistogram` so this can be measured on the first real scans.
* ROI centre is a median-depth point (up to a few cm off the plate centre); the ROI radius of 0.20 m absorbs that for plates up to
  about 26 cm; Re-centre exists for the rest. Pose drift over very long scans smears voxels (not modelled).
* Red / green is not colour-blind safe (the sector segments also differ by being grey when unoccupied; no pattern coding yet).

### 3.6 Guidance (one line, first match wins)
ARKit tracking limited -> "Hold steady"; no centre yet -> "Point the camera at the plate"; voxel cap hit -> "Map full: stop to save the scan";
median central range > 0.45 m -> "Move closer", < 0.20 m -> "Move back"; covered -> "Surface covered. You can stop."; no table yet ->
"Keep scanning slowly around the plate"; some occupied sector not low-seen -> the **nearest** such sector (least walking) as
"Lower the phone and scan the left / right / far side" (or "...this side") **followed by the tall-object hint "Keep cups, glasses, bottles and shakers 50 cm from the plate."** (track MAIN/realready, 2026-12-04: the only guidance line that carries it, `CoverageGuidanceBuilder.lowBandHint`; simulation-based, `docs/REAL_SESSION.md` section 2 and `docs/VAL_CAPTURE.md` section 5), or "Keep the phone low and scan ..." when the camera is already
below 30 deg; camera ring not fully visited -> "Keep going around to the left / right"; else the occupied sector with the lowest full share:
"Scan the left side slowly to fill the red areas". Left / right is relative to the user's current position around the plate (unit-tested
against real camera matrices: increasing azimuth = the viewer's left). The ring is drawn like a top view with the user at the bottom.

### 3.7 Threading, drop policy, rate
`CoverageController.ingest` runs on the ARSession delegate thread (main, like the rest of `ScanRecorder`): it checks a busy flag and hands
the already-copied `Data` buffers to a serial utility queue; a frame arriving while the queue is busy is dropped and counted
(`framesDropped`). Frame processing, analysis and `SCNGeometry` building are on that queue only. Analysis runs at most every
max(0.25 s, 4 x its own duration). Only frames the recorder saves (every 4th ARFrame, tracking normal, writer not behind) are fed, so the
map reflects exactly what the offline pipeline will receive.

## 4. Configuration table and where every constant comes from

All in `CoverageConfig` (`Sources/Coverage/CoverageConfig.swift`, each constant carries its source in a comment); the whole struct is written into
every summary. **PROVISIONAL.** Source tags: **B-prov** = `docs/BAYES_FUSION.md` Amendment 5 "App constants" table (provisional, what the core was
first written from), **B-final** = the "App constants (final after the DEV check ...)" table of the same file (section 3; the stop value is not
validated there either), **L** = `docs/LOW_RING.md`, **O** = owner brief, **D** = chosen here with no calibration source. The pinned values are
asserted by `ReconcileTests.testConfigDefaultsMatchDocumentedConstants`: change a default and the test, and this table, together.

**Reconciliation rule (MAIN/realkit, 2026-12-03): a value changes only when BOTH documents agree on a different value.** Result: no number changed.

| constant | value used | B-prov | B-final | L | decision |
|---|---|---|---|---|---|
| `voxelSize` | 4 mm | 4 mm | 4 mm | - | agree, kept |
| `minConfidence` | 2 (high) | >= 2 | >= 2 | - | agree, kept (the owner brief said medium: counting medium would overstate what the offline fusion, min_conf 2, can use) |
| `minRange` / `maxRange` | 0.15 / 0.80 m | 0.15-0.8 m | 0.15-0.8 m | - | agree, kept |
| `azimuthBins` | 8 | 8 | 8 | - | agree, kept |
| `lowElevationDeg` / `highElevationDeg` | 30 / 55 deg | < 30, 30-55, >= 55 | same | the low ring is about 8 frames at 20 deg elevation (T2; 30 deg was the sensitivity arm T3) | agree: a 20 deg frame is band 0, kept |
| `fullCount` | 10 | 10 | **20** | - | the documents differ and L is silent: not changed. Record the voxel dump and re-score offline with `voxel_scores(full_count=20)` |
| `fullBins` | 3 | 3 | not required (rule (b) = (a)); "if used >= 3" | - | not changed (B-final's "if used" value equals it) |
| `completionThreshold` | 95 % | 95 % | **50 %** of an item's blocks green (count >= 20) | item coverage of the seeable surface >= 0.95 is a usable stop criterion | L and B-prov agree with 0.95, B-final differs, and the metrics differ (B-final: green blocks at count >= 20; L: observed at least once): kept at 0.95 (stricter than B-final, in line with "user effort is free") |
| item rule | per item (`itemwiseCompletion` = true) | pooled | "plate completion = every item complete" | item coverage per item | **both documents agree on per item**: implemented (the first version was pooled over all food) |
| `minItemVoxels` | 40 | - | - | - | D (the same floor as `minSectorVoxels`): below it a component is a speck, not an item |
| label | "surface covered" | "complete" | "covered", not "complete" (no validated stop) | - | B-final: all on-screen wording changed (guidance line, ring caption, stop badge, settings) |
| sector (low-band) check, `lowShareFull` 0.50, `minSectorVoxels` 40, `lowAlignTolBins` 1 | on | - | density alone is not a stop signal | the low ring removes the blind spot (hidden + far at NP 9.6 -> 4.7 % of V_true) | qualitatively required by both; the numbers are D (0.5 sits between the 0.2-0.3 a mid-elevation-only scan reaches and the 0.8-0.95 a low ring reaches in the synthetic scenes) |

Constants no document speaks about:

| constant | default | source | meaning |
|---|---|---|---|
| `maxVoxels` | 400 000 | O | hard cap (13 B per voxel + 4 B per hash slot of 2^20 slots, about 9.4 MB) |
| `pixelStep` | 2 | O | depth pixel subsampling |
| `roiRadius` / `roiHeight` | 0.20 / 0.15 m | O | cylinder around the plate, height above the table |
| `insertBelowCentre` / `insertAboveCentre` | 0.15 / 0.30 m | D | insertion band around the centre height |
| `centreWindowHalf`, `minCentrePixels` | 16, 30 | D | 33 x 33 window for the centre / median range |
| `tableLayerBins`, `tableMinVoxels`, `tableMinShare`, `tableBelowMargin` | 2, 100, 3 %, 10 mm | D | table plane |
| `foodMinHeight` | 6 mm | O | food = voxel lower face this far above the table |
| `dishSlabShare`, `dishSlabHalfLayers` | 20 %, 1 | D | plate-surface exclusion (3.5) |
| `minVoxelObservations`, `minNeighbours`, `dilateFull` | 2, 2, true | D | flying-pixel / noise-layer handling (3.3) |
| `completionHysteresis` | 2 points | D | stay "covered" until the percentage drops below 93 % |
| `minFoodVoxels`, `minFramesPerCameraBin`, `ringMinDistance` | 300, 3, 0.10 m | D | evidence and ring guards |
| `moveCloserRange` / `moveBackRange` | 0.45 / 0.20 m | O / D | guidance. L's low-ring camera distance 0.30-0.38 m from the dish centre lies inside this window (asserted in the tests) |
| `sameSideDeg`, `farSideDeg`, `guidanceTargetHeight` | 30, 120 deg, 3 cm | D | direction words |
| `unseenLowDisplayCap` | 0.5 | D | display cap for food voxels in sectors not yet low-seen |
| `overlayMaxVoxels`, `overlayHz` | 60 000, 4 Hz | O | overlay size and rate |
| `dumpVoxels` | false | O | voxel dump next to meta.json (set from the Settings switch) |

Where calibrated values will come from: `fullCount`, `fullBins`, `completionThreshold`, `voxelSize`, `minConfidence` from the bayesfuse C3.3 / C3.4
selection and, now, from the real session (the summary records `countHistogram`, `binsHistogram`, per-sector `lowShare`, per-item shares,
`tentative` / `unsupported` counts, the table and dish heights, `framesDropped`, and the optional voxel dump, so the thresholds can be fitted against
the displacement-volume error of docs/REAL_SESSION.md without re-scanning).

## 5. What was verified on Linux (and what that does not prove)

Toolchain `/home/nate/swift-toolchain` (Swift 6.0.3, language mode 5), package `capture-app/CoverageCore`, `swift test`. Release
numbers: `swift test -c release -Xswiftc -enable-testing --scratch-path /tmp/... -j 2` under `nice -n 15`. The scenes are ray-cast
(`Tests/CoverageCoreTests/SyntheticScene.swift`): table + 45 mm sphere ("bun", real undercut below the equator) or a 24 cm plate
with a sphere and a box, 256 x 192 depth, hand-held jitter, the sensor model below, camera orbits at 0.35 m.

Sensor model (assumptions, not measurements): depth noise sigma 1.5 mm; 1.5 % dropout; low-confidence probability by incidence angle
anchored on the `iphone_v2` numbers quoted in `docs/LOW_RING.md` (2 % at <= 45 deg, 8 % at 70 deg, extended to 20 % at 88 deg); flying
pixels at depth discontinuities (25 % of edge pixels, bridging depth) of which 80 % are flagged low confidence, plus 0.02 % uniform random
outliers. **Real LiDAR may behave differently; the numbers below are a logic check, not a calibration.**

### 5.1 Result: 29 tests, 0 failures (release about 63 s; `results/realready/coverage_core_tests.txt`, the 28 of `results/realkit/coverage_core_tests.txt` plus the tall-object hint test; the first 22 tests took 57 s release, 526 s debug)

`CoreUnitTests` 9 (score formula, colour map, direction bits against known camera elevation / azimuth incl. the 29/31 and 54/56 deg band
edges, handedness against real camera matrices, voxel table cap / saturation / rebuild, frame input scaling, config, guidance for
locating / hold steady / move closer / move back), `ScenarioTests` 9, `SerializationTests` 3, `PerformanceTests` 1, and, added by MAIN/realkit, `ReconcileTests` 6 (the documented constants pinned, the wording never says "complete", guide-mode flags and storage values, the summary carries `guideMode` and the item shares, the per-item rule on hand-built voxel maps: the worst item decides, a speck is not an item). The scenario tests are
the evidence for the blind-spot behaviour. Table (default sensor model unless "noise-free"; every scan is full 360 degree rings at 0.35 m
unless an arc is stated; "steep" rings 58 / 66 / 75 deg, "low" rings 14 / 20 / 26 deg, ~270 frames per pass; GT = fraction of the true lower
hemisphere surface that has an observed voxel within one voxel, only measured for the noise-free runs):

| scan (synthetic) | density share | sectors low-seen | completion | surface covered | GT lower hemisphere seen | guidance at the end |
|---|---|---|---|---|---|---|
| bun, steep only (2 passes) | 93 % | 0 / 8 | 0 % | no | 0.62 (noise-free) | Lower the phone and scan this side |
| bun, mid only 36-50 deg | 97 % | 0 / 8 | 55 % | no | - | Lower the phone and scan this side |
| bun, steep + low | 99 % | 8 / 8 | 98.9 % | **yes** | 1.00 (noise-free) | Surface covered. You can stop. |
| bun, low only (noise-free) | 100 % | 8 / 8 | 100 % | yes | 1.00 | Surface covered. |
| bun, steep + low arc 0-200 deg | 97 % | 7 / 8 | 85 % | no | - | Keep the phone low and scan the left side (geometry-checked: left) |
| bun, steep + low arc 0-110 deg | 96 % | 5 / 8 | 60 % | no | - | Keep the phone low and scan the left side (geometry-checked: left) |
| bun, low arc 0-120 deg only (no steep) | 73 % | 5 / 8, ring 3 of 8 bins | 17 % | no | - | Keep the phone low and scan the left side |
| plate + bun + box, steep only | 95 % | 0 / 8 | 0 % | no | - | Lower the phone and scan this side |
| plate + bun + box, steep + low | 98.5 % | 8 / 8 (low shares 0.77-0.90) | 98.5 % | **yes** | - | Surface covered. |

Per-item rule (new in this version; the rows above are the first version's pooled density, `densityShare`): on the same scenes the minimum item share
is 100 % (bun), and on "plate + bun + box, steep + low" the two items are covered 99.1 % (3 799 voxels) and 96.8 % (531 voxels), pooled 98.5 %, completion 96.8 %
(`results/realkit/coverage_core_tests.txt`); the steep-only plate scan has 3 items with a minimum share of 82.7 %.

Also asserted: the steep-only overlay contains no green voxel (all <= yellow) although the density share is 93 %; at completion more than
80 % of the overlay is green; the table plane is found within 3-4 mm of y = 0 (not at the 18 mm plate surface); the guidance target is the
nearest missing sector in angle and its left / right word matches the geometry computed from the real camera matrix of the last frame; a
distractor sphere 0.32 m away is not stored (farthest stored voxel 0.203 m from the centre for a radius of 0.200 m) and a ball floating above
the ROI height is ignored; with `maxVoxels = 2500` the map holds exactly 2500 voxels through two more rings, `capHit` is set, guidance says
"Map full", and the summary says so; re-centre moves the ROI to the table-plane hit within 1 cm and drops the voxels outside (22 341 -> 16 410).
The point of the first two rows: **the point density of a steep-only scan looks excellent (93-97 % of food voxels at full score) while 38 % of
the true lower hemisphere was never seen**; only the sector signal (0 / 8) and the percentage (0 %) reveal it.

Things the scenario work changed in the design (each is a switch in the config, section 8): a depth-noise tail layer of the flat table
leaked into the "food" class until food was defined by the voxel's lower face; the noise-broadened surface shell left 20 % or more of the food
voxels below count 10 however long the scan ran (density share 35 % after 1 600 frames) until neighbours of full voxels counted as covered; the huge plate surface diluted the
sector low shares to 0.52-0.65 until it was excluded as the dish slab (0.77-0.90 after); an early version with only the sector rule could
show 100 % on a tiny map, hence the evidence and ring factors.

### 5.2 Cost of the core logic (this machine, not a phone)

Release build, one thread of a loaded x86-64 Linux server (load average 3-7), 256 x 192 depth maps, pixel step 2 (about 6 400 accepted
samples per frame), numbers printed by `PerformanceTests`:

| operation | measured | stated budget |
|---|---|---|
| `process(frame)`, growing map to 29k voxels (534 frames) | median 0.48 ms, mean 0.46, p95 0.56, max 0.94 | <= 10 ms median (15 fps = 66 ms between recorded frames) |
| `process(frame)` on the mature 29k-voxel map | median 0.53 ms, p95 0.56 | <= 10 ms |
| `analyze()` at 29k voxels (table, food, items, sectors, guidance) | median 2.7 ms; with overlay 2.8 ms (1.0 / 1.2 ms before the per-item pass) | <= 100 ms (4 Hz) |
| `analyze()` at the 400k cap (worst case, random map) | median 184 ms; with the 60k-point overlay 188 ms (26 / 30 ms before the per-item pass: 13 hash lookups per food voxel) | <= 600 ms; the app spaces analyses >= 4 x their duration |
| voxel dump of 400k voxels | 6.8 MB in 101 ms | - |
| memory | 400k voxels x 13 B + 1M hash slots x 4 B = about 9.4 MB, plus per-analysis temporaries (3 byte arrays of N) | - |

The budget asserts run in release builds only. A phone core will be slower than this one by an unknown factor (not measured); the headroom is
about 20x on `process`, 36x on `analyze` at a typical 29k-voxel plate map and 3x at the 400k cap of a random worst-case map (numbers: `results/realkit/coverage_core_tests.txt`); at the cap the app analyses every 4 x 0.2 s or so.

### 5.3 What the Linux run does not prove
Everything above rests on my sensor model and on synthetic geometry (a sphere, a cylinder, a box). It shows the logic does what the design
says, that steep-only is flagged and low coverage completes in a controlled setting, and that cost is small. It does not show that the
thresholds are right for real LiDAR (noise, flying pixels, confidence at grazing angles, pose drift, real plates and foods), that the
colours / overlay look right, or that anything Apple-side works.


## 6. Unverified Apple API use (check first on the Mac)

Still **never compiled** on an Apple toolchain. Verified here only by `swiftc -parse` of every edited / new file, and by `swiftc -typecheck` of
the core + `CoverageController.swift` against hand-written stubs of SceneKit / UIKit / Combine / AudioToolbox and a `FrameRecord` stub (stubs written
from memory: they prove my code is internally consistent, not that it matches the SDK). The SwiftUI views, `ScanRecorder.swift`, `ContentView.swift`
and `FrameWriter.swift` were parse-checked only.

### 6.0 Static review (MAIN/realkit, 2026-12-03)
Read: every Apple-facing line of `CoverageController.swift` and `CoverageViews.swift`, the edits of `ScanRecorder.swift`, `ContentView.swift`,
`FrameWriter.swift`, `project.yml`, `Sources/Info.plist`; each API call compared with the same call in code that has run on a device
(`PointCloud.geometry()`, `CloudView`, the `ScanRecorder` frame path, `FrontScanRecorder` for `AudioServicesPlaySystemSound`).

*Fixed (sure):*
* `ContentView.swift:417-419`: `view.scene.rootNode` would not compile if `ARSCNView.scene` is Optional on the SDK (the existing `SCNView` code in `PointCloud.swift`
  uses `view.scene?`); now `let scene: SCNScene = view.scene ?? SCNScene()` (compiles either way, only a warning if the property is non-optional).
* `FrameWriter.swift:142-150`: `try? writeMeta()` swallowed a `JSONEncoder` failure (a NaN or infinity anywhere in the coverage summary), which would have left
  the first, unfinished `meta.json` (no `finishedAt`, no `savedFrames`) on disk; now the meta is written again without `coverage`.
* `CoverageController.swift`: a free scan builds no overlay and publishes nothing (`guideVisible`); `noteTracking` shows "Hold steady" only when the guide is visible.

*Checked, no change needed:* `Info.plist` / `project.yml` (no new permission: haptics, `AudioServicesPlaySystemSound` and ARKit depth need no key; the camera
description exists; `sources: - Sources` picks up `Sources/Coverage` and `Sources/CoverageUI`; the SwiftPM test package sits outside `Sources/`; no resources;
deployment target 17.0 covers every SwiftUI call used); threading (`begin` / `ingest` / `noteTracking` / `finish` run on the ARSession delegate = main queue because
`session.delegateQueue` is never set; `@Published` values are only set on main, from `DispatchQueue.main.async`; the engine is touched on the coverage queue only; file
writes go through `writeQueue` after the frames already queued); `CoverageFrame(...)` arguments match `FrameRecord`'s fields and types; `PixelBufferCopy` returns tightly
packed `Data`; `ScanMeta` memberwise-init argument order. The committed `FoodScan.xcodeproj/project.pbxproj` does **not** list the new files: `scripts/build_mac.sh`
runs `xcodegen generate` and then greps the project for them.

### 6.1 Check first on the Mac (file:line, in the order a compile or first launch will hit them)
1. `ContentView.swift:417-419` `ARPreview.makeUIView`: compiles with `view.scene ?? SCNScene()`? Do the overlay points sit on the food in the camera image (ARKit world = scene root)?
2. `ContentView.swift:424` `updateUIView`: runs on every `overlayGeometry` change (an `@ObservedObject` inside a `UIViewRepresentable`)? If points never appear this is the line.
3. `CoverageController.swift:196-215` `geometry(...)`: `SCNMaterial.transparency` with per-vertex `.color` on `.point` elements and `.constant` lighting (new; `PointCloud` has no transparency);
   `pointSize` 1.5 voxels in metres with 1.5-5 px clamps (`PointCloud` uses pointSize 4 and relies on the clamp). Look of 60 000 transparent points is a guess.
4. `CoverageController.swift:187-188`: `UINotificationFeedbackGenerator().notificationOccurred(.success)` and `AudioServicesPlaySystemSound(1114)` (the existing code only uses `UIImpactFeedbackGenerator` and 1113 / 1114 in the front mode).
5. `CoverageViews.swift:33-35` ring: `Circle().trim(from:to:)` starts at 3 o'clock and runs clockwise; `.rotationEffect` rotates about the centre: the segment of the side you stand on must be at the bottom and move as you walk (handedness is unit-tested, drawing is not).
6. `CoverageViews.swift:42` and `:36-42`: the ring's centre stack (check mark + percentage + 9 pt "surface covered" caption) fits in the 104 pt ring.
7. `CoverageViews.swift:117-128` with `ContentView.swift:319`: the segmented Guided | Free scan | Off picker on the dark scan pane (row height and text colour in landscape on an iPhone).
8. `ContentView.swift:353`: stop badge via `.overlay(alignment: .bottom)` + `.offset(y: 24)` below the 80 pt stop button: may collide with the bottom safe area or be clipped by `.clipped()` of the camera pane.
9. `CoverageController.swift:140` `Data.withUnsafeBytes { ... bindMemory(to: Float.self) }` (assumes a 4-byte-aligned `Data`, as `PointCloud.add` does) and the depth-map orientation / scaled-intrinsics convention inherited from `PointCloud` (the table plane and every elevation band need +Y up).
10. `ScanRecorder.swift:216-225` stop path: after a normal stop AND after the runaway auto-stop, `meta.json` must hold `finishedAt`, `savedFrames`, `guideMode` and (guided / free) `coverage`.
11. Swift 5-mode compile of the core under Xcode's compiler (`[(z: Float, i: Int)]` sort closure, `@inline(__always)` nested function in `itemComponents` / `neighbourFull`, `case Cls.food.rawValue:` patterns, `Swift.stride`, tuple `>` in `halfNeighbours`): all compile with 6.0.3 / language mode 5 on Linux; `build_mac.sh --core-tests` runs the 28 tests under Apple's compiler.
12. Phone performance and heat over a 90-180 s scan with the guide on (analysis at 4 Hz including the new item-component pass, 13 hash lookups per food voxel): `coverage.framesDropped` in `meta.json`, and `savedFrames` / duration against a Free-scan or Off scan of similar length.
13. (added 2026-12-04, MAIN/realready) `CoverageViews.swift:68` guidance `Text`: the "Lower the phone and scan the left side. Keep cups, glasses, bottles and shakers 50 cm from the plate." line is about 100 characters at `.callout.bold()` in `maxWidth: 170`, about 6 lines: do the ring, this box and the Re-centre button still fit in landscape on the iPhone?

### 6.2 Every line changed in the app sources after the Mac kit was written (track MAIN/realready, 2026-12-04, commit 10afe3d2; for the owner's first build)

One Foundation-only core file, nothing Apple-specific, no glue (`ContentView.swift`, `CoverageViews.swift`, `CoverageController.swift`, `ScanRecorder.swift`, `FrameWriter.swift` are untouched). The hint reaches the screen through the existing `a.guidance.text` -> `guidanceText` -> `Text(coverage.guidanceText)` path.

| file : lines | change |
|---|---|
| `capture-app/Sources/Coverage/CoverageGuidance.swift` : 32-35 | four new doc-comment lines (the source of the number, "simulation-based, not checked on a real scan") |
| same : 36 | `static let tallObjectClearanceCm = 50` |
| same : 37 | `static let lowBandHint = "Keep cups, glasses, bottles and shakers 50 cm from the plate."` |
| same : 93 (was 87) | `.lowerAndScan` text: `"Lower the phone and scan \(place)"` -> `"Lower the phone and scan \(place). \(lowBandHint)"` (the only guidance line that carries the hint; `.keepLowAndScan`, `.covered` and every other line are unchanged) |
| `capture-app/CoverageCore/Tests/CoverageCoreTests/ReconcileTests.swift` | one new test, `testLowBandRequestCarriesTheTallObjectHint` (SwiftPM / `build_mac.sh --core-tests` only; not part of the app) |
| `capture-app/scripts/build_mac.sh` : 5, 77; `capture-app/FIRST_BUILD.md` : 14, 18 | text only: the expected test count is now 29, and the smoke test mentions the longer guidance line |

The first Mac check of this change is item 13 of the list above: does the longer line (about 100 characters at `.callout.bold()` in a 170 pt box) still fit beside the ring in landscape? Everything else was checked on Linux (29 tests, 0 failures: `results/realready/coverage_core_tests.txt`).

## 7. First build and test on a Mac and an iPhone (checklist)

The build steps are scripted: `capture-app/scripts/build_mac.sh --core-tests` (prerequisite checks, `xcodegen generate`, the 28 core tests under Apple's
compiler, an `xcodebuild` compile for a generic iOS device with signing off, then the Xcode clicks) and written up in `capture-app/FIRST_BUILD.md`
(including how the scans reach the Linux machine). What the script cannot do, in this order:

1. `./scripts/build_mac.sh --core-tests`; fix compile errors against section 6.1 (expect them in `CoverageViews.swift` and the `ARPreview` edit first).
2. Open `FoodScan.xcodeproj`, select a LiDAR iPhone Pro (iPhone 12 Pro or later), set the team, Cmd-R.
3. Launch: the scan screen shows a three-way switch **Guided | Free scan | Off** above the name field in rear LiDAR mode; Settings has the same switch and
   "Save voxel map with the scan". Set **Off**, record a short scan: no HUD, no overlay, the scan folder matches an old scan in structure, `meta.json` has
   no `coverage` key and `"guideMode": "off"` (the only new key). **Free scan**: no HUD, no overlay, no cue, only the small "free scan" tag by the stop
   button; `meta.json` has `"guideMode": "free"` and a `coverage` object. (This is the "behaves exactly as before" check.)
4. Guide **on**, plate on a table, 35 cm away, record. Check: (a) the coloured points sit on the food and plate edge in the camera image
   (misalignment, mirroring or an offset means a depth / transform convention problem, compare with the cloud in the right pane); (b) the
   ring appears, the percentage is shown on the ring and on the stop button; (c) the guidance line changes with what you do; (d) the
   banner "Hold steady" appears when you cover the lens / shake.
5. **Steep-only scan:** walk all the way round holding the phone high (looking down more than 55 deg) for a minute. Expected: the point
   overlay turns yellow (never green), all ring segments stay red, the percentage stays low (it is zero until some low-band evidence exists),
   the line says "Lower the phone and scan the ... side", completion never fires. This is the failure the guide exists for; if the overlay is
   green and the percentage is high here, the blind-spot logic is not working on real data.
6. **Low sweep:** keep going, phone about 15-20 cm above the table at 30-35 cm (camera elevation under 30 deg from the food), all round.
   Expected: ring segments turn green side by side as you pass them, the overlay turns green, the percentage climbs, at 95 % the phone
   vibrates once and plays a sound, the border and banner say "Surface covered. You can stop." Stop the scan early on another run and check the stop button's
   percentage matches the last HUD value.
7. Re-centre: start with the plate off to one side of the view, press Re-centre while looking at the plate centre; the cloud outside the new
   circle disappears and the ring re-forms around the plate.
8. Voxel cap and load: run a 3-minute scan with the dump on; check `meta.json` `coverage.framesDropped`, `coverage.capHit`, the dump size (<= 7 MB),
   phone temperature, and that the live frame rate of the recorder (`savedFrames` / elapsed) is unchanged against a free-scan or off scan.
9. Pull the scans (Files app) and read them: `cd pipeline && python3 -I -c "from eval import coverage_reader as c; print(c.summary_row(c.load_summary('<scan>')))"`.
   Record for calibration, per scan: `tableHeightM` against a ruler, `dishHeightM`, per-sector `sectorLowShare` of a scan you judge complete
   (sets `lowShareFull`), `binsHistogram` (share of food voxels with < 3 bins sets `fullBins`), `tentativeVoxelCount` and
   `unsupportedVoxelCount` (real flying-pixel rate), `countHistogram`, completion vs the offline volume error of the same scan.
10. Failure behaviour to try: lose tracking (cover the camera: "Hold steady", no crash), background the app mid-scan (the recorder stops;
    `meta.json` still gets its summary), stop at once after start (summary with zero voxels is written).

## 8. Decisions you may want to overrule

* Adopted the bayesfuse "App constants" table values over the brief's where they differ (confidence >= 2, count >= 10), see section 4.
* Added three things the brief did not list because the synthetic scenes showed they are needed: the dish-slab exclusion, the neighbour
  dilation / isolated-voxel filter, and the camera-ring requirement. Each has a switch (`dishSlabShare`, `dilateFull` + `minNeighbours`,
  `minFramesPerCameraBin = 0`).
* Completion is the product `density x sector x ring x evidence` (density = the worst item's covered share since MAIN/realkit), so it reads 0 % for a steep-only
  scan however dense (by design) and can only reach 95 % when everything is satisfied; the event additionally requires every occupied sector low-seen.
* The coverage summary goes into `meta.json` (additive key) rather than a sidecar file; the voxel dump is a sidecar.

## 9. Reconciliation with docs/LOW_RING.md and docs/BAYES_FUSION.md, free scan, review (track MAIN/realkit, 2026-12-03)

Brief: make the guide's stop rule and constants agree with the two documents that define the capture rule, say "surface covered", add a switch that hides
the guide for the unguided baseline scan of docs/REAL_SESSION.md, and review the never-compiled glue. Done and tested on Linux (28 tests,
`results/realkit/coverage_core_tests.txt`); not compiled on Apple.

* **Capture decision the guide serves (docs/LOW_RING.md, plates):** the usual steep orbit PLUS a low ring (about 8 views near 20 deg elevation over the full
  circle, camera 0.30-0.38 m from the dish centre) removes most of the blind spot under items (hidden + far at NP 9.6 -> 4.7 % of V_true, oracle ceiling 3.1 %,
  item coverage of the seeable surface 0.928 -> 0.990); views beyond that gave no gain in simulation; a workable stop rule was item coverage >= 0.95.
  The guide asks for exactly that: it stays below "covered" until every occupied side of the food has been seen from the low band (< 30 deg).
* **Stop rule now:** per item (section 3.4), 95 %, low-band sector check, camera ring, evidence. Label "surface covered" (docs/BAYES_FUSION.md section 3: no
  stop value was validated; do not say "complete").
* **Constants:** section 4 lists every constant with its source; no number changed because the two documents never agree on a different value
  (`fullCount` 10 vs 20, threshold 95 % vs 50 %: they differ from each other).
* **What "covered" cannot tell you:** the guide measures how often and from where surfaces were observed, not how much volume is unseen. The real-session
  summary (docs/REAL_SESSION_PREREG.md) records the covered percentage of every scan so that "covered" can be checked against the displacement volume.
* **Free scan:** section 1 and `CoverageGuideMode.swift`. The unguided baseline is recorded as "Free scan" with the steep orbit only; the contrast with a
  guided scan is the whole package (guide + low ring), not the guide alone.
