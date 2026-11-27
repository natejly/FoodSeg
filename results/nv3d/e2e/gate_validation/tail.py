import json
import numpy as np
rows = [r for r in json.load(open("results/nv3d/e2e/gate_validation/amp_rows.json")) if not r["ref"]]
E = np.array([100 * (r["vol"] - r["gt"]) / r["gt"] for r in rows]); S = np.array([r["sig"] or np.nan for r in rows])
env = np.array([100 * (r["env"] - r["gt"]) / r["gt"] for r in rows])
print("APE percentiles 25/50/75/90:", np.percentile(abs(E), [25, 50, 75, 90]).round(1), " share APE<5: %.0f%%, >20: %.0f%%, >50: %.0f%%" % (100 * np.mean(abs(E) < 5), 100 * np.mean(abs(E) > 20), 100 * np.mean(abs(E) > 50)))
print("plane-closed envelope (no carving) median signed %.1f APE %.1f" % (np.median(env), np.median(abs(env))))
q = np.nanpercentile(S, [0, 33.3, 66.7, 100])
for a, b in zip(q[:-1], q[1:]):
    m = (S >= a) & (S <= b)
    print(f"sigma_hat {a:.1f}-{b:.1f} mm: n={m.sum()} median signed {np.median(E[m]):+.1f} APE {np.median(abs(E[m])):.1f}; envelope APE {np.median(abs(env[m])):.1f}")
