import sys,json,glob,collections,numpy as np
from pathlib import Path
root=sys.argv[1]
modes=collections.Counter(); fell=collections.Counter(); tilts=[]; att=collections.Counter(); notrest=0; n=0; kinds=collections.Counter(); nit=[]
drift=[]; rot=[]
for p in sorted(glob.glob(f'{root}/s98*/spec.json')):
    sp=json.load(open(p))
    if 'plating' not in sp: continue
    n+=1; kinds[sp['container']['kind']]+=1; att[sp['plating']['attempt']]+=1
    notrest+= not sp['physics']['rest']['settle_at_rest']; drift.append(sp['physics']['rest']['settle_max_drift_mm']); rot.append(sp['physics']['rest']['settle_max_rot_deg'])
    nit.append(len(sp['plating']['items']))
    for r in sp['plating']['items']:
        modes[r['mode']]+=1; tilts.append(r['tilt_deg'])
        if r.get('fell_back_from'): fell[r['fell_back_from']+'->'+r['mode']]+=1
t=np.array(tilts)
out={'note':'local run: sampler-made realistic specs (spec_hard sizing, box-fallback footprints), CoACD parts from the nightgen cache, plating.settle_scene natural; no meshes, no render',
     'n_scenes':n,'containers':dict(kinds),'items_per_scene_mean':float(np.mean(nit)),'item_modes':dict(modes),'fallbacks':dict(fell),
     'tilt_scan_deg':{'share_gt30':float((t>30).mean()),'share_gt120_flipped':float((t>120).mean()),'median':float(np.median(t))},
     'placed_at_internal_attempt':dict(att),'not_at_rest_after_settle_probe':int(notrest),
     'settle_probe_net_drift_mm_max_over_scenes':float(max(drift)),'settle_probe_net_rot_deg_max_over_scenes':float(max(rot))}
Path('/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/plating').mkdir(parents=True,exist_ok=True)
json.dump(out,open('/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/results/plating/local_modes.json','w'),indent=1)
print(json.dumps(out,indent=1))
