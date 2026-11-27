"""MF3D orbit, mode A (oracle names, GT masks, --volume auto): baseline vs plane-corrected poses. Usage: drift_correct_mf3d_report.py BASE_RAW CORR_RAW SCANS_ROOT [REF_RAW]
vol = sum of reported volume_ml (carved if the gate passed, else the plane envelope) vs the sheet volume vol_gt (= mesh volume); plane = sum volume_envelope_ml.
Also scored at the 12 mm gate when sigma_hat is in (8, 12]: the carve is not re-run, so those runs are listed (n above 8 mm)."""
import glob, json, sys
import numpy as np
base, corr, root = sys.argv[1:4]
def load(raw):
    out = {}
    for f in glob.glob(f"{raw}/A/orbit/*.json"):
        d = json.load(open(f)); r = d.get("result")
        if not r or not r["items"]: continue
        its = [i for i in r["items"] if i["volume_envelope_ml"] > 0]
        if not its: continue
        gt = json.load(open(f"{root}/orbit/{d['key']}/gt.json"))
        c = r["support"].get("carve") or {}
        out[d["key"]] = dict(vol=sum(i["volume_ml"] for i in its), plane=sum(i["volume_envelope_ml"] for i in its), gt=gt["vol_gt"], mesh=gt["mesh_vol"],
                             sigma=c.get("sigma_mm"), used=c.get("used"), why=c.get("why"))
    return out
B, C = load(base), load(corr); ks = sorted(set(B) & set(C))
print(f"{len(ks)} common scans (base {len(B)}, corr {len(C)})")
st = lambda e: f"{np.median(abs(e)):.1f} / {np.mean(abs(e)):.1f} / {np.median(e):+.1f}"
for lab, D in (("baseline", B), ("plane-corrected", C)):
    sg = np.array([D[k]["sigma"] for k in ks if D[k]["sigma"] is not None])
    e = lambda f: np.array([100 * (D[k][f] / D[k]["gt"] - 1) for k in ks])
    print(f"{lab}: gate pass {100*np.mean([bool(D[k]['used']) for k in ks]):.1f}% | sigma_hat p5/50/95/max {np.percentile(sg,5):.2f}/{np.median(sg):.2f}/{np.percentile(sg,95):.2f}/{sg.max():.2f} mm, n>8 mm: {int((sg>8).sum())} | "
          f"reported vol APE med/mean/signed {st(e('vol'))} | plane {st(e('plane'))}")
d = np.array([abs(100 * (C[k]["vol"] / C[k]["gt"] - 1)) - abs(100 * (B[k]["vol"] / B[k]["gt"] - 1)) for k in ks])
print(f"paired APE change (corr - base) per scan: median {np.median(d):+.2f} pp, mean {d.mean():+.2f} pp, worse by >2 pp: {(d>2).sum()}, better by >2 pp: {(d<-2).sum()}")
ds = np.array([C[k]["sigma"] - B[k]["sigma"] for k in ks if C[k]["sigma"] is not None and B[k]["sigma"] is not None])
print(f"sigma_hat change: median {np.median(ds):+.3f} mm, max increase {ds.max():+.2f} mm")
