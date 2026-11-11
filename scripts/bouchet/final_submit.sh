#!/bin/bash
# One-command launch of the final default evaluation.  On the Bouchet login node, after the lead rsynced pipeline/ scripts/ data/density to $PROJ/resume_final/code/:
#     cd $PROJ/resume_final && bash code/scripts/bouchet/final_submit.sh          (DRY=1: only echo the sbatch commands, submit nothing)
# Job ids go to $ROOT/jobs.txt (SET CFG JOBID).  Configs: F no flags | P previous default | A A-only default | L --carve-legacy.
# Sets: mf3d nvc nvd mf3dd mf3dn5 (out/<set>/<cfg>), analytic (out/analytic_2, _5c), synth v3 / v4 (out/synth_<ds>/<rung>).
PROJ=${PROJ:-/nfs/roberts/project/cpsc4900/cpsc4900_njl36}; ROOT=${ROOT:-$PROJ/resume_final}; S=${S:-$ROOT/code/scripts/bouchet}
if [ -n "$DRY" ]; then ROOT=${ROOT_DRY:-/tmp/final_dry}; fi
mkdir -p $ROOT/logs $ROOT/out; : >> $ROOT/jobs.txt
HELD=$(cat $PROJ/resume_default/keys_mf3d_heldout.txt 2>/dev/null)
if [ -z "$HELD" ]; then [ -n "$DRY" ] && HELD=held_keys_placeholder || { echo "missing $PROJ/resume_default/keys_mf3d_heldout.txt"; exit 1; }; fi
flags() {
  case $1 in
    F) echo "";;
    P) echo "--no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2";;
    A) echo "--dish-surface off --fuse-stride 2 --fuse-min-conf 2";;
    L) echo "--carve-legacy";;
  esac
}
sb() {   # sbatch args; prints the job id (env vars are passed by the caller as a prefix, never via --export, so KEYS commas survive)
  if [ -n "$DRY" ]; then echo "sbatch $*" >&2; echo DRY; else ${SBATCH_BIN:-sbatch} --parsable "$@"; fi
}
log() { echo "$*" | tee -a $ROOT/jobs.txt; }
sub() {  # SET CFG KEYS NSHARDS
  local id; id=$(SET=$1 CFG=$2 FLAGS="$(flags $2)" KEYS="$3" NSHARDS=$4 sb -J fin_$1_$2 --array=0-$(($4-1)) --export=ALL $S/final_run.sbatch); log $1 $2 $id
}
# shards: refine-on configs (F, A) are ~4x slower than P / L (real_defaults_submit.sh: 16 vs 4 on mf3d)
if [ -z "$DSS" ]; then   # DSS set = synth only (v4 later)
for c in F P A L; do
  if [ $c = F ] || [ $c = A ]; then n=(16 8 8 8 8); else n=(4 2 2 2 2); fi
  sub mf3d   $c ""      ${n[0]}
  sub nvc    $c ""      ${n[1]}
  sub nvd    $c ""      ${n[2]}
  sub mf3dd  $c "$HELD" ${n[3]}
  sub mf3dn5 $c ""      ${n[4]}
done
log analytic - $(sb -J fin_an $S/final_analytic.sbatch)
fi
for ds in ${DSS:-v3}; do   # v4 is held back until the final code is frozen: DSS=v4 submits only it
  log synth_$ds GT $(DS=$ds NSHARDS=10 sb -J fin_syn_$ds --array=0-9 --export=ALL $S/final_synth.sbatch)
  log synth_$ds SAM $(DS=$ds NSHARDS=5 SAM=1 sb -J fin_sam_$ds --array=0-4 --export=ALL $S/final_synth.sbatch)
done
