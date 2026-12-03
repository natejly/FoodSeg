"""Applies the freeze rule of docs/NAME_3D.md section 6 to a DEV score file (eval.name3d_score output).  CPU.

    python -m eval.name3d_freeze --score score_dev.json --out OUT --ref q8 --params q8=8.77e9,q4=4.44e9,... [--boot 2000]

Rule (as declared before scoring):
 1. selection condition GT-DEV, Qwen3-VL-8B (`--ref`), metric price (ties exact, then fewer model calls per instance);
 2. an arm QUALIFIES iff (i) its paired price difference vs B0 has a bootstrap 95 % CI > 0, (ii) its family is SUPPORTED (Holm-adjusted p < 0.05 over the 5 families A, B, AB, C, D,
    best arm of the family positive), (iii) its SAM-DEV paired difference is not negative;
 3. a* = the qualified arm with the highest GT-DEV price; none -> "no arm qualified", TEST is not run;
 4. size clause: configurations (m, a*) for every model m; best = the highest GT-DEV price; a configuration is within reach of best iff the paired difference (configuration - best) has a
    bootstrap CI that includes 0 and its price >= the price of B0 of the reference model; freeze the SMALLEST such model (ties: higher price, then fewer calls).
Every number printed is read from the score file (records are the per-item outcomes).  Writes OUT/freeze.json and OUT/freeze.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import name3d_arms as N
from eval.name3d_score import Boot, mcnemar


def calls(arm: str) -> int:
    """Model calls per instance of a deployable arm (VLM calls only; retrieval is counted as 0)."""
    if arm.startswith("C2."):
        return 1 + (5 if ".U." in arm else 0)
    if arm.startswith("S"):
        return 0
    if arm.startswith("D."):
        return 0
    if arm.startswith("G1."):
        return 0 if arm == "G1.img" else 5
    vs, _, ans = arm.split(".")
    k = {"c4": 4, "n1": 1, "n3": 3, "n5": 5}[vs]
    return (k + 2) if ans in ("Cj", "Oj", "Osc") else (2 * k + 1)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ref", default="q8")
    ap.add_argument("--params", required=True, help="tag=params,...")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    S = json.loads(a.score.read_text())
    params = {k: float(v) for k, v in (x.split("=") for x in a.params.split(","))}
    gt, sam, rec = S["arms"]["gt"], S["arms"].get("sam", {}), S["records"]["gt"]
    fam_holm, fam_p = S["family_holm"], S["family_p"]
    ref = a.ref
    fams = {"A": N.FAMILY_A, "B": N.FAMILY_B, "C": N.FAMILY_C, "D": N.FAMILY_D, "G": N.FAMILY_G, "AB": [S["AB_arm"]] if S.get("AB_arm") else []}
    # best arm per family (positive difference) for the SUPPORTED clause
    rows = []
    for fam, arms in fams.items():
        present = [x for x in arms if x in gt.get(ref, {}) and "d_price" in gt[ref][x]]
        best_pos = bool(present) and max(gt[ref][x]["d_price"][0] for x in present) > 0
        supported = fam in fam_holm and fam_holm[fam] < 0.05 and best_pos
        for x in present:
            r = gt[ref][x]
            qi = r["d_price"][1] > 0
            sd = sam.get(ref, {}).get(x, {}).get("d_price")
            qiii = True if sd is None else sd[0] >= 0
            rows.append({"arm": x, "family": fam, "price": r["price"][0], "exact": r["exact"][0], "d_price": r["d_price"], "mc": r["mc_price"], "i_ci_pos": bool(qi),
                         "ii_family_supported": bool(supported), "iii_sam_nonneg": bool(qiii), "qualified": bool(qi and supported and qiii), "calls": calls(x),
                         "sam_d_price": sam.get(ref, {}).get(x, {}).get("d_price")})
    qual = [r for r in rows if r["qualified"]]
    out = {"ref": ref, "family_p": fam_p, "family_holm": fam_holm, "arms": rows, "qualified": [r["arm"] for r in qual]}
    if not qual:
        out["decision"] = "no arm qualified"
    else:
        astar = max(qual, key=lambda r: (r["price"], r["exact"], -r["calls"]))["arm"]
        out["a_star"] = astar
        items = [(r[0], r[1]) for r in rec[ref][astar]]
        bt = Boot([k[0] for k in items], a.boot)
        configs = {}
        for m in sorted(rec):
            if m in ("retrieval",) or m.startswith("lists:") or astar not in rec[m]:
                continue
            v = np.array([r[6] for r in rec[m][astar]], float)
            configs[m] = v
        b0v = np.array([r[6] for r in rec[ref][N.ARM_B0]], float)
        best_m = max(configs, key=lambda m: (configs[m].mean(), -params.get(m, 1e99)))
        reach = []
        table = {}
        for m, v in configs.items():
            d = bt.ci(v - configs[best_m])
            ok = d[1] <= 0 <= d[2] or m == best_m
            table[m] = {"price": float(v.mean()), "params": params.get(m), "d_vs_best": d, "d_vs_ref_B0": bt.ci(v - b0v), "mc_vs_ref_B0": mcnemar(v, b0v), "ge_ref_B0": bool(v.mean() >= b0v.mean()),
                        "within_reach": bool(ok and v.mean() >= b0v.mean())}
            if table[m]["within_reach"]:
                reach.append(m)
        frozen = min(reach, key=lambda m: (params.get(m, 1e99), -configs[m].mean())) if reach else best_m
        out.update({"configs": table, "best_model": best_m, "frozen_model": frozen, "frozen_config": f"{frozen} / {astar}",
                    "decision": f"freeze {frozen} / {astar}; TEST: that configuration + B0 of {ref}" + (f" + B0 of {frozen}" if frozen != ref else "")})
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "freeze.json").write_text(json.dumps(out, indent=1, default=float))
    f1 = lambda t: f"{t[0] * 100:.1f} [{t[1] * 100:.1f}, {t[2] * 100:.1f}]"
    L = [f"# Freeze rule applied to {a.score.name} (GT-DEV, reference {ref})", "", f"decision: **{out['decision']}**", "", "families (family p, Holm): " + "; ".join(f"{k} {fam_p.get(k, float('nan')):.4f} / {fam_holm.get(k, float('nan')):.4f}" for k in fam_holm), "",
         "| arm | family | price | exact | d price vs B0 | b/c | McNemar p | CI>0 | family supported | SAM d >= 0 | qualified |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["price"]):
        L.append(f"| {r['arm']} | {r['family']} | {r['price'] * 100:.1f} | {r['exact'] * 100:.1f} | {f1(r['d_price'])} | {r['mc']['b']}/{r['mc']['c']} | {r['mc']['p']:.3f} | {r['i_ci_pos']} | {r['ii_family_supported']} | {r['iii_sam_nonneg']} | {r['qualified']} |")
    if "configs" in out:
        L += ["", f"a* = {out['a_star']}; size clause (configurations (model, a*), GT-DEV):", "", "| model | params | price | d vs best | d vs B0 of ref | b/c | within reach |", "|---|---|---|---|---|---|---|"]
        for m, t in sorted(out["configs"].items(), key=lambda kv: -kv[1]["price"]):
            L.append(f"| {m} | {t['params']:.3g} | {t['price'] * 100:.1f} | {f1(t['d_vs_best'])} | {f1(t['d_vs_ref_B0'])} | {t['mc_vs_ref_B0']['b']}/{t['mc_vs_ref_B0']['c']} | {t['within_reach']} |")
    (a.out / "freeze.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
