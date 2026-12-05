#!/bin/bash
# MAIN/traindev: LOCAL post-processing of the files fetched by scripts/bouchet/tfz_fetch.sh (no cluster, no ground truth; CPU; some minutes with B = 10 000 and 29 families).
#   bash scripts/traindev_post.sh [D=results/frozen/train]        (run from the repo root; prefer ONE background command with output to a file)
# 1. merge the per-root calorie-input tables (main = automatic arms and diagnostic rows, M = family M) into D/kcal_inputs.csv, kcal_scenes.csv (+ the A5 tables)   (eval.valdev_kcal merge, unchanged)
# 2. family M against the automatic order (eval.famm_table dev, the scorer's own statistics)  -> D/famm/famm_dev.{md,json}
# 3. the tables of docs/TRAIN_DEV_TABLE.md (eval.traindev_table; the validation and the 21-scene development tables beside)  -> D/tables.{md,json}
# 4. the independent recomputation of the scorer's statistics from the rows (pipeline/tools/audit_recompute.py; imports nothing from the scorer) -> D/recompute.{json,compare.tsv}
# 5. where the per-plate calorie error sits, by food family (eval.valdev_kcal_family, descriptive, from kcal_inputs.csv only) -> D/kcal_by_family.{md,json}
set -euo pipefail
D=${1:-results/frozen/train}
export PYTHONPATH=pipeline:.
if [ -d $D/kcal_main ]; then          # first run: merge, keep only the two check files of the per-root directories (their tables are in the merged ones), so a second run skips this
  python3 -m eval.valdev_kcal merge --inputs $D/kcal_main $D/kcal_m --out $D
  cp $D/kcal_main/collect_check.json $D/collect_check_main.json; cp $D/kcal_m/collect_check.json $D/collect_check_m.json
  rm -rf $D/kcal_main $D/kcal_m
fi
python3 -m eval.famm_table dev --auto $D --m $D/famm/m_rows --out $D/famm --title "Family M (masks first) against the automatic order, train plate scenes (development set)" > /dev/null
python3 -m eval.traindev_table tables --rows $D --kcal $D/kcal_inputs.csv --famm $D/famm/famm_dev.json --scene-table results/traindev/capture/scene_table.tsv --item-table results/traindev/capture/item_table.tsv \
  --compare "VAL (95)=results/frozen/val" --compare "DEV (21)=results/frozen/dev" --out $D > /dev/null
python3 pipeline/tools/audit_recompute.py --rows $D --summary $D/summary.json --out $D/recompute | tail -5
python3 -m eval.valdev_kcal_family --kcal $D/kcal_inputs.csv --out $D
