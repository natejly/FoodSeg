import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, json
O="/Users/natejly/Desktop/Thesis/docs/midterm/figures/"
plt.rcParams.update({"font.size":13,"axes.spines.top":False,"axes.spines.right":False,"axes.titlesize":16,"axes.titleweight":"bold","axes.labelsize":13})
B,OR,G,GR="#2F5D9E","#E08A1E","#2E7D4F","#8A94A3"
def lab(ax,bars,fmt="{:.2f}",fs=10):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height(),fmt.format(b.get_height()),ha="center",va="bottom",fontsize=fs)
def save(f,n): f.savefig(O+n,dpi=200,bbox_inches="tight",facecolor="white"); plt.close(f)

# naming
f,(a1,a2)=plt.subplots(1,2,figsize=(16,6),gridspec_kw={"width_ratios":[1.25,1]})
m=["Qwen3-VL-8B","Qwen3-VL-32B","Gemini 3 Flash","gpt-6-luna","gpt-6.1-sol"]
base=[.603,.568,.631,.566,.584]; at=[.647,.610,.662,.614,.660]
x=np.arange(5);w=.38
lab(a1,a1.bar(x-w/2,base,w,color=GR,label="base prompt"),"{:.2f}")
lab(a1,a1.bar(x+w/2,at,w,color=B,label="atomic prompt"),"{:.2f}")
a1.set_xticks(x,m,rotation=15);a1.set_ylim(0,.8);a1.set_ylabel("F1 (bge-large, tau 0.7)");a1.set_title("Nutrition5k naming (507 dishes, 1 view)");a1.legend(frameon=False,loc="upper left")
f5=[.728,.685,.691,.732,.727]
lab(a2,a2.bar(x,f5,.6,color=OR),"{:.2f}");a2.set_xticks(x,m,rotation=15);a2.set_ylim(0,.8);a2.set_ylabel("F1");a2.set_title("FoodSeg103 (2135 images, atomic)")
f.suptitle("VLM food naming: the prompt matters more than the model",fontsize=18,fontweight="bold",y=1.02)
save(f,"results_naming.png")
# multiview
f,ax=plt.subplots(figsize=(9,5.5))
mm=["Qwen3-VL-8B","Gemini 3 Flash","gpt-6.1-sol"];v1=[.656,.669,.666];v5=[.685,.673,.709]
x=np.arange(3);lab(ax,ax.bar(x-w/2,v1,w,color=GR,label="1 view (overhead)"),"{:.3f}",11);lab(ax,ax.bar(x+w/2,v5,w,color=B,label="5 views (overhead + 4 side)"),"{:.3f}",11)
ax.set_xticks(x,mm);ax.set_ylim(.5,.76);ax.set_ylabel("F1 (truncated axis from 0.5)");ax.set_title("Multi-view naming, Nutrition5k atomic (474 dishes)");ax.legend(frameon=False,loc="upper left")
save(f,"results_naming_multiview.png")

# n5k phases
f,(a1,a2)=plt.subplots(1,2,figsize=(16,6.2),gridspec_kw={"width_ratios":[1.5,1]})
sy=["15-model ensemble\n(pre-registered)","A1 ConvNeXt-XL\nlog (5)","A2 ConvNeXt-L\nraw (5)","B1 ConvNeXt-XL\n80 ep (5)","NuNet\n(published)"]
tg=["mass","kcal","fat","carb","protein"]
d=np.array([[9.51,12.82,20.61,19.40,19.69],[9.63,12.86,21.05,19.48,20.16],[9.56,13.18,20.78,20.03,19.61],[9.62,12.83,20.64,19.21,19.87],[8.72,12.80,19.67,18.66,18.42]])
cols=[B,"#6F93C9","#9DB6DB","#C5D3EA",OR];x=np.arange(5);w=.16
for i in range(5):
    bs=a1.bar(x+(i-2)*w,d[i],w,color=cols[i],label=sy[i].replace("\n"," "));
a1.set_xticks(x,[t+" %" for t in tg]);a1.set_ylabel("MAE, % of test mean (lower is better)");a1.set_title("Phase 3 test (507 dishes, evaluated once)");a1.legend(frameon=False,fontsize=10,loc="upper left");a1.set_ylim(0,26)
for j in range(5): a1.text(x[j]-2*w,d[0,j]+.3,f"{d[0,j]:.1f}",ha="center",fontsize=9,color=B,fontweight="bold")
# val vs test
bs=a2.bar(["Validation\n(random split)","Test\n(official)","Val re-weighted\nto test gap"],[11.19,16.41,17.4],color=[GR,B,OR],width=.6)
lab(a2,bs,"{:.2f}",12);a2.set_ylabel("mean MAE over 5 targets (%)");a2.set_title("Validation vs test gap");a2.set_ylim(0,20)
a2.text(2,18.5,"17.4 (5 bins)\nto 17.9 (3 bins)",ha="center",fontsize=9)
f.suptitle("Nutrition5k 2D regression baseline",fontsize=18,fontweight="bold",y=1.02)
save(f,"results_n5k_phases.png")
# density fit
f,ax=plt.subplots(figsize=(12,6))
est=["(a) one global\ndensity","(b) USDA\nprior","(b2) USDA x\n0.79 scalar","(c) fitted\nper-ingredient","(d) repo\neval.density"]
tf=[35.1,43.4,30.4,24.3,23.2];nf=[None,47.2,31.6,25.1,24.4]
x=np.arange(5);w=.38
b1=ax.bar(x-w/2,tf,w,color=B,label="true ingredient fractions (oracle)")
nn=[v if v else 0 for v in nf];b2=ax.bar(x[1:]+w/2,nf[1:],w,color=OR,label="names + typical fractions")
lab(ax,b1,"{:.1f}%",11);lab(ax,b2,"{:.1f}%",11)
ax.set_xticks(x,est);ax.set_ylabel("test mass MAE, % of mean (507 dishes)");ax.set_ylim(0,55)
ax.set_title("Density fit on Nutrition5k: fitted densities halve the USDA-prior error");ax.legend(frameon=False)
save(f,"results_density_fit.png")
