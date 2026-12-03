import sys,json,numpy as np,glob
sys.path.insert(0,'/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline')
from pathlib import Path
from synth import plating
out=[]
for d in sorted(glob.glob(sys.argv[2]+'/s98*'))[:int(sys.argv[1])]:
    p=Path(d)/'spec.json'
    if not p.exists(): continue
    sp=json.load(open(p)); 
    if 'plating' not in sp: continue
    r=plating.verify_rest(sp,Path(d))
    out.append((p.parent.name,r['settle_max_drift_mm'],r['settle_max_rot_deg'],max(r['from_stored_mm']),max(r['from_stored_deg'])))
    print(out[-1],flush=True)
a=np.array([o[1:] for o in out]); print('median/max net drift(last 1s) mm',np.median(a[:,0]),a[:,0].max(),'rot deg',np.median(a[:,1]),a[:,1].max(),'| from stored pose after 4 s mm',np.median(a[:,2]),a[:,2].max(),'deg',np.median(a[:,3]),a[:,3].max())

import json as _j
_j.dump({'note':'plating.verify_rest on stored poses: world rebuilt, dt 1/960, no damping, 4 s; net drift / rotation over the last 1 s and displacement from the stored pose after 4 s. Local, collision-part shapes, no real meshes.',
 'n_scenes':len(out),'per_scene':[{'scene':o[0],'net_drift_mm_last1s':o[1],'net_rot_deg_last1s':o[2],'from_stored_mm_4s':o[3],'from_stored_deg_4s':o[4]} for o in out],
 'summary':{'net_drift_mm_median':float(np.median(a[:,0])),'net_drift_mm_max':float(a[:,0].max()),'net_rot_deg_median':float(np.median(a[:,1])),'net_rot_deg_max':float(a[:,1].max()),
            'from_stored_mm_median':float(np.median(a[:,2])),'from_stored_mm_max':float(a[:,2].max()),'from_stored_deg_median':float(np.median(a[:,3])),'from_stored_deg_max':float(a[:,3].max())}},
 open('/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/plating/local_rest_verify.json','w'),indent=1)
