# FoodScan demo app: one main path from scan to calories, a meal log and a dashboard

Date 2026-11-26. Status: draft for approval.

## Intent

Build a working demo of the whole FoodScan system for the thesis: scan a meal on the iPhone, get back each
item's name, volume, mass and calories, keep the meal in a log, and show daily totals on a dashboard.
It is a demo, not a product. **Accuracy beats speed**: a result that takes several minutes is fine if it
comes from the most accurate configuration we have verified.

Alongside the app, there is one pipeline everyone runs: the **main path**. That replaces today's mix of
`run_meal` flags, cluster scripts and benchmark harnesses.

## Goals

1. **Main path.** One entry point, `python -m foodscan.main SCAN --out OUT_DIR`, runs naming, SAM 3
   segmentation, the verified geometry stack, mass and nutrition with fixed, documented settings. It writes
   `result.json` (versioned schema, below) and `overlay.png` (masks and names drawn on a keyframe).
2. **One codebase.** Merge branch `resume-precrash` (verified geometry stack: pose refinement, view policy,
   dish surface, shell-model carving, hidden-volume `frac`) into `nov-checkpoint` (TrueDepth capture,
   odometry for pose-less scans) so that the main path has both.
3. **Laptop server.** A small Python server on the Mac takes uploads from the phone, sends each scan to
   Bouchet, runs the main path there as one GPU job, pulls the result back and stores the meal in SQLite.
4. **iPhone app.** Add tabs to the existing capture app: Scan (today's screen plus "Upload"), Meal result,
   Log, Dashboard.
5. **Name correction.** On the result screen the user can rename an item (or delete a wrong one). The
   laptop recomputes mass and calories from the stored volume. No cluster round trip.

## Non-goals

- Accounts, auth, cloud hosting, multiple users.
- On-device inference.
- Speed work.
- Production robustness: retries are basic, and one meal is processed at a time.
- New accuracy claims. The demo shows what the pipeline outputs. The thesis numbers stay where they are
  (`results/BEST_RESULTS.md`).
- Changing `run_meal`'s defaults. The user decided earlier not to. The main path is a separate entry point
  with its own fixed settings.

## Anti-goals (would make it a failure even if it runs)

- The main path silently differs from the verified configuration, so the demo is less accurate than the
  numbers we report.
- The app shows numbers as more certain than they are. It should show the pipeline's own warnings and
  low-confidence flags, not hide them.
- The demo depends on hand steps no one wrote down. Demo day needs a written runbook.

## Constraints

- SAM 3 and the VLM namer (vLLM Qwen3-VL-8B) need a GPU. Both are already set up on Bouchet
  (`scripts/bouchet/demo.sbatch`: HF cache at `$PROJ/checkpoints/hf_cache`, envs `envs/vlm` and
  `envs/thesis`, offline compute nodes).
- Bouchet needs Duo. The user runs `ssh bouchet` once in a terminal, and ControlMaster keeps the connection
  for 24 h. The server uses `ssh -o BatchMode=yes bouchet`. When that fails, it says so plainly ("run
  `ssh bouchet` in a terminal") instead of hanging.
- Cluster code must run from its own copy directory (e.g. `$PROJ/demo_app/`). Never use
  `scripts/bouchet/sync.sh` or a directory other sessions share.
- A 30 s scan is about 250 MB. The upload goes over local Wi-Fi to the laptop, then rsync to Bouchet.
  Keep full resolution (accuracy first).
- iOS 17, SwiftUI, XcodeGen (`capture-app/project.yml`). Plain `http://` on the local network needs an ATS
  exception and `NSLocalNetworkUsageDescription`.
- Tests: bare `python` (pyenv 3.10.9) runs the suite. Open3D `segment_plane` ignores its seed, so use
  `volume.ransac_plane` (known flaky test `test_pose_refine::test_deterministic`).
- Every experiment or verification gets a `results/*.md` write-up, indexed from `results/BEST_RESULTS.md`.

## Approaches considered

- **A. The cluster does everything (chosen).** Phone → laptop server → Bouchet GPU job running the whole
  main path → result back to the laptop's meal log. It uses exactly the models behind the verified numbers.
  Costs: a Duo login before the demo, plus GPU queue wait.
- B. Everything runs on the laptop (SAM 3 on the Mac, hosted naming). No cluster dependence, but SAM 3 has
  never run on a Mac and the combination has never been measured. Rejected because it would demo accuracy
  nobody has checked.
- C. A with B as a backup. More robust, about double the integration work. Rejected for now. A recorded
  run (see Demo-day safety) covers the main risk more cheaply.

The user picked A, with the dashboard and log built into the iPhone app.

## Design

### 1. Branch merge (first, blocks everything)

Merge `resume-precrash` into `nov-checkpoint`, both local. Resolve the diverged files, chiefly
`depth_odometry.py`, `loader.py`, `run_meal.py` and `fuse.py`. Keep both the TrueDepth/pose-less path and
the verified stack. Done when the full test suite passes (allowing the known flaky test) and these two
checks reproduce:

- the `results/error_budget/VERIFY.md` volume numbers on the NV-3D and MF3D held-out sets (median APE
  within ±0.3 pp);
- the TrueDepth synthetic test (`test_truedepth_odometry.py`).

The uncommitted work on `nov-checkpoint` is committed before the merge, so nothing is lost.

### 2. Main path: `pipeline/foodscan/main.py`

- Stages, in order: load and resolve poses (auto: ARKit, pose refinement, or odometry for TrueDepth) →
  VLM naming → SAM 3 segmentation with the best verified prompt/merge settings → lift → verified volume
  stack → envelope mass × bulk density → nutrition.
- The settings come from `BEST_RESULTS.md`'s final verified table and live as one constant dict in
  `main.py`. Each value carries a comment pointing to the result doc that justifies it. Where the docs
  disagree (e.g. pose refinement on real scans), the builder reports the conflict and picks the
  documented, verified option. A guess is not acceptable.
- Naming runs in the same job: start vLLM, name, stop it, then SAM 3, as `demo.sbatch` already does. If
  naming fails, the job fails loudly with `status: "naming_failed"`. No hardcoded fallback names (the
  kiwi/sweet potato fallback in `demo.sbatch` must not leak into the demo).
- Output `OUT_DIR/result.json`, `schema_version: 1`:
  - Meal fields: `scan`, `status` (`ok` | `partial` | `failed`), `warnings[]`, `config` (the settings
    dict and git commit), `timings_s` per stage, `totals` (kcal, protein, carb, fat, mass_g).
  - `items[]`: `id`, `name`, `name_source` (`vlm` | `user`), `volume_ml`, `volume_envelope_ml`,
    `mass_g`, `density_g_per_ml`, `kcal`, `protein_g`, `carb_g`, `fat_g`, `nutrition_source`,
    `mass_confidence`, `warnings[]`, `mask_color`.
  - `overlay.png`: keyframe with item masks in `mask_color` and names. `demo_report.py` already draws
    something close.
- Recompute: `foodscan.main.recompute(result, renames)` reruns only mass and nutrition from the stored
  `volume_envelope_ml` and the new names. It runs on CPU on the laptop.
- Cluster wrapper: `scripts/bouchet/main.sbatch SCAN_DIR OUT_DIR`. It does the preflight checks from
  `demo.sbatch` (weights present, frame count matches `meta.json`, scratch space), then runs `foodscan.main`.
  It uses `gpu_h100,gpu_h200` like `demo.sbatch`. The builder may try `gpu_devel` first to cut queue
  time, if the vLLM 8B model fits there.

### 3. Laptop server: `server/` (Python, FastAPI + uvicorn, sqlite3)

- `PUT /meals` (body: the scan zip the app already builds) → `{meal_id}`. The server unzips into
  `server/data/scans/<meal_id>/`, then works through the stages
  `uploaded → sending → queued → running → fetching → done | failed`, recorded in SQLite with a
  human-readable error on failure.
- One background worker, one meal at a time:
  1. rsync the scan to `$SCR/demo_app/scans/<meal_id>`.
  2. `sbatch main.sbatch`.
  3. Poll `squeue`/`sacct` every 15 s.
  4. rsync `result.json` and `overlay.png` back.
- `GET /meals`: list for the log (id, time, status, totals, thumbnail URL).
- `GET /meals/{id}`: full result plus status.
- `GET /meals/{id}/overlay.png` and `/thumb.jpg`.
- `PATCH /meals/{id}/items`: renames and deletes. Calls `recompute`, stores the new result and keeps the
  original VLM result.
- `DELETE /meals/{id}`.
- `GET /dashboard?days=N`: per-day totals (kcal, protein, carb, fat) over done meals.
- `GET /health`: also reports whether the Bouchet connection is alive.
- `POST /meals/{id}/retry`.
- Storage: SQLite `server/data/foodscan.db` holds meals and items. Result JSON is stored whole, with
  totals pulled out for the dashboard query.
- Run: `python -m server` binds `0.0.0.0:8765` and prints the laptop's LAN IP for the app's settings.

### 4. iPhone app (extends `capture-app/`)

- **Settings:** server address (IP:port, saved). A "Test connection" button that shows `/health`,
  including Bouchet status.
- **Scan tab:** today's capture screen. After a scan, "Upload & analyze" sends the zip with a progress
  bar, then opens the meal. The existing zip/PLY export stays.
- **Meal result screen:**
  - status line while processing (stage names from the server, polled every 5 s);
  - when done: `overlay.png`, then one row per item (colour swatch, name, grams, kcal, macros) and a
    totals row;
  - low-confidence or warning badges from the result;
  - tap a name to rename it, swipe to delete. Totals update after `PATCH`.
- **Log tab:** meals newest first (thumbnail, time, kcal, status). Swipe to delete.
- **Dashboard tab:** Swift Charts showing kcal per day (last 7 days, bars), today's macro split, and
  today's meals.
- The app holds no state of its own beyond settings. The server is the source of truth.

### 5. Demo-day safety

- A recorded known-good run: one real meal processed end to end and kept in the log, so the demo can show
  a result even if the cluster queue is slow.
- `docs/demo_runbook.md`: Duo login, start the server, set the app's address, scan, what to do when each
  stage fails.

## Verification (outside judges, not self-grading)

- **Merge:** the test suite plus the VERIFY.md reproduction above. Written up in
  `results/main_path/MERGE_VERIFY.md`.
- **Main path matches the verified config:** run `foodscan.main` on the NV-3D and MF3D held-out harness
  scans and on the two real scans (20261017_212836, 20261017_213105). Compare with the VERIFY.md numbers
  and the previous demo results in `results/demo_meal/`. Written up in `results/main_path/README.md`.
- **Server:** a pytest suite that runs the full upload → done flow with the cluster step faked, plus one
  real end-to-end run (curl upload of a real scan zip → result in the DB).
- **App:** `xcodebuild` builds for the simulator. On-device checks (upload, result, rename, log,
  dashboard) are a short checklist the user runs on the phone, because agents cannot drive the device.

## Order of work

1. Commit the current tree. Merge the branches and verify.
2. Main path + `main.sbatch`. Verify against the harness and the real scans.
3. Server with a faked cluster step, then the real cluster step.
4. App tabs.
5. Recorded run and runbook.

Steps 3 and 4 can run in parallel once the result schema is fixed (after step 2).

## Calls made after the builder check (Claude's calls, user may override)

- **What "matches the verified config" means.** Two separate checks. (a) Geometry gate: run the main path's
  geometry stages in a harness mode on the NV-3D and MF3D held-out sets, with oracle names and masks, as
  VERIFY.md did. It must reproduce VERIFY.md's median APE within ±0.3 pp. A miss blocks step 3. (b) End
  to end on the two real scans with VLM names and SAM 3: reported next to `results/demo_meal/`, not gated
  (n=2 cannot certify anything). Any change larger than 20% per item gets explained in the write-up.
- **Tie rule for settings.** Use `BEST_RESULTS.md`'s final default table as written. Held-out simulator
  evidence beats real-scan evidence while real scans number two. The learned correction (`RUNMEAL_LEARNED`)
  and the opt-ins (`noise_adapt`, `--partition nearest`, `--amodal-fill`, gravity-gate `shrink`) stay out
  of the main path. SAM 3 prompting uses the best dev setting ("single food item" + `--merge none`) if
  `BEST_RESULTS.md` lists it as verified; otherwise the builder reports it and uses the default.
- **Merge hygiene.** Commit the uncommitted tree as a snapshot commit first. Leave out `.DS_Store`, the PDFs
  and `iamges/`. Then do a real `git merge` (no blob overwrite). In any hunk where both sides changed logic,
  keep both behaviours where possible, and list every such hunk in `MERGE_VERIFY.md`. Carry over the
  worktree's uncommitted `BEST_RESULTS.md` edit.
- **Rename recompute.** The schema also stores each item's `kind` and `footprint_cm2`. `recompute` reruns
  `estimate_mass` with the new name (and so the new kind), the stored envelope volume and the footprint,
  then looks up nutrition again. Geometry and masks are not recomputed. If the kind changes, the item gets
  the warning "volume computed for a different food type". Renaming or deleting does not fix merged or
  split masks. That is accepted for the demo.
- **Cluster code and deps.** rsync the merged repo from the laptop into `$PROJ/demo_app/` (excluding data
  and results). First run: check that the existing `envs/thesis` and `envs/vlm` import everything the
  merged stack needs. Install anything missing from a login node, and record it in the runbook.

## Capture modes (user decision, 2026-11-26)

The demo supports both modes, picked in the app's existing Settings depth-source switch:

- **LiDAR (rear camera, ARKit poses).** The verified path. No caveat shown.
- **TrueDepth (front camera, no poses, depth odometry).** Supported end to end. Each result from a
  TrueDepth scan carries `capture_mode: "truedepth"` and the meal-level warning "TrueDepth accuracy not yet
  measured", and the app shows a badge on that meal. `result.json` gets `capture_mode` (`lidar` |
  `truedepth`), read from `meta.json` `depthSource`.
- **Check before demo day.** The user scans 2–3 foods weighed on a kitchen scale, once in each mode, and
  the main path runs on all of them. The write-up `results/main_path/MODES.md` reports mass error per
  mode. Ground truth is scale mass, and density is from the handbook, as in earlier real-scan checks. With
  n this small the doc reports numbers, not accuracy claims. The TrueDepth badge stays unless the user
  decides otherwise after reading it.
- The merge must keep `poseSource == "none"` odometry working (`test_truedepth_odometry.py` passes), and
  the main path must accept 640x480 depth with no `conf/` folder.

## Left to the builder

- Exact merge conflict resolutions, provided the verification passes.
- Internal module layout of `server/`, polling details, thumbnail size.
- SwiftUI view structure and styling (clean, system defaults are fine).
- Whether `overlay.png` reuses `demo_report.py` code or is new.
