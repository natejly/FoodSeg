"""Tables for the noise-robustness work (stdlib + numpy, runs on the cluster login node or the laptop).

    python -m eval.noise_report pose OUT_DIR [OUT_DIR ...]                       # pose-error tables from eval.noise_pose outputs
    python -m eval.noise_report vol --truth ROOT [--keys FILE] [--subset all|test|dev] [--base LABEL] [--bound LABEL] LABEL=OUT_DIR ...
    python -m eval.noise_report csv --truth ROOT [--keys FILE] LABEL=OUT_DIR ...   # one row per (label, key): est, truth, refine mode, gains, sigma, seconds

Volume metric (the verifier's, own code): APE = |est / truth - 1| x 100, est = sum of volume_ml over items with volume_envelope_ml > 0, truth =
mesh_vol (watertight MF3D) / vol_gt (NV-3D); bowls and truth_src == 'ref' excluded.  CI = paired bootstrap over scans, 10 000 draws, seed 12345,
percentile 2.5 / 97.5 of the change in median APE (negative = better than --base).  Scans are paired on the keys all listed configs have.
"""
from __future__ import annotations

import argparse
import json
import zlib
from pathlib import Path

import numpy as np

NB, SEED = 10000, 12345


def truth_of(g: dict, mf: bool):
    if mf:
        return None if g.get("bowl") else (g.get("mesh_vol") if g.get("watertight") else g.get("vol_gt"))
    return None if g.get("truth_src") == "ref" else g.get("vol_gt")


def est_of(j: dict):
    its = [i for i in (j.get("result") or {}).get("items", []) if (i.get("volume_envelope_ml") or 0) > 0]
    return sum(i["volume_ml"] for i in its) if its else None


def load_vol(out: Path, truth_root: Path, keys=None):
    """{key: dict(est, truth, signed, refine, gain_food, sigma, sec)} for every scan json with a scored item."""
    mf = "metafood3d" in str(truth_root) or "mf" in truth_root.name
    rows = {}
    for f in sorted((out / "A/orbit").glob("*.json")):
        k = f.stem
        if keys is not None and k not in keys:
            continue
        gp = truth_root / "orbit" / k / "gt.json"
        if not gp.exists():
            continue
        t = truth_of(json.loads(gp.read_text()), mf)
        try:
            j = json.loads(f.read_text())
        except Exception:                                                                    # noqa: BLE001
            continue
        if t is None or "error" in j:
            continue
        e = est_of(j)
        sup = ((j.get("result") or {}).get("support") or {})
        rf = (sup.get("pose_correct") or {}).get("refine") or {}
        rows[k] = dict(est=e, truth=t, signed=None if e is None else 100 * (e / t - 1), refine=rf.get("mode"), gain_food=rf.get("gain_food"),
                       sigma=(sup.get("carve") or {}).get("sigma_mm"), sec=j.get("seconds"))
    return rows


def stats(s):
    a = np.abs(s)
    return dict(n=len(s), med=float(np.median(a)), bias=float(np.median(s)), mean=float(a.mean()), p90=float(np.percentile(a, 90)), u5=float((a < 5).mean() * 100))


def boot(a, b):
    rng = np.random.default_rng(SEED)
    ix = rng.integers(0, len(a), (NB, len(a)))
    d = np.median(np.abs(a)[ix], 1) - np.median(np.abs(b)[ix], 1)
    lo, hi = np.percentile(d, [2.5, 97.5])
    return float(np.median(np.abs(a)) - np.median(np.abs(b))), float(lo), float(hi)


def vol_table(cfgs: dict, base=None, bound=None, subset="all", keys=None):
    """cfgs {label: rows}; markdown table. Pairs on the keys that every config has (empty est -> counted as missing and reported)."""
    sel = [k for k in next(iter(cfgs.values())) if all(k in r and r[k]["est"] is not None for r in cfgs.values())]
    if subset != "all":
        sel = [k for k in sel if (zlib.crc32(k.encode()) % 2 == 1) == (subset == "test")]
    if keys is not None:
        sel = [k for k in sel if k in keys]
    L = [f"| config | n | med APE | signed bias | mean APE | p90 | <5 % | refine acc. | d vs {base} [95% CI] | d vs {bound} [95% CI] |", "|---|---|---|---|---|---|---|---|---|---|"]
    S = {c: np.array([r[k]["signed"] for k in sel]) for c, r in cfgs.items()}
    for c, r in cfgs.items():
        st = stats(S[c])
        acc = [r[k]["refine"] for k in sel]
        accs = "-" if all(a is None for a in acc) else f"{100 * np.mean([a == 'refine' for a in acc]):.0f} %"
        cell = []
        for ref in (base, bound):
            if ref and ref in S and ref != c:
                d, lo, hi = boot(S[c], S[ref])
                cell.append(f"{d:+.2f} [{lo:+.2f}, {hi:+.2f}]")
            else:
                cell.append("")
        L.append(f"| {c} | {st['n']} | {st['med']:.2f} | {st['bias']:+.2f} | {st['mean']:.2f} | {st['p90']:.1f} | {st['u5']:.0f} % | {accs} | {cell[0]} | {cell[1]} |")
    miss = sum(len(r) for r in cfgs.values()) - len(sel) * len(cfgs)
    return "\n".join(L) + f"\n(paired n = {len(sel)}; scans present in some config but not paired: {miss})"


def pose_table(dirs):
    L = ["| set / cfg | n | accepted | vertical mm med / p90 (before -> after) | horizontal mm med / p90 | rotation deg med / p90 | breathing mm (mean radial error) med / p10 / p90 after |", "|---|---|---|---|---|---|---|"]
    for d in dirs:
        rows = [json.loads(f.read_text()) for f in sorted(Path(d).glob("*.json"))]
        if not rows:
            continue
        def rel(ev, ax):       # per scan: RMS over frames of the scene-point error relative to the scan mean
            ev = np.array(ev) - np.mean(ev, 0)
            return float(np.sqrt((ev[:, ax] ** 2).mean())) if len(ax) == 1 else float(np.sqrt((ev[:, ax] ** 2).sum(1).mean()))
        out = {}
        for tag in ("0", "1"):
            out[tag] = (np.array([rel(r["ev" + tag], [1]) for r in rows]), np.array([rel(r["ev" + tag], [0, 2]) for r in rows]), np.array([np.median(r["r" + tag]) for r in rows]))
        acc = np.mean([r["info"].get("mode") == "refine" for r in rows]) * 100
        rb = np.array([np.mean(r["rad1"]) for r in rows if "rad1" in r])
        br = f"{np.median(rb):+.2f} / {np.percentile(rb, 10):+.2f} / {np.percentile(rb, 90):+.2f}" if len(rb) else "-"
        cell = lambda i: f"{np.median(out['0'][i]):.2f} / {np.percentile(out['0'][i], 90):.2f} -> {np.median(out['1'][i]):.2f} / {np.percentile(out['1'][i], 90):.2f}"      # noqa: E731
        L.append(f"| {Path(d).parent.name}/{Path(d).name} | {len(rows)} | {acc:.0f} % | {cell(0)} | {cell(1)} | {cell(2)} | {br} |")
    return "\n".join(L)


def gain_table(dirs):
    L = ["| set / cfg | n | accepted | gain_food p10 / p50 / p90 / max | gain_all p50 / max | gain_sil p50 | sigma_hat mm p50 | rho p50 | refine s p50 | t_food min / p10 / p50 / max |", "|---|---|---|---|---|---|---|---|---|---|"]
    for d in dirs:
        rows = [json.loads(f.read_text()) for f in sorted(Path(d).glob("*.json"))]
        if not rows:
            continue
        g = lambda k: np.array([r["info"][k] for r in rows if r["info"].get(k) is not None], float)      # noqa: E731
        gf, ga, gs, sg, rh, tf = g("gain_food"), g("gain_all"), g("gain_sil"), g("sigma_hat_mm"), g("rho"), g("t_food")
        q = lambda x, p: np.percentile(x, p) if len(x) else float("nan")      # noqa: E731
        acc = np.mean([r["info"].get("mode") == "refine" for r in rows]) * 100
        L.append(f"| {Path(d).parent.name}/{Path(d).name} | {len(rows)} | {acc:.0f} % | {q(gf, 10):.3f} / {q(gf, 50):.3f} / {q(gf, 90):.3f} / {q(gf, 100):.3f} | {q(ga, 50):.3f} / {q(ga, 100):.3f} | {q(gs, 50):.2f} | {q(sg, 50):.2f} | {q(rh, 50):.2f} | {np.median([r['sec'] for r in rows]):.0f} | {q(tf, 0):.1f} / {q(tf, 10):.1f} / {q(tf, 50):.1f} / {q(tf, 100):.1f} |")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pose", "gains", "vol", "csv"])
    ap.add_argument("items", nargs="+")
    ap.add_argument("--truth", type=Path)
    ap.add_argument("--keys", default="")
    ap.add_argument("--subset", default="all", choices=["all", "test", "dev"])
    ap.add_argument("--base", default=None)
    ap.add_argument("--bound", default=None)
    a = ap.parse_args()
    if a.cmd == "pose":
        print(pose_table(a.items))
        return
    if a.cmd == "gains":
        print(gain_table(a.items))
        return
    keys = set(Path(a.keys).read_text().strip().replace("\n", ",").split(",")) if a.keys else None
    cfgs = {}
    for it in a.items:
        lab, _, out = it.partition("=")
        cfgs[lab] = load_vol(Path(out), a.truth, keys)
    if a.cmd == "vol":
        print(vol_table(cfgs, a.base, a.bound, a.subset))
    else:
        print("label,key,est,truth,signed,refine,gain_food,sigma,sec")
        for lab, rows in cfgs.items():
            for k, r in rows.items():
                print(",".join(str(x) for x in (lab, k, r["est"], r["truth"], r["signed"], r["refine"], r["gain_food"], r["sigma"], r["sec"])))


if __name__ == "__main__":
    main()
