#!/bin/bash
# Verifier-2 submission, run on the Bouchet login node:  cd $PROJ/verify2 && bash code/pipeline/eval/verify2_submit.sh [group...]
# groups: core abl robust synth   (default all).  Job ids -> $ROOT/jobs.txt ("TAG SET CFG JOBID").  Never uses sync.sh.
PROJ=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; ROOT=$PROJ/verify2; S=$ROOT/code/pipeline/eval
mkdir -p $ROOT/logs $ROOT/out; : >> $ROOT/jobs.txt
HELD=$(cat $PROJ/resume_default/keys_mf3d_heldout.txt)
MF=$PROJ/data/metafood3d/e2e_scans; NV=$PROJ/data/nv3d_e2e/scans
declare -A FL=( [F]="" [P]="--no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2" [L]="--carve-legacy"
  [Pv]="--no-pose-refine --no-support-local --dish-surface off"                      # P + view policy only
  [Ps]="--no-pose-refine --dish-surface off --fuse-stride 2 --fuse-min-conf 2"        # P + support-local only
  [Fr]="--no-pose-refine"                                                             # F - refine
  [Fv]="--fuse-stride 2 --fuse-min-conf 2"                                            # F - view policy
  [Fs]="--no-support-local"                                                           # F - support-local
  [Fd]="--dish-surface off" )                                                         # F - dish surface
sub() {   # SET CFG SC KEYS NSHARDS [DEP] [TAG]
  local id dep=""; [ -n "$6" ] && dep="--dependency=afterok:$6"
  id=$(SET=$1 CFG=$2 SC=$3 KEYS="$4" FLAGS="${FL[${2%2}]}" NSHARDS=$5 sbatch --parsable $dep -J v2_$1_$2 --array=0-$(($5-1)) --export=ALL $S/verify2_run.sbatch)
  echo "${7:-x} $1 $2 $id" | tee -a $ROOT/jobs.txt
}
G=${@:-core abl robust synth}
has() { [[ " $G " == *" $1 "* ]]; }
if has core; then
  for c in F P L; do
    if [ $c = F ]; then n=(16 8 8 6 6); else n=(3 2 2 2 2); fi
    sub mf3d $c $MF "" ${n[0]} "" core;  sub nvc $c $NV "" ${n[1]} "" core
    sub nvd $c $PROJ/data/nv3d_e2e/scans_dd "" ${n[2]} "" core
    sub mf3dd $c $PROJ/resume_pose2/data/mf3d_dd "$HELD" ${n[3]} "" core
    sub mf3dn5 $c $PROJ/resume_hull/data/mf3d_n5 "" ${n[4]} "" core
  done
  sub nvd F2 $PROJ/data/nv3d_e2e/scans_dd "" 8 "" core
  sub mf3dd F2 $PROJ/resume_pose2/data/mf3d_dd "$HELD" 6 "" core
fi
if has abl; then
  for c in Pv Ps Fr; do sub mf3d $c $MF "" 3 "" abl; sub nvc $c $NV "" 2 "" abl; done
  for c in Fv Fs; do sub mf3d $c $MF "" 16 "" abl; sub nvc $c $NV "" 8 "" abl; done
  sub nvc Fd $NV "" 8 "" abl; sub mf3d Fd $MF "$HELD" 6 "" abl
fi
if has robust; then
  PREP=$(sbatch --parsable $S/verify2_prep.sbatch); echo "prep - - $PREP" | tee -a $ROOT/jobs.txt
  D=$ROOT/data
  for c in F P L; do
    if [ $c = F ]; then a=8; b=6; else a=2; b=2; fi
    sub nv_s1 $c $D/nv_s1 "" $a $PREP rob;   sub nv_s1x15 $c $D/nv_s1x15 "" $a $PREP rob
    sub mf_s1 $c $D/mf_s1 "" $b $PREP rob;   sub mf_s1x15 $c $D/mf_s1x15 "" $b $PREP rob
    sub nv_n5 $c $D/nv_n5 "" $a $PREP rob;   sub nv_n5_dd $c $D/nv_n5_dd "" $a $PREP rob
    sub mfn5_dd $c $D/mfn5_dd "" $b $PREP rob
  done
fi
if has synth; then
  for ds in v3 v4; do id=$(DS=$ds NSHARDS=10 sbatch --parsable -J v2syn_$ds --array=0-9 --export=ALL $S/verify2_synth.sbatch); echo "syn $ds - $id" | tee -a $ROOT/jobs.txt; done
  id=$(sbatch --parsable $S/verify2_analytic.sbatch); echo "ana - - $id" | tee -a $ROOT/jobs.txt
fi
