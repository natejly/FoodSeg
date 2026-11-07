import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
C={"cap":("#EAF1FB","#2F5D9E"),"ml":("#FDF0E1","#C26A0B"),"geo":("#E6F4EA","#2E7D4F"),"out":("#2F5D9E","#10243F")}
S=[("1. Capture","iPad Pro: ARKit RGB,\nLiDAR depth, 4x4 poses\n20-40 s orbit","cap"),
("2. Pose + TSDF fusion","ARKit poses (depth-ICP\nfallback on runaway)\n1.5 mm voxel TSDF","cap"),
("3. VLM naming","Qwen3-VL-8B via vLLM\n3 views, specific names\n(kiwi, sweet potato)","ml"),
("4. SAM 3 to 3D","text-prompted per frame\nco-vote lift to 3D\nper-item point labels","ml"),
("5. Per-item volume","mesh prism above table\nTSDF envelope / ratio\n(alt: SAM 3D mesh)","geo"),
("6. Mass via density","163-food USDA table\nsingle: vol/1.28 x density\nelse: vol x bulk density","geo"),
("7. Nutrition table","USDA per-100 g (local)\nkcal, protein, carb, fat\nper item + meal total","out")]
fig,ax=plt.subplots(figsize=(16,7));ax.set_xlim(0,16);ax.set_ylim(0,7);ax.axis("off")
w,h=3.6,2.0;xs=[0.2+i*3.95 for i in range(4)]
pos=[(x,4.3) for x in xs]+[(xs[3],1.4),(xs[2],1.4),(xs[1],1.4)]
for (x,y),(t,b,k) in zip(pos,S):
    f,e=C[k];tc="white" if k=="out" else "#10243F"
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.02,rounding_size=0.15",fc=f,ec=e,lw=2.5))
    ax.text(x+w/2,y+h-0.38,t,ha="center",va="center",fontsize=14,fontweight="bold",color=tc)
    ax.text(x+w/2,y+0.82,b,ha="center",va="center",fontsize=12.5,color=tc,linespacing=1.5)
def arr(p,q):ax.annotate("",xy=q,xytext=p,arrowprops=dict(arrowstyle="-|>",lw=2.4,color="#44546A",mutation_scale=24,shrinkA=0,shrinkB=0))
for i in range(3):arr((pos[i][0]+w+0.03,pos[i][1]+h/2),(pos[i+1][0]-0.03,pos[i+1][1]+h/2))
arr((pos[3][0]+w/2,pos[3][1]-0.03),(pos[4][0]+w/2,pos[4][1]+h+0.03))
arr((pos[4][0]-0.03,pos[4][1]+h/2),(pos[5][0]+w+0.03,pos[5][1]+h/2))
arr((pos[5][0]-0.03,pos[5][1]+h/2),(pos[6][0]+w+0.03,pos[6][1]+h/2))
ax.text(0.2,0.45,"Item names from step 3 also key the density and nutrition lookups.   Blue: capture and geometry    Orange: learned models    Green: measurement and tables",fontsize=11.5,color="#44546A")
fig.savefig("/Users/natejly/Desktop/Thesis/docs/midterm/figures/pipeline.png",dpi=200,bbox_inches="tight",facecolor="white")
