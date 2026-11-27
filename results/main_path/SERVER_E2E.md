# Server end-to-end: real scan through laptop server and Bouchet GPU job

Scan `data/scans/20261017_213105_scan` (207 frames, 211 MB, zipped 161 MB) uploaded to the laptop server, run on Bouchet by `BouchetRunner`, result and overlay fetched back. Job 34841508 (node a1127u19n01, COMPLETED, `MAIN_DONE status=ok`).

## Commands
```
scripts/bouchet/deploy_demo_app.sh                      # redeploy so main.run has poses/pose_source
cd data/scans && ditto -c -k --keepParent --norsrc --noextattr --noacl 20261017_213105_scan scan.zip   # one top-level folder, no AppleDouble ._ files
OMP_NUM_THREADS=2 python -m server                      # BouchetRunner is the default
curl -X PUT --data-binary @scan.zip localhost:8765/meals        # -> {"meal_id":"f9da2dc8d268"}
curl localhost:8765/meals/f9da2dc8d268                          # polled every 5 s until stage=done
```
Note: plain `ditto -c -k` without `--norsrc` adds `._*` files (the server rejects it: 414 rgb entries vs savedFrames 207). The app's `.forUploading` zip does not.

## Timing (seconds since upload finished; meal poll resolution 5 s)
| Stage | Start | Duration |
|---|---|---|
| upload (PUT, loopback) | | 6.7 |
| sending (rsync 211 MB + sbatch) | 0 | 86 |
| queued (Slurm PENDING) | 86 | 207 |
| running (vLLM startup 156 s, pipeline; job total 451 s) | 293 | ~451 |
| fetching (result.json + overlay.png) | 744 | under 5 (not observed by poll) |
| total after upload | | ~750 (12.5 min) |

## Result
status `ok`, pose_source `arkit`, warnings none. Totals 260 kcal, 4.8 g protein, 61.2 g carb, 0.5 g fat, 325 g.

| Item | kcal | mass g |
|---|---|---|
| sweet potato | 212.2 | 246.7 |
| kiwi | 47.9 | 78.6 |

Files: `server_e2e_result.json`, `server_e2e_overlay.png`.
