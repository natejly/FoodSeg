cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
until grep -q "vol run g_level_grav done" /home/nate/data/foodseg_main/posefix/STATUS.md; do sleep 20; done
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache
bash scripts/bouchet/posefix_local.sh eval.posefix_arm_icp "grid --arm c_col --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/grid --refit /home/nate/data/foodseg_main/posefix/refit_out/refit" 5
echo "$(date -Is) grid c_col (rerun) done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm c_col --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
echo "$(date -Is) vol run c_col (rerun) done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
