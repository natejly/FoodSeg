#!/bin/bash
# usage: bash runstep.sh NAME      (SHEET = the command file whose block 'env' is run first, default: run_sheet_commands.sh next to this script; BLOCKS = the file that holds the block NAME, default: SHEET)
# Runs the block '#### STEP NAME' after the block 'env' in one shell with bash -e, so that the printed sheet is what is executed; prints the clock before and after and exits with the block's status (64: no such block).
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
ENVF=${SHEET:-$HERE/run_sheet_commands.sh}
F=${BLOCKS:-$ENVF}
NAME=${1:?block name}
T=$(mktemp "${TMPDIR:-/tmp}/a11_step_${NAME}_XXXXXX.sh")
sed -n '/^#### STEP env$/,/^#### END env$/p' "$ENVF" | grep -v '^#### ' > "$T"
N0=$(wc -l < "$T")
sed -n "/^#### STEP $NAME\$/,/^#### END $NAME\$/p" "$F" | grep -v '^#### ' >> "$T"
if [ "$(wc -l < "$T")" -le "$N0" ]; then echo "no block named $NAME in $F" >&2; rm -f "$T"; exit 64; fi
echo "[runstep $NAME $(date '+%F %T %Z')]"
bash -e "$T"
rc=$?
echo "[runstep $NAME rc=$rc $(date '+%F %T %Z')]"
rm -f "$T"
exit $rc
