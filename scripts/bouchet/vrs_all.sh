#!/bin/bash
# VAL REPEAT: the frozen pipeline on the repeat captures rep2 and rep3 of the validation plate scenes (track MAIN/valrep; DEVELOPMENT set, NOT sealed; nothing here is a test result); job-name prefix vrs_.
#   bash $CODE/scripts/bouchet/vrs_all.sh CODE          (login node, bash only; CODE = the output of `bash scripts/bouchet/vrs_deploy.sh <commit>`; DRY=1 prints the submissions and changes nothing)
# What runs (docs/VAL_REPEAT.md section 8.5): ONLY the arms that use the low-ring capture, CAP (shipped chain) and FROZEN1 (P8a + A1 + A5), in the automatic order, and their family-M versions (masks first,
# docs/FAMILY_M.md; `--arms CAP,FROZEN1` is the only change against the valdev chain).  BASE / SEG use the stock capture, NAM8 / ORN_* / GTM_* are other chains or diagnostics: not run.  The existing capture's scores are the
# valdev run's (results/frozen/val), not re-run.  The frozen runner, scorer and famm_run run UNCHANGED from CODE; the whole-sealed-file check of the deployment (python -m eval.frozen_config verify) is the first job.
# This script is the orchestration of scripts/bouchet/vfz_all.sh (MAIN/valdev) with (a) one chain per repeat and one root of its own per repeat ($V/rep2, $V/rep3; family M $V/rep2_m, $V/rep3_m), (b) logs, status and
# outputs under $S/valrep/pipe, (c) T2 only (the repeats are low-ring captures; T0.txt holds the stock scans of the same scenes only because the scorer reads both lists), (d) the GPU stages pinned to gpu_h200, the GPU type
# the existing T2 capture's GPU stages ran on (SAM 3 and vLLM numerics differ between GPU types: a repeat must not differ from the existing capture by the hardware), (e) every dependency `afterok`: a failed stage
# stops the chain instead of scoring half a run (its dependents stay pending as DependencyNeverSatisfied: resubmit the stage, re-link them with `scontrol update JobId=<dep> Dependency=afterok:<new id>`), the last job `done` runs after
# ALL chain jobs ended (afterany) and writes $V/DONE: first line `RESULT=ALL_COMPLETED` or `RESULT=NOT_ALL_COMPLETED`, then the sacct table.  ONE wait: for the file $V/DONE.
# Chain per repeat (R = 2 | 3):  verify (sealed hashes, lists, check) -> prep (CPU array, shipped-namer crops) -> gpu_a (8B namer, SAM 3 dump) -> mid (lift-a, bundle, CAP) -> gpu_b (A5, pass-B dump) -> fin (FROZEN1)
#   -> kfb (kcal fallback) -> score (frozen_score rows) -> collect (per-item calorie inputs);  after kfb: mprep -> m (family M, array) -> mprice -> mscore -> mcollect.
# env: V (default $S/valrep/pipe)  REPS ("2 3")  META ($V/meta/META.json)  SUMMARY ($S/valcap/lists/valcap_summary.json)  IDS_DIR ($S/valrep/lists: val_plates_rep<R>_ok.txt)  NSH (array size, 24)  THROTTLE (12 tasks of an array at a time)
#      JOBPFX (vrs)  GPU_PART (gpu_h200)  CPU_TIME (04:00:00)  GPUA_TIME (02:15:00)  GPUB_TIME (01:15:00)  KFB_TIME / MPRICE_TIME (00:30:00)  NICE_CPU / NICE_GPU (1000: the vfz_ / frz_ / fm_ / rs_ jobs win every tie)  SEED_KCAL (valdev's kcal cache)
set -euo pipefail
CODE=$(readlink -f "${1:?CODE}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
V=${V:-$S/valrep/pipe}; REPS=${REPS:-"2 3"}; META=${META:-$V/meta/META.json}; SUMMARY=${SUMMARY:-$S/valcap/lists/valcap_summary.json}; IDS_DIR=${IDS_DIR:-$S/valrep/lists}
NSH=${NSH:-24}; THROTTLE=${THROTTLE:-12}; JOBPFX=${JOBPFX:-vrs}; GPU_PART=${GPU_PART:-gpu_h200}; DRY=${DRY:-0}
CPU_TIME=${CPU_TIME:-04:00:00}; GPUA_TIME=${GPUA_TIME:-02:15:00}; GPUB_TIME=${GPUB_TIME:-01:15:00}; KFB_TIME=${KFB_TIME:-00:30:00}; MPRICE_TIME=${MPRICE_TIME:-00:30:00}; NICE_CPU=${NICE_CPU:-1000}; NICE_GPU=${NICE_GPU:-1000}
SEED_KCAL=${SEED_KCAL:-$S/valdev/main/kcal_cache.json}
case "$V" in $S/valrep/*) ;; *) echo "FATAL: V must be under $S/valrep"; exit 1;; esac
case "$V $IDS_DIR $META $SUMMARY" in *frozen/confirm*|*confirmcap*) echo "FATAL: a path is inside a sealed tree"; exit 1;; esac
test -s "$META" -a -s "$V/sealed_files.json" || { echo "FATAL: $META or $V/sealed_files.json missing (copy them from \$S/valdev/meta/META.json and \$S/valdev/sealed_files.json first)"; exit 1; }
test -s "$SUMMARY" || { echo "FATAL: $SUMMARY missing"; exit 1; }
for R in $REPS; do
  test -s "$IDS_DIR/val_plates_rep${R}_ok.txt" || { echo "FATAL: $IDS_DIR/val_plates_rep${R}_ok.txt missing"; exit 1; }
  test -d "$S/valrep/rep$R/scans" || { echo "FATAL: $S/valrep/rep$R/scans missing"; exit 1; }
  if [ "$DRY" != 1 ]; then test ! -e "$V/rep$R/RUN_MARKER" || { echo "FATAL: $V/rep$R/RUN_MARKER exists: one run per root"; exit 1; }; fi
done
export CODE NSH
sb() {   # sbatch --parsable --export=ALL "$@" (the id is also appended to $V/.submitted); DRY=1 prints it (with the stage variables) and returns a fake id
  if [ "$DRY" = 1 ]; then echo "DRY sbatch $* [STAGES=${STAGES:-} ARMS=${ARMS:-} CAPS=${CAPS:-} MODE=${MODE:-} ROOT=${ROOT:-} PYMOD=${PYMOD:-} TAG=${TAG:-}]" >&2; echo "DRY$RANDOM"
  else local id; id=$(sbatch --parsable --export=ALL "$@") || return 1; echo "$id" >> "$V/.submitted"; echo "$id"; fi
}
on_err() {   # a failed submission: cancel what this run submitted and free the roots for a new run
  echo "FATAL: a submission failed: cancelling the jobs this run submitted and removing its RUN_MARKERs" >&2
  [ -s "$V/.submitted" ] && scancel $(cat "$V/.submitted") 2>/dev/null
  for R in $REPS; do rm -f "$V/rep$R/RUN_MARKER"; done
  rm -f "$V/.submitted"
}
[ "$DRY" = 1 ] || { trap on_err ERR; rm -f "$V/.submitted"; }
KILL=${KILL:-}   # optional: KILL=--kill-on-invalid-dep=yes cancels the dependents of a failed job (default: they stay pending as DependencyNeverSatisfied and can be re-linked with scontrol, as the valdev chain did)
CPUO="--nice=$NICE_CPU --account=cpsc4900 --partition=day"; GPUO="--nice=$NICE_GPU --partition=$GPU_PART"
ARMS_RUN="CAP,FROZEN1"
[ "$DRY" = 1 ] || mkdir -p "$V/logs"
ALL=""; CHAINTXT=""
for R in $REPS; do
  A=$V/rep$R; M=$V/rep${R}_m; LISTS=$V/lists_rep$R; IDS=$IDS_DIR/val_plates_rep${R}_ok.txt
  if [ "$DRY" != 1 ]; then
    mkdir -p "$A/lists"
    ( set -o noclobber; echo "$(date -Is) $USER code=$CODE rep=$R" > "$A/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $A/RUN_MARKER exists: one run per root"; exit 1; }
    if [ -s "$SEED_KCAL" ]; then cp "$SEED_KCAL" "$A/kcal_cache.json"; chmod 600 "$A/kcal_cache.json"; sha256sum "$SEED_KCAL" | cut -c1-64 > "$A/kcal_cache_seed.sha256"; fi   # the same names priced as in the existing capture's run
  fi
  VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; python -m eval.frozen_config verify $V/sealed_files.json && python -m eval.valdev_prep lists --ids $IDS --stock-root $S/nightgen2/gen/scans --t2-root $S/valrep/rep$R/scans --out $LISTS --sset val && cp $LISTS/T0.txt $LISTS/T2.txt $A/lists/ && python -m eval.valdev_prep check --ids $IDS --lists $A/lists --meta $META --summary $SUMMARY --out $A/check.json && python -m eval.frozen_config hashes > $A/hashes_at_start.json"
  J_VER=$(sb $CPUO --job-name=${JOBPFX}_verify_r$R --cpus-per-task=2 --mem=8G --time=00:45:00 --output=$V/logs/%x-%j.out --wrap "$VER_CMD")
  J_PREP=$( export STAGES="prep" ARMS="$ARMS_RUN" CAPS=T2 ROOT=$A; sb --dependency=afterok:$J_VER $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_prep_r$R $CODE/scripts/bouchet/vrs_cpu.sbatch )
  J_GA=$( export MODE=a CAPS=T2 ROOT=$A; sb --dependency=afterok:$J_PREP $KILL $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_a_r$R $CODE/scripts/bouchet/vrs_gpu.sbatch )
  J_MID=$( export STAGES="lift-a bundle run" ARMS="CAP" CAPS=T2 ROOT=$A; sb --dependency=afterok:$J_GA $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_mid_r$R $CODE/scripts/bouchet/vrs_cpu.sbatch )
  J_GB=$( export MODE=b CAPS=T2 ROOT=$A; sb --dependency=afterok:$J_MID $KILL $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_b_r$R $CODE/scripts/bouchet/vrs_gpu.sbatch )
  J_FIN=$( export STAGES="run" ARMS="FROZEN1" CAPS=T2 ROOT=$A; sb --dependency=afterok:$J_GB $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_fin_r$R $CODE/scripts/bouchet/vrs_cpu.sbatch )
  J_KFB=$( export MODE=kfb ARMS="$ARMS_RUN" ROOT=$A; sb --dependency=afterok:$J_FIN $KILL $GPUO --time=$KFB_TIME --job-name=${JOBPFX}_kfb_r$R $CODE/scripts/bouchet/vrs_gpu.sbatch )
  # development mode of the scorer = `rows` without --seal; --meta = the validation metadata of the valdev run, --variant iphone_v2 (the generator sensor).  The roots are distinct variables (A, M): never reuse $ROOT inside a PYARGS that
  # sits in the same prefix-assignment list as ROOT= (bash expands it after the assignment: the valdev chain's first family-M submission failed that way).
  J_SCORE=$( export CODE=$CODE ROOT=$A PYMOD=eval.frozen_score TAG=score PYARGS="rows --root $A --out $A/score_rows --arms $ARMS_RUN --meta $META --variant iphone_v2"; sb --dependency=afterok:$J_KFB $KILL $CPUO --job-name=${JOBPFX}_score_r$R --time=02:00:00 $CODE/scripts/bouchet/vrs_py.sbatch )
  J_COL=$( export CODE=$CODE ROOT=$A PYMOD=eval.valdev_kcal TAG=collect PYARGS="collect --root $A --a5-root $A --meta $META --rows $A/score_rows --out $A/kcal --label auto"; sb --dependency=afterok:$J_SCORE $KILL $CPUO --job-name=${JOBPFX}_collect_r$R --time=02:00:00 $CODE/scripts/bouchet/vrs_py.sbatch )
  # family M (docs/FAMILY_M.md): CPU from the saved masks of the automatic arms; the kcal fallback only for names the copied cache lacks
  MPREP_CMD="set -e; test ! -e $M/runs; test ! -e $M/RUN_MARKER; mkdir -p $M; echo \"\$(date -Is) \$USER code=$CODE auto=$A\" > $M/RUN_MARKER; cp -r $A/lists $M/lists; cp -r $A/cache $M/cache; if [ -f $A/kcal_cache.json ]; then cp $A/kcal_cache.json $M/kcal_cache.json; fi; echo prepared $M"
  J_MPREP=$(sb --dependency=afterok:$J_KFB $KILL $CPUO --job-name=${JOBPFX}_mprep_r$R --cpus-per-task=1 --mem=4G --time=01:00:00 --output=$V/logs/%x-%j.out --wrap "$MPREP_CMD")
  J_M=$( export CODE=$CODE ROOT=$M PYMOD=eval.famm_run TAG=m SHARD=1 PYARGS="run --auto-root $A --root $M --arms $ARMS_RUN --poses arkit"; sb --dependency=afterok:$J_MPREP $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --cpus-per-task=2 --mem=16G --time=$CPU_TIME --job-name=${JOBPFX}_m_r$R $CODE/scripts/bouchet/vrs_py.sbatch )
  J_MPRICE=$( export MODE=mprice ROOT=$M ARMS="$ARMS_RUN"; sb --dependency=afterok:$J_M $KILL $GPUO --time=$MPRICE_TIME --job-name=${JOBPFX}_mprice_r$R $CODE/scripts/bouchet/vrs_gpu.sbatch )
  J_MSCORE=$( export CODE=$CODE ROOT=$M PYMOD=eval.frozen_score TAG=mscore PYARGS="rows --root $M --out $M/score_rows --arms $ARMS_RUN --meta $META --variant iphone_v2"; sb --dependency=afterok:$J_MPRICE $KILL $CPUO --job-name=${JOBPFX}_mscore_r$R --time=02:00:00 $CODE/scripts/bouchet/vrs_py.sbatch )
  J_MCOL=$( export CODE=$CODE ROOT=$M PYMOD=eval.valdev_kcal TAG=mcollect PYARGS="collect --root $M --a5-root $A --meta $META --rows $M/score_rows --out $M/kcal --label M"; sb --dependency=afterok:$J_MSCORE $KILL $CPUO --job-name=${JOBPFX}_mcollect_r$R --time=02:00:00 $CODE/scripts/bouchet/vrs_py.sbatch )
  ALL="$ALL $J_VER $J_PREP $J_GA $J_MID $J_GB $J_FIN $J_KFB $J_SCORE $J_COL $J_MPREP $J_M $J_MPRICE $J_MSCORE $J_MCOL"
  CHAINTXT="${CHAINTXT}rep$R verify $J_VER\nrep$R prep $J_PREP\nrep$R gpu_a $J_GA\nrep$R mid $J_MID\nrep$R gpu_b $J_GB\nrep$R fin $J_FIN\nrep$R kfb $J_KFB\nrep$R score $J_SCORE\nrep$R collect $J_COL\nrep$R mprep $J_MPREP\nrep$R m $J_M\nrep$R mprice $J_MPRICE\nrep$R mscore $J_MSCORE\nrep$R mcollect $J_MCOL\n"
done
ALL_COMMA=$(echo $ALL | tr ' ' ',')
J_DONE=$(sb --dependency=afterany:$(echo $ALL | tr ' ' ':') $CPUO --job-name=${JOBPFX}_done --cpus-per-task=1 --mem=2G --time=00:20:00 --output=$V/logs/%x-%j.out --wrap "bash $CODE/scripts/bouchet/vrs_done.sh $V $ALL_COMMA")
if [ "$DRY" = 1 ]; then echo "DRY: $(echo $ALL | wc -w) chain jobs + done $J_DONE; nothing changed"; exit 0; fi
printf "$CHAINTXT" > $V/chain_jobs.txt; echo "done $J_DONE" >> $V/chain_jobs.txt
echo $J_DONE > $V/LAST_JOB
echo "$ALL_COMMA,$J_DONE" > $V/ALL_JOBS
rm -f "$V/.submitted"; trap - ERR
echo "$(date -Is) vrs chain submitted: code $CODE reps [$REPS] roots $V/rep<R> and $V/rep<R>_m NSH $NSH gpu $GPU_PART; last job (done marker) $J_DONE; jobs in $V/chain_jobs.txt" | tee -a $V/STATUS.log
