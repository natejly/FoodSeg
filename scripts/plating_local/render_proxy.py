"""Geometry-only preview renders (hull proxies, flat shading, no textures): tidy-proxy vs natural, same cameras."""
import sys,json,numpy as np
sys.path.insert(0,'/home/nate/Thesis/.claude/worktrees/state-of-work-and-fixes/pipeline')
from pathlib import Path
from PIL import Image
from synth import plating_metrics as PM
import preview_lib as PL
PAL=[(214,87,60),(70,130,190),(90,170,80),(160,100,180),(235,170,40),(150,100,60),(230,120,170),(40,160,160),(130,130,40),(90,90,90)]
def render(spec,d,cam_idx,w_px=360):
    K=np.array(spec['camera']['K'],float); s=w_px/spec['camera']['width']; h_px=int(round(spec['camera']['height']*s))
    fx,fy,cx,cy=K[0,0]*s,K[1,1]*s,(K[0,2]-.5)*s,(K[1,2]-.5)*s
    T=np.array(spec['camera']['c2w'][cam_idx],float)
    rng=np.random.default_rng(0)
    P_all,N_all,C_all=[],[],[]
    z=np.load(d/spec['container']['mesh']); CV,CF=z['V'].astype(float),z['F'].astype(np.int64)
    if PM._signed_volume(CV,CF)<0: CF=CF[:,::-1]
    P,N=PM.samples_normals(CV,CF,rng,1.2e-3); P_all.append(P);N_all.append(N);C_all.append(np.tile([225,225,230],(len(P),1)))
    for k,it in enumerate(spec['items']):
        V,F=PM.world_mesh(it,d,None); P,N=PM.samples_normals(V,F,rng,0.8e-3)
        P_all.append(P);N_all.append(N);C_all.append(np.tile(PAL[k%10],(len(P),1)))
    P=np.concatenate(P_all);N=np.concatenate(N_all);C=np.concatenate(C_all).astype(float)
    q=(P-T[:3,3])@T[:3,:3]; zc=-q[:,2]; ok=zc>0.05
    u=np.round(fx*q[:,0]/np.where(ok,zc,1)+cx).astype(int); v=np.round(fy*-q[:,1]/np.where(ok,zc,1)+cy).astype(int)
    ok&=(u>=1)&(u<w_px-1)&(v>=1)&(v<h_px-1)
    idx=np.flatnonzero(ok); order=idx[np.argsort(-zc[idx])]
    light=-T[:3,2]*0.6+np.array([0.3,0.2,0.7]); light/=np.linalg.norm(light)
    cam_dir=T[:3,2]
    shade=0.35+0.65*np.clip(np.abs(N[order]@light),0,1)
    img=np.full((h_px,w_px,3),245.0); depth=np.full((h_px,w_px),np.inf)
    for dy in (0,1):
        for dx in (0,1):
            uu,vv=u[order]+dx,v[order]+dy
            m=(uu<w_px)&(vv<h_px)
            img[vv[m],uu[m]]=(C[order]*shade[:,None])[m]
    return Image.fromarray(img.astype(np.uint8)).resize((w_px*2,h_px*2),Image.BILINEAR)
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[1].split(',')]; cams=[int(x) for x in sys.argv[2].split(',')]
    rows=[]
    for i in ids:
        nat,d,tid,dd=PL.pair(i)
        ims=[]
        for c in cams:
            ims.append(np.concatenate([np.array(render(tid,dd,c)),np.array(render(nat,d,c))],1))
        rows.append(np.concatenate(ims,0))
    Image.fromarray(np.concatenate(rows,1)).save(sys.argv[3])
