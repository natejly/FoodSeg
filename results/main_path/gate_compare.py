import json, statistics as st
from pathlib import Path
P=Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36")
def truth(g,mf):
    if mf:
        if g.get("bowl"): return None
        return g.get("mesh_vol") if g.get("watertight") else g.get("vol_gt")
    return None if g.get("truth_src")=="ref" else g.get("vol_gt")
def est(f):
    try: j=json.loads(f.read_text())
    except Exception: return None
    its=[i for i in (j.get("result") or {}).get("items",[]) if (i.get("volume_envelope_ml") or 0)>0]
    return sum(i["volume_ml"] for i in its) if its else None
held=set((P/"resume_default/keys_mf3d_heldout.txt").read_text().strip().split(","))
for name,sc,mf,keys in (("MF3D held-out","data/metafood3d/e2e_scans",True,held),("NV-3D clean","data/nv3d_e2e/scans",False,None)):
    new=P/"demo_app_verify/main_out"/("mf3d_arkit" if mf else "nvc_arkit")/"A/orbit"; old=P/"verify2/out"/("mf3d" if mf else "nvc")/"F/A/orbit"
    ape=[];ape_old=[];same=0;n=0;miss=0
    for f in sorted(new.glob("*.json")):
        k=f.stem
        if keys is not None and k not in keys: continue
        g=json.loads((P/sc/"orbit"/k/"gt.json").read_text())
        if mf and not g.get("watertight"): continue
        t=truth(g,mf)
        if t is None: continue
        e,o=est(f),est(old/f.name)
        if e is None or o is None: miss+=1; continue
        n+=1; same+= abs(e-o)<=1e-6*max(1,o)
        ape.append(abs(e/t-1)*100); ape_old.append(abs(o/t-1)*100)
    print(f"{name}: n={n} median APE new={st.median(ape):.3f} verify2-F={st.median(ape_old):.3f} bit-identical per scan {same}/{n} missing {miss}")
