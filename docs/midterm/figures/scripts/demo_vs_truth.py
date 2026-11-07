"""Demo vs truth chart. Reads results/demo/*/nutrition.json; truth = data/demo_truth.json
(copied into nutrition.json['truth']; kcal truth = per-100g rows of data/nutrition_local.csv x true mass,
per RESULTS.md s7). Regenerate: python3 demo_vs_truth.py"""
import json,glob,csv,os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
R="/Users/natejly/Desktop/Thesis/"
plt.rcParams.update({"font.size":13,"axes.spines.top":False,"axes.spines.right":False,"axes.titlesize":15,"axes.titleweight":"bold"})
kc={r["name"].lower():float(r["kcal"]) for r in csv.DictReader(open(R+"data/nutrition_local.csv")) if "name" in r and "kcal" in r} if os.path.exists(R+"data/nutrition_local.csv") else {}
runs=[json.load(open(p)) for p in sorted(glob.glob(R+"results/demo/*/nutrition.json"))]
# per-100g kcal from the demo itself (kcal/mass of predicted items; identical table row) -> truth kcal
rows=[]  # (label, truth_mass, pred_mass, truth_kcal, pred_kcal)
for r in runs:
    sc={"20261017_212836_scan":"plate","20261017_213105_scan":"paper\ntowel"}.get(r["scan"],r["scan"])
    tm=tk=0;
    for it in sorted(r["items"],key=lambda i:i["item"],reverse=True):
        per=it["kcal"]/it["mass_g"]; t=it["true_mass_g"]
        rows.append((f"{it['item']}\n({sc})",t,it["mass_g"],t*per,it["kcal"])); tm+=t;tk+=t*per
    rows.append((f"MEAL\n({sc})",tm,r["totals"]["mass_g"],tk,r["totals"]["kcal"]))
fig,axs=plt.subplots(1,2,figsize=(17,6.5))
B,O="#2F5D9E","#E08A1E"
for ax,(ti,yl,i) in zip(axs,[("Mass","grams",1),("Energy","kcal",3)]):
    x=np.arange(len(rows));w=.38
    t=[r[i] for r in rows];p=[r[i+1] for r in rows]
    ax.bar(x-w/2,t,w,color="#8A94A3",label="truth");ax.bar(x+w/2,p,w,color=O,label="FoodScan (predicted)")
    for k in range(len(rows)):
        ax.text(x[k]-w/2,t[k],f"{t[k]:.0f}",ha="center",va="bottom",fontsize=10)
        ax.text(x[k]+w/2,p[k],f"{p[k]:.0f}\n{(p[k]/t[k]-1)*100:+.0f}%",ha="center",va="bottom",fontsize=10)
    ax.set_xticks(x,[r[0] for r in rows],fontsize=11);ax.set_ylabel(yl);ax.set_title(f"{ti}: predicted vs truth");ax.set_ylim(0,max(t+p)*1.2)
axs[0].legend(frameon=False,loc="upper left")
fig.suptitle("End-to-end demo: kiwi + sweet potato scans, FoodScan vs weighed truth",fontsize=18,fontweight="bold",y=1.02)
fig.savefig(R+"docs/midterm/figures/results_demo_vs_truth.png",dpi=200,bbox_inches="tight",facecolor="white")
# baseline comparison (meal level)
fig,ax=plt.subplots(figsize=(10,5.8))
sc=[];fs=[];nb=[]
for r in runs:
    sc.append({"20261017_212836_scan":"plate","20261017_213105_scan":"paper\ntowel"}.get(r["scan"],r["scan"]))
    fs.append(r["totals"]["mass_g"]);nb.append(r["nutrition5k_dish_baseline"]["mass_g"])
x=np.arange(len(sc));w=.27;tm=365
ax.bar(x-w,fs,w,color=O,label="FoodScan (volume x density)");ax.bar(x,nb,w,color=B,label="Nutrition5k ensemble (2D, cam 0.319 m)")
ax.bar(x+w,[tm]*len(sc),w,color="#8A94A3",label="truth (365 g)")
for k in range(len(sc)):
    ax.text(x[k]-w,fs[k],f"{fs[k]:.0f} g\n{(fs[k]/tm-1)*100:+.0f}%",ha="center",va="bottom",fontsize=11)
    ax.text(x[k],nb[k],f"{nb[k]:.0f} g\n{(nb[k]/tm-1)*100:+.0f}%",ha="center",va="bottom",fontsize=11)
    ax.text(x[k]+w,tm,"365 g",ha="center",va="bottom",fontsize=11)
ax.set_xticks(x,sc);ax.set_ylabel("meal mass (g)");ax.set_ylim(0,450);ax.legend(frameon=False,loc="upper right",fontsize=11)
ax.set_title("Meal mass: FoodScan vs Nutrition5k baseline");fig.savefig(R+"docs/midterm/figures/results_demo_vs_baseline.png",dpi=200,bbox_inches="tight",facecolor="white")
