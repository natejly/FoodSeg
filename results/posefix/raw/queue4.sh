cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
until grep -q "vol run f4 done" /home/nate/data/foodseg_main/posefix/STATUS.md; do sleep 20; done
bash scripts/bouchet/posefix_local.sh eval.posefix_poseerr "refit --list /home/nate/data/foodseg_main/posefix/grav_list.txt --dump /home/nate/data/foodseg/dumproot/dev_single --out /home/nate/data/foodseg_main/posefix/refit_grav_out" 5
echo "$(date -Is) refit on gravity-anchored scans done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_grav_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache_grav
for A in ident g_level; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --gravity-anchor --half-root /home/nate/data/foodseg_main/posefix/grav --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
  echo "$(date -Is) vol run ${A}_grav done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
