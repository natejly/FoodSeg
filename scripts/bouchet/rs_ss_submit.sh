#!/bin/bash
# NOTE (2026-12-06, planner's note of 16:33 CST; it replaces the note of this header written after the rule of 14:15 CST, which the owner removed at about 16:29 and 16:32 CST): this CPU chain on the cluster IS the session's path again,
# as points 12 and 14 of the registered reading of A11 say; running the CPU stages of A11 locally (nice, at most 4 workers) is only a TESTED FALLBACK (planner's notes of 15:03 and 16:33 CST in docs/REAL_SESSION_PREREG.md), used only if a dated note says so before the scans are processed.
# Submit the A11 chain (docs/REAL_SESSION_PREREG.md A11; track MAIN/realsession A11) as ONE dependency chain on the cluster: deploy the committed tree, copy the plan, then
#   rs_ss_cell (CPU array over the cells: the masks-first runs with the F7 hull run, the captures, the SAM 3D views)
#   -> rs_ss_sil (CPU array: F_old and F)  and  rs_ss_gpu (ONE GPU job: SAM 3D on every view)   [both after the cells, afterany]
#   -> rs_ss_sam (CPU array: S_raw, S_ext, S_fuse, after the GPU job, afterany)
#   -> rs_ss_collect (one task: the small result files into $T/fetch_a11, then the DONE marker).
# A stage that finds its inputs missing reports it in its result file; every stage skips what exists, so a second submission recomputes only what is missing.  LOG THE GPU JOB IN /home/nate/Thesis/COORDINATION.md BEFORE RUNNING THIS.
#   bash scripts/bouchet/rs_ss_submit.sh --plan PLAN.json --remote-session NAME --tag TAG [--commit SHA] [--gpu-partition gpu_h100,gpu_h200] [--gpu-time HH:MM:SS] [--cpu-mem 40G] [--max-shards N] [--no-gpu]
#   NAME = the session folder on the cluster under $S/realready/sessions (root/ = the chain's automatic root with the saved masks, scans/ = the scans); TAG = the output folder $S/realsession_a11/TAG
#   prints the job ids (also written to CHAIN_JOBS next to the plan: cell,sil,gpu,sam,collect); wait with: bash scripts/tools/cluster_wait.sh --chain "$(cat CHAIN_JOBS)"
set -euo pipefail
PLAN=""; NAME=""; TAG=""; COMMIT=HEAD; GPUP="gpu_h100,gpu_h200"; GPUT="04:00:00"; MEM="40G"; MAXSH=56; NOGPU=0
while [ $# -gt 0 ]; do case $1 in
  --plan) PLAN=$2; shift 2;; --remote-session) NAME=$2; shift 2;; --tag) TAG=$2; shift 2;; --commit) COMMIT=$2; shift 2;; --gpu-partition) GPUP=$2; shift 2;;
  --gpu-time) GPUT=$2; shift 2;; --cpu-mem) MEM=$2; shift 2;; --max-shards) MAXSH=$2; shift 2;; --no-gpu) NOGPU=1; shift;; *) echo "unknown option $1" >&2; exit 64;; esac; done
[ -f "$PLAN" ] && [ -n "$NAME" ] && [ -n "$TAG" ] || { echo "usage: rs_ss_submit.sh --plan PLAN.json --remote-session NAME --tag TAG [...]" >&2; exit 64; }
P=/nfs/roberts/project/cpsc4900/cpsc4900_njl36; S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH=${RS_SSH:-ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
CODE=$(cd "$HERE/../.." && bash "$HERE/rs_ss_deploy.sh" "$COMMIT")
T=$S/realsession_a11/$TAG; SESS=$S/realready/sessions/$NAME
NC=$(python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))['cells']))" "$PLAN")
NSH=$(( NC < MAXSH ? NC : MAXSH )); [ "$NSH" -ge 1 ] || { echo "the plan has no cells" >&2; exit 2; }
$SSH bouchet "mkdir -p $T/plan $T/logs && test -d $SESS/root/runs && test -d $SESS/scans" || { echo "the cluster session folder $SESS has no root/runs or scans/" >&2; exit 2; }
$SSH bouchet "cat > $T/plan/cells.json" < "$PLAN"
COMMON="--plan $T/plan/cells.json --root $SESS/root --scans-root $SESS/scans --out $T"
sub() {   # sub NAME ARRAY DEP MEM CMD -> job id
  local jn=$1 arr=$2 dep=$3 mem=$4 cmd=$5 a="" d=""
  [ -n "$arr" ] && a="--array=$arr"; [ -n "$dep" ] && d="--dependency=$dep"
  $SSH bouchet "export CODE=$CODE; export CMD='$cmd'; sbatch --parsable --export=ALL --job-name=$jn --mem=$mem $a $d $CODE/scripts/bouchet/rs_ss_cpu.sbatch" | tr -d '[:space:]'
}
J1=$(sub rs_ss_cell "0-$((NSH-1))" "" "$MEM" "python -u -m eval.realsession_silsam_run cell $COMMON --work $S/realsession_a11/work/$TAG/\$SLURM_ARRAY_TASK_ID --shard \$SLURM_ARRAY_TASK_ID --nshards $NSH")
J2=$(sub rs_ss_sil "0-$((NSH-1))" "afterany:$J1" "$MEM" "python -u -m eval.realsession_silsam_run sil $COMMON --shard \$SLURM_ARRAY_TASK_ID --nshards $NSH")
if [ "$NOGPU" = 1 ]; then J3=""; DEP3="afterany:$J1"; else
  J3=$($SSH bouchet "export CODE=$CODE VIEWS=$T/views OUT=$T/sam3d_out ROOT=$T; sbatch --parsable --export=ALL -p $GPUP --nice=500 --time=$GPUT --dependency=afterany:$J1 $CODE/scripts/bouchet/rs_ss_gpu.sbatch" | tr -d '[:space:]')
  DEP3="afterany:$J3"
fi
J4=$(sub rs_ss_sam "0-$((NSH-1))" "$DEP3" "$MEM" "python -u -m eval.realsession_silsam_run sam $COMMON --sam3d $T/sam3d_out --shard \$SLURM_ARRAY_TASK_ID --nshards $NSH")
J5=$(sub rs_ss_collect "" "afterany:$J2:$J4" "4G" "python -u -m eval.realsession_silsam_run collect --out $T")
echo "$J1,$J2,${J3:+$J3,}$J4,$J5" > "$(dirname "$PLAN")/CHAIN_JOBS"
$SSH bouchet "echo \"$(date -Is) a11 chain tag=$TAG session=$NAME code=$CODE jobs cell=$J1 sil=$J2 gpu=${J3:-none} sam=$J4 collect=$J5\" >> $S/realsession_a11/submissions.log"
echo "code $CODE; tag $TAG; jobs cell=$J1 sil=$J2 gpu=${J3:-none} sam=$J4 collect=$J5"
echo "marker: $T/fetch_a11/DONE; wait: bash scripts/tools/cluster_wait.sh --chain \"\$(cat $(dirname "$PLAN")/CHAIN_JOBS)\""
