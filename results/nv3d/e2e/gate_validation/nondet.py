import json, glob, os
import numpy as np

R = "results/nv3d/e2e/gate_validation/raw"
O = "results/nv3d/e2e/raw/runs"


def vols(base):
    d = {}
    for f in glob.glob(base + "/A/orbit/*.json"):
        j = json.load(open(f))
        if "error" not in j:
            d[os.path.basename(f)] = j["result"]["totals"]["volume_ml"]
    return d


V = {n: vols(f"{R}/{n}") for n in ("g_d_off", "g_d_off2", "g_d_off3", "g_d_oldcode", "g_d_off_s1", "g_d_off_s2")}
V["recorded_d_s07"] = vols(f"{O}/d_s07")


def compare(a, b):
    k = sorted(set(V[a]) & set(V[b]))
    d = np.array([100 * (V[a][i] - V[b][i]) / V[b][i] for i in k])
    print(f"{a} vs {b}: n={len(k)} differ={int((abs(d) > 1e-9).sum())} max|%|={abs(d).max():.2f} median|%|={np.median(abs(d)):.3f}")


for a, b in (("g_d_off", "g_d_off2"), ("g_d_off", "g_d_off3"), ("g_d_off2", "g_d_off3"), ("g_d_oldcode", "recorded_d_s07"),
             ("g_d_off", "g_d_oldcode"), ("g_d_off", "recorded_d_s07"), ("g_d_off_s1", "g_d_off_s2")):
    compare(a, b)
