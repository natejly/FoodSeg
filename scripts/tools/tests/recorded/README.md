Real squeue / sacct output recorded on Bouchet (Slurm 25.11.8), 2026-12-04 13:19-13:24 EST, from my own tiny test jobs
(names cw_rec_*; job states only; the user id of "CANCELLED by" is replaced by 12345). One file = one poll of the shape that
cluster_wait.sh asks for: `#SQUEUE` is `squeue -h -u $USER -o '%i|%j|%T|%r|%M|%l'` (filtered to the cw_ names), `#SACCT` is
`sacct -n -P -X -j <ids> -o JobID,JobName,State,ExitCode,Elapsed,End`.

What the shapes show (all handled by the scripts, all replayed by tests/scenarios/real_replay.txt):
- a throttled array: running tasks are `ID_n` lines, all pending tasks are ONE line `ID_[3-6%2]` (throttle after the %),
  reason JobArrayTaskLimit; sacct lists finished and running tasks one by one and the pending ones as one `ID_[3-6%2]` record;
- a failed job: FAILED, exit code 3:0; a TIMEOUT job (limit 1:00, Elapsed 00:01:02, exit 0:0);
- a job whose dependency failed was CANCELLED by the scheduler within 4 s (kill_invalid_depend is on), state CANCELLED, exit 0:0, not left pending;
- `CANCELLED by <uid>` after scancel.
