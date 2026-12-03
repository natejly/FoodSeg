#!/bin/bash
#SBATCH --job-name=lidarsim
#SBATCH --account=cpsc4900
#SBATCH --partition=day
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=06:00:00
#SBATCH --output=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/lidarsim/logs/%x-%A_%a.out
# lidarsim stages (docs/LIDAR_SIM_V3.md): lidar_v3 variants of the kept-raw tdsim scenes, paired volume runs, scoring, label-free stats, error maps.
# P holds ONLY $P/lidarsim/STATUS.md (file quota); everything else lives under $S/lidarsim. Env: CODE (deployed tree incl. data/density), STAGE:
#   make       CPU array  VARIANTS="v3p,v3a,..." NSHARD=8 : eval.lidarsim_make -> $VAR/<variant>/<scene>
#   lists      CPU        VARIANTS=...: $LISTS/<variant>.txt ("tdsim<TAB>scan dir"), "lidar" = $GEN/scans; $LISTS/scenes_{dev,test}.txt
#   run        CPU array  VARIANT=v3p COND=sam|gt NSHARD=8 : eval.tdsim_run (work stealing) -> $RUNS/<VARIANT>_<COND>/tdsim/<scene>.json  (VARIANT=lidar = iphone_v2 baseline)
#   score      CPU        ARMS=lidar_sam,v3p_sam,... BASE=lidar_sam SPLIT=dev|test|all OUTN=name [PAIRS=a:b,...]: eval.lidarsim_score -> $S/lidarsim/results/$OUTN
#   labelfree  CPU        VARIANTS="lidar v3p v3a": eval.lidarsim_labelfree on the scans -> $S/lidarsim/labelfree/<variant>/ (real scans: $REAL)
#   calib      CPU        NAME=<config name> CFG=<configs json> [NSC=12]: eval.lidarsim_calib sim (DEV scenes only, label-free stats; v3b calibration) -> $S/lidarsim/calib
#   calibrep   CPU        NAMES=a,b,...: eval.lidarsim_calib report (+ earlier groups) -> $S/lidarsim/calib/report_$OUTN.md
#   sbrun      CPU array  VARIANT=lidar|v3b_nom|lidclean|... RUNGS=B,P NSHARD=8 [LIMIT=n]: surfbias budget (eval.surfbias_run, used as is) on the DEV tdsim scenes -> $S/lidarsim/sb/<VARIANT>/<rung>
#   maps       CPU        SCENE=s903000 FRAMES=3,12 VARIANTS="lidar v3p v3a" : eval.lidarsim_maps -> $S/lidarsim/maps/
# Reads (never writes) $S/tdsim/{gen/{scans,raw,specs}, dump} and $P/tdsim/{scenes.txt,stack_sam_v2.pkl}.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
CODE=${CODE:?}; STAGE=${STAGE:?}
GEN=${GEN:-$S/tdsim/gen}; VAR=${VAR:-$S/lidarsim/var}; RUNS=${RUNS:-$S/lidarsim/runs}; DUMP=${DUMP:-$S/tdsim/dump/single_stock}
SCENES=${SCENES:-$P/tdsim/scenes.txt}; LISTS=${LISTS:-$S/lidarsim/lists}; REAL=${REAL:-$P/geom_real/scans}
mkdir -p $S/lidarsim/logs $LISTS $VAR $RUNS $S/lidarsim/results
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 PYTHONPATH=$CODE:$CODE/pipeline HF_HOME=$P/checkpoints/hf_cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
module load miniconda
T=${SLURM_ARRAY_TASK_ID:-0}; N=${NSHARD:-1}
st() { echo "$(date -Is) $*" >> $P/lidarsim/STATUS.md; }
cd $CODE/pipeline; source activate $P/envs/thesis
echo "stage=$STAGE code=$(cat $CODE/COMMIT 2>/dev/null) task=$T/$N host=$(hostname)"
case $STAGE in
 make)
  python -u -m eval.lidarsim_make --gen $GEN --scenes $SCENES --out $VAR --variants ${VARIANTS:?} --shard $T/$N;;
 lists)
  for v in lidar ${VARIANTS:-v3p}; do
    d=$VAR/$v; [ $v = lidar ] && d=$GEN/scans
    while read -r s; do printf 'tdsim\t%s/%s\n' $d $s; done < $SCENES > $LISTS/$v.txt
  done
  awk '{n=substr($1,2)+0; if (n%4==0||n%4==1) print $1}' $SCENES > $LISTS/scenes_dev.txt
  awk '{n=substr($1,2)+0; if (n%4==2||n%4==3) print $1}' $SCENES > $LISTS/scenes_test.txt
  wc -l $LISTS/*.txt; st "lists written: $(wc -l < $SCENES) scenes";;
 run)
  V=${VARIANT:?}; C=${COND:?}
  python -u -m eval.tdsim_run --list $LISTS/$V.txt --out $RUNS --variant ${V}_${C} --cond $C --dump $DUMP --poses ${POSES:-arkit} --seed $T --deadline-min ${DEADLINE:-330};;
 score)
  python -u -m eval.lidarsim_score --runs $RUNS --arms ${ARMS:?} --base ${BASE:?} --gen $GEN --split ${SPLIT:-dev} --pairs "${PAIRS:-}" --out $S/lidarsim/results/${OUTN:-main};;
 labelfree)
  OUT=$S/lidarsim/labelfree; mkdir -p $OUT
  python -u -m eval.lidarsim_labelfree run --group real --out-dir $OUT --max-frames 80 $(ls -d $REAL/*/ | head -2)
  for v in ${VARIANTS:-lidar v3p}; do
    d=$VAR/$v; [ $v = lidar ] && d=$GEN/scans
    python -u -m eval.lidarsim_labelfree run --group sim_$v --out-dir $OUT --max-frames 24 $(head -${NSCN:-24} $LISTS/scenes_dev.txt | sed "s#^#$d/#")
  done
  python -u -m eval.lidarsim_labelfree table --dir $OUT --md summary.md;;
 calib)
  python -u -m eval.lidarsim_calib sim --gen $GEN --scenes $LISTS/scenes_dev.txt --out $S/lidarsim/calib --name ${NAME:?} --cfg ${CFG:?} --n-scenes ${NSC:-12} --jobs ${SLURM_CPUS_PER_TASK:-4};;
 calibrep)
  python -u -m eval.lidarsim_calib report --root $S/lidarsim/calib --real-dir $S/lidarsim/labelfree --names "${NAMES:-}" --md $S/lidarsim/calib/report_${OUTN:-all}.md --scene-filter $LISTS/scenes_dev.txt --n-scenes ${NSC:-12} --extra ${EXTRA:-};;
 lfclean)     # content ceiling: label-free stats of the noise-free LiDAR grid (tdsim var/lidclean) on the first NSC DEV scenes
  mkdir -p $S/lidarsim/calib/lf
  python -u -m eval.lidarsim_labelfree run --group clean --out-dir $S/lidarsim/calib/lf --max-frames 24 --jobs ${SLURM_CPUS_PER_TASK:-4} $(head -${NSC:-12} $LISTS/scenes_dev.txt | sed "s#^#$S/tdsim/var/lidclean/#");;
 sbrun)
  V=${VARIANT:?}; d=$VAR/$V; [ $V = lidar ] && d=$GEN/scans; [ $V = lidclean ] && d=$S/tdsim/var/lidclean
  while read -r s; do printf 'tdsim\t%s/%s\n' $d $s; done < $LISTS/scenes_dev.txt > $LISTS/sb_$V.txt
  python -u -m eval.surfbias_run --list $LISTS/sb_$V.txt --out $S/lidarsim/sb --tag $V --rungs ${RUNGS:-B,P} --shard $T --nshards $N ${LIMIT:+--limit $LIMIT};;
 terr)         # indicative temporal error correlation (simulated frames ~26 deg apart): TDIR=<dir with scene dirs> TNAME=<label>
  mkdir -p $S/lidarsim/terr
  python -u -m eval.lidarsim_calib terr --json $S/lidarsim/terr/${TNAME:?}.json $(head -${NSC:-12} $LISTS/scenes_dev.txt | sed "s#^#${TDIR:?}/#");;
 maps)
  SPEC=""; for v in ${VARIANTS:-lidar v3p v3a}; do d=$VAR/$v; [ $v = lidar ] && d=$GEN/scans; SPEC="$SPEC,$v=$d"; done
  python -u -m eval.lidarsim_maps --scans ${SPEC#,} --scene ${SCENE:?} --frames ${FRAMES:-3} --out $S/lidarsim/maps/${SCENE}.png --json $S/lidarsim/maps/${SCENE}.json;;
 *) echo bad STAGE; exit 2;;
esac
