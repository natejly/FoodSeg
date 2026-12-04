# Upload of the derived folders over the real link (run_session.sh --stage early-upload --subsample N on the two real scans, one stream, rsync -az --skip-compress=jpg)

Seconds are as the script logged them (wall clock of the rsync, one folder at a time); MiB are bytes / 1048576; the shared ssh connection also carried this track's own short queue checks during the transfers (other tracks' use of it is not known).

| N | scan | MiB | s | MiB/s |
|---|---|---|---|---|
| 48 | 20261017_212836_scan | 41 | 65 | 0.63 |
| 48 | 20261017_213105_scan | 39 | 51 | 0.76 |
| 96 | 20261017_212836_scan | 81 | 109 | 0.74 |
| 96 | 20261017_213105_scan | 78 | 141 | 0.55 |
| 128 | 20261017_212836_scan | 108 | 162 | 0.67 |
| 128 | 20261017_213105_scan | 104 | 153 | 0.68 |

All 6 transfers: 451 MiB in 681 s = 0.66 MiB/s = 0.69 MB/s (track MAIN/realready measured 0.70-0.73 MiB/s = 0.75 MB/s for the full scans).

