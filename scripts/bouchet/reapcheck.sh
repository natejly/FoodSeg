#!/bin/bash
# reapcheck.sh - METADATA-ONLY integrity check of the scenes of one generation-chain set (docs/REAP_CHECK.md).
#
# Defect looked for (MAIN/traindev entry of COORDINATION.md, 2026-12-05): a first attempt (a0) that timed out leaves its claim without a ready / dead marker; the claim reaper (reap_claims in ng2_lib.sh / c2_lib.sh)
# releases it later ("reap stale claim <sid>.a0 (job J gone)"); a worker generates a0 AGAIN (its first act is `rm -rf` of the scene's scans / specs / raw directories) and the finisher may accept it a second time.
# If the scene was already accepted (its retry a1) and captured, the stock scan is overwritten (or deleted when the re-run fails) AFTER the capture: stock scan and capture then come from two scene instances.
#
# Reads ONLY: manifest rows (columns scene, set, status, attempt, t_row, gen.t_start, gen.t_end, gen.job, dish), the chain's own log (lines "gen / generated / FAILED / accepted / QA / reap"), file modification times and
# marker-file presence. It never opens a gt.json, spec.json, frame or any pipeline output unless CONTENT=1 (then: item ids / true volumes / placement of non-sealed scenes; the CONFIRM-2 preset refuses it).
# Needs bash, jq, gawk, stat, find, sort, grep, cmp, date, md5sum: all on the Bouchet login node (NO python there, none is used).
#
# Usage (from any directory, on the login node):
#   PRESET=confirm1|val|train|confirm2|mf3d [OUT=<dir>] bash reapcheck.sh          (S defaults to the scratch root; OUT defaults to $S/reapcheck/<label>; mf3d = the EASY-single set: no manifest, rows come from state/done)
#   or LABEL= MANIFEST= GEN= CHAINLOG= OUT= [SELECT=<jq filter on a manifest row, default true>] [CAPS="name:root:qadir[:qastaledir] ..."] [FILES=0|1] [CONTENT=0|1|all] [WTOL=5] bash reapcheck.sh
#     GEN      stock root: scans/<sid>/gt.json, specs/<sid>/spec.json, raw/<sid>/
#     CAPS     captures: root has scans/<sid>/gt.json (+ specs/<sid>/spec.json for CONTENT=1), qadir has <sid>.json; the optional 4th field is a directory of superseded QA records
#     FILES    0 = look at the manifest and the chain log ONLY (codes A, A2, B, Bafter, R; no file of the set is touched, no stat); default 1
#     CONTENT  1 = for every scene with a code compare item ids / true volumes (gt.json) and placement (spec.json) of stock and each capture; all = the same for every accepted scene that has a capture
#              (ground-truth metadata of NON-sealed sets only); default 0
# Output (OUT/): rows.tsv events.tsv logic.tsv scenes.tsv flags.tsv flagged.txt summary.txt timelines.txt [content.tsv]. flagged.txt = the scenes to EXCLUDE (every code below except plain B).
#
# Codes (per scene that has at least one `accepted` manifest row):
#   A       more than one accepted manifest row                                   A2  a non-accepted row (rejected / gen_failed / ...) written after the first acceptance
#   B       the reaper released a claim of the scene (any time)                    Bafter  ... after the first acceptance
#   R       a generation of the scene was STARTED (log line "gen <sid> aN ...") after its first acceptance
#   M       the stock gt.json or spec.json is missing                              E   a stock file (gt.json, spec.json, newest raw frame) is newer than the last accepted row
#   W       a stock file lies outside the generation window [gen.t_start - WTOL, gen.t_end + WTOL] of the last accepted row (scan, specs, raw: oldest / newest file)
#   C:<cap>:gt / :qa / :qastale   the stock gt.json, spec.json or raw directory (newest file) is newer than that capture's gt.json / QA record / superseded QA record
#   L       (mf3d only, informational, not an exclusion code) more than one array-task log shows work on the scene: a documented resubmission explains it, together with C / W / E it means a double run
# Not evaluable (reported as NA, counted in summary.txt): C needs the capture file; the raw part of C / E / W needs the stock raw directory (some sets had their raw frames deleted).
set -uo pipefail

S=${S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
case "${PRESET:-}" in
  confirm1) LABEL=confirm1; MANIFEST=$S/nightgen2/manifest.jsonl; SELECT='.set=="confirm"'; GEN=$S/nightgen2/gen; CHAINLOG=$S/nightgen2/STATUS.md
            CAPS="T2:$S/confirmcap/T2:$S/confirmcap/qa" ;;
  val)      LABEL=val; MANIFEST=$S/nightgen2/manifest.jsonl; SELECT='.set=="val"'; GEN=$S/nightgen2/gen; CHAINLOG=$S/nightgen2/STATUS.md
            CAPS="T2:$S/valcap/T2:$S/valcap/qa rep2:$S/valrep/rep2:$S/valrep/qa/rep2 rep3:$S/valrep/rep3:$S/valrep/qa/rep3" ;;
  train)    LABEL=train; MANIFEST=$S/nightgen2/manifest.jsonl; SELECT='.set=="train"'; GEN=$S/nightgen2/gen; CHAINLOG=$S/nightgen2/STATUS.md
            CAPS="T2:$S/traincap/T2:$S/traincap/qa:$S/traincap/qa_stale" ;;
  confirm2) LABEL=confirm2; MANIFEST=$S/seal2/ng/manifest.jsonl; SELECT='true'; GEN=$S/seal2/ng/gen; CHAINLOG=$S/seal2/ng/STATUS.md
            CAPS="T2:$S/seal2/T2:$S/seal2/qa rep2:$S/seal2/rep2:$S/seal2/qa_rep/rep2 rep3:$S/seal2/rep3:$S/seal2/qa_rep/rep3"
            if [ "${CONTENT:-0}" != 0 ]; then echo "reapcheck: CONTENT=1 is refused for the sealed CONFIRM-2 set (metadata only)" >&2; exit 2; fi
            CONTENT=0 ;;
  mf3d)     # EASY-single set: no claim reaper and no manifest (one array task per scene, state/done/<sid>.json is the acceptance record); the rows are built from the done markers
            LABEL=mf3d; MANIFEST=@mf3d; SELECT='true'; GEN=$S/mf3d/gen; CHAINLOG=/dev/null; TASKLOGS="$S/mf3d/logs/mf3_scene-*.out"
            CAPS="T2:$S/mf3d/T2:$S/mf3d/qa/T2 T6:$S/mf3d/T6:$S/mf3d/qa/T6 stockqa:/nonexistent:$S/mf3d/qa/stock" ;;
  "") ;;
  *) echo "reapcheck: unknown PRESET ${PRESET}" >&2; exit 2 ;;
esac
: "${LABEL:?LABEL}" "${MANIFEST:?MANIFEST}" "${GEN:?GEN}" "${CHAINLOG:?CHAINLOG}"
OUT=${OUT:-$S/reapcheck/$LABEL}; SELECT=${SELECT:-true}; CAPS=${CAPS:-}; CONTENT=${CONTENT:-0}; WTOL=${WTOL:-5}; FILES=${FILES:-1}
[ "$FILES" = 0 ] && [ "$CONTENT" != 0 ] && { echo "reapcheck: CONTENT needs FILES=1" >&2; exit 2; }
TASKLOGS=${TASKLOGS:-}
for t in jq gawk stat find sort grep cmp date md5sum; do command -v $t > /dev/null || { echo "reapcheck: $t not found" >&2; exit 2; }; done
mkdir -p "$OUT"; TAB=$'\t'
if [ "$MANIFEST" = @mf3d ]; then   # one row per finished scene: t_row = the done marker's t_done, window = the generation stage (t_end - secs, t_end), job = the task that opened the attempt
  MANIFEST=$OUT/mf3d_rows.jsonl
  for f in $S/mf3d/state/done/*.json; do [ -f "$f" ] && jq -c '{scene: .sid, set: "mf3d", status: "accepted", attempt: .attempt, t_row: .t_done, dish: "plate", gen: {t_start: ((.stages.gen.t_end // 0) - (.stages.gen.secs // 0)), t_end: (.stages.gen.t_end // 0), job: (.job // "-")}}' "$f"; done > "$MANIFEST"
fi
for f in "$MANIFEST" "$CHAINLOG"; do [ -r "$f" ] || { echo "reapcheck: cannot read $f" >&2; exit 2; }; done

# 1. manifest rows of the set (only these columns leave jq)
jq -r "select($SELECT) | [.scene, .set, .status, (.attempt|tostring), ((.t_row // 0)|floor|tostring), ((.gen.t_start? // 0)|floor|tostring), ((.gen.t_end? // 0)|floor|tostring), (.gen.job? // \"-\"), (.dish // \"-\")] | @tsv" \
  "$MANIFEST" > "$OUT/rows.tsv" || { echo "reapcheck: jq failed on $MANIFEST" >&2; exit 2; }

[ -s "$OUT/rows.tsv" ] || { echo "reapcheck: no manifest row matches SELECT=$SELECT" >&2; exit 2; }

# 2. the chain's own log: one line per event (epoch, type, sid, attempt, worker tag, extra); the timestamps carry their UTC offset
TZ=UTC gawk '
function ep(ts,   y,mo,d,h,mi,s,base,sg,off) {
  y=substr(ts,1,4); mo=substr(ts,6,2); d=substr(ts,9,2); h=substr(ts,12,2); mi=substr(ts,15,2); s=substr(ts,18,2)
  base=mktime(y " " mo " " d " " h " " mi " " s); sg=substr(ts,20,1); off=0
  if (sg=="+" || sg=="-") { off=substr(ts,21,2)*3600+substr(ts,24,2)*60; if (sg=="-") off=-off }
  return base-off }
{ if (!match($0, /^([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]{8}[-+0-9:Z]*) \[([^]]*)\] (.*)$/, m)) next
  t=ep(m[1]); tag=m[2]; msg=m[3]; gsub(/ /,"_",tag)
  if (match(msg, /^gen (s[0-9]+) a([0-9]+) set /, g)) print t "\tGEN\t" g[1] "\t" g[2] "\t" tag "\t-"
  else if (match(msg, /^(s[0-9]+) a([0-9]+) generated in ([0-9]+)s/, g)) print t "\tGENOK\t" g[1] "\t" g[2] "\t" tag "\t" g[3]
  else if (match(msg, /^(s[0-9]+) a([0-9]+) FAILED rc=([0-9]+) after ([0-9]+)s/, g)) print t "\tGENFAIL\t" g[1] "\t" g[2] "\t" tag "\trc=" g[3] ";secs=" g[4]
  else if (match(msg, /^(s[0-9]+) a([0-9]+) accepted/, g)) print t "\tACC\t" g[1] "\t" g[2] "\t" tag "\t-"
  else if (match(msg, /^(s[0-9]+) a([0-9]+) QA /, g)) print t "\tQAREJ\t" g[1] "\t" g[2] "\t" tag "\t" substr(msg, RLENGTH+1)
  else if (match(msg, /^reap stale claim (s[0-9]+)\.a([0-9]+) \(job ([^ ]+) gone\)/, g)) print t "\tREAP\t" g[1] "\t" g[2] "\t" tag "\t" g[3] }' \
  "$CHAINLOG" | sort -n -k1,1 -s > "$OUT/events.tsv"

# 3. per scene with an accepted row: what the manifest and the log say (no file is touched)
gawk -F'\t' -v OFS='\t' '
FNR==NR { sid=$1; n[sid]++; rt[sid,n[sid]]=$5; rs[sid,n[sid]]=$3
          if ($3=="accepted") { na[sid]++; aa[sid]=aa[sid] (aa[sid]==""?"":",") $4; set[sid]=$2; dish[sid]=$9
            if (!(sid in first) || $5<first[sid]) first[sid]=$5
            if (!(sid in last) || $5>=last[sid]) { last[sid]=$5; lastatt[sid]=$4; ws[sid]=$6; we[sid]=$7 } }
          next }
{ sid=$3; if ($2=="REAP") reap[sid,++nr[sid]]=$1; else if ($2=="GEN") gen[sid,++ng[sid]]=$1 }
END { for (sid in na) {
        ra=0; rn=0; for (i=1;i<=n[sid];i++) if (rt[sid,i]>first[sid]) { ra++; if (rs[sid,i]!="accepted") rn++ }
        qa=0; for (i=1;i<=nr[sid];i++) if (reap[sid,i]>first[sid]) qa++
        ga=0; for (i=1;i<=ng[sid];i++) if (gen[sid,i]>first[sid]) ga++
        print sid, set[sid], dish[sid], na[sid], aa[sid], first[sid], last[sid], lastatt[sid], ws[sid], we[sid], ra, rn, nr[sid]+0, qa, ng[sid]+0, ga } }' \
  "$OUT/rows.tsv" "$OUT/events.tsv" | sort > "$OUT/logic.tsv"

# 4. file modification times (stat / find only)
mt()  { stat -c %Y "$1" 2>/dev/null || echo NA; }
rng() { find "$1" -type f -printf '%T@\n' 2>/dev/null | sort -n | gawk 'NR==1 {o=int($1)} {n=int($1)} END {if (NR) print o, n; else print "NA NA"}'; }   # "oldest newest" file mtime (epoch s) under a directory
capnames=""; for c in $CAPS; do capnames="$capnames ${c%%:*}"; done
[ "$FILES" = 0 ] && CAPS=""
{ printf 'sid\tset\tdish\tn_acc\tacc_attempts\tfirst_acc\tlast_acc\tlast_att\twin_start\twin_end\trows_after\trows_after_nonacc\tn_reap\tn_reap_after\tn_gen\tn_gen_after\tstock_gt\tstock_spec\traw_old\traw_new\tscan_old\tscan_new\tspec_old\tspec_new'
  for n in $capnames; do printf '\t%s_gt\t%s_qa\t%s_qastale' $n $n $n; done; printf '\tn_task_logs\n'
  while IFS=$'\t' read -r sid rest; do
    line="$sid${TAB}$rest"
    if [ "$FILES" = 0 ]; then
      line="$line${TAB}NA${TAB}NA${TAB}NA${TAB}NA${TAB}NA${TAB}NA${TAB}NA${TAB}NA"; for n in $capnames; do line="$line${TAB}NA${TAB}NA${TAB}NA"; done; printf '%s\tNA\n' "$line"; continue
    fi
    line="$line${TAB}$(mt $GEN/scans/$sid/gt.json)${TAB}$(mt $GEN/specs/$sid/spec.json)"
    line="$line${TAB}$(rng $GEN/raw/$sid | tr ' ' '\t')${TAB}$(rng $GEN/scans/$sid | tr ' ' '\t')${TAB}$(rng $GEN/specs/$sid | tr ' ' '\t')"
    for c in $CAPS; do
      IFS=: read -r cn croot cqa cstale <<< "$c"
      qs=NA; [ -n "${cstale:-}" ] && qs=$(mt $cstale/$sid.json)
      line="$line${TAB}$(mt $croot/scans/$sid/gt.json)${TAB}$(mt $cqa/$sid.json)${TAB}$qs"
    done
    nl=NA; [ -n "$TASKLOGS" ] && nl=$(grep -l -F " mf3_scene $sid (task" $TASKLOGS 2>/dev/null | wc -l)    # number of array-task logs that worked on the scene (mf3d only)
    printf '%s\t%s\n' "$line" "$nl"
  done < "$OUT/logic.tsv"; } > "$OUT/scenes.tsv"

# 5. flags (from scenes.tsv only)
gawk -F'\t' -v OFS='\t' -v wtol="$WTOL" -v caps="$capnames" -v files="$FILES" '
function mx(a,b) { return (a=="NA") ? b : ((b=="NA") ? a : (a+0>b+0 ? a : b)) }
NR==1 { for (i=1;i<=NF;i++) c[$i]=i; nc=split(caps, cn, " "); next }
{ f=""; ex=0
  if ($c["n_acc"]>1) { f=f "A,"; ex=1 }
  if ($c["rows_after_nonacc"]>0) { f=f "A2,"; ex=1 }
  if ($c["n_reap"]>0) f=f "B,"
  if ($c["n_reap_after"]>0) { f=f "Bafter,"; ex=1 }
  if ($c["n_gen_after"]>0) { f=f "R,"; ex=1 }
  if ($c["n_task_logs"]+0>1) f=f "L,"
  if (files!=1) { sub(/,$/, "", f); print $1, (f==""?"-":f), ex; next }
  g=$c["stock_gt"]; sp=$c["stock_spec"]; rn=$c["raw_new"]
  if (g=="NA" || sp=="NA") { f=f "M,"; ex=1 }
  smax=mx(mx(g,sp),rn)
  if (smax!="NA" && smax+0 > $c["last_acc"]+0) { f=f "E,"; ex=1 }
  ws=$c["win_start"]+0-wtol; we=$c["win_end"]+0+wtol; w=0
  if ($c["win_end"]+0>0) {
    if ($c["scan_old"]!="NA" && ($c["scan_old"]+0<ws || $c["scan_new"]+0>we)) w=1
    if ($c["spec_old"]!="NA" && ($c["spec_old"]+0<ws || $c["spec_new"]+0>we)) w=1
    if ($c["raw_old"]!="NA" && ($c["raw_old"]+0<ws || $c["raw_new"]+0>we)) w=1 }
  if (w) { f=f "W,"; ex=1 }
  for (k=1;k<=nc;k++) { n=cn[k]; cg=$c[n "_gt"]; cq=$c[n "_qa"]; cs=$c[n "_qastale"]
    if (smax!="NA") {
      if (cg!="NA" && smax+0>cg+0) { f=f "C:" n ":gt,"; ex=1 }
      if (cq!="NA" && smax+0>cq+0) { f=f "C:" n ":qa,"; ex=1 }
      if (cs!="NA" && smax+0>cs+0) { f=f "C:" n ":qastale,"; ex=1 } } }
  sub(/,$/, "", f); print $1, (f==""?"-":f), ex }' "$OUT/scenes.tsv" | sort > "$OUT/flags.tsv"
awk -F'\t' '$3==1 {print $1}' "$OUT/flags.tsv" > "$OUT/flagged.txt"
awk -F'\t' '$2!="-" {print $1}' "$OUT/flags.tsv" > "$OUT/coded.txt"

# 6. timelines of every scene with a code (manifest rows + log events, local time of this shell)
{ while IFS=$'\t' read -r sid fl ex; do
    [ "$fl" = "-" ] && continue
    echo "== $sid  codes: $fl  exclude=$ex"
    { awk -F'\t' -v s="$sid" '$1==s {print $5 "\tROW\t" $1 "\t" $4 "\t" $8 "\t" $3 " (t_start " $6 ", t_end " $7 ")"}' "$OUT/rows.tsv"
      awk -F'\t' -v s="$sid" '$3==s' "$OUT/events.tsv"; } | sort -n -k1,1 -s | while IFS=$'\t' read -r t ty s a tag x; do
        printf '%s  %-7s a%s  %s  %s\n' "$(date -d @$t '+%m-%d %H:%M:%S')" "$ty" "$a" "$tag" "$x"; done
    echo "   stock files: $(awk -F'\t' -v s="$sid" 'NR==1 {for(i=1;i<=NF;i++) c[$i]=i; next} $1==s {printf "gt.json %s spec.json %s raw %s..%s scan %s..%s specs %s..%s", $c["stock_gt"], $c["stock_spec"], $c["raw_old"], $c["raw_new"], $c["scan_old"], $c["scan_new"], $c["spec_old"], $c["spec_new"]}' "$OUT/scenes.tsv") (epoch s)"
  done < "$OUT/flags.tsv"; } > "$OUT/timelines.txt"

# 7. optional: same scene instance? (flagged scenes only; ground-truth metadata of non-sealed sets)
if [ "$CONTENT" != 0 ]; then
  if [ "$CONTENT" = all ]; then cut -f1 "$OUT/logic.tsv" > "$OUT/content_scenes.txt"; else cp "$OUT/coded.txt" "$OUT/content_scenes.txt"; fi
  printf 'sid\tcapture\tn_items_stock\tn_items_cap\tids_equal\tvolumes_equal\ttotal_volume_equal\tplacement_equal\tnpz_equal\tseed_stock\tseed_cap\tattempt_stock\tattempt_cap\tsame_instance\n' > "$OUT/content.tsv"
  md() { local o; o=$(jq -cS "$2" "$1" 2>/dev/null) || { echo ERR; return; }; printf '%s' "$o" | md5sum | cut -c1-12; }
  eq() { [ "$1" != ERR ] && [ "$1" = "$2" ]; }
  while IFS= read -r sid; do
    for c in $CAPS; do
      IFS=: read -r cn croot cqa cstale <<< "$c"
      sg=$GEN/scans/$sid/gt.json; cg=$croot/scans/$sid/gt.json; ss=$GEN/specs/$sid/spec.json; cs=$croot/specs/$sid/spec.json
      if [ ! -f $sg ] || [ ! -f $cg ] || [ ! -f $ss ] || [ ! -f $cs ]; then printf '%s\t%s\tNA\tNA\tNA\tNA\tNA\tNA\tNA\tNA\tNA\tNA\tNA\tNA\n' $sid $cn; continue; fi
      ns=$(jq '.items|length' $sg); nc=$(jq '.items|length' $cg)
      ide=no; eq "$(md $sg '[.items[]|.id]')" "$(md $cg '[.items[]|.id]')" && ide=yes
      vole=no; eq "$(md $sg '[.items[]|{id,asset_id,volume_ml}]')" "$(md $cg '[.items[]|{id,asset_id,volume_ml}]')" && vole=yes
      tote=no; eq "$(md $sg '.total_volume_ml')" "$(md $cg '.total_volume_ml')" && tote=yes
      pl=no; eq "$(md $ss '[.items[]|{id,asset_id,matrix_world}]')" "$(md $cs '[.items[]|{id,asset_id,matrix_world}]')" && pl=yes
      npz=yes; for f in $GEN/specs/$sid/*.npz; do [ -f "$f" ] || continue; b=$(basename $f); cmp -s $f $croot/specs/$sid/$b || npz=no; done
      same=no; [ $ide = yes ] && [ $vole = yes ] && [ $tote = yes ] && [ $pl = yes ] && [ $npz = yes ] && same=yes
      printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' $sid $cn $ns $nc $ide $vole $tote $pl $npz \
        "$(jq -r '.provenance.seed' $sg)" "$(jq -r '.provenance.seed' $cg)" "$(jq -r '.provenance.mesh_only.attempt' $sg)" "$(jq -r '.provenance.mesh_only.attempt' $cg)" $same
    done
  done < "$OUT/content_scenes.txt" >> "$OUT/content.tsv"
fi

# 7b. summary
{ [ "$FILES" = 0 ] && echo "FILES=0: manifest and chain log only; the file checks (M, E, W, C) were NOT run"
  echo "reapcheck $LABEL  manifest $MANIFEST (rows of the set: $(wc -l < $OUT/rows.tsv))  chain log $CHAINLOG (events: $(wc -l < $OUT/events.tsv), reap lines: $(grep -c 'reap stale claim' "$CHAINLOG"))"
  echo "scenes with at least one accepted row: $(wc -l < $OUT/logic.tsv)   with codes: $(awk -F'\t' '$2!="-"' $OUT/flags.tsv | wc -l)   to exclude: $(wc -l < $OUT/flagged.txt)"
  gawk -F'\t' -v caps="$capnames" -v files="$FILES" 'NR==1 {for(i=1;i<=NF;i++) c[$i]=i; nc=split(caps,cn," "); next}
     { n++; if ($c["stock_gt"]!="NA") sg++; if ($c["stock_spec"]!="NA") ss++; if ($c["raw_new"]!="NA") raw++
       for (k=1;k<=nc;k++) { if ($c[cn[k] "_gt"]!="NA") cg[k]++; if ($c[cn[k] "_qa"]!="NA") cq[k]++; if ($c[cn[k] "_qastale"]!="NA") cs[k]++ } }
     END { if (files!=1) exit
           printf "evaluable: stock gt.json %d / %d, stock spec.json %d / %d, stock raw dir %d / %d\n", sg, n, ss, n, raw, n
           for (k=1;k<=nc;k++) printf "capture %s: gt.json %d / %d, QA record %d / %d%s\n", cn[k], cg[k], n, cq[k], n, (cs[k]>0 ? sprintf(", superseded QA record %d", cs[k]) : "") }' "$OUT/scenes.tsv"
  echo "counts by code:"; awk -F'\t' '$2!="-" {n=split($2,a,","); for(i=1;i<=n;i++) {k=a[i]; sub(/^C:.*:/,"C:*:",k); cnt[k]++}} END {for(k in cnt) print "  " k "\t" cnt[k]}' $OUT/flags.tsv | sort
  echo "flagged (to exclude):"; awk -F'\t' '$3==1 {print "  " $1 "\t" $2}' $OUT/flags.tsv
  echo "reaped (code B only, not excluded): $(awk -F'\t' '$3==0 && $2 ~ /B/ {printf "%s ", $1}' $OUT/flags.tsv)"; } > "$OUT/summary.txt"
cat "$OUT/summary.txt"
