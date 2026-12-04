cd /home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes
until grep -q "vol run c_col (rerun) done" /home/nate/data/foodseg_main/posefix/STATUS.md; do sleep 20; done
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache
/home/nate/data/foodseg_main/posefix/score.sh /home/nate/data/foodseg_main/posefix/score_pose a_icp=/home/nate/data/foodseg_main/posefix/runs/a_icp b_pg=/home/nate/data/foodseg_main/posefix/runs/b_pg c_col=/home/nate/data/foodseg_main/posefix/runs/c_col > /home/nate/data/foodseg_main/posefix/logs/score_pose.log 2>&1
/home/nate/venvs/foodseg-cls/bin/python /home/nate/data/foodseg_main/posefix/pick_f3.py >> /home/nate/data/foodseg_main/posefix/STATUS.md
echo "$(date -Is) f3 pose arm picked (see line above)" >> /home/nate/data/foodseg_main/posefix/STATUS.md
bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm f3 --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
echo "$(date -Is) vol run f3 done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
# gravity-anchored: best two arms (e_dn, b_pg) 
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_grav_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache_grav
for A in e_dn b_pg; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --gravity-anchor --half-root /home/nate/data/foodseg_main/posefix/grav --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
  echo "$(date -Is) vol run ${A}_grav done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
# rotation 0.5
export POSEFIX_REFIT=/home/nate/data/foodseg_main/posefix/refit_out/refit POSEFIX_ARMCACHE=/home/nate/data/foodseg_main/posefix/cache_half
cd pipeline && PYTHONPATH=..:. /home/nate/venvs/foodseg-cls/bin/python -m eval.posefix_harness half --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/half --rot-scale 0.5 > /home/nate/data/foodseg_main/posefix/logs/half.log 2>&1; cd ..
bash scripts/bouchet/posefix_local.sh eval.posefix_poseerr "refit --list /home/nate/data/foodseg_main/posefix/half_list.txt --dump /home/nate/data/foodseg/dumproot/dev_single --out /home/nate/data/foodseg_main/posefix/refit_half_out" 5
echo "$(date -Is) refit on rot0.5 scans done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
export POSEFIX_REFIT_HALF=/home/nate/data/foodseg_main/posefix/refit_half_out/refit
for A in ident b_pg e_dn f1; do
  bash scripts/bouchet/posefix_local.sh eval.posefix_harness "run --arm $A --rot-scale 0.5 --half-root /home/nate/data/foodseg_main/posefix/half --list /home/nate/data/foodseg/lists/local_c1.txt --out /home/nate/data/foodseg_main/posefix/runs --dump /home/nate/data/foodseg/dumproot/dev_single --no-learned" 5
  echo "$(date -Is) vol run ${A}_rot0.5 done" >> /home/nate/data/foodseg_main/posefix/STATUS.md
done
