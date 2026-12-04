# Clean push (public remote `github.com/natejly/FoodSeg`)

Push only when the owner asks, and only with `scripts/tools/push_clean.sh`. Never `git push` the task branch directly, never push `main`, never force.

## What the script does
1. Resolves the tip once, reads remote `main` with `git ls-remote`, and scans every object of `origin/main..tip` (every blob the range introduces, not only the
   tip tree, plus all commit messages and identities). Any blocker stops the run before anything is rewritten or sent.
2. In a fresh `git clone --shared` under `/tmp` (never in this repository) runs `git filter-branch --msg-filter` over `origin/main..tip`. It changes only
   commit messages: every `Co-Authored-By: Claude...` line (any case, any address) and every `Generated with [Claude Code]` line goes, plus the blank lines
   left at the end. Trees, parent order, author, committer and both dates are untouched, so the rewrite is deterministic: a later run on a longer branch gives
   the same public ids for the old commits and the next push is a fast-forward.
3. Verifies the copy commit by commit (count, tip tree, headers, messages equal the filtered originals, zero attribution text, merge base, earlier maps
   reproduced), writes `results/provenance/commit_map_<YYYYMMDD>.tsv` (local id, public id).
4. Pushes `<new tip>:refs/heads/<branch>` (no force, no tags), then checks `git ls-remote`. Commit the map afterwards with explicit paths.

## Why local history is not rewritten
Docs, `results/confirm/sealed/SEAL.json` and the sealed-test record cite LOCAL commit ids, and other agents commit in the worktree. The local branch, worktree
and refs are only read. The public branch carries the mapped ids; look them up in the map.

## Run
`scripts/tools/push_clean.sh --dry-run` (everything except the map and the push), then `scripts/tools/push_clean.sh` (`--tip REV` to freeze a commit, `--new-only` for a
first publication, `--keep-clone` to inspect the copy). The scan report goes to `/tmp/pushclean_scan_<date>.md`. Exit is non-zero on any problem.

## Blockers (the run refuses)
Credential patterns (HF `hf_`, `sk-`, `AIza`, GitHub, AWS, Slack, private keys, bearer or cookie values, quoted literal `api_key/token/password` values);
`.env`, ssh keys, `.pem/.key`, `.netrc`; an e-mail address other than a `users.noreply.github.com` or Anthropic noreply address outside vendor and licence
files (the owner's personal address always); a commit identity that is not the noreply one; a blob over 50 MB; `graphify-out/`, virtualenvs, caches,
`.DS_Store`; Madima23 files (a madima or realval path holding `.obj .mtl .npy .npz .xlsx` or an image outside `plots/`/`figures/`); more than 3 new mesh files
(`.obj .glb .ply .stl ...`); a remote branch that is not an ancestor of the new tip. Not blockers, but listed in the report: blobs over 10 MB, new archives,
IP addresses, home and cluster-account paths with "already in main?", derived plots and renders. The licence of third-party sources is in `docs/OPEN_ASSETS.md`;
synthetic renders are derivatives of CC BY-NC (MetaFood3D) and CC BY / CC0 assets and are published as figures only.

First publication, 2026-12-04: local tip `66ecae75` (485 commits) became public tip `f71eeb16` on `worktree-state-of-work-and-fixes`.
