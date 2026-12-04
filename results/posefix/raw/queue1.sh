cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache
for A in a_icp e_dn b_pg a_icp_E; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
  echo "$(date -Is) vol run $A done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
