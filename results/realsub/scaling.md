# Frame subsampling: what a session scan of about 1000 frames costs, in full and subsampled, and the 56-scan session turnaround

**Nothing here was measured on a scan of 900-1350 frames**: a real long scan remains untested until the app is built and a guided scan is recorded. The costs below are the measured costs of N-frame scans (N = 48, 96, 128, and the 292- and 207-frame scans in full) and, for the 1000-frame scan in full, an extrapolation: this chain's affine fit and, next to it, the cost model of the realready scale test (pseudo-scans of up to 1168 frames, `results/realsession/cost_model.json`). Upload: 0.876 MB per frame measured on the derived folders, 0.75 MB/s measured by track MAIN/realready.

## 1. One scan of 1000 frames: CPU seconds (sum of the stages above, one thread) and marginal GPU seconds (SAM 3 passes + namer; a GPU job also has about 506 s of fixed start-up)

| case | frames processed | CPU min | GPU s | upload MB | upload min |
|---|---|---|---|---|---|
| full, this chain's fit | 1000 | 84.9 | 637 | 876 | 19 |
| full, realready scale-test model | 1000 | 71.7 | 631 | 876 | 19 |
| subsampled to N = 48 (this chain's fit) | 48 | 14.9 | 32 | 42 | 1 |
| subsampled to N = 96 (this chain's fit) | 96 | 18.5 | 63 | 84 | 2 |
| subsampled to N = 128 (this chain's fit) | 128 | 20.8 | 83 | 112 | 2 |

## 2. The 56-scan session (41 guided scans of 1125 frames, 15 free scans of 450 frames, the nominal case of docs/REAL_SESSION_RUN.md section 8), 12 concurrent GPU jobs

Hours from 'the last scan is on this machine' to 'the tables exist' under the three upload strategies of that document (a scan with fewer than N frames is kept whole; the upload during the day cannot go below the four scans of the last plate, which exist only after the last scan; the phone is pulled about once an hour, so the real leftover can be larger: `docs/REAL_SESSION_DAY.md` section B). Bytes per frame: 0.876 MB (pooled over the scans of this chain), so the 'all' row is 52875 frames x that.

| N | session upload GB | cluster hours (chain only) | GPU hours | tables after the last scan, h: early upload from the first plate, never idle | tables after the last scan, h: early upload only after each pull (about a third of the day) | tables after the last scan, h: no early upload |
|---|---|---|---|---|---|---|
| 48 | 2.35 | 0.77 | 2.19 | 0.83 | 0.83 | 1.64 |
| 96 | 4.71 | 0.86 | 2.66 | 0.98 | 0.98 | 2.6 |
| 128 | 6.28 | 0.93 | 2.98 | 1.1 | 1.1 | 3.25 |
| all | 46.3 | 2.43 | 10.66 | 13.48 | 17.38 | 19.58 |

The row 'all' uses the realready cost model (scale test, up to 1168 frames; docs/REAL_SESSION_RUN.md section 8 has 46 GB, 2.4 h, 13.6 / 17.5 / 19.7 h at 0.8777 MB per frame). The rows of N use this chain's fit.

### Fewer GPU jobs: the plan's own choice (about 45 min of SAM 3 per job, at least one per mode) against the 12 concurrent jobs the account allows

| N | GPU jobs (plan rule) | cluster hours | GPU hours | 12 GPU jobs: cluster hours | GPU hours |
|---|---|---|---|---|---|
| 48 | 2 | 0.97 | 0.78 | 0.77 | 2.19 |
| 96 | 2 | 1.27 | 1.26 | 0.86 | 2.66 |
| 128 | 2 | 1.47 | 1.57 | 0.93 | 2.98 |
| all | 12 | 2.43 | 10.66 | 2.43 | 10.66 |

Upload hours behind each strategy:

| N | early upload from the first plate, never idle | early upload only after each pull (about a third of the day) | no early upload |
|---|---|---|---|
| 48 | 0.17 GB left, 0.06 h | 0.17 GB left, 0.06 h | 2.35 GB left, 0.87 h |
| 96 | 0.34 GB left, 0.12 h | 0.34 GB left, 0.12 h | 4.71 GB left, 1.74 h |
| 128 | 0.45 GB left, 0.17 h | 0.45 GB left, 0.17 h | 6.28 GB left, 2.32 h |
| all | 29.83 GB left, 11.05 h | 40.36 GB left, 14.95 h | 46.3 GB left, 17.15 h |

## 3. N as degrees of azimuth per kept frame: what the real scans covered, and what a session scan at the same N would be

A scan of F frames kept down to N has about (azimuth swept) / (N - 1) degrees between kept frames, whatever F is; what the measurement covers is a range of that spacing, not of N. Measured here: 1.7 to 8.0 deg per kept frame (scan 212836 sweeps 376 deg, scan 213105 sweeps 213 deg). The projection for a session scan follows the guided protocol (one steep orbit and one low ring = 720 deg of azimuth; a free scan one orbit = 360 deg, `docs/REAL_SESSION.md` section 2) and is NOT a measurement: nobody has recorded a guided scan yet.

| N | scan 212836 measured, deg per kept frame | scan 213105 measured, deg per kept frame | session guided scan (720 deg), deg | session free scan (360 deg), deg | guided spacing against the measured range | same spacing on scan 212836 = N | same spacing on scan 213105 = N |
|---|---|---|---|---|---|---|---|
| 48 | 8.01 | 4.53 | 15.32 | 7.66 | COARSER than any measured | 26 | 15 |
| 96 | 3.96 | 2.24 | 7.58 | 3.79 | inside | 51 | 29 |
| 128 | 2.96 | 1.68 | 5.67 | 2.83 | inside | 67 | 39 |
