# CLUSTER_WAIT: one shared wait script and one ETA script for Bouchet jobs

The cluster finishes faster than agents' guesses, and every agent had its own 10-minute sleep loop. Now all agents use two
tested scripts: `scripts/tools/cluster_wait.sh` (wakes you within about a minute of the end) and `scripts/tools/cluster_eta.sh`
(finish estimates from measured throughput). Run the wait as ONE background command right after submitting
(ids from `sbatch --parsable`); the harness wakes you when it exits.

    bash scripts/tools/cluster_wait.sh --jobs "$J1,$J2"        # plain / array ids; --chain for a dependency chain (stages in order)
    bash scripts/tools/cluster_wait.sh --prefix vfz_ --marker "$S/valdev/DONE" --fail-marker "$S/valdev/FAILED"
    bash scripts/tools/cluster_eta.sh  --jobs "$J1"            # also --chain, --prefix

Options: `--ignore-fail` (list failures, do not stop), `--max-minutes N` (default 110, max 115), `--interval S` (default 50 s,
minimum 15), `--down-minutes N` (default 10), `--eta` (ETA also on exit 2), `--state-file PATH` (summary rewritten at every
poll, readable without ssh), `--recent-minutes N` (with `--prefix`: also jobs of it that ended in the last N min, default 10;
used only when nothing of the prefix is queued, and sacct's window omits jobs cancelled before they became eligible: prefer ids).

| exit | meaning | next step |
|---|---|---|
| 0 | every watched job left the queue with no failure state, or the marker exists | continue |
| 2 | a job ended FAILED / TIMEOUT / NODE_FAIL / OUT_OF_MEMORY / CANCELLED, is pending with DependencyNeverSatisfied, or the fail marker exists (ids, names, states printed; an array reports its first failed task while the others still run) | read the failed job's log |
| 3 | no consistent answer from the cluster for more than `--down-minutes`, or ssh says `Permission denied` twice (control master gone) | tell the owner (Duo login); never loop |
| 4 | time budget used up; the ETA is printed | run the SAME command again at once |
| 5 | nothing matched (wrong id or prefix) | fix it |

The output is at most 12 lines: elapsed time, counts by state, failed ids, and for exit 4 the ETA; times carry their zone
(cluster EST / this machine CST).

**A bad poll never ends a wait.** A job counts as finished only when `sacct`, asked in the same ssh call, reports a terminal
state for it. An empty or failing squeue, an ssh timeout or a truncated answer is retried (this is how an empty squeue during a
scheduler outage once made a watchdog submit a second array); if it persists the script ends with exit 3, never with "done".

**The shared connection.** One poll is ONE ssh call (`squeue` filtered to the watched ids, `test -e` for markers, and `sacct`
only when a job left the queue, an array's unfinished count changed, or on every 8th poll; measured about 0.4 s per quiet poll).
All scripts on this machine take one `flock` (`/tmp/cluster_wait_ssh.lock`) around the call, so the single control connection
never sees two sessions; each call follows a 0-1.5 s random pause, runs under `timeout` (30 s), and polls are 50 s +-10 % apart.
The ssh form is the one that works: `ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'`.

**Measured** (live smoke, `tests/recorded/live_smoke_2026-12-04.txt`): woken 4 s after a failing job ended, 8 s after a 90 s job, 31 s after a
4-task array (bound: one poll interval); one quiet poll = one ssh call of about 0.4 s.

**Sealed runs.** The remote command only runs `squeue -o '%i|%j|%T|%r|%M|%l'`, `sacct -o JobID,JobName,State,ExitCode,Elapsed,End`
and `test -e`: ids, names, states, exit codes and times. It never reads a job's output, score or log, so waiting on `frz_*` /
`fm_*` jobs reveals nothing of a sealed result (the test suite checks the remote text for file-reading commands).

**ETA.** For an array: "N of M tasks done, median task time T, about X min left at the current concurrency", from the median
`Elapsed` of the COMPLETED tasks, the tasks running now (credited with their elapsed time) and pending, packed greedily onto
the running slots. `--chain` adds the stages. Nothing finished (or nothing running) prints "no estimate yet"; a single plain
job only gets its time-limit bound. Quote times only from this output.

**Tests:** `bash scripts/tools/tests/run_tests.sh` (about 40 s, no cluster): a stub `ssh` runs the real remote command against stub
squeue / sacct that replay shapes recorded on Bouchet (`tests/recorded/`, `tests/scenarios/`): normal completion, failing array
task, DependencyNeverSatisfied, markers, scheduler hiccups, connection down / denied / flaky, timeout with ETA, prefix, no-match,
lock serialisation, accounting lag. Needs bash 4.4+, GNU date / flock / timeout, any awk.
