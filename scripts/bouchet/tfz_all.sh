#!/bin/bash
# TRAIN DEV: the frozen arms on the train plate scenes whose two captures pass every gate (track MAIN/traindev; docs/TRAIN_DEV.md section 6; DEVELOPMENT set, NOT sealed; nothing here is a test result)
# as ONE dependency chain, job-name prefix tfz_.   STATE: written, tested on stub sbatch (pipeline/tests/test_traindev_run.py) and NOT SUBMITTED: on hold by the planner (2026-12-05).
#   bash $CODE/scripts/bouchet/tfz_all.sh CODE          (login node, bash only; CODE = the output of `bash scripts/bouchet/tfz_deploy.sh <commit>`; DRY=1 prints the submissions and changes nothing)
# What runs: the nine arms of the validation run (docs/VAL_DEV_TABLE.md section 1): BASE, CAP, SEG, FROZEN1, NAM8, the diagnostic rows GTM_T0 / GTM_T2 (GT masks and names) and ORN_T0 / ORN_T2 (oracle names and counts), then
# family M (masks first, docs/FAMILY_M.md) for BASE, CAP, SEG, FROZEN1; generator sensor `iphone_v2` only (the scan itself; no sensor variant).  The frozen runner, scorer and famm_run run UNCHANGED from CODE; the whole-sealed-file
# check of the deployment (python -m eval.frozen_config verify) is the first job.  This script is the orchestration of scripts/bouchet/vfz_all.sh (MAIN/valdev) with the improvements of vrs_all.sh (MAIN/valrep): DRY mode,
# every dependency `afterok` (a failed stage stops the chain instead of scoring half a run: its dependents stay pending as DependencyNeverSatisfied, resubmit the stage and re-link them with
# `scontrol update JobId=<dep> Dependency=afterok:<new id>`; KILL=--kill-on-invalid-dep=yes cancels them instead), the GPU stages pinned to one partition (gpu_h200: SAM 3 and vLLM numerics differ between GPU types, and
# the validation run's stages ran on H200), the roots under $S/trainfz only, the family-M jobs given the automatic root by a separate variable (the first vfz_ submission failed on that), and the last job `done`
# (afterany of all) writing $V/DONE.  The lists T0.txt / T2.txt and META.json are made by the first job from the capture's own files (eval.traindev_prep).
# Chain:  verify (sealed hashes, lists, META, checks) -> prep (CPU array; shipped-namer crops, GTM_* arms) -> gpu_a T0 | T2 (8B namer, SAM 3 dump) -> mid (lift-a, bundle, BASE / CAP) -> gpu_b T0 | T2 (A5, pass-B dump)
#   -> fin (SEG FROZEN1 NAM8 ORN_*) -> kfb (kcal fallback, all nine arms) -> score (eval.frozen_score all, no seal = development mode) -> collect (per-item calorie inputs, eval.valdev_kcal);
#   after kfb: mprep -> m (family M, array) -> mprice -> mscore -> mcollect;  done.   ONE wait: `cluster_wait.sh --prefix tfz_ --marker $V/DONE`.
# GPU budget 20 GPU-h: the chain's GPU time limits add up to 2 x 5 h (gpu_a) + 2 x 3 h (gpu_b) + 2 h (kfb) + 1.5 h (mprice) = 19.5 GPU-h, so it cannot exceed 20 as submitted (the validation run, 95 scenes, used 3.27).
# env: V ($S/trainfz)  ROOT ($V/main)  M_ROOT ($V/m)  IDS ($S/traincap/lists/train_plates_both.txt)  SUMMARY ($S/traincap/lists/traincap_summary.json)  STOCK_SCANS ($S/nightgen2/gen/scans)  T2_SCANS ($S/traincap/T2/scans)
#      LISTDIR ($V/lists)  META ($V/meta/META.json)  NSH (array size, 32)  THROTTLE (running array tasks at a time, 12)  JOBPFX (tfz)  GPU_PART (gpu_h200)  POST (code dir of the collector jobs; default $V/post if it exists, else CODE)
#      CPU_TIME (08:00:00)  GPUA_TIME (05:00:00)  GPUB_TIME (03:00:00)  KFB_TIME (02:00:00)  MPRICE_TIME (01:30:00)  NICE_CPU / NICE_GPU (1000: the frz_ / fm_ / vfz_ / vrs_ / rs_ jobs win every tie)
#      SEED_KCAL ($S/valdev/main/kcal_cache.json: the names the validation run priced keep their price; skipped when absent)  KILL ()  DRY (0)  TFZ_S (test override of the scratch root)
set -euo pipefail
CODE=$(readlink -f "${1:?CODE}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=${TFZ_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
V=${V:-$S/trainfz}; ROOT=${ROOT:-$V/main}; M_ROOT=${M_ROOT:-$V/m}; LISTDIR=${LISTDIR:-$V/lists}; META=${META:-$V/meta/META.json}
IDS=${IDS:-$S/traincap/lists/train_plates_both.txt}; SUMMARY=${SUMMARY:-$S/traincap/lists/traincap_summary.json}; STOCK_SCANS=${STOCK_SCANS:-$S/nightgen2/gen/scans}; T2_SCANS=${T2_SCANS:-$S/traincap/T2/scans}
NSH=${NSH:-32}; THROTTLE=${THROTTLE:-12}; JOBPFX=${JOBPFX:-tfz}; GPU_PART=${GPU_PART:-gpu_h200}; POST=${POST:-$V/post}; DRY=${DRY:-0}; KILL=${KILL:-}
CPU_TIME=${CPU_TIME:-08:00:00}; GPUA_TIME=${GPUA_TIME:-05:00:00}; GPUB_TIME=${GPUB_TIME:-03:00:00}; KFB_TIME=${KFB_TIME:-02:00:00}; MPRICE_TIME=${MPRICE_TIME:-01:30:00}; NICE_CPU=${NICE_CPU:-1000}; NICE_GPU=${NICE_GPU:-1000}
SEED_KCAL=${SEED_KCAL:-$S/valdev/main/kcal_cache.json}
case "$V $ROOT $M_ROOT" in *frozen/confirm*|*confirmcap*|*nightgen2*|*seal2*|*valdev*|*valcap*|*valrep*) echo "FATAL: an output root is inside a sealed or validation tree"; exit 1;; esac
case "$ROOT $M_ROOT" in "$V/"*" $V/"*) ;; *) echo "FATAL: ROOT and M_ROOT must be under $V"; exit 1;; esac
case "$V" in $S/trainfz*) ;; *) echo "FATAL: V must be under $S/trainfz"; exit 1;; esac
case "$IDS $SUMMARY $STOCK_SCANS $T2_SCANS" in *frozen/confirm*|*confirmcap*|*seal2*|*valcap*|*valrep*|*mf3d*) echo "FATAL: an input path is a sealed, validation or other set's tree"; exit 1;; esac
test -s "$IDS" -a -s "$SUMMARY" -a -d "$STOCK_SCANS" -a -d "$T2_SCANS" || { echo "FATAL: $IDS, $SUMMARY, $STOCK_SCANS or $T2_SCANS missing"; exit 1; }
test -s "$V/sealed_files.json" || { echo "FATAL: $V/sealed_files.json missing (bash scripts/bouchet/tfz_deploy.sh copies it)"; exit 1; }
# the capture must be final: ctl/DONE starts with COMPLETE and lists/FINAL_OK exists (docs/TRAIN_DEV.md section 4)
test -e "$(dirname "$SUMMARY")/FINAL_OK" || { echo "FATAL: $(dirname "$SUMMARY")/FINAL_OK missing: the train capture is not final"; exit 1; }
case "$(head -c 8 "$S/traincap/ctl/DONE" 2>/dev/null)" in COMPLETE) ;; *) echo "FATAL: $S/traincap/ctl/DONE does not start with COMPLETE"; exit 1;; esac
[ -d "$POST" ] || POST=$CODE
if [ "$DRY" != 1 ]; then test ! -e "$ROOT/RUN_MARKER" -a ! -e "$M_ROOT/RUN_MARKER" || { echo "FATAL: a RUN_MARKER exists: one run per root"; exit 1; }; fi
export CODE NSH
sb() {   # sbatch --parsable --export=ALL "$@" (the id is also appended to $V/.submitted); DRY=1 prints it (with the stage variables) and returns a fake id (a checksum of the arguments: stable, distinct per job name)
  if [ "$DRY" = 1 ]; then local id="DRY$(printf '%s' "$*" | cksum | cut -d' ' -f1)"; echo "DRY sbatch $* [STAGES=${STAGES:-} ARMS=${ARMS:-} CAPS=${CAPS:-} MODE=${MODE:-} ROOT=${ROOT:-} PYMOD=${PYMOD:-} TAG=${TAG:-} PYARGS=${PYARGS:-}] -> $id" >&2; echo "$id"
  else local id; id=$(sbatch --parsable --export=ALL "$@") || return 1; echo "$id" >> "$V/.submitted"; echo "$id"; fi
}
on_err() {   # a failed submission: cancel what this run submitted and free the roots for a new run
  echo "FATAL: a submission failed: cancelling the jobs this run submitted and removing its RUN_MARKERs" >&2
  [ -s "$V/.submitted" ] && scancel $(cat "$V/.submitted") 2>/dev/null
  rm -f "$ROOT/RUN_MARKER" "$M_ROOT/RUN_MARKER" "$V/.submitted"
}
if [ "$DRY" != 1 ]; then
  mkdir -p "$ROOT/lists" "$V/logs" "$V/meta" "$LISTDIR"
  ( set -o noclobber; echo "$(date -Is) $USER code=$CODE" > "$ROOT/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }
  rm -f "$V/.submitted"; trap on_err ERR
  if [ -s "$SEED_KCAL" ]; then cp "$SEED_KCAL" "$ROOT/kcal_cache.json"; chmod 600 "$ROOT/kcal_cache.json"; sha256sum "$SEED_KCAL" | cut -c1-64 > "$ROOT/kcal_cache_seed.sha256"; fi   # the names the validation run priced keep their price
fi
CPUO="--nice=$NICE_CPU --account=cpsc4900 --partition=day"; GPUO="--nice=$NICE_GPU --partition=$GPU_PART"
ARMS_ALL="BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2"
VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; python -m eval.frozen_config verify $V/sealed_files.json && python -m eval.traindev_prep lists --ids $IDS --stock-root $STOCK_SCANS --t2-root $T2_SCANS --out $LISTDIR --sset train && cp $LISTDIR/T0.txt $LISTDIR/T2.txt $ROOT/lists/ && python -m eval.traindev_prep meta --ids $IDS --summary $SUMMARY --out $META && python -m eval.traindev_prep check --ids $IDS --lists $ROOT/lists --meta $META --summary $SUMMARY --out $ROOT/check.json && python -m eval.frozen_config hashes > $ROOT/hashes_at_start.json"
J_VER=$(sb $CPUO --job-name=${JOBPFX}_verify --cpus-per-task=2 --mem=8G --time=00:45:00 --output=$V/logs/%x-%j.out --wrap "$VER_CMD")
J_PREP=$( export STAGES="prep run" ARMS="GTM_T0,GTM_T2" ROOT=$ROOT; sb --dependency=afterok:$J_VER $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_prep $CODE/scripts/bouchet/tfz_cpu.sbatch )
J_GA0=$( export MODE=a CAPS=T0 ROOT=$ROOT; sb --dependency=afterok:$J_PREP $KILL $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT0 $CODE/scripts/bouchet/tfz_gpu.sbatch )
J_GA2=$( export MODE=a CAPS=T2 ROOT=$ROOT; sb --dependency=afterok:$J_PREP $KILL $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT2 $CODE/scripts/bouchet/tfz_gpu.sbatch )
J_MID=$( export STAGES="lift-a bundle run" ARMS="BASE,CAP" ROOT=$ROOT; sb --dependency=afterok:$J_GA0:$J_GA2 $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_mid $CODE/scripts/bouchet/tfz_cpu.sbatch )
J_GB0=$( export MODE=b CAPS=T0 ROOT=$ROOT; sb --dependency=afterok:$J_MID $KILL $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT0 $CODE/scripts/bouchet/tfz_gpu.sbatch )
J_GB2=$( export MODE=b CAPS=T2 ROOT=$ROOT; sb --dependency=afterok:$J_MID $KILL $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT2 $CODE/scripts/bouchet/tfz_gpu.sbatch )
J_FIN=$( export STAGES="run" ARMS="SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" ROOT=$ROOT; sb --dependency=afterok:$J_GB0:$J_GB2 $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_fin $CODE/scripts/bouchet/tfz_cpu.sbatch )
J_KFB=$( export MODE=kfb ARMS="$ARMS_ALL" ROOT=$ROOT; sb --dependency=afterok:$J_FIN $KILL $GPUO --time=$KFB_TIME --job-name=${JOBPFX}_kfb $CODE/scripts/bouchet/tfz_gpu.sbatch )
# development mode of the scorer = `all` without --seal (the seal kit is for the sealed set); --meta from the train capture summary, --variant iphone_v2 (the generator sensor).  The roots are distinct variables
# (ROOT, M_ROOT): never reuse $ROOT inside a PYARGS that sits in the same prefix-assignment list as ROOT= (bash expands it after the assignment: the validation chain's first family-M submission failed that way).
J_SCORE=$( export CODE=$CODE ROOT=$ROOT PYMOD=eval.frozen_score TAG=score PYARGS="all --root $ROOT --out $ROOT/score --meta $META --variant iphone_v2 --title 'TRAIN DEV (development set, not a test result)'"; sb --dependency=afterok:$J_KFB $KILL $CPUO --job-name=${JOBPFX}_score --time=06:00:00 $CODE/scripts/bouchet/tfz_py.sbatch )
J_COL=$( export CODE=$POST ROOT=$ROOT PYMOD=eval.valdev_kcal TAG=collect PYARGS="collect --root $ROOT --a5-root $ROOT --meta $META --rows $ROOT/score --out $ROOT/kcal --label auto"; sb --dependency=afterok:$J_SCORE $KILL $CPUO --job-name=${JOBPFX}_collect --time=04:00:00 $CODE/scripts/bouchet/tfz_py.sbatch )
# family M (docs/FAMILY_M.md; CPU from the saved masks of the automatic arms; the kcal fallback only for names the copied cache lacks)
MPREP_CMD="set -e; test ! -e $M_ROOT/runs; test ! -e $M_ROOT/RUN_MARKER; mkdir -p $M_ROOT; echo \"\$(date -Is) \$USER code=$CODE auto=$ROOT\" > $M_ROOT/RUN_MARKER; cp -r $ROOT/lists $M_ROOT/lists; cp -r $ROOT/cache $M_ROOT/cache; if [ -f $ROOT/kcal_cache.json ]; then cp $ROOT/kcal_cache.json $M_ROOT/kcal_cache.json; fi; echo prepared $M_ROOT"
J_MPREP=$(sb --dependency=afterok:$J_KFB $KILL $CPUO --job-name=${JOBPFX}_mprep --cpus-per-task=1 --mem=4G --time=01:00:00 --output=$V/logs/%x-%j.out --wrap "$MPREP_CMD")
J_M=$( export CODE=$CODE ROOT=$M_ROOT PYMOD=eval.famm_run TAG=m SHARD=1 PYARGS="run --auto-root $ROOT --root $M_ROOT --arms BASE,CAP,SEG,FROZEN1 --poses arkit"; sb --dependency=afterok:$J_MPREP $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --cpus-per-task=2 --mem=16G --time=$CPU_TIME --job-name=${JOBPFX}_m $CODE/scripts/bouchet/tfz_py.sbatch )
J_MPRICE=$( export MODE=mprice ROOT=$M_ROOT ARMS="BASE,CAP,SEG,FROZEN1"; sb --dependency=afterok:$J_M $KILL $GPUO --time=$MPRICE_TIME --job-name=${JOBPFX}_mprice $CODE/scripts/bouchet/tfz_gpu.sbatch )
J_MSCORE=$( export CODE=$CODE ROOT=$M_ROOT PYMOD=eval.frozen_score TAG=mscore PYARGS="rows --root $M_ROOT --out $M_ROOT/score_rows --arms BASE,CAP,SEG,FROZEN1 --meta $META"; sb --dependency=afterok:$J_MPRICE $KILL $CPUO --job-name=${JOBPFX}_mscore --time=04:00:00 $CODE/scripts/bouchet/tfz_py.sbatch )
J_MCOL=$( export CODE=$POST ROOT=$M_ROOT PYMOD=eval.valdev_kcal TAG=mcollect PYARGS="collect --root $M_ROOT --a5-root $ROOT --meta $META --rows $M_ROOT/score_rows --out $M_ROOT/kcal --label M"; sb --dependency=afterok:$J_MSCORE $KILL $CPUO --job-name=${JOBPFX}_mcollect --time=04:00:00 $CODE/scripts/bouchet/tfz_py.sbatch )
ALL="$J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL $J_MPREP $J_M $J_MPRICE $J_MSCORE $J_MCOL"
ALL_COMMA=$(echo $ALL | tr ' ' ',')
J_DONE=$(sb --dependency=afterany:$(echo $ALL | tr ' ' ':') $CPUO --job-name=${JOBPFX}_done --cpus-per-task=1 --mem=2G --time=00:20:00 --output=$V/logs/%x-%j.out --wrap "bash $CODE/scripts/bouchet/tfz_done.sh $V $ALL_COMMA")
if [ "$DRY" = 1 ]; then echo "DRY: $(echo $ALL | wc -w) chain jobs + done $J_DONE; nothing changed"; exit 0; fi
printf "verify %s\nprep %s\ngpu_aT0 %s\ngpu_aT2 %s\nmid %s\ngpu_bT0 %s\ngpu_bT2 %s\nfin %s\nkfb %s\nscore %s\ncollect %s\nmprep %s\nm %s\nmprice %s\nmscore %s\nmcollect %s\ndone %s\n" \
  $J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL $J_MPREP $J_M $J_MPRICE $J_MSCORE $J_MCOL $J_DONE > $V/chain_jobs.txt
echo $J_DONE > $V/LAST_JOB
echo "$ALL_COMMA,$J_DONE" > $V/ALL_JOBS
rm -f "$V/.submitted"; trap - ERR
echo "$(date -Is) tfz chain submitted: code $CODE root $ROOT m $M_ROOT NSH $NSH gpu $GPU_PART; last job (done marker) $J_DONE; jobs in $V/chain_jobs.txt" | tee -a $V/STATUS.log
