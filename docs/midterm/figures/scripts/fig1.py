import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
D="/Users/natejly/Desktop/Thesis/.claude/worktrees/sam3d-improve/data/sam3d_real/"
OUT="/Users/natejly/Desktop/Thesis/docs/midterm/figures/sam3d/"
import os; os.makedirs(OUT,exist_ok=True)
COL={"kiwi":"#2ca25f","sweet potato":"#e6550d"}
# (scan, [(item, frame)...]) frames taken from the pipeline's picked SAM 3D views
plan=[("20261017_212836_scan",[("kiwi","000213"),("sweet potato","000252")]),
      ("20261017_213105_scan",[("kiwi","000019"),("sweet potato","000009")])]
fig,axs=plt.subplots(2,2,figsize=(13,10.2))
for r,(scan,fr) in enumerate(plan):
    ids={}
    for it in ("kiwi","sweet_potato"):
        z=np.load(D+f"views/{scan}__{it}__f{fr[0][1] if it=='kiwi' else fr[1][1]}.npz"); ids[it.replace('_',' ')]=int(z["item_id"])
    for c,(item,f) in enumerate(fr):
        z=np.load(D+f"views/{scan}__{item.replace(' ','_')}__f{f}.npz"); rgb=z["rgb"]
        lab=np.array(Image.open(D+f"scans/{scan}/masks/{f}.png"))
        ax=axs[r,c]; ax.imshow(rgb)
        for name,i in ids.items():
            m=(lab==i)
            if not m.any(): continue
            ov=np.zeros((*m.shape,4)); ov[m]=matplotlib.colors.to_rgba(COL[name],0.38); ax.imshow(ov)
            ax.contour(m.astype(float),[0.5],colors=[COL[name]],linewidths=2.2)
            ys,xs=np.nonzero(m); ax.text(xs.mean(),ys.min()-8,f"{name} ({m.sum()/1e3:.1f}k px)",color="white",fontsize=12,fontweight="bold",ha="center",va="bottom",
                bbox=dict(fc=COL[name],ec="none",alpha=.9,pad=2.5))
        ax.set_title(f"{scan}  |  frame {f}  (SAM 3 item masks)",fontsize=12); ax.axis("off")
fig.suptitle("Oct 17 scans: RGB frames with SAM 3 item masks (inputs to SAM 3D)",fontsize=15,y=0.995)
fig.tight_layout(); fig.savefig(OUT+"fig1_scan_masks.png",dpi=200); print("ok")
