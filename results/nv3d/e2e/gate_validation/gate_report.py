import json,numpy as np
from pathlib import Path
R=Path("results/nv3d/e2e/gate_validation/raw"); GT=Path("results/nv3d/e2e/raw/gt"); OLD=Path("results/nv3d/e2e/raw/runs")
def ld(p):
    j=json.loads(p.read_text()); return None if "error" in j else j["result"]
def boot(a,b,n=10000):
    rng=np.random.default_rng(0); a,b=np.array(a),np.array(b); ix=rng.integers(0,len(a),(n,len(a)))
    d=np.median(b[ix],1)-np.median(a[ix],1); return np.median(b)-np.median(a),*np.percentile(d,[2.5,97.5])
out=[]
for tag,off,gate,oldn in (("NV-3D drifted","g_d_off","g_d","d_s07_pc"),("NV-3D clean","g_c_off","g_c","auto_pc")):
    rows=[]
    for f in sorted(GT.glob("*.json")):
        g=json.loads(f.read_text()); k=f.stem
        if g["truth_src"]=="ref": continue
        o=ld(R/off/"A/orbit"/f"{k}.json"); n=ld(R/gate/"A/orbit"/f"{k}.json"); l=ld(OLD/oldn/"A/orbit"/f"{k}.json")
        if not(o and n and l): continue
        e=lambda r:100*(r["totals"]["volume_ml"]-g["vol_gt"])/g["vol_gt"]
        pc=n["support"].get("pose_correct",{})
        rows.append((e(o),e(l),e(n),pc.get("mode")=="feature",o["totals"]["volume_ml"]==n["totals"]["volume_ml"]))
    A=np.array([r[:3] for r in rows]); ap=np.array([r[3] for r in rows]); same=np.array([r[4] for r in rows])
    out.append(f"{tag}: n={len(rows)} gate applied {ap.sum()} ({100*ap.mean():.1f}%); not-applied scans with volume identical to OFF: {same[~ap].sum()}/{(~ap).sum()}")
    for nm,i in (("OFF (shell 0.7, no pc)",0),("OLD pc (plane-only fallback, shell 0.7; recorded run)",1),("NEW gated",2)):
        out.append(f"  {nm}: median APE {np.median(abs(A[:,i])):.2f}, median signed {np.median(A[:,i]):+.2f}, mean APE {np.mean(abs(A[:,i])):.2f}")
    for nm,i in (("NEW vs OFF",0),("NEW vs OLD",1)):
        d,lo,hi=boot(abs(A[:,i]),abs(A[:,2])); out.append(f"  d median APE {nm}: {d:+.2f} [{lo:+.2f},{hi:+.2f}] pp")
    if ap.any():
        out.append(f"  applied subset (n={ap.sum()}): OFF median signed {np.median(A[ap,0]):+.1f} APE {np.median(abs(A[ap,0])):.1f}; NEW median signed {np.median(A[ap,2]):+.1f} APE {np.median(abs(A[ap,2])):.1f}")
print("\n".join(out))
