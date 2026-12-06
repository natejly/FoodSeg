# Rehearsal (i) repeated on the Linux machine (planner's note of 2026-12-06 15:03 CST, check (a)): the identity replay of the midterm's stored inputs through the committed code.
# The stored inputs were fetched from the cluster (views, pm meshes, stored label maps, lift: $ST); the scans are the local development scans, byte for byte the cluster's copies (sha256 of 1501 + 503 files, scans_hash_check.txt).
# `identity --which sarms` needs trimesh (the system python), `identity --which f7` needs open3d (the venv python, which has no trimesh); identity_task imports trimesh at its top even for f7, so the f7 process gets
# the system's trimesh 5.2.2 on its PYTHONPATH (a folder holding one symlink `trimesh`, /tmp/a11_s2/tm_shim); foodscan never imports trimesh.  Two processes, merged afterwards.
ST=/home/nate/data/foodseg_main/realsession/a11_stage2/stored; ID=/home/nate/data/foodseg_main/realsession/a11_stage2/identity
SC=/home/nate/Thesis/lidarsim_data/real2; REPO=/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
cd $REPO/pipeline && export PYTHONPATH=$PWD:$PWD/..
IN="--views $ST/data/sam3d_real_more/views --sam3d $ST/data/sam3d_real_more/sam3d_out --scans $SC --masks $ST/geom_real/masks --lift $ST/data/sam3d_real/scans --f7-scans $SC --knobs ../results/voldial/round1/inputs/knobs.json"
GUARD="nice -n 10 systemd-run --user --scope -q -p MemorySwapMax=0"
$GUARD -p MemoryMax=8G /usr/bin/time -v -o $ID/time_identity_sarms.txt /usr/bin/python3 -u -m eval.realsession_silsam_run identity --which sarms --out $ID/identity_local_sarms.json $IN --work $ID/work_sarms > $ID/identity_sarms.log 2>&1
PYTHONPATH=$PYTHONPATH:/tmp/a11_s2/tm_shim $GUARD -p MemoryMax=10G /usr/bin/time -v -o $ID/time_identity_f7.txt /home/nate/venvs/foodseg-cls/bin/python -u -m eval.realsession_silsam_run identity --which f7 --out $ID/identity_local_f7.json $IN --work $ID/work_f7 > $ID/identity_f7.log 2>&1
