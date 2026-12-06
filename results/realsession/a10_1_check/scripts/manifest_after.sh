#!/bin/bash
# E8: the clean extraction is unchanged after all runs and the tests: sha256 of every regular file now against the manifest taken before the first run; new files; the two links that were added.
. "$(dirname "$0")/env.sh"
OUT=$CK/c7_extraction_unchanged.txt
( cd $R && find tool_7ecf718a -type f -print0 | sort -z | xargs -0 -n 200 nice -n 10 sha256sum > logs/manifest_after.sha256 )
{
echo "E8: the extraction $CP after every run of this check (tool runs, audit runs, the tests, PAR's independent check) against the manifest taken before the first run"
echo "regular files before: $(wc -l < $R/logs/manifest_before.sha256); after: $(wc -l < $R/logs/manifest_after.sha256)"
if diff -q $R/logs/manifest_before.sha256 $R/logs/manifest_after.sha256 > /dev/null; then echo "manifest of sha256 before == after: IDENTICAL (no file changed, none added, none removed)"; echo "RESULT PASS"; else echo "manifest differs:"; diff $R/logs/manifest_before.sha256 $R/logs/manifest_after.sha256 | head -20; echo "RESULT FAIL"; fi
echo "manifest sha256 before $(sha256sum < $R/logs/manifest_before.sha256 | cut -d' ' -f1); after $(sha256sum < $R/logs/manifest_after.sha256 | cut -d' ' -f1)"
# added after the first strict comparison failed on ONE bytecode cache (see c7_pycache_probe.txt): the same comparison classified; the strict result above stays in the record
$PY -I "$(dirname "$(readlink -f "$0")")/classify_manifest.py" $R/logs/manifest_before.sha256 $R/logs/manifest_after.sha256
echo "__pycache__ folders or .pyc files in the extraction: $(find $CP -name '__pycache__' -o -name '*.pyc' | wc -l); .pytest_cache folders: $(find $CP -name '.pytest_cache' | wc -l)"
echo "symlinks in the extraction: $(find $CP -type l | wc -l): the 2 of the archive and the 2 added by MAIN:"
find $CP -type l -printf '   %P -> %l\n' | sort
} > $OUT
cat $OUT
