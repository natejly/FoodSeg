import json, glob, os
import numpy as np
from pathlib import Path

R = Path("results/nv3d/e2e/gate_validation"); RAW = R / "raw"; GT = Path("results/nv3d/e2e/raw/gt")


def ld(n, k):
    return json.loads((RAW / n / "A/orbit" / f"{k}.json").read_text())["result"]


keys = sorted(f.stem for f in GT.glob("*.json"))
# 1. determinism
a = {k: ld("g_d_det", k)["totals"]["volume_ml"] for k in keys}
b = {k: ld("g_d_det2", k)["totals"]["volume_ml"] for k in keys}
print("det vs det2 (drifted, 4 threads, fixed code): identical volume in", sum(a[k] == b[k] for k in keys), "of", len(keys))
old = {k: ld("g_c_off", k)["totals"]["volume_ml"] for k in keys}; new = {k: ld("g_c_det", k)["totals"]["volume_ml"] for k in keys}
d = np.array([abs(new[k] - old[k]) / old[k] * 100 for k in keys])
print(f"clean: fixed code vs earlier code: differ {int((d > 1e-9).sum())}/{len(d)}, max {d.max():.2f} %, median {np.median(d):.3f} %")

# 2. noise spread of margin from the six pre-fix reruns
reruns = ["g_d_off", "g_d_off2", "g_d_off3", "g_d_off_s1", "g_d_off_s2", "g_d_oldcode"]
sd = {k: np.std([ld(n, k)["support"]["carve"]["margin_mm"] for n in reruns]) for k in keys}
print(f"pre-fix margin std across 6 reruns: median {np.median(list(sd.values())):.3f} mm, p90 {np.percentile(list(sd.values()), 90):.3f}, max {max(sd.values()):.3f}")

# 3. per scan from deterministic run
rows = []
for k in keys:
    g = json.loads((GT / f"{k}.json").read_text())
    r = ld("g_d_det", k); c = r["support"]["carve"]; it = r["items"][0]
    sw = json.loads((R / "sweep" / f"{k}.json").read_text()) if (R / "sweep" / f"{k}.json").exists() else None
    rows.append(dict(k=k, ref=g["truth_src"] == "ref", gt=g["vol_gt"], vol=r["totals"]["volume_ml"], env=it["volume_envelope_ml"], used=c["used"],
                     sig=c["sigma_mm"], margin=c["margin_mm"], sw=sw, why=c["why"]))
cl = [r for r in rows if not r["ref"]]
print("closed-mesh scans", len(cl), "carve used", sum(r["used"] for r in cl), "not used", sum(not r["used"] for r in cl))
sig = np.array([r["sig"] for r in cl if r["sig"]]); print("sigma_hat (mm): min %.2f median %.2f p90 %.2f max %.2f; true render noise 2.8" % (sig.min(), np.median(sig), np.percentile(sig, 90), sig.max()))
print("  why not used:", {w: sum(1 for r in cl if not r["used"] and r["why"] == w) for w in set(r["why"] for r in cl if not r["used"])})

# step analysis on sweeps: biggest adjacent relative jump of shell-corrected volume and of raw carved
steps = []
for r in cl:
    if not r["sw"] or "shell_ml" not in r["sw"]:
        continue
    g = np.array(r["sw"]["grid_mm"]); v = np.array(r["sw"]["shell_ml"]); c = np.array(r["sw"]["carved_ml"])
    # jump at the 4.5 mm switch: shell_ml(4.52)-shell_ml(4.48) vs raw
    i1 = np.argmin(abs(g - 4.48)); i2 = np.argmin(abs(g - 4.52))
    jump_shell = (v[i2] - v[i1]) / max(v[i1], 1e-9) * 100; jump_raw = (c[i2] - c[i1]) / max(c[i1], 1e-9) * 100
    rel = np.abs(np.diff(c)) / np.maximum(c[:-1], 1e-9) / np.maximum(np.diff(g), 1e-9) * 0.1 * 100   # % per 0.1 mm of margin
    steps.append((r["k"], jump_shell, jump_raw, np.median(rel), rel.max(), g[1:][rel.argmax()]))
js = np.array([s[1] for s in steps]); jr = np.array([s[2] for s in steps])
print(f"volume step across 4.48->4.52 mm margin (shell switch): median {np.median(js):+.1f} %, p90 {np.percentile(js, 90):+.1f}, max {js.max():+.1f}; same step in the RAW carved volume: median {np.median(jr):+.2f} %, max abs {np.abs(jr).max():.2f}")
sl = np.array([s[3] for s in steps]); print(f"raw carved volume slope: median {np.median(sl):.1f} %% per 0.1 mm margin; p90 {np.percentile(sl, 90):.1f}; max single 0.1 mm step anywhere on the grid: median {np.median([s[4] for s in steps]):.1f} %, p90 {np.percentile([s[4] for s in steps], 90):.1f}, max {max(s[4] for s in steps):.1f} %")

# near-threshold populations (noise distance = pre-fix margin std p90 and 0.25 mm)
M = np.array([r["margin"] for r in cl]); S = np.array([r["sig"] if r["sig"] else np.nan for r in cl])
E = np.array([100 * (r["vol"] - r["gt"]) / r["gt"] for r in cl])
for lab, thr, x in (("shell switch margin 4.5 mm", 4.5, M), ("auto-carve upper sigma limit 12 mm", 12.0, S)):
    for w in (0.1, 0.25, 0.5):
        m = np.abs(x - thr) < w
        print(f"  within {w} mm of {lab}: n={m.sum()}  median signed {np.median(E[m]) if m.any() else float('nan'):+.1f} median APE {np.median(abs(E[m])) if m.any() else float('nan'):.1f} | rest n={(~m).sum()} median signed {np.median(E[~m]):+.1f} APE {np.median(abs(E[~m])):.1f}")
print("  margin distribution (mm): %s" % np.percentile(M, [0, 10, 25, 50, 75, 90, 100]).round(2))
print("  margin>4.5 (no shell) n=%d, <=4.5 n=%d; APE: %.1f vs %.1f" % ((M > 4.5).sum(), (M <= 4.5).sum(), np.median(abs(E[M > 4.5])), np.median(abs(E[M <= 4.5]))))
json.dump([{k: v for k, v in r.items() if k != "sw"} for r in rows], open(R / "amp_rows.json", "w"))
# volume vs margin table for the 5 swingers
for k in ("id-91-chicken-wing-33g", "id-72-chicken-leg-32g", "id-97-french-fry-6g", "id-25-chicken-breast-128g", "id-94-chicken-wing-27g"):
    r = next(x for x in rows if x["k"] == k); sw = r["sw"]
    if not sw: continue
    g = np.array(sw["grid_mm"]); print(k, "default margin %.2f sigma %.2f used %s env %.1f gt %.1f" % (r["margin"], r["sig"], r["used"], r["env"], r["gt"]))
    for m in (2, 3, 4, 4.4, 4.48, 4.52, 4.6, 5, 6, 8, 10, 12):
        i = np.argmin(abs(g - m)); print("   margin %.2f raw %.3f shell-corr %.3f" % (g[i], sw["carved_ml"][i], sw["shell_ml"][i]))
