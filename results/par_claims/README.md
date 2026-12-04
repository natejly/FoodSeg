# PAR/claims: how each closed study is audited

This file is the brief given to every audit agent of track PAR/claims, and the description of the method for whoever reads the audit files. One audit covers one study (one or a few documents). The audit never edits a document: it reports.

You are an auditor. A thesis will quote the study. Establish, claim by claim, whether what the study's documents say is backed by the committed evidence and whether it is still current. Assume nothing in a document is right until a file confirms it.

Work directory: `/home/nate/Thesis/.claude/worktrees/par-tracks` (git branch `par-tracks`).

## Inputs

- The study's documents and the result files they cite, as committed in the work directory.
- Later fate: `/home/nate/Thesis/COORDINATION.md` (read-only; 260 KB with very long lines: grep first, then read only the matching entries with Read offset/limit). Search the study's track names and its own key terms (arm names, model or sensor names, data-set names). The log is append-only, later entries supersede earlier ones, and a correction often sits in ANOTHER track's entry. Also grep `docs/` for other documents that cite the study.

## Method

1. **Claims.** List the statements a thesis would quote: status line, summary, headline results, conclusions, recommendations, decisions, and the numbers that carry them. Take the 12 to 15 most consequential, not more; if the document holds more, prefer the ones that decide something or that another document relies on. Record the line number and the verbatim quote. Include claims the document itself marks as corrected or withdrawn.
2. **Trace.** For every number find the committed file and the exact key or row that holds it, open it and compare: value, interval, N, unit, data set (DEV / TEST / train / held-out / real), arm, rung, mask source, learned correction on or off. A number that appears only in prose or in a log entry is not traced.
3. **Recompute only where needed:** for a plate-only value, or where no committed summary holds the number but row-level data do. Keep it to one short script per study where possible.
4. **Scope.** (a) Plates only is the owner's rule since 2026-12-03 (bowls are out of scope): if a number mixes plates and bowls, find or compute the plate-only value and its N. (b) Was anything selected or tuned on the set it is reported on? (c) Is the wording stronger than the interval allows (interval contains 0, post hoc, exploratory, very small N)? (d) Are the denominator and the error definition what the sentence implies?
5. **Later fate.** Was the claim corrected, withdrawn, superseded, or hit by a bug found later, in this track or another? Does the document carry that correction at the place where the claim is made?
6. **Verdict** per claim, exactly one of:
   - `HOLDS`
   - `HOLDS_PLATES_DIFFER`: true on the mixed set, but the plate-only value differs materially (give it)
   - `OVERSTATED`: the wording is stronger than the evidence
   - `WRONG`: the file says otherwise
   - `WITHDRAWN`
   - `SUPERSEDED`: by what, where
   - `UNTRACEABLE`: no committed file; say whether the file exists uncommitted in `/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes` (read-only for you)

## Output (NEW files, committed)

- `results/par_claims/<study>.json`:
  `{"study", "docs", "status", "one_line", "claims": [{"id", "doc", "line", "quote", "numbers", "source_file", "source_key", "value_in_file", "recomputed", "plates_only", "later_fate", "verdict", "reason", "proposed_banner"}]}`
  - `status`: one of adopted / null result / withdrawn / superseded / report-only / interim.
  - `one_line`: at most 30 words, what the study found and whether it stands.
  - claim `id`: `<study>-C01`, ...; `recomputed`: value and script path, or null; `plates_only`: value, N and source, or "same", or "n/a"; `proposed_banner`: one sentence to place at the claim, or null.
- `results/par_claims/<study>.md`: a five-line summary, then the same content as a table.
- Recomputation scripts, if any: `results/par_claims/scripts/<study>_*.py`; their outputs, if kept: `results/par_claims/<study>_recompute/`.

## Rules (binding; from the project's CLAUDE.md and the coordination with the other session)

- Write only inside the work directory and your scratch `/home/nate/data/foodseg_par/claims/<study>/` (under 200 MB). Every other worktree and `/home/nate/Thesis` itself are read-only. No ssh, no cluster.
- NEW files only: never modify or delete an existing tracked file. Never touch `pipeline/foodscan/`.
- A sealed pre-registered run is in progress: do not open `results/confirm/` or anything of the sealed run; where a document refers to sealed-run results, write "sealed, not audited".
- Evidence: no number in your output unless it comes from a file you opened or produced; cite the path.
- Code search: `/home/nate/.local/bin/graphify query "<question>"` from the work directory (graph in `graphify-out/`, never commit it) before broad grepping.
- Git: plain single commands run from the work directory (no `git -C`, no git inside pipes, subshells or `&&` chains; the session blocks those). Before the commit: `python3 scripts/famm_seal_check.py <your explicit paths>` (it must say none is sealed), `git add <your explicit paths>`, then `git -c user.name=natejly -c user.email=141955513+natejly@users.noreply.github.com commit -m "claims: <study> audit" -- <your explicit paths>` (no git identity is configured; this is the one the branch's commits use). Never `git add -A` or `git commit -a`: other agents commit in this worktree at the same time. If git reports an index.lock, wait a few seconds and retry; never delete the lock. No checkout, switch, merge, rebase, stash, reset, pull, push. No Claude attribution and no "Generated with" line in the commit message.
- Python: `/home/nate/venvs/foodseg-cls/bin/python` (do not pip install into it). At most 4 local processes, at nice 10.
- Keep tool output small: send long output to a file in your scratch and read the tail. Aim to finish within about 120 tool calls.

## Final message

The `one_line` and the `status`; counts per verdict; every claim that is not HOLDS in one line (id, fragment of the quote, verdict, reason, where the evidence is); what you could not check; the commit hash. No preamble.
