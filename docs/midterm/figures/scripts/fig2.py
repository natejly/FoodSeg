import sys, os
os.environ["PYTHONDONTWRITEBYTECODE"]="1"; sys.dont_write_bytecode=True
sys.path.insert(0,"/Users/natejly/Desktop/Thesis/.claude/worktrees/sam3d-improve/pipeline/eval/sam3d_real/improve")
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy import ndimage as ndi
import trimesh, fast_simplification as fs
from common import load_items
OUT="/Users/natejly/Desktop/Thesis/docs/midterm/figures/sam3d/"
C_BEFORE="#d95f02"; C_AFTER="#1b9e77"; C_LIDAR="#1f78b4"
def run(scan,name,fid,fname):
    it=load_items("base",scans=[scan],items=[name],frames=[fid])[0]; f=it.frames[0]; s=f.sam("pm")
    V,F=s.mesh.vertices.astype(np.float32),np.asarray(s.mesh.faces)
    V2,F2=fs.simplify(V,F.astype(np.int64),target_reduction=1-12000/len(F))
    P,n,d=it.P,it.n,it.d
    Q=trimesh.sample.sample_surface(s.mesh,6000,seed=0)[0]; conv=f.best_conv(s,Q,P)
    hP=float(np.percentile(P@n+d,99))
    u2=np.cross(n,[1,0,0] if abs(n[0])<.9 else [0,1,0]);u2/=np.linalg.norm(u2);v2=np.cross(n,u2)
    xy=np.stack([P@u2,P@v2],1);ax=np.linalg.svd(xy-xy.mean(0),full_matrices=False)[2][0]
    LP=float(np.ptp(np.percentile(xy@ax,[2,98]))/0.96)
    Qw=f.sam_to_world(Q,s,conv); hM=float(np.ptp(Qw@n)); LM=float(np.ptp(np.stack([Qw@u2,Qw@v2],1)@ax))
    se=float(np.sqrt(hP/hM*LP/LM))
    Wb=f.sam_to_world(V2,s,conv)
    c=Wb.mean(0); Wa=c+(Wb-c)*se
    Wa=Wa-n*float((Wa@n+d).min())      # seat the scaled mesh on the table plane
    vol_b=s.raw_ml; vol_a=(se*s.scale)**3*s.local_vol*1e6
    Pc=f.world_points()
    Tcw=f.T_cw; R=Tcw[:3,:3]; t=Tcw[:3,3]; K=f.K
    def proj(X):
        Xc=(X-t)@R; return np.stack([K[0,0]*Xc[:,0]/Xc[:,2]+K[0,2],K[1,1]*Xc[:,1]/Xc[:,2]+K[1,2]],1)
    ys,xs=np.nonzero(f.mask); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); mg=int(0.45*max(x1-x0,y1-y0))
    box=(max(x0-mg,0),min(x1+mg,959),max(y0-mg,0),min(y1+mg,719))
    fig=plt.figure(figsize=(13,11))
    # 3D shared limits
    allp=np.vstack([Wb,Wa,P]); ctr=(Wb.mean(0)+P.mean(0))/2
    Fl=F2
    for j,(W,col,lab,vol) in enumerate([(Wb,C_BEFORE,"Before: SAM 3D own scale",vol_b),(Wa,C_AFTER,f"After: extent-scaled (x{se:.2f})",vol_a)]):
        a=fig.add_subplot(2,2,1+j); a.imshow(f.rgb)
        uv=proj(W); im=np.zeros((720,960),bool); ij=np.round(uv).astype(int); ok=(ij[:,0]>=0)&(ij[:,0]<960)&(ij[:,1]>=0)&(ij[:,1]<720)
        im[ij[ok,1],ij[ok,0]]=True; 
        # fill triangles' hull via closing of splatted vertices
        im=ndi.binary_closing(ndi.binary_dilation(im,iterations=3),iterations=3); im=ndi.binary_fill_holes(im)
        ov=np.zeros((720,960,4)); ov[im]=matplotlib.colors.to_rgba(col,0.45); a.imshow(ov)
        a.contour(im.astype(float),[0.5],colors=[col],linewidths=2.5)
        a.contour(f.mask.astype(float),[0.5],colors=["white"],linewidths=1.5,linestyles="--")
        pl=proj(P[::3]); a.scatter(pl[:,0],pl[:,1],s=1.2,c=C_LIDAR,alpha=.6,rasterized=True)
        a.set_xlim(box[0],box[1]); a.set_ylim(box[3],box[2]); a.axis("off")
        a.set_title(f"{lab}\nvolume {vol:.0f} mL (truth {it.truth_ml:.1f} mL)",fontsize=13,color=col,fontweight="bold")
        b=fig.add_subplot(2,2,3+j,projection="3d")
        def tr(X): return np.stack([X@u2,X@v2,X@n+d],1)
        T=tr(W); tri=T[Fl]
        b.add_collection3d(Poly3DCollection(tri,facecolor=col,edgecolor="none",alpha=0.5))
        Pt=tr(P[::2]); b.scatter(*Pt.T,s=3,c=C_LIDAR,alpha=.55,depthshade=False)
        # table plane patch
        U=np.vstack([tr(Wb),tr(Wa),tr(P)]); lo=U.min(0); hi=U.max(0); lo[2]=0; mg3=0.08*(hi-lo).max(); lo[:2]-=mg3; hi[:2]+=mg3; hi[2]+=mg3
        b.plot_surface(*np.meshgrid([lo[0],hi[0]],[lo[1],hi[1]]),np.zeros((2,2)),color="#cccccc",alpha=.35)
        b.set_xlim(lo[0],hi[0]); b.set_ylim(lo[1],hi[1]); b.set_zlim(lo[2],hi[2]); b.set_box_aspect(tuple(hi-lo),zoom=1.35); b.set_proj_type('ortho'); b.set_axis_off(); b.patch.set_visible(False)
        b.view_init(elev=12,azim=-55); b.set_xticks([]);b.set_yticks([]);b.set_zticks([])
        b.set_title(f"oblique view vs LiDAR (blue): mesh height {np.ptp(T[:,2])*100:.1f} cm, LiDAR {hP*100:.1f} cm",fontsize=11,y=0.88)
    fig.suptitle(f"{name} ({scan}, frame {fid}): SAM 3D mesh before vs after extent scaling",fontsize=15)
    fig.subplots_adjust(left=.02,right=.98,top=.91,bottom=.0,wspace=.04,hspace=-.06); fig.savefig(OUT+fname,dpi=200); plt.close(fig); print(fname,se,vol_b,vol_a)
run("20261017_213105_scan","kiwi","000000","fig2a_kiwi_scale_before_after.png")
run("20261017_213105_scan","sweet potato","000009","fig2b_sweet_potato_scale_before_after.png")
