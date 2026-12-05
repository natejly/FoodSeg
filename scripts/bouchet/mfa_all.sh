#!/bin/bash
# MF3D ARMS: the frozen arms on the DEV scenes of the EASY single-food set (track MAIN/mf3d-arms; DEVELOPMENT assets, nothing here is a test result or a selection); job-name prefix mfa_.
#   bash $CODE/scripts/bouchet/mfa_all.sh CODE          (login node, bash only; CODE = the output of `bash scripts/bouchet/mfa_deploy.sh <commit>`; DRY=1 prints the submissions and changes nothing)
# What runs (docs/MF3D_SINGLE.md 0.8; /home/nate/data/foodseg_main/mf3d/STATUS.md section D): the arms BASE (T0), CAP (T2), SEG (T0), FROZEN1 (T2), NAM8 (T2) and the diagnostic rows GTM_T0 / GTM_T2 (GT masks and names)
# and ORN_T0 / ORN_T2 (oracle names), automatic stage order only (no family-M stages), the scorer in development mode (no --seal). The frozen runner, GPU stages, scorer and collector (eval.frozen_run /
# frozen_gpu / frozen_score, eval.valdev_kcal) run UNCHANGED from CODE; the first job re-hashes the whole sealed file list (python -m eval.frozen_config verify) and re-runs the list / metadata checks.
# This script is vrs_all.sh (MAIN/valrep) with: (a) one root of its own, $S/mf3d/arms/main, logs / status / outputs under $S/mf3d/arms; (b) both captures T0 and T2 and the arms of the validation chain without family M;
# (c) lists and META from `python -m eval.mfa_prep` (DEV scenes of results/voldial/easy_split_v2.tsv only; the prep job `mfa_prep.sbatch` writes them and the check json before this script is run); (d) ALL GPU stages
# pinned to ONE GPU type (GPU_PART, default gpu_h200: the type the validation run's SAM 3 stages ran on; SAM 3 output differs between GPU types) and submitted with --nice=1000 (other tracks' GPU jobs go first);
# (e) every dependency `afterok`: a failed stage stops the chain (its dependents stay pending as DependencyNeverSatisfied; `cluster_wait.sh` exits 2 on them) instead of scoring half a run; the last job `done` runs after
# ALL chain jobs ended (afterany) and writes $V/DONE (first line RESULT=ALL_COMPLETED | NOT_ALL_COMPLETED) and, when a job did not complete, $V/FAILED.  ONE wait: `--prefix mfa_ --marker $V/DONE --fail-marker $V/FAILED`.
# Chain: verify (sealed hashes, list / META check) -> prep (CPU array; crops, GTM_T0 / GTM_T2) -> gpu_a T0 | T2 (8B namer, SAM 3 dump) -> mid (lift-a, bundle, BASE / CAP) -> gpu_b T0 | T2 (A5, pass-B dump)
#   -> fin (SEG FROZEN1 NAM8 ORN_T0 ORN_T2) -> kfb (kcal fallback: local vLLM, no paid API) -> score (eval.frozen_score all) -> collect (eval.valdev_kcal collect) -> done.
# env: V ($S/mf3d/arms)  ROOT ($V/main)  LISTDIR ($V/lists)  META ($V/meta/META.json)  NSH (array size, 34)  THROTTLE (array tasks at a time, 17)  JOBPFX (mfa)  GPU_PART (gpu_h200)  DRY (0)
#      CPU_TIME (04:00:00)  GPUA_TIME (03:00:00)  GPUB_TIME (02:00:00)  KFB_TIME (01:00:00)  NICE_CPU (500)  NICE_GPU (1000)  KILL (optional: --kill-on-invalid-dep=yes)  MFA_S / MFA_P (test hooks: the scratch and project roots)
set -euo pipefail
CODE=$(readlink -f "${1:?CODE}")
P=${MFA_P:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; S=${MFA_S:-/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36}
V=${V:-$S/mf3d/arms}; ROOT=${ROOT:-$V/main}; LISTDIR=${LISTDIR:-$V/lists}; META=${META:-$V/meta/META.json}
NSH=${NSH:-34}; THROTTLE=${THROTTLE:-17}; JOBPFX=${JOBPFX:-mfa}; GPU_PART=${GPU_PART:-gpu_h200}; DRY=${DRY:-0}
CPU_TIME=${CPU_TIME:-04:00:00}; GPUA_TIME=${GPUA_TIME:-03:00:00}; GPUB_TIME=${GPUB_TIME:-02:00:00}; KFB_TIME=${KFB_TIME:-01:00:00}; NICE_CPU=${NICE_CPU:-500}; NICE_GPU=${NICE_GPU:-1000}
KILL=${KILL:-}   # optional: KILL=--kill-on-invalid-dep=yes cancels the dependents of a failed job (default: they stay pending as DependencyNeverSatisfied and can be re-linked with scontrol)
case "$V" in $S/mf3d/arms|$S/mf3d/arms/*) ;; *) echo "FATAL: V must be under $S/mf3d/arms"; exit 1;; esac
case "$V $ROOT $LISTDIR $META" in *frozen/confirm*|*confirmcap*|*nightgen2*) echo "FATAL: a path is inside a sealed tree"; exit 1;; esac
case "$ROOT" in $V/*) ;; *) echo "FATAL: ROOT must be under $V"; exit 1;; esac
test -s "$LISTDIR/T0.txt" -a -s "$LISTDIR/T2.txt" -a -s "$V/dev_sids.txt" || { echo "FATAL: $LISTDIR lacks T0.txt / T2.txt or $V/dev_sids.txt (run the prep job mfa_prep.sbatch first)"; exit 1; }
test -s "$META" -a -s "$V/sealed_files.json" || { echo "FATAL: $META or $V/sealed_files.json missing (the prep job writes both)"; exit 1; }
# the lists hold exactly the DEV scenes of the prep job (T0 and T2: the same scenes in the same order, ONE set name), and the prep job's own checks passed (51 scenes / 22 categories / both captures / no TEST scene: lists_check.json)
sids() { awk -F'\t' '{n=split($2,a,"/"); print a[n]}' "$1"; }   # scene id = basename of the scan dir (column 2; column 1 is the set name)
cmp -s <(sids "$LISTDIR/T0.txt") <(sids "$LISTDIR/T2.txt") || { echo "FATAL: T0.txt and T2.txt do not list the same scenes in the same order"; exit 1; }
cmp -s <(sids "$LISTDIR/T0.txt" | sort) <(sort "$V/dev_sids.txt") || { echo "FATAL: the lists differ from $V/dev_sids.txt"; exit 1; }
test "$(cat "$LISTDIR/T0.txt" "$LISTDIR/T2.txt" | cut -f1 | sort -u | wc -l)" = 1 || { echo "FATAL: the lists must carry ONE constant set name in column 1"; exit 1; }
n_sealed=$(cat <(sids "$LISTDIR/T0.txt") <(sids "$LISTDIR/T2.txt") | grep -Ec '^s99[67][0-9]{3}$' || true)   # grep -c, not -q: under pipefail an early-exiting grep -q makes `cat` die of SIGPIPE and the test silently false
[ "$n_sealed" = 0 ] || { echo "FATAL: a scene of the sealed blocks s996000-s997999 is in a list"; exit 1; }
jq -e '.ok == true' "$V/lists_check.json" >/dev/null || { echo "FATAL: $V/lists_check.json is missing or not ok"; exit 1; }
grep -q '^seal verified (810 files)$' "$V/verify.txt" || { echo "FATAL: $V/verify.txt does not say 'seal verified (810 files)' (run the prep job)"; exit 1; }
for f in "$S/name3d/models/siglip2_so400m" "$S/name3d/models/minicpmv46" "$S/name3d/b0/vocab.json" "$P/envs/thesis" "$P/envs/vlm"; do test -e "$f" || { echo "FATAL: $f missing"; exit 1; }; done
if [ "$DRY" != 1 ]; then test ! -e "$ROOT/RUN_MARKER" || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }; fi
export CODE NSH
sb() {   # sbatch --parsable --export=ALL "$@" (the id is also appended to $V/.submitted); DRY=1 prints it (with the stage variables) and returns a fake id
  if [ "$DRY" = 1 ]; then echo "DRY sbatch $* [STAGES=${STAGES:-} ARMS=${ARMS:-} CAPS=${CAPS:-} MODE=${MODE:-} ROOT=${ROOT:-} PYMOD=${PYMOD:-} TAG=${TAG:-} PYARGS={${PYARGS:-}}]" >&2; echo "DRY$RANDOM"
  else local id; id=$(sbatch --parsable --export=ALL "$@") || return 1; echo "$id" >> "$V/.submitted"; echo "$id"; fi
}
on_err() {   # a failed submission: cancel what this run submitted and free the root for a new run
  echo "FATAL: a submission failed: cancelling the jobs this run submitted and removing the RUN_MARKER" >&2
  [ -s "$V/.submitted" ] && scancel $(cat "$V/.submitted") 2>/dev/null
  rm -f "$ROOT/RUN_MARKER" "$V/.submitted"
}
if [ "$DRY" != 1 ]; then
  trap on_err ERR; rm -f "$V/.submitted"; mkdir -p "$ROOT/lists" "$V/logs"
  ( set -o noclobber; echo "$(date -Is) $USER code=$CODE gpu=$GPU_PART" > "$ROOT/RUN_MARKER" ) 2>/dev/null || { echo "FATAL: $ROOT/RUN_MARKER exists: one run per root"; exit 1; }
  cp "$LISTDIR/T0.txt" "$LISTDIR/T2.txt" "$ROOT/lists/"
fi
CPUO="--nice=$NICE_CPU --account=cpsc4900 --partition=day"; GPUO="--nice=$NICE_GPU --partition=$GPU_PART"
ARMS_ALL="BASE,CAP,SEG,FROZEN1,NAM8,ORN_T0,ORN_T2,GTM_T0,GTM_T2"
SPLIT=$CODE/results/voldial/easy_split_v2.tsv; OBJ=$CODE/results/mf3d/easy_objects.tsv
VER_CMD="module load miniconda >/dev/null 2>&1; source activate $P/envs/thesis; export PYTHONPATH=$CODE:$CODE/pipeline; cd $CODE/pipeline; python -m eval.frozen_config verify $V/sealed_files.json && python -m eval.mfa_prep check --split $SPLIT --objects $OBJ --lists $ROOT/lists --meta $META --scan-root $S/mf3d --state-dir $S/mf3d/state/done --out $ROOT/check.json && python -m eval.frozen_config hashes > $ROOT/hashes_at_start.json"
J_VER=$(sb $CPUO --job-name=${JOBPFX}_verify --cpus-per-task=2 --mem=8G --time=00:45:00 --output=$V/logs/%x-%j.out --wrap "$VER_CMD")
J_PREP=$( export STAGES="prep run" ARMS="GTM_T0,GTM_T2" ROOT=$ROOT; sb --dependency=afterok:$J_VER $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_prep $CODE/scripts/bouchet/mfa_cpu.sbatch )
J_GA0=$( export MODE=a CAPS=T0 ROOT=$ROOT; sb --dependency=afterok:$J_PREP $KILL $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT0 $CODE/scripts/bouchet/mfa_gpu.sbatch )
J_GA2=$( export MODE=a CAPS=T2 ROOT=$ROOT; sb --dependency=afterok:$J_PREP $KILL $GPUO --time=$GPUA_TIME --job-name=${JOBPFX}_gpu_aT2 $CODE/scripts/bouchet/mfa_gpu.sbatch )
J_MID=$( export STAGES="lift-a bundle run" ARMS="BASE,CAP" ROOT=$ROOT; sb --dependency=afterok:$J_GA0:$J_GA2 $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_mid $CODE/scripts/bouchet/mfa_cpu.sbatch )
J_GB0=$( export MODE=b CAPS=T0 ROOT=$ROOT; sb --dependency=afterok:$J_MID $KILL $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT0 $CODE/scripts/bouchet/mfa_gpu.sbatch )
J_GB2=$( export MODE=b CAPS=T2 ROOT=$ROOT; sb --dependency=afterok:$J_MID $KILL $GPUO --time=$GPUB_TIME --job-name=${JOBPFX}_gpu_bT2 $CODE/scripts/bouchet/mfa_gpu.sbatch )
J_FIN=$( export STAGES="run" ARMS="SEG,FROZEN1,NAM8,ORN_T0,ORN_T2" ROOT=$ROOT; sb --dependency=afterok:$J_GB0:$J_GB2 $KILL $CPUO --array=0-$((NSH-1))%$THROTTLE --time=$CPU_TIME --job-name=${JOBPFX}_fin $CODE/scripts/bouchet/mfa_cpu.sbatch )
J_KFB=$( export MODE=kfb ARMS="$ARMS_ALL" ROOT=$ROOT; sb --dependency=afterok:$J_FIN $KILL $GPUO --time=$KFB_TIME --job-name=${JOBPFX}_kfb $CODE/scripts/bouchet/mfa_gpu.sbatch )
# development mode of the scorer = `all` without --seal; --meta = META.json of the DEV scenes (eval.mfa_prep), --variant iphone_v2 (the generator sensor of every capture of this set)
J_SCORE=$( export CODE=$CODE ROOT=$ROOT PYMOD=eval.frozen_score TAG=score PYARGS="all --root $ROOT --out $ROOT/score --meta $META --variant iphone_v2 --title 'EASY-single DEV (development set, not a test result)'"; sb --dependency=afterok:$J_KFB $KILL $CPUO --job-name=${JOBPFX}_score --time=04:00:00 $CODE/scripts/bouchet/mfa_py.sbatch )
J_COL=$( export CODE=$CODE ROOT=$ROOT PYMOD=eval.valdev_kcal TAG=collect PYARGS="collect --root $ROOT --a5-root $ROOT --meta $META --rows $ROOT/score --out $ROOT/kcal --label auto"; sb --dependency=afterok:$J_SCORE $KILL $CPUO --job-name=${JOBPFX}_collect --time=03:00:00 $CODE/scripts/bouchet/mfa_py.sbatch )
ALL="$J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL"
ALL_COMMA=$(echo $ALL | tr ' ' ',')
J_DONE=$(sb --dependency=afterany:$(echo $ALL | tr ' ' ':') $CPUO --job-name=${JOBPFX}_done --cpus-per-task=1 --mem=2G --time=00:20:00 --output=$V/logs/%x-%j.out --wrap "bash $CODE/scripts/bouchet/mfa_done.sh $V $ALL_COMMA")
if [ "$DRY" = 1 ]; then echo "DRY: $(echo $ALL | wc -w) chain jobs + done $J_DONE; GPU stages on --partition=$GPU_PART --nice=$NICE_GPU; nothing changed"; exit 0; fi
printf "verify %s\nprep %s\ngpu_aT0 %s\ngpu_aT2 %s\nmid %s\ngpu_bT0 %s\ngpu_bT2 %s\nfin %s\nkfb %s\nscore %s\ncollect %s\ndone %s\n" $J_VER $J_PREP $J_GA0 $J_GA2 $J_MID $J_GB0 $J_GB2 $J_FIN $J_KFB $J_SCORE $J_COL $J_DONE > $V/chain_jobs.txt
echo $J_DONE > $V/LAST_JOB
echo "$ALL_COMMA,$J_DONE" > $V/ALL_JOBS
rm -f "$V/.submitted"; trap - ERR
echo "$(date -Is) mfa chain submitted: code $CODE root $ROOT NSH $NSH gpu $GPU_PART nice $NICE_GPU; last job (done marker) $J_DONE; jobs in $V/chain_jobs.txt" | tee -a $V/STATUS.log
