# Clean push (public remote `github.com/natejly/FoodSeg`)

Push only when the owner asks, and only with `scripts/tools/push_clean.sh`. Never `git push` the task branch directly, never push `main`, never force.

## What the script does
1. Resolves the tip once, reads remote `main` with `git ls-remote`, and scans every object of `origin/main..tip` (every blob the range introduces, not only the
   tip tree, plus all commit messages and identities). Any blocker stops the run before anything is rewritten or sent. The scan also **refuses to run** (exit 4,
   nothing is scanned) when it does not know the owner's address, see "The owner's address" below.
2. In a fresh `git clone --shared` under `/tmp` (never in this repository) runs `git filter-branch` over `origin/main..tip` with two filters. The message filter
   removes every `Co-Authored-By: Claude...` line (any case, any address) and every `Generated with [Claude Code]` line, plus the blank lines left at the end.
   The index filter replaces each blob of the redaction list (below) by its redacted copy. Nothing else changes: trees, parent order, author, committer and both
   dates are untouched. The rewrite is deterministic, so a later run on a longer branch gives the same public ids for the old commits and the next push is a
   fast-forward.
3. Verifies the copy commit by commit (count, headers, messages equal the filtered originals, zero attribution text, merge base; trees equal except at the
   redacted blobs, which must be exactly the redaction; a final scan of the rewritten range finds no owner address; every earlier map reproduced in full), computes the map
   (local id, public id) and its file name (see "The map file" below) and **refuses**, before anything is pushed (a `--dry-run` too), when a file of that name
   already exists with other content.
4. Pushes `<new tip>:refs/heads/<branch>` (no force, no tags), writes the map to `results/provenance/` (never over an existing file), then checks `git ls-remote`.
   Commit the map afterwards with explicit paths.

## The map file (a map is never overwritten)
Name: `results/provenance/commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv`, for example `commit_map_20261208_1a2b3c4d.tsv`. The date is the UTC
date at the start of the run (`date -u`, whatever the machine's time zone; the default scan report `/tmp/pushclean_scan_<UTC date>.md` carries the same date); the 8
digits are those of the PUBLIC tip the run computes. So, from this rule on, two publications do not share a file name, neither on the same day nor on two branches
(a chance coincidence of the 8 digits is caught by the refusal below). The earlier rule
named the map `commit_map_<YYYYMMDD>.tsv` with the date of the machine's local time zone and wrote it with a plain copy, so a second publication on the same day
would have overwritten the first map (the third publication avoided that by hand with `TZ=UTC`).

The tool never overwrites a map. After the verification and before anything is pushed (also in a `--dry-run`) it works out the target name and looks at it:
- no such file: the run goes on and the map is written after the push;
- a file with exactly the bytes of the new map (the same tip run again): the run goes on and the file is left untouched;
- anything else under that name (other content, or a link that points nowhere): the run **refuses** (exit 1, "map ... already exists with different content",
  nothing was pushed).

After the push the tool looks once more and stops with an error if such a file has appeared in between. The push has then gone through: remove or rename that file
and run the tool again with the same `--tip` (the rewrite is deterministic, the push is a no-op, the map is written).

The three maps written before this rule keep their names and are not renamed or rewritten: `commit_map_20261204.tsv` (first publication), `commit_map_20261206.tsv`
(second) and `commit_map_20261207.tsv` (third). Every run reads every `commit_map_*.tsv` as an earlier map, whatever its name pattern, and requires its pairs to
reappear unchanged; a later map of the same branch therefore holds every pair of the earlier ones. Within one day the order of the names no longer shows the order
of the publications: the newest map is the longest one.

## The owner's address (never published, never exempted)
The tool has to know which address is the private one, and the source must not say: there is **no default address in the code**. Owner addresses come only from
the environment variable `PUSH_CLEAN_OWNER_EMAILS` (comma separated) when that variable is set, and otherwise from the file `~/.config/pushclean/owner_emails`
(one address per line, mode 600, outside any repository). If neither yields at least one address, or an entry is not an address, or the file cannot be read,
the scan **refuses to run**: non-zero exit and a clear message (fail closed). A tracked list that is missing or malformed refuses in the same way.

What is searched, always, bytes and case-insensitive: every blob the range introduces (binary files too), every commit object (author, committer, message and any
other header) and every path name. Nothing exempts the owner's address: not a vendor or licence path, not a noreply look-alike, not a reserved test domain, not
`PUSH_CLEAN_ALLOW_EMAIL_RE`, not the allow list. In a commit message, an author or a committer field, or a path name it is always a blocker. The only exception is
a blob of the redaction list, below. Report and console never print the address: the owner's address is replaced by `[owner address]`, other addresses are masked.

## The redaction list `scripts/tools/push_clean_redact.tsv`
Columns: blob id, path, reason. It names old versions of files that contain an owner address and that are already part of the local history, which is never
rewritten because documents, `SEAL.json` and the sealed-test record cite the local commit ids. Today it lists the one blob of `scripts/tools/push_clean_lib.py` that
held the address as the default value of `PUSH_CLEAN_OWNER_EMAILS` (commit `6554ef5b`, never published).

In the fresh clone each listed blob is replaced by a blob whose content is the original with **every occurrence of an owner address replaced by the literal
`REDACTED`**. So the public copy of the listed blobs differs from the local one, and every commit whose tree holds a listed blob gets a new tree and, with all its
descendants, a new public id. Commits that hold no listed blob come out bit-identical, so everything published earlier keeps its public id. Nothing else is ever
redacted: an owner address in a blob that is not on the list (or at another path than the listed one, or in a copy of a listed blob under a second name), in a
commit message, an author or committer field or a path name stays a blocker. Add a row only for a blob the scan report names (it prints blob id and path, never the
address); the list is reviewed like code.

Step 3 checks the result on what the clone really holds, not on what the rewrite meant to do. For every commit pair the public tree equals the local tree except at
paths whose local blob is on the list, and there the public blob equals the redaction of the local blob byte for byte (same file mode); a listed blob that the local
tree holds must be redacted in the public tree. Then a final scan of the rewritten range (every blob it introduces, every commit object, every path name) must find
zero owner addresses, otherwise the tool dies before any push. Finally every pair of every earlier `results/provenance/commit_map_*.tsv` must reappear unchanged in
the new map, besides the fast-forward check against the remote branch.

## Reserved test domains (information, not blockers)
An e-mail address whose domain is reserved for documentation and testing is listed in the report as information: `example.com`, `example.org`, `example.net` and
their sub-domains; the top-level names `.example`, `.test`, `.invalid`, `.localhost`; and `localhost`. The test is on the domain boundary: `notexample.com`,
`example.com.evil.io`, `test.com` are not reserved and stay blockers. A commit identity that is not a `users.noreply.github.com` address is a blocker as before.

## The pinned allow list `scripts/tools/push_clean_allow.tsv`
Columns: kind (`email` or `credential`), sha256 of the exact matched token (an e-mail address is lower-cased first), path, reason, date. An entry allows **only that
exact token at that path**: the same token at another path, another token at the same path, or the other kind stays a blocker. A blob that sits under several paths
needs an entry for each path. The file holds hashes, never the token itself, and the owner's address can never be allowed here. Entries are added only after a
check: a fake key of a unit test under `pipeline/tests/` that is assigned to a fake / dummy / test name (or passed to `monkeypatch.setenv`) and neither contains nor is
contained in a real key; an e-mail address only when its local part is a role mailbox (a help desk), not a person. The old variable `PUSH_CLEAN_ALLOW_EMAIL_RE` is
still read (default: nothing allowed) and is not used.

## Why local history is not rewritten
Docs, `results/confirm/sealed/SEAL.json` and the sealed-test record cite LOCAL commit ids, and other agents commit in the worktree. The local branch, worktree
and refs are only read. The public branch carries the mapped ids; look them up in the map.

## Run
`scripts/tools/push_clean.sh --dry-run` (everything except the map and the push), then `scripts/tools/push_clean.sh` (`--tip REV` to freeze a commit, `--new-only` for a
first publication, `--keep-clone` to inspect the copy). The scan report goes to `/tmp/pushclean_scan_<UTC date>.md`. Exit is non-zero on any problem (the library's own
codes: 2 blockers, 3 verification failed, 4 refused).

## Blockers (the run refuses)
Credential patterns (HF `hf_`, `sk-`, `AIza`, GitHub, AWS, Slack, private keys, bearer or cookie values, quoted literal `api_key/token/password` values) unless pinned
in the allow list; `.env`, ssh keys, `.pem/.key`, `.netrc`; an e-mail address other than a `users.noreply.github.com` or Anthropic noreply address, a reserved test
domain or a pinned one, outside vendor and licence files; the owner's address anywhere (the rules above); a commit identity that is not the noreply one; a blob over
50 MB; `graphify-out/`, virtualenvs, caches, `.DS_Store`; Madima23 files (a madima or realval path holding `.obj .mtl .npy .npz .xlsx` or an image outside
`plots/`/`figures/`); more than 3 new mesh files (`.obj .glb .ply .stl ...`); a remote branch that is not an ancestor of the new tip. Not blockers, but listed in the
report: blobs over 10 MB, new archives, IP addresses, home and cluster-account paths with "already in main?", derived plots and renders, reserved-domain addresses,
pinned exceptions that were used. The licence of third-party sources is in `docs/OPEN_ASSETS.md`; synthetic renders are derivatives of CC BY-NC (MetaFood3D) and
CC BY / CC0 assets and are published as figures only.

## Tests
`bash scripts/tools/tests/run_tests.sh push_clean` runs the toy-repository cases (a bare local remote, the real script and library, an invented owner address at a
reserved domain; about 2 minutes). `python3 scripts/tools/tests/run_mutants.py` puts hand-made defects into the new logic (redaction skipped, case-sensitive match,
final scan skipped, fail-open owner list, allow by path only or by token only, reserved-domain test without the dot, tree comparison skipped, map name with the local date or without the public tip, map refusal removed, ...) and every one of
them must make the suite fail.

First publication, 2026-12-04: local tip `66ecae75` (485 commits) became public tip `f71eeb16` on `worktree-state-of-work-and-fixes`.
Second publication, 2026-12-06 (time of the push: not recorded; COORDINATION.md entered it at 21:20 CST): local tip `9bba258d` (996 commits, 511 new) became public tip `c49034a3` on `worktree-state-of-work-and-fixes` (fast-forward of the first publication's `f71eeb16`); map `results/provenance/commit_map_20261206.tsv`.
Third publication, 2026-12-06 22:23 CST: local tip `014656de` (1033 commits, 37 new) became public tip `f3372b8a` on `worktree-state-of-work-and-fixes` (fast-forward of the second publication's `c49034a3`); map `results/provenance/commit_map_20261207.tsv` (UTC date: the tool ran with `TZ=UTC` so that the second map `commit_map_20261206.tsv`, the same CST day, was not overwritten).
Fourth publication, 2026-12-07 02:35 CST: local tip `eb17b341` (1208 commits, 175 new) became public tip `139e4254` on `worktree-state-of-work-and-fixes` (fast-forward of the third publication's `f3372b8a`; `main` untouched at `c1a97dab`); map `results/provenance/commit_map_20261207_139e4254.tsv` (1208 rows; named by the rule above, UTC date and the first 8 digits of the public tip; the three earlier maps, 485, 996 and 1033 pairs, reappeared unchanged). Scan 0 blockers, 8 warnings, 1 blob redacted; 478 commit messages changed, 503 attribution lines removed, 0 left; the final scan of the rewritten range found 0 owner addresses. Two test fixtures were pinned in the allow list after the planner's check, before this run (allow-list commit `eb17b341`, which is also the local tip): the two fake keys of `pipeline/tests/test_thinprior.py` (sha256 `c3eed2678322...`, assigned to `FAKE_KEY`, and `69c5bbf98710...`, passed to `monkeypatch.setenv`), each pinned at that path only; the planner compared both with the real key on 2026-12-07 by hash and substring (not equal, not containing it, not contained in it).
Fifth publication, 2026-12-07 05:53 CST: local tip `11812bfb` (1273 commits, 65 new) became public tip `8f266df5` on `worktree-state-of-work-and-fixes` (fast-forward of the fourth publication's `139e4254`; `main` untouched at `c1a97dab`); map `results/provenance/commit_map_20261207_8f266df5.tsv` (1273 rows; the four earlier maps, 485, 996, 1033 and 1208 pairs, reappeared unchanged). Scan 0 blockers, 8 warnings, 1 blob redacted; 478 commit messages changed, 503 attribution lines removed, 0 left; the final scan of the rewritten range found 0 owner addresses. The milestone of this publication is the pre-registration of the second sealed test, committed as a draft (`docs/CONFIRM2_PREREG.md`, commit `11812bfb`, the local tip), with the benchmark sheet and the programs of that test. The allow list and the redaction list were not changed for this run.
