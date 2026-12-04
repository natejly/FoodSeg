import json,sys
sc=json.load(open('/home/nate/data/foodseg_main/posefix/score_pose/score.json'))['arms']
c=[(sc[k]['item'][0],sc[k]['runtime_s_median'],k) for k in ('a_icp','b_pg','c_col') if k in sc]
c.sort(); best=c[0]
for m in c[1:]:
    if m[0]-best[0]<0.5 and m[1]<best[1]: best=m
p='/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline/eval/posefix_arm_chosen.json'
d=json.load(open(p)); d['f3']={'pose_arm':best[2]}; json.dump(d,open(p,'w'),indent=1,sort_keys=True); open(p,'a').write('\n'); print('f3 pose arm',best)
