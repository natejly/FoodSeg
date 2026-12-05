#!/bin/bash
# Fetch what the development comparison of amendment A5 (docs/REAL_SESSION_PREREG.md, point 9) needs from the cluster scratch.  READ ONLY on the cluster; the sanctioned ssh form (RS_SSH overrides it),
# one short call per step, tar over ssh (no scp), no python on the login node.  About 22 MB for the validation plates, a few hundred kB for the two real scans.
#
#   bash scripts/real_session/idmatch_fetch_dev.sh CACHE_DIR [--only val|real]
#
# val   the frames.jsonl of the 95 T2 validation scans ($S/valcap/T2/scans/<scene>/), then, for the candidate frames of rule REF of every scene (python3 -m eval.realsession_idmatch_dev fetch-list), the
#       ground-truth label maps + instances.json of those scans (gt/masks/), the saved label maps of the automatic FROZEN1 runs ($S/valdev/main/runs/FROZEN1/val/<scene>.masks/) and, for amendment A5.2,
#       the lift files of the FROZEN1 runs of both orders ($S/valdev/main|m/runs/FROZEN1/val/<scene>.lift.npz, 1.3 MB each); into CACHE_DIR/scans/...
#       (the layout `eval.realsession_idmatch_dev` reads).  The run trees under $S/valdev are purged about 2027-01-03 (scratch: 30 days): after that this needs a re-run of the validation chain (docs/VAL_DEV_TABLE.md),
#       which saves the masks (`eval.frozen_run.keep_masks`) and costs GPU time.
# real  the reference-frame label maps of the two real rehearsal scans (one per scan and arm, `eval.realsession_idmatch refmask-list` on the click file and the rehearsal's fetched folder) from
#       $S/realready/sessions/sample_session2/root/runs/<arm>/real/<scan>.masks/ and, for amendment A5.2, the lift files (<scan>.lift.npz) of both orders (root, root_m); into CACHE_DIR/real/refmasks/.
# Environment: RS_REMOTE_S (the scratch root), REHEARSAL_FETCH (default /home/nate/data/foodseg_main/realready/sample_session2/out/fetch), REHEARSAL_ID (default sample_session2).
set -uo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
S=${RS_REMOTE_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
export PYTHONPATH="$REPO/pipeline:${PYTHONPATH:-}"
read -ra SSH_CMD <<< "${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}"
rssh() { timeout "${RS_SSH_TIMEOUT:-570}" "${SSH_CMD[@]}" bouchet "$@"; }
[ $# -ge 1 ] || { sed -n '2,/^set -uo/p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' | head -n -1; exit 64; }
CACHE=$(readlink -f -m "$1"); shift
ONLY=all
while [ $# -gt 0 ]; do case $1 in --only) ONLY=$2; shift 2;; *) echo "unknown option $1"; exit 64;; esac; done
case $ONLY in all|val|real) ;; *) echo "--only val|real"; exit 64;; esac
mkdir -p "$CACHE"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
fetch() {   # fetch LIST_FILE REMOTE_DIR LOCAL_DIR: one tar stream of the listed paths (relative to REMOTE_DIR); a path that does not exist is skipped by tar and reported by the count
  local list=$1 remote=$2 local_dir=$3
  mkdir -p "$local_dir"
  rssh "cd $remote && tar -c --ignore-failed-read -T - 2>/dev/null" < "$list" | tar -x -C "$local_dir" || return 1
  local want got=0 f; want=$(wc -l < "$list")
  while IFS= read -r f; do [ -f "$local_dir/$f" ] && got=$((got + 1)); done < "$list"
  echo "fetched $got of $want files into $local_dir"
  [ "$got" -eq "$want" ]
}

if [ "$ONLY" = all ] || [ "$ONLY" = val ]; then
  ROWS=$REPO/results/frozen/val/rows_items.csv
  python3 - "$ROWS" > "$TMP/scenes.txt" <<'PY'
import csv, sys
print("\n".join(sorted({r["scene"] for r in csv.DictReader(open(sys.argv[1])) if r["arm"] == "FROZEN1"})))
PY
  sed 's|^\(.*\)$|valcap/T2/scans/\1/frames.jsonl|' "$TMP/scenes.txt" > "$TMP/list_frames.txt"
  fetch "$TMP/list_frames.txt" "$S" "$CACHE/scans" || { echo "STOP: the frames.jsonl files could not be fetched (the control master?)"; exit 7; }
  python3 -m eval.realsession_idmatch_dev fetch-list --lifts --cache "$CACHE" --rows "$ROWS" > "$TMP/list_masks.txt" || exit 1       # the lift files of both orders (A5.2) come with the label maps: about 240 MB
  fetch "$TMP/list_masks.txt" "$S" "$CACHE/scans" || { echo "STOP: some ground-truth masks or saved label maps are missing on the cluster (purged scratch?)"; exit 8; }
fi
if [ "$ONLY" = all ] || [ "$ONLY" = real ]; then
  RFETCH=${REHEARSAL_FETCH:-/home/nate/data/foodseg_main/realready/sample_session2/out/fetch}
  RID=${REHEARSAL_ID:-sample_session2}
  python3 -m eval.realsession_idmatch refmask-list --kind all --fetch "$RFETCH" --items "$REPO/data/real_session/sample2/items.csv" --scans "$REPO/data/real_session/sample2/scans.csv" \
      --scans-root "${REHEARSAL_SCANS_ROOT:-/home/nate/Thesis/lidarsim_data/real2}" --regions "$REPO/results/realsession/idmatch/regions_rehearsal.csv" > "$TMP/list_real.txt" || exit 1
  fetch "$TMP/list_real.txt" "$S/realready/sessions/$RID" "$CACHE/real/refmasks" || { echo "STOP: the rehearsal's label maps could not be fetched"; exit 8; }
fi
echo "done: $CACHE"
