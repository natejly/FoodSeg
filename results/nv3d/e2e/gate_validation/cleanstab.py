import json, glob, os
import numpy as np
R = "results/nv3d/e2e/gate_validation/raw"
for tag, names in (("clean", ["g_c_off", "g_c_o0", "g_c_g07", "g_c"]), ("drifted", ["g_d_off", "g_d_off2", "g_d_off3", "g_d_oldcode"])):
    sig = {n: {os.path.basename(f): json.load(open(f))["result"]["support"]["carve"]["sigma_mm"] for f in glob.glob(f"{R}/{n}/A/orbit/*.json")} for n in names}
    ks = sorted(set.intersection(*[set(v) for v in sig.values()]))
    spread = np.array([np.ptp([sig[n][k] for n in names]) for k in ks])
    s = np.array([sig[names[0]][k] for k in ks])
    print(f"{tag} (pre-fix code, 4 unordered-fusion reruns): sigma_hat range across reruns: identical in {(spread == 0).sum()}/{len(ks)}, median {np.median(spread):.4f} mm, p90 {np.percentile(spread, 90):.4f}, max {spread.max():.3f}; sigma_hat median {np.median(s):.2f} mm")
