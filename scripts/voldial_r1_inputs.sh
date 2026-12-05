#!/bin/bash
# voldial_r1_inputs.sh: the inputs of a round-1 batch (lists, scans table, plan, knobs, cells, SAM-dump lists) for the DEV scenes of EASY-single whose render has finished (docs/VOL_DIAL.md A3).
# Runs LOCALLY (it only reads the cluster through short ssh calls; no python on the login node; no scp).
#
#   bash scripts/voldial_r1_inputs.sh OUTDIR [MODE]      run from the repo root;  S_DUMP (env) = the SAM dump root on the cluster (default $S/voldial/sam_dump);
#                                                        PLAN_GROUPS (env) = only these plan groups, e.g. r1_gt (before the SAM dump exists) or r1_sam_T0,r1_sam_T2,r1_sam_T6;
#                                                        ONLY_SIDS (env, MODE done only) = a file of scene ids to keep (e.g. the scenes that already have a SAM dump)
#     MODE done (default)  the scenes with a done marker $S/mf3d/state/done/<sid>.json; the scan directories come from the layout of MAIN/mf3d's hand-off:
#                            T0 $S/mf3d/gen/scans/<sid>, T2 $S/mf3d/T2/scans/<sid>, T6 $S/mf3d/T6/scans/<sid>, lidar_v3b nominal $S/mf3d/var/v3b_nom/{stock,T2,T6}/<sid>
#     MODE all             the lists $S/mf3d/lists/all/{T0,T2,T6,v3b_nom_T0,v3b_nom_T2,v3b_nom_T6}.txt (they exist when lists/FINAL_OK does), filtered ON THE CLUSTER to the DEV scene ids
# Only DEV scene ids (the DEV rows of results/voldial/easy_split_v2.tsv, A3 item 1) are ever put into an ssh command: TEST scenes are not listed, fetched, or written anywhere.
# Output in OUTDIR: dev_sids.txt  lists/<name>.txt  sam_lists/<capture>_sam.txt (EASY<TAB>scan dir of the iphone_v2 scans, for scripts/bouchet/vd_sam_dump.sbatch)  scans.tsv  plan.json  knobs.json  cells.tsv  summary.json
set -euo pipefail
OUT=${1:?OUTDIR}; MODE=${2:-done}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
S_DUMP=${S_DUMP:-$S/voldial/sam_dump}
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
SPLIT=results/voldial/easy_split_v2.tsv
export PYTHONPATH=pipeline:.
mkdir -p "$OUT/lists" "$OUT/sam_lists"

# 1. the DEV scene ids (the only ids that leave this machine)
awk -F'\t' 'NR>1 && $4=="DEV"{print $3}' $SPLIT | sort > "$OUT/dev_all.txt"
REGEX="^($(paste -sd'|' "$OUT/dev_all.txt"))\$"
test "$(wc -l < "$OUT/dev_all.txt")" -gt 0

# 2. the lists
NAMES="T0 T2 T6 v3b_nom_T0 v3b_nom_T2 v3b_nom_T6"
rm -f "$OUT"/lists/*.txt "$OUT"/sam_lists/*.txt
if [ "$MODE" = done ]; then
  $SSH bouchet "ls $S/mf3d/state/done 2>/dev/null | sed 's/\\.json\$//' | grep -E '$REGEX' | sort" > "$OUT/dev_sids.txt" || true
  if [ -n "${ONLY_SIDS:-}" ]; then   # restrict to the scene ids of this file (e.g. the scenes that already have a SAM dump)
    grep -Fx -f "$ONLY_SIDS" "$OUT/dev_sids.txt" > "$OUT/dev_sids.tmp" || true; mv "$OUT/dev_sids.tmp" "$OUT/dev_sids.txt"
  fi
  while read -r sid; do
    printf '%s\t%s\n' "$sid" "$S/mf3d/gen/scans/$sid"            >> "$OUT/lists/T0.txt"
    printf '%s\t%s\n' "$sid" "$S/mf3d/T2/scans/$sid"             >> "$OUT/lists/T2.txt"
    printf '%s\t%s\n' "$sid" "$S/mf3d/T6/scans/$sid"             >> "$OUT/lists/T6.txt"
    printf '%s\t%s\n' "$sid" "$S/mf3d/var/v3b_nom/stock/$sid"    >> "$OUT/lists/v3b_nom_T0.txt"
    printf '%s\t%s\n' "$sid" "$S/mf3d/var/v3b_nom/T2/$sid"       >> "$OUT/lists/v3b_nom_T2.txt"
    printf '%s\t%s\n' "$sid" "$S/mf3d/var/v3b_nom/T6/$sid"       >> "$OUT/lists/v3b_nom_T6.txt"
  done < "$OUT/dev_sids.txt"
elif [ "$MODE" = all ]; then
  $SSH bouchet "test -e $S/mf3d/lists/FINAL_OK" || { echo "lists/FINAL_OK does not exist on the cluster: the final list step has not finished (MODE=all needs it)"; exit 3; }
  for n in $NAMES; do
    $SSH bouchet "awk -F'\t' '\$1 ~ /$REGEX/' $S/mf3d/lists/all/$n.txt | sort" > "$OUT/lists/$n.txt" || true
  done
  cut -f1 "$OUT/lists/T0.txt" | sort > "$OUT/dev_sids.txt"
else
  echo "unknown MODE $MODE"; exit 2
fi
N=$(wc -l < "$OUT/dev_sids.txt")
echo "DEV scenes in this batch: $N (of $(wc -l < "$OUT/dev_all.txt") DEV scenes)"
test "$N" -gt 0 || { echo "no finished DEV scene yet"; exit 4; }
for n in $NAMES; do
  test -s "$OUT/lists/$n.txt" || { echo "empty list $n"; exit 5; }
  cmp -s <(cut -f1 "$OUT/lists/$n.txt" | sort) "$OUT/dev_sids.txt" || { echo "the scene set of list $n differs from the scenes of the batch"; exit 5; }
done

# 3. the SAM-dump lists (iphone_v2 scans, one list per capture)
for c in T0 T2 T6; do awk -F'\t' '{print "EASY\t"$2}' "$OUT/lists/$c.txt" > "$OUT/sam_lists/${c}_sam.txt"; done

# 4. scans table, plan, knobs, cells (the v2 split file is the metadata: scene_id, object, category, split)
python3 -m tools.voldial_scans_table --lists T0:ip=$OUT/lists/T0.txt,T0:v3b=$OUT/lists/v3b_nom_T0.txt,T2:ip=$OUT/lists/T2.txt,T2:v3b=$OUT/lists/v3b_nom_T2.txt,T6:ip=$OUT/lists/T6.txt,T6:v3b=$OUT/lists/v3b_nom_T6.txt \
  --meta $SPLIT --scene-col scene_id --out "$OUT/scans.tsv"
python3 -m eval.voldial_cells default-plan --round 1 --set EASY --sam-dump "$S_DUMP" --out "$OUT/plan.json"
python3 -m eval.voldial_cells knobs --round 2a --out "$OUT/knobs.json"
python3 -m eval.voldial_cells build --scans "$OUT/scans.tsv" --plan "$OUT/plan.json" --knobs "$OUT/knobs.json" --out "$OUT/cells.tsv" --summary "$OUT/summary.json" ${PLAN_GROUPS:+--groups "$PLAN_GROUPS"}
echo "scans: $(($(wc -l < "$OUT/scans.tsv") - 1)), cells: $(grep -vc '^#' "$OUT/cells.tsv"); sha256 cells $(sha256sum "$OUT/cells.tsv" | cut -c1-16)"
