#!/bin/bash
# VAL DEV: the frozen arms on the validation plate scenes (track MAIN/valdev; DEVELOPMENT set, NOT sealed; nothing here is a test result) as ONE dependency chain, job-name prefix vfz_.
#   bash scripts/bouchet/vfz_all.sh CODE          (login node, bash only; CODE = `bash scripts/bouchet/vfz_deploy.sh <commit>` output)
# The frozen runner and scorer (eval.frozen_run / frozen_gpu / frozen_score, famm_run) are run UNCHANGED from CODE; this script is the orchestration of scripts/bouchet/frz_all.sh with (a) logs, status and
# output under $S/valdev (never $S/frozen), (b) the two captures' GPU stages as two parallel GPU jobs (same stages, same code: CAPS=T0 / CAPS=T2 only splits the scan list), (c) the family-M chain and
# the per-item collector appended, (d) --nice so that the sealed run's frz_ jobs and the fm_ jobs win every tie.
# Chain (afterany between stages, as frz_all.sh: one failed cell never cancels the rest and is a crash row, never a skipped scene):
#   verify (afterok) -> prep (CPU array; GTM_* arms) -> gpu_a T0 | T2 (8B namer, SAM 3 dump) -> mid (lift-a, bundle, BASE / CAP) -> gpu_b T0 | T2 (A5, pass-B dump) -> fin (SEG FROZEN1 NAM8 ORN_*)
#   -> kfb (kcal fallback) -> score (eval.frozen_score all, no seal = development mode) -> collect (per-item calorie inputs, eval.valdev_kcal)
#   and, after kfb: mprep -> m (family M, array) -> mprice -> mscore -> mcollect;  the last job `done` writes $V/DONE.  ONE wait: for the file $V/DONE (or the id in $V/LAST_JOB).
# env: V (default $S/valdev)  ROOT ($V/main)  M_ROOT ($V/m)  LISTDIR ($V/lists: T0.txt T2.txt val_plates_both.txt)  META ($V/meta/META.json)  SUMMARY ($S/valcap/lists/valcap_summary.json)
#      NSH (array size, 32)  THROTTLE (running array tasks at a time, 16: lower it when frz_ / fm_ jobs wait on an account limit)  JOBPFX (vfz)  POST (code dir of the post-processing jobs: collector; default $V/post, a symlink that may be re-pointed before those jobs start; falls back to CODE)
#      CPU_TIME (08:00:00)  GPUA_TIME (05:00:00)  GPUB_TIME (03:00:00)  KFB_TIME (02:00:00)  NICE_CPU (500)  NICE_GPU (200)
set -euo pipefail
CODE=$(readlink -f "${1:?CODE}")
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
V=${V:-$S/valdev}; ROOT=${ROOT:-$V/main}; M_ROOT=${M_ROOT:-$V/m}; LISTDIR=${LISTDIR:-$V/lists}; META=${META:-$V/meta/META.json}; SUMMARY=${SUMMARY:-$S/valcap/lists/valcap_summary.json}
NSH=${NSH:-32}; THROTTLE=${THROTTLE:-16}; JOBPFX=${JOBPFX:-vfz}; POST=${POST:-$V/post}
CPU_TIME=${CPU_TIME:-08:00:00}; GPUA_TIME=${GPUA_TIME:-05:00:00}; GPUB_TIME=${GPUB_TIME:-03:00:00}; KFB_TIME=${KFB_TIME:-02:00:00}; NICE_CPU=${NICE_CPU:-500}; NICE_GPU=${NICE_GPU:-200}
case "$ROOT $M_ROOT $V" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: an output root is inside a sealed tree"; exit 1;; esac
case "$ROOT" in $V/*) ;; *) echo "FATAL: ROOT must be under $V"; exit 1;; esac
test -s "$LISTDIR/T0.txt" -a -s "$LISTDIR/T2.txt" -a -s "$LISTDIR/val_plates_both.txt" || { echo "FATAL: $LISTDIR lacks T0.txt / T2.txt / val_plates_both.txt"; exit 1; }
test -s "$META" -a -s "$V/sealed_files.json" || { echo "FATAL: $META or $V/sealed_files.json missing"; exit 1; }
test -d "$POST" || POST=$CODE
mkdir -p "$ROOT/lists" "$V/logs"
( set -o noclobber; echo "$(date -Is) $USER code=$CODE" > "$ROOT/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }
cp "$LISTDIR/T0.txt" "$LISTDIR/T2.txt" "$ROOT/lists/"
export CODE ROOT NSH
SB="sbatch --parsable --export=ALL"
CPUO="--nice=$NICE_CPU --account=cpsc4900 --partition=day"; GPUO="--nice=$NICE_GPU"
ARMS_ALL="BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2"
VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; python -m eval.frozen_config verify $V/sealed_files.json && python -m eval.valdev_prep check --ids $LISTDIR/val_plates_both.txt --lists $ROOT/lists --meta $META --summary $SUMMARY --out $ROOT/check.json && python -m eval.frozen_config hashes > $ROOT/hashes_at_start.json"
J_VER=$($SB $CPUO --job-name=${JOBPFX}_verify --cpus-per-task=2 --mem=8G --time=00:45:00 --output=$V/logs/%x-%j.out --wrap "$VER_CMD")
J_PREP=$(STAGES="prep run" ARMS="GTM_T0,GTM_T2" $SB --dependency=afterok:$J_VER $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_prep $CODE/scripts/bouchet/vfz_cpu.sbatch)
J_GA0=$(MODE=a CAPS=T0 $SB --dependency=afterany:$J_PREP $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT0 $CODE/scripts/bouchet/vfz_gpu.sbatch)
J_GA2=$(MODE=a CAPS=T2 $SB --dependency=afterany:$J_PREP $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT2 $CODE/scripts/bouchet/vfz_gpu.sbatch)
J_MID=$(STAGES="lift-a bundle run" ARMS="BASE,CAP" $SB --dependency=afterany:$J_GA0:$J_GA2 $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_mid $CODE/scripts/bouchet/vfz_cpu.sbatch)
J_GB0=$(MODE=b CAPS=T0 $SB --dependency=afterany:$J_MID $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT0 $CODE/scripts/bouchet/vfz_gpu.sbatch)
J_GB2=$(MODE=b CAPS=T2 $SB --dependency=afterany:$J_MID $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT2 $CODE/scripts/bouchet/vfz_gpu.sbatch)
J_FIN=$(STAGES="run" ARMS="SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" $SB --dependency=afterany:$J_GB0:$J_GB2 $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_fin $CODE/scripts/bouchet/vfz_cpu.sbatch)
J_KFB=$(MODE=kfb ARMS="$ARMS_ALL" $SB --dependency=afterany:$J_FIN $GPUO --time=$KFB_TIME --job-name=${JOBPFX}_kfb $CODE/scripts/bouchet/vfz_gpu.sbatch)
# development mode of the scorer = `all` without --seal (the seal kit is for the sealed set); --meta from the validation capture summary, --variant iphone_v2 (the generator sensor)
J_SCORE=$(CODE=$CODE PYMOD=eval.frozen_score TAG=score PYARGS="all --root $ROOT --out $ROOT/score --meta $META --variant iphone_v2 --title 'VAL DEV (development set, not a test result)'" $SB --dependency=afterany:$J_KFB $CPUO --job-name=${JOBPFX}_score --time=06:00:00 $CODE/scripts/bouchet/vfz_py.sbatch)
J_COL=$(CODE=$POST PYMOD=eval.valdev_kcal TAG=collect PYARGS="collect --root $ROOT --a5-root $ROOT --meta $META --rows $ROOT/score --out $ROOT/kcal --label auto" $SB --dependency=afterany:$J_SCORE $CPUO --job-name=${JOBPFX}_collect --time=04:00:00 $CODE/scripts/bouchet/vfz_py.sbatch)
# family M (docs/FAMILY_M.md; CPU from the saved masks; the kcal fallback only for names the copied cache lacks)
# AUTO_ROOT, never `$ROOT`, inside the PYARGS below: bash expands `$ROOT` AFTER the `ROOT=$M_ROOT` of the same prefix-assignment list. The first run of this chain submitted vfz_m (--auto-root = the M root: every task stopped
# in eval.famm_run.check_roots, 0 cells ran) and vfz_mcollect (--a5-root = the M root) that way; both were re-submitted by hand with the automatic root (ids in $V/chain_jobs.txt: m_rerun, mprice_rerun, mcollect_rerun).
AUTO_ROOT=$ROOT
J_MPREP=$($SB --dependency=afterany:$J_KFB $CPUO --job-name=${JOBPFX}_mprep --cpus-per-task=1 --mem=4G --time=01:00:00 --output=$V/logs/%x-%j.out --wrap "set -e; test ! -e $M_ROOT/runs; test ! -e $M_ROOT/RUN_MARKER; mkdir -p $M_ROOT; echo \"\$(date -Is) \$USER code=$CODE auto=$ROOT\" > $M_ROOT/RUN_MARKER; cp -r $ROOT/lists $M_ROOT/lists; cp -r $ROOT/cache $M_ROOT/cache; if [ -f $ROOT/kcal_cache.json ]; then cp $ROOT/kcal_cache.json $M_ROOT/kcal_cache.json; fi; echo prepared $M_ROOT")
J_M=$(CODE=$CODE ROOT=$M_ROOT PYMOD=eval.famm_run TAG=m SHARD=1 PYARGS="run --auto-root $AUTO_ROOT --root $M_ROOT --arms BASE,CAP,SEG,FROZEN1 --poses arkit" $SB --dependency=afterany:$J_MPREP $CPUO --array=0-$((NSH-1))%$THROTTLE --cpus-per-task=2 --mem=16G --time=$CPU_TIME --job-name=${JOBPFX}_m $CODE/scripts/bouchet/vfz_py.sbatch)
J_MPRICE=$(MODE=mprice ROOT=$M_ROOT ARMS="BASE,CAP,SEG,FROZEN1" $SB --dependency=afterany:$J_M $GPUO --time=01:30:00 --job-name=${JOBPFX}_mprice $CODE/scripts/bouchet/vfz_gpu.sbatch)
J_MSCORE=$(CODE=$CODE ROOT=$M_ROOT PYMOD=eval.frozen_score TAG=mscore PYARGS="rows --root $M_ROOT --out $M_ROOT/score_rows --arms BASE,CAP,SEG,FROZEN1 --meta $META" $SB --dependency=afterany:$J_MPRICE $CPUO --job-name=${JOBPFX}_mscore --time=04:00:00 $CODE/scripts/bouchet/vfz_py.sbatch)
J_MCOL=$(CODE=$POST ROOT=$M_ROOT PYMOD=eval.valdev_kcal TAG=mcollect PYARGS="collect --root $M_ROOT --a5-root $AUTO_ROOT --meta $META --rows $M_ROOT/score_rows --out $M_ROOT/kcal --label M" $SB --dependency=afterany:$J_MSCORE $CPUO --job-name=${JOBPFX}_mcollect --time=04:00:00 $CODE/scripts/bouchet/vfz_py.sbatch)
ALL="$J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL $J_MPREP $J_M $J_MPRICE $J_MSCORE $J_MCOL"
J_DONE=$($SB --dependency=afterany:$J_COL:$J_MCOL $CPUO --job-name=${JOBPFX}_done --cpus-per-task=1 --mem=2G --time=00:20:00 --output=$V/logs/%x-%j.out --wrap "set -u; { date -Is; sacct -n -P -X -j $(echo $ALL | tr ' ' ',') -o JobID,JobName,Partition,State,ExitCode,Elapsed,AllocTRES%60; } > $V/DONE.tmp 2>&1; mv $V/DONE.tmp $V/DONE")
printf "verify %s\nprep %s\ngpu_aT0 %s\ngpu_aT2 %s\nmid %s\ngpu_bT0 %s\ngpu_bT2 %s\nfin %s\nkfb %s\nscore %s\ncollect %s\nmprep %s\nm %s\nmprice %s\nmscore %s\nmcollect %s\ndone %s\n" \
  $J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL $J_MPREP $J_M $J_MPRICE $J_MSCORE $J_MCOL $J_DONE > $V/chain_jobs.txt
echo $J_DONE > $V/LAST_JOB
echo "$ALL $J_DONE" | tr ' ' ',' > $V/ALL_JOBS
echo "$(date -Is) vfz chain submitted: code $CODE root $ROOT m $M_ROOT NSH $NSH; last job (done marker) $J_DONE; jobs in $V/chain_jobs.txt" | tee -a $V/STATUS.log
