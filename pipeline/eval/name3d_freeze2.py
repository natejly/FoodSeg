"""Freeze rule of docs/NAME_3D.md Amendment A5: (VLM, arm) configurations against the 8B B0.  CPU.

    python -m eval.name3d_freeze2 --score score_dev.json --out OUT --ref q8 [--boot 2000]

Configurations = every (model, deployable arm) of the score file (F3, shortlist lists, hit@K excluded); baseline = B0 of `--ref` (GT-DEV, same items).  ELIGIBLE iff (i) paired price CI vs the baseline
> 0 on all DEV items, (ii) difference > 0 on both the even- and the odd-numbered DEV scenes, (iii) SAM-condition difference >= 0, (iv) G arms: CI > 0 on the odd scenes.  best = eligible
configuration with the highest price (ties exact, fewer calls, smaller size); WITHIN REACH = eligible configurations whose paired difference to best has a CI including 0; freeze the smallest
size among them (ties higher price, fewer calls).  SIZE = VLM parameters + 1.136 B (SigLIP 2 So400m) when the arm uses retrieval (C2.*, G1.img / G1.both) + 0.335 B (bge-large, the study's
shortlist / name-to-label text route) when it uses the shortlist builder or maps names to labels (closed recipe answers, C2.U, G1.vlm / G1.both); G arms' VLM = Qwen3-VL-8B.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import name3d_arms as N
from eval.name3d_freeze import calls
from eval.name3d_score import Boot, mcnemar

PARAMS = {"q8": 8.77e9, "q4": 4.44e9, "q2": 2.13e9, "q35": 2.27e9, "mcpm": 1.30e9}
SIGLIP, BGE = 1.136e9, 0.335e9


def size_of(model: str, arm: str) -> float:
    if arm == "G1.img":
        return SIGLIP
    vlm = PARAMS["q8"] if arm.startswith("G1.") else PARAMS[model]
    s = vlm
    if arm.startswith("C2.") or arm in ("G1.both",):
        s += SIGLIP
    closed = arm.split(".")[-1] in ("Cj", "Cmaj", "Carea") if not arm.startswith(("C2.", "G1.", "S", "D.")) else False
    if closed or arm.startswith("C2.U.") or arm in ("G1.vlm", "G1.both"):
        s += BGE
    return s


def deployable(arm: str) -> bool:
    return not (arm.startswith("F3.") or arm.endswith(".L30") or ".hit" in arm or arm.startswith(("R.", "L.", "lists:", "G1x"))) and not arm.startswith("D.pointllm")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--score", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ref", default="q8")
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    S = json.loads(a.score.read_text())
    rec, sam = S["records"]["gt"], S["records"].get("sam", {})
    items = [(r[0], r[1]) for r in rec[a.ref]["c4.T0.Cj"]]
    even = np.array([int(s[1:]) % 2 == 0 for s, _ in items])
    bt, bt_odd = Boot([k[0] for k in items], a.boot), Boot([k[0] for k, e in zip(items, even) if not e], a.boot)
    b0 = np.array([r[6] for r in rec[a.ref]["c4.T0.Cj"]], float)
    sb0 = np.array([r[6] for r in sam[a.ref]["c4.T0.Cj"]], float) if sam else None
    rows = []
    for m in PARAMS:
        if m not in rec:
            continue
        for arm, rr in rec[m].items():
            if not deployable(arm):
                continue
            v = np.array([r[6] for r in rr], float)
            e = np.array([r[4] for r in rr], float)
            d = v - b0
            ci = bt.ci(d)
            sd = None
            if sam and arm in sam.get(m, {}):
                sd = float((np.array([r[6] for r in sam[m][arm]], float) - sb0).mean())
            odd_ci = bt_odd.ci(d[~even])
            elig = bool(ci[1] > 0 and d[even].mean() > 0 and d[~even].mean() > 0 and (sd is None or sd >= 0) and (not arm.startswith("G1.") or odd_ci[1] > 0))
            rows.append({"model": m, "arm": arm, "price": float(v.mean()), "exact": float(e.mean()), "d": ci, "d_even": float(d[even].mean()), "d_odd": float(d[~even].mean()), "d_odd_ci": odd_ci, "d_sam": sd,
                         "mc": mcnemar(v, b0), "eligible": elig, "calls": calls(arm) if not arm.startswith("S") else 0, "size": size_of(m, arm)})
    elig = [r for r in rows if r["eligible"]]
    out = {"baseline": f"{a.ref} c4.T0.Cj", "n_configs": len(rows), "n_eligible": len(elig)}
    if not elig:
        out["decision"] = "no configuration qualified"
    else:
        best = max(elig, key=lambda r: (r["price"], r["exact"], -r["calls"], -r["size"]))
        bv = np.array([r[6] for r in (rec[best["model"]][best["arm"]])], float)
        reach = []
        for r in elig:
            v = np.array([x[6] for x in rec[r["model"]][r["arm"]]], float)
            dd = bt.ci(v - bv)
            r["d_vs_best"] = dd
            r["within_reach"] = bool(dd[1] <= 0 <= dd[2] or r is best)
            if r["within_reach"]:
                reach.append(r)
        frozen = min(reach, key=lambda r: (r["size"], -r["price"], r["calls"]))
        out.update({"best": f"{best['model']} / {best['arm']}", "frozen": f"{frozen['model']} / {frozen['arm']}", "frozen_row": frozen,
                    "decision": f"freeze {frozen['model']} / {frozen['arm']} (size {frozen['size'] / 1e9:.2f} B); TEST: it, B0 of {a.ref}, B0 of {frozen['model']}"})
    out["rows"] = rows
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "freeze_A5.json").write_text(json.dumps(out, indent=1, default=float))
    f1 = lambda t: f"{t[0] * 100:+.1f} [{t[1] * 100:+.1f}, {t[2] * 100:+.1f}]"
    L = [f"# Freeze rule A5 on {a.score.name}", "", f"decision: **{out['decision']}**  ({out['n_eligible']} eligible of {out['n_configs']} configurations)", "",
         "| model | arm | price | exact | d vs 8B B0 [CI] | d even | d odd | d SAM | b/c | size B | calls | eligible | within reach |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: -r["price"])[:60]:
        L.append(f"| {r['model']} | {r['arm']} | {r['price'] * 100:.1f} | {r['exact'] * 100:.1f} | {f1(r['d'])} | {r['d_even'] * 100:+.1f} | {r['d_odd'] * 100:+.1f} | {'-' if r['d_sam'] is None else '%+.1f' % (r['d_sam'] * 100)} | {r['mc']['b']}/{r['mc']['c']} | {r['size'] / 1e9:.2f} | {r['calls']} | {r['eligible']} | {r.get('within_reach', '')} |")
    (a.out / "freeze_A5.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    main()
