import sys,json,numpy as np
sys.path.insert(0,'/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline')
from pathlib import Path
from synth import spec_hard, mesh_place
assets=[json.loads(l) for f in ('assets_val.jsonl','assets_test.jsonl') for l in open(f)]
for a in assets: a['path']='/nonexistent/'+a['id']
def realspec(seed, i, layout='crowded', out='rs'):
    spec_hard.enable_mesh_only('alternate',(2,4),(0.95,1.05),layout=layout,gap_m=(0.0001,0.0004),margin_m=0.007)
    sid=f"s98{i:04d}"
    d=Path(out)/sid
    rng=np.random.default_rng([seed,i])
    spec=spec_hard.sample_scene_hard(rng,assets,d,sid,hdris=None,surfaces=[],n5k=None)
    for it in spec['items']:
        it['collision']=str(Path('collision').resolve()/f"{it['asset_id']}.v2.npz")
    return spec,d
if __name__=='__main__':
    for i in range(3):
        sp,d=realspec(5,i)
        print(sp['container']['kind'],round(sp['container']['R'],3),[ (it['name'],round(it['volume_ml'])) for it in sp['items']], sp['mesh_only'].get('placed_list'))
