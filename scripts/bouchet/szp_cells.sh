#!/bin/bash
# Build the cells files of the size-policy runs (docs/SIZE_POLICY.md section 0.3).  Bash + awk only (it runs on the login node: no python there).
#   bash szp_cells.sh CODE OUT [GROUPS]        GROUPS = letters of the sets, default ACD (B = the train development set: only after $S/traincap/ctl/DONE exists, or FORCE_B=1)
# Writes OUT/lists/cells_<G>.tsv (`celltag<TAB>set<TAB>scan dir`, celltag = SET_CAPTURE_SENSOR) and, with A, OUT/lists/cells_pre.tsv (the identity pre-flight: three sealed plates whose published T2
# stock path is carving and three whose path is plane closing, both captures; chosen by scene id, no outcome).  A listed scan directory that does not exist stops the script (a cell is never lost silently).
#   A  sealed plates:  A_T0_ip (stock capture, iphone_v2), A_T2_ip (low-ring capture), A_T2_v3b (low-ring capture, lidar_v3b nominal)         lists of results/confirm/sealed/lists
#   B  train dev set:  B_T0_ip, B_T2_ip, B_T0_v3b, B_T2_v3b                                                                                   $S/traincap/lists/train_plates_both.txt
#   C  validation:     C_T2_ip (95 plates), C_R2_ip / C_R3_ip (the two repeat captures that pass their gates)                                 results/valcap, results/valrep lists
#   D  older dev:      D_T0_ip, D_T2_ip (the 21 plates of $S/lowring/lists/plates21.txt)
set -euo pipefail
CODE=${1:?CODE}; OUT=${2:?OUT}; GROUPS_=${3:-ACD}
S=${SZP_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
L=$OUT/lists; mkdir -p "$L"
SEAL=$CODE/results/confirm/sealed/lists
fromdirs() { awk -F'\t' -v t="$1" -v s="$2" '{ sub(/\r$/, "") } NF>=1 && $0 !~ /^#/ && $NF != "" {print t "\t" s "\t" $NF}'; }
fromids()  { awk -v t="$1" -v s="$2" -v d="$3" '{ sub(/\r$/, "") } NF>=1 && $0 !~ /^#/ {print t "\t" s "\t" d "/" $1}'; }
check() {
  local bad=0
  while IFS=$'\t' read -r tag set dir; do
    [ -d "$dir/gt/masks" ] || { echo "MISSING scan or GT masks: $tag $dir" >&2; bad=1; }
  done < "$1"
  [ $bad = 0 ] || { echo "FATAL: cells file $1 lists missing scans" >&2; exit 1; }
}
for G in $(echo "$GROUPS_" | fold -w1); do
  case $G in
    A)
      { fromdirs A_T0_ip confirm < "$SEAL/main/T0.txt"; fromdirs A_T2_ip confirm < "$SEAL/main/T2.txt"; fromdirs A_T2_v3b confirm < "$SEAL/v3b_nom/T2.txt"; } > "$L/cells_A.tsv"
      # pre-flight: first three scenes (by id) with a carving T2 stock path and first three with plane closing, from the published rows_scenes.csv of the GT-mask arm
      for v in True False; do
        awk -F, '
          { sub(/\r$/, "") }
          NR==1 { for (i = 1; i <= NF; i++) { if ($i == "arm") a = i; if ($i == "scene") s = i; if ($i == "carve_used") c = i } next }
          $a == "GTM_T2" { print $c "," $s }' "$CODE/results/confirm/main/rows_scenes.csv" | awk -F, -v v=$v '$1 == v {print $2}' | sort | head -3
      done | sort > "$L/pre_scenes.txt"
      [ "$(wc -l < "$L/pre_scenes.txt")" = 6 ] || { echo "FATAL: pre-flight scene choice did not give 6 scenes" >&2; exit 1; }
      awk -F'\t' '{ sub(/\r$/, "") } NR==FNR {ids[$1]=1; next} { n = split($3, p, "/"); if (p[n] in ids) print }' "$L/pre_scenes.txt" "$L/cells_A.tsv" | grep -v 'A_T2_v3b' | sort -t$'\t' -k3,3 -k1,1 > "$L/cells_pre.tsv"
      [ "$(wc -l < "$L/cells_pre.tsv")" = 12 ] || { echo "FATAL: pre-flight cells file has $(wc -l < "$L/cells_pre.tsv") lines, want 12" >&2; exit 1; }
      ;;
    B)
      if [ ! -e "$S/traincap/ctl/DONE" ] && [ "${FORCE_B:-0}" != 1 ]; then echo "FATAL: $S/traincap/ctl/DONE does not exist (the train capture is still running); FORCE_B=1 overrides" >&2; exit 1; fi
      T=$S/traincap
      { fromids B_T0_ip train "$S/nightgen2/gen/scans" < "$T/lists/train_plates_both.txt"
        fromids B_T2_ip train "$T/T2/scans" < "$T/lists/train_plates_both.txt"
        fromids B_T0_v3b train "$T/var/v3b_nom/stock" < "$T/lists/train_plates_both.txt"
        fromids B_T2_v3b train "$T/var/v3b_nom/T2" < "$T/lists/train_plates_both.txt"; } > "$L/cells_B.tsv"
      ;;
    C)
      { fromids C_T2_ip val "$S/valcap/T2/scans" < "$CODE/results/valcap/val_plates_both.txt"
        fromids C_R2_ip val "$S/valrep/rep2/scans" < "$CODE/results/valrep/val_plates_rep2_ok.txt"
        fromids C_R3_ip val "$S/valrep/rep3/scans" < "$CODE/results/valrep/val_plates_rep3_ok.txt"; } > "$L/cells_C.tsv"
      ;;
    D)
      cp "$S/lowring/lists/plates21.txt" "$L/plates21.txt"
      { awk -F'\t' '{ sub(/\r$/, "") } NR==FNR {ids[$1]=1; next} { n = split($2, p, "/"); if (p[n] in ids) print "D_T0_ip\tdev\t" $2 }' "$L/plates21.txt" "$S/lowring/lists/T0.txt"
        awk -F'\t' '{ sub(/\r$/, "") } NR==FNR {ids[$1]=1; next} { n = split($2, p, "/"); if (p[n] in ids) print "D_T2_ip\tdev\t" $2 }' "$L/plates21.txt" "$S/lowring/lists/T2.txt"; } > "$L/cells_D.tsv"
      ;;
    *) echo "FATAL: unknown group $G" >&2; exit 1 ;;
  esac
  check "$L/cells_$G.tsv"
  echo "group $G: $(wc -l < "$L/cells_$G.tsv") cells, $(cut -f1 "$L/cells_$G.tsv" | sort | uniq -c | tr '\n' ' ')"
done
[ -s "$L/cells_pre.tsv" ] && check "$L/cells_pre.tsv" && echo "pre-flight: $(wc -l < "$L/cells_pre.tsv") cells, scenes $(tr '\n' ' ' < "$L/pre_scenes.txt")"
exit 0
