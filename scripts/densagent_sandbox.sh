#!/usr/bin/env bash
# Run a command (default: an interactive bash) for ONE density-agent item with only that item's run dir (writable), food_ref.py and the
# sanitized tables visible, no network, no home directory, no /tmp/densagent_private (truth, scans, naming, keys), no repo, no results.
#   scripts/densagent_sandbox.sh A1_gt tune it_06eaada436 [command ...]
# Needs bubblewrap. Python runtime = system /usr (food_ref.py is stdlib only). If the agent PROCESS itself (not only its shell tool) runs
# inside, add --share-net and bind its own binaries read-only.
set -euo pipefail
ARM=$1; SPLIT=$2; ITEM=$3; shift 3
RUN=/tmp/densagent_run
D="$RUN/runs/$ARM/$SPLIT/$ITEM"
[ -d "$D" ] || { echo "no such run dir: $D" >&2; exit 1; }
exec bwrap --unshare-all --die-with-parent --new-session \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
  --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run \
  --ro-bind "$RUN/food_ref.py" "$RUN/food_ref.py" --ro-bind "$RUN/data" "$RUN/data" \
  --bind "$D" "$D" --chdir "$D" --setenv HOME "$D" --setenv PATH /usr/bin:/bin \
  "${@:-bash}"
