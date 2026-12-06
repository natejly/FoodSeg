#### STEP env
S1=${S1:-/home/nate/data/foodseg_main/realsession/a11_chain_scratch/S1}   # the session folder (items.csv, scans.csv, plates.csv, plate_floor.csv, scans/, out/fetch/ of the one command); the rehearsal: a scratch copy
OUT=$S1/out/a11; TAG=${TAG:-a11_rehearsal}
NSH=${NSH:-2}                                    # number of cells = number of shards = scans of plan/cells.json (rehearsal 2, session 56); ONE shard is ONE scan
PYC=/home/nate/venvs/foodseg-cls/bin/python      # open3d, no trimesh: the stage `cell`
PYT=/usr/bin/python3                             # trimesh, no open3d: the stages `sil`, `sam`, `collect`, `table` and the tests
REPO=${REPO:-/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes}
cd $REPO/pipeline && export PYTHONPATH=$PWD:$PWD/..
A11="--fetch $S1/out/fetch --items $S1/items.csv --scans $S1/scans.csv --plates $S1/plates.csv --scans-root $S1/scans"
GUARD="nice -n 10 systemd-run --user --scope -q -p MemoryMax=${MEMMAX:-14G} -p MemorySwapMax=0"      # an overrun kills only this run
echo 1000 > /proc/$$/oom_score_adj               # if the machine runs out of memory the kernel kills THIS run first; every child inherits it
freeguard() { f=$(df -BG --output=avail $S1 | tail -1 | tr -dc 0-9); echo "free space before $1: ${f} GB (the chain stops below ${MINFREE:-8} GB)"; if [ "$f" -lt "${MINFREE:-8}" ]; then echo "STOP: less than ${MINFREE:-8} GB are free on the disk of $S1. Free space (never the scans), then run this step again: it skips what exists." >&2; return 1; fi; }
memgate() { n=$(( ${1:?GB needed} * 1024 + 6144 )); while [ "$(awk '/^MemAvailable/{print int($2/1024)}' /proc/meminfo)" -le "$n" ]; do echo "$(date +%T) hold: available memory is not above $1 GB + 6 GB"; sleep 60; done; echo "memory gate passed: $(free -g | sed -n 2p | tr -s ' ')"; }
#### END env
#### STEP plan
$PYC -m eval.realsession_silsam plan $A11 --out $OUT                       # plan/cells.json: the cells (scan, arm, plate), the scored items by id, the measured plate heights; no volume, no mass
#### END plan
#### STEP root
mkdir -p $OUT/root && cp -r $S1/out/fetch/root/. $OUT/root/ && cp -r $S1/out/a9/inputs/root/runs/. $OUT/root/runs/    # the chain's automatic root: result files plus the saved masks (A9's inputs)
#### END root
#### STEP cells
for K in ${ORDER:-$(seq 0 $((NSH-1)))}; do freeguard "cell $K"; memgate ${NEED_GB:-8}; $GUARD /usr/bin/time -v -o $OUT/time_cell_$K.txt $PYC -u -m eval.realsession_silsam_run cell --plan $OUT/plan/cells.json --root $OUT/root --scans-root $S1/scans --out $OUT --work $OUT/work/$K --shard $K --nshards $NSH > $OUT/cell_$K.log 2>&1; done
#### END cells
#### STEP gpu_submit
C=$(git -C $REPO rev-parse HEAD)                 # ONE commit for both calls (other tracks commit to this branch)
echo "views: $(ls $OUT/views | wc -l) files, $(du -sb $OUT/views | cut -f1) bytes"
(cd $REPO && /usr/bin/time -v -o $OUT/time_gpu_deploy.txt bash scripts/bouchet/rs_ss_deploy.sh $C)       # the committed tree to the cluster, idempotent
/usr/bin/time -v -o $OUT/time_gpu_submit.txt bash $REPO/scripts/bouchet/rs_ss_gpu_submit.sh --views $OUT/views --tag $TAG --gpu-time ${GPUT:-00:30:00} --commit $C       # uploads the views, submits the ONE GPU job, writes $OUT/GPU_JOB
#### END gpu_submit
#### STEP gpu_wait
bash $REPO/scripts/tools/cluster_wait.sh --jobs "$(cat $OUT/GPU_JOB)"                                  # ONE command; no polling
#### END gpu_wait
#### STEP gpu_fetch
T=/nfs/roberts/scratch/cpsc4900/cpsc4900_njl36/realsession_a11/$TAG; SSH="ssh -o BatchMode=yes -o ControlMaster=no -o ControlPath=$HOME/.ssh/cm/%r@%h:%p"
$SSH bouchet "test -f $T/DONE_gpu" || { echo "the GPU job's DONE_gpu marker is not there: nothing fetched" >&2; exit 2; }
mkdir -p $OUT/sam3d_out; date '+%F %T' > $OUT/gpu_fetch_start.txt
for SC in $($PYT -c "import json; print(*[c['scan'] for c in json.load(open('$OUT/plan/cells.json'))['cells']])"); do       # scan by scan, ONE stream at a time; the meshes of a scan are `<view stem>__pm.npz`
  freeguard "the meshes of $SC"
  ls $OUT/views | grep "^ss__${SC}__" | sed 's/\.npz$/__pm.npz/' | $SSH bouchet "cd $T/sam3d_out && tar -c -T -" | tar -x --skip-old-files -C $OUT/sam3d_out
  echo "$SC: $(ls $OUT/views | grep -c "^ss__${SC}__") views, $(ls $OUT/sam3d_out | grep -c "^ss__${SC}__") meshes, $(date +%T)"
done
date '+%F %T' > $OUT/gpu_fetch_end.txt
$SSH bouchet "cat $T/gpu_summary.json" > $OUT/gpu_summary.json
$SSH bouchet "sacct -j $(cat $OUT/GPU_JOB) --format=JobID%-14,JobName%-12,Partition%-12,AllocCPUS,Elapsed,CPUTime,MaxRSS,State,ExitCode -P" > $OUT/sacct_gpu.psv
#### END gpu_fetch
#### STEP sil
for K in $(seq 0 $((NSH-1))); do $GUARD /usr/bin/time -v -o $OUT/time_sil_$K.txt $PYT -u -m eval.realsession_silsam_run sil --plan $OUT/plan/cells.json --root $OUT/root --scans-root $S1/scans --out $OUT --shard $K --nshards $NSH > $OUT/sil_$K.log 2>&1; done
#### END sil
#### STEP sam
for K in $(seq 0 $((NSH-1))); do $GUARD /usr/bin/time -v -o $OUT/time_sam_$K.txt $PYT -u -m eval.realsession_silsam_run sam --plan $OUT/plan/cells.json --root $OUT/root --scans-root $S1/scans --out $OUT --sam3d $OUT/sam3d_out --shard $K --nshards $NSH > $OUT/sam_$K.log 2>&1; done
#### END sam
#### STEP collect
/usr/bin/time -v -o $OUT/time_collect.txt $PYT -m eval.realsession_silsam_run collect --out $OUT                    # the small result files into $OUT/fetch_a11, DONE last
#### END collect
#### STEP table
/usr/bin/time -v -o $OUT/time_table.txt $PYT -m eval.realsession_silsam table $A11 --a11 $OUT/fetch_a11 --out $OUT --reference density --label $TAG      # a11_rows.csv, a11_cells.csv, a11_meshes.csv, a11.json, A11.md (session: --reference displacement)
#### END table
