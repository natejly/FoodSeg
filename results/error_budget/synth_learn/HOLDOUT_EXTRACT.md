# Held-out feature extraction (extract-only)

Features written with the identical code path (`scripts/bouchet/synthlearn_extract.sbatch`, frozen harness `repo_fs`). They must never be used for training or selection. No metric was computed on them.

| set | scenes | output | job |
|---|---|---|---|
| v4 test (`nvpilot_v4_test/test`) | 50 (expect 175 items) | `$PROJ/resume_synthlearn/feats/test_v4/` | array 32968945 (0-4) |
| v3 test (`nvpilot_v3/test`) | 20 | `.../feats/test_v3test/` | array 32968931 (0-1) |
| v4 novel (`nvpilot_v4_test/novel`) | 30 | `.../feats/test_v4novel/` | array 32968932 (0-2) |

Merge + count-only check (scenes, csv rows, gt.json item count) runs as job 32969069 (afterany the three arrays); its log `$PROJ/resume_synthlearn/logs/slhomerge-32969069.out` prints only `COUNTS` lines.

No metric was computed.
