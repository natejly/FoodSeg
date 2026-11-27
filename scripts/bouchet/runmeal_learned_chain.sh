#!/bin/bash
# Submit the rest of the run_meal-learned chain as dependent Slurm jobs (survives laptop disconnects).  Run on the cluster:
#   GEN_IDS="33051919 33051920 33051921 33051922" RUN_IDS="33054001 33054003 33054004 33054005 33054006" DEADLINE_MIN=150 bash runmeal_learned_chain.sh
# generation (already queued)  ->  check (leakage / provenance assertions; abort on violation)  ->  run_meal on the fresh set (SAM 3 on GPU + GT masks on CPU)
#   ->  table (afterany all runs | deadline)  ->  select sam / select gt (parallel)  ->  transfer + freeze  ->  score (each held-out set once) + safety  ->  report
# Every table is written under $RL/out; nothing is pulled interactively.  The scoring job refuses to run before frozen.ok exists and logs every look.
set -euo pipefail
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; RL=$P/resume_rmlearn; B=$RL/code/scripts/bouchet; cd $B
GEN_IDS=${GEN_IDS:?}; RUN_IDS=${RUN_IDS:?}; DEADLINE_MIN=${DEADLINE_MIN:-150}
KD="--kill-on-invalid-dep=yes"
dep_any() { echo "--dependency=afterany:$(echo $* | tr ' ' ':')"; }
GX="--cpus-per-task=8 --mem=48G --time=03:00:00 --gpus=1"
CHK=$(sbatch --parsable $KD $(dep_any $GEN_IDS) --time=00:30:00 --export=ALL,STAGE=check runmeal_learned_stage.sbatch)
FIDS=""
for part in gpu_rtx6000 gpu_b200 gpu; do
  j=$(sbatch --parsable $KD --dependency=afterok:$CHK --partition=$part $GX --export=ALL,COND=sam,LIST=fresh.txt --array=0-5 runmeal_learned_run.sbatch); FIDS="$FIDS $j"
done
j=$(sbatch --parsable $KD --dependency=afterok:$CHK --export=ALL,COND=gt,LIST=fresh.txt --array=0-15 runmeal_learned_run.sbatch); FIDS="$FIDS $j"
T1=$(sbatch --parsable $KD $(dep_any $RUN_IDS $FIDS) --time=01:00:00 --export=ALL,STAGE=table runmeal_learned_stage.sbatch)
T2=$(sbatch --parsable --begin=now+${DEADLINE_MIN}minutes --time=01:00:00 --export=ALL,STAGE=table runmeal_learned_stage.sbatch)
TD="--dependency=afterok:$T1?afterok:$T2"
SS=$(sbatch --parsable $KD $TD --time=03:00:00 --export=ALL,STAGE=select,COND=sam runmeal_learned_stage.sbatch)
SG=$(sbatch --parsable $KD $TD --time=03:00:00 --export=ALL,STAGE=select,COND=gt runmeal_learned_stage.sbatch)
TR=$(sbatch --parsable $KD --dependency=afterok:$SS:$SG --time=01:00:00 --export=ALL,STAGE=transfer runmeal_learned_stage.sbatch)
FZ=$(sbatch --parsable $KD --dependency=afterok:$SS:$SG --time=01:00:00 --export=ALL,STAGE=freeze runmeal_learned_stage.sbatch)
SC=$(sbatch --parsable $KD --dependency=afterok:$FZ --time=02:00:00 --export=ALL,STAGE=score runmeal_learned_stage.sbatch)
SF=$(sbatch --parsable $KD --dependency=afterok:$FZ --time=01:00:00 --export=ALL,STAGE=safety runmeal_learned_stage.sbatch)
RP=$(sbatch --parsable --dependency=afterany:$SC:$SF:$TR --time=00:30:00 --export=ALL,STAGE=report runmeal_learned_stage.sbatch)
echo "CHAIN: gen=$GEN_IDS runs=$RUN_IDS | check=$CHK fresh_runs=$FIDS | table=$T1/$T2(deadline +${DEADLINE_MIN}min) | select sam=$SS gt=$SG | transfer=$TR freeze=$FZ | score=$SC safety=$SF | report=$RP" | tee $RL/CHAIN_JOBS.txt
