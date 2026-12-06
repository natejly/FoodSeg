#### STEP env
set -o pipefail
S1=${S1:-/home/nate/data/foodseg_main/realsession/a11_chain_scratch/S1}   # the session folder (items.csv, scans.csv, plates.csv, plate_floor.csv, scans/, out/fetch/ of the one command); the rehearsal: a scratch copy
OUT=$S1/out/a11; TAG=${TAG:-a11_rehearsal}
SESSION=${SESSION:-sample_session2}              # the session folder on the cluster under $S/realready/sessions: root/ (the chain's root with the saved masks) and scans/; the rehearsal: the copy the A3 rehearsal uploaded
PYC=/home/nate/venvs/foodseg-cls/bin/python      # open3d, no trimesh: the plan step
PYT=/usr/bin/python3                             # trimesh, no open3d: the table step
REPO=${REPO:-/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes}
S=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36
SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
cd $REPO/pipeline && export PYTHONPATH=$PWD:$PWD/..
A11="--fetch $S1/out/fetch --items $S1/items.csv --scans $S1/scans.csv --plates $S1/plates.csv --scans-root $S1/scans"
#### END env
#### STEP plan
$PYC -m eval.realsession_silsam plan $A11 --out $OUT                       # plan/cells.json: the cells (scan, arm, plate), the scored items by id, the measured plate heights; no volume, no mass
#### END plan
#### STEP deploy
C=${COMMIT:-$(git -C $REPO rev-parse --short=8 HEAD)}; echo $C > $OUT/COMMIT       # ONE pinned commit for every later step (the rehearsal: HEAD of the day; the session: the commit the registration names)
git -C $REPO archive $C pipeline scripts results/heat/names/frozen.json results/frozen/model_hashes.txt results/voldial results/s3deasy/frozen_s3d.json | wc -c > $OUT/deploy_bytes.txt     # size of the upload (the path list of rs_ss_deploy.sh)
cd $REPO && /usr/bin/time -v -o $OUT/time_deploy.txt bash scripts/bouchet/rs_ss_deploy.sh $C | tee $OUT/deploy.log      # the committed tree to $S/realsession_a11/code_<sha8>; prints the code dir; does nothing when it is there
#### END deploy
#### STEP submit
GPUT=${GPUT:-00:30:00}                           # the rehearsal's cap of 0.5 GPU-hours; the session: GPUT=04:00:00
cd $REPO && /usr/bin/time -v -o $OUT/time_submit.txt bash scripts/bouchet/rs_ss_submit.sh --plan $OUT/plan/cells.json --remote-session $SESSION --tag $TAG --commit $(cat $OUT/COMMIT) --gpu-time $GPUT | tee $OUT/submit.log      # ONE dependency chain: cell array, sil array, the ONE GPU job, sam array, collect; writes $OUT/plan/CHAIN_JOBS
#### END submit
#### STEP wait
bash $REPO/scripts/tools/cluster_wait.sh --chain "$(cat $OUT/plan/CHAIN_JOBS)"      # ONE command, no polling; exit 4 = the time budget is used up: run the same command again
#### END wait
#### STEP fetch
J=$(cat $OUT/plan/CHAIN_JOBS); T=$S/realsession_a11/$TAG
date '+%F %T %Z' > $OUT/fetch_start.txt
bash $REPO/scripts/bouchet/rs_ss_fetch.sh $OUT $TAG "$J"                      # ONE tar stream of $T/fetch_a11 (tables and run records: no mesh, no view); sacct.psv; gpu_summary.json
date '+%F %T %Z' > $OUT/fetch_end.txt
du -sb $OUT/fetch_a11 > $OUT/fetch_bytes.txt
$SSH bouchet "sacct -j $J --format=JobID%-22,JobName%-14,Partition%-14,AllocCPUS,ReqMem,Elapsed,TotalCPU,UserCPU,SystemCPU,MaxRSS,MaxVMSize,State,ExitCode,Start,End -P" > $OUT/sacct_cost.psv      # elapsed, CPU time used and peak memory of every stage and task
$SSH bouchet "cd $T/sam3d_out && ls -l *__pm.npz | awk '{print \$5, \$9}'" > $OUT/mesh_sizes_cluster.txt      # the size of every mesh file, read on the cluster (the meshes stay there)
$SSH bouchet "cd $T && du -sb views sam3d_out cells sil sam fetch_a11 2>/dev/null; du -sb $S/realsession_a11/work/$TAG 2>/dev/null" > $OUT/disk_cluster.txt      # bytes on scratch per folder
#### END fetch
#### STEP table
/usr/bin/time -v -o $OUT/time_table.txt $PYT -m eval.realsession_silsam table $A11 --a11 $OUT/fetch_a11 --out $OUT --reference density --label $TAG      # a11_rows.csv, a11_cells.csv, a11_meshes.csv, a11.json, A11.md (session: --reference displacement)
#### END table
