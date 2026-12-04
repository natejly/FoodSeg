cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit
for A in e_dn a_icp b_pg; do bash scripts/bouchet/posefix_local.sh eval.posefix_arm_icp "grid --arm $A --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/grid --refit /home/nate/data/foodseg_main/posefix/refit_out/refit" 5; done
echo "$(date -Is) grids e_dn a_icp b_pg done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
