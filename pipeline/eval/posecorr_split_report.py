"""Tables for results/sam3d_synth/v3/posecorr_split.md: pose_correct OFF vs ON on v3 val+test, split stacked / isolated / isolated non-leaf.

    python -m eval.posecorr_split_report OFF_ROOT ON_ROOT   (local copies of the cluster roots: rows_{val,test}.json + scans/*/result.json)
numpy only (+ foodscan.density_table.infer_kind for the leaf flag). Prints the markdown tables.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
LEAK = REPO / "results/sam3d_synth/v3/leakage/leakage.json"
sys.path.insert(0, str(REPO / "pipeline"))
from foodscan.density_table import infer_kind  # noqa: E402

EST = {"shipped auto k=1": "ship_auto_ml", "shipped plane": "ship_plane_ml", "native auto k=1 (no shell)": "auto1.0_ml", "native plane envelope": "env_ml"}


def load(root: Path):
    rows = []
    for sp in ("val", "test"):
        rows += json.loads((root / f"rows_{sp}.json").read_text())
    res, items = {}, {}
    for r in rows:
        k = (r["scene"], r["item"])
        if k not in res:
            res[r["scene"]] = json.loads((root / "scans" / r["scene"] / "result.json").read_text())
        it = next((i for i in res[r["scene"]]["items"] if i["id"] == r["item"]), None)
        items[k] = (r, it)
    return items, res


def boot_med_diff(a, b, n=20000, seed=0):
    rng = np.random.default_rng(seed)
    i = rng.integers(0, len(a), (n, len(a)))
    d = np.median(b[i], 1) - np.median(a[i], 1)
    return np.percentile(d, [2.5, 97.5])


def main():
    off, roff = load(Path(sys.argv[1]))
    on, ron = load(Path(sys.argv[2]))
    leak = {(i["scene"], i["id"]): i["stack_frac_any"] for i in json.loads(LEAK.read_text())["items"]}
    keys = sorted(k for k in set(off) & set(on) if off[k][0]["gt_ml"] > 1 and not off[k][0]["off_container"] and off[k][1] and on[k][1] and k in leak)
    nl = [k for k in set(off) & set(on) if off[k][0]["gt_ml"] > 1 and not off[k][0]["off_container"] and k not in leak]
    meta = {k: dict(stk=leak[k] >= 0.10, leaf=off[k][0]["source"] == "procedural_leaves" or infer_kind(off[k][0]["name"])[0] == "leaf") for k in keys}
    subsets = {"all": lambda m: True, "stacked (>=10 %)": lambda m: m["stk"], "isolated (<10 %)": lambda m: not m["stk"],
               "isolated non-leaf": lambda m: not m["stk"] and not m["leaf"]}
    out = [f"items: {len(keys)} (gt > 1 mL, on container, stack fraction known; {len(nl)} more lack a leakage row); stacked {sum(meta[k]['stk'] for k in keys)}, "
           f"isolated {sum(not meta[k]['stk'] for k in keys)}, leaf {sum(meta[k]['leaf'] for k in keys)}, isolated non-leaf {sum((not meta[k]['stk']) and (not meta[k]['leaf']) for k in keys)}", ""]
    for en, f in EST.items():
        def est(src, k):
            r, it = src[k]
            if f.startswith("ship"):
                return it[f]
            x = r.get(f)
            return x if x is not None and np.isfinite(x) else it["volume_envelope_ml"]       # eval rows: auto falls back to the envelope when the gate fails
        out += [f"### {en}", "", "| subset | n | OFF med / mean APE, med signed | ON med / mean APE, med signed | ON-OFF median APE [95 % CI] | paired per-item |APE| change med, better/worse >2 pp |", "|---|---|---|---|---|---|"]
        for sn, sel in subsets.items():
            ks = [k for k in keys if sel(meta[k])]
            g = np.array([off[k][0]["gt_ml"] for k in ks])
            e0, e1 = np.array([est(off, k) for k in ks]), np.array([est(on, k) for k in ks])
            s0, s1 = 100 * (e0 / g - 1), 100 * (e1 / g - 1)
            a0, a1 = np.abs(s0), np.abs(s1)
            lo, hi = boot_med_diff(a0, a1)
            d = a1 - a0
            out.append(f"| {sn} | {len(ks)} | {np.median(a0):.1f} / {a0.mean():.1f}, {np.median(s0):+.1f} | {np.median(a1):.1f} / {a1.mean():.1f}, {np.median(s1):+.1f} | "
                       f"{np.median(a1) - np.median(a0):+.1f} [{lo:+.1f}, {hi:+.1f}] | {np.median(d):+.2f}, {(d < -2).sum()}/{(d > 2).sum()} |")
        out.append("")
    # gate / sigma
    sc = sorted(set(roff) & set(ron))
    used = lambda src: np.mean([bool(it["ship_auto_used"]) for k in keys for it in [src[k][1]]])           # noqa: E731
    sg = lambda src: np.median([src[s]["items"][0]["ship_sigma_mm"] for s in sc if src[s]["items"] and src[s]["items"][0]["ship_sigma_mm"] is not None])  # noqa: E731
    out += [f"carve gate passed (12 mm): OFF {100 * used(off):.0f} % of items, ON {100 * used(on):.0f} %; sigma_hat median per scene OFF {sg(roff):.2f} mm, ON {sg(ron):.2f} mm", ""]
    # pose
    P = {s: ron[s]["pose_err"] for s in sc}
    m = lambda e, key: float(np.mean(e[key]))                                                              # noqa: E731
    out += ["### Pose error vs GT per scene (mean over frames; median over scenes)", "", "| cond | aligned trans mm | aligned rot deg | raw trans mm | raw rot deg |", "|---|---|---|---|---|"]
    for c, n in (("D", "D exported"), ("PC", "their foodscan.pose_correct"), ("FC", "our eval-side plane + SIFT (drift_feature_correct)")):
        ss = [s for s in sc if c in P[s]]
        out.append(f"| {n} (n={len(ss)}) | " + " | ".join(f"{np.median([m(P[s][c], k) for s in ss]):.2f}" for k in ("al_t_mm", "al_r_deg", "raw_t_mm", "raw_r_deg")) + " |")
    ss = [s for s in sc if "FC" in P[s]]
    dt = np.array([m(P[s]["PC"], "al_t_mm") - m(P[s]["FC"], "al_t_mm") for s in ss])
    dr = np.array([m(P[s]["PC"], "al_r_deg") - m(P[s]["FC"], "al_r_deg") for s in ss])
    better = np.array([m(P[s]["PC"], "al_t_mm") < m(P[s]["D"], "al_t_mm") for s in sc])
    out += ["", f"theirs - ours per scene (n={len(ss)}): aligned trans median {np.median(dt):+.2f} mm (|diff| median {np.median(abs(dt)):.2f}, max {abs(dt).max():.2f}), rot median {np.median(dr):+.3f} deg "
            f"(|diff| median {np.median(abs(dr)):.3f}, max {abs(dr).max():.3f}); corr of per-scene aligned trans {np.corrcoef([m(P[s]['PC'], 'al_t_mm') for s in ss], [m(P[s]['FC'], 'al_t_mm') for s in ss])[0, 1]:.3f}; "
            f"their correction lowers aligned trans vs D in {better.sum()}/{len(sc)} scenes; modes " + str({md: sum(ron[s]['pose_correct'].get('mode') == md for s in sc) for md in {ron[s]['pose_correct'].get('mode') for s in sc}})]
    print("\n".join(out))


if __name__ == "__main__":
    main()
