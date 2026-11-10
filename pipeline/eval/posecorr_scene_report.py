"""Per-scene sigma_hat, carve margin, aligned pose error, SIFT matches, fallback, OFF vs ON, and signed-bias vs margin correlation (ON rows).
    python -m eval.posecorr_scene_report OFF_ROOT ON_ROOT   (local copies of cluster roots: scans/*/result.json)"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr

def load(root):
    return {p.parent.name: json.loads(p.read_text()) for p in sorted(Path(root).glob("scans/*/result.json"))}
off, on = load(sys.argv[1]), load(sys.argv[2])
sc = sorted(set(off) & set(on))
first = lambda R, s, k: next((i[k] for i in R[s]["items"] if i.get(k) is not None), np.nan)
m = lambda R, s, c, k: float(np.mean(R[s]["pose_err"][c][k]))
rows = []
for s in sc:
    pc = on[s]["pose_correct"]
    rows.append(dict(s=s, sig0=first(off, s, "ship_sigma_mm"), sig1=first(on, s, "ship_sigma_mm"), mg0=first(off, s, "ship_margin_mm"), mg1=first(on, s, "ship_margin_mm"),
                     t0=m(on, s, "D", "al_t_mm"), t1=m(on, s, "PC", "al_t_mm"), r0=m(on, s, "D", "al_r_deg"), r1=m(on, s, "PC", "al_r_deg"),
                     nm=pc.get("n_matches"), mode=pc.get("mode"), nit=len(on[s]["items"])))
out = ["| scene | sigma OFF/ON mm | margin OFF/ON mm | aligned trans OFF/ON mm | aligned rot OFF/ON deg | SIFT matches | mode |", "|---|---|---|---|---|---|---|"]
for r in rows:
    out.append(f"| {r['s']} | {r['sig0']:.2f} / {r['sig1']:.2f} | {r['mg0']:.2f} / {r['mg1']:.2f} | {r['t0']:.2f} / {r['t1']:.2f} | {r['r0']:.2f} / {r['r1']:.2f} | {r['nm']} | {r['mode']} |")
a = lambda k: np.array([r[k] for r in rows], float)
nm = a("nm")
out += ["", f"scenes {len(rows)}; fallbacks (mode != plane+feature): {sum(r['mode'] not in ('feature', 'plane+feature') for r in rows)}; pose worse than OFF (aligned trans ON > OFF): {int((a('t1') > a('t0')).sum())}; "
        f"SIFT matches min/median/max {np.nanmin(nm):.0f}/{np.nanmedian(nm):.0f}/{np.nanmax(nm):.0f}; margin OFF/ON median {np.median(a('mg0')):.2f}/{np.median(a('mg1')):.2f} mm; sigma OFF/ON median {np.median(a('sig0')):.2f}/{np.median(a('sig1')):.2f} mm"]
sg, mg, ns, ds = [], [], [], []
for s in sc:
    for i in on[s]["items"]:
        if i.get("gt_ml") and i["gt_ml"] > 1 and not i["off_container"] and i.get("ship_auto_used"):
            sg.append(100 * (i["ship_auto_shell0_ml"] / i["gt_ml"] - 1)); mg.append(i["ship_margin_mm"]); ns.append(float(np.mean(on[s]["pose_err"]["PC"]["al_t_mm"])))
sg, mg, ns = map(np.array, (sg, mg, ns))
r1 = spearmanr(mg, sg); r2 = spearmanr(ns, sg)
out += ["", f"ON items, carve used, shell-0 signed bias vs effective margin: n={len(sg)}, Spearman {r1[0]:+.2f} (p={r1[1]:.3f}), Pearson {np.corrcoef(mg, sg)[0,1]:+.2f}; vs scene aligned trans error ON: Spearman {r2[0]:+.2f} (p={r2[1]:.3f}). "
        f"Median signed bias by margin tercile: " + ", ".join(f"[{lo:.2f},{hi:.2f}] mm {np.median(sg[(mg>=lo)&(mg<=hi)]):+.1f} % (n={((mg>=lo)&(mg<=hi)).sum()})" for lo, hi in zip(*[np.quantile(mg, q) for q in ([0, 1/3, 2/3], [1/3, 2/3, 1])]))]
print("\n".join(out))
