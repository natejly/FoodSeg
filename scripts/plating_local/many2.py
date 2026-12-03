import sys,json,time,numpy as np
sys.path.insert(0,'/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline')
from pathlib import Path
from synth import plating
import realspec
N0=int(sys.argv[1]); N1=int(sys.argv[2]); mode=sys.argv[3] if len(sys.argv)>3 else 'natural'; out=sys.argv[4] if len(sys.argv)>4 else 'rs'
for i in range(N0,N1):
    sp,d=realspec.realspec(5,i,out=out)
    t=time.time()
    try:
        sp=plating.settle_scene(sp,d,plating.parse(mode),sp['scene_id'],pose_cache=Path('posecache'),log=lambda m:None)
    except Exception as e:
        print('FAIL',i,sp['container']['kind'],[it['name'] for it in sp['items']],e,flush=True); continue
    json.dump(sp,open(d/'spec.json','w'),default=lambda o:o.tolist())
    pl=sp['plating']['items']
    print(i,sp['container']['kind'],len(pl),round(time.time()-t,1),[r['mode'] for r in pl],[round(r['tilt_deg']) for r in pl],sp['physics']['rest']['settle_at_rest'],'att',sp['plating']['attempt'],flush=True)
