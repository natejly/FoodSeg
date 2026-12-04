commit_map_<YYYYMMDD>.tsv: local commit id (column 1) -> public commit id (column 2), oldest first, written by scripts/tools/push_clean.sh.
Docs, SEAL.json and the sealed-test record cite the LOCAL ids; the public remote branch carries the mapped ids (same trees, authors, dates; only attribution lines removed from messages).
The rewrite is deterministic: a later map reproduces the earlier rows (checked on every run); see docs/PUSH.md.
