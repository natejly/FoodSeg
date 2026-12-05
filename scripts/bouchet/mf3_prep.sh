#!/bin/bash
# MF3D EASY-single: prepare $ROOT (= $S/mf3d) on the cluster.  LOGIN-NODE SAFE: bash, mkdir, cp, ln, sha256sum, cut, tail, grep, diff only; NO python.
#   bash scripts/bouchet/mf3_prep.sh <codedir>      (codedir = the deployed code dir: it holds results/mf3d/plan/{plan.json,assets_easy.jsonl,rows.tsv,ids.txt,collision_links.tsv})
#   - creates the layout  plan collision gen T2 T6 var qa qa_gate lists ctl logs rejected state/{done,dead,attempts}  under $ROOT
#   - copies the five plan files to $ROOT/plan; REFUSES to overwrite a plan file whose content (sha256) differs from the deployed one
#   - builds $ROOT/collision from collision_links.tsv (header line, then: object id <TAB> source collision file <TAB> link name; ids can contain spaces) with symbolic links;
#     REFUSES (and links nothing) if one target is missing: a missing cache would start CoACD (about 1.5 min per asset) inside a render
#   - checks that ids.txt = the first column of rows.tsv and that every id is an EASY id (s998000-s998999)
#   env: MF3_ROOT (default $S/mf3d), S (scratch root)
set -uo pipefail
S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
ROOT=${MF3_ROOT:-$S/mf3d}
CODE=${1:-${CODE:?usage: mf3_prep.sh <codedir>}}
SRC=$CODE/results/mf3d/plan
FILES="plan.json assets_easy.jsonl rows.tsv ids.txt collision_links.tsv"
fail() { echo "REFUSED: $*" >&2; exit 1; }
for f in $FILES; do [ -s "$SRC/$f" ] || fail "missing or empty $SRC/$f"; done
sha() { sha256sum < "$1" | cut -d' ' -f1; }
cut -f1 "$SRC/rows.tsv" | diff -q - "$SRC/ids.txt" > /dev/null || fail "ids.txt differs from the first column of rows.tsv"
if grep -qvE '^s998[0-9]{3}$' "$SRC/ids.txt"; then fail "ids.txt holds an id outside s998000-s998999"; fi
if [ -n "$(sort "$SRC/ids.txt" | uniq -d)" ]; then fail "ids.txt holds a duplicate id"; fi
for f in $FILES; do
  if [ -e "$ROOT/plan/$f" ] && [ "$(sha "$SRC/$f")" != "$(sha "$ROOT/plan/$f")" ]; then
    fail "$ROOT/plan/$f exists with different content (sha256 $(sha "$ROOT/plan/$f"), deployed $(sha "$SRC/$f")): a plan is never overwritten"
  fi
done
# every collision target must exist before anything is linked
MISSING=0; NLINK=0
while IFS=$'\t' read -r OBJ SRCF LINK || [ -n "${OBJ:-}" ]; do
  [ -z "${OBJ:-}" ] && continue
  case "$LINK" in ""|*/*) echo "bad link name '$LINK' (object '$OBJ')" >&2; MISSING=$((MISSING + 1)); continue;; esac
  if [ ! -e "$SRCF" ]; then echo "missing collision file: $SRCF (object '$OBJ')" >&2; MISSING=$((MISSING + 1)); fi
  NLINK=$((NLINK + 1))
done < <(tail -n +2 "$SRC/collision_links.tsv")
[ "$MISSING" -eq 0 ] || fail "$MISSING collision files missing or bad link names (see above); nothing was created"
[ "$NLINK" -ge 1 ] || fail "collision_links.tsv has no link"
mkdir -p "$ROOT"/plan "$ROOT"/collision "$ROOT"/gen "$ROOT"/T2 "$ROOT"/T6 "$ROOT"/var "$ROOT"/qa "$ROOT"/qa_gate "$ROOT"/lists "$ROOT"/ctl "$ROOT"/logs "$ROOT"/rejected \
  "$ROOT"/state/done "$ROOT"/state/dead "$ROOT"/state/attempts || fail "cannot create the layout under $ROOT"
for f in $FILES; do [ -e "$ROOT/plan/$f" ] || cp "$SRC/$f" "$ROOT/plan/$f" || fail "cannot copy $f"; done
DONE_LINKS=0
while IFS=$'\t' read -r OBJ SRCF LINK || [ -n "${OBJ:-}" ]; do
  [ -z "${OBJ:-}" ] && continue
  DST=$ROOT/collision/$LINK
  if [ -L "$DST" ]; then
    [ "$(readlink "$DST")" = "$SRCF" ] || fail "link $DST points to $(readlink "$DST"), not to $SRCF"
  elif [ -e "$DST" ]; then
    fail "$DST exists and is not a link"
  else
    ln -s "$SRCF" "$DST" || fail "cannot link $DST"
  fi
  DONE_LINKS=$((DONE_LINKS + 1))
done < <(tail -n +2 "$SRC/collision_links.tsv")
echo "mf3_prep: $ROOT ready: plan files $(for f in $FILES; do printf '%s ' "$f"; done)| $(wc -l < "$ROOT/plan/ids.txt") scenes | $DONE_LINKS collision links"
