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
rows={'tidy_proxy':[], 'natural':[]}
scenes=[]
for d in sorted(glob.glob(sys.argv[1]+'/s98*')):
    i=int(Path(d).name[3:]); p=Path(d)/'spec.json'
    if not p.exists(): continue
    nat=json.load(open(p))
    if 'plating' not in nat: continue
    nat=proxy(nat)
    try:
        td,dd=tidy_proxy(i)
        mn=PM.scene_metrics(nat,Path(d)); mt=PM.scene_metrics(td,dd)
    except Exception as e:
        print('skip',i,e); continue
    scenes.append(Path(d).name)
    for arm,m in (('tidy_proxy',mt),('natural',mn)):
        for r in m['items']: rows[arm].append({**r,'scene':m['scene_id'],'max_pen':m['max_penetration_mm']})
    print(Path(d).name,flush=True)
def summ(rs):
    f=lambda k:[r[k] for r in rs]
    return {'n_items':len(rs),'touching':float(np.mean(f('touching'))),'on_item_or_mixed':float(np.mean([r['support'] in ('item','mixed') for r in rs])),'leaning':float(np.mean(f('leaning'))),
            'tilt_axis_gt30':float(np.mean([r['tilt_axis_deg']>=30 for r in rs])),'tilt_axis_gt10':float(np.mean([r['tilt_axis_deg']>=10 for r in rs])),'flipped_gt120':float(np.mean([r['tilt_scan_deg']>120 for r in rs])),
            'vis_any_median':float(np.median(f('vis_any'))),'vis_any_mean':float(np.mean(f('vis_any'))),'hidden_mean':float(np.mean(f('hidden_frac'))),'occluded_by_items_mean':float(np.mean(f('occ_items'))),
            'floating':float(np.mean([r['support']=='floating' for r in rs])),'max_depth_mm_median_item':float(np.median(f('max_depth_mm'))),'max_depth_mm_p95':float(np.percentile(f('max_depth_mm'),95)),
            'dish_gap_mm_p95':float(np.percentile(f('dish_gap_mm'),95)),'contact_area_mm2_median_if_touching':float(np.median([r['contact_area_mm2'] for r in rs if r['touching']] or [0]))}
out={'note':'HULL-PROXY meshes (convex hull of the CoACD parts), sampler specs with box-fallback footprints; tidy_proxy = the tidy layout (capture pose, yaw only) set flat on the dish, no MPM; natural = plating.settle_scene. Not a measurement on real meshes.',
     'scenes':scenes,'tidy_proxy':summ(rows['tidy_proxy']),'natural':summ(rows['natural'])}
Path('/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/plating').mkdir(parents=True,exist_ok=True)
json.dump(out,open('/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/plating/local_preview_hull_proxy.json','w'),indent=1)
print(json.dumps(out,indent=1))
