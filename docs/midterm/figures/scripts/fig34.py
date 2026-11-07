import json, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R="/Users/natejly/Desktop/Thesis/.claude/worktrees/sam3d-improve/results/sam3d_real_improve/"
OUT="/Users/natejly/Desktop/Thesis/docs/midterm/figures/sam3d/"
plt.rcParams.update({"font.size":12,"axes.spines.top":False,"axes.spines.right":False})
M=[("x_pm_raw_median","Baseline own-scale\n(= ICP aligned)","#d95f02"),("a_pm_ext_median","Extent-scaled\n(pm/ext median)","#1b9e77"),
   ("f_hull_f10_x_heightmap","Hull x LiDAR\nheightmap","#7570b3"),("h_mean_d_f","Fused mean(d,f)\n(recommended)","#e7298a")]
def fig3(ds,fr,fname):
    d=json.load(open(R+f"combine_{ds}/results.json")); keys=list(d["truth"])
    fig,axs=plt.subplots(1,4,figsize=(16,5.6))
    for ax,k in zip(axs,keys):
        t=d["truth"][k]; scan,item=k.split("/")
        for i,(m,lab,c) in enumerate(M):
            r=d["rows"][m][k]; ax.bar(i,r["est"],color=c,width=.75)
            ax.text(i,max(r["est"],t)+t*.03,f"{r['est']:.0f} mL\n{r['err_pct']:+.0f}%",ha="center",va="bottom",fontsize=10.5,fontweight="bold",bbox=dict(fc="white",ec="none",alpha=.85,pad=1))
        ax.axhline(t,color="k",ls="--",lw=2,zorder=1); ax.text(3.65,t,"truth",ha="left",va="center",fontsize=10,style="italic",bbox=dict(fc="white",ec="none",alpha=.85,pad=1),zorder=5)
        ax.set_xticks([])
        top=max(d["rows"][m][k]["est"] for m,_,_ in M); ax.set_ylim(0,max(top,t)*1.32); ax.set_xlim(-.6,4.3)
        ax.set_title(f"{item}, scan {scan[9:15]}\n(truth {t:g} mL)",fontsize=13); ax.set_ylabel("Volume (mL)" if ax is axs[0] else "")
    fig.suptitle(f"Volume per method vs truth ({fr}; labels: volume and signed % error)",fontsize=15)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=c,label=l.replace("\n"," ")) for _,l,c in M]+[plt.Line2D([],[],color="k",ls="--",lw=2,label="truth")],loc="lower center",ncol=5,fontsize=11,frameon=False)
    fig.tight_layout(rect=(0,0.07,1,1)); fig.savefig(OUT+fname,dpi=200); plt.close(fig)
fig3("more","12 frames per item","fig3_volume_by_method_12fr.png")
fig3("more30","30 frames per item","fig3b_volume_by_method_30fr.png")

Ns=[1,2,3,5,8,12,20,30]
fs=json.load(open(R+"frame_select_more/analysis.json"))["boot"]
c30=json.load(open(R+"combine_more30/results.json"))["summary"]; c12=json.load(open(R+"combine_more/results.json"))["summary"]; cb=json.load(open(R+"combine_base/results.json"))["summary"]
cc={"pm/raw":"#d95f02","pm/ext":"#1b9e77","mono/ext":"#7570b3"}
nm={"pm/raw":"pm raw (own scale)","pm/ext":"pm extent-scaled","mono/ext":"mono extent-scaled"}
fig,axs=plt.subplots(1,3,figsize=(17,5.4))
for v in cc:
    row=fs[f"{v}|median|random"]; x=[n for n,r in zip(Ns,row) if r]; e=[r[0] for r in row if r]; sd=[r[1] for r in row if r]
    axs[0].plot(x,e,"o-",color=cc[v],lw=2.2,label=nm[v]); axs[1].plot(x,sd,"o-",color=cc[v],lw=2.2,label=nm[v])
axs[0].plot([30],[c30["x_pm_raw_median"]["mape"]],"*",ms=16,color=cc["pm/raw"],mec="k"); axs[0].plot([30],[c30["a_pm_ext_median"]["mape"]],"*",ms=16,color=cc["pm/ext"],mec="k",label="all 30 frames (full set)")
axs[0].annotate(f'{c30["a_pm_ext_median"]["mape"]:.1f}',(30,c30["a_pm_ext_median"]["mape"]),textcoords="offset points",xytext=(-4,12),ha="center",fontsize=11)
axs[0].annotate(f'{c30["x_pm_raw_median"]["mape"]:.1f}',(30,c30["x_pm_raw_median"]["mape"]),textcoords="offset points",xytext=(-4,-18),ha="center",fontsize=11)
axs[0].set_xscale("log",base=2); axs[1].set_xscale("log",base=2)
for a in axs[:2]: a.set_xticks([1,2,3,5,8,12,30]); a.set_xticklabels([1,2,3,5,8,12,30]); a.set_xlabel("Frames per item (N)"); a.grid(alpha=.3)
axs[0].set_ylabel("Mean |error| vs truth (%)"); axs[0].set_title("Error vs number of frames\n(median over N random frames, 200 draws)")
axs[1].set_ylabel("Std of N-frame estimate / truth (%)"); axs[1].set_title("Resampling spread of the item estimate\n(0 at N=12: only 12 frames to draw from)")
axs[0].legend(fontsize=10,loc="center right")
# panel 3: per-frame range spread, full sets
labs=["2-3 fr\n(base)","12 fr","30 fr"]; w=.38
sp={"pm raw":("x_pm_raw_median","#d95f02"),"pm extent-scaled":("a_pm_ext_median","#1b9e77")}
for i,(k,(m,c)) in enumerate(sp.items()):
    vals=[]
    for S in (cb,c12,c30):
        pass
    # spread numbers live in the report table / combine rows
    out=[]
    for ds in ("base","more","more30"):
        d=json.load(open(R+f"combine_{ds}/results.json"))["rows"][m]
        sps=[r["spread"] for r in d.values() if r["spread"] is not None]; out.append(np.mean(sps))
    xs=np.arange(3)+(i-.5)*w; axs[2].bar(xs,out,w,color=c,label=k)
    for x_,o in zip(xs,out): axs[2].text(x_,o+2,f"{o:.0f}",ha="center",fontsize=11)
axs[2].set_xticks(range(3)); axs[2].set_xticklabels(labs); axs[2].set_ylabel("Per-frame spread (max-min)/median (%)")
axs[2].set_title("Per-frame range of single-view volumes\n(grows with N: more chances of a bad frame)"); axs[2].legend(fontsize=10); axs[2].set_ylim(0,125)
fig.suptitle("SAM 3D volume vs number of frames per item (4 item-scans: kiwi and sweet potato, 2 scans)",fontsize=15)
fig.tight_layout(); fig.savefig(OUT+"fig4_frames_error_spread.png",dpi=200)
