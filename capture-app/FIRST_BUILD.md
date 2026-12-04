# FoodScan: first build on the Mac, then the first scans to the Linux machine

**Status 2026-12-04: the Mac build is deferred, but steps 1-4 must be done and smoke-tested before the session day** (`docs/REAL_SESSION.md` section 0, first item).

About 30 minutes once. The coverage guide and the free-scan switch have **never been compiled** (docs/COVERAGE_UI.md section 6); this page gets them onto your iPhone and your first scans back. The Linux machine (`sliger-ubuntu`, Tailscale `100.99.2.50`, user `nate`) holds the code and does all analysis.

**Need:** a Mac with Xcode (App Store) and its iOS platform installed, `brew install xcodegen`, an iPhone 12 Pro or later (LiDAR), a USB cable, Developer Mode on the phone (Settings > Privacy & Security).

1. **Copy the app folder** (Mac Terminal; a separate folder, your `~/Desktop/Thesis` repo is untouched):
   `rsync -a --delete --exclude build --exclude .build nate@sliger-ubuntu:/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/capture-app/ ~/Desktop/FoodScanBuild/capture-app/`
   (use `nate@100.99.2.50` if the name does not resolve; or, from the Linux machine when the Mac is reachable: `rsync -a --exclude build --exclude .build capture-app/ mac:Desktop/FoodScanBuild/capture-app/`).
   *Expected:* `ls ~/Desktop/FoodScanBuild/capture-app` shows `Sources project.yml scripts CoverageCore FIRST_BUILD.md`.
2. **Build without a phone:** `cd ~/Desktop/FoodScanBuild/capture-app && ./scripts/build_mac.sh --core-tests`
   *Expected:* `ok Executed 29 tests, with 0 failures`, `ok project lists the Coverage and CoverageUI sources`, then `ok BUILD SUCCEEDED`, then the Xcode steps. Takes 3-8 minutes.
   *If it prints `FAIL` or `BUILD FAILED`:* send back the file named in red (`capture-app/build/logs/xcodebuild_<time>.log`, or `coretests_` / `xcodegen_`): `scp <that file> nate@sliger-ubuntu:/home/nate/data/foodseg_main/realkit/` (or paste its first 30 `error:` lines). Do not edit code; compile errors are expected in `CoverageViews.swift`, `CoverageController.swift`, `ContentView.swift` (the "check first" list is docs/COVERAGE_UI.md section 6).
3. **Run on the iPhone:** the script prints the exact clicks: open `FoodScan.xcodeproj`, Signing & Capabilities > your Team, pick the iPhone as destination, Cmd-R; first launch: Settings > General > VPN & Device Management > Trust. *Expected:* the app opens on the Scan tab, status `normal` after a few seconds, a switch **Guided | Free scan | Off** above the name field.
4. **Smoke test (10 minutes, plate on a table, 30-35 cm):**
   - *Guided*, record, walk once round at about 60 deg: the coloured points sit on the food in the camera image (a shift or mirror means a depth/transform convention bug: stop and send a screenshot), ring and percentage appear, the line says *"Lower the phone and scan ..."*, the points stay yellow, the percentage stays low. *The line now ends with the tall-object hint, "Keep cups, glasses, bottles and shakers 50 cm from the plate." (about 100 characters in all: check that the text box and the ring fit on the screen in landscape).* Then a full low circle (20 deg above the plate: the phone about 12 cm up, 33 cm from the plate centre): ring segments turn green, at the end phone vibrates, border and line say **"Surface covered. You can stop."** Stop.
   - *Free scan*, record 20 s: no ring, no points, no line, only a small "free scan" tag by the stop button.
   - *Off*: nothing drawn.
   - Each scan folder (Files app > FoodScan > scans, or step 5) has `meta.json` with `"scanMode": "plated"` and `"guideMode"` = `guided` / `free` / `off`; guided and free also have a `"coverage"` object. Settings has "Save voxel map with the scan": turn it ON for the session (about 7 MB per scan, lets the thresholds be re-fitted offline).
5. **Phone to Mac:** plug in, unlock, Trust, then `~/Desktop/Thesis/scripts/pull_scans.sh` (it runs `xcrun devicectl device copy from ... Documents/scans`, destination `~/Desktop/Thesis/data/scans`). *Expected:* folders named `<yyyyMMdd_HHmmss>_<scan name>` each holding `meta.json frames.jsonl rgb/ depth/ smooth_depth/ conf/` (if you see one folder `scans` instead, move its contents up one level). It copies the first device that `xcrun devicectl list devices` shows: unplug other iPads/iPhones. Size: a 30 s scan is about 250 MB (docs/collection_protocol.md), so a 60-90 s guided scan is 0.5-0.75 GB: keep 40 GB free on the phone for the session, or pull after plate 7 and delete the pulled scans in the app's scan list.
6. **Mac to the Linux machine (the one path):**
   `rsync -av --progress ~/Desktop/Thesis/data/scans/ nate@sliger-ubuntu:/home/nate/Thesis/data/scans/`
   Check there: `ls /home/nate/Thesis/data/scans | wc -l`. **Storage (decided 2026-12-04): the scans live on the Linux disk in `/home/nate/Thesis/data/scans`; no NAS.** The full session is about 25-35 GB (`docs/REAL_SESSION.md` section 6). That disk is 95 % full (46 GB free on 2026-12-04, `df -h /`), so before the session `mkdir -p /home/nate/Thesis/data/scans; df -h /home/nate/Thesis/data/scans | tail -1` must show **at least 40 GB** available (the same check is in `docs/REAL_SESSION.md` section 0). If the Mac cannot reach the Linux machine, pull instead from Linux: `rsync -av mac:Desktop/Thesis/data/scans/ /home/nate/Thesis/data/scans/`.
   Then on the Linux machine: `cd pipeline && python3 -m eval.realsession_sheet validate --items ../data/real_session/<items>.csv --scans ../data/real_session/<scans>.csv --scans-root /home/nate/Thesis/data/scans`. **The whole analysis is one command now** (`bash scripts/real_session/run_session.sh <session folder>`, which validates first; during the session `--stage early-upload` copies finished scans to the cluster, whose link is slow: `docs/REAL_SESSION_DAY.md`).

| step fails | send back |
|---|---|
| 1 | the rsync error line |
| 2 | `capture-app/build/logs/*.log` (path printed) |
| 3 | screenshot of the Xcode error / signing pane |
| 4 | screenshot of the screen, the scan folder's `meta.json` |
| 5-6 | the last 20 lines of the terminal |
