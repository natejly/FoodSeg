commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv: local commit id (column 1) -> public commit id (column 2), oldest first, written by scripts/tools/push_clean.sh; a map is never overwritten.
The three maps written before that naming rule are named commit_map_<YYYYMMDD>.tsv (commit_map_20261204.tsv, commit_map_20261206.tsv, commit_map_20261207.tsv) and keep their names.
Docs, SEAL.json and the sealed-test record cite the LOCAL ids; the public remote branch carries the mapped ids (same trees, authors, dates; only attribution lines removed from messages).
The rewrite is deterministic: a later map reproduces the earlier rows (checked on every run); see docs/PUSH.md.
