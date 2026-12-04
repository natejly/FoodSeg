# Rehearsal 2 (code 1bf568b6, both pipelines, one guided and one free slot, both stage orders)

The final design of `scripts/real_session/run_session.sh` on the cluster: the two real scans of `docs/REAL_CHECK.md` as a one-plate SAMPLE session (`data/real_session/sample2/{items,scans}.csv`; the first scan in the guided slot, the second in the free slot), jobs 35734375-35734385,
session `sample_session2`, capture tags G00 (guided) and F00 (free), `--rehearsal` (the A2 and A3 gates are reported, not enforced). Chain wall time 54.4 min for 2 scans (499 frames); GPU 0.31 GPU-h (five GPU jobs, 1114 s).

| file | what |
|---|---|
| `SUMMARY.md`, `per_scan_log.{md,csv}`, `failed_scans.{md,csv}`, `tables/<frozen\|shipped>/<automatic\|masks-first>/tables.{md,json}` | what the command writes for the owner (SAMPLE sheets: no verdict is a result) |
| `reproduce.{md,json}` | the four item measurements of every pipeline x order against `results/frozen/real/real_table.md` (automatic) and `results/famm/real` (masks-first): all four combinations PASS, max abs difference 0.000000 mL |
| `adapter_check.{md,json}` | the sealed `read_runner_results` against the corrected adapter on the 8 fetched result files: 8 of 8 identical |
| `runs/{automatic,masks-first}/<arm>/real/*.json` | the runner's result files as fetched (no masks, no images) |
| `stage_times.csv`, `accounting.psv`, `gpu_markers.txt`, `sizes.json`, `stage_status.json`, `submissions.log`, `plan.json`, `queue_waits.psv` | seconds per stage and cell, sacct of the chain, GPU types, bytes per intermediate directory, how far each scan got, the plan |
| `COSTS.md`, `scaletest/` | the cost report (`scripts/real_session/rehearsal_report.py`) and the scale-test logs it reads |
| `armcheck/` | the arm-label check: the same inputs run under the swapped arms (guided scan under SEG / BASE, free scan under FROZEN1 / CAP): the items are identical to the arms of the chain in 4 of 4 cells, only wall-clock fields differ |
| `mrepro/` | the masks-first step re-run on the ORIGINAL masks: both FROZEN1 result files equal `results/famm/real/m` at full precision |
| `dump_compare.txt` | the SAM 3 dump of the plate scan on an RTX PRO 6000 Blackwell and on an H200 against the dump behind the committed real tables (`scripts/real_session/dump_compare.py`) |
| `restart_test.md` | a chain submitted again after the CAP and BASE cells were deleted: only those cells were recomputed, bit-identical lift and masks, same tables |

The scans, dumps and masks stay on the cluster (`/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/`, purged after 30 days).
