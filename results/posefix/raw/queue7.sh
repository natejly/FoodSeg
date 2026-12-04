cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
until grep -q "vol run f1_rot0.5 done" /home/nate/data/foodseg_main/posefix/STATUS.md; do sleep 20; done
bash scripts/bouchet/posefix_local.sh eval.posefix_poseerr "refit --list /home/nate/data/foodseg/lists/local_test_single.txt --dump /home/nate/data/foodseg/dumproot/test_single --out /home/nate/data/foodseg_main/posefix/refit_test_out" 5
echo "$(date -Is) TEST refit (R0) done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_test_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache_test
for A in ident e_dn; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --list /home/nate/data/foodseg/lists/local_test_single.txt --out /home/nate/data/foodseg_main/posefix/runs_test --dump /home/nate/data/foodseg/dumproot/test_single --no-learned" 5
  echo "$(date -Is) TEST vol run $A done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
