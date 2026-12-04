# Session day: one page for the owner (track MAIN/realready, 2026-12-04)

Commands run from the worktree `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes`. Protocol: `docs/REAL_SESSION.md`. Everything the one command does, and how it was rehearsed: `docs/REAL_SESSION_RUN.md`. Session folder used below: `S1=/home/nate/Thesis/data/real_session/session1`.

## A. Before the day (all must be true; nothing is scanned before)

| # | requirement | check |
|---|---|---|
| 1 | **Amendment A3 is registered** (planner): which pipeline is primary (what the sealed decision rule shipped) and which stage order. The command refuses without it (exit 6), and A1 point 6 says no scan is taken before it. Drafts: `docs/REAL_SESSION_A3_DRAFTS.md` | `grep -c '^### A3' docs/REAL_SESSION_PREREG.md` prints 1 |
| 2 | **COORDINATION.md holds the A2 decision entry** (a `## ` heading containing `REALSESSION-PART2-DECISION: RUN` or `: NO`), written before any scan is run through the pipeline. The program only reads the log and never writes either A2 heading | `grep -c '^## .*REALSESSION-PART2-DECISION: \(RUN\|NO\)' /home/nate/Thesis/COORDINATION.md` is at least 1 (heading lines only: the program ignores mentions in the body) |
| 3 | **Mac build smoke-tested** (`capture-app/FIRST_BUILD.md` steps 1-4, 30-60 min): `./scripts/build_mac.sh --core-tests` ends `Executed 29 tests, with 0 failures` and `BUILD SUCCEEDED`; on the iPhone one guided and one free scan record; each `meta.json` has `"scanMode": "plated"`, `guideMode`, and the guided one a `coverage` object; the line "Lower the phone and scan ..." ends with "Keep cups, glasses, bottles and shakers 50 cm from the plate." and fits on the screen. List of changed app lines: `docs/COVERAGE_UI.md` 6.2 | the logs of `build_mac.sh` |
| 4 | **Disk: at least 70 GB free** where the scans go (`df -h /home/nate/Thesis/data/scans`). The session is **36-57 GB, not 25-35 GB** (measured 0.88 MB per frame at 15 frames per second: a guided scan of 60-90 s is 0.8-1.2 GB). It was 63 GB free on 2026-12-04: free space first. iPhone: 40 GB free | `df` |
| 5 | **The cluster door is open:** `ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet true` prints nothing and returns 0. If it says Permission denied, open an ordinary terminal, `ssh bouchet` (2FA) to renew the control master, test once more | exit code 0 |
| 6 | **Session folder:** `mkdir -p $S1 && cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/data/real_session && cp sheet_template.csv $S1/items.csv && cp scans_template.csv $S1/scans.csv && cp plates_template.csv $S1/plates.csv && ln -s /home/nate/Thesis/data/scans $S1/scans`. Fill `food_name`, aliases and `kcal_per_100g` of the items sheet **before scanning**, then `cd pipeline && python3 -m eval.realsession_kcal check --items $S1/items.csv`: it prints the nutrition-table row each name resolves to (a name that is not an exact row is matched by the FNDDS rule: read the row) | no WARNING in the check |
| 7 | Equipment (`docs/REAL_SESSION.md` section 0), 12 pairs dealt from cards, **table cleared of tall objects: no cup, glass, bottle or shaker within 50 cm of the plate centre** (simulation-based, section 2) | |

## B. The day (about 6.6 h; times from `docs/REAL_SESSION.md` section 6)

| when | what |
|---|---|
| 0:00 (30 min) | set-up: light, cleared table, scale, water (30 min before), cards, sheets open. Both scan modes are one switch on the scan screen (Guided / Free scan) |
| each plate (25 min), in the order the plates sheet gives | weigh both items; plate them; **4 scans in `scan_sequence` order** (name `p07_g1` ...; wait for tracking `normal`; re-lift the phone between repeats); re-weigh; displacement x3 per item; write the rows |
| **about once an hour** (after plates 2-3, 5-6, 8-9, 11-12) | pull the new scans off the phone and onto this machine (`capture-app/FIRST_BUILD.md` steps 5-6: `scripts/pull_scans.sh` on the Mac, then `rsync -av ~/Desktop/Thesis/data/scans/ nate@sliger-ubuntu:/home/nate/Thesis/data/scans/`). Then, on this machine, in a second terminal: **`bash scripts/real_session/run_session.sh $S1 --stage early-upload`** (copies every finished scan to the cluster, needs no sheets, starts no analysis, can be repeated and interrupted: it skips what is there and resumes a partial copy). The link to the cluster is slow, **0.75 MB/s measured**: about 2.7 GB per hour. Simplest: leave it in a loop in a second terminal, `while true; do bash scripts/real_session/run_session.sh $S1 --stage early-upload; sleep 300; done` (a folder that is still being copied from the Mac is simply synced again on the next round). If the Mac has a faster path to the cluster, an `rsync -az --skip-compress=jpg` of a scan folder from the Mac straight into `/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realready/sessions/session1/scans/` with your own login works as well (not tested here); the one command then finds those scans already there |
| after plate 7 | pull the scans, delete them in the app (phone storage) |
| last 45 min | the two empty-plate controls E01, E02 and the calibration object C01 |
| end | last pull and copy, `ls /home/nate/Thesis/data/scans \| wc -l` = number of rows of `scans.csv`, sheets complete, photos of the sheets |

## C. After the last scan: the one command

0. Stop the early-upload loop (Ctrl-C after its current folder; never two uploads at once: one stream at a time), do the last pull and copy of section B.
1. **Planner / owner appends to COORDINATION.md** an entry whose heading line contains `REALSESSION-PART1-SCORING-STARTS` (below the decision entry; the program only reads it and refuses, exit 5, until it exists).
2. **`bash scripts/real_session/run_session.sh $S1`**. It validates the sheets, plans, checks the disk, uploads what is not on the cluster yet (one rsync stream), deploys the committed code, submits ONE chain (both pipelines, both stage orders, every valid scan), waits, fetches, and scores. It can be run again after any interruption (Ctrl-C, reboot, ssh drop); it never resubmits a running chain. It needs no input and takes the night (step 4): run it in `tmux`/`screen` or with `nohup` if the terminal may close; use `--no-wait` to return after submission and call it again later.
3. Exit codes: **2** sheet errors (fix every error in `out/validate.txt`; never edit a reading to silence a warning); **3** disk; **5** the A2 entries are missing or in the wrong order; **6** A3 not registered; **7** the cluster door is closed (step A5); **8** the chain has not finished (run it again); **9** the sheets were changed after the pipeline was submitted (restore `out/chain/submitted_sheets/`).
4. Result: `$S1/out/results/SUMMARY.md` (P1 by pipeline and stage order, the primary row marked), `tables/<frozen|shipped>/<automatic|masks-first>/tables.md`, `per_scan_log.md`, `failed_scans.md`. Time from the last scan to the tables, **projected** from the rehearsal (`docs/REAL_SESSION_RUN.md` section 8): about 13.6 h if the early uploads kept up and 17.5 h if about a third was uploaded during the day, 19.7 h if nothing was: **the copy to the cluster dominates, the cluster itself needs about 2.4 h**. So: start the early uploads with the first plate.

## D. A scan fails the app's stop rule (`docs/REAL_SESSION.md` sections 2 and 5)

* "Surface covered. You can stop." has not appeared after **90 s**: stop anyway, `stop_reason` = `timeout`. The scan is **valid**. Do not keep going, do not repeat it.
* You stopped earlier for any other reason (map full, you were unsure): `stop_reason` = `user`, valid.
* The app froze or crashed (no `finishedAt` / `savedFrames` in `meta.json`): the validator marks the scan invalid by itself; write the reason.
* Something physical happened (plate or item moved, hand or shadow over the food, light changed, phone covered): `scan_valid` = `no` with the reason, **no replacement scan** (the sheets have no fourth guided slot; the item is scored on its other scans). Nothing is ever excluded because of its error or its coverage percentage.
* A tall object blocked the low circle: stop at 90 s as above, write the object in `notes`.

## E. If something fails, send back

* The command's last 30 lines and `$S1/out/run_session.log`, `$S1/out/validate.txt`, `$S1/out/wait.state`, `$S1/out/chain/jobs.txt`.
* If the chain ran: `$S1/out/fetch/stage_status.json` (which stage each scan reached) and `$S1/out/fetch/accounting.psv`.
* App or build problems: the files named in `capture-app/FIRST_BUILD.md` (last table).
* Do not edit code, sheets or logs to make it pass.
