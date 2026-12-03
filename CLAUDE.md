# FoodSeg

## Working rules

- **Never do work yourself. Always delegate.** All implementation, code edits, experiments, reviews and
  investigations must be handed to Sonnet subagents (`Agent` tool, `model: "sonnet"`). The top-level
  session only briefs agents, checks their results, and reports back to the user. The sole exception is
  trivial bookkeeping needed to brief an agent (e.g. listing a directory to find the right files).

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

- Commit to the task branch only. No push, PR, merge, rebase or stash.
- Commit with explicit paths; check `git diff --stat` first (other agents work in the same worktree).

## Evidence

- No number in a report unless it comes from a file the agent produced.
- Use scene-clustered bootstrap CIs.
- Tune only on DEV (scene number N % 4 in 0,1); freeze before TEST (N % 4 in 2,3).

## Sessions die

- Long work logs progress to a `STATUS.md` (on the cluster under `$P/<task>/`) and must be resumable from it.
- Background agents stop when the session restarts.

## Coordination with the second session

- Two Claude sessions work on this thesis: MAIN (branch `worktree-state-of-work-and-fixes`) and CLS (branch
  `thesis-classical-to-modern-3b34`: classical CV, classical ML and point-transformer segmentation and volume).
- Shared log, outside git: `/home/nate/Thesis/COORDINATION.md`. Read it before each new step. Append only, with a
  timestamp and your session/track name; never edit another session's entries. Log your active tracks, Slurm job-name
  prefixes and any GPU job before submitting it. Findings that change the other session's conclusions go under
  "FOR THE OTHER SESSION".
- Never edit the other session's worktree or branch.
