# Demo runbook: iPhone scan to calories

Flow: iPhone scan -> laptop server (`python -m server`) -> Bouchet GPU job -> result back in the app (meal log and dashboard). One real scan takes about 12.5 minutes after upload (see Timeline). Do the setup 30 minutes before the demo.

## 0. Setup (before the demo)

1. **Duo login.** In a real terminal (not an IDE, it needs a Duo prompt): `ssh bouchet`, approve the Duo push. The SSH ControlPersist socket then stays open 24 h, and the server's ssh/rsync/sbatch calls reuse it without prompting. Confirm: `ssh bouchet hostname` returns immediately. If you log in the night before, log in again the morning of the demo.
2. **Redeploy the cluster code (only if needed).** Needed when `foodscan/`, `scripts/bouchet/` or other pipeline code changed since the last deploy, or on a fresh Bouchet account. Not needed otherwise:
   `scripts/bouchet/deploy_demo_app.sh` (rsyncs the repo to `$PROJ/demo_app/`; excludes results, capture-app, big data). One-time env fix, already done: `source activate $PROJ/envs/thesis && pip install openai==3.33.0`.
3. **Start the server.** From the repo root, in a terminal you keep open:
   `OMP_NUM_THREADS=2 python -m server`
   It prints `FoodScan server (BOUCHET cluster runner). In the app, set the server address to <IP>:8765`. That IP is the laptop's LAN IP (also: `ipconfig getifaddr en0`).
4. **Build and install the app.**
   ```
   cd capture-app
   xcodegen
   open FoodScan.xcodeproj
   ```
   In Xcode: select the FoodScan target > Signing & Capabilities > set your Team. Plug in the iPhone, pick it as the run destination, Run. On first install trust the developer profile on the phone (Settings > General > VPN & Device Management).
5. **Connect the app.** Phone and laptop on the same Wi-Fi (not a guest network). In the app: Scan tab > gear (Settings) > server address `<IP>:8765` > **Test connection**. First use shows the iOS "local network" prompt: tap Allow. Expect plain text "Server OK. Bouchet: connected" (or "NOT connected ..." if the Duo session is gone). If it says "run ssh bouchet", redo step 1.

## 1. Scan

Settings (gear) lets you choose the depth source. Settings lock while recording.

- **LiDAR mode** (iPhone Pro / iPad Pro with LiDAR): the main, validated mode. Result shows a blue "LiDAR" badge.
- **TrueDepth mode** (front camera, any Face ID phone): countdown first, then the same recording. Results carry a "TrueDepth" badge and an orange warning that **accuracy is not yet measured** for this mode. Say so out loud during the demo; do not quote TrueDepth numbers as validated. Mode comparison numbers are pending in `results/main_path/MODES.md`.

- **Plated scans (the plated stack):** a scan whose `meta.json` has `"scanMode": "plated"` (or `"meal"`) runs the frozen plated stack (SAM 3 "single food item", no same-name merge, learned volume correction; `results/plated_volume/ADOPTED_STACK.md`). Scans without the field, and every single-item scan, run the unchanged default path. The capture app does not write `scanMode` yet, so for a demo set it by hand in the scan's `meta.json`, or run `python -m foodscan.main SCAN --out OUT --plated-stack` (`--no-plated-stack` forces it off). Synthetic validation only: do not quote real-scan numbers for it.

Recording tips: plate on a plain table, move slowly in an arc around it, keep the food in view, 200+ frames (about 20-30 s). Speed warnings mean slow down. Stop; the scan appears in the scan list.

- **GPT calorie-density assist (opt-in, off by default):** GPT picks the FNDDS entry for each item and only kcal/g changes; mass stays ours (`results/agentic_food/GPT_ASSIST.md`; not confirmed on a fresh split). It sends item crops to OpenAI, so it needs consent. Enable: put `OPENAI_API_KEY` in `.env` on the machine that runs `foodscan.main` (on Bouchet, in the job environment), start the server with `python -m server --allow-gpt-assist`, and upload with `PUT /meals?gpt_assist=true&consent_gpt=true` (without `consent_gpt=true` the server answers 400). Standalone: `python -m foodscan.main SCAN --out OUT --gpt-assist --consent-gpt`. Check `kcal_source` per item in result.json (`gpt` or `l1`; L1 means a fallback). There is no app UI for it yet.

## 2. Upload and wait

Scan list > the scan > **Upload & analyze**. After the progress bar the meal screen shows stages moving. Timeline for the real scan (207 frames, 211 MB), from `results/main_path/SERVER_E2E.md`:

| Stage | Typical time | Notes |
|---|---|---|
| uploaded | about 7 s | phone to laptop, Wi-Fi speed dependent |
| sending | about 86 s | rsync 211 MB + sbatch |
| queued | 207 s in the recorded run | Slurm PENDING; varies with the GPU queue, can be much longer |
| running | about 450 s | vLLM startup 156 s, naming, SAM 3, volume, calories |
| fetching | under 5 s | result.json + overlay |
| **total after upload** | **about 750 s (12.5 min)** | |

Talk through the pipeline while it runs, or use the recorded meal (below) to show the result screen immediately.

## 3. Result, fixing a name, log, dashboard

- The meal screen shows the overlay, each item (name, grams, kcal) and totals (recorded run: sweet potato 212 kcal, kiwi 48 kcal, total 260 kcal, 325 g). "—" means no value, not zero.
- **Misnamed item:** tap the item > rename > Save. Totals recompute in a moment (nutrition is looked up again for the new name; mass stays). A generic or unrecognised name ("vegetable", "fruit", a typo) is shown as typed but the VLM's name is still used for the nutrition and density lookup, so calories do not change (`name_source: vlm_kept_more_specific` in result.json; switch off with `SETTINGS["rename_fusion"]`, see `results/user_hints/ADOPTED_F1.md`). A specific name still replaces it.
- **Log tab:** newest meal first (thumbnail, time, kcal, stage). Pull to refresh; swipe left to delete a meal.
- **Dashboard tab:** 7-day kcal bars, today's protein/carb/fat, today's meals.

## 4. Fallbacks

### Recorded real meal (cluster slow or down, real data)
A real end-to-end meal (job 34841508, 260 kcal) is backed up in `server/data/demo_backup/` (gitignored, local only). Restore (server stopped):
```
cd <repo>/server/data
cp demo_backup/foodscan.db foodscan.db
mkdir -p results && cp -R demo_backup/results/. results/
```
Restart `python -m server`; the Log tab shows the meal (meal id `f9da2dc8d268`, stage done). The original scan frames are not in the backup (211 MB); item renames and viewing work, Retry would not. This replaces the whole DB, so any other meals in it are lost; to keep them, back up `foodscan.db` first.

### `python -m server --fake` (cluster down)
Serves canned results through a fake runner in seconds. **This shows canned data, not a real measurement of the scan you just took. Tell the audience.** Use it only to demo the app flow (stages, rename, log, dashboard).

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Test connection fails / phone cannot reach the laptop | Different Wi-Fi, guest network or client isolation, macOS firewall, wrong IP, local-network permission denied | Same Wi-Fi as laptop (or laptop hotspot, phone joins it). Re-read the IP printed by the server. macOS: System Settings > Network > Firewall, allow Python/incoming or turn off. iPhone: Settings > FoodScan > Local Network on. Test `curl http://<IP>:8765/health` from another device. |
| Error says "Run `ssh bouchet`" or "Can't reach the cluster" | Duo/ControlPersist session expired | Real terminal: `ssh bouchet`, approve Duo, then tap Retry in the app. |
| Upload error on the scan screen | The zip was rejected inside `PUT /meals` (e.g. AppleDouble `._` files, frame count mismatch, corrupt file). No meal is created | Read the error text on the scan screen; re-upload or re-record (the app's zips are clean). Check the server terminal. |
| Meal stuck at **uploaded** | Server or its worker stopped after the upload | Restart `python -m server`, then Retry on the meal. |
| Failed at **sending** | rsync/sbatch failed: no ssh session, deploy missing, quota | `ssh bouchet`, check `$PROJ/demo_app/` exists (redeploy), `quota`, then Retry. |
| Stays at **queued** a long time | GPU partitions (`gpu_h100,gpu_h200`) busy | `ssh bouchet squeue -u $USER`. Wait a few minutes; if it is not moving, restore the recorded meal (section 4) and present that. |
| Failed at **running** | Job crashed (OOM, vLLM did not start, env) | Error text holds the Slurm log tail. Full log: `$PROJ/logs/main-<jobid>.out` on the cluster. Retry once; else use the recorded meal. |
| Failed, "Processing failed (RuntimeError ... missing)" with a log tail | Job finished but wrote no `result.json` (crash: CUDA OOM, SAM 3 error, import error; Slurm still reports COMPLETED) | The error shows the Slurm log tail; full log `$PROJ/logs/main-<jobid>.out`. Retry resubmits a fresh job. If the tail shows an import/env error, redeploy (`scripts/bouchet/deploy_demo_app.sh`) first. |
| Failed at **fetching** | ssh dropped while copying result | `ssh bouchet`, Retry (resumes the same job, no re-run). |
| Status `naming_failed` | VLM could not name any food (vLLM down, bad frames, nothing recognised) | Retry: it resubmits the cluster job, which helps when vLLM failed transiently. If it fails again, rescan with better light and the food centred, or show the recorded meal. |
| Result is empty (no items, 0 kcal) | Foods not segmented (too small, too dark, wrong distance) | Rescan: closer, even light, plate on a plain surface, full arc. Check warnings under the badge. |
| TrueDepth result looks off | Mode accuracy not yet measured | Expected; use LiDAR for numbers. |
| Cluster fully down | Maintenance | `python -m server --fake` (canned data, say so) or the recorded meal. |

Note: `config.git_commit` in results comes from a `REVISION` file that `deploy_demo_app.sh` writes at deploy time (`-dirty` suffix if the tree had uncommitted changes), because the cluster copy has no `.git`. Redeploy after code changes or it will report a stale commit.
