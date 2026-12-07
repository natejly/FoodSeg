#!/usr/bin/env bash
# Clean push of the task branch to its own remote branch (see docs/PUSH.md).
#
#   scripts/tools/push_clean.sh [--tip REV] [--branch NAME] [--dry-run] [--new-only] [--keep-clone] [--report FILE]
#
# 1. safety scan of everything the range origin/main..TIP would publish (secrets, personal data, size, licence-restricted data,
#    files that must not be in git); any blocker stops the run. It REFUSES (exit 4) when no owner e-mail address is configured
#    (PUSH_CLEAN_OWNER_EMAILS or ~/.config/pushclean/owner_emails) or a tracked list is unusable;
# 2. in a FRESH clone under /tmp (never in this repository) rewrite the commit messages of that range (drop every
#    "Co-Authored-By: Claude" and "Generated with [Claude Code]" line) and replace each blob of scripts/tools/push_clean_redact.tsv
#    by its copy with the owner's address replaced by REDACTED; nothing else changes (trees, authors, committers and dates are
#    untouched), so the rewrite is deterministic and a later run on a longer branch reproduces the same public ids for the old commits;
# 3. verify the rewrite (trees equal except the redacted blobs, which must be exactly the redaction; earlier maps reappear in full;
#    a final scan of the REWRITTEN range finds no owner address), write the local-id -> public-id map to results/provenance/
#    commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv; REFUSES, before any push (also --dry-run), if that file exists with other content;
# 4. push <new tip>:refs/heads/<branch> to the remote (no force, no tags, never main), check with git ls-remote.
#
# The local branch, the worktree and every local ref are only READ.  --dry-run does everything except the map and the push.
set -euo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES GIT_COMMON_DIR

TIP_ARG=""; BRANCH=""; DRY=0; NEW_ONLY=0; KEEP=0; REPORT=""
ALLOWED_URL_RE='^(https://github\.com/|git@github\.com:)natejly/FoodSeg(\.git)?$'
while [ $# -gt 0 ]; do
  case "$1" in
    --tip) TIP_ARG="$2"; shift 2;;
    --branch) BRANCH="$2"; shift 2;;
    --dry-run) DRY=1; shift;;
    --new-only) NEW_ONLY=1; shift;;        # refuse if the remote branch already exists (first publication)
    --keep-clone) KEEP=1; shift;;
    --report) REPORT="$2"; shift 2;;
    -h|--help) sed -n '2,20p' "$0"; exit 0;;
    *) echo "unknown argument: $1" >&2; exit 64;;
  esac
done
die() { echo "push_clean: REFUSED: $*" >&2; exit 1; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LIB="$HERE/push_clean_lib.py"
REDACT_LIST="$HERE/push_clean_redact.tsv"      # tracked: blobs that hold an owner address and are redacted in the public copy
ALLOW_LIST="$HERE/push_clean_allow.tsv"        # tracked: pinned exceptions (sha256 of the exact token + path)
SRC="$(git -C "$HERE" rev-parse --show-toplevel)"
COMMON="$(cd "$SRC" && cd "$(git rev-parse --git-common-dir)" && pwd)"
[ -f "$LIB" ] || die "missing $LIB"
[ -f "$REDACT_LIST" ] || die "missing $REDACT_LIST"
[ -f "$ALLOW_LIST" ] || die "missing $ALLOW_LIST"

if [ -z "$BRANCH" ]; then BRANCH="$(git -C "$SRC" symbolic-ref --short HEAD)" || die "detached HEAD: pass --branch"; fi
if [ "$BRANCH" = "main" ] || [ "$BRANCH" = "master" ]; then die "never push main/master with this script"; fi
TIP="$(git -C "$SRC" rev-parse --verify "${TIP_ARG:-HEAD}^{commit}")"          # frozen once: everything below uses this id
URL="$(git -C "$SRC" remote get-url origin)"
[[ "$URL" =~ $ALLOWED_URL_RE ]] || die "origin URL '$URL' is not the owner's repository (edit ALLOWED_URL_RE if the repo moved)"
DAY="$(date -u +%Y%m%d)"                     # the UTC date, whatever the machine's time zone
if [ -z "$REPORT" ]; then REPORT="/tmp/pushclean_scan_${DAY}.md"; fi
echo "push_clean: branch=$BRANCH tip=$TIP url=$URL dry_run=$DRY"

# ---- remote state (authoritative: ls-remote, nothing is fetched into local refs) -----------------------------------------
BASE="$(git -C "$SRC" ls-remote "$URL" refs/heads/main | cut -f1)"
[ -n "$BASE" ] || die "cannot read remote main (network / credentials?)"
git -C "$SRC" cat-file -e "$BASE^{commit}" 2>/dev/null || die "remote main $BASE is not in the local object store: run 'git fetch origin main' once"
REMOTE_BR="$(git -C "$SRC" ls-remote "$URL" "refs/heads/$BRANCH" | cut -f1)"
if [ -n "$REMOTE_BR" ] && [ "$NEW_ONLY" = 1 ]; then die "remote branch $BRANCH already exists ($REMOTE_BR) and --new-only was given"; fi
MB="$(git -C "$SRC" merge-base "$BASE" "$TIP")" || die "no merge base between remote main and the tip"
N_OLD="$(git -C "$SRC" rev-list --count "$BASE..$TIP")"
[ "$N_OLD" -gt 0 ] || die "nothing to publish (range $BASE..$TIP is empty)"
[ "$(git -C "$SRC" rev-list --merges --count "$BASE..$TIP")" = 0 ] || die "merge commits in the range: the id mapping supports linear history only"
echo "push_clean: remote main=$BASE merge-base=$MB commits=$N_OLD remote-branch=${REMOTE_BR:-<absent>}"

# ---- 1. safety scan -----------------------------------------------------------------------------------------------------
echo "push_clean: [1/4] scanning every object of $BASE..$TIP"
set +e
python3 -I "$LIB" scan --git-dir "$COMMON" --base "$BASE" --tip "$TIP" --out "$REPORT" --redact-list "$REDACT_LIST" --allow-list "$ALLOW_LIST"
rc=$?
set -e
[ "$rc" != 4 ] || die "the scan refused to run (no owner e-mail address configured, or a tracked list is unusable: see the message above); nothing was pushed"
[ "$rc" = 0 ] || die "blockers found (see $REPORT); nothing was pushed"

# ---- 2. rewrite in a fresh clone (never here) ---------------------------------------------------------------------------
echo "push_clean: [2/4] rewriting commit messages and redacting the listed blobs in a fresh clone"
CLONE="$(mktemp -d "/tmp/pushclean_${DAY}_XXXXXX")"
case "$CLONE" in "$SRC"/*|"$COMMON"/*) die "clone path inside the repository";; esac
cleanup() { if [ "$KEEP" = 1 ]; then echo "push_clean: clone kept at $CLONE"; else rm -rf "$CLONE"; fi; }
trap cleanup EXIT
# --shared: borrow the objects (the disk is tight); --no-checkout: no working files at all
git clone --quiet --shared --no-checkout "$COMMON" "$CLONE/repo"
CG="$CLONE/repo/.git"
[ "$(cd "$CLONE/repo" && git rev-parse --absolute-git-dir)" != "$COMMON" ] || die "clone resolves to the main repository"
[ "$(cd "$CLONE/repo" && git rev-parse --show-toplevel)" != "$SRC" ] || die "rewrite step would run in the main work tree"
cgit() { git -C "$CLONE/repo" "$@"; }
# HEAD on an empty-tree commit so the clone has a clean (empty) work tree; the rewritten ref is a separate branch
ETREE="$(cgit mktree </dev/null)"
EMPTY="$(cgit -c user.name=pushclean -c user.email=pushclean@localhost commit-tree "$ETREE" -m empty)"
cgit update-ref refs/heads/pc_empty "$EMPTY"
cgit symbolic-ref HEAD refs/heads/pc_empty
cgit update-ref refs/heads/pc_work "$TIP"
# the redacted copy of every listed blob is written into the clone (never into this repository); the index filter swaps only those
python3 -I "$LIB" redact-prepare --git-dir "$CG" --redact-list "$REDACT_LIST" --out "$CLONE/redact_map.tsv" || die "preparing the redaction failed"
(cd "$CLONE/repo" && FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --index-filter "python3 -I '$LIB' indexfilter --map '$CLONE/redact_map.tsv'" \
   --msg-filter "python3 -I '$LIB' msgfilter" -- "$BASE..pc_work") >"$CLONE/filter.log" 2>&1 \
  || { tail -5 "$CLONE/filter.log" >&2; die "git filter-branch failed"; }
NEWTIP="$(cgit rev-parse refs/heads/pc_work)"
echo "push_clean: local tip $TIP -> public tip $NEWTIP"

# ---- 3. verify + map ----------------------------------------------------------------------------------------------------
echo "push_clean: [3/4] verifying"
PROV="$SRC/results/provenance"
MAPNAME="commit_map_${DAY}_${NEWTIP:0:8}.tsv"    # UTC date + first 8 hex digits of the PUBLIC tip: every publication has a file name of its own
MAP="$PROV/$MAPNAME"
MAPTMP="$CLONE/$MAPNAME"
# a map is never overwritten: a file of that name is acceptable only if it holds exactly the map computed now (the same tip run again)
map_clash() { { [ -e "$MAP" ] || [ -L "$MAP" ]; } && ! cmp -s "$MAPTMP" "$MAP"; }
PREV=()
if [ -d "$PROV" ]; then
  for f in "$PROV"/commit_map_*.tsv; do
    if [ -e "$f" ]; then PREV+=(--prev-map "$f"); fi     # earlier maps (also today's): every pair must reappear unchanged
  done
fi
python3 -I "$LIB" verify --git-dir "$CG" --base "$BASE" --old-tip "$TIP" --new-tip "$NEWTIP" --map "$MAPTMP" --redact-list "$REDACT_LIST" ${PREV[@]+"${PREV[@]}"} \
  || die "verification failed; nothing was pushed"
if map_clash; then die "map $MAP already exists with different content; a map is never overwritten (nothing was pushed)"; fi
if [ -n "$REMOTE_BR" ]; then
  cgit fetch --quiet "$URL" "refs/heads/$BRANCH:refs/remotes/pc_remote/$BRANCH"
  cgit merge-base --is-ancestor "$REMOTE_BR" "$NEWTIP" || die "remote branch $BRANCH ($REMOTE_BR) is not an ancestor of the new tip: the push would not be a fast-forward"
  echo "push_clean: remote branch is an ancestor of the new tip (fast-forward)"
fi

# ---- 4. push ------------------------------------------------------------------------------------------------------------
if [ "$DRY" = 1 ]; then
  echo "push_clean: dry run complete: public tip would be $NEWTIP (map not written to the repository, nothing pushed)"
  exit 0
fi
echo "push_clean: [4/4] pushing $NEWTIP to refs/heads/$BRANCH"
cgit -c push.followTags=false push --no-follow-tags "$URL" "$NEWTIP:refs/heads/$BRANCH"
# the push went through: record the map (even if the checks below fail), never over another file
mkdir -p "$PROV"
if map_clash; then die "map $MAP appeared with other content while the push ran and was not overwritten (the push went through: public tip $NEWTIP; run again with --tip $TIP to record the map)"; fi
if [ -e "$MAP" ]; then echo "push_clean: map $MAP already holds exactly this content (left untouched)"; else cp "$MAPTMP" "$MAP"; fi
if [ ! -e "$PROV/README.md" ]; then
  cat >"$PROV/README.md" <<'README'
commit_map_<UTC date YYYYMMDD>_<first 8 hex digits of the public tip>.tsv: local commit id (column 1) -> public commit id (column 2), oldest first, written by scripts/tools/push_clean.sh; a map is never overwritten.
Docs, SEAL.json and the sealed-test record cite the LOCAL ids; the public remote branch carries the mapped ids (same trees, authors, dates; only attribution lines removed from messages).
The rewrite is deterministic: a later map reproduces the earlier rows (checked on every run); see docs/PUSH.md.
README
fi
GOT="$(git -C "$SRC" ls-remote "$URL" "refs/heads/$BRANCH" | cut -f1)"
[ "$GOT" = "$NEWTIP" ] || die "remote ref is $GOT, expected $NEWTIP (map was written to $MAP)"
if [ "$(git -C "$SRC" ls-remote "$URL" refs/heads/main | cut -f1)" != "$BASE" ]; then
  echo "push_clean: note: remote main differs from the value seen at start (not touched by this script)"
fi
echo "push_clean: DONE remote $BRANCH = $NEWTIP; map $MAP"
echo "push_clean: commit the map with: git commit -m '<msg>' -- results/provenance"
