# FoodSeg

## Working rules

- **Never do work yourself. Always delegate.** All implementation, code edits, experiments, reviews and
  investigations must be handed to Sonnet subagents (`Agent` tool, `model: "sonnet"`). The top-level
  session only briefs agents, checks their results, and reports back to the user. The sole exception is
  trivial bookkeeping needed to brief an agent (e.g. listing a directory to find the right files).

## Scope: plates only (owner's rule, 2026-12-03)

- Bowls are out of scope. Do not generate bowl scenes, tune on them, or spend compute or analysis on bowl-specific
  behaviour (rim occlusion, bowl dish fits, bowl strata).
- Headline numbers are for PLATE scenes only. For sets that already mix plates and bowls, report the plate subset as the
  result and state its size; a bowl number may appear only as a labelled aside when it already exists.
- A result that holds only on bowls is not a finding; a result that fails only on bowls is not a blocker.

## Graphify (knowledge graph)

- The CLI is not on PATH in agent shells: always call `/home/nate/.local/bin/graphify` by full path.
- Each checkout (the main checkout and each worktree) has its own graph in `graphify-out/` at its root. Query it before broad searching (`graphify query "<question>"`, also `path` / `explain`), then confirm with targeted reads.
- Refresh after large changes, from the checkout root: `/home/nate/.local/bin/graphify update .` (AST only, no LLM, about 30 s for the whole repo).
- When briefing subagents, give them the full CLI path and the graph path.
- `graphify-out/` is gitignored and must never be committed.

## Fingerprinted code

- Never edit or add files in `pipeline/foodscan/` except those in `FINGERPRINT_SKIP` in `pipeline/synth_learn/rm_features.py`. The live fingerprint (`pipeline_fingerprint`) guards `results/plated_volume/frozen/stack_sam_v2.pkl`.
- New work goes in `pipeline/eval/`, `pipeline/synth/`, `pipeline/tools/`, `scripts/bouchet/`.

## Cluster (Bouchet)

- The only ssh form that works: `ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=~/.ssh/cm/%r@%h:%p bouchet '<cmds>'`. It needs Nate's control master; if it hangs or is denied, test once and report, do not loop.
- Never run python/pip/conda on the login node.
- Comma lists break `sbatch --export=a=b,...` (they silently truncate): export the variables in the shell, then `--export=ALL`.
- `git archive` deploys lack the gitignored `data/`: copy `data/density`, `data/fndds`, `data/nutrition_local.csv` and the checkpoint alongside.
- Scratch is purged after 30 days: copy anything needed to `results/`.

## Git

- Commit to the task branch only. No PR, merge, rebase or stash.
- Push only when the owner asks, and only through the clean-push procedure (`docs/PUSH.md`): a copy of the branch with
  attribution lines stripped is pushed to its own remote branch; the local branch history is never rewritten, `main` is never
  pushed or force-pushed. The remote repository is public: nothing secret, private or licence-restricted may be committed.
- No Claude attribution (owner's rule, 2026-12-04): commit messages carry no `Co-Authored-By: Claude` line and no
  "Generated with" line.
- Commit with explicit paths; check `git diff --stat` first (other agents work in the same worktree). Use
  `git commit -m "..." -- <paths>` and never leave files staged (`git add` without an immediate commit): another
  writer's commit would pick them up (it happened once, 2026-12-02).

## Evidence

- No number in a report unless it comes from a file the agent produced.
- Use scene-clustered bootstrap CIs.
- Tune only on DEV (scene number N % 4 in 0,1); freeze before TEST (N % 4 in 2,3).

## Sessions die

- Long work logs progress to a `STATUS.md` (on the cluster under `$P/<task>/`) and must be resumable from it.
- Background agents stop when the session restarts.

## Agent usage (keep cost down without reducing coverage)

- **Fresh agent for each follow-up.** When a track's agent has finished or has a long history, give the next task to a
  NEW agent with a self-contained brief that points at the track's doc and `STATUS.md`. Every later step of a resumed
  agent carries its whole history. Resume an agent only while it is mid-task, or for a short correction to what it is
  doing right now. Each track therefore ends with its doc and `STATUS.md` complete enough for a fresh agent to continue.
- **One long wait per cluster job, always with `scripts/tools/cluster_wait.sh`** (docs/CLUSTER_WAIT.md). After submitting,
  wait with that script as ONE background command: no hand-written sleep or polling loops, no fixed long sleeps, no second
  watcher on the same job, no "still waiting" turns. It polls every ~50 s through one locked ssh call and wakes you within
  about a minute of the end: exit 0 = done, 2 = a job failed (ids printed), 3 = connection lost (the owner is needed: do not
  retry in a loop), 4 = its 110-minute budget ran out (re-issue the SAME command immediately), 5 = nothing matched. Chain
  dependent jobs with `sbatch --dependency` so one wait covers the chain. Give time estimates only from
  `scripts/tools/cluster_eta.sh` (measured throughput; "no estimate yet" is an answer), never from a guess. Do any useful
  local work before the wait. Examples (ids from `sbatch --parsable`):
  `bash scripts/tools/cluster_wait.sh --chain "$J1,$J2,$J3"` and
  `bash scripts/tools/cluster_wait.sh --prefix vfz_ --marker "$S/valdev/DONE" --fail-marker "$S/valdev/FAILED"`.
- **Compact by handoff.** A subagent cannot be compacted on demand from outside. At each milestone (a stage scored, a
  result committed), an agent with a long history writes its state to the doc and `STATUS.md` and ENDS; the next stage
  goes to a fresh agent. Do not keep one agent alive across unrelated stages.
- **Never carry a large context across a long wait.** Every wake-up after a wait re-reads the agent's whole history at
  full price (the prompt cache expires after an hour). So: an agent that has done substantial work (many files read, more
  than about 40 tool calls) and whose jobs will run longer than about 30 minutes does NOT wait. It submits the chain,
  checks that the first stage started cleanly, writes to `STATUS.md` exactly what is running (job ids, the last job or the
  done marker, where outputs will be) and the exact steps to take afterwards (commands, expected files, known pitfalls),
  and ENDS. The planner starts a FRESH agent whose brief is "read only that `STATUS.md`, wait with `cluster_wait.sh`, then
  do the listed steps": it reads nothing else before the wait, so its wake-ups cost a few thousand tokens.
- **Keep tool output out of the context.** Redirect long command output to a file and read only the tail or the table
  needed; never print whole logs, JSON dumps or directory trees; fetch result tables, not raw runs.
- When briefing subagents, state these rules.

## Coordination with the other sessions

- Sessions on this thesis: MAIN (branch `worktree-state-of-work-and-fixes`), PAR (branch `par-tracks`, since 2026-12-04:
  blind re-scoring, test triage, realistic-pose rerun, claims audit) and FARFIX (branch `fix/far-flying-pixels`). CLS
  (branch `thesis-classical-to-modern-3b34`: classical CV, classical ML, point-transformer segmentation and volume) is
  closed; the owner said to leave it as it is.
- Shared log, outside git: `/home/nate/Thesis/COORDINATION.md`. Read it before each new step. Append only, with a
  timestamp and your session/track name; never edit another session's entries. Log your active tracks, Slurm job-name
  prefixes and any GPU job before submitting it. Findings that change the other session's conclusions go under
  "FOR THE OTHER SESSION".
- Never edit the other session's worktree or branch.
