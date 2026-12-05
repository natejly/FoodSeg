#!/bin/bash
# Self-test of scripts/bouchet/reapcheck.sh on a synthetic chain (a fixture under a temp dir: manifest rows, a chain log, stock / capture directories with chosen mtimes).
# Needs the same tools as reapcheck.sh (bash, jq, gawk, stat, find, sort, cmp, md5sum, date): run it on the Bouchet login node (no python needed) or anywhere they exist.
#   bash scripts/bouchet/reapcheck_selftest.sh        -> prints PASS or the differences, exit 0 / 1
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
for t in jq gawk stat find sort cmp md5sum date; do command -v $t > /dev/null || { echo "SKIP: $t not found"; exit 77; }; done
W=$(mktemp -d "${TMPDIR:-/tmp}/reapcheck_selftest.XXXXXX"); trap 'rm -rf "$W"' EXIT
T0=1796000000; GEN=$W/gen; CAP=$W/T2; QA=$W/qa; mkdir -p $GEN/scans $GEN/specs $GEN/raw $CAP/scans $CAP/specs $QA
ts() { TZ=Etc/GMT+5 date -d @$((T0 + $1)) -Is; }          # a chain-log timestamp with its offset (-05:00)
log() { echo "$(ts $1) [$2] $3" >> $W/STATUS.md; }
row() { # sid set status attempt t_row t_start t_end dish
  printf '{"scene": "%s", "set": "%s", "status": "%s", "attempt": %s, "t_row": %s, "dish": "%s", "gen": {"secs": 1, "t_start": %s, "t_end": %s, "job": "1_%s"}, "qa": {"status": "pass"}}\n' \
    $1 $2 $3 $4 $((T0 + $5)) $8 $((T0 + $6)) $((T0 + $7)) $4 >> $W/manifest.jsonl; }
setm() { touch -d @$((T0 + $2)) "$1"; }                     # set an mtime (seconds after T0)
gtjson() { echo "{\"items\": [{\"id\": 1, \"asset_id\": \"a\", \"volume_ml\": ${2:-5.5}}], \"total_volume_ml\": ${2:-5.5}, \"provenance\": {\"seed\": ${3:-1}, \"mesh_only\": {\"attempt\": 0}}}" > $1; }
specjson() { echo "{\"items\": [{\"id\": 1, \"asset_id\": \"a\", \"matrix_world\": [[1,0,0,${2:-0}],[0,1,0,0],[0,0,1,0],[0,0,0,1]]}]}" > $1; }
stock() { # sid gt spec raw_old raw_new scan_old scan_new spec_old spec_new   (all seconds after T0; the specs directory holds container.npz at spec_old, spec.json, distractor_0.npz at spec_new)
  local d=$GEN/scans/$1 s=$GEN/specs/$1 r=$GEN/raw/$1; mkdir -p $d $s $r
  echo x > $r/f0; echo x > $r/f1; setm $r/f0 $4; setm $r/f1 $5
  echo x > $d/f0; echo x > $d/f1; setm $d/f0 $6; setm $d/f1 $7
  echo x > $s/container.npz; setm $s/container.npz $8; echo x > $s/distractor_0.npz; setm $s/distractor_0.npz $9
  gtjson $d/gt.json; setm $d/gt.json $2; specjson $s/spec.json; setm $s/spec.json $3; }
cap() { # sid gt qa
  mkdir -p $CAP/scans/$1 $CAP/specs/$1; gtjson $CAP/scans/$1/gt.json; setm $CAP/scans/$1/gt.json $2; specjson $CAP/specs/$1/spec.json; echo x > $CAP/specs/$1/container.npz; echo x > $CAP/specs/$1/distractor_0.npz
  echo '{}' > $QA/$1.json; setm $QA/$1.json $3; }

# s900001 clean: one run [100,400], accepted at 420, capture rendered later
row s900001 fx accepted 0 420 100 400 plate; log 100 "w1 j1_1" "gen s900001 a0 set fx split t layout crowded seed 1 recipe v1 (timeout 40m)"; log 400 "w1 j1_1" "s900001 a0 generated in 300s"; log 421 "f j2" "s900001 a0 accepted (qa pass)"
stock s900001 399 300 200 390 380 399 250 300; cap s900001 1000 1100
# s900002 accepted twice (a1 then a0), reaped and regenerated after the first acceptance; capture rendered between the two instances
row s900002 fx accepted 1 520 150 500 plate; row s900002 fx accepted 0 3000 2100 2900 plate
log 100 "w1 j1_1" "gen s900002 a0 set fx split t layout crowded seed 1 recipe v1 (timeout 40m)"; log 150 "w1 j1_1" "s900002 a0 FAILED rc=124 after 2400s"; log 151 "w1 j1_1" "gen s900002 a1 set fx split t layout crowded seed 1001 recipe v1 (timeout 40m)"
log 500 "w1 j1_1" "s900002 a1 generated in 349s"; log 521 "f j2" "s900002 a1 accepted (qa pass)"; log 2000 "w9 j35644961_9" "reap stale claim s900002.a0 (job 1_1 gone)"; log 2100 "w3 j5_3" "gen s900002 a0 set fx split t layout crowded seed 1 recipe v1 (timeout 40m)"
log 2900 "w3 j5_3" "s900002 a0 generated in 800s"; log 3001 "f j2" "s900002 a0 accepted (qa pass)"
stock s900002 2899 2500 2300 2890 2850 2899 2400 2500; cap s900002 1000 1100
# s900003 claim released BEFORE the acceptance only (the reaper's designed use): code B, not excluded
row s900003 fx accepted 0 420 100 400 plate; log 50 "w9 j35644961_9" "reap stale claim s900003.a0 (job 1_2 gone)"; log 100 "w1 j1_1" "gen s900003 a0 set fx split t layout crowded seed 1 recipe v1 (timeout 40m)"; log 400 "w1 j1_1" "s900003 a0 generated in 300s"
stock s900003 399 300 200 390 380 399 250 300; cap s900003 1000 1100
# s900004 stock files rewritten long after the acceptance and the capture, no log line at all: E, W, C (gt and qa)
row s900004 fx accepted 0 420 100 400 plate; stock s900004 5000 300 200 390 380 399 250 300; cap s900004 1000 1100
# s900005 accepted a1, claim reaped after it, generation started after it, stock scan gone: B, Bafter, R, M
row s900005 fx accepted 1 420 100 400 plate; log 2000 "w9 j35644961_9" "reap stale claim s900005.a0 (job 1_3 gone)"; log 2100 "w3 j5_3" "gen s900005 a0 set fx split t layout crowded seed 1 recipe v1 (timeout 40m)"
# s900006 a rejected row written after the acceptance: A2
row s900006 fx accepted 0 420 100 400 plate; row s900006 fx rejected 0 900 600 800 plate; stock s900006 399 300 200 390 380 399 250 300; cap s900006 1000 1100
# s900007 only the stock raw frames are newer than the QA record: C:T2:qa
row s900007 fx accepted 0 420 100 400 plate; stock s900007 380 300 200 390 370 380 250 300; cap s900007 1000 385
# s900008 no capture at all: nothing to compare, no code
row s900008 fx accepted 0 420 100 400 bowl; stock s900008 399 300 200 390 380 399 250 300
# s900009 stock spec older than the generation window of the accepted run (an earlier instance's spec): W only
row s900009 fx accepted 0 420 100 400 plate; stock s900009 399 50 200 390 380 399 250 300; cap s900009 1000 1100
# s900010 never accepted (only rejected) but reaped: not part of the check; s900011 belongs to another set (SELECT)
row s900010 fx rejected 0 420 100 400 plate; log 60 "w9 j35644961_9" "reap stale claim s900010.a0 (job 1_4 gone)"
row s900011 other accepted 0 420 100 400 plate; stock s900011 5000 300 200 390 380 399 250 300
# content: s900012 stock and capture agree; s900013 the capture shows another volume and placement (a different instance)
row s900012 fx accepted 0 420 100 400 plate; row s900013 fx accepted 0 420 100 400 plate
stock s900012 399 300 200 390 380 399 250 300; cap s900012 1000 1100; stock s900013 399 300 200 390 380 399 250 300; cap s900013 1000 1100
gtjson $CAP/scans/s900013/gt.json 6.5; specjson $CAP/specs/s900013/spec.json 0.25; setm $CAP/scans/s900013/gt.json 1000
echo y > $CAP/specs/s900013/container.npz
# s900014: gt.json and spec.json agree, only the bytes of one npz file of the settled geometry differ -> not the same instance
row s900014 fx accepted 0 420 100 400 plate; stock s900014 399 300 200 390 380 399 250 300; cap s900014 1000 1100; echo y > $CAP/specs/s900014/distractor_0.npz
# s900015: only the superseded QA record (4th field of CAPS) is older than the stock files -> C:T2:qastale
row s900015 fx accepted 0 420 100 400 plate; stock s900015 399 300 200 390 380 399 250 300; cap s900015 1000 1100; mkdir -p $W/qa_stale; echo '{}' > $W/qa_stale/s900015.json; setm $W/qa_stale/s900015.json 385
# reap of s900013 before its acceptance (B), so it appears in the coded list for CONTENT=1
log 60 "w9 j35644961_9" "reap stale claim s900013.a0 (job 1_5 gone)"

OUT1=$W/out1; env LABEL=fx MANIFEST=$W/manifest.jsonl SELECT='.set=="fx"' GEN=$GEN CHAINLOG=$W/STATUS.md CAPS="T2:$CAP:$QA:$W/qa_stale" CONTENT=all OUT=$OUT1 bash $HERE/reapcheck.sh > $W/stdout1.txt 2>&1 || { cat $W/stdout1.txt; echo "FAIL: reapcheck.sh exited with an error"; exit 1; }
cat > $W/expected_flags.tsv <<'EOF'
s900001	-	0
s900002	A,B,Bafter,R,C:T2:gt,C:T2:qa	1
s900003	B	0
s900004	E,W,C:T2:gt,C:T2:qa	1
s900005	B,Bafter,R,M	1
s900006	A2	1
s900007	C:T2:qa	1
s900008	-	0
s900009	W	1
s900012	-	0
s900013	B	0
s900014	-	0
s900015	C:T2:qastale	1
EOF
rc=0
if diff $W/expected_flags.tsv $OUT1/flags.tsv > $W/diff1.txt; then echo "flags: ok (13 scenes, 7 excluded for the right codes, B alone not excluded, other set and never-accepted scene ignored)"; else echo "FLAGS DIFFER (expected < > got):"; cat $W/diff1.txt; rc=1; fi
printf 's900002\ns900004\ns900005\ns900006\ns900007\ns900009\ns900015\n' > $W/expected_flagged.txt
diff $W/expected_flagged.txt $OUT1/flagged.txt > /dev/null && echo "flagged.txt: ok" || { echo "flagged.txt differs"; cat $OUT1/flagged.txt; rc=1; }
# content mode: s900012 same instance, s900013 not (volume, total, placement, npz differ), s900002 differs only through nothing here (same fixture content) -> same
c12=$(awk -F'\t' '$1=="s900012" {print $NF}' $OUT1/content.tsv); c13=$(awk -F'\t' '$1=="s900013" {print $NF}' $OUT1/content.tsv); c8=$(awk -F'\t' '$1=="s900008" {print $NF}' $OUT1/content.tsv); c14=$(awk -F'\t' '$1=="s900014" {print $NF}' $OUT1/content.tsv)
[ "$c12" = yes ] && [ "$c13" = no ] && [ "$c8" = NA ] && [ "$c14" = no ] && echo "content: ok (agree = yes, different instance = no, only an npz differs = no, no capture = NA)" || { echo "CONTENT WRONG: s900012=$c12 (yes) s900013=$c13 (no) s900014=$c14 (no) s900008=$c8 (NA)"; rc=1; }
# FILES=0: manifest and log only, no file touched (the mtimes of the fixture are not read: M / E / W / C never appear)
OUT0=$W/out0; env LABEL=fx MANIFEST=$W/manifest.jsonl SELECT='.set=="fx"' GEN=/nonexistent/gen CHAINLOG=$W/STATUS.md CAPS="T2:/nonexistent/T2:/nonexistent/qa" FILES=0 OUT=$OUT0 bash $HERE/reapcheck.sh > $W/stdout0.txt 2>&1 || { cat $W/stdout0.txt; echo "FAIL: FILES=0 run"; exit 1; }
cat > $W/expected0.tsv <<'EOF'
s900001	-	0
s900002	A,B,Bafter,R	1
s900003	B	0
s900004	-	0
s900005	B,Bafter,R	1
s900006	A2	1
s900007	-	0
s900008	-	0
s900009	-	0
s900012	-	0
s900013	B	0
s900014	-	0
s900015	-	0
EOF
diff $W/expected0.tsv $OUT0/flags.tsv > $W/diff0.txt && echo "FILES=0: ok (only A, A2, B, Bafter, R from the manifest and the log)" || { echo "FILES=0 DIFFERS:"; cat $W/diff0.txt; rc=1; }
# the CONFIRM-2 preset refuses CONTENT
if PRESET=confirm2 CONTENT=1 OUT=$W/out_c2 bash $HERE/reapcheck.sh > /dev/null 2>&1; then echo "preset confirm2 accepted CONTENT=1 (must refuse)"; rc=1; else echo "preset confirm2 refuses CONTENT=1: ok"; fi
# mf3d preset (EASY-single: rows built from state/done, three captures, task logs): s998001 clean, s998002 = a second task rewrote the stock scan after the captures and the QA
SM=$W/S/mf3d; mkdir -p $SM/state/done $SM/logs $SM/qa/stock $SM/qa/T2 $SM/qa/T6 $SM/T2/scans $SM/T2/specs $SM/T6/scans $SM/T6/specs $SM/gen/scans $SM/gen/specs $SM/gen/raw
GEN_SAVE=$GEN; GEN=$SM/gen
mf3_done() { echo "{\"sid\": \"$1\", \"attempt\": 0, \"t_done\": $((T0 + 2000)), \"job\": \"J_$2\", \"stages\": {\"gen\": {\"t_end\": $((T0 + 500)), \"secs\": 400}}}" > $SM/state/done/$1.json; }
mf3_log() { echo "$(ts 1) mf3_scene $1 (task $2 of job $3) on h (p, gpu g) code abc root r" >> $SM/logs/mf3_scene-$3.out; }
mf3_cap() { local arm=$1 sid=$2 gt=$3 qa=$4; mkdir -p $SM/$arm/scans/$sid; gtjson $SM/$arm/scans/$sid/gt.json; setm $SM/$arm/scans/$sid/gt.json $gt; echo '{}' > $SM/qa/$arm/$sid.json; setm $SM/qa/$arm/$sid.json $qa; }
for sid in s998001 s998002; do mf3_done $sid ${sid#s99800}; mf3_cap T2 $sid 900 1500; mf3_cap T6 $sid 1200 1500; echo '{}' > $SM/qa/stock/$sid.json; setm $SM/qa/stock/$sid.json 1500; done
stock s998001 499 400 300 490 480 499 350 400; stock s998002 1800 1700 1600 1790 1750 1800 1650 1700
mf3_log s998001 1 J_1; mf3_log s998002 2 J_2; mf3_log s998002 2 K_2
GEN=$GEN_SAVE
OUTM=$W/out_mf3d; S=$W/S PRESET=mf3d OUT=$OUTM bash $HERE/reapcheck.sh > $W/stdoutm.txt 2>&1 || { cat $W/stdoutm.txt; echo "FAIL: mf3d preset run"; exit 1; }
printf 's998001\t-\t0\ns998002\tL,W,C:T2:gt,C:T2:qa,C:T6:gt,C:T6:qa,C:stockqa:qa\t1\n' > $W/expectedm.tsv
diff $W/expectedm.tsv $OUTM/flags.tsv > $W/diffm.txt && echo "mf3d preset: ok (rows from state/done, three QA records, task-log count)" || { echo "MF3D PRESET DIFFERS:"; cat $W/diffm.txt; rc=1; }
[ $rc = 0 ] && echo PASS || echo FAIL
exit $rc
