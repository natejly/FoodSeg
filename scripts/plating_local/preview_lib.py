ROOT='rs_final'
"""Local preview with HULL PROXY meshes (no real meshes locally): layout statistics of tidy-proxy vs natural scenes from the same sampler draws."""
import sys,json,numpy as np,glob,copy,time
sys.path.insert(0,'/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline')
from pathlib import Path
from synth import plating, plating_metrics as PM
import realspec
def proxy(spec):
    for it in spec['items']:
        it['mesh']=str(Path('proxy').resolve()/f"{it['asset_id']}.npz"); it['fmt']='npz'; it['up_axis']='Z'; it['to_m']=1.0
    return spec
def tidy_proxy(i):
    sp,d=realspec.realspec(5,i,out='rs_tidy')
    dish_V,dish_F=plating._dish_arrays(sp,d)
    w=plating.World(dish_V,dish_F,np.random.default_rng(0),sp['container']['R']+sp['container'].get('rim_w',0)+0.05)
    try:
        for it in sp['items']:
            g=plating.item_geom(it,pose_cache=Path('posecache')); yaw=it['init_euler'][2]; R=plating.rot_z(yaw)
            xy=np.array(it['init_location'][:2]); z=plating.lowered_z(g,R,xy,w.grid,w.H_dish)
            c=np.r_[xy,z]; M=np.eye(4); M[:3,:3]=R*g.scale; M[:3,3]=c-R@(g.com_local*g.scale)
            it['matrix_world']=M.tolist(); it['dynamic']=False
    finally: w.close()
    return proxy(sp),d

def pair(i):
    d=Path(ROOT)/f"s98{i:04d}"
    nat=proxy(json.load(open(d/'spec.json')))
    td,dd=tidy_proxy(i)
    return nat,d,td,dd
