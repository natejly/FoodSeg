cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
until grep -q "grid c_col done" /home/nate/data/foodseg_main/posefix/STATUS.md; do sleep 20; done
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache
PYTHONPATH=$PWD:$PWD/pipeline /home/nate/venvs/foodseg-cls/bin/python -m eval.posefix_arm_icp select --arm e_bias --out /home/nate/data/foodseg_main/posefix/grid --write-chosen > /home/nate/data/foodseg_main/posefix/logs/select_e_bias.log 2>&1
PYTHONPATH=$PWD:$PWD/pipeline /home/nate/venvs/foodseg-cls/bin/python -m eval.posefix_arm_icp select --arm c_col --out /home/nate/data/foodseg_main/posefix/grid --write-chosen > /home/nate/data/foodseg_main/posefix/logs/select_c_col.log 2>&1
echo "$(date -Is) e_bias, c_col selected" >> /home/nate/data/foodseg_main/posefix/STATUS.md
for A in e_bias c_col f1 f2 f4; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
  echo "$(date -Is) vol run $A done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
