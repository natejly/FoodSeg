"""Pose-jitter mechanism test (docs/SURFACE_BIAS.md 0.9): signed bias, APE, component table, depth-noise estimate, carve margin and path share per sensor and rung, paired vs P.

    python -m eval.surfbias_jit_agg --runs ROOT --sensors v3b_nom,lidar --out DIR [--boot 2000]

Tags (surfbias_run outputs under ROOT/<tag>/<rung>/<set>/<scene>.json): `<sensor>` (rungs B, P), `<sensor>_ja|jb|jc` (rung PJ at the three jitter sizes), optional `<sensor>_jb_pinM` / `<sensor>_jb_pinMS`
(rung PJ with the carve margin / margin + sigma pinned to the P value, post hoc).  Items present in every arm of a sensor (paired); scene-clustered bootstrap.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from eval import surfbias_agg as AG

COMPS = ("top", "side", "shell", "hidden", "hidden_model", "far")
ARMS = [("B", "", "B"), ("P", "", "P"), ("PJ(a) 1.3 mm / 0.41 deg", "_ja", "PJ"), ("PJ(b) 1.9 mm / 0.64 deg", "_jb", "PJ"), ("PJ(c) 1.9 mm / 0.32 deg", "_jc", "PJ"),
        ("PJ(b) + margin pinned to P (post hoc)", "_jb_pinM", "PJ"), ("PJ(b) + margin and sigma pinned to P (post hoc)", "_jb_pinMS", "PJ"),
        ("PS(full) smooth 1.9 mm / 0.64 deg (post hoc)", "_psfull", "PS"), ("PS(part) smooth 1.06 mm / 0.43 deg (post hoc)", "_pspart", "PS"),
        ("PSJ smooth 1.06 / 0.43 + jitter 1.54 mm / 0.47 deg (post hoc)", "_psj", "PSJ"),
        ("PA shipped residual aligned to GT (post hoc)", "_pa", "PA"), ("PA + margin pinned to P (post hoc)", "_pa_pinM", "PA"), ("PA + margin and sigma pinned to P (post hoc)", "_pa_pinMS", "PA")]
CORE = {"B", "P", "PJ(a) 1.3 mm / 0.41 deg", "PJ(b) 1.9 mm / 0.64 deg", "PJ(c) 1.9 mm / 0.32 deg"}


def load(root: Path, tag: str, rung: str):
    """(rows, per-scene run info) of a tag / rung."""
    rows, info = [], {}
    for f in sorted((root / tag / rung).glob("*/*.json")):
        z = json.loads(f.read_text())
        if "error" in z:
            continue
        c = (z.get("run") or {}).get("carve") or {}
        info[z["scene"]] = {"sigma_mm": c.get("sigma_mm"), "margin_mm": c.get("margin_mm"), "used": c.get("used"), "pinned": c.get("pinned")}
        rows += [{**r, "scene": z["scene"]} for r in z.get("items", [])]
    return rows, info


def med_boot(vals, scenes, boot, seed=0):
    return AG.boot_ci(vals, scenes, np.median, boot, seed)


def gap_closed(d_arm, d_gap, scenes, boot, seed=0):
    """median(d_arm) / median(d_gap) with a scene-clustered bootstrap CI (d_* are per-item paired differences, same item order)."""
    d_arm, d_gap, scenes = np.asarray(d_arm), np.asarray(d_gap), np.asarray(scenes)
    us = np.unique(scenes)
    idx = [np.nonzero(scenes == s)[0] for s in us]
    rng = np.random.default_rng(seed)
    est = []
    for _ in range(boot):
        pick = np.concatenate([idx[i] for i in rng.integers(0, len(us), len(us))])
        g = np.median(d_gap[pick])
        if abs(g) > 1e-9:
            est.append(np.median(d_arm[pick]) / g)
    g0 = np.median(d_gap)
    return (float(np.median(d_arm) / g0) if abs(g0) > 1e-9 else float("nan"), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5)))


def sensor_report(root: Path, sensor: str, boot: int) -> tuple[str, dict]:
    data = {}
    for label, suf, rung in ARMS:
        r, info = load(root, sensor + suf, rung)
        if r:
            data[label] = (r, info)
    if "P" not in data or "B" not in data:
        return f"### {sensor}: B / P missing\n", {}
    keys = None
    for label, (r, _) in data.items():
        if label not in CORE:
            continue
        k = {(x["scene"], x["id"]) for x in r}
        keys = k if keys is None else keys & k
    sub = {label: {(x["scene"], x["id"]): x for x in r if (x["scene"], x["id"]) in keys} for label, (r, _) in data.items()}
    order = sorted(keys)
    sc = [k[0] for k in order]
    gt = np.array([sub["P"][k]["gt_ml"] for k in order])

    def vec(label, f):
        ks = [k for k in order]
        return np.array([f(sub[label][k]) if k in sub[label] else np.nan for k in ks])
    md = [f"### {sensor}: {len(order)} items in {len(set(sc))} scenes present in the B, P and three PJ arms (pinned arms: the items they have)\n",
          "| arm | n | signed % | APE % | " + " | ".join(COMPS) + " | sigma_hat mm | margin mm | carve / plane items |", "|---|---|---|---|" + "---|" * (len(COMPS) + 3)]
    js = {}
    for label in data:
        ks = [k for k in order if k in sub[label]]
        if len(ks) < 5:
            continue
        s2 = [k[0] for k in ks]
        g = np.array([sub[label][k]["gt_ml"] for k in ks])
        tot = np.array([sub[label][k]["total_ml"] for k in ks])
        comp = {c: np.array([sub[label][k].get(c, 0.0) or 0.0 for k in ks]) / g * 100 for c in COMPS}
        info = data[label][1]
        scn = sorted({k[0] for k in ks})
        sig = [info[s]["sigma_mm"] for s in scn if info.get(s, {}).get("sigma_mm") is not None]
        mar = [info[s]["margin_mm"] for s in scn if info.get(s, {}).get("margin_mm") is not None]
        paths = [sub[label][k].get("path", "carve") for k in ks]
        nc = sum(p == "carve" for p in paths)
        js[label] = {"n": len(ks), "signed": med_boot(tot / g * 100, s2, boot), "ape": med_boot(np.abs(tot) / g * 100, s2, boot),
                     "comp": {c: med_boot(v, s2, boot)[0] for c, v in comp.items()}, "sigma_mm": float(np.median(sig)) if sig else None, "margin_mm": float(np.median(mar)) if mar else None,
                     "carve_items": nc, "plane_items": len(ks) - nc}
        md.append(f"| {label} | {len(ks)} | {AG.fmt(js[label]['signed'])} | {AG.fmt(js[label]['ape'])} | " + " | ".join(f"{js[label]['comp'][c]:.1f}" for c in COMPS)
                  + f" | {js[label]['sigma_mm']:.2f} | {js[label]['margin_mm']:.2f} | {nc} / {len(ks) - nc} |")
    md.append("\npaired change vs P (same items; median of per-item differences, % of V_true, scene-clustered 95 % CI; gap closed = median(arm - P) / median(B - P) of the signed bias):\n")
    md.append("| arm | signed | APE | " + " | ".join(COMPS) + " | gap of B - P closed | margin vs P, mm (scenes) |\n|---|---|---|" + "---|" * (len(COMPS) + 2))
    dB = vec("B", lambda x: x["total_ml"]) / gt * 100 - vec("P", lambda x: x["total_ml"]) / gt * 100
    js["paired"] = {}
    for label in data:
        if label == "P":
            continue
        ks = [k for k in order if k in sub[label]]
        ii = np.array([order.index(k) for k in ks])
        g = gt[ii]
        s2 = [sc[i] for i in ii]
        d = {"signed": (vec(label, lambda x: x["total_ml"])[ii] - vec("P", lambda x: x["total_ml"])[ii]) / g * 100,
             "ape": (np.abs(vec(label, lambda x: x["total_ml"])[ii]) - np.abs(vec("P", lambda x: x["total_ml"])[ii])) / g * 100}
        for c in COMPS:
            d[c] = (vec(label, lambda x, c=c: x.get(c, 0.0) or 0.0)[ii] - vec("P", lambda x, c=c: x.get(c, 0.0) or 0.0)[ii]) / g * 100
        cis = {k: med_boot(v, s2, boot) for k, v in d.items()}
        gc = gap_closed(d["signed"], dB[ii], s2, boot) if label != "B" else (1.0, 1.0, 1.0)
        ia, ip = data[label][1], data["P"][1]
        scn = sorted({k[0] for k in ks if ia.get(k[0], {}).get("margin_mm") is not None and ip.get(k[0], {}).get("margin_mm") is not None})
        dm = AG.boot_ci(np.array([ia[x]["margin_mm"] - ip[x]["margin_mm"] for x in scn]), scn, np.median, boot) if scn else (float("nan"),) * 3
        cis["margin_mm"] = dm
        js["paired"][label] = {"ci": cis, "gap_closed": gc, "n": len(ks)}
        md.append(f"| {label} | {AG.fmt(cis['signed'])} | {AG.fmt(cis['ape'])} | " + " | ".join(f"{cis[c][0]:+.1f} [{cis[c][1]:.1f}, {cis[c][2]:.1f}]" for c in COMPS) + f" | {gc[0]:.2f} [{gc[1]:.2f}, {gc[2]:.2f}] | {dm[0]:+.2f} [{dm[1]:.2f}, {dm[2]:.2f}] ({len(scn)}) |")
    return "\n".join(md) + "\n", js


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--sensors", default="v3b_nom,lidar")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    md, js = [], {}
    for s in a.sensors.split(","):
        t, j = sensor_report(a.runs, s, a.boot)
        md.append(t)
        js[s] = j
    (a.out / "jitter.md").write_text("\n".join(md))
    (a.out / "jitter.json").write_text(json.dumps(js, default=float, indent=1))
    print("\n".join(md))


if __name__ == "__main__":
    main()
