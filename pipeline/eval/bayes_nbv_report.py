"""bayesfuse C2 report: where the predicted information gain is (hemisphere maps of eval.bayes_select nbv), by elevation, dish, convexity and the heaviest-far items.

    python -m eval.bayes_nbv_report --nbv DIR --out DIR
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

EL = np.arange(10, 81, 10)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nbv", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    rows = []
    for f in sorted(a.nbv.glob("*.nbv.json")):
        rows += json.loads(f.read_text())
    kind = np.array([r["kind"] for r in rows])
    conv = np.array([r["convexity"] if r["convexity"] else np.nan for r in rows], float)
    far = np.array([r["far"] for r in rows], float)
    top = np.zeros(len(rows), bool)
    top[np.argsort(-far)[:10]] = True
    strata = {"all": np.ones(len(rows), bool), "plate": kind == "plate", "bowl": kind == "bowl", "convex": conv >= np.nanmedian(conv), "concave": conv < np.nanmedian(conv), "top10far": top}
    L = [f"# bayesfuse C2: predicted gain by elevation (bits per mL of the item's hull; mean over 24 azimuths and items; {len(rows)} items, belief from the stock 24 frames at rung B)", "", "| stratum | n | gain at " + " / ".join(f"{e}" for e in EL) + " deg | argmax elevation |", "|---|---|---|---|"]
    res = {}
    for key, label in (("map", "all-voxel gain (declared)"), ("map_unseen", "unobserved-voxel gain (post hoc, Amendment 3)")):
        G = np.array([np.array(r[key]) for r in rows])
        L += ["", f"**{label}**", "", "| stratum | n | " + " | ".join(f"{e}" for e in EL) + " | argmax |", "|---|---|" + "---|" * (len(EL) + 1)]
        for name, m in strata.items():
            if m.sum() == 0:
                continue
            prof = G[m].mean((0, 2))
            res[f"{key}|{name}"] = {"profile": prof.tolist(), "n": int(m.sum())}
            L.append(f"| {name} | {int(m.sum())} | " + " | ".join(f"{v:.2f}" for v in prof) + f" | {EL[int(np.argmax(prof))]} |")
        best = G.mean(2).argmax(1)
        res[f"{key}|best_el_hist"] = np.bincount(best, minlength=len(EL)).tolist()
        L.append(f"\nitems by their best elevation (10..80 deg): {np.bincount(best, minlength=len(EL)).tolist()}; items whose best elevation is <= 30 deg: {int(np.sum(best <= 2))} of {len(rows)}")
        if key == "map_unseen":
            ratio = G[:, 1].mean(1) / np.maximum(G[:, 4].mean(1), 1e-9)
            L.append(f"median ratio of the gain at 20 deg to the gain at 50 deg: {np.median(ratio):.2f}")
    # azimuth structure: share of the gain in the best 4 of 24 azimuths (one side of the item)
    G = np.array([np.array(r["map_unseen"]) for r in rows])
    az = G.mean(1)
    top4 = np.sort(az, axis=1)[:, -4:].sum(1) / np.maximum(az.sum(1), 1e-9)
    L.append(f"unobserved-voxel gain: share of the azimuth-summed gain in the best 4 of 24 azimuths: median {np.median(top4):.2f} (uniform would be 0.17)")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "nbv_report.json").write_text(json.dumps(res, indent=1))
    (a.out / "nbv_report.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
