#!/bin/bash
# Make an AUTOMATIC root for re-running the four automatic arms with the audited code (which saves the masks each run used): the inputs of an existing frozen root are linked (dump, dumpb, names8b, a5: read only)
# or copied (lists, cache = the A1 cloud cache, kcal_cache.json = the shared kcal fallback answers).  Runs on the login node (bash and cp only).
#   bash fm_prep_auto.sh SRC_ROOT AUTO_ROOT
set -euo pipefail
SRC=${1:?SRC_ROOT}; DST=${2:?AUTO_ROOT}
case "$(readlink -f -m "$DST")" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: $DST is inside a sealed tree"; exit 1;; esac
test ! -e "$DST/runs" || { echo "FATAL: $DST/runs exists"; exit 1; }
mkdir -p "$DST"
for d in dump dumpb names8b a5; do [ -e "$SRC/$d" ] && ln -sfn "$(readlink -f "$SRC/$d")" "$DST/$d"; done
cp -r "$SRC/lists" "$DST/lists"
[ -d "$SRC/cache" ] && cp -r "$SRC/cache" "$DST/cache"
[ -f "$SRC/kcal_cache.json" ] && cp "$SRC/kcal_cache.json" "$DST/kcal_cache.json"
echo "automatic root $DST prepared from $SRC"; ls "$DST"
