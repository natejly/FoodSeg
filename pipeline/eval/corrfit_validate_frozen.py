import json,glob,sys,numpy as np,pandas as pd
sys.path[:0]=['.','eval']
import corrfit_fit as C
d=C.load_items(sys.argv[1]); root=sys.argv[2]
rows=[]
for f in glob.glob(root+'/**/s9*.json',recursive=True):
    j=json.load(open(f))
    for it in j['items']:
        rows.append((f.split('/')[-1][:-5],it['id'],it.get('volume_pipeline_ml',it['volume_ml']),it['volume_ml'],it.get('learned_applied',False)))
s=pd.DataFrame(rows,columns=['scene','item_id','vpipe','vol','applied'])
fz=C.make_model('frozen_old',ckpt=C.DEFAULT_CKPT).fit(d)
d['mine']=d.geom_vol_ml*np.exp(fz.predict(d))
m=d.merge(s,on=['scene','item_id'])
g=abs(m.geom_vol_ml/m.vpipe-1); c=abs(m.mine/m.vol-1)
print(len(m),'geom match mean/max',g.mean(),g.max(),'| mine vs stored corr mean/med/max',c.mean(),c.median(),c.max(),'applied',m.applied.mean())
ape=lambda p,t:np.abs(p/t-1)
for k,v in [('raw',m.geom_vol_ml),('stored corr',m.vol),('mine corr',m.mine)]:
    print(k,'median APE',round(100*np.median(ape(v,m.true_vol_ml)),1),'mean',round(100*ape(v,m.true_vol_ml).mean(),1))

# usage: python corrfit_validate_frozen.py dev_items.csv <volseg out/gt/B dir pulled from the cluster>
# Compares (1) geom_vol_ml with the stored volume_pipeline_ml, (2) our application of the frozen stack with the stored volume_ml (learned_applied=True) on the same items.
